# 28. Scenes: a blue sky before sunrise is twilight

Status: done
Spec: [F62](../F62-auto.md), milestone M1
Who: Builder (Sonnet, medium), then a Checker (Opus, high) on the diff.

**No owner decision blocks the build. One decides how the result is counted (O1).** On the
owner's card folder a timelapse of a lake runs from blue hour to the first sun on the peak. The
owner called 34 of its frames twilight: "dawn before sunrise, land unlit". Auto reads those alone
as `landscape`, the fallback. The 18 frames after them look the same, and Auto reads them alone,
directly, as daylight. Both have one cause. The frames are camera JPEGs, and the levels for the
light on the land were set on RAW files, which the pipeline develops 1.7 stops darker than the
camera renders its JPEG. Read from the RAW file of the same frame, all 34 are twilight today, and
of the 18, 15 are twilight and 3 fall back.

This ticket reads the land of a finished picture 1.7 stops lower where its own sky says dusk. On
the card folder 72 answers change. The owner's 34 go from 0 right to 34. Of the 18, 15 turn
twilight and 3 fall back. No RAW file gets another answer, so nothing moves on the development
set, the 120 or the two trips. The sure and owner labels of the card folder's sample go from 72 of
85 to 79 (92.9 %). On all 147 labels the sample stands at 108 alone (73.5 %) and 113 in the batch
(76.9 %), against the bar of 85 %.

One frame of the 18 is in the random sample with a blind label "daylight, unsure". Counted by
that label, this ticket makes one labelled photo wrong and adds a daylight/twilight swap. Counted
by the owner's rule for the lake run, which the session applied to the 18, it mends one. That is
O1. Every photo set is spent for honest scoring, and only the card folder holds finished pictures
that the rule reaches (O2).

## What to build

**What goes wrong.** `landscape_scene` reads the light on the land off the picture: the capture
EV plus how far the land came out from mid-grey (ticket 02). Under an open sky that light is the
clock. At or below `dusk_land_max_ev` (7.0) the photo is twilight, from `day_land_min_ev` (8.25)
up it is daylight, and between the two it falls back.

The timelapse has 61 frames of one view, ten seconds apart. The camera holds the picture steady
and shortens the shutter as the light rises, a third of a stop at a time. From the first frame to
the last the land's tone stays between 0.22 and 0.24 and the sky's between 0.78 and 0.81. Only the
capture EV moves, from 9.6 to 10.8. At frame 37 the shutter goes from 1/20 s to 1/25 s and the
land's light from 8.19 to 8.51, across the day level. The open-sky branch then answers daylight
("clear blue sky or blue openings between clouds"). The 13 frames before it sit at 8.19 to 8.24,
0.01 to 0.07 stops under the level, and fall back.

**Why the JPEG, and not the RAW file.** Ticket 02 set the three levels on RAW files as the
pipeline develops them, and noted that a camera JPEG sits about 1.5 stops higher. The card folder
holds the RAW file of 1,371 of its 1,581 frames. On 406 of them the Planner developed the RAW
twin and measured both files under the same masks (Comments, "The RAW twins"). The camera renders
the land 1.67 stops brighter in the median, and 1.66 on the frames of the timelapse. So for one
exposure the JPEG's land reads 1.7 stops more light than the RAW file's.

| Frames of the timelapse | Shutter | Land, JPEG | Sky, JPEG | The JPEG today | Land, RAW twin | The RAW twin today | The JPEG with this ticket |
|---|---|---:|---:|---|---:|---|---|
| 1 to 11 | 1/13 s | 7.5 to 7.7 | 11.3 to 11.4 | fallback | 5.8 to 6.0 | twilight | twilight |
| 12 to 23 | 1/15 s | 7.8 to 7.9 | 11.6 | fallback | 6.2 | twilight | twilight |
| 24 to 36 | 1/20 s | 8.2 | 12.0 | fallback | 6.5 to 6.6 | twilight | twilight |
| 37 to 51 | 1/25 s | 8.5 | 12.3 | daylight | 6.8 | twilight | twilight |
| 52 to 61 | 1/30 s | 8.7 to 8.8 | 12.5 | daylight | 7.1 | fallback | fallback |
| two frames of the lake, five minutes later | | 9.3 and 9.4 | 13.1 and 12.8 | daylight | 7.7 and 8.2 | fallback | daylight, as today |

The owner's 34 are frames 3 to 36. The 18 are frames 37 to 54. By eye the first pink reaches the
summit at about frame 47 and is plain from frame 49. Today the JPEG and its RAW twin get the same
scene on none of these 63 frames. With this ticket they do on 61.

**The rule.** A finished picture is a photo that is not a RAW file the pipeline develops itself:
a camera JPEG, an export. The land of a finished picture is read `rendered_ev` stops lower when
both of these hold:

1. **The sky is open.** `cloud_cover` says "open": blue sky, or blue openings between clouds.
2. **The sky itself is at dusk light.** The sky's own light, taken `rendered_ev` lower as well,
   is at or below `dusk_sky_max_ev`. It is measured as ticket 27 measures it: the capture EV plus
   how far the sky came out from mid-grey.

The three levels then decide as they do for a RAW file: twilight at or below the dusk level,
daylight from the day level up, the fallback between the two.

Each condition is there for frames that are not at dusk:

| Without… | …these frames would change | Seen in |
|---|---|---|
| the sky's own light | four frames of a town in evening shade, the sun still on its towers and far houses (they would read as twilight; three are daylight today, one is on the fallback) | card folder, by eye; three without a label, one labelled "not a landscape" |
| an open sky | a grey cloud deck over the sea, labelled mist (it would read as twilight); 13 more mist answers under a dim sky would turn twilight, and 15 frames with a white, clipped sky would turn mist | card folder: 1 label made wrong, 11 scenes taken from neighbours lost |
| a finished picture | every RAW file would be read 1.7 stops lower than the files its levels were set on | the first test below |

**What it cannot do.** The rule lowers one reading and changes nothing else. With less light on
the land a photo can lose daylight, to twilight or to the fallback, and a photo on the fallback or
on mist can become twilight. In principle a sunset can also turn twilight or fall back, and daylight
can turn to the veil mist (the Checker traced these; none happens on any of the five sets). No photo
can become daylight, and no twilight answer can be lost. A
RAW file is never read differently. So the rule cannot call a twilight photo daylight, and a set of
RAW files keeps every answer. The second test below holds the code to this on 3,000 random
frames.

**The two numbers.**

- `rendered_ev = 1.7`. Measured on pairs, not fitted to labels: the median of 406 frames that
  came with both files is 1.67 for the land and 1.66 for the sky. `imageio.py` records 1.4 to
  1.8 for a second camera, and a check on that camera's files gave 1.68 and 1.65 (Comments, "A
  second camera"). It is also where the JPEG and its RAW twin most often get the same scene: 341
  of the 406 pairs for any value from 1.55 to 1.7, against 277 today.
- `dusk_sky_max_ev = 11.0`. The land's dusk level plus four stops. On the 61 frames of the
  timelapse an open sky sits 3.7 to 3.8 stops over the unlit land in the JPEG, and 3.7 in the RAW
  twin. This number was set after the frames it has to part had been seen, so the card folder
  does not test it (Comments, "How the rule was kept from fitting one set"). It was not moved
  after scoring.

**Nothing else changes.**

- A RAW file keeps today's answer. So does a finished picture without capture EV, without an
  open sky, or with a sky above the level. So does a caller that does not say what it passes: the
  new argument defaults to false.
- The answers and their reasons are the existing ones: "dim capture with dusk sky or low ambient
  light" or "night exposure and low ambient light" for twilight, "no clear lighting signature"
  for the fallback. A twilight answer stays `direct`.
- The afterglow rule of ticket 27 reads the sky as before.
- Simple's three-way answer (`classify` without thresholds), a scene the user chose and every
  default run are untouched: all of this runs only with the Auto style. No stage of the pipeline
  is added, moved or fused. The `scene` stage tells `classify` one more fact: whether the photo
  is a RAW file.

**1 to 3. `src/autoedit/scene.py`, `src/autoedit/pipeline.py`, `src/autoedit/configs/auto.toml`**

The patch below applies cleanly to the working tree of 2026-11-29 (`git apply --check`). The
Planner built it on a copy of the tree and ran that copy through the tests, the stub run and the
real pipeline on every photo of the five sets (Comments). `pipeline.py` already imports `is_raw`.
In `auto.toml`, `styles.py::load_auto` needs no change: it checks a key ending in `_ev` as a
finite number.

```diff
--- a/src/autoedit/scene.py
+++ b/src/autoedit/scene.py
@@ -89,7 +89,7 @@
 
 
 def landscape_scene(g, cfg, sky_warmth, warm_share, rose_share, capture_ev, light, night, clouds=None, fog=0.0,
-                    warm_side=0.0):
+                    warm_side=0.0, rendered=False):
     """A compact evidence trail for the scene. Ambiguous evidence uses the broader goal."""
     sky = g.sky_cov >= cfg["min_sky"]
     contrast = g.lum_p90 - g.lum_p10
@@ -100,6 +100,16 @@
     metered = capture_ev is not None
     land_tone = float(srgb_to_linear(g.fg_p50 or g.lum_p50))    # fg_p50 is 0 only in stats nobody measured
     land_ev = capture_ev + float(np.log2(max(land_tone, np.finfo(np.float32).eps) / _MID_GREY)) if metered else None
+    # The sky's own light, measured the same way.
+    sky_tone = float(srgb_to_linear(g.sky_lum))
+    sky_ev = capture_ev + float(np.log2(max(sky_tone, np.finfo(np.float32).eps) / _MID_GREY)) if metered else None
+    # The levels below were set on RAW files as the pipeline develops them. A finished picture (a camera
+    # JPEG) shows the same exposure about rendered_ev stops brighter, so its land reads that much more
+    # light and a lakeshore before sunrise passes for day. Under an open sky that is itself at dusk light,
+    # the land is read that much lower. A street in shade under a day sky keeps its reading.
+    # ponytail: one number for every camera and every tone; a curve per camera if a second one disagrees.
+    if metered and rendered and clouds == "open" and sky_ev - cfg["rendered_ev"] <= cfg["dusk_sky_max_ev"]:
+        land_ev -= cfg["rendered_ev"]
     bright_capture = metered and land_ev >= cfg["day_land_min_ev"]
     dim_capture = metered and land_ev <= cfg["dusk_land_max_ev"]
     # A shaded foreground alone is common in midday mountains. When capture metadata is
@@ -138,8 +148,6 @@
     # An afterglow over a silhouette. The land is at night light, but the sky is still lit by the sun
     # below the horizon (its own light, measured like the land's) and warm is its main colour. A sky
     # that a town lights at night is far darker, and an orange band under a blue sky is mostly blue.
-    sky_tone = float(srgb_to_linear(g.sky_lum))
-    sky_ev = capture_ev + float(np.log2(max(sky_tone, np.finfo(np.float32).eps) / _MID_GREY)) if metered else None
     afterglow = gold_sky and metered and sky_ev > cfg["afterglow_sky_min_ev"] and warm_side > cfg["afterglow_min_share"]
     if very_dark and not bright_capture and not afterglow:
         label, confidence, reason = "twilight", strong, "night exposure and low ambient light"
@@ -177,7 +185,7 @@
              region_stats: dict[str, RegionStatsModel] | None = None,
              override: str | None = None, *, thresholds=None, sky_warmth=0.0, warm_share=0.0,
              light=None, night=False, rose_share=0.0, capture_ev=None, clouds=None, fog=0.0,
-             warm_side=0.0) -> Scene:
+             warm_side=0.0, rendered=False) -> Scene:
     if override:
         broad = "landscape" if override in LANDSCAPES else override
         return Scene(broad, 1.0, override, "scene chosen by the user")
@@ -195,7 +203,7 @@
     if present & _LANDSCAPE:
         if thresholds is not None:
             return landscape_scene(g, thresholds, sky_warmth, warm_share, rose_share, capture_ev, light, night, clouds, fog,
-                                   warm_side)
+                                   warm_side, rendered)
         return Scene(name="landscape", confidence=0.6)
     if present & _PEOPLE:  # small skin, no landscape context → still a person-ish frame
         return Scene(name="people", confidence=0.55)
--- a/src/autoedit/pipeline.py
+++ b/src/autoedit/pipeline.py
@@ -552,7 +552,7 @@
                                           capture_ev=(proxy.exif or {}).get("capture_ev100"), light=detected_light,
                                           night=night.is_night(gstats, self.night_cfg),
                                           clouds=scene_mod.cloud_cover(proxy.rgb, sky, thresholds, cloud), fog=fog,
-                                          warm_side=warm_side)
+                                          warm_side=warm_side, rendered=not is_raw(path))
             choice = AutoPhoto.select(detected, style, self.auto_cfg, requested_strength, cfg.auto_unreleased,
                                       auto_strength, None if cfg.scene else auto_shoot)
             auto_scene, strength = choice.scene, choice.strength
--- a/src/autoedit/configs/auto.toml
+++ b/src/autoedit/configs/auto.toml
@@ -39,6 +39,15 @@
 # warm side of neutral: more than half, so an orange band under a blue sky stays twilight.
 afterglow_sky_min_ev = 5.0
 afterglow_min_share = 0.5
+# The levels above were set on RAW files as the pipeline develops them. A finished picture (a camera
+# JPEG) shows the same exposure brighter, so its land reads more light than there was: 1.7 stops in
+# the median of 406 frames that came with both files, 1.4 to 1.8 on the files of a second camera.
+# Under an open sky whose own light, taken rendered_ev lower, is at or below dusk_sky_max_ev, the
+# land of a finished picture is read rendered_ev lower. dusk_sky_max_ev is the land's dusk level
+# plus four stops, about what an open sky has over land that no sun reaches. A street in shade
+# under a day sky keeps its reading, and so does every RAW file. rendered_ev = 0 switches this off.
+rendered_ev = 1.7
+dusk_sky_max_ev = 11.0
 # The camera's own setting, uncorrected: at a sunlit exposure a neutral patch may be a lit cloud,
 # and gold in the sky needs a second witness (a low sun or a warm sky overall).
 sunlit_capture_min_ev = 13.7
```

The Builder changes no other number, and no other line of `pipeline.py`. The two lines that
measure the sky move up unchanged, so that the new test can read them.

**4. Tests.** Three new tests, appended to the two files. No existing test changes, and none
changes its answer. The first is the golden test of the rule: the lake before sunrise, its RAW
twin, and one case for each condition. The second is the promise that nothing else moves. The
third proves the pipeline tells `classify` what it passes: with `scene.py` alone, the first two
would pass and no photo would ever reach the rule.

```diff
--- a/tests/test_scene.py
+++ b/tests/test_scene.py
@@ -415,3 +415,57 @@
     assert scene.sky_colour(rgb, sky, cfg)[3] == 0.0
     assert scene.sky_colour(rgb, np.zeros_like(sky), cfg) == (0.0, 0.0, 0.0, 0.0)
     assert scene.sky_colour(rgb, None, cfg) == (0.0, 0.0, 0.0, 0.0)
+
+
+def test_a_camera_jpeg_before_sunrise_is_twilight_and_a_street_in_shade_under_a_day_sky_stays_daylight():
+    cfg = _thresholds()
+    def detect(g, ev, cfg=cfg, **kw):
+        return scene.classify(g, {"sky"}, thresholds=cfg, capture_ev=ev, sky_warmth=-.17, clouds="open", **kw).finer
+    # F62 ticket 28. A lake before sunrise as the camera rendered it: blue sky, white cloud, the land unlit.
+    # Read off the picture, the land is at 8.5 and the sky at 12.3. As the RAW twin shows them: 6.8 and 10.6.
+    dawn = _stats(sky_cov=.37, sky_lum=.79, sky_sat=.19, lum_p10=.11, lum_p50=.37, lum_p90=.85, fg_p50=.23)
+    assert detect(dawn, 10.56) == "daylight"                    # read as a RAW development: as before
+    assert detect(dawn, 10.56, rendered=True) == "twilight"     # a finished picture: the land is read 1.7 stops lower
+    assert detect(dawn, 10.56, {**cfg, "rendered_ev": 0}, rendered=True) == "daylight"      # 0 switches the rule off
+    twin = _stats(sky_cov=.37, sky_lum=.46, sky_sat=.36, lum_p10=.06, lum_p50=.19, lum_p90=.52, fg_p50=.12)
+    assert detect(twin, 10.56) == "twilight"                    # the RAW file of that frame never needed the rule
+    # A few minutes on, first sun on the peak: the land at 8.8, read as 7.1. Neither dusk nor day.
+    assert detect(dawn, 10.83, rendered=True) == "landscape"
+    # A street in evening shade, the sun still up: land as dark as the lake's (8.6), the sky at 13.4.
+    street = _stats(sky_cov=.32, sky_lum=.88, sky_sat=.20, lum_p10=.07, lum_p50=.25, lum_p90=.92, fg_p50=.18)
+    assert detect(street, 11.32, rendered=True) == "daylight" == detect(street, 11.32)
+    # The sky's own light decides, at the level in the config: the same sky a quarter stop under it and over it.
+    dark = _stats(sky_cov=.37, sky_lum=.79, sky_sat=.19, lum_p10=.07, lum_p50=.30, lum_p90=.85, fg_p50=.15)
+    level = cfg["dusk_sky_max_ev"] + cfg["rendered_ev"] - float(np.log2(scene.srgb_to_linear(.79) / .18))
+    assert detect(dark, level - .25, rendered=True) == "twilight" and detect(dark, level - .25) == "landscape"
+    assert detect(dark, level + .25, rendered=True) == "landscape"
+    # Without an open sky the land's reading stays: a waterfall in forest shade, a cloud deck at dusk light.
+    shade = _stats(sky_cov=0, sky_lum=0, sky_sat=0, lum_p10=.10, lum_p50=.29, lum_p90=.71, fg_p50=.29)
+    assert scene.classify(shade, {"water"}, thresholds=cfg, capture_ev=9.3, rendered=True).finer == "daylight"
+    assert scene.classify(dawn, {"sky"}, thresholds=cfg, capture_ev=10.56, sky_warmth=-.17, clouds="deck",
+                          rendered=True).finer == "mist"
+
+
+def test_the_rendering_rule_reads_only_a_finished_picture_under_a_dusk_sky_and_never_makes_a_daylight_answer():
+    import random
+    cfg = _thresholds()
+    rng = random.Random(28)
+    moved = 0
+    for _ in range(3000):
+        low, mid, high = sorted(rng.uniform(0, 1) for _ in range(3))
+        g = _stats(sky_cov=rng.choice((0., rng.uniform(.04, .9), rng.uniform(.04, .9))), sky_lum=rng.uniform(0, 1),
+                   sky_sat=rng.uniform(0, .5), lum_p10=low, lum_p50=mid, lum_p90=high, fg_p50=rng.uniform(0, .6),
+                   veil=rng.choice((0., rng.uniform(0, .3))), blown_sky=rng.choice((0., rng.uniform(0, 1))))
+        kw = dict(thresholds=cfg, capture_ev=rng.choice((None, rng.uniform(-6, 16), rng.uniform(6, 13))),
+                  sky_warmth=rng.uniform(-.3, .3), warm_share=rng.choice((0., rng.uniform(0, 1))),
+                  warm_side=rng.uniform(0, 1), rose_share=rng.choice((0., rng.uniform(0, .5))), night=rng.random() < .2,
+                  clouds=rng.choice((None, "open", "open", "deck", "ceiling")), fog=rng.choice((0., rng.uniform(0, 1))))
+        raw = scene.classify(g, {"sky"}, **kw)
+        jpeg = scene.classify(g, {"sky"}, rendered=True, **kw)
+        if jpeg != raw:
+            moved += 1
+            sky_ev = kw["capture_ev"] + float(np.log2(max(float(scene.srgb_to_linear(g.sky_lum)), 1e-6) / .18))
+            assert kw["clouds"] == "open" and sky_ev - cfg["rendered_ev"] <= cfg["dusk_sky_max_ev"] + 1e-6
+            assert jpeg.finer != "daylight"                             # less light on the land never makes a day
+            assert raw.finer != "twilight" or jpeg.finer == "twilight"  # and never takes a twilight away
+    assert moved > 20     # the draws do reach the rule
--- a/tests/test_scene_lighting.py
+++ b/tests/test_scene_lighting.py
@@ -185,3 +185,30 @@
     assert info.scene == "sunset"
     assert render(band, "auto")[1].scene == "twilight"
     assert np.array_equal(pixels, render(peach, "standard")[0])
+
+
+def test_auto_reads_a_camera_jpeg_before_sunrise_as_twilight_and_the_same_pixels_from_a_raw_file_as_daylight():
+    import numpy as np
+    from autoedit.contract import RunConfig
+    from autoedit.imageio import Image
+    from autoedit.pipeline import Pipeline
+    from autoedit.segment.base import RegionMask
+
+    class Masks:
+        def segment(self, im, words):
+            sky = np.indices(im.rgb.shape[:2])[0] < 18
+            items = {"sky": sky, "mountain": ~sky}
+            return [RegionMask(w, items[w], .99) for w in words if w in items]
+
+    y, x = np.indices((40, 64))
+    rgb = np.stack([.20 + .06*x/64]*3, axis=2).astype(np.float32)   # unlit land, 2.1 stops under mid-grey: 8.5
+    rgb[y < 18] = [.62, .76, .93]                                   # a clear blue sky, at 12.1
+    im = Image(rgb=rgb, exif={"capture_ev100":10.6})
+    def render(path, style):
+        pipe = Pipeline.build(RunConfig(backend="stub", style=style))
+        pipe.segmenter = Masks()
+        return pipe.process_one(path, image=im)
+    pixels, info = render("sample.jpg", "auto")
+    assert info.scene == "twilight"                         # the camera's picture: its land is read 1.7 stops lower
+    assert render("sample.dng", "auto")[1].scene == "daylight"      # a RAW development: read as it is
+    assert np.array_equal(pixels, render("sample.jpg", "standard")[0])
```

On the tree as it is, all three fail: the first two with a `TypeError` (`classify` has no
`rendered`), the third because the JPEG is read as daylight. With the seed above, 127 of the 3,000
draws of the second test reach the rule.

**5. Docs.**

- `CHANGELOG.md`, under "Scene-based Auto (F62)", after the entry that begins "Auto calls an
  afterglow a sunset": "Auto reads a camera JPEG taken before sunrise as twilight. Its land read
  1.7 stops more light than the RAW file of the same frame, because the levels were set on RAW
  files, so a blue sky over unlit land passed for daylight or for nothing. Under an open sky that
  is itself at dusk light, the land of a finished picture is now read that much lower (`[scenes]
  rendered_ev` and `dusk_sky_max_ev`). On a card folder of 1,581 camera JPEGs this names 54 of
  the 56 twilight labels of the sample, up from 47, and all 34 frames of a dawn that the owner
  labelled. No RAW file gets another scene."
- The comment in `auto.toml` is in the patch. The spec already lists this ticket.

## Left out

- **The same correction for every finished picture.** It is the plain reading of the cause, and
  the JPEG and its RAW twin then agree on 361 of the 406 pairs. It changes 146 answers on the card
  folder instead of 72, and it brings the RAW file's weak spots along. A grey cloud deck over the
  sea, labelled mist, turns twilight. 28 frames without sky, taken by day in forest shade (a
  waterfall, a stream bed, a boardwalk under trees), lose their daylight by default and fall
  back, as the RAW twins of such frames do today; 7 of the 28, labelled mist, lose the mist their
  neighbours had given them. The scenes taken from neighbours drop from 30 to 8, and the batch
  stands at 111 instead of 113. In deep shade the light on the land says dusk at noon. Mend that
  for RAW files first, then bring this back.
- **Without the sky's own light.** 85 answers change instead of 72. Four frames of a town in
  evening shade turn twilight while the sun is on its towers: their land is as dark as the
  lake's (7.3 to 8.6), and their skies read 13.1 to 13.7. The RAW twins of two of the four were
  measured, and both are read as twilight today, for the same reason.
- **The sky's own light for RAW files too.** It would mend those two. On the other sets, four
  RAW answers are twilight by dusk light under an open sky that stands above the level: their
  labels are mist (sure), sunset (sure) and twilight (unsure, twice). That is no basis for a rule
  on RAW files, and it would move answers on sets this ticket leaves alone.
- **A higher sky level, to free the dusk harbour.** The sample's one swap before this ticket is a
  harbour town at dusk, read directly as daylight and labelled twilight, unsure. Its sky stands at
  11.2. A church whose domes are in the last sun stands at 11.4 to 11.5. No level parts frames a
  fifth of a stop apart: the sky's brightness runs smoothly through sunset.
- **The first sun on the peak** (frames 49 to 61 of the timelapse, and the two after it). Three
  of them turn twilight, ten fall back and two stay daylight. Where they carry a label it is
  sunset, unsure. To name them Auto would have to see warm light on a small part of the land,
  which ticket 27 left out: the colour of the land does not show its light.
- **A curve in place of one number.** The camera lifts dark tones less than bright ones: 1.0
  stops where the land's tone is under 0.10, 1.5 from 0.10 to 0.20, 1.7 from 0.20 to 0.30, 1.9
  from 0.30 to 0.45, 2.0 above. One number suits the land of a landscape. Bring a curve when a
  second camera disagrees with it.
- **A RAW file developed in a lifting mode** (`raw_mode` other than the default). Its picture is
  brighter by the lift the decoder reports. Auto runs use the default mode.
- **A sky the camera renders white.** 14 of the 65 pairs that still differ are read as mist from
  the JPEG and as daylight from the RAW file: the camera renders the sky brighter and paler, and
  the cloud verdict follows. That is `cloud_cover`'s colour test, not a light level.
- **The exposure trend of a run**, which the owner named in ticket 03. It needs the frames around
  a photo, so it belongs to the shoot rule. These frames no longer need it.
- **A reason of its own in the sidecar.** The frames give the reason of the branch that decided.
  A second wording is one more string to keep in step with the scorers.

## Done when

- Before the first edit, the Builder runs the stub pipeline into a scratch folder:
  `PYTHONPATH=src python3 -m autoedit.cli run ./test-corpus <scratch>/before --backend stub`.
  After the change the same command into `<scratch>/after` completes with sidecars and manifest,
  and the two image files are byte-identical to the ones in `before` (`cmp`).
- `PYTHONPATH=src python3 tests/run_all.py test_scene.py test_scene_lighting.py` passes with 39
  tests (29 and 10), three more than today, and
  `PYTHONPATH=src python3 -m pytest --collect-only -q tests/test_scene.py tests/test_scene_lighting.py`
  collects 39.
- The whole suite is green on both interpreters: `PYTHONPATH=src python3 tests/run_all.py` and
  `PYTHONPATH=src .venv/bin/python tests/run_all.py` (the tests that need tifffile run only on
  the second). Nobody edits `src/` or `tests/` while a suite runs: `run_all.py` loads the test
  files one by one, and a tree that changes under it reports failures that are not there.
- `python3 scripts/check_public_repo.py` passes. CHANGELOG and the comments in `auto.toml` are
  updated.
- The Checker (Opus, high) reviews the diff against this ticket, read-only, with findings as
  `file:line`, and runs the session's scorer from the repository root. The scorer,
  `t28_score.py`, is in `out-webloop/f62/harness/scene/`, beside the answers that ticket 27's
  scorer recorded; those are its "before". It sends every photo through the real pipeline of the
  source tree (decode, cached SAM 3 masks, stats, scene). It starts no SAM 3 job: a photo whose
  masks are not cached is reported and left out, so the shards may run side by side.
  - The commands, in this order:

    ```
    .venv/bin/python -I out-webloop/f62/harness/scene/t28_score.py card --folder <the card folder> --shard 0/4
    .venv/bin/python -I out-webloop/f62/harness/scene/t28_score.py dev
    .venv/bin/python -I out-webloop/f62/harness/scene/t28_score.py check
    .venv/bin/python -I out-webloop/f62/harness/scene/t28_score.py swiss
    .venv/bin/python -I out-webloop/f62/harness/scene/t28_score.py dolomites
    .venv/bin/python -I out-webloop/f62/harness/scene/t28_score.py report
    ```

    The first runs four times, with `0/4`, `1/4`, `2/4` and `3/4`: about 8 minutes side by side.
    The Swiss trip takes about 12 minutes in one piece (`--shard` works for every set), each of
    the others 2 to 4.
  - Card folder: 1,581 photos scored, no errors. 72 answers changed: 43 from the fallback to
    twilight, 16 from daylight to twilight, 11 from daylight to the fallback, 2 from mist to
    twilight. 26 made right, 1 made wrong, 4 wrong either way, 41 without a label. 61 of the 72
    are the timelapse; the report lists the other 11.
  - Card folder, random sample, labels as they are: alone 102 of 147 before and 108 after;
    daylight 33 of 34 and then 32, twilight 47 of 56 and then 54, sunset 12 of 35 and mist 10 of
    22 both times; daylight/twilight swaps 1 and then 2. Sure and owner labels 72 of 85 before
    and 79 after, with no swap. In the batch 107 before and 113 after, with the same 30 scenes
    taken from neighbours (21 mist, 9 sunset), frame for frame.
  - Card folder, random sample, with O1: alone 101 before and 109 after, swaps 2 and then 1; in
    the batch 106 and 114.
  - The 18: none right and 12 swaps before; 12 right and no swap after, with 15 twilight answers
    and 3 on the fallback. The owner's 34: none right before, all 34 after.
  - Development set: 73 of 97 before and after, no answer changed. The 120: 96 before and after,
    no answer changed. Swiss trip: 345 photos scored, no answer changed. Dolomites frames of
    ticket 25: 113 scored, no answer changed.
- No tone report and no contact sheet: nothing in exposure, tone or decode changes, and a default
  run renders the same pixels. Under Auto a photo of an unreleased scene still gets Simple, and
  all four scenes are unreleased.
- No git writes: the owner gets a commit block.
- Not part of this ticket's "done": the 85 % bar (Comments, "What it will not do").

## Owner steps

No decision blocks the build.

| | Step | Proposed |
|---|---|---|
| O1 | The labels of the 18 frames after the owner's lake run. Nobody labelled them. The session applied the owner's rule ("dawn before sunrise, land unlit") to the 12 frames before the first sun on the peak: twilight. The Planner labelled the 6 frames with it sunset, unsure, by the label rule ("sunrise included"), as a blind Checker labelled the two frames after them. One of the 12 is in the random sample with a blind label "daylight, unsure" | Yes, as recorded. That frame then takes twilight, and the sample reads 101 before and 109 after alone, 106 and 114 in the batch, with one swap less instead of one more. If the 6 are twilight too, nothing changes in the build: 15 of the 18 are then right. If the 18 are daylight after all: `dusk_sky_max_ev = 10.4` keeps the owner's 34 and leaves the 18 as they are today (the sample then reads 109, with no label made wrong) |
| O2 | Photos for an honest check. Every labelled set is a development set for this rule now: it was found, shaped and scored on the card folder, and no other set holds a finished picture that it reaches | A folder of camera JPEGs as it came off the card, from a camera and a trip nothing here has used, with a dawn or a dusk under a clear sky; with the RAW files if the camera wrote both. Kept private like the other corpora |

## Comments

2026-11-29 — Planner (Fable, max). Why Auto's answer flips inside one dawn, what a camera's JPEG
does to the light on the land, a rule that corrects it where the sky says dusk, and what the
wider corrections would cost. Nothing in the tree was changed.

**How it was measured.** Every frame went through the real pipeline once, with SAM 3 masks from
the caches and no new SAM 3 job: all 1,581 camera JPEGs of the card folder, the 97 development
photos, the 120, and the frames of the two trips of ticket 25 (345 Swiss RAW files; 112 Dolomites
RAW files and one camera JPEG). Every input of `landscape_scene` was kept, with the proxy pixels
and the masks, so a rule replays in seconds. The replay returns the pipeline's own answer on all
2,256 frames, and those answers are the ones ticket 27's scorer recorded. The code of this ticket
was then applied to a copy of the tree, and the copy was run through the real pipeline again on
every frame of the five sets. Every count of answers below is from that run, and the replay gives
the same answers. On that copy the three new tests pass, both suites are green (1,445 passed and
4 skipped; 1,449 passed with the venv) and the stub run's two images are byte-identical to the
tree's. On the tree as it is, the three new tests fail and the other 36 of the two files pass.

**The RAW twins.** 1,046 of the card folder's 1,147 landscape frames have a RAW file. For 406 of
them (all 85 around the dawn, and every third of the others) the Planner developed the RAW file
as the pipeline does, laid the JPEG's masks over it, resized, and took every input of
`landscape_scene` from it. No SAM 3 job was needed. The RAW twin's scene is `classify` on those
inputs, with today's rules.

| The camera's JPEG over the RAW twin, in stops | Pairs | 5 % | 25 % | Median | 75 % | 95 % |
|---|---:|---:|---:|---:|---:|---:|
| Land (its median tone) | 406 | 0.55 | 1.38 | 1.67 | 1.92 | 2.22 |
| Sky (its mean tone), skies that are not clipped | 333 | 0.55 | 1.32 | 1.66 | 1.76 | 2.20 |
| Land, the 63 frames of the timelapse and after | 63 | 1.65 | 1.66 | 1.66 | 1.67 | 1.67 |
| Sky, the same 63 | 63 | 1.66 | 1.67 | 1.70 | 1.72 | 1.76 |

The JPEG and its RAW twin get the same scene on 277 of the 406 pairs today, and on 341 with this
ticket. Outside the timelapse: 277 of 343 today, 280 with this ticket. The 65 pairs that still
differ: the JPEG says daylight and the RAW twin falls back (16); the JPEG says mist and the RAW
twin daylight (14), twilight (9), the fallback (6) or sunset (5); the JPEG falls back and the RAW
twin says twilight (9); six others.

**A second camera.** The Dolomites folder holds the camera's JPEG beside 110 of its RAW files,
from another maker's camera. The same measure the other way round (the RAW file's masks laid over
the JPEG) gives a median of 1.68 stops for the land and 1.65 for the sky (67 skies that are not
clipped). This was run after the two numbers were fixed, and nothing was changed after it. Read
as finished pictures under this ticket's rule, one of the 110 JPEGs changes: a frame on the
fallback becomes twilight, which is its label in the 120 and the answer of its RAW file. 94 of the
110 carry a label from the 120 or the development set: the JPEGs agree on 74 before and 75 after,
with no daylight/twilight swap either time. No daylight answer is lost. These answers are
estimates, since the masks are the RAW file's.

**Before and after, each photo alone.**

| | Before | After |
|---|---:|---:|
| **Card folder, random sample:** all 147 labels | 102 (69.4 %) | 108 (73.5 %) |
| daylight, of 34 | 33 | 32 |
| twilight, of 56 | 47 | 54 |
| sunset, of 35 | 12 | 12 |
| mist, of 22 | 10 | 10 |
| daylight/twilight swaps | 1 | 2 |
| sure and owner labels, of 85 | 72 (84.7 %) | 79 (92.9 %) |
| daylight/twilight swaps in them | 0 | 0 |
| in the batch, all 147 labels | 107 (72.8 %) | 113 (76.9 %) |
| scenes taken from neighbours | 30 | the same 30 |
| **The same sample, with O1:** all 147 labels | 101 (68.7 %) | 109 (74.1 %) |
| daylight/twilight swaps | 2 | 1 |
| in the batch | 106 (72.1 %) | 114 (77.6 %) |
| **The 18,** by the owner's rule and the label rule (not in "sure and owner") | 0 | 12 |
| daylight/twilight swaps in them | 12 | 0 |
| **The owner's 34** | 0 | 34 |
| **Development set:** all 97 labels | 73 (75.3 %) | 73 (75.3 %) |
| daylight/twilight swaps | 1 | 1 |
| **The 120** | 96 (80.0 %) | 96 (80.0 %) |
| daylight/twilight swaps | 0 | 0 |
| **All three sets,** 364 labels | 271 (74.5 %) | 277 (76.1 %) |

Answers changed: 72 on the card folder's 1,581 frames, none on the development set, none on the
120, none on the Swiss trip, none on the Dolomites frames. Of the 72, 31 carry a label: 26 are
made right (7 in the sample, 19 among the labelled frames outside it, all of them the owner's), 4
are sunset labels, unsure, that were wrong and stay wrong, and 1 is the frame of O1.

**The 72 answers.**

- *The timelapse, 61 frames.* 36 go from the fallback to twilight and 15 from daylight to
  twilight (frames 1 to 51). 10 go from daylight to the fallback (frames 52 to 61): their land,
  read lower, sits at 7.02 to 7.05, just over the dusk level, and their RAW twins fall back as
  well. The two frames of the lake taken five minutes later keep daylight: their skies stand
  above the level (11.4 and 11.1).
- *Outside it, 11 frames,* which the Planner looked at, knowing the answers.
  - Seven frames of one dusk over a coast, pink-lit cloud on a blue sky, the land unlit: from the
    fallback to twilight. Two carry a label, sunset, unsure; ticket 27 left out what pink cloud
    over unlit land is. Auto already calls the frames beside them twilight.
  - A sea in blue light from a boat, a pale band on the horizon: from mist to twilight.
  - Two frames of a lake under a pastel sky the evening before the timelapse: one from daylight to
    twilight, one from mist to twilight.
  - A town in evening shade whose hill still has sun on its trees: from daylight to the fallback.
    Its sky stands at 10.95, next to the level.

**Where the rule reaches.** On the card folder 259 answers are daylight by the open-sky branch.
39 of them have land that reads under 9.95, the day level for a finished picture: 27 of the
timelapse and after, and 12 others. 27 of the 39 also have a sky at dusk level: 25 of the
timelapse, the lake under the pastel sky and the town with the sun on its hill. The other 12
keep daylight: the two frames after the timelapse, seven frames of that town in the evening, the
dusk harbour, a view through a windscreen and a low sun behind cloud. 57 answers are the fallback
under an open sky with a capture EV: 36 of the timelapse, 21 others, of which 7 turn twilight.

A check from frames the rule does not touch: the 25 other daylight labels of the sample that the
open-sky branch answers have skies at 13.3 or more as read (11.6 corrected, against a level of
11.0) and land at 11.0 or more. Read 1.7 stops lower their land would still be day.

**The labels of the 18.** They are kept privately beside the owner's, marked `owner-rule`, and
are counted apart from the sure and owner labels. The session applied the owner's rule for the
lake run to frames 37 to 48: the same view, ten seconds apart, the land unlit. From frame 49 the
summit carries the first sun. The label rule of tickets 03 and 25 counts sunrise under sunset, and
the blind Checker labelled frames 55 and 56 "sunset, unsure: first orange sun on peak only". The
Planner labelled frames 49 to 54 the same way. Auto calls frames 49 to 51 twilight and lets 52 to
54 fall back: by these labels six misses, as before, and no swap.

**How the rule was kept from fitting one set.**

- The first idea was a level for the sky alone: an open sky that is itself below day light is
  not a day sky. The development set refused it before any label of the card folder was scored.
  Four of its sure daylight photos, all RAW files, have skies at 11.1 to 12.3, where the JPEG
  skies of the timelapse stand (11.3 to 12.5). The two could not be told apart, and that led to
  the question of how each file was rendered.
- The rendering was then measured on pairs, without labels. The plain correction, for every
  finished picture, was scored next and left out for what it costs (Left out).
- The open-sky form was looked at by eye on the 22 frames it changed outside the timelapse. Four
  were a town in evening shade with the sun still up. The sky's own light was added for them. So
  that condition comes from frames of the card folder seen with the answers known, and the card
  folder does not test it.
- `rendered_ev` is the measured median, rounded to a tenth. `dusk_sky_max_ev` was set as the
  land's dusk level plus four stops when the sky's light was added, and has not been moved.
- Where the answers would move, on the card folder. The other four sets show no change at any of
  these values.

  | `rendered_ev`, at a sky level of 11.0 | The owner's 34 right | The 18: twilight, fallback, daylight | JPEG and RAW twin alike, of 406 |
  |---|---:|---|---:|
  | 1.2 | 25 | 0, 0, 18 | 307 |
  | 1.3 to 1.4 | 34 | 0, 15, 3 | 316 |
  | 1.5 | 34 | 14, 1, 3 | 336 |
  | 1.55 to 1.7 | 34 | 15, 3, 0 | 341 |
  | 1.8 | 34 | 18, 0, 0 | 332 |
  | 2.0 | 34 | 18, 0, 0 | 334 |

  | `dusk_sky_max_ev`, at 1.7 stops | Answers changed | The owner's 34 right | The 18: twilight, fallback, daylight | What comes in |
  |---|---:|---:|---|---|
  | 10.0 | 33 | 21 | 0, 0, 18 | 23 frames of the timelapse and the 10 dusk frames outside it |
  | 10.4 | 46 | 34 | 0, 0, 18 | the rest of the owner's frames |
  | 10.6 to 10.7 | 61 | 34 | 15, 0, 3 | frames 37 to 51 |
  | 10.9 | 71 | 34 | 15, 3, 0 | frames 52 to 61, to the fallback |
  | 11.0 | 72 | 34 | 15, 3, 0 | the town with the sun on its hill, to the fallback |
  | 11.2 to 11.3 | 74 | 34 | 15, 3, 0 | one frame after the timelapse and the dusk harbour, to the fallback: the sample's swap goes |
  | 11.5 to 11.6 | 76 | 34 | 15, 3, 0 | the other frame after the timelapse; a church with its domes in the sun turns twilight |
  | 12.0 | 82 | 34 | 15, 3, 0 | the town in shade: two more to twilight, four to the fallback |
  | no level | 85 | 34 | 15, 3, 0 | the fourth town frame to twilight, the windscreen and the low sun |

  The sample's counts are the same for `rendered_ev` from 1.55 to 1.8 and for a sky level from
  10.6 to 11.1. From 11.2 the dusk harbour leaves daylight, and from 11.5 the first frame turns
  twilight with the sun up.
- Every set is reported, also the four where nothing moves. The second test holds the code to the
  moves it may make.

**How far to trust it.**

- Every answer the rule changes is on one folder from one camera. The development set holds six
  finished pictures and the Dolomites frames one; none has an open sky at dusk level. The four
  other sets show that the rule keeps out of their way, and nothing more.
- The two numbers stand on firmer ground than the answers. The 1.7 stops are measured on 406
  pairs of one camera and found again on 110 pairs of another. The sky level has no labelled
  frame near it on either side but the dusk harbour.
- The frames of the timelapse sit close to the levels, because the camera moved in steps of a
  third of a stop. The 15 frames that turn twilight sit 0.19 to 0.22 stops under the dusk level
  once read lower. The 10 that fall back sit 0.02 to 0.05 over it. At 1.5 stops instead of 1.7,
  one of the 15 falls back.
- The RAW twin's answers use the JPEG's masks. The camera corrects its lens in the JPEG and not
  in the RAW file, so the masks are off by a few pixels at the edges. Medians do not notice.
- A capture EV does not know about a filter on the lens. A long exposure by day through a dark
  filter reads as dusk today when its land comes out dark enough. For a finished picture under
  an open sky that now starts 1.7 stops higher.
- Eleven wrong builds were tried on the copy: no sky test, any cloud verdict, the sky read as it
  is, a RAW file read lower too, the sky lowered in place of the land, the land read higher, the
  sky test turned round, `classify` not passing the fact on, and the pipeline not saying it,
  saying it for every file, or saying it for RAW files. Each fails at least one of the three
  tests.

**What it will not do.**

- Meet the bar of ticket 03. The card folder's sample stands at 108 of 147 alone (73.5 %) and 113
  in the batch (76.9 %), against 85 %. The sure and owner labels stand at 79 of 85 (92.9 %).
- Name the sunsets. 23 of the 39 answers still wrong on the sample are sunsets, 12 are mist, 2
  are daylight and 2 are twilight.
- Remove the sample's old swap, the dusk harbour (Left out).
- Make a JPEG and its RAW file agree everywhere: 65 of the 406 pairs still get different scenes.

2026-11-29 — Builder (Sonnet, medium). Built as written: the code diff, the test diff and the
CHANGELOG entry. No other file touched.

- `tests/run_all.py test_scene.py test_scene_lighting.py`: `39 passed, 0 failed`; pytest
  `--collect-only`: `39 tests collected`.
- On a scratch copy with the code diff reversed: `36 passed, 3 failed`, the three new tests
  (two with `TypeError: classify() got an unexpected keyword argument 'rendered'`).
- Full suites: python3 `1445 passed, 0 failed, 4 skipped`; `.venv/bin/python` `1449 passed, 0 failed`.
- Stub run `before` and `after`: sidecars and `run.json` present, both images `cmp`-identical.
- `scripts/check_public_repo.py`: `PASS: 477 tracked paths`; a grep of the diff for home-folder paths prints nothing.
- Not run: the scorer `t28_score.py` (the Checker's).

2026-11-29 — Checker (Opus, high). Read-only review of the diff against this ticket, and the
scorer run as "Done when" lists it. No change to the code is asked for.

- The diff is the ticket's patch, line for line, plus the CHANGELOG entry as worded above and the
  spec's ticket count. `run_all.py test_scene.py test_scene_lighting.py`: `39 passed, 0 failed`.
  `scripts/check_public_repo.py`: PASS; no home-folder path, personal detail or photo file name
  in the diff or this ticket.
- `rendered=not is_raw(path)`: every caller of `process_one` passes the real source path (batch,
  jobs, web preview, studio, workflows, adjust, consistency), and the web preview develops a RAW
  file with `load_image` rather than its embedded JPEG, so preview and export agree. A fake path
  (`"sample"`, `"pair-proxy"`) reads as a finished picture, but those callers either run no Auto
  style or have no capture EV, so the rule cannot fire. The only other `classify` calls (Simple's
  in `pipeline.py`, two in `workflows.py`) pass no thresholds and never reach `landscape_scene`.
- The rule cannot make daylight: both daylight branches need `bright_capture` or an unmetered
  photo, or a sky that is not open. It cannot remove twilight: lowering the land only strengthens
  `very_dark`, `dim_capture` and `not bright_capture`. With no capture EV the line is skipped
  before `sky_ev` is read; a sky of tone 0 takes the eps floor and only lowers the land.
- One imprecision in "What it cannot do": the code may also move a sunset (night light now
  reached by the land puts the night-exposure branch first, and `gold_sky` drops a rose sky over
  dim land) and a daylight answer to the veil mist. Neither happens on any of the five sets, and
  neither breaks the two promises the second test holds.
- Scorer, every count as predicted: card 1,581 scored, 0 errors, 72 changed (43 fallback to
  twilight, 16 daylight to twilight, 11 daylight to fallback, 2 mist to twilight; 26 right, 1
  wrong, 4 wrong either way, 41 unlabelled; 11 outside the dawn). Sample alone 102 to 108, sure
  and owner 72 to 79 with no swap, swaps 1 to 2, batch 107 to 113 with the same 30 scenes from
  neighbours; with O1 101 to 109, swaps 2 to 1, batch 106 to 114. The 18: 0 right and 12 swaps
  to 12 right and none (15 twilight, 3 fallback). The owner's 34: 0 to 34. Development set 73,
  the 120 96, Swiss 345 and Dolomites 113 scored, no answer changed on any.
