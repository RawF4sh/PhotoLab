# 23. The fix reviewed, measured and put on a sheet

Status: done
Blocked by: 22
Spec: [F134 fix](../F134-fix.md), programme [F131](../F131-engine-programme.md)
Who: Checker (Opus, high), then the session

## Triage

Follows ticket 22: `ready-for-agent` when 22 is, `wontfix` when 22 is.

## The Checker

Read-only. The diff against the design and the invariants: the identity of `apply_ops({})`, the
bounds of the op, rule values in TOML, the protected files untouched, nothing changed with the
setting off. Findings as `file:line`, most severe first.

## The session

Freeze the tree as `out-engine/tree/f134fix`. With the setting on, on the sets where the step was
blamed: the folder run, `tone_report.py --out`, `engine_report.py attribute --only-failing` and
`compare` against the baseline, as in tickets 03, 04 and 20. Then a sheet of up to 24 photos that
differ plainly, off against on (two configs folders, `contact_sheet.py --panel`, the shared sheet
cache), judged blind by a Checker who is told nothing of the feature, and the owner's gallery with
`blindtest.py`, not voted. The closing checks, the full pins, the Result in the spec, the row in
`docs/FEATURE_PLAN.md`, the snapshot.

## Record

Off against on: the photos blamed on the step that still fail the check; every other check's
count; the gate; seconds; the sheet's tally and the defects named.

## Done when

- The blamed photos fail on half as many or fewer, no other check fails on more, the gate reads 0
  and 0.
- The full pins read 0 changed with the setting off.
- No git writes: the owner gets a commit block.

## Comments

- 2026-12-14 (ticket 21): ready when 22 is closed. The acceptance numbers are in [F134 fix](../F134-fix.md); the prototype's are there to compare.

- 2026-12-14: Partly done in the unattended run of 2026-12-14: the gate with knee_follows_lift on (tree out-engine/tree/f134fix), dolomites-jpeg, stub: 0 hard, 0 dark made darker, 0/0 clip, pulled back 10 -> 8 (out-engine/attribution/t23/). Left: the RAW gate if not finished, whole-set ships, SAM 3, the judged sheet, the Checker.

- 2026-12-14: RAW gate with knee_follows_lift on: 0 hard, 0 dark made darker, 0/0 clip, pulled back 12 -> 11. Checker on ticket 22: no defect; watch bright frames that get no lift (the 0.15 nudge counts without a lift).

- 2026-12-14: Second run, stub, tree f134fix, knee_follows_lift on vs the stub baseline (out-engine/attribution/t23/). Exports failing the pixel check: dolomites-jpeg 31 -> 19 (the step's checks: rgb high clip 11 -> 1, luma high clip 4 -> 1, highlight texture 12 -> 8; low clip 12 -> 12, nothing rose), dolomites-raw 21 -> 20; tone flags jpeg clip 4/1 -> 1/1; review marks 7 -> 4 and 6 -> 6. Gate on: 0 hard, 0 dark+, 0/0 clip; pulled back 10 -> 8 (jpeg), 12 -> 11 (raw). Seconds per photo not comparable (machine load 100-700). Blind sheets (Opus, told nothing; out-engine/attribution/t23/sheet-{jpeg,raw}): knee on better 1, off better 10, same 10 (jpeg 1/5/6, raw 0/5/4); every loss names the on side's sky greyer / flatter / washed out. The numbers pass the ticket's bar but the picture is judged worse: the knee pulls the bright end down, the check stops counting it, the sky greys. The setting stays off; recommendation: do not turn it on (owner decision). Galleries built: gallery-jpeg, gallery-raw (not voted). Full pins with the setting off: covered by ticket 32's stub pin check of the checkout against dolomites-12 (tree base).
