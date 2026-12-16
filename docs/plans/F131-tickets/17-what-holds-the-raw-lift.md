# 17. What holds the lift of a RAW file

Status: done
Blocked by: 14
Spec: [F131](../F131-engine-programme.md), sub-feature F133
Who: Planner (Fable, max)

## Goal

A RAW file ends 1.33 EV under the camera's own picture in the median, and 39 of 110 foregrounds
stay dark (F8). The exposure rule has three terms and nobody has counted which one holds the lift:

`clamp(0.6 * 2.2 * log2(0.45 / max(fg_p50, 0.02)), -0.06, min(1.0, headroom term))`

that is: 60 % of the way to a foreground median of 0.45; at most 1.0 EV (0.8 for people); and
never past the highlight headroom. On top come the shadow lift, the run's intensity of 0.8, and,
in the gate only, the pull-back.

## What to do

From the sidecars of `out-engine/bundle/runs/base/dolomites-raw` and `…/rawlift/dolomites-raw`
and their gate files, for each of the 110:

1. the lift the rule asks for before any cap, the cap of 1.0, the headroom term, and which of the
   three is the smallest;
2. what the shadow lift adds, what the intensity takes, what the gate's pull-back takes;
3. where the export ends against the camera's picture.

Then one table: photos held by each term, and the median EV each term costs. And one decision,
written into the spec's Result for F133:

- the decode is the cause (the `rawlift` arm closes most of the gap and the rule's terms are
  rarely the smallest): the answer is O2's RAW lift, and no rule changes; or
- a term of the rule is the cause on a clear share of photos: one candidate, as a configs folder
  with a changed expression in `rules.toml` (no code), measured as one more arm with the commands
  of ticket 14, with a judged sheet if it differs plainly, and a row for the owner. The default
  rule does not change.

## Files

None in the repository but the spec's Result. The analysis is a private script under
`out-engine/bundle/`.

## Proving command

For a candidate:
`AUTOEDIT_CONFIGS_DIR=out-engine/bundle/configs/CANDIDATE AUTOEDIT_PROFILE= .venv/bin/python out-engine/tree/base/scripts/tone_report.py out-engine/sets/dolomites-raw --render --fail-on-regression --json out-engine/bundle/runs/CANDIDATE/gate.json`

## Done when

- The table and the decision are written, with the file each number came from.
- A candidate, if there is one, passes the gate with 0 and 0 and pulls back no more photos than
  `base`; otherwise it is dropped and the table says so.
- No default changed: `src/autoedit/configs/rules.toml` is untouched. No git writes.

## Comments

- 2026-12-14: Counted from the base sidecars and the base and `rawlift` gates (no folder runs existed): the headroom term holds 61 of 110 (69 after the decode). Candidate `shadowpass` (shadow lift takes all the denied lift) created, not run. Table and decision in F133's Result.
