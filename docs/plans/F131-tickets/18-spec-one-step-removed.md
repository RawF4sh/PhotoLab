# 18. Sub-spec: which step did it

Status: done
Blocked by: 07
Spec: [F131](../F131-engine-programme.md), sub-feature F134
Who: Planner (Fable, max)

## Goal

Write `docs/plans/F134-which-step-did-it.md`: how a tool finds, for a photo that fails a check,
the step of the edit that caused it. F50 did this by hand for two photos and found the highlight
knee. Every later op or rule change of this programme is aimed by this table.

## What the sub-spec must settle

1. **What a step is.** Each global setting with an amount (`global_settings`), each region's
   settings (`masks`), each composition move, the look's own share, sharpening, the bias a folder
   run adds for consistency, and the encoding of the export (for a check only the encoded file
   fails).
2. **The method,** chosen by trying both on twenty failing photos of the baseline:
   - one step taken out at a time. `process_one` takes `adjustments`, each a delta on a target on
     top of the rules' edit, so a delta that cancels a setting takes it out, unless a clamp or a
     block stands in the way (the adjustment's `status` says). The other way in: `on_plan` hands
     out the settings as decided, and the tool renders them again itself, less one, with
     `edit.apply.apply_image`;
   - the first step after which the check fails: `on_step` hands out the picture after each step
     of the global pass (`edit/apply.py`), so one render gives that chain. It does not cover the
     regions: say what does.
   Say which is right more often against a look at the photo, what each costs in seconds, and
   what the tool reports when no single step clears the check (then it tries the groups: all
   regional edits, all global tone, all colour).
3. **At which size.** The analysis picture, as `replay` does, or the full-size render. A check
   that only fails at full size is counted and named.
4. **Equal to the pipeline.** With nothing taken out, the tool's render equals the pipeline's own
   (maximum difference 0). If that needs a hook in `src/`, say the smallest one; it then waits
   for a Checker's yes before ticket 19 starts.
5. **The made-up frame** for the test: one fault with one known cause.
6. **The table's shape:** check against step, per set, as counts of photos, with the photos
   where no single step is to blame as their own column.

## Files

`docs/plans/F134-which-step-did-it.md` (new). Prototypes under `out-engine/attribution/proto/`.

## Proving command

The prototype on twenty failing photos of `out-engine/baseline/stub/dolomites-raw` and
`out-engine/baseline/sam3/swiss`, its output beside a look at each photo.

## Done when

- The six points are settled, each with its number.
- Ticket 19 can be built from the sub-spec without a decision left open.
- `python3 scripts/check_public_repo.py` passes. No git writes.

## Comments

2026-12-14: sub-spec written, [F134-which-step-did-it.md](../F134-which-step-did-it.md). One step out
at a time through `process_one` (no hook in `src/`), verdicts at full size with the analysis picture
as a scout; no owner decision. Trial on two stub photos only (the brief's limit): both base renders
equal their exports (maximum difference 0); one blame `op:exposure`, one "none alone" (nearest the
palette). The twenty-photo look moves to ticket 20's Checker.
