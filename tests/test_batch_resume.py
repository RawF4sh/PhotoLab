"""F74: a batch of the app keeps a record in its export folder and can be finished after a restart.
Stub backend, small JPEGs."""

import json
import os
import time
from pathlib import Path

import numpy as np
from PIL import Image

from autoedit.web import jobs, service

OPTS = {"backend": "stub", "style": "natural"}
NAMES = ("a", "b", "c")


def _photos(tmp_path):
    src = tmp_path / "in"
    src.mkdir()
    for n, gain in zip(NAMES, (0.8, 1.0, 1.2)):
        a = np.full((48, 64, 3), 110, np.float32) * gain
        a[:24] += 30
        Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(src / f"{n}.jpg", quality=95)
    return str(src)


def _wait(job, timeout=60):
    t0 = time.time()
    while job.status not in ("done", "cancelled", "error") and time.time() - t0 < timeout:
        time.sleep(0.05)
    return job


def _record(out):
    return os.path.join(out, jobs.RECORD)


def _run(tmp_path, **extra):
    src = _photos(tmp_path)
    out = str(tmp_path / "AutoEdit Exports" / "one")
    job = _wait(jobs.start(src, None, out, {**OPTS, **extra}))
    assert job.status == "done"
    return src, out, job


def test_a_finished_batch_leaves_no_record(tmp_path):
    _, out, job = _run(tmp_path)
    assert not os.path.exists(_record(out))
    other = tmp_path / "second"
    other.mkdir()
    out2 = str(other / "out")
    held = jobs.start(_photos(other), None, out2, OPTS)
    held.cancelled = True            # stopped at once or after a photo: either way no record is left
    _wait(held)
    assert held.status in ("cancelled", "done")
    assert not os.path.exists(_record(out2))


def test_finish_it_edits_only_what_is_missing(tmp_path):
    service.approve_root(str(tmp_path))
    try:
        _finish_it_edits_only_what_is_missing(tmp_path)
    finally:
        service._ALLOWED_ROOTS.clear()


def _finish_it_edits_only_what_is_missing(tmp_path):
    _, out, job = _run(tmp_path)
    exports = [i.out for i in job.items]
    first = open(exports[0], "rb").read()
    stamp = os.stat(exports[0]).st_mtime_ns
    names = [os.path.basename(p) for p in exports]
    scene = job.items[0].scene
    for i, item in enumerate(job.items):          # what a run killed after one photo leaves behind
        item.status = "finished" if i == 0 else "waiting"
        item.out = exports[0] if i == 0 else None
    jobs._save_record(job)
    for p in exports[1:]:
        os.remove(p)
    again = _wait(jobs.resume(out))
    assert again.status == "done"
    assert open(exports[0], "rb").read() == first and os.stat(exports[0]).st_mtime_ns == stamp   # not written again
    assert [os.path.basename(i.out) for i in again.items] == names
    assert scene and again.items[0].scene == scene      # the result screen still shows the kept photo's scene
    assert all(os.path.exists(i.out) for i in again.items)
    assert jobs.snapshot(again)["done"] + jobs.snapshot(again)["review"] == 3
    assert not os.path.exists(_record(out))


def test_finish_it_keeps_an_image_left_without_its_sidecar(tmp_path):
    _, out, job = _run(tmp_path)
    # The process stopped after the image write, before the sidecar and the next record.
    last = job.items[-1]
    image = Path(last.out)
    before = image.read_bytes(), image.stat().st_mtime_ns
    image.with_suffix(".autoedit.json").unlink()
    last.status, last.out = "waiting", None
    jobs._save_record(job)

    service.approve_root(str(tmp_path))
    try:
        resumed = _wait(jobs.resume(out))
    finally:
        service._ALLOWED_ROOTS.clear()
    retry = resumed.items[-1]
    assert resumed.status == "done" and retry.status in ("finished", "review"), retry.error
    saved = Path(retry.out)
    assert saved.name == "c-2.jpg" and saved.is_file()
    assert json.loads(saved.with_suffix(".autoedit.json").read_text(encoding="utf-8"))["image"] == "c.jpg"
    assert (image.read_bytes(), image.stat().st_mtime_ns) == before
    assert not image.with_suffix(".autoedit.json").exists()
    assert not os.path.exists(_record(out))


def _write(out, created, done):
    os.makedirs(out, exist_ok=True)
    items = []
    for n in NAMES:
        p = os.path.join(out, n + ".jpg")
        if n in done:
            open(p, "wb").write(b"x")
        items.append({"src": f"/in/{n}.jpg", "out": p if n in done else None,
                      "status": "finished" if n in done else "waiting"})
    with open(_record(out), "w") as fh:
        json.dump({"version": 1, "created": created, "request": {"input_dir": "/in", "files": []}, "items": items}, fh)


def test_unfinished_lists_newest_first_and_forget_keeps_exports(tmp_path):
    root = tmp_path / "AutoEdit Exports"
    _write(str(root), 100, {"a"})
    _write(str(root / "Automatic 1"), 200, {"a", "b"})
    got = jobs.unfinished(str(tmp_path))
    assert [(b["out_dir"], b["total"], b["done"]) for b in got] == [
        (str(root / "Automatic 1"), 3, 2), (str(root), 3, 1)]
    os.remove(root / "Automatic 1" / "b.jpg")             # an export that is gone does not count
    assert jobs.unfinished(str(tmp_path))[0]["done"] == 1
    jobs.forget(str(root / "Automatic 1"))
    assert [b["out_dir"] for b in jobs.unfinished(str(tmp_path))] == [str(root)]
    assert (root / "Automatic 1" / "a.jpg").exists()


def test_the_record_holds_no_key(tmp_path):
    src = _photos(tmp_path)
    out = str(tmp_path / "out")
    job = jobs.start(src, None, out, {**OPTS, "gemini_api_key": "SECRET-1", "api_key": "SECRET-2",
                                      "assist_prompt": "SECRET-3"})
    _wait(job)
    jobs._save_record(job)
    text = open(_record(out), encoding="utf-8").read()
    assert text and not any(f"SECRET-{n}" in text for n in (1, 2, 3))
    assert "gemini_api_key" not in text and "assist_prompt" not in text


def test_resume_refuses_a_running_batch_and_a_missing_record(tmp_path):
    service.approve_root(str(tmp_path))
    try:
        try:
            jobs.resume(str(tmp_path / "none"))
            raise AssertionError("expected FileNotFoundError")
        except FileNotFoundError:
            pass
        src = _photos(tmp_path)
        out = str(tmp_path / "AutoEdit Exports" / "held")
        jobs._JOBS["held"] = jobs.Job(id="held", out_dir=out, opts={}, items=[], status="paused", created=time.time())
        _write(out, 1, set())
        rec = json.load(open(_record(out)))
        rec["request"] = {"input_dir": src, "files": [os.path.join(src, "a.jpg")], "opts": OPTS,
                          "photo_edits": None, "photo_marks": None, "photo_hide": None, "photo_options": None}
        json.dump(rec, open(_record(out), "w"))
        try:
            jobs.resume(out)
            raise AssertionError("expected ValueError")
        except ValueError as e:
            assert "still running" in str(e)
        assert jobs.unfinished(str(tmp_path)) == []           # not offered while a batch runs into it
        jobs._JOBS.pop("held")
        assert [b["out_dir"] for b in jobs.unfinished(str(tmp_path))] == [out]
    finally:
        jobs._JOBS.pop("held", None)
        service._ALLOWED_ROOTS.clear()


def test_finish_it_through_another_spelling_keeps_the_export(tmp_path):
    # the folder chosen again is a link to the one the batch ran in, and two sources share a stem
    real = tmp_path / "real"
    real.mkdir()
    pixels = np.full((48, 64, 3), 120, np.uint8)
    Image.fromarray(pixels).save(real / "IMG.jpg", quality=95)
    Image.fromarray(pixels).save(real / "IMG.png")
    alias = tmp_path / "alias"
    alias.symlink_to(real, target_is_directory=True)
    service.approve_root(str(tmp_path))
    try:
        job = _wait(jobs.start(str(alias), None, str(alias / "AutoEdit Exports"), OPTS))
        assert job.status == "done"
        outs = [i.out for i in job.items]
        stamp = os.stat(outs[0]).st_mtime_ns
        for n, item in enumerate(job.items):
            item.status, item.out = ("finished", outs[0]) if n == 0 else ("waiting", None)
        jobs._save_record(job)
        os.remove(outs[1])
        again = _wait(jobs.resume(str(real / "AutoEdit Exports")))
        assert again.status == "done"
        assert len({os.path.realpath(i.out) for i in again.items}) == 2      # not both IMG.jpg
        assert os.stat(outs[0]).st_mtime_ns == stamp                         # the kept export is not written again
    finally:
        service._ALLOWED_ROOTS.clear()


def test_a_record_cannot_turn_on_the_cloud(tmp_path):
    service.approve_root(str(tmp_path))
    try:
        _, out, job = _run(tmp_path)
        for item in job.items:
            item.status, item.out = "waiting", None
        job.request["opts"].update(allow_cloud=True, decider="llm", api_key="SECRET", ai_edit={"style": "x"})
        jobs._save_record(job)                                # what a crafted record could ask for
        again = _wait(jobs.resume(out))
        assert again.status == "done" and again.request is not None
        assert not again.opts.get("allow_cloud") and again.opts.get("decider") != "llm"
        assert not any(k in again.request["opts"] for k in ("allow_cloud", "decider", "api_key", "ai_edit"))
    finally:
        service._ALLOWED_ROOTS.clear()


def test_batch_routes(tmp_path):
    try:
        from fastapi.testclient import TestClient
    except Exception:
        return
    from autoedit import paths
    from autoedit.web import app as webapp

    client = TestClient(webapp.create_app(paths.configs_dir(), local_only=True), base_url="http://localhost")
    service._ALLOWED_ROOTS.clear()
    os.environ.pop("AUTOEDIT_ALLOW_ANY_PATH", None)
    folder = tmp_path / "shoot"
    out = folder / "AutoEdit Exports" / "Automatic 1"
    _write(str(out), 5, {"a"})
    r = client.get("/api/v1/batches", params={"dir": str(folder)})
    assert r.status_code == 403 and r.json()["code"] == "forbidden"
    service.approve_root(str(tmp_path))
    r = client.get("/api/v1/batches", params={"dir": str(folder)})
    assert r.status_code == 200 and r.json()["batches"][0]["out_dir"] == str(out)
    r = client.post("/api/v1/batches/resume", json={"out_dir": str(tmp_path / "nothing")})
    assert r.status_code == 404 and r.json()["code"] == "not_found"
    r = client.post("/api/v1/batches/forget", json={"out_dir": str(out)})
    assert r.status_code == 200 and r.json() == {"ok": True}
    assert client.get("/api/v1/batches", params={"dir": str(folder)}).json() == {"batches": []}
