# 55. Regions found and not edited, and the stub's scenes: what to do, if anything

Status: done
Blocked by: 04, 20
Spec: [F131](../F131-engine-programme.md), sub-feature F143
Who: Planner (Fable, max)

## Goal

Two old gaps get a decision from numbers. No code is written here.

## Regions found and not edited

A named thing with no rule block in its scene is segmented and then left alone; a people or other
photo has blocks for skin and subject only. From ticket 04's `collect` files: by concept and
scene, how often a found region got no edit, and how much of the frame it covered.

Against that stands what regional edits are worth today: in the tuning loop they won 7 of 16
blind, by at most 3.4 levels (loop iter-09), and they are capped where a mask's edge shows (loop
iter-07, the comment in `rules.toml`); ticket 30 says how strong an edit a mask carries.

Decide one of:

- nothing: the regions that go unedited are rare or small;
- wait for F136: more rule blocks make sense only once a mask carries a visible edit;
- a candidate: rule blocks for named regions in named scenes, as a configs folder (a changed
  `rules.toml`, no code), measured as an arm with the commands of ticket 14 and put on a judged
  sheet. The default rules do not change.

## The stub's scenes

From ticket 04: how often the stub and SAM 3 read another scene, per set; from ticket 05: the
scene against the label by hand on the 97; from ticket 20: whether a wrong scene is behind the
failures the table could not pin on a step. The stub calls 12 of 16 night originals "people"
(F71, D6).

Write the evidence for O3 (the default finder): what the stub's reading costs in review marks,
in regional edits on things that are not there, and in pixels, against the seconds SAM 3 costs.
The default stays `stub`: the choice is the owner's.

## Done when

- The spec's Result for F143 holds both tables and both decisions, with the file each number
  came from.
- O3 in the spec points at the evidence.
- `src/autoedit/configs/` is untouched. No git writes.

## Comments

- 2026-12-14: Decided from two sets only (dolomites-raw and dolomites-jpeg, both finders; tickets 04 and 20 are not finished, so swiss, events and the other sets are not in it). Regions found and not edited: nothing to do; under SAM 3 they are rare (skin once on each set, subject once on the JPEGs, of 110 photos each). The stub's scenes: on the same 106 unique photos the stub reads people where SAM 3 reads landscape on 51 (RAW) and 59 (JPEG); SAM 3 reads 108 landscape and 2 other on each. Review marks: stub 6 and 7, SAM 3 5 and 8. Evidence for O3 (the default finder stays stub, the owner's choice): out-engine/baseline/{stub,sam3}/dolomites-*.collect.json.
