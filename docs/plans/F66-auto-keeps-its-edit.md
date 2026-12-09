# F66. Auto keeps the rest of its edit when one part fails a check

Status: done (2026-12-03), measured first: the fit holds what is white in the original, and no
remedy for flat areas is built. The blind panel keeps the hold (4 of 12 photos against 6, see
"Result"). Size S (the plan had M). Phase 13 of [FEATURE_PLAN.md](../FEATURE_PLAN.md).

## Goal

A photo that fails Auto's fault check is pulled back as a whole: one factor scales every control
of the frame and of every region. Ticket 31 added two checks that fail for one part of the edit
only: a white of the original made grey (`dulled_white`) and a flat area made uneven
(`flat_area_made_uneven`). On the 97 development photos the loop pulls 61 back. The white check is
among the faults on 27 of them, the flat-area check on 34. The plan named a remedy for each, to be
measured before it is kept. Both were measured. One is kept.

**Whites: kept.** Auto's fit takes no white of the original down. A step of any control that
would take such a pixel under 0.98 in any channel is refused, as a step that clips is, and the
other controls go on. On the 97, at analysis size:

- 46 photos are pulled back where 61 were, and the white check is among the faults on 5 where it
  was on 27.
- The median distance from Simple rises from 2.32 to 2.71, and 46 photos are at 3 or more where
  36 were.
- 26 photos end at a higher strength and one at a lower. No photo ends with a failure in
  `fault_check` or with a new review mark against Simple.

At full size, on the 31 development daylight photos: 14 pulled back where 18 were, a median of
2.57 where it was 2.30, and 78 full-size renders where there were 102, so the Auto folder takes
1,144 s where it took 1,402. Whether the photos also read better is for a fresh blind panel (T4).
Ticket 31's second panel named a clear greyed or tinted white on 6 of the 12 photos of its sheet
that this change reaches.

**Flat areas: measured, not built.** Both of the plan's options were prototyped.

- *The regions go back to Simple for one try.* Twenty photos keep their strength number and no
  more of their edit: the median distance is 2.29 against today's 2.32, and 12 photos end nearer
  to Simple than the pull-back leaves them. On these photos the regions' moves are most of the
  edit.
- *The outline is trimmed where it crosses a flat area.* It does keep more of the edit: 54 pulled
  back, a median of 2.47, and with the white hold 36 and 3.44. It is left out for what the
  pictures show. The trim removes the part of the fault that the check counts, the step across
  open sky, and leaves the part it cannot count, the step between sky patches behind branches.
  The loop then stops pulling such a photo back. On the panel's photo 01 the bright patch round
  the tree crown is still there at 100 %, where today's render ends at 50 % and the panel named a
  clear halo.

So for a flat area the whole-edit factors stay the only answer, until the check can see the part
it misses (owner step O1).

The retry loop, `quality.py` and `quality.toml` are not touched, and no check is loosened. One
key in `auto.toml`, `white_hold`, sets the level and turns the hold off.

## The measurement

**How.** Two ways, as ticket 31 measured.

*The replay.* Each of the 97 development photos goes through `Pipeline.process_one` with its
analysis picture (long edge 1,536) as the picture the edit is applied to. The pipeline's own retry
loop runs on it, from a frozen copy of the tree, with the cached masks, so there is no SAM 3 pass.
A photo takes about 20 s. Every render the loop makes is kept with what the fault check said. A
photo stands alone in the replay: it has no shoot. The distance is the release tool's
(`scripts/auto_release.py::visible_distance`) against the Simple render of the same replay.
The prototype tree with the new key at 0 gives today's result on all 97: the same strengths,
attempts, controls and distances.

*At full size.* `autoedit run` on the 31 development daylight photos and on the 12-photo sheet,
under Simple and under `--style auto --auto-unreleased`, with F65's harness: one render worker,
warm mask caches, no profile, a frozen copy of the tree. "Before" is F65's after run. Its 31 Auto
exports are byte-identical to the renders that ticket 31's second panel judged. A folder run has
what the replay lacks: the full-size picture and the shoot, which pulls a photo's controls halfway
to the median of its neighbours' fits.

The 31 are the photos of ticket 30's panel, numbered 01 to 31 as there. The 66 are the other
development labels. "The 35" are the photos with white on more than 0.02 % of the frame, the set
ticket 31 counted; 11 of them are among the 31. "Pulled back" means that the photo ends below the
strength of its first render. The harness, the tree copies, the kept renders and the scripts
behind every number are in `out-webloop/f62/f66/` (private). Nothing in `src/`, `tests/`,
`scripts/` or the configs was changed in the checkout, and no held-back picture was opened: every
photo here is a development photo.

**Today.** The replay:

| | The 97 | The 31 | The 66 | The 35 with white |
|---|---:|---:|---:|---:|
| Pulled back | 61 | 21 | 40 | 31 |
| The white check among the faults | 27 | 10 | 17 | 27 |
| The flat-area check among the faults | 34 | 12 | 22 | 12 |
| End on Simple | 4 | 1 | 3 | 2 |
| Median distance from Simple | 2.32 | 2.45 | 2.32 | 2.03 |
| At 3 or more | 36 | 9 | 27 | 7 |
| Renders | 349 | 115 | 234 | 172 |

Of the 97 first renders 36 pass. The others fail, by check: the flat area 32, the white 26, the
mask boundary 26, highlight texture 17, a light source 15, the halo at the sky edge 5, another 3.
At full size (F65's after run) 18 of the 31 are pulled back, 10 with the white check among the
faults and 9 with the flat-area check; the median is 2.30, with 10 photos at 3 or more. On the
12-photo sheet 8 are pulled back, the median is 2.86, and 6 are at 3 or more.

### Whites

**Which controls take a white down.** The plan named `whites`: the goal's brightest percentile
reads a clipped sky as 1.0, above its range, and the fit pulls `whites` down. The fit's record
(F63) shows more at work. Under the hold, 85 rows of the record say that a control stopped for a
white, on 25 photos: exposure 26 times, `whites` 25, vibrance 18, the curve 9 and the colour grade
of the highlights 7; in the frame's table on 25 photos, in the sky's on 14, in the land's on 4.
Vibrance and the grade do not grey a white. They tint it, by lowering one channel.

**The forms that were tried,** all for Auto alone and all in `edit/style_target.py`, on the 97:

| Form | Pulled back | White among the faults | Median | At 3 or more | Renders | End higher / lower | Failures left, new review marks |
|---|---:|---:|---:|---:|---:|---|---|
| Today | 61 | 27 | 2.32 | 36 | 349 | – | 0, 0 |
| The measure of the brightest tones leaves out what is clipped (the plan's first option) | 59 | 24 | 2.45 | 39 | 338 | 5 / 1 | 0, **1** |
| The fit holds the luma of a white at 0.95 | 52 | 8 | 2.68 | 46 | 290 | 24 / 2 | 0, 0 |
| The fit holds the darkest channel of a white at 0.95 | 54 | 8 | 2.71 | 47 | 292 | 25 / 3 | 0, 0 |
| **The fit holds the darkest channel of a white at 0.98** | **46** | **5** | **2.71** | **46** | **267** | **26 / 1** | **0, 0** |

- The changed measure moves little. The goal's percentile is one of several reasons for the fit
  to lower a white, and a goal that no longer sees the clipped sky still asks for a darker frame.
  It also ends one photo with a new review mark, which the plan's rule does not allow.
- A hold on luma lets the colour grade through. On photo 10 the pink clouds that the first panel
  named come back, with the highlights' grade at +40. The darkest channel stops a tint as well as
  a grey.
- The level, on the 35 photos with white, darkest channel:

| Level | Pulled back | White among the faults | Highlight texture among the faults | Median | At 3 or more | Renders | End higher / lower |
|---|---:|---:|---:|---:|---:|---:|---|
| No hold | 31 | 27 | 16 | 2.03 | 7 | 172 | – |
| 0.90 | 26 | 11 | 13 | 2.57 | 15 | 127 | 23 / 2 |
| 0.95 | 24 | 8 | 12 | 3.17 | 18 | 114 | 25 / 2 |
| 0.97 | 16 | 6 | 6 | 2.74 | 17 | 89 | 26 / 0 |
| **0.98** | **16** | **5** | **6** | **3.17** | **18** | **89** | **26 / 0** |
| 1.00 | 16 | 5 | 7 | 3.16 | 19 | 85 | 27 / 0 |

  At 0.90 and 0.95 the white check is still among the faults on 11 and 8 photos, and the
  highlight-texture check on about twice as many as from 0.97 up. From 0.97 up the counts hardly
  move. 0.98 is taken because it is the level at which the white check counts a pixel as white
  (`highlight_level`): what the check calls white stays what the check calls white.

**The hold, on every set.** The replay, today against the hold at 0.98:

| | The 97 | The 31 | The 66 | The 35 with white |
|---|---|---|---|---|
| Pulled back | 61 → 46 | 21 → 15 | 40 → 31 | 31 → 16 |
| The white check among the faults | 27 → 5 | 10 → 0 | 17 → 5 | 27 → 5 |
| The flat-area check among the faults | 34 → 32 | 12 → 13 | 22 → 19 | 12 → 10 |
| End on Simple | 4 → 3 | 1 → 1 | 3 → 2 | 2 → 1 |
| Median distance from Simple | 2.32 → 2.71 | 2.45 → 2.54 | 2.32 → 2.91 | 2.03 → 3.17 |
| At 3 or more | 36 → 46 | 9 → 13 | 27 → 33 | 7 → 18 |
| Renders | 349 → 267 | 115 → 85 | 234 → 182 | 172 → 89 |
| End higher / lower | 26 / 1 | 9 / 0 | 17 / 1 | 26 / 0 |
| Further from Simple / nearer | 20 / 12 | 8 / 3 | 12 / 9 | 20 / 11 |
| Failures left in `fault_check`, new review marks | 0, 0 | 0, 0 | 0, 0 | 0, 0 |

Every photo that ends higher is one of the 35. A photo can end at the same or a higher strength
and still nearer to Simple: the steps that greyed its white were distance too, and they are gone.

**What happens to the whites.** On the 35, the mean luma of the pixels that are white in the
original, in the accepted render against the Simple render: darker by more than 0.02 on 25 photos
today and on 2 under the hold; by more than 0.05 on 3 and on 1. The same on the full-size exports
of the 11 photos with white among the 31: darker by more than 0.02 on 8 before and on 1 after,
photo 14, which is lighter there than before (0.939 against 0.931, Simple 0.974).

**What the hold does not reach.**

- *The shaped moves.* The sky gradient (`auto_sky_grad`, up to −0.9 EV from the top of the sky)
  and the vignette are sized from the goal after the fit, and they darken by exposure. The five
  photos that still fail the white check on their first render all carry the gradient, and
  without it none of the 35 fails that check. On three photos the whites end darker than today,
  by 0.015 to 0.03 in mean luma, because the photo now ends at a higher strength and the gradient
  with it (photo 14 in the replay: 0.949 to 0.917; at full size, with the shoot's pull, the same
  photo ends lighter than before). A hold on the gradient was priced by leaving
  it out on the 35: 12 pulled back where the hold alone has 16, but a median of 2.24 where it has
  3.17, 15 photos at 3 or more where it has 18, and one photo lower. The gradient is most of the
  edit where it fires: photo 14 falls from 3.28 to 0.44. So the gradient stays as it is, the loop
  pulls the five back as before, and what the gradient should do over a white is a question for
  the goal (owner step O3).
- *A photo whose Simple edit already fails the white check.* The loop counts only what Auto adds
  (ticket 21), so a white that Simple has dulled is not held against Auto. None of the 97 is such
  a photo in the replay, and no sidecar of the 31 at full size lists the check as inherited.
  Photo 1 of the sheet is such a photo: 96 % of its sky is clipped, and Simple's own highlight
  recovery takes the sky's mean luma from 0.99 to 0.91. Before, the photo ended at 12.5 % for a
  mask boundary and a flat area, with the sky at 0.81. Under the hold the fit leaves the sky
  alone, those two checks pass, and the photo ends at 100 % with the full gradient: the sky at
  0.77, greyer than Simple's and than before, and a light rim along the ridge (one reader who
  knew the sides).
- *A white the search's sample misses, or overcounts.* The search reads the picture through a
  sample of 160 pixels on the long edge, where 0.02 % of the frame is three pixels. A small white
  can fall between them. The check on the whole picture then finds it and scales the whole table
  back to a half, a quarter, an eighth or nothing, as it does for a clipped lamp. The record says
  `scaled_back`: 42 rows on 18 photos under the hold, where today has 13 rows on 6. The frame's
  table is scaled back on 13 photos where it was on 3, and on 8 of them nothing of it is left,
  where that was so on 1. A search that saw these whites would presumably keep more of such an
  edit; that was not measured. The photos still keep more than today: of the 14 that are newly
  scaled back, 9 end higher and none lower, and their median distance is 3.18 where it was 2.32.
  The other way round happens once: a panorama's sample is 29 pixels high, so one white pixel in
  it is over the budget, the hold stops the frame's exposure for a white of 0.012 % of the frame,
  and the photo ends at 25 % where today it ends at 50 %. It is the one photo of the 97 that ends
  lower.
- *The shoot.* A folder run pulls every photo halfway to the median of its neighbours' fits,
  after the fit. The pull is not held. It also passes the hold on to photos that have no white:
  photo 15 ended at 100 % because its neighbours' fits, which pulled their whites and curves
  down, tamed its own. With the neighbours held, the median is nearer its own fit (the curve at
  32 where it was 6, `whites` at +5 where it was −12), its first render fails the mask boundary
  and the flat area, and it ends at 12.5 %. It is the one photo of the 31 that ends lower.
- *What is bright but not white.* A pixel under 0.98 in the original is not held. Highlights
  lowered that were not white stay ticket 30's O1.
- *A strength above 100 %.* The search fits the destination at 100 %, and the slider goes past it.
  The check on the whole picture then holds the white: on a made-up frame the fit ends
  `scaled_back` at 125 and 150 %, with the white above the level.
- *The F6 highlight hold,* which raises a greyed white back after the edit, is not a way round
  any of this. Ticket 23 tried it: it restores only neutral white, a sun comes out as a cut-out
  disk in its darkened glow, and the boundary check fails.

### Flat areas

**Where the runs break.** On the 32 first renders that fail the flat-area check, the broken runs
have their two ends in the land and the sky (12,606 runs), both in the sky (10,905), in a mountain
and the sky (1,347) and in unclaimed pixels and the sky (1,147). It is the sky's outline, and
mostly where the land region, which is every pixel no other region claimed, takes in sky: between
branches, above a tree line, in haze over a slope.

**Option 1: the regions go back to Simple for one try.** When the first render fails the
flat-area check, the loop renders once more with the frame at its strength and the regions at
Simple's settings. If that passes, the photo keeps it; if not, the whole-edit factors follow. Two
forms were run: every region goes back, or only the regions within a run's length of the broken
runs (the plan's "that move alone").

| | Pulled back | Median | At 3 or more | Renders | End higher / lower | Further from Simple / nearer |
|---|---:|---:|---:|---:|---|---|
| Today, the 97 | 61 | 2.32 | 36 | 349 | – | – |
| Every region goes back, the 97 | 41 | 2.29 | 36 | 331 | 20 / 0 | 8 / 12 |
| Today, the 41 photos the flat-area prototypes were run on | 39 | 2.11 | 11 | 195 | – | – |
| Only the regions near the broken runs, the same 41 | 19 | 2.11 | 12 | 177 | 20 / 0 | 11 / 9 |

Twenty photos keep their strength number, and the edit they keep is no larger. The regions
whose moves break the runs are the sky and the land, and on these photos their moves are most of
the edit. A pull-back to a half leaves half of those moves. The try leaves none of them, whether
every region goes back or only the ones at the broken runs. The option also changes the retry
loop and costs a render on every photo where the try fails. It keeps no more of the edit, so it
is not built.

**Option 2: the outline is trimmed before the fit.** In `landscape_regions`, unclaimed pixels
that flat runs join to the sky go to the sky and not to the land. The runs are the fault check's
own: as long, at the same sampling, flat by the same tolerance, so an edge of the picture stops
the join. The outline's feather is carried as far again onto what stopped it. In the replay:

| | Pulled back | First renders that fail the flat-area check | Median | At 3 or more | Renders | End higher / lower |
|---|---:|---:|---:|---:|---:|---|
| Today | 61 | 32 | 2.32 | 36 | 349 | – |
| The trim without the carried feather | 57 | 24 | 2.48 | 41 | 328 | 12 / 0 |
| The trim | 54 | 16 | 2.47 | 44 | 319 | 16 / 7 |
| The trim and the white hold | 36 | 14 | 3.44 | 56 | 228 | 42 / 6 |

No form leaves a failure in `fault_check` or a new review mark. The seven photos that end lower
under the trim read a few hundredths either side of the mask-boundary limit of 0.25, or fail
highlight texture. At full size the trim alone moves little: on the 31, 16 pulled back where 18
were, a median of 2.28 against 2.30, and 2 photos on Simple where 1 was.

By the plan's score this is the option that keeps more of the edit, and with the white hold it
gives the largest numbers of this spec. It is left out for two reasons, and they are one fault
seen twice.

*The pictures* (one reader who knew the sides, on the kept renders of the replay):

- Photo 01, under the trim at 100 %: the bright patch round the tree crown is still there,
  smaller and softer. The sky between the branches stays land, and the land is lifted by 1.56 EV
  against the sky's 0.58. Today's render ends at 50 %, and the second panel named a clear halo on
  it.
- Photo 05, at 75 %: the big blotches in the open sky are gone. Pale patches at the twigs remain.
- Photo 22: fog on a slope is darkened as land (−0.56 EV) beside a white cloud, the same with
  and without the trim.
- Photo 28: the halo over the tree line is gone. The photo then ends at 100 %, dark and blue,
  at a distance of 15.97 where it was 3.08. That is the goal's doing, not a mask's.

*A measure the check does not have.* The check counts runs that are flat from end to end. Bare
branches against the sky have none, so an outline through them is not judged. A private measure
counts a pair of pixels one run apart when the two ends are alike in the original, whatever lies
between, and calls it broken when the edit moves the ends more than `flat_run_rise` apart.

| Accepted renders of the 97: broken like-ended pairs, per 10,000 | Today | Hold | Trim | Both |
|---|---:|---:|---:|---:|
| Photos over 0.3, the limit the flat-area check sets for its own count of flat runs | 24 | 29 | 32 | 38 |
| Photos over 1.0 | 10 | 12 | 15 | 19 |
| Sum over the 97 | 44.8 | 50.2 | 60.0 | 65.3 |

Of the 16 first renders that fail the flat-area check today and pass it under the trim, 10 still
read over 1.0 on this measure and 5 over 2.0. Photo 01 reads 1.74 where it ends today, at 50 %,
and 5.05 where it ends under the trim, at 100 %; the check's own measure falls from 1.22 to 0.01
on its first render. So the trim takes away the runs the check can count and leaves the pairs it
cannot, and the loop stops pulling the photo back. For a photo with a lattice in front of the sky
that is a loosened check in effect, though no limit changes.

The measure is a screen and not a check. On the 30 photos of the second panel's sheet it reads
over 0.5 on 10, and the panel named a halo or blotch on 6 of them (4 clear); it reads 0.5 or
under on 20, and the panel named one on 4 (2 clear). A guard built on it ("no like pairs left
across the trimmed outline") would trip on every photo: the pairs across the outline fall by 30
to 90 % under the trim and never to the limit. A join that hops through the lattice runs on into
texture.

The white hold alone also lets photos end higher, and the same measure rises with them: 12
photos over 1.0 where today has 10. Among the photos the panel will see, it rises on 07 (0.80 to
2.51), 09 (1.09 to 3.56), 11 (0.03 to 0.59) and 30 (0.0 to 7.18: the replay ends it at 12.5 %
today and at 100 % under the hold; at full size it ends at 50 %). One reader who knew the sides
sees a light rim along the peak on photo 09 at 75 %, fainter in today's render at 50 %. That is
why T4 counts halos and blotches too, and not the whites alone.

### At full size

Before is F65's after run. After is the run of the prototype tree, made the same way. Every photo
is listed under "The photos, one by one".

| | The 31, before | The 31, after | The 12, before | The 12, after |
|---|---:|---:|---:|---:|
| Pulled back | 18 | 14 | 8 | 6 |
| The white check among the faults | 10 | 1 | 4 | 0 |
| The flat-area check among the faults | 9 | 12 | 5 | 5 |
| End on Simple | 1 | 0 | 1 | 0 |
| At the requested strength | 13 | 17 | 4 | 6 |
| Median distance from Simple | 2.30 | 2.57 | 2.86 | 4.71 |
| At 3 or more | 10 | 12 | 6 | 8 |
| End higher / lower | – | 9 / 1 | – | 4 / 0 |
| Exports that differ from before | – | 13 | – | 6 |
| Failures left in `fault_check`, new review marks | 0, 0 | 0, 0 | 0, 0 | 0, 0 |
| Full-size renders | 102 | 78 | 49 | 37 |
| Full-size renders per photo: median (max) | 4 (7) | 1 (6) | 5 (7) | 3 (6) |
| Auto folder, s | 1,402 | 1,144 | 501 | 365 |
| Seconds per photo: median (max) | 49.6 (100.4) | 23.3 (85.2) | 36.5 (83.9) | 24.9 (67.8) |
| Planning passes: count, s | 30, 162 | 30, 166 | 12, 51 | 12, 47 |
| First renders, s | 383 | 389 | 119 | 114 |
| The loop's later renders: count, s | 71, 779 | 47, 518 | 37, 306 | 25, 180 |
| Simple folder, s | 302 | 284 | 85 | 85 |
| Auto folder / Simple folder | 4.6 | 4.0 | 5.9 | 4.3 |

- Nine of the 31 end higher: 07, 09 and 11 at 75 %, 10, 12, 14, 25 and 27 at 100 %, and 30 at
  50 % where it ended on Simple. One ends lower: 15, through the shoot (above).
- The flat-area check is among the faults on 12 of the 31 where it was on 9: new on 04, 07, 11
  and 15, and gone on 14. With the whites held it is the check a photo meets next. 07 and 11
  ended at 25 % and now end at 75 %, where this check stops them. 04 still ends at 25 %. 15 is
  the photo the shoot moved.
- Several photos end at the same or a higher strength and nearer to Simple: 03 (1.43 to 0.73 at
  25 %), 04 (1.82 to 0.88 at 25 %), 14 (2.16 to 1.54, now at 100 %), 27 (2.32 to 1.76, now at
  100 %). What the fit no longer does to the whites was most of their distance.
- One reader who knew the sides looked at 04, 07, 09, 11, 14 and 27 at full size, and at 10, 12,
  25 and 30 in the replay: the whites and the light sources stay white and neutral. What else the
  goal does is still there and clearer at the higher strength: the blue-grey rock and valley of
  09, darker land.
- The sheet: photo 1 from 12.5 to 100 % (above), photo 4 from Simple to 100 %, photo 8 from 25
  to 50 %, photo 10 from 25 to 75 %. Photo 7 stays at 25 % and ends nearer to Simple (4.41 to
  1.40). Photo 11's export differs and its distance does not (1.78). The median rises from 2.86
  to 4.71.

### Cost

The hold adds no render and no pass. It is one more test beside the clipping test: once per step
of the search, on the sample, and at most four times per table on the whole analysis picture. One
call takes 0.02 ms on the sample when the picture has no white and 0.12 ms when white covers 2 %
of it; on the whole analysis picture 1.7 ms and 10 ms. The clipping test beside it takes 0.4 ms
and 35 to 42 ms.

What changes the time of a folder is the renders the loop no longer makes: 24 of 102 full-size
renders on the 31 and 12 of 49 on the sheet. The Auto folder of the 31 took 1,144 s where it took
1,402, and the sheet's 365 s where it took 501: 4.0 and 4.3 times the Simple folder, where they
were 4.6 and 5.9. The median photo takes 23.3 s on the 31 where it took 49.6, and 24.9 s on the
sheet where it took 36.5: on the 31 it now needs one full-size render where it needed four. The
planning passes and the first renders cost what they did (166 and 389 s on the 31 against 162 and
383; 47 and 114 s on the sheet against 51 and 119), so the hold itself does not show in the
seconds. One timing run per folder, with other work on the machine: the seconds are rough, the
counts of renders are exact.

A photo can also take longer with as many renders as before. When the frame's table is held or
scaled back, a region can take a move it did not have, and a full-size render with one more
region's move costs 1 to 3 s more. Photos 03 and 04 keep their five renders and take 8.5 and
6.0 s longer.

## Design

**The rule.** `style_target.whites_ok(source, start, candidate, cfg, hold, mask)` answers whether
a candidate picture keeps the whites of the original:

- A pixel is white when its luma in the original is over `highlight_level` (0.98, from
  `quality.toml`), the level at which the white check counts it. A region's fit looks only at
  the whites inside its own mask.
- Its floor is `hold`, or its darkest channel in `start` when Simple had already taken it lower.
  `start` is the picture before this fit: Simple's settings for the table and, for a region, the
  frame's fitted table on top. So a white that Simple lowered may stay where Simple left it, and
  goes no lower.
- The pixel has fallen when its darkest channel in the candidate is under its floor. The darkest
  channel holds a tint as well as a grey.
- The candidate passes when no more pixels have fallen than `dulled_white_share` (0.02 %) of the
  frame, the share at which the white check fails. Both limits are read from the check's own
  configuration, which the fit already receives for the clipping test. Nothing in `quality.toml`
  changes.

**Where it is asked.** In `style_target.fit`, in the two places where `clipping_ok` is asked, and
with the same consequence:

- *In the search,* on the sample, for every step. A step that fails is refused, so the control
  goes only as far as the white allows. The other controls of the table go on. The record (F63)
  gives the measure the reason `white`, an eighth reason beside `clipping`.
  `scripts/auto_release.py why` takes its columns from `REASONS` and shows it without a change.
- *On the whole analysis picture,* after the search. A table that fails is tried at a half, a
  quarter and an eighth and then dropped, and the record says `scaled_back`, as it does today for
  a clipped lamp the sample missed.

**Who gets it.** The pipeline passes `white_hold` from `auto.toml` to the frame's fit and to
every region's fit when Auto is at work on the photo (`auto_active`). A style that is fitted to a
target and is not Auto passes nothing, and `fit` defaults to 0: no hold, no change. Simple and
an unreleased scene without the preview option never reach the fit, and at 0 % the fit returns
before its first step.

**The loop stays as it is.** `_retry_auto_faults`, `quality.added_faults`, `quality.py` and
`quality.toml` are not touched, and the stage order is the same. The hold works before the first
render. The loop then sees a first render that fails less often, and does with it what it does
today. Ticket 21's tests, which count the full-size renders for every answer of the fake check,
pass unchanged and need no new case: no path of the loop is new. The whole-edit factors stay the
answer to every failure, the white check included. `added_faults` goes on judging Auto's render
against Simple's. The hold follows the same line: a white that Simple has already lowered is not
Auto's to restore, so its floor is where Simple left it.

**The key.** `[auto] white_hold = 0.98` in `auto.toml`. 0 turns the hold off, and the tree then
gives today's result on all 97 photos. `load_auto` requires the key as a number from 0 to 1, as
it requires the two keys beside it. An `auto.toml` of the user's own that predates the key is
refused with a message that names it.

**What changes in a sidecar.** `audit.auto.measures` may carry the reason `white`. Every sidecar's
`audit.config_digest` changes, the default run's too, because `auto.toml` is one of the files it
hashes. Nothing else changes in a default run.

**What it costs to be wrong.** If the panel does not bear the hold out, `white_hold = 0.0` is a
one-line change of a value, and no test names the packaged level.

## The diff

It applies to the tree as it is with `git apply` (the prototype patch is
`out-webloop/f62/f66/f66.patch`, private; the blocks below are that patch). Four long lines were
wrapped after the measurements were taken. The parsed program of every file is the same as in
the tree that was measured.

`src/autoedit/configs/auto.toml`

```diff
--- a/src/autoedit/configs/auto.toml
+++ b/src/autoedit/configs/auto.toml
@@ -2,6 +2,10 @@
 [auto]
 fallback_strength = 0.6
 shoot_pull = 0.5
+# F66. What the fault check counts as white in the original (luma above highlight_level in
+# quality.toml) is not taken under this level by the fit, in any channel: a step that would is
+# refused, as a step that clips is. 0 turns the hold off.
+white_hold = 0.98
 
 # Frames of one folder taken close together share their light. A frame that says daylight only by
 # default (no sky in the picture, or a clipped one) takes mist or sunset when the frames around it
```

`src/autoedit/edit/style_target.py`

```diff
--- a/src/autoedit/edit/style_target.py
+++ b/src/autoedit/edit/style_target.py
@@ -24,10 +24,11 @@
 #                or the measure was at its aim when its turn came
 #   limit        its control ran to, or stood at, the end of its travel, or the region forbids it
 #   clipping     the next step clipped more pixels than the budget allows
+#   white        the next step took a white of the original under the white hold (F66)
 #   crossed      another control had carried it past its aim, and its own control did not bring it back
 #   no_gain      a further step of its control brought the measures as a whole no nearer their aims
 #   scaled_back  its control moved, and the check on the whole picture kept less of the plan, or none
-REASONS = ("inside", "reached", "limit", "clipping", "crossed", "no_gain", "scaled_back")
+REASONS = ("inside", "reached", "limit", "clipping", "white", "crossed", "no_gain", "scaled_back")
 
 
 def features(rgb, mask=None, keys=None):
@@ -115,6 +116,23 @@
     return True
 
 
+def whites_ok(source, start, candidate, cfg, hold, mask=None):
+    """What is white in the original stays white (F66), neither greyed nor tinted: of the pixels
+    the white check counts (luma over `highlight_level` in the original), at most its share of
+    the picture (`dulled_white_share`) may have a channel under `hold`, or further under it than
+    `start`, the picture before this fit, has. `hold` 0 is no hold."""
+    if not hold:
+        return True
+    white = luma(source) > cfg["highlight_level"]
+    if mask is not None:
+        white &= mask
+    if not white.any():
+        return True
+    floor = np.minimum(hold, start[white].min(axis=-1))
+    fallen = candidate[white].min(axis=-1) < floor - 1e-4
+    return np.count_nonzero(fallen) <= cfg["dulled_white_share"] * white.size
+
+
 def _loss(features, goals):
     return sum(abs(features[k] - value) for k, value in goals.items())
 
@@ -193,7 +211,7 @@
 
 
 def fit(source, base, ranges, strength, limits, safety, mask=None, global_after=None, held_regions=(),
-        caps=None, forbidden=(), aim=0.0, auto=False, record=None):
+        caps=None, forbidden=(), aim=0.0, auto=False, record=None, white_hold=0.0):
     """Search the existing edit controls toward the nearest edges. A successful step must
     improve the requested measurements without crossing its target or the clipping budget.
 
@@ -203,6 +221,9 @@
 
     `record`, a list, receives one row per goal measure (`_rows`, with a reason from REASONS).
     It changes nothing the fit returns.
+
+    `white_hold` (Auto, F66) refuses a step that takes a white of the original under that level,
+    as a step that clips is refused (`whites_ok`). 0, the default, is no hold.
     """
     if not ranges or ranges.get("hold") or strength <= 0:
         return base, []
@@ -225,7 +246,8 @@
         return apply_ops(edited, global_after) if global_after else edited
 
     best = dict(base)
-    first = features(render(small, best), sample_mask, ranges.keys())
+    start_small = render(small, best)
+    first = features(start_small, sample_mask, ranges.keys())
     # Fit Auto's unit-strength destination once. The slider follows that direction on
     # either side of 100%, including when the search peaks before the requested target.
     fit_strength = 1.0 if auto else strength
@@ -277,9 +299,13 @@
             rgb = render(small, trial)
             measured = features(rgb, sample_mask, ranges.keys())
             crossed = (measured[key] - goal) * (goal - start) > 0
-            if crossed or not clipping_ok(small, rgb, safety, sample_mask):
-                far = fraction
-                stops[key] = "reached" if crossed else "clipping"   # the nearest refusal is what held it
+            clipped = not crossed and not clipping_ok(small, rgb, safety, sample_mask)
+            # ponytail: the search sees a white only in its 160-pixel sample. A white the sample misses is
+            # held by the check on the whole picture below, which scales this whole table back (the record
+            # says scaled_back). If that costs too much of an edit, test the picture's own white pixels here.
+            if crossed or clipped or not whites_ok(small, start_small, rgb, safety, white_hold, sample_mask):
+                far = fraction      # the nearest refusal is what held it
+                stops[key] = "reached" if crossed else "clipping" if clipped else "white"
             else:
                 near = fraction
                 loss = _loss(measured, goals)
@@ -306,7 +332,8 @@
             hi = min(OP_BOUNDS[key][1], ceiling, limits[key] - frame)
             best[key] = float(np.clip(initial + strength * (best[key] - initial), lo, hi))
     # Sampling can miss lamps and dark edges. Scale the full plan back if necessary.
-    original = features(render(source, base), mask, ranges.keys())
+    start_full = render(source, base)
+    original = features(start_full, mask, ranges.keys())
     full_goals = {k: original[k] + strength * (_aimed(original[k], *ranges[k], aim) - original[k]) for k in goals}
     for factor in (1, .5, .25, .125):
         candidate = {k: base.get(k, 0) + factor * (value - base.get(k, 0)) for k, value in best.items()}
@@ -319,7 +346,8 @@
                 candidate[key] = float(np.clip(candidate[key], max(OP_BOUNDS[key][0], -cap, -limits[key] - frame),
                                                 min(OP_BOUNDS[key][1], cap, limits[key] - frame)))
         rgb = render(source, candidate)
-        if not clipping_ok(source, rgb, safety, mask):
+        if (not clipping_ok(source, rgb, safety, mask)
+                or not whites_ok(source, start_full, rgb, safety, white_hold, mask)):
             continue
         measured = features(rgb, mask, ranges.keys())
         if not auto and any((measured[k] - goal) * np.sign(goal - original[k]) > 1e-5
```

`src/autoedit/pipeline.py`

```diff
--- a/src/autoedit/pipeline.py
+++ b/src/autoedit/pipeline.py
@@ -760,9 +760,10 @@
             base_global = global_settings.copy()
             base_regions = {k: dict(v) for k, v in region_settings.items()}
             rows = [] if auto_active else None
+            whites = {"white_hold": self.auto_cfg["auto"]["white_hold"]} if auto_active else {}
             global_settings, moves = style_target.fit(proxy.rgb, global_settings,
                 target.get("global", {}), strength, limits, safety, held_regions=held_regions,
-                aim=style.aim, auto=auto_active, record=rows)
+                aim=style.aim, auto=auto_active, record=rows, **whites)
             measures += [{"region": "global", "table": "global", **row} for row in rows or ()]
             if moves:
                 style_notes.append(f"{style.label}, frame: " + ", ".join(moves))
@@ -787,7 +788,7 @@
                 fitted, changes = style_target.fit(proxy.rgb, current, ranges, strength, limits, safety,
                                                    mask=region.mask, global_after=global_settings,
                                                    caps=rails.max_ops, forbidden=rails.forbidden_ops, aim=style.aim,
-                                                   auto=auto_active, record=rows)
+                                                   auto=auto_active, record=rows, **whites)
                 table = region.name if region.name in target else "sky" if region.name == "cloud" else "land"
                 measures += [{"region": region.name, "table": table, **row} for row in rows or ()]
                 if changes:
```

`src/autoedit/styles.py`

```diff
--- a/src/autoedit/styles.py
+++ b/src/autoedit/styles.py
@@ -116,8 +116,8 @@
     from .scene import LANDSCAPES
     with open(path, "rb") as fh:
         cfg = tomllib.load(fh)
-    for key in ("fallback_strength", "shoot_pull"):
-        _number(cfg["auto"][key], 0, 1, key)
+    for key in ("fallback_strength", "shoot_pull", "white_hold"):
+        _number(cfg["auto"].get(key), 0, 1, key)     # an older file without the key says which one
     shoot = cfg.get("shoot")
     if not isinstance(shoot, dict):
         raise ValueError("auto: the [shoot] table is missing")
```

`tests/test_auto_release.py`

```diff
--- a/tests/test_auto_release.py
+++ b/tests/test_auto_release.py
@@ -211,8 +211,8 @@
     assert text.splitlines()[0] == "3 photos with a recorded fit, by scene: {'daylight': 3}"
     # Shares of the way: 100 % and 20 % for the frame, 40 % and 0 % for the sky. The frame's inside
     # measure had its control moved, to hold it against another control's move.
-    assert "| global p50 | 3 | 1 | 1 | 2 / 0 | 1 | 1 | 0 | 1 | 0 | 0 | 0 | 60 % |" in text
-    assert "| sky chroma | 2 | 0 | 0 | 1 / 1 | 0 | 0 | 1 | 0 | 0 | 1 | 0 | 20 % |" in text
+    assert "| global p50 | 3 | 1 | 1 | 2 / 0 | 1 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 60 % |" in text
+    assert "| sky chroma | 2 | 0 | 0 | 1 / 1 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 0 | 20 % |" in text
     assert "secret" not in text
     run = subprocess.run([sys.executable, "-I", str(Path(release.__file__)), "why", str(tmp_path)],
                          capture_output=True, text=True)
```

`tests/test_scene.py`

```diff
--- a/tests/test_scene.py
+++ b/tests/test_scene.py
@@ -171,6 +171,19 @@
             load_auto(str(bad), style)
 
 
+def test_load_auto_refuses_a_bad_or_missing_white_hold(tmp_path):
+    from autoedit.styles import load_auto
+    style = Pipeline.build(RunConfig(style="auto", backend="stub")).styles["auto"]
+    import re
+    text = open(config_path("auto.toml")).read()
+    for new in ("white_hold = 1.5", "white_hold = true", ""):     # out of range; no number; an older file without the key
+        bad = tmp_path / "bad.toml"
+        bad.write_text(re.sub(r"(?m)^white_hold = .*$", new, text, count=1))
+        assert "white_hold = 0" not in bad.read_text()
+        with pytest.raises(ValueError, match="white_hold"):
+            load_auto(str(bad), style)
+
+
 def _synthetic():
     # Smooth moderately underexposed scene, with enough highlight/headroom and a coloured sky.
     lum = np.linspace(.11, .42, 120, dtype=np.float32)[None, :]
```

`tests/test_style_target.py`

```diff
--- a/tests/test_style_target.py
+++ b/tests/test_style_target.py
@@ -194,11 +194,14 @@
     wide = np.concatenate([_noisy(.30, (60, 60)), _noisy(.60, (60, 20))], axis=1)
     lamps = _noisy(.25, (320, 320))
     lamps[1::2, 1::2] = .95         # bright pixels between the ones the search's sample reads
+    cloud = _noisy(.45)
+    cloud[:20] = 1.0                # a clipped sky
     return [
         ("inside", _noisy(.30), {"p50": [.2, .6]}, {"exposure": 1.5}, {}, "p50"),
         ("reached", _noisy(.30), {"p50": [.4, .5]}, {"exposure": 1.5}, {}, "p50"),
         ("limit", _noisy(.30), {"p50": [.4, .5]}, {"exposure": .05}, {}, "p50"),
         ("clipping", clip, {"p50": [.6, .7]}, {"exposure": 1.5}, {}, "p50"),
+        ("white", cloud, {"p99": [.6, .7]}, {"whites": 80}, {"white_hold": .95}, "p99"),
         ("crossed", strip, {"p50": [.4, .5], "p10": [.11, .12]}, {"exposure": 1.5, "shadows_ev": 1},
          {"forbidden": ("shadows_ev",)}, "p10"),
         ("no_gain", wide, {"p50": [.4, .5], "p90": [.3, .32]}, {"exposure": 1.5, "highlights": 50}, {}, "p50"),
@@ -299,8 +302,44 @@
     assert {row["reason"] for row in measures} <= set(REASONS)
     assert "measures" not in audit(style="auto")["auto"]           # an unreleased scene gives Simple
     assert "auto" not in audit(style="standard")
+
+
+def test_an_auto_photo_holds_its_whites_and_the_key_turns_the_hold_off(tmp_path):
+    """F66, through the pipeline: `white_hold` of auto.toml reaches the frame's fit and the
+    regions' fits, and 0 leaves no trace of the hold in the sidecar."""
+    import re
+    import numpy as np
+    from unittest.mock import Mock
+    from autoedit.contract import RunConfig, config_path
+    from autoedit.imageio import Image
+    from autoedit.pipeline import Pipeline
+    from autoedit.segment.base import RegionMask
+    rng = np.random.default_rng(5)
+    rgb = np.clip(rng.normal(.3, .04, (96, 128, 3)), 0, 1).astype(np.float32)        # textured land
+    rgb[:40] = np.float32([.55, .62, .78]) + rng.normal(0, .002, (40, 128, 3))        # a blue sky
+    rgb[4:16, 20:60] = 1.0                                                           # a white cloud
+    sky = np.indices(rgb.shape[:2])[0] < 40
+    text = open(config_path("auto.toml")).read()
+
+    def run(hold):
+        file = tmp_path / "auto.toml"       # whatever level the packaged file holds
+        file.write_text(re.sub(r"(?m)^white_hold = .*$", f"white_hold = {hold}", text, count=1))
+        assert f"white_hold = {hold}" in file.read_text()
+        pipe = Pipeline.build(RunConfig(backend="stub", scene="daylight", style="auto", auto_unreleased=True,
+                                        auto_path=str(file)))
+        pipe.segmenter = Mock()
+        pipe.segmenter.segment.return_value = [RegionMask("sky", sky, .9)]
+        auto = pipe.process_one("scene.jpg", image=Image(rgb), do_apply=False)[1].audit["auto"]
+        return auto["fit"], {(row["region"], row["reason"]) for row in auto["measures"]}
 
+    fit, reasons = run(0.98)
+    assert ("global", "white") in reasons and ("sky", "white") in reasons
+    assert fit["global"]["whites"] == 0 and fit["sky"]["exposure"] == 0
+    fit, reasons = run(0.0)
+    assert "white" not in {reason for _, reason in reasons}
+    assert fit["global"]["whites"] < -10 and fit["sky"]["exposure"] < 0        # the cloud would be greyed
 
+
 def test_the_fit_measures_only_what_is_asked_and_reads_the_same():
     """F65: `features` and `reference_features` compute only the measures named in `keys`, each
     bit for bit as when every measure is computed, and the twelve keep their order without keys."""
@@ -329,3 +368,68 @@
             named = {k: whole[k] for k in twelve if k in keys}
             keyed = reference_features(rgb, region, keys)
             assert keyed == named and list(keyed) == list(named)   # and in the same order
+
+
+# F66: what is white in the original stays white in Auto's fit.
+
+def test_a_white_of_the_original_holds_the_fit():
+    import numpy as np
+    from autoedit.edit import style_target as fitting
+    from autoedit.edit.ops import apply_ops
+    from autoedit.quality import load_quality_config
+    quality = load_quality_config()
+    cloud = _noisy(.45)
+    cloud[:20] = 1.0                # a clipped sky: the brightest percentile reads 1.0
+    def fit(ranges, limits, hold=.95, **options):
+        return fitting.fit(cloud, {}, ranges, 1.0, limits, quality, auto=True, white_hold=hold, **options)[0]
+    # Without the hold the fit greys the sky to its goal, far under the white check's level.
+    assert apply_ops(cloud, fit({"p99": [.6, .7]}, {"whites": 80}, hold=0.0))[:20].max() < quality["light_dull_level"]
+    # With it every control stops where the white would fall under the hold: whites, exposure,
+    # and a colour grade, whose tint lowers one channel only.
+    for ranges, limits in (({"p99": [.6, .7]}, {"whites": 80}), ({"p50": [.2, .3]}, {"exposure": 2.0}),
+                           ({"highlight_warmth": [.2, .3]}, {"grade_highlights_temp": 180})):
+        held = fit(ranges, limits)
+        assert held and held != fit(ranges, limits, hold=0.0)
+        assert apply_ops(cloud, held)[:20].min() >= .95 - 1e-4
+    assert fit({"p99": [.6, .7]}, {"whites": 80}) == {"whites": -10.0}
+    # A region's fit is held by the whites inside its own mask.
+    rows = np.arange(60)[:, None] + np.zeros((1, 80), int)
+    land, sky = (fit({"p50": [.2, .3]}, {"exposure": 2.0}, mask=mask) for mask in (rows >= 30, rows < 30))
+    assert land["exposure"] < -1.0 and -0.2 < sky["exposure"] < 0
+    # A white that Simple already lowered may stay where Simple left it, and go no lower.
+    lowered = fitting.fit(cloud, {"whites": -30.0}, {"p99": [.6, .7]}, 1.0, {"whites": 80}, quality, auto=True,
+                          white_hold=.95)[0]
+    assert lowered == {"whites": -30.0}
+    # Whites between the pixels the search reads: the whole picture has the last word.
+    lamps = _noisy(.45, (320, 320))
+    lamps[1::2, 1::2] = 1.0
+    record = []
+    scaled, _ = fitting.fit(lamps, {}, {"p50": [.2, .3]}, 1.0, {"exposure": 2.0}, quality, auto=True, white_hold=.95,
+                            record=record)
+    assert record[0]["reason"] == "scaled_back" and apply_ops(lamps, scaled)[1::2, 1::2].min() >= .95 - 1e-4
+
+
+def test_a_frame_without_a_clipped_pixel_fits_as_it_did_before_the_hold():
+    """The golden: these settings are what the fit gave before F66, on both interpreters."""
+    import numpy as np
+    from autoedit.edit import style_target as fitting
+    from autoedit.quality import load_quality_config
+    quality = load_quality_config()
+    down = np.linspace(0, 1, 96, dtype=np.float32)[:, None, None]
+    frame = np.clip(.72 - .5 * down + np.random.default_rng(7).normal(0, .04, (96, 128, 3)), 0, .97).astype(np.float32)
+    frame[..., 2] *= .92
+    assert frame.max() < quality["highlight_level"]
+    ranges = {"p50": [.36, .42], "p99": [.62, .70], "interquartile": [.30, .36], "chroma": [.10, .20],
+              "highlight_warmth": [.02, .08]}
+    limits = {"exposure": 2.0, "whites": 80, "curve": 60, "vibrance": 45, "grade_highlights_temp": 180}
+    sky = np.arange(96)[:, None] + np.zeros((1, 128), int) < 40
+    def same(got, want):        # key by key: the stand-in for pytest.approx in run_all.py takes plain numbers
+        return got.keys() == want.keys() and all(got[k] == pytest.approx(v, abs=1e-9) for k, v in want.items())
+
+    for hold in (0.0, .98):
+        whole, _ = fitting.fit(frame, {}, ranges, 1.0, limits, quality, auto=True, white_hold=hold)
+        assert same(whole, {"exposure": -0.25, "whites": 79.6875, "curve": 30.0, "vibrance": 13.359375,
+                            "grade_highlights_temp": -18.984375})
+        part, _ = fitting.fit(frame, {}, {"p50": [.45, .55], "chroma": [.12, .2]}, 1.0, limits, quality,
+                              mask=sky, global_after=whole, auto=True, white_hold=hold)
+        assert same(part, {"exposure": -0.150390625, "vibrance": 18.292236328125})
```

**The tests,** four new and two changed:

- `test_a_white_of_the_original_holds_the_fit` (new, `tests/test_style_target.py`). On a made-up
  frame with a clipped sky: without the hold the fit greys the sky under the white check's level.
  With it, `whites`, exposure and the highlights' colour grade each stop where the white would
  fall under the hold, and each still moves. A region's fit is held by the whites inside its own
  mask and by no others. A white that Simple had already lowered stays where Simple left it.
  Whites that lie between the pixels the search reads are held by the check on the whole picture
  (`scaled_back`).
- `test_a_frame_without_a_clipped_pixel_fits_as_it_did_before_the_hold` (new, the plan's golden).
  A frame and a sky region without a pixel over `highlight_level`: the fit returns the settings it
  returned before this feature, with the hold off and with it on. The numbers were taken from the
  unchanged tree on both interpreters.
- `test_an_auto_photo_holds_its_whites_and_the_key_turns_the_hold_off` (new). Through
  `Pipeline.process_one` with a temporary `auto.toml`: at 0.98 the frame's and the sky's fits
  carry the reason `white` and leave the cloud alone; at 0 the sidecar shows no `white` and the
  fit greys the cloud. It reads the packaged file and replaces the level, so a later change of
  the packaged level does not touch it.
- `test_load_auto_refuses_a_bad_or_missing_white_hold` (new, `tests/test_scene.py`): 1.5, `true`
  and a missing key are each refused by name.
- `_one_frame_per_reason` gets its eighth frame, so the existing test that every reason of
  `REASONS` occurs covers `white`.
- `tests/test_auto_release.py`: the two literal rows of the `why` table gain the new column.

With the change the three files give 55 passed, 51 before. The patched test files on the
unchanged source give 6 failed and 49 passed: the four new tests and the two changed ones.

## Files

`src/autoedit/edit/style_target.py`, `src/autoedit/pipeline.py` (the two calls of the fit; no
stage moves), `src/autoedit/styles.py`, `src/autoedit/configs/auto.toml`,
`tests/test_style_target.py`, `tests/test_scene.py`, `tests/test_auto_release.py`, `CHANGELOG.md`,
`docs/plans/F62-auto.md`, `docs/FEATURE_PLAN.md` and this spec. No protected area changes:
`quality.py`, `quality.toml`, the ops, the gates, the stage order and the retry loop are not
touched.

## Tasks

Tiers as in [AGENT_ROUTING.md](../AGENT_ROUTING.md). Every brief carries the standing rules: no
commit, stash, reset or branch switch; no download or install; no absolute local path, no personal
detail and no photo file name in a file that gets committed.

| Task | Tier | What | Proof |
|---|---|---|---|
| T0 | Session | Before the first edit: `git apply --check out-webloop/f62/f66/f66.patch`, and the four stub runs of "Done when" into scratch folders (the before side of T2) | The check is silent; four folders with two exports each |
| T1 | Builder (Sonnet, medium), or the session inline, since every edit is written out | The patch as it is (`git apply out-webloop/f62/f66/f66.patch`), then the two texts of "The docs" below, word for word. Files: the seven of the patch, `CHANGELOG.md`, `docs/plans/F62-auto.md`. No other file, and no design choice | `PYTHONPATH=src python3 -m pytest -q tests/test_style_target.py tests/test_scene.py tests/test_auto_release.py`: 55 passed |
| T2 | Session | Both suites, the stub runs again and compared, the replay of the 97 with the built tree (as built, and with the key at 0), the full-size runs of both sets, the tone report, the public-repo check | "Done when" |
| T3 | Checker (Opus, high) | The diff against this spec and the invariants of `CLAUDE.md`, read-only. In particular: `whites_ok` is asked wherever `clipping_ok` is; only Auto passes the level; with the level at 0 the fit is today's; no protected area is touched | Findings as `file:line` |
| T4 | Checker (Opus, high), a fresh agent told nothing of this feature, of ticket 31 or of the earlier panels | The blind fault panel of ticket 29's step 6 on the 31 renders of T2's full-size Auto run, as ticket 31's T4 ran it | `verdicts.json` in the sheet's folder |
| T5 | Session | Read T4 by "The blind panel". A close count goes to a second fresh panel; a dropped hold is one value for a Tweaker (`white_hold = 0.98` to `0.0` in `src/autoedit/configs/auto.toml`). Then the result at the end of this spec, the F66 row and entry in `FEATURE_PLAN.md`, and the commit block | The rule's outcome under "Result" |

**The docs (T1).**

`CHANGELOG.md`, a new section above F65's:

```markdown
## [Unreleased] — Auto keeps what is white (F66)

- Auto's fit takes no white of the original down. A step of any control that would take a pixel
  the white check counts as white (luma over 0.98 in the original) under `[auto] white_hold`
  (0.98) in any channel is refused, as a step that clips is, and the other controls go on. The
  fit's record has an eighth reason for it, `white`. 0 turns the hold off. An `auto.toml` of your
  own needs the new key; the error names it.
- Measured on the 97 development photos at analysis size: 46 are pulled back where 61 were, the
  white check is among the faults on 5 where it was on 27, and the median distance from Simple
  rises from 2.32 to 2.71. At full size on the 31 development daylight photos: 14 pulled back
  where 18 were, and 78 full-size renders where there were 102.
- Not built: a remedy for `flat_area_made_uneven`. Returning the regions to Simple keeps the
  strength and no more of the edit. Trimming the sky's outline keeps more of it and leaves the
  part of the fault that the check cannot count. The spec has the numbers.
- Simple, Auto at 0 % and an unreleased scene are byte-identical. The retry loop and the checks
  are untouched. Every sidecar's `config_digest` changes, because `auto.toml` has a new key.
```

`docs/plans/F62-auto.md`, a new bullet after the bullet "**Checks under Auto.**":

```markdown
- **Whites stay white (F66).** Auto's fit takes no white of the original down: a step that would
  take a pixel the white check counts as white under `[auto] white_hold` (first value 0.98) in
  any channel is refused, as a step that clips is. The shaped light moves and the shoot's pull
  are not held; the white check still answers for them.
```

**The commands of T2.** The replay and the full-size runs use the Planner's private scripts, which
read the built tree through `--src src` and the argument `.`:

```
.venv/bin/python -I out-webloop/f62/f66/h66.py built --src src
python3 -I out-webloop/f62/f66/eq66.py built holdw
.venv/bin/python -I out-webloop/f62/f66/h66.py built0 --src src --auto out-webloop/f62/f66/cfg/auto.hold0.toml
python3 -I out-webloop/f62/f66/eq66.py built0 base
bash out-webloop/f62/f66/full.sh built . dev-simple dev-auto sheet-simple sheet-auto
python3 -I out-webloop/f62/f66/same66.py out-webloop/f62/timing/after/dev-simple out-webloop/f62/f66/full/built/dev-simple
python3 -I out-webloop/f62/f66/same66.py out-webloop/f62/timing/after/sheet-simple out-webloop/f62/f66/full/built/sheet-simple
python3 -I out-webloop/f62/f66/same66.py out-webloop/f62/f66/full/hold/dev-auto out-webloop/f62/f66/full/built/dev-auto
python3 -I out-webloop/f62/f66/same66.py out-webloop/f62/f66/full/hold/sheet-auto out-webloop/f62/f66/full/built/sheet-auto
```

A replay takes about 35 minutes in one process (`--part 0/2` and `--part 1/2` halve it), the
full-size runs about 50 minutes. `full.sh` runs alone, on `.venv/bin/python`, with the mask caches:
its log says "masks N -> N" for every folder when no SAM 3 pass was needed. `auto.hold0.toml` is
the packaged `auto.toml` with `white_hold = 0.0`; if `auto.toml` has changed since, make it again
from the built file.

**Two things the session should know.**

- Under pytest alone, `tests/test_manual_stage.py::test_a_run_of_manual_saves_is_one_undo_step_and_leaves_one_file`
  fails on the unchanged tree as well (3 runs of 3): its filter matches the temporary folder that
  pytest names after the test. `tests/run_all.py` passes it. It is not this feature's.
- A wrapper that starts `tests/run_all.py` from another process (to print which tree it loaded)
  must put `tests/` first on the path. Five test files import a sibling test module, and without
  it they are reported as "cannot be imported".

## Done when

- The first command of T1: 55 passed (51 before the change). On the unchanged source the patched
  test files give 6 failed and 49 passed: the four new tests and the two changed ones.
- Both suites green, with four tests more than today on each:
  `PYTHONPATH=src python3 tests/run_all.py` (1,466 passed and 4 skipped on the Planner's copy) and
  `PYTHONPATH=src .venv/bin/python tests/run_all.py` (1,470 passed). Nobody edits `src/` or
  `tests/` while a suite runs.
- The stub run (`autoedit run ./test-corpus <scratch> --backend stub`) before and after, four
  ways: under the default style, which is Simple; with `--style auto`, an unreleased scene; with
  `--style auto --auto-unreleased --intensity 0`, Auto at 0 %; and with
  `--style auto --auto-unreleased`, which reaches the fit on one of the two photos. The eight
  exports are byte-identical (`cmp`), and the sidecars are equal apart from timings and
  `config_digest`.
- The replay of the built tree equals the Planner's replay of the prototype tree on all 97
  photos (`eq66.py built holdw`), which is the table under "The hold, on every set". With the key
  at 0 it equals today's replay on all 97 (`eq66.py built0 base`).
- At full size, the Simple folders of both sets are byte-identical to F65's after run, with
  sidecars equal apart from timings and `config_digest`: 43 exports. The Auto folders are
  byte-identical to the Planner's run of the prototype tree, which is the table under "At full
  size": 14 of the 31 and 6 of the 12 pulled back, 78 and 37 full-size renders, medians of 2.57
  and 4.71, no failure left in `fault_check`, no new review mark.
- The tone report on the default run is at 0 and 0:
  `PYTHONPATH=src python scripts/tone_report.py curated-dolomites-summer-2026/selected_raw --render --fail-on-regression`.
  A default run does not reach the changed code.
- A Checker has reviewed the diff against this spec, read-only, with findings as `file:line`, each
  fixed or answered.
- T4's panel has looked at the new renders, and its count stands under "Result" with what the
  rule made of it.
- `python3 scripts/check_public_repo.py` passes.
- No git writes: the owner gets a commit block.
- Not part of this feature's "done": any `released = true`, any round on held-back photos.

## The blind panel (T4)

The plan keeps a remedy when "a fresh blind panel names a clear fault of these kinds on fewer of
the photos it acted on" than ticket 31's second panel did, and sends a close count to a second
panel. Settled here, before the panel runs:

- **The sheet.** All 31 photos, from T2's own folders, with ticket 30's tool:
  `.venv/bin/python -I out-webloop/f62/daylight-dev/t30_sheet.py out-webloop/f62/f66/full/built/dev-simple out-webloop/f62/f66/full/built/dev-auto out-webloop/f62/daylight-dev/sheet-4`.
  The panel is not told which photos changed. Each sheet has its own numbers. The second panel's
  sheet had 30 photos, because one photo ended on Simple, and this one has 31. The session reads
  both through their `index.json`. The numbers below are those of ticket 30's sheet.
- **The photos that count.** The photos whose Auto export this change alters and which the
  second panel saw: 03, 04, 07, 09, 10, 11, 12, 13, 14, 15, 25 and 27, twelve in all. Photo 30 is
  altered too, but it ended on Simple, so the second panel saw no Auto render of it: what the
  panel names on it is reported and not counted. The other 18 exports are byte-identical to the
  renders the second panel judged.
- **The kinds.** (a) A white of the picture, that is cloud whites, snow, a highlight, the sun or
  another light, named as greyed, dulled or tinted. A cast named in clouds counts. A cast named
  in the clear sky, on land or rock, or on the picture as a whole does not. (b) A halo, a light
  or dark rim along an outline, a hard mask edge, or a blotch or patch in a flat area. Both kinds
  count, because a photo that ends higher can show more of (b). A phrase is clear unless it
  begins with "mild", as the panels write it.
- **The count.** The number of the twelve photos with at least one clear phrase of kind (a) or
  (b). The second panel's count is 6: a greyed sunburst on 04, greyed cloud whites on 09, 11 and
  12, a pink cast in cloud whites on 10, a greyed sun glow on 25. It named no fault of kind (b)
  on the twelve, mild greyed cloud whites on 14, and nothing on 03, 07, 15 and 27.
- **The rule.** 4 or fewer: the hold is kept. 8 or more: the hold is dropped, with
  `white_hold = 0.0`. 5, 6 or 7 is close: a second fresh panel looks at the same sheet, and the
  hold is kept when the two counts together are 8 or fewer, and dropped otherwise. One photo of
  difference is within what a panel varies from one run to the next; two is taken as a
  difference. Two panels are held to the same two photos: an average of 4 or fewer, as one panel
  is. (The Checker's change, made before any panel ran. The first draft kept the hold on a sum
  under 12, an average of 5.5 against 6, which is inside a panel's own variation.)
- **Reported whatever the count.** What the panel names on photos 15 and 30, and every other kind
  on the twelve (casts, darker land, muddied rock): for the owner and for ticket 30's O1.

**Reading T4.** The Planner expects no clear greyed or tinted white on 04, 09, 10, 11, 12 and 25,
perhaps a mild one on 14, where the gradient is now at full strength. It expects the panel to
name what a higher strength shows: a light rim along the peak on 09, which would count, and casts
and darker land on the nine photos that end higher, which do not. The expected count is 0 to 2.

## Owner

Nothing blocks the build.

| | Step | Proposed |
|---|---|---|
| O1 | Flat areas. No remedy is built: the one that keeps more of the edit leaves the part of the fault the check cannot count. If wanted, a ticket that lets `flat_area_made_uneven` also count two like ends with a lattice between them. That is a stricter check. It will pull more photos back before a trimmed outline wins them back | After T4. The trim's prototype, with its patch, tree, numbers and pictures, stays in the private folder (`out-webloop/f62/f66/trim/`, `final/`, `view/own/`) |
| O2 | Ticket 30's O1, unchanged and more pressing. With the whites held, nine of the 31 end higher, and what is left to name on them is the provisional goal's own: casts, darker land, the blue-grey rock of photo 09 | Wait for T4's list of the other kinds |
| O3 | The sky gradient over a white. It darkens by exposure, so it greys what is white under it. Five of the 97 are still pulled back for it, and photo 1 of the sheet now ends at 100 % with a sky greyer than Simple's | With the daylight goal: an op for the gradient that leaves white alone, or no gradient on a clipped sky. The picture to look at is `out-webloop/f62/f66/view/own/sheet-1-4-7.jpg`: Simple, before and after for photos 1, 4 and 7 of the sheet |
| O4 | Whether a scene is released stays the owner's vote in F62's rounds | – |

## Decisions taken without the owner

| Decision | Chosen | Reverse it by |
|---|---|---|
| Which of the plan's two remedies for whites | The fit holds. The changed measure pulls back 59 where the hold pulls back 46, and ends one photo with a new review mark | The measured prototype of the changed measure is described under "The forms that were tried"; its arm is in the private folder |
| Every control is held, not `whites` alone | The plan said "the fit holds `whites` there". Exposure stops for a white as often as `whites` does, and vibrance and the grade tint it | Ask `whites_ok` only for the `whites` control in the search |
| What is held | The darkest channel of the pixel, so a tint is held as well as a grey | Luma in `whites_ok`; the pink clouds of photo 10 come back |
| The level | 0.98, the level at which the white check counts a pixel as white. From 0.97 up the counts hardly differ | Another value of `white_hold` |
| Flat areas | No remedy built, though the trim scores best by the plan's own numbers | Owner step O1 |
| The shaped moves | Not held. Without the gradient 12 of the 35 are pulled back where the hold alone has 16, but the median falls from 3.17 to 2.24 | Owner step O3 |
| The shoot's pull | Not held: it comes after the fit, and one of the 31 ends lower through it | Test the pulled controls with `whites_ok` in the planning pass, at the price of a render on the analysis picture per photo |
| The search tests the hold on its sample | A white the sample misses is held by the check on the whole picture, which scales the whole table back: 18 photos carry a `scaled_back` row where 6 did. A panorama's small sample overcounts once | Test the picture's own white pixels in the search. A `ponytail:` comment marks the place |
| The key is required | `load_auto` refuses a file without it and names it, as it refuses a file without the `[shoot]` table | `cfg["auto"].get("white_hold", 0.0)` |
| The loop | Not touched, so ticket 21's render counts stand as F65 wrote them | – |
| Photo 15 ends lower and photo 1 of the sheet ends higher with a greyer sky | Accepted and stated. The fault check passes both | `white_hold = 0.0` |
| The panel's rule | The count over twelve photos, both kinds, kept at 4 or fewer, dropped at 8 or more; after a close count, kept when two panels together count 8 or fewer | Another threshold, written here before the panel runs |
| Names | `white_hold`, the reason `white`, `whites_ok` | A rename before the first release of a scene; no sidecar of a released scene holds them yet |
| One timing run per folder | Not repeated, as in F65. Counts of renders, strengths and bytes are exact; seconds are rough | Run each folder three times on an idle machine and take the median |
| The tone report | Run by the session in T2, as the plan asks, though a default run does not reach the changed code. The Planner did not run it: its corpus is not among this feature's development photos | Leave it out, as F63 did |

## The photos, one by one

Before is F65's after run, after is the run of the prototype tree. "Ends at" is the share of the
photo's full strength. "Held" is what the fit's record says where the export differs: the number
of measures that stopped for a white, the number whose table the check on the whole picture
scaled back, or "the shoot" where only the neighbours' fits changed. "Fails on the way" lists the
checks that failed in an attempt of the after run. A check that Simple's render fails too is not
listed: the white check on photo 1 of the sheet, a light source on photo 11. Distances are from
the Simple export.

*The 31 development daylight photos*

| Photo | Before: ends at | Distance | Full-size renders | Auto, s | After: ends at | Distance | Full-size renders | Auto, s | Held | Fails on the way |
|---:|---|---:|---:|---:|---|---:|---:|---:|---|---|
| 1 | 50 % | 2.77 | 4 | 86.6 | 50 % | 2.77 | 4 | 85.2 | – | flat area |
| 2 | 100 % | 4.64 | 1 | 12.3 | 100 % | 4.64 | 1 | 12.4 | – | – |
| 3 | 25 % | 1.43 | 5 | 49.6 | 25 % | 0.73 | 5 | 58.1 | 5 `scaled_back` | highlight texture, flat area |
| 4 | 25 % | 1.82 | 5 | 61.4 | 25 % | 0.88 | 5 | 67.4 | 4 `white` | flat area |
| 5 | 50 % | 0.92 | 4 | 24.1 | 50 % | 0.92 | 4 | 24.1 | – | flat area |
| 6 | 100 % | 4.89 | 1 | 13.3 | 100 % | 4.89 | 1 | 13.3 | – | – |
| 7 | 25 % | 2.34 | 5 | 57.7 | 75 % | 4.08 | 3 | 33.0 | 2 `white` | flat area |
| 8 | 25 % | 1.18 | 5 | 55.4 | 25 % | 1.18 | 5 | 55.6 | – | flat area |
| 9 | 50 % | 3.33 | 4 | 48.9 | 75 % | 4.04 | 3 | 37.0 | 2 `scaled_back` | flat area |
| 10 | 25 % | 1.71 | 5 | 63.2 | 100 % | 3.23 | 1 | 19.0 | 1 `white`, 2 `scaled_back` | – |
| 11 | 25 % | 1.79 | 5 | 60.2 | 75 % | 1.71 | 3 | 40.7 | 2 `white`, 5 `scaled_back` | flat area |
| 12 | 25 % | 1.04 | 5 | 59.3 | 100 % | 2.71 | 1 | 16.1 | 1 `white` | – |
| 13 | 25 % | 4.86 | 5 | 69.5 | 25 % | 4.33 | 5 | 69.4 | the shoot | flat area |
| 14 | 12.5 % | 2.16 | 6 | 82.2 | 100 % | 1.54 | 1 | 23.3 | 5 `scaled_back` | – |
| 15 | 100 % | 2.50 | 1 | 15.6 | 12.5 % | 0.93 | 6 | 69.0 | the shoot | mask boundary, flat area |
| 16 | 100 % | 2.57 | 1 | 13.3 | 100 % | 2.57 | 1 | 13.4 | – | – |
| 17 | 100 % | 8.06 | 1 | 11.1 | 100 % | 8.06 | 1 | 11.2 | – | – |
| 18 | 100 % | 0.91 | 1 | 13.2 | 100 % | 0.91 | 1 | 13.4 | – | – |
| 19 | 100 % | 3.57 | 1 | 13.9 | 100 % | 3.57 | 1 | 14.0 | – | – |
| 20 | 100 % | 3.14 | 1 | 23.7 | 100 % | 3.14 | 1 | 23.6 | – | – |
| 21 | 100 % | 3.10 | 1 | 14.9 | 100 % | 3.10 | 1 | 15.0 | – | – |
| 22 | 25 % | 1.54 | 5 | 83.6 | 25 % | 1.54 | 5 | 83.9 | – | flat area |
| 23 | 100 % | 7.60 | 1 | 19.3 | 100 % | 7.60 | 1 | 19.3 | – | – |
| 24 | 100 % | 1.29 | 1 | 14.3 | 100 % | 1.29 | 1 | 14.3 | – | – |
| 25 | 25 % | 2.30 | 5 | 52.1 | 100 % | 2.10 | 1 | 16.0 | 4 `white`, 2 `scaled_back` | – |
| 26 | 100 % | 2.30 | 1 | 16.3 | 100 % | 2.30 | 1 | 16.2 | – | – |
| 27 | 25 % | 2.32 | 5 | 66.6 | 100 % | 1.76 | 1 | 19.9 | 4 `white`, 1 `scaled_back` | – |
| 28 | 100 % | 15.71 | 1 | 16.1 | 100 % | 15.71 | 1 | 16.1 | – | – |
| 29 | 25 % | 1.59 | 5 | 60.7 | 25 % | 1.59 | 5 | 60.9 | – | mask boundary, flat area |
| 30 | Simple | 0.00 | 7 | 100.4 | 50 % | 2.86 | 4 | 61.3 | 5 `white` | white |
| 31 | 50 % | 1.63 | 4 | 62.3 | 50 % | 1.63 | 4 | 62.6 | – | clipping, mask boundary, halo |

*The 12-photo sheet*

| Photo | Scene | Before: ends at | Distance | Full-size renders | Auto, s | After: ends at | Distance | Full-size renders | Auto, s | Held | Fails on the way |
|---:|---|---|---:|---:|---:|---|---:|---:|---:|---|---|
| 1 | daylight | 12.5 % | 3.59 | 6 | 83.9 | 100 % | 9.36 | 3 | 39.3 | 6 `white` | – |
| 2 | daylight | 12.5 % | 0.44 | 6 | 67.9 | 12.5 % | 0.44 | 6 | 67.8 | – | highlight texture, mask boundary, flat area |
| 3 | mist | 100 % | 10.94 | 1 | 22.9 | 100 % | 10.94 | 1 | 22.8 | – | – |
| 4 | sunset | Simple | 0.00 | 7 | 78.2 | 100 % | 6.02 | 1 | 14.3 | 5 `white` | – |
| 5 | mist | 100 % | 2.26 | 1 | 17.1 | 100 % | 2.26 | 1 | 17.0 | – | – |
| 6 | landscape | 100 % | 8.23 | 1 | 17.7 | 100 % | 8.23 | 1 | 17.4 | – | – |
| 7 | sunset | 25 % | 4.41 | 5 | 28.8 | 25 % | 1.40 | 5 | 27.0 | 1 `white` | highlight texture, mask boundary, a light source, flat area |
| 8 | sunset | 25 % | 2.08 | 5 | 37.4 | 50 % | 4.30 | 4 | 29.3 | 2 `white` | highlight texture, flat area |
| 9 | twilight | 100 % | 3.46 | 1 | 7.5 | 100 % | 3.46 | 1 | 7.4 | – | – |
| 10 | twilight | 25 % | 2.22 | 5 | 35.7 | 75 % | 5.12 | 3 | 19.3 | 1 `white` | flat area |
| 11 | twilight | 12.5 % | 1.78 | 6 | 47.8 | 12.5 % | 1.78 | 6 | 48.2 | 1 `white` | highlight texture, mask boundary, a light source |
| 12 | mist | 25 % | 7.48 | 5 | 39.0 | 25 % | 7.48 | 5 | 38.7 | – | mask boundary, flat area |

## Result (2026-12-03)

Built as specified, with two assertions more after the Checker's review. The blind panel keeps the
hold: 4 of the twelve photos against the second panel's 6.

**T1.** The patch applied with `git apply`, and the two doc texts were written word for word. The
three test files: 55 passed.

**T3, the Checker (Opus, high).** No MUST FIX. The working tree is HEAD plus F65 plus the patch.
`whites_ok` is asked in both places `clipping_ok` is, only Auto passes the level, at 0 the fit is
today's, and no protected area is touched.

- *SHOULD FIX, fixed.* The assertion for a white that Simple already lowered could not tell the
  floor from no floor: a copy with `floor = hold` passed all 55 tests. An assertion now holds that
  the exposure still moves when Simple has lowered the white. *NOTE, fixed too:* no test reached
  the share, so a copy with a limit 50 times larger passed. An assertion now has 3 fallen whites
  in 15,000 pixels pass and 4 fail. Both assertions fail on those two copies and pass on both
  interpreters. `.venv`'s numpy 2.5 returns a numpy integer from `count_nonzero`, so the second one
  compares with `==`.
- *NOTES, left as they are.* The golden frame has no white, so it does not reach the hold's own
  path; that is what the plan asked for. The frame's start leaves out Simple's region settings: a
  white that Simple's sky region greyed still holds the frame at the level, which is stricter than
  needed. The share is allowed per table. A feathered region edge can reach a white outside its
  mask. A white that Simple already fails is ticket 21's inherited path (under "What the hold does
  not reach"). Within one trial, a step that both clips and takes a white is recorded as
  `clipping`.
- *On the reasoning.* Leaving out the regions' try is sound by the plan's own score. The trim meets
  the plan's first two conditions, and the plan lets a panel decide; the spec leaves it out on one
  reader's eye and on a private screen whose rise it accepts for the hold. Answer: at full size the
  trim alone keeps no more of the edit (2.28 against 2.30 on the 31), and the hold's own rise on
  that screen is what kind (b) of the panel counts, which it found (below). The trim stays the
  owner's (O1).
- *The two-panel rule* leaned toward keeping: a sum under 12, an average of 5.5 against 6. It was
  changed before the panel ran: two panels together must count 8 or fewer.

**T2.**

- Both suites green after the test fix: 1,466 passed and 4 skipped on the system Python, and
  1,470 passed on `.venv`, four more on each than before F66. Both runs print the tree they
  loaded.
- The stub run four ways (default, `--style auto`, Auto at 0 %, Auto with the preview option): the
  8 exports byte-identical, the sidecars equal apart from timings and `config_digest`.
- The replay of the 97: the built tree equals the Planner's prototype replay on all 97
  (`eq66.py built holdw`), and with the key at 0 it equals today's on all 97 (`eq66.py built0 base`).
- Full size: the 43 Simple exports are byte-identical to F65's after run, and the 43 Auto exports
  to the Planner's run of the prototype tree, so the table under "At full size" stands. On the 31,
  `fulldist.py` counts 31 photos with a goal, a median of 2.57, 12 at 3 or more, 17 at full
  strength, no added fault and no new review mark. One timing run, with nothing else on the
  machine: the Auto folder of the 31 took 1,140 s and the sheet's 366 s (the Planner's 1,144 and
  365); the Simple folders 285 and 84 s.
- The tone report on the in-repo RAW files: 0 dark made darker, 0 pushed to clipping, 0 errors, 110
  of 110. Its summary is identical to F65's.
- `check_public_repo.py`: passes on the tracked files. The two new specs are checked after `git add`, in
  the commit block; a scan of them finds no home-folder path, personal detail or photo file name.

**T4, the panel.** A fresh Checker (Opus, high), told nothing of this feature, of ticket 31 or of
the earlier panels, looked at all 31 photos (`daylight-dev/sheet-4`, private).

- **The count over the twelve is 4.** The clear phrases of the two kinds are on 07 (a light rim
  along the treeline against the horizon glow), 09 (blue-grey blotches with hard mask edges over
  the far hills, and a halo along a hut roof), 13 (greyed sunlit limestone) and 25 (a brightened
  meadow patch with hard mask edges, and dark halos round the bushes). The second panel's count was
  6. By the rule, 4 or fewer, **the hold is kept**.
- **By kind.** None of the six photos on which the second panel named a clear greyed or tinted
  white (04, 09, 10, 11, 12, 25) has one now. 10 has a mild greyed snow, and 14 keeps its mild
  greyed cloud white. One white is new: the sunlit limestone of 13, which the second panel called
  mildly greyed rock. The rims, edges and patches are all new. They are on 07, 09 and 25, three
  photos the hold lets end higher (07 and 09 at 75 %, 25 at 100 %), and the masks' faults come with
  the strength.
- **How much a count moves.** On the 18 photos whose exports are byte-identical to what the second
  panel judged, the two panels agree on 15 and differ on 3 (11 against 10, by the same rule). A
  difference of two over twelve photos is about what two panels differ by on the same pictures.
  The kinds are the clearer reading: the whites are gone, and the rims are new.
- **Totals.** 24 of the 31 photos carry a fault Auto added, 6 of them only mild, and 7 are clean
  (the second panel: 24 of 30, 6, 6). By kind: casts 16, halos or rims 9, greyed whites 10,
  blotches 5, hard mask edges 2, crushed or harsh texture 3, heavier corners 1. Photo 30, reported
  and not counted: a mild cast on a dirt road. Photo 15: clean.
- **For the owner.** With the whites held, what is left on the photos that end higher is the
  masks' (O1) and the goal's (O2). The panel's worst three are 09, 25 and 28; 28 is unchanged.
