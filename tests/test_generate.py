"""F152 T3: the Gemini run, its tools and its picture route. A fake transport stands in for Google:
no network, no real key. Tests that need the real transfer skip without OpenCV."""

import base64
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import time

import numpy as np
import pytest
from PIL import Image, ImageDraw

from autoedit import paths, transfer
from autoedit.decide import gemini_image
from autoedit.decide.gemini import Unavailable
from autoedit.decide.gemini_image import Count, GeminiImage
from autoedit.web import generate, service, tools_jobs

KEY = "test-session-key-9f3a"
PROMPT = "Make the sky deeper, warm the foreground and keep the skin natural"


def _photo(folder, name="shot.jpg", size=(1500, 1000), gps=True, seed=7):
    """A textured synthetic photo (the registration needs something to hold on to)."""
    rng = np.random.default_rng(seed)
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    base = np.stack([90 + 80 * xx / w, 110 + 60 * yy / h, 140 - 50 * xx / w], -1)
    layers = [np.asarray(Image.fromarray(rng.integers(0, 255, (n, int(n * 1.5), 3), dtype=np.uint8))
                         .resize((w, h), Image.BICUBIC), np.float32) for n in (8, 30, 120)]
    img = Image.fromarray(np.clip(0.5 * base + 0.25 * layers[0] + 0.15 * layers[1] + 0.1 * layers[2], 0, 255).astype(np.uint8))
    draw = ImageDraw.Draw(img)
    for _ in range(25):
        x, y = int(rng.integers(0, w - 80)), int(rng.integers(0, h - 80))
        draw.rectangle((x, y, x + int(rng.integers(20, 160)), y + int(rng.integers(20, 120))),
                       outline=tuple(int(c) for c in rng.integers(0, 255, 3)), width=3)
    exif = Image.Exif()
    exif[0x010F] = "TestMaker"
    if gps:
        ifd = exif.get_ifd(0x8825)
        ifd[1], ifd[2], ifd[3], ifd[4] = "N", (46.0, 30.0, 0.0), "E", (11.0, 40.0, 0.0)
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, name)
    img.save(path, quality=93, exif=exif)
    if gps:
        with Image.open(path) as check:
            assert check.getexif().get_ifd(0x8825), "the test photo must carry GPS"
    return path


class Fake:
    """Answers like Gemini would: the picture it was sent, a little brighter and warmer, about 2048 px."""

    def __init__(self, unrelated=False, error=None):
        self.unrelated, self.error, self.calls, self.sent = unrelated, error, 0, b""

    def __call__(self, body, key):
        self.calls += 1
        if self.error:
            raise self.error
        self.sent = base64.b64decode(json.loads(body)["input"][1]["data"])
        with Image.open(io.BytesIO(self.sent)) as im:
            rgb = np.asarray(im.convert("RGB"), np.float32)
        if self.unrelated:
            out = np.random.default_rng(99).integers(0, 255, (1365, 2048, 3), dtype=np.uint8)
        else:
            out = np.clip(rgb * 1.08 + np.array([7, 2, -6], np.float32), 0, 255).astype(np.uint8)
        img = Image.fromarray(out)
        if not self.unrelated:
            scale = 2048 / max(img.size)
            img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=92)
        block = {"type": "image", "mime_type": "image/jpeg", "data": base64.b64encode(buf.getvalue()).decode()}
        return json.dumps({"status": "completed", "steps": [{"type": "model_output", "content": [block]}],
                           "usage": {"total_tokens": 7}}).encode()


class Never:
    calls = 0

    def __call__(self, body, key):
        raise AssertionError("the transport must not be called")


@contextlib.contextmanager
def _client(transport, count=None):
    """A fresh client in place of the process one; the real one comes back afterwards."""
    saved = generate._CLIENT
    generate._CLIENT = GeminiImage(count, transport)
    try:
        yield generate._CLIENT
    finally:
        generate._CLIENT = saved


@contextlib.contextmanager
def _patched(obj, name, value):
    saved = getattr(obj, name)
    setattr(obj, name, value)
    try:
        yield
    finally:
        setattr(obj, name, saved)


def _refusing_transfer(*a, **k):
    raise ValueError("scenes do not match")


def _body(photo, **kw):
    b = {"file": str(photo), "backend": "stub", "prompt": PROMPT, "gemini_api_key": KEY, "allow_generate": True}
    b.update(kw)
    return b


def _go(name, body):
    """Start a tool the way the route does and wait for its job."""
    job = tools_jobs.start(name, body, paths.configs_dir(), None)
    for _ in range(3000):
        if job.status != "running":
            return job
        time.sleep(0.05)
    raise AssertionError("tool job did not finish")


def _result(name, body):
    job = _go(name, body)
    assert job.status == "done", job.error
    return job.result


def _web():
    try:
        from fastapi.testclient import TestClient
    except Exception:
        return None
    from autoedit.web import app as webapp

    return TestClient(webapp.create_app(paths.configs_dir(), local_only=True), base_url="http://localhost")


def _tree(folder):
    return sorted(os.path.join(d, f) for d, _, fs in os.walk(folder) for f in fs)


def _session_files():
    return [p for p in _tree(generate._root())]


def _approve(tmp_path):
    service.approve_root(str(tmp_path))


def _fast_run(tmp_path, size=(1500, 1000), gps=True):
    """A run whose transfer is refused at once: the real render and the real client, no OpenCV needed."""
    _approve(tmp_path)
    photo = _photo(str(tmp_path / "photos"), size=size, gps=gps)
    fake = Fake()
    with _client(fake), _patched(transfer, "available", lambda: True), _patched(transfer, "run", _refusing_transfer):
        result = _result("generate", _body(photo))
    return photo, fake, result


# ── the run ──
def test_a_full_run_with_the_fake_provider(tmp_path):
    pytest.importorskip("cv2")
    _approve(tmp_path)
    photo = _photo(str(tmp_path / "photos"))
    folder = os.path.dirname(photo)
    before, listing = open(photo, "rb").read(), os.listdir(folder)
    fake = Fake()
    start = time.perf_counter()
    with _client(fake) as client:
        r = _result("generate", _body(photo))
        calls = client.count.status()["calls"]
    print(f"  (a full fake run took {time.perf_counter() - start:.1f} s)")
    assert fake.calls == 1 and calls == 1 and r["count"]["calls"] == 1
    assert r["status"] == "ok" and r["transfer"]["status"] == "ok", r
    assert r["pictures"] == ["source", "generated", "transferred"]
    assert r["source_size"] == [1500, 1000] and r["generated_size"] == [2048, 1365]
    assert r["generated_details"] is True and r["model"] == gemini_image.MODEL
    web = _web()
    if web is not None:
        for kind in r["pictures"]:
            got = web.get(f"/api/v1/generate/{r['id']}/{kind}")
            assert got.status_code == 200 and got.headers["cache-control"] == "no-store", kind
            assert got.headers["content-type"] in ("image/png", "image/jpeg")
        transferred = Image.open(io.BytesIO(web.get(f"/api/v1/generate/{r['id']}/transferred").content))
        assert list(transferred.size) == r["source_size"]
    with Image.open(generate.picture(r["id"], "transferred")[0]) as t:
        assert list(t.size) == r["source_size"]
    assert open(photo, "rb").read() == before and os.listdir(folder) == listing
    assert os.path.commonpath([generate._root(), generate._RUNS[r["id"]]["dir"]]) == generate._root()


def test_the_copy_that_is_sent_is_reduced_and_carries_no_metadata(tmp_path):
    photo, fake, r = _fast_run(tmp_path, size=(3000, 2000))
    assert r["status"] == "ok" and r["source_size"] == [3000, 2000] and fake.calls == 1
    with Image.open(io.BytesIO(fake.sent)) as sent:
        assert sent.format == "JPEG" and sent.mode == "RGB" and max(sent.size) == 2560 and sent.size == (2560, 1707)
        assert not sent.getexif() and "exif" not in sent.info and "icc_profile" not in sent.info
    for marker in (b"Exif", b"GPS", b"TestMaker", b"http://ns.adobe.com", b"ICC_PROFILE"):
        assert marker not in fake.sent, marker
    # the reduction itself, from a picture that carries every kind of metadata
    rich = str(tmp_path / "rich.png")
    exif = Image.Exif()
    exif[0x010F] = "TestMaker"
    exif.get_ifd(0x8825)[1] = "N"
    from autoedit.imageio import srgb_profile
    Image.new("RGB", (3200, 100), (200, 10, 10)).save(rich, exif=exif, icc_profile=srgb_profile())
    data = generate._copy_to_send(rich)
    with Image.open(io.BytesIO(data)) as small:
        assert small.format == "JPEG" and small.size == (2560, 80) and not small.getexif() and "icc_profile" not in small.info
    assert b"Exif" not in data and b"GPS" not in data and b"ICC_PROFILE" not in data
    small_photo = _photo(str(tmp_path / "small"), size=(640, 480))
    with Image.open(small_photo):
        pass
    with Image.open(io.BytesIO(generate._copy_to_send(small_photo))) as kept:
        assert kept.size == (640, 480)           # never enlarged


def test_each_refusal_sends_nothing(tmp_path):
    _approve(tmp_path)
    photo = _photo(str(tmp_path / "photos"))
    folder_before = _tree(os.path.dirname(photo))
    saved_env, saved_any = os.environ.get("GEMINI_API_KEY"), os.environ.get("AUTOEDIT_ALLOW_ANY_PATH")
    os.environ["GEMINI_API_KEY"] = "env-key-must-not-be-used-1"
    try:
        spent = Count(1)
        spent.calls = 1
        cases = [("consent", _body(photo, allow_generate=False), None), ("consent", _body(photo, allow_generate="yes"), None),
                 # the tick for Ask Gemini's 512-pixel preview never stands in for this one
                 ("consent", {k: v for k, v in _body(photo, allow_cloud=True).items() if k != "allow_generate"}, None),
                 ("missing_key", {k: v for k, v in _body(photo).items() if k != "gemini_api_key"}, None),   # GEMINI_API_KEY is set
                 ("missing_key", _body(photo, gemini_api_key=""), None), ("missing_key", _body(photo, gemini_api_key=12345), None),
                 ("missing_key", _body(photo, gemini_api_key="has a space"), None),
                 ("missing_key", _body(photo, gemini_api_key="k" * 513), None),
                 ("invalid_prompt", _body(photo, prompt=""), None), ("invalid_prompt", _body(photo, prompt="   \n"), None),
                 ("invalid_prompt", {k: v for k, v in _body(photo).items() if k != "prompt"}, None),
                 ("invalid_prompt", _body(photo, prompt="x" * (gemini_image.MAX_PROMPT + 1)), None),
                 ("budget", _body(photo), spent)]
        for reason, body, count in cases:
            with _client(Never(), count) as client, _patched(transfer, "available", lambda: True):
                r = _result("generate", body)
                assert r["status"] == "unavailable" and r["reason"] == reason, (reason, r)
                assert r["message"] and r["count"] == client.count.status()
                assert "Nothing was sent" in r["message"] or reason == "consent"
        with _client(Never()) as client, _patched(transfer, "available", lambda: False):
            r = _result("generate", _body(photo))
            assert r["reason"] == "opencv" and "OpenCV" in r["message"] and "Nothing was sent" in r["message"]
            assert client.count.status()["calls"] == 0
            r = _result("generate", _body(photo, allow_generate=False))     # the OpenCV answer comes first
            assert r["reason"] == "opencv"
        # the photo must be in an approved folder, before anything else
        os.environ.pop("AUTOEDIT_ALLOW_ANY_PATH", None)
        outside = os.path.join(tempfile.gettempdir(), "autoedit-not-approved", "x.jpg")
        with _client(Never()):
            with pytest.raises(PermissionError):
                tools_jobs.start("generate", _body(outside), paths.configs_dir(), None)
    finally:
        for name, value in (("GEMINI_API_KEY", saved_env), ("AUTOEDIT_ALLOW_ANY_PATH", saved_any)):
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
    assert _tree(os.path.dirname(photo)) == folder_before


def test_a_provider_failure_is_an_answer_and_keeps_the_count(tmp_path):
    _approve(tmp_path)
    photo = _photo(str(tmp_path / "photos"))
    error = Unavailable("timeout", "The connection to Gemini was interrupted or timed out.")
    folders, runs = set(os.listdir(generate._root())), set(generate._RUNS)
    fake = Fake(error=error)
    with _client(fake) as client, _patched(transfer, "available", lambda: True):
        r = _result("generate", _body(photo))
        assert r["status"] == "unavailable" and r["reason"] == "timeout" and r["message"] == str(error)
        assert fake.calls == 1 and r["count"]["calls"] == 1 == client.count.status()["calls"]
    assert set(os.listdir(generate._root())) == folders and set(generate._RUNS) == runs      # nothing was kept


def test_a_transfer_that_refuses_keeps_the_generated_picture(tmp_path):
    pytest.importorskip("cv2")
    _approve(tmp_path)
    photo = _photo(str(tmp_path / "photos"))
    with _client(Fake(unrelated=True)):
        r = _result("generate", _body(photo))
    assert r["status"] == "ok" and r["transfer"]["status"] == "refused" and r["transfer"]["message"], r
    assert r["pictures"] == ["source", "generated"]
    assert generate.picture(r["id"], "generated") and generate.picture(r["id"], "transferred") is None
    web = _web()
    if web is not None:
        assert web.get(f"/api/v1/generate/{r['id']}/generated").status_code == 200
        assert web.get(f"/api/v1/generate/{r['id']}/transferred").status_code == 404


def test_a_failing_transfer_is_also_kept_apart_from_the_generated_picture(tmp_path):
    def broken(*a, **k):
        raise RuntimeError("secret detail that must not be shown " + KEY)

    _approve(tmp_path)
    photo = _photo(str(tmp_path / "photos"))
    with _client(Fake()), _patched(transfer, "available", lambda: True), _patched(transfer, "run", broken):
        r = _result("generate", _body(photo))
    assert r["status"] == "ok" and r["transfer"]["status"] == "refused" and "secret" not in json.dumps(r) and KEY not in json.dumps(r)
    assert r["pictures"] == ["source", "generated"]


def test_redoing_the_transfer_sends_nothing_and_leaves_the_count(tmp_path):
    pytest.importorskip("cv2")
    _approve(tmp_path)
    photo = _photo(str(tmp_path / "photos"))
    fake = Fake()
    with _client(fake) as client:
        first = _result("generate", _body(photo))
        assert first["transfer"]["status"] == "ok" and first["generated_details"] is True
        again = _result("generate_transfer", {"id": first["id"], "generated_details": False})
        assert fake.calls == 1 and client.count.status()["calls"] == 1 and again["count"]["calls"] == 1
        assert again["status"] == "ok" and again["transfer"]["status"] == "ok" and again["generated_details"] is False
        assert again["pictures"] == ["source", "generated", "transferred"]
        with Image.open(generate.picture(first["id"], "transferred")[0]) as t:
            assert list(t.size) == first["source_size"]
        job = _go("generate_transfer", {"id": "0123456789abcdef"})            # an unknown run
        assert job.status == "error" and "no longer available" in job.error
        job = _go("generate_transfer", {"id": first["id"], "generated_details": "no"})
        assert job.status == "error"
        assert fake.calls == 1 and client.count.status()["calls"] == 1


# ── save ──
def test_save_writes_new_files_and_never_overwrites(tmp_path):
    photo, fake, r = _fast_run(tmp_path)
    # a transfer file is needed for "transferred": the run above refused, so there is none
    job = _go("generate_save", {"id": r["id"], "kind": "transferred", "out_dir": str(tmp_path / "exports")})
    assert job.status == "error" and "no full-size transfer" in job.error and not os.path.exists(tmp_path / "exports" / "shot-gemini.jpg")
    # give the run a transferred picture of its own, as a finished transfer leaves it
    run = generate._RUNS[r["id"]]
    mine = os.path.join(run["dir"], "transferred.jpg")
    Image.new("RGB", (30, 20), (1, 2, 3)).save(mine)
    run["files"]["transferred"] = mine
    out = str(tmp_path / "exports" / "new")                          # missing: created
    a = _result("generate_save", {"id": r["id"], "kind": "transferred", "out_dir": out})["path"]
    b = _result("generate_save", {"id": r["id"], "kind": "transferred", "out_dir": out})["path"]
    c = _result("generate_save", {"id": r["id"], "kind": "transferred", "out_dir": out})["path"]
    assert [os.path.basename(x) for x in (a, b, c)] == ["shot-gemini.jpg", "shot-gemini-2.jpg", "shot-gemini-3.jpg"]
    assert open(a, "rb").read() == open(mine, "rb").read()
    d = _result("generate_save", {"id": r["id"], "kind": "generated", "out_dir": out})["path"]
    assert os.path.basename(d) == "shot-gemini-direct.jpg"
    assert open(d, "rb").read() == open(generate.picture(r["id"], "generated")[0], "rb").read()
    assert os.path.basename(_result("generate_save", {"id": r["id"], "kind": "generated", "out_dir": out})["path"]) == "shot-gemini-direct-2.jpg"
    # a file that is already there is left alone
    theirs = os.path.join(out, "shot-gemini-4.jpg")
    with open(theirs, "wb") as fh:
        fh.write(b"mine")
    e = _result("generate_save", {"id": r["id"], "kind": "transferred", "out_dir": out})["path"]
    assert os.path.basename(e) == "shot-gemini-5.jpg"
    assert open(theirs, "rb").read() == b"mine"
    for bad in ({"kind": "source"}, {"kind": "other"}, {"id": "../x"}):
        job = _go("generate_save", {"id": r["id"], "kind": "generated", "out_dir": out, **bad})
        assert job.status == "error", bad
    # nothing was written beside the photo
    assert os.listdir(os.path.dirname(photo)) == ["shot.jpg"]


def test_save_refuses_a_folder_that_is_not_approved(tmp_path):
    photo, fake, r = _fast_run(tmp_path)
    saved_any = os.environ.pop("AUTOEDIT_ALLOW_ANY_PATH", None)
    outside = os.path.join(tempfile.gettempdir(), "autoedit-not-approved-save")
    try:
        with pytest.raises(PermissionError):
            tools_jobs.start("generate_save", {"id": r["id"], "kind": "generated", "out_dir": outside}, paths.configs_dir(), None)
        with pytest.raises(PermissionError):                       # the runner checks too
            generate.save({"id": r["id"], "kind": "generated", "out_dir": outside}, None, None, print)
        web = _web()
        if web is not None:
            got = web.post("/api/v1/tools/generate_save", json={"id": r["id"], "kind": "generated", "out_dir": outside})
            assert got.status_code == 403
    finally:
        if saved_any is not None:
            os.environ["AUTOEDIT_ALLOW_ANY_PATH"] = saved_any
    assert not os.path.exists(outside)


# ── what must not leak, and the picture route ──
def test_the_key_and_the_prompt_appear_nowhere(tmp_path):
    photo, fake, r = _fast_run(tmp_path)
    with _client(Fake(error=Unavailable("provider", "Gemini API key invalid"))), _patched(transfer, "available", lambda: True):
        refused_job = _go("generate", _body(photo))
        # Still inside: without OpenCV (CI) the run would otherwise stop at "not available" before the render.
        missing_job = _go("generate", _body(str(tmp_path / "photos" / "missing.jpg")))     # the render fails
    assert missing_job.status == "error"
    jobs = [refused_job, missing_job] + [tools_jobs.get(j) for j in list(tools_jobs._JOBS) if tools_jobs.get(j).name.startswith("generate")]
    text = json.dumps(r) + "".join(json.dumps(tools_jobs.snapshot(j)) for j in jobs)
    assert "generate" in text and KEY not in text and PROMPT not in text and "Make the sky" not in text
    files = _session_files()
    assert files
    for path in files:
        data = open(path, "rb").read()
        assert KEY.encode() not in data and PROMPT.encode() not in data, path
    assert KEY not in json.dumps(generate.status({}, None, None, print))


def test_unknown_or_path_like_run_ids_are_404(tmp_path):
    photo, fake, r = _fast_run(tmp_path)
    web = _web()
    assert generate.picture("../x", "source") is None and generate.picture(r["id"], "../../x") is None
    assert generate.picture(r["id"], "source") and generate.picture(r["id"], "transferred") is None
    if web is None:
        return
    assert web.get(f"/api/v1/generate/{r['id']}/source").status_code == 200
    for url in ("/api/v1/generate/nope/source", "/api/v1/generate/0123456789abcdef/source", "/api/v1/generate/..%2Fx/source",
                "/api/v1/generate/%2e%2e/x/source", f"/api/v1/generate/{r['id']}/other", f"/api/v1/generate/{r['id']}/transferred",
                f"/api/v1/generate/{r['id'].upper()}/source"):
        got = web.get(url)
        assert got.status_code == 404, url
    assert web.get("/api/v1/generate/nope/source").json()["code"] == "not_found"


def test_only_twelve_runs_are_kept(tmp_path):
    generate._RUNS.clear()
    dirs = []
    for i in range(generate.MAX_RUNS + 2):
        d = os.path.join(generate._root(), f"{i:016x}")
        os.makedirs(d)
        with open(os.path.join(d, "x"), "wb") as fh:
            fh.write(b"x")
        dirs.append(d)
        generate._register(f"{i:016x}", {"dir": d, "files": {}})
    assert list(generate._RUNS) == [f"{i:016x}" for i in range(2, generate.MAX_RUNS + 2)]
    assert [os.path.exists(d) for d in dirs] == [False, False] + [True] * generate.MAX_RUNS
    generate._RUNS.clear()


def test_status_gives_a_photo_its_last_run_back(tmp_path):
    # A page that lost the answer (a reload, a dropped connection) must not have to pay again.
    photo, fake, result = _fast_run(tmp_path)
    other = _photo(str(tmp_path / "photos"), name="other.jpg")
    got = _result("generate_status", {"file": photo})
    assert got["last"] == {k: v for k, v in result.items() if k != "count"} and got["last"]["id"] == result["id"]
    assert "last" not in _result("generate_status", {"file": other}) and "last" not in _result("generate_status", {})
    assert fake.calls == 1 and KEY not in repr(got) and PROMPT not in repr(got)
    os.environ.pop("AUTOEDIT_ALLOW_ANY_PATH", None)
    with pytest.raises(PermissionError):        # a photo outside the approved folders is not answered for
        tools_jobs.start("generate_status", {"file": os.path.join(tempfile.gettempdir(), "autoedit-not-approved", "x.jpg")},
                         paths.configs_dir(), None)


def test_status_and_registration():
    got = _result("generate_status", {})
    assert got["available"] is transfer.available() and got["missing"] == ("" if got["available"] else "opencv")
    assert got["max_side"] == 2560 and got["model"] == gemini_image.MODEL and got["image_size"] == gemini_image.IMAGE_SIZE
    assert set(got["count"]) == {"calls", "remaining_calls", "max_calls"}
    with _patched(transfer, "available", lambda: False):
        assert _result("generate_status", {})["missing"] == "opencv"
    assert [tools_jobs.TOOLS[n][1] for n in ("generate", "generate_transfer", "generate_save", "generate_status")] == [True, True, False, False]


def test_the_run_imports_without_opencv_and_does_not_import_it_itself():
    # OpenCV hidden: the app and the run still import, and the transfer reports it missing. (With OpenCV
    # installed, autoedit.edit.filters imports it on its own, so the module cannot be tested by absence.)
    src = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(generate.__file__))))
    code = ("import sys; sys.modules['cv2'] = None\n"
            "import autoedit.web.app, autoedit.web.generate as g\n"
            "assert sys.modules['cv2'] is None and not g.transfer.available()\n"
            "import autoedit.decide.gemini_image, autoedit.transfer\n"
            "print('lazy ok')")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                         env={**os.environ, "PYTHONPATH": src})
    assert out.returncode == 0 and "lazy ok" in out.stdout, out.stderr
    own = subprocess.run([sys.executable, "-c", "import sys, autoedit.transfer, autoedit.decide.gemini_image; "
                          "assert 'cv2' not in sys.modules; print('ok')"], capture_output=True, text=True,
                         env={**os.environ, "PYTHONPATH": src})
    assert own.returncode == 0 and "ok" in own.stdout, own.stderr
