# F71. Simple on night frames

Status: opt-in trial built 2026-12-13. Defaults unchanged. The original measurements below come from runs made for the 2026-12-06 spec
on a scratch copy of `src/` at commit 6c3ed15: Simple as it is, and two prototypes of the change
on further copies (V1 and V2, section 3). Size M. Plan entry: [FEATURE_PLAN.md](../FEATURE_PLAN.md),
the table and "Next", item 1. Origin: decision O6 of [F61](F61-style-round-two.md), which calls
Simple "Standard", with the numbers of the Blue hour round's points 3 and 9 there.

In this spec a **night frame** is F71's (section 2). In the code, the rules, the sidecar and the
docs it is **after dark** (`after_dark`), because F31 already calls its own test a night frame
("Taken without the owner", "The name").

## Goal

Simple edits a night frame as it edits a dim day: it lifts the shadows toward a mid-tone
foreground. The 16 night originals of F61's Blue hour round are FiveK RAW files labelled night,
outdoors, each with its retoucher's version. They were the round's tuning photos; the round's
independent checker sorted them 10 night, 4 twilight, 1 sunset, 1 other. On them Simple does what
O6 says:

1. **It marks a black sky for review.** 2 of the 16, with stub regions and with SAM 3's alike:
   "shadow clipping 18.4 %" and "25.7 %" (SAM 3: 18.0 % and 24.7 %). The rule is absolute: more than
   12 % of the edited frame under the shadow level (luma 0.02) is a review, whatever the original
   held. These two originals hold 52.5 % and 51.6 %, so Simple had halved the black and was marked
   for the half it left. By the same rule 8 of the retoucher's 16 versions would be marked.
2. **It lifts the night to a grey.** On the 11 frames that section 2 calls night frames, medians,
   with SAM 3 regions:

   | | Sky (7 frames have one; in brackets the median of each frame's ratio to its original) | Sky under the shadow level | Darkest tenth (p10) | Median (p50) | Frame under the shadow level |
   |---|---:|---:|---:|---:|---:|
   | Original | 0.034 | 8.1 % | 0.015 | 0.043 | 25.6 % |
   | Simple | 0.061 (2.36 times) | 0.0 % | 0.036 | 0.111 | 1.9 % |
   | Retoucher | 0.029 (0.73 times; 6 frames, one is cropped) | 46.0 % | 0.010 | 0.073 | 21.4 % |

   Simple also lands the frame 0.80 EV above the camera's own rendering of it (the preview embedded
   in the RAW file; median over the 11, SAM 3), 0.67 EV with stub regions.

Most of the lift is `shadows_ev`, the black-pinned shadow lift. Applied op by op to the analysis
picture of the night frames with a sky, it gives 55 to 67 % of the sky's lift, the
`shadows`/`blacks` pair 20 to 30 %, `exposure` 10 to 20 %; the tone curve takes back 0.5 to 1
level.

After F71:

1. **Simple knows a night frame** from the light on the land at capture (the capture EV100 from
   EXIF and the frame's median) and a dark top third. A frame without EXIF is never one.
2. **On a night frame Simple's shadow lift goes half as far** (proposed; decision D1). Medians on
   the 11 night frames with SAM 3 regions: sky 0.049 (1.62 times the original), 0.4 % of it under
   the shadow level, darkest tenth 0.022, median 0.073, 7.8 % of the frame under the shadow level.
   The frame lands 0.04 EV above the camera's rendering (0.10 EV with stub regions).
3. **A black sky is no reason for review.** On a night frame the absolute shadow rule is off. The
   rule against added black (0.5 % of the frame, in luma and in any RGB channel) stays, and so does
   the rule against a dark original made darker. With the half lift: 0 of 16 marked, stub and SAM 3.
4. **The app agrees with the engine.** `web/jobs.py::_safety` marks any export with more than 12 %
   under the shadow level that the engine did not mark. After the engine's change it would mark
   4 (SAM 3) or 5 (stub) of the 16, where it marks 2 today. It stops judging what the engine judged.
5. **The sidecar says so.** `global_stats.after_dark` is 1, and a note says why the lift is less.

A frame that is not a night frame is edited and judged as today, and its image is the same bytes.
Measured: the 5 of the 16 that are not night frames, same bytes under both prototypes (stub and
SAM 3 per photo, stub in a folder run); under V2, the stub run of `test-corpus` (same bytes) and the
Dolomites tone report (110 RAW files, none a night frame: every row as today but for its timings).

Points 1, 3, 4 and 5 change no pixel. Point 2 changes default pixels on night frames: it needs the
Checker's blind contact sheet and the owner's vote (AGENT_ROUTING.md). Point 3 is in
`edit/gates.py`, a protected area: this spec is the Planner's, and the Checker reviews the diff.
`quality.toml` is not touched.

## Decisions

### For the owner

Listed, not taken. Nothing is built before the owner answers D1 to D6. Each row says what was
measured and what this spec proposes.

| | Question | What was measured | Proposed |
|---|---|---|---|
| D1 | **What Simple does to a night frame.** (a) Today's lift: F71 is then points 1, 3, 4 and 5 only, no pixel changes and no vote. (b) The lift halved (V2). (c) No lift (V1) | Section 3. In short: V2 marks none and adds no black by the tone report's own flags, with stub and SAM 3; it lands at the camera's brightness. V1 is marked 4 times with stub regions and pushes black into clipping on 2 plain stub exports. Under the stub, V2 also turns 0.6 to 1.9 % of a night frame's pixels black (see D6) | (b), settled by the blind vote of D4 |
| D2 | **Which frames are night frames.** The rule of section 2: light on the land at most 2 EV and a top third with a median of at most 0.10, or light at most −6 EV. A dusk frame whose sky has gone dark counts | Section 2: 9 of the 10 frames sorted night, 2 of 4 sorted twilight, all 6 of the owner's high-ISO night frames, no frame of the Dolomites or Swiss daytime folders. Also 8 of 36 twilight frames of F61's twilight round and 6 of 16 twilight frames of F62's development photos, all with a dark top third | The rule as measured. Stricter: `max_light_ev = 1` (7 of 10 sorted night, 6 of 36 twilight) |
| D3 | **Where the review rule changes.** On night frames only, or on every frame: the absolute shadow rule replaced everywhere by the rule against added black | Night frames only: section 4. Every frame was not measured: in the 1,048 photos scanned, 2 Dolomites and 24 Swiss daytime originals already hold more than 12 % under the shadow level, and how many of those Simple marks today was not counted | Night frames only |
| D4 | **Which photos the blind sheet shows, and the bar.** The 17 photos of F61 round two's held-back Blue hour set that the checker sorted night, plus the owner's 6 high-ISO night frames: Simple today against F71, one sheet with SAM 3 regions and one with stub regions | None of the 23 was used to choose a number here. F62 already counts all 17 as used ("F61 holdout blue_hour" in its release planning), so no Auto round loses a photo; 8 of them are among F62's development photos and have been rendered by Auto's tools. F61 kept the held-back photos shut: opening them is one-way | These 23, and F62's bar: F71 preferred on at least 70 % of the decided photos, at least 10 decided, clearly worse on none |
| D5 | **The night-sky setting (F31).** With it on, a frame F31 calls night (median at most 0.25, ISO at least 1600) takes F31's own blocks, which lift by fixed amounts (`shadows_ev` 0.3, the sky 0.4). F71's factor is not in them | Not measured: F31 is off by default | Leave F31 as it is |
| D6 | **The stub's regions on a night frame.** The stub finds "skin" and a "subject" on 12 of the 16 (a subject over a fixed 38 % of the frame, skin over 5 to 59 %) and edits them with local contrast and clarity. Today's full lift hides what that does to near-black pixels; half the lift does not. (a) Accept. (b) On a night frame, the stub's regions take no edit | Section 3: with stub regions V2 turns 0.6 to 1.9 % of the pixels newly black on 6 of 7 frames checked (today 0.0 to 0.7 %), with SAM 3 regions none (at most 0.37 % in one channel). With no regions at all, the tone report's pixel audit finds no new black on those 7 under V2. (b) was not measured as a change | (a), judged on the stub sheet of D4. If that sheet shows black specks, (b) is the next step |

### Taken without the owner

| Decision | Chosen | Reverse it by |
|---|---|---|
| What the detector reads | The frame's median and the median of its top third (`lum_p50`, `band_top_p50`), not the foreground's median. Both are measured without masks, so stub and SAM 3 give the same verdict | Read `fg_p50` in `night.is_after_dark` |
| A frame without the light | Without a capture EV100 in EXIF, or without the newer stats (`pro_stats_valid`), a frame is never a night frame. `test-corpus` has no EXIF, which is also why its exports stay the same | Nothing: the light cannot be known |
| Where the flag lives | A stat, `GlobalStatsModel.after_dark` (0.0 or 1.0), set in `pipeline.py` right after the stats are computed, on the stats Simple uses and on Auto's candidate stats alike. The rules read it as a variable; the gate reads it from the original's stats | Remove the field: the rules lose the variable |
| Where the factor lives | In the nine rule lines, written as `(1 - 0.5 * after_dark) * (...)`, as `rules.toml` writes its other constants. At `after_dark = 0` the factor is exactly 1.0, so every other frame keeps its numbers to the bit | A key `[after_dark] lift` read into the rule context: a change to `rules.py` |
| What the gate changes | On a night frame both absolute shadow checks are skipped: the warning and penalty above 6 %, the review above 12 %. The checks for added black, added highlights, saturation, the oversaturation gate's work and a dark original made darker run as today | Delete the `if` in `gates.assess` |
| The app's own check | `_safety` reads the post-edit stats only for a result that has none from the engine, which is what its comment says it is for. With the default thresholds the engine's own triggers already cover the app's two numbers (highlight 0.05 against 0.06; shadow 0.12 against 0.12), so no verdict on a frame that is not a night frame changes | Restore the fallback for every result |
| The name | `after_dark` for the stat, the `[after_dark]` table, `night.is_after_dark` and the note. "Night frame" stays F31's: `pipeline.py`'s local `night_frame` is F31's test, and with the night-sky setting on every sidecar says "night sky: a night frame" or "not a night frame". F71 catches 11 of the 16 and F31's test 4, with 1 in both, so under one name 10 sidecars would say "not a night frame" beside F71's note | Rename to `night_frame`, and reword F31's note |
| The note | On a night frame, "N% shadows crushed → lifted" gives way to "after dark (light on the land −2.5 EV, top third 0.01): shadows lifted less, the sky's black kept". With D1 (a): "after dark (…): its black is not counted against the edit" | `notes.py` |
| Sidecars | Every sidecar gains `"after_dark"` in `global_stats`, 0.0 on other frames. Images stay the same bytes; sidecar bytes do not | Leave the field out of the dump when it is 0 |
| What F71 leaves alone | The LLM path (it sees the new stat with the others), the looks, Auto's goals and scenes, F31's test and blocks, `quality.toml` | — |

## Design

### What ran before this spec

- **The code.** A copy of `src/`, `scripts/` and `tests/run_all.py` at commit 6c3ed15, and two more
  copies with the prototypes: V1 (no lift on a night frame) and V2 (the lift halved). Each prototype
  is the stat, the detector, the night rule in `gates.assess` and the factor in the nine rule lines.
  Neither has the app's change, the note or the `[after_dark]` keys (its thresholds were
  constants).
- **The photos.** The 16 night originals of F61's Blue hour round with the retoucher's versions
  (16-bit ProPhoto TIFFs, converted to sRGB for measuring). The owner's 6 high-ISO night frames
  (ISO 6400 to 12800) from the Swiss folder. For the detector, a scan of 1,048 photos (section 2).
- **Regions.** Stub regions, and SAM 3 regions read from the round's mask cache, so no model ran.
  Renders one photo at a time as Photo editor makes them, and `autoedit run` folder runs with the
  stub.
- **The checks.** The engine's review verdict, the app's `_safety` on the same sidecars, the tone
  report (`scripts/tone_report.py --render`) on the night originals and the Dolomites folder,
  `tonemetrics.compare` on the plain exports' sidecars, and a count of pixels newly under the
  shadow level as `quality.py`'s pixel audit counts them.

### 1. What Simple does to a night frame today

**The review marks.** `gates.assess` warns above 6 % of the output under the shadow level and
takes up to 0.30 off the score; above 12 % it is a review whatever the score. On the 16: 2 marked,
both for that rule (score 0.65), the same 2 with stub regions (folder run and per photo) and with
SAM 3's. 14 of the 16, every night frame among them, also carry "oversaturation gate worked hard"
(41 to 96 % of the frame), a warning that costs 0.05 and marks nothing.

The retoucher's versions, measured the same way: 8 of 16 have more than 12 % under the shadow
level, from 21 % to 60 %. A finished night photo is often black over a fifth of the frame.

**The lift.** The table under "Goal". On the three darkest skies, the sky's share under the
shadow level goes from 68 to 89 % to 1 to 33 %. The retoucher's sky is darker than the original
on 4 of the 6 frames whose sky can be compared, and lighter on 2.

**What does it.** A night frame's foreground median lies far below the 0.45 that Simple's global
blocks lift toward, so the lifts run high. With SAM 3 regions, `shadows_ev` is at its ceiling (1.2:
1.5 at Simple's strength of 0.8) on 5 of the 11 night frames and above 0.4 on 10; the
`shadows`/`blacks` pair is at its ceiling (36) on 9 and at 31 to 36 on the other 2. `shadows_ev`
gains most near black, which is what lifts a black sky.

### 2. Which frames are night frames

**The light on the land.** Auto's scene check already reads it: the capture EV100 from EXIF plus
`log2` of the frame's linear median over 0.18. Night frames sit low, but light alone does not part
night from dusk: on the 16, the frames sorted night lie between −3.2 and +1.3 EV, those sorted
twilight between −5.8 and +0.4, the sunset at −2.9.

**The top third.** What parts them is the sky: the night frames F71 catches have a top third with a
median of 0.008 to 0.072; the two twilight frames it leaves out, 0.126 and 0.133; the sunset 0.123;
the "other" frame 0.145. The one night frame it leaves out has a bright top third (0.354). A dusk
frame of the Dolomites with light on the land at 0.95 EV is left out by its top third (0.207).

**The capture EV.** It keeps day frames out where the frame alone would not: a car interior shot by
day is as dark as night in the picture (top third 0.006), but its capture EV100 is 12.0 and its
light on the land 3.7 EV.

**The deep branch.** The owner's high-ISO night frames lie at −9.6 to −11.1 EV, and 5 of the 6
have a top third brighter than 0.10 (0.111 to 0.227). Light at most −6 EV is night whatever the
top third.

The rule, in `night.py`:

```python
def is_after_dark(g, exif, cfg) -> bool:
    """After dark (F71): little light on the land at capture and a dark top third, or very little
    light. Needs the capture EV100 from EXIF and the newer stats; without them, never. Not F31's
    night frame (`is_night`)."""
    ev = (exif or {}).get("capture_ev100")
    if ev is None or not g.pro_stats_valid:
        return False
    light = ev + math.log2(max(float(srgb_to_linear(np.float32(g.lum_p50))), 1e-7) / 0.18)
    return light <= cfg["deep_light_ev"] or (light <= cfg["max_light_ev"] and g.band_top_p50 <= cfg["max_top"])
```

**The scan.** The analysis picture of each photo (RAW files half size, as F51 develops them for
analysis), its stats at 1,536 px and its EXIF:

| Photos | How many | Night frames |
|---|---:|---:|
| The 16 night originals, sorted night | 10 | 9 |
| The same, sorted twilight | 4 | 2 |
| The same, sorted sunset and other | 2 | 0 |
| F61's twilight round, other frames sorted twilight | 36 | 8 |
| F62's development photos labelled twilight | 16 | 6 |
| F62's development photos labelled daylight, mist, sunset | 68 | 0 (9 have no EXIF light) |
| Dolomites, `curated-dolomites-summer-2026/selected_raw` | 110 | 0 |
| The owner's Swiss folder, daytime | 794 | 0 |
| The owner's Swiss folder, night (ISO 6400 to 12800) | 6 | 6 (5 by the deep branch) |
| `test-corpus` | 2 | 0 (no EXIF) |

How the counts move with the two thresholds (the night originals sorted night / F61 twilight /
F62 twilight / Swiss daytime):

| `max_light_ev`, `max_top` | Night | F61 twilight | F62 twilight | Swiss daytime |
|---|---:|---:|---:|---:|
| 1.0, 0.10 | 7 | 6 | 6 | 0 |
| **2.0, 0.10** | **9** | **8** | **6** | **0** |
| 3.0, 0.10 | 9 | 8 | 6 | 0 |
| 4.0, 0.10 | 9 | 8 | 6 | 1 (the car interior) |
| 2.0, 0.08 | 9 | 5 | 5 | 0 |
| 2.0, 0.12 | 9 | 9 | 7 | 0 |

**The keys**, a new table in `rules.toml`, read as `[night_sky]` is read
(`rules_mod.block(rules, "after_dark", night.AFTER_DARK_DEFAULTS, night.AFTER_DARK_RANGES)`):

```toml
# After dark (F71). Little light on the land at capture (capture EV100 + log2 of the frame's
# linear median over 0.18) and a dark top third, or very little light whatever the top third.
# Without EXIF a frame is never after dark. The rules read the stat `after_dark`.
[after_dark]
max_light_ev  = 2.0    # EV; the frames sorted night lie at -3.2 to +1.3
max_top       = 0.10   # median of the top third; night skies 0.008 to 0.072, dusk 0.12 and up
deep_light_ev = -6.0   # EV; night whatever the top third (high-ISO night skies, -9.6 to -11.1)
```

Ranges: `max_light_ev` −10 to 8, `max_top` 0 to 0.5, `deep_light_ev` −20 to 0; a value outside
is refused at start, as F31's keys are.

### 3. The lift on a night frame

In each of `[people.global]`, `[landscape.global]` and `[other.global]`, three lines take the
factor: `shadows_ev`, `shadows`, and the part of `blacks` that pairs with `shadows` (the
`- clamp(shadow_clip * …)` term), so the pair stays matched and black stays pinned:

```toml
shadows_ev = "(1 - 0.5 * after_dark) * (<today's expression>)"
shadows    = "(1 - 0.5 * after_dark) * (<today's expression>)"
blacks     = "<today's first term> - (1 - 0.5 * after_dark) * clamp(shadow_clip * …)"   # inside the same if()
```

`exposure`, the tone curve and every region block stay as they are. Under V1 the factor is 1.0
instead of 0.5; under D1 (a) the lines do not change.

**What the three treatments do**, on the 16 night originals (11 of them night frames):

| | Today | V2: half lift | V1: no lift |
|---|---|---|---|
| Marked for review by the engine, stub / SAM 3 (V2 and V1 with the rule of section 4) | 2 / 2 | 0 / 0 | 4 / 0 |
| …and by the app's own check on top, without section 5 | 0 / 0 | 5 / 4 | 5 / 7 |
| Sky, median of 7 (SAM 3) | 0.061 | 0.049 | 0.037 |
| Frame under the shadow level, median of 11 (SAM 3) | 1.9 % | 7.8 % | 19.9 % |
| Median (p50), median of 11 (SAM 3) | 0.111 | 0.073 | 0.047 |
| Against the camera's rendering, median of 11, SAM 3 / stub | +0.80 / +0.67 EV | +0.04 / +0.10 EV | −0.58 / −0.57 EV |
| Plain exports pushed into shadow clipping (tone report's flag, from the sidecars), stub folder run / SAM 3 | 0 / 0 | 0 / 0 | 2 / 0 |
| Pixels newly under the shadow level, full size, on the 7 night frames whose V2 proposal the tone report pulled back, stub regions | luma 0.0 to 0.7 %, a channel 0.0 to 1.5 % | luma 0.0 to 1.9 %, a channel 1.8 to 5.1 % | not counted |
| The same, SAM 3 regions | luma 0.00 %, a channel at most 0.17 % | luma 0.00 %, a channel at most 0.37 % | not counted |
| Tone report (`--render`, stub): dark→darker, pushed into clipping, shadow clipping, hard failures | 0, 0, 0, 0 | 0, 0, 0, 0 | 0, 0, 0, 0 |
| …proposals the report's safety blend pulled back | 7 of 16 | 10 of 16 | 11 of 16 |

The retoucher, for comparison: sky 0.029, frame 21.4 % under the shadow level, median 0.073.

**Reading it.**

- V1 keeps the night's black but leaves the frame darker than the camera's rendering, and with
  stub regions the people block's other ops then add black: 4 review marks for added clipping, and
  2 plain exports the tone report's flag would call shadow clipping (+1.06 and +2.56 points).
- V2 lands the frame at the camera's brightness and at the retoucher's median, keeps four times as
  much of the night's black as today (7.8 % against 1.9 %), and trips no flag, by the engine's
  rules or the tone report's.
- **The new black under the stub.** The tone report's pixel audit counts a pixel that falls under
  the shadow level as new black, even when far more pixels leave it. The stub finds skin and a
  subject on 12 of the 16 originals and edits them with local contrast and clarity (the subject is
  a fixed 38 % in the middle of the frame, with contrast +3.2 and clarity +3.4; the skin covers 5 to
  59 %). Today's full lift raises the near-black
  pixels first and hides it; with half the lift, those edits take 0.6 to 1.9 % of the pixels under
  the level on 6 of 7 frames. With no regions at all, the audit finds no new black on the same 7,
  today or under V2; with SAM 3's regions, none. This is D6.
- **The tone report passes every treatment** because its safety blend steps a failing proposal
  back toward the original: on 7 of 16 today, 10 under V2 (4 of them to the original itself), 11
  under V1. An export of `autoedit run` has no such blend. So the plain exports were judged as
  well, from their sidecars with the report's own `compare`, and acceptance check 5 keeps that.

**The owner's 6 high-ISO night frames** (all night frames by the rule; stub regions, scene
landscape): today none is marked, and Simple lifts their median from 0.12 to 0.23 (median of the 6)
and leaves 0.0 to 0.9 % of the frame under the shadow level. V2: median 0.19, none marked, no tone
flag. V1: 0.16.

### 4. The review rule

`edit/gates.py::assess`, after `hi, lo = …` (protected: the Checker reviews):

```python
    # F71: after dark, a frame's black belongs to the night. Its absolute shadow checks are off;
    # added black (the source-relative checks above) and a dark original made darker still count.
    after_dark = float(getattr(pre, "after_dark", 0.0)) > 0
```

and `lo > t["shadow_clip"]` and `lo > t["review_shadow"]` each gain `not after_dark and`. Nothing else
in the function changes, and `quality.toml` does not change.

Today's pixels under this rule (D1 (a)): the engine marks none of the 16, but the app's check
still marks the same 2 (18.4 % and 25.7 % under the shadow level). Section 5 is needed for any
answer to D1.

### 5. The app's check

`web/jobs.py::_safety`:

```python
def _safety(result) -> tuple[str, str]:
    """'Needs review' verdict from the post-edit gate (measured on the EDITED output, not the
    source). The pipeline already recomputes output stats + a quality score; trust that."""
    if getattr(result, "needs_review", False):
        return "review", getattr(result, "review_reason", "") or "quality gate"
    if getattr(result, "post_edit_stats", None) is not None:
        return "finished", ""       # the engine judged the edited output (F71)
    # fallback for results that predate the post-edit gate
    post = getattr(result, "global_stats", None)
    ...
```

With the default thresholds this changes no verdict on a frame that is not a night frame: the
engine reviews above 5 % highlight clipping and above 12 % shadow clipping itself.

### 6. What the sidecar says

- `contract.py`: `after_dark: float = 0.0` in `GlobalStatsModel`, after `pro_stats_valid`, with a
  comment: "1 after dark (F71): little light on the land at capture and a dark top third; not F31's
  night frame".
  An older sidecar without it reads 0.0.
- `pipeline.py`, right after `gstats, region_stats = stats_mod.compute(…)` and after
  `candidate_stats = stats_mod.compute(…)`: when `night.is_after_dark(gstats, proxy.exif,
  self.after_dark_cfg)`, both are copied with `after_dark = 1.0`. Auto swaps in its candidate
  stats when a scene of its own is released; the gate then reads those, so both carry the flag.
  The block is read in `Pipeline.build` beside `night_cfg`. The pipeline's order does not change.
- `notes.py::build_notes`: on a night frame the line of the table "The note" replaces "N% shadows
  crushed → lifted". The light and the top third are computed again from the stats and the EXIF the
  note already has; the note's light is rounded to 0.1 EV.

### 7. Under Auto, and with the night-sky setting

- **Auto.** Auto's own light check puts a night frame under "twilight" (light on the land at most
  5.0 EV), which is not released, so Simple makes the edit and F71 applies. When Auto's twilight is
  released, Auto's goal edits the frame; the gate still reads the flag (section 6).
- **F31.** With `--night-sky` on, a frame F31 calls night takes F31's own blocks, and F71's factor
  is not in them (D5). Under Simple its scene reads `night`; under Auto it reads twilight ("Known
  limits"). The two tests stay apart: F31's is for astro work
  (median at most 0.25 and ISO at least 1600), F71's for a dark sky. On the 16 they agree on 1 frame
  (`night.is_night` holds for 4 of the 16, each at ISO 1600; F71 catches 1 of those 4).

### Rules for the Builders

- **Two night tests, two names.** `pipeline.py`'s local `night_frame` is F31's test and stays as it
  is; F71's flag is `after_dark` everywhere.
- **`edit/gates.py` is protected.** T2 changes exactly the lines of section 4, and T3 is its check.
- **A frame that is not a night frame keeps its numbers to the bit.** Every existing golden test
  stays green without a change to its expected values. A test that needs a new expected value is a
  stop-and-report.
- **Tests use the stub only.** No test loads a model or reaches the network. A night frame in a
  test gets its light as `tests/test_scene_lighting.py` does, with `Image(rgb=…,
  exif={"capture_ev100": …})`.
- **No home-folder path** in a test or a doc; stand-ins as in F68.
- **No edit outside the task's files.** When a test of another area fails, stop and report.

## Files

`src/autoedit/night.py`, `contract.py`, `pipeline.py`, `notes.py`, `edit/gates.py` (protected),
`web/jobs.py`, `configs/rules.toml`; `tests/test_after_dark.py` (new), `tests/test_quality_gate.py`,
`tests/test_rules.py`; `CHANGELOG.md`, `APP_GUIDE.md`, `ARCHITECTURE.md`, `GLOSSARY.md`,
`docs/FEATURE_PLAN.md`, this spec.

No new dependency, no new setting, no new route, no change to `quality.toml`, `ops.py` or the
pipeline's order.

## Config keys

| Key | Where | Default | Range |
|---|---|---|---|
| `max_light_ev` | `[after_dark]` in `rules.toml` | 2.0 | −10 to 8 |
| `max_top` | `[after_dark]` | 0.10 | 0 to 0.5 |
| `deep_light_ev` | `[after_dark]` | −6.0 | −20 to 0 |
| The factor 0.5 | Nine lines of `[people.global]`, `[landscape.global]`, `[other.global]` | 0.5 (D1) | 0 to 1 |
| Stat `after_dark` | `GlobalStatsModel`, readable by every rule | 0.0 | 0 or 1 |

## Tasks

Tiers as in [AGENT_ROUTING.md](../AGENT_ROUTING.md). T1 to T4 change no pixel; T5 to T9 wait for
the owner's answer to D1 and change pixels only on night frames.

| Task | Tier | What | Proof |
|---|---|---|---|
| T0 | The session | Both suites, and the hashes of a stub run of `test-corpus`, the Dolomites tone report and the night originals' tone report, all before T1 | The numbers, kept for acceptance checks 1 to 5 |
| T1 | Builder (Sonnet, medium) | Sections 2, 5 and 6: `night.py` (`is_after_dark`, `AFTER_DARK_DEFAULTS`, `AFTER_DARK_RANGES`), the `[after_dark]` table, `contract.py`, `pipeline.py`, `notes.py`, `web/jobs.py`; tests 1, 4, 5, 6 and 7 | `PYTHONPATH=src python3 -m pytest tests/test_after_dark.py tests/test_quality_gate.py tests/test_jobs.py tests/test_night_sky.py tests/test_pipeline.py -q`, then the same files with `.venv/bin/python tests/run_all.py` |
| T2 | Builder (Sonnet, medium), after T1 | Section 4 in `edit/gates.py` and test 3 | The command of T1 |
| T3 | Checker (Opus, high) | The diff of T1 and T2 against sections 2, 4, 5 and 6 and `CLAUDE.md`. In particular: the gate's change is the `if` and nothing else; both stats objects carry the flag; `_safety` falls back only without post-edit stats; no expected value of an existing test moved; a frame without EXIF is never a night frame | Findings as `file:line` |
| T4 | The session | Acceptance checks 1 to 3 and 6 with T1 and T2 in (no pixel changes yet); then the stub run's images are the same bytes as at T0 | The checks |
| T5 | Builder (Sonnet, medium), after the owner's answer to D1 | Section 3: the factor in the nine lines, and test 2. Under D1 (a), no T5 | `PYTHONPATH=src python3 -m pytest tests/test_rules.py tests/test_after_dark.py -q`, then both suites |
| T6 | The session | Acceptance checks 1 to 6 with T5 in, and the walk: the 16 night originals as a folder in the app with the stub, **Edit 16 photos** under Simple: no photo is to look at, and a night frame's sidecar holds the note | The checks; the folder's Done line |
| T7 | Checker (Opus, high) | The blind contact sheets of D4: `scripts/contact_sheet.py --panel` with `--best` the configs at T4 and `--candidate` the configs at T5 (T5 changes only `rules.toml`), once `--backend sam3` and once `--backend stub`, one SAM 3 job at a time. The reference column: the retoucher's version for the FiveK photos, `camera` for the owner's. Judged blind, with defects named | The verdict per photo, then `--tally` |
| T8 | The owner | The vote on the same sheets | D4's bar |
| T9 | Tweaker (Haiku, low), then the session | The docs (below), the plan's row and a "Result" section here, the commit block | `python3 scripts/check_public_repo.py` |

The docs: `CHANGELOG.md` (an F71 section), `APP_GUIDE.md` (a sentence in "Safety layers" beside the
darkness-regression gate: after dark, a frame's black is not counted against the edit, and Simple
lifts it less), `ARCHITECTURE.md` (the `night.py` paragraph gains F71's test and the stat),
`GLOSSARY.md` (**After dark**, F71's test, set apart from F31's night frame).

## Tests

1. **The detector** (`tests/test_after_dark.py`). A table of (capture EV100, frame median, top
   third, `pro_stats_valid`) → verdict, on both sides of each of the three keys; no EXIF → no; no
   pro stats → no; a key outside its range refused. Reversion: return `True` from the light branch
   alone, and the dusk case fails.
2. **The lift is halved, and only on a night frame** (`tests/test_rules.py`). For each of the three
   scenes, the shipped rules on one set of dark stats with `after_dark` 0 and 1: `shadows_ev`,
   `shadows` and the pair's term of `blacks` are halved, every other op is equal, and at 0 the
   values equal pinned numbers from T0. Reversion: drop the factor from one block's `blacks`.
3. **The gate** (`tests/test_quality_gate.py`). A night frame with 52 % of the original and 40 % of
   the output under the shadow level: not marked. A night frame that goes from 10 % to 11 %: marked
   for added black. A frame that is not a night frame, 52 % to 40 %: marked as today, "shadow
   clipping 40.0 %". Reversion: drop `not night and` from one check.
4. **The app** (`tests/test_quality_gate.py`, beside `test_jobs_safety_reads_post_edit`). A result
   with post-edit stats at 40 % under the shadow level and no mark: finished. A result without
   post-edit stats and with 20 % in its global stats: review, as today.
5. **The pipeline** (`tests/test_after_dark.py`). A synthetic frame with a black top third and a
   lit lower half, with a capture EV100 of 7: `after_dark` 1 in the sidecar, the note, not marked.
   The same pixels with a capture EV100 of 14: `after_dark` 0, and the image's bytes equal the
   bytes of the same render with the flag forced off.
6. **The note** (`tests/test_after_dark.py`). On a night frame the after-dark line is there and the
   "crushed → lifted" line is not; elsewhere as today.
7. **Old sidecars.** A sidecar written before F71 loads, with `after_dark` 0.0.

## Acceptance checks

1. Both suites green: `PYTHONPATH=src python3 tests/run_all.py` and
   `PYTHONPATH=src .venv/bin/python tests/run_all.py`, against the counts of T0 plus F71's tests.
   No edit to `src/` or `tests/` while a suite runs.
2. `autoedit run ./test-corpus <a scratch folder> --backend stub` completes with sidecars and a
   manifest, and its two images hash as at T0.
3. `PYTHONPATH=src python3 scripts/tone_report.py curated-dolomites-summer-2026/selected_raw --render
   --fail-on-regression`: 0 dark→darker, 0 pushed into clipping, 0 shadow clipping, 0 hard failures,
   and every row as at T0 (no Dolomites frame is a night frame).
4. `PYTHONPATH=src python3 scripts/tone_report.py <the 16 night originals> --render
   --fail-on-regression`: 0 dark→darker, 0 pushed into clipping, 0 shadow clipping, 0 hard
   failures. The prototype of V2: all four 0, complete.
5. **The plain exports.** `autoedit run <the 16 night originals> <a scratch folder> --backend
   stub`, and per photo with SAM 3 regions: 0 marked for review, by the engine and by `_safety`;
   0 dark→darker, 0 pushed into clipping and 0 shadow clipping by `tonemetrics.compare` on each
   sidecar's `global_stats` against its `post_edit_stats` (the tone report's own definitions, with
   the thresholds of `quality.toml`); the 5 that are not night frames are the same bytes as at T0.
   `tone_report.py --out` cannot read these folders today ("Found on the way", item 2), hence the
   direct call. And the walk of T6: in the app, no photo is to look at.
6. `python3 scripts/check_public_repo.py` passes, and a search for home-folder paths in the new and
   changed files finds none.
7. The Checker's reports (T3, T7) are clean, or their findings are fixed and checked again.
8. The owner's vote meets D4's bar. Without it, T5 is taken out again and F71 ships as points 1, 3,
   4 and 5.

## Owner steps

1. Answer D1 to D6.
2. The blind vote of T8.

## Known limits and what is not verified

- **EXIF.** A night photo without a capture EV100 (stripped by another app, a scan, a screenshot)
  is not a night frame, and is edited and judged as today.
- **A lit sky at night** is not a night frame: the one frame sorted night that the rule leaves out
  has a top third at 0.354. Its black stays subject to the absolute rule.
- **Dark dusk frames are night frames** (D2): 2 of 4 twilight frames among the 16, 8 of 36 in F61's
  twilight round.
- **The retoucher's night is darker than F71's.** The retoucher keeps 46 % of the sky and 21 % of
  the frame under the shadow level; V2 keeps 0.4 % and 7.8 %. Deeper than the original is refused
  by the rule against added black and by the tone report's shadow flag, and F71 keeps both.
- **Sodium casts and lifted noise**, the round's other night findings (F61, point 9), are not
  F71's.
- **"Oversaturation gate worked hard"** is on every night frame (41 to 96 % of the frame). A
  warning only; not F71's.
- **The stub's regions** (D6): 0.6 to 1.9 % of a night frame's pixels newly black under V2.
- **Measured on 17 night frames**: the 11 of the 16 FiveK originals (older cameras) and the
  owner's 6. No night frame from a phone.
- **SAM 3** regions came from the round's mask cache, made for today's Simple. The masks do not
  depend on the edit, so they hold for the prototypes; no fresh SAM 3 run was made.
- **The app was not walked for this spec.** Its verdict was computed from the sidecars with
  `_safety`'s own rule. T6 walks it, and test 4 holds `_safety`.
- **D3's other answer** (every frame) was not measured.
- **The note's text** was not shown in the app.
- **The night-sky setting under Auto** (F68, "Found on the way", item 9; the F68 session's stub
  runs, not this spec's). A frame F31 calls night is labelled twilight in its sidecar and in the
  Folder while F31's night rules edit it, because Auto's own `classify` gets no night override.
  Under Simple it is labelled night. Were Auto's twilight released, Auto's goal would apply on top
  of the night rules. F71 neither causes nor changes this: its flag and gate do not depend on the
  scene's name, and its factor is not in F31's blocks (D5).

## Found on the way

1. **The app's own check judges again what the engine judged.** `_safety` marks any export with
   more than 12 % under the shadow level, though the engine has its own verdict on the same
   stats. Today it adds nothing with the default thresholds; with F71 it would mark the night
   frames again. F71 closes it (section 5).
2. **`tone_report.py --out` cannot read an `autoedit run` folder.** Its manifest check wants keys
   that `run.json` does not have (`expected`, `complete`, `selected_inputs`, `entries`), and without
   `run.json` it wants a source hash that the sidecars do not record. Seen on three folder runs
   here: 16 of 16 refused each time. Not F71's: a separate fix, for the tone report or for
   `run.json`.
3. **The note "N% shadows crushed → lifted"** is written from the original's stats, whatever the
   rules decided: under V1 it still said "lifted". F71 replaces it on night frames.
4. **F61's ledger says its held-back night photos were never rendered.** All 17 are counted as used
   in F62's release planning, and 8 are among F62's development photos. D4 takes that into
   account.
5. **The stub calls 12 of the 16 night originals "people"**: it finds skin (5 to 59 % of the
   frame) and its fixed subject (38 %) where SAM 3 finds no person. D6.

## Decisions taken without the owner

The trial uses the proposed half lift in the nine global expressions for people, landscape
and other. Select **Gentler night shadows** in Image quality or add `--gentle-nights`. The
switch starts off. The detector requires usable capture EV and image statistics. Its parameters
live in `[after_dark]` in rules.toml. A frame handled by F31 takes F31's rules first. All
review and clipping rules remain in force, including on a dark sky.

## Result of the opt-in trial

On one licensed night image both the stub and local SAM 3 took the trial path. Separate
blind pairs were generated without a vote. One example demonstrates routing and the visible
effect only. The two licensed RAW/JPEG pairs passed the darkening and clipping checks with
the option off and on. Both renders were dimmer than the camera JPEGs. These pairs do not
establish night quality. See `tests/test_night_sky.py` and `tests/test_rules.py`.

D1 to D6, representative night and dusk originals, the full comparison and the photographer's
blind review remain open. Neither a default change nor relaxed review criteria are approved.


## Measured in the F131 programme (2026-12-15, ticket 47)

`gentle_nights` as built, on the 22 frames of the night set (16 tuning originals, the owner's 6 high-ISO
frames), eight arms: the finder (stub, SAM 3) × `gentle_nights` × `denoise`. Nothing was tuned on it.

- The rule of section 2 calls 11 of the 16 tuning originals night frames (the same 11 as this spec's
  table) and all 6 of the owner's frames.
- On the 11: the median EV against the camera's picture goes from +0.76 (stub) and +0.81 (SAM 3) to +0.08
  and +0.13; the sky (6 frames with a SAM 3 sky) is lifted 2.29× and 1.59× (this spec's prototype: 2.36×
  and 1.62×); the median from 0.114 to 0.074 (SAM 3).
- The cost: the share of the frame under the shadow level from 7.9 % to 12.0 % (SAM 3), review marks 2 → 5
  of 11 under both finders (the prototype predicted 0), failing exports 4 → 8 (SAM 3) and 7 → 10 (stub);
  newly black pixels under the stub from a median 0.09 % to 0.67 % of the frame (D6). The gate's hard
  failures and dark-made-darker are 0 in all eight arms on all 22 frames.
- The owner's six, together only: review marks 0 in every arm, the gate 0.
- `denoise` follows ISO, so it gives 0 to 12 of the 16 tuning originals; it measures F7's ISO rule there.
- Three blind development sheets of the 16 (retoucher reference, one judge each, told nothing of the
  setting): `gentle_nights` better / same / worse 3 / 5 / 8 (stub), 2 / 5 / 9 (SAM 3), and 5 / 5 / 6 with
  noise reduction on both sides (SAM 3). The "same" are the 5 frames the rule leaves alone. The defect
  that decides most losses is crushed black (6, 7 and 3); a lamp that lost its light once on each sheet.
  The SAM 3 judge saw no sky glow on either side.

D1 to D6 remain the owner's; no default changes.
