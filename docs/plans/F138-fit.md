# F138 fit. A fit that holds without a price

Status: written 2026-12-15 by ticket 37 of [F131](F131-engine-programme.md), sub-feature F138.
Ticket 38 builds the hold and the loss (Builder, Sonnet, high), ticket 39 builds the limit for
regions that touch (Builder, Sonnet, medium), ticket 40 reviews and measures (Checker, then the
session). Size L. Auto only.

Three of the four changes of the programme are kept. One is dropped, with its numbers below.

| Key | Neutral (today's fit) | First value | Kept |
|---|---|---|---|
| `[fit] hold` | `"start"` | `"range"` | yes |
| `[fit] loss` | `"plain"` | `"width"` | yes, the weakest of the three |
| `[fit] sweeps` | `1` | none | **dropped**, no key is built |
| `[limits.landscape] neighbour_ev` | absent (no limit) | `0.5` (EV) | yes |

The prototype is a copy of the frozen tree, so ticket 38 and 39 build in the checkout from the
code and the tests below, not from the prototype's lines.

## Which tree, which reference

- **Tree.** The prototype is `out-engine/fit/proto/all`, a copy of `out-engine/tree/base`. The
  checkout has moved since: its `auto.toml` has `lift_cap`, its `pipeline.py` has `_pull_back`
  (F132) and its `styles.py` checks `lift_cap`. None of these touch the fit, so the changes below
  apply as written; the numbers are on the frozen tree and ticket 40 measures again on the
  tree it freezes.
- **Regions.** F137 (sky between branches) closed with nothing built (tickets 35 and 36
  `wontfix`). Today's regions are the regions after F137, so the numbers need no second
  measurement for it. This page changes nothing in `segment/resolve.py`.
- **Reference.** Ticket 05's Auto replay of `auto-dev`, `out-engine/baseline/auto/replay`
  (97 photos: 46 pulled back, median distance from Simple 2.73, 29 photos over 0.3 and 12 over
  1.0 broken pairs per 10 000). My neutral arm (every key absent) wrote exports that are
  **byte for byte the same files** as ticket 05's on the 12 photos both cover (the first 12 of
  the set, `cmp` on 12 of 12 JPEGs). The unchanged copy `out-engine/fit/proto/ref` gave the same
  JPEG bytes and the same controls and measures as the neutral arm on 3 photos, and the same float
  picture (maximum difference 0) on one. Each arm's numbers below are therefore against ticket
  05's.
- **Sample.** Not the 97. Under a machine load of 90 to 850 and a ceiling of one process at a
  time, the arms ran on the first 12 photos of `auto-dev` (two source collections, scenes
  mixed) at analysis size, and the best arm on the first 6 daylight photos at full size. Those 12
  are harder than the whole set: 10 of 12 are pulled back today, against 46 of 97 in ticket 05.
  Every number here has n = 12 unless it says otherwise; one photo is 8 points of a share.

## The arms

Replay of the 12 (`out-engine/fit/proto/multi.py`: the replay of `engine_report.py`, one decode
and one Simple render per photo, one process). Per arm, the median share of the way to the aim for
the measures that started outside their range; the controls moved for measures that started
inside (`inside moved`: rows, then the largest move); photos pulled back; photos whose first render
failed a check; the median distance from Simple and the share of photos at 3 or more; how far
regions that touch end apart (the largest gap per photo: median, worst; a gap is the difference
of the two regions' own `exposure` setting, the frame's exposure being in both); seconds per photo
(machine load differed between runs, read only the order of magnitude). Source of every row:
`out-engine/fit/proto/out/arms-table.md`, built by `out-engine/fit/proto/table.py` from the
`*.report.json` beside each arm (`out/m30`, `out/c12`, `out/d12`).

| Arm | contrast (g interquartile) | whites (g p99) | frame p50 | shadow warmth | land p50 | sky p50 | chroma g / land / sky | inside moved | pulled back | first renders failing | distance / at 3+ | touching gap | sec |
|---|---:|---:|---:|---:|---:|---:|---|---|---:|---:|---|---|---:|
| today (neutral) | 14 % | 80 % | 44 % | 75 % | 87 % | 100 % | -5 / 15 / 6 | 13 / 18 | 10 | 10 (15 checks) | 2.09 / 0.17 | 0.34 / 0.86 | 66 |
| `hold = range` | 71 % | 67 % | 35 % | 64 % | 91 % | 98 % | 6 / 14 / 4 | 0 / 0 | 8 | 8 (12) | 2.15 / 0.33 | 0.27 / 0.99 | 65 |
| `loss = width` | 14 % | 98 % | 35 % | 84 % | 87 % | 99 % | 5 / 14 / 3 | 8 / 22 | 9 | 9 (14) | 2.08 / 0.17 | 0.34 / 0.86 | 76 |
| `sweeps = 2` | 17 % | 83 % | 50 % | 78 % | 87 % | 99 % | -5 / 15 / 5 | 17 / 25 | 10 | 10 (17) | 1.97 / 0.08 | 0.32 / 0.87 | 80 |
| `neighbour_ev = 1.0` | 14 % | 80 % | 44 % | 75 % | 87 % | 100 % | -5 / 15 / 6 | 13 / 18 | 10 | 10 (14) | 2.09 / 0.17 | 0.34 / 0.86 | 67 |
| `neighbour_ev = 0.5` | 14 % | 79 % | 45 % | 79 % | 97 % | 99 % | 0 / 6 / 5 | 13 / 37 | 5 | 5 (8) | 2.23 / 0.33 | 0.36 / 0.50 | 26 |
| `neighbour_ev = 0.3` | 14 % | 79 % | 45 % | 79 % | 97 % | 99 % | 0 / 6 / 5 | 13 / 37 | 5 | 5 (7) | 2.04 / 0.25 | 0.30 / 0.30 | 13 |
| hold + loss | 68 % | 98 % | 35 % | 68 % | 90 % | 98 % | 6 / 14 / 2 | 0 / 0 | 8 | 8 (13) | 2.35 / 0.33 | 0.27 / 0.99 | 45 |
| hold + sweeps | 67 % | 84 % | 35 % | 61 % | 92 % | 99 % | 6 / 13 / 2 | 4 / 30 | 8 | 8 (15) | 2.13 / 0.33 | 0.27 / 0.98 | 58 |
| hold + loss + sweeps | 64 % | 84 % | 35 % | 68 % | 90 % | 100 % | 6 / 13 / 1 | 3 / 30 | 8 | 8 (15) | 2.35 / 0.33 | 0.27 / 0.98 | 50 |
| hold + neighbour 0.5 | 71 % | 67 % | 35 % | 67 % | 91 % | 98 % | 7 / 8 / 1 | 0 / 0 | 6 | 6 (9) | 4.02 / 0.58 | 0.35 / 0.50 | 19 |
| **hold + loss + neighbour 0.5** | 68 % | 99 % | 35 % | 67 % | 99 % | 98 % | 7 / 9 / 1 | 0 / 0 | 6 | 6 (9) | 3.50 / 0.58 | 0.35 / 0.50 | 22 |
| hold + loss + neighbour 0.3 | 68 % | 99 % | 35 % | 67 % | 99 % | 98 % | 8 / 9 / 1 | 0 / 0 | 6 | 6 (8) | 2.80 / 0.42 | 0.27 / 0.30 | 19 |
| all four (sweeps, 0.5) | 64 % | 84 % | 35 % | 68 % | 94 % | 100 % | 6 / 11 / 1 | 3 / 30 | 7 | 7 (12) | 2.38 / 0.42 | 0.27 / 0.50 | 40 |

Photos with 1.0 or more broken like-ended pairs per 10 000 (of 12): 1 in today's Auto and in every
arm without a limit; 2 at `neighbour_ev = 0.5` alone, with hold, and with hold and loss; 0 at
`neighbour_ev = 0.3` alone and with hold and loss. Source: `broken_over_1_0_per_10k` in the same
reports.

The measures are named by their goal key in the table: contrast is `interquartile` (control
`curve`), whites `p99` (`whites`), frame brightness `p50` (`exposure`), shadow warmth
`shadow_warmth` (`grade_shadows_temp`), chroma `chroma` (`vibrance`).

### What each change did

1. **`hold = "range"` earns its key.** Contrast goes from 14 % to 71 % of the way, the controls
   moved for measures that started inside their range go from 13 rows to 0, photos pulled back
   from 10 to 8, photos at 3 or more from Simple from 2 to 4. Its price: the frame's own
   brightness (global p50) reaches 35 % of the way, not 44 %, and whites (p99) 67 %, not 80 %. Land
   and sky brightness are not lower (91 %, 98 %). Reason: today a control is spent holding a
   measure that no one asked to move, and that spend is what the contrast control, later in the
   table, then misses.
2. **`loss = "width"` earns a weak key.** Alone it changes whites (80 % to 98 %) and shadow warmth
   (75 % to 84 %), nothing else, and no failure count. Beside `hold` it keeps whites at 98 to 99 %
   (without it 67 %) and takes land brightness from 91 % to 99 % (with the limit). It is not the
   change that moves the failures. It stays in because it costs no failure and the 12 photos show
   a gain on two measures; ticket 40's panel decides, and a panel that names more greyed whites
   than before sends it back to `"plain"`.
3. **`sweeps = 2` is dropped.** Alone it lifts frame brightness (44 % to 50 %) and nothing that
   the goal cares more about; contrast stays at 17 %. Beside `hold` it adds nothing for contrast
   (71 % to 67 %), puts controls back into motion for measures that were inside (0 rows to 4, the
   largest 30 units), and the first renders fail 15 checks, not 12: two photos with a dulled white
   (one before) and one sky edge halo appeared. The stop rule
   of F138 (a change that raises the share of the way and the faults is not kept) applies. No
   `sweeps` key is built; the loader refuses it.
4. **`neighbour_ev` earns its key at 0.5, not at 1.0.** At 1.0 nothing the final render shows
   changes (the pictures are identical to today's on 12 of 12); the first, strongest renders are
   pulled back less often (14 failing checks, not 15). At 0.5 photos pulled back fall from 10
   to 5, first renders failing from 10 to 5, and the regions that touch end 0.5 EV apart at most.
   Why, probably (not measured; the rejected attempts' gaps are not recorded): the large gaps are
   in the first, full-strength attempts, which the safety check rejects, and the strength a photo
   ends at is then lower. At 0.3 the limit does a little
   more for failures (7 checks, not 8) and takes the distance from Simple back down (2.04), so
   0.3 is the fallback if 0.5 shows a problem at the larger run. Broken pairs over 1.0 per
   10 000 rose from 1 to 2 photos at 0.5 and read 0 at 0.3 (n = 12; not read as a cause). Not
   the 0.7 to 3.7 EV of F62: the final gaps today are 0.34 median and 0.86 worst (exposure
   settings of the final fit, before the shoot's own pull); gaps in the rejected attempts, where
   the large ones may be, are not recorded.

**Best combination: `hold = "range"`, `loss = "width"`, `neighbour_ev = 0.5`** (bold row). On the
12, against today: contrast 14 % to 68 %; whites 80 % to 99 %; land brightness 87 % to 99 %; sky
brightness 100 % to 98 %; frame brightness 44 % to 35 %; controls moved for measures inside their
range 13 to 0; pulled back 10 to 6; first renders failing 10 to 6; median distance from Simple
2.09 to 3.50, photos at 3 or more 2 to 7; touching regions at most 0.5 EV apart.

### The reference on all 97 (ticket 05, `out-engine/fit/proto/out/ticket05-replay.report.json`)

Read by `arm_report.py` from `out-engine/baseline/auto/replay`: contrast **1 %** of the way
(69 rows), whites 0 %, frame brightness 5 %, chroma 0 %, land brightness 84 %, sky brightness
29 %, shadow warmth 78 %. The programme's 26 % for contrast (F63) is out of date; today it is
**1 %**. Controls moved by more than 50 for a measure that started inside its range: **6 photos
of 97**, all the highlight grade (moves of +53, +94, +162 and three of +179). The photos of the
first 12 have none. See the next section for the 6.

## The six photos whose highlight grade moved, hold alone and the best arm

Ticket 05's replay has 6 of 97 photos whose highlight grade moved by more than 50 although its
goal asked nothing of it (all `grade_highlights_temp`: +53, +94, +162 and three at +179, all
within the control's limit of 180). I replayed just those six, with `hold = "range"` alone and with
the best arm (`out-engine/fit/proto/out/e6/hold` and `out/e6/hln`, set `out-engine/fit/proto/sets/over50.tsv`).

| | Today (ticket 05) | `hold = "range"` | Best arm |
|---|---:|---:|---:|
| Photos with a control moved by more than 50 for a measure that started inside | 6 | 1 (-59) | 1 (-59) |
| Photos pulled back | 0 | 0 | 0 |
| Median distance from Simple | 7.61 | 7.60 | 7.60 |

Five of the six stop. The one that remains is a measure that started inside its range, was
carried out of it by an earlier control, and had its own control spent to bring it back to the
range edge: this is the rule's second half working as written, not a hold that failed. Ticket 40's
bar for this count therefore reads "at most 1 in 97" (below), with that cause required for any
that remains.

## The best arm at full size, six daylight photos

The first 6 photos of `auto-dev-daylight` (5 scenes read as daylight, 1 as mist), the command of
ticket 40 step 2 on that folder, one process: reference tree, then the best arm.
`auto_release.py why` of each: `out-engine/fit/proto/out/full6-ref.why.md` and
`full6-best.why.md`; the sidecars are in `out/full6-ref` and `out/full6-best`. n = 6, so these
are readings, not a result.

| | Today | Best arm |
|---|---:|---:|
| Contrast, median share of the way (rows outside / of 6) | 2 % (4) | 21 % (4) |
| Whites, brightness (land p50), sky p50 | 0 %, 96 %, 1 % | 0 %, 100 %, 0 % |
| Frame chroma, shadow warmth | -7 %, 31 % | 2 %, 31 % |
| Controls moved for a measure inside its range | 3 rows (largest 21) | 1 row (0.2) |
| Photos pulled back | 4 (strength 0.75, 0.5, 0.125, 0.25) | 2 (0.125, 0.25) |
| Largest gap between regions that touch (EV) | not recorded | 0.03 to 0.5 (limit 0.5 bit on 1 photo) |

Contrast reaches 21 %, not the 50 % of the programme. The reasons the table records for the
contrast control are the clipping budget (2 photos), the white hold (1) and "no gain" (1): at
full size most daylight frames have their brightest tones near the clip line and the fit cannot
add contrast without taking them over it. The two photos that stay pulled back are the same two
before and after (a flat-area check and a dulled white); the change does not reach them.

## What I looked at

Three sheets of the 12 photos, each a row of Simple, today's Auto, and the best arm
(`out-engine/fit/proto/out/sheets/`), at analysis size. These are my readings, not a panel.
The best arm is nearer to Simple in a skyline photo (today's Auto has a teal cast there) and in a
hay field; it leaves the pink-lilac sky of a mist photo that today's Auto also has; it makes the
magenta of a storm cloud a little stronger; it gives a white cottage photo a cooler, flatter
ground with a faint veil. I do not claim fewer casts: three of twelve photos show one today and
three show one with the best arm. Whether the cast counts fall is ticket 40's panel.

## The keys

### `hold`, `loss` (ticket 38)

`auto.toml` gets a `[fit]` table. Absent table, absent key and the neutral value mean today's fit.

```toml
[fit]
hold = "range"   # "start" (today) or "range"
loss = "width"   # "plain" (today) or "width"
```

**`hold`**, in `edit/style_target.py::fit`. Name the set `inside`: the goal measures whose start
value `first[key]` lies inside their range. Today such a measure gets its start value as its goal,
the loss counts its distance from that value, and its control is searched to put it back after an
earlier control moved it. With `"range"`:

- `_loss` counts, for a measure in `inside`, 0 while its value is inside its range and its
  distance to the nearer range edge outside it, and for every other measure `|value - goal|` as
  today. It takes `ranges`, `inside` and `width` as arguments. `fit` reads it through one local
  function (the prototype's `lossf`), used at the four places the plain `_loss` is used: the
  check that nothing is to do (`< 1e-6`), the error before a control's search, the test of a step
  (`loss < error`; rename the local so it does not shadow the `loss` argument), and the check on
  the whole picture at the end. The last one reads the inside set from the whole picture's start
  values (`original`), not from the sample's.
- At its turn in the loop over `goals`, a measure of `inside` whose current value is inside its
  range is skipped (`stops[key] = "reached"`; the record's reason stays `"inside"`): its control is
  not searched and not spent. One whose value an earlier control carried out of its range is
  searched with the nearer range edge as its goal, so it comes back to the edge and no further.
- The record (`_rows`) is unchanged. With `"start"` nothing differs from today.

**`loss`**: with `"width"`, `_loss` divides each distance by `max(hi - lo, 1e-3)` of the
measure's own range. The same four places. The widths in `targets.toml` are 0.07 to 0.30 for the
Auto goals; the floor only guards a hand-written range of nothing.

Both keys are keyword arguments of `fit`, `hold="start"`, `loss="plain"`. `fit` already takes a
goal table entry named `hold` (`ranges.get("hold")`, a region the style holds); the argument is
a different thing, so say so in the docstring and keep `hold` as the argument name, because the
keys reach `fit` through the same dictionary as `white_hold` (below).

### `neighbour_ev` (ticket 39)

```toml
[limits.landscape]
...
neighbour_ev = 0.5   # EV; absent: no limit
```

- Meaning: after the fit and `bound_fit`, two regions that touch are not left further apart in
  exposure than this many stops.
- **Touch.** From the arbitrated regions (`resolved.regions`, masks that do not overlap), with a
  label map built from them in that order. Two touch when their pixels are neighbours (one step
  along a row or a column) and their shared steps, halved, are more than `NEIGHBOUR_TOUCH = 0.10` of the
  shorter of their two outlines; an outline counts every neighbour step to a pixel of another region or
  of none. The share is halved because the code counts each step from both sides, so a seam that is the
  whole shorter outline reads 0.5 and 0.10 means a seam over a fifth of the shorter outline (corrected
  after the ticket 40 Checker; the shares below are in the same halved units). A
  module constant next to `MAX_MEASURE`, not config: it was not varied (the touching pairs of
  the 30 touching pairs of the 12 photos share 0.17 or more of the shorter outline, median 0.50), so
  there is nothing yet to tune it by.
  `touching(regions, share)` returns {pair: share}.
- **The gap** of a pair is `settings[a]["exposure"] - settings[b]["exposure"]`: the region's own
  setting. The frame's exposure is in both regions and cancels, so the frame counts as the same
  in both. A region against pixels of no region is not limited (no setting to compare). Other
  controls (`shadows_ev`, the compose moves such as the sky gradient) are not counted.
- **Who gives way.** Both: the brighter one down and the darker one up, each in proportion to how far
  Auto moved it from its settings before the fit (`base_regions`), and neither past that value. A
  gap the rules left before the fit is therefore not touched. Four passes over the pairs, because
  a region can touch two. `limit_neighbours(settings, base, pairs, limit)` edits in place.
- **Where.** In `Pipeline.process_one`, in the `if auto_active:` block, right after the first
  `style_target.bound_fit(...)` and before `auto_audit["fit"]` is written. It runs on every
  attempt of the safety loop, so each retry's fit is limited. It does not run again after the
  shoot's pull (`consistency.pull_fit`) or the batch normalisation; those move settings toward
  a common value and were not seen to open a gap.
- **Record.** When the key is set, `audit.auto["neighbours"]`: one row per pair,
  `{"pair": [a, b], "touch": share, "base_gap": ..., "fit_gap": ..., "gap": ...}` (before the
  fit, after the fit, after the limit), written whether or not the limit bit. Ticket 40 reads the
  gaps from it. With the key absent the sidecar is as today. To read the gaps of a run without
  limiting it, set the key to `6`, which no gap reaches.
- **Loader.** The key is a number, greater than 0 and at most 6, and only under
  `[limits.landscape]` (a key of a scene table is refused with a message that names it).
  `load_auto`'s loop over `limits` takes it before the op-name test and the `OP_BOUNDS` bound,
  which it would otherwise refuse as "unknown limit".
- **Out of the limits dictionary.** `limits` is the dictionary handed to `fit`, `bound_fit`,
  `pull_fit` and `over_budget`, and `check_limits` reads it. The key must not be in the one built
  per photo (`limits = {**auto_cfg["limits"]["landscape"], **...}` in `process_one`):
  `limits.pop("neighbour_ev", None)` there, after the merge. The one built in `Pipeline.build`
  for `check_limits` can keep it (it only asks `CONTROLS[measure] in limits`).

### Where the keys reach the fit, and what a saved Style gets (O13)

In `Pipeline.process_one`, where `whites` is built for the two calls of `style_target.fit`:

```python
whites = {"white_hold": self.auto_cfg["auto"]["white_hold"]} if auto_active else {}
if auto_active and not choice.own:      # Auto's own goals; never a saved Style's (F70)
    whites.update(self.auto_cfg.get("fit", {}))
```

`choice.own` is true for a saved Style's own goals, which are active with `auto_active` too.
The same condition guards the neighbour limit. So a saved Style, and every non-Auto style, gets
today's fit at any value of the keys. `load_auto` accepts a `[fit]` table with `hold`, `loss`
and nothing else; an unknown key (including `sweeps`) or an unknown value is refused, with the
key's name in the message, as the other keys are.

## Files

**Ticket 38:** `src/autoedit/edit/style_target.py` (`_loss`, `fit`), `src/autoedit/styles.py`
(`load_auto`: the `[fit]` table), `src/autoedit/pipeline.py` (the `whites` line only),
`src/autoedit/configs/auto.toml` (the `[fit]` table with the first values), `tests/test_style_target.py`,
`tests/test_styles.py` (or where `load_auto` is tested), `CHANGELOG.md`. Not
`edit/ops.py`, not `consistency.py`, not `segment/`.

**Ticket 39:** `src/autoedit/edit/style_target.py` (`NEIGHBOUR_TOUCH`, `touching`,
`exposure_gaps`, `limit_neighbours`, beside `bound_fit`), `src/autoedit/pipeline.py` (the block
after the first `bound_fit`, and the `limits.pop`), `src/autoedit/styles.py` (`load_auto`: the
key's bound), `src/autoedit/configs/auto.toml` (`neighbour_ev = 0.5` under `[limits.landscape]`),
`tests/test_style_target.py`, `CHANGELOG.md`. `touching` needs only numpy.

The prototype's code is a working draft of all of this: `out-engine/fit/proto/all/src/autoedit/edit/style_target.py`
(the three functions, `_loss`, `fit`), `pipeline.py` and `styles.py` of the same copy. Differences
a builder should make: no `sweeps` loop; no unconditional neighbour record; the touch share as a
constant; the loader's messages.

## Tests

Ticket 38, on made-up pictures (`tests/test_style_target.py`):

- **Neutral is today's fit, exactly.** The existing `fit` tests stay green untouched. Three new
  ones compare `fit(...)` with `hold="start", loss="plain"` and with the arguments absent against
  settings and record rows frozen from the checkout before the change (made-up gradient pictures
  as in `out-engine/fit/proto/synth.py`: six pictures, the Auto goal table of the frame, `aim`
  0.5, `auto=True`, `white_hold` 0.98; results compared as JSON with equal floats). The prototype
  gave identical JSON for the unchanged tree and the neutral copy.
- **`hold = "range"`.** A picture where one measure starts inside its range and another control
  moves it a little, still inside: its control ends at exactly its starting value, and with
  `"start"` it does not. Second case: another control carries it out of its range: its control
  moves, and it ends no further than its range edge.
- **`loss = "width"`.** Two measures, one with a range ten times narrower than the other, each
  equally far outside in widths of its own range: with `"plain"` the search favours the wide one;
  with `"width"` the loss of a step that closes one is equal to the loss of the step that closes
  the other, and the settings differ from `"plain"`'s.
- **Loader.** A `[fit]` table with an unknown value (`hold = "x"`, `loss = 3`, `hold = true`) is
  refused with the key named; `sweeps = 2` is refused as an unknown key; the packaged file loads;
  a copy of it without the `[fit]` table loads and `fit` receives nothing (the dictionary is
  empty).
- **A saved Style.** Through the pipeline, as `test_an_auto_photo_holds_its_whites_and_the_key_turns_the_hold_off`
  does: with `hold = "range"` and `loss = "width"` set, a photo edited with a saved Style's own
  goals has the same settings as without the keys; an Auto photo does not.
- Pins: with every key at its neutral value in a copy of the configs, Auto's pins read 0 changed;
  Simple's quick pins read 0 changed with the packaged values.

Ticket 39:

- Two regions that touch, fitted 2 EV apart (settings 1.0 and -1.0 with base 0 and 0): with
  `limit = 0.5` they end 0.5 apart, each having given way by 0.75.
- A region that was lifted by Auto (+0.8 from base 0) against one the rules left at 0.0: the
  lifted one gives way, the other does not move; a gap the rules left (base gap 1.2, fit gap 1.2)
  is not touched.
- Two regions that do not touch (a label map whose shared outline is under 0.10 of the shorter)
  keep their settings.
- A region that touches two others and is the brighter of both: the result is within the limit
  for both pairs.
- `touching` on a made-up label map: a known adjacency share.
- Key absent: `process_one` result bit for bit today's, and `audit.auto` has no `neighbours`. Key
  set: the row exists with the gap after the limit within the limit. A saved Style ignores the
  key. The loader: `neighbour_ev = 0`, `-1`, `7`, `"a"` and the key under a scene table are
  refused; an `auto.toml` without the key loads.

## Acceptance for ticket 40

On the 31 daylight photos at full size and the replay of the 97, against ticket 05's runs.
Two of the programme's numbers are corrected here, from ticket 05's replay and the six-photo
full-size run above.

- **Contrast.** The programme says 26 % to 50 % or more. Ticket 05's replay of the 97 reads
  **1 %** today (the 26 % was F63's, on other photos and an older tree), and the best arm reached
  68 % on 12 photos at analysis size and **21 %** on 6 at full size. Acceptance: contrast at
  **25 % of the way or more on the 31 at full size** (the median of rows that started outside),
  and **50 % or more on the replay of the 97**. A result below the first and above ticket 05's
  is reported to the owner as a missed bar, not taken as passed.
- **No control moved by more than 50 for a measure the goal asked nothing of**, on the 31 and on the
  97: 6 photos in ticket 05's replay (all the highlight grade). Required: none where the measure
  stayed inside its range; one remaining move per photo is allowed only where the measure was
  carried out of its range by an earlier control (the record shows `inside`, control moved), at
  most 1 photo of 97 (the six-photo replay left 1).
- **Brightness.** Land and sky brightness (`land p50`, `sky p50`) each at 90 % or more of the way
  as medians and not lower than ticket 05's. Frame brightness (`global p50`) is the measure
  `hold` costs (44 % to 35 % on the 12): not below 30 %. The programme's "brightness 90 % or
  more" means the first two.
- **Touching regions** end within 0.5 EV of exposure on every photo (read from
  `audit.auto.neighbours`; the reference's gaps are read by a replay with `neighbour_ev = 6`).
- **Pulled back, first renders failing by check, seconds** not higher than ticket 05's, at both sizes
  (12 photos: 10 to 6 pulled back, 10 to 6 failing, no check up; the seconds on the 12 were lower, a
  machine-load reading).
- **Distance from Simple.** The median not lower than ticket 05's (2.73 on the 97; 2.09 to 3.50 on
  the 12), and photos at 3 or more not fewer.
- **Broken like-ended pairs.** Photos over 1.0 per 10 000 not higher than ticket 05's 12 of 97. The
  12 showed 1 to 2 at `neighbour_ev = 0.5` and 0 at 0.3; if the 97 or the 31 show more at 0.5,
  set 0.3 (it is in the table) and measure again before giving up the key.
- **The panel**, as ticket 40 has it: casts on fewer photos than ticket 05's panel and a fault of
  any kind on no more. A key the panel does not bear out goes back to its neutral value
  (`loss` first: it is the weakest), the code stays, the Result says which and why.
- **Neutral.** With every key neutral, Auto's pins read 0 changed; a saved Style's fit is today's at any
  value; Simple's full pins read 0 changed.

## What this page does not show

- The replay of the 97 and the full-size run of the 31 under the best arm: not run (load, one
  process at a time). 12 photos and 6 photos are the evidence.
- `sweeps = 2` with a different search; it was tried once as the ticket describes it.
- A touch share other than 0.10, and gaps counted in controls other than `exposure`.
- The first, rejected attempts' own gaps (the large ones of F62): they are not in the sidecar.
- A panel.

## The prototype and its files

`out-engine/fit/proto/`: `ref` (unchanged copy of `out-engine/tree/base`), `all` (the four keys),
`cfg/<arm>/` (one configs folder per arm), `mkarm.sh`, `multi.py` and `runmulti.sh` (the arms in
one process), `arm_report.py` and `table.py` (the numbers), `synth.py` (the made-up pictures),
`out/` (every arm's run, `sheets/`, `arms-table.md`, `full6-*`). Every run printed
`autoedit.__file__` from the copy it used. The masks of every run came from the shared mask cache
through the run folder's `.autoedit-masks` link; no mask was made for these photos beyond the
cache's own growth.

## Result

Ticket 40, 2026-12-15. Built behind `[fit]` and `neighbour_ev` in `auto.toml` (Auto only, unreleased;
Simple and saved Styles unchanged, checked by Simple's quick pin). Packaged values after the panel:
`hold = "range"`, `loss = "plain"` (the neutral value), `neighbour_ev = 0.5` on landscapes.

| Measure | Ticket 05 | F138 | Bar |
|---|---|---|---|
| Replay of the 97 (tree f138, `loss = "width"`): pulled back, first renders failing | 46, 46 | 26, 26 | not higher: met |
| Replay: median distance from Simple, share at 3 or more | 2.73, 47 % | 2.36, 41 % | |
| Replay: photos over 1.0 broken like-ended pairs per 10,000 | 12 | 3 | |
| Replay: unasked controls moved by more than 50 | 6 | 1 | none: missed |
| Regions that touch: photos, largest exposure gap at the end | – | 91, 0.50 EV | 0.5 or under: met |
| The 31 at full size: contrast share of the way | 1 % | 26 % (21 % with `width`) | 25 %: met (50 % on the replay of the 97: missed, 8 %) |
| The 31: brightness share, frame / land / sky | 0 % / 94 % / 1 % | 0 % / 92 % / 4 % | 90 %: missed |
| The 31: median distance from Simple, photos at 3 or more | 2.30, 13 | 1.92, 8 | |
| The 31: failing exports; folder seconds (load differs) | 0; 6,595 | 0; 1,820 | |
| Expert's edit, Play Raw (20 of 30 aligned): distance, share closed | 10.8, 37 % | 11.0, 35 % | Simple 11.7, 34 % |
| Panel, Simple against Auto, two blind sheets: photos with an Auto fault | 15 and 15 (12 on both) | 10 and 12 (7 on both) | no more: met |
| Panel: photos with an Auto colour cast | 3 and 3 | 5 and 5 | fewer: missed |
| Panel: hard mask edge, blotch on Auto's side | 3+5, 4+0 | 0, 0 | |

The panel judged the `loss = "width"` renders. On the 31, `plain` and `width` differ plainly on one photo,
on which neither judge named a fault, so the panel stands for both. `loss` went back to its neutral value
because `plain` goes further toward contrast (26 % against 21 %). `hold = "range"` and `neighbour_ev`
stay: with them the panel names fewer faults of every kind except casts, and fewer renders are pulled
back. That is a decision of the unattended run, recorded for the owner (O12, O13). The casts did not fall,
so the acceptance is not met, and contrast and the sky's brightness stay far from their aims. The fit
can only trade between the controls it has. F139 (colour) was closed without a build (ticket 41).
