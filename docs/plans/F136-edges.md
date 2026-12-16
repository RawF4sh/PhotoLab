# F136 sub-spec. An outline that carries a stop

Status: written 2026-12-15 by ticket 31 of [F131](F131-engine-programme.md), sub-feature F136, from
ticket 30's table (`out-engine/edges/base.json`, `out-engine/edges/STRESS.md`). Ticket 32 builds
it (Builder, Sonnet, high), ticket 33 reviews and measures it. Size M.

Ticket 32 builds what this page says and nothing it does not say. The change is one new way to
make the feather of a regional alpha, behind a run setting that is off. `edit/ops.py`, `quality.py`,
`configs/quality.toml`, `edit/gates.py` and the order of the stages are not touched.

## Goal

A regional exposure edit of one stop on the sky or on the land shows no rim, patch or hard edge on
most photos of the stress set, with a setting on. Today the sky does not carry that: the median
largest clean step of the sky is half a stop.

## The baseline, and the decision

Ticket 30's base arm (SAM 3, all 60 photos of `stress`, 160 regions, 0 photos failed). "Clean" is
the largest step of `0.25, 0.5, 1.0, 1.5` before the first of three edge checks fails
(`severe_region_boundary_artifact`, `sky_edge_halo`, `flat_area_made_uneven`). A region that never
fails is counted at 1.5, the largest step tried.

| Group | Regions | Median of the smaller of up and down | Carry one full stop |
|---|---|---|---|
| sky | 60 | **0.50** (up 1.00, down 1.00) | 47 % |
| land (every other region) | 100 | 1.50 | 89 % |

The land already carries the largest step tried. The sky does not, so ticket 30's stop rule does not
close F136. The sky first fails on `flat_area_made_uneven` (28 of 60 in each direction) far more
often than on any other check. That check reads a run of about 70 full-size pixels that the photo
shows flat, and fails when the edit moves its two ends apart. So the typical sky fault is a mask
outline that lies where the photo has no edge, and a feather of 27 pixels is far too narrow to turn
a one-stop edit into a ramp over a flat area. This is the case the case loop's iter-07 named.

## The four candidates, measured

Every number below is against the rows of `base.json` for the same photo and region, and comes from
files under `out-engine/edges/proto/` (see "The prototype"). The check used for "clean" is the
product's own `quality.assess_pixels` with `auto_checks`, the same steps, the same exposure edit
through `apply_image`.

| | Idea | Photos measured | Sky median, base to arm | Regions that fall / rise | Broken like-ended pairs at one stop | Seconds of `build_alpha`, 22 MP, all regions of a photo |
|---|---|---|---|---|---|---|
| **2** | Feather width follows the picture | **all 60** | **0.50 to 1.50** | **0 / 33** of 160 | **152,150 to 47,315 (-69 %)**; sky 108,265 to 31,545; land 43,885 to 15,770 | 1.07 to 1.33 (+0.26) |
| 1 | Guided filter at the photo's own size, in tiles along the outline | 30 (the first 15 of a spread, and the 15 photos with the weakest sky) | 0.50 to 0.50 | 18 / 1 of 80 | sky 71,416 to 70,326; land 22,809 to 21,691 | 1.07 to 1.81 (+0.74) |
| 3 | Outline moved to the nearest strong edge, 3 analysis pixels | 30 (same photos) | 0.50 to 0.50 | 11 / 8 of 80 | sky 71,416 to 38,763; land 22,809 to 21,556 | 1.07 to 1.66 (+0.59) |
| 4 | `snap_edges` (F39) as it is | not measured yet | | | | |

Files: candidate 2, `out-engine/edges/proto/arms/c2.jsonl` and `out-engine/edges/proto/table_c2_60.md`;
candidates 1 and 3, `arms/c1.jsonl`, `arms/c3.jsonl` and `table_c1c3.md`; seconds,
`out-engine/edges/proto/bench.json`.

**Candidate 4.** `out-engine/edges/snap.json` (ticket 30's second arm) was not there when this page was
written. Candidate 4 is measured later, by ticket 30's second arm. Its row is left open here:
`snap_edges` moves only gaps next to the frame edge, not the outline inside the picture, so it is not
expected to reach the sky's `flat_area_made_uneven` faults. If the arm shows a gain, it is a separate
setting that already exists and it combines with this one; it does not change the choice.

**Dropped, candidate 1** (guided filter at full size in a band). The edge is already sharp where the
photo has an edge. The faults are where it has none, and a finer guide cannot help there. The median
of the sky does not move (0.50), 18 of 80 regions fall (13 of 50 land regions; the mountain median
falls from 1.50 to 1.00), and it costs the most time of the three.

**Dropped, candidate 3** (outline moved to the strongest nearby edge, by a watershed on the photo's
luma between the mask pulled in and pushed out by 3 analysis pixels). Fewer broken pairs on the sky
(-46 %), but the median does not move (0.50), 11 of 80 regions fall and 8 rise (the mountain median
falls from 1.50 to 1.00). A strong nearby edge is often a branch, a cloud edge or a ridge in front
of the real outline, so the outline jumps to the wrong one. It also needs OpenCV.

**Candidate 2 is chosen.** It is the only one with no region that falls (0 of 160) and it moves the
sky's median from 0.50 to 1.50.

## The change (candidate 2)

In `edit/mask.py`, `build_alpha` gains one keyword, `adaptive: dict | None = None`. With `None`, or
without a guide, the function is today's, line for line. With a dict and a guide, the final step
`_guided_feather(alpha, guide, radius)` is replaced by `_adaptive_feather(alpha, guide, radius,
adaptive)`. The upsample of the proxy mask is not changed. All the new work runs at the same reduced
size as `_guided_feather` (`_GUIDE_CAP`, 1600 pixels at most), then the alpha is upsampled once, as
today:

1. `q` is today's result: the reduced alpha, filtered by the guided filter with the reduced guide,
   radius `r_s = max(1, int(radius * scale))`, `eps = 1e-3`.
2. Photo edge strength: the guide is blurred with `gaussian_blur(g, 1.0)`, the gradient is the
   central difference over two pixels, `grad = hypot(gx, gy)` (luma per pixel at the reduced size).
3. `near` is the largest `grad` within `max(2, adaptive_near * r_s)` pixels, from
   `-box_min(-grad, reach)`.
4. `on_edge = smoothstep((near - adaptive_edge_lo) / (adaptive_edge_hi - adaptive_edge_lo))`, then
   smoothed by `gaussian_blur(on_edge, max(1, adaptive_blend * r_s))` and clipped to [0, 1], so the
   width changes along the outline and not at once.
5. `wide = gaussian_blur(q, max(1, adaptive_wide * max(sh, sw)))`, `sh, sw` the reduced size.
6. `alpha = on_edge * q + (1 - on_edge) * wide`, clipped to [0, 1], upsampled to full size.

Where the outline lies on an edge of the photo `on_edge` is near 1 and the alpha is today's. Where
the photo has no edge near the outline it is near 0 and the alpha is the same alpha blurred wide, so
the edit fades out over a few per cent of the frame instead of 27 pixels. Away from the outline the
alpha is 0 or 1 and stays so.

### Keys under `[masks]` in `rules.toml`, first values

```toml
[masks]
snap_edge_px = 12        # (today's key, unchanged)
# With `adaptive_feather` on (F136): the feather is narrow where the outline lies on an edge of the photo and wide where
# the photo has no edge near it. Sizes are fractions of the long edge or multiples of the concept's own feather radius.
adaptive_wide = 0.03      # sigma of the wide feather, share of the long edge. 0 = no change at all
adaptive_edge_lo = 0.015  # photo edge strength (luma per pixel at 1,600 px) below which the outline counts as on no edge
adaptive_edge_hi = 0.05   # ... and above which it counts as on an edge
adaptive_near = 2.0       # how far from the outline an edge may lie to count: this many feather radii
adaptive_blend = 2.0      # how smoothly the choice changes along the outline: this many feather radii
```

Read as `(self.rules.get("masks") or {})`, as `snap_edge_px` is. `adaptive_wide = 0` returns today's
alpha byte for byte (tested in prototype). `adaptive_edge_hi` must be larger than `adaptive_edge_lo`;
`rules` validation is not needed, the code clamps the denominator.

**Why these values.** Tried on the 15 photos with the weakest sky (not the whole set), the wide
feather at 0.02, 0.03 and 0.05 of the long edge gave the same sky: median of the up step 0.50 to
1.00, one full stop 0 % to 40 % in all three, broken pairs 41,601 to 11,222, 10,265 and 9,569 (file
`arms-weak/` with `table_weak15.md`). The result is not sensitive to the width, so 0.03 stays. The
edge thresholds were set once, by estimate, between a clear sky and rock edge (a step of about
0.3 in luma over two or three pixels) and a hazy one, and were not tuned; they were not varied in
the prototype.

## The run setting

`adaptive_feather`, a boolean, off. A field of `RunConfig` in `contract.py` (comment: "regional masks
get a feather that follows the photo: narrow on an edge, wide where there is none (F136); off, masks as
before"), a line under `[run]` in `configs/defaults.toml`, a `[setting.adaptive_feather]` entry in
`configs/settings.toml` (label "Soft edges follow the picture", group `quality`, help "Where the edge
of the sky or the land lies on a clear edge of the photo it stays sharp. Where the photo has no edge
there, the change fades out over a wider band, so a strong edit leaves no seam. Off: edges are
feathered the same width everywhere."), the CLI flag `--adaptive-feather` with its entry in `cli.py`'s
key list and mapping, and the settings snapshot. As for every new run setting, `audit.run_config`
in the sidecar gains `"adaptive_feather": false`.

In `pipeline.py` a method next to `_snap_px` (line about 1781):

```python
def _adaptive(self) -> dict | None:
    """The [masks] keys of the adaptive feather (F136), or None with the setting off."""
```

It returns `None` when `self.cfg.adaptive_feather` is false, else a dict of the five keys (the names
without the `adaptive_` prefix: `wide`, `edge_lo`, `edge_hi`, `near`, `blend`), with the file's
values. It is handed to `build_alpha` at the two regional calls of the apply stage in `process_one`:
the cells of an adjustment plan (`build_alpha(fmask, full_hw, feather_px, guide=guide)`) and the
plain regions (`build_alpha(r.mask, full_hw, cm.feather_px, guide=guide)`). The other callers keep
calling `build_alpha` without it: the proxy-size `held_regions`, `_build_guard`, `compose.py`,
`night.py`, `backdrop.py`, `workflows.py`. Their alphas are not regional edits of the kind the stress
test measures.

`scripts/engine_report.py` (`stress`): `_stress_region` takes the dict and passes it on,
`cmd_stress` passes `pipe._adaptive()`, so `stress ... --set adaptive_feather=true` measures the
setting. Today `cmd_stress` builds the pipeline from `--set`, so no other change is needed.

## Invariant 4, as it stands

The masks are made on the analysis picture, upsampled and feathered at apply. No new full-size
stage is added: the new work runs at the same reduced size as today's guided filter and is upsampled
once. No pixel is edited from more than one region: `apply_image` still arbitrates the claims
(`a_eff = alpha * (1 - claimed)`), so where a wide feather of the sky reaches over land the
region of higher priority keeps the pixels it claimed. Global ops still apply everywhere. The
identity stays: `apply_ops({})` is not touched. The only change in a region's alpha is its feather
width where the photo has no edge.

## Tests

- No op changes, so no new op math test. `tests/test_ops.py::test_identity_is_noop` stays green,
  untouched.
- Off is today (`tests/test_mask_feather.py`): on a fixed synthetic mask and guide (generated in the
  test, seeded), `build_alpha(...)` with no `adaptive` argument, with `adaptive=None` and with
  `adaptive={"wide": 0, ...}` give the same bytes. The Builder records the SHA-256 of today's output
  before editing and the test holds it.
- Narrow on an edge: guide with a hard vertical edge, mask outline on the edge (the existing
  `test_build_alpha_guided_sharpens_vs_gaussian` fixture). With `adaptive` on, the mean absolute
  difference from the off alpha is under 0.02.
- Wide where there is none: constant guide with a small noise, mask outline in the middle. With
  `adaptive` on, the distance between alpha 0.1 and alpha 0.9 along a row is at least 4 times the
  off distance. Alpha stays within [0, 1], float32, the shape asked for.
- A guide not larger than `_GUIDE_CAP` (no resize) and one larger both run. A call without a guide
  gives today's Gaussian feather whatever `adaptive` is.
- `tests/test_edge_masks.py`: with the stub, `Pipeline._adaptive()` is `None` for a default config
  and a dict of five numbers with `adaptive_feather=True`; a stub render with the setting off is
  byte-identical to a render of a config that does not mention it; with the setting on the stub
  run completes and returns pictures of the same size.
- The setting: `RunConfig().adaptive_feather is False`, the CLI flag sets it, the settings schema
  snapshot is updated (`tests/test_settings_schema.py`).

## Files ticket 32 may touch

`src/autoedit/edit/mask.py` (`build_alpha`, new `_adaptive_feather`, new `_smoothstep01`),
`src/autoedit/pipeline.py` (`_adaptive()`, and the two calls above), `src/autoedit/configs/rules.toml`
(the five keys), `src/autoedit/contract.py`, `src/autoedit/cli.py`, `src/autoedit/configs/defaults.toml`,
`src/autoedit/configs/settings.toml`, `tests/snapshots/settings_schema.json`,
`scripts/engine_report.py` (`_stress_region`, `cmd_stress`, as above), `tests/test_mask_feather.py`,
`tests/test_edge_masks.py`, `CHANGELOG.md`. `edit/apply.py` is not touched. Not
`edit/ops.py`, `quality.py`, `configs/quality.toml`, the order of the stages, `web/service.py` and
`web/recipe_plan.py` (the setting is not added to their key lists: a later feature may do so).
Not beside any other ticket that adds a run setting.

The new helpers use `box_min`, `gaussian_blur` and `guided_filter` of `edit/filters.py`, which
exist. Nothing is added to the core dependencies. OpenCV, when present, accelerates `box_min`
and the blurs as it does for the rest of the feather; without it the numpy path runs.

Proving command: `PYTHONPATH=src python3 -m pytest tests/test_mask_feather.py tests/test_edge_masks.py
tests/test_settings_schema.py tests/test_render_path.py -q`, then, with the SAM 3 mask cache linked
into the folder the run reads it from (the frozen `stress` does not read a cache: the base arm ran SAM 3
live, and masks from the cache are the same masks, as the prototype's reference rows equal the base
rows),
`AUTOEDIT_PROFILE= PYTHONPATH=src .venv/bin/python scripts/engine_report.py stress out-engine/sets/stress
out-engine/edges/built.json --backend sam3 --set adaptive_feather=true`.

## Acceptance for ticket 33

The programme's first values, confirmed or corrected by this prototype. All against
`out-engine/edges/base.json` on the 60 photos of `stress`, SAM 3, the frozen tree of ticket 33.

1. **The median largest clean step of the sky rises by half a stop or more.** Confirmed; the
   prototype gives +1.00 (0.50 to 1.50). Corrected for the land: the land is at 1.50 in the base arm,
   which is the largest step tried, so it cannot rise; its bar is that it does not fall (1.50 stays).
   The prototype's all-regions median is also 1.50 to 1.50. The share of sky regions carrying one
   full stop is recorded (base 47 %, prototype 72 %), not a bar.
2. **No region's clean step falls.** Confirmed: for every one of the 160 (photo, region) rows, the
   smaller of the up and down clean steps is at least the base row's. Prototype: 0 fall, 33 rise
   (27 sky, 6 mountain).
3. **The like-ended pairs broken at one stop fall.** Confirmed, and made exact: the sum over all
   regions falls, and the sum over the sky and over the land falls each. Prototype: 152,150 to 47,315
   (-69 %); sky -71 %, land -64 %. One region of 160 had one broken pair more than before (0 to 1).
4. **The render takes at most 10 % longer.** Kept. Prototype: `build_alpha` at 22 MP costs 0.26 s
   more CPU per photo (1.07 to 1.33 s for all regions, the minimum of three runs, median of three
   photos), which is about 2 to 3 % of the apply stage's 10 to 13 s seen in the sidecars of
   `out-engine/edges/proto/render/`, on a machine so loaded that those render times are too noisy
   to compare (3-photo render CPU 83.0 s off, 95.0 s on). Ticket 32 measures it properly: the apply
   stage's time in the sidecar, the median of twelve photos, off against on, run one after the other.
5. With the setting off, the quick pins read 0 changed and the full pins 0 changed (the sidecar's
   `audit.run_config` gains one key; pixels do not change).
6. The Checker's crops (20 photos, at one stop on the sky and on the land, three crops at 100 % along
   the outline, today's beside the new, sides at random): the new side is named for a rim, a patch
   or a hard edge on no more pairs than today's.

Beyond the bars, the Checker looks for one new risk of this change. Where the photo has no edge,
the sky's edit now reaches over land by up to a few per cent of the frame, so a lifted sky can
brighten a hazy ridge near the outline. In the crops of the prototype (below) this showed as a
softer edit near the outline and no rim; the three edge checks cannot see a gentle brightening of
land, so the crops must.

## The prototype

Copies of the frozen tree `out-engine/tree/f136`, `out-engine/edges/proto/c1`, `c2`, `c3` (src and
scripts) and `ref` (the unchanged tree plus one line in `stress` that reads the mask cache), each
candidate behind a key that is off when unset. The candidates run in one process: `driver.py` loads
each copy's `mask.py` as a separate module, reads the masks once through the mask-cache link, and
runs the product's checks on each alpha. It takes the exposure steps on the picture sampled with the
stride the checks use (1,024 pixels on the long edge) and the alpha built at full size, which is
what `quality.assess_pixels` reads for these three checks. It was checked on the first 15 photos
against the unchanged `stress` rows of `base.json`: the `ref` arm matches all 38 regions in the
clean step, the first failing check and the broken-pair counts. `.venv/bin/python`,
`AUTOEDIT_PROFILE=` empty, one process at a time, two threads.

- Neutral value: with the key off, each prototype's `build_alpha` returns the bytes of the unchanged
  one on every region of a 22 MP photo (18 of 18 checks, `out-engine/edges/proto/neutral.log`).
- Candidate 2 on all 60 photos: `arms/c2.jsonl`, `table_c2_60.md`. With the steps extended to 2.0 and
  3.0 on the first 15 photos (`arms-hi/`, `tablehi.md`): sky median 1.50 and land 2.00 for both the
  unchanged tree and candidate 2, mountain 1.75 to 2.00, no region falls, broken pairs the same as
  above. So the gain does not cost anything at stronger edits.
- Crops, ten looked at per candidate (`crops/`, `crops-weak/`, `montage_*.png`; each tile is the
  original, today's edit and the candidate's, at one stop, 2x): candidate 2 shows no rim, patch or
  hard edge. Today's side shows a visible horizontal seam or band in flat sky on 2 of the 10, which
  candidate 2 does not. Two crops show the edit fading slightly before it reaches the outline, as
  intended. Candidates 1 and 3 are indistinguishable from today's at this size, and show no new
  fault and no gain.
- Time: `bench.json`, `render.log`. Candidate 1 +0.74 s, candidate 3 +0.59 s, candidate 2 +0.26 s of
  `build_alpha` per 22 MP photo.

Not done in the prototype: ticket 30's second arm (candidate 4); a render of the set with SAM 3 in
the product (the prototype changes only `build_alpha`); the full pins; the tone gate (the setting
changes only a feather, but ticket 33 runs it); a Checker's blind read of the crops.

## Decisions

For the owner: O10 of the programme, the finer outline as the default, stays "Off" until ticket 33
has run. This page does not propose turning it on.

Taken without the owner: the setting's name is `adaptive_feather` (the prototype's measure is a
feather that follows the picture); the five keys live under `[masks]` beside `snap_edge_px`; the
sky and the land are not given different widths; the web settings lists are left alone.

## Result

(Left empty for ticket 33.)
