# F65. Auto's time per photo

Status: done (2026-12-02): measured; the loop kept as it is, the fit made cheaper. Size S (the
plan had M). Phase 13 of
[FEATURE_PLAN.md](../FEATURE_PLAN.md).

## Goal

An Auto folder takes 6.6 times as long as the same folder under Simple on the 31 development
daylight photos, and 7.2 times on the 12-photo sheet. Until now nobody had measured that. This
feature measures it, shows where the seconds go, and removes what can go without changing a pixel.

The plan's build was a loop that tries its strengths on the analysis picture and renders the photo
at full size once. It is measured here and not built. The two pictures disagree on 8 of the 43
photos, and the plan's rule is that no photo ends at a lower strength for that reason. Today's
loop ends at the first strength, going down, that passes at full size. Only a full-size render of
every strength above that one shows that none of them passes, and those are the renders today's
loop makes. No loop keeps the rule with fewer, unless a failure at one strength is taken to mean a
failure at every higher one. Even with that assumption, a full-size check of the strength above
the one the tries chose makes the loop 13 and 15 % slower than today's, because a try on the
analysis picture costs half a full-size render or more. Without the rule the loop saves 17 and
15 %, and 6 photos end lower, 3 of them photos that keep full strength today.

So the loop stays as it is, and this feature builds an exact saving in its place: the fit stops
computing measures that its goal does not name. A prototype takes an eighth off the Auto folder of
the 12-photo sheet. Every export stays byte-identical, so no photo can end at another strength.

## The measurement

**How.** `autoedit run` with one render worker and warm mask caches, so no SAM 3 pass is timed:
once under Simple, once under `--style auto --auto-unreleased`, with no profile. The 31 photos are
all daylight and have 5 to 46 megapixels (median 20). The 12 are 2 daylight, 3 mist, 3 sunset,
3 twilight and 1 of the broader landscape scene, with 6 to 22 megapixels (median 18). The before
run used a frozen copy of the tree at `09600b0`. A harness around `Pipeline.process_one` records
the seconds of every call, of every run of the loop's body (a render or a planning pass) and every
call of `apply_image` (a full-size render). The harness, the frozen tree, the JSON and the scripts
behind every number below are in `out-webloop/f62/timing/` (private).

Each folder was run once, on the development machine while other programs used it. Seconds are
rough: nine Simple renders that two runs made with the same code took 0.56 to 1.35 times as long
the second time (median 1.09). Counts of renders, strengths and bytes are exact. Simple does not
reach the code this feature changes, so its before and after columns show how far two runs differ
by themselves.

**The folders.** A photo's seconds are its planning pass and its renders. The after columns are
the timing run of the built tree (T3), made as the before run was, from a frozen copy of it.

*The 31 development daylight photos*

| | Simple, before | Simple, after | Auto, before | Auto, after |
|---|---:|---:|---:|---:|
| Folder, s | 282 | 302 | 1,871 | 1,402 |
| Seconds per photo: median (max) | 7.1 (17.1) | 7.4 (17.5) | 59.3 (142.7) | 49.6 (100.4) |
| Full-size renders | 31 | 31 | 102 | 102 |
| Full-size renders per photo: median (max) | 1 (1) | 1 (1) | 4 (7) | 4 (7) |
| Planning passes: count, s | – | – | 30, 215 | 30, 162 |
| First renders, s | 223 | 240 | 529 | 383 |
| The loop's later renders: count, s | – | – | 71, 1,044 | 71, 779 |
| Rest (start, plan, write), s | 59 | 62 | 82 | 77 |
| Auto folder / Simple folder |  |  | 6.6 | 4.6 |

*The 12-photo sheet*

| | Simple, before | Simple, after | Auto, before | Auto, after |
|---|---:|---:|---:|---:|
| Folder, s | 110 | 85 | 799 | 501 |
| Seconds per photo: median (max) | 7.9 (11.0) | 5.9 (8.4) | 70.9 (117.6) | 36.5 (83.9) |
| Full-size renders | 12 | 12 | 49 | 49 |
| Full-size renders per photo: median (max) | 1 (1) | 1 (1) | 5 (7) | 5 (7) |
| Planning passes: count, s | – | – | 12, 88 | 12, 51 |
| First renders, s | 88 | 68 | 188 | 119 |
| The loop's later renders: count, s | – | – | 37, 489 | 37, 306 |
| Rest (start, plan, write), s | 22 | 17 | 33 | 25 |
| Auto folder / Simple folder |  |  | 7.2 | 5.9 |

Every photo is listed under "The photos, one by one", near the end.

**Where an Auto folder's seconds go.**

- The loop's later renders are 56 % of the folder on the 31 and 61 % on the 12. 18 of the 31 and
  8 of the 12 photos are pulled back, and they take 88 and 90 % of the seconds spent rendering. Of
  the 18, 4 end at 50 %, 12 at 25 %, 1 at 12.5 % and 1 on Simple. Of the 8, 4 end at 25 %, 3 at
  12.5 % and 1 on Simple. None of the 43 took the path for inherited faults, and none ends with a
  failure in `fault_check`.
- A photo that passes its first check is rendered once and still costs 3.6 (31) and 2.9 (12) times
  its Simple render. A first render under Auto takes 2.4 and 2.1 times a Simple render. Before it
  comes the planning pass: `consistency._auto_shoots` decodes, analyses and fits each photo with a
  shoot time once, before any photo is rendered (30 of the 31, all 12). A pass takes 6.7 and 7.1 s
  in the median, about as long as a whole Simple render (7.1 and 7.9 s), and the first render does
  the same work again.
- So with no later render at all, the Auto folder would take 2.9 and 2.8 times the Simple folder.
- Inside a later Auto render at full size (five such renders of two of the 31, clocked part by
  part): applying the edit 42 %, the fit with the goal's moves 33 %, the alphas and the plan 9 %,
  the region statistics 9 %, the fault check 3 %. Half of the 33 %, 17 % of the render, is
  `edit/reference.py::reference_features`: twelve measures of the analysis picture on every call,
  of which Auto's goal reads two. In a planning pass it is 41 %.

**What a try on the analysis picture costs.** A try is a render on the analysis picture: the full
decode brought down to the analysis size is the picture the edit is applied to, as the app's
preview does it (`process_one(image=...)`). The Auto run was made again with every render answered
by tries: the requested strength, then, when it fails, Simple and the ladder downward until a
strength adds no fault, judged by `quality.assess_pixels` and `added_faults` against the Simple
try. That made 107 tries on the 31 and 50 on the 12.

An Auto try takes 8.2 and 8.7 s in the median, against 17.1 and 15.6 s for a later Auto render at
full size: per photo 0.52 and 0.63 of it (0.38 to 0.84). Only applying the edit gets smaller. The
fit (59 and 53 % of a try), the region statistics (16 and 21 %), `compose.goal_moves` (8 and 10 %)
and the check (4 and 7 %) read the analysis picture at either size.

The tries and the full-size renders were timed in different runs, so these ratios are rough. One
run clocks both kinds of work at once, whatever the machine's load: of a later Auto render at full
size, 44 and 48 % is work on the analysis picture (the two clocked photos, 20 and 22 megapixels).
A try does all of that work again and then applies the edit to its small picture, so it cannot
cost less than that share. As timed, the tries of these two photos cost 0.55 and 0.53 of the
render.

**Where the two pictures disagree.** The tries alone give today's strength on 27 of the 31 and 8
of the 12. The plan had 24 of 30 from ticket 30's replay, and from ticket 31's one photo of 13
that failed at analysis size and passed at full size. The eight, with both checks at the strength
where they part:

| Photo | Today | The tries alone | They part at | Full size there | The try there |
|---|---|---|---|---|---|
| 1 of the 31 | 50 % | 75 % | 75 % | fails `flat_area_made_uneven` | passes |
| 7 of the 31 | 25 % | 12.5 % | 25 % | passes | fails `encoded_highlight_texture_loss` |
| 16 of the 31 | 100 % | 75 % | 100 % | passes | fails `introduced_rgb_high_clipping` |
| 26 of the 31 | 100 % | 50 % | 100 % | passes | fails `severe_region_boundary_artifact`, and again at 75 % |
| 2 of the 12 | 12.5 % | Simple | 12.5 % | passes | fails `severe_region_boundary_artifact` |
| 3 of the 12 | 100 % | 75 % | 100 % | passes | fails `severe_region_boundary_artifact` |
| 10 of the 12 | 25 % | 12.5 % | 25 % | passes | fails `encoded_highlight_texture_loss` |
| 11 of the 12 | 12.5 % | 25 % | 25 % | fails `severe_region_boundary_artifact` | passes: its three failures count as inherited from the Simple try |

The try is the stricter one on six of the eight, and three of those six pass their first check at
full size today. That is the case the rule forbids, and only the full-size render at that strength
finds it. Four different checks are behind the eight, so no one threshold explains them. The two
pictures cannot agree everywhere. At full size the edit is applied and the result brought down. A
try brings the picture down and then applies the edit. The edit is not linear, and at full size it
reads detail that the smaller picture no longer has, so the two orders give different pixels.

**What each loop would cost.** Priced per photo from the measured renders: a full-size render at
its seconds in the before run, a try at its seconds, and a full-size render the before run did not
make at the median of that photo's later renders. The photos that end lower were not rendered at
full size at their lower strength; the price takes them to pass there. The tries were timed in
runs of their own, so a price is good to several points, not to the point. That does not turn the
table. With every try a tenth cheaper than timed, loop 2 is still 8 and 9 % slower than today's.
With every try a tenth dearer, loop 1 still saves 12 and 9 %.

| Loop | The 31: s in photo calls | Against today | Photos ending lower | The 12: s in photo calls | Against today | Photos ending lower |
|---|---:|---:|---:|---:|---:|---:|
| Today's | 1,592 | | | 688 | | |
| 1. The plan's: the tries find the strength, full size is rendered there | 1,324 | −17 % | 3 | 585 | −15 % | 3 |
| 2. The plan's with its rule kept: full size starts one step above | 1,799 | +13 % | 0 | 789 | +15 % | 0 |
| 3. Today's first render, then the tries shorten the ladder | 1,353 | −15 % | 1 | 582 | −15 % | 2 |
| 4. As 3, with Simple still rendered at full size | 1,495 | −6 % | 1 | 635 | −8 % | 2 |

- *Loop 1* renders at full size once, at the strength the tries found, and judges it as today.
  When it fails there, Simple and the lower strengths follow at full size. It cuts the full-size
  renders from 102 to 33 and from 49 to 14, and pays 107 and 50 tries for them. Photos 7, 16 and 26
  of the 31 and 2, 3 and 10 of the 12 end lower, photo 26 by two steps.
- *Loop 2* starts at full size one step above the strength the tries found. When that step passes
  it climbs until a step fails. Nothing else keeps the rule, and even this takes a failure at one
  strength to mean a failure at every higher one, which today's loop never assumes. A photo that
  ends at 25 % saves two full-size renders and pays five tries for them. A photo that passes its
  first check saves nothing and pays one.
- *Loop 3* leaves a photo that passes its first check alone. After a failure the tries find where
  full size goes on, and Simple is rendered at full size only when a full-size check fails again.
  Photos 7 of the 31 and 2 and 10 of the 12 end one step lower. How this loop tells an inherited
  fault from an added one without the full-size Simple render is not settled here. Photo 1 of the
  12 ends with a fault that Simple already has, and loops 1 and 3 are priced without the full-size
  Simple render that shows it: about 10 s.
- *Loop 4* renders Simple at full size after the first failure, as today, so inherited faults are
  told apart as today.
- A fit made for a try could be used again for the full-size render at the same strength: both
  read the analysis picture. That brings loop 1 to −26 and −22 %, loop 2 to −2 and +2 %, and
  loop 3 to −20 and −19 %.
- This feature makes a try cheaper against a full-size render: its change takes about 2 s off
  every Auto render and off every Auto try (the prototype, on the sheet). With 2 s taken off both,
  in today's loop too, loop 1 is at −24 and −21 %, loop 2 at +7 and +9 % and loop 3 at −19 and
  −20 %.

## Design

**The loop stays as it is.** `pipeline.py::_retry_auto_faults` is not touched, and neither are
`quality.py`, `quality.toml`, the ops or the stage order. Everything this spec was asked to settle
for a new loop therefore stays as it is today:

- *The picture an attempt is judged on.* Every attempt is rendered at full size and judged on that
  render brought down to the analysis size, against the original at that size.
- *Simple's baseline for `added_faults`.* The full-size Simple render that the loop makes after
  the first failure, brought down the same way. The first render is judged without a baseline, and
  again against Simple once it exists.
- *Kept across attempts (`_retry_inputs`).* The decoded picture and the analysis picture, the
  segmenter's masks, the rules' decision, Simple's picture for the check and the last check's
  inputs. Nothing is added (see the decisions).
- *Observers.* Stage and step observers stay silent during the attempts, and the accepted attempt
  is rendered once more for them. A replay that fails other checks than the accepted attempt still
  raises. Plan, region and geometry events reach their observers once, for the accepted attempt.
- *The app's preview,* where `image=` is already small: the same loop on the small picture.
- *A requested strength of 0.* The first render is the Simple render. Judged against itself it
  adds no fault, so there is one render and no retry.
- *Only inherited faults.* The requested strength stands, in three renders.
- *A photo that fails at every strength.* It ends on Simple, in seven renders.
- *`safety_attempts` and the notes.* As today.

**The fit measures only what its goal names.** `style_target.features(rgb, mask, keys)` is told
which measures its caller wants. It then calls `reference_features(rgb, mask)`, which computes
twelve measures whatever was asked: three percentiles and the spread of luma, saturation, the Lab
chroma, warmth and tint, local detail, and three measures inside hue masks for greens and blues.
Auto's goal names two of the twelve, `p50` and `chroma`, in each of its three tables. The other
ten are computed on every call and read by nobody. The change:

- `reference_features(rgb01, mask=None, keys=None)`. With `keys=None` it returns what it returns
  today: the twelve measures, the same values, in the same order. With `keys`, any collection of
  names (`fit` passes a dict's keys), it returns the measures of the twelve that `keys` names, in
  that same order, and does no work that only the others need:

  | Work | Done for |
  |---|---|
  | luma and the sampled pixels | every call |
  | `_pixsat` | `sat`, `green_sat`, `blue_sat` |
  | `rgb_to_lab` | `chroma`, `warmth`, `tint` |
  | the differences between neighbours | `detail` |
  | `_hue_masks` | `green_sat`, `green_lum`, `blue_sat` |

  A name that is not one of the twelve is ignored.
- Each measure keeps the expression it has today, on the same arrays in the same order: one `if`
  per measure around the line that computes it. Nothing is rearranged. An equal formula can differ
  in its last bit, and the last bit can move a step of the fit's search.
- `style_target.features` passes its `keys` on as the third argument. Nothing else in it changes:
  `p99`, `interquartile` and the two split warmths are computed as today.

Who reads the result: `fit` asks with the keys of its goal table and reads goal measures only
(`goals`, `_loss`, `_rows`, the notes). `compose.goal_moves` asks with the keys of the region's
table and reads the one feature its move names, which is in that table. Every other caller passes
no keys and gets every measure as today: the reference matcher in `edit/reference.py`,
`scripts/pair_goals.py`, `scripts/style_target.py` and the tests.

What reaches the change: a style with a goal table, which today is Auto on a scene with a goal.
`natural_portrait` names a goal whose only table is `meta`, so `style_target.load` gives it none
and its photos never reach the fit. Simple and the default run never call `features`,
because without a goal or at strength 0 `fit` and `goal_moves` return before they measure. A run
with `--reference` calls `reference_features` without keys.

A prototype in a scratch copy of the tree, timed on the 12-photo sheet as the before run was:

| | Before | Prototype |
|---|---:|---:|
| Auto folder, s | 799 | 701 |
| Planning passes, s | 88 | 68 |
| First renders, s | 188 | 165 |
| Later Auto renders (28), s | 420 | 364 |
| Later Simple renders (9), which the change does not reach, s | 69 | 71 |

All 12 exports are byte-identical, the sidecars are equal apart from timings, and every photo has
the same attempts. Clocked part by part on three of the 31, `reference_features` falls from 3.4 to
1.2 s in every planning pass and every Auto render. On made-up frames the measures of the
prototype equal those of the frozen tree bit for bit, for 176 combinations of keys, mask and
frame, and with no keys in the same order. The prototype's diff is beside the timing JSON.

No config key: nothing here is a tuning value.

**The first aim moves.** The plan's first aim was an Auto folder in at most twice the time of the
Simple folder. No loop reaches it: with no later render at all the Auto folder would still take
2.9 and 2.8 times the Simple folder. F65's own aim is what it can deliver exactly: Auto / Simple
falls on both sets with every export byte-identical. The prototype brings the sheet from 7.2 to
about 6.4. Twice Simple stays the aim of the phase, and the measurement says what it takes:

1. *Fewer pull-backs (F66).* The later renders are 56 and 61 % of an Auto folder, and 26 of the 43
   photos are pulled back, 22 of them to 25 % or lower.
2. *The loop, planned again after F66.* F66 changes how often and how far a photo is pulled back,
   so a faster loop is planned on its result, not on today's ladder. Two candidates stand here.
   Loop 3 of the table: about 13 % of an Auto folder for 3 of the 43 photos one step lower, if
   the owner lifts the rule for photos that are pulled back anyway. And a search at full size that
   starts in the middle of the ladder: one render less for a photo that ends at 25 % or lower, one
   more for a photo that ends at 75 or 50 %. On today's photos that saves 10 of the 102 renders
   and 8 of the 49. It also takes a failure at one strength to mean a failure at every higher one.
   It is priced from the counts alone and was not run.
3. *One analysis per photo.* The planning pass repeats the decode, the analysis and the fit of the
   first render: 11 % of an Auto folder.
4. *The fit.* After this feature it is still about a quarter of an Auto render.

## Files

`src/autoedit/edit/reference.py`, `src/autoedit/edit/style_target.py`,
`tests/test_style_target.py`, `tests/test_quality_pixels.py`, `CHANGELOG.md`,
`docs/FEATURE_PLAN.md` and this spec. No protected area changes: the loop in `pipeline.py`, the
stage order, `quality.py`, `quality.toml` and the ops are not touched.

## Tasks

| Task | Tier | What | Proof |
|---|---|---|---|
| T1 | Builder (Sonnet, medium) | `reference_features(..., keys)`, `features` passes its keys on, the measures test | `PYTHONPATH=src python3 -m pytest -q tests/test_style_target.py tests/test_reference_regions.py tests/test_compose.py tests/test_scene.py tests/test_local_styles.py` |
| T2 | Session | The render counts in ticket 21's tests, from the table below | `PYTHONPATH=src python3 -m pytest -q tests/test_quality_pixels.py` |
| T3 | Session | The measures against the frozen tree, the stub runs before and after, the timing run after on both sets with the before run's harness (`SIDE=after SRC=src`), the exports and sidecars compared, both suites, the tone report, the tables and the result | "Done when" |
| T4 | Checker (Opus, high) | The diff against this spec, read-only | Findings as `file:line` |

T1 and T2 touch different files. T2 is a handful of asserts with the numbers given here, so the
session makes them inline.

**The measures test (T1),** in `tests/test_style_target.py`. On a made-up frame with values below
0 and above 1, for the whole frame and inside a mask, and for these key sets: each measure of
`CONTROLS` alone, the three key sets of Auto's goal (frame, sky, land) and all of `CONTROLS`.

- `features(rgb, mask, keys)` equals `features(rgb, mask)` on those keys, bit for bit, and holds
  none of the twelve that it was not asked for.
- `reference_features(rgb, mask, keys)` equals the named part of `reference_features(rgb, mask)`.
- `reference_features(rgb, mask)` lists its twelve measures in today's order: `p10`, `p50`, `p90`,
  `lstd`, `sat`, `chroma`, `warmth`, `tint`, `detail`, `green_sat`, `green_lum`, `blue_sat`.

The test fails on the tree before the change.

**The render counts (T2).** `tests/test_quality_pixels.py` already counts `apply_image` calls
through `_run`, and asserts the count in one case. Every case gets its count:

| Case, as the fake check answers | Ends at | Calls of `apply_image` |
|---|---|---:|
| Nothing fails (a new test, `_FakeAssess()` with an empty table) | 100 %, no `safety_attempts` | 1 |
| Only faults that Simple already has (asserted today) | the requested strength | 3: the first render, Simple, the requested strength again |
| Auto adds a fault at 100 % only | 75 % | 3: the first render, Simple, 75 % |
| Simple fails a check and Auto fails it again at 100 % | 75 % | 3 |
| Every strength adds a fault | Simple | 7: the first render, Simple, 75, 50, 25 and 12.5 %, Simple |
| Any of the runs above that passes `on_stage` | the same | one more: the accepted attempt again for the observer |

These counts pass on the tree as it is. They are today's.

## Done when

- The measures test passes, and fails on the tree before the change.
- Ticket 21's tests count the full-size renders in every case of the table, before and after.
- The measures of the tree equal those of the frozen copy at `09600b0` bit for bit, on made-up
  frames, with and without a mask, for every key set of the test and with no keys. The check that
  the prototype passed is beside the timing JSON.
- The stub run (`autoedit run ./test-corpus <scratch> --backend stub`) before and after, and the
  same run with `--style auto --auto-unreleased`, which reaches the fit on one of the two photos:
  images byte-identical, sidecars equal apart from timings.
- On the 31 development daylight photos and the 12-photo sheet, the exports of the timing run
  after the build are byte-identical to those of the before run, under Simple and under Auto, and
  the sidecars are equal apart from timings. So every photo ends at the strength it ends at today,
  after the same attempts, and none ends with a failure in `fault_check`.
- The timing tables stand in this spec with their after columns, and Auto / Simple is lower than
  before on both sets.
- Both suites green: `PYTHONPATH=src python3 tests/run_all.py` and
  `PYTHONPATH=src .venv/bin/python tests/run_all.py`.
- The tone report on the default run is at 0 and 0:
  `PYTHONPATH=src python scripts/tone_report.py curated-dolomites-summer-2026/selected_raw --render --fail-on-regression`.
- `python3 scripts/check_public_repo.py` passes.

## Owner

Nothing blocks the build.

One rule of the plan is the owner's to lift, and it is not lifted here: no photo may end at a
lower strength than today because the two pictures disagree. Lifted for the photos that are
pulled back anyway, it allows loop 3: about 13 % of an Auto folder, with 3 of the 43 photos one
step lower. The question comes back with the loop, after F66.

## Decisions taken without the owner

| Decision | Chosen | Reverse it by |
|---|---|---|
| The plan's loop | Not built. Under the plan's rule it is slower than today's, and without the rule 6 of the 43 photos end lower | Lift the rule and plan the loop as a feature of its own after F66. Its tries, their seconds and the eight photos are in the private timing folder |
| What is built in its place | The fit measures only what its goal names: exact, about an eighth of an Auto folder | Call `reference_features` without `keys` in `features` |
| The first aim | Moved from "at most twice Simple" to "Auto / Simple falls on both sets with every export byte-identical". Twice Simple stays the aim of the phase | Put it back as F65's own aim. It then waits for F66 and for the planning pass |
| The statistics of the original, per attempt | Computed again on every attempt, as today. Keeping them would save about one second per later attempt, 3 to 6 % of the photo time. That is a change inside the loop, which is treated as a protected area, for a small gain | Keep the two results of `stats.compute` on the analysis picture in `_retry_inputs` |
| The region alphas, per attempt | Built again on every attempt, as today: about 6 % of a later render. Keeping them means one full-size array per region held across attempts | Keep them in `_retry_inputs`, with the memory measured first |
| Two renders the loop repeats (found by the Checker) | Made as today. A photo that fails at every strength renders Simple twice, after the first failure and at the end of the ladder: 2 of the 43. A photo with only inherited faults renders its first render twice: none of the 43. Keeping the first copy would save those renders exactly, but it holds one more full-size picture through the ladder, and the loop frees each attempt's picture before the next | Keep Simple's picture, result and recorded events in the loop, and return them when the ladder ends on Simple |
| The render counts in ticket 21's tests | Asserted, though the loop does not change. The plan asks for them, and they make the next change to the loop visible | Remove the asserts |
| The tone report | Run, as the plan asks, though a default run does not reach the changed code | Leave it out, as F63 did |
| One timing run per folder | Not repeated. The machine was in use, and the Simple columns show the noise | Run each folder three times on an idle machine and take the median |

## The photos, one by one

A photo's Auto seconds are its planning pass and its renders. "Ends at" is the share of the
photo's full strength. One photo of the sheet has the broader landscape scene, whose full strength
is 60 % of the request. "The tries alone" is the strength the tries would choose. Where it is
higher than today's, a full-size render fails there and the photo still ends where it ends today.
The after columns are the timing run of the built tree (T3).

*The 31 development daylight photos*

| Photo | Megapixels | Simple, s | Auto, s | Full-size renders | Ends at | The tries alone | After: Simple, s | After: Auto, s | After: full-size renders | After: ends at |
|---:|---:|---:|---:|---:|---|---|---:|---:|---:|---|
| 1 | 39 | 13.9 | 95.1 | 4 | 50 % | 75 % | 15.6 | 86.6 | 4 | 50 % |
| 2 | 14 | 5.0 | 14.7 | 1 | 100 % | the same | 5.3 | 12.3 | 1 | 100 % |
| 3 | 9 | 4.4 | 56.0 | 5 | 25 % | the same | 4.7 | 49.6 | 5 | 25 % |
| 4 | 20 | 7.7 | 71.9 | 5 | 25 % | the same | 9.2 | 61.4 | 5 | 25 % |
| 5 | 6 | 3.1 | 29.8 | 4 | 50 % | the same | 3.5 | 24.1 | 4 | 50 % |
| 6 | 16 | 4.9 | 16.2 | 1 | 100 % | the same | 5.3 | 13.3 | 1 | 100 % |
| 7 | 16 | 6.3 | 70.6 | 5 | 25 % | 12.5 % | 7.2 | 57.7 | 5 | 25 % |
| 8 | 26 | 7.1 | 67.1 | 5 | 25 % | the same | 7.7 | 55.4 | 5 | 25 % |
| 9 | 22 | 7.6 | 59.3 | 4 | 50 % | the same | 8.4 | 48.9 | 4 | 50 % |
| 10 | 22 | 8.2 | 88.5 | 5 | 25 % | the same | 8.8 | 63.2 | 5 | 25 % |
| 11 | 22 | 6.4 | 88.0 | 5 | 25 % | the same | 6.9 | 60.2 | 5 | 25 % |
| 12 | 22 | 7.6 | 84.8 | 5 | 25 % | the same | 8.5 | 59.3 | 5 | 25 % |
| 13 | 22 | 7.9 | 98.3 | 5 | 25 % | the same | 8.2 | 69.5 | 5 | 25 % |
| 14 | 22 | 8.0 | 116.7 | 6 | 12.5 % | the same | 8.3 | 82.2 | 6 | 12.5 % |
| 15 | 22 | 7.6 | 22.8 | 1 | 100 % | the same | 8.9 | 15.6 | 1 | 100 % |
| 16 | 12 | 4.2 | 20.8 | 1 | 100 % | 75 % | 4.7 | 13.3 | 1 | 100 % |
| 17 | 9 | 3.5 | 16.3 | 1 | 100 % | the same | 3.8 | 11.1 | 1 | 100 % |
| 18 | 16 | 5.0 | 18.9 | 1 | 100 % | the same | 5.2 | 13.2 | 1 | 100 % |
| 19 | 5 | 2.9 | 21.4 | 1 | 100 % | the same | 3.0 | 13.9 | 1 | 100 % |
| 20 | 46 | 13.9 | 32.7 | 1 | 100 % | the same | 14.9 | 23.7 | 1 | 100 % |
| 21 | 20 | 7.1 | 21.8 | 1 | 100 % | the same | 7.4 | 14.9 | 1 | 100 % |
| 22 | 26 | 17.1 | 116.0 | 5 | 25 % | the same | 17.5 | 83.6 | 5 | 25 % |
| 23 | 13 | 5.5 | 27.9 | 1 | 100 % | the same | 5.6 | 19.3 | 1 | 100 % |
| 24 | 20 | 6.4 | 20.3 | 1 | 100 % | the same | 6.8 | 14.3 | 1 | 100 % |
| 25 | 20 | 5.9 | 77.9 | 5 | 25 % | the same | 6.1 | 52.1 | 5 | 25 % |
| 26 | 24 | 7.4 | 23.3 | 1 | 100 % | 50 % | 7.8 | 16.3 | 1 | 100 % |
| 27 | 17 | 6.5 | 95.9 | 5 | 25 % | the same | 6.8 | 66.6 | 5 | 25 % |
| 28 | 16 | 5.1 | 23.0 | 1 | 100 % | the same | 5.2 | 16.1 | 1 | 100 % |
| 29 | 24 | 8.0 | 83.9 | 5 | 25 % | the same | 8.4 | 60.7 | 5 | 25 % |
| 30 | 24 | 7.5 | 142.7 | 7 | Simple | the same | 7.9 | 100.4 | 7 | Simple |
| 31 | 46 | 11.7 | 85.0 | 4 | 50 % | the same | 12.2 | 62.3 | 4 | 50 % |

*The 12-photo sheet*

| Photo | Megapixels | Simple, s | Auto, s | Full-size renders | Ends at | The tries alone | After: Simple, s | After: Auto, s | After: full-size renders | After: ends at |
|---:|---:|---:|---:|---:|---|---|---:|---:|---:|---|
| 1 | 22 | 10.7 | 117.6 | 6 | 12.5 % | the same | 8.4 | 83.9 | 6 | 12.5 % |
| 2 | 22 | 9.7 | 96.9 | 6 | 12.5 % | Simple | 7.8 | 67.9 | 6 | 12.5 % |
| 3 | 22 | 11.0 | 34.7 | 1 | 100 % | 75 % | 8.3 | 22.9 | 1 | 100 % |
| 4 | 22 | 9.8 | 115.5 | 7 | Simple | the same | 7.3 | 78.2 | 7 | Simple |
| 5 | 22 | 10.1 | 26.3 | 1 | 100 % | the same | 7.8 | 17.1 | 1 | 100 % |
| 6 | 22 | 10.1 | 27.9 | 1 | 100 % | the same | 7.9 | 17.7 | 1 | 100 % |
| 7 | 6 | 2.7 | 52.9 | 5 | 25 % | the same | 2.0 | 28.8 | 5 | 25 % |
| 8 | 10 | 5.7 | 70.9 | 5 | 25 % | the same | 4.3 | 37.4 | 5 | 25 % |
| 9 | 10 | 3.7 | 12.2 | 1 | 100 % | the same | 2.8 | 7.5 | 1 | 100 % |
| 10 | 12 | 4.6 | 74.9 | 5 | 25 % | 12.5 % | 3.4 | 35.7 | 5 | 25 % |
| 11 | 13 | 6.1 | 70.8 | 6 | 12.5 % | 25 % | 4.5 | 47.8 | 6 | 12.5 % |
| 12 | 10 | 4.0 | 75.8 | 5 | 25 % | the same | 3.1 | 39.0 | 5 | 25 % |

## Result

Built on 2026-12-02. The session applied the Planner's prototype (T1) and the render counts (T2),
made the checks of T3, and a Checker (Opus, high) reviewed the diff (T4).

- **Exact.** The tree's measures equal those of the frozen copy at `09600b0` bit for bit: 176
  keyed calls on made-up frames, with and without masks, and every measure without keys, in the
  same order. On the 31 and the 12, all 86 exports of the timing run after the build are
  byte-identical to the run before, under Simple and under Auto, and the sidecars are equal apart
  from timings. Every photo ends at the strength it ends at today, after the same attempts, with
  the same 102 and 49 full-size renders, and none ends with a failure in `fault_check`. The stub
  runs are byte-identical too, under the default style and under Auto, which reaches the fit on
  the neutral photo.
- **Faster.** An Auto folder took 1,402 s instead of 1,871 on the 31 (−25 %), and 501 s instead
  of 799 on the 12 (−37 %). Auto / Simple fell from 6.6 to 4.6 and from 7.2 to 5.9. The runs are
  noisy: the Simple folders, which the change does not reach, took 7 % longer on the 31 and 23 %
  less on the 12. Take out the drift of all the work the change does not reach (the Simple folder
  and Auto's Simple renders), and the work it does reach (Auto's renders above strength 0 and the
  planning passes) fell by about a quarter on the 31 and a sixth on the 12. A call of `features`
  for Auto's two goal measures on a 1,536-pixel frame takes 110 ms instead of 381.
- **Tests.** The measures test fails on the tree before the change and passes after. It also
  checks the order of the measures returned with keys, which the Checker found untested. Ticket
  21's tests count the full-size renders in every case of the table, and pass on the frozen tree
  and on the built one. Both suites green: 1,462 passed and 4 skipped on the system Python (the
  four need `tifffile`), 1,466 passed on `.venv`.
- **Tone report** on the default run, which does not reach the change: 0 dark photos made darker,
  0 pushed into clipping, 110 of 110 photos.
- **The Checker** found nothing blocking. Acted on: the Goal now says why no loop keeps the rule
  with fewer full-size renders than today's, `natural_portrait` is no longer named as reaching the
  change, and a decision row covers the two renders the loop repeats. F66's plan expected its
  tries on the analysis picture to be cheap after F65; it now says what F65 measured.
- **For the next frozen-tree check.** pytest's `pythonpath = ["src"]` in `pyproject.toml` comes
  ahead of `PYTHONPATH`, and `tests/test_style_target.py` loads `scripts/style_target.py`, which
  puts `src` first on the path. A frozen tree is tested with `-o pythonpath=<tree>`, or by
  importing `autoedit` from it before the test module loads.
