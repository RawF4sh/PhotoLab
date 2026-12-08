"""Measure local style target ranges from eligible finished photographs or screened forum pairs.

To derive a target from an independently audited scene:
  python -I scripts/style_target.py --pairs curated-web/auto-pairs --scene twilight \
    --out out-webloop/goals/targets.toml --limits-out out-webloop/goals/auto.toml

Use --scene landscape to pool the eligible landscape pairs. The two generated files hold
numeric tables for the active configs; generating evidence never switches on a release.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import re
import sys
import tomllib

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import web_corpus
import auto_pairs
from autoedit import pair_goals
from autoedit.contract import RunConfig
from autoedit.edit.reference import reference_features
from autoedit.edit.style_target import CONTROLS
from autoedit.imageio import downscale_long_edge, load_image
from autoedit.paths import dump_toml
from autoedit.pipeline import Pipeline
from autoedit.styles import load_styles

MIN_TARGET = 12  # fewest photos of the frozen group a target list may hold
KINDS = {"blue_hour": "blue_hour", "sunset_glow": "sunset", "moody_landscape": "moody"}


def finished_files(list_path, manifest_path, style):
    """Verify the frozen role, provenance and bytes before using a target photo."""
    freeze = list_path.parent / "split.json"
    if not freeze.exists():
        freeze = list_path.parent / "planned-partitions.json"
    frozen = json.loads(freeze.read_text(encoding="utf-8"))
    eligible = set(frozen[KINDS[style]]["target"])
    reserved = {photo for roles in frozen.values() for role in ("panel", "holdout") for photo in roles[role]}
    if eligible & reserved:
        raise ValueError("a target belongs to a tuning or held-back set")
    paths = [Path(p).resolve() for p in list_path.read_text(encoding="utf-8").splitlines() if p.strip()]
    with manifest_path.open(newline="", encoding="utf8") as stream:
        records = {r["id"]: r for r in csv.DictReader(stream)}
    other = [records[key] for key in reserved if key in records]
    excluded_hashes = {r.get("sha256") for r in other}
    excluded_authors = {r["author"].casefold() for r in other if r.get("author")}
    near_authors = {web_corpus.same_author(r["author"]) for r in other if r.get("author")}
    near = 0
    by_path = {}
    cfg = web_corpus.config()
    for photo in eligible:
        row = records[photo]
        if (row["source"], row["role"], row["kind"]) != ("commons", "finished", KINDS[style]):
            raise ValueError("target requires an eligible finished photo")
        if row["sha256"] in excluded_hashes or row["author"].casefold() in excluded_authors:
            raise ValueError("a tuning or held-back photo or photographer overlaps the target set")
        near += web_corpus.same_author(row["author"]) in near_authors
        path = web_corpus.check_row(row, cfg, manifest_path.parent)
        by_path[path] = row
    # The list may be a part of the frozen group (an owner's pick), never a photo from outside it.
    if len(paths) != len(set(paths)) or not set(paths) <= by_path.keys() or len(paths) < MIN_TARGET:
        raise ValueError(f"target list must be at least {MIN_TARGET} distinct photos of the frozen target group")
    seen_hashes = set()
    for path in paths:
        actual = web_corpus.digest(path)
        if actual != by_path[path]["sha256"] or actual in seen_hashes:
            raise ValueError("duplicate or changed target photo")
        seen_hashes.add(actual)
    if near:
        # A split drawn before credits were normalised. `web_corpus.py split` warns the same way.
        print(f"warning: {near} target photos are by an author who is in a tuning or held-back set "
              "under another spelling of the credit")
    return paths


CORPUS_ID = re.compile(rf"(?:{'|'.join(web_corpus.SOURCES)})-[0-9a-f]{{8,}}")


def owner_files(list_path):
    """Only the owner's own photographs: never a corpus file, wherever it was copied."""
    photos = [Path(line.strip()).expanduser().resolve() for line in list_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    for path in photos:
        if path.suffix.lower() == ".toml":
            raise ValueError("expected an owner photograph")
        if CORPUS_ID.match(path.stem):
            raise ValueError("a web corpus file cannot be marked as an owner target")
        for folder in path.parents:
            if _is_corpus(folder) and path.relative_to(folder).parts[:2] != ("owner", "photos"):
                raise ValueError("inside a web corpus only owner/photos holds the owner's photographs")
    return photos


def _is_corpus(folder):
    """A folder of this tool: its manifest.csv has the licence and checksum columns. Any other
    manifest.csv (a blind gallery has one too) says nothing about where a photo came from."""
    try:
        with (folder / "manifest.csv").open(newline="", encoding="utf-8") as stream:
            return {"licence", "sha256"} <= set(next(csv.reader(stream), []))
    except OSError:
        return False


def ranges_from_samples(samples, fields):
    """One observation per photograph per region, irrespective of its pixel count."""
    tables = {}
    for region, measures in fields.items():
        if measures.get("hold"):
            tables[region] = {"hold": True}
            continue
        observations = [s[region] for s in samples if region in s]
        if observations:
            tables[region] = {key: [round(float(n), 6) for n in np.percentile([s[key] for s in observations], [25, 75])]
                              for key in measures if key in CONTROLS}
    tables["meta"] = {"photos": len(samples),
                      "region_counts": {r: sum(r in s for s in samples) for r in fields if r != "global"}}
    return tables


def extract(files, pipe, fields):
    samples = []
    for index, path in enumerate(files, 1):
        photo = downscale_long_edge(load_image(str(path)), pipe.cfg.analysis_long_edge)
        sample = {"global": reference_features(photo.rgb)}
        def measure(resolved):
            for region in resolved.regions:
                if region.name in fields and region.mask.sum() >= max(16, region.mask.size * .002):
                    sample[region.name] = reference_features(photo.rgb, region.mask)
        pipe.process_one(str(path), image=photo, proxy=photo, do_apply=False, on_resolved=measure)
        samples.append(sample)
        print(f"Measured {index}/{len(files)}", flush=True)
    return ranges_from_samples(samples, fields)


def update_table(path, keys, data):
    """Replace only the named table; keep surrounding config and comments as written."""
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    tomllib.loads(text)
    nested = data
    for key in reversed(keys):
        nested = {key: nested}
    header = re.compile(r"^\[([a-zA-Z0-9_.-]+)\]\s*(?:#.*)?$")
    keep = []
    remove = False
    for line in text.splitlines(keepends=True):
        found = header.fullmatch(line.rstrip())
        if found:
            parts = found.group(1).split(".")
            remove = parts[:len(keys)] == keys
        if not remove:
            keep.append(line)
    result = "".join(keep).rstrip() + "\n\n" + dump_toml(nested)
    # Parse first so an incompatible hand-written table remains untouched.
    tomllib.loads(result)
    return result.lstrip("\n")


def measure_goals(args):
    auto_pairs.isolated()
    if args.pairs.resolve() != auto_pairs.FOLDER.resolve():
        raise ValueError("--pairs must be the private curated-web/auto-pairs acquisition folder")
    outputs = [args.out.resolve(), args.limits_out.resolve()]
    if args.styles_out:
        outputs.append(args.styles_out.resolve())
    if len(set(outputs)) != len(outputs) or any(
            p.suffix.lower() != ".toml" or args.pairs.resolve() in p.parents for p in outputs):
        raise ValueError("choose separate TOML output paths outside the source corpus")
    pairs = auto_pairs.eligible(args.pairs, args.scene)
    provider = auto_pairs.approved_screen(args.pairs)
    screens = auto_pairs.read(auto_pairs.screen_file(args.pairs, provider))
    cfg = RunConfig(backend=args.backend, concepts=list(pair_goals.CONCEPTS), intensity=0)
    pipe = Pipeline.build(cfg)
    samples = []
    for index, (key, sides) in enumerate(pairs.items(), 1):
        before, after, shift = pair_goals.align(*auto_pairs.views(args.pairs, sides))
        sample = pair_goals.measure_pair(before, after, pair_goals.masks_for(before, pipe))
        auto_pairs.save(args.pairs / "measurements" / f"{key}.json", {
            "screen": screens[key]["version"], "screen_provider": provider, "answer": screens[key]["answer"],
            "pair_signature": auto_pairs.signature(sides),
            "alignment": list(shift), **sample})
        samples.append(sample)
        print(f"Measured {index}/{len(pairs)}", flush=True)
    target, limits = pair_goals.summarize(samples, args.scene)
    target_name = "auto_" + args.scene
    # Keep non-slider safety limits (such as chroma) specified in the existing configuration.
    prior = tomllib.loads(outputs[1].read_text(encoding="utf-8")) if outputs[1].exists() else {}
    merged = {**prior.get("limits", {}).get(args.scene, {}), **limits}
    contents = [update_table(outputs[0], [target_name], target),
                update_table(outputs[1], ["limits", args.scene], merged)]
    if args.styles_out:
        prior = tomllib.loads(outputs[2].read_text(encoding="utf-8")) if outputs[2].exists() else {}
        names = dict.fromkeys(("landscape", *pair_goals.SCENES), "auto_landscape")
        names.update(prior.get("auto", {}).get("targets", {}))
        names[args.scene] = target_name
        contents.append(update_table(outputs[2], ["auto", "targets"], names))
    # Publish the routing table last; it will only ever name a target already on disk.
    for path, content in zip(outputs, contents):
        web_corpus.write_atomic(path, content.encode())
    print(f"{args.scene}: {len(samples)} distinct pairs, {target['meta']['selected']} in the bolder third")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--list", type=Path, help="finished photos, one eligible path per line")
    inputs.add_argument("--pairs", type=Path, help="private forum-pair folder built by auto_pairs.py")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--manifest", type=Path, help="F60 corpus manifest, with split.json beside the list")
    group.add_argument("--owner-files", action="store_true", help="the listed photos are the owner's finished photos")
    parser.add_argument("--style", help="the active finished-photo style, e.g. natural_portrait")
    parser.add_argument("--scene", choices=["landscape", *pair_goals.SCENES])
    parser.add_argument("--styles-out", type=Path, help="also point this scene at the measured goal in styles TOML")
    parser.add_argument("--limits-out", type=Path, help="separate output TOML for the measured per-control limits")
    parser.add_argument("--backend", choices=["sam3", "stub"], default="sam3")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.pairs:
        if not args.scene or not args.limits_out or args.style or args.owner_files or args.manifest:
            parser.error("--pairs takes --scene, --limits-out and --out")
        measure_goals(args)
        return
    if not args.style or not (args.owner_files or args.manifest) or args.scene or args.limits_out or args.styles_out:
        parser.error("--list needs --style and either --manifest or --owner-files")
    cfg = RunConfig(backend=args.backend)
    styles = load_styles(cfg.styles_path)
    if args.style not in styles:
        parser.error("this finished-photo style has been retired; use --pairs for Auto")
    style = styles[args.style]
    if not style.target:
        parser.error("this style does not take a target made from finished photos")
    if args.manifest and args.style not in KINDS:
        parser.error("this style has no eligible F60 partition; use owner-supplied finished photos")
    with open(cfg.targets_path, "rb") as f:
        table = tomllib.load(f)[style.target]
    fields = {k: v for k, v in table.items() if k != "meta"}
    for region, keys in table.get("meta", {}).get("measure", {}).items():
        fields.setdefault(region, dict.fromkeys(keys))
    paths = finished_files(args.list, args.manifest, args.style) if args.manifest else owner_files(args.list)
    if args.out.suffix.lower() != ".toml" or args.out.resolve() in paths:
        parser.error("--out must name a separate TOML target table")
    if not paths or len(set(paths)) != len(paths):
        parser.error("the list must contain distinct finished photos")
    pipe = Pipeline.build(RunConfig(backend=args.backend, concepts=style.concepts, intensity=0))
    report = extract(paths, pipe, fields)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(dump_toml({style.target: report}), encoding="utf8")
    print(f"{style.label}: measured {len(paths)} photos")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as exc:
        raise SystemExit(str(exc)) from None
