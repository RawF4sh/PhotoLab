"""Banding detector + auto-remediation (spec Phase 1). A posterized smooth sky scores high and
triggers the reduce/fail action; a clean gradient passes; remediation actually lowers the score."""

import numpy as np

from autoedit.edit import banding
from autoedit.edit.ops import apply_ops


def _gradient(h=256, w=512, lo=0.78, hi=0.94):
    g = np.linspace(lo, hi, h)[:, None].repeat(w, 1)
    return np.repeat(g[..., None], 3, axis=2).astype(np.float32)


def _posterize(rgb, levels):
    return (np.round(rgb * (levels - 1)) / (levels - 1)).astype(np.float32)


def test_posterized_sky_flags_banding():
    src = _gradient()
    post = _posterize(src, levels=14)            # harsh contour steps
    score, action, cov = banding.assess(src, post)
    assert score > banding.DEFAULTS["reduce_ops"]
    assert action in ("reduce", "fail")
    assert cov > 0.5                              # a smooth gradient is mostly "smooth region"


def test_clean_gradient_passes():
    src = _gradient()
    score, action, _ = banding.assess(src, src)  # no edit → no new banding
    assert action == "pass" and score <= banding.DEFAULTS["warning"]


def test_already_posterized_source_flags_absolute_banding():
    src = _posterize(_gradient(), levels=14)
    score, action, cov = banding.assess(src, src)
    assert score > banding.DEFAULTS["warning"]
    assert action in ("warn", "reduce", "fail")
    assert cov > 0.5


def test_textured_region_not_flagged():
    yy, xx = np.mgrid[0:256, 0:256]
    tex = (((xx + yy) % 2)).astype(np.float32)                      # fine checkerboard → all detail
    tex = np.repeat(tex[..., None], 3, axis=2)
    score, action, cov = banding.assess(tex, _posterize(tex, 10))
    assert cov < banding.DEFAULTS["min_coverage"]                   # no smooth pixels → not assessed
    assert action == "pass"


def test_remediation_reduces_banding():
    # stretch a narrow-range gradient hard → banding; reducing the stretch ops lowers the score
    src = _gradient(lo=0.82, hi=0.90)
    strong = apply_ops(src, {"dehaze": 24, "contrast": 12, "curve": 16})
    gentle = apply_ops(src, {"dehaze": 24 * 0.5, "contrast": 12 * 0.5, "curve": 16 * 0.5})
    s_strong = banding.banding_score(*(_lum(src), _lum(strong)), banding.smooth_region_mask(_lum(src)))
    s_gentle = banding.banding_score(*(_lum(src), _lum(gentle)), banding.smooth_region_mask(_lum(src)))
    assert s_gentle <= s_strong


def test_remediation_damps_tone_levels_and_exposure():
    settings = {
        "exposure": 0.3, "highlights": -20.0, "shadows": 15.0,
        "whites": 10.0, "blacks": -18.0, "contrast": 12.0,
        "temp": 8.0,  # color-only operation is deliberately not part of banding remediation
    }
    damped = banding.damp_settings(settings, 0.5)

    for key in ("exposure", "highlights", "shadows", "whites", "blacks", "contrast"):
        assert damped[key] == settings[key] * 0.5
    assert damped["temp"] == settings["temp"]


def _lum(rgb):
    from autoedit.imageio import luma
    return luma(rgb)


# ── F143: the remedy's tuning values come from rules.toml [banding.remedy] ────────────────────────
def _remedy_pipeline(tmp_path, remedy=""):
    import pathlib
    from autoedit.contract import RunConfig
    from autoedit.paths import config_path
    from autoedit.pipeline import Pipeline
    import re
    text = pathlib.Path(config_path("rules.toml")).read_text()
    text = re.sub(r"\[banding\.remedy\]\n(?:[^\[\n][^\n]*\n)*", "", text)      # the shipped table off
    p = tmp_path / "rules.toml"
    p.write_text(text.replace("min_coverage = 0.03\n", "min_coverage = 0.03\n" + (
        "[banding.remedy]\n" + remedy + "\n" if remedy else ""), 1))
    return Pipeline.build(RunConfig(backend="stub", rules_path=str(p)))


def _photo(tmp_path):
    from PIL import Image as PILImage
    a = (_gradient(200, 300)[..., :] * 255).astype(np.uint8)
    p = tmp_path / "b.jpg"
    PILImage.fromarray(a, "RGB").save(str(p), quality=95)
    return str(p)


def _forced(action, run):
    """Run `run` with banding.assess answering `action` everywhere; return what it saw and the damps asked."""
    seen, damps = [], []
    real_assess, real_damp = banding.assess, banding.damp_settings
    banding.assess = lambda s, e, *a, **k: (seen.append(max(s.shape[:2])), (0.5, action, 1.0))[1]
    banding.damp_settings = lambda st, f: (damps.append(f), real_damp(st, f))[1]
    try:
        out = run()
    finally:
        banding.assess, banding.damp_settings = real_assess, real_damp
    return out, seen, damps


def test_remedy_defaults_are_the_old_literals(tmp_path):
    pipe = _remedy_pipeline(tmp_path)
    assert pipe.remedy_cfg == {"fail_strength": 0.35, "reduce_strength": 0.55, "reduce_score_cap": 0.80,
                               "fail_score_cap": 0.70, "metric_long_edge": 1280}


def test_remedy_values_reach_their_places(tmp_path):
    photo = _photo(tmp_path)
    for action, strength, cap in (("fail", 0.2, 0.6), ("reduce", 0.3, 0.5)):
        pipe = _remedy_pipeline(tmp_path, "fail_strength = 0.2\nreduce_strength = 0.3\nreduce_score_cap = 0.5\n"
                                          "fail_score_cap = 0.6\nmetric_long_edge = 100")
        (out, result), seen, damps = _forced(action, lambda: pipe.process_one(photo, True))
        assert seen and max(seen) <= 100                      # metric_long_edge, all three places
        assert strength in damps                              # fail_strength / reduce_strength
        assert result.quality_score <= cap                    # the score caps


def test_remedy_out_of_range_stops_the_run(tmp_path):
    for bad in ("fail_strength = 1.5", "metric_long_edge = 10", "metric_long_edge = 100.5", 'reduce_strength = "x"'):
        try:
            _remedy_pipeline(tmp_path, bad)
        except ValueError:
            continue
        raise AssertionError(bad)


def test_banding_dict_for_the_gate_is_unchanged(tmp_path):
    pipe = _remedy_pipeline(tmp_path)
    assert pipe.banding == {"warning": 0.12, "reduce_ops": 0.22, "hard_fail": 0.35, "min_coverage": 0.03}
