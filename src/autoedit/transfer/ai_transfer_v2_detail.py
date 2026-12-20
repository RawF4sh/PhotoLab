"""Registered, signed luminance detail for Transfer V2.

Inputs share the ORIGINAL coordinate grid at the reference's actual resolution.
This module does no registration and never certifies alignment from image size.
The caller supplies separately verified detail confidence. Retouch preserves
source-only structures; explicit restoration may replace matched-scale texture.
Restored/generated detail is a reconstruction, not historical evidence.
"""
from __future__ import annotations

import cv2
import numpy as np


VERSION = "ai-transfer-v2-detail-4"
RETOUCH_SIGMAS = (.7, 1.4, 2.8, 5.6, 11.2)
RESTORE_SIGMAS = (.7, 1.4, 2.8, 5.6, 11.2, 22.4)


def _blur(array, sigma):
    return cv2.GaussianBlur(np.asarray(array, np.float32), (0, 0), float(sigma),
                            borderType=cv2.BORDER_REFLECT_101)


def _valid_blur(array, valid, sigma):
    """Normalized convolution with no samples invented outside overlap.

    Source, base, and reference must use the SAME support. Black placeholders
    outside the registered reference otherwise masquerade as strong edges and
    leak into valid detail bands, even when final compositing masks those pixels.
    """
    weight = np.asarray(valid, np.float32)
    numerator = cv2.GaussianBlur(np.asarray(array, np.float32)*weight, (0, 0),
                                 float(sigma), borderType=cv2.BORDER_CONSTANT)
    denominator = cv2.GaussianBlur(weight, (0, 0), float(sigma),
                                   borderType=cv2.BORDER_CONSTANT)
    return np.divide(numerator, denominator, out=np.zeros_like(numerator),
                     where=denominator > 1e-7)


def _luminance(rgb):
    array = np.asarray(rgb)
    if array.ndim != 3 or array.shape[2] != 3:
        raise ValueError("Detail inputs must be RGB arrays")
    if array.dtype == np.uint8:
        array = array.astype(np.float32)/255.
    elif np.issubdtype(array.dtype, np.floating):
        if not np.isfinite(array).all() or array.min() < 0 or array.max() > 1:
            raise ValueError("Floating RGB detail inputs must be finite in [0, 1]")
        array = array.astype(np.float32)
    else:
        raise ValueError("Detail inputs must be RGB8 or floating RGB in [0, 1]")
    return cv2.cvtColor(array, cv2.COLOR_RGB2LAB)[..., 0]


def _field(value, shape, name):
    array = np.asarray(value, np.float32)
    if array.shape != shape or not np.isfinite(array).all():
        raise ValueError(f"{name} must be a finite field on the registered work grid")
    if array.min() < 0 or array.max() > 1:
        raise ValueError(f"{name} must be in [0, 1]")
    return array


def _correspondence(source, reference, mode, valid=None):
    # In restoration a dust/scratch ridge must not itself veto its removal.
    # Compare broader shapes there. This is additional to, never a substitute
    # for, the caller's checked local registration.
    # Retouch may contain cleaner reconstructed panes than the soft original.
    # Verify the surrounding structural arrangement, not equality of each old
    # blurry fine edge. Checked local registration still supplies hard failures.
    fine, coarse, window = (2.8, 16., 8.) if mode == "restore" else (2.4, 12., 6.)
    valid = np.ones(source.shape, np.float32) if valid is None else valid
    a = _valid_blur(source, valid, fine)-_valid_blur(source, valid, coarse)
    b = _valid_blur(reference, valid, fine)-_valid_blur(reference, valid, coarse)
    aa, bb, ab = (_valid_blur(x, valid, window) for x in (a*a, b*b, a*b))
    corr = ab/np.sqrt(np.maximum(aa*bb, 1e-7))
    signal = np.sqrt(np.maximum(aa, 0))
    if mode == "restore":
        structure = np.clip((corr+.05)/.65, 0, 1)
        # Clean smooth paper/background may be denoised, not populated with
        # arbitrary new contrast. Flat-to-flat areas need no shape evidence.
        both_flat = (aa < .10) & (bb < .10)
        structure = np.where(both_flat, 1., structure)
    else:
        structure = np.clip((corr-.15)/.65, 0, 1)
        structure *= np.clip((signal-.08)/.35, 0, 1)
    return structure.astype(np.float32), corr.astype(np.float32)


def _source_only_structures(source, reference, valid=None):
    """Protect coherent source structures absent even from nearby reference.

    Pointwise differences misclassify cleaned/shifted window panes as missing
    objects. Require a lack of fine AND wider reference energy in a small
    neighbourhood; a wholly removed crane/line against sky still qualifies.
    """
    valid = np.ones(source.shape, np.float32) if valid is None else valid
    a = source-_valid_blur(source, valid, 1.1)
    b = reference-_valid_blur(reference, valid, 1.1)
    noise_samples = np.abs(source-_valid_blur(source, valid, .6))[valid > 0]
    noise = float(np.median(noise_samples)/.6745) if noise_samples.size else 0.
    energy_a = np.sqrt(np.maximum(_valid_blur(a*a, valid, 1.3), 0))
    energy_b = np.sqrt(np.maximum(_valid_blur(b*b, valid, 1.3), 0))
    coarse_a = _valid_blur(source, valid, 1.1)-_valid_blur(source, valid, 5.)
    coarse_b = _valid_blur(reference, valid, 1.1)-_valid_blur(reference, valid, 5.)
    broad_a = np.sqrt(np.maximum(_valid_blur(coarse_a*coarse_a, valid, 2.), 0))
    broad_b = np.sqrt(np.maximum(_valid_blur(coarse_b*coarse_b, valid, 2.), 0))
    neighbourhood = np.ones((7, 7), np.uint8)
    nearby_fine = cv2.dilate(energy_b*valid, neighbourhood)
    nearby_broad = cv2.dilate(broad_b*valid, neighbourhood)
    absent = ((np.abs(a) > max(.65, noise*2.5)) & (energy_a > .35)
              & (nearby_fine < energy_a*.35)
              & (broad_a > .35) & (nearby_broad < broad_a*.45) & (valid > 0))
    expanded = cv2.dilate(absent.astype(np.uint8), np.ones((5, 5), np.uint8))
    # A hard zero remains at each detected structure. Feather only outside it.
    protection = np.maximum(expanded, _blur(expanded.astype(np.float32), 1.3))
    return np.clip(protection, 0, 1), noise


def _bands(luminance, sigmas, valid=None):
    valid = np.ones(luminance.shape, np.float32) if valid is None else valid
    previous = np.where(valid > 0, luminance, 0.)
    for sigma in sigmas:
        low = _valid_blur(luminance, valid, sigma)
        yield previous-low
        previous = low


def fit_detail(source_work, base_work, reference_work, valid, confidence,
               masks=None, mode="retouch", roi=None, architectural_details=False):
    """Return (model, audit), with additive L* residual on the registered grid.

    Native rendering: base_L + up(residual_luminance) + (up(native_detail_keep)-1)
    * (base_L - up(base_luminance_work)). The last term removes only justified
    excess source texture beyond the represented work-grid base. A Gaussian
    high-pass would overlap the already replaced finest bands and double-remove
    some source texture. All work fields must use the same pixel-centre sampler.
    """
    if mode not in ("retouch", "restore"):
        raise ValueError("Detail mode must be retouch or restore")
    if architectural_details and mode != "retouch":
        raise ValueError("Architectural detail reconstruction requires retouch mode")
    source, base, reference = map(_luminance, (source_work, base_work, reference_work))
    if source.shape != base.shape or source.shape != reference.shape:
        raise ValueError("Detail RGB arrays must share a registered grid")
    shape = source.shape
    valid = _field(valid, shape, "valid")
    confidence = _field(confidence, shape, "confidence")
    selection = np.ones(shape, np.float32) if roi is None else _field(roi, shape, "roi")
    masks = masks or {}
    masks = {name: _field(value, shape, "mask "+name) for name, value in masks.items()}
    overlap = (valid >= .99).astype(np.float32)
    structure, corr = _correspondence(source, reference, mode, overlap)
    support = np.minimum(confidence, _blur(confidence, 1.2))*(valid >= .99)*selection
    support *= structure
    protection = np.zeros(shape, np.float32)
    noise = 0.
    semantic = np.ones(shape, np.float32)
    if mode == "retouch":
        protection, noise = _source_only_structures(source, reference, overlap)
        support *= 1-protection
        for name, amount in (("sky", .18), ("water", .6), ("skin", .65), ("face", .75)):
            if name in masks:
                alpha = _blur(masks[name], 1.2)
                semantic *= 1-alpha*(1-amount)
    weight = support*semantic*(.92 if mode == "restore" else .82)
    architectural = np.zeros(shape, np.float32)
    if architectural_details and "building" in masks:
        # This explicitly requested reconstruction uses registration as an
        # admission test. Its opaque replacement is not enabled on low-confidence
        # fragments, uncertain large structure, erased source objects or people.
        # Fine reference panes may differ from the source's blurry bright lobes.
        admitted = ((masks["building"] >= .75) & (confidence >= .4)
                    & (corr >= .8) & (valid >= .99) & (protection < .01)
                    & (selection > 0))
        for key in ("person", "face", "skin"):
            if key in masks:
                admitted &= masks[key] < .1
        architectural = (_blur(admitted.astype(np.float32), 1.4)*admitted*selection).astype(np.float32)
    effective_weight = weight*(1-architectural)+architectural
    sigmas = RESTORE_SIGMAS if mode == "restore" else RETOUCH_SIGMAS
    residual = np.zeros(shape, np.float32)
    measurements = []
    for sigma, src_band, ref_band in zip(sigmas, _bands(base, sigmas, overlap), _bands(reference, sigmas, overlap)):
        # Signed replacement can remove old texture as well as add new detail.
        # The largest bands are still below the broad exposure/colour field.
        limit = (14. if mode == "restore" else 7.) + min(sigma, 12.)*.45
        delta = np.clip(ref_band-src_band, -limit, limit)*weight
        residual += delta
        measurements.append({"sigma_work": sigma, "mean_abs_delta_L": float(np.mean(np.abs(delta))),
                             "max_abs_delta_L": float(np.max(np.abs(delta)))})
    cap = 32. if mode == "restore" else 16.
    residual = (cap*np.tanh(residual/cap)).astype(np.float32)
    keep = np.ones(shape, np.float32)
    excess = np.zeros(shape, np.float32)
    architectural_attenuation = np.zeros(shape, np.float32)
    if architectural_details:
        # Explicit building reconstruction must replace the complete conflicting
        # work-grid pattern. Per-band clamps/tanh left the original bright lobes
        # in otherwise accepted panes. A convex reference-L target has neither
        # those remnants nor high-pass subtraction halos. All hard geometry,
        # semantic, ROI and missing-source-object guards are already in alpha.
        residual = ((1-architectural)*residual + architectural*(reference-base)).astype(np.float32)
        # Above-reference source detail is not automatically useful detail: a
        # native smear/noise residual can obscure the new panes after upsampling.
        # Suppress it only when resolved reference texture actually conflicts
        # with the base's represented texture. Identical/flat pairs keep it all.
        base_resolved = base-_valid_blur(base, overlap, 5.6)
        ref_resolved = reference-_valid_blur(reference, overlap, 5.6)
        conflict = base_resolved-ref_resolved
        conflict_rms = np.sqrt(np.maximum(_valid_blur(conflict*conflict, overlap, 2.4), 0))
        reference_fine = reference-_valid_blur(reference, overlap, .7)
        reference_rms = np.sqrt(np.maximum(_valid_blur(reference_fine*reference_fine, overlap, 2.4), 0))
        disagreement = np.clip((conflict_rms-.35)/1.2, 0, 1)
        resolved = np.clip((reference_rms-.25)/.75, 0, 1)
        architectural_attenuation = (architectural*disagreement*resolved).astype(np.float32)
        keep = 1-architectural_attenuation
    if mode == "restore":
        # Evidence for suppressing sub-reference source texture is local excess
        # roughness. A clean or more detailed reference never triggers removal.
        source_fine = base-_valid_blur(base, overlap, .7)
        ref_fine = reference-_valid_blur(reference, overlap, .7)
        source_energy = np.sqrt(np.maximum(_valid_blur(source_fine*source_fine, overlap, 3.), 0))
        ref_energy = np.sqrt(np.maximum(_valid_blur(ref_fine*ref_fine, overlap, 3.), 0))
        excess = np.clip((source_energy-ref_energy*1.15-.12)/(source_energy+.15), 0, 1)
        keep = (1-.85*excess*support).astype(np.float32)
    audit = {"version": VERSION, "mode": mode, "work_size": [shape[1], shape[0]],
             "method": "signed registered luminance band replacement on original coordinates",
             "work_resolution_policy": "caller supplies actual reference scale; no internal resize",
             "detail_boundary_policy": "all source/base/reference band and correspondence filters normalized on common valid overlap; no reflected reference pixels",
             "generated_details": True, "generated_historical_truth": False,
             "broad_luminance_replacement": bool(np.any(architectural > 0)), "bands": measurements,
             "supported_fraction": float(np.mean(support > .5)),
             "mean_weight": float(np.mean(weight)),
             "mean_effective_weight": float(np.mean(effective_weight)),
             "architectural_details_requested": bool(architectural_details),
             "architectural_reconstruction_fraction": float(np.mean(architectural > .5)),
             "architectural_admission": {"building_min": .75, "checked_detail_confidence_min": .4,
                 "coarse_structure_correlation_min": .8, "source_structure_protection_max": .01,
                 "valid_min": .99, "person_face_skin_max": .1,
                 "native_extra_detail_attenuated": bool(np.any(architectural_attenuation > 0)),
                 "matched_target": "exact registered reference luminance in admitted core; convex blend at boundary",
                 "band_clipping_in_core": False,
                 "native_attenuation_evidence": "conflicting work-resolved texture and non-flat reference fine texture",
                 "conflict_rms_L_start_full": [.35, 1.55],
                 "reference_fine_rms_L_start_full": [.25, 1.],
                 "native_suppression_fraction": float(np.mean(architectural_attenuation > .5))} if architectural_details else None,
             "mean_local_correlation": float(np.mean(corr[valid >= .99])) if (valid >= .99).any() else 0.,
             "source_only_structure_protected_fraction": float(np.mean(protection > .5)),
             "source_structure_test": "fine and wider reference energy absent from local neighbourhood",
             "source_noise_estimate_L": noise,
             "native_detail_keep_min": float(keep.min()),
             "native_detail_attenuated_fraction": float(np.mean(keep < .95)),
             "native_detail_residual": "native base minus identically sampled work-grid base",
             "roi_restricted": roi is not None,
             "limitation": "detail confidence is supplied by registration; a ready file does not establish requested sharpness"}
    model = {"residual_luminance": residual, "native_detail_keep": keep,
             "base_luminance_work": base.copy(), "work_shape": shape,
             "source_structure_protection": protection,
             "source_structure_core": (protection >= .99).astype(np.float32),
             "architectural_reconstruction": architectural,
             "architectural_native_attenuation": architectural_attenuation,
             "support": support.astype(np.float32), "audit": audit}
    return model, audit


def compose_luminance(native_base, sampled_work_base, sampled_detail, sampled_keep):
    """Compose already sampled fields; also works on an individual native tile.

    The caller owns sampling and final L*/RGB gamut clipping. With keep=0 this
    yields exactly the represented work base plus borrowed detail, while keep=1
    retains the native source detail. It never filters represented detail twice.
    """
    values = tuple(np.asarray(value, np.float32) for value in
                   (native_base, sampled_work_base, sampled_detail, sampled_keep))
    shape = values[0].shape
    if len(shape) != 2 or any(value.shape != shape or not np.isfinite(value).all() for value in values):
        raise ValueError("Sampled native detail fields must share a finite two-dimensional grid")
    base, work, residual, keep = values
    if keep.min() < 0 or keep.max() > 1:
        raise ValueError("Native source detail keep must be in [0, 1]")
    return base+residual+(keep-1.)*(base-work)


def source_roi_sharpen(rgb, roi, amount=.55, radius=1.2):
    """Modest source-only local sharpening; this is not missing-detail recovery.

    Intended for a separately reviewed candidate, never silently enabled because
    a reference failed a requested deblur. Returns (RGB8 image, audit).
    """
    if not 0 <= amount <= 1 or not .5 <= radius <= 2.5:
        raise ValueError("ROI sharpening amount/radius exceed conservative limits")
    luminance = _luminance(rgb)
    selection = _field(roi, luminance.shape, "roi")
    source = np.asarray(rgb)
    source_float = source.astype(np.float32)/255. if source.dtype == np.uint8 else source.astype(np.float32)
    lab = cv2.cvtColor(source_float, cv2.COLOR_RGB2LAB)
    detail = luminance-_blur(luminance, radius)
    noise = float(np.median(np.abs(luminance-_blur(luminance, .6)))/.6745)
    signal = np.clip((np.abs(detail)-noise*1.5)/(noise*2+.4), 0, 1)
    delta = np.clip(detail*amount*signal, -3., 3.)*selection
    kernel = np.ones((5, 5), np.uint8)
    low, high = cv2.erode(luminance, kernel), cv2.dilate(luminance, kernel)
    lab[..., 0] = np.clip(luminance+delta, low, high)
    result = np.clip(cv2.cvtColor(lab, cv2.COLOR_LAB2RGB)*255.+.5, 0, 255).astype(np.uint8)
    source_u8 = source if source.dtype == np.uint8 else np.clip(source*255.+.5, 0, 255).astype(np.uint8)
    result[selection == 0] = source_u8[selection == 0]
    return result, {"method": "source-only noise-limited local contrast sharpening",
                    "source_only_pixels": True, "generated_details": False,
                    "deblur_recovery_claimed": False, "noise_estimate_L": noise,
                    "amount": amount, "radius": radius,
                    "mean_abs_delta_L": float(np.mean(np.abs(delta)))}
