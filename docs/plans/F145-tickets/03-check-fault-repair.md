# 03. Review the repair and replay it

Status: wontfix
Closed 2026-12-16 by ticket 01's no-go.
Blocked by: 02
Spec: [F145](../F145-repair-where-it-fails.md)
Who: Checker (Opus, high)

## Triage

Follows ticket 02: `ready-for-agent` when 02 is closed, `wontfix` when 02 is.

## What to check

Read-only. First the diff against the spec and the invariants, findings as `file:line`, most severe first:

- off means never called, and a photo with no failing check gets the same array back;
- no threshold of `quality.toml` moved, `assess_pixels` unchanged, `placed_faults` equal to it;
- values in TOML, none in Python but the defaults; no mask or label map read;
- own edits, Auto and an evened backdrop left alone.

Then a replay on real folders, from a frozen copy: `dolomites-raw`, `events` and `night` with the stub and
`--fault-repair`. Read for each photo: the failing checks before and after in `audit.fault_repair`, any fault the
baseline export did not have, any review mark gained, and pixels that changed on a photo with no failing check (must
be none). Last, a few photos with the look that crushes blacks most, off beside on.

## Proving command

`PYTHONPATH=out-engine/tree/<label>/src .venv/bin/python -m autoedit.cli run out-engine/sets/<set> <out> --backend stub --fault-repair`

## Done when

- Every finding is fixed, or named here with its reason.
- 0 new faults, 0 review marks gained, 0 photos changed without a failing check.
- No git writes.

## Comments
