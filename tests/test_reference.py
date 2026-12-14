"""Reference-style color matching (edit/reference.py) — LAB color transfer math."""

import numpy as np

from autoedit.edit.ops import apply_ops
from autoedit.edit.reference import (
    color_transfer,
    bottom_gradient_to_reference,
    lab_to_rgb,
    masked_reference_loss,
    midground_lift_to_reference,
    mountain_highlight_to_reference,
    reference_loss,
    rgb_to_lab,
    top_gradient_to_reference,
    tune_regions_to_reference,
    tune_settings_to_reference,
)


def _const(h, w, rgb):
    return np.tile(np.array(rgb, np.float32), (h, w, 1))


def test_lab_roundtrip_is_identity():
    rng = np.random.default_rng(0)
    img = rng.random((16, 16, 3)).astype(np.float32)
    back = lab_to_rgb(rgb_to_lab(img))
    assert np.allclose(img, back, atol=2e-3)


def test_strength_zero_is_noop():
    img = _const(8, 8, [0.4, 0.6, 0.3])
    ref = _const(8, 8, [0.1, 0.1, 0.9])
    out = color_transfer(img, ref, strength=0.0)
    assert np.allclose(out, img, atol=1e-6)


def test_self_match_is_identity():
    rng = np.random.default_rng(1)
    img = rng.random((12, 12, 3)).astype(np.float32)
    out = color_transfer(img, img, strength=1.0)   # mean/std already match -> no change
    assert np.allclose(out, img, atol=2e-3)


def test_matches_toward_reference_palette():
    gray = _const(10, 10, [0.5, 0.5, 0.5])      # neutral target
    blue = _const(10, 10, [0.1, 0.2, 0.7])      # cool reference
    out = color_transfer(gray, blue, strength=1.0)
    # neutral pixels should pick up the reference's cool cast: blue > red
    assert out[..., 2].mean() > out[..., 0].mean() + 0.05
    # and it stays in range
    assert out.min() >= 0.0 and out.max() <= 1.0


def test_reference_feedback_reduces_look_loss():
    y, x = np.mgrid[0:48, 0:64].astype(np.float32)
    base = 0.24 + 0.36 * (x / 63.0) + 0.12 * (y / 47.0)
    source = np.clip(np.stack([base * 0.82, base * 0.96, base * 1.08], axis=2), 0.0, 1.0)
    # Build the target with real ops: darker blacks, stronger contrast, warmer/greener color.
    reference = apply_ops(source, {
        "exposure": 0.10,
        "contrast": 22.0,
        "curve": 12.0,
        "blacks": -10.0,
        "vibrance": 18.0,
        "temp": 10.0,
        "hsl_green_sat": 12.0,
        "clarity": 8.0,
    })

    before = reference_loss(source, reference)
    tuned, report = tune_settings_to_reference(source, reference, {}, strength=0.85, passes=5)
    after = reference_loss(apply_ops(source, tuned), reference)

    assert after < before * 0.92
    assert report["after_loss"] < report["before_loss"]
    assert any(abs(v) > 0.01 for v in tuned.values())


def test_reference_feedback_strength_zero_is_noop_settings():
    source = _const(12, 12, [0.35, 0.4, 0.45])
    reference = _const(12, 12, [0.5, 0.5, 0.5])
    tuned, report = tune_settings_to_reference(source, reference, {"contrast": 5.0}, strength=0.0)

    assert tuned == {"contrast": 5.0}
    assert report["passes"] == 0


def test_reference_region_feedback_reduces_masked_loss():
    source = _const(32, 48, [0.55, 0.60, 0.68])
    source[18:] = [0.22, 0.38, 0.20]
    reference = source.copy()
    reference[:18] = apply_ops(reference[:18], {"exposure": -0.35, "contrast": 20.0, "dehaze": 10.0})
    mask = np.zeros((32, 48), np.float32)
    mask[:18] = 1.0

    settings = {"sky": {"saturation": 2.0}}
    before = masked_reference_loss(apply_ops(source, settings["sky"]), reference, mask)
    tuned, reports = tune_regions_to_reference(
        source, reference, settings, {"sky": mask}, strength=0.9, passes=4)
    after = masked_reference_loss(apply_ops(source, tuned["sky"]), reference, mask)

    assert after < before * 0.9
    assert reports and reports[0]["name"] == "sky"
    assert tuned["sky"].get("exposure", 0.0) < 0.0 or tuned["sky"].get("highlights", 0.0) < 0.0


def test_reference_top_gradient_darkens_stormy_reference_sky():
    source = _const(40, 60, [0.55, 0.60, 0.68])
    source[18:] = [0.24, 0.38, 0.22]
    reference = source.copy()
    reference[:18] = apply_ops(reference[:18], {"exposure": -0.45, "contrast": 28.0, "clarity": 10.0})

    settings, report = top_gradient_to_reference(source, reference, strength=0.9)

    assert settings["exposure"] < 0.0
    assert settings["highlights"] < 0.0
    assert report["reference_top"] < report["before_top"]


def test_reference_bottom_gradient_lifts_bright_foreground():
    source = _const(40, 60, [0.42, 0.48, 0.55])
    source[20:] = [0.18, 0.30, 0.15]
    reference = source.copy()
    reference[20:] = apply_ops(reference[20:], {
        "exposure": 0.35,
        "shadows": 18.0,
        "hsl_green_lum": 12.0,
        "hsl_green_sat": 12.0,
    })

    settings, report = bottom_gradient_to_reference(source, reference, strength=0.9)

    assert settings["exposure"] > 0.15
    assert settings["shadows"] > 0.0
    assert report["reference_bottom"] > report["before_bottom"]


def test_reference_midground_lift_targets_lower_middle_band():
    source = _const(48, 64, [0.44, 0.50, 0.58])
    source[28:40] = [0.18, 0.30, 0.16]
    source[40:] = [0.10, 0.18, 0.10]
    reference = source.copy()
    reference[28:40] = apply_ops(reference[28:40], {
        "exposure": 0.30,
        "shadows": 12.0,
        "hsl_green_lum": 10.0,
    })

    settings, report = midground_lift_to_reference(source, reference, strength=0.9)

    assert settings["exposure"] > 0.0
    assert settings["shadows"] > 0.0
    assert report["reference_mid"] > report["before_mid"]


def test_reference_mountain_highlight_lifts_snow_band():
    source = _const(48, 64, [0.42, 0.48, 0.56])
    source[17:31] = [0.24, 0.30, 0.36]
    reference = source.copy()
    reference[17:31] = [0.55, 0.60, 0.68]

    settings, report = mountain_highlight_to_reference(source, reference, strength=0.9)

    assert any(settings.get(k, 0.0) > 0.0 for k in ("exposure", "whites", "highlights"))
    assert report["reference_p90"] > report["before_p90"]


# ── F143: rules.toml [reference] ──────────────────────────────────────────────────────────────────
def _ref_pipeline(tmp_path, ref_block, **cfg):
    import pathlib
    import re
    from autoedit.contract import RunConfig
    from autoedit.paths import config_path
    from autoedit.pipeline import Pipeline
    text = pathlib.Path(config_path("rules.toml")).read_text()
    text = re.sub(r"\[reference\]\n(?:[^\[\n][^\n]*\n)*", "", text)         # the shipped table off
    p = tmp_path / "rules.toml"
    p.write_text(text + ("\n[reference]\n" + ref_block + "\n" if ref_block else ""))
    return Pipeline.build(RunConfig(backend="stub", rules_path=str(p), **cfg))


def _pictures(tmp_path):
    from PIL import Image as PILImage
    yy, xx = np.mgrid[0:160, 0:240]
    a = np.stack([30 + yy * 0.1, 40 + xx * 0.05, 35 + yy * 0.1], axis=-1).astype(np.uint8)      # dark
    b = np.stack([200 - yy * 0.1, 210 - xx * 0.05, 190 + yy * 0.1], axis=-1).astype(np.uint8)  # bright
    for name, arr in (("a.jpg", a), ("ref.jpg", b)):
        PILImage.fromarray(arr, "RGB").save(str(tmp_path / name), quality=95)
    return str(tmp_path / "a.jpg"), str(tmp_path / "ref.jpg")


def test_reference_defaults_are_the_old_literals(tmp_path):
    assert _ref_pipeline(tmp_path, "").reference_cfg == {
        "max_finish_strength": 0.72, "band_top": 0.48, "band_peak": 0.70, "band_bottom": 0.93}


def test_reference_out_of_range_stops_the_run(tmp_path):
    for bad in ("max_finish_strength = 1.2", "band_top = -0.1", 'band_peak = "x"'):
        try:
            _ref_pipeline(tmp_path, bad)
        except ValueError:
            continue
        raise AssertionError(bad)


def test_max_finish_strength_and_band_reach_the_finish_pass(tmp_path):
    from autoedit import pipeline
    photo, ref = _pictures(tmp_path)
    pipe = _ref_pipeline(tmp_path, "max_finish_strength = 0.4\nband_top = 0.1\nband_peak = 0.2\nband_bottom = 0.3",
                         reference=ref, reference_strength=0.9)
    bands = []
    real = pipeline._vertical_band_alpha
    pipeline._vertical_band_alpha = lambda hw, top, peak, bottom: (bands.append((top, peak, bottom)), real(hw, top, peak, bottom))[1]
    try:
        _out, result = pipe.process_one(photo, True)
    finally:
        pipeline._vertical_band_alpha = real
    assert any("strength 0.40" in n for n in result.notes)
    assert bands.count((0.1, 0.2, 0.3)) == 2 and (0.48, 0.70, 0.93) not in bands   # the lift and the finish pass
