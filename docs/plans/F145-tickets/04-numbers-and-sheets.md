# 04. The repair on every set, and its sheets

Status: wontfix
Closed 2026-12-16 by ticket 01's no-go.
Blocked by: 03
Spec: [F145](../F145-repair-where-it-fails.md)
Who: the session, then Checkers (Opus, high)

## Triage

Follows ticket 03: `ready-for-agent` when 03 is closed, `wontfix` when 03 is.

## Steps

1. Folder runs with `--fault-repair` from a frozen tree, for every set F134 attributed: with the stub dolomites-jpeg,
   dolomites-raw, events, swiss, night and fivek, and the same six with SAM 3 (cached masks, one job at a time). Then
   `tone_report.py --out`, `engine_report.py collect` and `compare`, as in
   [F131 ticket 11](../F131-tickets/11-fault-check-numbers-and-sheet.md).
2. The attribution again, on what still fails:
   `engine_report.py attribute <run folder> <out> --only-failing --set fault_repair=true`.
   Photos per blamed step, before and after. Before: `op:exposure` 175, `op:blacks` 76.
3. The gate, with the defaults and with `--set fault_repair=true`, and both once more with
   `--set raw_mode=preview_ev_headroom`.
4. Seconds from `stage_timings_ms`, one worker.
5. The two sheets of the spec on photos ticket 01 did not show, each as drawn and swapped, read by side. Then the
   owner's gallery with `blindtest.py`, not voted.
6. The full pins with the setting off, the Result in the spec, the row in `docs/FEATURE_PLAN.md`.

## Done when

- Every row of the spec's Acceptance has its number, met or named as missed.
- The gallery exists and ticket 05 points at it.
- No git writes: the owner gets a commit block.

## Comments
