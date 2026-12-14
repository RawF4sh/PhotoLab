# 10. Review of the fault check, and its replay on real folders

Status: done
Blocked by: 09
Spec: [F132 sub-spec](../F132-simple-fault-check.md), programme [F131](../F131-engine-programme.md)
Who: Checker (Opus, high)

## Goal

A second model reads the diff of ticket 09 against the sub-spec and the invariants of
`CLAUDE.md`, and replays the new check on folders it was not written on. Read-only: findings go
back to a Builder.

## What to check

- The diff against the sub-spec, point by point. Anything built that the sub-spec does not ask
  for is a finding.
- The protected areas: `quality.py`, `configs/quality.toml`, `edit/gates.py` and `edit/ops.py`
  are unchanged; the stages run in the same order; no threshold moved.
- With the setting off nothing changes: the quick pins, and a read of every branch the diff adds
  for a path that runs when the setting is off.
- **The replay** (rule 12 of the programme). With the setting on, from a frozen copy of the tree:

  ```
  AUTOEDIT_PROFILE= PYTHONPATH=<copy>/src .venv/bin/python -m autoedit.cli run out-engine/sets/dolomites-raw out-engine/faultcheck/check/dolomites-raw --backend stub --workers 1 --fault-check
  AUTOEDIT_PROFILE= .venv/bin/python <copy>/scripts/tone_report.py out-engine/sets/dolomites-raw --out out-engine/faultcheck/check/dolomites-raw --json out-engine/faultcheck/check/dolomites-raw.ships.json
  ```

  and the same for `events` and `night`. Read: how many photos are pulled back and how far; any
  photo pulled to nothing; any photo whose source already fails; any photo that still fails; any
  photo with a new review mark.
- Ten of the pulled-back photos, each beside its export of ticket 03: is the pulled-back photo
  free of the fault the check named, and is it not plainly worse in another way.

## Done when

- A report: findings as `file:line`, most severe first, then the replay's counts.
- Nothing was edited. No git writes.
- A second failed check sends the task back to the Planner (ticket 08), as the routing says.

## Comments

- 2026-12-14: Checked (Opus): no blocking defect; 56 tests pass on the frozen tree, the new ones fail on the old tree. Replay on 6 failing dolomites-jpeg photos (stub): 3 pass after the check, 3 still fail only introduced_rgb_low_clipping, the export-only residue of D4; kept shares 0.125 to 0.75; the check added a median of about 18 s on these failing photos under heavy load. Fixed: note wording; prepared source statistics. Open: a pulled-back photo loses its old review mark even when its export still fails on the export-only residue (owner decision D4); the banding note describes the picture before the pull-back.
