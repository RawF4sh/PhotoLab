"""F77: one render path for the evaluation tools. Tests 1 to 7 of docs/plans/F77."""

import importlib.util
import json
import os
import pathlib
import sys
from unittest.mock import patch

import numpy as np
from PIL import Image as PILImage

from autoedit import batch, calibrate, emit
from autoedit.contract import Geometry, RunConfig
from autoedit.pipeline import Pipeline

_BT = pathlib.Path(__file__).resolve().parent.parent / "scripts" / "blindtest.py"
_TR = pathlib.Path(__file__).resolve().parent.parent / "scripts" / "tone_report.py"


def _load(path, name):
    if str(path.parent) not in sys.path:
        sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _photo(path, tint=(60, 80, 120), size=(96, 128)):
    a = np.zeros(size + (3,), np.uint8)
    a[: size[0] // 2] = [60, 90, 140]
    a[size[0] // 2:] = tint
    a = np.clip(a + np.random.default_rng(3).integers(0, 20, a.shape), 0, 255).astype(np.uint8)
    PILImage.fromarray(a, "RGB").save(path, quality=95)


def _folder(tmp_path, n=1):
    src = tmp_path / "src"
    src.mkdir(exist_ok=True)
    for i in range(n):
        _photo(src / f"p{i}.jpg", tint=(40 + 10 * i, 70, 50))
    return src


def _stub(**kw):
    return RunConfig(backend="stub", **kw)


def _pixels(path):
    return np.array(PILImage.open(path).convert("RGB"))


def test_finish_args_names_the_geometry_and_the_grain():
    class Res:
        image = "a.jpg"
        geometry = None
        global_settings = {}
    assert emit.finish_args(Res, _stub()) == {"geometry": None, "grain": None}
    geo = Geometry(angle=1.0, line="horizon", w=0.9, h=0.9)
    Res.geometry, Res.global_settings = geo, {"grain": 40.0}
    got = emit.finish_args(Res, _stub(grain_size=2.0))
    assert got["geometry"] is geo and got["grain"] == emit.grain_args(Res, _stub(grain_size=2.0))
    assert got["grain"][0] == 40.0 and got["grain"][1] == 2.0


def test_write_outputs_writes_what_it_wrote_before(tmp_path):
    src = _folder(tmp_path)
    cfg = _stub(grain=50.0, quality=90)
    pipe = Pipeline.build(cfg)
    rgb, res = pipe.process_one(str(src / "p0.jpg"), do_apply=True)
    res.geometry = Geometry(angle=0.0, w=0.8, h=0.8, cx=0.5, cy=0.5)
    new = str(tmp_path / "new.jpg")
    emit.write_outputs(rgb, res, new, str(tmp_path / "new.json"), cfg, str(src / "p0.jpg"))
    old = str(tmp_path / "old.jpg")
    emit.write_image(rgb, old, cfg.out_format, cfg.quality, source=str(src / "p0.jpg"), metadata=cfg.metadata,
                     long_edge=cfg.out_long_edge, grain=emit.grain_args(res, cfg), geometry=res.geometry,
                     watermark=None)
    assert open(new, "rb").read() == open(old, "rb").read()
    assert json.load(open(tmp_path / "new.json"))["audit"]["source_sha256"]


class _Stand:
    """A pipeline stand-in: the real stub pipeline, with a geometry set on every result."""
    def __init__(self, cfg, geo):
        self.inner, self.cfg, self.geo = Pipeline.build(cfg), cfg, geo
        self.segmenter = self.inner.segmenter

    def process_one(self, *a, **k):
        rgb, res = self.inner.process_one(*a, **k)
        res.geometry = self.geo
        return rgb, res


def _render(bt, src, out, cfg, **kw):
    return bt.render(str(src), str(out), cfg, methods=("unedited", "autoedit"), max_px=4000,
                     quality=cfg.quality, metrics=False, **kw)


def _slot(out, method):
    rows = list(__import__("csv").DictReader(open(os.path.join(out, "manifest.csv"))))
    return next(os.path.join(out, r["photo"], f"slot{r['slot']}.jpg") for r in rows if r["method"] == method)


def test_a_blind_slot_is_what_a_run_exports(tmp_path):
    bt = _load(_BT, "blindtest")
    src = _folder(tmp_path)
    cfg = _stub(grain=60.0)
    _render(bt, src, tmp_path / "sheet", cfg)
    batch.run(cfg, str(src), str(tmp_path / "run"), consistent=False, workers=1)
    assert np.array_equal(_pixels(_slot(str(tmp_path / "sheet"), "autoedit")), _pixels(tmp_path / "run" / "p0.jpg"))
    # a result with a geometry: every slot of the photo has the cut's size (D2)
    geo = Geometry(angle=0.0, w=0.75, h=0.5, cx=0.5, cy=0.5, kept=0.375)
    _render(bt, src, tmp_path / "sheet2", cfg, pipelines={"autoedit": _Stand(cfg, geo)})
    a, u = (_pixels(_slot(str(tmp_path / "sheet2"), m)) for m in ("autoedit", "unedited"))
    assert a.shape == u.shape == (48, 96, 3)


def test_a_calibrate_slot_has_the_grain(tmp_path):
    from autoedit.imageio import save_image
    _folder(tmp_path, 3)
    real_cfg = calibrate._run_config
    seen = []
    real = emit.write_image

    def spy(rgb, path, *a, **k):
        seen.append((rgb, path, a, k))
        return real(rgb, path, *a, **k)
    with patch.object(calibrate, "_run_config", lambda *a, **k: real_cfg(*a, **k).model_copy(update={"grain": 80.0})), \
            patch.object(emit, "write_image", spy):
        calibrate.start(str(tmp_path / "src"), str(tmp_path / "calib"), count=1, backend="stub",
                        profile=str(tmp_path / "profile"))
    assert seen
    for rgb, path, a, k in seen:
        assert k["grain"] is not None
        plain, same = str(tmp_path / "plain.jpg"), str(tmp_path / "same.jpg")
        save_image(rgb, plain, "jpeg", 90)
        real(rgb, same, "jpeg", 90, **k)
        assert not np.array_equal(_pixels(path), _pixels(plain))
        assert np.array_equal(_pixels(path), _pixels(same))


def test_blindtest_takes_a_genre(tmp_path):
    bt = _load(_BT, "blindtest")
    name = "landscape"      # a packaged genre
    assert bt.make_config(backend="stub", genre=name).genre == name
    assert bt.make_config(backend="stub").genre is None
    seen = []
    argv = ["blindtest.py", str(tmp_path), str(tmp_path / "out"), "--backend", "stub", "--genre"]
    with patch.object(bt, "render", lambda corpus, out, cfg, **kw: seen.append(cfg.genre) or {"failed": 0, "photos": 1}), \
            patch.object(sys, "argv", argv + [name]):
        assert bt.main() == 0 and seen == [name]
    with patch.object(sys, "argv", argv + ["nosuchgenre"]):
        try:
            bt.main()
            code = None
        except SystemExit as exc:   # one line of usage, no traceback
            code = exc.code
    assert code == 2


def _run_and_report(tmp_path, n=2):
    tr = _load(_TR, "tone_report")
    src = _folder(tmp_path, n)
    out = tmp_path / "run"
    batch.run(_stub(), str(src), str(out), workers=1)
    errors = []
    rows = tr.rows_from_sidecars(str(src), str(out), camera=False, errors=errors)
    return tr, src, out, rows, errors


def test_the_tone_report_reads_a_run_folder(tmp_path):
    tr, src, out, rows, errors = _run_and_report(tmp_path)
    assert len(rows) == 2 and errors == []
    assert all(r["report_status"] == "assessed" for r in rows)
    assert all(json.load(open(f))["audit"]["source_sha256"] for f in out.glob("*.autoedit.json"))
    # the app's run.json: no counts, the same two rows; a folder of another run inside is not read
    (out / "run.json").write_text(json.dumps({"input_dir": str(src), "written_by": "autoedit ui"}))
    other = out / "Automatic 1"
    other.mkdir()
    (other / "run.json").write_text(json.dumps({"input_dir": str(src), "written_by": "autoedit ui"}))
    for f in out.glob("*.autoedit.json"):
        (other / f.name).write_text(f.read_text())
    errors = []
    assert len(tr.rows_from_sidecars(str(src), str(out), camera=False, errors=errors)) == 2 and errors == []
    # a changed source is an error
    _photo(src / "p0.jpg", tint=(200, 10, 10))
    errors = []
    rows = tr.rows_from_sidecars(str(src), str(out), camera=False, errors=errors)
    assert len(rows) == 1 and any("source hash differs" in e["error"] for e in errors)


def test_the_run_counts_tell_what_is_missing(tmp_path):
    tr, src, out, rows, errors = _run_and_report(tmp_path)
    # a resumed run edits nothing: its skipped photos keep their sidecars and count
    batch.run(_stub(), str(src), str(out), resume=True, workers=1)
    assert json.load(open(out / "run.json"))["skipped"] == 2
    errors = []
    assert len(tr.rows_from_sidecars(str(src), str(out), camera=False, errors=errors)) == 2 and errors == []
    # a sidecar gone
    (out / "p0.autoedit.json").unlink()
    errors = []
    tr.rows_from_sidecars(str(src), str(out), camera=False, errors=errors)
    assert any("counts 2 photos, 1 sidecars" in e["error"] for e in errors)
    # and a copy of the other one in a subfolder of no run: the count matches, the copy is named
    (out / "extra").mkdir()
    for name in ("p1.autoedit.json", "p1.jpg"):
        (out / "extra" / name).write_bytes((out / name).read_bytes())
    errors = []
    tr.rows_from_sidecars(str(src), str(out), camera=False, errors=errors)
    assert [e["name"] for e in errors] == ["p1.jpg"] and "2 sidecars name this photo" in errors[0]["error"]


def test_a_failed_photo_is_an_error_in_the_report(tmp_path):
    tr = _load(_TR, "tone_report")
    src = _folder(tmp_path, 2)
    (src / "bad.jpg").write_bytes(b"not a picture")
    out = tmp_path / "run"
    batch.run(_stub(), str(src), str(out), workers=1)
    errors, meta = [], {}
    rows = tr.rows_from_sidecars(str(src), str(out), camera=False, errors=errors, metadata=meta)
    assert len(rows) == 2 and any("bad.jpg" in e["name"] for e in errors)
    assert meta["expected"] == 3        # the photos asked for, the failed one too
