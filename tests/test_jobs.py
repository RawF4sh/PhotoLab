"""Background batch jobs — threaded per-photo runner with live status (stub backend)."""

import os
import time

import numpy as np
from PIL import Image as PILImage

from autoedit.web import jobs


def _img(p):
    a = np.zeros((48, 48, 3), np.uint8)
    a[:24] = [100, 140, 200]   # sky-ish top → stub detects sky → landscape scene
    a[24:] = [90, 110, 80]
    PILImage.fromarray(a, "RGB").save(str(p))


def _wait(job, timeout=20):
    t0 = time.time()
    while job.status not in ("done", "cancelled", "error") and time.time() - t0 < timeout:
        time.sleep(0.05)
    return job


def test_job_runs_to_done_and_writes_outputs(tmp_path):
    d = tmp_path / "in"; d.mkdir()
    for n in ("a.jpg", "b.jpg"):
        _img(d / n)
    out = tmp_path / "out"
    job = jobs.start(str(d), None, str(out), {"backend": "stub", "style": "natural"})
    _wait(job)
    snap = jobs.snapshot(job)
    assert snap["status"] == "done"
    assert snap["total"] == 2 and snap["processed"] == 2 and snap["failed"] == 0
    assert snap["done"] + snap["review"] == 2
    for it in snap["items"]:                         # outputs written + recorded
        assert it["out"] and os.path.exists(it["out"])
        assert PILImage.open(it["out"]).info.get("icc_profile")      # F1: sRGB profile embedded
    assert os.path.isdir(str(out))


def test_folder_job_keeps_a_same_stem_photo_export(tmp_path):
    import json
    from pathlib import Path
    from autoedit.web import service

    # Stand in for a RAW and its companion without needing a camera decoder in CI.
    jpg, other = tmp_path / "frame.jpg", tmp_path / "frame.png"
    _img(jpg)
    _img(other)
    out = tmp_path / "out"
    opts = {"backend": "stub"}
    first = service.run_one(str(jpg), str(out), opts)
    original = {Path(first[key]): Path(first[key]).read_bytes() for key in ("image_out", "sidecar")}

    def edit(*files):
        job = _wait(jobs.start(str(tmp_path), [str(f) for f in files], str(out), opts))
        assert job.status == "done" and not jobs.snapshot(job)["failed"], jobs.snapshot(job)
        return [Path(item.out).name for item in job.items]

    assert edit(other) == ["frame-2.jpg"]
    assert all(path.read_bytes() == data for path, data in original.items())
    assert json.loads((out / "frame-2.autoedit.json").read_text())["image"] == other.name
    # The first item skips the JPEG's name. The JPEG can still reuse it later in the same run.
    assert edit(other, jpg) == ["frame-2.jpg", "frame.jpg"]
    assert json.loads((out / "frame.autoedit.json").read_text())["image"] == jpg.name


def test_job_respects_output_format(tmp_path):
    d = tmp_path / "in"; d.mkdir()
    _img(d / "a.jpg")
    out = tmp_path / "out"
    job = jobs.start(str(d), None, str(out), {"backend": "stub", "out_format": "tiff"})
    _wait(job)
    snap = jobs.snapshot(job)

    assert snap["status"] == "done"
    assert snap["items"][0]["out"].endswith(".tif")
    assert os.path.exists(snap["items"][0]["out"])


def test_job_isolates_a_bad_image(tmp_path):
    d = tmp_path / "in"; d.mkdir()
    _img(d / "good.jpg")
    (d / "bad.jpg").write_bytes(b"not an image")    # supported extension, undecodable
    job = jobs.start(str(d), None, str(tmp_path / "o"), {"backend": "stub"})
    _wait(job)
    snap = jobs.snapshot(job)
    assert snap["status"] == "done" and snap["total"] == 2
    assert snap["failed"] == 1                       # bad.jpg fails, good.jpg succeeds
    assert any(i["status"] == "failed" and i["error"] for i in snap["items"])


def test_start_on_empty_dir_raises(tmp_path):
    import pytest

    d = tmp_path / "empty"; d.mkdir()
    with pytest.raises(ValueError):                  # was a silent 0-item "done"
        jobs.start(str(d), None, str(tmp_path / "o"), {"backend": "stub"})


def test_explicit_empty_selection_does_not_process_the_folder(tmp_path):
    import pytest

    d = tmp_path / "in"; d.mkdir()
    _img(d / "a.jpg")
    out = tmp_path / "out"
    with pytest.raises(ValueError):
        jobs.start(str(d), [], str(out), {"backend": "stub"})
    assert not out.exists()


def test_control_is_noop_on_finished_job(tmp_path):
    d = tmp_path / "in"; d.mkdir()
    _img(d / "a.jpg")
    job = jobs.start(str(d), None, str(tmp_path / "o"), {"backend": "stub"})
    _wait(job)
    assert job.status == "done"
    jobs.control(job, "pause")                       # must not resurrect a finished batch
    assert job.status == "done"
    jobs.control(job, "resume")
    assert job.status == "done"


def test_registry_prunes_terminal_jobs(tmp_path):
    d = tmp_path / "in"; d.mkdir()
    _img(d / "a.jpg")
    saved = dict(jobs._JOBS)
    try:
        jobs._JOBS.clear()
        for _ in range(jobs._JOB_CAP + 5):
            _wait(jobs.start(str(d), None, str(tmp_path / "o"), {"backend": "stub"}))
        assert len(jobs._JOBS) <= jobs._JOB_CAP      # oldest terminal jobs evicted
    finally:
        jobs._JOBS.clear()
        jobs._JOBS.update(saved)


def test_saved_auto_scene_reaches_batch_and_legacy_simple_is_preserved(tmp_path):
    import json
    from pathlib import Path
    from autoedit.web import service

    service.approve_root(str(tmp_path))
    files = []
    for index in range(3):
        path = tmp_path / f"frame{index}.jpg"
        _img(path)
        files.append(str(path))
    job = jobs.start(str(tmp_path), files, str(tmp_path / "result"), {"backend": "stub", "style": "standard"},
                     photo_options={files[0]: {"style": "auto", "scene": "mist"},
                                    files[1]: {"style": "auto", "scene": "mist"}})
    _wait(job)
    assert all(i.status in ("finished", "review") for i in job.items), jobs.snapshot(job)
    output = [json.loads(Path(i.out).with_suffix(".autoedit.json").read_text()) for i in job.items]
    assert all(r["scene"] == "mist" and r["audit"]["auto"]["fallback"] for r in output[:2])
    assert "auto" not in output[2]["audit"]
    assert service.make_cfg({"style": "auto", "auto_unreleased": True}).auto_unreleased is False


def test_grouped_auto_receipt_replays_on_preview_single_export_and_mixed_jobs(tmp_path):
    import json
    import shutil
    from pathlib import Path
    from autoedit.paths import config_path
    from autoedit.web import service

    cfgdir = tmp_path / "configs"
    shutil.copytree(Path(config_path("auto.toml")).parent, cfgdir)
    auto = cfgdir / "auto.toml"
    auto.write_text(auto.read_text().replace("[scene.daylight]\nreleased = false", "[scene.daylight]\nreleased = true"))
    files = []
    for i in range(3):
        src = tmp_path / f"{i}.png"
        lum = np.linspace(.11,.42,120,dtype=np.float32)[None,:,None]
        pixels = np.zeros((80,120,3),dtype=np.float32) + lum + i*.015
        PILImage.fromarray((pixels * 255).astype(np.uint8)).save(src)
        files.append(str(src))
    service.approve_root(str(tmp_path))
    opts = {"style":"standard", "backend":"stub", "out_format":"png"}
    chosen = {"style":"auto", "scene":"daylight"}
    result = _wait(jobs.start(str(tmp_path), files, str(tmp_path/"out"), opts, str(cfgdir),
                              photo_options={p:chosen for p in files[:2]}))
    rows = jobs.snapshot(result)["items"]
    assert all(row["out"] for row in rows) and "auto_shoot" not in rows[-1]
    assert rows[0]["auto_shoot"]["median"] == rows[1]["auto_shoot"]["median"]
    saved = {**opts, **chosen, "photo_base":{"auto_shoot":rows[0]["auto_shoot"]}}
    preview = service.preview(files[0], saved, str(cfgdir))["result"]
    original = json.loads(Path(rows[0]["out"]).with_suffix(".autoedit.json").read_text())
    assert preview["audit"]["auto"]["shoot"] == original["audit"]["auto"]["shoot"]
    assert preview["global_settings"] == original["global_settings"]
    native = service._edit(files[0], saved, str(cfgdir), None, native=True)
    assert native["result"].global_settings == original["global_settings"]
    variant = service.make_variants(files[0], {**saved, "variants":[{"name":"Current"}]}, str(cfgdir),
                                    with_images=True)["variants"][0]
    assert variant["after"] == service._img_b64(native["out"], 1100, fmt="jpeg", quality=88)
    single = service.run_one(files[0], str(tmp_path/"one"), saved, str(cfgdir))
    assert Path(single["image_out"]).read_bytes() == Path(rows[0]["out"]).read_bytes()
    fallback = service.preview(files[0], {**saved,"scene":"mist"}, str(cfgdir))["result"]["audit"]["auto"]
    assert not fallback.get("shoot") and fallback["target"] is None


def test_group_receipts_validate_and_match_only_the_effective_settings():
    import pytest
    from autoedit.contract import RunConfig
    from autoedit.web import photo_base
    receipt = {"scene":"mist","median":{"global":{"temp":2}}, "scene_override":None,
               "intensity":1.0,"exposure_bias":.2,"batch_group":"g2"}
    base = photo_base.check({"auto_shoot":receipt})
    assert photo_base.render_args(base, RunConfig(style="auto"))["exposure_bias"] == .2
    for cfg in (RunConfig(style="standard"), RunConfig(style="auto",scene="daylight"), RunConfig(style="auto",intensity=.3)):
        args = photo_base.render_args(base,cfg)
        assert "auto_shoot" not in args and args["exposure_bias"] == 0
    for invalid in ({**receipt,"median":{"sky":{"exposure":float("nan")}}}, {**receipt,"scene":[]},
                    {**receipt,"median":{"sky":{"unknown":0}}}):
        with pytest.raises(ValueError):
            photo_base.check({"auto_shoot":invalid})


def test_a_batch_reports_each_scene_and_how_sure_auto_was(tmp_path):
    import json
    from pathlib import Path
    from autoedit.web import service

    service.approve_root(str(tmp_path))
    files = []
    for index in range(4):
        path = tmp_path / f"frame{index}.jpg"
        _img(path)
        files.append(str(path))
    chosen = {files[0]: {"scene": "sunset"}, files[1]: {"scene": "people"}}
    job = _wait(jobs.start(str(tmp_path), files, str(tmp_path / "auto"), {"backend": "stub", "style": "auto"},
                           photo_options=chosen))
    items = jobs.snapshot(job)["items"]
    assert all(i["status"] in ("finished", "review") for i in items), items
    assert [(i["scene"], i["scene_how"]) for i in items] == [
        ("sunset", "user"), ("people", "user"), ("landscape", "broader"), ("landscape", "broader")]
    assert all(i["auto_simple"] is True for i in items)        # no scene is released: Simple made each edit
    for item in items:                                         # the item says what the sidecar holds
        sidecar = json.loads(Path(item["out"]).with_suffix(".autoedit.json").read_text())
        assert sidecar["scene"] == item["scene"]
        audit = sidecar["audit"]
        assert jobs.scene_how(audit["auto"], audit["run_config"].get("scene")) == item["scene_how"]
        assert bool(audit["auto"]["fallback"]) == item["auto_simple"]
        assert audit["run_config"].get("scene") == chosen.get(item["src"], {}).get("scene")
    # Simple: a scene set by hand still reaches the sidecar; nothing is said about Auto.
    job = _wait(jobs.start(str(tmp_path), files, str(tmp_path / "simple"), {"backend": "stub", "style": "standard"},
                           photo_options={files[0]: {"scene": "people"}}))
    items = jobs.snapshot(job)["items"]
    assert [(i["scene"], i["scene_how"]) for i in items[:2]] == [("people", "user"), ("landscape", "")]
    assert all("auto_simple" not in i for i in items)
    sidecar = json.loads(Path(items[0]["out"]).with_suffix(".autoedit.json").read_text())
    assert sidecar["scene"] == "people" and "auto" not in sidecar["audit"]
    # One photo saved from Photo editor answers with the same three fields.
    saved = service.run_one(files[2], str(tmp_path / "one"), {"backend": "stub", "style": "auto", "scene": "mist"})
    assert (saved["scene"], saved["scene_how"], saved["auto_simple"]) == ("mist", "user", True)
    saved = service.run_one(files[2], str(tmp_path / "two"), {"backend": "stub"})
    assert (saved["scene"], saved["scene_how"]) == ("landscape", "") and "auto_simple" not in saved
    # A tile reads "set by you" only when the export answers with the scene that was set. So for every choice:
    for style in ({}, {"style": "auto"}):
        for scene in ("sunset", "twilight", "daylight", "mist", "landscape", "people", "other"):
            saved = service.run_one(files[3], str(tmp_path / "each"), {"backend": "stub", "scene": scene, **style})
            assert (saved["scene"], saved["scene_how"]) == (scene, "user"), (style, scene, saved["scene"])


def test_scene_how_reads_what_auto_select_writes():
    from autoedit.paths import config_path
    from autoedit.scene import Scene
    from autoedit.styles import AutoPhoto, load_auto, load_styles, style_for
    style = style_for("auto", load_styles(config_path("styles.toml")))
    cfg = load_auto(config_path("auto.toml"), style)

    def how(detected, shoot=None, chosen=None):
        choice = AutoPhoto.select(detected, style, cfg, 1.0, False, None, shoot)
        return jobs.scene_how(choice.audit(), chosen), choice

    sure = Scene("landscape", 0.8, "sunset", "gold light in the sky", True)
    guess = Scene("landscape", 0.6, "daylight", "daylight exposure or bright, well-defined highlights", False)
    lost = Scene("landscape", 0.48, "landscape", "no clear lighting signature; low confidence", False)
    assert how(sure)[0] == "direct"
    assert how(guess)[0] == "default"
    assert how(lost)[0] == "broader"
    assert how(Scene("people", 0.7))[0] == "" and how(Scene("other", 0.5))[0] == ""
    answer, choice = how(guess, {"scene": "mist", "median": {}})
    assert answer == "neighbours" and choice.scene == "mist"
    assert jobs._FROM_SHOOT in choice.reason                   # the words this module reads are the ones select writes
    # A shoot that agrees with the frame, or only carries the settings pull, changes nothing.
    assert how(guess, {"scene": "daylight", "median": {}})[0] == "default"
    assert how(sure, {"scene": "sunset", "median": {}})[0] == "direct"
    assert how(lost, {"scene": "landscape", "median": {}})[0] == "broader"
    # A scene set by hand wins, with or without Auto.
    assert how(guess, {"scene": "mist", "median": {}}, chosen="sunset")[0] == "user"
    assert jobs.scene_how(None, "people") == "user" and jobs.scene_how(None, None) == ""
    assert set(jobs.SCENE_HOW) == {"user", "direct", "default", "neighbours", "broader"}
