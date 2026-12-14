# 41. What holds colour back: build, or close

Status: ready-for-agent
Blocked by: 40
Spec: [F131](../F131-engine-programme.md), sub-feature F139
Who: Planner (Fable, max)

## Goal

Auto's fit ends 3 % of the way for chroma (F63). Find out which of four things holds it, on the
fit as ticket 40 left it, and either design the cheapest remedy or close with the numbers.

What the records say: the search stops at vibrance's limit on 11 of 22 frames, 19 of 26 skies and
41 of 54 land regions; vibrance multiplies colour by at most 1.45, and the frame and its regions
share a budget of 45; with twice the limit and a colour gate of +90 %, 3 of 20 frames end inside
the range where 2 of 19 did (F62 ticket 30).

## The four, each measured on the 31 daylight photos in a copy of the tree under `out-engine/colour/proto/`

1. **The control.** Vibrance cannot deliver what chroma asks. Try saturation as a second control
   for the same measure.
2. **The budget.** The frame and its regions share one. Try a budget of its own per region.
3. **The op.** A control that scales chroma in OKLab, which is what the measure reads. This is a
   new op in `edit/ops.py`, a protected area: its math, its bounds and its identity at 0 are
   written here before anything is built.
4. **The goal.** It asks for more colour than the colour check allows on these photos. Then
   nothing is built.

For each arm: the share of the way for chroma (frame, sky, land), photos failing
`excessive_color_increase`, photos pulled back, and ten photos looked at for casts.

## The decision

- An arm reaches 30 % of the way in the median with no photo failing the colour check and none
  more pulled back: write `docs/plans/F139-colour.md` (the change, its keys in `auto.toml` with a
  neutral value that is today's fit, the files, the tests, the acceptance numbers), and set
  tickets 42 and 43 to `ready-for-agent`.
- No arm does: set tickets 42 and 43 to `wontfix`, and write the four numbers into the spec's
  Result for F139.

Either way the Result says: more colour is not known to be better. The provisional goal's chroma
comes from three example edits, and a goal for daylight is the owner's (O12).

## Done when

- The four arms have their numbers, with the file each came from.
- The decision is written and the two tickets carry its label.
- `python3 scripts/check_public_repo.py` passes. No git writes.

## Comments

None yet.
