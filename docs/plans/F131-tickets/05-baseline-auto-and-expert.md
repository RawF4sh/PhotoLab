# 05. The baseline for Auto, and the distance from an expert's edit

Status: ready-for-agent
Blocked by: 04
Spec: [F131](../F131-engine-programme.md), sub-feature F131
Who: the session, then a Checker (Opus, high) for the panel

## Goal

F63 and F66 measured Auto on earlier trees. This ticket repeats their numbers on today's tree, on
the same 97 development photos, and adds the two the programme needs for G3: the broken
like-ended pairs, and a blind panel's count of faults. It also measures, for the first time, how
far Simple and Auto end from an expert's edit of the same photo.

## Steps

With `T=out-engine/tree/base` and `A=out-engine/baseline/auto`. One SAM 3 job at a time; every
output folder gets the cache link of ticket 04 first.

1. **The replay, at analysis size, all 97:**
   `AUTOEDIT_PROFILE= .venv/bin/python $T/scripts/engine_report.py replay out-engine/sets/auto-dev $A/replay --style auto --set auto_unreleased=true --backend sam3`
2. **At full size, the 31 daylight photos.** Build `auto-dev-daylight` from the manifest's rows
   labelled daylight (`sets auto-dev-daylight --list …`, keeping the `dev-` names). Then:

   ```
   AUTOEDIT_PROFILE= PYTHONPATH=$T/src .venv/bin/python -m autoedit.cli run out-engine/sets/auto-dev-daylight $A/simple-31 --backend sam3 --workers 1
   AUTOEDIT_PROFILE= PYTHONPATH=$T/src .venv/bin/python -m autoedit.cli run out-engine/sets/auto-dev-daylight $A/auto-31 --backend sam3 --workers 1 --style auto --auto-unreleased
   AUTOEDIT_PROFILE= .venv/bin/python $T/scripts/auto_release.py why $A/auto-31 > $A/auto-31.why.txt
   AUTOEDIT_PROFILE= .venv/bin/python $T/scripts/engine_report.py compare $A/simple-31 $A/auto-31 $A/auto-31.compare.json
   AUTOEDIT_PROFILE= .venv/bin/python $T/scripts/engine_report.py collect $A/auto-31 $A/auto-31.collect.json
   ```

3. **The panel.** Two configs folders, `$A/configs-simple` and `$A/configs-auto`, both a copy of
   `$T/src/autoedit/configs` with the line `auto_unreleased = true` added under `[run]`. A panel
   file of the 31 with `camera` as the reference; a photo that is on a held-back list under
   `out-webloop/` is left off the panel and counted (rule 9). Then
   `AUTOEDIT_PROFILE= .venv/bin/python $T/scripts/contact_sheet.py --panel $A/panel-31.txt --best $A/configs-simple --candidate $A/configs-auto --best-style natural --style auto --out-dir $A/sheet-31-a --backend sam3 --cache out-engine/sheetcache --seed 1`
   and once more into `sheet-31-b` with `--seed 2`. Each sheet goes to its own Checker, who is told
   only: one side is an automatic edit of the other's photo; for each photo, say which side has a
   fault the other does not, and name it: a colour cast, a white turned grey, a halo or rim, a
   blotch, a hard mask edge. The verdict file is `STEM A|B|= REASON`; `--tally` scores it.
4. **The expert's edit.** Run Auto on the Play Raw pairs as in step 2 (`$A/auto-playraw`), then,
   for Simple under both finders and for Auto:

   ```
   AUTOEDIT_PROFILE= .venv/bin/python $T/scripts/engine_report.py expert out-engine/baseline/stub/fivek out-engine/sets/fivek.tsv $A/expert-fivek-stub.json
   AUTOEDIT_PROFILE= .venv/bin/python $T/scripts/engine_report.py expert out-engine/baseline/sam3/fivek out-engine/sets/fivek.tsv $A/expert-fivek-sam3.json
   AUTOEDIT_PROFILE= .venv/bin/python $T/scripts/engine_report.py expert out-engine/baseline/sam3/playraw out-engine/sets/playraw.tsv $A/expert-playraw-simple.json
   AUTOEDIT_PROFILE= .venv/bin/python $T/scripts/engine_report.py expert $A/auto-playraw out-engine/sets/playraw.tsv $A/expert-playraw-auto.json
   ```

## Record

In `out-engine/baseline/BASELINE.md`, each beside the number an earlier feature recorded:

| Number | Recorded before |
|---|---|
| Of the 97: photos with a goal, first renders that fail by check, photos pulled back, the median distance from Simple | 61 fail (flat area 32, white 26), 46 pulled back, 2.71 (F66) |
| Photos over 0.3 and over 1.0 broken like-ended pairs per 10,000, and the sum | 29, 12 and 50.2 with the white hold (F66) |
| The scene Auto reads against the label by hand, of 97 | 79 of 85 on an earlier check set (F62) |
| On the 31: the median distance, photos at 3 or more | 3.41, 19 of 31 (F62 ticket 30) |
| The share of the way per goal measure, from `why` | brightness 90 %, contrast 26 %, chroma 3 % (F63) |
| Controls moved by more than 50 for a measure the goal asked nothing of | 4 of 13 photos (F63) |
| Photos on which the panel names a fault Auto added, by kind, for each of the two sheets, and the photos both name | 24 of 31: casts 16, greyed whites 10, halos or rims 9, blotches 5, hard edges 2 (F66) |
| Auto's folder time over Simple's on the 31 | 4.0 (F66) |
| The median distance from the original to the expert's edit, from Simple to it, from Auto to it, and the share of the way closed | 18.7, 11.5, and 5 % closed by Auto on 10 photos (F62 ticket 30) |

The difference between the two sheets is the noise of the panel: a later panel counts as better
only by more than that. Under Comments here: the table, counts and medians only.

## Done when

- The table is filled, or a row says what could not be measured and why.
- Auto was run only with `--auto-unreleased`; nothing in `auto.toml` changed.
- No file of the repository changed. No git writes.

## Comments

None yet.
