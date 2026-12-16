# 20. The table of check against step

Status: done
Blocked by: 19, 05
Spec: [F134 sub-spec](../F134-which-step-did-it.md), programme [F131](../F131-engine-programme.md)
Who: the session, then a Checker (Opus, high)

## Goal

For every photo the baseline found failing: the step to blame. One table per set, and a second
model's look at whether the blame is where the fault shows.

## Steps

Freeze the tree as `out-engine/tree/f134`. With `E=out-engine/tree/f134/scripts/engine_report.py`
and `O=out-engine/attribution`:

```
AUTOEDIT_PROFILE= .venv/bin/python $E attribute out-engine/baseline/stub/S $O/stub-S.json --only-failing
AUTOEDIT_PROFILE= .venv/bin/python $E attribute out-engine/baseline/sam3/S $O/sam3-S.json --only-failing --backend sam3
AUTOEDIT_PROFILE= .venv/bin/python $E attribute out-engine/baseline/auto/auto-31 $O/auto-31.json --backend sam3 --set style=auto --set auto_unreleased=true
```

for S in `dolomites-raw`, `dolomites-jpeg`, `swiss`, `events`, `fivek`, `night`. One SAM 3 job at
a time, with the cache link.

Then the Checker: ten photos drawn across the checks, each as three crops at 100 % of the place
the check names: the original, the export, and the export with the blamed step taken out. It is
asked, without being told which is which beyond "original": is the fault in the second picture,
and is it gone in the third.

## Record

In the sub-spec's Result and under Comments here: the table of check against step per set, as
counts of photos; the count of "none alone"; the Checker's ten answers. The step blamed most, and
on how many photos of which set.

## Done when

- Every failing photo of the baseline is in a table, or the ticket says how many were left out
  and why.
- The Checker agrees with the blame on eight of ten, or the method goes back to ticket 18.
- No file of the repository changed but the sub-spec's Result. No git writes.

## Comments

- 2026-12-14: Partly done in the unattended run (stub; first 12 failing rows each of dolomites-raw and dolomites-jpeg; out-engine/attribute/; every row reproduced). Low clipping: op:blacks 6 of 9 (RAW), 2 of 5 (JPEG); high clipping and highlight texture loss: op:exposure on every such row (RAW 4, JPEG 12); dark made darker: op:contrast 1. Not done: all failing exports, SAM 3, Auto rows, the Checker.

- 2026-12-15: Whole table done (tree f134). Stub and SAM 3, all six sets: every failing photo of the baseline blamed (stub 157, SAM 3 136), every export reproduced, 0 errors. Auto's 31 (SAM 3): 14 rows; 3 checks of the first attempt (flat area, sky edge halo, dulled white; 3 photos) not raised again by the re-render and left out: the sidecar keeps only check names, so the cause is not established; 12 of Auto's 14 failing photos blamed. Step blamed most: op:exposure, 175 photos (SAM 3 events 36, stub events 31, stub dolomites-jpeg 23, SAM 3 dolomites-jpeg 22); op:blacks 76 (stub fivek 29). None alone: stub 9, SAM 3 10, Auto 1 (check, photo) pairs; not the edit: stub 2, SAM 3 3. Checker (Opus, blind, 10 photos across checks and sets): fault in the export and not in the step-out picture on 10 of 10 (bar 8); the method stays. Tables in the sub-spec's Result; full ones private (out-engine/attribution/TABLES.md).
