"""A Style saved from the user's own edits (F70): one goal per scene, measured from finished photos.

`save` measures each finished photo, and Simple's render of its original, the way the pairs mode
measures a pair (`pair_goals`), groups the measurements by the scene Auto reads from the original,
and writes one goal table per scene into the profile's targets.toml and the Style into its
styles.toml. A scene with fewer photos than `[save] min_photos` of style.toml gets no goal: there
the Style is Auto.

Only numbers are written, and the label the user typed: no pixels, no file names.
"""

from __future__ import annotations

import os
import threading
from dataclasses import replace

import numpy as np

from . import dataset, pair_goals, paths
from .edit import style_target
from .imageio import load_image, luma, raw_opts_from
from .styles import GOAL_SCENES, MAX_AIM, MAX_LABEL, RESERVED, SAVED_NAME, load_styles

# What the fit gives the goal's land table: Auto's own land region and the terrain regions.
_LAND = ("land", *style_target.LAND_REGIONS)


def load_config(profile: str | None = None, configs_dir: str | None = None) -> dict:
    """[save] of style.toml: the packaged table, with a configs folder's and a profile's own keys over it."""
    packaged = paths._load(os.path.join(paths._packaged(), "style.toml"))["save"]
    own = paths.read_config(os.path.join(configs_dir or paths.configs_dir(), "style.toml"), profile).get("save", {})
    conf = paths.merge(packaged, own if isinstance(own, dict) else {})
    count, share, band, measures = conf["min_photos"], conf["min_share"], conf["band"], conf["measures"]
    step, aim = conf["min_move"], conf["aim"]
    if type(count) is not int or not 1 <= count <= 10_000:
        raise ValueError("style.toml [save] min_photos must be a whole number from 1 to 10000")
    if type(share) not in (int, float) or not 0.5 < share <= 1:
        raise ValueError("style.toml [save] min_share must be above 0.5 and at most 1")
    if type(step) not in (int, float) or not 0 <= step <= 1:
        raise ValueError("style.toml [save] min_move must be from 0 to 1")
    if type(aim) not in (int, float) or not 0 <= aim <= MAX_AIM:
        raise ValueError(f"style.toml [save] aim must be from 0 to {MAX_AIM}")
    if not (isinstance(band, list) and len(band) == 2 and all(type(v) in (int, float) for v in band)
            and 0 <= band[0] < band[1] <= 100):
        raise ValueError("style.toml [save] band must be two percentiles, the lower first, from 0 to 100")
    if not (isinstance(measures, dict) and measures and set(measures) <= set(style_target.GOAL_TABLES)
            and "global" in measures and all(isinstance(names, list) and names and set(names) <= set(style_target.CONTROLS)
                                             for names in measures.values())):
        raise ValueError("style.toml [save.measures] must list goal measures for global, and optionally sky and land")
    return {"min_photos": count, "min_share": float(share), "min_move": float(step), "aim": float(aim),
            "band": [float(v) for v in band],
            "measures": {t: list(n) for t, n in measures.items()}}


def check_name(name, profile: str | None, configs_dir: str | None = None) -> bool:
    """Refuse a name a saved Style cannot take. True when the profile already holds a saved Style of that name."""
    if not isinstance(name, str) or not SAVED_NAME.fullmatch(name) or name in RESERVED:
        raise ValueError(f"style name {str(name)[:40]!r}: use 1 to 40 lowercase letters, digits and underscores, "
                         f"and none of {', '.join(RESERVED)}")
    if name in load_styles(paths.config_paths(configs_dir, None)["styles_path"]):
        raise ValueError(f"style name {name!r} is a packaged style; choose another name")
    own = _read(profile, "styles.toml").get(name)
    if own is not None and not (isinstance(own, dict) and own.get("targets")):
        raise ValueError(f"style name {name!r} is a style of your profile that was not saved from edits; choose another name")
    return own is not None


def measure(pairs, simple, reading, log=None) -> tuple[list[dict], dict[str, int]]:
    """(samples, left out). `pairs`: (original, finished, scene or None). `simple`: a pipeline of the
    Simple style. `reading`: one built with style "auto" and `auto_unreleased`, for Auto's scene and
    the regions its fit acts on. A sample is {"scene", "tables": {table: {"before": {measure: value},
    "after": {measure: value}}}}: Simple's render of the original and the finished photo, measured
    on the same pixels. A Style's fit starts from Simple, so Simple is what a move is counted from."""
    samples, left, engines = [], {}, {}
    # `reading` is wanted for the scene and the regions, not for the fit. Goals that hold no measure
    # give both and fit nothing: 0.8 s a photo instead of 3.2 s (stub, 1536 px).
    reading = replace(reading, auto_targets={name: {"global": {}} for name in reading.auto_targets})

    def skip(why):
        left[why] = left.get(why, 0) + 1

    for number, (original, finished, scene) in enumerate(pairs, 1):
        if log:
            log(f"measuring pair {number} of {len(pairs)}")
        try:
            source, edited = load_image(original, decode=raw_opts_from(simple.cfg)), load_image(finished)
        except Exception:
            skip("could not be read")
            continue
        try:
            before, after, _ = pair_goals.align(source.rgb, edited.rgb, max_edge=simple.cfg.analysis_long_edge)
        except ValueError:
            skip("cropped, or too small")
            continue
        if dataset._corr(dataset._edge_map(luma(before)), dataset._edge_map(luma(after))) < dataset.DEFAULTS["edge_corr_min"]:
            skip("not the same picture")
            continue
        masks = {}

        def collect(resolved):
            if "sky" in resolved.union:
                masks["sky"] = resolved.union["sky"]
            land = [r.mask for r in resolved.regions if r.name in _LAND]
            if land:
                masks["land"] = np.logical_or.reduce(land)

        plain, reader = simple, reading
        if scene:       # a scene set by hand holds for both runs, as it does in a render
            plain, reader = engines.setdefault(scene, tuple(
                replace(p, cfg=p.cfg.model_copy(update={"scene": scene})) for p in (simple, reading)))
        picture = replace(source, rgb=before)
        try:
            _, result = reader.process_one(original, do_apply=False, image=picture, on_resolved=collect)
            auto = result.audit.get("auto") or {}
            if not auto.get("target") or auto.get("scene") not in GOAL_SCENES:
                skip("not a landscape scene")
                continue
            start, _ = plain.process_one(original, image=picture)
        except Exception:
            skip("could not be read")
            continue
        if start.shape != before.shape:     # cannot happen with the settings `save` builds; a caller's own pipeline may crop
            skip("could not be read")
            continue
        regions = pair_goals.measure_pair(np.clip(start, 0, 1), after, masks, controls=False)["regions"]
        samples.append({"scene": auto["scene"], "tables": {table: {"before": values["before"], "after": values["after"]}
                                                           for table, values in regions.items()}})
    return samples, left


def band(before, after, conf) -> list[float]:
    """The goal's range for one measure: where the finished photos end, between the two percentiles
    of `band`. `before` is Simple's render of each original and `after` the finished photo. A measure
    the user carried one way beyond Simple, by more than `min_move`, on `min_share` of the photos
    starts at the median on Simple's side: a photo short of the user's usual result is asked to move,
    and one that is already there is left alone. Wide ranges ask little (ticket 30 of F62); the
    direction of the user's move is what narrows them."""
    low, high = conf["band"]
    moved = np.asarray(after) - np.asarray(before)
    if np.mean(moved > conf["min_move"]) >= conf["min_share"]:
        low = max(low, 50.0)
    elif np.mean(moved < -conf["min_move"]) >= conf["min_share"]:
        high = min(high, 50.0)
    return [round(float(v), 5) for v in np.percentile(after, [low, high])]


def goals(samples, conf) -> tuple[dict[str, dict], dict[str, int]]:
    """({scene: goal table}, {scene: photos}). A scene, or a part of the picture, with fewer photos
    than min_photos gets no table: a goal is never drawn from a few photos, nor from the whole
    frame for a part that is missing."""
    by_scene: dict[str, list[dict]] = {}
    for sample in samples:
        by_scene.setdefault(sample["scene"], []).append(sample["tables"])
    out = {}
    for scene, rows in by_scene.items():
        if len(rows) < conf["min_photos"]:
            continue
        goal = {"meta": {"photos": len(rows)}}
        for table, names in conf["measures"].items():
            have = [row[table] for row in rows if table in row]
            if len(have) >= conf["min_photos"]:
                goal[table] = {name: band([h["before"][name] for h in have], [h["after"][name] for h in have], conf)
                               for name in names}
        out[scene] = goal
    return out, {scene: len(rows) for scene, rows in by_scene.items()}


# ponytail: one lock per process (the app saves in a job and deletes on a click); a command line and
# the app writing the same profile at once can still lose one of the two changes.
_LOCK = threading.Lock()


def _read(profile, name) -> dict:
    found = paths._overlay(name, profile)      # with the size cap of a profile's styles.toml and targets.toml
    return found[1] if found else {}


def _write(profile, name, data) -> str:
    """Beside the file, then swapped in: a reader sees the old file or the new one, never half of it."""
    path = os.path.join(profile, name)
    part = f"{path}.{os.getpid()}.{threading.get_ident()}.part"
    with open(part, "w", encoding="utf-8") as fh:
        fh.write(paths.dump_toml(data))
    os.replace(part, path)
    return path


def _without(profile, name) -> tuple[dict, dict, bool]:
    """(styles, targets) of the profile without the saved Style `name`, and whether it was there."""
    styles, targets = _read(profile, "styles.toml"), _read(profile, "targets.toml")
    old = styles.pop(name, None)
    for scene in GOAL_SCENES:
        targets.pop(f"{name}_{scene}", None)
    return styles, targets, old is not None


def write(profile: str, name: str, label: str, tables: dict[str, dict], aim: float) -> dict:
    """Write the Style into the profile, in place of one of the same name. The goals first: a run that
    reads between the two writes finds the old Style, or none, never a Style without its goals.
    `aim`: where its own goals bring a photo that lies outside a range ([save] aim)."""
    if type(aim) not in (int, float) or not 0 <= aim <= MAX_AIM:
        raise ValueError(f"aim must be from 0 to {MAX_AIM}")
    if not (isinstance(label, str) and label.strip() and len(label) <= MAX_LABEL and label.isprintable()):
        raise ValueError(f"label must be one line of text, at most {MAX_LABEL} characters")
    if not tables or set(tables) - set(GOAL_SCENES):
        raise ValueError("a saved style needs a goal for at least one landscape scene")
    os.makedirs(profile, exist_ok=True)
    with _LOCK:
        existed = [os.path.isfile(os.path.join(profile, f)) for f in ("styles.toml", "targets.toml")]
        styles, targets, replaced = _without(profile, name)
        targets.update({f"{name}_{scene}": goal for scene, goal in tables.items()})
        styles[name] = {"label": label, "aim": float(aim), "targets": {scene: f"{name}_{scene}" for scene in tables}}
        written = [_write(profile, "targets.toml", targets), _write(profile, "styles.toml", styles)]
    return {"paths": written, "replaced": replaced, "rewritten": any(existed)}


def delete(profile: str, name: str) -> dict:
    """Remove the saved Style `name` from the profile. The Style first, then its goals."""
    if not (isinstance(name, str) and SAVED_NAME.fullmatch(name)):
        raise ValueError(f"style name {str(name)[:40]!r}: use 1 to 40 lowercase letters, digits and underscores")
    with _LOCK:
        own = _read(profile, "styles.toml").get(name)
        if not (isinstance(own, dict) and own.get("targets")) or name in RESERVED:
            raise ValueError(f"no saved style {name!r} in the profile")
        styles, targets, _ = _without(profile, name)
        return {"paths": [_write(profile, "styles.toml", styles), _write(profile, "targets.toml", targets)]}


def measuring_configs(cfg):
    """(Simple, the reading run) for measuring. Simple as this profile runs it, decided by the rules
    alone and in the picture's own shape: no model is asked, nothing leaves the machine, and the
    render lies on the finished photo's pixels. The reading run is Auto with its preview switch on."""
    plain = cfg.model_copy(update={"style": "standard", "scene": None, "decider": "rules", "allow_cloud": False,
                                   "translator": "off", "straighten": False, "out_aspect": None, "out_long_edge": None})
    return plain, plain.model_copy(update={"style": "auto", "auto_unreleased": True, "intensity": 1.0})


def lines(report) -> list[str]:
    """What `save` did, in the words the command line prints and the app shows."""
    left = "; ".join(f"{count} {why}" for why, count in report["left_out"].items())
    out = [f"Measured {report['measured']} of {report['pairs']} pairs" + (f" (left out: {left})" if left else "") + "."]
    for scene, row in report["scenes"].items():
        photos = f"{row['photos']} photo" + ("" if row["photos"] == 1 else "s")
        if row["goal"]:
            out.append(f"{scene}: {photos}, a goal of its own ({', '.join(row['parts'])}).")
        else:
            out.append(f"{scene}: {photos}, fewer than {report['min_photos']}: no goal of its own. There the style is "
                       f"Auto: Auto's goal once Auto is released for {scene}, Simple until then.")
    if report["scenes"].get("landscape", {}).get("goal"):
        out.append("Auto reads a photo as landscape only when its light shows no other scene: the landscape goal "
                   "acts on such photos and on those whose scene you set to landscape.")
    if report["replaced"]:
        out.append(f"It replaced the saved style {report['name']} that was in the profile.")
    return out


def save(pairs, cfg, profile: str, name: str, label: str | None = None, configs_dir: str | None = None,
         log=None, segmenter=None) -> dict:
    """Measure `pairs` and write the Style. `cfg`: the run settings Simple is rendered with; its style
    is not read. `segmenter`: one to use in place of a new one (the app's resident model). Returns
    what was measured and written; raises ValueError when no scene has enough photos, and then
    nothing is written."""
    from .pipeline import Pipeline

    check_name(name, profile, configs_dir)
    conf = load_config(profile, configs_dir)
    simple, reading = (Pipeline.build(c) for c in measuring_configs(cfg))
    # One region finder for both runs: SAM 3 loads its model once, and the second run of a picture reuses the first's work.
    simple.segmenter = reading.segmenter = segmenter or simple.segmenter
    samples, left = measure(pairs, simple, reading, log)
    tables, counts = goals(samples, conf)
    scenes = {scene: {"photos": count, "goal": scene in tables,
                      "parts": [t for t in tables.get(scene, {}) if t != "meta"]} for scene, count in sorted(counts.items())}
    report = {"name": name, "pairs": len(pairs), "measured": len(samples), "left_out": left,
              "min_photos": conf["min_photos"], "scenes": scenes}
    if not tables:
        seen = ", ".join(f"{scene} {count}" for scene, count in sorted(counts.items())) or "none measured"
        raise ValueError(f"no scene has {conf['min_photos']} finished photos yet ({seen}): nothing was saved")
    return {**report, **write(profile, name, label or name, tables, conf["aim"])}
