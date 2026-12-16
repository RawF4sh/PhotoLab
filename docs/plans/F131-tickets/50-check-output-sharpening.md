# 50. Output sharpening: numbers and crops

Status: wontfix
Blocked by: 49
Spec: [F142 sub-spec](../F142-output-sharpening.md), programme [F131](../F131-engine-programme.md)
Who: the session, then a Checker (Opus, high)

## Triage

Follows ticket 49.

## Steps

Freeze the tree as `out-engine/tree/f142`. The measurement of ticket 48 again on the 24 photos,
with a third arm: `--long-edge 2048` and the setting on (a configs folder with `sharpen_resized`
under `[output]`). Then crops at 100 % of the 2,048-pixel exports, off against on, two per photo
at strong edges and one in a flat area. The new step sits in `emit.py`, and the sheet tool renders
its own pictures: check first whether `contact_sheet.py --render-max-px 2048` passes through it.
If it does not, cut the crops from the exported files of the two folder runs and lay them side by
side, sides drawn by a recorded seed, as a private montage under `out-engine/sharpen/`.
A Checker who is told nothing of the feature says per photo which side is crisper
without a rim or grain in the flat area, or that they are the same. A first Checker reviews the
diff of ticket 49, read-only.

The closing checks, the full pins, the Result of F142, the row in `docs/FEATURE_PLAN.md`, the
snapshot.

## Done when

- With the setting on, the resized export gains at its edges what the full-size export gains from
  today's sharpening, within a quarter; the overshoot stays under the rim check's limit.
- The Checker names a rim or added grain on no more photos than on the other side.
- The full pins read 0 changed with the setting off.
- O16 in the spec points at the evidence.
- No git writes: the owner gets a commit block.

## Comments

- 2026-12-14: Not needed: ticket 49 is wontfix (see ticket 48).
