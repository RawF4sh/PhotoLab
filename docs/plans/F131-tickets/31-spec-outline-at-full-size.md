# 31. Sub-spec: an outline that carries a stop

Status: done
Blocked by: 30, 26
Spec: [F131](../F131-engine-programme.md), sub-feature F136
Who: Planner (Fable, max)

## Goal

Write `docs/plans/F136-edges.md`: the one change to how a mask becomes an alpha at full size that
gains the most on ticket 30's table, for the least time.

Today (`edit/mask.py`): the mask is made on the 1,536-pixel analysis picture, upsampled, and
feathered by a guided filter that reads the photo at 1,600 pixels at most (`_GUIDE_CAP`); the
feather width is a fixed share of the long edge per concept (`feather_px` in `concepts.toml`).

## Candidates to prototype, each measured with `engine_report.py stress`

1. The guided filter at the photo's own size, in a band along the outline only, so the time stays
   bounded.
2. A feather whose width follows the picture: narrow where the outline lies on an edge of the
   photo, wide where the photo has no edge there. This is the case loop iter-07 named: "a SAM
   mask often ends where the picture has no edge".
3. The outline moved to the nearest strong edge within a few analysis pixels.
4. `snap_edges` (F39) as it is, if ticket 30's second arm shows a gain.

Prototypes live in a copy of the tree under `out-engine/edges/proto/`, never in the checkout.
For each: the stress table against `base.json`, the seconds per photo of a full-size render, and
ten crops looked at.

## What the sub-spec must hold

- The candidate chosen, and the numbers of the ones dropped.
- The keys under `[masks]` in `rules.toml` and their first values; one run setting, off by
  default, and its name.
- The files ticket 32 may touch, the tests it must add.
- The acceptance numbers for ticket 33, confirming or correcting the programme's first values:
  the median largest clean step rises by half a stop or more, no region's falls, the like-ended
  pairs at one stop fall, the render takes at most 10 % longer.
- Invariant 4 as it stands: masks from the analysis picture, upsampled and feathered at apply;
  no pixel edited from more than one region.

## Done when

- One candidate meets the acceptance numbers in prototype, or none does: then F136 closes with
  the table, tickets 32 and 33 are set to `wontfix`, and the spec's Result says the cap on
  regional edits stays as the answer.
- `python3 scripts/check_public_repo.py` passes. No git writes.

## Comments

- 2026-12-14: F136 sub-spec written (Sonnet agent, prototypes out-engine/edges/proto/, against out-engine/edges/base.json). Chosen: candidate 2, a feather that follows the picture (today's alpha on a photo edge, a wide Gaussian of 0.03 of the long edge where the photo has none). All 60 photos, 160 regions: sky median of the smaller clean step 0.50 -> 1.50, land stays 1.50 (ceiling), sky regions with one full stop 47 % -> 72 %, 0 regions fall / 33 rise, broken like-ended pairs at one stop 152,150 -> 47,315 (-69 %); build_alpha +0.26 s CPU at 22 MP (about 2-3 % of apply). Dropped (30 photos): candidate 1 (guided filter at full size in a band) 18 regions fall, pairs -2 %, +0.74 s; candidate 3 (outline to nearest edge) 11 fall, sky pairs -46 %, +0.59 s; both leave sky at 0.50. Candidate 4 (snap_edges) measured later (queue 1). Acceptance: land bar corrected to 'does not fall'. Run setting adaptive_feather, off; five [masks] keys.
