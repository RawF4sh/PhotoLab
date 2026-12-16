# 36. The sky between branches: numbers and a fresh panel

Status: wontfix
Blocked by: 35
Spec: [F137 sub-spec](../F137-sky-between-branches.md), programme [F131](../F131-engine-programme.md)
Who: the session, then a Checker (Opus, high)

## Steps

Freeze the tree as `out-engine/tree/f137`. With `T=out-engine/tree/f137` and
`L=out-engine/lattice`:

1. The replay of the 97 from the frozen tree, and its summary against ticket 05's.
2. At full size on the 31 daylight photos, Auto with the new regions:
   `AUTOEDIT_PROFILE= PYTHONPATH=$T/src .venv/bin/python -m autoedit.cli run out-engine/sets/auto-dev-daylight $L/auto-31 --backend sam3 --workers 1 --style auto --auto-unreleased`,
   then `collect`, `auto_release.py why`, and `compare` against `out-engine/baseline/auto/auto-31`.
3. A first Checker reviews the diff of ticket 35 against the sub-spec and invariant 4, read-only.
4. The panel, as in ticket 05 step 3, from the frozen tree: Simple against the new Auto, two
   sheets with two seeds, two Checkers who are told nothing of the feature and name faults by
   kind.
5. The closing checks, the full pins (Auto's pins are expected to change: say so and pin the new
   renders as `auto-31-f137.json` and `auto-6` anew), the Result of F137 in the spec, the row in
   `docs/FEATURE_PLAN.md`, the snapshot.

## Record

Against ticket 05: photos over 0.3 and over 1.0 broken like-ended pairs and the sum; first
renders failing by check; photos pulled back; the median distance; review marks; seconds; the
panel's count of photos with a halo, rim, blotch or hard edge on each sheet, and the photos both
name.

## Done when

- Photos over 1.0 broken like-ended pairs fell by half; pulled back did not rise; the median
  distance did not fall; no photo gained a failure or a review mark.
- The panel names a halo, rim, blotch or hard edge on fewer photos than ticket 05's, by more than
  the two sheets of ticket 05 differed. If the panel does not, and the like-ended pairs fell, the
  key goes back to its neutral value in `auto.toml`, the code stays, and the Result says so.
- Simple's full pins read 0 changed.
- No git writes: the owner gets a commit block.

## Comments

- 2026-12-14: F137 closed in ticket 34; nothing built to check.
