"""Engine report: sets of photos, pinned renders and a run folder's numbers (F131).

It reports. It adds no check and no threshold.

  sets NAME --folder DIR | --list FILE | --labels FILE [--prefix P] [--skip FILE] [--root DIR]
  sets --check [--root DIR]
  pin RUN PINS.json [--force]          record file and pixel hashes of a run folder's exports
  verify RUN PINS.json                 count same / same pixels / changed / missing / new
  collect RUN OUT.json                 the run's sidecars and manifest, counted
  compare RUN_A RUN_B OUT.json [--max-px N]   two runs' exports of the same photos, side by side
  expert RUN MANIFEST.tsv OUT.json     how far an export went toward the expert's edit
  replay SET OUT_DIR [--style S] [--set KEY=VALUE]... [--backend B] [--configs-dir D] [--limit N]
                                       the photos of a set through the pipeline, with Simple beside
  attribute RUN OUT.json [--set KEY=VALUE]... [--backend B] [--configs-dir D] [--only-failing]
            [--limit N] [--photo NAME]... [--size auto|full] [--write DIR]
                                       the step of the edit behind each failing pixel check
  masks SET OUT.json [--pair-with SET2] [--set KEY=VALUE]... [--backend B] [--configs-dir D]
        [--limit N] [--overlays DIR --worst N]
                                       how stable each concept's mask is: mirrored, paired, just under
  stress SET OUT.json [--regions NAMES] [--steps 0.25,0.5,1.0,1.5] [--set KEY=VALUE]...
         [--backend B] [--configs-dir D] [--limit N] [--crops DIR]
                                       the strongest regional exposure a mask carries before an edge check fails

Every JSON written starts with `tree` (the autoedit this script loaded), the Python version and
the numpy and Pillow versions.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import platform
import sys
import time
from collections import Counter

import numpy as np
from PIL import Image

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "..", "src"))

import autoedit  # noqa: E402
from autoedit import batch, paths  # noqa: E402
from autoedit.concepts import ConceptMeta, load_concepts  # noqa: E402

_ROOT = os.path.dirname(_HERE)


def _tone_report():
    spec = importlib.util.spec_from_file_location("tone_report", os.path.join(_HERE, "tone_report.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _env() -> dict:
    return {"tree": os.path.abspath(autoedit.__file__), "python": platform.python_version(),
            "numpy": np.__version__, "pillow": Image.__version__}


def _json_default(value):
    return value.tolist() if isinstance(value, np.ndarray) else float(value)


def _write_json(path, doc) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({**_env(), **doc}, fh, indent=1, sort_keys=False, default=_json_default)


def _sha(path) -> str:
    with open(path, "rb") as fh:
        return hashlib.file_digest(fh, "sha256").hexdigest()


# ── sets ──────────────────────────────────────────────────────────────────────────────────────

def _lines(path):
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.rstrip("\n")
            if line.strip() and not line.startswith("#"):
                yield line.split("\t")


def _entries(args) -> list[tuple[str, str, str]]:
    """(source, reference, label) in the order asked."""
    if args.folder:
        return [(p, "", "") for p in batch.list_images(args.folder)]
    if args.list:
        return [(os.path.abspath(c[0]), c[1] if len(c) > 1 else "", "") for c in _lines(args.list)]
    with open(args.labels, encoding="utf-8") as fh:
        items = json.load(fh)
    return [(os.path.abspath(it["path"]), "", str(it.get("scene", ""))) for it in items]  # from the cwd


def cmd_sets(args) -> int:
    root = os.path.join(args.root, "sets")
    if args.check:
        bad = 0
        names = sorted(f[:-4] for f in os.listdir(root) if f.endswith(".tsv")) if os.path.isdir(root) else []
        for name in names:
            rows = [r for r in _lines(os.path.join(root, name + ".tsv"))]
            missing = changed = 0
            for row in rows:
                link = os.path.join(root, name, row[0])
                if not os.path.exists(link):
                    missing += 1
                elif _sha(link) != row[2]:
                    changed += 1
            bad += missing + changed
            print(f"{name}\t{len(rows)}\t{missing}\t{changed}")
        return 1 if bad else 0
    if not args.name or sum(map(bool, (args.folder, args.list, args.labels))) != 1:
        raise SystemExit("sets: give NAME and exactly one of --folder, --list, --labels (or --check)")
    skip = {os.path.realpath(r[0]) for f in args.skip for r in _lines(f)}
    entries = [e for e in _entries(args) if os.path.realpath(e[0]) not in skip]
    links = []
    for i, (source, reference, label) in enumerate(entries):
        ext = os.path.splitext(source)[1]
        links.append(f"{args.prefix}{i:03d}{ext}" if args.prefix is not None else os.path.basename(source))
    if len(set(links)) != len(links):
        clash = sorted(n for n, c in Counter(links).items() if c > 1)
        raise SystemExit(f"sets: {len(clash)} link name(s) used by more than one source; use --prefix")
    folder = os.path.join(root, args.name)
    os.makedirs(folder, exist_ok=True)
    for old in os.listdir(folder):               # a rebuild: only links are ever removed
        if os.path.islink(os.path.join(folder, old)):
            os.remove(os.path.join(folder, old))
    lines = []
    for link, (source, reference, label) in zip(links, entries):
        real = os.path.realpath(source)
        os.symlink(real, os.path.join(folder, link))
        lines.append("\t".join((link, real, _sha(real), reference, label)))
    with open(os.path.join(root, args.name + ".tsv"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + ("\n" if lines else ""))
    print(f"{args.name}: {len(lines)} photos")
    return 0


# ── pin and verify ────────────────────────────────────────────────────────────────────────────

def _pairs(run) -> list[dict]:
    """The run folder's sidecar/export records, by the helper the tone report uses."""
    tr = _tone_report()
    manifest = {}
    with contextlib.suppress(OSError, ValueError):
        with open(os.path.join(run, "run.json"), encoding="utf-8") as fh:
            manifest = json.load(fh)
    with contextlib.redirect_stderr(io.StringIO()):   # it names failed photos on stderr
        return tr._run_summary_records(manifest if isinstance(manifest, dict) else {}, "", run, [], {})


def _snapshot(run) -> tuple[dict, int]:
    """{audit.source_sha256: export facts}, and the count of records that could not be pinned."""
    pins, unpinned = {}, 0
    for record in _pairs(run):
        try:
            if record.get("_record_error") or not os.path.isfile(record["output"]):
                raise ValueError("no export")
            with open(record["sidecar"], encoding="utf-8") as fh:
                key = (json.load(fh).get("audit") or {}).get("source_sha256")
            if not key or key in pins:
                raise ValueError("no unique key")
            with Image.open(record["output"]) as im:
                pixels = np.asarray(im)
                size = im.size
            digest = hashlib.sha256(f"{pixels.shape}{pixels.dtype}".encode() + pixels.tobytes()).hexdigest()
            pins[key] = {"file": os.path.basename(record["output"]), "file_sha256": _sha(record["output"]),
                         "pixel_sha256": digest, "width": size[0], "height": size[1]}
        except (OSError, ValueError, KeyError):
            unpinned += 1
    return pins, unpinned


def cmd_pin(args) -> int:
    if os.path.exists(args.pins) and not args.force:
        print(f"pin: {args.pins} exists; use --force to overwrite", file=sys.stderr)
        return 2
    pins, unpinned = _snapshot(args.run)
    _write_json(args.pins, {"unpinned": unpinned, "pins": pins})
    print(f"pinned {len(pins)} exports, {unpinned} not pinned")
    return 0


def cmd_verify(args) -> int:
    with open(args.pins, encoding="utf-8") as fh:
        old = json.load(fh)
    now, _ = _snapshot(args.run)
    count = Counter()
    for key, pin in old["pins"].items():
        cur = now.get(key)
        if cur is None:
            count["missing"] += 1
        elif cur["file_sha256"] == pin["file_sha256"]:
            count["same_file"] += 1
        elif cur["pixel_sha256"] == pin["pixel_sha256"]:
            count["same_pixels_other_bytes"] += 1
        else:
            count["changed_pixels"] += 1
    count["new"] = len(set(now) - set(old["pins"]))
    for name in ("same_file", "same_pixels_other_bytes", "changed_pixels", "missing", "new"):
        print(f"{name}\t{count[name]}")
    keys = ("tree", "python", "numpy", "pillow")
    if any(old.get(k) != _env()[k] for k in keys):
        print("environment differs:")
        for k in keys:
            print(f"  {k}\tpins: {old.get(k)}\tnow: {_env()[k]}")
    return 1 if count["changed_pixels"] or count["missing"] else 0


# ── collect ───────────────────────────────────────────────────────────────────────────────────

def _stats(values) -> dict:
    v = [float(x) for x in values]
    if not v:
        return {"n": 0, "median": None, "p90": None, "sum": 0.0}
    return {"n": len(v), "median": float(np.median(v)), "p90": float(np.percentile(v, 90)), "sum": float(sum(v))}


def _median(values):
    return float(np.median(values)) if len(values) else None


def cmd_collect(args) -> int:
    run = args.run
    manifest = {}
    with contextlib.suppress(OSError, ValueError):
        with open(os.path.join(run, "run.json"), encoding="utf-8") as fh:
            manifest = json.load(fh)
    records = _pairs(run)
    _, meta = load_concepts(os.path.join(paths.configs_dir(), "concepts.toml"))
    scenes, review, reasons, warnings, deciders = Counter(), Counter(), Counter(), Counter(), Counter()
    scores, concept, unedited, stages, rows = [], {}, {}, {}, []
    exports = iso_zero = 0
    auto = {"photos": 0, "strengths": [], "safety_attempts": 0, "fault_failures": Counter(),
            "fault_inherited": Counter(), "fallbacks": Counter()}
    for record in records:
        try:
            with open(record["sidecar"], encoding="utf-8") as fh:
                d = json.load(fh)
        except (OSError, ValueError):
            continue
        exports += bool(record.get("output") and os.path.isfile(record["output"]))
        scene = d.get("scene", "")
        scenes[scene] += 1
        parts = [p.strip() for p in (d.get("review_reason") or "").split(";") if p.strip()]
        if d.get("needs_review"):
            review[scene] += 1
        reasons.update(parts)
        warnings.update(d.get("warnings") or [])
        deciders[d.get("decider", "")] += 1
        scores.append(float(d.get("quality_score", 1.0)))
        if not (d.get("global_stats") or {}).get("iso"):
            iso_zero += 1
        for name, ms in (d.get("stage_timings_ms") or {}).items():
            stages.setdefault(name, []).append(ms)
        edited = {m.get("target") for m in d.get("masks") or [] if m.get("ops")}
        for c in d.get("concepts") or []:
            info = concept.setdefault(c["name"], {"asked": 0, "present": 0, "scores": [], "coverage": [], "near": 0})
            m = meta.get(c["name"], ConceptMeta(name=c["name"]))
            info["asked"] += 1
            info["scores"].append(c["score"])
            info["near"] += m.min_score - 0.05 <= c["score"] < m.min_score
            if c.get("present"):
                info["present"] += 1
                info["coverage"].append(c["coverage"])
                if not edited & {c["name"], m.region()}:
                    by_scene = unedited.setdefault(c["name"], Counter())
                    by_scene[scene] += 1
        a = (d.get("audit") or {}).get("auto")
        if a:
            auto["photos"] += 1
            auto["strengths"].append(a.get("strength"))
            auto["safety_attempts"] += bool(a.get("safety_attempts"))
            fc = a.get("fault_check") or {}
            auto["fault_failures"].update(fc.get("failures") or [])
            auto["fault_inherited"].update(fc.get("inherited") or [])
            if a.get("fallback"):
                auto["fallbacks"][a["fallback"]] += 1
        rows.append({"source": ((d.get("audit") or {}).get("source_sha256") or "")[:12], "scene": scene,
                     "review": bool(d.get("needs_review")), "reasons": parts,
                     "strength": (a or {}).get("strength")})
    skipped = manifest.get("skipped")
    doc = {
        "photos": len(rows) if not isinstance(manifest.get("processed"), int) else
        manifest["processed"] + (skipped if isinstance(skipped, int) else 0),
        "exports": exports,
        "failures": len(manifest["failures"]) if isinstance(manifest.get("failures"), list) else 0,
        "scenes": dict(scenes), "review_by_scene": dict(review), "review_reasons": dict(reasons),
        "warnings": dict(warnings),
        "quality_score": {"median": _median(scores),
                          "p10": float(np.percentile(scores, 10)) if scores else None},
        "concepts": {n: {"asked": i["asked"], "present": i["present"], "median_score": _median(i["scores"]),
                         "near_min_score": i["near"] / i["asked"], "median_coverage": _median(i["coverage"])}
                     for n, i in sorted(concept.items())},
        "regions_not_edited": {n: dict(c) for n, c in sorted(unedited.items())},
        "stage_timings_ms": {n: _stats(v) for n, v in sorted(stages.items())},
        "iso_zero_or_absent": iso_zero,
        "decider": dict(deciders),
        "auto": {**auto, "strengths": sorted(s for s in auto["strengths"] if s is not None),
                 "fault_failures": dict(auto["fault_failures"]), "fault_inherited": dict(auto["fault_inherited"]),
                 "fallbacks": dict(auto["fallbacks"])},
        "rows": rows,
    }
    _write_json(args.out, doc)
    print(f"collected {len(rows)} sidecars, {exports} exports")
    return 0


# ── compare, expert ───────────────────────────────────────────────────────────────────────────

def _distance(before, after) -> float:
    """OKLab distance times 100 (auto_release.visible_distance), loaded when first needed."""
    if "_vd" not in globals():
        sys.path.insert(0, _HERE)           # auto_release imports its sibling scripts
        try:
            import auto_release
        finally:
            sys.path.remove(_HERE)
        globals()["_vd"] = auto_release.visible_distance
    return _vd(np.asarray(before, np.float32), np.asarray(after, np.float32))


def _exports(run) -> dict:
    """{audit.source_sha256: (export path, sidecar)} for the exports a run folder holds."""
    found = {}
    for record in _pairs(run):
        try:
            if record.get("_record_error") or not os.path.isfile(record["output"]):
                continue
            with open(record["sidecar"], encoding="utf-8") as fh:
                d = json.load(fh)
            key = (d.get("audit") or {}).get("source_sha256")
        except (OSError, ValueError, KeyError):
            continue
        if key and key not in found:
            found[key] = (record["output"], d)
    return found


def _open_rgb(path, long_edge=None) -> np.ndarray:
    with Image.open(path) as im:
        im = im.convert("RGB")
        if long_edge and max(im.size) > long_edge:
            f = long_edge / max(im.size)
            im = im.resize((max(1, round(im.width * f)), max(1, round(im.height * f))), Image.Resampling.BOX)
        return np.asarray(im)


def _hot_block(diff, block=64) -> tuple[float, float]:
    """Centre of the block of `block` pixels with the largest mean difference, as shares of the frame."""
    h, w = diff.shape
    best, where = -1.0, (0, 0)
    for y in range(0, h, block):
        for x in range(0, w, block):
            m = float(diff[y:y + block, x:x + block].mean())
            if m > best:
                best, where = m, (y, x)
    y, x = where
    return ((x + min(block, w - x) / 2) / w, (y + min(block, h - y) / 2) / h)


def cmd_compare(args) -> int:
    a, b = _exports(args.run_a), _exports(args.run_b)
    rows, shape_differs = [], 0
    for key in sorted(set(a) & set(b)):
        (pa, da), (pb, db) = a[key], b[key]
        ia, ib = _open_rgb(pa), _open_rgb(pb)
        if ia.shape != ib.shape:
            shape_differs += 1
            continue
        ia, ib = _open_rgb(pa, args.max_px), _open_rgb(pb, args.max_px)
        diff = np.abs(ia.astype(np.int16) - ib.astype(np.int16)).mean(axis=-1)
        cx, cy = _hot_block(diff)
        sa, sb = ((d.get("audit") or {}).get("auto") or {} for d in (da, db))
        rows.append({
            "source": key[:12], "mean": float(diff.mean()), "p99": float(np.percentile(diff, 99)),
            "max": float(diff.max()), "distance": _distance(ia / 255.0, ib / 255.0),
            "hot_block_centre": [cx, cy],
            "scene": [da.get("scene"), db.get("scene")],
            "needs_review": [bool(da.get("needs_review")), bool(db.get("needs_review"))],
            "strength": [sa.get("strength"), sb.get("strength")]})
    doc = {"summary": {
        "photos": len(rows), "plainly_different": sum(r["mean"] >= 2 for r in rows),
        "median_mean": _median([r["mean"] for r in rows]), "median_p99": _median([r["p99"] for r in rows]),
        "median_distance": _median([r["distance"] for r in rows]),
        "scene_changed": sum(r["scene"][0] != r["scene"][1] for r in rows),
        "review_gained": sum(r["needs_review"] == [False, True] for r in rows),
        "review_lost": sum(r["needs_review"] == [True, False] for r in rows),
        "shape_differs": shape_differs, "only_in_a": len(set(a) - set(b)), "only_in_b": len(set(b) - set(a))},
        "rows": rows}
    _write_json(args.out, doc)
    print(f"compared {len(rows)} photos, {doc['summary']['plainly_different']} plainly different, "
          f"{shape_differs} of a different shape")
    return 0


def cmd_expert(args) -> int:
    from autoedit.imageio import load_image
    from autoedit.pair_goals import align, resize
    exports = _exports(args.run)
    rows, unaligned, no_export = [], 0, 0
    for row in _lines(args.manifest):
        if len(row) < 4 or not row[3]:
            continue
        link, source, key, reference = row[:4]
        if key not in exports:
            no_export += 1
            continue
        try:
            original = load_image(source).rgb.astype(np.float32)
            expert = _open_rgb(reference).astype(np.float32) / 255.0
            export = _open_rgb(exports[key][0]).astype(np.float32) / 255.0
            export = resize(export, original.shape[1::-1])
            o, r, (dy, dx) = align(original, expert)
            # The export has the original's framing: cut it as `align` cut the original.
            h, w = o.shape[0] + abs(dy), o.shape[1] + abs(dx)
            y, x = max(-dy, 0), max(-dx, 0)
            e = resize(export, (w, h))[y + dy:y + dy + o.shape[0], x + dx:x + dx + o.shape[1]]
        except (ValueError, OSError):
            unaligned += 1
            continue
        before, after = _distance(o, r), _distance(e, r)
        rows.append({"photo": link, "from_original": before, "from_export": after,
                     "closed": (1 - after / before) if before else None})
    closed = [r["closed"] for r in rows if r["closed"] is not None]
    doc = {"summary": {"photos": len(rows), "unaligned": unaligned, "no_export": no_export,
                       "median_from_original": _median([r["from_original"] for r in rows]),
                       "median_from_export": _median([r["from_export"] for r in rows]),
                       "median_closed": _median(closed),
                       "nearer": sum(r["from_export"] < r["from_original"] for r in rows)},
           "rows": rows}
    _write_json(args.out, doc)
    print(f"{len(rows)} photos, {doc['summary']['nearer']} nearer to the expert, {unaligned} did not align")
    return 0


# ── broken like-ended pairs, replay ───────────────────────────────────────────────────────────

def broken_pairs(source, output, cfg=None) -> tuple[int, int]:
    """(broken, pairs) over float sRGB pictures in [0, 1] of one shape.

    Two pixels one run apart (the flat-area check's run length, along rows and along columns) are
    a pair when their ends are alike in the source, whatever lies between; the pair is broken when
    the edit moves the ends further apart than `flat_run_rise`. Sampled as `quality` samples."""
    from autoedit.imageio import luma
    from autoedit.quality import load_quality_config
    cfg = {**load_quality_config(), **(cfg or {})}
    source, output = np.asarray(source, np.float32), np.asarray(output, np.float32)
    stride = max(1, int(np.ceil(max(source.shape[:2]) / cfg["max_metric_edge"])))
    steps = tuple(min(stride, max(1, n // 3)) for n in source.shape[:2])
    source, output = source[::steps[0], ::steps[1]], output[::steps[0], ::steps[1]]
    reach = max(2, round(cfg["ridge_radius"] * max(source.shape[:2])))
    broken = pairs = 0
    for a, b in ((source, output), (source.transpose(1, 0, 2), output.transpose(1, 0, 2))):
        size = a.shape[0] - reach
        if size < 1:
            continue
        level = luma(a)
        alike = np.abs(a[reach:] - a[:size]).max(axis=-1) <= cfg["flat_run_tolerance"] * (level[reach:] + level[:size]) / 2
        rise = np.abs((b[reach:] - b[:size]) - (a[reach:] - a[:size])).max(axis=-1)
        broken += int((alike & (rise > cfg["flat_run_rise"])).sum())
        pairs += alike.size
    return broken, pairs


def _set_files(spec, root="out-engine") -> list[str]:
    if os.path.isdir(spec):
        return batch.list_images(spec)
    path = spec if os.path.isfile(spec) else os.path.join(root, "sets", spec + ".tsv")
    return [r[1] for r in _lines(path)]


def _config(args, style):
    from autoedit.cli import load_run_config
    from autoedit.contract import RunConfig
    cfg = load_run_config(argparse.Namespace(configs_dir=args.configs_dir, backend=args.backend, style=style))
    update = {}
    for item in args.set:
        key, sep, value = item.partition("=")
        if not sep or key not in RunConfig.model_fields:
            raise SystemExit(f"replay: --set {item!r}: expected KEY=VALUE with a RunConfig field")
        update[key] = value
    return RunConfig.model_validate({**cfg.model_dump(), **update}) if update else cfg


def _replay_one(pipe, path):
    """(analysis picture, edited float rgb, result) as `autoedit run` would edit the analysis picture."""
    from autoedit.imageio import downscale_long_edge, load_image, raw_opts_from
    work = downscale_long_edge(load_image(path, decode=raw_opts_from(pipe.cfg)), pipe.cfg.analysis_long_edge)
    out, res = pipe.process_one(path, do_apply=True, image=work)
    return work, out, res


def cmd_replay(args) -> int:
    from autoedit import emit
    from autoedit.pipeline import Pipeline
    cfg, simple_cfg = _config(args, args.style), _config(args, None)
    os.makedirs(args.out_dir, exist_ok=True)
    pipes = [Pipeline.build(cfg)] if cfg == simple_cfg else [Pipeline.build(cfg), Pipeline.build(simple_cfg)]
    for pipe in pipes:
        pipe.use_mask_cache(os.path.join(args.out_dir, ".autoedit-masks"))
    files = _set_files(args.set_name)[:args.limit]
    rows, failed = [], []
    for path in files:
        stem = os.path.splitext(os.path.basename(path))[0]
        try:
            t0 = time.perf_counter()
            work, out, res = _replay_one(pipes[0], path)
            seconds = time.perf_counter() - t0
            simple = out if len(pipes) == 1 else _replay_one(pipes[1], path)[1]
            emit.write_image(out, os.path.join(args.out_dir, stem + ".jpg"), "jpeg", 95)
            emit.write_image(simple, os.path.join(args.out_dir, stem + ".simple.jpg"), "jpeg", 95)
            broken, pairs = broken_pairs(work.rgb, out)
        except Exception as exc:                     # one bad photo never stops a replay
            failed.append({"photo": stem, "error": f"{type(exc).__name__}: {exc}"})
            continue
        auto = res.audit.get("auto") or {}
        row = {"photo": stem, "scene": res.scene, "goal": bool(auto), "strength": auto.get("strength"),
               "attempts": auto.get("safety_attempts") or [], "fault_check": auto.get("fault_check"),
               "controls": auto.get("controls"), "measures": auto.get("measures"), "neighbours": auto.get("neighbours"),
               "distance_from_simple": _distance(out, simple), "broken_pairs": broken, "pairs": pairs,
               "broken_per_10k": 1e4 * broken / pairs if pairs else 0.0, "seconds": seconds,
               "needs_review": res.needs_review, "review_reason": res.review_reason}
        _write_json(os.path.join(args.out_dir, stem + ".json"), row)
        rows.append(row)
    dist = [r["distance_from_simple"] for r in rows]
    over_a, over_b = (sum(r["broken_per_10k"] > t for r in rows) for t in (0.3, 1.0))
    summary = {"photos": len(rows), "failed": failed, "with_goal": sum(r["goal"] for r in rows),
               "pulled_back": sum(bool(r["attempts"]) for r in rows),
               "median_distance": _median(dist),
               "share_distance_3_or_more": sum(d >= 3 for d in dist) / len(dist) if dist else None,
               "over_0_3_per_10k": over_a, "over_1_0_per_10k": over_b, "over_sum": over_a + over_b}
    _write_json(os.path.join(args.out_dir, "summary.json"), summary)
    print(f"replayed {len(rows)} photos, {len(failed)} failed, {summary['pulled_back']} pulled back")
    return 0


# ── attribute ─────────────────────────────────────────────────────────────────────────────────

_TONE = frozenset({"exposure", "highlight_rolloff", "highlight_detail", "shadows_ev", "burn_ev",
                   "highlights", "shadows", "whites", "blacks", "contrast", "curve", "black_point",
                   "white_point"})
_DETAIL = frozenset({"dehaze", "clarity", "denoise", "denoise_stars", "sharpen", "sharpen_stars"})
_NOT_HERE = frozenset({"lut", "grain", "hot_pixels", "sky_gradient"})   # made outside apply_image
_GROUPS = ("regions", "moves", "tone", "colour", "detail", "all")
_LOOK_NEUTRAL = dict(contrast_mul=1.0, vibrance_add=0.0, saturation_add=0.0, clarity_mul=1.0,
                     dehaze_mul=1.0, exposure_mul=1.0, curve_mul=1.0, curve_add=0.0,
                     grade_shadows_temp=0.0, grade_shadows_tint=0.0, grade_highlights_temp=0.0,
                     grade_highlights_tint=0.0, dehaze_add=0.0)


def _colour_keys():
    from autoedit.edit import ops
    return frozenset(ops._COLOUR_KEYS | {"temp", "tint"})


class _Remover:
    """Stands in for `autoedit.pipeline.apply_image`: the same call, less one step.
    With `step` None the call passes unchanged."""

    def __init__(self, real):
        self.real, self.step, self.calls, self.last = real, None, 0, None

    def __call__(self, full_rgb, regions, global_settings, compositional=None, palette=None, **kw):
        regions, comp, gs = list(regions), list(compositional or []), dict(global_settings)
        self.calls += 1
        self.last = (regions, dict(gs), comp, palette)     # what the pipeline asked for
        kind, arg = self.step or (None, None)
        if kind == "op":
            gs.pop(arg, None)
        elif kind == "region":
            regions = [e for i, e in enumerate(regions) if i != arg]
        elif kind == "region_op":
            i, key = arg
            regions = [_strip(e, key) if j == i else e for j, e in enumerate(regions)]
        elif kind == "move":
            comp = [e for i, e in enumerate(comp) if i != arg]
        elif kind == "palette":
            palette = None
        elif kind == "group":
            if arg in ("regions", "all"):
                regions = []
            if arg in ("moves", "all"):
                comp = []
            if arg in ("colour", "all"):
                palette = None
            drop = {"tone": _TONE, "colour": _colour_keys(), "detail": _DETAIL}.get(arg, ())
            gs = {} if arg == "all" else {k: v for k, v in gs.items() if k not in drop}
        return self.real(full_rgb, regions, gs, compositional=comp, palette=palette, **kw)


def _strip(entry, key):
    if isinstance(entry, list):                          # the cells of one region (F2)
        return [(a, {k: v for k, v in s.items() if k != key}) for a, s in entry]
    alpha, s = entry
    return alpha, {k: v for k, v in s.items() if k != key}


def _settings_of(entry):
    return [s for _a, s in entry] if isinstance(entry, list) else [entry[1]]


def _steps(asked, result):
    """[(name, step)] of the first level, from what the base render asked apply_image for."""
    regions, gs, comp, palette = asked
    out = [(f"op:{k}", ("op", k)) for k in sorted(gs) if gs[k] and k not in _NOT_HERE]
    for i, entry in enumerate(regions):
        if any(_settings_of(entry)):
            names = sorted({m.target for s in _settings_of(entry) for m in result.masks if m.ops == s})
            out.append((f"region:{'+'.join(names) or i}", ("region", i)))
    for i, (_alpha, s) in enumerate(comp):
        if s:
            names = sorted({m.target for m in result.composition if m.ops == s})
            out.append((f"move:{'+'.join(names) or i}", ("move", i)))
    if palette is not None and palette[0] is not None and palette[1] > 0:
        out.append(("palette", ("palette", None)))
    return out


def _region_ops(asked, i):
    keys = sorted({k for s in _settings_of(asked[0][i]) for k, v in s.items() if v})
    return [(key, ("region_op", (i, key))) for key in keys]


def badness(report, name, cfg):
    """How far a check is from passing, from `assess_pixels`'s report: above 1 it fails, at 1 it is
    on its limit. None when the report holds no measure for the check."""
    m = report["metrics"]
    if name.startswith("introduced_"):                   # introduced_{luma|rgb}_{high|low}_clipping
        _, kind, end, _ = name.split("_")
        budget = cfg["clip_budget"] if end == "high" else cfg["shadow_clip_budget"]
        return m["clipping"][f"new_{kind}_{end}"] / budget
    if "comparison" not in m:
        return None
    if name == "dark_made_darker":
        s, o = m["source"], m["output"]
        return max(((s[k] - o[k]) / cfg["dark_regress"] if s[k] < cfg["dark_source"] else 0.0)
                   for k in ("fg_p50", "band_bottom_p50"))
    if name == "excessive_color_increase":
        return max(m["saturation_delta"] / cfg["sat_delta"], m["chroma_delta"] / cfg["chroma_delta"])
    if name == "severe_new_banding":
        return m["banding_increase"] / cfg["banding_fail"]
    if name == "encoded_highlight_texture_loss":
        low = m["highlight_texture"]["minimum_retention"]
        return None if low is None else cfg["texture_min_retention"] / max(low, 1e-9)
    if name == "severe_region_boundary_artifact":
        v = m["boundary_curvature_p99"]
        return None if v is None else v / cfg["halo_delta"]
    if name == "sky_edge_halo":
        v = m["sky_edge_halo"]
        return None if v is None else v / cfg["ridge_delta"]
    kind, _, region = name.partition(":")
    if kind in ("blown_light_source", "dulled_light_source"):
        word = "newly_blown" if kind.startswith("blown") else "dulled"
        return m[f"{region}_{word}_fraction"] / cfg["light_clip_fraction"]
    if kind == "skin_colour_shift":
        return m[f"{region}_colour_shift"] / cfg["skin_colour_delta"]
    if name == "dulled_white":
        return m["dulled_white_fraction"] / cfg["dulled_white_share"]
    if name == "flat_area_made_uneven":
        return m["flat_runs_broken"] / cfg["flat_run_share"]
    return None                                          # invalid_*, *_out_of_range: not an edit's


class _NoLook:
    """The decider, with the look's share taken out: its multipliers 1, its additions 0."""

    def __init__(self, inner):
        self.inner, self.name = inner, inner.name

    def decide(self, ctx):
        import dataclasses
        look = ctx.looks.get(ctx.look)
        if look is not None:
            ctx.looks = {**ctx.looks, ctx.look: dataclasses.replace(look, **_LOOK_NEUTRAL)}
        return self.inner.decide(ctx)


def _saved_masks(audit, folder):
    """The arrays of the sidecar's saved masks, as `tone_report.rows_from_sidecars` reads them."""
    path = audit.get("masks_path")
    if not path:
        return {}
    path = path if os.path.isabs(path) else os.path.join(folder, path)
    if not audit.get("masks_sha256") or _sha(path) != audit["masks_sha256"]:
        raise ValueError("missing or corrupt mask provenance")
    with np.load(path, allow_pickle=False) as archive:
        return {name: archive[name] for name in archive.files}


class _Photo:
    """A photo of a run, rendered as `autoedit run` rendered it and judged as
    `tone_report.py --out` judged its export."""
    keep = ("images", "raw")            # what the `look` step's dictionary keeps
    has_export = True

    def __init__(self, pipe, rem, path, sidecar, export):
        from autoedit.imageio import downscale_long_edge, load_image
        from autoedit.quality import load_quality_config
        from autoedit.quality_runner import style_thresholds
        self.pipe, self.rem, self.path = pipe, rem, path
        self.kw = dict(exposure_bias=float(sidecar.get("exposure_bias", 0.0)),
                       batch_group=sidecar.get("batch_group", ""),
                       wb_bias=tuple(sidecar.get("wb_bias") or (0.0, 0.0)))
        audit = sidecar.get("audit") or {}
        self.thr = style_thresholds(audit, None, sidecar.get("style"))
        self.cfg = {**load_quality_config(), **self.thr}
        self.masks = _saved_masks(audit, os.path.dirname(export))
        full = load_image(path, decode={"raw_mode": "none"})
        self.source = {"full": full, "analysis": downscale_long_edge(full, pipe.cfg.analysis_long_edge)}
        self.export = load_image(export).rgb
        self.cache, self.bases, self.last_cache = {"full": {}, "analysis": {}}, {}, None
        self.base_checks = {}           # size -> Auto's fault check of that size's base render
        self.opts = {}                  # step name -> the options its render took (for --write)

    def base(self, size):
        """(float pixels, result, judged pixels, report, what apply_image was asked for) of the
        render with nothing taken out; made once per size."""
        if size not in self.bases:
            out, result = self.render(size, encode=False)
            asked = self.rem.last
            self.base_checks[size] = (self.last_cache or {}).get("check")     # Auto's fault check reads this
            rgb = self.encode(out, result) if self.has_export else out
            self.bases[size] = (out, result, rgb, self.judge(size, rgb), asked)
        return self.bases[size]

    def render(self, size, step=None, bias=None, look=False, encode=True):
        from autoedit.imageio import downscale_long_edge, load_image, raw_opts_from
        cache = self.cache[size]
        if look:
            cache = {k: cache[k] for k in self.keep if k in cache}
        image = None
        if size == "analysis" and "images" not in cache:
            image = downscale_long_edge(load_image(self.path, decode=raw_opts_from(self.pipe.cfg)),
                                        self.pipe.cfg.analysis_long_edge)
        inner, calls = self.pipe.decider, self.rem.calls
        if look:
            self.pipe.decider = _NoLook(inner)
        self.rem.step = step
        try:
            out, result = self._call(image, cache, {**self.kw, **(bias or {})})
        finally:
            self.rem.step, self.pipe.decider = None, inner
        if self.rem.calls == calls:
            raise RuntimeError("the pipeline no longer calls apply_image through autoedit.pipeline")
        self.last_cache = cache
        return (self.encode(out, result) if encode and self.has_export else out), result

    def _call(self, image, cache, kw):
        return self.pipe.process_one(self.path, image=image, _retry_inputs=cache, **kw)

    def write(self, out, result, f):
        """Write `out` as `emit.write_outputs` writes an export."""
        from autoedit import emit, watermark
        cfg = self.pipe.cfg
        emit.write_image(out, f, cfg.out_format, cfg.quality, source=self.path, metadata=cfg.metadata,
                         long_edge=cfg.out_long_edge, watermark=watermark.args(cfg),
                         **emit.finish_args(result, cfg))

    def encode(self, out, result):
        """The pixels `emit.write_outputs` would write, read back as the export judge reads them."""
        import tempfile
        from autoedit.imageio import load_image
        cfg = self.pipe.cfg
        with tempfile.TemporaryDirectory() as tmp:
            f = os.path.join(tmp, "x." + {"jpeg": "jpg", "tiff": "tif"}.get(cfg.out_format, cfg.out_format))
            self.write(out, result, f)
            return load_image(f).rgb

    def judge(self, size, rgb):
        from autoedit.quality import assess_pixels
        return assess_pixels(self.source[size].rgb, rgb, masks=self.masks, thresholds=self.thr)


class _AutoPhoto(_Photo):
    """A photo Auto pulled back: its first attempt, judged as Auto's fault check judged it."""
    keep = ("images", "raw", "simple")
    has_export = False

    def __init__(self, pipe, rem, path, sidecar, export):
        super().__init__(pipe, rem, path, sidecar, export)
        shoot = ((sidecar.get("audit") or {}).get("auto") or {}).get("shoot")
        if shoot:
            self.kw["auto_shoot"] = shoot

    def _call(self, image, cache, kw):
        render = type(self.pipe).process_one.__wrapped__        # past the retry
        if "simple" not in cache:                                # the Simple anchor, nothing out
            step, self.rem.step = self.rem.step, None
            try:
                render(self.pipe, self.path, image=image, auto_strength=0.0, _retry_inputs=cache, **self.kw)
            finally:
                self.rem.step = step
        return render(self.pipe, self.path, image=image, auto_strength=None, _retry_inputs=cache, **kw)

    def judge(self, size, rgb):
        from autoedit import quality
        check = self.last_cache["check"]
        report = quality.assess_pixels(*check)
        self.cfg = {**quality.load_quality_config(), **check[3]}
        added = quality.added_faults(*check, self.last_cache.get("simple"), first=report)[0]
        return {"failures": added, "metrics": report["metrics"]}


def _blame(row):
    ranked = sorted(row["cleared_by"], key=lambda t: (t[1] is None, t[1] or 0.0, -t[0].count(":")))
    return ranked[0][0] if ranked else None


def _has_look(pipe):
    import dataclasses
    from autoedit import looks as looks_mod
    from autoedit.styles import style_for
    name = pipe.cfg.look or style_for(pipe.cfg.style, pipe.styles).look
    look = pipe.looks.get(name, looks_mod.Look())
    return look != dataclasses.replace(look, **_LOOK_NEUTRAL)


def _sweep(photo, size, checks, names=None):
    """Take steps out at one size, for the checks the base render at that size fails.
    names None: every first-level step, the keys of a region that clears a check, and the groups for
    a check no single step clears. names given: only the steps and groups named (the confirmation)."""
    out, result, _rgb, base, asked = photo.base(size)
    live = [c for c in checks if c in base["failures"]]
    rows = {c: {"base": badness(base, c, photo.cfg), "cleared_by": [], "nearest": None, "groups": []}
            for c in live}
    tried = []
    if not live:
        return rows, tried
    wanted = (lambda n: True) if names is None else (lambda n: n in names)

    def trial(name, rgb, group=False):
        tried.append(name)
        report = photo.judge(size, rgb)
        new = sorted(set(report["failures"]) - set(base["failures"]))
        cleared = []
        for c in live:
            row, gone = rows[c], c not in report["failures"]
            if group:
                if gone and not row["cleared_by"]:
                    row["groups"].append(name)
                continue
            b = badness(report, c, photo.cfg)
            if b is not None and (row["nearest"] is None or b < row["nearest"][1]):
                row["nearest"] = [name, b]
            if gone:
                row["cleared_by"].append([name, b, new])
                cleared.append(c)
        return cleared

    def go(name, group=False, **opts):
        photo.opts[name] = opts
        return trial(name, photo.render(size, **opts)[0], group)

    for name, step in _steps(asked, result):
        cleared = go(name, step=step) if wanted(name) else []
        if step[0] == "region":
            for key, sub in _region_ops(asked, step[1]):        # which of the region's keys
                if (names is None and cleared) or (names is not None and f"{name}:{key}" in names):
                    go(f"{name}:{key}", step=sub)
    if photo.kw["exposure_bias"] and wanted("bias:exposure"):
        go("bias:exposure", bias={"exposure_bias": 0.0})
    if any(photo.kw["wb_bias"]) and wanted("bias:wb"):
        go("bias:wb", bias={"wb_bias": (0.0, 0.0)})
    if _has_look(photo.pipe) and wanted("look"):
        go("look", look=True)
    if photo.has_export and wanted("export"):
        photo.opts["export"] = {"export": True}
        trial("export", out)
    if any(not rows[c]["cleared_by"] for c in live):
        for g in _GROUPS:
            if wanted(f"group:{g}"):
                go(f"group:{g}", group=True, step=("group", g))
    return rows, tried


def _attribute(photo, checks, size="auto"):
    """({check: row}, steps tried). Every verdict is made at full size; with size "auto" the
    analysis picture only picks the steps to try there."""
    rows, tried, todo = {}, [], list(checks)
    if size == "auto":
        scout, tried = _sweep(photo, "analysis", checks)
        names = set()
        for c, row in scout.items():
            pick = {t[0] for t in row["cleared_by"]} or ({row["nearest"][0]} if row["nearest"] else set())
            row["scout"] = sorted(pick | set(row["groups"]))
            names |= set(row["scout"])
        confirmed, more = _sweep(photo, "full", list(scout), names=names) if scout else ({}, [])
        tried += more
        for c, row in confirmed.items():
            if row["cleared_by"] or row["groups"]:
                rows[c] = {**row, "scout": scout[c]["scout"], "size": "confirmed"}
        todo = [c for c in checks if c not in rows]
        for c in todo:
            rows[c] = {"size": "full" if c in scout else "full_size_only"}
    if todo:
        swept, more = _sweep(photo, "full", todo)
        tried += more
        for c in todo:
            empty = {"base": None, "cleared_by": [], "nearest": None, "groups": []}
            rows[c] = {**swept.get(c, empty), "size": rows.get(c, {}).get("size", "full")}
    for row in rows.values():
        row["blame"] = _blame(row)
    return rows, tried


@contextlib.contextmanager
def _stand_in():
    import autoedit.pipeline as pipeline
    real = pipeline.apply_image
    pipeline.apply_image = rem = _Remover(real)
    try:
        yield rem
    finally:
        pipeline.apply_image = real


def _where(check, source, rgb, report, cfg):
    """Where a check points, as shares of the frame (x, y); None for a check of the whole frame."""
    if check.startswith("introduced_") and check.endswith("_clipping"):
        from autoedit.imageio import luma
        _, kind, end, _ = check.split("_")
        op, level = (np.greater, cfg["highlight_level"]) if end == "high" else (np.less, cfg["shadow_level"])
        a, b = np.asarray(source, np.float32), np.asarray(rgb, np.float32)
        if kind == "luma":
            new = op(luma(b), level) & ~op(luma(a), level)
        else:
            new = (op(b, level) & ~op(a, level)).any(axis=-1)
        return list(_hot_block(new.astype(np.float32)))
    if check == "encoded_highlight_texture_loss":
        patches = report["metrics"]["highlight_texture"]["patches"]
        if patches:
            p = min(patches, key=lambda q: q["retention"])
            h, w = np.asarray(rgb).shape[:2]
            half = cfg["artifact_patch_size"] / 2
            return [(p["x"] + half) / w, (p["y"] + half) / h]
    return None


def _judges(sidecar, export_fails, only_failing):
    attempts = ((sidecar.get("audit") or {}).get("auto") or {}).get("safety_attempts")
    return (["export"] if export_fails else []) + (["auto"] if attempts and not only_failing else [])


def _uncovered(sidecar):
    found = sorted(k for k in _NOT_HERE if (sidecar.get("global_settings") or {}).get(k))
    notes = [n for n in sidecar.get("notes") or [] if isinstance(n, str)
             and n.startswith(("reference match", "backdrop:", "hidden on request"))]
    return found + notes


def _attribute_photo(pipe, rem, path, sidecar, export, judge, args):
    """One row for one judge, or (None, reason) when the export is not reproduced."""
    t0 = time.perf_counter()
    kind = _Photo if judge == "export" else _AutoPhoto
    photo = kind(pipe, rem, path, sidecar, export)
    row = {"photo": sidecar.get("image"), "judge": judge, "uncovered": _uncovered(sidecar)}
    if judge == "export":
        report = photo.judge("full", photo.export)
        checks = [c for c in report["failures"] if badness(report, c, photo.cfg) is not None]
        base_rgb = photo.base("full")[2]
        if base_rgb.shape != photo.export.shape:
            return None, "the render's shape is not the export's"
        row["export_max_diff"] = float(255 * np.abs(base_rgb - photo.export).max())
        if row["export_max_diff"] != 0:
            return None, "not_reproduced"
    else:
        first = sidecar["audit"]["auto"]["safety_attempts"][0]["failures"]
        base_failures = photo.base("full")[3]["failures"]
        checks = [c for c in first if c in base_failures]
        row["not_reproduced"] = [c for c in first if c not in base_failures]
    rows, tried = _attribute(photo, checks, args.size)
    out, result, rgb, report, _ = photo.base("full")
    src, pix = (photo.source["full"].rgb, rgb) if judge == "export" else photo.base_checks["full"][:2]
    for c, r in rows.items():
        r["where"] = _where(c, src, pix, report, photo.cfg)
    row.update(steps_tried=tried, checks=rows)
    if args.write:
        os.makedirs(args.write, exist_ok=True)
        stem = os.path.splitext(os.path.basename(row["photo"]))[0]
        if judge == "auto":
            stem += ".auto"
        for blame in sorted({r["blame"] for r in rows.values() if r["blame"]}):
            opts = photo.opts[blame]
            if opts.get("export"):
                o, res = out, result
            else:
                o, res = photo.render("full", encode=False, **opts)
            name = blame.replace(":", "-").replace("+", "-")
            photo.write(o, res, os.path.join(args.write, f"{stem}.without-{name}.jpg"))
    row["seconds"] = time.perf_counter() - t0
    return row, None


def cmd_attribute(args) -> int:
    from autoedit.pipeline import Pipeline
    try:
        with open(os.path.join(args.run, "run.json"), encoding="utf-8") as fh:
            manifest = json.load(fh)
    except (OSError, ValueError):
        print(f"attribute: no run.json in {args.run}", file=sys.stderr)
        return 2
    pipe = Pipeline.build(_config(args, None))
    pipe.use_mask_cache(args.run)
    rows, errors, passed, photos, not_reproduced, attributed = [], [], 0, 0, 0, 0
    not_edit = Counter()
    with _stand_in() as rem:
        for record in _pairs(args.run):
            if args.limit is not None and attributed >= args.limit:
                break
            name = os.path.basename(record["sidecar"])
            try:
                with open(record["sidecar"], encoding="utf-8") as fh:
                    sidecar = json.load(fh)
                name = sidecar["image"]
                if args.photo and name not in args.photo:
                    continue
                photos += 1
                path = os.path.join(manifest.get("input_dir", ""), name)
                if _sha(path) != (sidecar.get("audit") or {}).get("source_sha256"):
                    raise ValueError("the source is not the one the run edited")
                photo = _Photo(pipe, rem, path, sidecar, record["output"])
                report = photo.judge("full", photo.export)
                fails = [c for c in report["failures"] if badness(report, c, photo.cfg) is not None]
                not_edit.update(c for c in report["failures"] if c not in fails)
                judges = _judges(sidecar, bool(fails), args.only_failing)
                if not judges:
                    passed += 1
                else:
                    attributed += 1
                for judge in judges:
                    row, why = _attribute_photo(pipe, rem, path, sidecar, record["output"], judge, args)
                    if row is None:
                        not_reproduced += 1
                        if why != "not_reproduced":
                            errors.append({"photo": name, "error": why})
                        continue
                    rows.append(row)
            except Exception as exc:                     # one bad photo never stops the report
                errors.append({"photo": name, "error": f"{type(exc).__name__}: {exc}"})
    table, table_auto, nearest, full_only = {}, {}, {}, Counter()
    for row in rows:
        into = table if row["judge"] == "export" else table_auto
        for c, r in row["checks"].items():
            step = r["blame"] or ("none alone" if r["groups"] else "not the edit")
            into.setdefault(c, Counter())[step] += 1
            if step == "none alone" and r["nearest"]:
                nearest.setdefault(c, Counter())[r["nearest"][0]] += 1
            full_only[c] += r["size"] == "full_size_only"
    seconds = [r["seconds"] for r in rows]
    summary = {"photos": photos, "passed": passed, "rows": len(rows), "not_reproduced": not_reproduced,
               "errors": errors,
               "table": {c: dict(v.most_common()) for c, v in table.items()},
               "table_auto": {c: dict(v.most_common()) for c, v in table_auto.items()},
               "nearest_when_none_alone": {c: dict(v.most_common()) for c, v in nearest.items()},
               "full_size_only": {c: n for c, n in full_only.items() if n},
               "not_an_edit_check": dict(not_edit),
               "seconds": {"median_per_row": _median(seconds), "total": float(sum(seconds))}}
    _write_json(args.out, {"run": args.run, "size": args.size, "summary": summary, "rows": rows})
    for label, t in (("table", table), ("table_auto", table_auto)):
        for c, counts in sorted(t.items()):
            for step, n in counts.most_common():
                print(f"{label}\t{c}\t{step}\t{n}")
    print(f"attributed {len(rows)} rows of {photos} photos; {passed} passed; "
          f"{not_reproduced} not reproduced; {len(errors)} errors")
    return 0


# ── masks ─────────────────────────────────────────────────────────────────────────────────────

_GRID = 512
_JUST_UNDER = 0.05


def _analysis(pipe, path):
    from autoedit.imageio import downscale_long_edge, load_image, raw_opts_from
    return downscale_long_edge(load_image(path, decode=raw_opts_from(pipe.cfg)), pipe.cfg.analysis_long_edge)


def _concepts_of(pipe) -> list[str]:
    from autoedit.styles import style_for
    return list(dict.fromkeys(pipe.concepts_for(style_for(pipe.cfg.style, pipe.styles))))


def _raw(pipe, image, concepts, bare=False):
    """The pipeline's own raw masks of a picture. `bare`: without a disk cache and without a path, so a
    picture that is not a photo (the mirrored one) is never kept as one."""
    from dataclasses import replace
    from autoedit.segment import DiskMaskCache
    words = pipe._segment_words(concepts, [], False)
    saved = pipe.segmenter
    try:
        if bare:
            image = replace(image, path=None)
            while isinstance(pipe.segmenter, DiskMaskCache):
                pipe.segmenter = pipe.segmenter.inner
        return pipe._segment(image, concepts, words) if words else []
    finally:
        pipe.segmenter = saved


def _flip(raw):
    from dataclasses import replace
    return [replace(r, mask=r.mask[:, ::-1].copy()) for r in raw]


def _grid_shape(hw):
    """The shape whose long edge is 512 and whose aspect is that of `hw`."""
    scale = _GRID / max(hw)
    return max(1, round(hw[0] * scale)), max(1, round(hw[1] * scale))


def _grid(mask, grid):
    """A bool mask resized to the shape `grid`."""
    return np.asarray(Image.fromarray(mask.astype(np.uint8) * 255).resize(
        (grid[1], grid[0]), Image.Resampling.BILINEAR)) > 127


def _iou(a, b) -> float:
    union = int((a | b).sum())
    return float((a & b).sum() / union) if union else 1.0


def _holes(mask) -> float:
    """Share of the filled outline that is hole, on a grid of at most 256 pixels."""
    from PIL import ImageDraw
    scale = min(1.0, 256 / max(mask.shape))
    if not mask.any():
        return 0.0
    small = np.asarray(Image.fromarray(mask.astype(np.uint8) * 255).resize(
        (max(1, round(mask.shape[1] * scale)), max(1, round(mask.shape[0] * scale))), Image.Resampling.NEAREST)) > 0
    pad = np.zeros((small.shape[0] + 2, small.shape[1] + 2), np.uint8)
    pad[1:-1, 1:-1] = small
    img = Image.fromarray(pad * 100).copy()           # a copy: the array view is read-only
    ImageDraw.floodfill(img, (0, 0), 255)               # the background that touches the frame
    outside = np.asarray(img)[1:-1, 1:-1] == 255
    holes = int((~outside & ~small).sum())
    filled = int((~outside).sum())
    return holes / filled if filled else 0.0


def _mask_facts(raw, resolved, meta, band, concepts):
    """Per concept of one picture: found, best score, just under, frame-edge share, holes."""
    from autoedit.concepts import meta_for
    from autoedit.edit.mask import snap_to_edges
    by = {r.name: r for r in raw}
    found = {d.name: d.present for d in resolved.detected}
    facts = {}
    for name in concepts:
        r, cm = by.get(name), meta_for(name, meta)
        if r is None:
            facts[name] = {"found": False, "score": None, "just_under": False, "edge_share": None, "holes": None}
            continue
        n = int(r.mask.sum())
        added = int(snap_to_edges(r.mask, band).sum()) - n if band > 0 and n else 0
        facts[name] = {"found": bool(found.get(name)), "score": float(r.score),
                       "just_under": cm.min_score - _JUST_UNDER <= r.score < cm.min_score,
                       "edge_share": added / n if n else None, "holes": _holes(r.mask) if n else None}
    return facts


def _label_masks(resolved):
    return {r.name: r.mask for r in resolved.regions}


def _compare(a, b, ra, rb, concepts) -> dict:
    """Per concept: found in both / one / neither, the overlap of the raw masks where both, and the
    share of the frame that one picture's arbitrated region has and the other's has not."""
    la, lb = _label_masks(ra), _label_masks(rb)
    out = {}
    for name in concepts:
        fa, fb = a[name]["found"], b[name]["found"]
        row = {"found": "both" if fa and fb else "one" if fa or fb else "neither", "iou": None, "region_change": None}
        if fa and fb:
            row["iou"] = _iou(ra.union[name], rb.union[name])
        if name in la or name in lb:
            ma = la.get(name)
            mb = lb.get(name)
            shape = ra.shape if ma is not None else rb.shape
            ma = ma if ma is not None else np.zeros(shape, bool)
            mb = mb if mb is not None else np.zeros(shape, bool)
            row["region_change"] = float((ma ^ mb).mean())
        out[name] = row
    return out


def _outline(mask):
    inner = mask.copy()
    inner[1:] &= mask[:-1]
    inner[:-1] &= mask[1:]
    inner[:, 1:] &= mask[:, :-1]
    inner[:, :-1] &= mask[:, 1:]
    return mask & ~inner


def _overlay(image, a, b, path) -> None:
    rgb = (np.clip(image.rgb, 0, 1) * 255 + 0.5).astype(np.uint8)
    rgb[_outline(a)] = (255, 40, 40)
    rgb[_outline(b)] = (40, 220, 255)
    Image.fromarray(rgb).save(path)


def _share(rows, key):
    got = [r[key] for r in rows if r.get(key) is not None]
    return _median(got)


def cmd_masks(args) -> int:
    from autoedit.pipeline import Pipeline
    from autoedit.segment.resolve import resolve
    pipe = Pipeline.build(_config(args, None))
    concepts, band = _concepts_of(pipe), pipe._snap_px() or int((pipe.rules.get("masks") or {}).get("snap_edge_px", 12))
    files = _set_files(args.set_name)[:args.limit]
    partner = {os.path.splitext(os.path.basename(f))[0]: f for f in _set_files(args.pair_with)} if args.pair_with else {}
    rows, failed, worst = [], [], []
    for path in files:
        stem = os.path.splitext(os.path.basename(path))[0]
        try:
            image = _analysis(pipe, path)
            shape = image.rgb.shape[:2]
            from dataclasses import replace
            raw = _raw(pipe, image, concepts)
            res = resolve(raw, concepts, pipe.meta, shape)
            facts = _mask_facts(raw, res, pipe.meta, band, concepts)
            mirror = replace(image, rgb=image.rgb[:, ::-1].copy())
            raw_m = _flip(_raw(pipe, mirror, concepts, bare=True))
            res_m = resolve(raw_m, concepts, pipe.meta, shape)
            mir = _compare(facts, _mask_facts(raw_m, res_m, pipe.meta, band, concepts), res, res_m, concepts)
            pair = None
            if stem in partner and partner[stem] != path:
                other, grid = _analysis(pipe, partner[stem]), _grid_shape(shape)
                raw_p = _raw(pipe, other, concepts)
                res_p = resolve(raw_p, concepts, pipe.meta, other.rgb.shape[:2])
                facts_p = _mask_facts(raw_p, res_p, pipe.meta, band, concepts)
                pair = _compare(facts, facts_p, _on_grid(res, grid), _on_grid(res_p, grid), concepts)
        except Exception as exc:                          # one bad photo never stops a report
            failed.append({"photo": stem, "error": f"{type(exc).__name__}: {exc}"})
            continue
        for name in concepts:
            row = {"photo": stem, "concept": name, **facts[name], "mirror": mir[name],
                   "pair": pair[name] if pair else None}
            rows.append(row)
            if args.overlays and mir[name]["found"] != "neither":
                stable = mir[name]["iou"] if mir[name]["iou"] is not None else 0.0
                worst.append((stable, stem, name, image, res.union.get(name), res_m.union.get(name)))
    if args.overlays and worst:
        os.makedirs(args.overlays, exist_ok=True)
        for _, stem, name, image, a, b in sorted(worst, key=lambda w: w[0])[:args.worst]:
            empty = np.zeros(image.rgb.shape[:2], bool)
            _overlay(image, a if a is not None else empty, b if b is not None else empty,
                     os.path.join(args.overlays, f"{stem}.{name}.png"))
    summary = {}
    for name in concepts:
        mine = [r for r in rows if r["concept"] == name]
        entry = {"photos": len(mine), "found": sum(r["found"] for r in mine),
                 "just_under": sum(r["just_under"] for r in mine),
                 "median_edge_share": _share(mine, "edge_share"), "median_holes": _share(mine, "holes")}
        for label, key in (("mirror", "mirror"), ("pair", "pair")):
            got = [r[key] for r in mine if r[key]]
            entry[label] = {**{k: sum(g["found"] == k for g in got) for k in ("both", "one", "neither")},
                            "median_iou": _median([g["iou"] for g in got if g["iou"] is not None]),
                            "median_region_change": _median([g["region_change"] for g in got
                                                             if g["region_change"] is not None])}
        summary[name] = entry
    _write_json(args.out, {"set": args.set_name, "pair_with": args.pair_with, "backend": pipe.cfg.backend,
                           "concepts": concepts, "snap_edge_px": band, "failed": failed,
                           "summary": summary, "rows": rows})
    for name, e in summary.items():
        print(f"{name}\t{e['photos']}\t{e['found']}\t{e['mirror']['both']}/{e['mirror']['one']}/{e['mirror']['neither']}\t"
              f"{e['mirror']['median_iou']}\t{e['pair']['median_iou']}\t{e['just_under']}")
    print(f"{len(files) - len(failed)} photos, {len(failed)} failed")
    return 0


def _on_grid(resolved, grid):
    """The resolved masks on one grid, so two pictures of unlike size compare."""
    from dataclasses import replace
    regions = [replace(r, mask=_grid(r.mask, grid)) for r in resolved.regions]
    return replace(resolved, regions=regions, union={n: _grid(m, grid) for n, m in resolved.union.items()}, shape=grid)


# ── stress ────────────────────────────────────────────────────────────────────────────────────

# The checks of `quality.py` that read the neighbourhood of an outline or the evenness of a flat area.
_EDGE_CHECKS = ("severe_region_boundary_artifact", "sky_edge_halo", "flat_area_made_uneven")


def _edit(rgb, alpha, step):
    """The picture with one regional exposure step, through the product's own apply."""
    from autoedit.edit import apply_image
    return apply_image(rgb, [(alpha, {"exposure": float(step)} if step else {})], {})   # no ops, no edit


def _stress_region(rgb, mask, masks, feather, steps, adaptive=None):
    """One region's exposure steps, up and down, applied as the pipeline applies a regional edit.

    Returns {"up"|"down": {"clean": largest step before the first edge fault (0 if the first fails; the largest step tried when
    "capped": no step failed, so it is a ceiling, not a measurement),
    "first_fail": the edge check that failed first, "tone": tone checks seen up to there, apart},
    "pairs": {"up"|"down": [broken, pairs] at one stop}, "alpha": the mask's alpha}."""
    from autoedit.edit import build_alpha
    from autoedit.imageio import luma
    from autoedit.quality import assess_pixels
    alpha = build_alpha(mask, rgb.shape[:2], feather, guide=luma(rgb), adaptive=adaptive)
    out = {"pairs": {}, "alpha": alpha}
    for way, sign in (("up", 1.0), ("down", -1.0)):
        clean, first, tone, capped = 0.0, None, set(), True
        for step in sorted(steps):
            edited = _edit(rgb, alpha, sign * step)
            fails = assess_pixels(rgb, edited, masks=masks, thresholds={"auto_checks": True})["failures"]
            edge = [f for f in fails if f in _EDGE_CHECKS]
            tone |= {f for f in fails if f not in _EDGE_CHECKS}
            if edge:
                first, capped = edge[0], False
                break
            clean = float(step)
        out[way] = {"clean": clean, "capped": capped, "first_fail": first, "tone": sorted(tone)}
        edited = _edit(rgb, alpha, sign)
        out["pairs"][way] = list(broken_pairs(rgb, edited))
    return out


def _worst_spots(rgb, alpha, sign, count=3, size=128):
    """Centres of the `count` places along the mask's edge where the one-stop edit bends the picture most."""
    from autoedit.imageio import luma
    edited = _edit(rgb, alpha, sign)
    d = luma(edited) - luma(rgb)
    bend = np.zeros(d.shape, np.float32)
    bend[1:-1, 1:-1] = np.abs(4 * d[1:-1, 1:-1] - d[:-2, 1:-1] - d[2:, 1:-1] - d[1:-1, :-2] - d[1:-1, 2:])
    bend[(alpha < 0.02) | (alpha > 0.98)] = 0
    spots = []
    for _ in range(count):
        y, x = np.unravel_index(int(bend.argmax()), bend.shape)
        if bend[y, x] <= 0:
            break
        spots.append((int(y), int(x)))
        bend[max(0, y - size):y + size, max(0, x - size):x + size] = 0
    return edited, spots


def _crop(rgb, edited, spot, size=128):
    h, w = rgb.shape[:2]
    y0, x0 = min(max(0, spot[0] - size // 2), max(0, h - size)), min(max(0, spot[1] - size // 2), max(0, w - size))
    pair = np.concatenate([rgb[y0:y0 + size, x0:x0 + size], edited[y0:y0 + size, x0:x0 + size]], axis=1)
    return Image.fromarray((np.clip(pair, 0, 1) * 255 + 0.5).astype(np.uint8))


def _quartiles(values):
    return {"n": len(values)} | ({"median": None, "q1": None, "q3": None} if not values else
            dict(zip(("q1", "median", "q3"), (float(x) for x in np.percentile(values, (25, 50, 75))))))


def _own_masks(region, union):
    """The masks one region is judged by: its own, and the sky and cloud ones the halo check reads."""
    return {**{n: union[n] for n in ("sky", "cloud") if n in union}, region.name: region.mask}


def cmd_stress(args) -> int:
    from dataclasses import replace
    from autoedit.concepts import meta_for
    from autoedit.imageio import downscale_long_edge, load_image, raw_opts_from
    from autoedit.pipeline import Pipeline
    from autoedit.segment.resolve import resolve
    from autoedit.edit.mask import snap_to_edges
    try:
        steps = sorted({float(x) for x in args.steps.split(",") if x.strip()})
    except ValueError:
        raise SystemExit(f"stress: --steps {args.steps!r}: expected numbers like 0.25,0.5,1.0")
    wanted = {n.strip() for n in args.regions.split(",") if n.strip()} if args.regions else None
    cfg = _config(args, None)
    for key, bad in (("style", "auto"), ("highlight_hold", True), ("fast_analysis", True)):
        if getattr(cfg, key) == bad:
            print(f"stress: the run config has {key}={bad}; stress only matches the product with default settings",
                  file=sys.stderr)
            return 2
    pipe = Pipeline.build(cfg)
    concepts, px = _concepts_of(pipe), pipe._snap_px()
    files = _set_files(args.set_name)[:args.limit]
    rows, failed = [], []
    for path in files:
        stem = os.path.splitext(os.path.basename(path))[0]
        try:
            full = load_image(path, decode=raw_opts_from(pipe.cfg))
            proxy = downscale_long_edge(full, pipe.cfg.analysis_long_edge)
            raw = _raw(pipe, proxy, concepts)
            if px:
                raw = [replace(r, mask=snap_to_edges(r.mask, px)) for r in raw]
            res = resolve(raw, concepts, pipe.meta, proxy.rgb.shape[:2])
            for region in res.regions:
                if wanted and region.name not in wanted:
                    continue
                adaptive = pipe._adaptive()   # F136: handed on only when the setting is on
                got = _stress_region(full.rgb, region.mask, _own_masks(region, res.union), meta_for(region.name, pipe.meta).feather_px, steps,
                                     **({"adaptive": adaptive} if adaptive else {}))
                rows.append({"photo": stem, "region": region.name, "coverage": float(region.coverage),
                             **{w: got[w] for w in ("up", "down")},
                             "broken_pairs_at_one_stop": got["pairs"]})
                if args.crops:
                    os.makedirs(args.crops, exist_ok=True)
                    edited, spots = _worst_spots(full.rgb, got["alpha"], 1.0)
                    for i, spot in enumerate(spots):
                        _crop(full.rgb, edited, spot).save(os.path.join(args.crops, f"{stem}.{region.name}.{i}.png"))
        except Exception as exc:                          # one bad photo never stops a report
            failed.append({"photo": stem, "error": f"{type(exc).__name__}: {exc}"})
    summary = {}
    for name in sorted({r["region"] for r in rows}):
        mine = [r for r in rows if r["region"] == name]
        summary[name] = {"photos": len(mine)}
        for way in ("up", "down"):
            summary[name][way] = {"capped": sum(r[way]["capped"] for r in mine),
                                  **_quartiles([r[way]["clean"] for r in mine if not r[way]["capped"]]),
                                  "first_fail": dict(Counter(r[way]["first_fail"] for r in mine if r[way]["first_fail"]))}
        pairs = [p for r in mine for p in r["broken_pairs_at_one_stop"].values()]
        summary[name]["broken_pairs_at_one_stop"] = {"broken": sum(p[0] for p in pairs), "pairs": sum(p[1] for p in pairs)}
    _write_json(args.out, {"set": args.set_name, "backend": pipe.cfg.backend, "steps": steps,
                           "edge_checks": list(_EDGE_CHECKS), "not_counted": "every other check (clipping, darkness, colour ...)",
                           "failed": failed, "summary": summary, "rows": rows})
    for name, e in summary.items():
        print(f"{name}\t{e['photos']}\tup {e['up']['median']}\tdown {e['down']['median']}\t"
              f"{e['up']['first_fail']}\t{e['broken_pairs_at_one_stop']['broken']}")
    print(f"{len(files) - len(failed)} photos, {len(failed)} failed, {len(rows)} regions")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sets", help="build or check folders of links to photos")
    s.add_argument("name", nargs="?")
    s.add_argument("--folder")
    s.add_argument("--list")
    s.add_argument("--labels")
    s.add_argument("--prefix")
    s.add_argument("--skip", action="append", default=[])
    s.add_argument("--root", default="out-engine")
    s.add_argument("--check", action="store_true")
    s.set_defaults(fn=cmd_sets)
    for name, fn, last in (("pin", cmd_pin, "pins"), ("verify", cmd_verify, "pins"), ("collect", cmd_collect, "out")):
        p = sub.add_parser(name)
        p.add_argument("run")
        p.add_argument(last)
        if name == "pin":
            p.add_argument("--force", action="store_true")
        p.set_defaults(fn=fn)
    p = sub.add_parser("compare")
    p.add_argument("run_a")
    p.add_argument("run_b")
    p.add_argument("out")
    p.add_argument("--max-px", type=int, default=1024)
    p.set_defaults(fn=cmd_compare)
    p = sub.add_parser("expert")
    p.add_argument("run")
    p.add_argument("manifest")
    p.add_argument("out")
    p.set_defaults(fn=cmd_expert)
    p = sub.add_parser("replay")
    p.add_argument("set_name", metavar="SET")
    p.add_argument("out_dir", metavar="OUT_DIR")
    p.add_argument("--style")
    p.add_argument("--set", action="append", default=[], metavar="KEY=VALUE")
    p.add_argument("--backend")
    p.add_argument("--configs-dir")
    p.add_argument("--limit", type=int)
    p.set_defaults(fn=cmd_replay)
    p = sub.add_parser("attribute")
    p.add_argument("run")
    p.add_argument("out")
    p.add_argument("--set", action="append", default=[], metavar="KEY=VALUE")
    p.add_argument("--backend")
    p.add_argument("--configs-dir")
    p.add_argument("--only-failing", action="store_true")
    p.add_argument("--limit", type=int)
    p.add_argument("--photo", action="append", default=[])
    p.add_argument("--size", choices=("auto", "full"), default="auto")
    p.add_argument("--write")
    p.set_defaults(fn=cmd_attribute)
    p = sub.add_parser("masks")
    p.add_argument("set_name", metavar="SET")
    p.add_argument("out")
    p.add_argument("--pair-with")
    p.add_argument("--set", action="append", default=[], metavar="KEY=VALUE")
    p.add_argument("--backend")
    p.add_argument("--configs-dir")
    p.add_argument("--limit", type=int)
    p.add_argument("--overlays")
    p.add_argument("--worst", type=int, default=8)
    p.set_defaults(fn=cmd_masks)
    p = sub.add_parser("stress")
    p.add_argument("set_name", metavar="SET")
    p.add_argument("out")
    p.add_argument("--regions")
    p.add_argument("--steps", default="0.25,0.5,1.0,1.5")
    p.add_argument("--set", action="append", default=[], metavar="KEY=VALUE")
    p.add_argument("--backend")
    p.add_argument("--configs-dir")
    p.add_argument("--limit", type=int)
    p.add_argument("--crops")
    p.set_defaults(fn=cmd_stress)
    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
