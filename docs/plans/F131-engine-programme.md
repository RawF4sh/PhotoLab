# F131. The engine programme: measure what ships, then close the gaps the numbers name

Status: spec (2026-12-14). Size L. Nothing is built. Fourteen sub-features, F131 to F144, in build
order, with one ticket per task in [F131-tickets/](F131-tickets/), 01 to 58. Plan entry:
[FEATURE_PLAN.md](../FEATURE_PLAN.md). Written for an unattended run
([UNATTENDED_RUN.md](../UNATTENDED_RUN.md)); the tiers are those of
[AGENT_ROUTING.md](../AGENT_ROUTING.md), and the words those of [GLOSSARY.md](../../GLOSSARY.md).

This programme is about the engine, the part that decides and renders an edit
(`decode → segment → resolve → stats → scene → decide → apply → emit`, `pipeline.py`). It changes
nothing in the app's interface.

## Why

From F78 to F130 the work was the interface. The engine's open items are spread over twenty specs
and two ledgers, each with its own numbers on its own photos, and most rows of "Where the engine
stands" in the plan describe 2026-11-10. The owner has no new photos. So the programme starts by
measuring the engine as it is, on the photos on disk, with the tools that exist, and pins today's
renders. Every later sub-feature names the baseline number it must move and the numbers it must
not worsen.

## What the code and the records say today

Re-checked against the code on 2026-12-14. A number is given with the place it is recorded. Where
none is recorded the row says which ticket measures it.

| | Finding | Recorded number | Measured by |
|---|---|---|---|
| G1 | **What ships is not what the gate measures.** `autoedit run` and the app call `Pipeline.process_one` (`batch.py`, `web/service.py`, `web/jobs.py`). The tone gate's `--render` goes through `quality_runner.render_safe`, which blends a failing edit back toward the source until `quality.assess_pixels` passes. Inside the pipeline `assess_pixels` runs for Auto only (`check_auto` in `process_one`). Under Simple a photo that fails it is exported as it is; the review mark comes from `gates.assess`, which reads statistics of the analysis picture | The safe render pulled back 12 of the 110 Dolomites RAW files (F8). On the code of 2026-09-29, 459 of 532 proposals passed and the guarded delivery made 203 remediations (QUALITY_EVALUATION). In the records of F66's replay, Simple's own render fails a check on 8 of the 97 development photos: lost highlight texture on 5, a blown light source on 4 (counted for this spec; analysis size, SAM 3 regions). How many exports of `autoedit run` fail today: not recorded | ticket 03 |
| G2 | **Eleven finished settings wait for a vote, and were never measured together:** `levels` (F5), `highlight_hold` (F6), `denoise` (F7), `raw_mode = "preview_ev_headroom"` (F8), `consistency = "bursts"` (F9), `consistency_wb` (F34), `snap_edges` (F39), `raw_recover` (F44), `highlight_detail` (F50), `gentle_nights` (F71) and the look `natural_clean` (F55). The owner's one blind vote so far found all 24 pairs alike (F61: a median difference of about 3 levels of 255) | Each alone, in its own spec. Together: not recorded | tickets 14, 15 |
| G3 | **Auto adds faults a reader sees.** The fit moves one control per goal measure, once, in table order, on an unweighted sum of distances (`style_target.fit`). A measure that starts inside its range is held at its start value, at a price | A blind panel named a fault Auto added on 24 of 31 development daylight photos: casts 16, greyed whites 10, halos or rims 9, blotches 5, hard mask edges 2 (F66). The fit delivers 26 % of the way for contrast and 3 % for chroma; the highlight grade moved by +53 to +162 on 4 of 13 photos whose goal asked nothing of it (F63). On 5 of 7 photos with a fault, regions that touch were moved 0.7 to 3.7 EV apart (F62 ticket 30) | ticket 05 repeats them on today's tree |
| G4 | **A mask carries only a weak edit.** Masks are made on a 1,536-pixel picture, upsampled, and feathered by a guided filter that runs at 1,600 pixels at most (`edit/mask.py`, `_GUIDE_CAP`). SAM 3 masks stop 1 to 12 analysis pixels short of the frame edge on most photos (F39). Auto's `land` region is every pixel no other region claimed, so it takes in the sky between branches (F66). Simple's regional exposure is capped at +0.15 EV because "a region edit ends at the mask edge" (`rules.toml`, loop iter-07) | Of Auto's 97 first renders 61 fail a check, 32 of them the flat-area check (F66). How strong a regional edit a mask carries before a check fails: not recorded | ticket 30 |
| G5 | **SAM 3's thresholds are hand-set.** `Sam3Segmenter(score_threshold=0.4, mask_threshold=0.5, side_share=0.25)` are constructor defaults in `segment/sam3.py`; each concept's `min_score` in `concepts.toml` is 0.40 to 0.55 by hand. F90 says calibration needs labels | Segmentation of seven concepts takes 4.1 s a photo (F36); a folder of generated photos 9.98 s a photo (F75). Miss rates and stability: not recorded | tickets 04, 26 |
| G6 | **Noise follows the EXIF ISO only.** The denoise and sharpen rules read `iso`. A file without it gets full sharpening and no noise reduction; CR3 and RAF files read ISO 0 (F31). The denoise rule counts `planned_exposure` and not the black-pinned shadow lift, which is up to 1.5 EV | At ISO 12,800 the default edit takes luma noise from 7.6 to 17.9 levels (F7). On night frames the shadow lift is 55 to 67 % of the sky's lift (F71). Files with ISO 0 on disk: not counted | ticket 03 |
| G7 | **A RAW file stays under the camera's render.** `raw_mode = "none"` is the default | −1.33 EV in the median, 39 of 110 foregrounds still dark; with `preview_ev_headroom` −0.80 EV and 23 (F8). Which term of the exposure rule holds the lift: not recorded | ticket 17 |
| G8 | **The night trial was seen on one frame.** `gentle_nights` is built (F71, 2026-12-13) | The spec's prototype: sky lifted 2.36 times by Simple, 1.62 times with half the lift, on 11 night frames. The built setting: one licensed frame | ticket 47 |
| G9 | **Sharpening is done before the export is resized.** `ops.sharpen` runs on the full-size render with a radius that follows its long edge; `emit` resizes after | What is left of it in a 2,048-pixel export: not recorded | ticket 48 |
| G10 | **Tuning values live in Python.** Seven in `pipeline.py` (the banding strengths 0.35 and 0.55, the score caps 0.80 and 0.70, the 1,280-pixel picture the banding measure reads, the neutral allowance 0.02 + 0.10, the 2.0 EV cap on a fit's exposure, the reference finish 0.72 and its band 0.48, 0.70, 0.93) and SAM 3's three thresholds. Invariant 2 says they belong in config | – | tickets 24, 51 |
| G11 | **The sidecar does not say when the AI refine was not used.** `LlmDecider.decide` returns the rules' edit without a word on a cap, and on an error after one line on stderr; the sidecar still says `decider: "llm"`. The module's docstring says region statistics are sent; `_prompt` sends the brief, the scene, the global statistics and the rules' own edit, and the thumbnail goes beside it | – | ticket 52 |
| G12 | **The default finder is the stub.** It calls 12 of 16 night originals "people" (F71, D6) | Scene agreement between the stub and SAM 3 on the sets: not recorded | ticket 04 |
| G13 | **A named thing with no rule block in its scene is segmented and not edited** (`rules.apply` skips it). `[landscape.sky]` is nearly empty on purpose. A people or other photo has blocks for skin and subject only | Regional edits won 7 of 16 blind, by at most 3.4 levels (loop iter-09). How often a found region gets no edit: not recorded | tickets 03, 04, 55 |
| G14 | **A configs folder cannot switch noise reduction on.** The loader drops `denoise` when only the folder's `defaults.toml` names it, so that a Style's own setting can win (`cli.py::load_run_config`). The contact sheet and the owner's gallery take configs folders only, so neither can show noise reduction | Checked for this spec: a copy of the configs with `denoise = true` under `[run]` loads with `denoise` off; `levels`, `raw_mode`, `recover` and `look` load as written | ticket 12 |
| G15 | **No set on disk is still held back, and none has labels for masks or skin.** Every capture day of the owner's folders holds development frames; the public held-back originals were opened for the daylight round, and 6 twilight, 1 sunset and 5 mist are left (F62 ticket 29) | – | owner |

Three consequences. A number of this programme is a development number, never a held-back one. A
default changes only by the owner's blind vote. And what cannot be shown without new photos or
labels is listed under "Decisions for the owner", with what the run does meanwhile.

## The sets on disk

All are gitignored and stay where they are. A run reads them through folders of links
(`out-engine/sets/<name>/`, built by ticket 01), so nothing is written beside an original.

| Set | Where | Photos | What it is | Used for |
|---|---|---:|---|---|
| `dolomites-raw` | `curated-dolomites-summer-2026/selected_raw` | 110 | The owner's RAW files; the corpus of the tone gate | Tone, decode, pins, masks |
| `dolomites-jpeg` | `curated-dolomites-summer-2026/selected_jpeg` | 110 | The camera's JPEG of each of those | RAW against camera, mask agreement |
| `swiss` | `curated-switzerland-summer-2026/selected` | 800 | The owner's: 345 RAW files and 455 JPEGs | What ships, bursts, noise at high ISO |
| `events` | `eval_3way/original` | 156 | The owner's camera JPEGs of one event | The only set that may hold people; shoot consistency |
| `fivek` | `curated-web/pairs` | 150 pairs, less every photo named in a `holdout-*.txt` under `out-webloop/` | A FiveK original and its retoucher's version | Distance from an expert's edit |
| `playraw` | `curated-web/auto-pairs`, the pairs `screen-local.json` kept | 30 of 96 pairs | A forum original and a good edit of it | Distance from an expert's edit |
| `opens` | `curated-web/opens` | 190 | Format samples | Decode, files without ISO |
| `auto-dev` | listed in `out-webloop/f62/scene-dev/labels.json` | 97 | The development photos of F62 and F66, each with a scene label by hand: 31 daylight, 27 mist, 21 twilight, 18 sunset | Auto's fit, regions and scene reading |
| `night` | listed in `out-webloop/round-2/panel-blue_hour.txt`, and by F31's rule in the owner's folders | 16 and 6 | F61's night tuning originals and the owner's high-ISO night frames | F141 |
| `smoke` | `test-corpus` | 2 | The stub smoke run | Every closing check |

Ticket 01 checks that each exists and counts it. A set that is missing is reported as absent, and
every ticket that names it says so in its Comments and goes on with the others. The 120 photos of
`out-webloop/f62/scene-check` stay reserved for a final scoring and are in no set.

## What is measured today, and what is not

| Tool | Measures | Not measured by it |
|---|---|---|
| `scripts/tone_report.py SET --render` | The safe render at 1,024 pixels: dark made darker, pushed into clipping, EV against the camera, the pull-back factor per photo | What `autoedit run` writes |
| `scripts/tone_report.py SET --out RUN` | The exports of a run folder, reopened: the same flags, and the pixel check per export (`hard_failures`) | Used so far on the two smoke photos (F77) |
| `scripts/contact_sheet.py --panel` | Two configs folders, blind, with facts and crops | An arm whose setting must count as chosen (G14) |
| `scripts/blindtest.py --configs-a/--configs-b` | The owner's gallery and its score | The same |
| `scripts/auto_release.py measure`, `why` | A release round's distance from Simple; why each control of Auto's fit stopped | A development folder's distance (it wants a round's manifest) |
| `scripts/eval_reveal.py` | The reveal check against labels | Kinds without labels (F53) |
| `scripts/raw_benchmark.py` | Decode modes against the camera's preview | – |
| `scripts/quality_benchmark.py` | The frozen experiment of 2026-09-29 | Any candidate not registered in `experiments.py` |
| Nothing | A pinned render per photo; review marks per scene; which step causes a fault; mask stability; how strong an edit a mask carries; distance from an expert's edit for Simple | tickets 01, 02, 19, 25, 29 |

One new script closes the last row: `scripts/engine_report.py`, with `tests/test_engine_report.py`.
It reads run folders and sidecars and calls the pipeline as the other tools do. It adds no check
and no threshold.

## Rules of the programme

They add to `CLAUDE.md` and `UNATTENDED_RUN.md`.

1. **Evidence goes to `out-engine/`**, a new private folder: `sets/`, `tree/`, `baseline/`,
   `pins/`, one folder per sub-feature, and `LEDGER.md`, to which the session appends one entry per
   ticket (date, command, folder, numbers). A run resumes from that ledger. Only counts and medians
   go into a ticket's Comments: no file name of a photo, no path outside the repository.
2. **A long render runs from a frozen copy of the tree.** The session copies `src/` and
   `scripts/` to `out-engine/tree/<label>/`, so a Builder can edit the checkout meanwhile. A
   script is started from the copy (`out-engine/tree/<label>/scripts/...`; every script puts the
   `src` beside it first), and a folder run as
   `PYTHONPATH=out-engine/tree/<label>/src .venv/bin/python -m autoedit.cli run`. Each log starts
   with the `autoedit.__file__` it loaded. Every command has `AUTOEDIT_PROFILE=` (empty) in front,
   which switches the owner's own profile off, so no number depends on it. The commands in this
   spec are written short, from the checkout; a ticket gives the full line.
3. **Every render and report runs under `.venv/bin/python`,** which has SAM 3 and the TIFF reader,
   so one set of libraries stands behind every number and every pin. The two suites run under both
   interpreters, as always.
4. **One SAM 3 job at a time.** SAM 3 times are read from `stage_timings_ms` of a run with one
   worker and a cold cache, never from a wall clock. Later runs share one mask cache: before a
   run starts, its output folder gets `.autoedit-masks` as a link to `out-engine/maskcache/`,
   which this programme creates. The cache is keyed by the analysis picture's pixels, so an arm
   that changes the decode segments again by itself. No cache of an earlier loop is linked or
   copied in: its masks are another tree's.
5. **No edit to `src/` or `tests/` while a full suite runs.** The session closes one ticket at a
   time: both suites, the smoke run, the pins.
6. **The pins decide "default pixels unchanged".** After ticket 06, `engine_report.py verify`
   must report 0 changed exports: on the quick pins (the two smoke photos, twelve RAW files under
   both finders, six Auto renders; a few minutes) for every ticket that is not allowed to change
   them, and on the full pins (every pinned set) when a sub-feature closes. SAM 3's pins hold with
   the mask cache of rule 4: SAM 3 run twice from cold need not give the same mask, and ticket 06
   measures by how much.
7. **A pixel change is built behind a setting that is off,** or reaches Auto's own goals only. No
   scene of Auto is released (`auto.toml`), so a change to Auto's fit, regions or limits changes
   no default pixel; ticket 06 pins Auto's renders too, and each such ticket says which pins it
   may break. A Style saved by a user (F70) keeps today's fit and regions (O13).
8. **A blind pair must be plainly different.** Before a sheet is built,
   `engine_report.py compare` gives the mean difference per photo. Photos under 2 levels of 255
   are left out of the sheet and counted.
9. **A sheet is judged by a Checker who is told nothing of the feature,** with
   `scripts/contact_sheet.py --panel` and verdicts that name a defect. One close verdict decides
   nothing (the checker differs with itself by about two photos in twelve, F66). The owner's
   gallery is prepared with `scripts/blindtest.py` and never voted. No sheet and no gallery of
   this programme shows a photo of a held-back list under `out-webloop/`, or one of the owner's
   six night frames: F71's D4 keeps those for the owner's own vote.
10. **Protected areas get a sub-spec first:** `edit/ops.py`, `edit/gates.py`, `edit/banding.py`,
    `quality.py`, `configs/quality.toml`, the order in `pipeline.py`, `decide/llm_decider.py`. A
    Planner ticket writes `docs/plans/F<N>-<slug>.md`, a Checker reviews the diff. No threshold of
    `quality.toml` is loosened. `apply_ops({})` stays the identity. The LLM path stays off and is
    tested against fakes.
11. **Tickets that add a run setting never overlap.** They all touch `contract.py`, `cli.py`,
    `configs/defaults.toml`, `configs/settings.toml` and the settings snapshot.
12. **A new check is replayed on real folders before it is accepted:** the baseline runs of this
    programme, and the sidecars under `out-webloop/`.

## The sub-features

For every ticket that changes `src/`, `scripts/` or `tests/`, "the closing checks" are:

- `PYTHONPATH=src python3 tests/run_all.py` and `PYTHONPATH=src .venv/bin/python tests/run_all.py`
  green, the tests pytest-collectable, and the changed files compile under Python 3.11, which CI
  runs;
- `autoedit run ./test-corpus ./out --backend stub` completes with sidecars and a manifest;
- the quick pins of rule 6;
- for a change to exposure, tone or decode: `PYTHONPATH=src python3 scripts/tone_report.py
  curated-dolomites-summer-2026/selected_raw --render --fail-on-regression` reports 0 and 0, with
  the defaults and with the new setting on, and the pull-back factor per photo is compared with
  the baseline's;
- `python3 scripts/check_public_repo.py` passes, and the new files hold no home-folder path.

A ticket that fails its check twice goes back to the Planner once. A sub-feature that cannot be
closed after a second design is rolled back to the last snapshot and marked `blocked`.

### F131. The baseline and the pinned renders (M)

**Gap.** The numbers above are from different days, trees and photos, and nothing stops a later
ticket from changing a default pixel unseen.

**Goal.** One table of today's engine on every set, and a pin per default export.

**Files.** `scripts/engine_report.py` and `tests/test_engine_report.py` (both new). Evidence:
`out-engine/baseline/`, `out-engine/pins/`.

**Config keys.** None.

**What the script does.** `sets` builds and checks the link folders. `pin` and `verify` record and
compare the SHA-256 of every export of a run folder, keyed by the source's hash
(`audit.source_sha256`). `collect` reads a run folder's sidecars: scenes, review marks and their
reasons per scene, warnings, found and unedited regions, scores just under a threshold, timings
per stage, Auto's strengths and faults. `compare` gives the pixel difference between two runs of
one set. `expert` gives the distance from an expert's edit. `replay` runs a set through
`Pipeline.process_one` on the analysis picture, which is F66's replay as a tool, and counts the
broken like-ended pairs of F66 for each render: a reported number, never a check.

**Proving command.** `PYTHONPATH=src python3 -m pytest tests/test_engine_report.py -q`, then the
runs of tickets 03 to 06.

**Acceptance.** `out-engine/baseline/BASELINE.md` holds, per set: what ships under the stub and
under SAM 3 (exports that fail the pixel check, by check; the three tone flags; review marks per
scene), the gate's numbers and its pull-back factors, EV against the camera, time per stage, the
regions found and the regions edited, scene agreement between the two finders, Auto against Simple
on `auto-dev` (the scene read against the label by hand, pulled back, distance, strengths, broken
like-ended pairs, the table of `why`, seconds, and a blind panel's count of faults on the 31
daylight photos), and the distance from the expert's edit on `fivek` and `playraw`. A second run
of `smoke` and of twelve photos verifies against its own pins. A Checker reproduces ten numbers.
"Where the engine stands" in the plan is rewritten from the code and that table.

**Stop.** A render that is not the same bytes twice on one machine: the pin is made of decoded
pixels with a maximum difference of 0, the cause goes to the ledger, and the run goes on.

**Tickets.** 01 to 07.

### F132. Simple checks what it ships (M)

**Gap.** G1. Ticket 03 gives the number of exports that fail the pixel check under Simple.

**Goal.** With a setting on, Simple's edit answers for the faults it adds, as Auto's does: a photo
that fails a check is pulled back to the strength that passes, the reason goes to `notes`, and the
gate then measures what ships.

**Files.** `src/autoedit/pipeline.py` (protected: the sub-spec comes first), `contract.py`,
`cli.py`, `configs/defaults.toml`, `configs/settings.toml`, `tests/test_quality_pixels.py`, a new
`tests/test_fault_check.py`, `CHANGELOG.md`. Not touched: `quality.py`, `quality.toml`.

**Config keys.** `[run] fault_check = false` (`--fault-check`). The factors are
`remediation_factors` of `quality.toml`, as they are.

**Proving command.** `PYTHONPATH=src python3 -m pytest tests/test_fault_check.py
tests/test_quality_pixels.py tests/test_pipeline.py -q`, then
`PYTHONPATH=src python3 scripts/tone_report.py out-engine/sets/dolomites-raw --out <a run with the setting on>`.

**Acceptance.** With the setting on, on every set: no export fails a check that the render before
encoding can be held to (the sub-spec names the checks that only the encoded file fails, with
their counts); no photo ends with a new review mark; the count of photos pulled back and their
strengths are recorded beside the gate's pull-back factors; time per photo rises by at most the
seconds the sub-spec measured. With the setting off: the pins. An edit made by hand in the app is
reported and never pulled back. A blind sheet of the photos whose export changes, judged by a
Checker; the owner's gallery prepared.

**Stop.** Ticket 03 finds no failing export on any set: the sub-feature closes with that number
and tickets 08 to 11 become `wontfix`. Both remedies leave failing exports after the second
design: `blocked`.

**Tickets.** 08 to 11.

### F133. The waiting settings, together (M)

**Gap.** G2, G7 and G14.

**Goal.** One table of what each waiting setting does alone and what they do together, and one
sheet the owner can vote on: today's Simple against Simple with the corrective settings on.

**Files.** `scripts/contact_sheet.py`, `scripts/blindtest.py`, `tests/test_contact_sheet.py`,
`tests/test_blindtest.py` (ticket 12 only). Nothing in `src/`. The arms are configs folders under
`out-engine/bundle/configs/`, copies of `src/autoedit/configs` with one or more keys changed.

**Config keys.** None new. The arms set `levels`, `highlight_hold`, `highlight_detail`,
`snap_edges`, `gentle_nights`, `consistency`, `consistency_wb` and `look` under `[run]`,
`raw_mode`, `recover`, `lens_ca` and `fast_analysis` under `[decode]`, and `denoise` in a run file
beside the configs (`run.toml`, which the two sheet tools learn to read).

**Proving command.** Per arm: `autoedit run --configs-dir <arm>` on `dolomites-raw` and on a
fixed sample of 120 `swiss` photos, `scripts/tone_report.py ... --out`, the gate with the arm's
`--set` flags (the gate builds its run settings itself and does not read `[run]`), and
`engine_report.py compare` against the default arm.

**Acceptance.** The table per arm: the gate, exports that fail the pixel check, photos pulled
back, review marks, how many photos differ plainly from the default and by how much, seconds. The
bundle is the arms that pass alone, all on; an arm that makes the bundle fail is taken out and
named. A blind sheet of 24 photos, bundle against default, judged by a Checker; the gallery
prepared. For G7: which term of the exposure rule holds the lift on each of the 110 RAW files.

**Stop.** No arm differs plainly from the default on more than five photos: there is nothing to
vote on, the table says so, and no sheet is built.

**Left out of the arms.** `night_sky` (waits for 20 night photos, F31), `lens_vignette` (needs a
lens profile in the owner's profile, which this programme switches off), `light_shaping`,
`straighten` and `backdrop` (choices of taste or of a kind of photo, not corrections).

**Tickets.** 12 to 17.

### F134. Which step did it, and the first fix (M; L if the fix is built)

**Gap.** When a photo fails a check, nothing says which step of the edit caused it. F50 found the
highlight knee by hand, on two photos.

**Goal.** For every export that fails a check under Simple, and every photo Auto pulled back: the
steps whose removal clears the check. Then one fix, for the step the table names most, if it
names one.

**Files.** `scripts/engine_report.py` (`attribute`), `tests/test_engine_report.py`. Sub-spec:
`docs/plans/F134-which-step-did-it.md`. The fix: the files its sub-spec names, among
`edit/ops.py` (protected), `configs/rules.toml`, `configs/looks.toml`, the files of a run setting
and their tests.

**Config keys.** None for the tool. The fix: a run setting, off.

**Proving command.** `PYTHONPATH=src python3 scripts/engine_report.py attribute <run folder>
out-engine/attribution/<set>.json`.

**Acceptance.** A table of check against step for each set, in the sub-spec's Result. On a
made-up frame whose fault has one known cause, the tool names that step and no other. The default
render of the tool equals the pipeline's own on every photo it runs (maximum difference 0). The
fix, if built: with its setting on, the photos the table blamed on that step fail the check on
half as many or fewer, no other check fails on more, the gate reads 0 and 0, a new op has a math
test and leaves `apply_ops({})` the identity; with it off, the pins.

**Stop.** The pipeline cannot be re-rendered with one step removed without a change to `src/`:
the sub-spec says what the smallest hook would be, and the Builder's ticket waits for the
Checker's yes on that hook. No step is blamed for more than five photos of a set: no fix is
built, and tickets 22 and 23 become `wontfix`.

**Tickets.** 18 to 23.

### F135. Masks, measured without labels (M)

**Gap.** G5. No label exists for a mask on any set.

**Goal.** What can be known without labels: how stable each concept's mask is when nothing real
changed (the picture mirrored; the RAW file against the camera's JPEG of the same frame), how many
scores fall just under a threshold, how often a mask stops short of the frame edge, and how much
of it is holes. From that, threshold candidates and a yes or no on segmenting a lifted picture.

**Files.** `src/autoedit/concepts.py`, `segment/sam3.py`, `segment/__init__.py`,
`segment/cache.py` (a mask made with other thresholds is another mask), `pipeline.py` (one call),
`configs/concepts.toml` for the three thresholds; `scripts/engine_report.py` (`masks`);
`tests/test_sam3_glue.py`, `tests/test_segment_cache.py`, `tests/test_engine_report.py`. If the
lifted picture is built: `contract.py`, `cli.py`, `configs/defaults.toml`,
`configs/settings.toml`.

**Config keys.** `[segmenter.sam3] score_threshold = 0.4`, `mask_threshold = 0.5`,
`side_share = 0.25` in `concepts.toml`, absent keys falling back to those values. Perhaps
`[segment] proxy_tone = "none"`.

**Proving command.** `PYTHONPATH=src .venv/bin/python scripts/engine_report.py masks
out-engine/sets/dolomites-raw out-engine/masks/dolomites-raw.json --backend sam3`.

**Acceptance.** With the keys at their values: SAM 3's pinned renders unchanged. The table per
concept: presence agreement and overlap for the mirrored picture and for RAW against JPEG, the
share of scores within 0.05 under `min_score`, frame-edge gaps, holes. A Checker's panel on the 40
least stable masks, as overlays, says what kind of miss each is. No threshold in `concepts.toml`
changes: a candidate is a configs folder and a row under "Decisions for the owner".

**Stop.** A second pass per photo doubles SAM 3's time. If the whole measurement would take more
than six hours, it runs on 60 photos per set, drawn by a recorded seed, and the table says so.

**Tickets.** 24 to 28.

### F136. Edges that carry a strong edit (L)

**Gap.** G4. Ticket 30 gives the largest regional exposure a mask carries before a check fails.

**Goal.** A regional edit of one stop on the sky or the land shows no rim, patch or hard edge on
most photos of the stress set, with a setting on.

**Files.** `src/autoedit/edit/mask.py`, perhaps `edit/apply.py`, `configs/rules.toml` (`[masks]`),
`contract.py`, `cli.py`, `configs/defaults.toml`, `configs/settings.toml`,
`tests/test_mask_feather.py`, `tests/test_edge_masks.py`; `scripts/engine_report.py` (`stress`).
Sub-spec: `docs/plans/F136-edges.md`.

**Config keys.** `[masks]` keys named by the sub-spec, and one run setting, off.

**Proving command.** `PYTHONPATH=src .venv/bin/python scripts/engine_report.py stress
out-engine/sets/stress out-engine/edges/<arm>.json --backend sam3`.

**Acceptance.** First values, to be confirmed by the sub-spec against ticket 30's table: the
median largest clean regional exposure rises by half a stop or more, no region's falls, and the
count of broken like-ended pairs falls at one stop. Time per photo rises by at most 10 %. With the
setting off: the pins. A sheet of crops at 100 % along the outlines, judged by a Checker.

**Stop.** Ticket 30 finds that most regions already carry one stop: the sub-feature closes with
that number. No prototype of the sub-spec gains half a stop: it closes with the table, and the cap
on regional edits stays as the answer.

**Tickets.** 29 to 33.

### F137. The sky between branches (M, Auto only)

**Gap.** G4. F66 measured and did not build: the outline trimmed where it crosses a flat area
removes the part of the fault the check counts and leaves the part it cannot (owner step O1
there). F66 read over 1.0 broken like-ended pairs per 10,000 on 10 of the 97 before the white
hold and on 12 with it, and 15 under the trim. Ticket 05 counts them on today's tree.

**Goal.** A pixel no region claimed takes the edit of the region it looks like, so the sky behind
a lattice is edited as sky. Judged on the like-ended pairs, which see through a lattice, and on a
fresh panel, never on the flat-area check alone.

**Files.** `src/autoedit/segment/resolve.py` (`landscape_regions`), `pipeline.py` (its call),
`configs/auto.toml`, `styles.py` (the loader's check of the key), `tests/test_resolve.py`,
`tests/test_scene.py`. Sub-spec: `docs/plans/F137-sky-between-branches.md`.

**Config keys.** One key under `[auto]`, whose neutral value gives today's regions exactly.

**Proving command.** `PYTHONPATH=src .venv/bin/python scripts/engine_report.py replay
out-engine/sets/auto-dev out-engine/lattice/<arm> --style auto --set auto_unreleased=true
--backend sam3`.

**Acceptance.** On `auto-dev` at analysis size, against ticket 05: photos over 1.0 broken
like-ended pairs fall by half; photos pulled back do not rise; the median distance from Simple does
not fall; no photo ends with a failure in `fault_check` or a new review mark. At full size on the
31 daylight photos a fresh panel names a halo, rim, blotch or hard edge on fewer photos than
ticket 05's panel. Invariant 4 holds as today: the label map stays arbitrated, one region for a
pixel. Simple's pins unchanged; a saved Style's regions unchanged.

**Stop.** The like-ended pairs do not fall although the flat-area check passes more photos: that
is F66's trim again, and it is not kept.

**Tickets.** 34 to 36.

### F138. A fit that trades, and holds without a price (L, Auto only)

**Gap.** G3.

**Goal.** Three changes to `style_target.fit` and one to its bounds, each behind a key whose
neutral value is today's fit: a measure inside its range costs nothing while it stays inside; the
distances are counted in widths of each range; the controls are gone through twice; and regions
that touch are not moved further apart than a limit.

**Files.** `src/autoedit/edit/style_target.py`, `configs/auto.toml`, `styles.py` (the loader's
checks), `pipeline.py` (where the keys are handed to the fit), `tests/test_style_target.py`,
`tests/test_scene.py`. Sub-spec: `docs/plans/F138-fit.md`.

**Config keys.** `[fit] hold = "start"`, `loss = "plain"`, `sweeps = 1` and
`[limits.landscape] neighbour_ev` in `auto.toml`; first values from the sub-spec's replay.

**Proving command.** `PYTHONPATH=src python3 -m pytest tests/test_style_target.py
tests/test_scene.py tests/test_auto_release.py -q`, then the replay of F137's command and
`python3 scripts/auto_release.py why <folder>`.

**Acceptance.** Against ticket 05 on the 31 daylight photos at full size: the median share of the
way for contrast rises from 26 % to 50 % or more; no control moves by more than 50 for a measure
its goal asked nothing of (4 photos today); regions that touch end within the limit; brightness
keeps its 90 % or more; photos pulled back, exports with a failure and seconds do not rise. A
fresh panel names a cast on fewer photos than ticket 05's panel (16 of 31 in F66) and a fault on no
more. With every key at its neutral value: Auto's pins. A saved Style's fit is unchanged at any
value of the keys.

**Stop.** A change that raises the share of the way and the count of photos with a named fault is
not kept: its key stays at the neutral value and the table says why.

**Tickets.** 37 to 40.

### F139. Colour the fit can deliver (M, Auto only, built only if measured)

**Gap.** G3: chroma ends 3 % of the way. The search stops at vibrance's limit on 11 of 22 frames,
19 of 26 skies and 41 of 54 land regions; with twice the limit and a wider colour gate 3 of 20
frames end inside the range where 2 of 19 did (F62 ticket 30).

**Goal.** Know which of four things holds colour, and build the cheapest that delivers it without
a failure of the colour check: a second control for the measure, a budget of its own for each
region, a control that scales chroma in OKLab, or nothing, because the goal asks for more than the
checks allow.

**Files.** `src/autoedit/edit/style_target.py`, `configs/auto.toml`; `edit/ops.py` only if a new
control is built (protected). Sub-spec: `docs/plans/F139-colour.md`.

**Config keys.** Named by the sub-spec.

**Proving command.** As F138.

**Acceptance.** The median share of the way for chroma is 30 % or more on the 31, with no export
failing `excessive_color_increase`, and a fresh panel names a cast on no more photos than F138's.
A new op has a math test, its bounds, and leaves `apply_ops({})` the identity.

**Stop.** Nothing reaches 30 % without failing the colour check: closed with the numbers. More
colour is not known to be better: the provisional goal's chroma comes from three examples, and
the daylight goal is the owner's (F62 ticket 30, O1).

**Tickets.** 41 to 43.

### F140. Noise the engine measures (M)

**Gap.** G6.

**Goal.** A statistic for the noise of the photo itself, and an opt-in rule set that reads it and
the whole planned lift, so a file without ISO and a deeply lifted shadow get the noise reduction
their grain asks for.

**Files.** `src/autoedit/stats.py`, `contract.py` (`GlobalStatsModel`), `rules.py`, `pipeline.py`
(where the statistic is taken from the full-size picture; the order does not change),
`web/inspection.py` (imports the shared estimate), `configs/rules.toml`, `cli.py`,
`configs/defaults.toml`, `configs/settings.toml`, `tests/test_denoise.py`, `tests/test_rules.py`,
`tests/test_inspection.py`. Sub-spec: `docs/plans/F140-measured-noise.md`.

**Config keys.** `[run] measured_noise = false`; `[opt_in.measured_noise.<scene>.global]` with
`denoise` and `sharpen`; rule variables `noise_levels` and `planned_shadows_ev`.

**Proving command.** `PYTHONPATH=src python3 -m pytest tests/test_denoise.py tests/test_rules.py
tests/test_inspection.py -q`, then the gate with `--set measured_noise=true --set denoise=true`.

**Acceptance.** By F7's own measure (grain in flat dark patches, 8-bit levels): on the `swiss`
frames at ISO 10,000 and more and on the night frames, luma noise after the edit is no higher than
the source's, and detail kept in textured patches is 95 % or more; on the frames with a known ISO
the measured rule decides within 10 points of the strength the ISO rule decides (the scale is 0
to 100), at the median, so a frame whose ISO reads 0 gets what its grain asks for. The gate 0 and 0. With the setting off the
exports are pinned; every sidecar gains one statistic. A sheet of crops at 100 %, judged by a
Checker.

**Stop.** The estimate does not rank the photos as their ISO does (rank correlation under 0.7 on
`swiss`): no rule is built on it, and the sub-spec says what the estimate reads instead.

**Tickets.** 44 to 46.

### F141. Night frames: the trial on real frames (S, no engine change)

**Gap.** G8.

**Goal.** F71's table for the setting as built, on the 16 night tuning originals and the owner's
six night frames, with both finders, with and without noise reduction. A development sheet for a
Checker, of the tuning originals only: the owner's six frames are measured and shown to nobody,
because they are part of the sheet D4 keeps for the owner's vote. D1 to D6 of F71 stay the
owner's, and the 17 held-back night photos stay shut.

**Files.** None in `src/`.

**Proving command.** `PYTHONPATH=src .venv/bin/python scripts/tone_report.py out-engine/sets/night
--render --backend sam3 --set gentle_nights=true --json out-engine/night/gentle-sam3.json`.

**Acceptance.** Per arm: the sky's ratio to the original, the share under the shadow level, the
darkest tenth, the median, EV against the camera's render, review marks, and pixels newly black
under the stub (D6). The numbers stand beside F71's prototype numbers.

**Stop.** None: it is a measurement.

**Tickets.** 47.

### F142. Sharpening for the size that is written (M, built only if measured)

**Gap.** G9.

**Goal.** A resized export is sharpened at its own size, with a setting on.

**Files.** `src/autoedit/emit.py` (the finishing steps, where grain is), `contract.py`, `cli.py`,
`configs/defaults.toml`, `configs/settings.toml`, `tests/test_emit.py`, `tests/test_export_presets.py`.
`edit/ops.py` is not changed: the step calls `sharpen` as it is. Sub-spec:
`docs/plans/F142-output-sharpening.md`.

**Config keys.** `[output] sharpen_resized = 0` (an amount; 0 is off).

**Proving command.** `PYTHONPATH=src python3 -m pytest tests/test_emit.py
tests/test_export_presets.py -q`, then `engine_report.py compare` on two exports at
`--long-edge 2048`.

**Acceptance.** The measurement first: on 24 photos, a 2,048-pixel export with and without
today's sharpening differs by less than one level at its edges. If so, with the setting on the
edges gain what the full-size export gains from today's sharpening, within a quarter, and the
overshoot at a strong edge stays under the rim check's limit. A full-size export is the same
bytes. Crops at 100 % for a Checker.

**Stop.** The measurement shows the resized export keeps its sharpening: closed with the number,
tickets 49 and 50 become `wontfix`.

**Tickets.** 48 to 50.

### F143. Tuning values out of Python, and a sidecar that says who decided (M)

**Gap.** G10, G11, G13.

**Goal.** The seven literals of `pipeline.py` become keys of config, with the same bytes out. The
sidecar says when the AI refine was not used and why. The docstring of the network path says what
is sent.

**Files.** `src/autoedit/pipeline.py`, `configs/rules.toml`, `configs/auto.toml`, `styles.py`
(ticket 51); `decide/llm_decider.py` (protected), `decide/base.py`, `pipeline.py` (one note),
`emit.py`, `tests/test_llm_merge.py`, `tests/test_llm_refresh.py`, `tests/test_byokey.py`
(tickets 52, 53). Sub-spec: `docs/plans/F143-llm-fallback.md`.

**Config keys.** In `rules.toml`: `[banding.remedy] reduce_strength = 0.55`,
`fail_strength = 0.35`, `reduce_score_cap = 0.80`, `fail_score_cap = 0.70`,
`metric_long_edge = 1280` (a table of its own, so that what `edit/banding.py` is handed stays as
it is); `[guard] neutral_allowance = 0.02`, `palette_neutral_allowance = 0.10`;
`[reference] max_finish_strength = 0.72`, `band_top = 0.48`, `band_peak = 0.70`,
`band_bottom = 0.93`. In `auto.toml`: `[auto] lift_cap = 2.0`. An absent key is today's literal,
so every frozen configs folder under `out-*` renders as it did.

**Proving command.** The pins; `PYTHONPATH=src python3 -m pytest tests/test_llm_merge.py
tests/test_llm_refresh.py tests/test_byokey.py tests/test_banding.py tests/test_reference.py -q`.

**Acceptance.** Every pinned export unchanged, with the packaged configs and with a frozen configs
folder of `out-loop`. A capped run and a failing fake client each leave `decider: "rules"`, one
note and the reason in `audit`; a fake that answers leaves `decider: "llm"`. No call leaves the
machine in any test. What is sent does not change.

**Stop.** None for ticket 51. For the network path: a design that changes what leaves the machine
is not built; it becomes a row for the owner.

**Tickets.** 51 to 55.

### F144. The evidence, handed back (S)

**Goal.** One page for the owner: what was built, each number against its baseline, the sheets in
the order to vote on them, every decision taken without the owner with its reversal, and one
commit block.

**Files.** `out-engine/HANDBACK.md` (private), the Result of this spec, `docs/FEATURE_PLAN.md`
(rows F131 to F144 and the two decision tables), `CHANGELOG.md`.

**Tickets.** 56 to 58.

## Order, and what can run side by side

F131 comes first and alone. After ticket 07 the work runs in lanes; two tickets run at the same
time only when they are in different lanes, and never while a suite runs (rule 5).

| Lane | Files it owns | Tickets, in order |
|---|---|---|
| Run settings and the pipeline | `pipeline.py`, `contract.py`, `cli.py`, `configs/defaults.toml`, `configs/settings.toml`, `configs/rules.toml`, `stats.py`, `rules.py`, `emit.py`, `edit/ops.py` | 24, 51, 09, 53, 45, 49, 28, 32, 35, 22 |
| The report script | `scripts/engine_report.py`, `tests/test_engine_report.py` | 01, 02, 19, 25, 29 |
| The sheet tools | `scripts/contact_sheet.py`, `scripts/blindtest.py` | 12 |
| The fit | `edit/style_target.py`, `configs/auto.toml`, `styles.py` | 51, 35, 38, 39, 42 |
| Masks | `concepts.py`, `segment/sam3.py`, `segment/__init__.py`, `segment/cache.py`, `segment/resolve.py`, `configs/concepts.toml`, `edit/mask.py` | 24, 28, 32, 35 |
| The network path | `decide/llm_decider.py`, `decide/base.py` | 53 |
| Measurements (no file of the repository) | `out-engine/` | 03 to 06, 13 to 16, 20, 26, 30, 47 and every evidence ticket; one SAM 3 job at a time |

A ticket named in two lanes takes both. Tickets 24 and 51 change no pixel and need only the pins,
so they go first, while the Planner writes the sub-spec of F132.

Why this order. F132 and F133 change the most for the least code and need only the baseline: one
makes the product answer for the faults it can already measure, the other turns eleven finished
settings into one decision. F134 names the step behind each remaining fault, so F136 to F140 are
aimed. Masks (F135, F136) come before the Auto work that leans on them (F137), and the fit (F138)
before colour (F139), which is judged on top of it. F140 to F143 are independent and fill the
lanes.

| Sub-feature | Size | Needs | Finishes alone |
|---|---|---|---|
| F131 Baseline and pins | M | – | yes |
| F132 Simple checks what it ships | M | F131 | built, off; the default is the owner's |
| F133 The waiting settings, together | M | F131 | the table and the sheet; the vote is the owner's |
| F134 Which step did it, and the first fix | M to L | F131 | the table; a fix built, off |
| F135 Masks without labels | M | F131 | measures and candidates; thresholds are the owner's |
| F136 Edges that carry a strong edit | L | F135 | built, off |
| F137 The sky between branches | M | F131, F136's stress test | yes, in Auto; a release is the owner's |
| F138 A fit that trades | L | F131, F137 closed | yes, in Auto |
| F139 Colour the fit can deliver | M | F138 | measured; built only if it passes |
| F140 Noise the engine measures | M | F131, ticket 12 | built, off |
| F141 Night frames | S | F131, ticket 12 | the table and a development sheet |
| F142 Sharpening for the written size | M | F131 | measured; built, off, if the gap is there |
| F143 Values out of Python; who decided | M | F131 | yes |
| F144 The evidence, handed back | S | all | yes |

## Decisions for the owner

Listed, not taken. For each: what an unattended run does, what it leaves as evidence, and the one
line that makes the change.

| | Decision | In an unattended run | Evidence the run leaves | The change, if yes |
|---|---|---|---|---|
| O1 | Simple's fault check as the default (F132) | Built, off | Result, F132: failing exports fall (events 43 → 13 with SAM 3); the blind sheets prefer it off (SAM 3: 14 against 2, "too dark"); galleries `out-engine/faultcheck/gallery-raw`, `gallery-jpeg` | `fault_check = true` under `[run]` in `defaults.toml` |
| O2 | Which waiting settings become defaults (F133): black point, highlight hold, highlight detail with RAW recovery, noise reduction, snapped edges, the RAW lift, bursts, one white balance per group, gentler nights, the quieter look, colour fringes, the half-size analysis | All stay off | The table per setting and for all together, one judged sheet, one gallery | The setting's line in `defaults.toml`, one per setting the vote keeps |
| O3 | `backend = "auto"` as the default (open since F8) | Stays `stub` | Scene agreement between the stub and SAM 3 per set, seconds per photo for each | `backend = "auto"` under `[segment]` |
| O4 | The gate of the definition of done. Today it measures the safe render, not the export | `CLAUDE.md` is not changed; every closing check of this programme records both numbers | Ticket 03's two columns side by side | One line in `CLAUDE.md`: the gate reads a run folder (`--out`) |
| O5 | A configs folder that names `denoise` (G14). Today the loader drops it | The loader is not changed; the sheet tools read a run file instead | Ticket 12's test | In `load_run_config`, a folder other than the packaged one counts as chosen |
| O6 | The fix of F134 as a default, if one is built: the knee follows the lift ([F134 fix](F134-fix.md)) | Off | The table of check against step before and after, the gate, a judged sheet | `knee_follows_lift = true` in `defaults.toml` |
| O7 | New values for `min_score` or SAM 3's thresholds (F135) | No value changes; candidates are configs folders | The stability table, the panel's 40 overlays, a judged sheet for a candidate that changes renders. Measured: no candidate (see the Result for F135) | The values in `concepts.toml` |
| O8 | Labels for masks and for the reveal check (F53 asks about 20 per kind; F90 names no number) | Not asked for; F135 measures stability only | The 40 least stable masks, ready to be the first to label | `scripts/eval_reveal.py label` |
| O9 | Segmenting a lifted picture, if F135 builds it | Off. Not built: ticket 28 is `wontfix` | Mask agreement RAW against JPEG, the stress table, a judged sheet. Measured: the lifted decode closes 34 % of the snow gap, under half (see the Result for F135) | `proxy_tone = "lifted"` under `[segment]` |
| O10 | The finer outline as the default (F136) | Off | The stress table, seconds, crops (Result, F136) | `adaptive_feather = true` under `[run]` |
| O11 | A stricter flat-area check that sees through a lattice (F66, O1) | Not built as a check; the count is reported only | The like-ended pairs before and after F137 | A ticket of its own, in `quality.py` |
| O12 | Auto's release rounds. Twilight, sunset and mist have 6, 1 and 5 held-back originals; daylight needs a goal of its own (F62 ticket 30, O1) | No round is run; Auto stays unreleased | F137 to F139 on development photos, with panels | New originals per scene, or daylight examples; then tickets 16 to 19 of F62 |
| O13 | A saved Style (F70) takes Auto's new fit and regions | It keeps today's | F137's and F138's numbers for Auto | The line that hands the keys to the fit, in `pipeline.py` |
| O14 | Measured noise as the way noise reduction is decided, and noise reduction as a default (F140, F7) | Both off | The noise table and the blind crop sheet (Result, F140) | `measured_noise = true` and `denoise = true` under `[run]` |
| O15 | Night frames: D1 to D6 of F71 and its blind vote | Nothing of F71 changes | F141's table and three development sheets (Result, F141; F71's dated addition of 2026-12-15) | As F71 lists them |
| O16 | Sharpening a resized export (F142) | Off | The edge measure, crops | `sharpen_resized` under `[output]` |
| O17 | Sending region statistics to the AI refine (F143). It changes what leaves the machine | Not built; the docstring is corrected | The sub-spec's two options | A ticket of its own, after the owner's yes |
| O18 | One real call of the AI refine with the owner's key (open since F17) | Fakes only | The tests | The owner's key and consent, one photo |
| O19 | People and skin. The only set that may hold people is `events`; nobody has said what a good portrait edit is | Only fault counts: skin colour shifts under F132, review marks per scene | Ticket 04's count of frames with people; F132's count of skin faults | A people set, or the owner's yes to use `events` for a round |
| O20 | Fresh photos. Without them every sheet shows development photos | Sheets are labelled so | – | A folder of originals never used, per scene |
| O21 | A photo whose AI refine falls back after the run started gets the offline reading of the prompt (F143) | As today: it does not | The F143 sub-spec, "The prompt on a fallback" | One condition in `pipeline.py` and a test |
| O22 | The disclosure's words: the request also holds the prompt's text and the regions' names (F143) | Wording unchanged | The F143 sub-spec, "The words of the disclosure" | One clause in `decide.DISCLOSURE`, the README and three help texts |
| O23 | Sending the measured noise (`noise_levels`) to the AI refine (F140) | Not sent: the request stays byte for byte what it was | The request pin in `tests/test_llm_refresh.py` | Drop the exclusion in `decide/llm_decider.py::_prompt` and re-pin |
| O24 | The shadow lift passes on all of the lift the headroom denies, not half (F133, ticket 17) | Not changed. Closed 2026-12-16: its gate passes, but judges cannot tell it from today's ([F146](F146-depth-follows-the-raw-lift.md)) | The F133 Result; `out-engine/bundle/runs/shadowpass/` | The factor 0.5 → 1.0 in three `shadows_ev` lines of `rules.toml`, after a judged sheet |

## Decisions taken without the owner

| Decision | Chosen | Reverse it by |
|---|---|---|
| Where the evidence lives | A new private folder, `out-engine/`, with a ledger | Another folder name in rule 1 |
| The sample of `swiss` for the arms of F133 | 120 photos, drawn once with a recorded seed, stratified by source brightness, a burst kept whole | The seed in the ledger |
| Auto's renders may change | No scene is released, so Auto is where the fit and the regions are improved without a vote; every such change has a key whose neutral value is today's behaviour | The keys' neutral values in `auto.toml` |
| A Checker's panel is a screen, not a vote and not a label | It names defects on blind sheets, as in F62 and F66; it never stands for the owner | – |
| First values of the bars (half a stop, 50 %, 30 %, 10 % of time, 2 levels) | Stated where they are used; a sub-spec may change one, with its reason, before anything is built | The sub-spec |
| The new settings' names | `fault_check`, `measured_noise`, `sharpen_resized`, `proxy_tone` | A rename before a release; no shipped sidecar holds them |
| One new script | `scripts/engine_report.py`, in place of the private scripts under `out-webloop/` | – |
| A sheet arm may carry a run file | `run.toml` beside the configs, read by the two sheet tools; the loader is left as it is (O5) | Take the lines out of the two tools |
| Tickets 22, 23, 28, 42, 43, 49 and 50 are built only if their measurement shows the gap; they start as `needs-triage` | The session sets each to `ready-for-agent` or `wontfix` from the table its Planner ticket names | The ticket's `Status:` line |

## Tasks

| Ticket | Sub-feature | Tier | What |
|---|---|---|---|
| 01 | F131 | Builder (Sonnet, medium) | `engine_report.py`: sets, pin, verify, collect |
| 02 | F131 | Builder (Sonnet, medium) | `engine_report.py`: compare, expert, replay, the like-ended pairs |
| 03 | F131 | Session | What ships under the stub, on every set |
| 04 | F131 | Session | The same with SAM 3; timings, regions, scenes |
| 05 | F131 | Session, then a Checker (Opus, high) for the panel | Auto on the development photos; distance from an expert's edit |
| 06 | F131 | Session | The pins |
| 07 | F131 | Checker (Opus, high), then the session | The baseline checked and written down |
| 08 | F132 | Planner (Fable, max) | Sub-spec: Simple's fault check |
| 09 | F132 | Builder (Sonnet, high) | Build it |
| 10 | F132 | Checker (Opus, high) | Review, and the replay on real folders |
| 11 | F132 | Session, then a Checker | Numbers with the setting on; the sheet |
| 12 | F133 | Builder (Sonnet, medium) | A sheet arm can carry a run file |
| 13 | F133 | Tweaker (Haiku, low) | The arms as configs folders |
| 14 | F133 | Session | Each setting alone |
| 15 | F133 | Session | The settings together; shoot consistency |
| 16 | F133 | Checker (Opus, high) | The bundle's sheet and the gallery |
| 17 | F133 | Planner (Fable, max) | What holds the lift of a RAW file |
| 18 | F134 | Planner (Fable, max) | Sub-spec: one step removed |
| 19 | F134 | Builder (Sonnet, medium) | `engine_report.py attribute` |
| 20 | F134 | Session, then a Checker | The table of check against step |
| 21 | F134 | Planner (Fable, max) | The step the table names: sub-spec or close |
| 22 | F134 | Builder (Sonnet, high) | The fix, if 21 says so |
| 23 | F134 | Checker (Opus, high), then the session | Review, numbers and a sheet, if built |
| 24 | F135 | Builder (Sonnet, medium) | SAM 3's thresholds as config |
| 25 | F135 | Builder (Sonnet, medium) | `engine_report.py masks` |
| 26 | F135 | Session, then a Checker | The mask measures and the panel of 40 |
| 27 | F135 | Planner (Fable, max) | Candidates; the lifted picture, yes or no |
| 28 | F135 | Builder (Sonnet, medium) | The lifted picture, if 27 says yes |
| 29 | F136 | Builder (Sonnet, medium) | `engine_report.py stress` |
| 30 | F136 | Session | The stress baseline |
| 31 | F136 | Planner (Fable, max) | Sub-spec: the outline at full size |
| 32 | F136 | Builder (Sonnet, high) | Build it |
| 33 | F136 | Checker (Opus, high), then the session | Review, numbers, crops |
| 34 | F137 | Planner (Fable, max) | Sub-spec: the sky between branches |
| 35 | F137 | Builder (Sonnet, high) | Build it |
| 36 | F137 | Session, then a Checker | Numbers and a fresh panel |
| 37 | F138 | Planner (Fable, max) | Sub-spec: the fit |
| 38 | F138 | Builder (Sonnet, high) | Hold, loss, sweeps |
| 39 | F138 | Builder (Sonnet, medium) | Regions that touch |
| 40 | F138 | Checker (Opus, high), then the session | Review, numbers and a fresh panel |
| 41 | F139 | Planner (Fable, max) | What holds colour; build or close |
| 42 | F139 | Builder (Sonnet, high) | Build it, if 41 says so |
| 43 | F139 | Session, then a Checker | Numbers and a panel, if built |
| 44 | F140 | Planner (Fable, max) | Sub-spec: measured noise |
| 45 | F140 | Builder (Sonnet, high) | Build it |
| 46 | F140 | Checker (Opus, high), then the session | Review, numbers, crops |
| 47 | F141 | Session, then a Checker | The night trial on real frames |
| 48 | F142 | Planner (Fable, max) | Measure; sub-spec or close |
| 49 | F142 | Builder (Sonnet, medium) | Build it, if 48 says so |
| 50 | F142 | Session, then a Checker | Numbers and crops, if built |
| 51 | F143 | Builder (Sonnet, medium) | Seven values to config |
| 52 | F143 | Planner (Fable, max) | Sub-spec: the AI refine says when it was not used |
| 53 | F143 | Builder (Sonnet, medium) | Build it, against fakes |
| 54 | F143 | Checker (Opus, high) | Review of 24, 51 and 53 |
| 55 | F143 | Planner (Fable, max) | Regions found and not edited; the stub's scenes |
| 56 | F144 | Session, with a Tweaker for the doc sync | The evidence, handed back |
| 57 | F144 | The owner | The votes, in order |
| 58 | F144 | The owner | Photos and labels that only the owner has |

"Session" is the unattended session itself. It runs on Fable at max effort, so it plans in place
and writes the Planner tickets' sub-specs itself; it runs the long commands, once, in the
background, and briefs the other tiers.

## Left out, and what brings each back

| Left out | Bring it back when |
|---|---|
| A new speed feature | Ticket 04's timings show a stage that takes more than half of a photo's seconds and is not SAM 3's encoder or the full-size render (F36 and F65 measured those) |
| Auto's time per photo | F65 measured the loop; fewer pull-backs after F137 and F138 are the saving, and tickets 36 and 40 record it |
| A second fix from F134's table | The first is closed and the table still blames one step for more than five photos of a set |
| A goal for daylight, portraits under Auto | The owner's examples (O12, O19) |
| A decider that runs a local vision model | The owner asks for it |
| Lens distortion, Display P3 output | As in FEATURE_PLAN, "Later" |
| Calibrated confidence for a mask | Labels (O8) |

## Result

Each sub-feature's result is written here, under its number, by the ticket that closes it.

The first unattended run (2026-12-14, 01:15 to 08:00 PST) was time-boxed on a machine shared with
other heavy jobs (load 60 to 100, about 18 s a photo with the stub finder). What it cut is said
under each number; the private evidence is in `out-engine/` with `LEDGER.md`.

### F131, the baseline (tickets 01 to 07)

Tree `out-engine/tree/base` (5740919 with ticket 01), default settings, stub finder unless named.
"Ships" is the pixel check on the exports as written; "gate" is `tone_report.py --render`, the
check at its own size with the pull-back; "plain" is the gate without the pull-back. File:
`out-engine/baseline/BASELINE.md` (from `out-engine/drivers/summ.py`).

| set | photos | ships: hard failures | gate: hard | gate: pulled back | plain: hard |
|---|---|---|---|---|---|
| dolomites-jpeg | 110 | 31 | 0 | 10 | 10 |
| dolomites-raw | 110 | 21 (median EV −1.33 against the camera) | 0 | 12 | 10 |
| events | 156 | 38 | 0 | 12 | 11 |
| swiss (sample of 125) | 125 | 19 (EV −0.67) | 0 | 13 | 10 |
| night | 22 | 11 | 0 | 8 | 7 |
| playraw | 30 | 9 | 0 | 9 | 8 |
| opens | 186 (3 failed to render) | 86 (shadows pushed to clip 27) | 0 | 67 | 64 |
| auto-dev | 97 | 19 | – | – | – |
| dolomites-jpeg, SAM 3 | 110 | 33 | – | – | – |
| dolomites-raw, SAM 3 | 110 | 17 | – | – | – |
| events, SAM 3 | 156 | 43 (bright pushed to clip 22) | – | – | – |
| swiss, SAM 3 | 125 | 23 | – | – | – |
| fivek, SAM 3 | 74 | 13 | – | – | – |
| playraw, SAM 3 | 30 | 4 | – | – | – |

The gate's 0 hides 9 to 86 failing exports per set (`opens` is the worst, with 27 shadows pushed to clip): the check at 1,024 pixels with the pull-back
does not see what the full-size export carries (G1). Pins: `out-engine/pins/*.json`; four of each
Dolomites set's 110 are duplicates by content. Default pixels after every ticket of this run: the
stub smoke run and 12 RAW files rendered as their own folder are byte-identical to the base tree
(a subset must be pinned from the base tree on the same subset, because the brightness consistency
works across the folder).

SAM 3 (second run, 2026-12-15): seconds per photo about 21.6 to 23.9 with segmenting about 7.3 and the
apply stage about 10.7 (sums of stage medians, under load). Gate on dolomites-raw, dolomites-jpeg,
events and night: 0 hard; pulled back 12, 8, 10, 8. Scenes read differently from the stub on 13 of 22
(night) to 61 of 106 (dolomites-jpeg); skin found on 3 of 156 events photos and 0 of 125 swiss.

Auto (unreleased, `--auto-unreleased` only, `auto.toml` unchanged), against the numbers recorded before:

| Number | Now | Before |
|---|---|---|
| Replay of the 97: first renders failing, pulled back, median distance from Simple | 46, 46, 2.73 | 61, 46, 2.71 (F66) |
| Photos over 0.3 / over 1.0 broken like-ended pairs per 10,000; sum of rates | 29 / 12; 50.1 | 29 / 12; 50.2 |
| Scene against the hand label | 73 of 97 | 79 of 85 (other set) |
| The 31 at full size: median distance, photos at 3 or more | 2.30, 13 | 3.41, 19 |
| Share of the way (the 31): frame brightness, contrast, chroma; land and sky brightness | 0 %, 1 %, 0 %; 94 %, 1 % | brightness 90 %, contrast 26 %, chroma 3 % (F63) |
| Panel, Simple against Auto, two blind sheets: photos where Auto has a fault Simple has not | 15 and 15 of 31 (12 on both); casts 3 and 3 | 24 of 31 (F66) |
| Auto's folder time over Simple's (load about 1,000) | 10.9 | 4.0 |
| Expert's edit (Play Raw, 20 of 30 aligned): distance original, Simple, Auto; share closed | 18.9, 11.7, 10.8; 34 %, 37 % | 18.7, 11.5, 5 % (F62) |

Pins (`out-engine/pins/`, private): 13 files, 2 to 186 exports each, the SAM 3 ones with the shared mask
cache. Proof: every quick pin re-rendered byte for byte (smoke 2, dolomites-12 stub 12, dolomites-12
SAM 3 12, auto-6 6). A cold SAM 3 run without the cache equals the cached one (0 levels on 12), so the
floor under SAM 3 comparisons is 0. A second model reproduced ten numbers of the baseline from the
files and found four statements to correct (a double-counted sum, the expert's aligned share, what the
timing column sums, and which held-back lists count); they are corrected in the private table.

### F132, Simple's fault check (tickets 08 to 11)

Built behind `fault_check` (off). Stub, tree `out-engine/tree/f132`, `out-engine/faultcheck/on-stub/`:

| set | failing exports off → on | tone clip flags | pulled back (strength) | review marks | median s |
|---|---|---|---|---|---|
| dolomites-jpeg | 31 → 18 | 4/1 → 0/0 | 26 (0.75: 17, 0.5: 6, 0.25: 2, 0.125: 1) | 7 → 0 | 18.7 → 20.9 |
| dolomites-raw | 21 → 15 | 0/1 → 0/0, dark made darker 1 → 0 | 28 (0.75: 13, 0.5: 7, 0.25: 5, 0.125: 2, 0: 1) | 6 → 0 | 18.8 → 27.5 |

What still fails is mostly `introduced_rgb_low_clipping` and highlight texture made at export (D4).
Open: a pulled-back photo loses its review mark even when its export still fails (ticket 10). The
timing was taken before the session's speed fix (prepared source statistics).

Every stub set (`out-engine/faultcheck/stub-table.txt`): failing exports fall on each set but `smoke`
(0), for example events 38 → 14, swiss 19 → 11, opens 86 → 66. SAM 3, tree f132,
`out-engine/faultcheck/on-sam3/`:

| set | failing exports off → on | pulled back (strength) | review marks | photos plainly different |
|---|---|---|---|---|
| night (22) | 7 → 7 | 11 (0.75: 5, 0.5: 4, 0.25: 2) | +2 | 11 |
| dolomites-raw (110) | 17 → 10 | 31 (0.75: 21, 0.5: 5, 0.25: 3, 0.125: 1, 0: 1) | −5 | 27 |
| events (156) | 43 → 13 | 64 (0.75: 47, 0.5: 16, 0.25: 1) | −6 | 52 |
| swiss (125) | 23 → 13 | 28 (0.75: 21, 0.5: 4, 0.25: 1, 0.125: 2) | +2, −2 | 26 |

The gate on dolomites-raw with the setting on: 0 dark made darker, 0 pushed into clipping, 0 hard, 0
errors. Seconds: the SAM 3 runs read cached masks in one arm and not the other, so whole-run times
do not compare; the stub medians above are the measure.

Blind sheets (pairs built from the folder runs: camera, the two exports, crops at the largest
difference; sides by seed; no held-back photo, no owner night frame), judged by a Checker told
nothing of the feature:

| sheet | on better | off better | same |
|---|---|---|---|
| stub, dolomites-raw (12) | 3 | 8 | 1 |
| stub, dolomites-jpeg (12) | 4 | 2 | 6 |
| SAM 3, dolomites-raw, swiss, events (24) | 2 | 14 | 8 |

The losses are named "too dark": the pull-back blends a failing edit toward the start, and on RAW
files the start is the darker decode, so a photo with one clipped corner loses its whole lift. The
check clears the numbers and costs the picture. Owner galleries: `out-engine/faultcheck/gallery-raw`
and `gallery-jpeg` (O1). Not done: a pull-back confined to the failing pixels or tones (a new spec).

### F134, which step did it (tickets 18 to 21)

`engine_report.py attribute` built and checked. First 12 failing rows of each Dolomites set, stub
(`out-engine/attribute/`), every row reproduced: low clipping is blamed on `op:blacks` (6 of 9
rows on RAW, 2 of 5 on JPEG); high clipping and highlight texture loss on `op:exposure` on every
such row (4 on RAW, 12 on JPEG). Counted by photo, `op:exposure` is blamed on 9 JPEG and 4 RAW
photos, `op:blacks` on 2 and 7. Ticket 21 chose `op:exposure`: the lift packs pixels just under the
knee's ceiling, which the check counts as clipped. Design `docs/plans/F134-fix.md`; ticket 22 built
it as `knee_follows_lift` (off; byte-identical off). On the 9 blamed JPEG photos: hard failures
9 → 4, pushed into clipping 3 → 1, none made darker. The gate on `dolomites-jpeg` with it on: 0
and 0, pulled back 10 → 8; on `dolomites-raw`: 0 and 0, pulled back 12 → 11. Checked (Opus): no
defect; the 0.15 nudge counts even without a lift, so bright frames that get no lift get a stronger
knee (ticket 23 to watch). Ticket 23 (stub, whole Dolomites sets): JPEG failing 31 → 19, RAW 21 →
20, gate 0 and 0; the blind sheets prefer it off (on better 1, off better 10, same 10: the sky
greyer). It stays off.

Ticket 20, the whole table (tree f134; the sub-spec's Result has it per set): every failing photo of
the stub and SAM 3 baselines blamed, stub 157 and SAM 3 136 over six sets, every export reproduced,
0 errors. `op:exposure` is blamed on 175 photos (high clipping, highlight texture loss), `op:blacks`
on 76 (low clipping); none alone 9 and 10 (check, photo) pairs, not the edit 2 and 3. Auto's 31: 14
rows; 3 checks of the first attempt were not raised again by the re-render and are left out; on
Auto's own checks the regional sky and mountain exposures lead (flat areas made uneven). The blind
Checker put the fault in the export and not in the step-out picture on 10 of 10 (bar 8).

### F135, masks without labels (tickets 24 to 28)

`engine_report.py masks` built and checked. SAM 3 run on the full sets, no sample cut: dolomites-raw
110 photos, the same with `raw_mode=preview_ev_headroom` 110, swiss-120 125, events 156, auto-dev
97; 0 failed. Table: `out-engine/masks/MASKS.md`; per-photo rows: `out-engine/masks/*.json`. Panel
(40 overlays, worst first by mirror overlap, one blind Opus Checker): `panel.verdicts.txt`,
`panel.key.json`.

*The table in short.* Mirror overlap medians (the picture against its own mirror): sky 0.99 to
1.00, mountain 0.97 to 0.98, grass 0.93 to 0.96, water 0.89 to 0.99, snow 0.86 to 0.96. Region
change medians 0.00 to 0.02. Scores just under `min_score` (within 0.05): 31 rows in 488
photo-sets, at most 7 on one concept and set (grass on events, 7 of 156); grass 16, snow 4,
mountain 4, skin 4, water 3, sky 0. Frame-edge gaps and holes: medians 0.00 to 0.01.

*Panel.* Both right 2, first only 13, second only 15, neither 10. Misses per outline (50): nothing
there 25, part missing 14, wrong thing 6, too much taken in 5, edge in the wrong place 0. The panel
is worst first, so it over-counts the hard cases.

**O7, candidate values: none, no configs folder, no run.** The bar is a concept with scores just
under `min_score` on many photos whose masks the panel called right, or one found often and called
wrong. Neither holds.
- Just under is rare: grass 16 of 488 photo-sets (3.3 %), the other concepts 0 to 4. Only 4 of the
  31 rows have an overlay (an overlay needs the mirror to find the concept; in the other 27 both
  sides miss). Of the 4: mountain 1 right, grass 1 right, snow 1 right and 1 wrong (pale scree
  taken for snow). No concept has more than one judged row. Lowering by 0.05 would add 31
  masks and the panel has judged 4 of them.
- Raising does not pay. Grass found with a score from 0.45 to under 0.50: 5 judged, 4 right and 1
  wrong. Raising would lose four right masks to drop one wrong one.
- The panel's wrong things (6) are not told apart by score: snow's are pale scree and a hazy
  mountain, found or not by the mirror, with no photo-side score above the right ones.
- The main finding is not a score. Of the 16 panel photos where the photo's own outline is empty
  ("found" false), 11 have a best score at or above `min_score` (0.54 to 0.75, snow 6, grass 5).
  They fail `min_coverage` (or the mask is empty), not `min_score`. 4 are just under (3 of them
  the mirror was right, 1 not) and 1 has no instance at all. The rows do not hold the coverage,
  so a `min_coverage` candidate cannot be sized from this data. Closed on 2026-12-16 (next).

*`min_coverage`, closed without a change (2026-12-16).* No new SAM 3 run was needed: the sidecars of
the pinned SAM 3 runs already hold each rejected concept's score and coverage. On 391 photos, 116
finds score 0.6 or more, cover 0.1 % of the frame or more, and fail `min_coverage` (held-back photos
left out). 52 were drawn and judged blind as outlines (one Opus Checker):

| Concept | Judged | Right | Right and worth editing |
|---|---|---|---|
| Skin | 12 | 10 | 9 |
| Water | 12 | 8 | 4 |
| Sky | 4 | 4 | 2 |
| Snow | 12 | 4 | 1 |
| Grass | 12 | 6 | 1 |

So the limit is right about snow and grass, the two it was suspected for. Only faces looked like a
loss: every one in this panel scoring 0.8 or more was right. A trial let a find in under `min_coverage` when it
scored 0.8 and covered 0.5 %. It found the face on all 15 photos tried and changed 0.5 to 1.9 % of
each export, by 1.5 to 4.2 levels on average there: less warmth on the face, the same brightness. Blind, the
old export was better on 3, the new one on 0, and 12 looked the same. Two of the 15 were not a
readable face (sea lions; children far away). The code was taken out again.

**O9, the lifted picture: no, ticket 28 is `wontfix`.** Test one, RAW against its camera JPEG
(dolomites, 110 photos) against the picture against its mirror: only snow is clearly lower. Median
overlap 0.60 against 0.95 (lower by 0.35, on the 5 photos where both found it), and found in one
side only on 6 of 110 (5.5 %; the mirror alone gives 4, 3.6 %). The others differ by 0.03 or less
(grass 0.93 against 0.95, water 0.86 against 0.89, sky and mountain 0.99 and 0.97 against 1.00 and
0.98) and have 0 one-sided photos in the pair. Test two, the lifted decode: snow's pair median
rises to 0.72, so the gap goes from 0.35 to 0.23, which closes 34 % of it; one-sided photos 6 to 4
(a third). On the 5 photos found in both runs the median goes 0.60 to 0.63. The rise comes from 2
photos that the lift makes found (overlap 0.91 and 0.86); the other 4 stay missed (2 with no
instance, 2 with a score of 0.70 and 0.84 that fails the coverage rule, which a lift does not fix).
Grass, water, skin and mountain do not move (grass one-sided photos 0 to 2). Both readings are under
half. Sample size: snow is found on 5 to 7 of 110 photos, so the medians are weak; the verdict
holds on the most favourable reading (unmatched medians) and the matched reading is worse. The
RAW-against-JPEG gap also holds more than tone (the camera's sharpening and colour), so the lift
could not close all of it. No sub-spec `F135-lifted-proxy.md` is written.

### F136, edges that carry a strong edit (tickets 29 to 33)

`engine_report.py stress` built and checked (29). SAM 3, 60 photos, 160 regions (30): the smaller of the
up and down clean regional steps has a median of 0.50 EV on the sky (one full stop on 47 % of skies) and
1.50 on land (89 %), with 152,150 broken like-ended pairs at one stop; the sky fails
`flat_area_made_uneven` first. F39's `snap_edges` carries a little more (sky 1.00, 55 %; pairs −28 %).
Built behind `adaptive_feather` (off; `--adaptive-feather`, 31 and 32): the mask edge widens where the
photo has no edge. On the same 60: sky 1.50 (72 %), land 1.50 (93 %), pairs 47,315 (−69 %; 0 regions
fall, 33 rise); the gate 0 and 0 on 110 photos; apply time within the 10 % bar. A blind judge of 40 crop pairs
at 300 % (today's alpha against the new, sides drawn by seed) named a fault on the new side in 2 and on
today's in 3. Under Simple, where regional edits are small, dolomites-raw and swiss render with the setting
on with 0 photos plainly different and the same failing exports (17, 23). Known limits from the code check:
the wide blur is 3 % of the long edge whatever the region's size, so a small region (100 px across) keeps
little of its edit, and a faint band can rise on land just past a real edge.

### F137, the sky between branches (tickets 34 to 36)

Closed without a build. A prototype of the three candidates (join, matte, hold) on 14 Auto photos with
cached masks: photos over 1.0 broken like-ended pairs per 10,000 went from 10 to 9 or 8 with each, short
of half. Only 12 % of the broken pairs lie between sky and land, so removing all of them gives 10 → 8 at
best; 68 % lie between land and water, mountain or grass, which F138's neighbour limit takes up.
Tickets 35 and 36 are `wontfix`. Spec: [F137](F137-sky-between-branches.md).

### F138, a fit that trades (tickets 37 to 40)

Built behind `[fit]` (`hold`, `loss`) and `neighbour_ev` in `auto.toml`, Auto only; Simple's pins unchanged.
Packaged: `hold = "range"`, `loss = "plain"` (neutral; `width` was measured and set back), `neighbour_ev = 0.5`.
Replay of the 97: pulled back and first renders failing 46 → 26, median distance from Simple 2.73 → 2.36,
photos over 1.0 broken pairs 12 → 3. The 31 at full size: contrast 1 % → 26 % of the way (bar 25 %: met; 8 % on the replay of the 97, bar 50 %: missed),
brightness on the sky 4 % (bar 90 %). Two blind sheets: Auto's faults 15 and 15 → 10 and 12, hard edges and
blotches 0, colour casts 3 and 3 → 5 and 5 (bar: fewer). The acceptance is not met. Details:
[F138](F138-fit.md#result).

### F140, measured noise (tickets 44 to 46)

Built behind `measured_noise` (off; hidden in the app); `noise_levels` is not sent to the AI refine
(O23). Checker: no defect; the estimate costs about 10 ms on a 22 MP frame. SAM 3, tree f140, three arms
(`base`, `iso` = `denoise` on, `measured` = `denoise` and `measured_noise`), on the night set (22), the
swiss frames at ISO 10,000 and more (6) and 20 frames whose ISO reads 0 (`out-engine/noise/NOISE.md`;
grain is F7's measure in flat dark patches, from the exports):

| Measure | base | iso | measured | Bar |
|---|---|---|---|---|
| Night: grain after the edit (source 2.64 levels), frames no noisier than the source | 4.91, 0 of 22 | 4.54, 5 | 4.27, 3 | no higher: missed |
| Detail kept, median (night / swiss / ISO 0) | 1.00 | 1.00 | 0.99 / 1.00 / 0.995 | 95 %: met |
| Strength against `iso`, frames with a known ISO | – | – | median difference 0, 20 of 28 within 10 | within 10: met |
| ISO-0 frames as noisy as a known frame: that frame's reduction and gentler sharpening | 0 | 0 of 9 | 9 of 9 | met |
| The gate: hard, dark made darker | 0, 0 | 0, 0 | 0, 0 | met |
| Blind crop sheet, `measured` against `iso` (20 frames) | | | better 10, same 10, worse 0 | |

The shadow lift on night frames adds more grain than either arm removes, so the export stays noisier
than the source; the measured estimate decides as the ISO rule does where the ISO is known and gives
frames without one a reduction the ISO rule cannot.

### F141, the night trial (ticket 47)

All eight arms (stub and SAM 3, `gentle_nights` and `denoise` off and on), the 22 frames of the night
set, no frame shown (`out-engine/night/NIGHT.md`). On the 11 tuning frames the rule calls night frames,
`gentle_nights` brings the median EV against the camera from +0.81 to +0.13 (SAM 3) and the sky's lift
from 2.29× to 1.59×, as F71's prototype said; the share under the shadow level rises 7.9 % → 12.0 %,
review marks 2 → 5 of 11, failing exports 4 → 8. The gate reads 0 hard and 0 dark-made-darker in all
eight arms. Three blind sheets of the 16 tuning originals: better / same / worse 3 / 5 / 8 (stub),
2 / 5 / 9 (SAM 3), 5 / 5 / 6 (both sides with noise reduction); crushed black decides most losses.
`denoise` gives 0 to 12 of the 16 (its strength follows ISO). Written into F71 as a dated addition.

### F142, output sharpening (tickets 48 to 50)

Closed without a build. Twelve photos, stub: sharpening's edge gain is 1.33 levels at full size and
1.26 at 2,048 pixels (share kept 1.00 at the median); sharpening after the resize would give 1.40.
The bar (under a quarter kept, or under one level) is not met. Tickets 49 and 50 are `wontfix`.

### F143, tuning values out of Python and the AI refine's fallback (tickets 51 to 55)

Built: seven values in config (51), SAM 3's thresholds in config (24), the fallback record (52, 53),
all checked (54); default pixels unchanged. Ticket 55 on two sets: found regions left unedited are
rare under SAM 3 (1 or 2 of 110); the stub reads `people` for 51 (RAW) and 59 (JPEG) of 106 unique
mountain photos that SAM 3 reads as landscape (evidence for O3).

### F133

**Each waiting setting alone, then together (tickets 14 to 16).** Stub finder, dolomites-raw, tree
`base`, against the baseline (21 failing exports, review marks 6, gate 0). Each arm passes when the
gate stays 0 and failing exports and review marks are no worse:

| Result | Arms |
|---|---|
| pass | `highlight_detail`, `raw_recover`, both together, the RAW lift (`raw_mode = preview_ev_headroom`: EV against the camera −1.33 → −0.80), `snap_edges`, `gentle_nights` (no night photo in the set), the `natural_clean` look (failing 21 → 17), `denoise`; one white balance across a group passes on the export check only |
| fail | `levels` (one more shadow clip), `highlight_hold` (review marks 6 → 18), `consistency = bursts` (failing 21 → 23), lens colour fringes (one more lost highlight texture), `fast_analysis` (59 of 110 RAW exports written at half size: a defect, listed for the owner) |

The bundle of the passing arms (without the white balance arm): the gate 0 on dolomites-raw with every
setting on; failing exports 21 → 18 and 19 → 13 (swiss), review marks 8 → 3 and 5 → 6. In the seven
bursts of `events`, the brightness spread inside a burst falls from 0.23 to 0.06 EV.

Blind sheets of the bundle against Simple today (SAM 3, 24 photos that differ plainly, camera as the
reference; two sheets, each with its own blind judge): the bundle is the better photograph on 19 and
13 of 24, worse on 5 and 11; both judges agree on 13 better and 5 worse. All 5 are "too flat", and the
RAW lift alone causes it (on those photos it lifts the 5th percentile by 13 levels and narrows the
middle spread by 11, almost all of the bundle's +15 and −13). The gallery for O2 is built and not voted.

**What holds the lift of a RAW file (ticket 17, G7).** Evidence: not two folder runs (ticket 14
was time-boxed and wrote none) but the base sidecars
`out-engine/baseline/stub/dolomites-raw/*.autoedit.json` (110 RAW files, default settings, stub
finder), the base gate `out-engine/baseline/stub/dolomites-raw.gate.json` and the `rawlift` arm's
gate `out-engine/bundle/runs/rawlift/gate.json`. Script and full output:
`out-engine/bundle/t17/analyse.py`, `result.txt`, `rows.json`.

The rule, recomputed from each sidecar's statistics, reproduces the sidecar's `exposure` (rule ×
intensity 0.8 + the folder's batch-normalize bias, ±0.15) and `shadows_ev` on 110 of 110. From the
base gate's own source statistics it reproduces the gate's `exposure` on 107 (0060 was pulled back to
factor 0, which clears the settings; 0032 and 0046 were given another scene in the gate than in the
folder run). The `rawlift` gate keeps only the undeveloped source's statistics, so there the holding
term is read off the gate's `exposure`: at the floor, at the cap, under 0.25 (the headroom term never
is) the ask, otherwise the headroom. Six photos rendered with `--raw-mode preview_ev_headroom` from
the frozen tree (`out-engine/bundle/t17/out`) all read headroom both ways.

| holding term | base: photos | EV it withholds (median) | EV vs camera (median) | dark foreground | rawlift: photos | EV vs camera | dark foreground |
|---|---|---|---|---|---|---|---|
| the ask (60 % of the way to 0.45) | 31 | 0.18, the 40 % left | −1.56 | 3 | 17 | −0.70 | 0 |
| the cap (1.0, 0.8 for people) | 17 | 0.58 (0.25 if the cap alone went) | −0.83 | 7 | 2 | +2.65 | 2 |
| the headroom | 61 | 0.76 | −1.28 | 15 | 69 | −0.83 | 7 |
| the floor (the ask is negative) | 1 | 0 | −1.24 | 0 | 22 | −0.71 | 0 |
| all | 110 | ask 0.99 → rule 0.30 → after intensity 0.24 | −1.33 | 25 | 110 | −0.80 | 9 |

Dark foreground: the bottom band's median below 0.20 in the export (the gate's
`out_bottom_below_020`). On top of the rule, in the base gate: the intensity takes a median 0.06 EV
of the exposure and 0.06 of the shadow lift; the shadow lift adds a median 0.24 (0.58 on the 25 dark
foregrounds, against 1.45 EV the caps denied them); the gate pulled back 12 photos (14 under
`rawlift`) at a median 0.25 EV each at the foreground median (from the blend factor and the
source's median, an estimate). The same photos, base → `rawlift`: those the cap held go from −0.83 to
−0.06 against the camera, those the ask held from −1.56 to −0.70, those the headroom held only from
−1.28 to −0.94.

**Decision: a term of the rule, the headroom.** The decode (O2's RAW lift) is the bigger lever (−1.33
→ −0.80 EV, dark foregrounds 25 → 9) and settles the cap, but the headroom term is the smallest on
61 photos and still on 69 after the decode, and holds 15 of the 25 dark foregrounds and 7 of the 9
left. The cap is not worth a candidate (17 photos, 2 after the decode). The ask holds photos whose
foreground is not dark; their gap to the camera is the 0.45 target against the camera's brighter
curve, a matter of taste. The headroom term itself cannot be widened without pushing highlights into
clipping (the knee already lends 0.3 EV). Its outlet is the black-pinned shadow lift, which by its
comment takes "the part of the foreground exposure ask that the highlight headroom denied" but by its
expression takes half of it. Candidate `out-engine/bundle/configs/shadowpass/`: a copy of `base`
with the factor of `shadows_ev` raised from 0.5 to 1.0 (the same expression in its three scene
blocks; the 1.5 clamp kept). Computed, not rendered: the shadow lift of the dark foregrounds goes
from 0.58 to 1.16, and 101 of 110 photos get more (median +0.23). **Not run**: next, ticket 17's
proving command with `CANDIDATE=shadowpass`, then ticket 14's commands; it is dropped if the gate
reads other than 0 and 0 or it pulls back more than base's 12; a judged sheet and the owner's row
follow only if it differs plainly. The default rule is unchanged.

Run on 2026-12-14 as a folder run (the gate takes no configs folder), stub, `dolomites-raw`, against
the baseline's exports: exports failing the pixel check 21 → 16; dark made darker 1 → 1; shadows
pushed to clip 1 → 1; median EV against the camera −1.38 → −1.36; bottom band median 0.274 →
0.286; dark foregrounds (bottom band under 0.20) 24 → 19; 40 of 106 exports plainly different;
review marks unchanged. A blind sheet of the 12 most changed photos (sides at random, one Opus
judge told nothing): the candidate preferred on 11, five of them narrowly, for foregrounds the base
leaves darker and muddier; the base once, where the candidate looks lifted and grey. One judge on
one set: the owner's row is O24. Its gate is not yet measured. Files: `out-engine/bundle/runs/shadowpass/` (`ships.json`,
`compare.json`).
