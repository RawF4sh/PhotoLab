# 41. What holds colour back: build, or close

Status: done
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

- 2026-12-14: Measured on today's fit (Sonnet agent; F138 was prototyped in parallel; re-check if F138 is kept), replay at analysis size, cached SAM 3, out-engine/colour/ (RESULT.md, summary.txt). Median share of the way for chroma, frame / sky / land, on frames starting outside the range: control (31) -1 / 4 / 9 %; first 15: control 0 / 2 / 8, saturation as second control 0 / 2 / 27 (one more pulled back), own budget per region 0 / 2 / 15, OKLab chroma op (limit 60) 0 / 8 / 38; none fails excessive_color_increase (largest saturation delta 0.089 of 0.10). Goal: 23 frames start below the range; the full aim fails the colour check on 20; the check allows a median 38 % of the way. Frame chroma is held by the tone and region edits, not the colour controls, so no arm reaches 30 % on the frame: F139 closes without a spec, 42 and 43 wontfix. Owner note: on land the op arm reaches 38 % with no colour failure; if the bar is read for land, that arm passes (recorded for the owner). Corrections: the goal's chroma reads CIELab (edit/reference.py), the colour check reads OKLab (stats.py); concept caps in concepts.toml are a fifth holder. More colour is not known to be better; the provisional goal's chroma comes from three example edits; a goal for daylight is the owner's (O12).
