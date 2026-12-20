# AutoEdit — Complete App Guide

AutoEdit is a **local-first, open-vocabulary batch photo editor** with a full photography workflow
built around it: cull a shoot, edit it, review/label the results, build a training set, and learn
your own look — all on your machine. AutoEdit's own editing is **non-generative**: it only moves
bounded, explainable photographic sliders (exposure, tone, white balance, dehaze, region
grades…). It never invents or replaces content. In Photo you can refine those decisions
and draw masks. The spot tools in Fine-tune are yours to use by hand, and the exported sidecar
records every retouched spot.

- **UI:** one local interface — `autoedit ui` in the browser at `http://127.0.0.1:8765/`, or `autoedit app` in a desktop window.
- **CLI:** `autoedit run/curate/dataset/rank-variants/train-recipe/train-aesthetic/…`.
- **Core deps are tiny** (numpy, Pillow, pydantic + stdlib). torch/SAM, Anthropic, rawpy, tifffile
  are optional extras, imported lazily — the default "stub" pipeline runs anywhere with no GPU/network.

> Companion doc: [ARCHITECTURE.md](ARCHITECTURE.md) covers the editing engine in depth. This guide
> covers the **whole app**, including the workflow and learning subsystems.

---

## 1. Core principles

| Principle | What it means |
|---|---|
| **Local-first** | With the default settings, Run AI Edit and export work on-device. With cloud refine on in Settings, they send a small thumbnail and image measurements to your AI provider. Ask Gemini sends a small preview and editing measurements after you allow it. |
| **Non-generative automatic edits** | The local engine adjusts bounded photographic controls, then measures the result and rejects unsafe changes. Heal and Clone are available as manual tools in Fine-tune. |
| **Explainable** | Every photo gets a sidecar JSON with a human-readable "why" list: which rules fired, which gates acted, which intent/palette/reference applied. |
| **Copy-only** | Culling and dataset building never move, rename, or delete your originals — they copy. |
| **Rules are data** | Tuning lives in TOML (`configs/`), not Python. Add a stat in code, map it in config. |
| **Degrades safely** | Missing model / no API key / any failure → falls back to the rules baseline. Identity edit is a strict no-op. |

---

## 2. The workflow loop

The app is organized around one loop: **Cull → Preview/Edit → Review → Dataset → Learn → (repeat)**.
Each stage has a UI screen, a CLI command, and a web API.

```
  ┌── Cull ──────┐   pick keepers from a big shoot (diverse / best / aesthetic)
  │              ▼
  │      Preview / Edit ──── style · intensity · intent · palette · reference · learned
  │              ▼
  │      Run batch ───────── edit the whole (or a chosen subset of the) folder
  │              ▼
  │      Review / Label ──── keep/reject + tags (too dark, banding, good style…)
  │              ▼
  │      Dataset build ───── pair originals↔edited targets, preservation-validate
  │              ▼
  │      Train ───────────── aesthetic critic (scorer) + recipe predictor (editor)
  │              ▼
  └──── Learned edit / Variants ─── predict recipes, rank variants, auto-pick best
```

Everything the loop produces (culled subsets, labels, datasets, models, variant rankings) is a plain
file on disk (CSV / JSON / folders), so it's inspectable and portable.

---

## 3. The editing engine (how one photo is edited)

One fixed pipeline, defined in [`pipeline.py`](src/autoedit/pipeline.py):

```
decode → segment → resolve → stats → scene → decide → apply → emit
```

| Stage | Module | Does |
|---|---|---|
| **decode** | `imageio.py` | Load to float32 RGB [0,1] sRGB. RAW (rawpy, with EXIF priors), 16-bit TIFF (tifffile), AVIF, HEIC/HEIF (optional `heif` extra), ICC→sRGB (incl. CMYK profiles), EXIF orientation honored on every path. |
| **segment** | `segment/` | SAM 3 (or stub) → one mask per **named concept**. Per-concept **cache** so style switches don't re-run SAM. |
| **resolve** | `segment/resolve.py` | Gate weak detections; arbitrate overlaps into a non-overlapping label map (no pixel edited twice). |
| **stats** | `stats.py` | Per-region + global stats: brightness, saturation, clipping, haze, **luminance percentiles**, **OKLab chroma/warmth**. |
| **scene** | `scene.py` | Classify `landscape` / `people` / `other`. |
| **decide** | `decide/` | Stats → settings. `rules` (default), `llm` (opt-in cloud), or **`learned`** (recipe predictor). |
| **apply** | `edit/` | Composite region edits → global finishing → palette → safety gates, at **full resolution**. |
| **emit** | `emit.py` | Baked image (JPEG, 16-bit TIFF, WebP or PNG) + sidecar JSON. |

**Analyze on a proxy, apply at full res.** Masks/stats are computed on a downscaled proxy; edits are
applied at native resolution with edge-aware (guided-filter) mask feathering.

### The look controls (what shapes an edit)

- **Style** (`styles.toml`) — a bundle: a *look* (magnitude profile) + default concepts + an LLM brief.
  Built-ins: `natural` (default, true-to-life), `editorial`, `warm_film`, `dramatic`, `cinematic_preserved`.
- **Intensity** — global scale (Subtle / Balanced / Strong).
- **Look intent** (`intent.py`, `intents.toml`) — free text ("warm sunset, moody") → bounded global
  nudges, applied **locally, no cloud**. Type any of: warm, sunset, golden, moody, airy, vibrant,
  muted, teal, cinematic, soft, crisp, black & white, …
- **Palette** (`palette.py`, `edit/palette.py`, `palettes.toml`) — a **regional split-tone in OKLab**:
  shadow/mid/highlight hue+chroma targets, **luminance-preserving** (moves color, not brightness),
  with **neutral protection** (whites/snow stay clean) and gamut-safe roll-off (no posterized skies).
  Palettes: `cool_blue`, `teal_orange`, `warm_gold`, `forest_olive`, `muted_film`. "Auto" infers from
  the intent text or, failing that, from image stats (`auto_palette_for_image`). An explicit pick
  (typed cue or the Palette dropdown) applies at full configured strength; an *inferred* grade is
  deliberately restrained — capped at 55%. `cool_blue` is **never inferred** by default: an
  unrequested cool grade made overcast scenes bluer than their originals, so it now needs an
  explicit pick or a cue such as "cool blue" / "blue hour" (re-enable the inference per configs
  dir with `[auto.cool_blue] warmth_veto = 0.008` in `palettes.toml`).
- **Auto white balance** (region-aware) — measures the colour cast on a natural gray card: SAM's
  `snow` region when present, else bright near-neutral pixels. Corrects blue/overcast casts up to
  a bounded amount; the correction fades to zero as the scene's measured warmth rises, so
  golden-hour light is read as a subject, never neutralized as a cast.
- **Highlight headroom** — exposure, global contrast and positive whites use the measured
  near-white tail of each pixel's brightest RGB channel, so luminance cannot hide channel clipping.
  Contrast fades below one stop of headroom so bright snow, clouds and backgrounds keep detail
  through the finishing pass. Positive whites use the headroom remaining after the planned
  exposure lift, including intensity, so both adjustments share one budget. This rule applies
  to people, landscape and other scenes; negative highlight recovery stays active.
- **Reference** (§4) and **Learned mode** (§7).

### Edit ops (frozen order, `edit/ops.py`)

`white balance → exposure (+ highlight knee) → shadow lift → tone → contrast → curve → dehaze →
clarity → black/white point → vibrance/saturation → targeted HSL → color grade → black and white →
denoise → sharpen → (lut) → (grain)`. A LUT (`--lut FILE.cube`) is laid over the finished picture after
the gates; grain is added at export; `apply_ops` renders neither.
An empty settings dict is a strict no-op. Per-pixel work runs on row strips in threads
(`edit/par.py`) with identical output. Notable:

- **Shadow lift** (`shadows_ev`) — opens dark foregrounds by up to N stops with black pinned
  (a bounded gain that fades to nothing at mid-grey), so a dark scene is lifted without a grey veil.

- **Real dehaze** — physical dark-channel prior (He et al.): estimate airlight, recover transmission,
  refine edge-aware with the guided filter, invert the scattering model, blend by amount. Tapers on
  smooth bright gradients so foggy skies don't band.
- **Palette grade** — the OKLab regional split-tone described above.
- **Black and white point** (`--levels`, off by default) — pulls the measured black point toward a true
  black. It reshapes only the darkest tenth of the frame, so the effect is small (the black floor of
  a washed frame drops by 6 to 10 levels of 255). The white point is available to `autoedit adjust`.
- **Denoise** (`--denoise`, off by default) — chroma first, before sharpening. The rule scales it with
  ISO (from 800, full from 6400) and the exposure lift; a file without an EXIF ISO gets none.
- **Highlight hold** (`--highlight-hold`, off by default) — where the source is near white in all
  three channels, the edit may not darken the pixel, so a blown sky stays white instead of turning
  light grey.
- **Grain** (`--grain N`, off by default) — film grain, luma only, strongest in the midtones. It is
  added to the written picture after the export resize and after every check, so a 2048 px export
  shows the same grain as the full-size file seen at that size. "add grain" works in the text boxes.

### Safety layers (all data-driven, all still apply under learned/variant modes)

- **Region policies** (`policies.py`) — drop forbidden ops / clamp magnitudes per concept; enforced
  after the decider **and re-enforced after reference tuning** (the rails always win).
- **Skin-safe guard** — holds aggressive *global* ops (clarity/saturation/grade) off skin/snow.
- **Oversaturation gate** (`edit/gates.py`) — caps per-pixel chroma increase vs the source
  (`rules.toml [guard].max_chroma_increase`), tightening gradually across feathered mask edges.
- **Banding gate** (`edit/banding.py`) — detects posterization in smooth regions (sky/mist/water),
  source-relative, and **auto-remediates**: reduces the stretch ops (dehaze/contrast/curve/clarity)
  and re-applies once — the sidecar reports the damped settings that actually rendered. Backed by
  **output dither** (±1 LSB deterministic) + **lossless WebP previews** so gradients never contour.
- **Darkness-regression gate** (`edit/gates.py`, `rules.toml [quality_gate]`) — source-relative: a
  photo whose foreground or bottom-band median is already dark (< 0.30) must not come out materially
  darker, or it is flagged for review. Never an absolute brightness target (night frames left alone
  pass); a prompt containing a `preserve_terms` word ("moody", "night", …) opts out.
  `scripts/tone_report.py` runs the same check over a whole folder (dark→darker, pushed-into-clipping,
  distance to the camera render) as an unattended gate. With `--fail-on-regression`, missing or
  failed photos make the run fail even when all successfully measured photos pass. Reports also
  retain RGB clipping deltas, review reasons and expected/completed counts.
- **Region instructions** — the cells of an instructed region keep the region's own policies, so
  `--edit` cannot push a protected region (skin, snow) past its limits.
- **Post-edit assessment** — `quality_score`, `needs_review`, `warnings`, measured on the *edited*
  output. Thresholds are data (`rules.toml [quality_gate]`). Drives the review queue and variant
  scoring.
- **Added-clipping gate** — more than 0.5 percentage points of new highlight clipping triggers
  review even below the absolute clipping thresholds. It compares source and output luminance
  clipping and the fraction with any RGB channel clipped, so single-channel damage is visible.
  The budget and score penalty live in `rules.toml [quality_gate]`; the warning records before,
  after and increase. Preserving a dark exposure does not disable this check.

### Shoot consistency (`consistency.py`)

Two-pass batch normalization: measure each photo's brightness, cluster into lighting groups, nudge
each toward its group target (bounded ±0.15 EV) so a folder doesn't drift photo-to-photo. Toggle in
Settings (default on).

A second mode, `--consistency bursts` (off by default), finds bursts: consecutive shots at most 30 s
apart that repeat one framing (same orientation, thumbnails alike once each row's mean is removed). A
RAW file and its JPEG count as one shot. Each frame is nudged toward the burst's median exposure
(at most 0.5 stops) and white balance (at most 4 units); a nudge never cuts below what the rules
decided and never pushes a frame into clipping. The limits are in `rules.toml [consistency]`.

---

## 4. Reference matching ("edit like this photo")

Give AutoEdit a hero edit and it grades toward that look — **non-generative**, region-aware.

- **Global** (`edit/reference.py::color_transfer` + `tune_settings_to_reference`) — matches overall
  palette/tone and iteratively nudges bounded sliders toward the reference's look features.
- **Region-aware** (M5) — the reference is **decoded and segmented once per run and cached**, each region's look measured
  (`extract_concept_features`), then each source region is pushed toward the reference's **same
  concept** (sky→sky, water→water, mountain→mountain) via `region_settings_from_features`. This is
  **dimension-independent**, so an arbitrary alpine reference (sunset, foggy, stormy, green valley,
  blue-sky) works even at a different crop/size. Bounded and gated like everything else.

UI: **Photo → Looks → Styles → Match a reference** — load a reference photo + a match-strength slider. CLI: `--reference IMG`.

---

## 5. Culling (M1)

Copy a curated subset of a big shoot for review or training — **originals untouched**.

- **Modes:** `diverse` (cover the range of looks), `best` (heuristic keepers), `aesthetic` (learned
  critic model).
- **Outputs** (`curate.py`) under `<folder>/AutoEdit Cull/`: `selected/`, `thumbs/`,
  `contact-sheet.html`, `selected.csv`, `candidates.json` (including a `decode_failures` count so
  unreadable files aren't invisible), optional `.xmp` sidecars.
- **UI:** the **Cull** button → pick folder, mode, count, scan-subfolders, XMP; runs a background job
  (`web/curate_jobs.py`) and shows the picks. **API:** `POST /api/v1/curate/jobs`, `GET /api/v1/curate/jobs/{id}`.
  **CLI:** `autoedit curate <in> <out> --mode diverse --count 200`.

---

## 6. Review & labels (M2)

After a batch, label the results — the training signal for the critic and the recipe predictor.

- **Vocabulary** (`review.py`): decision `keep`/`reject` + tags `too_dark`, `too_blue`, `too_warm`,
  `fake_looking`, `changed_content`, `halos`, `banding`, `good_style`, `good_preservation`.
- **Persistence:** append-only `review-labels.csv` + `review-labels.json` in the output folder —
  **durable**: JSON writes are atomic and lock-serialized, and a crash-corrupted JSON is rebuilt
  from the append-only CSV (labeling history can never silently restart). `review.summary()`
  collapses append-only records to the newest label per image for UI hydration.
- **UI:** the post-batch **Review** modal — Keep/Reject + tag chips per card, **Save labels** in the
  header. **API:** `POST /api/v1/review/labels`.

---

## 7. Dataset builder (M3)

Turn original↔edited pairs into a validated training set — the **non-generative gate**.

- **Pairing** (`dataset.py`) — exact stems match first; only leftovers fall back to edit-suffix
  stripping (`_edit`/`_after`/`_copy`…), most-specific key first. **Burst-safe:** `IMG_1-2.jpg` is a
  different shot, and its target pairs with it, never with `IMG_1`. Colliding workspace stems are
  disambiguated instead of overwritten.
- **Preservation `validate_pair`** — the gate that keeps *generated* / content-changed edits out of
  training: aspect/crop match, **edge-structure correlation** (low = content drift → reject), added
  clipping, oversaturation, and introduced banding. Returns metrics + reasons.
- **`build_dataset`** — copy-only workspace: `originals/`, `targets/` (passing pairs), `rejected/`
  (failing targets), `labels.csv`, `manifest.json`.
- **UI:** the **Dataset** button → pick originals + targets folders → **Validate** (preview verdicts)
  or **Build**. **API:** `POST /api/v1/datasets/validate`, `POST /api/v1/datasets/build`.
  **CLI:** `autoedit dataset validate <o> <t>` · `autoedit dataset build <o> <t> <out>`.

---

## 8. Learning subsystems

### 8a. Aesthetic critic (M4) — a finished-photo *scorer*, not an editor

`aesthetic.py` (ridge model) + `critic.py`:
- **`train_from_csv`** — trains from an AVA/Flickr-style labels CSV (auto-detects score/rating columns
  *and* AVA 1–10 vote distributions).
- **`score_folder`** — ranks a folder best-first with a 0–1 score + rank.
- **`review_priority`** — peaks at the 0.5 decision boundary, so uncertain photos go to human review.

Used for: ranking originals for culling, ranking/filtering variants, prioritizing review. **UI:** the
Cull modal's **Aesthetic** mode — Load model / Score only / Train. **API:** `POST /api/v1/aesthetic/train`
(background job) + `GET /api/v1/aesthetic/jobs/{id}`, `POST /api/v1/aesthetic/score`.
**CLI:** `autoedit train-aesthetic <labels.csv> <images> <model.json>`.

### 8b. Recipe predictor (M6) — the first learned *editor* (still non-generative)

`recipe.py` predicts **settings, never pixels**: `image stats → bounded edit recipe`.
- **Training labels** come from approved M3 pairs: `target_recipe` reuses the reference tuner (M5) to
  derive the bounded settings that turn each original into its target. Then the model learns
  `features_from_stats → settings` (multi-output ridge, numpy-only) so at runtime the recipe is
  predicted in **one shot — no reference needed**.
- **`LearnedDecider`** predicts the **global** recipe and takes **per-region** edits from the rules
  baseline; **falls back to pure rules** if the model is missing or prediction fails. Output is
  clamped to op bounds and run through every safety gate.
- **UI:** Settings → **Edit engine** (Rules / Learned) + Load recipe model. **CLI:**
  `autoedit train-recipe <dataset> <model.json>` and `autoedit run … --decider learned --recipe-model m.json`.

### 8b2. Style from your edits (F27)

- **History** (`--history`, `history = true` under `[run]`; off by default): every export adds one line to
  `history.jsonl` in the profile: the scene, the photo's statistics, the look, and your own changes per
  target. No pixels, paths, file names or typed sentences. `autoedit history status | clear --yes`.
- **Suggestions:** `autoedit style suggest` lists a change you made on at least 12 photos, on at least 3
  days, in the same direction on at least 70 % of the photos it could apply to ("You made the sky darker
  on 14 of 17 landscapes"). `--yes NAME` saves it into a new look as a `habit` table. Nothing changes
  without it. API: `GET /api/v1/style/suggestions`, `POST /api/v1/style/accept`. Thresholds: `style.toml`.

### 8b2a. A Style saved from your finished photos (F70)

Not 8b2: a habit becomes a *look*, which is slider values. This makes a *Style*: one goal per
scene, measured from finished photos.

- **Save:** `autoedit style save NAME ORIGINALS FINISHED [--label TEXT] [--scene SCENE]
  [--recursive] [--backend stub|sam3|auto]`. A finished photo is matched to its original by file
  name (`IMG_1.jpg`, `IMG_1_edit.jpg`). In the app: Tools › Your style › **Save a Style from your
  finished photos**. Leave **Finished photos** empty to use the photos of the folder that you
  changed in Photo and exported since. **Check pairs** counts candidates without running the
  editor or saving a Style. It shows how many more are needed at a minimum. A scene can still
  fall short after alignment and scene checks. Disabled layers, offsets that cancel out and
  outdated exports cannot qualify a photo on their own. Mask corrections count as edits.
- **What is measured:** each finished photo and Simple's edit of its original, on the same
  pixels: the frame, the sky and the land. Photos are grouped by the scene Auto reads from the
  original, or by `--scene`. A pair that was cropped, is not the same picture, cannot be read or
  is no landscape scene is left out and counted.
- **What is written:** `targets.toml` and `styles.toml` in the profile. One goal per scene with
  at least 12 photos (`[save] min_photos`). Numbers, the label and the tables' names only.
- **Use:** `--style NAME`, or **Style**. Strength runs from 0 to 150 % and starts at
  100 %, as Auto's does. A scene without a goal of its own is edited as Auto edits it, and the
  sidecar and the scene note say so.
- **Delete:** `autoedit style delete NAME`, or **Delete** beside the Style in Tools. A photo that
  still names the Style is then edited without it.
- Thresholds: `[save]` in `style.toml`.

### 8b3. Look files (F28)

`autoedit looks export NAME [-o FILE.aelook] [--palette NAME] [--author ..] [--licence ..]` writes a look
as one file; `autoedit looks import FILE [--name NEW] [--force]` checks it whole and installs it into the
profile (a packaged name is never replaced); `autoedit looks card NAME [photos or folders] -o DIR` renders
it on up to 12 photos as a before-and-after sheet (with no photos named: a drawn frame). CLI only.

### 8b4. Teaching mode (F29)

Two keys on `POST /api/v1/preview`. `"steps": true` (or `{"px": 256..2560, "lossless": bool}`) adds the edit
replayed one step at a time: source, regions, shapes, one step per tool group, palette, checks, finish,
grain, each with its picture, values and three lesson lines from `lessons.toml`; the last step equals the
preview. `"try": {"sliders": {...}, "compare": true}` renders the photo from your sliders and sentences
only (no rules, look, palette or sharpening) and, with `compare`, the engine's version, both values side
by side and the checks' facts ("your version clips 3 % of the sky"). A try is never exported.

### 8b5. Pick the keepers (F35)

`autoedit pick FOLDER [-o DIR] [--copy] [--aesthetic-model FILE] [--backend sam3]`: per burst (F9's finder),
the frames ranked by the sharpness of the subject, exposure and the scorer if given; writes `ranking.json`,
`ranking.csv`, `picks.txt` and `contact-sheet.html`; with `--copy` the picks into `picked/`. No source
file is moved, renamed or changed. Weights in `configs/pick.toml`.

### 8b6. Genre packs (F30)

`--genre NAME` (CLI, run files, `"genre"` in API requests) lays a pack from `configs/genres.toml`
under your own settings: a preset of things to find, a look, opt-in rule sets of `rules.toml` and
run settings. `autoedit genres list` shows each pack, where it comes from and whether it is tested;
a menu offers only tested packs and your own. A profile can add packs and change packaged ones.
The two packaged packs, `landscape` and `alpine`, are untested for now (see the file's comment).

### 8b7. Straighten and crop (F32)

`--straighten` levels a clear waterline or horizon (found in the water and sky masks, so SAM 3 is
needed; at most 5 degrees, a level photo is left alone); `--aspect 4:5` crops to a shape, placed on
the subject. Both are off by default; an export preset can carry `aspect`. The sidecar's `geometry`
gives the angle, the frame and the share kept. The cut is done at the export, after every check.

### 8b8. Merge frames (F33)

`autoedit merge FOLDER [-o DIR] [--mode auto|average|brackets|focus|trails] [--dry-run]` finds sets
of frames shot seconds apart (F9's burst finder, plus a comparison at one exposure for brackets),
aligns them by a whole-pixel shift and merges each set into one TIFF (16-bit with `tifffile`) with a
`.merge.json` record of the frames used. `auto` picks `brackets` when the exposure settings differ by
more than 0.5 EV, else `average`; `focus` and `trails` only by name. Frames more than 1 % of the long
edge apart are refused (tripod only); things that moved are merged and flagged. The TIFF then goes
through `autoedit run` like any photo. Settings in `configs/merge.toml`. No photo is ever changed.

### 8b9. Exact colour and clean backgrounds (F34)

For products, food, copies of artwork and school portraits, all off by default:
`--neutral X,Y` makes a grey or white spot (shares of the frame) neutral on every photo of the run;
`--neutral-from FILE` measures it once on one photo (the grey card shot) and gives every photo those
numbers. A spot the white balance cannot make neutral (blown, too dark, a cast beyond its reach) is
refused with its numbers, never half applied. `--backdrop` evens a light, near-neutral background that
reaches the frame edge and takes it to 245 of 255; what SAM 3 found (subject, person, skin) is never
touched. `--consistency-wb` evens white balance within a group as F9 evens brightness;
`--colour-report` prints and records how far each photo's subject colour is from its group's.
`autoedit adjust --neutral X,Y|none` changes the pick of one photo. Settings in `[neutral]`, `[backdrop]`
and `[consistency]` of `rules.toml`.

### Gentler night shadows (F71, experimental)

Try **Settings → Image quality → Gentler night shadows** or `autoedit run` with
`--gentle-nights`. The switch starts off. When exposure metadata and the measured light
indicate a dark capture, the rules apply half the usual global shadow lift and reduce the
matching black adjustment. The sidecar records the choice. Missing exposure metadata leaves
the edit alone. **Night sky** takes priority on frames it recognises. Review warnings still apply.

### 8b10. Night sky tools (F31)

`--night-sky` (or `--genre astro`, which also turns on noise reduction and the `astro` look) treats a
night frame (median at most 0.25 and ISO at least 1600, values in `[night_sky]` of `rules.toml`) as
its own scene `night`: stuck coloured pixels are repaired, a smooth glow (a town's light pollution)
is fitted inside the sky mask and taken off, the frame keeps its darkness, and noise reduction and
sharpening leave star cores alone. Other frames get the usual rules. Off by default; the pack is
untested until 20 night photos have been through the tone gate and a blind sheet.

### 8c. Variant engine (M7)

`variants.py` — generate several recipes per photo, score, rank, auto-pick, review the uncertain.
- **Specs:** diverse default recipes (Natural, Dramatic cool, Warm sunset, Editorial punch, Muted film).
- **Scoring:** post-edit quality gate + optional aesthetic critic, with a penalty when a variant is
  gate-flagged. **`is_uncertain`** sends the pick to review when the winner is flagged or the top two
  are within a hair.
- **UI:** the **Variants** button on the stage → ranked recipes with best/review badges → **Apply**.
  **API:** `POST /api/v1/variants`. **CLI:** `autoedit rank-variants <image|folder>` → `variant-ranking.csv`.
- **Surprise me (F26):** `"surprise": true` (and an optional `"seed"`) on `POST /api/v1/variants` renders
  six looks from the library, drawn by the seed (the same seed gives the same six; the photo's
  current look is left out), and returns `seed` and `looks`. The **Surprise me** button (Look) shows
  them; a pick sets the look by name. `autoedit run ... --look surprise --seed N` prints the six and
  runs the batch with the first; the sidecar records that look's name.

---

## 9. The interface (F49)

### Start it

- **Browser:** `pip install -e '.[ui]'`, then `autoedit ui`. It opens `http://127.0.0.1:8765/`.
- **Desktop window:** `pip install -e '.[app]'`, then `autoedit app`. It opens the same interface in a
  native window. The port is stable for a given profile so Fine-tune can reopen its library. On Linux it needs a GTK or Qt web view installed.
- **Installed app:** a release's Windows installer or Linux AppImage, or for testers the macOS `.dmg`
  (README, Install). The same window as `autoedit app`, with no terminal and no Python to install.
  Step 1 of Settings › Object selection setup puts SAM 3's packages in `~/.cache/autoedit/packages`
  (on every system, Windows too); deleting that folder removes them. The app writes its log to
  `~/.cache/autoedit/app.log`.

Light or dark follows the system. By default the photo's surround is near-black in the dark theme and mid grey in the light one (Settings › Appearance). Esc and the back
arrow (top left) go back one level. The app starts on **Projects**: open a folder or a photo there,
or edit a folder in one pass.

### Screens

Three levels: **Projects**, **Folder** and **Photo**. Every screen has the same top bar: where you are (**Projects**, the folder, this screen; in a narrow
window one back button), **Folder | Photo** (Photo returns to the one open last), the screen's own
controls, then **On this Mac** / **On this computer** (**Cloud refine on** while that setting is on;
it opens Settings), **Share**, **Tools** and the gear. Share, Tools and Folder | Photo show once a
folder is open.

#### Projects

The start screen. On the left: **Open folder…**, **Open photo…** and **Edit a folder
automatically…**, then **This computer**: whether the optional object selection model is ready
(**Selection setup** opens its steps), whether the Fine-tune editor is downloaded, and whether cloud
refine is on.

The main column has one card per folder you have opened (the last eight), newest first: pictures,
photo counts, scenes, **Open project**, **Continue with** the last photo and **Show folder**. Below
are the recent photos and **Try a sample set** (generated landscapes made locally without a
download). A photo dropped on the window opens; a browser that cannot provide a local file
path opens its own copy of it. A folder is opened with **Open folder…**.

Reopening a folder restores its editing project, including selection, individual changes and
undo/redo history. After restarting AutoEdit, a card may say it cannot read the folder: **Choose
folder again** and select the same folder to restore its saved edits. Canceling leaves the saved
project untouched.

#### Edit a folder automatically…

A sheet on **Projects**. It starts on the open folder, or on what you pick with **Choose folder**,
**Choose photo** or **Try a sample set**, and lists the originals before anything runs. Choose a
**Style**, optionally **Match a reference photo**, then **Run AI Edit & export**. The run stays on
this computer whatever Settings say; the region finder, RAW development and output settings are the
folder's. Exports go to a new `AutoEdit Exports/Automatic <date and time>` folder inside it, and
originals are never changed. For a before/after screenshot use only the finished rendition.

The sheet closes and **Folder** follows the run: progress, **Pause** and **Cancel** in the status
line, then the counts, that export folder and **Show exports**. **Original | Edited** compares, a
selected photo shows why it looks like this, **Scene › Unsure** collects the photos to check and
**Review next** the flagged ones. A photo you then open for the first time starts from the style
(and under **Auto** the shoot fit) the run used; one with edits of its own
keeps them. A run under **Simple** records no style, so its photos open with the folder's.
A photo with a saved Fine-tune stage must be exported from Photo so its manual work appears.
The exports, marks and scenes are saved with the folder. The AI counts and lines, **Show exports**
pointing at the run's folder and photos opening as the run edited them also come back after a reload
or another folder, until a new run on this folder replaces them or you close AutoEdit.
Under **Simple** or a saved Style each photo is exported on its own, so it comes out the same here,
on Photo and from `autoedit run` on that one file. Under **Auto** the folder is first evened out, as
**Edit N photos** does: each photo moves a little toward the photos like it (Settings › Batch ›
**Consistency**), so it can differ a little from the same photo edited alone.
If AutoEdit closes during an export, choose the same folder again: the sheet or the status line says
how far it got and offers **Finish it**, which edits the rest into the same folder.

#### Folder

The grid of photos (RAW+JPEG pairs count as one), each shown whole with its name under it. A tile
has a mark only for an exception or a run in progress: waiting, editing, needs review, failed. A
photo with Fine-tune work reads **Finish in Photo**. The status line along the bottom holds progress
and the result of a run. Above the grid:

- **Tick all in view** ticks every photo the filters show, on every page (not a
  JPEG opened beside its RAW, which you tick by hand); **N ticked** and **Clear**
  appear while any is ticked. A tick box shows when you point at or tab to a tile. A new folder has
  none ticked, and a saved folder with every photo ticked opens with none.
  AutoEdit tracks the RAW and the JPEG separately. Exporting one leaves the other unexported
  unless it has its own export recorded in the project.
- **All**, **Needs review**, **Failed** filter the grid. **Review next** opens the first flagged or
  failed photo and steps through them; **Review queue ×** shows all photos again.
- **Original | Edited** shows each photo or its export, once something is exported.

The panel on the right holds the folder's settings, the ticked photos or one selected photo; the
row at its top switches between them. A click on a tile selects it, a second click (or a double
click) opens it, and Esc clears the selection while the panel shows that photo. On a narrow window the panel is under the grid.

**Folder settings**:

- **Style**, **Kind of photo**, **Look**, **Strength**, **Surprise me** (six looks on one photo).
- **Changes for every photo**: a sentence, for example "darken the sky".
- **Choose a recipe…** and **Plan a mixed folder**.
- **Consistency** and **Same white balance**, as in Settings › Batch.
- **Export as** sets the folder's preset (format, size, name, subfolder). Changing it marks
  earlier exports as changed, including a companion JPEG hidden behind its RAW. When you reopen
  a folder, **Edited** and **Show export** use the file saved for that photo, including one in a
  preset subfolder. If that file is gone, an older copy found in the main export folder is
  marked as changed. A RAW and its companion JPEG never borrow each other's exports.

**N ticked** has **Set scene**, the recipes, **Edit N photos** and **Clear**.

**A selected photo** shows its status, **Open as a photo**, its scene and confidence with **Set
scene**, why it looks like this (the review reason and the run's notes), the regions found with
coverage and brightness before and after, what was looked for and not found, and the choices set
for this photo alone.

- **Edit N photos**: edits the ticked photos, or all of them when none is ticked. Progress, Pause
  and Cancel sit in the status line, which afterwards gives the counts, the time the run took and
  **Show exports**. Reloading Folder in the same tab restores the project, the latest completed
  run's counts and **Show exports** while the app still has the run. After a restart, use
  **Choose folder again** on Projects. Use **Finish it** to resume a stopped run.
  If you already exported a companion JPEG in Photo, editing its RAW in Folder keeps the JPEG's
  export and notes. The RAW takes the next free name, such as `IMG_001-2.jpg`.
  Photos that failed or need a look are listed, and one bad photo never stops the rest.
  If any photos fail, the status line shows the failure count alongside the number exported.
  If all fail, it says **No photos exported**.
  Under every style it first evens those photos out: each moves a little toward the photos
  like it (Settings › Batch › **Consistency**), so an export can differ a little from the same
  photo edited alone. If AutoEdit closes during a batch, open the same folder again: the app says how
  far it got and offers **Finish it**, which edits the rest into the same folder.
  If an image was saved before AutoEdit could write its notes, **Finish it** keeps that image
  and saves the retry under the next free name.
- **Find by what is in the photos** (above the grid): type words ("snow lake") and press Enter to filter by what is in the photos.
- The grid shows 100 photos per page. Shift-click checkboxes for a range; selections survive page
  changes. Capture-time groups appear when timestamps are available; these are time groups,
  not a claim that every frame has the same composition.
- Per-photo looks, intensity, reference choices and adjustments also apply to **Edit N photos**.
- A selected photo names the scene its export used and how Auto came to it: nothing more when the photo
  showed its own light, **a guess** (daylight, because nothing said otherwise), **from
  neighbours** (the scene of the photos taken around it), **unsure** (Auto could not tell the
  light and used the broader scene) or **set by you**. A scene that is set and not exported yet
  reads **not exported yet**. Hover a tile for the whole sentence and for whether Simple or Auto
  made the edit.
- **Scene**, above the grid, filters by the scene the exports used. **Unsure** collects the
  photos to check, and inside a scene those come first. A photo stays in its view after its
  scene is changed, until it is edited again.
- **Set scene** sets the scene of the ticked photos in the current view, on every page of it, or
  of the one selected photo, or returns them to detection. The next edit uses it. **Undo** in the status line takes the change
  back for the photos that were not changed since. Set scene is off while a batch runs.
- Open **Choose a recipe…** to apply a saved recipe to the ticked photos (**Apply to ticked photos** and
  **Plan** are off while none is ticked). Each tile shows its active
  recipe names. For a mixed folder, add recipes to the order, then select **Plan**. Review the
  counts and missing objects before choosing **Apply plan**. The first match wins. Changing
  the order and planning again replaces the earlier assignment, and an empty order clears it.
  Unmatched photos return to their pre-plan settings and keep later manual adjustments.
  **Edit N photos** runs the export.
- Set a recipe's optional scene and up to three measurement tests under **Edit name or conditions**.
  A photo's scene is the one you set by hand, if any, and Sunset, Twilight, Daylight and Overcast
  or mist count as Landscape. A recipe without conditions matches any photo, so put a general
  fallback last. Failed files and missing objects are listed in the plan. A missing target gets a
  review mark on the photo.

#### Photo

One workspace for one photo, whether you open it from a Folder tile or from Projects.
The tool rail is on the left (along the bottom on a narrow screen), the photo in the middle with
its views above it and **Say what to change** below it, the chosen tool's controls on the right,
and the filmstrip at the bottom for a folder of photos. The top bar has previous and next, **Undo**, **Redo**
and **Export…**.

**Studio** is the editing view. The **Properties** panel follows the selected tool. On a narrow
screen use **Panels** to open it and **Escape** to return to the picture. The RGB histogram
samples the displayed preview on this computer. Its caption gives the preview width. In a
split view it measures the edited side.

Choose **Compare** for a draggable before/after split, or **Focus** to hide the tools. Choose
**Studio** or press **Escape** to return to the previous view. Switching views keeps the edit.

After **Run AI Edit**, use the **Edit stack** below Properties.

- Choose a mask to see its outline and controls. Use **Brush** to add to the selection and
  **Erase** to subtract. For a mistaken selection choose **Ignore** in Regions. The stack
  offers **Restore** with the previous strokes. This affects editing only. The reveal check
  and hiding still consider the original detection.
- Choose **+ Adjust**, name it, choose the whole photo or a found mask, then move a slider.
  **Add layer** applies the offsets at the chosen strength. Select its name to change the target,
  update the values or delete the layer. Untick it to disable it while keeping its values.
  Enabled offsets share the slider limits and travel with the project into Photo and Folder exports.
  The original stays locked. Fine-tune keeps its separate editing stage.
- **History** shows this photo's changes. Use **Step back** or **Step forward** to move through
  them. **Properties** returns to the current controls.

##### Artwork on a finished photo

From **Studio**, choose **Artwork** to work on a local render. Compare the current edit
with the saved background before changing it. **Keep saved** leaves the existing background
in place. **Update background** keeps layer positions, so check them if you changed the crop.
An earlier background reopens the layers saved with that version.

Choose **Artwork…** in the Edit stack or **Export… → Export and open Artwork**.
If you already have a current export, choose **Open Artwork**. The finished AI or Fine-tune
photo becomes a locked background. The canvas shows a local preview up to 2048 pixels across
its longer edge. The zoom percentage describes its on-screen size relative to the export.
An artwork copy uses the full export dimensions. No additional AI pass is required.

- **Type** adds an editable title. Set its font, size, colour, alignment and weight in the dock.
  **Place** accepts PNG, JPEG and compatible PSD files. Drag a file onto the canvas to place it.
- **Brush** adds a stroke to the current paint layer or starts a new one. **Erase** affects
  that paint layer alone. Choose **Sample** to pick a colour from the preview. With a title
  selected it also changes that title. Foreground and background swatches are on the wide rail.
- Choose a layer to rename, hide, duplicate, delete or move it in the stack. Set opacity and
  choose Normal, Multiply, Screen, Overlay, Darken, Lighten or Difference. **Move** drags the
  selection. **Transform** resizes from a corner and rotates from the round handle. Shift snaps
  rotation to 15° increments. **Apply** records one change. **Cancel** leaves the layer as it was.
- **Find layer or group** searches layer names, layer types and folder names, including hidden
  layers and folded groups. The number beside the field shows layers used out of 24, then the
  match count as you type. Press Enter for the first match or use ↑ and ↓ to choose another.
  Selecting a match opens its group and returns focus to the canvas. Hidden layers stay hidden.
- Tick layer rows to **Link**, **Unlink**, **Lock** or **Unlock** them together. Dragging or
  nudging a linked layer moves the other unlocked members by the same distance. If one would
  go beyond the document's position range, make a smaller move or unlink it first.
- To move a title and subtitle together, select one and Shift-click the other. Name the group
  and choose **Create group**. The folder button also lets you pick the top and bottom layers.
  Everything between them stays in its original order. Select the group and choose **Nest in
  new folder** to add a parent. **Remove parent folder** keeps its child groups.
- Select the folder row to move, transform, duplicate, reorder or delete all its layers.
  Transform uses the centre of the visible bounds and moves the hidden layers too. The arrow
  folds the list. The folder eye hides the contents and remembers each layer's visibility.
  **Ungroup** on a hidden folder leaves all of its layers hidden.
- Select a layer inside a folder to edit it or add another layer above it in the same folder.
  With the folder selected, a new layer goes above the folder. Placed PSDs always go outside
  the current folder. Undo reverses a group edit in one step.
- Drag a name to a line to reorder layers. Drop a layer on a highlighted folder to move it
  inside. You can also use the **Group** field in the layer properties. Choose **No group**
  to take a layer out. An empty folder disappears.
- **Save** keeps live text, brush strokes and placed images in the local profile. Reopen Artwork
  with the same export path and file contents to resume. Replacing that export starts a separate
  document. Keep your base file if you plan to return to the layers.
- **Export copy** writes a new file under **Artwork** beside the export. PNG combines visible
  pixels. PSD keeps groups and hidden layers and turns each title into a raster layer. Both use 8-bit
  sRGB. The selection outline and handles stay out of the file. Save separately to edit text later.

Artwork supports up to 24 layers on a background of up to 50 megapixels and 16,384 pixels per
side. A saved document can contain up to 64 MiB including encoded images. Each copy of a placed
image counts at its original resolution towards a combined 100 MP. To fit more, place smaller
source files. Scaling a placed layer leaves its original intact.

Export has a separate 100 MP limit for the combined layer rectangles inside the canvas,
including effect margins and hidden layers. Resize or remove layers to reduce this total.
An export error leaves your edits open. You can still **Save** the editable document.

PSD placement accepts files up to 192 MiB and reads 8-bit RGB v1 pixel layers
using raw or RLE compression. Use up to two levels of Pass Through groups at 100% opacity.
When a folder contains both loose layers and groups, AutoEdit puts each adjacent set of
loose layers in its own subgroup, preserving their order. Convert effects, masks, type and
smart objects to ordinary pixel layers before placing. A placed PSD includes its background.
Use sRGB inputs for predictable colour. Very large layers may exceed the device's canvas limits.

| In Artwork | Action |
|---|---|
| V, T, P | Move, add type, place a file |
| B, E, [ and ] | Brush, erase, change brush size |
| Shift + [ or ] | Change paint or mask brush hardness by ten percentage points |
| Ctrl/Cmd + Alt/Option + G | Clip to the layer below or release clipping |
| I, Alt + click with Brush | Sample a colour |
| D, X | Reset to black and white, swap colours |
| H, Space + drag | Hand, temporarily pan |
| Ctrl/Cmd + click | Pick the top visible layer under a pixel |
| Ctrl/Cmd + T, Enter, Escape | Transform, apply, cancel |
| Arrows, Shift + arrows | Nudge 1 or 10 pixels |
| Ctrl/Cmd + J, Ctrl/Cmd + Shift + N, Delete | Duplicate, add a paint layer, delete |
| Ctrl/Cmd + F | Find a layer from the canvas. Press Esc to cancel the search |
| Ctrl/Cmd + G, Ctrl/Cmd + Shift + G | Group adjacent layers, ungroup |
| Alt/Option + [ or ] | Select the row below or above, skipping folded layers |
| Alt/Option + comma or period | Select the bottom or top row |
| Ctrl/Cmd + [ or ] | Lower or raise a layer or group |
| Ctrl/Cmd + Shift + [ or ] | Send to back or front within the current group or stack |
| Ctrl/Cmd + 0, 1, + or − | Fit, 100%, zoom in or out |
| Z | Switch between Fit and 100% |
| Ctrl/Cmd + H | Toggle selection edges |
| Ctrl/Cmd + Z, Ctrl/Cmd + Shift + Z | Undo or redo |
| Ctrl/Cmd + S, Ctrl/Cmd + Shift + S | Save artwork or export a copy |

Press **?** in Artwork for these keys. A browser or operating system may reserve shortcuts.
Use the matching buttons in that case. Escape moves focus out of a text field. From the canvas,
Escape returns to Photo after checking for unsaved changes.

##### Photo controls

A photo with an edit of its own, one marked for review or as failed, and every photo in the review
queue opens on its edit; the status line gives the reason. Another photo opens on its original with
**Run AI Edit**. A photo with Fine-tune work opens on **Fine-tune**. With cloud refine on, no photo renders on
arrival: **Run AI Edit** does, so browsing sends nothing, and Regions, Light, Crop, Looks, Explain and
Ask Gemini wait for it.

On a narrow screen **More** opens the photo actions, including comparison views, zoom
and **Review and versions**. **Panels** opens the inspector. Press **Ctrl/Cmd + K** to
search commands in either shortcut preset.

Press **?** outside a text field or choose **Settings → Keyboard shortcuts…** to switch
presets. **AutoEdit** keeps the original keys. **Photoshop-style** applies in this browser or
desktop profile. It leaves Fine-tune's embedded editor with its own keys. Search by action or
key. In **Customize tool keys**, assign one letter per tool and choose **Apply keys**.
You can swap two letters together. M is reserved for Mark. **Reset tool keys** restores
the letters in this table. The choice stays in this profile.

| Photoshop-style keys | Action |
|---|---|
| Ctrl/Cmd + O, Ctrl/Cmd + Shift + O | Open a photo, open a folder |
| Ctrl/Cmd + S, Ctrl/Cmd + Shift + S | Save the project, open the Export sheet |
| F, Escape | Toggle Focus, leave the inspection view or close an open panel |
| Ctrl/Cmd + Shift + N | New adjustment layer. Use **+ Adjust** if the browser reserves the keys |
| Ctrl/Cmd + Shift + R | Open Select and mask |
| F7 | Show or hide the edit stack |
| Z, Ctrl/Cmd + 0, Ctrl/Cmd + 1 | Toggle zoom, fit the view, show the preview at 100% |
| Ctrl/Cmd + plus or minus | Zoom in or out around the visible centre |
| H, Space + drag | Pan at the current zoom, temporarily pan with the zoomed photo focused |
| Backslash, Q | Toggle the original, toggle the masks |
| C, W | Draw a crop, select a region in the photo |
| B, E | Add to or subtract from a selected mask |
| X, Ctrl/Cmd + D | Switch between Brush and Erase, deselect without removing edits |
| [ and ] | Shrink or enlarge the active brush |
| Ctrl/Cmd + Z, Ctrl/Cmd + Shift + Z | Undo, redo |

Use **Run AI Edit** to start editing an original. Choosing a preset leaves the current edit alone.

**Regions → Select and mask** works on the original frame. Choose a numbered object
or draw a selection. **Edge check** outlines it in cyan. Amber marks spots where the
brightness changes no more than a typical step between adjacent preview pixels. A
low-contrast edge can still be correct. **Apply masks** makes one undoable change.

| With the selection canvas focused | Action |
|---|---|
| W, B, E | Pick, brush to add, brush to subtract |
| M, Shift + M | Rectangle, ellipse |
| L, Shift + L | Freehand, polygon |
| X, Q, [ and ] | Switch add and subtract, toggle mask view, resize the brush |
| Arrow keys, Space, Enter | Move, mark a point, finish a shape |
| Ctrl/Cmd + Shift + I, Ctrl/Cmd + Z, Ctrl/Cmd + Enter | Invert, undo a stroke, apply masks |

**Review and versions → Measure** compares this photo with an optional reference.
Read each row from this source to the reference. Edit comparisons are labelled separately.
Fine detail includes texture in the preview. Estimated noise uses smooth areas at the
original size and reports luminance variation in levels on a 0–255 scale. Compression
and repeated patterns can affect the estimate. These readings do not change edits.

- A quick preview arrives first, followed by a sharp one (up to 2560 pixels). Above the photo choose
  **Edited**, **Before / after** (drag across the image or use the divider's arrow keys; Home and
  End show the full after and before images) or **Original**. Hold the photo or hold **B** with the AutoEdit preset to see
  the original for a moment. **Masks** shows the regions that were found. **100%** shows one preview
  pixel per screen pixel; drag to pan. **Full resolution…** renders matching original and edited
  crops at native resolution, with framing and finishing; export resizing and lossy encoding are
  excluded.
- Previews and export follow Settings, however the photo was opened. Cloud refine is on when **Edit
  method** is LLM and **Allow cloud refine** is ticked; with either missing, Photo and **Edit N
  photos** in Folder use this computer's rules, also when the server's environment would allow the
  cloud. Turned on while a photo is open, it waits for **Run AI Edit**, and until then Export runs on
  this computer too, like the preview. What then sends:
  - **Run AI Edit** and each later change: one cloud render.
  - Opening **Explain**, or clicking a step in the edit strip: one more call, kept until the edit
    changes.
  - On a cropped or rotated photo, the first uncropped view (Mark, the grey picker, picking in
    Regions, Crop): one more call. Going back and forth after that sends nothing. A photo with no
    crop or rotation sends nothing for a change of view.
  - A typed sentence that the built-in word list cannot read goes, as text, to the cloud sentence
    reader, unless **Let cloud refine read instructions** is unticked or **Understand free text on
    this computer** is set to local.
  - **Export…** asks for a fresh cloud decision once **Run AI Edit** has run, so the file may
    differ from the preview. To use **Copy to similar…** from a cloud export, clear **Match
    exposure to this photo** and choose locally exported recipients. Matching exposure would
    require another cloud decision on the source.

  **Looks** pictures, **Try it yourself**, **Full resolution…** and Fine-tune use this computer's
  rules. A photo with an applied Gemini suggestion stays local.
- **AI Edit** has **Style**, **Auto strength** or **Look strength**, **Scene** and **Run AI Edit**,
  then **Look** (**All looks…** opens Looks), **Your changes**, **Copy to similar…**,
  **Save as recipe…**, the share check, the saved note and **Open the saved copy**.
- **Your changes** lists your sentences and marks. Under a sentence: what was found, the control and
  value it became and anything held back, or "not found · not applied". A sentence or mark can be
  removed. For a recipe or suggested entry, switch it off, adjust its **Amount**, or remove it. Manual sliders keep
  their own values. For example, +0.4 EV at 50% adds +0.2 EV to the exposure slider. The panel
  reports a limited total or a missing object. Undo restores the previous settings.
- **Copy to similar…**: after exporting, choose recipient photos and the tone, color, white-balance or
  detail adjustments to copy. Exposure matching is optional. Other categories and the recipients'
  marks are kept. The source must be exported again after further changes before it can be copied.
- **Regions**: **Find an object** requests a named concept such as "jacket"; **Choose in photo**
  picks one on the picture. The list has each found region with its colour and coverage.
  Expand a **no mask** row to see why a search failed. The real finder reports its score and
  area limits before overlaps are resolved. The pin coverage describes the final selection.
  **Try another name** selects the search text for replacement. **Find** reuses a known result.
  **Draw oval** lets you mark the area yourself. The selected region stays lit and outlined while the rest of the frame dims, and each found region has a pin on
  the photo. If the centre falls in a gap between objects, the pin moves onto one of them.
  **Show all** (the same as **Masks**) outlines every region. **Mask only** shows the
  selection alone. For the selected region you see its brightness before and after, what AutoEdit
  did there, your own sentences about it and the same seven controls as the whole photo. **Add to
  selection** and **Subtract** correct it on the uncropped source frame, with each stroke undoable.
  A found region is never widened by guesswork. Stub selections are approximate demonstrations;
  **Set up object selection** opens the setup in Settings.
- **Light** has saved exposure, contrast, highlights, shadows, temperature, tint and color controls.
  Zero means AutoEdit's automatic baseline; values add an adjustment to it. Limits and safety checks
  still apply. **Pick something grey**: click a neutral spot to set the white balance exactly.
  **Reset photo** returns to the folder's settings. **What AutoEdit set** lists the whole-photo
  values of the edit on screen, your own whole-photo changes included.
- **Crop** offers aspect ratios, a movable crop and manual angle. Rotation trims unsupported edges
  instead of filling them. Preview, export and batch use the same framing. Fine-tune has its own
  crop, for that stage only.
- **Looks** keeps three things in three tabs (the arrow keys move between them):
  - **Looks**, a finishing treatment over the edit: six pictures of looks on your photo at a time
    (**Previous looks**, **More looks**), where a click applies one and **Undo** takes it back.
    **Surprise me** fills the grid with six picked by a seed it shows. **Use for all N photos in …**
    makes this look the folder's. Under **For every photo in this folder** are Settings' **Intent**,
    palette, grain and LUT rows. **Look files** is the list from **Tools › Looks**.
  - **Styles**, how AutoEdit decides each edit: Simple, Auto and your saved Styles, the strength,
    **Match a reference** (the reference and matching strength; references outside the opened folder
    may need choosing again after a restart) and **Your style**. A Style is saved in
    **Tools › Your style**.
  - **Recipes**, your saved settings: **Save current settings** captures the look, strength and
    effective whole-photo and named-object adjustments, including enabled entries at their current
    amounts. Each destination finds its own objects. Export and import transfer the recipe name and
    settings as JSON. Look and strength are photo settings; the new entry under **Your changes**
    controls the recipe's adjustment amounts. Reapplying the same recipe replaces its entry.
    **Recipe order** and **Plan** for a mixed folder are in Folder.
- **Fine-tune** opens LightCraft, a separate open-source editor, in a bay with a dashed edge: tone
  curve, mixer, color wheels, masks, spot tools and its own crop (the crop in Fine-tune; the Crop
  tool is separate). It keeps its own panels and colours, its brushes and spot tools need a mouse or
  trackpad, and AutoEdit's safety checks do not cover this stage. While it opens, the panel lists this
  photo's stages (Original, AutoEdit, Fine-tune) and the bay lists these limits; once open it takes
  the work area. **Done, back to AutoEdit**, or any other tool, saves and leaves. Entered while an edit is showing, it starts from that
  edit; entered on a fresh photo, you develop the original by hand. Fine-tune and its export start
  from the edit this computer's rules make: the screen says so when a preview used cloud refine or a
  sentence only a model understood. The first visit offers a verified download of the pinned web
  editor (about 75 MB). Later use works offline. **Inspect at 100%** opens the original at full
  resolution with the current edits, to check an eyelash, a mask boundary or shadow noise.
- **Explain** lists **AutoEdit · N steps**, the steps this run recorded, each with its size (none,
  slight, small, medium, large or not measured). The chosen step says what it does, its tools and
  values, how far it moved the picture (levels of 255), where it acted (the photo outlines those
  regions) and what was **Held back**. **Compare with the step before** splits the photo between the
  two. **Yours · N** lists your sentences and marks, recipe and suggested entries, slider values and
  Fine-tune work. With **Save photo ratings for training** on in Settings, **Good** and **Not good**
  are here, with tags such as "Too dark" or "Halos".
- **Try it yourself** in Explain: started from a step, it has that step's controls with **Apply
  practice edit** (saves it; Undo reverts) and **Discard practice**. Started on its own, it has free
  sliders with **Compare with AutoEdit**; those are never saved.
- **The edit strip** under the **Say what to change** box has one bar per recorded step, taller for
  a bigger change (choose one to open it in Explain), **Yours · N** (opens AI Edit), **Fine-tune**
  when the photo has such work, whether the export is current, and for a photo dropped into a
  browser **Link original**.
- **Ask Gemini** returns up to six named adjustments, and sends a small preview only after explicit
  permission: **Ask for suggestions** is off until the box is ticked and there is a key. Tick the ones
  you want and choose **Apply selected**. They appear under **Your changes**.
- **Generate a new version**, below it, asks Gemini's image model for a new picture of your edit from a
  prompt you write, then carries that change onto the full-size photo on this computer. Compare **Your
  edit**, **Gemini's picture** and **Full-size transfer** on the stage, then save a copy beside your
  exports; nothing is overwritten. Each request is paid on your key, needs its own tick, and sends one
  copy of at most 2560 pixels without metadata. At most 10 requests an app session. **Update the
  transfer** runs locally and sends nothing. When the transfer refuses a picture that no longer matches
  the photo, Gemini's own picture is kept. Needs OpenCV; the installers do not carry it yet.
  If the photo changes before you apply a suggestion, request a fresh one. The accepted changes
  render locally after reopening.
- **Say what to change** in the box under the photo ("warm the grass a little"), once the edit is
  showing. An amount can be a number: "brighten the sky by 20 %", "darken the water by half a stop",
  "warm the grass by 15 %". A percent changes the light for brightness (20 % brighter is +0.26 stop)
  and the tool's own scale for the others; a stop changes brightness only. A number obeys the same
  ceilings as a word: at most 0.75 stop on one thing, so "+1 stop" gives +0.75 and says it was held
  back. A side picks one of several things: "warm the left tree", "the boat on the right", "the
  upper lake"; this needs SAM 3. Each sentence appears under **Your changes** and can be removed.
- **Mark** (or M): drag an oval, then say what changes there ("make this guy more purple"). A
  sentence that names a thing edits that thing inside the oval; any other sentence edits the oval as
  an area. If the thing is not found, nothing is applied and the chip says so. Without SAM 3 every
  mark is an area.
- **Export…** opens a sheet that says what will be exported, **Export as** (the folder's preset),
  where it goes and whether the last export is current. Its **Export** button writes the file.
  With the AutoEdit preset, Ctrl/Cmd + S exports at once. The full-size result goes into AutoEdit Exports: through Fine-tune when the photo
  has Fine-tune work (the sidecar records changed controls, masks and retouched spots), else the edit
  that is showing. **Show export** reveals the file. `autoedit run`,
  `autoedit adjust` and folder runs direct photos with Fine-tune work here for export.
- **Open photo** accepts a Canon CR2 directly. AutoEdit develops RAW files at preview size for
  interaction and again at full resolution for export. Your RAW stays on disk. If a browser copy is
  cleared, pick the same original and the saved Fine-tune stage is restored.
- The filmstrip and arrow keys move through nearby photos; in the review queue they follow the queue.

**AI Edit → Style** offers **Simple**, **Auto** and each Style you saved from your finished photos
(8b2a). It shows the photo's own style, or the folder's when the photo has none and the folder's is
one of those. **Run AI Edit** keeps a photo following its folder's style until you pick another for
it. Once the edit shows, **Style** and **Scene** apply directly. The panel shows the detected scene
and whether Auto used Simple. Change **Scene** to correct it, choose **Detect automatically** to
retry detection, or choose **Undo** to restore the previous edit. **Scene** is there under every
style, and a scene you set goes with the preview and the export alike. Only Auto uses the finer
scenes. The other styles tell people, landscape and other photos apart.
Auto strength runs from 0% (Simple) through 100% (the scene goal) to 150%. Unreleased scenes use
Simple at every strength. **Edit a folder automatically…** and **Folder settings** use the same local styles for a whole folder.

For a private evaluation of provisional goals, use
`autoedit run ./photos ./style-preview --style auto --auto-unreleased`. Add `--scene sunset`
to test a known scene. The ordinary editor uses released goals only.

#### Tools
One form per tool, then the result in place with "Open the result folder".

| Tool | What it does |
|---|---|
| Pick keepers | The sharpest well-exposed frame of each burst |
| Merge frames | Brackets, repeats, focus series, trails |
| Choose a subset | Copy a varied or best-scored set for review |
| Looks | Save, delete, import, export, card, LUT |
| Your style | Changes you keep making, offered as a look; a Style saved from your finished photos |
| Calibrate | Find your look from pairs you vote on |
| Training | Datasets, scorer, recipe model (advanced) |

#### Settings
A sheet over any screen, drawn from the settings schema (`autoedit settings --json`). Groups:
Region finder and model, RAW, Quality, Look extras (grain, LUT), Output (format, metadata,
workers, export presets and watermark), Privacy, Profile, Advanced, About. Appearance sets the
**Photo surround** (Theme, Mid grey or Dark; Theme is near-black in the dark theme and mid grey in
the light one). Turn on **Show setting descriptions** for help with individual controls; the choice
is remembered. The accent colour (amber in the dark theme, blue in the light one) marks what you
set, your changes and the main action. A photo's status has its own shape as well as a colour,
and each region mask has its own colour.
**Object selection setup** holds the region finder and the three steps to SAM 3 (packages,
licence, model). The readiness card on Projects names the next step.
Defaults are the ones the command line uses.
Advanced groups are collapsed until needed. The Gemini key and cloud consent are held only
for the current page session, or the server can read `GEMINI_API_KEY`. Each explicit request
sends a stripped thumbnail no larger than 512 pixels and numeric editing context. Full-resolution
photos, local paths, project data and source metadata are excluded. Missing keys, invalid
responses, timeouts and session budget limits leave the current local edit intact.

**Generate a new version** is stricter about the key and looser about size. It uses only the key typed
into the field, never `GEMINI_API_KEY`. It sends one JPEG of at most 2560 pixels on its longest side,
with no EXIF, GPS or other metadata, and the prompt. A request is sent once and never retried.

#### Share sheet
After a run: **Check before sharing** (findings per photo, such as location or a serial number
left in), **Create edit declaration** (what was changed, with hashes), **Write keyword files (.xmp)**,
**Show exports in Finder** (Explorer on Windows), and **Make gallery**.

## 10. CLI reference

```
autoedit run <in> <out> [--style … --prompt … --palette … --intensity … --reference IMG
                         --decider rules|llm|learned --recipe-model m.json
                         --backend stub|sam3|auto --format jpeg|tiff|webp|png --resume --dry-run
                         --metadata keep|shareable|none --edit "…" --export PRESET
                         --long-edge PX --name PATTERN --subdir DIR --workers N --threads N
                         --consistency brightness|bursts --profile DIR
                         --highlight-hold --denoise --levels
                         --no-consistent --no-compose --no-vignette --no-sharpen …]
autoedit adjust <photo|sidecar> [--set sky.exposure=-0.3 --edit "…" --reset --source IMG --mark X0,Y0,X1,Y1 --mark-kind auto|area --explain]
autoedit ui [--host --port --no-open]                 # the interface in the browser
autoedit app                                          # the same interface in a desktop window ([app] extra)

# workflow
autoedit curate <in> <out> --mode diverse|best|aesthetic --count N [--aesthetic-model m.json]
autoedit dataset validate <originals> <targets> [--recursive]
autoedit dataset build    <originals> <targets> <out> [--recursive --no-validate --approve-all]
autoedit rank-variants <image|folder> [--out csv --aesthetic-model m.json]

# training
autoedit train-aesthetic <labels.csv> <images> <model.json>
autoedit train-recipe    <dataset> <model.json>

# personal setup
autoedit looks list | save NAME [--from BASE --set FIELD=VALUE] | delete NAME
autoedit calibrate <photos> --out DIR | --continue DIR [--finish]
autoedit style save NAME <originals> <finished> | delete NAME
autoedit models status | install | download | remove

# info
autoedit doctor | presets | styles | exports | settings [--json]
```

---

## 11. Web API reference

Every route below also lives under `/api/v1` (for example `/api/v1/preview`); the plain `/api/v1/…`
paths still work. Every failure answers with one error shape, `{"error": "…", "code": "…"}`.
Also available: `GET /api/v1/version`, `GET /api/v1/settings/schema` (the data behind
`autoedit settings`) and `GET /api/v1/jobs/{id}/events`, a server-sent event stream for a job. The
route list is pinned by `tests/snapshots/api_v1.json`.

| Endpoint | Purpose |
|---|---|
| `GET /api/v1/styles`, `/api/v1/presets` | List styles / concept presets. |
| `GET /api/v1/list?dir=`, `/api/v1/groups?dir=` | Flat list / RAW+JPEG-paired groups. |
| `GET /api/v1/thumb?path=&px=` | Fast thumbnail (px clamped). `POST /api/v1/pick?kind=` native picker. |
| `POST /api/v1/preview` | Proxy before/after (lossless WebP), actual object masks + decision sidecar. |
| `POST /api/v1/detail` | Local full-resolution render, matched native crops and true dimensions. |
| `POST /api/v1/assist` | Explicit opt-in Gemini proposal; does not apply or save adjustments. |
| `POST /api/v1/tools/generate`, `generate_transfer`, `generate_save`, `generate_status` | A new version from Gemini's image model and its local full-size transfer (F152), as polled tool jobs. |
| `GET /api/v1/generate/{run}/{kind}` | One picture of a run (`source`, `generated`, `transferred`); kept for the app session only. |
| `GET /api/v1/editor/status`, `POST /api/v1/editor/install` | Check or install the pinned local LightCraft release. |
| `GET /api/v1/editor/original?path=`, `POST /api/v1/editor/native` | Open a picker-approved original or launch the installed desktop editor. |
| `GET /api/v1/local-styles` | Locally available photographic styles. |
| `POST /api/v1/editor/import`, `POST …/drop`, `POST …/working` | Open an approved source, import a browser drop or render the local AI stage. |
| `GET /api/v1/editor/manual`, `POST …/manual`, `POST …/export` | Restore or save versioned develop settings and export a full-size manual render. |
| `POST /api/v1/editor/assist` | Request whole-photo changes for a rendered LightCraft preview with explicit Gemini consent. |
| `GET /api/v1/edit-presets`, `POST /api/v1/edit-presets`, `DELETE …/{id}` | Local portable creative presets; separate from concept presets. |
| `POST /api/v1/jobs`, `GET /api/v1/jobs/{id}`, `POST …/control` | Background edit batch + live progress. Each item names its `scene`, how it was reached (`scene_how`) and, under Auto, whether Simple made the edit (`auto_simple`). |
| `POST /api/v1/curate/jobs`, `GET …/{id}` | Culling job (M1). |
| `POST /api/v1/review/labels` | Save review labels (M2). |
| `POST /api/v1/datasets/validate`, `/api/v1/datasets/build` | Dataset builder (M3). |
| `POST /api/v1/aesthetic/train`, `GET …/jobs/{id}`, `POST /api/v1/aesthetic/score` | Critic (M4). |
| `POST /api/v1/variants` | Variant engine (M7). |

---

## 12. Config files (`src/autoedit/configs/`)

| File | Role |
|---|---|
| `rules.toml` | Per-`[scene.region]` op = expression (sandboxed AST). The rule baseline + `[guard]` (guarded ops, chroma cap) + `[banding]` + optional `[quality_gate]`. |
| `looks.toml` | Magnitude profiles (contrast_mul, curve_mul, exposure_mul, vibrance_add, saturation_add, curve/grade finishing), `grain`, `dehaze_add` and black and white (`bw` and six colour weights). Packaged: natural, editorial, punchy, warm_film, dramatic, and bw_classic, bw_red_filter, bw_soft, film_warm, film_cool, film_faded, cross_process, instant. |
| `styles.toml` | User-facing styles = look + concepts + brief. |
| `palettes.toml` | OKLab regional palettes (shadow/mid/highlight hue+chroma, neutral protection). |
| `intents.toml` | Free-text look vocabulary → bounded nudges. |
| `concepts.toml` | Per-concept priority, gating, feather, guards, region policies. |
| `compose.toml` | Compositional moves (vignette, sky graduate). |
| `defaults.toml` | Default run config, including `[output] metadata` (which camera data an export keeps). |
| `instructions.toml` | The words `--edit` understands: verbs, amount words, a limit per op. |
| `exports.toml` | Export presets (`full`, `web`, `social`, `archive`, `webp`). |
| `calibrate.toml` | Dimensions and step sizes of `autoedit calibrate`. |
| `settings.toml` | Description of every run setting (`autoedit settings`). |

Your own differences can live in a **profile** folder (`--profile DIR`, `AUTOEDIT_PROFILE`, or
`~/.config/autoedit`): TOML files with only the keys you change, merged over these files.
`rules.toml` also holds opt-in rule sets (`[opt_in.NAME…]`) that apply only when the run setting
`NAME` is on.

---

## 13. Privacy & safety summary

- Runs fully on-device with the default settings; full-resolution pixels never leave the machine.
  The largest thing that can leave is the copy of at most 2560 pixels that **Generate a new version**
  sends, on its own tick for each request.
- Nothing reaches the network by itself. The paths, each behind a click or a consent: the **LLM
  decider** (off by default, explicit consent + a BYO API key, only a thumbnail + stats, degrades to
  rules otherwise), Gemini suggestions (the same consent), the editor's download, and the selection
  setup (the Python package index for the packages, Hugging Face for the model).
- Culling and dataset building are **copy-only**; identity edits are strict no-ops.
- Edited files keep the source photo's camera data (capture time, camera, lens, exposure, artist,
  copyright) and get an sRGB colour profile. GPS location and the serial numbers of the camera and
  the lens are removed by default; choose with `--metadata keep|shareable|none` (`[output] metadata`
  in `defaults.toml`). `keep` keeps both, `none` writes no camera data at all. An owner name set in
  the camera stays under `shareable`, like the artist and the copyright.
- All learned models predict **bounded sliders only** and pass through the same oversaturation /
  banding / skin-guard / clipping gates as rule-based edits.

---

## 14. Testing

Runnable both as `PYTHONPATH=src python3 tests/run_all.py` (no pytest needed) and pytest-collectable —
**1,375 tests** across 141 files, currently green (run `PYTHONPATH=src python3 tests/run_all.py`; name test files after it to run a part). A test whose optional library is missing prints SKIP: four do on an interpreter without `tifffile`. Coverage: each edit op's math, identity no-op, real
dehaze, OKLab palette (direction / neutral protection / gamut / auto-grade restraint), banding
detector + dither + sidecar consistency, segmentation cache, RAW+JPEG grouping, EXIF orientation
(all 8 values), decode robustness (grayscale/RGBA/CMYK/16-bit), the `veil` atmospheric-haze
estimate vs the legacy dark-channel stat, sky-excluded foreground tone, region-aware auto-WB
(cast measurement + warmth-preserving correction), percentile-driven rule goldens, intent parsing,
batch consistency (+ toggle), culling, review labels (+ crash recovery), dataset pairing
(+ burst safety) + preservation, aesthetic critic, region reference matching (+ policy
re-enforcement), recipe train/predict + learned fallback, LLM merge clamping, variant scoring,
atomic emit + collision de-dup, security/trust boundary, and the blind-test A/B harness
(traversal / symlink / DNS-rebinding / secret-leak), config hardening, and the web service.

For visual evaluation, `scripts/blindtest.py --methods baseline,camera,autoedit --stratify 8`
selects eight images from each source-brightness third and shuffles three versions per photo.
The gallery uses the configured JPEG quality (95 by default; override with `--quality`), writes
`run.json` with public config, config/source hashes and actual backend details, and keeps pipeline
sidecars beside their image slots. `metrics.csv` measures every version over the whole frame for
comparison; sidecars retain SAM-aware foreground/region stats and RGB review decisions. A gallery
render at 1600px is a visual comparison, not proof of full-resolution batch/export behavior.

**Definition of done** per change: `tests/run_all.py` green; a stub corpus run
(`autoedit run ./test-corpus ./out --backend stub`) completes with sidecars + manifest; configs/docs
updated if behavior changed.

---

## 15. From the command line

The interface covers the everyday loop. These commands do the same work, and a few things more, from a
terminal. `autoedit <command> --help` lists every option.

- **Say what you want in words:** `autoedit run ./photos ./out --edit "brighten the jacket, darken the sky slightly"`.
  Any thing the segmenter can find may be named. An amount may be a number ("by 20 %", "by half a
  stop") and a side picks one of several things ("the left tree", with SAM 3). The sidecar says for
  each instruction how it was read and whether it was applied, clamped or not found.
- **Fix one photo after the batch:** `autoedit adjust ./out/photo.jpg --set sky.exposure=-0.3` or
  `--edit "warm the grass a little"`. It renders that photo again from its sidecar; `--reset` drops
  your adjustments.
- **Make a big batch faster:** `--workers 4` renders several photos at once; `--threads` sets the
  threads inside one render. Masks are kept on disk in `<out>/.autoedit-masks`, so a re-run or an
  adjustment does not segment again (`--no-mask-cache` turns this off).
- **Export for a purpose:** `--export web` (also `full`, `social`, `archive`, `webp`) sets format,
  size, name and subfolder in one word; `autoedit exports` lists them. `--long-edge`, `--name` (fields
  `{stem}`, `{style}`, `{n}` only) and `--subdir` set them one by one. A run refuses to write an export
  over its own source photo.
- **Even out a burst:** `--consistency bursts` nudges frames of one framing toward the same exposure
  and white balance (section 3).
- **Keep your own settings and looks:** `autoedit looks save warm --from natural --set vibrance_add=6`
  stores a look in your profile folder; `--profile DIR` or `AUTOEDIT_PROFILE` picks the folder.
  `autoedit looks list` shows where each look comes from.
- **Teach it your taste:** `autoedit calibrate ./photos --out ./calib` renders blind pairs; vote on the
  page, then `autoedit calibrate --continue ./calib` for the next round. The result is saved as a look.
- **Manage the SAM 3 weights:** `autoedit models status`, `download` and `remove`. Nothing is
  downloaded unless you run `download`. `status` also lists the setup steps that are missing. The
  app has the same steps under Settings › Object selection setup.
- **See every setting:** `autoedit settings` prints each run setting with its type, default and
  range; `--json` gives the schema.
- **Try the three quality options:** `--highlight-hold`, `--denoise` and `--levels`. All are off by
  default and each changes how a photo looks.

---

## 16. File map

```
src/autoedit/
  pipeline.py            # 8-stage orchestrator          contract.py  # RunConfig + all models
  batch.py               # folder batch + consistency    cli.py       # command-line interface
  imageio.py             # decode/encode, RAW/16-bit/ICC/EXIF, dither, OKLab helpers
  stats.py scene.py rules.py looks.py styles.py concepts.py compose.py   # measure + decide (data)
  intent.py palette.py   # free-text intent + OKLab palette model
  policies.py consistency.py notes.py emit.py paths.py
  instructions.py adjust.py      # --edit parsing; per-photo re-render (autoedit adjust)
  exports.py calibrate.py models.py settings_schema.py   # presets · taste calibration · SAM 3 weights · settings schema
  # ── workflow + learning ──
  curate.py              # culling (diverse/best/aesthetic), contact sheet
  review.py              # review labels (vocab, append-only CSV/JSON, summary)
  dataset.py             # pairing + preservation validation + copy-only workspace
  aesthetic.py critic.py # aesthetic scorer + reusable critic (train/score/review-priority)
  recipe.py              # learned recipe predictor (stats → settings)
  variants.py            # variant specs + scoring + pick
  segment/               # base · stub · sam3 · cache (per-concept + disk) · resolve
  decide/                # base · rules_decider · llm_decider · learned_decider · make_decider
  edit/                  # ops · apply · par (row-strip threads) · filters · oklab · palette · gates · banding · reference · mask
  web/
    app.py               # FastAPI routes + trust boundary + origin guard
    service.py           # framework-agnostic logic (preview, curate, dataset, aesthetic, variants)
    jobs.py curate_jobs.py aesthetic_jobs.py   # background jobs
    static/app/          # the interface: index.html, app.css, tools.css and seven ES modules
    tools_jobs.py        # POST /api/v1/tools/{name}: the CLI-only tools as jobs
    desktop.py           # autoedit app: the interface in a pywebview window
  configs/               # rules looks styles palettes intents concepts compose defaults
                         # instructions exports calibrate settings .toml
```
