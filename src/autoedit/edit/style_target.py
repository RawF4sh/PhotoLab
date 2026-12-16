"""Fit ordinary settings to a range of measured photographic features on the analysis proxy."""

from __future__ import annotations

import math
import tomllib

import numpy as np

from ..imageio import luma
from .ops import OP_BOUNDS, apply_ops
from .reference import _format_moves, reference_features, rgb_to_lab

# Each control moves its associated feature upwards as the control increases.
CONTROLS = {"p50": "exposure", "p10": "shadows_ev", "p90": "highlights", "lstd": "contrast",
            "sat": "saturation", "chroma": "vibrance", "warmth": "temp", "tint": "tint",
            "detail": "clarity", "green_sat": "hsl_green_sat", "green_lum": "hsl_green_lum",
            "blue_sat": "hsl_blue_sat", "p99": "whites", "interquartile": "curve",
            "highlight_warmth": "grade_highlights_temp", "shadow_warmth": "grade_shadows_temp"}

# Why a goal measure ended where it did (F63), one per measure in `fit`'s record:
#   inside       it started inside its range, so nothing was asked of it
#   reached      the search stopped where its next step would carry the measure past its aim,
#                or the measure was at its aim when its turn came
#   limit        its control ran to, or stood at, the end of its travel, or the region forbids it
#   clipping     the next step clipped more pixels than the budget allows
#   white        the next step took a white of the original under the white hold (F66)
#   crossed      another control had carried it past its aim, and its own control did not bring it back
#   no_gain      a further step of its control brought the measures as a whole no nearer their aims
#   scaled_back  its control moved, and the check on the whole picture kept less of the plan, or none
REASONS = ("inside", "reached", "limit", "clipping", "white", "crossed", "no_gain", "scaled_back")


def features(rgb, mask=None, keys=None):
    """Reference features plus Auto's tonal range and split-colour measurements."""
    result = reference_features(rgb, mask, keys)
    needed = (CONTROLS.keys() if keys is None else keys) - result.keys()
    if not needed:
        return result
    sample = mask > 0.05 if mask is not None and mask.shape == rgb.shape[:2] else None
    samples = rgb[sample] if sample is not None and sample.sum() >= max(16, sample.size * .002) else rgb.reshape(-1, 3)
    lum = luma(samples)
    p25, p75, p99 = np.percentile(lum, (25, 75, 99))
    result.update(p99=float(p99), interquartile=float(p75 - p25))
    if {"highlight_warmth", "shadow_warmth"} & needed:
        warmth = rgb_to_lab(samples)[:, 2] / 100.0
        result["highlight_warmth"] = float(warmth[lum >= p75].mean())
        result["shadow_warmth"] = float(warmth[lum <= p25].mean())
    return result


def population(path, names):
    with open(path, "rb") as fh:
        data = tomllib.load(fh)
    result = {}
    for name in names:
        count = data[name].get("meta", {}).get("photos", 0)
        if type(count) is not int or count < 0:
            raise ValueError(f"{name}.meta.photos must be a nonnegative integer")
        result[name] = count
    return result


GOAL_TABLES = ("global", "sky", "land")     # the parts of the picture a saved Style's goal may hold (F70)
LAND_REGIONS = ("mountain", "grass", "trees", "foliage", "rock")   # regions that take the goal's land table
NEIGHBOUR_TOUCH = 0.10  # F138: regions touch when they share more than this of the shorter outline (not varied)
MAX_MEASURE = 2.0       # no measure leaves -2 to 2: each is a share of the range or a Lab coordinate over 100
MAX_PHOTOS = 1_000_000


def load(path, name, saved=False):
    """The goal table `name`. `saved`: it belongs to a Style saved from the user's edits (F70). That
    file can come from someone else, so every key and value is checked and an unknown one refuses
    the goal, as a look file does (F28); the limits are the constants above."""
    with open(path, "rb") as f:
        targets = tomllib.load(f)
    if name not in targets:
        raise ValueError(f"no local style target {name!r} in targets.toml")
    if not isinstance(targets[name], dict):
        raise ValueError(f"{name} must be a table")
    result = {}
    for region, body in targets[name].items():
        if region == "meta":
            if saved and not (isinstance(body, dict) and set(body) <= {"photos"}
                              and type(body.get("photos", 0)) is int and 0 <= body.get("photos", 0) <= MAX_PHOTOS):
                raise ValueError(f"{name}.meta holds photos, a whole number up to {MAX_PHOTOS}, and nothing else")
            continue
        if saved and region not in GOAL_TABLES:
            raise ValueError(f"{name}: unknown table {str(region)[:40]!r}; a saved style's goal holds "
                             f"{', '.join(GOAL_TABLES)}")
        if not isinstance(body, dict):
            raise ValueError(f"{name}.{region} must be a table")
        for feature, bounds in body.items():
            if feature == "hold" and type(bounds) is bool and not saved:
                continue
            if (feature not in CONTROLS or not isinstance(bounds, list) or len(bounds) != 2
                    or not all(type(v) in (int, float) and math.isfinite(v) for v in bounds)
                    or bounds[0] > bounds[1]
                    or (saved and not -MAX_MEASURE <= bounds[0] <= bounds[1] <= MAX_MEASURE)):
                raise ValueError(f"invalid style target {name}.{region}.{str(feature)[:40]}")
        result[region] = body
    return result


def check_limits(style_name, target, limits):
    """Refuse a target that moves a control the style gives no limit for."""
    for table in target.values():
        for measure in table:
            if measure != "hold" and CONTROLS[measure] not in limits:
                raise ValueError(f"{style_name}: the target moves {CONTROLS[measure]} (through {measure}) "
                                 "and the style sets no limit for it")


def _aimed(value, lo, hi, aim):
    """Where a measure is pulled: inside its range it stays, outside it aims `aim` of the width in from the edge."""
    if value < lo:
        return lo + aim * (hi - lo)
    if value > hi:
        return hi - aim * (hi - lo)
    return value


def clipping_ok(source, candidate, cfg, mask=None):
    """Use the native quality gate's newly clipped RGB and luma pixel budgets on this proxy."""
    if mask is not None:
        source, candidate = source[mask], candidate[mask]
    for a, b in ((source, candidate), (luma(source), luma(candidate))):
        for compare, level, budget in ((np.greater, cfg["highlight_level"], cfg["clip_budget"]),
                                       (np.less, cfg["shadow_level"], cfg["shadow_clip_budget"])):
            new = compare(b, level) & ~compare(a, level)
            if a.ndim == source.ndim and new.shape[-1] == 3:
                new = new.any(axis=-1)
            if np.mean(new) > budget:
                return False
    return True


def whites_ok(source, start, candidate, cfg, hold, mask=None):
    """What is white in the original stays white (F66), neither greyed nor tinted: of the pixels
    the white check counts (luma over `highlight_level` in the original), at most its share of
    the picture (`dulled_white_share`) may have a channel under `hold`, or further under it than
    `start`, the picture before this fit, has. `hold` 0 is no hold."""
    if not hold:
        return True
    white = luma(source) > cfg["highlight_level"]
    if mask is not None:
        white &= mask
    if not white.any():
        return True
    floor = np.minimum(hold, start[white].min(axis=-1))
    fallen = candidate[white].min(axis=-1) < floor - 1e-4
    return np.count_nonzero(fallen) <= cfg["dulled_white_share"] * white.size


def _loss(features, goals, ranges=None, held=(), width=False):
    """Sum of distances from the goals. `held` measures (F138, hold = "range") cost nothing inside
    their range and the distance to its nearer edge outside it. `width` counts each distance in
    widths of its own range."""
    total = 0.0
    for k, value in goals.items():
        if k in held:
            lo, hi = ranges[k]
            d = max(lo - features[k], features[k] - hi, 0.0)
        else:
            d = abs(features[k] - value)
        total += d / max(ranges[k][1] - ranges[k][0], 1e-3) if width else d
    return total


def _rows(goals, ranges, first, end, strength, aim, base, search, final, stops, kept):
    """`fit`'s record: one row per goal measure, measured on the sample the search reads. The aim is
    where the requested strength asks the measure to go; `kept` is the share of the plan the check on
    the whole picture let through (None: none of it)."""
    rows = []
    for key in goals:
        lo, hi = ranges[key]
        control = CONTROLS[key]
        before = float(base.get(control, 0.0))
        if lo <= first[key] <= hi:
            reason = "inside"
        elif kept != 1 and search.get(control, before) != before:
            reason = "scaled_back"
        else:
            reason = stops.get(key, "reached")
        rows.append({"measure": key, "range": [float(lo), float(hi)], "start": first[key],
                     "aim": first[key] + strength * (_aimed(first[key], lo, hi, aim) - first[key]),
                     "end": end[key], "control": control, "before": before,
                     "after": float(final.get(control, 0.0)), "reason": reason})
    return rows


def held_settings(settings, frame_ev, base_ev, ceiling=None):
    """Take back an additional frame lift, leaving a lamp's original highlight rolloff in place."""
    before = settings.get("exposure", 0.0)
    held = before - max(0.0, frame_ev - base_ev)
    if ceiling is not None:
        held = min(held, ceiling - frame_ev)
    if held == before:
        return settings
    return {**settings, "exposure": max(OP_BOUNDS["exposure"][0], held)}


def over_budget(regions, frame_ev, base_ev, cap, held=()):
    """One lift budget for the frame and a region (F59: 2 EV on a JPEG or an 8-bit preview).

    `fit` keeps its own search inside the budget. This finds what it cannot see: a lift the rules
    gave a region before the style raised the frame from `base_ev` to `frame_ev`. Such a region
    may keep `cap - frame_ev`, and never loses more than the frame gained, so the rules' own
    result is the floor. `held` regions are left to `held_settings`.
    Returns {region: (exposure now, exposure allowed)} for the regions to reduce."""
    lift = frame_ev - base_ev
    if cap is None or lift <= 0:
        return {}
    found = {}
    for name, settings in regions.items():
        ev = settings.get("exposure", 0.0)
        allowed = max(cap - frame_ev, ev - lift)
        if name not in held and ev > allowed:
            found[name] = (ev, allowed)
    return found


def bound_fit(frame, regions, base_frame, base_regions, limits):
    """Keep every Auto change in budget, both individually and over the affected region.

    An already extreme Simple setting is left alone if neither Auto layer moved that control.
    """
    moved_frame = {key for key, value in frame.items() if key in limits and value != base_frame.get(key, 0.0)}
    for key in moved_frame:
        frame[key] = float(np.clip(frame[key], -limits[key], limits[key]))
    for name, settings in regions.items():
        before = base_regions.get(name, {})
        for key, value in settings.items():
            if key not in limits or (key not in moved_frame and value == before.get(key, 0.0)):
                continue
            ceiling, over = limits[key], frame.get(key, 0.0)
            lo = max(OP_BOUNDS[key][0], -ceiling, -ceiling - over)
            hi = min(OP_BOUNDS[key][1], ceiling, ceiling - over)
            if lo <= hi:
                settings[key] = float(np.clip(value, lo, hi))


def touching(regions, share):
    """Pairs of regions that touch (F138). `regions` is [(name, bool mask)], arbitrated so no pixel is in two.
    Two touch when their pixels are neighbours (one step along a row or a column) along more than
    `share` of the shorter of their two outlines. An outline counts every neighbour step to a
    pixel of another region or of none. Returns {(a, b): share of the shorter outline}; the share
    counts each step from both sides, so a seam that is the whole of the shorter outline reads 0.5."""
    labels = np.zeros(regions[0][1].shape, np.int32)
    for i, (_, mask) in enumerate(regions, start=1):
        labels[mask] = i
    count = len(regions) + 1
    pair, outline = np.zeros((count, count)), np.zeros(count)
    for a, b in ((labels[:, :-1], labels[:, 1:]), (labels[:-1], labels[1:])):
        edge = a != b
        a, b = a[edge], b[edge]
        np.add.at(pair, (a, b), 1)
        np.add.at(pair, (b, a), 1)
        np.add.at(outline, a, 1)
        np.add.at(outline, b, 1)
    found = {}
    for i in range(1, count):
        for j in range(i + 1, count):
            shorter = min(outline[i], outline[j])
            if pair[i, j] and shorter and pair[i, j] / 2 / shorter > share:
                found[(regions[i - 1][0], regions[j - 1][0])] = float(pair[i, j] / 2 / shorter)
    return found


def exposure_gaps(settings, pairs):
    return {pair: settings.get(pair[0], {}).get("exposure", 0.0) - settings.get(pair[1], {}).get("exposure", 0.0)
            for pair in pairs}


def limit_neighbours(settings, base, pairs, limit):
    """Regions that touch are not left further apart in exposure than `limit` EV (F138). The frame's
    exposure is in both, so it cancels. The brighter region gives way down, the darker one up, each
    in proportion to how far Auto moved it from `base` and never past `base`. A gap the rules left
    is not touched. Edits `settings` in place."""
    for _ in range(4):
        moved = False
        for (a, b), gap in exposure_gaps(settings, pairs).items():
            excess = abs(gap) - limit
            if excess <= 1e-9:
                continue
            high, low = (a, b) if gap > 0 else (b, a)
            room_high = max(0.0, settings.get(high, {}).get("exposure", 0.0) - base.get(high, {}).get("exposure", 0.0))
            room_low = max(0.0, base.get(low, {}).get("exposure", 0.0) - settings.get(low, {}).get("exposure", 0.0))
            take = min(excess, room_high + room_low)
            if take <= 1e-9:
                continue
            if room_high:       # a region with no room to give way is not written to
                settings.setdefault(high, {})["exposure"] = settings.get(high, {}).get("exposure", 0.0) - take * room_high / (room_high + room_low)
            if room_low:
                settings.setdefault(low, {})["exposure"] = settings.get(low, {}).get("exposure", 0.0) + take * room_low / (room_high + room_low)
            moved = True
        if not moved:
            break


def fit(source, base, ranges, strength, limits, safety, mask=None, global_after=None, held_regions=(),
        caps=None, forbidden=(), aim=0.0, auto=False, record=None, white_hold=0.0,
        hold="start", loss="plain"):
    """Search the existing edit controls toward the nearest edges. A successful step must
    improve the requested measurements without crossing its target or the clipping budget.

    `caps` ({op: largest magnitude}) and `forbidden` (op names) are the region's own rails from
    concepts.toml. The search stays inside them, so what it measures and reports is what the
    region policy lets through afterwards.

    `record`, a list, receives one row per goal measure (`_rows`, with a reason from REASONS).
    It changes nothing the fit returns.

    `white_hold` (Auto, F66) refuses a step that takes a white of the original under that level,
    as a step that clips is refused (`whites_ok`). 0, the default, is no hold.

    `hold` and `loss` (Auto, F138; the argument `hold` is not the goal table's `hold` entry above,
    a region the style holds). `hold="range"`: a measure that starts inside its range is asked
    nothing, its control is not spent, and one an earlier control carried out of it comes back to
    the nearer edge and no further. `loss="width"`: each distance counts in widths of its own
    range. The defaults, "start" and "plain", are the fit before F138.
    """
    if not ranges or ranges.get("hold") or strength <= 0:
        return base, []
    # Use a deterministic subsample for repeated evaluations. Check final clipping and
    # direction on the entire proxy before accepting, including single-pixel lights.
    stride = max(1, math.ceil(max(source.shape[:2]) / 160))
    small = source[::stride, ::stride]
    sample_mask = mask[::stride, ::stride] if mask is not None else None
    if sample_mask is not None and sample_mask.sum() < max(16, sample_mask.size * .002):
        return base, []

    def render(rgb, settings):
        local = rgb
        for full_alpha, region_base in held_regions:
            alpha = (full_alpha if rgb is source else full_alpha[::stride, ::stride])[..., None]
            held = apply_ops(rgb, held_settings(region_base, settings.get("exposure", 0.0),
                                               base.get("exposure", 0.0), limits.get("lights_ev")))
            local = local + alpha * (held - rgb)
        edited = apply_ops(local, settings)
        return apply_ops(edited, global_after) if global_after else edited

    best = dict(base)
    start_small = render(small, best)
    first = features(start_small, sample_mask, ranges.keys())
    # Fit Auto's unit-strength destination once. The slider follows that direction on
    # either side of 100%, including when the search peaks before the requested target.
    fit_strength = 1.0 if auto else strength
    goals = {k: first[k] + fit_strength * (_aimed(first[k], lo, hi, aim) - first[k])
             for k, interval in ranges.items() if k in CONTROLS for lo, hi in [interval]}
    stops, carried = {}, set()      # the record's reasons, from what ended each control's search
    width = loss == "width"
    inside = {k for k in goals if ranges[k][0] <= first[k] <= ranges[k][1]} if hold == "range" else set()

    def lossf(feat, goal_map, kept=inside):
        return _loss(feat, goal_map, ranges, kept, width)

    def done(final, notes, search=base, kept=None):
        if record is not None:
            end = first if final == base else features(render(small, final), sample_mask, ranges.keys())
            record.extend(_rows(goals, ranges, first, end, strength, aim, base, search, final, stops, kept))
        return final, notes

    if not goals or lossf(first, goals) < 1e-6:
        return done(base, [])
    current_features = first
    for key, goal in goals.items():
        control = CONTROLS[key]
        start = current_features[key]
        if (start - goal) * np.sign(goal - first[key]) > 1e-5:
            carried.add(key)
        if key in inside:
            if ranges[key][0] <= start <= ranges[key][1]:
                stops[key] = "reached"
                continue        # inside its range: nothing is asked of it, its control is not spent
            goal = ranges[key][0] if start < ranges[key][0] else ranges[key][1]
        stops[key] = "limit"
        if abs(goal - start) < 1e-5:
            stops[key] = "reached"
            continue
        if control in forbidden:
            continue
        lower, upper = OP_BOUNDS[control]
        if caps and control in caps:
            lower, upper = max(lower, -caps[control]), min(upper, caps[control])
        if control in limits:
            frame_amount = (global_after or {}).get(control, 0.0)
            lower = max(lower, -limits[control] - frame_amount)
            upper = min(upper, limits[control] - frame_amount)
            if auto:
                lower, upper = max(lower, -limits[control]), min(upper, limits[control])
        if lower > upper:
            continue  # the unchanged frame alone already exceeds the regional budget
        initial = best.get(control, 0.0)
        bound = upper if goal > start else lower
        if (bound - initial) * (goal - start) <= 0:
            continue
        near, far, took = 0.0, 1.0, 0.0
        before = dict(best)
        error = lossf(current_features, goals)
        for _ in range(8):
            fraction = (near + far) / 2
            trial = {**before, control: initial + (bound - initial) * fraction}
            rgb = render(small, trial)
            measured = features(rgb, sample_mask, ranges.keys())
            crossed = (measured[key] - goal) * (goal - start) > 0
            clipped = not crossed and not clipping_ok(small, rgb, safety, sample_mask)
            # ponytail: the search sees a white only in its 160-pixel sample. A white the sample misses is
            # held by the check on the whole picture below, which scales this whole table back (the record
            # says scaled_back). If that costs too much of an edit, test the picture's own white pixels here.
            if crossed or clipped or not whites_ok(small, start_small, rgb, safety, white_hold, sample_mask):
                far = fraction      # the nearest refusal is what held it
                stops[key] = "reached" if crossed else "clipping" if clipped else "white"
            else:
                near = fraction
                now = lossf(measured, goals)
                if now < error:
                    best, current_features, error = trial, measured, now
                    took = fraction
        if near > took:
            stops[key] = "no_gain"
    for key in carried:
        if stops[key] != "reached":
            stops[key] = "crossed"

    if best == base:
        return done(base, [])
    search = dict(best)
    if auto:
        for key in best:
            initial = base.get(key, 0.0)
            if best[key] == initial:
                continue
            ceiling = min(limits[key], (caps or {}).get(key, limits[key]))
            frame = (global_after or {}).get(key, 0.0)
            lo = max(OP_BOUNDS[key][0], -ceiling, -limits[key] - frame)
            hi = min(OP_BOUNDS[key][1], ceiling, limits[key] - frame)
            best[key] = float(np.clip(initial + strength * (best[key] - initial), lo, hi))
    # Sampling can miss lamps and dark edges. Scale the full plan back if necessary.
    start_full = render(source, base)
    original = features(start_full, mask, ranges.keys())
    full_goals = {k: original[k] + strength * (_aimed(original[k], *ranges[k], aim) - original[k]) for k in goals}
    for factor in (1, .5, .25, .125):
        candidate = {k: base.get(k, 0) + factor * (value - base.get(k, 0)) for k, value in best.items()}
        if auto:
            for key in candidate:
                if candidate[key] == base.get(key, 0.0):
                    continue
                cap = min(limits[key], (caps or {}).get(key, limits[key]))
                frame = (global_after or {}).get(key, 0.0)
                candidate[key] = float(np.clip(candidate[key], max(OP_BOUNDS[key][0], -cap, -limits[key] - frame),
                                                min(OP_BOUNDS[key][1], cap, limits[key] - frame)))
        rgb = render(source, candidate)
        if (not clipping_ok(source, rgb, safety, mask)
                or not whites_ok(source, start_full, rgb, safety, white_hold, mask)):
            continue
        measured = features(rgb, mask, ranges.keys())
        if not auto and any((measured[k] - goal) * np.sign(goal - original[k]) > 1e-5
               for k, goal in full_goals.items() if abs(goal - original[k]) > 1e-5):
            continue
        if not auto and any(ranges[k][0] <= original[k] <= ranges[k][1]
               and not ranges[k][0] <= measured[k] <= ranges[k][1] for k in full_goals):
            continue
        kept = {k for k in full_goals if ranges[k][0] <= original[k] <= ranges[k][1]} if hold == "range" else set()
        if lossf(measured, full_goals, kept) >= lossf(original, full_goals, kept):
            continue
        moves = _format_moves(base, candidate)
        if "shadows_ev" in candidate and candidate["shadows_ev"] != base.get("shadows_ev", 0):
            moves.append(f"shadow lift {candidate['shadows_ev'] - base.get('shadows_ev', 0):+.2f} EV")
        explanation = [f"{k} {original[k]:.3f} → {measured[k]:.3f} (range {ranges[k][0]:g}..{ranges[k][1]:g})"
                       for k in goals if abs(original[k] - measured[k]) > .001]
        return done(candidate, [*moves, *explanation] or ["adjusted toward measured range"], search, factor)
    return done(base, [], search)
