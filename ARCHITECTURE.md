# AutoEdit — How It Works (in depth)

A technical walkthrough of the current system: a **local-first, open-vocabulary batch photo
editor**. You point it at a folder of photos; it segments **arbitrary named regions** (SAM 3),
decides **non-generative parametric edits** per region + globally (rules baseline, optional LLM
refine), bakes the result at full resolution, and writes a **sidecar JSON** explaining every
decision. There is also a local web UI, in a browser or a desktop window.

The product wedge is *open-vocabulary region editing* — you can say "dress", "glacier", "kayak"
and it masks and edits that. The edits themselves are classic, explainable photo adjustments
(exposure, tone, white balance, dehaze, etc.) — never generative pixels.

> Code lives in `src/autoedit/`. Core runtime deps are tiny: numpy, Pillow, pydantic +
> stdlib. torch/SAM, Anthropic, OpenCV, rawpy, tifffile, pillow-heif are **optional extras**, imported
> lazily, so the default "stub" pipeline runs anywhere with no GPU/network.

---

## 1. The pipeline (one fixed order)

The production order below remains unchanged. The opt-in
[`quality_workflow.py`](scripts/quality_workflow.py) command wraps it with recursive
capture selection, source hashes, shared safety assessment, bounded source blending,
and verification of decoded exports. Experimental B/C orchestration lives separately
in `workflows.py`; the frozen benchmark runs the original control from a saved source
snapshot. See [the workflow guide](docs/QUALITY_WORKFLOW.md) for locking, measurements,
format controls, source selection, and blind evaluation. These experiments do not
change the interface or existing CLI defaults.

Everything flows through one pipeline, defined in [`pipeline.py`](src/autoedit/pipeline.py)
(`Pipeline.process_one`). The stages are swappable but never fused or reordered:

```
decode → segment → resolve → stats → scene → decide → apply → emit
```

| Stage | Module | What it does |
|---|---|---|
| **decode** | `imageio.py` | Load file → float32 RGB [0,1], sRGB gamma. RAW/16-bit/ICC aware; also AVIF and HEIC/HEIF. |
| **segment** | `segment/` | SAM 3 (or stub) → one mask per **named concept**, at proxy resolution. |
| **resolve** | `segment/resolve.py` | Gate weak detections; arbitrate overlaps into a non-overlapping label map. |
| **stats** | `stats.py` | Per-region + global image statistics (brightness, saturation, clipping, haze…). |
| **scene** | `scene.py` | Classify the frame: `landscape` / `people` / `other`. |
| **decide** | `decide/` | Stats → edit values. Rules baseline (+ look/intensity), LLM refine, or learned recipe. |
| **apply** | `edit/` | Composite region edits → global finishing → safety gates, at **full res**. |
| **emit** | `emit.py` | Write baked image + sidecar JSON (the "why"). |

**Key resolution principle: analyze on a proxy, apply at full res.** Masks and stats are computed
on a downscaled proxy (`analysis_long_edge`, default **1536px**). At apply time the masks are
upsampled and edge-aware feathered against the full-resolution image, and every pixel op runs at
full res. The UI preview applies on a 2048px proxy for speed; batch/export uses full resolution.

`Pipeline.build(cfg)` is called once per run — it loads all configs, constructs the resident
segmenter and decider, and is reused across the whole batch so the model load cost is paid once.

---

## 2. Decode & color management (`imageio.py`)

Working representation: **float32 RGB, sRGB gamma, [0,1]**. Even 8-bit JPEGs are promoted to float
so intermediate ops don't quantize. Light-like ops (exposure, white balance) linearize internally
and return to gamma; perceptual ops stay in gamma.

Decode order (bit depth preserved — read high-bit data *before* any RGB conversion that would
truncate it):

1. **Camera RAW** (`.dng/.cr2/.cr3/.nef/.arw/.rw2/…`) → demosaiced at 16-bit via **rawpy/libraw**,
   using camera white balance, `no_auto_bright` (feed the true exposure — AutoEdit decides
   brightness), sRGB-ish gamma. EXIF priors are still read best-effort via Pillow.
2. **16-bit TIFF** via **tifffile** (preserves 48-bit RGB Pillow would truncate). The EXIF
   orientation tag is applied by hand here (`_apply_exif_orientation`) since tifffile returns raw
   pixels — a rotated TIFF loads upright on every decode path.
3. Pillow native 16-bit single-channel modes.
4. **8-bit path**: embedded **ICC profile → sRGB** (AdobeRGB/Display-P3 JPEGs) via `ImageCms` —
   transforming the *original* mode, so CMYK-with-profile converts correctly — honor the EXIF
   orientation tag, then to RGB. JPEG, PNG, WebP, BMP and **AVIF** (Pillow 11.3 or later) take this
   path. **HEIC/HEIF** take it too, through the optional `pillow-heif` package (`pip install
   '.[heif]'`, registered lazily by `_ensure_heif`); without it that photo fails alone with a
   message that names the extra, and the batch goes on. `autoedit doctor` lists both.

**EXIF priors** are read into a small normalized dict — `iso`, `exposure_ev` — and threaded through
stats so rules can reference camera context (e.g. ease sharpening at high ISO). Missing EXIF →
neutral defaults. `is_raw(path)` / `is_supported(path)` are the public helpers used by pairing.

**Proxies stay float**: `downscale_long_edge` resizes the float channels directly (never a
uint8+dither round-trip), so 16-bit sources keep their precision in analysis proxies.

Output: `save_image` writes JPEG (q95 default, no chroma subsampling — preserves the anti-banding
dither), **16-bit TIFF** (via tifffile), WebP or PNG. Writes are **atomic** (temp file + `os.replace`): a crash
mid-write leaves the old file or nothing, never a truncated image a resume would mistake as done.

---

## 3. Segmentation (`segment/`)

A backend takes the proxy image + a list of concept prompts and returns **one `RegionMask` per
detected concept** (instances already unioned). Backends are dumb and swappable behind the
`Segmenter` protocol ([`segment/base.py`](src/autoedit/segment/base.py)); gating/arbitration happen
later. This isolates the SAM license + torch dependency to one file.

- **`StubSegmenter`** — geometric placeholder masks; keeps the whole pipeline runnable with no
  GPU/network (used by tests and the default backend).
- **`Sam3Segmenter`** (`segment/sam3.py`) — SAM 3 open-vocabulary segmentation; torch imported
  lazily; weights fetched from Hugging Face on first run (never committed).
  `autoedit models status|download|remove` (`models.py`) manages those weights. It also names the
  setup steps that are missing. The app shows them in Settings, adds the packages on a click in an
  environment of its own, and takes a token for the one download (F67).
  The image encoder runs once per photo and every concept is one light pass on its output
  (F36). The last photo's encoder output stays in memory, so a concept asked later on the same
  photo (a follow-up edit in the UI) skips the encoder.

### Adding a segmenter

- **Protocol.** `segment/base.py::Segmenter`: `segment(img, concepts) -> list[RegionMask]`, one
  union mask per concept at proxy resolution, with a `score`.
- **Registration.** `segment/__init__.py::make_segmenter` (the name), `RunConfig.backend` and
  `--backend`. Heavy imports (torch, weights) stay inside the backend's own file, like `sam3.py`.
- **What the pipeline needs.** Text prompts for arbitrary concepts; a score that `min_score` in
  `concepts.toml` can gate on; masks that reach the frame edge.
- **Candidates** (public documentation, to be checked before any use; every licence is
  "verify"). For each, check the licence of the code *and* of the weights, and whether it takes
  free-text prompts:
  - Grounding DINO (box from text) + a promptable mask model such as SAM 2: verify both licences.
  - OWL-ViT / OWLv2 (text to boxes) + a mask model: verify licences.
  - CLIPSeg (text to coarse masks): verify licence; masks are low resolution.
  - SEEM / X-Decoder style open-vocabulary segmenters: verify licence and prompt type.

### Per-concept caching (`segment/cache.py`)

`CachingSegmenter` wraps any backend and **memoizes masks per `(image, concept)`**. SAM is the only
slow stage; everything downstream is cheap numpy. So when the UI re-previews the *same* image under
a different style or intensity, only the **new** concepts are segmented — the overlap is served from
cache. (Styles share concepts heavily, so a style switch usually segments one or two fresh concepts
instead of the whole set.) A `None` sentinel remembers "this concept found nothing", so an absent
concept isn't re-run. Keyed by `(path, proxy shape, mtime)`; LRU-bounded to 8 images; pathless
in-memory images bypass it. The resident UI segmenter is wrapped in this cache.

`DiskMaskCache` (same file) keeps the raw masks of each photo on disk in `<out>/.autoedit-masks/`,
one `.npz` per photo keyed by the proxy pixels (never unpickled). It wraps every backend except the
stub, so `autoedit adjust`, a resumed batch and a later run with another style do not segment again.
`--no-mask-cache` / `[segment] mask_cache = false` turns it off.

### Resolution / arbitration (`segment/resolve.py`)

Two products from the raw masks:

- **Union masks** (raw, possibly overlapping) — kept for **stats**, where overlap is fine (e.g.
  measuring mean skin luminance even where skin sits inside subject).
- **Arbitrated masks** (non-overlapping label map) — drive the **edits**, so no pixel is edited by
  more than one region. Higher-`priority` concepts claim contested pixels first.

A concept is **present** only if `score ≥ min_score` AND `coverage ≥ min_coverage` AND the mask is
non-empty (per-concept thresholds from `concepts.toml`). Every requested concept (present or not) is
recorded in `detected` for the sidecar audit trail.

---

## 4. Statistics (`stats.py`)

Computed on the proxy. Produces the named variables rules read.

**Global** (`GlobalStatsModel`): `mean_lum`, `mean_sat`, `shadow_clip` (fraction < 0.02),
`highlight_clip` (fraction > 0.98), `haze` (mean of the dark channel `min(R,G,B)` — high = hazy),
`iso`, `exposure_ev`. Convenience vars derived from named regions when present: `sky_lum/sky_sat/
blown_sky`, `subj_lum`, `bg_lum`.

**Pro-tone signals** (v0.4, blind-test-driven — see `PLAN.md`'s retune): `lum_p10/p50/p90`
(percentile black/white points — deliberate levels, not just clip-driven recovery); `fg_lum`/
`fg_p50` (**sky-excluded** mean/median luma — a big bright sky skews `mean_lum` toward "already
bright" while the land sits dark; rules expose for `fg_p50`, not the sky-skewed mean); `veil`
(the *true* atmospheric-haze estimate — requires lifted-dark-channel **and** smooth **and**
desaturated **and** not-near-white, so bright snow/high-key scenes score near 0 where the legacy
`haze` stat — pure dark-channel mean — reads 0.5–0.7 on them); `detail_rms` (mean local luma
detail, drives adaptive clarity); `mean_chroma`/`warmth` (OKLab colourfulness/cast).

**Region-aware auto white balance**: `wb_temp_correction`/`wb_tint_correction`/`wb_confidence` —
measures the colour cast on a natural gray card. SAM's `snow` region is the reference when
present (confidence 1.0 — snow *is* neutral); else bright near-neutral pixels at reduced
confidence (0.6); else confidence 0 (no reference → rules yield identity). This is a
differentiator no global auto has: a segmenter knows *which pixels should be neutral*. The rule
correction is asymmetric and warmth-preserving — up to +12 warm for a blue/overcast cast, floored
at −5 cool, and fades to zero as measured `warmth` rises so golden-hour light is a subject, never
neutralized as a cast.

**Tone-report signals** (dark-RAW diagnosis, see `PROJECT_ASSESSMENT.md`): `lum_p99`, `headroom_ev`
(stops of global lift before the 99.5th percentile reaches white — every exposure rule is capped by
it), `dark_cov` (fraction of pixels below 0.10 luma: dark-but-*unclipped*, which `shadow_clip`'s
0.02 threshold cannot see), and `band_top/mid/bottom_p50` (median luma of the frame's thirds, so a
sidecar shows *where* brightness moved). The same stats are recomputed on the edited pixels with the
same masks (`post_edit_stats` + `post_region_stats`, plus a `name: luma a → b` note per region), and
`scripts/tone_report.py` / `autoedit/tonemetrics.py` turn them into the objective gate: *dark photo
made darker* and *bright photo pushed into clipping*. Exposure rules are **logarithmic** —
`0.6·2.2·log2(target/fg_p50)` — because stops are a ratio of linear light; the earlier linear-delta
form asked for 0.3 EV where the true deficit was ≈3 EV.

**RAW development** (`imageio.RAW_MODES`, `defaults.toml [decode]`): the historical libraw render
(`none`, still the default) sits a median 1.4–1.8 EV under the camera's own embedded JPEG on real
CR2s. Candidates lift the *linear* demosaic before gamma: `preview_ev` (match the embedded preview's
median), `preview_ev_headroom` (same, capped so ≤ `clip_budget` of pixels reach white),
`tone_target`, `libraw_auto`. `imageio.camera_preview()` exposes the camera render every RAW carries;
`scripts/raw_benchmark.py` ranks the candidates against it and only *recommends*.

**Per region** (`RegionStatsModel`): `lum`, `sat`, `clip_low`, `clip_high`, `coverage`. Inside a
region rule block these surface as `region_lum`, `region_sat`, `region_clip_low/high`,
`region_coverage`, and `region_vs_global_lum` (= `region_lum − mean_lum`).

Luminance is Rec.709 on the gamma-encoded values.

---

## 5. Scene classification (`scene.py`)

`classify(g, present, region_stats, override)` → `landscape` / `people` / `other`. Skin must cover
≥ ~8% of the frame (`_SKIN_PORTRAIT_COV`) to be classified `people`; otherwise an incidental face in
a landscape stays `landscape`. The scene name selects which `[scene.*]` rule blocks apply.

---

## 6. Configuration (rules **are data**, not code)

All tuning lives in TOML under `src/autoedit/configs/`. You add a *stat* in Python and *map* it in
TOML; you never hardcode a tuning value that belongs in config.

| File | Role |
|---|---|
| `rules.toml` | Per-`[scene.region]` op = expression. The rule **baseline**. |
| `looks.toml` | Magnitude profiles that scale/offset the baseline (+ curve/grade finishing). |
| `styles.toml` | User-facing styles = a look + default concept set + an LLM brief. |
| `concepts.toml` | Per-concept metadata: priority, gating, feather, guards, policies. |
| `compose.toml` | Compositional moves (vignette, sky graduate). |
| `intents.toml` | Free-text look vocabulary → bounded global nudges (see §10). |
| `instructions.toml` | Vocabulary of `--edit`: eight verbs with word forms, amount words, a limit per op, rejected words. |
| `exports.toml` | Export presets (`full`, `web`, `social`, `archive`, `webp`). |
| `calibrate.toml` | Dimensions and step sizes of `autoedit calibrate`. |
| `settings.toml` | Description of every run setting (`autoedit settings`, `settings_schema.py`). |
| `palettes.toml`, `quality.toml`, `workflows.toml` | OKLab palettes; source-relative limits of the quality workflow; experimental workflows. |
| `defaults.toml` | Default run config. |

**Profile overlay.** `--profile DIR`, `AUTOEDIT_PROFILE` or `~/.config/autoedit` (when it exists)
names a folder of TOML files with only the user's differences. `paths.read_config` / `config_paths`
merge each file over the packaged file of the same name, key by key (`paths.merge`); a table over a
non-table is an error that names the key. Looks saved by `autoedit looks save` are written there
(`paths.dump_toml`). `paths.config_path` falls back to the packaged file when the active configs
folder lacks one. With no profile nothing changes.

### rules.toml + the sandboxed evaluator (`rules.py`)

Sections are `[scene.region]`. `region = "global"` lands on the whole frame; any other name lands on
that resolved mask. Each value is an **expression** evaluated by a small **sandboxed AST evaluator** —
no `eval()`, no attribute access, no arbitrary calls (only `clamp/min/max/abs/if`, arithmetic, and
comparisons), so an edited/untrusted rules file can't execute code. A bad single rule logs and is
skipped — it never kills the photo. Rule keys **are** edit-op names consumed directly by `edit/ops.py`.

Example (current landscape global — the v0.4 pro-tone policy):
```toml
[landscape.global]
# expose for the sky-excluded foreground, not the sky-skewed mean
exposure = "if(fg_p50 > 0, clamp(-(fg_p50 - 0.50) * 0.9, -0.06, 0.32), clamp(-(mean_lum - 0.55) * 0.8, -0.04, 0.30))"
contrast = "if(lum_p90 > 0, clamp(3 + (0.60 - (lum_p90 - lum_p10)) * 40, 3, 16), 5)"   # spread-adaptive
blacks   = "if(lum_p10 > 0, clamp((0.055 - lum_p10) * 180, -18, 0) * (1 - 0.6 * clamp((haze - 0.32) * 2.8, 0, 1)), 0)"
temp     = "clamp(wb_temp_correction * 0.45 * wb_confidence * clamp(1 - max(0, warmth) / 0.035, 0, 1), -5, 12)"
```
Every percentile/WB expression is `if(stat > 0, new, old)`-guarded, so zero-filled stats (older
sidecars, hand-built tests) reproduce the pre-v0.4 output exactly — the policy only activates when
the richer signal is actually available.

Deliberately **"visibly finished," not just corrected** (retuned after two blind tests on real
photos found the old baseline correct-but-invisible on evenly-lit scenes): a deliberate black/white
point, contrast that adapts to the measured tonal spread, and region-aware auto white balance
(§4) all fire by default. Still restrained relative to the assertive looks — `punchy`/`dramatic`
are the opt-in for a stronger commitment.

**Lift without haze** (2026-11 screenshot loop; each rule has a golden test and a comment in
`rules.toml`): the additive `shadows` lift is paired with an equal negative `blacks` so black stays
black; a dark foreground the highlight headroom keeps `exposure` from reaching is opened by the
black-pinned `shadows_ev` instead; the filmic `curve` grows with the exposure actually spent, so
a lifted frame gets its depth back; negative `highlights`/`whites` are capped at a gentle shoulder
(a hard pull turns white snow and sky into a grey plateau); regional lifts are a nudge, never a
second exposure (a mask often ends where the picture has no edge); output sharpening is light
and applied once.

**Opt-in rule sets.** `[opt_in.NAME.<scene>.<block>]` tables in `rules.toml` join the rules only
when the run setting `NAME` is on (`rules.load(path, enable=[...])`). The shipped ones are
`levels` (rule for `black_point`) and `denoise` (rule scaled by ISO and the planned exposure lift).
A tool that reads `rules.toml` directly never sees them.

### looks.toml (`looks.py`) — magnitude shaping

A look scales/offsets existing decisions, then everything is scaled by intensity. Two exceptions
add a decision of their own: `grain` (F23) and black and white (F24: `bw` with six colour weights,
taken as written, not scaled by intensity). `dehaze_add` (F24) is a global offset, negative for a
faded look:

```
final = clamp(base * look_mul + look_add) * intensity
```

Fields: `contrast_mul`, `vibrance_add`, **`saturation_add`** (uniform global lift — vibrance protects
already-saturated pixels, this doesn't; global-only so the skin guard can hold it off faces),
`clarity_mul`, `dehaze_mul`, `curve_mul`, `exposure_mul`, a flag `preserve_exposure` (a look dark on
purpose opts out of the darkness gate; no packaged look sets it), and global-only finishing `curve_add`
(filmic S-curve) + `grade_{shadows,highlights}_{temp,tint}` (split-tone). `dramatic` is tuned to
genuinely commit (contrast 1.6×, vibrance +14, saturation +12, clarity 1.7×, dehaze 1.8×, deep
teal-orange grade).

Prefer the **multipliers** for a look's tonal mood: `contrast_mul` and `curve_mul` scale rule values
that already carry the safety fades (highlight headroom, dark sources), and `exposure_mul` (< 1)
only holds back a lift, so a strong look cannot push a dark photo darker or a bright one into
clipping. `curve_add` is unconditional — on a dark, headroom-limited photo more than a few points
of it trips the darkness gate. `cinematic_preserved` is built this way: neutral colour, depth from
`curve_mul`. It therefore differs from `natural` only on photos the rules lift; a mood darker than
the source needs the darkness gate's opt-out, which today only a prompt word ("moody") grants.

### styles.toml (`styles.py`)

A **style** bundles `look` + default `concepts` + a natural-language `brief` (combined with the
user's `--prompt` for the LLM decider). Built-ins: `natural` (default, true-to-life),
`editorial` (punchy), `warm_film` (soft portrait), `dramatic` (bold cinematic landscape).

### concepts.toml (`concepts.py`)

Per-concept `ConceptMeta`: `priority` (arbitration order), `min_score`/`min_coverage` (gating),
`feather_px` (mask edge softness, fraction of long edge), `rule_region` (which rule block to use),
`guard_global` (skin-safe guard member, e.g. skin/snow), and **region policies** `forbidden` (ops
dropped entirely on this region) + `max` (per-op magnitude caps).

### Region instructions (`instructions.py`, `configs/instructions.toml`)

`--edit "brighten the jacket, darken the sky slightly"` is parsed locally (no LLM) into
`Adjustment`s: a verb, an optional amount word and a target, joined by "and" or commas. A clause is
taken whole or rejected (negations, exclusions, numbers, two verbs, a missing target); a rejected
clause is named in the sidecar. An instruction is a delta on top of the rule baseline. A target
inside another region (a jacket inside `subject`) keeps that region's settings and gets the delta
on top, as a separate **cell** of that region. With the LLM decider active, a clause the parser
rejected is translated by the model into the same bounded structure. `autoedit adjust`
(`adjust.py`) stores its own deltas through the same path with `scope: "photo"`.

A target is one of four kinds: the whole photo (`global`), a region or thing found by its name
(`sky`, `jacket`), a named part of the frame (`place:top`, F18), or a **mark**, an oval the user
drew (F37), spelled `mark:thing:x0,y0,x1,y1:word` or `mark:area:x0,y0,x1,y1`
(`segment/base.py::mark_name`). A thing mark is found by its word, and the oval picks the instances
whose centre lies in it (`segment/sam3.py`); its mask cuts cells out of the arbitrated regions like
any instructed thing, and skin or snow inside it gets cells of its own that keep their limits. An
area mark is a soft oval blended as a layer of its own, like a place; where such a layer (an area
mark or a named place) lies on skin or snow that the run found, that part is a second layer
(`…/guarded`) with the change after their policy.
A look may also carry a `habit` table (F27: `[NAME.habit.SCENE.TARGET] op = value`), replayed per
scene as the same typed instruction (scope `look`), inside `[limits]`. `history.py` keeps a local,
opt-in history of the user's own changes per export; `style.py` finds habits in it and, with
`--yes NAME`, writes them into a new look of the profile.

`lookfile.py` (F28) writes and reads a look as one `.aelook` file (format version, every look field,
an optional palette and habit table, author and licence lines), checked whole on import; `lookcard.py`
renders a look on sample photos as a before-and-after sheet (PNG and HTML).

`teach.py` (F29) replays a preview one step at a time (`apply_image(..., on_step=)`, `edit.apply.global_steps`,
bit-identical to the one-pass render) and renders a "try first" version from sliders alone, with the
engine's version and the checks' facts beside it: two keys on `POST /preview`, `steps` and `try`.
`pick.py` (F35) ranks the frames of each burst by subject sharpness and exposure (`autoedit pick`).
`night.py` (F31, off by default): a night frame takes the scene `night` through `classify(override=)`; its rules
live only in `[opt_in.night_sky.night.*]`; `hot_pixels` and `sky_gradient` are the first step of `ops.STEPS`, done on
the decoded photo before the regions; `denoise_stars` and `sharpen_stars` spare star cores.
`neutral.py` and `backdrop.py` (F34, off by default): a neutral pick replaces the rules' white balance
(block A of `process_one`); the backdrop is evened on the finished picture after the gates and the reference
match, before a LUT; `consistency.py` evens white balance in a group (`consistency_wb`) and reports colour.
`merge.py` (F33) is a tool before the pipeline, not a stage: `autoedit merge` turns a set of frames into
one linear TIFF that `autoedit run` then edits.
`genres.py` (F30) reads `genres.toml` and turns a pack into run settings below the user's own (`--genre`);
a pack selects data only: `rules.load(require=)` takes its opt-in rule sets.

`lessons.py` turns the plan into the walk-through that the UI's "How it was done" and
`autoedit adjust --explain` show; its texts are data in `configs/lessons.toml`.

---

## 7. Deciding the edit (`decide/`)

The decider turns stats into two settings dicts: **global** + **per-region**.

- **`RulesDecider`** (default, `decide/rules_decider.py`) — deterministic, offline, free. Evaluates
  the rule blocks (`rules.apply`), then shapes global + each region by the look and intensity
  (`looks.shape`). This is the whole decision on the default path.
- **`LlmDecider`** (`decide/llm_decider.py`) — optional Anthropic refine/propose on top of the rule
  baseline, steered by the style brief + user prompt. **Degrades safely**: missing `anthropic` / no
  API key / budget cap / a refusal / any error → falls back to the rules baseline. Off by default,
  opt-in consent required. Only a **thumbnail + stats** leave the machine — never full-res pixels.
  The default model is `claude-haiku-5-5`; the request has no `temperature` and uses a strict tool
  schema; the cost is counted from the real token usage against a per-run cap (default 1.00 USD).
  The new request shape is not verified against the live API.
- **`LearnedDecider`** (`decide/learned_decider.py`) — global recipe from `recipe.py`, regions from
  the rules baseline; falls back to the rules.

`make_decider(cfg)` picks the implementation; `DecisionContext` carries scene/stats/rules/looks/
brief/thumb into it.

---

## 8. Edit ops (`edit/ops.py`) — the frozen order

`apply_ops(rgb, settings)` runs ops in a **frozen order**, each gated on a non-zero amount. An
empty/all-zero settings dict is a **strict no-op** (a test guards identity). White balance,
exposure and the **highlight knee** (`highlight_rolloff`, a soft shoulder in linear light whose
asymptote is the 0.98 clip level) run as ONE linear pass (`ops.light`) — the knee is the only
place a lift can compress into white instead of clipping, which is what the camera's own tone
curve does and a bare multiply cannot:

```
white balance → exposure (+ highlight knee) → shadow lift → tone(highlights/shadows/whites/blacks)
  → contrast → curve → dehaze → clarity → black/white point → vibrance/saturation → targeted HSL
  → color grade → black and white → denoise → sharpen → (lut) → (grain)
```

`grain` (F23) is the last entry of `STEPS` in name only: `apply_ops` does not render it. The
export (`emit.write_image`) adds it after the resize, and the preview after its own resize, so
every check runs on the picture without grain and a web export looks like the full-size one.
Off by default (`--grain N`, `--grain-size`, a look's `grain`, "add grain").

`lut` (F25) is the step before `grain`, also in name only: `process_one` lays a `.cube` LUT
(`lut.py`, a strict reader; tetrahedral interpolation in `ops.lut_map`) over the finished
picture, after the oversaturation gate and before the review check. Off by default (`--lut`,
`--lut-amount`); `autoedit looks lut NAME -o FILE.cube` writes a look's whole-picture colour part.

The order is data: `ops.STEPS` (a tuple of key groups), read by `apply_ops` and by the guarded
pass in `edit/apply.py`. The per-pixel stretches (tone, colour) run on row strips in threads
(`edit/par.py`, see §9); dehaze and clarity read neighbouring pixels and run on the whole frame.

Notable ops:

- **exposure** — multiply in linear light (`2^EV`).
- **white_balance** — per-channel gain in linear (temp = R↑/B↓, tint = G).
- **shadow lift** (`shadows_ev`, stops) — a black-pinned luminance gain `2^(ev·w)`, `w = (1 − l/0.5)²`:
  full strength at black, zero from mid-grey up. It opens a dark foreground the highlight headroom
  kept the global exposure from reaching, without raising the black floor (which the additive
  `shadows` slider does) and with a bounded gain, so near-black noise is not blown up.
- **tone** — luminance-weighted lifts for highlights/shadows/whites/blacks. `shadows` is additive
  and lifts pure black too, so the shipped rules pair it with an equal negative `blacks` (the
  "black anchor"): together they open the shadows and keep black at black.
- **contrast / curve** — linear pivot at 0.5 / filmic smootherstep S-curve on luma.
- **dehaze** — **real dark-channel-prior** (see below).
- **clarity** — local-contrast (luma minus large-radius Gaussian), highlight/shadow protected.
- **vibrance/saturation** — vibrance weights by `(1 − pixel_saturation)` (boosts dull colors more);
  saturation is uniform.
- **targeted_hsl** — saturation/luminance of specific hue bands (skin/orange, green, blue),
  weighted by existing saturation so neutrals stay safe.
- **color_grade** — split-tone: tint shadows and highlights toward different colors.
- **black_point / white_point** (`ops.levels`, opt-in: `--levels`) — measure where the darkest
  (brightest) tones sit after the lifts and pull them toward true black (clean white). The op
  reshapes only the darkest (brightest) tenth of the frame, so a dark source cannot come out darker.
  The effect is small (the black floor of a washed frame drops by 6 to 10 levels of 255). A rule
  drives the black point; the white point is reachable through `autoedit adjust`.
- **denoise** (opt-in: `--denoise`) — chroma first, then luma; both filters follow the grain
  measured on the frame, so a clean frame keeps its detail. The rule scales it with ISO (none below
  800, full from 6400) and the exposure lift. It runs before sharpening.
- **sharpen** — small-radius unsharp mask on luma (output sharpening), applied last.

### Real dehaze (dark-channel prior)

Physical atmospheric-scattering model `I = J·t + A·(1−t)`. The op (`edit/ops.py::dehaze`,
`edit/filters.py::box_min`):

1. Dark channel of the input via a separable patch-min (`box_min`).
2. Atmospheric light **A** = mean color of the brightest ~0.1% of dark-channel pixels (bounded so
   dark scenes don't blow up).
3. Transmission `t = 1 − ω·darkchannel(I/A)`, **refined edge-aware** with the existing
   `guided_filter` (follows real edges → no halos), floored at `t0`.
4. Recover `J = (I − A)/t + A`, then **blend by `amt`** (so a rule value of e.g. 20 = 20% strength,
   and the look's `dehaze_mul` scales it). Negative `amt` adds a light atmospheric veil.

This replaced an earlier fake (contrast+saturation) approximation, and the rule threshold dropped
from a hard `haze>0.45` gate to proportional `(haze − 0.28)·110`, so genuinely foggy frames (~0.41)
actually clear.

---

## 9. Apply & compositing (`edit/apply.py`, `edit/mask.py`, `edit/filters.py`)

`apply_image` composes the final pixels at full resolution:

1. **Region edits** in priority order, with **claim compositing** `a_eff = alpha·(1 − claimed)` so
   even feathered masks never double-edit a pixel. A region an instruction reached is a list of
   **cells** (the instructed target and the rest of the region); the cells of one region are blended
   in parallel against the same input with no claim between them, and a cell without settings still
   claims its pixels.
2. **Compositional moves** (vignette, sky graduate) blended independently — they intentionally
   overlap regions.
3. **Global finishing** over the whole frame. With the **skin-safe guard**, protected regions
   (skin/snow) get the global pass *minus* the high-risk ops (clarity/saturation/vibrance/grade/HSL)
   — faces keep global exposure/tone but not the aggressive look.
4. **Final clip**, then the **highlight hold** (opt-in, `--highlight-hold`): where the source is
   near white in all three channels (ramp from 0.80 to 0.985) the edit may not darken the pixel
   (`gates.highlight_hold`). Then the **oversaturation gate** (see §11).

Masks are upsampled and feathered against the full-res luma with a **guided filter** (`edit/filters.py`)
so a mask alpha snaps to the real sky/hair/ridge boundary instead of haloing. `box_blur` (O(N)
integral-image), `gaussian_blur` (3 box passes), `box_min` (separable erosion), and `guided_filter`
are the dependency-free primitives.

**Threads.** `edit/par.py` runs a per-pixel function on horizontal strips of 256 rows in a thread
pool and joins them; the result is bit-identical to one call (a frame under 1.5 MP is one call).
`--threads` / `AUTOEDIT_THREADS` sets the count (0: one per core). A function that reads neighbours
or a whole-frame statistic never goes through it.

---

## 10. Free-text look intent (`intent.py`, `configs/intents.toml`)

Type what you want — "warm sunset, moody, vibrant" — and it applies **locally, no cloud**. A parser
scans the prompt for known photographic terms and accumulates **bounded global nudges** on top of
the rule baseline, scaled by intensity:

- Vocabulary is **data** (`intents.toml`): `sunset` → warm temp + highlight grade + slight darken;
  `moody` → −exposure/+contrast/−shadows; `black and white` → full desaturate; plus warm/cool/airy/
  vibrant/muted/matte/teal/cinematic/soft/crisp/vintage/film/… Terms match as substrings and
  accumulate; each op is **clamped** so stacking can't go unnatural.
- Applied in `process_one` after the decision, **skipped under the LLM decider** (which already
  consumes the prompt via the brief, to avoid double-applying). The oversaturation gate + skin guard
  still backstop. A `look intent: …` note lands in the sidecar.

---

## 11. Safety: policies, guards, gates

Three independent safety layers, all data-driven:

- **Region policies** (`policies.py`) — hard rails enforced *after* the decider on whatever the
  rules/LLM proposed: drop `forbidden` ops and clamp to `max` magnitudes per concept (e.g. snow
  can't be tinted, skin can't be over-clarified). `enforce(..., owners)` lets an instructed target
  inherit the policies of every protected concept named in it ("skin tones" gets the skin policy). Skin caps `tint` as well as `temp` (F37), so a typed colour change cannot give a face a cast. **Re-enforced after reference tuning** too — the
  reference tuner mutates region settings later in the pipeline, and the rails must win over it.
- **Skin-safe guard** (`pipeline.py::_build_guard` + `edit/apply.py`) — holds aggressive *global*
  ops off `guard_global` concepts (skin/snow). The guarded op list is `rules.toml [guard].ops`.
- **Oversaturation gate** (`edit/gates.py::chroma_guard`) — final pass capping each pixel's chroma
  increase vs the source (`rules.toml [guard].max_chroma_increase`, default +30%); snow/skin and
  near-white highlights held tighter, with the feathered guard mask tightening the ceiling
  *gradually* at region edges. It compares against the source pixel by pixel; with `denoise` active it
  compares against a denoised copy of the source (made once per photo), because against the raw
  source it would stamp the source's colour noise back onto the result. This is what keeps results true-to-life. `gates.assess` then scores
  the **edited** output → quality score + review flag; its thresholds are data too
  (`rules.toml [quality_gate]`, defaults in `gates.GATE_DEFAULTS`).

---

## 12. Shoot consistency (`consistency.py`)

A batch shouldn't edit each photo in a vacuum. Two modes (`--consistency`, `[run] consistency`);
`plan()` picks one and returns a per-file bias.

**`brightness`** (default), a cheap **two-pass anchor**:

1. **Pass 1** — measure each image's brightness from a tiny proxy (`quick_lum`), cluster into
   lighting groups by a 1-D brightness gap split (`plan_groups`), compute a per-group target.
2. **Pass 2** — nudge each image a **bounded ±0.15 EV** toward its group target (`exposure_bias`),
   so a folder doesn't drift in brightness photo-to-photo. The per-scene look still dominates; this
   only removes drift.

**`bursts`** (opt-in): `find_bursts` groups consecutive shots (by capture time) that are at most
`max_gap_s` (30 s) apart and repeat one framing: same orientation, and thumbnails that correlate at
`min_similarity` (0.8) once each row's mean is removed, so "sky over ground" alone does not count.
A RAW file and its JPEG are one shot. A burst never reaches more than `max_span_s` (120 s) past its
first frame. Each frame is decided once without rendering (with the rules, never the LLM), then
`burst_biases` nudges exposure (at most `max_ev`, 0.5), temp and tint (at most `max_wb`, 4) toward
the burst's median, never below what the rules decided and never into clipping. The RAW files of
a burst are evened out among themselves and the other files among themselves (`kind_biases`): a
RAW decode starts well below the camera's JPEG, and one median for both would spend the nudge on
that gap. The limits are in `rules.toml [consistency]`; the
sidecar records `exposure_bias` and `wb_bias`.

Applied by both the CLI batch (`batch.py`) and the UI job runner (`web/jobs.py`), toggleable in the
UI (Settings → Batch consistency, default on).

---

### Reveal check (`reveal.py`, `configs/reveal.toml`, F21)

With `reveal_check` on, the words of `reveal.toml` ride along in the segment stage (`Pipeline._segment_words`,
used by `process_one` and `presegment` alike, so render workers find them in the disk cache). They never
reach `resolve`, so no reveal mask is a region and nothing is edited. Beside stats and scene,
`reveal.report` splits each word's mask into connected areas (`edit/mask.py::blobs`) and lists them
as findings with boxes in shares of the frame; `imageio.metadata_report` says per metadata group
whether it is in the source and in the export, never its value. A segmenter without
`open_vocabulary` (the stub) gives "not run", never "nothing found". `batch.py` writes `reveal.html`
and the `reveal` block of `run.json`.

## 13. Output (`emit.py`)

Per photo: a **baked image** (`output_paths` picks the extension from `out_format`; `write_image`
writes JPEG, 16-bit TIFF, WebP or PNG) plus a **sidecar JSON** (`Result.model_dump`). The sidecar is
first-class — scene + confidence, detected concepts (present + score + coverage), global + per-region
settings, compositional moves, post-edit stats, quality score / needs-review / reasons, batch group,
decider/model, timing, and the **`notes` "why" list** (human-readable rationale: which rules fired,
guard/gate actions, intent terms, batch normalization). The reported settings are the ones that
**actually rendered the pixels** — when the banding gate damps and re-applies, the damped values are
what the sidecar shows. The batch also writes a `run.json` manifest (scene mix, concept hits,
failures, duration).

**Geometry (F32, off by default).** `geometry.py` decides in `process_one`, from the water and sky
masks (straighten, at most 5 degrees) and the subject mask (crop to `out_aspect`), a `Geometry` record
(`Result.geometry`: angle, frame, share kept). No pixel moves there: `write_image` turns and cuts the
finished picture first, after every check, sharpening and a LUT, then resizes to `long_edge`, then adds
grain. Previews warp every picture they answer with the same record. The safety workflow drops it.

A product export (batch, UI job, single edit) also carries the source photo's EXIF, filtered by
the `metadata` run setting (`keep`, `shareable` — the default, which drops the GPS block and the
camera and lens serial numbers — or `none`), and an embedded sRGB ICC profile. `imageio.export_exif` builds the block from the
descriptive tags of the first directory (an allow-list) and the whole Exif sub-directory except the
maker note, with orientation reset to upright and pixel size and colour space corrected. A
16-bit TIFF carries the profile and the basic tags only. Measurement and contact-sheet exports pass
no `source` and stay untagged. Spec: `docs/plans/F1-export-metadata.md`.

**Export options.** `--export NAME` applies a preset from `exports.toml` (`exports.py`): format,
quality, `long_edge` (never upscales), name pattern, subfolder, metadata mode. Precedence: packaged
defaults, the preset, explicit values in the profile's `defaults.toml` or the run file, then command
flags; `--export ""` switches a preset off. The name pattern (`out_name`) may only use `{stem}`,
`{style}` and `{n}` (`contract.py` validates it), and `output_paths` re-checks the filled name: it
must be a plain file name, so a style such as `../../x` cannot leave the folder. `out_subdir` must
be a relative folder name without `..`; braces are rejected. `output_paths` also refuses an image
path that is the source photo itself. Every format carries the sRGB profile. `run.json` stays in
the output root; sidecars sit next to their images, in the subfolder.

Same-stem sources (a camera's `IMG_001.dng` + `IMG_001.jpg`, or same-named files across folders)
**never overwrite each other**: `output_paths` takes a per-batch `taken` set and disambiguates with
a `-2`/`-3` suffix, sidecar included. Both image and sidecar writes are atomic (`os.replace`), so
`--resume` (which keys on sidecar existence) can't mistake a partial file for a finished one.

---

## 14. Batch orchestration (`batch.py`)

Enumerate the folder → build the pipeline once → process with **per-image error isolation** (one bad
photo never aborts the run) → optional `resume` (skip photos whose sidecar exists) → write manifest.
Pass 1 of consistency runs here before the loop; `--no-consistent` skips it (each photo judged in
isolation), mirroring the UI's Settings toggle.

**Render workers.** `--workers N` (`[performance] workers`; 0 picks half the cores, at most 4;
default 1) renders photos in a process pool (`spawn`). With a model backend the parent segments each
photo, one at a time, into the disk mask cache and the workers render from it without loading the
model (a worker's segmenter raises on a cache miss). It falls back to one worker with the LLM
decider (the budget is counted per process) or with `--no-mask-cache` on a model backend. Threads
inside each worker are `--threads` divided by the workers. `run.json` records `workers`.

**`autoedit adjust`** (`adjust.py`) re-renders one photo: it finds the run through the sidecar and
`run.json` (or `--source`), takes the run settings from the sidecar's `audit.run_config` (no paths,
no API key), adds the photo's own adjustments (`--set sky.exposure=-0.3`, `--edit "..."`) and writes
the image and sidecar again. Without adjustments it reproduces the batch bytes (masks come from the
cache). It warns when the digest of the config files differs from the batch's, and needs
`--allow-cloud` for a run that used the LLM decider.

---

## 15. The web app (`web/`)

The app has three levels, Projects, Folder and Photo, over one local pipeline. **Edit a folder
automatically…** on Projects is a sheet whose job Folder follows. Photo opens an original
first, then keeps the comparison canvas in place across AI Edit, Regions, Light, Crop, Looks,
Fine-tune, Explain and Ask Gemini. Fine-tune hands the current uncropped working picture to the pinned LightCraft renderer.
`web/editor_files.py` prepares an upright 16-bit sRGB TIFF for non-browser formats or an edited
stage. `web/manual_stage.py` stores versioned native settings by content checksum beside the photo
project. An export receipt ties the native full-size render to its source, manual edit and preview
revision. AutoEdit applies final output settings and writes the sidecar. Automatic batch and CLI
exports, `autoedit adjust` included, direct photos with manual edits to Photo. A photo's
saved Hide is added on the server to every picture made for the native renderer. A single-photo
export (`emit.single_output_paths`) replaces only that photo's earlier export: never a file
without an AutoEdit sidecar, and never another photo's export of the same name.

Explicit local styles can fit bounded, named adjustments to whole-frame or per-object target
ranges in `targets.toml`. Named compose moves can be clipped to a feathered object mask or placed
at a trusted horizon. Intent flags apply to relative brightness and color judgments for the
selected style. The existing clipping, banding and halo checks still run. The catalog exposes a
specialized style after its visual evaluation passes. The frame's lift and a region's own lift
share the style's exposure limit (`style_target.over_budget`), and a region's search stays inside
that region's rails from `concepts.toml`, so the notes report what the region policy lets through.
Since F61 a style may aim inside its range (`aim`), every control its target moves needs a limit
(`style_target.check_limits`), a move may work inside several regions joined before feathering,
and a band may ask for a waterline.

A Style saved from the user's finished photos (F70, `style_save.py`) is two tables of a profile:
`[NAME]` in `styles.toml` with a label, an aim and one goal name per scene, and the goals in
`targets.toml`. `styles.style_for` turns it into Auto with those goals: limits, strength, fault
checks and the fit are Auto's, the goals the user's. `AutoPhoto.select` uses a goal of the Style's
own without Auto's release, and for every other scene it does what Auto does. The goals are
measured by `pair_goals` from each finished photo and Simple's render of its original. A measure
the user carries one way starts its range at the median (`[save]` in `style.toml`). Both profile
files are checked whole at load (`styles._check_saved`, `style_target.load(saved=True)`) and
capped in size (`paths._MAX_OVERLAY`).

A local FastAPI app (`web/app.py`) over framework-agnostic logic (`web/service.py`), plus a small
front end in `static/app/` served at `/`: `index.html`, two stylesheets and plain ES modules, no
build step. Screens: Start, Folder (grid, look, strength, sentence, export, Find, Share, Tools),
Photo (preview, hold to compare, marks, How it was done, Try it yourself, masks), Tools, Settings
(drawn from the settings schema) and the Share sheet. Spec: [docs/plans/UI-minimal.md](docs/plans/UI-minimal.md).

`autoedit ui` serves it for a browser. `autoedit app` (`web/desktop.py`, extra `[app]` = pywebview)
starts the same server in a thread on a free loopback port and opens a native window on it; closing
the window stops the server. Every page carries a strict policy: `default-src 'none'`,
`script-src 'self'`, `style-src 'self'`, `img-src 'self' data:`, `connect-src 'self'` and
`frame-ancestors 'none'`.

An installer build (F69) freezes `installer/launcher.py` with PyInstaller. The launcher gives a
windowed program its output streams (`.cache/autoedit/app.log` in the home folder), points `urllib`
at certifi's certificates, pins the packaged configs, and appends the packages folder
(`models.packages_dir()`) to the end of the import path, so the build's own numpy and Pillow stay
first. Started with `--pip`, it is the build's `python -m pip`, from the wheel Python ships.
`scripts/check_build.py` lists what a build holds.

A UI batch writes a minimal `run.json` (`input_dir`) into its output so `adjust`, `sync` and
`declare` find the sources.

### Endpoints

Every JSON route sits on one router mounted at `/api/v1`. There is no other mount. Every failure
has one shape, `{"error", "code"}` (`forbidden`, `not_found`, `bad_request`, `internal`), including
validation errors. The route list is pinned by `tests/snapshots/api_v1.json`; a test fails on any
change, and `AUTOEDIT_UPDATE_SNAPSHOTS=1` rewrites it on purpose.

| Route | Purpose |
|---|---|
| `GET /api/v1/version`, `/api/v1/settings/schema` | API and engine version; the run-setting schema (what `autoedit settings` prints; pinned by `tests/snapshots/settings_schema.json`). |
| `GET /api/v1/styles`, `/api/v1/presets` | List styles / concept presets. |
| `GET /api/v1/list?dir=` | Flat supported-image list. |
| `GET /api/v1/groups?dir=` | **RAW+JPEG pairs collapsed** into one logical photo. |
| `GET /api/v1/thumb?path=&px=` | Fast JPEG thumbnail (decode + downscale, no pipeline; `px` clamped ≤2048). |
| `POST /api/v1/pick?kind=` | Native folder/file picker (POST — it registers a trust-boundary root). |
| `POST /api/v1/preview` | Single-image before/after (lossless WebP data-URLs) + decision sidecar. With `photo_marks` (ovals with a sentence each, F37) the answer also carries `marks`, `mark_overlays` and `walkthrough`; `/run-one` and `/jobs` take `photo_marks` too. |
| `POST /api/v1/jobs`, `GET /api/v1/jobs/{id}`, `POST .../control` | Background batch with live progress. |
| `GET /api/v1/jobs/{id}/events` | The same progress as a server-sent event stream: an `event: snapshot` whenever it changes, `event: done` at the end. |
| `POST /api/v1/tools/{name}`, `GET /api/v1/tools/jobs/{id}` | One pattern for features the CLI had alone (find, keywords, declare, gallery, check, sync, merge, pick, exports, looks_*, history_*, calibrate_*, models_*, doctor, rank_variants, train_recipe, reveal). The POST starts a job and answers `{id, name, status}`; the GET answers `{status: running\|done\|error, result, error, log}`. Unknown name 404, bad body 400, path outside the approved folders 403. Slow tools share one lock. Code: `web/tools_jobs.py`. |
| `POST /api/v1/run`, `/run-one`, `/curate`; `/curate/jobs`; `/review/labels`; `/datasets/…`; `/aesthetic/…`; `/variants` | Workflow routes (see APP_GUIDE.md). |

### Trust boundary & safety

The API takes paths from HTTP requests, so every request path must descend from a folder the user
chose via the **native picker** this session (`ensure_allowed` — empty paths rejected, symlinks and
`..` resolved via realpath; `AUTOEDIT_ALLOW_ANY_PATH=1` opts out). Two request guards: a
**Host-header check** on every method rejects non-loopback hosts (DNS-rebinding defense — a hostile
page whose domain re-resolves to 127.0.0.1 would otherwise read responses), and mutating requests
are additionally **Origin-checked** to localhost. `serve` refuses non-loopback binds without
`--unsafe-network`. A **resident segmenter** per `(backend, device)` (cached + the per-concept
cache) means one model load per process; an `INFERENCE_LOCK` serializes GPU inference.

Two tools reach the network, each on a click. `models_install` runs pip with a fixed package
list, takes nothing from the request and runs only in a virtual environment, or in an installer build,
where pip writes into the app's own packages folder. The launcher's `--pip` is reachable from the
command line only, and code in that folder runs with the app's rights, as a venv's does. `models_download`
hands an optional token to `huggingface_hub` for one call and keeps it in no file, log, job record
or response; the library itself holds it in memory until the app closes (`SECURITY.md`).

### Preview resolution

`preview()` applies at **full resolution** (bounded to a 4096px long edge for monster files) and
ships before/after capped at 2560px as **lossless WebP** — pixel-exact like PNG (JPEG's DCT would
quantize away the anti-banding dither and re-contour skies) but a much smaller payload.
Segmentation stays at analysis size and is cached, so a re-preview doesn't re-pay SAM cost.

Above that bound the analysis picture is still made from the original, exactly as an export makes
it (`process_one(..., proxy=)`), so preview and export see the same masks, source stats and
decisions, and a single-photo export of a previewed photo finds its masks in the cache (F37, T9).
The post-edit stats still come from renders of two sizes, so a quality warning can differ.

### RAW+JPEG pairing (UI)

`group_images()` groups files sharing a basename (`IMG_001.dng` + `IMG_001.jpg`) into one logical
photo and names the raw/pixel member of each. The UI shows **one filmstrip row per pair** and edits a
**single chosen source** — RAW preferred for latitude — with a per-row **RAW ⇄ JPEG** toggle and a
global Prefer toggle. The batch sends explicit source paths so a paired shoot is **edited once**, not
twice. Thumbnails use the JPEG when present (no slow rawpy decode for a tile). Output format
(JPEG / 16-bit TIFF) is chosen in Settings and flows through as `out_format`.

### Background jobs (`web/jobs.py`)

In-memory job registry; a worker thread builds the pipeline once and iterates photos
(editing → finished/review/failed), writing baked image + sidecar, with per-image isolation,
pause/resume/cancel between photos, and live progress snapshots the UI polls or reads from the
event stream. Runs the consistency plan when enabled. The web service resolves `backend = "auto"`
itself (`service.make_cfg`) and reads the profile; it does not read `defaults.toml`. Each item of
a snapshot names the scene its export used, how it was reached (`scene_how`: `user`, `direct`,
`default`, `neighbours`, `broader` or empty) and, under Auto, whether Simple made the edit
(`auto_simple`). `jobs.scene_report` reads all three from the result as its sidecar holds it, and
`/run-one` and the manual export answer with the same fields (F68).

---

## 16. CLI (`cli.py`)

```
autoedit run <in> [out] [--style --prompt --edit "…" --preset --concepts a,b,c --look
                         --palette --palette-strength --reference img --reference-strength
                         --intensity F --decider rules|llm|learned --recipe-model m.json
                         --allow-cloud --api-key --llm-mode refine|propose
                         --backend stub|sam3|auto --device
                         --raw-mode … --format jpeg|tiff|webp|png --quality --metadata keep|shareable|none
                         --long-edge PX --name PATTERN --subdir DIR --export PRESET
                         --analysis-long-edge --no-compose --no-vignette --no-sharpen
                         --levels --denoise --highlight-hold
                         --workers N --threads N --no-mask-cache
                         --no-consistent --consistency brightness|bursts
                         --resume --dry-run --config run.toml --configs-dir DIR --profile DIR]
autoedit adjust <photo|sidecar> [--set TARGET.OP=VALUE] [--edit "…"] [--mark X0,Y0,X1,Y1 [--mark-kind auto|area]]
                         [--explain] [--reset] [--source IMG] …
autoedit curate | dataset | rank-variants | train-recipe | train-aesthetic   # workflow + learning
autoedit looks list | save NAME [--from BASE --set FIELD=VALUE] | delete NAME
autoedit calibrate [photos] [--out DIR | --continue DIR [--finish]] [--count --rounds --seed --name …]
autoedit models status | download | remove
autoedit ui [--host --port --no-open]      # the interface in a browser
autoedit app                               # the same interface in a desktop window ([app] extra)
autoedit doctor                            # device + backend availability
autoedit styles | presets | exports | settings [--json]   # list profiles / presets / settings
```

`run.toml`/`defaults.toml` provide defaults; CLI flags and the UI options override them via
`RunConfig` (`contract.py`). Most commands take `--configs-dir` and `--profile`.

---

## 17. Invariants (don't violate)

1. **One pipeline order** — keep stages swappable; don't fuse them.
2. **Rules are data** — stats→value mappings in TOML, not Python.
3. **Segmenters swappable behind `Segmenter`** — SAM/torch isolated in `segment/sam3.py`; the stub
   always keeps the pipeline runnable with no GPU/network.
4. **Analyze on a proxy, apply at full res** — one arbitrated label map; no pixel edited by two
   regions; globals apply everywhere.
5. **Identity is a strict no-op** — `apply_ops({})` returns the input unchanged (test-guarded).
6. **The LLM path degrades safely** — any failure → rules baseline; off by default; only a
   thumbnail + stats ever leave the machine. The one exception is **Generate a new version** (F152):
   one metadata-free copy of at most 2560 pixels and the prompt, behind its own consent per request.
7. **Weights are never committed** — SAM weights fetch from Hugging Face on first run.

---

## 18. Testing

Runnable both as `PYTHONPATH=src python3 tests/run_all.py` (no pytest needed) and pytest-collectable.
**1027 tests** in 99 files currently green (run on two Python interpreters, with different Pillow and
FastAPI versions). Any new edit op needs a math test; rule changes need a golden test —
percentile/WB rule goldens assert BOTH the new adaptive behavior on populated stats AND exact
byte-for-byte reproduction of the pre-retune output on zero-filled stats. Coverage includes:
identity no-op, each op's math, dehaze (identity + real haze reduction), the `veil` vs legacy
`haze` divergence on bright-but-not-hazy scenes, sky-excluded foreground stats, region-aware
auto-WB (cast measurement + warmth-preserving correction), segmentation cache (overlap reuse,
absent-concept sentinel, LRU), RAW+JPEG grouping, intent parsing, guards/gates, security/trust
boundary, batch consistency (brightness and bursts), region instructions, marks and their
walk-through, `adjust`, export presets
and path checks, the profile overlay, the API route and settings snapshots, input formats, thread
and worker equality with the single-thread bytes, and web service preview/jobs, and the blind-test
A/B harness itself. Per-pixel ops are tested for identical output on one and four threads.

**Definition of done** (per change): test suite green; a stub corpus run completes with sidecars +
manifest; configs/docs updated if behavior changed.

---

## 19. File map

```
src/autoedit/
  pipeline.py            # the 8-stage orchestrator (process_one)
  batch.py               # folder batch, per-image isolation, render workers, consistency plan
  contract.py            # RunConfig + all pydantic models (Result, stats, settings)
  cli.py                 # command-line interface
  imageio.py             # decode/encode, RAW/16-bit/ICC, EXIF, color helpers
  stats.py               # per-region + global statistics
  scene.py               # scene classification
  rules.py               # sandboxed expression evaluator + rule application
  looks.py               # magnitude shaping (look × intensity)
  styles.py              # style profiles (look + concepts + brief)
  concepts.py            # per-concept metadata + policies
  compose.py             # compositional moves (vignette, sky graduate)
  intent.py              # free-text look intent → bounded global nudges
  policies.py            # post-decision region hard rails
  consistency.py         # shoot consistency: brightness groups, bursts
  notes.py               # human-readable "why" notes
  emit.py                # sidecar + image output, manifest
  paths.py               # config/cache path resolution, profile overlay, TOML merge/dump
  instructions.py        # --edit parser + plan (cells of instructed regions), marks (F37)
  adjust.py              # autoedit adjust: re-render one photo from its sidecar
  lessons.py             # the walk-through of a photo's own changes ("Show me how", --explain)
  exports.py             # export presets (exports.toml)
  calibrate.py           # taste calibration (blind pairs, votes, look fit)
  models.py              # SAM 3 weights: status / download / remove
  settings_schema.py     # description of every run setting (settings.toml + RunConfig)
  curate.py review.py dataset.py aesthetic.py critic.py recipe.py variants.py   # workflow + learning (APP_GUIDE.md)
  captures.py quality.py quality_runner.py experiments.py workflows.py tonemetrics.py
                         # quality workflow, experiments, tone metrics (docs/QUALITY_WORKFLOW.md)
  palette.py             # OKLab palette model (edit/palette.py applies it)
  segment/
    base.py              # Segmenter protocol + RegionMask + the names of a mark
    stub.py / sam3.py    # backends (no-GPU stub / SAM 3)
    cache.py             # per-concept mask cache + DiskMaskCache (<out>/.autoedit-masks)
    resolve.py           # gating + overlap arbitration → label map
  decide/
    base.py              # DecisionContext + Decider protocol
    rules_decider.py     # default deterministic decider
    llm_decider.py       # optional Anthropic refine/propose
    learned_decider.py   # global recipe from the trained predictor, regions from rules
  edit/
    ops.py               # the frozen-order edit primitives
    apply.py             # region/compose/global compositing + gates
    par.py               # row-strip thread pool for per-pixel work
    filters.py           # box/gaussian blur, box_min, guided_filter
    banding.py           # posterization detector + remediation
    oklab.py palette.py  # OKLab helpers + regional palette grade
    mask.py              # alpha building / feathering
    gates.py             # oversaturation gate, highlight hold, post-edit assessment
    reference.py         # optional reference-photo color match
  web/
    app.py               # FastAPI routes + middleware
    service.py           # framework-agnostic logic (preview, groups, pipeline)
    jobs.py              # background batch jobs + live progress (+ event stream source)
    curate_jobs.py aesthetic_jobs.py   # background jobs for culling and critic training
    tools_jobs.py        # background jobs behind POST /api/v1/tools/{name}
    desktop.py           # `autoedit app`: server on a free loopback port + pywebview window
    static/app/          # the UI: index.html app.css tools.css main.js folder.js photo.js settings.js tools.js share.js
  configs/
    rules.toml looks.toml styles.toml concepts.toml compose.toml intents.toml defaults.toml
    palettes.toml quality.toml workflows.toml
    instructions.toml exports.toml calibrate.toml settings.toml lessons.toml
```
