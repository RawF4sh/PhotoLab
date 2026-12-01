# 31. Name two faults a reader sees: a flat area made uneven, a white made grey

Status: done
Spec: [F62](../F62-auto.md), milestone M3
Who: Builder (Sonnet, medium), then a Checker (Opus, high) on the diff and on a fresh blind panel.

**No owner decision blocks the build.** A blind panel named faults that Auto added on 26 of 31
development daylight photos, and Auto's own fault checks named none of them (ticket 30, T1). This
ticket measures why, kind by kind, on the same 31 pairs, and builds the two checks the measurement
supports. Both run for Auto alone and can only pull Auto back.

- **The checks read other places than the faults are in.** The boundary check reads every region
  boundary at once. It is higher on the five clean photos (0.15 to 0.23) than on the five with a
  hard mask edge (0.06 to 0.21). The halo check reads clean crossings of the sky edge; the panel's
  halos sit round branches, blades, a roof and a ledge. The light check reads a lamp or a sun; the
  greyed whites are clouds.
- **Two faults get a name.** `flat_area_made_uneven`: a short stretch that the original shows flat
  comes out with its two ends apart. That is what a mask over the wrong pixels, a rim beside an
  edge and a patch have in common. `dulled_white`: what is white in the original is grey after the
  edit, anywhere in the frame (ticket 23's rule without the lamp).
- **They catch the clear cases and no clean photo.** At full size, on the 31: 13 photos are pulled
  back further. 12 of them are among the 20 with a clear fault, one is among the 6 with only mild
  faults, none is among the 5 clean. All 5 hard mask edges, 6 of 7 clear halos and 3 of 4 clear
  blotches are on a photo the flat-area check fails.
- **They do it by taking the edit back, and a check can do nothing else.** On the photos they
  stop, most of the visible change goes with the fault: the 13 fall from a median distance of 4.25
  to 1.71. Over all 31 the median falls from 3.41 to 2.30, and the photos at 3 or more from 19 to
  10. On the 12-photo sheet of ticket 21 it falls from 5.52 to 2.97, and from 8 photos to 6. This
  is not a fix. A pull-back scales the whole edit, so the patch gets fainter and stays: on two of
  the eight photos the flat-area check pulls back, what is left is still plain to see.
- **Three kinds stay with the goal** (ticket 30, O1): colour casts, land and frames made darker,
  and highlights lowered that were not white. No measure of them tells a named fault from an
  unnamed photo better than the plain size of the edit does.

One fact belongs before everything else. On the 31, no render is both clean and far from Simple.
The five clean photos sit 0.91 to 2.57 from Simple. All 19 photos at 3 or more carry a fault, 16 a
clear one and 3 a mild one. On this goal, what a reader sees as the edit and what a reader names
as a fault are mostly the same pixels. The checks make that visible before a round spends
held-back photos on it. They do not make Auto better: that takes the goal (ticket 30), the masks
and the fit (Left out).

## What the panel named

From `sheet/verdicts.json` of ticket 30's T1, counted by photo:

| Kind, in the panel's words | Photos | Marked mild |
|---|---:|---:|
| A wrong colour cast (pink, salmon or cyan cloud, olive sky, muddy rock or sand, teal frame) | 14 | 2 |
| Highlights greyed (cloud whites, the sun's glow, bright sky) | 10 | 3 |
| A halo or light rim (round trees, along a ridge, a roof, a ledge) | 8 | 1 |
| Smeared or crushed detail | 6 | 0 |
| Blotches | 5 | 1 |
| A hard mask edge | 5 | 0 |
| A colour fringe | 2 | 0 |
| Banding | 1 | 0 |
| A near-blown cloud core | 1 | 0 |

26 photos carry at least one fault. On 6 of them every phrase is marked mild (ticket 30's comment
says 7; the file holds 6). 20 carry a clear fault and 5 are clean. Two phrases describe a greyed
highlight under another kind: a sky "flattened to beige" is counted with the casts, and cloud
highlights "flattened to uniform grey" with smeared detail.

## Why no check fired

Each existing check was run again on the 31 accepted renders, with Auto's own masks and limits,
against the original as the pipeline does it.

| Kind | The check that would have to see it | On the photos with the clear fault | On the 5 clean photos | Limit | Why it stayed silent |
|---|---|---|---|---|---|
| Hard mask edge (5) | `severe_region_boundary_artifact`: the 99th percentile of the curvature of the luma change over all region boundaries | 0.060 to 0.205 | 0.146 to 0.230 | 0.25 | It does not look where the fault is. Most of a boundary lies on a real edge, where two regions may differ. A seam through flat sky is a small part of the boundary and a smaller step. A faulted photo reads above a clean one in 1 of 25 pairs |
| Halo or rim (7 clear, 1 mild) | `sky_edge_halo`: new light above both flanks, where the sky edge has sky and land for 8 sampled pixels on either side; the 90th percentile | 0.000 to 0.081, the mild one 0.068 | 0.000 to 0.094 | 0.12 | Both. The rims sit round branches and blades, where there is no such crossing, along a roof and a ledge that are not the sky edge, or on a part of the edge. And the reading stays under the limit: the highest of all 31 is a clean photo's |
| Blotch (4 clear, 1 mild) | None reads a patch inside a region. The boundary check reads 0.060 to 0.229 | — | — | 0.25 | No check for the kind |
| Highlights greyed (7 clear, 3 mild) | `dulled_light_source`: a lamp or sun that is white in the original, below 0.90 after. `encoded_highlight_texture_loss`: fine relief kept between 0.80 and 0.98 | No lamp or sun mask on 8 of the 10. Relief kept: 0.23 to 0.66 of it on seven; two stand at the limit after that check's own pull-back; one has no bright patch to read | — | 0.10 | It does not look there. A cloud is no lamp. A cloud that falls from white to grey keeps its relief, and above 0.98 the texture check does not read |
| Colour cast (12 clear, 2 mild) | None under Auto. `excessive_color_increase` is off for a goal that asks for more colour, the neutral shift is recorded and never judged, `skin_colour_shift` reads skin | — | — | — | No check, by design: a goal grades colour |
| Smeared or crushed detail (6) | None. The texture check reads highlights. Newly below 0.02: 0.00 to 0.02 % of the frame | — | 0.00 % | 1.2 % | No check for the kind. Darker is not clipped |
| Colour fringe (2) | None | — | — | — | No check for the kind |
| Banding (1) | `severe_new_banding` | 0.011 | 0.000 to 0.003 | 0.35 | Under the limit by a factor of 30. The score counts the levels that the original's smooth parts lose; this cloud was white and flat |
| Near-blown cloud core (1) | The highlight clipping budget | 0.16 % of the frame newly above 0.98 | up to 0.16 % | 0.8 % for the scene | Under the limit |

Three causes stand behind nearly all of it.

- **A region's edit lands on pixels of another kind.** A land mask takes in the sky between
  branches, a sky mask a far range, a soft mask leaves a rim beside a ridge. Regions that touch
  move apart by 0.7 to 3.7 EV (ticket 30), and the mask's own outline shows where the photo has no
  edge. This gives the hard edges, the halos, three of the four clear blotches, the far range
  "smeared into a dark band" and one fringe.
- **The goal's top.** Its range for the brightest percentile ends at 0.84, so `whites` and the
  exposure take the top of a daylight frame down. A cloud that was clipped has no relief and comes
  out as a flat grey shape: four of the seven clear greyed highlights, the flattened cloud, the
  banding and the other fringe. The other three greyed highlights were not white in the original
  or are held by the light check already.
- **The goal's dusk.** Cooler shadows, more colour and a darker frame. Every one of the 14 photos
  with a cast has a warmth measure moved by 0.03 or more toward the goal's range (8 photos) or
  vibrance within 8 points of its limit of 45 (13 photos). So have all 5 clean photos. Whether a
  reader then names a cast depends on what the photo holds: a white cloud, pale rock, sand.

## What to build

**The rule for a flat area.** The check reads the two analysis pictures as `assess_pixels` samples
them (every second pixel, 768 on the long edge). It takes every run of pixels as long as the ridge
radius, along a row or a column: 9 pixels, about 1 % of the long edge, some 776,000 runs.

1. A run is **flat** in the original when no colour channel varies over it by more than 4 % of the
   run's own mean luma (`flat_run_tolerance`): sky, haze, mist, water, snow, a clipped cloud.
2. The edit **breaks** a flat run when it moves the run's two ends apart by more than 0.08 in any
   channel (`flat_run_rise`: 20 of 255 levels).
3. The photo fails `flat_area_made_uneven` when more than 0.003 % of all runs are broken
   (`flat_run_share`: 23 runs, a hard seam three pixels long or a soft one some tens of pixels
   long).

An edit of the whole frame takes like pixels to like pixels. So does a region edit whose mask ends
on an edge the photo has: a run across that edge is not flat. A gradient or a vignette changes a
run by far less than the rise: a full stop over half the frame's height is 0.008 a run. What
breaks a flat run is an edit that ends where the photo shows nothing.

The tolerance is a share of the run's own level for one reason. Shadow texture between 0.02 and
0.06 looks flat to an absolute tolerance, and a lift of two stops spreads it out. With an absolute
0.02 the first prototype read exactly that as a fault on a photo with a lifted dark foreground
(0.0018 of its runs at the first rise of 0.04; 0.00001 with the tolerance as built).

**The rule for a white.** The share of the sampled frame that is white in the original (luma above
`highlight_level`, 0.98) and below `light_dull_level` (0.90) after the edit. Above 0.02 % of the
frame (`dulled_white_share`, about 80 sampled pixels) the photo fails `dulled_white`. It is ticket
23's rule and ticket 23's two levels, without the mask: ticket 23 reads a detected lamp or sun,
this reads any white.

**What they cannot do.**

- They run only for a caller that passes `auto_checks: True` in its thresholds. The one caller that
  does is Auto's fault check, and only for a render toward a goal. At strength 0, on an unreleased
  scene without the preview option and under any other style the flag is false or the check is
  never reached. A quality config file may not set the flag.
- Without the flag `assess_pixels` returns what it returns today: the same failures and the same
  metrics, with no new key. LightCraft's search, the quality runner, the safe renderer and the
  tone report do not pass it.
- They add failures and never remove one. No existing limit changes. The retry loop,
  `added_faults` and the release tool are not touched: the two names pass through them like any
  other, so a photo that fails is pulled back by the usual factors, the reason goes to `notes`,
  and a fault the Simple render already has is listed as inherited.
- Two identical pictures read 0 on both measures, exactly.

**The numbers.** Four new keys in `quality.toml`. None replaces or loosens an existing one.

| Key | Value | Where it comes from |
|---|---:|---|
| `dulled_white_share` | 0.0002 | On the 31 the share is at most 0.00002 or at least 0.00065: every limit between the two gives the same answer. The smallest cloud the panel named greyed covers 0.07 % of its frame |
| `flat_run_tolerance` | 0.04 | Flat for its own level. 0.03 and 0.06 were tried, at the first rise of 0.04: 0.03 loses the light patch round the trees of photo 01, 0.06 reads two photos with no local fault as high as the faulted ones |
| `flat_run_rise` | 0.08 | The clear faults. At 0.04 the check also fails a photo the panel called clean, for a faint band along a ridge (Comments) |
| `flat_run_share` | 0.00003 | At a rise of 0.08 the eight photos it catches read 0.00005 to 0.0020 and every other photo 0 to 0.000017 |

The run length is `ridge_radius`, the width the halo check already probes, so no fifth key.

**1 to 3. `src/autoedit/configs/quality.toml`, `src/autoedit/quality.py`, `src/autoedit/pipeline.py`**

The patch applies cleanly to the working tree of 2026-11-30 (`git apply --check`). The Planner
built it on a copy of the tree and ran that copy through both test suites, the stub run and the
full-size development runs under "What the checks do, measured".

```diff
--- a/src/autoedit/configs/quality.toml
+++ b/src/autoedit/configs/quality.toml
@@ -41,5 +41,16 @@
 # below this luma; the share is of the lamp or sun itself, the same light_clip_fraction
 # as for a newly blown light.
 light_dull_level = 0.90
+# Auto's own checks (F62 ticket 31). They run only where Auto's fault check asks for them
+# (auto_checks, never set in this file). Shares are of the sampled frame.
+# At most this share may be white in the original (luma above highlight_level) and below
+# light_dull_level after the edit.
+dulled_white_share = 0.0002
+# A run of pixels as long as the ridge radius is flat when no channel varies over it by more
+# than flat_run_tolerance times the run's mean luma. The edit breaks it when it moves the two
+# ends apart by more than flat_run_rise. At most flat_run_share of all runs may be broken.
+flat_run_tolerance = 0.04
+flat_run_rise = 0.08
+flat_run_share = 0.00003
 skin_colour_delta = 0.065
 skin_colour_percentile = 90.0
--- a/src/autoedit/quality.py
+++ b/src/autoedit/quality.py
@@ -28,6 +28,7 @@
     "texture_max_new_plateau", "halo_delta", "halo_percentile", "neutral_chroma_max",
     "neutral_luma_min", "neutral_luma_max", "finite_tolerance", "ridge_radius", "ridge_percentile", "ridge_delta",
     "light_clip_fraction", "light_dull_level", "skin_colour_delta", "skin_colour_percentile",
+    "dulled_white_share", "flat_run_tolerance", "flat_run_rise", "flat_run_share",
 }
 
 
@@ -38,7 +39,7 @@
     values unchanged: this validates the existing thresholds, it does not tune them.
     """
     for key, value in cfg.items():
-        if key in ("preserve_exposure", "richer"):
+        if key in ("preserve_exposure", "richer", "auto_checks"):
             if not isinstance(value, bool):
                 raise ValueError(f"quality {key} must be a boolean")
             continue
@@ -73,6 +74,9 @@
         raise ValueError("quality light_clip_fraction must be within [0, 1]")
     if cfg["light_dull_level"] > cfg["highlight_level"]:
         raise ValueError("quality light_dull_level must not exceed highlight_level")
+    for field in ("dulled_white_share", "flat_run_tolerance", "flat_run_rise", "flat_run_share"):
+        if cfg[field] > 1:
+            raise ValueError(f"quality {field} must be within [0, 1]")
     return cfg
 
 
@@ -87,6 +91,9 @@
         # Only a style's declared intent may skip the relative colour check, per result
         # (quality_runner.style_thresholds). A config file would switch it off for every run.
         raise ValueError("quality richer is declared by a style, not in a quality config file")
+    if "auto_checks" in cfg:
+        # Only Auto's fault check asks for Auto's own checks. A config file would switch them on for every run.
+        raise ValueError("quality auto_checks is declared by Auto's fault check, not in a quality config file")
     return _validate_quality_config(cfg)
 
 
@@ -281,6 +288,42 @@
                 failures.append(f"skin_colour_shift:{name}")
 
 
+def _auto_faults(source, output, cfg, metrics, failures):
+    """Two faults of a strong regional edit that no other check reads (F62 ticket 31).
+
+    What is white in the source must stay white, anywhere in the frame. And a short run of
+    pixels that the source shows flat must come out flat: an edit that moves its two ends
+    apart has drawn an edge the photograph does not have (a mask over the wrong pixels, a rim
+    beside an edge, a patch). Both read the sampled pictures and no mask.
+    """
+    before, after = luma(source), luma(output)
+    dulled = float(((before > cfg["highlight_level"]) & (after < cfg["light_dull_level"])).mean())
+    metrics["dulled_white_fraction"] = dulled
+    if dulled > cfg["dulled_white_share"]:
+        failures.append("dulled_white")
+    reach = max(2, round(cfg["ridge_radius"] * max(source.shape[:2])))
+    broken = runs = 0
+    for a, b, level in ((source, output, before),
+                        (source.transpose(1, 0, 2), output.transpose(1, 0, 2), before.T)):
+        size = a.shape[0] - reach
+        if size < 1:
+            continue
+        high, low, total = a[:size].copy(), a[:size].copy(), level[:size].astype(np.float64)
+        for k in range(1, reach + 1):
+            np.maximum(high, a[k:k + size], out=high)
+            np.minimum(low, a[k:k + size], out=low)
+            total += level[k:k + size]
+        # Flat for its own level: a dark run is held to a tighter band than a bright one, so
+        # lifted shadow texture is not read as an edge.
+        flat = (high - low).max(axis=-1) <= cfg["flat_run_tolerance"] * total / (reach + 1)
+        rise = np.abs((b[reach:] - b[:size]) - (a[reach:] - a[:size])).max(axis=-1)
+        broken += int((flat & (rise > cfg["flat_run_rise"])).sum())
+        runs += flat.size
+    metrics["flat_runs_broken"] = broken / runs if runs else 0.0
+    if metrics["flat_runs_broken"] > cfg["flat_run_share"]:
+        failures.append("flat_area_made_uneven")
+
+
 def assess_pixels(source, output, masks=None, thresholds=None, prepared=None) -> dict:
     """Return {passed, failures, metrics, scopes}; never modify either RGB input.
 
@@ -399,6 +442,8 @@
     if ridge is not None and ridge > cfg["ridge_delta"]:
         failures.append("sky_edge_halo")
     _protected_regions(sa, sb, sampled_masks, cfg, metrics, failures)
+    if cfg.get("auto_checks"):
+        _auto_faults(sa, sb, cfg, metrics, failures)
     result["passed"] = not failures
     return result
 
--- a/src/autoedit/pipeline.py
+++ b/src/autoedit/pipeline.py
@@ -1419,7 +1419,8 @@
                                    and r.score >= meta_for(name, self.meta).min_score]
                         if trusted:
                             masks[name] = np.logical_or.reduce(trusted)
-                    limits = {**safety, "preserve_exposure": auto_active, "richer": auto_active}
+                    limits = {**safety, "preserve_exposure": auto_active, "richer": auto_active,
+                              "auto_checks": auto_active}
                     check = quality.assess_pixels(reference.rgb, post_proxy.rgb, masks, limits)
                     ridge = check["metrics"].get("sky_edge_halo")
                     kept = _retry_inputs if _retry_inputs is not None else {}
```

Cost: 64 ms on the sampled picture, next to about 0.45 s for the assessment it is part of. The
larger cost is in renders. A photo that fails renders Simple once and one to five lower strengths.
The 31 took 1,383 s with the checks and 863 s without (the first while other jobs ran).

**4. Tests.** Five new tests and seven more entries in one existing list. No existing test
changes. Each new test is built from synthetic pictures.

```diff
--- a/tests/test_quality_pixels.py
+++ b/tests/test_quality_pixels.py
@@ -408,3 +408,119 @@
     for info in ({"scene": "people", "target": "auto_landscape"},
                  {"scene": "sunset", "target": None, "fallback": "Simple"}):
         assert style_thresholds({"local_style": style, "auto": info}, cfg, "auto") == cfg
+
+
+AUTO = {"auto_checks": True}
+UNEVEN, DULLED = "flat_area_made_uneven", "dulled_white"
+
+
+def _sky_over_land():
+    """A flat blue sky with a faint top-to-bottom gradient over flat green land, 240 x 360."""
+    source = np.empty((240, 360, 3), np.float32)
+    source[:120] = (0.45, 0.55, 0.70)
+    source[:120] += np.linspace(-0.01, 0.01, 120, dtype=np.float32)[:, None, None]
+    source[120:] = (0.20, 0.25, 0.15)
+    return source
+
+
+def test_auto_checks_run_only_for_a_caller_that_declares_them():
+    source = _sky_over_land()
+    source[10:40, 20:60] = 1.0                      # a white cloud
+    output = source.copy()
+    output[10:40, 20:60] = 0.70                     # made grey
+    output[60:100, 150:250] += 0.12                 # and a lifted patch inside the flat sky
+    plain = assess_pixels(source, output)
+    assert UNEVEN not in plain["failures"] and DULLED not in plain["failures"]
+    assert "flat_runs_broken" not in plain["metrics"] and "dulled_white_fraction" not in plain["metrics"]
+    assert assess_pixels(source, output, thresholds={"auto_checks": False})["failures"] == plain["failures"]
+    declared = assess_pixels(source, output, thresholds=AUTO)
+    assert UNEVEN in declared["failures"] and DULLED in declared["failures"]
+    assert [f for f in declared["failures"] if f not in (UNEVEN, DULLED)] == plain["failures"]
+    same = assess_pixels(source, source, thresholds=AUTO)
+    assert same["passed"]
+    assert same["metrics"]["flat_runs_broken"] == 0.0 and same["metrics"]["dulled_white_fraction"] == 0.0
+
+
+def test_a_flat_stretch_made_uneven_is_a_fault():
+    source = _sky_over_land()
+    limit = load_quality_config()["flat_run_share"]
+
+    def broken(output):
+        report = assess_pixels(source, np.clip(output, 0.0, 1.0), thresholds=AUTO)
+        assert (UNEVEN in report["failures"]) == (report["metrics"]["flat_runs_broken"] > limit)
+        return report["metrics"]["flat_runs_broken"]
+
+    patch = source.copy()
+    patch[40:100, 100:200] += 0.12                  # a region mask that covers sky: a lifted patch
+    assert broken(patch) > 100 * limit
+    rim = source.copy()
+    rim[112:120] += 0.10                            # a light band in the sky along the ridge
+    assert broken(rim) > 100 * limit
+    blotch = source.copy()
+    blotch[40:100, 100:200, 1] -= 0.10              # the patch in one channel only: a colour blotch
+    assert broken(blotch) > 100 * limit
+    # None of these is a fault of this kind.
+    assert broken(source + 0.12) == 0.0             # the whole frame lifted
+    assert broken(source + np.linspace(0.0, 0.2, 360, dtype=np.float32)[None, :, None]) == 0.0   # a gradient move
+    land = source.copy()
+    land[120:] += 0.15                              # a region moved along an edge the picture has
+    assert broken(land) == 0.0
+    half = source.copy()
+    half[40:100, 100:200] += 0.06                   # the patch after a pull-back to 50 %: under flat_run_rise
+    assert broken(half) == 0.0
+    # Lifted shadow texture is not an edge: such a run is not flat for its own level.
+    rng = np.random.default_rng(31)
+    dark = np.repeat(rng.uniform(0.02, 0.06, (240, 360, 1)).astype(np.float32), 3, axis=2)
+    assert assess_pixels(dark, dark * 4.0, thresholds=AUTO)["metrics"]["flat_runs_broken"] == 0.0
+    loose = assess_pixels(dark, dark * 4.0, thresholds={**AUTO, "flat_run_tolerance": 1.0})
+    assert loose["metrics"]["flat_runs_broken"] > limit     # the tolerance is what keeps it out
+
+
+def test_white_made_grey_anywhere_in_the_frame_is_a_fault():
+    source = np.full((240, 360, 3), 0.46, dtype=np.float32)
+    cloud = np.zeros((240, 360), bool)
+    cloud[20:50, 40:80] = True                      # 1,200 of 86,400 pixels, and no mask is given
+    source[cloud] = 1.0
+
+    def run(level, src=source, where=cloud, **thresholds):
+        out = src.copy()
+        out[where] = level
+        return assess_pixels(src, out, thresholds={**AUTO, **thresholds})
+
+    grey = run(0.75)
+    assert DULLED in grey["failures"]
+    assert abs(grey["metrics"]["dulled_white_fraction"] - 1200 / 86400) < 1e-9
+    assert DULLED not in run(0.95)["failures"]                    # still a white
+    bright = source.copy()
+    bright[cloud] = 0.95
+    assert DULLED not in run(0.60, src=bright)["failures"]        # it was not white in the original
+    speck = np.zeros_like(cloud)
+    speck[20:23, 40:45] = True                                    # 15 pixels: under dulled_white_share
+    small = np.full_like(source, 0.46)
+    small[speck] = 1.0
+    assert DULLED not in run(0.60, src=small, where=speck)["failures"]
+    assert DULLED in run(0.60, src=small, where=speck, dulled_white_share=0.0001)["failures"]
+    assert DULLED not in run(0.75, light_dull_level=0.70)["failures"]
+    assert assess_pixels(source, source, thresholds=AUTO)["passed"]
+
+
+def test_only_an_auto_render_toward_a_goal_asks_for_the_auto_checks():
+    from autoedit.contract import RunConfig
+    from autoedit.pipeline import Pipeline
+    pipe, image = _auto_fixture()
+    fake, seen = _FakeAssess(), []
+
+    def spy(source, output, masks=None, thresholds=None, prepared=None):
+        seen.append((thresholds or {}).get("auto_checks"))
+        return fake(source, output, masks, thresholds, prepared)
+
+    with patch_assess(spy):
+        pipe.process_one("retry.jpg", image=image, batch_group="one shoot")
+        assert seen == [True]
+        del seen[:]
+        pipe.process_one("retry.jpg", image=image, auto_strength=0.0, batch_group="one shoot")
+        assert seen == [False]                      # strength 0 is the Simple render
+        del seen[:]
+        simple = Pipeline.build(RunConfig(backend="stub", compose=False, concepts=["sky"]))
+        simple.process_one("retry.jpg", image=image)
+        assert seen == []                           # a Simple run never reaches the check
--- a/tests/test_quality_config_validation.py
+++ b/tests/test_quality_config_validation.py
@@ -55,6 +55,8 @@
         {'remediation_factors': '0.5'}, {'remediation_factors': [False]},
         {'remediation_factors': [float('nan')]}, {'remediation_factors': [1.1]},
         {'preserve_exposure': 1}, {'clip_budet': .005},
+        {'dulled_white_share': 1.5}, {'dulled_white_share': -.1}, {'flat_run_tolerance': 'x'},
+        {'flat_run_rise': float('nan')}, {'flat_run_rise': 1.5}, {'flat_run_share': True}, {'auto_checks': 1},
     ]
     for overrides in invalid:
         with pytest.raises(ValueError):
@@ -81,3 +83,12 @@
     with pytest.raises(ValueError):
         assess_pixels(source, np.full_like(source, .99), thresholds={'clip_budget': float('nan')},
                       prepared=prepared)
+
+
+def test_a_quality_config_file_cannot_switch_the_auto_checks_on(tmp_path):
+    path = tmp_path / 'quality.toml'
+    path.write_text('auto_checks = true\n')
+    with pytest.raises(ValueError, match="declared by Auto's fault check"):
+        load_quality_config(path)
+    assert 'auto_checks' not in load_quality_config()
+    assert assess_pixels(_pixels(), _pixels(), thresholds={'auto_checks': True})['passed']
```

What each test holds the code to:

| Test | A mistake it catches (tried on a copy) |
|---|---|
| `test_auto_checks_run_only_for_a_caller_that_declares_them` | The checks running without the flag: fails. Also: with the flag, every other failure is as before, and two identical pictures read exactly 0 |
| `test_a_flat_stretch_made_uneven_is_a_fault` | An absolute tolerance: the dark texture fails it. The rise read from luma alone: the one-channel blotch fails it. It also holds the fault before a pull-back and its absence at half strength |
| `test_white_made_grey_anywhere_in_the_frame_is_a_fault` | A share of the white instead of the frame, a level other than `light_dull_level`, a mask requirement |
| `test_only_an_auto_render_toward_a_goal_asks_for_the_auto_checks` | The pipeline setting the flag at strength 0 or for Simple: fails |
| `test_a_quality_config_file_cannot_switch_the_auto_checks_on` | A config file that turns the checks on for every run |

On a copy of the tree without the source changes, the five new tests fail and the other 28 of the
two files pass.

**5. Docs.** One entry in `CHANGELOG.md` under "Scene-based Auto (F62)": Auto's fault check names
a white made grey anywhere in the frame and a flat area made uneven, for Auto alone; a photo that
fails is pulled back; the counts of the two development replays of "Done when". In the spec, the
"Checks under Auto" bullet gets one sentence after the halo sentence: two checks run for Auto
alone (ticket 31), `dulled_white` (white in the original and below 0.90 after, on more than 0.02 %
of the frame) and `flat_area_made_uneven` (a short run the original shows flat whose two ends the
edit moves more than 0.08 apart).

## What the checks do, measured

**On the panel's 31 renders.** The two measures on the accepted full-size renders, against the
original:

| | Photos with a clear halo, hard edge or blotch (10) | Every other photo (21) | The 5 clean among them | Limit |
|---|---|---|---|---:|
| Flat runs broken, ×0.0001 | 20.5, 17.2, 3.17, 1.23, 0.84, 0.57, 0.55, 0.51, and two misses: 0.05, 0.00 | 0.00 to 0.17 | 0.00 | 0.3 |
| The boundary check, for comparison | 0.060 to 0.205 | 0.061 to 0.236 | 0.146 to 0.230 | 0.25 |

| | Photos with white made grey | Every other photo | Limit |
|---|---|---|---:|
| White of the original below 0.90, share of the frame | 5.6 %, 3.8 %, 1.4 %, 0.29 %, 0.14 %, 0.07 % | 0.000 to 0.002 % | 0.02 % |

The six photos of the second table are four of the seven clear greyed highlights, the flattened
cloud and one mild one. The two misses of the first are a rim along a ridge beside a pylon and
colour blotches near the horizon, both too soft for a run of this length.

**The 31 again at full size, with the checks in the pipeline.** The Auto arm was rendered once
more from the copy with the diff; Simple and today's Auto arm are the renders the panel saw.

| Photo | The panel named | Today | With the checks | Pulled back by |
|---|---|---|---|---|
| 01 | halo, hard edge, cast | 100 %, 2.90 | 50 %, 2.77 | flat area |
| 03 | halo, hard edge | 50 %, 3.02 | 25 %, 1.43 | flat area |
| 05 | blotch, halo, hard edge | 100 %, 1.82 | 50 %, 0.92 | flat area |
| 08 | halo | 100 %, 4.25 | 25 %, 1.18 | flat area |
| 09 | blotch, fringe, greyed, halo, hard edge, smeared | 100 %, 6.69 | 50 %, 3.33 | flat area, then the white |
| 10 | cast, greyed | 100 %, 5.87 | 25 %, 1.71 | white |
| 11 | cast, greyed | 75 %, 3.68 | 25 %, 1.79 | white |
| 12 | fringe, flattened cloud | 100 %, 3.41 | 25 %, 1.04 | white |
| 13 | cast, hard edge, smeared | 100 %, 11.62 | 25 %, 4.86 | flat area |
| 14 | cast, greyed, halo | 100 %, 8.00 | 12.5 %, 2.16 | both |
| 22 | blotch, near-blown core, grain | 100 %, 3.76 | 25 %, 1.54 | flat area |
| 27 | greyed (mild) | 50 %, 4.58 | 25 %, 2.32 | white |
| 30 | banding, cast, greyed, crushed | 100 %, 12.27 | 0 %, Simple | white |

| On the 31 | Today | With the checks |
|---|---:|---:|
| Median distance from Simple | 3.41 | 2.30 |
| Photos at 3 or more | 19 (61 %) | 10 (32 %) |
| At full strength | 23 | 13 |
| Pulled back further | — | 13: 12 with a clear fault, 1 with a mild one, 0 clean |
| Median distance of those 13 | 4.25 | 1.71 |
| The flat-area check alone | — | 8 photos |
| The white check alone | — | 6 photos |
| New review marks, faults left in `fault_check` | 0, 0 | 0, 0 |

Eight photos with a clear fault are not pulled back. Six carry only kinds that stay with the goal:
four a cast, one a highlight that was not white, one a sun's glow the light check already holds
at 25 %. Two are misses of the flat-area check: the rim beside the pylon, and the photo with the
soft blotches, which stays at 15.71 from Simple.

**What is left after a pull-back.** A pull-back scales the whole edit, and the step at a mask's
outline scales with it. The check lets go when the step is under 0.08. Read again at a rise of
0.04, the eight photos the flat-area check pulls back hold 0.4 to 2.5 broken runs in 10,000 on
six, and 20.5 and 14.1 on two (photos 05 and 13). The clean photo with the faint band, which the
panel passed, reads 10.2. By the Planner's eye the blotches between the branches of 05 and the dark
band on the far range of 13 are fainter and still there, and so is the patch round the trees of 01.
T4's panel decides whether that is still a fault.

**The 12-photo sheet of ticket 21.** Rendered on today's tree and on the copy with the diff, with
the sheet's settings and masks. Today's tree gives what ticket 21 recorded, 5.52 and 8 of 12, with
one photo changed by ticket 26 (11.54 to 8.26).

| On the 12 | Today | With the checks | The flat-area check alone | The white check alone |
|---|---:|---:|---:|---:|
| Photos pulled back further | — | 4 | 3 | 2 |
| Median distance from Simple | 5.52 | 2.97 | 3.58 | 2.97 |
| Photos at 3 or more | 8 | 6 | 7 | 6 |

The four:

- The daylight frame with the white overcast sky: 75 % to 12.5 %, 16.06 to 3.61. Today its sky is
  a flat mid-grey with a teal patch in one corner. The flat-area check fails it down to 25 %.
- A sunset with a clipped sky above the cloud: 100 % to Simple, 10.33 to 0. Today the clipped part,
  5 % of the frame, is a flat yellow-green shape. Simple leaves it at 0.92, so Auto has 0.02 to
  spend and fails at every strength.
- A twilight frame of a town: 75 % to 25 %, 6.60 to 2.30. The glow on the horizon is dulled and a
  rim stands beside a building. Both checks.
- An overcast frame of a square: 50 % to 25 %, 12.33 to 7.54. Rims round the lamp posts and a
  column against the sky.

All four show the fault in today's render. None of the 12 gains a review mark.

**Sixty-six development photos no panel has seen.** The other photos of the 97 development labels
with a goal under the preview option, replayed at analysis size (Comments, "How it was measured").

| | Today | With the checks |
|---|---:|---:|
| The 66: median distance, photos at 3 or more | 4.22, 40 | 2.32, 27 |
| Pulled back further | — | 24 (the flat-area check alone 19, the white check alone 10) |
| Auto reads mist (23) | 4.58, 16 | 2.11, 7; 14 pulled back |
| Auto reads twilight (22) | 3.58, 12 | 2.46, 10; 4 pulled back |
| Auto reads sunset (13) | 3.47, 7 | 2.33, 6; 3 pulled back |
| Finished daylight pictures (4), the broader scene (4) | — | 2 and 1 pulled back |

The Planner looked at 13 of the 24. Of nine pulled back by the flat-area check, six show a plain
fault: a rim along treetops under a greyed sky, a far mountain bleached to a pale shape with a
hard outline, patches of lifted fog with holes, a dark band over a line of trees, a far peak
turned to a dark band, a rim round tree crowns. Three read just above the limit (0.00004 to
0.00008) and show nothing the Planner could name at sheet size; each loses one step of strength.
Of four pulled back by the white check, all show a white made grey; on two it covers under 0.2 %
of the frame. Mist is hit hardest: fog has no edges, so every region outline in it is a seam.

**Simple.** Against itself: 0 on both measures, by the test. Against the original: 0 on both
measures on all 31 full-size Simple renders and on all 97 replays. One photo of the 12-photo sheet
is the exception: Simple leaves its white overcast sky, a third of the frame, at 0.90, and fails
the white check itself. The fault is then inherited (ticket 21), and this check does not hold Auto
on that photo; the flat-area check did (Left out).

**White, across the 97.** 35 photos have white on more than 0.02 % of the frame. Simple leaves it
at 0.92 to 1.00, 0.97 in the median. Auto at full strength takes it below 0.90 on 26 of the 35.
Where Simple leaves a white at 0.92 to 0.94, Auto has little to spend, and the photo ends on
Simple or close to it: photo 30, the sunset of the sheet, one more sunset in the replay.

## Left out

- **A remedy for the cause.** The flat-area faults come from a mask's outline and a region move,
  not from the strength of the whole edit. Dropping or shrinking the move of the one region whose
  outline crosses a flat area would keep the frame's edit. That is ticket 24's kind of change (it
  names "a factor for the regions alone"), in the fit and the retry loop, and `flat_runs_broken`
  is the measure such a change can be scored on. Bring it when T4's panel still names the patches,
  or when a round is short of the distance bar for this check alone.
- **Masks that follow the picture.** A region outline where the photo has no edge is behind 8 of
  the 13 pull-backs on the 31; on three of them it is a land mask that takes in the sky between
  branches. A fill or a trim that compares colour across a mask's outline is a feature of its own
  (ticket 22 left the same idea out for gaps at the frame edge).
- **A fit that spares clipped pixels.** The goal's brightest percentile reads a clipped sky as
  1.0, above its range, and pulls `whites` down. A measure that leaves clipped pixels out, or a
  control that holds whites, would keep the rest of the edit on the 26 photos the white check
  stops. Ticket 23 left "sparing the light from a darker frame" out for the same reason.
- **Casts, darker land and frames, highlights lowered that were not white.** The goal's doing
  (ticket 30, O1). Tried as measures on the 31: the colour shift of neutral pixels, the turn of
  hue, the fall of the brightest percentile, darks pushed under 0.02 and 0.04. The best of them
  tells a named cast from the rest of the photos in 79 % of the pairs; the plain distance from
  Simple does so in 78 %. A check built on one of them would be a limit on the size of the edit.
- **Soft colour blotches** (two photos, one of them mild). Under a rise of 0.08; at 0.04 the check
  fails a photo the panel called clean. Bring a measure of its own, on colour and a longer run,
  when a panel names blotches the flat-area check passes.
- **Patches over textured land.** The pale patch on a far valley of photo 09 lies over wooded
  hills, which are not flat, so the check reads past it; the photo is caught for a rim on its
  summit. A check for uneven edits in texture needs more than runs of pixels.
- **Grain in lifted mist and a near-blown cloud core** (one photo, which the flat-area check pulls
  back for its blotch).
- **The white check when Simple already fails it.** Then ticket 21 holds Auto's step against the
  Simple render, where nothing is white, so Auto is free. Seen on one photo of the sheet and on
  none of the 97, and there the other check held. Bring a clause in `added_faults` that holds Auto
  to what Simple left of the original's white, when a sheet shows Auto greying a white that Simple
  left under 0.90.
- **The safe renderer and the tone report.** They judge an Auto result with
  `quality_runner.style_thresholds`, which does not pass the flag. Auto's own retry loop has
  applied the checks by then.

## Done when

- `PYTHONPATH=src python3 tests/run_all.py test_quality_pixels.py test_quality_config_validation.py`:
  33 passed (28 today), 0 failed, and
  `PYTHONPATH=src python3 -m pytest --collect-only -q tests/test_quality_pixels.py tests/test_quality_config_validation.py`
  collects as many.
- The whole suite is green on both interpreters, with five tests more than today on each. On the
  Planner's copy: 1,453 passed and 4 skipped on the system Python, 1,457 passed on `.venv`. Nobody
  edits `src/` or `tests/` while a suite runs.
- Before the first edit the Builder runs the stub pipeline into a scratch folder
  (`PYTHONPATH=src python3 -m autoedit.cli run ./test-corpus <scratch>/before --backend stub`).
  After the change the same command into `<scratch>/after` completes with sidecars and manifest,
  and its images are byte-identical to the ones in `before` (`cmp`).
- `PYTHONPATH=src python scripts/tone_report.py curated-dolomites-summer-2026/selected_raw --render --fail-on-regression`
  reports 0 dark→darker and 0 pushed-into-clipping for the default run.
- The 31 development photos, the Auto arm rendered again with the masks of the first run
  (`D=out-webloop/f62/daylight-dev`):

  ```
  mkdir $D/auto-3 && cp -R $D/auto0/.autoedit-masks $D/auto-3/
  AUTOEDIT_PROFILE= PYTHONPATH=src .venv/bin/python -m autoedit.cli run $D/originals $D/auto-3 --backend sam3 --style auto --auto-unreleased
  .venv/bin/python -I $D/fulldist.py $D/simple $D/auto-3
  .venv/bin/python -I out-webloop/f62/faults/fullcmp.py $D/simple $D/auto0 $D/auto-3 --day
  ```

  The Planner's run expects: `fulldist.py` counts 30 photos with a goal, median 2.31, 10 at 3 or
  more, 13 at full strength, and leaves out the one photo that ends on Simple; `fullcmp.py` lists
  the 13 photos and strengths of the table above, no new review mark and no fault left.
- The 12-photo sheet, the Auto arm rendered again with `--long-edge 768` into a new folder that
  starts with a copy of the masks of `out-webloop/f62/sheet/t21-23` (the run makes one SAM 3 pass
  for a word that cache does not hold, so it runs alone): four photos pulled back (to 12.5 %,
  Simple, 25 % and 25 %), a median of 2.97 and 6 photos at 3 or more against
  `out-webloop/f62/sheet/simple`, where today's tree gives 5.52 and 8.
- A Checker has reviewed the diff against this ticket, read-only, with findings as `file:line`,
  each fixed or answered. It confirms that Simple is byte for byte what it was on the smoke corpus
  and on the in-repo RAW corpus.
- T4's panel has looked at the new renders and its counts stand under Comments.
- `python3 scripts/check_public_repo.py` passes.
- No git writes: the owner gets a commit block.
- Not part of this ticket's "done": any `released = true`, any round on held-back photos.

## Tasks

Tiers as in [AGENT_ROUTING.md](../../AGENT_ROUTING.md). Every brief carries the standing rules: no
commit, stash, reset or branch switch; no download or install; no absolute local path, no personal
detail and no photo file name in a file that gets committed.

| Task | Tier | What | Proof |
|---|---|---|---|
| T0 | Session | Copy the Planner's `t31/` scripts, result files, `view/` and `full/` from the scratch folder to `out-webloop/f62/faults/` (private, never committed): a scratch folder does not last. `fullcmp.py` runs from there. The replay scripts (`cap.py`, `sim.py`, `m_final.py`) also need the analysis pictures of ticket 30's scratch folder (`t30/proxy`) | the folder |
| T1 | Builder (Sonnet, medium) | "What to build", steps 1 to 5, exactly as given. Files: `src/autoedit/configs/quality.toml`, `src/autoedit/quality.py`, `src/autoedit/pipeline.py`, `tests/test_quality_pixels.py`, `tests/test_quality_config_validation.py`, `CHANGELOG.md`, `docs/plans/F62-auto.md`. No other file. Protected area: no design choice is the Builder's | The first command of "Done when": 33 passed, 0 failed |
| T2 | Session | Both suites, the stub run, the tone report, the two development replays, the public-repo check | "Done when" |
| T3 | Checker (Opus, high) | The diff against this ticket and the invariants of `CLAUDE.md`, read-only | findings as `file:line` |
| T4 | Checker (Opus, high), a fresh agent told nothing of this ticket or of the first panel | The blind fault panel of ticket 29's step 6 on the 31 new renders: `t30_sheet.py $D/simple $D/auto-3 $D/sheet-3`, then every fault Auto added, in `$D/sheet-3/verdicts.json`. If the session renders them, also the development photos Auto reads as mist, which no panel has seen | `verdicts.json`; under Comments, per photo of the 13, what the first panel named and what this one names |

**Reading T4.** The Planner expects the hard edges, halos and blotches gone or mild on six of the
eight photos the flat-area check pulls back, still named on photos 05 and 13, and the casts where
they were. For the white check there is less to expect. The first panel named a greyed highlight
on two photos whose white stood at 0.92 and 0.93 after the light check's own pull-back, so a white
held at 0.90 may still read as greyed. If the panel still names a clear halo, hard edge or blotch
on more than two of the eight, the ticket goes back to the Planner with the panel's list. The
first thing to try is then a lower `flat_run_rise`, which is a stricter check; what it costs is
under Comments.

## Decisions taken without the owner

| Decision | Chosen | Reverse it by |
|---|---|---|
| Build checks that lower Auto's distance from Simple on every scene? | Yes. They are for Auto alone, Auto's scenes are unreleased, and the renders they stop are ones a panel names faults on. Default pixels do not change | Remove `"auto_checks": auto_active` from the one line in `pipeline.py` |
| How strict the flat-area check is | `flat_run_rise = 0.08`: the clear faults. A fainter step passes | `flat_run_rise = 0.04` in `quality.toml`, stricter: it also fails the panel's clean photo with the faint band, and on the 66 other photos pulls back 25 where 0.08 pulls back 24 |
| How small a white counts | `dulled_white_share = 0.0002`, a white of 0.02 % of the frame. The panel named one of 0.07 % | A larger share in `quality.toml` |
| The level a white may not fall under | Ticket 23's `light_dull_level`, 0.90, held against the original as ticket 21 holds every check. Where Simple leaves a white near 0.92, Auto ends on Simple | A level of its own for the frame-wide rule: a new key |
| Colour casts, darker land, highlights lowered that were not white | No check. The goal's doing; ticket 30's O1 | A ticket of its own, with a measure that beats the size of the edit |
| The limits were set with all 31 photos in view | Yes, after the first setting failed a clean photo of the held-out half. A fresh panel is the test (T4) | — |
| The safe renderer and the tone report | Not given the flag | Add it in `quality_runner.style_thresholds` |
| Names: the flag, the two failures, the four keys, the two metrics | As in the diff | A rename before the first release of a scene; no sidecar of a released scene holds them yet |

## Owner steps

| | Step | Proposed |
|---|---|---|
| O1 | Nothing is needed for the build. If wanted: say whether the faint patch left after a pull-back is acceptable. It decides `flat_run_rise` | Wait for T4's panel. The pictures, once T0 has copied them, are in `out-webloop/f62/faults/view/`: `after_a.jpg` shows three photos as Simple, Auto today and Auto with the checks; `sheet_a.jpg` the four photos of the 12-photo sheet; `rest_a.jpg` to `rest_c.jpg` photos no panel has seen |
| O2 | Ticket 30's O1 | Unchanged, and now more pressing. With the checks in place no scene on the provisional goal is near the distance bar on development photos. In the median: daylight 2.30 at full size; mist 2.11, twilight 2.46 and sunset 2.33 in the replay at analysis size |

## Comments

2026-11-30 — Planner (Fable, max). The measurement, the two checks and a prototype of them.
Nothing in `src/`, `tests/` or `scripts/` was changed in the checkout, and no held-back picture was
opened: every photo here is a development photo.

**How it was measured.**

- **The labels.** `verdicts.json` of ticket 30's T1, split into kinds by the words of each phrase.
  The counts by kind match the session's count in ticket 30.
- **The 31 pairs.** The full-size exports the panel saw (`simple/`, `auto0/`), brought to the
  analysis picture's shape the way the pipeline makes its own check picture, and the analysis
  picture of each original. Auto's masks and limits were taken from the pipeline itself by
  recording the arguments of its fault check. The existing checks were then run with exactly
  those. Two photos read just under the texture limit on the exported JPEG where the pipeline's
  own check had passed them.
- **Every strength.** For all 97 development labels the pipeline's own edit was applied to the
  analysis picture at 100, 75, 50, 25, 12.5 and 0 %, outside the retry loop, and each render kept
  with the arguments of its check. The retry loop was then replayed from the kept renders, with
  today's checks and with the new ones. On the 31 the replay and the full-size run with the checks
  agree on 11 of the 13 photos pulled back; the replay pulls back one photo the full-size run
  leaves, and misses two.
- **The prototype.** The diff on a copy of the tree. From it: both test suites, the stub run
  (images byte-identical to a run from an unchanged copy), the Auto arm of the 31 at full size,
  and the 12-photo sheet at full size twice, from the unchanged copy and from the changed one. For
  the 31 the masks came from the cache of the first run and no SAM 3 pass ran. The sheet's cache
  predates a word Auto asks for today, so each of the two sheet runs made its own SAM 3 pass, one
  after the other on `.venv`, into a copy of the cache; the 11 photos no ticket has changed since
  came out at the distances ticket 21 recorded.
- **The pictures.** The Planner looked at all 31 pairs, at maps of the measures on 19 of them, on
  13 of the other 66 and on 4 photos of the sheet, and at before and after on 7. One pair of eyes,
  knowing which side is which.

**How the checks were kept from fitting one set, and where that failed.**

- The 31 were split before any new measure was looked at: within each level of the panel's verdict
  (clear, mild, clean), in the order of the numbers, every second photo was held out. 16 photos
  for design, 15 held out.
- Four measures were tried on the design half only. A new edge stronger than three times the
  original's (too strict for a feathered edge: the patch of photo 01 read under it). Pairs of like
  pixels that come out unlike (it read the dark seams between rock and heather of a photo with no
  local fault). What a straight-line map of the original leaves over in a small window (no
  better than chance: colour edits are not straight lines in one channel). And the flat run, first
  with an absolute tolerance, then with the tolerance as built.
- The first setting, a rise of 0.04 and a share of 0.02 %, was fixed on the design half. There it
  caught 5 of 6 photos with a clear local fault, one photo faulted for another kind and no clean
  photo. On the held-out half it caught 3 of 4, and it failed one of the two clean photos and two
  photos faulted for another kind. The clean photo shows, at 100 %, a faint dark band in the sky
  along a ridge, which the panel had passed.
- The rise was then raised to 0.08 with all 31 in view. From there on no labelled photo is held
  out, and the numbers on the 31 are the numbers of a fitted set. Had 0.08 been picked on the
  design half, the gap there (0.09 to 0.55, ×0.0001) puts the limit where it is, and the held-out
  half reads 3 of 4 and none of the other 11. That is said after the fact.
- What stands in for a held-out set: the 12-photo sheet and the 66 other development photos, on
  which no limit was set, and T4's fresh panel.

**How far to trust it.**

- **That the old checks look elsewhere is firm.** It is their definition, and the numbers are
  plain: the boundary check reads the clean photos higher than the faulted ones.
- **The catch rates are in-sample.** 8 of 10 photos with a clear local fault, 6 photos with a
  white made grey. On other photos the flat-area check fired on 19 of 66 in the replay and the
  Planner confirmed six of the nine it looked at.
- **The panel is one reader.** It passed a faint band on one photo and named a "faint rim (mild,
  unsure)" on another. A limit cannot be set finer than that.
- **The replay overstates edges a little.** At analysis size a mask's feather is coarser. One
  photo fails the flat-area check in the replay and passes it at full size. The counts on the 66
  are from the replay.
- **Daylight is the scene the goal fits worst.** The 31 show more casts and greyed whites than a
  goal with daylight in it would give. Mist shows more seams.

**What it will not do.** Mend a fault. Tell a cast from a grade. See a soft blotch, a patch over
textured land, grain, or a white that Simple has already taken under 0.90. Make any scene meet a
release bar.

**What a lower rise costs.** With `flat_run_rise = 0.04` and a share of 0.02 %, on the 31 at
analysis size: 13 photos pulled back, the same median as with 0.08 (2.45 against 3.06 today in
that replay), 9 photos at 3 or more. On the 66: 25 pulled back, a median of 2.14, 23 at 3 or more.

The Planner's scratch folder `t31/` holds the harness (`cap.py`, `sim.py`, `loop.py`, `data.py`,
`cand.py`), the measures on the exports (`m_exist.py`, `m_new.py`, `m_unev.py` and three for the
measures that were dropped), the comparisons (`fullcmp.py`, `m_final.py`), the picture scripts
(`vis*.py`), the result files, the patch (`t31.patch`), two copies of the tree (`base/` unchanged,
`final/` with the diff), the full-size runs (`full/`) and the pictures (`view/`). T0 copies what
the later steps need. The kept renders of every strength (`cap/`, 6 GB) need not be copied:
`cap.py` makes them again in about an hour.

2026-11-30 — Checker (Opus, high), T3. Read-only review of the diff in `quality.toml`,
`quality.py`, `pipeline.py`, the two test files and the ticket-31 lines of `CHANGELOG.md` and the
spec. No MUST FIX.

- **The diff is the ticket's.** The added and removed lines of the five files match the patch under
  "What to build" line for line.
- **The flag.** The only writer is the fault-check line in `pipeline.py`, set from `auto_active`
  (a bool). `style_safety` comes from `load_quality_config()`, which rejects the key, so no config
  file reaches it. The quality runner, the safe renderer, the tone report, `experiments.py` and
  LightCraft's calls in `workflows.py` pass no flag (`style_thresholds` copies only the two clip
  budgets). Simple, strength 0 and an unreleased scene without the option leave it false or never
  reach the call. Without the flag `assess_pixels` adds no failure and no metric key.
- **The limits.** `quality.toml` only gains the four keys. They pass the generic check (finite,
  not a bool, not negative) and the new upper bound of 1.
- **The math.** Two identical pictures read exactly 0. An all-flat frame read 0 under a global lift
  and failed when half of it was lifted; frames of 3 x 3 and 3 x 40, an all-white frame greyed and
  a frame with no white behaved as expected. NaN, out-of-range values and integer (16-bit) arrays
  fail closed earlier in `assess_pixels` and never reach the new function. At the analysis size
  the run is 9 pixels (`round(0.011 x 768) = 8` pixels between its ends). A pure-black run counts
  as flat, since its tolerance is 0. An inherited fault is handled by `added_faults` unchanged, with
  the gap the ticket records under Left out.
- **The cost.** `assess_pixels` reads every picture through a sample of at most 1,024 on the long
  edge, so the new function never sees full size. On this machine, under load: 0.065 s at
  768 x 512, 0.15 s at 1000 x 667. `assess_pixels` on a 24 MP pair took 2.30 s without the flag and
  2.32 s with it. Called directly on 24 MP the measure would take about 30 s, but nothing does that.
- **The tests.** 33 passed, 0 failed, and pytest collects 33. On copies of `src/` under the scratch
  folder: reading the rise from luma alone fails the flat-area test; a share of the white instead
  of the frame fails the white test; the pipeline setting the flag always fails the pipeline test;
  an absolute tolerance (`<= flat_run_tolerance`) fails the flat-area test.
- SHOULD FIX (small), `tests/test_quality_config_validation.py:58`. No test holds the upper bound
  of `flat_run_tolerance` or `flat_run_share`. A copy that dropped those two from the loop at
  `src/autoedit/quality.py:77` passed every test. Add `{'flat_run_tolerance': 1.5}` and
  `{'flat_run_share': 1.5}` to the invalid list.
- NOTE, `src/autoedit/quality.py:318`. The dark-texture case catches the tolerance losing its
  luma factor, but not an absolute tolerance as low as the first prototype's 0.02. Uniform noise
  between 0.02 and 0.06 is rarely flat at 0.02, and a run that is flat cannot break after a lift
  of 4x. Leave it unless the tolerance is reworked.
- NOTE, `src/autoedit/quality.py:300`. A lamp or sun that is greyed fails both `dulled_light_source`
  and `dulled_white`. The pull-back is the same, but the note in `notes` lists both names.
- **Public repo.** `check_public_repo.py` passes, but it reads only tracked paths and this ticket
  is untracked. A grep of the ticket finds no home-folder path, personal detail or photo file
  name. `retry.jpg` is the test fixture's name, and `after_a.jpg`, `sheet_a.jpg` and
  `rest_*.jpg` are contact sheets in the private `out-webloop/`. The ticket-31 lines of the
  CHANGELOG are clean.

2026-11-30 (session, unattended run): T0 to T4 are done. The Builder applied the patch (it matches
the ticket's diff; 33 tests in the two files). The Checker found no MUST FIX; its SHOULD FIX (no test
held the upper limit of `flat_run_tolerance` and `flat_run_share`) is answered with two more invalid
configs, which fail on a copy whose check skips those two keys. T2: both suites green (1453 passed and
4 skipped; 1457 passed), stub images byte-identical to HEAD, tone report on the 110 in-repo RAW files
rc 0 (0 declared darker, 0 errors), public-repo check passes. The 31 development photos: 30 with a
goal, median 2.31, 10 at 3 or more, 13 at full strength; 13 pulled back further, 0 new review marks,
0 faults left; the 12-photo sheet: median 5.52 to 2.97, 8 to 6 at 3 or more. All as predicted.

T4, a fresh Checker told nothing of this ticket or of the first panel, on the 30 new renders: 24 carry
a fault Auto added, 6 of them only mild; 6 are clean (first panel: 26 of 31, 6 only mild). By kind:
colour casts 18, greyed whites or light 11, halo 6, blotches 5 (2 mild), smeared detail 5 (3 mild),
hard mask edges, banding and fringes 0. On the eight photos the flat-area check pulls back, a clear
halo, hard edge or blotch is still named on two (01: a halo; 05: halos and blotches), so by "Reading
T4" the ticket does not go back to the Planner. Per photo of the 13 pulled back, first panel against
this one: four now clean (a halo and hard edge; halo streaks; a beige sky, mild; posterised greyed
cloud with a cast), three now mild only (a smeared range with a hard edge; an olive sky with a rim; a
blotch and a near-blown core), one with its blotch, hard edge and fringe gone and greyed whites and a
cast left, two keep their halo (one also its blotches), and the three the white check alone pulls
back keep greyed, pink or lavender cloud, as the ticket expected of a white held at 0.90. Casts and
greyed whites outside the checks' reach remain ticket 30's O1.
