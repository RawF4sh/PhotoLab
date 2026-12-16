# 34. Sub-spec: the sky between branches

Status: done
Blocked by: 05, 30
Spec: [F131](../F131-engine-programme.md), sub-feature F137
Who: Planner (Fable, max)

## Goal

Write `docs/plans/F137-sky-between-branches.md`. Under Auto the `land` region is every pixel no
other region claimed (`segment/resolve.py::landscape_regions`), so the sky seen through branches,
railings and wires is edited as land while the open sky beside it is edited as sky. F66 measured
the result: the flat-area check fails on 32 of 97 first renders, and a trim of the outline hides
the fault from the check without removing it.

## The measure that decides

The broken like-ended pairs of ticket 02, which see through a lattice, and a blind panel. Not the
flat-area check: F66 showed it can be satisfied while the picture gets worse.

## Candidates to prototype, each replayed on `auto-dev`

1. A pixel no region claimed joins the sky when it looks like the claimed sky (brightness and
   colour within the sky's own spread) and reaches it through a short gap.
2. A soft matte of the sky inside a band around its outline, from the photo itself, then
   arbitrated to one region per pixel.
3. No change to the regions; instead the land's edit near the sky is held to the sky's.

F66's note stands as a warning for the first two: "A join that hops through the lattice runs on
into texture." Each prototype is therefore also read on the photos where the like-ended pairs
were already low: they must not rise.

Prototypes live in a copy of the tree under `out-engine/lattice/proto/`. For each:
`engine_report.py replay out-engine/sets/auto-dev <folder> --style auto --set auto_unreleased=true --backend sam3`
and its summary against ticket 05's.

## What the sub-spec must hold

- The candidate chosen and the numbers of the ones dropped.
- One key under `[auto]` in `auto.toml` whose neutral value gives today's regions exactly, and
  its first value. An `auto.toml` without the key must still load and mean the neutral value:
  the baseline's frozen trees are run again later.
- How invariant 4 holds: the label map stays arbitrated, one region for a pixel.
- A Style saved by a user keeps today's regions (O13): where that is decided in the code.
- The files ticket 35 may touch, the tests, and the acceptance numbers for ticket 36: photos over
  1.0 broken like-ended pairs fall by half; photos pulled back do not rise; the median distance
  from Simple does not fall; no photo gains a failure or a review mark.

## Done when

- One candidate meets those numbers in prototype, or none does: then F137 closes with the table,
  tickets 35 and 36 are set to `wontfix`, and O11 (a stricter check) is the only way left, the
  owner's.
- `python3 scripts/check_public_repo.py` passes. No git writes.

## Comments

- 2026-12-14: F137 sub-spec written from a prototype of all three candidates (Sonnet agent, out-engine/lattice/proto/; 14 auto-dev photos on cached masks, reference = unchanged copy). No candidate halves the photos over 1.0 broken like-ended pairs: reference 10/14; candidate 1 (join) 9 or 8, 2 (matte) 9, 3 (hold) 9; only 12 % of broken pairs lie between sky and land, so removing all of them gives 10 -> 8 (ceiling). F137 closes; 35 and 36 wontfix. The next lever (land against water/mountain/grass, 68 % of pairs) is F138's neighbour limit or O11.
