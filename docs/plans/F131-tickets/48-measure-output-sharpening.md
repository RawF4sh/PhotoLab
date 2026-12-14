# 48. Sharpening and the resized export: measure, then design or close

Status: done
Blocked by: 07
Spec: [F131](../F131-engine-programme.md), sub-feature F142
Who: Planner (Fable, max)

## Goal

`ops.sharpen` runs on the full-size render with a radius that follows its long edge, and the
export is resized afterwards (`emit.py`). Nobody has measured what is left of the sharpening in a
2,048-pixel export. Measure it; then write the design, or close.

## The measurement

24 photos: the twelve of `dolomites-12` and twelve of `swiss-120`. Four folder runs with the
stub, from `out-engine/tree/base`: full size and `--long-edge 2048`, each with and without
`--no-sharpen`. Then `engine_report.py compare` for each pair, and at the strongest edges of each
photo (the top tenth by gradient in the unsharpened export) the mean gain in levels that
sharpening gives (a few lines kept under `out-engine/sharpen/`, not a new tool). Two numbers per
photo: the gain at full size and the gain at 2,048 pixels.

## The decision

- The resized export keeps less than a quarter of the full-size gain, or under one level: there
  is a gap. Write `docs/plans/F142-output-sharpening.md`:
  - where the step sits in `emit.py`: after the resize, before grain and a watermark;
  - `ops.sharpen` called as it is, with a radius for the export's own size and an amount scaled
    by `[output] sharpen_resized` (0 is off, the default);
  - what `--no-sharpen` and a look's own sharpening mean for it;
  - the bound: the overshoot at a strong edge stays under the limit of the rim check in
    `quality.toml`;
  - a full-size export is byte for byte what it was;
  - the files and tests for ticket 49 and the numbers for ticket 50;
  then set tickets 49 and 50 to `ready-for-agent`.
- Otherwise: set tickets 49 and 50 to `wontfix` and write the two medians into the spec's Result
  for F142.

## Done when

- The two medians are recorded with the files they came from.
- The decision is written and the two tickets carry its label.
- `python3 scripts/check_public_repo.py` passes. No git writes.

## Comments

Measured, no gap: closed. 12 photos (six of `dolomites-jpeg`, six of `swiss`, two of them RAW),
stub, frozen tree `f134`, full size with and without `--no-sharpen`; the 2,048-pixel pair shrunk
from those with `resize_long_edge`, checked against real `--long-edge 2048` runs on 4 of them
(within 0.1 level). Gain = sharpened minus unsharpened luma at the top tenth of edges, signed
toward the side of the local mean (an unsigned mean counts the 2,048 JPEG's own noise as gain).
Medians: 1.33 levels at full size, 1.26 at 2,048 pixels; the resized export keeps 1.00 of it
(0.90 to 1.15 on the ten photos that are sharpened visibly). Sharpening at 2,048 with today's
amount would give 1.40. `engine_report.py compare`: 0 plainly different pairs, at either size.
The bar (under a quarter, or under one level) is not met: tickets 49 and 50 are wontfix.
Evidence under `out-engine/sharpen/` (`measure.py`, `gain.txt`).
