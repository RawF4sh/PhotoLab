"""Deterministic, source-relative audit shared by experiments and unattended exports.

This is a safety instrument, not an aesthetic score. Full-resolution clipping/finite
checks are chunked; global statistics and banding use a deterministic <=1024px sample.
Encoded texture uses corresponding native patches and rounded RGB8 values, so float
differences or JPEG noise cannot masquerade as retained photographic information.
"""
from __future__ import annotations

from pathlib import Path
from copy import deepcopy
from dataclasses import dataclass
import tomllib
from numbers import Integral, Real

import numpy as np

from .imageio import Image, luma
from . import stats, tonemetrics


_INTEGER_FIELDS = {"schema_version", "max_metric_edge", "chunk_rows", "texture_min_pairs", "ridge_min_crossings",
                   "artifact_patch_size", "artifact_grid"}
_NUMERIC_FIELDS = _INTEGER_FIELDS | {
    "shadow_level", "highlight_level", "clip_budget", "shadow_clip_budget", "dark_source",
    "dark_regress", "sat_delta", "chroma_delta", "banding_fail", "texture_high_min",
    "texture_high_max", "texture_max_step_codes", "texture_min_retention",
    "texture_max_new_plateau", "halo_delta", "halo_percentile", "neutral_chroma_max",
    "neutral_luma_min", "neutral_luma_max", "finite_tolerance", "ridge_radius", "ridge_percentile", "ridge_delta",
    "light_clip_fraction", "light_dull_level", "skin_colour_delta", "skin_colour_percentile",
    "dulled_white_share", "flat_run_tolerance", "flat_run_rise", "flat_run_share",
}


def _validate_quality_config(cfg: dict) -> dict:
    """Reject invalid safety configuration before any comparisons can fail open.

    TOML accepts nan/inf, and comparisons against NaN are always false. Keep valid
    values unchanged: this validates the existing thresholds, it does not tune them.
    """
    for key, value in cfg.items():
        if key in ("preserve_exposure", "richer", "auto_checks"):
            if not isinstance(value, bool):
                raise ValueError(f"quality {key} must be a boolean")
            continue
        if key == "remediation_factors":
            if not isinstance(value, (list, tuple)):
                raise ValueError("quality remediation_factors must be a list of numbers")
            if any(isinstance(v, bool) or not isinstance(v, Real) or not np.isfinite(v)
                   or not 0 <= v <= 1 for v in value):
                raise ValueError("quality remediation_factors must contain finite numbers in [0, 1]")
            continue
        if key not in _NUMERIC_FIELDS:
            raise ValueError(f"unknown quality configuration key: {key}")
        if isinstance(value, bool) or not isinstance(value, Real) or not np.isfinite(value):
            raise ValueError(f"quality {key} must be a finite number")
        if value < 0:
            raise ValueError(f"quality {key} must be nonnegative")
        if key in _INTEGER_FIELDS and (not isinstance(value, Integral) or value < 1):
            raise ValueError(f"quality {key} must be a positive integer")
    if cfg["schema_version"] != 1:
        raise ValueError("unsupported quality configuration schema_version")
    for low, high in (("shadow_level", "highlight_level"),
                      ("texture_high_min", "texture_high_max"),
                      ("neutral_luma_min", "neutral_luma_max")):
        if not 0 <= cfg[low] < cfg[high] <= 1:
            raise ValueError(f"quality {low}/{high} must be ordered within [0, 1]")
    for field in ("halo_percentile", "ridge_percentile", "skin_colour_percentile"):
        if cfg[field] > 100:
            raise ValueError(f"quality {field} must be within [0, 100]")
    if not 0 < cfg["ridge_radius"] < 0.5:
        raise ValueError("quality ridge_radius must be a positive fraction smaller than half the frame")
    if cfg["light_clip_fraction"] > 1:
        raise ValueError("quality light_clip_fraction must be within [0, 1]")
    if cfg["light_dull_level"] > cfg["highlight_level"]:
        raise ValueError("quality light_dull_level must not exceed highlight_level")
    for field in ("dulled_white_share", "flat_run_tolerance", "flat_run_rise", "flat_run_share"):
        if cfg[field] > 1:
            raise ValueError(f"quality {field} must be within [0, 1]")
    return cfg


def load_quality_config(path=None) -> dict:
    default = Path(__file__).with_name("configs") / "quality.toml"
    with default.open("rb") as fh:
        cfg = tomllib.load(fh)
    if path is not None:
        with Path(path).open("rb") as fh:
            cfg.update(tomllib.load(fh))
    if "richer" in cfg:
        # Only a style's declared intent may skip the relative colour check, per result
        # (quality_runner.style_thresholds). A config file would switch it off for every run.
        raise ValueError("quality richer is declared by a style, not in a quality config file")
    if "auto_checks" in cfg:
        # Only Auto's fault check asks for Auto's own checks. A config file would switch them on for every run.
        raise ValueError("quality auto_checks is declared by Auto's fault check, not in a quality config file")
    return _validate_quality_config(cfg)


def _rgb(value):
    return np.asarray(getattr(value, "rgb", value))


def _sample(source, masks, cfg):
    stride = max(1, int(np.ceil(max(source.shape[:2]) / cfg["max_metric_edge"])))
    steps = tuple(min(stride, max(1, size // 3)) for size in source.shape[:2])
    sample = source[::steps[0], ::steps[1]].astype(np.float32)
    sampled_masks, failures = {}, []
    for name, mask in (masks or {}).items():
        mask = np.asarray(mask)
        if mask.ndim != 2 or not mask.size or not np.isfinite(mask).all():
            failures.append(f"invalid_mask:{name}")
            continue
        yy = np.minimum(np.arange(sample.shape[0]) * steps[0] * mask.shape[0] // source.shape[0], mask.shape[0]-1)
        xx = np.minimum(np.arange(sample.shape[1]) * steps[1] * mask.shape[1] // source.shape[1], mask.shape[1]-1)
        sampled_masks[name] = mask[np.ix_(yy, xx)] > 0.5
    return sample, sampled_masks, failures, steps


@dataclass(frozen=True)
class PreparedQualitySource:
    """Cache of source-only statistics; assess validates sampled pixels/masks/config before reuse."""
    shape: tuple
    thresholds: dict
    sample: np.ndarray
    masks: dict
    stats: object
    regions: dict
    luminance: np.ndarray
    neutral: np.ndarray
    smooth: np.ndarray


def prepare_quality_source(source, masks=None, thresholds=None) -> PreparedQualitySource:
    """Prepare repeat assessments of one source without changing any safety thresholds.

    Only sampled source facts are cached. Full-pixel finite/clipping scans and encoded
    native-patch measurements still run for every candidate. Incompatible reuse raises.
    """
    from .edit.banding import smooth_region_mask
    cfg = _validate_quality_config({**load_quality_config(), **(thresholds or {})})
    source = _rgb(source)
    if source.ndim != 3 or source.shape[-1] != 3 or min(source.shape[:2]) < 3 or not np.isfinite(source).all():
        raise ValueError("prepared source must be a finite HxWx3 array")
    sample, sampled_masks, failures, _ = _sample(source, masks, cfg)
    if failures:
        raise ValueError("; ".join(failures))
    measured, regions = stats.compute(Image(rgb=sample), sampled_masks)
    lum = luma(sample)
    neutral = ((sample.max(axis=-1)-sample.min(axis=-1) < cfg["neutral_chroma_max"])
               & (lum > cfg["neutral_luma_min"]) & (lum < cfg["neutral_luma_max"]))
    return PreparedQualitySource(source.shape, deepcopy(cfg), sample, sampled_masks, measured,
                                 regions, lum, neutral, smooth_region_mask(lum))


def _texture(source, output, cfg, masks=None, sampled_luma=None):
    """Source-correlated encoded differences in bounded corresponding native patches."""
    h, w = source.shape[:2]
    size = int(cfg["artifact_patch_size"])
    ys = np.unique(np.linspace(0, max(0, h-size), int(cfg["artifact_grid"]), dtype=int))
    xs = np.unique(np.linspace(0, max(0, w-size), int(cfg["artifact_grid"]), dtype=int))
    positions = {(int(y), int(x)) for y in ys for x in xs}
    for mask in (masks or {}).values():
        yy, xx = np.nonzero(mask)
        if not yy.size:
            continue
        centers = [(int(np.median(yy)), int(np.median(xx)))]
        if sampled_luma is not None:
            high = mask & (sampled_luma >= cfg["texture_high_min"]) & (sampled_luma <= cfg["texture_high_max"])
            if high.any():
                detail = np.zeros_like(sampled_luma)
                detail[:, 1:] += np.abs(np.diff(sampled_luma, axis=1))
                detail[1:] += np.abs(np.diff(sampled_luma, axis=0))
                centers.append(np.unravel_index(np.argmax(np.where(high, detail, -1)), high.shape))
                centers.append(np.unravel_index(np.argmax(np.where(high, sampled_luma, -1)), high.shape))
        for cy, cx in centers:
            positions.add((int(np.clip(cy*h/mask.shape[0]-size/2, 0, max(0,h-size))),
                           int(np.clip(cx*w/mask.shape[1]-size/2, 0, max(0,w-size)))))
    reports = []
    for y, x in sorted(positions):
        a = luma(source[y:y+size, x:x+size])
        aq = luma(np.rint(source[y:y+size, x:x+size] * 255))
        bq = luma(np.rint(output[y:y+size, x:x+size] * 255))
        high = (a >= cfg["texture_high_min"]) & (a <= cfg["texture_high_max"])
        # A sub-code ramp moves its quantization transitions after even a benign
        # affine edit. Comparing only those adjacent transitions mistakes phase
        # changes for destruction. Choose the shortest dyadic lag that spans a
        # real source code of contrast, independently of either quantized phase.
        # Fine source detail stays at lag one; shallow ramps use larger spans.
        lag = 1
        aa = bb = np.empty(0, np.float32)
        while lag < max(a.shape):
            da, db = [], []
            for axis in (0, 1):
                if a.shape[axis] <= lag:
                    continue
                lower, upper = [slice(None), slice(None)], [slice(None), slice(None)]
                lower[axis], upper[axis] = slice(None, -lag), slice(lag, None)
                lower, upper = tuple(lower), tuple(upper)
                source_delta = (a[upper] - a[lower]) * 255
                delta_a, delta_b = aq[upper] - aq[lower], bq[upper] - bq[lower]
                mask = high[upper] & high[lower]
                mask &= ((np.abs(source_delta) >= 1)
                         & (np.abs(source_delta) <= cfg["texture_max_step_codes"]))
                da.append(delta_a[mask]); db.append(delta_b[mask])
            aa, bb = np.concatenate(da), np.concatenate(db)
            if aa.size >= cfg["texture_min_pairs"]:
                break
            lag *= 2
        if aa.size < cfg["texture_min_pairs"]:
            continue
        retention = float(np.dot(aa, bb) / max(float(np.dot(aa, aa)), 1e-12))
        plateau = float((np.abs(bb) < 1).mean())
        reports.append({"x": int(x), "y": int(y), "pairs": int(aa.size), "lag_pixels": lag,
                        "retention": retention, "new_plateau": plateau})
    return {"available": bool(reports), "patches": reports, "patches_examined": len(positions),
            "sampling": "grid plus mask centers and sampled highlight/detail extrema; not exhaustive",
            "measurement": "shortest dyadic lag with source contrast >= one code; RGB8 endpoint differences",
            "plateau_review": any(r["new_plateau"] > cfg["texture_max_new_plateau"] for r in reports),
            "minimum_retention": min((r["retention"] for r in reports), default=None),
            "maximum_new_plateau": max((r["new_plateau"] for r in reports), default=None)}


def sky_edge_halo(before_luma, after_luma, masks, cfg):
    """New light above both flanks of the sky edge, discounted by an existing rim at the same pixel.

    Probe horizontal and vertical crossings so a steep ridge or building edge counts too.
    Ignore frame edges and short slivers that do not have sky and land on opposite flanks.
    Sky and cloud are joined before probing their boundary.
    """
    regions = [masks[name] for name in ("sky", "cloud") if name in masks]
    if not regions:
        return None
    sky = np.logical_or.reduce(regions)
    radius = max(2, round(cfg["ridge_radius"] * max(sky.shape)))
    wing = max(1, radius // 3)
    offsets = np.arange(-radius, radius + 1)[:, None]
    scores = []
    for before, after, mask in ((before_luma, after_luma, sky), (before_luma.T, after_luma.T, sky.T)):
        y, x = np.nonzero(mask[1:] != mask[:-1])
        inside = (y >= radius) & (y + radius < mask.shape[0])
        y, x = y[inside], x[inside]
        across = (mask[y-radius, x] == mask[y, x]) & (mask[y+radius, x] == mask[y+1, x])
        y, x = y[across], x[across]
        # Cap scratch memory even on an exceptionally fragmented proxy mask.
        for i in range(0, y.size, 4096):
            rows = y[i:i+4096][None, :] + offsets
            cols = x[i:i+4096]
            def excess(luminance):
                profile = luminance[rows, cols]
                flank = np.maximum(profile[:wing].mean(axis=0), profile[-wing:].mean(axis=0))
                return profile[radius//2:-(radius//2)] - flank
            introduced = excess(after) - np.maximum(0.0, excess(before))
            scores.append(np.maximum(0.0, introduced.max(axis=0)))
    if sum(arr.size for arr in scores) < cfg["ridge_min_crossings"]:
        return None
    return float(np.percentile(np.concatenate(scores), cfg["ridge_percentile"]))


def _protected_regions(source, output, masks, cfg, metrics, failures):
    """Small lights and changes to skin colour can be invisible in frame-wide statistics."""
    from .edit.oklab import linear_to_oklab
    from .imageio import srgb_to_linear

    for name in ("sun", "lights"):
        mask = masks.get(name)
        if mask is not None and mask.any():
            high = cfg["highlight_level"]
            newly_blown = (luma(source[mask]) <= high) & (luma(output[mask]) > high)
            fraction = float(newly_blown.mean())
            metrics[f"{name}_newly_blown_fraction"] = fraction
            if fraction > cfg["light_clip_fraction"]:
                failures.append(f"blown_light_source:{name}")
            dulled = (luma(source[mask]) > high) & (luma(output[mask]) < cfg["light_dull_level"])
            fraction = float(dulled.mean())
            metrics[f"{name}_dulled_fraction"] = fraction
            if fraction > cfg["light_clip_fraction"]:
                failures.append(f"dulled_light_source:{name}")
    for name in ("skin", "face"):
        mask = masks.get(name)
        if mask is not None and mask.any():
            original = linear_to_oklab(srgb_to_linear(source[mask]))
            edited = linear_to_oklab(srgb_to_linear(output[mask]))
            chromatic_distance = np.linalg.norm(edited[:, 1:] - original[:, 1:], axis=1)
            shift = float(np.percentile(chromatic_distance, cfg["skin_colour_percentile"]))
            metrics[f"{name}_colour_shift"] = shift
            if shift > cfg["skin_colour_delta"]:
                failures.append(f"skin_colour_shift:{name}")


def _auto_faults(source, output, cfg, metrics, failures):
    """Two faults of a strong regional edit that no other check reads (F62 ticket 31).

    What is white in the source must stay white, anywhere in the frame. And a short run of
    pixels that the source shows flat must come out flat: an edit that moves its two ends
    apart has drawn an edge the photograph does not have (a mask over the wrong pixels, a rim
    beside an edge, a patch). Both read the sampled pictures and no mask.
    """
    before, after = luma(source), luma(output)
    dulled = float(((before > cfg["highlight_level"]) & (after < cfg["light_dull_level"])).mean())
    metrics["dulled_white_fraction"] = dulled
    if dulled > cfg["dulled_white_share"]:
        failures.append("dulled_white")
    reach = max(2, round(cfg["ridge_radius"] * max(source.shape[:2])))
    broken = runs = 0
    for a, b, level in ((source, output, before),
                        (source.transpose(1, 0, 2), output.transpose(1, 0, 2), before.T)):
        size = a.shape[0] - reach
        if size < 1:
            continue
        high, low, total = a[:size].copy(), a[:size].copy(), level[:size].astype(np.float64)
        for k in range(1, reach + 1):
            np.maximum(high, a[k:k + size], out=high)
            np.minimum(low, a[k:k + size], out=low)
            total += level[k:k + size]
        # Flat for its own level: a dark run is held to a tighter band than a bright one, so
        # lifted shadow texture is not read as an edge.
        flat = (high - low).max(axis=-1) <= cfg["flat_run_tolerance"] * total / (reach + 1)
        rise = np.abs((b[reach:] - b[:size]) - (a[reach:] - a[:size])).max(axis=-1)
        broken += int((flat & (rise > cfg["flat_run_rise"])).sum())
        runs += flat.size
    metrics["flat_runs_broken"] = broken / runs if runs else 0.0
    if metrics["flat_runs_broken"] > cfg["flat_run_share"]:
        failures.append("flat_area_made_uneven")


def assess_pixels(source, output, masks=None, thresholds=None, prepared=None) -> dict:
    """Return {passed, failures, metrics, scopes}; never modify either RGB input.

    Inputs are matching HxWx3 float sRGB arrays (or Image objects). Masks may be
    native size or proxy size; they are sampled by nearest neighbor. Explicit
    preserve_exposure suppresses only the relative darkness check, never clipping.
    Invalid pixels or shapes fail closed without feeding NaNs into statistics.
    """
    cfg = _validate_quality_config({**load_quality_config(), **(thresholds or {})})
    a, b = _rgb(source), _rgb(output)
    failures = []
    metrics = {"source_shape": list(a.shape), "output_shape": list(b.shape)}
    result = {"passed": False, "failures": failures, "metrics": metrics,
              "scopes": {"clipping": "all pixels, chunked", "global": "deterministic spatial sample",
                         "texture": "native patches, RGB8 luminance differences",
                         "banding": "source-relative sampled smooth regions",
                         "halo": "sampled mask-boundary curvature and new bright rim across the sky edge"}}
    if a.shape != b.shape or a.ndim != 3 or a.shape[-1] != 3 or min(a.shape[:2]) < 3:
        failures.append("invalid_shape")
        return result
    total = a.shape[0] * a.shape[1]
    counts = {key: 0 for key in ("source_invalid", "output_invalid", "source_out_of_range", "output_out_of_range")}
    clip = {f"{phase}_{kind}_{end}": 0 for phase in ("source", "output", "new")
            for kind in ("luma", "rgb") for end in ("high", "low")}
    for y in range(0, a.shape[0], int(cfg["chunk_rows"])):
        aa, bb = a[y:y+int(cfg["chunk_rows"])], b[y:y+int(cfg["chunk_rows"])]
        for label, values in (("source", aa), ("output", bb)):
            counts[f"{label}_invalid"] += int((~np.isfinite(values).all(axis=-1)).sum())
            counts[f"{label}_out_of_range"] += int(((values < -cfg["finite_tolerance"]) |
                                                    (values > 1 + cfg["finite_tolerance"])).any(axis=-1).sum())
        for kind in ("luma", "rgb"):
            x, z = (luma(aa), luma(bb)) if kind == "luma" else (aa, bb)
            for end, op, level in (("high", np.greater, cfg["highlight_level"]),
                                   ("low", np.less, cfg["shadow_level"])):
                pre, post = op(x, level), op(z, level)
                # Count per-channel crossings before collapsing to a pixel fraction:
                # an already clipped green channel does not excuse newly clipping red.
                new = post & ~pre
                if kind == "rgb":
                    pre, post, new = pre.any(axis=-1), post.any(axis=-1), new.any(axis=-1)
                for phase, mask in (("source", pre), ("output", post), ("new", new)):
                    clip[f"{phase}_{kind}_{end}"] += int(mask.sum())
    metrics.update(counts)
    metrics["clipping"] = {k: v / total for k, v in clip.items()}
    c = metrics["clipping"]
    for kind in ("luma", "rgb"):
        for end in ("high", "low"):
            c[f"delta_{kind}_{end}"] = c[f"output_{kind}_{end}"] - c[f"source_{kind}_{end}"]
            budget = cfg["clip_budget"] if end == "high" else cfg["shadow_clip_budget"]
            if c[f"new_{kind}_{end}"] > budget:
                failures.append(f"introduced_{kind}_{end}_clipping")
    for label, count in counts.items():
        if count:
            failures.append(label)
    if any(counts.values()):
        return result
    sa, sampled_masks, mask_failures, steps = _sample(a, masks, cfg)
    failures.extend(mask_failures)
    sb = b[::steps[0], ::steps[1]].astype(np.float32)
    if prepared is not None:
        if (prepared.shape != a.shape or prepared.thresholds != cfg or mask_failures
                or not np.array_equal(prepared.sample, sa) or set(prepared.masks) != set(sampled_masks)
                or any(not np.array_equal(prepared.masks[name], mask) for name, mask in sampled_masks.items())):
            raise ValueError("prepared quality source does not match source, masks, or thresholds")
        pre, regions_pre = prepared.stats, prepared.regions
    else:
        pre, regions_pre = stats.compute(Image(rgb=sa), sampled_masks)
    post, regions_post = stats.compute(Image(rgb=sb), sampled_masks)
    metrics.update(source=tonemetrics.from_global(pre), output=tonemetrics.from_global(post),
                   sample_shape=list(sa.shape), regions={name: {"source": rp.model_dump(),
                   "output": regions_post[name].model_dump()} for name, rp in regions_pre.items()})
    for label, measured in (("source", pre), ("output", post)):
        metrics[label].update(mean_chroma=float(measured.mean_chroma), warmth=float(measured.warmth),
                              mean_sat=float(measured.mean_sat), mean_lum=float(measured.mean_lum),
                              detail_rms=float(measured.detail_rms))
    comparison = tonemetrics.compare(metrics["source"], metrics["output"],
                                    dark_source=cfg["dark_source"], dark_regress=cfg["dark_regress"],
                                    clip_budget=cfg["clip_budget"], shadow_clip_budget=cfg["shadow_clip_budget"])
    metrics["comparison"] = comparison
    if comparison["dark_made_darker"] and not cfg.get("preserve_exposure", False):
        failures.append("dark_made_darker")
    metrics["saturation_delta"] = float(post.mean_sat - pre.mean_sat)
    metrics["chroma_delta"] = float(post.mean_chroma - pre.mean_chroma)
    metrics["warmth_delta"] = float(post.warmth - pre.warmth)
    neutral = prepared.neutral if prepared is not None else (
        (sa.max(axis=-1)-sa.min(axis=-1) < cfg["neutral_chroma_max"])
        & (luma(sa) > cfg["neutral_luma_min"]) & (luma(sa) < cfg["neutral_luma_max"]))
    metrics["neutral_wb_delta"] = (np.median((sb - sb.mean(axis=-1, keepdims=True))[neutral]
                                                   - (sa - sa.mean(axis=-1, keepdims=True))[neutral], axis=0).tolist()
                                   if neutral.any() else None)
    if not cfg.get("richer") and (metrics["saturation_delta"] > cfg["sat_delta"] or metrics["chroma_delta"] > cfg["chroma_delta"]):
        failures.append("excessive_color_increase")
    from .edit.banding import banding_score, smooth_region_mask
    al, bl = prepared.luminance if prepared is not None else luma(sa), luma(sb)
    smooth = prepared.smooth if prepared is not None else smooth_region_mask(al)
    metrics["banding_increase"] = banding_score(al, bl, smooth)
    if metrics["banding_increase"] > cfg["banding_fail"]:
        failures.append("severe_new_banding")
    texture = _texture(a, b, cfg, sampled_masks, al)
    metrics["highlight_texture"] = texture
    if texture["available"] and any(r["retention"] < cfg["texture_min_retention"] for r in texture["patches"]):
        failures.append("encoded_highlight_texture_loss")
    boundary = np.zeros(al.shape, bool)
    for mask in sampled_masks.values():
        boundary[1:] |= mask[1:] != mask[:-1]
        boundary[:, 1:] |= mask[:, 1:] != mask[:, :-1]
    residual = bl - al
    curvature = np.zeros(al.shape, np.float32)
    curvature[1:-1, 1:-1] = np.abs(4*residual[1:-1, 1:-1] - residual[:-2, 1:-1]
                                  - residual[2:, 1:-1] - residual[1:-1, :-2] - residual[1:-1, 2:])
    metrics["boundary_curvature_p99"] = float(np.percentile(curvature[boundary], cfg["halo_percentile"])) if boundary.any() else None
    if boundary.any() and metrics["boundary_curvature_p99"] > cfg["halo_delta"]:
        failures.append("severe_region_boundary_artifact")
    ridge = sky_edge_halo(al, bl, sampled_masks, cfg)
    metrics["sky_edge_halo"] = ridge
    if ridge is not None and ridge > cfg["ridge_delta"]:
        failures.append("sky_edge_halo")
    _protected_regions(sa, sb, sampled_masks, cfg, metrics, failures)
    if cfg.get("auto_checks"):
        _auto_faults(sa, sb, cfg, metrics, failures)
    result["passed"] = not failures
    return result


def added_faults(source, output, masks, thresholds, baseline, first=None):
    """Split the output's failures into (added, inherited) relative to a baseline render.

    A failure the baseline already has against the source is inherited when the step from the
    baseline to the output passes the same check. Everything else is added.
    """
    if first is None:
        first = assess_pixels(source, output, masks, thresholds)
    names = list(first["failures"])
    if not names or baseline is None:
        return names, []
    base = assess_pixels(source, baseline, masks, thresholds)
    if not set(names) & set(base["failures"]):
        return names, []
    own = assess_pixels(baseline, output, masks, thresholds)
    if not all("comparison" in r["metrics"] for r in (first, base, own)):
        return names, []   # an unmeasured report inherits nothing
    floor = {**load_quality_config(), **(thresholds or {})}["texture_min_retention"]

    def low(report):
        return {(p["x"], p["y"]) for p in report["metrics"]["highlight_texture"]["patches"]
                if p["retention"] < floor}

    def inherited_name(name):
        if name not in base["failures"] or name in own["failures"]:
            return False
        return name != "encoded_highlight_texture_loss" or low(first) <= low(base)

    added, inherited = [], []
    for name in names:
        (inherited if inherited_name(name) else added).append(name)
    return added, inherited
