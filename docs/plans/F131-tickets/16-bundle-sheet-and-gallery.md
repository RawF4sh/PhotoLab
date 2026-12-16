# 16. The bundle's sheet and the owner's gallery

Status: done
Blocked by: 15, 12
Spec: [F131](../F131-engine-programme.md), sub-feature F133
Who: Checker (Opus, high), briefed by the session

## Goal

One blind comparison of today's Simple against Simple with the settings that passed, on photos
where the two plainly differ. It is what the owner votes on for O2.

## Steps

1. The session draws 24 photos from `dolomites-raw` and `swiss-120` among those that differ by 2
   levels or more between `base` and `bundle` (`$R/bundle/S.compare.json`), spread over scenes
   and brightness, with a recorded seed. Never a photo of a held-back list or one of the six
   night frames. If fewer than six photos differ plainly, there is nothing to vote on: the ticket
   closes with that count and no sheet.
2. The panel file with `camera` as the reference; a crops file with two crops per photo where
   `compare` puts the largest differences. Freeze the tree as `out-engine/tree/f133`: the sheet
   tools must be those of ticket 12, which read an arm's `run.toml`; the frozen tree of the
   baseline does not have them. Before the sheet is built, check that the pictures the tool
   renders for the `bundle` side have noise reduction on if the bundle holds it (the sidecar or
   the facts line says so).
3. `AUTOEDIT_PROFILE= .venv/bin/python out-engine/tree/f133/scripts/contact_sheet.py --panel out-engine/bundle/panel.txt --best out-engine/bundle/configs/base --candidate out-engine/bundle/configs/bundle --out-dir out-engine/bundle/sheet-a --crops out-engine/bundle/crops.txt --backend sam3 --cache out-engine/sheetcache --seed 1`,
   and once more into `sheet-b` with `--seed 2`.
4. Each sheet goes to its own Checker. The brief says only: two edits of each photo, the camera's
   picture beside them; say which is the better photograph, or that they are the same, and name
   the defect that decides it. Verdicts as `STEM A|B|= REASON`, then `--tally`.
5. The gallery for the owner:
   `AUTOEDIT_PROFILE= .venv/bin/python out-engine/tree/f133/scripts/blindtest.py out-engine/sets/bundle-24 out-engine/bundle/gallery --configs-a out-engine/bundle/configs/base --configs-b out-engine/bundle/configs/bundle --backend sam3`
   (`bundle-24` is the panel's photos as a set). It is not voted here.

## Record

Both tallies (better, same, worse), the photos both Checkers call worse with the defect named,
and where the gallery is. Under Comments, counts only.

## Done when

- Two judged sheets and a gallery exist, or the ticket closed at step 1 with its count.
- A defect both Checkers name on the bundle's side is traced to an arm (render the photo with
  that arm alone) and written down for O2.
- No file of the repository changed. No git writes.

## Comments

- 2026-12-14: 24 photos drawn (seed recorded, pick-24.json; dolomites-raw and swiss, differ by 2 levels or more; no held-back or night frame). Sheets a (seed 1) and b (seed 2), SAM 3, tree f133, each judged by its own blind Opus judge: bundle better / same / worse 19/0/5 and 13/0/11. Both better 13, split 6, both worse 5; the five both call worse all name 'too flat' on the bundle's side, traced to the rawlift arm alone (stub renders of each arm: shadows +13, spread -11 of the bundle's +15 / -13; other arms 0 to 2). Written for O2. Gallery: 24 x 2, 0 failures, in out-engine/bundle/gallery (not voted). No repository file changed.
