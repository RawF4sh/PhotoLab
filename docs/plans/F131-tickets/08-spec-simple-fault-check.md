# 08. Sub-spec: Simple's fault check

Status: done
Blocked by: 07
Spec: [F131](../F131-engine-programme.md), sub-feature F132
Who: Planner (Fable, max)

## Goal

Write `docs/plans/F132-simple-fault-check.md`, the design ticket 09 builds from. `pipeline.py` is
a protected area: nothing is built before this file exists.

Today `autoedit run` and the app export Simple's edit without the pixel check; only the tone
gate's render pulls a failing photo back (`quality_runner.render_safe`). Auto has the model for
doing it inside the pipeline: `_retry_auto_faults` and the block around `quality.assess_pixels`
in `process_one`.

## What the sub-spec must settle, each with a measurement on the baseline's run folders

1. **Which picture is judged, against what.** Three candidates: the edit applied to the analysis
   picture (what Auto's check judges, and already computed), the full-size render before encoding,
   and the encoded export reopened (what `tone_report.py --out` judges). For the photos that fail
   in ticket 03 and ticket 04: per check, on how many do the three agree. The reference is the
   decoded source, as in `render_safe`.
2. **The remedy.** Blend toward the source by `remediation_factors` (what `render_safe` does), or
   render again at a lower strength (what Auto's loop does). For the failing photos: the strength
   each ends at, the seconds each costs, and a look at ten of them side by side.
3. **Where it lives.** The stage order does not change. Say whether one wrapper serves Simple and
   Auto or Simple gets its own, and what is stored: `audit` (failures, the strength kept, the
   attempts), one line in `notes`, and when `needs_review` is set (as for Auto: only when a fault
   remains).
4. **Auto with the setting on.** Auto counts only the faults it adds to Simple's render. Say
   which Simple that is. With the setting off Auto's pins must hold.
5. **Edits by hand.** When a photo carries the user's own work (`autoedit adjust`, the Photo
   editor's adjustments, `control_locks`, `mask_layers`, a typed `--edit`), the check reports and
   never pulls back.
6. **Faults the source already has.** They are reported as the original's and not counted; a
   photo is never pulled to nothing for them.
7. **The other deciders.** The AI refine and the learned decider run through the same check.
8. **The limits.** `configs/quality.toml` as it is. No threshold is added, moved or loosened.
9. **The cost.** Only failing photos pay. The seconds per photo of the remedy chosen become the
   bar of ticket 11.
10. **The gate.** With the setting on, `tone_report.py --render` and `--out` should tell one
    story. Say what is left between them (checks only the encoded file fails) and count it. How
    the definition of done reads its gate stays the owner's (O4).

## Files

`docs/plans/F132-simple-fault-check.md` (new). Prototypes run in a copy of the tree under
`out-engine/faultcheck/proto/`, never in the checkout. Tickets 09 and 11 get their numbers filled
in here: the count of failing exports that must reach 0, and the seconds.

## Proving command

For each prototype: `AUTOEDIT_PROFILE= .venv/bin/python <copy>/scripts/tone_report.py out-engine/sets/dolomites-raw --out <its run folder> --json <file>`,
beside the baseline's `dolomites-raw.ships.json`.

## Done when

- The sub-spec answers the ten points, each with its number and the file it came from.
- It names the files ticket 09 may touch, the tests it must add, and the acceptance numbers.
- It lists what stays the owner's: the default (O1) and the gate's reading (O4).
- If ticket 03 found no failing export, the sub-spec is one page that says so, and tickets 09 to
  11 are set to `wontfix`.
- `python3 scripts/check_public_repo.py` passes. No git writes.

## Comments

2026-12-14, Planner: sub-spec written, [F132-simple-fault-check.md](../F132-simple-fault-check.md). The full-size render is judged before encoding and a failing one blended toward the source as `render_safe` does; numbers from the baseline run folders and a two-photo stub trial (no prototype replay: ticket 10's replay is the first). Owner decisions D1 to D5 added beside O1 and O4.
