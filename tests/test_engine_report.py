"""engine_report: sets, pins and a run folder's numbers, on pictures made up in a temp folder."""

import contextlib
import importlib.util
import io
import json
import os
import pathlib

import numpy as np
import pytest
from PIL import Image

from autoedit import batch
from autoedit.contract import RunConfig

_ER = pathlib.Path(__file__).resolve().parent.parent / "scripts" / "engine_report.py"


def _er():
    spec = importlib.util.spec_from_file_location("engine_report", _ER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _verify(er, out, pins):
    """(exit code, printed text) of `verify`."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = er.main(["verify", str(out), str(pins)])
    return code, buf.getvalue()


def _can_link(tmp_path):
    try:
        os.symlink(__file__, tmp_path / "probe")
    except (OSError, NotImplementedError):
        return False
    return True


def _photos(folder, n=2):
    folder.mkdir(exist_ok=True)
    for i in range(n):
        a = np.full((48, 64, 3), 60 + 50 * i, np.uint8)
        a[:20] = [120, 150, 210]
        Image.fromarray(a, "RGB").save(folder / f"p{i}.jpg", quality=95)


def _stub_run(tmp_path):
    src, out = tmp_path / "src", tmp_path / "out"
    _photos(src)
    batch.run(RunConfig(backend="stub"), str(src), str(out))
    return out


def test_pin_verify_counts_same_rewritten_and_changed(tmp_path):
    er = _er()
    out = _stub_run(tmp_path)
    pins = tmp_path / "pins.json"
    assert er.main(["pin", str(out), str(pins)]) == 0
    doc = json.loads(pins.read_text(encoding="utf-8"))
    assert list(doc)[0] == "tree" and len(doc["pins"]) == 2
    assert er.main(["pin", str(out), str(pins)]) == 2          # no overwrite without --force
    assert er.main(["pin", str(out), str(pins), "--force"]) == 0
    assert er.main(["verify", str(out), str(pins)]) == 0
    exports = sorted(p for p in out.iterdir() if p.suffix == ".jpg")
    # same pixels, other bytes: a PNG re-save is not possible under the same name, so rewrite the
    # file with a different encoder setting that keeps decoded pixels (lossless PNG here)
    first = exports[0]
    pixels = np.asarray(Image.open(first).convert("RGB"))
    Image.fromarray(pixels).save(first.with_suffix(".png"))
    first.unlink()
    side = out / (first.stem + ".autoedit.json")
    d = json.loads(side.read_text(encoding="utf-8"))
    d["audit"]["output"] = first.stem + ".png"
    side.write_text(json.dumps(d), encoding="utf-8")
    code, text = _verify(er, out, pins)
    assert code == 0
    assert "same_pixels_other_bytes\t1" in text and "same_file\t1" in text
    second = exports[1]
    a = np.array(Image.open(second).convert("RGB"))
    a[0, 0] = (a[0, 0].astype(int) + 40) % 256
    Image.fromarray(a).save(second.with_suffix(".png"))
    second.unlink()
    side = out / (second.stem + ".autoedit.json")
    d = json.loads(side.read_text(encoding="utf-8"))
    d["audit"]["output"] = second.stem + ".png"
    side.write_text(json.dumps(d), encoding="utf-8")
    code, text = _verify(er, out, pins)
    assert code == 1 and "changed_pixels\t1" in text


def _sidecar(folder, name, scene, score, iso, concepts, masks, review="", **extra):
    doc = {"image": name, "scene": scene, "confidence": 1.0, "quality_score": 0.9,
           "needs_review": bool(review), "review_reason": review, "decider": "rules",
           "global_stats": {"iso": iso},
           "concepts": [{"name": n, "present": p, "score": s, "coverage": 0.2} for n, p, s in concepts],
           "masks": masks, "stage_timings_ms": {"segment": 10.0, "apply": 4.0},
           "audit": {"output": name + ".jpg", "source_sha256": name * 8}, **extra}
    (folder / f"{name}.autoedit.json").write_text(json.dumps(doc), encoding="utf-8")
    (folder / f"{name}.jpg").write_bytes(b"x")


def test_collect_counts_review_unedited_region_near_threshold_and_iso_zero(tmp_path):
    er = _er()
    run = tmp_path / "run"
    run.mkdir()
    _sidecar(run, "aaaa", "landscape", 0.9, 0, [("sky", True, 0.9), ("tree", False, 0.43)],
             [{"target": "sky", "ops": {"exposure": -0.1}}], review="clipping; haze")
    _sidecar(run, "bbbb", "landscape", 0.9, 800, [("sky", True, 0.8), ("tree", True, 0.7)],
             [{"target": "sky", "ops": {"exposure": -0.1}}])
    (run / "run.json").write_text(json.dumps({"processed": 2, "input_dir": "x", "failures": []}),
                                  encoding="utf-8")
    out = tmp_path / "c.json"
    assert er.main(["collect", str(run), str(out)]) == 0
    d = json.loads(out.read_text(encoding="utf-8"))
    assert list(d)[0] == "tree" and d["photos"] == 2 and d["exports"] == 2
    assert d["review_by_scene"] == {"landscape": 1}
    assert d["review_reasons"] == {"clipping": 1, "haze": 1}
    assert d["regions_not_edited"] == {"tree": {"landscape": 1}}
    assert d["iso_zero_or_absent"] == 1
    assert d["concepts"]["tree"]["asked"] == 2 and d["concepts"]["tree"]["present"] == 1
    assert d["stage_timings_ms"]["segment"]["sum"] == 20.0
    assert d["rows"][0]["source"] == "a" * 12 and "image" not in d["rows"][0]


def test_collect_near_threshold_uses_concepts_toml(tmp_path):
    er = _er()
    from autoedit.concepts import load_concepts
    from autoedit import paths
    _, meta = load_concepts(os.path.join(paths.configs_dir(), "concepts.toml"))
    low = meta["sky"].min_score - 0.02
    run = tmp_path / "run"
    run.mkdir()
    _sidecar(run, "aaaa", "landscape", 0.9, 100, [("sky", False, low)], [])
    out = tmp_path / "c.json"
    er.main(["collect", str(run), str(out)])
    assert json.loads(out.read_text(encoding="utf-8"))["concepts"]["sky"]["near_min_score"] == 1.0


def _sets_args(er, root, *argv):
    return er.main(["sets", *argv, "--root", str(root)])


def test_sets_folder_list_labels_skip_clash_and_check(tmp_path):
    if not _can_link(tmp_path):
        pytest.skip("this system does not allow links")
    er = _er()
    src = tmp_path / "src"
    _photos(src, 3)
    root = tmp_path / "root"
    assert _sets_args(er, root, "a", "--folder", str(src)) == 0
    rows = (root / "sets" / "a.tsv").read_text(encoding="utf-8").splitlines()
    assert len(rows) == 3 and sorted(os.listdir(root / "sets" / "a")) == ["p0.jpg", "p1.jpg", "p2.jpg"]
    lst = tmp_path / "list.txt"
    lst.write_text(f"{src / 'p1.jpg'}\tcamera\n{src / 'p0.jpg'}\n", encoding="utf-8")
    assert _sets_args(er, root, "b", "--list", str(lst), "--prefix", "P") == 0
    assert sorted(os.listdir(root / "sets" / "b")) == ["P000.jpg", "P001.jpg"]
    assert (root / "sets" / "b.tsv").read_text(encoding="utf-8").splitlines()[0].split("\t")[3] == "camera"
    labels = tmp_path / "labels.json"
    rel = os.path.relpath(src / "p2.jpg", tmp_path)       # relative to the cwd, not to the script
    labels.write_text(json.dumps([{"path": rel, "scene": "night"}]), encoding="utf-8")
    here = os.getcwd()
    os.chdir(tmp_path)
    try:
        assert _sets_args(er, root, "c", "--labels", str(labels)) == 0
    finally:
        os.chdir(here)
    assert (root / "sets" / "c.tsv").read_text(encoding="utf-8").strip().split("\t")[4] == "night"
    skip = tmp_path / "skip.tsv"
    skip.write_text(f"{src / 'p0.jpg'}\tnote\n", encoding="utf-8")
    assert _sets_args(er, root, "d", "--folder", str(src), "--skip", str(skip)) == 0
    assert sorted(os.listdir(root / "sets" / "d")) == ["p1.jpg", "p2.jpg"]
    other = tmp_path / "other"
    _photos(other, 1)
    both = tmp_path / "both.txt"
    both.write_text(f"{src / 'p0.jpg'}\n{other / 'p0.jpg'}\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        _sets_args(er, root, "e", "--list", str(both))
    assert _sets_args(er, root, "--check") == 0
    Image.new("RGB", (8, 8), (1, 2, 3)).save(src / "p0.jpg")
    assert _sets_args(er, root, "--check") == 1


def _lattice(w=120, h=90):
    """A flat sky behind a dark diagonal lattice: every 3-pixel run holds a dark pixel."""
    y, x = np.mgrid[:h, :w]
    dark = (x + y) % 3 == 0
    img = np.where(dark[..., None], 0.1, 0.6).astype(np.float32).repeat(3, axis=-1)
    return img, dark


def test_broken_pairs_edge_through_lattice_reads_but_flat_runs_do_not():
    from autoedit import quality
    er = _er()
    src, dark = _lattice()
    half = src.copy()
    half[:, :60][~dark[:, :60]] += 0.2
    broken, pairs = er.broken_pairs(src, half)
    assert broken > 0 and pairs > 0
    metrics = {}
    quality._auto_faults(src, half, quality.load_quality_config(), metrics, [])
    assert metrics["flat_runs_broken"] == 0
    whole = src.copy()
    whole[~dark] += 0.2
    assert er.broken_pairs(src, whole)[0] == 0


def _write(path, arr):
    Image.fromarray((np.clip(arr, 0, 1) * 255 + 0.5).astype(np.uint8)).save(path, quality=100, subsampling=0)


def _textured(seed=3, h=96, w=128):
    rng = np.random.default_rng(seed)
    small = rng.random((h // 8, w // 8, 3)).astype(np.float32) * 0.5 + 0.2
    return np.asarray(Image.fromarray((small * 255).astype(np.uint8)).resize((w, h), Image.Resampling.BICUBIC)) / 255.0


def _two_runs(tmp_path, n=2):
    src = tmp_path / "src"
    src.mkdir()
    runs = []
    for name in ("a", "b"):
        out = tmp_path / name
        out.mkdir()
        runs.append(out)
    for i in range(n):
        img = _textured(i)
        _write(src / f"p{i}.png", img)
        key = f"{i:02d}" * 32
        for out in runs:
            _write(out / f"p{i}.jpg", img)
            (out / f"p{i}.autoedit.json").write_text(json.dumps({
                "image": f"p{i}", "scene": "landscape", "needs_review": False,
                "audit": {"output": f"p{i}.jpg", "source_sha256": key}}), encoding="utf-8")
    return src, runs


def test_compare_self_is_zero_and_names_the_brightened_photo(tmp_path):
    er = _er()
    src, (a, b) = _two_runs(tmp_path)
    out = tmp_path / "c.json"
    assert er.main(["compare", str(a), str(a), str(out)]) == 0
    s = json.loads(out.read_text(encoding="utf-8"))["summary"]
    assert s["photos"] == 2 and s["plainly_different"] == 0 and s["median_mean"] == 0 and s["median_distance"] == 0
    img = _textured(1)
    img[:64, :64] += 0.25
    _write(b / "p1.jpg", img)
    assert er.main(["compare", str(a), str(b), str(out)]) == 0
    d = json.loads(out.read_text(encoding="utf-8"))
    assert d["summary"]["plainly_different"] == 1
    hot = [r for r in d["rows"] if r["mean"] >= 2][0]
    assert hot["hot_block_centre"] == [0.25, 1 / 3]


def test_expert_closed_share(tmp_path):
    er = _er()
    src, (a, b) = _two_runs(tmp_path, 1)
    original = np.asarray(Image.open(src / "p0.png")) / 255.0
    expert = np.clip(original * 1.25 + np.array([0.04, 0.0, -0.04]), 0, 1)
    _write(tmp_path / "x.png", expert)
    _write(b / "p0.jpg", np.clip(original * 1.2 + np.array([0.03, 0.0, -0.03]), 0, 1))
    sha = "00" * 32
    manifest = tmp_path / "m.tsv"
    manifest.write_text(f"p0.png\t{src / 'p0.png'}\t{sha}\t{tmp_path / 'x.png'}\t\n", encoding="utf-8")
    out = tmp_path / "e.json"
    assert er.main(["expert", str(b), str(manifest), str(out)]) == 0
    assert json.loads(out.read_text(encoding="utf-8"))["rows"][0]["closed"] > 0.5
    assert er.main(["expert", str(a), str(manifest), str(out)]) == 0
    assert abs(json.loads(out.read_text(encoding="utf-8"))["rows"][0]["closed"]) < 0.05


def test_replay_stub_matches_process_one_by_hand(tmp_path):
    from argparse import Namespace
    from autoedit import emit
    from autoedit.pipeline import Pipeline
    er = _er()
    src = tmp_path / "src"
    _photos(src)
    out = tmp_path / "rp"
    assert er.main(["replay", str(src), str(out), "--backend", "stub", "--configs-dir", ""]) == 0
    cfg = er._config(Namespace(configs_dir="", backend="stub", set=[]), None)
    pipe = Pipeline.build(cfg)
    for name in ("p0", "p1"):
        _, rgb, _ = er._replay_one(pipe, str(src / f"{name}.jpg"))
        emit.write_image(rgb, str(tmp_path / "hand.jpg"), "jpeg", 95)
        got = np.asarray(Image.open(out / f"{name}.jpg")).astype(int)
        want = np.asarray(Image.open(tmp_path / "hand.jpg")).astype(int)
        assert np.abs(got - want).max() == 0
        assert (out / f"{name}.json").exists()
    assert json.loads((out / "summary.json").read_text(encoding="utf-8"))["photos"] == 2


@contextlib.contextmanager
def _patched(*swaps):
    """(object, name, value) swaps, undone on exit; the run_all shim has no monkeypatch."""
    old = [(o, n, getattr(o, n)) for o, n, _ in swaps]
    for o, n, v in swaps:
        setattr(o, n, v)
    try:
        yield
    finally:
        for o, n, v in reversed(old):
            setattr(o, n, v)


def _fault_run(tmp_path, extra=()):
    """fault.png (a bright top the exposure lock clips) and clean.png, run through the stub."""
    rng = np.random.default_rng(134)
    src, out = tmp_path / "src", tmp_path / "out"
    src.mkdir()
    a = np.full((128, 96), 0.35) + rng.normal(0, 0.03, (128, 96))
    a[:51] = 0.75 + rng.normal(0, 0.02, (51, 96))
    b = np.full((128, 96), 0.10) + rng.normal(0, 0.02, (128, 96))
    for name, plane in (("fault", a), ("clean", b), *((e, a) for e in extra)):
        Image.fromarray((np.clip(np.repeat(plane[..., None], 3, -1), 0, 1) * 255 + 0.5).astype(np.uint8)).save(src / f"{name}.png")
    cfg = RunConfig(backend="stub", control_locks={"exposure": 2.0})
    batch.run(cfg, str(src), str(out))
    return cfg, src, out


def test_attribute_names_the_one_step_that_causes_the_fault(tmp_path):
    import autoedit.pipeline as pipeline
    from autoedit.pipeline import Pipeline
    er = _er()
    original = pipeline.apply_image
    cfg, src, out = _fault_run(tmp_path)
    pipe = Pipeline.build(cfg)
    seen = {}
    with er._stand_in() as rem:
        for name in ("fault", "clean"):
            sidecar = json.loads((out / f"{name}.autoedit.json").read_text(encoding="utf-8"))
            export = str(out / sidecar["audit"]["output"])
            photo = er._Photo(pipe, rem, str(src / f"{name}.png"), sidecar, export)
            fails = photo.judge("full", photo.export)["failures"]
            seen[name] = fails
            if name == "fault":
                assert "introduced_rgb_high_clipping" in fails
                assert 255 * np.abs(photo.base("full")[2] - photo.export).max() == 0
                rows, tried = er._attribute(photo, fails)
                for c, row in rows.items():
                    assert row["blame"] == "op:exposure", c
                    assert [t[0] for t in row["cleared_by"]] == ["op:exposure"], c
                assert any(t.startswith("region:") for t in tried) and any(t.startswith("move:") for t in tried)
    assert seen["clean"] == []
    assert pipeline.apply_image is original


def test_attribute_lists_no_photo_that_passes(tmp_path):
    import autoedit.pipeline as pipeline
    er = _er()
    original = pipeline.apply_image
    run, res = _stub_run(tmp_path), tmp_path / "a.json"
    assert er.main(["attribute", str(run), str(res), "--backend", "stub", "--configs-dir", ""]) == 0
    d = json.loads(res.read_text(encoding="utf-8"))
    assert d["summary"]["photos"] == 2 and d["summary"]["passed"] == 2 and d["rows"] == []
    assert pipeline.apply_image is original


def test_badness_is_above_one_exactly_when_the_check_fails():
    from autoedit.quality import assess_pixels, load_quality_config
    er = _er()
    rng = np.random.default_rng(5)
    cfg = load_quality_config()

    def plane(base, noise=0.05):
        return np.clip(base + rng.normal(0, noise, (64, 64, 1)), 0, 1).repeat(3, -1).astype(np.float32)

    m = plane(0.5)
    low = m.copy()
    low[:20] = 0.03
    d = plane(0.12, 0.02)
    grey = m.mean(-1, keepdims=True)
    colour = m * np.array([1.0, 1.0, 1.0], np.float32)
    colour[..., 0] *= 0.8
    pairs = [(m, np.clip(m * 2.2, 0, 1)), (low, np.where(low < 0.05, 0, low)), (d, d * 0.8),
             (colour, np.clip((colour - colour.mean(-1, keepdims=True)) * 3, 0, 1)), (m, m)]
    names = ("introduced_luma_high_clipping", "introduced_rgb_low_clipping", "dark_made_darker",
             "excessive_color_increase", "severe_new_banding")
    for a, b in pairs:
        report = assess_pixels(a, b)
        for name in set(report["failures"]) | set(names):
            value = er.badness(report, name, cfg)
            if value is not None:
                assert (value > 1) == (name in report["failures"]), name


def test_attribute_judges():
    er = _er()
    auto = {"audit": {"auto": {"safety_attempts": [{"failures": ["x"]}]}}}
    plain = {"audit": {}}
    assert er._judges(auto, True, False) == ["export", "auto"]
    assert er._judges(auto, False, False) == ["auto"]
    assert er._judges(auto, True, True) == ["export"]
    assert er._judges(auto, False, True) == []
    assert er._judges(plain, True, False) == ["export"]
    assert er._judges(plain, False, False) == []


def test_attribute_keeps_the_fault_check_of_each_size():
    from types import SimpleNamespace
    er = _er()
    photo = er._Photo.__new__(er._Photo)
    photo.bases, photo.base_checks, photo.last_cache, photo.has_export = {}, {}, None, False
    photo.rem = SimpleNamespace(last=None)

    def render(size, encode=True):
        photo.last_cache = {"check": (size,)}
        return size, None

    photo.render, photo.judge = render, lambda size, rgb: {"failures": []}
    photo.base("full")
    photo.base("analysis")                      # the scout must not replace the full render's check
    assert photo.base_checks == {"full": ("full",), "analysis": ("analysis",)}


def test_attribute_limit_counts_photos_not_rows(tmp_path):
    er = _er()
    cfg, _src, out = _fault_run(tmp_path, extra=("fault2", "fault3"))
    res = tmp_path / "a.json"
    with _patched((er, "_config", lambda args, style: cfg),
                  (er, "_judges", lambda sidecar, fails, only: ["export", "export"] if fails else [])):
        assert er.main(["attribute", str(out), str(res), "--limit", "2", "--size", "full"]) == 0
    rows = json.loads(res.read_text(encoding="utf-8"))["rows"]
    assert len(rows) == 4 and len({r["photo"] for r in rows}) == 2      # two photos, two rows each


# ── masks ─────────────────────────────────────────────────────────────────────────────────────

def _raw_mask(mask, score=0.9):
    from autoedit.segment.base import RegionMask
    return RegionMask(name="sky", mask=mask, score=score, coverage=float(mask.mean()))


def _facts(er, mask, score=0.9, band=12):
    from autoedit.concepts import load_concepts
    from autoedit import paths
    from autoedit.segment.resolve import resolve
    _, meta = load_concepts(os.path.join(paths.configs_dir(), "concepts.toml"))
    raw = [_raw_mask(mask, score)]
    res = resolve(raw, ["sky"], meta, mask.shape)
    return er._mask_facts(raw, res, meta, band, ["sky"])["sky"], res, meta


def test_masks_overlap_one_when_the_mask_is_the_same_under_the_mirror_and_shift_reads_its_overlap():
    er = _er()
    m = np.zeros((40, 80), bool)
    m[5:30, 20:60] = True                           # symmetric about the middle column
    a, ra, _ = _facts(er, m)
    b, rb, _ = _facts(er, m[:, ::-1])
    row = er._compare({"sky": a}, {"sky": b}, ra, rb, ["sky"])["sky"]
    assert row["found"] == "both" and row["iou"] == 1.0 and row["region_change"] == 0.0
    shifted = np.roll(m, 10, axis=1)                # 40 wide, moved 10: 30 shared of 50 in all
    c, rc, _ = _facts(er, shifted)
    row = er._compare({"sky": a}, {"sky": c}, ra, rc, ["sky"])["sky"]
    assert row["iou"] == pytest.approx(30 / 50)
    assert row["region_change"] == pytest.approx(2 * 10 * 25 / m.size)


def test_masks_found_in_one_and_in_neither():
    er = _er()
    m = np.zeros((40, 80), bool)
    m[5:30, 20:60] = True
    a, ra, _ = _facts(er, m)
    b, rb, _ = _facts(er, m, score=0.1)             # under min_score: not found
    assert er._compare({"sky": a}, {"sky": b}, ra, rb, ["sky"])["sky"]["found"] == "one"
    assert er._compare({"sky": b}, {"sky": b}, rb, rb, ["sky"])["sky"]["found"] == "neither"


def test_masks_frame_edge_holes_and_just_under():
    from autoedit.concepts import load_concepts
    from autoedit import paths
    er = _er()
    m = np.zeros((60, 60), bool)
    m[4:30, 10:50] = True                           # stops four pixels short of the top
    f, _, meta = _facts(er, m, band=5)
    assert f["edge_share"] == pytest.approx(4 * 40 / m.sum())
    assert f["holes"] == 0.0
    h = np.zeros((60, 60), bool)
    h[10:50, 10:50] = True
    h[25:35, 25:35] = False                         # 100 of 1600 filled pixels
    f, _, _ = _facts(er, h, band=5)
    assert f["edge_share"] == 0.0 and f["holes"] == pytest.approx(100 / 1600, abs=0.02)
    low = meta["sky"].min_score - 0.03
    assert _facts(er, m, score=low)[0]["just_under"] is True
    assert _facts(er, m, score=meta["sky"].min_score + 0.01)[0]["just_under"] is False
    assert _facts(er, m, score=meta["sky"].min_score - 0.2)[0]["just_under"] is False


def test_masks_command_on_the_stub_reads_overlap_one_for_a_symmetric_picture(tmp_path):
    er = _er()
    src = tmp_path / "src"
    _photos(src, 1)
    out = tmp_path / "m.json"
    over = tmp_path / "ov"
    assert er.main(["masks", str(src), str(out), "--backend", "stub", "--configs-dir", "",
                    "--pair-with", str(src), "--overlays", str(over), "--worst", "2"]) == 0
    d = json.loads(out.read_text(encoding="utf-8"))
    assert d["failed"] == [] and list(d)[0] == "tree"
    assert set(d["summary"]) == set(d["concepts"])
    sky = d["summary"]["sky"]
    assert sky["mirror"]["both"] == 1 and sky["mirror"]["median_iou"] == 1.0
    assert all(0 <= r["mirror"]["iou"] <= 1 for r in d["rows"] if r["mirror"]["iou"] is not None)
    assert any(over.iterdir())
    assert not list(tmp_path.rglob("*.npz"))        # nothing of the mirrored picture is kept


def test_masks_mirror_pass_does_not_reach_a_disk_cache(tmp_path):
    from autoedit.imageio import Image as Img
    from autoedit.pipeline import Pipeline
    from autoedit.segment import DiskMaskCache, StubSegmenter
    er = _er()
    seen = []

    class Spy(StubSegmenter):
        def segment(self, img, concepts):
            seen.append(img.path)
            return super().segment(img, concepts)

    from argparse import Namespace
    pipe = Pipeline.build(er._config(Namespace(configs_dir="", backend="stub", set=[]), None))
    pipe.segmenter = DiskMaskCache(Spy(), str(tmp_path / "cache"))
    image = Img(rgb=np.full((20, 30, 3), 0.5, np.float32), path="x.jpg")
    er._raw(pipe, image, ["sky"], bare=True)
    assert seen == [None] and isinstance(pipe.segmenter, DiskMaskCache)
    assert not (tmp_path / "cache").exists()


def _left_third_bright():
    """A segmenter that finds every concept where the picture is bright: it reads the picture, so a
    mirrored picture gives a mirrored mask."""
    from autoedit.segment import StubSegmenter
    from autoedit.segment.base import RegionMask

    def segment(self, img, concepts):
        m = img.rgb[..., 0] > 0.5
        return [RegionMask(name=c, mask=m, score=0.9, coverage=float(m.mean())) for c in concepts]

    return _patched((StubSegmenter, "segment", segment))


def _lopsided(folder, size=(48, 64), n=1):
    folder.mkdir(exist_ok=True)
    for i in range(n):
        a = np.full((*size, 3), 40, np.uint8)
        a[:, :size[1] // 3] = 220                   # bright left third: not its own mirror
        Image.fromarray(a, "RGB").save(folder / f"p{i}.png")


def _masks(er, tmp_path, src, *extra):
    out = tmp_path / "m.json"
    assert er.main(["masks", str(src), str(out), "--backend", "stub", "--configs-dir", "", *extra]) == 0
    return json.loads(out.read_text(encoding="utf-8"))


def test_masks_mirror_pass_flips_the_mask_back(tmp_path):
    er = _er()
    _lopsided(tmp_path / "src")
    with _left_third_bright():
        d = _masks(er, tmp_path, tmp_path / "src")
        assert d["failed"] == [] and d["summary"]["sky"]["mirror"]["median_iou"] == 1.0
        with _patched((er, "_flip", lambda raw: raw)):          # the check can fail
            assert _masks(er, tmp_path, tmp_path / "src")["summary"]["sky"]["mirror"]["median_iou"] == 0.0


def test_masks_pair_with_a_second_folder_of_another_size(tmp_path):
    er = _er()
    _lopsided(tmp_path / "a")
    _lopsided(tmp_path / "b", size=(96, 128))
    with _left_third_bright():
        d = _masks(er, tmp_path, tmp_path / "a", "--pair-with", str(tmp_path / "b"))
        pair = d["summary"]["sky"]["pair"]
        assert pair["both"] == 1 and pair["median_iou"] > 0.9
        same = _masks(er, tmp_path, tmp_path / "a", "--pair-with", str(tmp_path / "a"))
        assert same["summary"]["sky"]["pair"]["both"] == 0


# ── stress ────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────

def _edge_picture(h=240, w=320, seed=1):
    """A smooth bright left half and a flat mid-dark right half, one hard edge down the middle."""
    rng = np.random.default_rng(seed)
    img = np.empty((h, w, 3), np.float32)
    img[:, :w // 2] = np.linspace(0.45, 0.55, w // 2)[None, :, None] * np.array([0.8, 0.9, 1.0]) \
        + rng.normal(0, 0.004, (h, w // 2, 3))
    img[:, w // 2:] = 0.35 + rng.normal(0, 0.004, (h, w // 2, 3))
    return np.clip(img, 0, 1)


def test_stress_mask_on_the_edge_carries_more_than_one_eight_pixels_off():
    er = _er()
    img = _edge_picture()
    h, w = img.shape[:2]
    steps = [0.25, 0.5, 1.0, 1.5]
    on = np.zeros((h, w), bool)
    on[:, :w // 2] = True
    off = np.zeros((h, w), bool)
    off[:, :w // 2 + 8] = True
    a = er._stress_region(img, on, {"sky": on}, 0.004, steps)
    b = er._stress_region(img, off, {"sky": off}, 0.004, steps)
    assert a["up"]["clean"] > b["up"]["clean"] and a["down"]["clean"] > b["down"]["clean"]
    assert b["up"]["first_fail"] in er._EDGE_CHECKS and b["pairs"]["up"][0] > 0 == a["pairs"]["up"][0]


def test_stress_mask_through_flat_sky_fails_the_flat_area_check():
    er = _er()
    rng = np.random.default_rng(2)
    img = np.clip(np.array([0.5, 0.55, 0.6], np.float32) + rng.normal(0, 0.002, (240, 320, 3)), 0, 1).astype(np.float32)
    m = np.zeros((240, 320), bool)
    m[:, :160] = True
    r = er._stress_region(img, m, {"sky": m}, 0.004, [0.25, 0.5, 1.0])
    assert r["up"]["first_fail"] == "flat_area_made_uneven" and r["up"]["clean"] < 1.0


def test_stress_a_step_that_only_clips_is_not_an_edge_fault():
    er = _er()
    rng = np.random.default_rng(3)
    img = np.clip(0.6 + rng.normal(0, 0.02, (120, 160, 3)), 0, 1).astype(np.float32)
    whole = np.ones((120, 160), bool)
    r = er._stress_region(img, whole, {"sky": whole}, 0.004, [0.5, 1.5])
    assert r["up"]["first_fail"] is None and r["up"]["clean"] == 1.5
    assert any("clipping" in f for f in r["up"]["tone"])


def test_stress_step_zero_is_the_input():
    from autoedit.edit import build_alpha
    er = _er()
    img = _edge_picture()
    m = np.zeros(img.shape[:2], bool)
    m[:, :160] = True
    alpha = build_alpha(m, img.shape[:2], 0.004)
    assert np.abs(er._edit(img, alpha, 0.0) - img).max() == 0


def test_stress_command_on_the_stub_writes_rows_and_crops(tmp_path):
    er = _er()
    src = tmp_path / "src"
    _photos(src, 1)
    out = tmp_path / "s.json"
    crops = tmp_path / "crops"
    assert er.main(["stress", str(src), str(out), "--backend", "stub", "--configs-dir", "",
                    "--steps", "0.5,1.0", "--regions", "sky", "--crops", str(crops)]) == 0
    d = json.loads(out.read_text(encoding="utf-8"))
    assert d["failed"] == [] and d["edge_checks"] == list(er._EDGE_CHECKS)
    assert [r["region"] for r in d["rows"]] == ["sky"] and d["summary"]["sky"]["photos"] == 1
    assert d["rows"][0]["up"]["clean"] in (0.0, 0.5, 1.0)


def test_stress_own_masks_do_not_depend_on_other_regions():
    from types import SimpleNamespace
    er = _er()
    img = _edge_picture()
    h, w = img.shape[:2]
    a = np.zeros((h, w), bool)
    a[:, :w // 2] = True
    other = np.zeros((h, w), bool)
    other[:, :w // 2 + 8] = True                    # a region with a bad outline
    sky = np.zeros((h, w), bool)
    sky[:40] = True
    region = SimpleNamespace(name="snow", mask=a)
    assert set(er._own_masks(region, {"snow": a, "rock": other})) == {"snow"}
    assert set(er._own_masks(region, {"snow": a, "rock": other, "sky": sky})) == {"snow", "sky"}
    alone = er._stress_region(img, a, er._own_masks(region, {"snow": a}), 0.004, [0.5, 1.0])
    with_other = er._stress_region(img, a, er._own_masks(region, {"snow": a, "rock": other}), 0.004, [0.5, 1.0])
    for way in ("up", "down"):
        assert alone[way] == with_other[way]
    assert alone["pairs"] == with_other["pairs"]


def test_stress_marks_a_row_that_reached_the_cap(tmp_path):
    er = _er()
    img = _edge_picture()
    h, w = img.shape[:2]
    on = np.zeros((h, w), bool)
    on[:, :w // 2] = True
    off = np.zeros((h, w), bool)
    off[:, :w // 2 + 8] = True
    assert er._stress_region(img, on, {"sky": on}, 0.004, [0.25, 0.5])["up"]["capped"] is True
    assert er._stress_region(img, off, {"sky": off}, 0.004, [0.25, 0.5, 1.0, 1.5])["up"]["capped"] is False
    # the summary: the capped row is counted, not averaged in
    src = tmp_path / "src"
    _photos(src, 3)
    calls = iter([(1.0, True), (0.5, False), (0.25, False)])

    def fake(rgb, mask, masks, feather, steps):
        clean, capped = next(calls)
        way = {"clean": clean, "capped": capped, "first_fail": None if capped else "sky_edge_halo", "tone": []}
        return {"up": way, "down": way, "pairs": {"up": [0, 1], "down": [0, 1]}, "alpha": np.zeros(rgb.shape[:2])}

    out = tmp_path / "s.json"
    with _patched((er, "_stress_region", fake)):
        assert er.main(["stress", str(src), str(out), "--backend", "stub", "--configs-dir", "", "--regions", "sky"]) == 0
    up = json.loads(out.read_text(encoding="utf-8"))["summary"]["sky"]["up"]
    assert up["capped"] == 1 and up["n"] == 2 and up["median"] == pytest.approx(0.375)


def test_stress_refuses_settings_it_does_not_model(tmp_path):
    er = _er()
    src = tmp_path / "src"
    _photos(src, 1)
    for setting in ("style=auto", "highlight_hold=true", "fast_analysis=true"):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            code = er.main(["stress", str(src), str(tmp_path / "s.json"), "--backend", "stub", "--configs-dir", "",
                            "--set", setting])
        assert code != 0 and setting.split("=")[0] in err.getvalue()
    assert not (tmp_path / "s.json").exists()
