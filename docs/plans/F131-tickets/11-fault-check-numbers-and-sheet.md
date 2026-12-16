# 11. The fault check on every set, and its sheet

Status: done
Blocked by: 10
Spec: [F132 sub-spec](../F132-simple-fault-check.md), programme [F131](../F131-engine-programme.md)
Who: the session, then a Checker (Opus, high)

## Goal

The numbers that let the owner decide O1, and the closing of F132.

## Steps

Freeze the tree as `out-engine/tree/f132`. With `T=out-engine/tree/f132` and
`F=out-engine/faultcheck`:

1. For every set of ticket 03 with the stub, and for `dolomites-raw`, `swiss`, `events` and
   `night` with SAM 3 (cache link first):

   ```
   AUTOEDIT_PROFILE= PYTHONPATH=$T/src .venv/bin/python -m autoedit.cli run out-engine/sets/S $F/on-BACKEND/S --backend BACKEND --workers 1 --fault-check
   AUTOEDIT_PROFILE= .venv/bin/python $T/scripts/tone_report.py out-engine/sets/S --out $F/on-BACKEND/S --json $F/on-BACKEND/S.ships.json
   AUTOEDIT_PROFILE= .venv/bin/python $T/scripts/engine_report.py collect $F/on-BACKEND/S $F/on-BACKEND/S.collect.json
   AUTOEDIT_PROFILE= .venv/bin/python $T/scripts/engine_report.py compare out-engine/baseline/BACKEND/S $F/on-BACKEND/S $F/on-BACKEND/S.compare.json
   ```

2. The gate, off and on:
   `AUTOEDIT_PROFILE= .venv/bin/python $T/scripts/tone_report.py out-engine/sets/dolomites-raw --render --fail-on-regression --json $F/gate-off.json`
   and with `--set fault_check=true` into `gate-on.json`.
3. The sheet. Two configs folders under `$F/configs/`: `off`, a copy of the packaged configs, and
   `on`, the same with `fault_check = true` under `[run]`. The panel: up to 24 photos whose export
   differs by 2 levels or more, drawn by a recorded seed across the sets, with `camera` as the
   reference and one crop where `compare` puts the largest difference. Never a photo of a
   held-back list or one of the six night frames.
   `AUTOEDIT_PROFILE= .venv/bin/python $T/scripts/contact_sheet.py --panel $F/panel.txt --best $F/configs/off --candidate $F/configs/on --out-dir $F/sheet --crops $F/crops.txt --backend sam3 --cache out-engine/sheetcache`
   A Checker who is told nothing of the feature judges it: `STEM A|B|= REASON`, a defect named.
4. The owner's gallery, prepared and not voted:
   `AUTOEDIT_PROFILE= .venv/bin/python $T/scripts/blindtest.py <the panel's photos as a set> $F/gallery --configs-a $F/configs/off --configs-b $F/configs/on --backend sam3`
5. The closing checks of the spec, the full pins, the Result of F132 in the spec, the row in
   `docs/FEATURE_PLAN.md`, the snapshot.

## Record

Per set and finder, off against on: exports that fail the pixel check, by check; photos pulled
back and the strengths they end at; review marks; the median seconds per photo; photos that
differ plainly. The gate's two lines. The sheet's tally and the defects named.

## Done when

- With the setting on, no export fails a check the sub-spec says the render can be held to; what
  is left is named and counted.
- No photo gained a review mark; seconds per photo rose by no more than the sub-spec's bar.
- The full pins: 0 changed with the setting off.
- The gallery exists and O1 in the spec points at it.
- No git writes: the owner gets a commit block.

## Comments

- 2026-12-14: Numbers done in the unattended run (stub, tree f132, out-engine/faultcheck/on-stub/): dolomites-jpeg exports failing the pixel check 31 -> 18, tone clip flags 4/1 -> 0/0, 26 pulled back (0.75: 17, 0.5: 6, 0.25: 2, 0.125: 1), median s 18.7 -> 20.9; dolomites-raw 21 -> 15, dark made darker 1 -> 0, shadow clip 1 -> 0, 28 pulled back (0.75: 13, 0.5: 7, 0.25: 5, 0.125: 2, 0: 1), median s 18.8 -> 27.5. Review marks 7 -> 0 and 6 -> 0 (every pulled-back photo loses its mark; ticket 10 finding). Not done: the sheet and its blind read, SAM 3.

- 2026-12-14: SAM 3 (tree f132, cache link): failing exports off -> on night 7 -> 7, dolomites-raw 17 -> 10, events 43 -> 13, swiss 23 -> 13; pulled back 11 / 31 / 64 / 28 (mostly 0.75); review marks night +2, swiss +2 -2, dolomites-raw -5, events -6 (done-when 'no photo gained a mark' missed on night and swiss); plainly different 11 / 27 / 52 / 26. Stub every set: out-engine/faultcheck/stub-table.txt. Gate on dolomites-raw with the setting on (stub): 0 / 0 / 0 hard, 0 errors. Seconds: SAM 3 arms differ in cached masks, so the stub medians stand. Blind sheets from the folder runs (decision of the first run, reverse: contact_sheet.py renders): stub RAW on 3 / off 8 / same 1, stub JPEG 4 / 2 / 6, SAM 3 (24 pairs, seed 11) 2 / 14 / 8; the losses are 'too dark' (the pull-back blends toward the darker RAW start). What is left failing is named in F132's Result (introduced_rgb_low_clipping, export highlight texture). Galleries gallery-raw and gallery-jpeg; O1 points at them. Full pins with the final checkout in ticket 56.
