# F140 sub-spec. Noise the engine measures

Status: written 2026-12-14 by ticket 44 of [F131](F131-engine-programme.md), finding G6. Ticket 45
builds it (Builder, Sonnet, high), ticket 46 reviews the diff and measures it. Size M.

Ticket 45 builds what this page says and nothing it does not say. Not touched: `edit/ops.py` (the
denoise and sharpen ops are used as they are), `quality.py`, `configs/quality.toml`, and the
order of the stages in `pipeline.py`.

## Goal

Today the rules know a photo's noise only by its EXIF ISO. A file whose ISO reads 0 (CR3, RAF, a
stripped JPEG) is sharpened in full and never denoised, and the denoise rule counts the planned
exposure but not the black-pinned shadow lift. On the 53 RAW files of the `swiss` set the shadow
lift is 57 % of the whole planned lift at the median (`shadows_ev` 0.55 EV against `exposure`
0.30 EV, rule values before intensity, stub statistics).

After this feature, with the new run setting `measured_noise` on:

- every photo the pipeline decodes itself carries `noise_levels`, the luma noise of the source as
  decoded, in 8-bit levels;
- the denoise and sharpen rules read `noise_levels` and the whole planned lift
  (`planned_exposure + planned_shadows_ev`), and fall back to today's ISO rules on a photo
  where nothing could be measured.

With the setting off, every exported image is byte-identical to today's. The one change in a
sidecar is the new statistic (point 3).

## 1. Is the estimate good enough to decide on (answered: yes, in a changed form)

Trial of 2026-12-14, read-only, on the decoded picture at its own size (default decode,
`.venv/bin/python`). The photos: the 125 photos of `out-engine/sets/swiss`, plus the 14 photos of
the full `swiss` corpus at ISO 6400 and more (five RAW, nine JPEG; the set has none). That makes
58 RAW files (ISO 200: 5, 400: 40, 800: 8, 6400: 2, 10,000: 2, 12,800: 1) and 81 camera JPEGs
(200: 11, 400: 44, 800: 17, 6400: 2, 10,000: 5, 12,800: 2). All are from one camera. Rank
correlation is Spearman's, with ISO.

| Estimate | RAW rho | RAW rho, ISO ≤ 800 only | JPEG rho | What failed |
|---|---|---|---|---|
| A. The inspector's `noise_sample` as it is | **0.540** | 0.693 | 0.564 | Flat near-white snow (patch values 0.99, no grain left) is picked as the quietest and reads 0.00. Both ISO 10,000 RAW files read 0 |
| B. A, without patches holding a pixel at or below 0.02 or at or above 0.98 | 0.537 | 0.688 | 0.600 | The quietest quarter is still the bright snow and sky, where grain hardly shows |
| **C. B, read only in patches of mean luma ≤ 0.6 when at least 8 qualify (else as B)** | **0.753** | 0.660 | **0.764** | Chosen |
| D. As C with mean ≤ 0.4 | 0.774 | 0.691 | 0.702 | Five JPEGs of blown snow at ISO 10,000 have too few dark patches |
| `ops._grain_sigma` on the whole frame (MAD of luma minus a 1 px blur) | 0.141 | – | 0.345 | Texture reads as grain. 248 ms |
| Grain in flat dark 48 px patches (F7's own measure) | 0.347 | – | 0.565 | Most frames have no flat dark patch |

**The stop is not applied.** The inspector's estimate as it is fails it (0.540 under 0.7), so the
statistic is not taken with it as it is: it is taken with estimate C, which passes (0.753 on the
RAW files). The correlation rests mostly on the five high-ISO RAW files against the 53 at
ISO 200 to 800. Inside ISO 200 to 800 alone it is 0.660, because there the brightness of the
decode moves the estimate as much as the ISO does (below).

Medians of estimate C by ISO, in 8-bit levels (p10 to p90 in brackets):

| ISO | 200 | 400 | 800 | 6400 | 10,000 | 12,800 |
|---|---|---|---|---|---|---|
| RAW | 0.53 (0.51–0.56) | 0.79 (0.69–1.00) | 1.01 (0.96–1.14) | 4.17 (2.65, 5.68) | 3.64 (3.63, 3.64) | 6.83 |
| JPEG | 0.35 | 0.48 | 0.71 | 2.95 | 2.94 (one of five, blown snow, has no qualifying patch) | 3.73 |

A camera JPEG reads half to two thirds of its RAW's noise: it has been denoised in the camera. A rule on the
measure gives it less noise reduction than a RAW file at the same ISO, which is what its grain
asks for.

**Linear on made-up noise.** A clean ISO 200 JPEG, downscaled to 1500 px (its own texture reads
2.29 there), with Gaussian noise of known sigma `s` added. Independent noise per channel has a
luma sigma of 0.754 `s`; the estimate should be `sqrt(2.29² + (0.754 s)²)`:

| s (levels) | 2 | 4 | 8 | 16 |
|---|---|---|---|---|
| expected | 2.73 | 3.78 | 6.45 | 12.27 |
| read | 2.75 | 3.82 | 6.56 | 12.33 |

Noise equal in the three channels (luma sigma `s`): 16 expected 16.16, read 16.13. The estimate
adds in quadrature and is linear to within 2 %.

**What else moves it** (on the ISO 12,800 RAW file, which reads 6.86):

- *Brightness of the frame.* The picture is gamma-encoded, so the same sensor noise reads lower in
  a darker decode: −1 EV reads 4.91 (×0.72), +1 EV reads 9.31 (×1.36). This is why the rule
  multiplies by the planned lift, as F7's does.
- *Fine texture.* At native size the cleanest frames read 0.33 to 0.58. Six of the 125 frames at
  ISO 200 to 800 read above the rule's start of 1.2: one RAW file (1.29) and five JPEGs (1.22 to
  2.04, snow and a forest). At 2.04 the rule asks for 35 % of full strength times the lift factor.
  The op measures its own grain and fades its chroma filter on a clean frame (F7), so the harm is
  bounded; ticket 46's crops look at these frames.
- *Sharpening in a JPEG.* `ops.sharpen` at 7 raises the estimate by 11 %, at 15 by 23 %, at 30
  by 43 %.
- *A downscale.* Half size reads 2.58 (÷2.66), quarter size 1.66. This is why it is read at the
  decoded size and never on the proxy.

Evidence: the trial scripts ran from the session's scratch folder and are not kept; their numbers
are the ones above. Ticket 46 keeps its own prototypes under `out-engine/noise/proto/`.

## 2. Where it is taken

In `Pipeline.process_one`, on `img` directly after decode (next to `decoded = img`), before
segmentation and before any edit:

- **Only on a picture the pipeline decoded itself at its own size:** `image is None and not
  img.decode_info.get("half_size")`. That is every CLI, batch and app export (the export job calls
  `process_one` without `image`), a RAW file with or without fast analysis (with `do_apply` the
  full development is `img`). Not measured, `noise_levels = 0.0`: a picture handed in by a caller
  (`image=`, as the app preview, variants, calibrate, lookcard, style save and workflows do; they
  hand in a reduced copy) and a RAW file read with `do_apply=False` (its half-size development).
  The rule then falls back to the ISO rule (point 4).
- **Cost:** 10 ms at the median on a 22 MP RAW decode, 14 ms on a 22 MP JPEG; at most 250 ms,
  measured with the machine at a load of 33. The estimate reads at most 1,024 patches of 16 by 16
  pixels, whatever the frame's size. The time falls inside the existing `decode_proxy` stage time;
  no new timing key.
- **Taken on every run**, the setting on or off: it costs a few milliseconds, no rule reads it in
  a default run, and every sidecar then shows a photo's noise, which ticket 46 and the owner read.

## 3. The statistic

`GlobalStatsModel.noise_levels: float = 0.0`: *the luma noise of the source as decoded, in 8-bit
levels: the median diagonal-Haar RMS of the quietest quarter of up to 1,024 sampled 16 px patches
that hold no pixel at or below 0.02 or at or above 0.98, read in the patches of mean luma 0.6 or
less when at least 8 qualify; 0 when it was not measured or no patch qualifies.*

- It is set by the pipeline after `stats_mod.compute` (as `after_dark` is), on `gstats` and on
  `candidate_stats[0]` when that exists. `stats.compute` itself does not measure it: the "after"
  statistics of the edited picture keep 0, and so do the statistics `quality_runner.py` measures
  again on its own downscale for its report, after the pipeline has decided.
- **Sidecar:** the global statistics gain `"noise_levels"`. Nothing else changes in a default
  sidecar but `audit.config_digest` (the config files gain keys).
- **Settings snapshot** (`tests/snapshots/settings_schema.json`): unchanged, because the setting is
  hidden (point 5, decision O-F140-1). **API snapshot** (`tests/snapshots/api_v1.json`): unchanged,
  it lists routes only.
- The statistics the AI refine sends gain one number. No pixel more leaves the machine.

## 4. The rule set

### The rule variable `planned_shadows_ev`

Made the way `planned_exposure` is, in `rules.py::_eval_block`: the block's `shadows_ev` value
times the intensity, 0 when the block has none. `shadows_ev` is evaluated second, directly after
`exposure`, so every later rule can read it whatever the TOML order. The returned settings keep
today's key order exactly (exposure first, then the block's order), so a default sidecar is
byte-for-byte the same. `shadows_ev` reads only statistics and `planned_exposure`, so evaluating it
earlier changes no value.

Reference code (replace the body of `_eval_block`):

```python
def _eval_block(block: dict[str, str], ctx: dict) -> Settings:
    out: Settings = {}
    # Exposure spends highlight headroom before the tone/finishing ops run. ... (keep today's comment)
    # The black-pinned shadow lift is evaluated next and exposed the same way (F140), so the noise
    # rules can count the whole planned lift. The returned order is today's: exposure, then the block's.
    ctx = {**ctx, "planned_exposure": 0.0, "planned_shadows_ev": 0.0}
    first = [k for k in ("exposure", "shadows_ev") if k in block]
    for op in first + [k for k in block if k not in first]:
        expr = block[op]
        try:
            out[op] = eval_expr(expr, ctx)
            if op == "exposure":
                ctx["planned_exposure"] = out[op] * ctx["intensity"]
            elif op == "shadows_ev":
                ctx["planned_shadows_ev"] = out[op] * ctx["intensity"]
        except Exception as e:  # a bad single rule must not kill the photo
            import sys

            print(f"rule eval failed [{op} = {expr}]: {e}", file=sys.stderr)
    order = (["exposure"] if "exposure" in block else []) + [k for k in block if k != "exposure"]
    return {k: out[k] for k in order if k in out}
```

### The opt-in rule set

Appended to `configs/rules.toml` after the `[opt_in.denoise.*]` tables. `noise_levels > 0` picks
the measured rule; otherwise each rule is today's ISO rule, character for character, so an
unmeasured photo is decided as today.

```toml
# Measured noise (F140, run setting `measured_noise`). The rules read the noise of the source as
# decoded (noise_levels, 8-bit levels) instead of its EXIF ISO, so a file without ISO is decided by
# its grain, and the lift counts the black-pinned shadow lift as well as the exposure. Noise
# reduction from 1.2 levels, full from 3.6 (on the RAW files of `swiss`: ISO 800 reads 1.0 at the
# median, ISO 6400 to 12,800 read 2.7 to 6.8); sharpening eases from 0.5 levels (ISO 200) to half at
# 3.6. Where nothing was measured (0), today's ISO rules decide. `denoise` still needs the run
# setting `denoise`; without it only the sharpening follows the measure.
[opt_in.measured_noise.people.global]
denoise = "if(noise_levels > 0, 100 * clamp((noise_levels - 1.2) / 2.4, 0, 1) * clamp(0.4 + 0.75 * (planned_exposure + planned_shadows_ev), 0.4, 1), if(pro_stats_valid > 0, 100 * clamp((iso - 800) / 5600, 0, 1) * clamp(0.4 + 0.75 * planned_exposure, 0.4, 1), 0))"
sharpen = "if(noise_levels > 0, 6 * (1 - 0.5 * clamp((noise_levels - 0.5) / 3.1, 0, 1)), 6 * (1 - min(iso, 6400) / 12800))"

[opt_in.measured_noise.landscape.global]
denoise = "if(noise_levels > 0, 100 * clamp((noise_levels - 1.2) / 2.4, 0, 1) * clamp(0.4 + 0.75 * (planned_exposure + planned_shadows_ev), 0.4, 1), if(pro_stats_valid > 0, 100 * clamp((iso - 800) / 5600, 0, 1) * clamp(0.4 + 0.75 * planned_exposure, 0.4, 1), 0))"
sharpen = "if(noise_levels > 0, 7 * (1 - 0.5 * clamp((noise_levels - 0.5) / 3.1, 0, 1)), 7 * (1 - min(iso, 6400) / 12800))"

[opt_in.measured_noise.other.global]
denoise = "if(noise_levels > 0, 100 * clamp((noise_levels - 1.2) / 2.4, 0, 1) * clamp(0.4 + 0.75 * (planned_exposure + planned_shadows_ev), 0.4, 1), if(pro_stats_valid > 0, 100 * clamp((iso - 800) / 5600, 0, 1) * clamp(0.4 + 0.75 * planned_exposure, 0.4, 1), 0))"
sharpen = "if(noise_levels > 0, 7 * (1 - 0.5 * clamp((noise_levels - 0.5) / 3.1, 0, 1)), 7 * (1 - min(iso, 6400) / 12800))"
```

No `night` table: `rules.load` would create a `night` scene from it in a run without `night_sky`,
and a night frame needs an ISO of at least `[night_sky] min_iso` (1600) to be one, so its ISO rule
always has an ISO to read (decision O-F140-4).

Also add to the variable list at the top of `rules.toml`:

```toml
#   noise_levels  (F140: luma noise of the source as decoded, 8-bit levels; 0 = not measured)
#   planned_shadows_ev  (this block's black-pinned shadow lift in EV after intensity; evaluated second)
```

### The fit

Fitted on the 58 RAW files above, the ISO rule's strength from stub statistics on the analysis
proxy (scene `landscape`, intensity 0.8 for the planned values):

| | Strength the ISO rule decides | The measured rule |
|---|---|---|
| 53 frames at ISO 200 to 800 | 0 | 0 on 52; one frame (ISO 400, 1.29 levels) gets 1 to 4 |
| ISO 6400, a bright frame, 2.65 levels, no lift | 40 | 24 |
| ISO 10,000, two snow frames, 3.6 levels, no lift | 40, 40 | 40, 40 |
| ISO 6400 and 12,800, two dark frames, 5.7 and 6.8 levels, full lift | 100, 100 | 100, 100 |

Median of the difference, all 58: 0.0 points; over the five high-ISO frames: 0.0; largest: 16
(the bright ISO 6400 frame). Sharpening: median difference −0.1, largest 1.1 (scale 0 to 7).
Within 10 points at the median: met. Ticket 46 checks it again with SAM 3 and real scenes.

## 5. The setting

`measured_noise: bool = False` in `RunConfig`, directly after `fault_check`:

```python
    measured_noise: bool = False  # F140: the denoise and sharpen rules read the measured noise of the source and the whole planned lift; off → ISO rules
```

- `pipeline.py`: `_OPT_IN_RULES = ("levels", "denoise", "night_sky", "highlight_detail", "measured_noise")`.
  It must come after `denoise` and `night_sky`: a later set's rule replaces an earlier one's.
- **Without `denoise`:** the rule set is loaded and decides `denoise`, and the existing block after
  `decide` drops it (`if not cfg.denoise: ... s.pop("denoise", None)`). Only the sharpening follows
  the measure. Nothing to add.
- **With `night_sky`:** a night frame keeps F31's rules (its ISO is at least 1600); every other
  frame takes the measured rules.
- **With `gentle_nights`:** `after_dark` halves `shadows_ev`, so `planned_shadows_ev` is halved
  with it and the noise reduction follows the smaller lift. Nothing to add.
- `cli.py`, each next to `fault_check`: `"measured_noise"` in the tuple of `[run]` keys that
  `load_run_config` copies; `"measured_noise": getattr(args, "measured_noise", None)` in the
  overrides; and the flag

```python
    p.add_argument("--measured-noise", dest="measured_noise", action="store_true", default=None,
                   help="decide noise reduction and sharpening from the noise measured in the photo and the whole planned lift, "
                        "not from its EXIF ISO (opt-in; noise reduction itself still needs --denoise)")
```

- `configs/defaults.toml`, after `fault_check`:
  `measured_noise = false     # true: noise reduction and sharpening follow the noise measured in the photo, not its ISO (F140, opt-in)`
- `configs/settings.toml`: `"measured_noise"` appended to the `hidden` list. Not in the app, and
  not in `web/service.py::_ALLOWED` (O-F140-1): the app preview hands the pipeline a reduced
  picture, which is not measured, so the preview would show the ISO rule's decision and the
  export the measured one.

## 6. The shared estimate and the inspector's note

The estimate moves to `stats.py`, where the other source statistics live. `web/inspection.py`
imports it, so `inspection.noise_sample` (called by `web/library.py` and the tests) still works
and gives the numbers it gave before (its defaults are today's code).

In `stats.py`, after `_HIGHLIGHT`:

```python
_NOISE_TOP = 0.6         # F140: grain is read in patches of mean luma at most this, where a lift shows it ...
_NOISE_MIN_PATCHES = 8   # ... when at least this many qualify; else in every usable patch
```

and, before `compute`:

```python
def noise_sample(rgb, lo: float = 0.0, hi: float = 1.0, top: float | None = None):
    """Estimate luminance noise in native pixels, using a bounded stratified sample.

    <today's docstring, unchanged>

    A patch is usable when every pixel lies strictly between `lo` and `hi`. With `top`, only
    usable patches of mean luma at most `top` are read, when at least _NOISE_MIN_PATCHES qualify.
    The defaults are the inspector's (F113).
    """
    h, w = rgb.shape[:2]
    if min(h, w) < 16:
        return None

    def positions(length):
        starts = np.linspace(0, length-16, min(32, length//16), dtype=int)
        return starts[:, None] + np.arange(16)

    y, x = positions(h), positions(w)
    patches = rgb[y[:, None, :, None], x[None, :, None, :]].reshape(-1, 16, 16, 3)
    lum = patches @ np.array([.2126, .7152, .0722], dtype=np.float32)
    usable = (lum.min(axis=(1, 2)) > lo) & (lum.max(axis=(1, 2)) < hi)
    if top is not None:
        darker = usable & (lum.mean(axis=(1, 2)) <= top)
        if darker.sum() >= _NOISE_MIN_PATCHES:
            usable = darker
    lum = lum[usable]
    if not len(lum):
        return None
    blocks = lum.reshape(-1, 4, 4, 4, 4).mean(axis=(2, 4))
    quiet = lum[np.argsort(blocks.std(axis=(1, 2)))[:max(1, len(lum)//4)]]
    diff = quiet[:, ::2] - quiet[:, 1::2]
    diagonal = (diff[:, :, ::2] - diff[:, :, 1::2]) / 2
    sigma = np.median(np.sqrt(np.mean(diagonal**2, axis=(1, 2))))
    return {"levels": float(sigma * 255), "patches": len(quiet)}


def source_noise(rgb) -> float:
    """`noise_levels` (F140): the luma noise of a decoded source picture, in 8-bit levels. Read on
    the picture at its own size (a downscale averages noise away), off near-black and near-white
    pixels, in the darker patches. 0.0 when no patch qualifies."""
    sample = noise_sample(rgb, _SHADOW, _HIGHLIGHT, _NOISE_TOP)
    return sample["levels"] if sample else 0.0
```

`web/inspection.py`: delete `noise_sample`, import it, and rewrite the module docstring:

```python
"""Measurements for the inspector.

A measure of the source picture may be fed back into the edit: `noise_sample` lives in `stats.py`
and gives the edit its `noise_levels` (F140). A read-out of the edited preview never may: it would
make the edit chase its own result."""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageFilter

from ..stats import noise_sample  # noqa: F401  (the inspector's estimate, shared with the edit)
```

Keep the last sentence of the old docstring inside `noise_sample`'s docstring ("A decoded image is
not a sensor measurement"): it is still true.

### The pipeline lines

After `decoded = img` in `process_one`:

```python
        # F140: the source's own noise, read on the picture at its decoded size (a downscale averages
        # it away). A picture handed in, or a RAW file's half-size development, is not measured: 0.
        source_noise = (stats_mod.source_noise(img.rgb)
                        if image is None and not img.decode_info.get("half_size") else 0.0)
```

After `candidate_stats = stats_mod.compute(...)` and before `stage_timings["stats"]`:

```python
        gstats.noise_levels = source_noise
        if candidate_stats is not None:
            candidate_stats[0].noise_levels = source_noise
```

The stages keep their order; `night.correct` changes `img` later, after the measure.

## 7. The measure of success

F7's own: luma grain in flat dark patches of the source, in 8-bit levels, before and after the
edit, and mid-frequency detail kept in textured patches. F7's prototype was not kept in the
repository, so there is no code to reuse; this is its definition from `F7-noise.md`, written out
for ticket 46, which saves it as `out-engine/noise/proto/f7_measure.py` (private, not committed)
and runs it with `PYTHONPATH=src`:

```python
import numpy as np
from autoedit.edit.filters import gaussian_blur
from autoedit.imageio import luma

def flat_dark_patches(src_l, size=48):
    """48 px patches of the SOURCE luma with mean 0.03 to 0.25 and no structure (a 4 px blur varies < 0.01)."""
    smooth = gaussian_blur(src_l, 4.0)
    h, w = src_l.shape
    return [(y, x) for y in range(0, h - size + 1, size) for x in range(0, w - size + 1, size)
            if 0.03 <= src_l[y:y+size, x:x+size].mean() <= 0.25 and smooth[y:y+size, x:x+size].std() < 0.01]

def textured_patches(src_l, size=48):
    """48 px patches of the SOURCE luma, mean 0.10 to 0.90, whose band-pass detail is in the frame's top tenth."""
    band = gaussian_blur(src_l, 1.0) - gaussian_blur(src_l, 4.0)
    h, w = src_l.shape
    cells = [(y, x) for y in range(0, h - size + 1, size) for x in range(0, w - size + 1, size)
             if 0.10 <= src_l[y:y+size, x:x+size].mean() <= 0.90]
    d = np.array([band[y:y+size, x:x+size].std() for y, x in cells])
    return [c for c, v in zip(cells, d) if v >= np.percentile(d, 90)] if len(d) else []

def grain(l, patches, size=48):
    """Median std of (luma - 2 px blur) over the patches, in 8-bit levels."""
    g = l - gaussian_blur(l, 2.0)
    return float(np.median([g[y:y+size, x:x+size].std() for y, x in patches]) * 255) if patches else None

def detail(l, patches, size=48):
    band = gaussian_blur(l, 1.0) - gaussian_blur(l, 4.0)
    return float(np.median([band[y:y+size, x:x+size].std() for y, x in patches])) if patches else None

# Per photo: src_l = luma(source as decoded), base_l / arm_l = luma(the exported images as float 0..1).
# The patches are chosen on the source; an export of another size gets the source resized to it first.
# noise before = grain(src_l, flat), noise after = grain(arm_l, flat)
# detail kept  = detail(arm_l, textured) / detail(base_l, textured)   (the `base` arm has no noise reduction)
```

## 8. Files, tests, acceptance

### Files ticket 45 may touch

`src/autoedit/stats.py`, `src/autoedit/contract.py` (`GlobalStatsModel.noise_levels`,
`RunConfig.measured_noise`), `src/autoedit/rules.py` (`_eval_block` only),
`src/autoedit/pipeline.py` (the measure, the two assignments, `_OPT_IN_RULES`),
`src/autoedit/web/inspection.py`, `src/autoedit/configs/rules.toml`, `src/autoedit/cli.py`,
`src/autoedit/configs/defaults.toml`, `src/autoedit/configs/settings.toml` (the `hidden` list),
`tests/test_denoise.py`, `tests/test_rules.py`, `tests/test_inspection.py`,
`tests/test_exposure_stats.py`, `CHANGELOG.md`. The snapshots under `tests/snapshots/` should not
change; if one does, stop and report. A test outside this list that asserts the exact set of
statistic keys may gain `noise_levels`; report each such file.

### Tests

Fixed seeds. `s` is in 8-bit levels; noise "equal in the three channels" is one Gaussian plane
added to R, G and B, so the luma noise is exactly `s`.

| # | File | Test | Asserts |
|---|---|---|---|
| 1 | `test_exposure_stats.py` | `test_source_noise_reads_known_noise` | A 512 by 512 frame of 0.30 with equal-channel noise of `s` = 2, 4, 8: `source_noise` is within 5 % of each `s`, and the three readings rise in that order |
| 2 | `test_exposure_stats.py` | `test_source_noise_reads_the_darker_tones` | Top half 0.85 with noise 2, bottom half 0.25 with noise 6: `source_noise` within 5 % of 6; `noise_sample` with its defaults reads within 10 % of 2 (it takes the quietest quarter, which is the bright half) |
| 3 | `test_exposure_stats.py` | `test_source_noise_skips_near_white` | A frame of constant 0.99 with a 128-row band of 0.30 plus noise 4: `noise_sample` with its defaults reads under 0.01 (the failure on snow), `source_noise` within 5 % of 4 |
| 4 | `test_exposure_stats.py` | `test_source_noise_zero_when_nothing_qualifies` | All 0, all 1 and a 10 by 40 frame give 0.0 |
| 5 | `test_inspection.py` | `test_the_inspector_uses_the_shared_estimate` | `inspection.noise_sample is stats.noise_sample`; the existing inspector tests pass unchanged (the same numbers) |
| 6 | `test_rules.py` | `test_planned_shadows_ev_and_the_key_order` | `rules._eval_block({"denoise": "planned_shadows_ev", "x": "planned_exposure", "shadows_ev": "1.0", "exposure": "0.5"}, ctx)` with intensity 0.8 gives denoise 0.8 and x 0.4, and its keys in the order `exposure, denoise, x, shadows_ev`; a block without `shadows_ev` reads `planned_shadows_ev` as 0 |
| 7 | `test_rules.py` | `test_default_rules_do_not_read_the_noise` | No expression of a plain `rules.load(path)` names `noise_levels` or `planned_shadows_ev`; `load(path, enable=["measured_noise"])` has no `night` scene |
| 8 | `test_denoise.py` | `test_measured_rule_golden` | `load(path, enable=["denoise", "measured_noise"])`: the three global blocks hold one `denoise` expression; `sharpen` differs only by people's 6. With `eval_expr`, `pro_stats_valid = 1`, `iso = 0`: noise 6.0 with `planned_exposure` 0.5 and `planned_shadows_ev` 0.3 gives denoise 100 and landscape sharpen 3.5 (people 3.0); noise 0.6 gives denoise 0 and landscape sharpen 6.887 (±0.001); noise 2.4 gives denoise 20 with no lift and 50 with `planned_shadows_ev` 0.8 (the shadow lift raises it); noise 0 with ISO 6400 and `planned_exposure` 0.8 gives denoise 100 and sharpen 3.5 (the ISO rule); noise 0 with ISO 0 gives denoise 0 and sharpen 7; noise 0 with `pro_stats_valid` 0 gives denoise 0 |
| 9 | `test_denoise.py` | `test_measured_setting_on_a_file_without_iso` | `_iso_jpeg` without the EXIF block (a noisy 0.30 frame, sigma 0.05), stub backend: the default sidecar has no `denoise` and `global_stats.noise_levels > 1.2`; `denoise=True` alone gives no `denoise` (ISO 0, as today); `denoise=True, measured_noise=True` gives a positive `denoise` and a lower output grain than `denoise=True` alone; `measured_noise=True` alone gives no `denoise` key and a smaller `sharpen` than the default run |
| 10 | `test_denoise.py` | `test_a_picture_handed_in_is_not_measured` | `process_one(path, image=load_image(path))` gives `global_stats.noise_levels == 0.0` |
| 11 | `test_denoise.py` | `test_cli_carries_measured_noise` | `--measured-noise` and `[run] measured_noise = true` in a `--config` file set `cfg.measured_noise`; without either it is False |

### Proving commands (ticket 45)

```
PYTHONPATH=src python3 -m pytest tests/test_denoise.py tests/test_rules.py tests/test_inspection.py tests/test_exposure_stats.py tests/test_settings_schema.py -q
PYTHONPATH=src python3 tests/run_all.py
PYTHONPATH=src .venv/bin/python tests/run_all.py
/opt/homebrew/bin/python3.11 -m py_compile <each changed .py file>
PYTHONPATH=src python3 -m autoedit.cli run ./test-corpus ./out --backend stub
python3 scripts/check_public_repo.py
```

### Proof that default output is unchanged

1. No default rule reads the new names (test 7), and `_eval_block` returns the same values in the
   same key order (test 6; `shadows_ev` reads only statistics and `planned_exposure`).
2. The measure only writes `noise_levels`; it changes no pixel and no other statistic.
3. The smoke run (`test-corpus`, stub) against the same run from the frozen tree of the
   programme: images byte-identical (`cmp`), sidecars differ only in `noise_levels` and
   `audit.config_digest`.
4. `engine_report.py verify` on the quick pins: 0 changed exports.
5. `PYTHONPATH=src python3 scripts/tone_report.py curated-dolomites-summer-2026/selected_raw --render --fail-on-regression`:
   0 dark to darker, 0 pushed into clipping; and again with `--set measured_noise=true --set denoise=true`.

### Acceptance for ticket 46

As ticket 46 says, with these readings:

- *Noise after the edit no higher than the source's:* `grain(arm_l, flat) <= grain(src_l, flat)`
  per photo on the `swiss` frames at ISO 10,000 and more and on the `night` set, `measured` arm;
  photos without a flat dark patch are counted and left out.
- *Detail kept:* `detail(measured) / detail(base)` of 0.95 or more at the median, per set.
- *The strength decided:* `global_settings["denoise"]` of the sidecars divided by the intensity;
  on frames with a known ISO the median of `|measured − iso|` is 10 points or less.
- *ISO 0:* among the `opens` frames whose ISO reads 0, each one whose `noise_levels` is at least
  that of a known-ISO frame gets at least that frame's strength (same lift) and at most its
  sharpening; `iso` gives every one of them 0 and full sharpening.
- The gate 0 and 0; the full pins 0 changed with the setting off.

## Decisions for the owner (defaults taken for an unattended run)

| # | Decision | Default taken | Reverse it by |
|---|---|---|---|
| O-F140-1 | Is `measured_noise` offered in the app? | No: hidden in `settings.toml`, CLI and run files only. The app preview hands in a reduced picture, which is not measured, so preview and export would decide differently | Pass the measure of the full decode to the preview (the preview cache can hold it), then describe the setting in `settings.toml` and add it to `_ALLOWED` |
| O-F140-2 | Measured on every run, or only with the setting on? | Every run (10 ms; every sidecar shows the noise; no pixel changes) | Measure only `if cfg.measured_noise` |
| O-F140-3 | What decides a photo that could not be measured? | Today's ISO rule | Replace the fallback branch of the two rules |
| O-F140-4 | Night frames under `night_sky` | Keep F31's ISO rules (a night frame has ISO 1600 or more) | A `measured_noise` set for the night scene, loaded only when both settings are on |
| O-F140-5 | The thresholds 1.2, 3.6 and 0.5 levels | Fitted on five high-ISO RAW files of one camera; ticket 46 checks them on `night` and `opens` | The numbers in `[opt_in.measured_noise.*]` |
| O-F140-6 | Reading CR3 and RAF ISO from LibRaw (`raw.other.iso_speed`), the other fix for ISO 0 | Not done: it changes the default sharpening of every such file | A separate feature with its own pins |

## Left out, and what brings each back

- The measure on a picture handed in, or on a RAW file's half-size development: O-F140-1.
- Chroma noise as a separate statistic: the camera JPEGs read no chroma signal (rank correlation
  −0.03); the op already filters chroma first. Brought back if ticket 46's crops show colour
  speckle left on RAW files.
- A noise estimate that predicts the noise after the lift (×1.36 per EV, point 1) instead of the
  lift factor: the F7 form is kept so the two rules can be compared. Brought back if ticket 46
  finds lifted frames under-denoised.
