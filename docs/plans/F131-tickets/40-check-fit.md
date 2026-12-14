# 40. The fit reviewed, measured and judged by a fresh panel

Status: ready-for-agent
Blocked by: 38, 39
Spec: [F138 sub-spec](../F138-fit.md), programme [F131](../F131-engine-programme.md)
Who: Checker (Opus, high), then the session

## The Checker

Read-only. The diffs of tickets 38 and 39 against the sub-spec: every key's neutral value is
today's fit; the keys reach Auto's own goals only; nothing under Simple changes. Findings as
`file:line`, most severe first.

## The session

Freeze the tree as `out-engine/tree/f138`. With `T=out-engine/tree/f138` and `F=out-engine/fit`:

1. The replay of the 97 from the frozen tree.
2. At full size on the 31 daylight photos:
   `AUTOEDIT_PROFILE= PYTHONPATH=$T/src .venv/bin/python -m autoedit.cli run out-engine/sets/auto-dev-daylight $F/auto-31 --backend sam3 --workers 1 --style auto --auto-unreleased`,
   then `auto_release.py why`, `collect`, and `compare` against the Auto run before this
   sub-feature (ticket 36's, or ticket 05's if F137 was not kept).
3. The Play Raw pairs under the new Auto and `engine_report.py expert`, against ticket 05's share
   of the way.
4. The panel, as in ticket 05 step 3: Simple against the new Auto, two sheets, two Checkers who
   are told nothing of the feature and name faults by kind.
5. The closing checks, the full pins (Auto's are expected to change: pin the new renders), the
   Result of F138 in the spec, the row in `docs/FEATURE_PLAN.md`, the snapshot.

## Record

Against ticket 05 (and ticket 36): the share of the way per measure; controls moved by more than
50 for a measure the goal asked nothing of; regions that touch and how far apart they end; photos
pulled back; first renders failing by check; the median distance and photos at 3 or more; the
share of the way to the expert's edit; seconds; the panel's counts by kind on each sheet.

## Done when

- Contrast is at 50 % of the way or more; no control moved by more than 50 for a measure the goal
  asked nothing of; brightness is at 90 % or more; pulled back, failures and seconds are not
  higher.
- The panel names a cast on fewer photos than ticket 05's panel, by more than two sheets differ,
  and a fault of any kind on no more photos than the panel before this sub-feature (ticket 36's,
  or ticket 05's).
- A key whose change the panel does not bear out goes back to its neutral value in the packaged
  `auto.toml`; the code stays, and the Result says which and why.
- Simple's full pins read 0 changed.
- No git writes: the owner gets a commit block.

## Comments

None yet.
