# 43. Colour: review, numbers and a panel

Status: wontfix
Blocked by: 42
Spec: [F139 sub-spec](../F139-colour.md), programme [F131](../F131-engine-programme.md)
Who: the session, then a Checker (Opus, high)

## Triage

Follows ticket 42.

## The Checker

Read-only. The diff of ticket 42 against the sub-spec; for a new op, the invariants of
`edit/ops.py`: identity at nothing, bounds, a math test. Findings as `file:line`.

## The session

As ticket 40, from a tree frozen as `out-engine/tree/f139`: the replay of the 97, the 31 at full
size with `auto_release.py why`, `collect`, `compare` against ticket 40's Auto run, the Play Raw
pairs with `expert`, and the panel of two sheets with two Checkers who name faults by kind. Then
the closing checks, the full pins (Auto's renewed), the Result of F139, the row in
`docs/FEATURE_PLAN.md`, the snapshot.

## Done when

- Chroma is 30 % of the way or more in the median on the 31; no export fails
  `excessive_color_increase`; photos pulled back did not rise.
- The panel names a cast on no more photos than ticket 40's panel did.
- If the panel names more casts, the keys go back to their neutral values in the packaged
  `auto.toml` and the Result says so.
- Simple's full pins read 0 changed.
- No git writes: the owner gets a commit block.

## Comments

- 2026-12-14: Ticket 41 closed F139 without a build.
