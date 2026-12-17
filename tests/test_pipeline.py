"""End-to-end smoke: synthetic image → Result with regions, via the stub segmenter."""

import numpy as np
from PIL import Image as PILImage

from autoedit.contract import RunConfig
from autoedit.edit.ops import apply_ops
from autoedit.pipeline import Pipeline


def _make(path):
    a = np.zeros((128, 128, 3), np.uint8)
    a[:70] = [100, 140, 200]   # sky
    a[70:] = [60, 110, 70]     # foliage
    yy, xx = np.mgrid[0:128, 0:128]
    ell = (((xx - 64) / 28) ** 2 + ((yy - 80) / 36) ** 2) <= 1.0
    a[ell] = [200, 150, 120]   # skin subject
    PILImage.fromarray(a, "RGB").save(path, quality=95)


def test_pipeline_smoke(tmp_path):
    img_path = tmp_path / "p.jpg"
    _make(str(img_path))
    cfg = RunConfig(backend="stub")
    pipe = Pipeline.build(cfg)
    out_rgb, result = pipe.process_one(str(img_path), do_apply=True)

    assert out_rgb is not None
    assert out_rgb.shape == (128, 128, 3)
    assert out_rgb.min() >= 0.0 and out_rgb.max() <= 1.0
    assert result.scene == "landscape"                              # skin by colour alone is no evidence of people (F149)
    assert {c.name for c in result.concepts if c.present} >= {"skin", "subject"}
    mine = Pipeline.build(RunConfig(backend="stub", scene="people")).process_one(str(img_path), do_apply=True)[1]
    assert "skin" in {m.target for m in mine.masks} and "subject" not in {m.target for m in mine.masks}
    assert result.global_stats is not None


def test_pipeline_cool_landscape_gets_no_unrequested_cool_palette(tmp_path):
    img_path = tmp_path / "winter.jpg"
    a = np.full((128, 128, 3), 210, np.uint8)
    a[:72] = [220, 224, 226]     # bright low-chroma sky
    a[72:] = [115, 128, 132]     # cool low-chroma water/trees
    PILImage.fromarray(a, "RGB").save(str(img_path), quality=95)

    cfg = RunConfig(backend="stub", style="natural", concepts=["sky", "water"])
    result = Pipeline.build(cfg).process_one(str(img_path), do_apply=True)[1]
    assert not any("cool_blue" in n for n in result.notes)      # never inferred ("too blue")

    asked = cfg.model_copy(update={"palette": "cool_blue"})
    result = Pipeline.build(asked).process_one(str(img_path), do_apply=True)[1]
    assert any(n.startswith("palette: cool_blue") for n in result.notes)   # an explicit pick still grades


def test_pipeline_reference_feedback_updates_settings_and_notes(tmp_path):
    img_path = tmp_path / "source.jpg"
    ref_path = tmp_path / "reference.jpg"
    _make(str(img_path))

    src = np.asarray(PILImage.open(img_path).convert("RGB"), dtype=np.float32) / 255.0
    ref = apply_ops(src, {
        "exposure": 0.12,
        "contrast": 20.0,
        "curve": 10.0,
        "vibrance": 14.0,
        "temp": 8.0,
    })
    PILImage.fromarray((np.clip(ref, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8), "RGB").save(
        str(ref_path), quality=95)

    cfg = RunConfig(backend="stub", reference=str(ref_path), reference_strength=0.8)
    result = Pipeline.build(cfg).process_one(str(img_path), do_apply=False)[1]

    assert any("reference feedback" in n for n in result.notes)
    assert any(k in result.global_settings for k in ("exposure", "contrast", "curve", "temp", "vibrance"))


def test_pipeline_reference_sky_gradient_records_composition(tmp_path):
    img_path = tmp_path / "source.jpg"
    ref_path = tmp_path / "reference.jpg"
    _make(str(img_path))

    src = np.asarray(PILImage.open(img_path).convert("RGB"), dtype=np.float32) / 255.0
    ref = src.copy()
    ref[:60] = apply_ops(ref[:60], {"exposure": -0.45, "contrast": 24.0, "clarity": 8.0})
    PILImage.fromarray((np.clip(ref, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8), "RGB").save(
        str(ref_path), quality=95)

    cfg = RunConfig(backend="stub", reference=str(ref_path), reference_strength=0.9)
    result = Pipeline.build(cfg).process_one(str(img_path), do_apply=False)[1]

    assert any(c.target == "reference_sky_grad" for c in result.composition)
    assert any("reference sky gradient" in n for n in result.notes)


def test_pipeline_reference_skips_auto_palette_and_lifts_foreground(tmp_path):
    img_path = tmp_path / "source.jpg"
    ref_path = tmp_path / "reference.jpg"
    _make(str(img_path))

    src = np.asarray(PILImage.open(img_path).convert("RGB"), dtype=np.float32) / 255.0
    ref = src.copy()
    ref[70:] = apply_ops(ref[70:], {
        "exposure": 0.35,
        "shadows": 18.0,
        "hsl_green_lum": 12.0,
        "hsl_green_sat": 12.0,
    })
    PILImage.fromarray((np.clip(ref, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8), "RGB").save(
        str(ref_path), quality=95)

    cfg = RunConfig(backend="stub", reference=str(ref_path), reference_strength=0.9)
    result = Pipeline.build(cfg).process_one(str(img_path), do_apply=False)[1]

    assert not any("palette: auto" in n for n in result.notes)
    assert any(c.target == "reference_foreground_lift" for c in result.composition)
    assert any("reference foreground lift" in n for n in result.notes)


def test_pipeline_reference_midground_lift_records_composition(tmp_path):
    img_path = tmp_path / "source.jpg"
    ref_path = tmp_path / "reference.jpg"
    _make(str(img_path))

    src = np.asarray(PILImage.open(img_path).convert("RGB"), dtype=np.float32) / 255.0
    ref = src.copy()
    ref[78:108] = apply_ops(ref[78:108], {
        "exposure": 0.35,
        "shadows": 15.0,
        "hsl_green_lum": 12.0,
    })
    PILImage.fromarray((np.clip(ref, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8), "RGB").save(
        str(ref_path), quality=95)

    cfg = RunConfig(backend="stub", reference=str(ref_path), reference_strength=0.9)
    result = Pipeline.build(cfg).process_one(str(img_path), do_apply=False)[1]

    assert any(c.target == "reference_midground_lift" for c in result.composition)
    assert any("reference midground lift" in n for n in result.notes)


def test_region_policies_survive_reference_tuning(tmp_path):
    """The reference tuner runs AFTER the policy rails — it must not re-introduce forbidden ops
    (e.g. temp on a region whose concept policy forbids it). Regression for the bypass bug."""
    a = np.zeros((128, 128, 3), np.uint8)
    a[:70] = [110, 150, 210]   # cool sky
    a[70:] = [40, 70, 110]     # water
    src = tmp_path / "src.jpg"
    PILImage.fromarray(a, "RGB").save(str(src), quality=95)
    warm = apply_ops(a.astype(np.float32) / 255.0, {"temp": 45.0, "exposure": 0.15})
    ref = tmp_path / "ref.jpg"
    PILImage.fromarray((np.clip(warm, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").save(
        str(ref), quality=95)
    ct = tmp_path / "concepts.toml"
    ct.write_text(
        "[concept.sky]\npriority = 80\nmin_score = 0.0\nmin_coverage = 0.0\n"
        'forbidden = ["temp"]\n')

    cfg = RunConfig(backend="stub", concepts=["sky", "water"], reference=str(ref),
                    reference_strength=0.9, concepts_path=str(ct))
    result = Pipeline.build(cfg).process_one(str(src), do_apply=False)[1]

    sky = next((m for m in result.masks if m.target == "sky"), None)
    assert sky is not None
    assert not sky.ops.get("temp"), f"forbidden op leaked through reference tuning: {dict(sky.ops)}"


def test_banding_remediation_reflected_in_sidecar(tmp_path):
    """When the banding gate damps the stretch ops and re-applies, the sidecar must report the
    damped values that actually rendered the pixels, not the original plan."""
    img_path = tmp_path / "p.jpg"
    _make(str(img_path))
    from autoedit.edit import banding as banding_mod

    cfg = RunConfig(backend="stub", style="dramatic")
    orig_assess = banding_mod.assess
    try:
        # baseline with the gate forced OFF (the real gate does fire on this synthetic image,
        # which would already damp the baseline's reported settings)
        banding_mod.assess = lambda s, e, thr=None, smooth=None: (0.0, "pass", 0.5)
        base = Pipeline.build(cfg).process_one(str(img_path), do_apply=True)[1]
        damped_ops = [k for k in banding_mod.STRETCH_OPS
                      if base.global_settings.get(k)]
        assert damped_ops                                # dramatic look sets stretch ops

        banding_mod.assess = lambda s, e, thr=None, smooth=None: (0.30, "reduce", 0.5)
        result = Pipeline.build(cfg).process_one(str(img_path), do_apply=True)[1]
    finally:
        banding_mod.assess = orig_assess

    assert any("banding gate" in n for n in result.notes)
    for k in damped_ops:                                 # reported settings = applied (0.55x) ones
        assert abs(result.global_settings[k] - base.global_settings[k] * 0.55) < 1e-6


def test_residual_banding_enters_review_queue(tmp_path):
    img_path = tmp_path / "p.jpg"
    _make(str(img_path))
    from autoedit.edit import banding as banding_mod

    cfg = RunConfig(backend="stub", style="dramatic")
    orig_assess = banding_mod.assess
    try:
        banding_mod.assess = lambda s, e, thr=None, smooth=None: (0.40, "fail", 0.5)
        result = Pipeline.build(cfg).process_one(str(img_path), do_apply=True)[1]
    finally:
        banding_mod.assess = orig_assess

    assert result.needs_review
    assert "residual smooth-region banding" in result.review_reason
    assert any("smooth-region banding" in warning for warning in result.warnings)


def test_banding_reassessed_after_reference_matching(tmp_path):
    """Regression: the banding gate's final verdict must reflect the TRULY final pixels — after
    reference matching, not before. Reference matching is the last thing to touch out_rgb and can
    itself introduce banding a pre-reference-match check would never see (mirrors why chroma_guard
    is re-run post-reference-match)."""
    img_path = tmp_path / "p.jpg"
    ref_path = tmp_path / "ref.jpg"
    _make(str(img_path))
    _make(str(ref_path))
    from autoedit.edit import banding as banding_mod

    cfg = RunConfig(backend="stub", reference=str(ref_path), reference_strength=0.5)
    orig_assess = banding_mod.assess
    calls: list[int] = []

    def fake_assess(s, e, thr=None, smooth=None):
        calls.append(1)
        # First call (the pre-remediation-decision check) says clean; only the reassessment that
        # must run AFTER reference matching sees the final, actually-banded pixels.
        return (0.0, "pass", 0.5) if len(calls) == 1 else (0.30, "fail", 0.5)

    try:
        banding_mod.assess = fake_assess
        result = Pipeline.build(cfg).process_one(str(img_path), do_apply=True)[1]
    finally:
        banding_mod.assess = orig_assess

    assert len(calls) == 2, "a post-reference-match reassessment must run even when the first check passed"
    assert result.needs_review
    assert "residual smooth-region banding" in result.review_reason


def test_banding_warn_after_remediation_gets_small_penalty(tmp_path):
    """A gate that damped+reapplied once and STILL lands back in 'warn' worked hard — like
    gates.py's oversaturation 'worked hard' case, that's a small score penalty, not silence. A
    first-pass warn with NO remediation attempted (covered elsewhere) stays penalty-free."""
    img_path = tmp_path / "p.jpg"
    _make(str(img_path))
    from autoedit.edit import banding as banding_mod

    cfg = RunConfig(backend="stub", style="dramatic")
    orig_assess = banding_mod.assess

    def run(second_call_result):
        calls: list[int] = []

        def fake_assess(s, e, thr=None, smooth=None):
            calls.append(1)
            return (0.25, "reduce", 0.5) if len(calls) == 1 else second_call_result

        banding_mod.assess = fake_assess
        try:
            return Pipeline.build(cfg).process_one(str(img_path), do_apply=True)[1]
        finally:
            banding_mod.assess = orig_assess

    clean = run((0.0, "pass", 0.5))        # remediation fully worked
    still_warn = run((0.15, "warn", 0.5))  # remediation helped but not all the way

    assert not clean.needs_review and not still_warn.needs_review  # "warn" alone never forces review
    assert still_warn.quality_score < clean.quality_score
    assert abs((clean.quality_score - still_warn.quality_score) - 0.05) < 1e-6


def test_reference_is_decoded_once_per_run(tmp_path):
    img1, img2 = tmp_path / "a.jpg", tmp_path / "b.jpg"
    ref = tmp_path / "ref.jpg"
    _make(str(img1)); _make(str(img2)); _make(str(ref))
    import autoedit.pipeline as pl

    calls: list[str] = []
    orig = pl.load_image

    def counting(path, **kw):
        calls.append(str(path))
        return orig(path, **kw)

    pl.load_image = counting
    try:
        pipe = Pipeline.build(RunConfig(backend="stub", reference=str(ref)))
        pipe.process_one(str(img1), do_apply=True)
        pipe.process_one(str(img2), do_apply=True)
    finally:
        pl.load_image = orig
    assert calls.count(str(ref)) == 1, f"reference decoded {calls.count(str(ref))}x for 2 photos"


def test_pipeline_reference_mountain_highlight_records_composition(tmp_path):
    img_path = tmp_path / "source.jpg"
    ref_path = tmp_path / "reference.jpg"
    _make(str(img_path))

    src = np.asarray(PILImage.open(img_path).convert("RGB"), dtype=np.float32) / 255.0
    ref = src.copy()
    ref[44:76] = apply_ops(ref[44:76], {
        "exposure": 0.20,
        "whites": 22.0,
        "highlights": 12.0,
    })
    PILImage.fromarray((np.clip(ref, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8), "RGB").save(
        str(ref_path), quality=95)

    cfg = RunConfig(backend="stub", reference=str(ref_path), reference_strength=0.9)
    result = Pipeline.build(cfg).process_one(str(img_path), do_apply=False)[1]

    assert any(c.target == "reference_mountain_highlight" for c in result.composition)
    assert any("reference mountain highlight" in n for n in result.notes)


def test_post_region_stats_and_luma_notes(tmp_path):
    """The sidecar must show WHERE brightness moved: per-region stats measured on the edited
    pixels with the same masks, plus a 'name: luma a → b' note per region."""
    img_path = tmp_path / "p.jpg"
    _make(str(img_path))
    _, result = Pipeline.build(RunConfig(backend="stub")).process_one(str(img_path), do_apply=True)
    pre = {r.name for r in result.region_stats}
    post = {r.name for r in result.post_region_stats}
    assert post and post <= pre
    assert any("luma" in n and "→" in n for n in result.notes)
    assert result.post_edit_stats.band_bottom_p50 >= 0.0 and result.decode_ev == 0.0


def _noisy_photo(path, w, h, seed=3):
    rng = np.random.default_rng(seed)
    a = np.zeros((h, w, 3), np.float32)
    a[: h * 55 // 100] = [100, 140, 200]
    a[h * 55 // 100:] = [60, 110, 70]
    yy, xx = np.mgrid[0:h, 0:w]
    a[(((xx - w / 2) / (w * .22)) ** 2 + ((yy - h * .62) / (h * .28)) ** 2) <= 1.0] = [200, 150, 120]
    a = np.clip(a + rng.normal(0, 6, a.shape), 0, 255).astype(np.uint8)
    PILImage.fromarray(a, "RGB").save(path, quality=95)


def _analysis(result):
    d = result.model_dump()
    return (d["scene"], d["confidence"], d["concepts"], d["global_settings"],
            [(m["target"], m["coverage"], m["confidence"], m["ops"]) for m in d["masks"]],
            [(r["name"], r["coverage"]) for r in d["region_stats"]],
            # noise_levels is measured on the full-size picture the pipeline decodes itself (F140), never on
            # a picture handed in, so it is not part of what the analysis picture decides
            {k: v for k, v in d["global_stats"].items() if k != "noise_levels"})


def test_a_given_analysis_picture_is_used(tmp_path):
    from autoedit.imageio import downscale_long_edge, load_image
    path = str(tmp_path / "big.jpg")
    _noisy_photo(path, 600, 400)
    cfg = RunConfig(backend="stub", analysis_long_edge=96)
    full = load_image(path)
    work = downscale_long_edge(full, 256)
    proxy = downscale_long_edge(full, 96)

    _, ref = Pipeline.build(cfg).process_one(path, do_apply=False)
    _, given = Pipeline.build(cfg).process_one(path, do_apply=False, image=work, proxy=proxy)
    _, plain = Pipeline.build(cfg).process_one(path, do_apply=False, image=work)
    assert _analysis(given) == _analysis(ref)
    assert _analysis(plain) != _analysis(ref)      # the test bites

    # shape case: the 256 copy gives an analysis picture one pixel shorter than the original's
    # (601 x 400, analysis 100: (67, 100) against (66, 100))
    path2 = str(tmp_path / "odd.jpg")
    _noisy_photo(path2, 601, 400)
    cfg2 = RunConfig(backend="stub", analysis_long_edge=100)
    full2 = load_image(path2)
    work2 = downscale_long_edge(full2, 256)
    proxy2 = downscale_long_edge(full2, 100)
    assert downscale_long_edge(work2, 100).rgb.shape != proxy2.rgb.shape
    _, res = Pipeline.build(cfg2).process_one(path2, do_apply=True, image=work2, proxy=proxy2)
    assert res.post_region_stats
    assert res.post_edit_stats is not None
