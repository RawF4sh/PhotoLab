# F137. The sky between branches

Status: written 2026-12-14 by ticket 34 of [F131](F131-engine-programme.md), sub-feature F137, from a
prototype of all three candidates of the ticket. **No candidate meets the acceptance numbers.**
Tickets 35 and 36 go to `wontfix`. F137 closes with the table below. Size M, nothing built.

Ticket 35 builds nothing from this page. If it is ever reopened, the last sections say what it
would build and what it would have to meet. Not touched by any of it: `quality.py`,
`configs/quality.toml`, `edit/ops.py`, `edit/style_target.py`, the order of the stages.

## The decision

The ticket asked for one candidate that makes the photos over 1.0 broken like-ended pairs fall by
half, without more photos pulled back, without a lower median distance from Simple and without a
new failure or review mark. Three candidates were prototyped and replayed. None comes near the
first number, and the reason is not the candidates. It is where the broken pairs lie.

- On 14 development photos, 12 % of the broken like-ended pairs have an end in the sky and the
  other in the land. That is the only kind of pair F137 can reach. 88 % lie somewhere else: land
  against water, land against mountain, land against grass, both ends in one region.
- Even if every sky-and-land pair were removed, the photos over 1.0 would fall from 10 to 8, not
  to 5. Candidate 1 at a wide setting came close to doing exactly that (it removed 94 % of those
  pairs) and the count fell from 10 to 8. That is the ceiling of this change.
- At the first values, a candidate that keeps the flat-area check from pulling a photo back lets
  it end at a higher strength, and its pairs rise (one photo: 1.74 to 2.03 or more). That is the
  stop condition the programme names: the pairs do not fall although the check passes more
  photos, which is F66's trim again. At the wider setting of candidate 1 the pairs on that photo
  do fall, but the count of photos over 1.0 does not, for the reason above.

So F137 closes. The only way left to count the sky seen through a lattice as a fault is O11, a
stricter flat-area check, and that is the owner's. A second finding for the owner is under
"What the pairs say".

## What was run

- **Trees.** Copies of the frozen tree `out-engine/tree/base` (`src` and `scripts`) in
  `out-engine/lattice/proto/`: `ref` (unchanged), `c1`, `c2`, `c3`, and two diagnostic copies,
  `diag` (the reference with each broken pair also written by the two regions its ends lie in) and
  `diag1` (candidate 1 with that, at a wider setting). The imported `autoedit` was printed to be
  the copy's for `ref` and `c1`; every run sets `PYTHONPATH` to its own copy, and the script
  puts its own `src` first.
- **Command.** `engine_report.py replay SET DIR --style auto --set auto_unreleased=true
  --backend sam3`, with the mask-cache link made first. No new masks were made: every photo was
  already cached. One process at a time, thread counts held to 2 after the session's overload
  notice.
- **Photos.** 14 of the 97 of `auto-dev` (`out-engine/lattice/proto/sub14.tsv`). The first 25
  photos of the set are all in the mist group, with little sky, so they could not show a sky
  between branches. The 14 are the 10 photos F66 read over 1.0 broken pairs per 10,000, four
  photos where it read low (0.00 to 0.22). Ticket 05's reference replay was not there yet; the
  reference is the unchanged copy `ref`, replayed on the same 14 photos. It reads 10 of the 14
  over 1.0 today.
- **Not run.** All 97 photos. A 14-photo replay took about 25 minutes on the loaded machine, and
  the result is fixed by where the pairs lie (above), not by the sample. The other 83 photos may
  hold photos over 1.0 that are not in this table; ticket 05's replay will say. The decision
  rests on the ceiling (12 % of the pairs, 10 to 8 photos); another sample changes it only if its
  photos hold several times the share of sky-and-land pairs that these 14 do.
- **Files.** Per-photo JSON and both renders: `ref-sub`, `c1-sub`, `c2-sub`, `c3-sub`, `diag-sub`
  and `diag1-sub` under `out-engine/lattice/proto/`. The table is
  `out-engine/lattice/proto/table.txt`, made by `cmp.py` and `attrib.py` there from those JSONs.
  (`ref-sub/summary.json` holds only the last resumed run of 5 photos and is not used.)

## The candidates, as prototyped

Each is behind one key under `[auto]` whose value 0 is today's regions. All three read the key
as `.get(key, 0.0)`, and the loader checks it only when present.

1. **Join** (`sky_join_gap`, a share of the long edge). A pixel no region claimed joins the sky
   when it is within the sky's own spread of the sky around it, per channel (2.5 local standard
   deviations, at least 0.02), and within one gap of the sky or of sky already joined, at most four
   steps. The sky's mean and spread are taken locally, in a window of four gaps.
2. **Matte** (`sky_matte_band`). In a band round the outline, a soft sky-likeness (1 at 0.75 of
   the spread, 0 at 1.5), smoothed by a box and a guided filter on the photo's luma, cut at one
   half. A pixel has one region after the cut.
3. **Hold** (`sky_hold_band`). The regions do not change. At apply, the land's alpha within a
   band of the sky (twice the sky's share in a box of that radius, at most 1) is moved to the sky's
   settings.

**Neutral value checked.** With the key at 0, the first three photos of each candidate's replay
are byte for byte the reference's: JPEG files of the render and of Simple, 6 of 6 per candidate
(`c1n-sub`, `c2n-sub`, `c3n-sub` against `ref-sub`). A file without the key loads and means 0
(the loader line is guarded by `if key in cfg["auto"]`).

## The table

14 photos. Reference: the unchanged copy. "Pulled" is the photos whose first render the retry
loop pulled back. Pairs are broken like-ended pairs per 10,000, from the replay's own measure.

| | Photos over 0.3 | over 1.0 | Sum | Pulled | Median distance from Simple | Failure in `fault_check` | Review marks | Low photos that rose |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Reference | 10 | 10 | 28.66 | 7 | 3.335 | 0 | 0 | – |
| 1 Join, 0.004 | 10 | 9 | 28.02 | 6 | 3.342 | 0 | 0 | none |
| 1 Join, 0.010 | 11 | 8 | 26.60 | 6 | 3.342 | 0 | 0 | 1 (0.22 to 0.39) |
| 2 Matte, 0.012 | 11 | 9 | 28.64 | 6 | 3.341 | 0 | 0 | 1 (0.22 to 0.39) |
| 3 Hold, 0.012 | 10 | 9 | 28.78 | 6 | 3.046 | 0 | 0 | none |
| Needed | – | 5 or fewer | – | 7 or fewer | 3.335 or more | 0 | 0 | none |

"Low photos" are the four of the 14 that read 0.22 or less in the reference. A photo counts as
having risen at more than 0.05.

How each reads against the four numbers:

- **Photos over 1.0 fall by half:** no. 10 to 9, 9, 9, and 8 at the wider setting.
- **Pulled back does not rise:** met. It falls from 7 to 6 for every candidate. That is not good
  news: the photo that is no longer pulled back ends at a higher strength, and its pairs rise.
- **The median distance from Simple does not fall:** met by candidates 1 and 2; candidate 3 lowers
  it, from 3.335 to 3.046.
- **No photo gains a failure or a review mark:** met by all. None of the 14 has either, before or
  after.
- **Low photos must not rise (F66's warning):** candidate 1 at 0.004 and candidate 3 meet it.
  Candidate 2 and candidate 1 at 0.010 raise one photo from 0.22 to 0.39, and that photo ends at
  twice the strength (0.25 to 0.5), because its flat-area check passes with fewer pull-backs.

**The photo that shows the stop condition.** A bare tree against a dark cloud reads 1.74 in the
reference, pulled back 3 times, strength 0.5. Under candidates 1, 2 and 3 at their first values it
is not pulled back and ends at strength 1.0, reading 2.03, 2.00 and 5.77. Of its 152 broken pairs,
126 were sky-and-land. Candidate 1 at 0.010 leaves 12 of them and the photo reads 0.51 at strength
1.0, so a wide join does cut the pairs there. At strength 1.0 under candidate 3 the sky near the
twigs is lifted to a bright glow, a halo. At the first values this is the case F66 saw with the
trim.

**The photo where it works.** A tree line against a sky at strength 1.0 both ways: 3.32 to 2.17
(candidate 1), 2.46 (2) and 2.57 (3). That is a fall of 23 to 35 %, and the share of that photo's pairs
that are sky-and-land is 32 % (70 of 217).

## What the pairs say

`out-engine/lattice/proto/table.txt`, from `diag-sub` (the reference, with each broken pair given
the two regions its ends lie in; its renders equal the reference's byte for byte):

| Ends lie in | Broken pairs of 14 photos (2,019) | Share |
|---|---:|---:|
| land and water | 662 | 32.8 % |
| land and mountain | 438 | 21.7 % |
| grass and land | 267 | 13.2 % |
| **land and sky** | **236** | **11.7 %** |
| land and land | 125 | 6.2 % |
| mountain and mountain | 101 | 5.0 % |
| mountain and sky | 94 | 4.7 % |
| grass and water | 49 | 2.4 % |

Two things follow for the owner, neither built here.

- The largest group is the land (every pixel no region claimed) against a region that did claim
  its pixels: water, mountain, grass. 68 % of the pairs. The mechanism is F137's, with other
  neighbours: two sides of an outline that look alike in the original receive different edits.
  The lever on it is F138's limit on how far touching regions may move apart (`neighbour_ev`),
  not the sky. That lever is for ticket 37 on, and its numbers can be read against this table.
- The like-ended measure counts a pair across any outline, so its sum cannot be driven to half
  by one outline. Its use for F137's acceptance was reasonable; its use as a target for the
  whole of Auto's regions is for the owner (O11).

## The photos looked at

Views were made for eight photos and each candidate (Simple, reference, candidate, a map of where
they differ, and the block that differs most at 3 times size): files under
`out-engine/lattice/proto/view-c1`, `view-c2`, `view-c3`. Seven of them, of five photos where the
sky meets branches, a tree line, a roof line or a peak, were read one by one; the rest were
screened by the numbers only. What was seen in those seven:

- **Join**: the sky between twigs now takes the edit of the open sky next to it, and the map of
  differences is a thin line along the outline, a few pixels wide. On the dark-cloud tree it also
  lets the photo end at strength 1.0, with a light fringe at the twigs.
- **Matte**: much like the join, with a softer line; nothing the join does not show.
- **Hold**: a wide band, about 18 pixels, along every sky outline in the map of differences, and
  the glow round the twigs above.
- In the views read, none of the three adds a dark rim or a hard edge that the reference does not
  have, and none removes the halo on the dark-cloud tree. This is a screen by one reader, not a
  panel.

## If the sub-feature is reopened

This is what would have been built, and what it would have to meet. It is not planned.

**Candidate.** The join (candidate 1): of the three it removes the most sky-and-land pairs
(94 % at 0.010) and changes nothing else. Dropped: the matte (same numbers as the join, a
low photo rises at 0.012, more code, a guided filter); the hold (it lowers the median distance
from Simple, makes a band along every outline, and its glow halo is the worst picture).

**The key.** `sky_join_gap` under `[auto]` in `auto.toml`, a share of the long edge of the
analysis picture, with 0 (neutral, today's regions exactly) and a first value of 0.004. The prototype
shows 0.010 removes nearly all sky-and-land pairs; the first value of a build would be set by a
replay of all 97, not by this page. Bounds 0 to 0.05, checked in `load_auto` only when the key is
there, so a frozen file means 0.

**Invariant 4.** The join only moves pixels with label 0 into the sky's label in the arbitrated
label map, then the land is what is still 0, as today. The sky's region mask and the sky's union
mask (the one the stats read) take the joined pixels as new arrays; a cached raw mask is never
written to. Every pixel has one region; a test asserts that the region masks sum to at most 1
everywhere.

**A saved Style (O13).** One line in `pipeline.py`, in the call of `landscape_regions`: the key
is read only when `self.cfg.style == "auto"`, the same test `_may_fit_landscape` uses to tell a
saved Style from Auto, and is 0 otherwise. A saved Style takes the same `auto.toml`, so the test
on the style name is what keeps its regions today's.

**Files a build may touch.** `src/autoedit/segment/resolve.py` (`landscape_regions`, two
parameters, `image` and `sky_join`, and a private function that finds the joined pixels, numpy
and `edit.filters.box_blur` only), `src/autoedit/pipeline.py` (the one call, the line above),
`src/autoedit/configs/auto.toml`, `src/autoedit/styles.py` (`load_auto`),
`tests/test_resolve.py`, `tests/test_scene.py`, `CHANGELOG.md`.

**Tests.** A made-up sky behind a lattice ends in the sky's region at the key's value and in
the land's at 0; a textured patch that only resembles the sky stays land; every pixel has one
region; the key at 0 gives `landscape_regions` the same label map as when it is not passed, and
`autoedit run --backend stub` the same images byte for byte; a file without the key loads and means
0; a saved Style's regions are today's at any value of the key.

**Acceptance for ticket 36.** On the replay of the 97 against ticket 05's: photos over 1.0 broken
pairs fall by half; photos pulled back do not rise; the median distance from Simple does not fall;
no photo gains a failure or a review mark; photos that read low do not rise; then the full-size
photos and a fresh panel, as ticket 36 lists. Two cautions from this page. A rise in strength is
not a gain: read the pairs at equal strength, or by the photos' own strengths side by side. And
the pairs' ceiling for this change is the share of sky-and-land pairs among all, which must be
measured first (`diag`, in `out-engine/lattice/proto/`) on the 97: if it is under a third the
target is out of reach before a line is written.

## Result

(Not written. F137 closes without a build; tickets 35 and 36 are `wontfix`.)
