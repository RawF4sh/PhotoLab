# 37. Sub-spec: a fit that trades

Status: done
Blocked by: 05, 36
Spec: [F131](../F131-engine-programme.md), sub-feature F138
Who: Planner (Fable, max)

## Goal

Write `docs/plans/F138-fit.md`, the design tickets 38 and 39 build from.

## The fit today (`edit/style_target.py::fit`)

- One pass over the goal's measures in the table's order; one control per measure (`CONTROLS`);
  eight bisection steps on a small copy of the picture.
- The loss is the plain sum of the distances of every measure from its goal, in units that differ
  (a median, a spread, a chroma, a warmth).
- A measure that starts inside its range gets its start value as its goal ("it stays"). Its
  control is then spent putting it back when an earlier control moved it.
- A step is refused when it crosses the goal, clips, or takes a white under the white hold.
- Then the whole plan is scaled back by 1, 0.5, 0.25, 0.125 until the checks pass, and
  `bound_fit` clips each control, with one budget shared by the frame and its regions.

What the records say this costs: contrast ends 26 % of the way and chroma 3 %; the highlight
grade moves by +53 to +162 on 4 of 13 photos whose goal asked nothing of it; a panel names a cast
on 16 of 31; on 5 of 7 photos with a fault, regions that touch were moved 0.7 to 3.7 EV apart.

## Four changes, each behind a key whose neutral value is today's fit

1. `[fit] hold = "start"` or `"range"`: with `"range"` a measure inside its range costs nothing
   while it stays inside, and its control is not spent.
2. `[fit] loss = "plain"` or `"width"`: with `"width"` each distance is counted in widths of its
   own range.
3. `[fit] sweeps = 1` or `2`: the controls are gone through a second time, so a later control
   can make room for an earlier one.
4. `[limits.landscape] neighbour_ev`: regions that touch are not moved further apart in exposure
   than this; absent means no limit.

## What to measure, in a copy of the tree under `out-engine/fit/proto/`

The copy is taken after F137 closed, so the fit is measured on the regions Auto then has; the
arms are compared with ticket 36's Auto run (ticket 05's, if F137 was not kept).

One change at a time, in that order, then together. For each arm: the replay of the 97 and the
full-size run of the 31 with `auto_release.py why`, against ticket 05's table: the share of the
way per measure; controls moved for measures the goal asked nothing of; photos pulled back; first
renders failing by check; the distance from Simple; how far regions that touch end apart;
seconds. A change that moves the fit further and raises the failures is not taken.

## What the sub-spec must hold

- The exact meaning of each key, with the lines of `fit` it changes, and the loader's checks in
  `styles.py`. An `auto.toml` without the `[fit]` table or without `neighbour_ev` must still load
  and mean today's fit.
- The first values for the packaged `auto.toml`, from the arms.
- Where the keys are handed to the fit, so that they reach Auto's own goals and not a saved
  Style's (O13).
- The files and tests for tickets 38 and 39.
- The acceptance numbers for ticket 40, confirming or correcting the programme's: contrast at
  50 % of the way or more on the 31; no control moved by more than 50 for a measure the goal
  asked nothing of; brightness still at 90 % or more; pulled back, failures and seconds not
  higher.

## Done when

- The arms' table is in the sub-spec, with the file each number came from.
- A change that does not earn its key is dropped and named.
- `python3 scripts/check_public_repo.py` passes. No git writes.

## Comments

- 2026-12-14: F138 sub-spec written (Sonnet agent, out-engine/fit/proto/; reference ticket 05's replay; neutral arm byte-identical on 12 photos). 12 photos at analysis size: contrast share of the way today 14 %, hold=range 71 % (controls moved for unasked measures 13 -> 0, pulled back 10 -> 8), loss=width 14 % (whites only), sweeps=2 17 % (dropped: adds motion, a dulled white and a halo), neighbour_ev 0.5 halves pull-backs (10 -> 5); hold+width+0.5: 68 %, pulled back 6, distance 3.50. Full size, 6 daylight photos: best arm 21 %. Kept: [fit] hold=range, [fit] loss=width, [limits.landscape] neighbour_ev=0.5; sweeps not built. Corrections: contrast today 1 % on the 97 (not 26 %); touching-region gaps at most 0.86 EV (F62's 0.7-3.7 not reproduced). Ticket 40 bar: 25 % on the 31, 50 % on the 97; a miss goes to the owner. F137 closed unbuilt, so no deviation.
