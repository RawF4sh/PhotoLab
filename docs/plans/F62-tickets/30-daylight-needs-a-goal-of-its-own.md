# 30. Daylight needs a goal of its own

Status: needs-info
Spec: [F62](../F62-auto.md), milestones M2 and M4
Who: the owner first (O1). Until then one task: a Checker (Opus, high) looks at development
photos (T1). After O1: a Planner for the goal's numbers, a Builder (Sonnet, medium) for the table
and its tests, a Checker (Opus, high), and the session for the round.

**One owner decision blocks the build (O1). Nothing in `src/`, `tests/` or `scripts/` changes
before it, and the daylight round is not repeated before it.** The first daylight round (ticket
18) stopped at the visible-difference bar: a median of 1.98 against 5, and 4 of 13 photos at 3 or
more against 80 %. This ticket finds out why, from what the round's sidecars record and on
development photos, and measures six ways out. None of them is sound.

- **Auto's goal holds no daylight.** `auto_landscape` is drawn from three edits: one at twilight,
  one in mist, one at sunset. A daylight photo as Simple renders it already lies inside that
  goal's brightness, so the frame's exposure moved on 2 of the 13 photos. What the goal still asks
  of it is colour. The one control it gives to colour (vibrance, limit 45) stood at its limit on
  10 of the 13 and left the frame short of the goal on 9 of the 10 photos whose notes show it.
- **Where that goal does move a daylight photo, it moves it toward dusk.** On 31 development
  daylight photos it darkens the bright frames and cools warm shadows, and by the Planner's eye 7
  of the 31 renders carry a fault that Auto added and no automatic check names. The round's two
  largest distances are its two darkened frames.
- **Six ways out were measured on the 31:** no pull-back at all, a farther aim, wider colour
  limits, a daylight goal drawn from the screened daylight pairs in two forms, and a table that
  holds the move good editors make beyond Simple. None reaches a median of 5 with 80 % at 3 or
  more.
- **The bar is not what stands in the way.** On 16 screened daylight pairs the editor's result
  sits 7.6 to 29.6 from Simple's render of the same original, 11.5 in the median. Good daylight
  edits are not close to Simple. On today's goal and on each of the three tried, Auto ends 0 to
  9 % closer to them than Simple does.

So daylight needs a goal drawn from daylight edits, and what such an edit is has to come from the
owner (O1). Until then Auto gives Simple on daylight, as it does today for an unreleased scene,
ticket 18 waits, and the 13 photos stay held back: the report's numbers and the sidecars' audit
and notes were read, and no picture was opened.

## What the first round shows

**What was read of the 13.** `report.json`: the two aggregate numbers, the 13 distances, and the
fault and review fields. Of each of the 13 Auto sidecars: the `audit.auto` block (scene, reason,
confidence, goal table, strength, the fitted settings, the changed controls, `fault_check`,
`safety_attempts`, `shoot`), `audit.local_style`, `needs_review` and `review_reason`, and the
`notes` list. A fit note gives a goal measure before and after with its range, for the measures
that moved. Of one Simple and one Auto sidecar also `audit.run_config`. Nothing else: no original,
no render and no thumbnail was opened, no statistic was computed from a pixel, the stats blocks of
the sidecars were not read, and no number in this ticket was tuned on the 13. `t30_why.py` (in the
Planner's scratch folder) prints the counts below from the sidecars and nothing else. The vibrance
row alone was worked out by hand from the fitted settings: a frame value and a region value that
add up to the limit of 45 at full strength.

| What the sidecars say | Photos of 13 |
|---|---|
| At full strength | 9 |
| Cut back after a fault of the first render, to 75 %, 50 %, 25 % and 25 % | 4: a region boundary on 2, lost highlight texture on 2, a halo on the sky edge on 1 |
| The frame's exposure moved (-0.77 EV and -0.23 EV) | 2, at distances 11.36 and 7.51: the two largest of the round |
| The frame fit moved no control at all | 3 |
| Frame brightness (the median): started above the goal's range, inside it, did not move | 3, 5 and 5 |
| Frame chroma started below the goal's range | 8 of the 10 with a note; 9 of the 10 ended below it |
| Sky chroma started below the goal's range | all 9 skies with a note; 8 ended below it |
| Vibrance at its limit of 45, frame and region together | 10 |
| Shadows warmer than the goal's range, and cooled | 8 of the 9 with a note |
| Highlights above the goal's range, and pulled down | 8 of the 9 with a note |
| A light move: the sky gradient, the vignette | 2 and 1 |
| In a shoot, its settings pulled toward a median | 0 |
| A fault of Simple's own, not counted against Auto | 2 (lost highlight texture) |

The distances are 11.36, 7.51, 3.64 and 3.41, and nine photos under 2.4. `consistency.py` calls
about 2 the smallest difference seen at a glance.

**What the sidecars cannot say.** A goal measure the fit left alone leaves no note, so "inside its
range" and "outside, and nothing helped" look the same. No sidecar says why a control stopped, and
none records the aim. Development photos fill that in.

## Why Auto moves a daylight photo so little

**The development daylight photos.** Of the 97 development labels of ticket 02, Auto reads 35 as
daylight today. 31 are RAW originals from 28 shoots; the four finished pictures are left out, as
the round leaves them out. They are 9 camera samples from raw.pixls.us, 10 Play Raw originals, 7
Dolomites frames, 2 FiveK originals and 3 test RAW files. By their labels 23 are daylight, 4 mist,
3 sunset and 1 twilight: like the round, this is what Auto calls daylight.

Rendered at full size by the round's own two commands, on the tree as it is: a median of 3.41, 19
of 31 at 3 or more (61 %), 23 at full strength, no added fault and no new review mark. The bar is
missed on development photos too. The 5.52 of the 12-photo sheet was a median over four scenes.

**What the fit did there.** An instrumented copy of the fit, at analysis size, on the first render
at full strength (30 photos; one ends on Simple):

| Goal measure | Inside its range at the start | Outside | Reached the range | Search ran to the control's limit | Median share of the way |
|---|---:|---|---:|---:|---:|
| Frame brightness | 20 of 30 | 8 above, 2 below | 7 of 10 | 0 | 71 % |
| Frame chroma | 6 of 30 | 24 below | 4 of 24 | 19 | 9 % |
| Sky chroma | 2 of 28 skies | 25 below, 1 above | 0 of 26 | 23 | 6 % |
| Land chroma | 10 of 62 land regions | 46 below, 6 above | 4 of 52 | 36 | 2 % |
| Shadow warmth | 10 of 30 | 19 above, 1 below | 13 of 20 | 2 | 61 % |
| Highlights (the 99th percentile) | 4 of 30 | 11 above, 15 below | 13 of 26 | 13 | 65 % |
| Contrast (the interquartile range) | 12 of 30 | 11 below, 7 above | 6 of 18 | 6 | 11 % |
| Sky brightness | 11 of 28 | 13 below, 4 above | 13 of 17 | 2 | 99 % |
| Land brightness | 20 of 62 | 28 below, 14 above | 34 of 42 | 15 | 93 % |

- **Brightness is delivered, and a daylight frame mostly needs none.** The goal's range for the
  frame's median is 0.273 to 0.429: it runs from the sunset example (0.26) to the twilight example
  (0.44). Simple puts a daylight frame at 0.397 in the median.
- **Colour is asked on four frames of five and is not delivered.** The goal's ranges for chroma
  are those of the three examples. Aiming halfway into them asks a daylight frame for two thirds
  more colour (0.128 to 0.212) and a daylight sky for nearly twice as much (0.158 to 0.305).
  Vibrance multiplies a pixel's colour by at most 1.45 at its limit, and by less the more
  colourful the pixel is. Of the 19 frames whose search ran to the limit, 12 took it and 7 kept
  nothing: more vibrance moved another measure further from its goal than it brought chroma
  nearer. Frame and region share one budget of 45, and on 9 of the 28 skies the frame had taken
  it and left the sky under one point.
- **Why the 13 moved less than these 31.** The land asked less of them. The 31 show 39 moves of
  land brightness and 11 frames whose exposure moved; the 13 show 7 and 2.

## Where the goal does move a daylight photo

- **It moves it toward dusk.** The goal's brightness ends at 0.429 for the frame and at 0.353 for
  the land. 8 of the 31 frames start above that and are pulled toward 0.351. Sunlit pale rock at
  0.66 is taken down two stops. The goal wants shadows no warmer than 0.003; daylight shadows sit
  at +0.027 in the median, and 20 of the 31 frames start warmer and are cooled toward it.
- **Seven of the 31 full-size renders show a fault that Auto added**, by the Planner's eye. All
  seven passed every automatic check, six of them at full strength and one at 75 %:
  - a light patch in the cloud round the crowns of trees;
  - blotches of another colour in the sky between branches;
  - pale blue patches on a far valley, with a light rim along a roof and a fence post (two
    regions side by side moved by -1.97 EV and +1.77 EV);
  - white clouds turned pink (a highlight grade of +50 over a shadow grade of -135);
  - a far mountain bleached pale blue under clouds turned brown;
  - a far range smeared into a dark band where it meets the sky;
  - colour patches in a hazy sky, on a frame taken down 0.9 EV.

  On five of the seven, regions that touch were moved apart by 0.7 to 3.7 EV. On the other two no
  region moved far; the frame's two grades and its whites did (+50 and -135; +68, -97 and whites
  +80).
- **This is what the round's two largest distances were made of:** the two frames whose exposure
  went down. Had the round met the bar, its panel would have judged them, and one fault there
  spends the 13.

## Six ways out, measured

All on the 31, at analysis size: the pipeline's own edit applied to the analysis picture. That
replay agrees with the full-size run. It gives the same strength on 24 of 30 photos, its distance
differs by 0.07 in the median, and it reads the tree as it is at 3.33 and 53 %, where the
full-size run reads 3.41 and 61 %.

| | Photos with a goal at the end | Median distance | At 3 or more | At full strength |
|---|---:|---:|---:|---:|
| The tree as it is | 30 | 3.33 | 16 (53 %) | 19 |
| 1. No fault ever pulls a photo back. No design: the most that ticket 24 could give | 31 | 5.56 | 23 (74 %) | 31, and 13 of them with a fault Auto adds |
| 2. Aim at the far edge of each range (1.0; the loader allows up to 0.5) | 29 | 3.07 | 15 (52 %) | 17 |
| 3. Vibrance up to 100 and the colour gate up to +90 % | 30 | 3.72 | 18 (60 %) | 19 |
| 4. A daylight goal: the middle 80 % of all 16 aligned daylight pairs | 29 | 0.89 | 6 (21 %) | 23 |
| 5. A daylight goal: the bolder third of them (5 pairs), M2's recipe | 29 | 3.59 | 17 (59 %) | 19 |
| 6. A table that holds the editors' median move beyond Simple (frame only, six measures) | 31 | 2.72 | 14 (45 %) | 20 |

- **1.** The median passes 5, the share does not reach 80 %, and 13 photos carry a fault the
  checks do name. Ticket 24 stays on hold.
- **2.** A farther aim puts more photos past 5 (12, from 9) and pulls more back. By its rule it
  also takes the bright frames further down, to 0.273.
- **3.** With twice the limit, 3 of the 20 frames that start below the chroma range end inside it,
  where 2 of 19 do today.
- **4.** Simple's daylight render already lies inside the range of the kept daylight edits. By the
  Planner's eye this goal still asks wrongly of unusual frames: it darkens sunlit pale rock (the
  land's range ends at 0.416), flattens a backlit ridge, and warms a blue sea to purple.
- **5.** The bar is missed here too. By eye: a sky turned pink, a dark halo round bare trees, a
  dark hut lifted 1.7 EV.
- **6.** A prototype, in a copy of the tree: the table holds a move from where the photo starts,
  not a range. The fit delivers a part of it: on the 20 photos at full strength, a median of 32 %
  of the asked rise in brightness, 28 % of the contrast and 12 % of the chroma.

## What good daylight edits do

The local screen calls 22 Play Raw pairs good daylight edits: the 20 it keeps for daylight and two
collected under another scene. 16 of the 22 align (15 of the 20); on the other 6 the edit has
another shape, cropped or framed, and the pairs mode refuses them. For each of the 16, Simple and
Auto were rendered from the original and compared with the editor's result on the shared pixels.

- **The editor's result is far from Simple's:** 7.6 to 29.6, 11.5 in the median. From the unedited
  original it is 18.7.
- **The direction is steady.** Against Simple's render of the same photo, the editor's frame is
  brighter on 15 of 16 (the median up by 0.08), has more contrast on 13 (the interquartile range
  up by 0.07), more chroma on 12 (up by 0.03) and warmer highlights on 12. The land is brighter on
  12 of 14 and more colourful on 13. The sky is brighter on 11 of 13 and not more colourful (6 of
  13).
- **Where the edits end is not steady.** The frame's median runs from 0.25 to 0.48 over the middle
  80 % of the edits, and Simple's render of most photos lies inside that already. A goal made of
  ranges holds where good edits end. It cannot hold that every one of them went brighter.
- **Auto closes little of the distance.** On the 10 of the 16 originals that Auto itself reads as
  daylight:

  | | Closer to the editor than Simple | Farther by more than 0.5 | Share of the distance closed, median | Distance from Simple, median |
  |---|---:|---:|---:|---:|
  | The tree as it is | 6 of 10 | 3 | 5 % | 1.81 |
  | 4. The goal from all pairs | 5 | 2 | 0 % | 0.81 |
  | 5. The goal from the bolder third | 7 | 1 | 9 % | 3.62 |
  | 6. The editors' median move | 7 | 1 | 6 % | 2.03 |

  Ways 4 to 6 were drawn from these very pairs, so a fresh pair would fare no better. The spec's
  prototype reached 36 to 71 % on the owner's three examples when it was given the answer.
- **The bolder third is the third that was brightened most.** How far an edit moved its photo runs
  with the rise of the frame's median (correlation 0.92) and not with the rise of chroma (-0.12).
  A Play Raw original is a dark RAW file, so its "boldest" edits are its brightest.

## What to build

**Nothing before O1.** Daylight stays as it is in the tree: unreleased, so the app gives Simple.
With the proposal of O1, two or three daylight examples from the owner, in this order:

1. **The goal's numbers** (Planner or session). Each example is measured as the pairs mode
   measures a pair: `pair_goals.align`, `masks_for` and `measure_pair`, on the frame, the sky and
   the land. The goal takes the edited side: for each of the eleven measures of `auto_landscape`,
   the 10th and the 90th percentile over the examples. That is the recipe of the landscape goal.
   The examples stay private. Only the eleven ranges enter the repository.
2. **The table and the route** (Builder). No code: `Pipeline.build` loads every table the route
   names and checks its controls against the limits, `scripts/auto_release.py measure` takes
   `auto_daylight` for a daylight round, and `photos = 0` makes that round a provisional one
   (ticket 29).

   ```diff
   --- a/src/autoedit/configs/styles.toml
   +++ b/src/autoedit/configs/styles.toml
   @@ -42,5 +42,5 @@
    landscape = "auto_landscape"
    sunset = "auto_landscape"
    twilight = "auto_landscape"
   -daylight = "auto_landscape"
   +daylight = "auto_daylight"
    mist = "auto_landscape"
   ```

   In `src/autoedit/configs/targets.toml`, after the last `auto_landscape` table, with the numbers
   of step 1:

   ```toml
   # Provisional: the middle 80% of the owner's daylight edits (F62 ticket 30). No screened population yet.
   [auto_daylight.meta]
   photos = 0

   [auto_daylight.global]
   p50 = [lo, hi]
   p99 = [lo, hi]
   interquartile = [lo, hi]
   chroma = [lo, hi]
   highlight_warmth = [lo, hi]
   shadow_warmth = [lo, hi]

   [auto_daylight.sky]
   p50 = [lo, hi]
   highlight_warmth = [lo, hi]
   chroma = [lo, hi]

   [auto_daylight.land]
   p50 = [lo, hi]
   chroma = [lo, hi]
   ```
3. **Tests.**
   - `tests/test_scene.py::test_auto_provisional_goal_fit_controls_and_strength_bounds` uses
     daylight as its example of a scene on the landscape goal. Both of its renders take
     `scene="sunset"`; every assertion stays. Tried on a copy with a stand-in daylight table: of
     the 130 tests in the nine test files that run Auto or its tools, it is the only one that
     fails, and with the other scene all 29 tests of `test_scene.py` pass.
   - A golden test for the new table, in the same file: the route sends daylight to
     `auto_daylight` and the other four scenes to `auto_landscape`; `photos` is 0 for both; the
     table holds the eleven measures of the landscape table and no other; a daylight render under
     `--auto-unreleased` names `auto_daylight` in its audit; and one synthetic frame outside the
     ranges ends nearer to them than Simple's render, as the existing test asks of the landscape
     goal. Its numbers come with step 1.
   - `tests/test_edge_masks.py`, `tests/test_jobs.py` and the retry tests of
     `tests/test_quality_pixels.py` also render daylight. They passed with the stand-in table. If
     one fails with the real table, it takes `scene="sunset"` in the same way.
4. **Docs.** One entry in `CHANGELOG.md` under "Scene-based Auto (F62)", and in the spec the
   sentence of M2 on provisional goals names the daylight examples.

## The next round

Run from the repository root, with `R=out-webloop/f62/release` and `D=out-webloop/f62/daylight-dev`,
the private folder T1 fills. The 13 are not rendered before the development check has passed.

**Step 1. The development check** (session, then a Checker, Opus, high). The 31 development
photos are rendered on the new tree by the round's own two commands, with the masks of the first
development run:

```
mkdir $D/simple-2 $D/auto-2
cp -R $D/simple/.autoedit-masks $D/simple-2/ && cp -R $D/auto0/.autoedit-masks $D/auto-2/
AUTOEDIT_PROFILE= PYTHONPATH=src .venv/bin/python -m autoedit.cli run $D/originals $D/simple-2 --backend sam3
AUTOEDIT_PROFILE= PYTHONPATH=src .venv/bin/python -m autoedit.cli run $D/originals $D/auto-2 --backend sam3 --style auto --auto-unreleased
.venv/bin/python -I $D/fulldist.py $D/simple-2 $D/auto-2
.venv/bin/python -I $D/t30_sheet.py $D/simple-2 $D/auto-2 $D/sheet-2
```

`fulldist.py` prints the bar's two numbers with the release tool's own measure. `t30_sheet.py`
makes the panel's pictures, and a fresh Checker names every fault Auto added, as in ticket 29's
step 6, in `$D/sheet-2/verdicts.json`. Below a median of 5, below 80 % at 3 or more, or with one
fault on one photo, the round does not start: a planning step first. Nothing is spent by that.

**Step 2. Round 1 moves aside** (session). The round's renders and reports are this run's own
files.

```
mkdir $R/daylight/round-1
mv $R/daylight/simple $R/daylight/auto $R/daylight/comparisons.json $R/daylight/report.json $R/daylight/round-1/
mv $R/daylight/simple.log $R/daylight/auto.log $R/daylight/src-before.txt $R/daylight/src-after.txt $R/daylight/round-1/
mkdir $R/daylight/simple $R/daylight/auto
cp -R $R/daylight/round-1/simple/.autoedit-masks $R/daylight/simple/
cp -R $R/daylight/round-1/auto/.autoedit-masks $R/daylight/auto/
```

`originals/`, `picked.json`, the look and its skip list stay: the round is on the same 13. The two
copied folders are the masks of round 1, so no SAM 3 job is needed.

**Step 3. Steps 4 and 5 of ticket 29**, unchanged: the two renders, `manifest`, `measure`, `bar`.
Both arms are rendered again, because the release tool wants one config digest on every render and
the new table changes it. Simple's pictures come out byte for byte as in round 1. Then:

```
python3 -I $D/t30_why.py $R/daylight/auto
```

It prints what Auto did on the 13 from the sidecars alone, counts only. Nobody opens a render
unless the bar is met.

**Step 4.** With the bar met: steps 6 to 8 of ticket 29. With the bar missed: ticket 18 records
the two numbers and the counts of `t30_why.py`, and the 13 stay held back.

## Tasks

Tiers as in [AGENT_ROUTING.md](../../AGENT_ROUTING.md). Every brief carries the standing rules: no
commit, stash, reset or branch switch; no download or install; no absolute local path, no personal
detail and no photo file name in a file that gets committed.

| Task | Tier | What | Proof |
|---|---|---|---|
| T1 | Checker (Opus, high) | A blind fault panel on the 31 development renders of the tree as it is. The session first copies the Planner's `t30/full/` (the linked originals, `simple`, `auto0`, `sheet`), the three scripts `fulldist.py`, `t30_sheet.py` and `t30_why.py`, and `t30/view/` into `out-webloop/f62/daylight-dev/`: a scratch folder does not last. The Checker opens the four pictures of every photo in `sheet/`, may cut more from the exports, and names every fault Auto added, as in ticket 29's step 6. It is told nothing of this ticket's seven | `sheet/verdicts.json`, an entry for every photo; the count and the kinds, in words, under Comments |
| — | The owner | O1 | the examples, or another answer |
| T2 | Planner (Fable, max) or the session | "What to build", step 1, and the numbers of the golden test | the eleven ranges |
| T3 | Builder (Sonnet, medium) | "What to build", steps 2 to 4. Files: `src/autoedit/configs/targets.toml`, `src/autoedit/configs/styles.toml`, `tests/test_scene.py`, `CHANGELOG.md`, `docs/plans/F62-auto.md`. No other file | `PYTHONPATH=src python3 tests/run_all.py test_scene.py`: one test more than today, 0 failed |
| T4 | Session | Both suites, the stub run, the public-repo check | "Done when" |
| T5 | Checker (Opus, high) | The diff against this ticket, read-only, and the panel of the development check | findings as `file:line`; `verdicts.json` |
| R | Session | "The next round", steps 1 to 4 | the lines of `fulldist.py`, of `bar` and of `t30_why.py` |

**T1's folder.** `<scratch>` stands for the Planner's scratch folder; the session knows its path.

```
D=out-webloop/f62/daylight-dev
mkdir -p $D && cp -R <scratch>/t30/full/. $D/ && cp -R <scratch>/t30/view $D/
cp <scratch>/t30/fulldist.py <scratch>/t30/t30_sheet.py <scratch>/t30/t30_why.py $D/
```

The Checker gets `$D/sheet/` (four pictures for each of the 31 photos; left is Simple, right is
Auto) and the two export folders `$D/simple` and `$D/auto0`. It writes `$D/sheet/verdicts.json`
with an entry for every photo, for example `{"01": [], "02": ["a light patch round the trees"]}`.
Everything in `$D` is private and is never committed.

## Left out

- **Taking daylight off the provisional goal now,** so that Auto gives Simple on daylight under
  the preview option too. Daylight is unreleased and the app gives Simple already. The route
  changes once, with the goal's table.
- **A daylight goal from the screened pairs** (ways 4 and 5). Both miss the bar on development
  photos and ask wrongly of unusual frames. Their two tables are in the scratch folder; O1 can
  still choose the bolder third.
- **A farther aim and wider colour limits** (ways 2 and 3). Measured. The aim also moves the other
  three scenes, which have no round yet.
- **A goal that holds a move and not a range** (way 6). It is a change to what a goal is, and its
  prototype misses the bar. Bring it back if O1 says a daylight edit is "Simple, and bolder" and
  gives no examples.
- **Checks for the seven faults.** They touch `quality.py`, a protected area, and a new check has
  to be replayed on the loop's real photos before it is accepted. A ticket of its own, after T1
  has confirmed the faults. The other three rounds may need it as well: the same goal moves their
  regions.
- **An audit that says why a control stopped:** every goal measure's start, the aim, and what held
  the control (its limit, the clipping budget, the goal crossed, no gain). Round 1 could not be
  explained from its sidecars alone. Bring it when a round stops at the bar again; until then
  `t30_why.py` counts what the notes hold.
- **M2's recipe for daylight.** Its bolder third is the third that was brightened most, and 5 of
  the 20 kept daylight pairs do not align, so the goal writer of ticket 14 would stop on the first
  of them. Ticket 14's matter, when daylight nears 45 pairs.
- **The other three scenes.** They keep `auto_landscape`, which holds one example of each, and
  their rounds wait for photos (ticket 29, O2).

## Done when

Now:

- T1 is done: the Checker's count and kinds stand under Comments, beside the Planner's seven.
- Ticket 18 says that the round waits for O1 of this ticket.
- `python3 scripts/check_public_repo.py` passes.
- No file under `src/`, `tests/` or `scripts/` is changed by this ticket: `git diff --stat -- src tests scripts`
  reads the same before and after.
- No git writes: the owner gets a commit block.

After O1:

- `PYTHONPATH=src python3 tests/run_all.py test_scene.py` passes with one test more than today,
  and `PYTHONPATH=src python3 -m pytest --collect-only -q tests/test_scene.py` collects as many.
- The whole suite is green on both interpreters: `PYTHONPATH=src python3 tests/run_all.py` and
  `PYTHONPATH=src .venv/bin/python tests/run_all.py`. Nobody edits `src/` or `tests/` while a
  suite runs.
- Before the first edit the Builder runs the stub pipeline into a scratch folder
  (`PYTHONPATH=src python3 -m autoedit.cli run ./test-corpus <scratch>/before --backend stub`).
  After the change the same command into `<scratch>/after` completes with sidecars and manifest,
  and its images are byte-identical to the ones in `before` (`cmp`): nothing chooses Auto by
  default.
- No op changes, so no math test and no tone report. `configs/quality.toml` is not touched.
- The development check has passed, or the round has not started.
- The Checker has reviewed the diff against this ticket, read-only, with findings as `file:line`,
  each fixed or answered.
- The round has run as far as it goes without the owner, and ticket 18 and the spec's table of
  rounds hold its counts.
- Not part of this ticket's "done": the owner's vote and any `released = true`.

## Decisions taken without the owner

| Decision | Chosen | Reverse it by |
|---|---|---|
| Repeat the daylight round on a changed tree: another aim, other limits, a goal from the pairs? | No. Each was measured on 31 development photos, and each misses the bar there or adds faults by eye. The 13 are rendered again only for a goal that has passed the development check | The 13 are unspent: steps 2 and 3 of "The next round" render any of the six on them. Their configs are in the scratch folder |
| Change daylight's route in the tree now? | No. The scene is unreleased, so no user gets the goal. The route changes once, with a daylight goal | `daylight = ...` under `[auto.targets]` in `styles.toml` |
| The visible-difference bar | Left as it is (O2) | The owner's value: spec, O4 |
| Which photos stand for daylight in development | The 31 RAW originals among the 97 development labels that Auto reads as daylight, misreadings included; finished pictures left out, as in the round | Another list in the harness |
| Which pairs count as good daylight edits | The 22 the local screen calls so, 16 of which align. No second reviewer has checked the screen | Keep to the 20 the screen holds for daylight: 15 align |
| The seven faults | Reported and not acted on. A Checker looks blind first (T1) | — |

## Owner steps

| | Step | Proposed |
|---|---|---|
| O1 | What a daylight edit is: where daylight's goal comes from. It blocks the daylight round | Two or three before-and-after examples of a clear day, edited the way daylight should come out, as for the twilight, the mist and the sunset example behind `auto_landscape`. Full-size files if there are any. They stay private. The goal is drawn from them, checked on the 31 development photos and their panel, and the round repeats on the same 13. Worth knowing first: examples that differ much give wide ranges and a goal that asks little, like way 4; examples that agree give a goal that takes every daylight photo to their brightness and colour, pale rock and dark forest alike. Or: the bolder third of the daylight pairs (way 5: 3.59 and 59 % on development photos, a pink sky and a halo by eye). Or: leave daylight to Simple under Auto. Ticket 18 then closes without a round, and O6 of the spec needs a word on a scene Auto leaves alone |
| O2 | The visible-difference bar (spec, O4) | Leave it at 5, and 3 on 80 %. Round 1 stood at 1.98 and 4 of 13; a bar that round 1 meets would lie under what is seen at a glance (about 2), and a vote on such pairs is a vote on ties, which count against Auto. Good daylight edits sit 7.6 to 29.6 from Simple on the same photo, so 5 is not too much to ask of a goal that holds them |
| O3 | Sheets to look at, if wanted: development photos only | `out-webloop/f62/daylight-dev/view/`, once T1 has copied it: `all4_*.jpg` shows every one of the 31 as Simple, the tree as it is, way 4 and way 5 side by side; `pairsSE_*.jpg` shows the 22 pairs as Simple, Auto and the editor's result |

## Comments

2026-11-30 — Planner (Fable, max). Why the round stopped, what Auto does to daylight photos, and
six ways out. Nothing in `src/`, `tests/` or `scripts/` was changed, and no held-back picture was
opened.

**How it was measured.**

- **The 13.** As listed under "What the first round shows".
- **The development photos at full size.** The 31 originals, linked under neutral names into a
  scratch folder, rendered by the two commands of ticket 29's step 4 from a copy of the tree: 31
  edited and 0 failed in both runs. The distance is the release tool's own (`visible_distance` on
  `image_pair`). The masks came from the cache of the development labels, plus one SAM 3 pass for
  the word the preview option adds (lights).
- **The replays.** The same 31, with the pipeline's own edit applied to the analysis picture (long
  edge 1,536), through `process_one`, retries included. A way out is a copy of the configs (the
  two daylight goals, the limits) or a copy of the tree (the aim, the instrumented fit, the
  prototype of way 6). "No pull-back" calls the render once, outside the retry loop.
- **The pairs.** For each of the 22 originals: the analysis picture, Auto's own masks (one SAM 3
  pass), Simple and Auto rendered as above, and the editor's result, all at 512 pixels and cut to
  the shared pixels by `pair_goals.align`. Measures by `style_target.features`. The two daylight
  goals are the 10th and 90th percentile of the edited side, with the eleven measures of
  `auto_landscape`. The frame's ranges of the 16 agree within 0.01 with those of the 15 daylight
  rows of the stored pair measurements (`out-webloop/f62/provisional/measurements.json`), and the
  bolder third is the same five pairs with the same table.
- **The faults.** The Planner looked at all 31 pairs as sheets and at the seven in closer cuts of
  the full-size renders, two of them at 100 %. One pair of eyes, knowing which side is Auto: T1 is
  the blind look.

**How far to trust it.**

- **The cause is firm.** It rests on what the fit recorded on 13 and on 30 photos, and on a table
  whose three sources the measurements name: a twilight, a mist and a sunset edit.
- **The 31 are not the 13.** Development photos move more (3.41 against 1.98), because their land
  lies outside the goal more often. A way out that fails on the 31 is not likely to pass on the
  13.
- **The pairs are few and of one kind.** 16 pairs from one forum, dark RAW originals that Simple
  leaves at a median of 0.28 where it puts the development photos at 0.40. "Brighter than Simple"
  is true of these and says little about a well-exposed frame. More contrast, more colour on the
  land and warmer highlights are the steadier part.
- **The share of the distance closed is a floor.** An editor's result differs from any render of
  ours in crop, sharpening and colour rendering as well, and no goal closes that part.
- **Seven faults are a count by one reader,** on sheets and closer cuts. T1 may find more or
  fewer.

**What it will not do.** Release daylight, change the bar, or say what a daylight edit should be.
It does not mend the faults the checks miss, and it does not touch the other three scenes.

The Planner's scratch folder `t30/` holds the harness (`h.py` and its helpers), `t30_why.py`,
`t30_sheet.py`, `fulldist.py`, the copies of the tree and of the configs for the six ways, the
replays (`runs/`), the full-size development run with its panel pictures (`full/`), the pair
results and the sheets (`view/`). T1 copies what the later steps need into
`out-webloop/f62/daylight-dev/`.

2026-11-30 (session, unattended run): T1 is done. A Checker (Opus, high), told nothing of the Planner's
seven, looked at the four pictures of each of the 31 development renders (Simple left, Auto right)
and named the faults Auto added: 26 of 31 photos carry at least one, 7 of them marked mild; 5 are
clean. By kind, counted by photo: wrong colour casts (pink, salmon or cyan cloud, olive sky, muddy
rock, teal frame) 14; highlights greyed (cloud whites, the sun's glow, bright sky) 10; a halo or
light rim round trees, ridges or roofs 8; smeared or crushed detail 6; blotches 5; hard mask edges 5;
a colour fringe 2; banding 1; a near-blown cloud core 1. The automatic checks named none of these
faults. So the Planner's seven was a floor, and the fault checks miss most of what
a reader sees on daylight. That is ticket 31's question; it does not wait for O1.
