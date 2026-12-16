"""F39: masks that reach the frame edge (opt-in snap_edges)."""
import numpy as np

from autoedit.edit.mask import snap_to_edges
from autoedit.segment.base import RegionMask


def test_snap_fills_gap_in_its_columns_only_and_leaves_input():
    m = np.zeros((100, 100), bool)
    m[3:10, 40:50] = True
    before = m.copy()
    out = snap_to_edges(m, 12)
    assert (m == before).all() and out is not m
    assert out[0:10, 40:50].all() and out.sum() == 10 * 10
    far = np.zeros((100, 100), bool)
    far[20:30, 40:50] = True
    assert (snap_to_edges(far, 12) == far).all()
    assert (snap_to_edges(m, 0) == m).all()


def test_all_edges_and_corner():
    for sl in ((slice(5, 8), slice(10, 14)), (slice(32, 35), slice(10, 14)),
               (slice(10, 14), slice(4, 7)), (slice(10, 14), slice(33, 36))):
        m = np.zeros((40, 40), bool)
        m[sl] = True
        out = snap_to_edges(m, 12)
        assert out.sum() > m.sum()
    m = np.zeros((40, 40), bool)
    m[3:6, 3:6] = True
    out = snap_to_edges(m, 12)
    assert out[0:6, 3:6].all() and out[3:6, 0:6].all()


def _rect(r0, r1, c0, c1, n=128):
    m = np.zeros((n, n), bool)
    m[r0:r1, c0:c1] = True
    return m


def _snap_run(tmp_path, snap, concepts=("sky",), **cfg):
    from PIL import Image
    from autoedit.contract import Adjustment, RunConfig
    from autoedit.pipeline import Pipeline

    masks = {"sky": _rect(3, 60, 0, 128), "lake": _rect(70, 125, 0, 128)}   # stop 3 px from the top and 3 px from the bottom
    class Seg:
        name, open_vocabulary = "fake", True
        def segment(self, img, words):
            return [RegionMask(name=w, mask=masks[w], score=0.9, coverage=float(masks[w].mean())) for w in words if w in masks]
    path = tmp_path / "n.png"
    Image.fromarray(np.random.default_rng(3).integers(60, 190, (128, 128, 3), dtype=np.uint8)).save(path)
    pipe = Pipeline.build(RunConfig(backend="stub", concepts=list(concepts) if concepts else None, snap_edges=snap, **cfg))
    pipe.segmenter = Seg()
    seen = {}
    adj = Adjustment(target="lake", ops={"exposure": 0.4}, source="x", scope="photo")
    pipe.process_one(str(path), adjustments=[adj], on_resolved=lambda r: seen.update(res=r),
                     on_plan=lambda _a, plan, _b, _s: seen.update(plan=plan))
    return seen, masks


def test_pipeline_snaps_style_and_instruction_masks_once(tmp_path):
    seen, masks = _snap_run(tmp_path, True)
    res, plan = seen["res"], seen["plan"]
    assert res.union["sky"][0].all() and res.regions[0].mask[0].all() and (res.label_map[0] > 0).all()
    lake = [c for c in plan.cells if "lake" in c.name]
    assert lake and np.logical_or.reduce([c.mask for c in lake])[127].all()
    for i, c in enumerate(plan.cells):
        for d in plan.cells[i + 1:]:
            assert not (c.mask & d.mask).any()
    assert not masks["sky"][0].any() and not masks["lake"][127].any()   # the segmenter's arrays were never written into
    seen_off, _ = _snap_run(tmp_path, False)
    assert not seen_off["res"].union["sky"][0].any()


def test_stub_run_default_unchanged_and_flag_runs(tmp_path):
    from PIL import Image
    from autoedit import cli
    src = tmp_path / "in"
    src.mkdir()
    Image.fromarray((np.random.RandomState(1).rand(64, 96, 3) * 255).astype("uint8")).save(src / "a.jpg")
    outs = []
    for name, extra in (("o1", []), ("o2", []), ("o3", ["--snap-edges"])):
        assert cli.main(["run", str(src), str(tmp_path / name), "--backend", "stub", *extra]) == 0
        outs.append((tmp_path / name / "a.jpg").read_bytes())
    assert outs[0] == outs[1]


def test_corners_fill_when_mask_stops_short_of_all_four_edges():
    m = np.zeros((60, 60), bool)
    m[3:57, 3:57] = True
    out = snap_to_edges(m, 12)
    assert out.all()
    assert not m[0, 0]   # input untouched


def _auto_sky_row0(tmp_path, snap=False, **cfg):
    seen, masks = _snap_run(tmp_path, snap, concepts=None, **cfg)
    return seen["res"].union["sky"][0], masks


def test_auto_regions_reach_the_frame_edge(tmp_path):
    auto = dict(style="auto", scene="daylight", auto_unreleased=True)
    row0, masks = _auto_sky_row0(tmp_path, **auto)
    assert row0.all() and not masks["sky"][0].any()   # segmenter's array unchanged
    assert not _auto_sky_row0(tmp_path, intensity=0, **auto)[0].any()
    assert not _auto_sky_row0(tmp_path, style="standard")[0].any()
    snapped = _auto_sky_row0(tmp_path, snap=True, **auto)[0]
    assert (snapped == row0).all()


def test_adaptive_feather_setting_and_pipeline(tmp_path):
    """F136: the run setting is off by default, the flag sets it, and regional alphas take the keys only when it is on."""
    import argparse
    from PIL import Image
    from autoedit import cli
    from autoedit.contract import RunConfig
    from autoedit.pipeline import Pipeline
    assert RunConfig().adaptive_feather is False
    p = argparse.ArgumentParser()
    cli._add_run_flags(p)
    for argv, want in ((["in"], False), (["in", "--adaptive-feather"], True)):
        ns = p.parse_args(argv)
        ns.configs_dir = ns.config = None
        assert cli.load_run_config(ns).adaptive_feather is want
    assert Pipeline.build(RunConfig(backend="stub"))._adaptive() is None
    keys = Pipeline.build(RunConfig(backend="stub", adaptive_feather=True))._adaptive()
    assert set(keys) == {"wide", "edge_lo", "edge_hi", "near", "blend"} and all(isinstance(v, float) for v in keys.values())
    assert keys["wide"] > 0 and keys["edge_hi"] > keys["edge_lo"]

    src = tmp_path / "in"
    src.mkdir()
    Image.fromarray((np.random.RandomState(1).rand(64, 96, 3) * 255).astype("uint8")).save(src / "a.jpg")
    (tmp_path / "off.toml").write_text("[run]\nadaptive_feather = false\n")
    outs = {}
    for name, extra in (("plain", []), ("off", ["--config", str(tmp_path / "off.toml")]), ("on", ["--adaptive-feather"])):
        assert cli.main(["run", str(src), str(tmp_path / name), "--backend", "stub", *extra]) == 0
        outs[name] = tmp_path / name / "a.jpg"
    assert outs["plain"].read_bytes() == outs["off"].read_bytes()
    assert Image.open(outs["on"]).size == Image.open(outs["plain"]).size
    # a fake segmenter gives real regions: the apply stage builds their alphas with the keys, and the picture keeps its size
    for on in (False, True):
        seen, _ = _snap_run(tmp_path, False, adaptive_feather=on)
        assert seen["res"].regions


def test_adaptive_keys_reach_the_regional_alphas(tmp_path):
    """F136: with the setting on, the apply stage hands the [masks] keys to build_alpha; off, it hands None."""
    import autoedit.pipeline as P
    real, calls = P.build_alpha, []
    def spy(*a, **k):
        calls.append(k["adaptive"] if "adaptive" in k else "absent")
        return real(*a, **k)
    P.build_alpha = spy
    try:
        for on in (False, True):
            calls.clear()
            _snap_run(tmp_path, False, adaptive_feather=on)
            given = [c for c in calls if c != "absent"]
            assert calls and (len(given) > 0) is on          # off: the keyword is not passed at all
            if on:
                assert all(set(c) == {"wide", "edge_lo", "edge_hi", "near", "blend"} for c in given)
    finally:
        P.build_alpha = real


def test_adaptive_feather_refuses_rules_without_its_keys():
    """F136: the setting on with a rule set that lacks the [masks] keys is an error, not a silent no-op."""
    import pytest
    from autoedit.pipeline import Pipeline
    pipe = Pipeline.__new__(Pipeline)
    pipe.cfg = type("C", (), {"adaptive_feather": True})()
    pipe.rules = {"masks": {"adaptive_wide": 0.03}}
    with pytest.raises(ValueError, match="adaptive_edge_lo"):
        pipe._adaptive()
    pipe.cfg.adaptive_feather = False
    assert pipe._adaptive() is None
