# 51. Seven tuning values out of `pipeline.py`

Status: done
Blocked by: 06
Spec: [F131](../F131-engine-programme.md), sub-feature F143. The spec's F143 section is the Planner's word for this ticket: the keys, their values and the fallback are fixed there and below.
Who: Builder (Sonnet, medium)

## What to build

Seven tuning values are literals in `src/autoedit/pipeline.py`. Rules are data (invariant 2), so
each becomes a key of config, read once in `Pipeline.build`, with today's literal as the fallback
when the key is absent. No pixel changes.

| In `pipeline.py` today | Key | File |
|---|---|---|
| `red = 0.35 if baction == "fail" else 0.55` | `fail_strength = 0.35`, `reduce_strength = 0.55` under `[banding.remedy]` | `rules.toml` |
| `quality_score = min(quality_score, 0.80 if baction == "reduce" else 0.70)` | `reduce_score_cap = 0.80`, `fail_score_cap = 0.70` under `[banding.remedy]` | `rules.toml` |
| `downscale_long_edge(…, 1280)` for the banding measure, in three places | `metric_long_edge = 1280` under `[banding.remedy]` | `rules.toml` |
| `0.02 + 0.10 * min(1.0, max(0.0, palette_arg[1]))` and the plain `0.02` | `neutral_allowance = 0.02`, `palette_neutral_allowance = 0.10` under `[guard]` | `rules.toml` |
| `finish_strength = min(float(cfg.reference_strength), 0.72)` | `max_finish_strength = 0.72` under `[reference]` | `rules.toml` |
| `_vertical_band_alpha(…, top=0.48, peak=0.70, bottom=0.93)`, in two places | `band_top = 0.48`, `band_peak = 0.70`, `band_bottom = 0.93` under `[reference]` | `rules.toml` |
| `limits["exposure"] = min(2.0, limits.get("exposure", 2.0))` (a JPEG, an 8-bit picture, or a RAW file without noise reduction) | `lift_cap = 2.0` under `[auto]` | `auto.toml` |

Each key gets one line of comment in the TOML saying what it does, taken from the code around
the literal.

Five things to hold to:

- Read each table with `rules.block(rules, NAME, DEFAULTS, RANGES)`, the helper `[backdrop]` is
  read with: an absent table or key gives the default, and a value out of its range stops the run
  before a photo is read. The defaults are today's literals. That is why the band is three plain
  numbers and not a list.
- `[banding.remedy]` is a table of its own on purpose. `Pipeline.build` hands every number under
  `[banding]` to `edit/banding.py`; a nested table is not a number, so what that protected file
  receives stays exactly as it is. A test holds it.
- `[reference]` is a new top-level table of `rules.toml`. `rules.load` returns the file's tables
  as they are and a scene is looked up by its name, so a new table is not read as a scene. Search
  the scripts and the tests for anything that walks every table of the file, and say what was
  found.
- `[auto] lift_cap` goes through the loader in `styles.py::load_auto`, which checks its keys.
  `auto.toml` is loaded for every style with a goal, Auto and a saved Style alike, and the cap
  holds for both, as today. Unlike `white_hold`, which the loader demands, this key is optional:
  an `auto.toml` frozen before this ticket must still load and mean 2.0.
- `[guard]` already holds `max_chroma_increase`; the two new keys sit beside it.

## Files

`src/autoedit/pipeline.py`, `src/autoedit/configs/rules.toml`, `src/autoedit/configs/auto.toml`,
`src/autoedit/styles.py` (the loader's check of one key), `src/autoedit/rules.py` (only if a
non-scene table must be named there), `tests/test_banding.py`, `tests/test_reference.py`,
`tests/test_rules.py`, `tests/test_styles.py`, `CHANGELOG.md`.

Not touched: `edit/banding.py`, `edit/gates.py`, `quality.py`, `configs/quality.toml`. Not beside
tickets 09 and 24, which edit `pipeline.py` too.

## Proving command

`PYTHONPATH=src python3 -m pytest tests/test_banding.py tests/test_reference.py tests/test_rules.py tests/test_styles.py tests/test_pipeline.py -q`,
then the full pins, and one run with a frozen configs folder of an earlier loop:
`AUTOEDIT_PROFILE= PYTHONPATH=src .venv/bin/python -m autoedit.cli run out-engine/sets/dolomites-12 out-engine/values/old-configs --backend stub --workers 1 --configs-dir out-loop/iter-final/configs`
before and after the change (two output folders), compared with `engine_report.py compare`. If
that folder does not load under today's tree before the change either, say so and take the
newest configs folder under `out-loop/` or `out-webloop/` that does.

## Done when

- Tests: each key is read; a `rules.toml` and an `auto.toml` without the keys give today's
  values; a changed value reaches the place it is used (one test per key, on made-up pictures);
  the dictionary handed to `banding.assess` is what it was.
- The full pins read 0 changed, Auto's among them.
- The run with the earlier loop's configs folder gives the same pixels before and after (maximum
  difference 0).
- `PYTHONPATH=src python3 tests/run_all.py` and `PYTHONPATH=src .venv/bin/python tests/run_all.py`
  are green and the tests stay pytest-collectable; the changed files compile under Python 3.11.
- `autoedit run ./test-corpus ./out --backend stub` completes, with images byte-identical to
  before.
- `python3 scripts/check_public_repo.py` passes. CHANGELOG updated.
- No git writes: the owner gets a commit block. A Checker reviews the diff in ticket 54.

## Left out

The module constants of `edit/ops.py`. F50 chose them as constants on purpose, and that file is
a protected area.

## Comments

- 2026-12-14: Built: [banding.remedy], [guard] neutral allowances, [reference] and [auto] lift_cap read with today's literals as defaults; 14 tests. Stub, Auto and reference smoke renders byte-identical to tree/base; both suites green. The quick pins wait for ticket 06.
- 2026-12-14: Nothing walks every table of rules.toml (rules.load returns tables as they are; scenes are looked up by name; the one data.items() loop in scripts/auto_pairs.py reads another file). out-loop/iter-final/configs loads under the new tree and renders the smoke photos byte-identical before and after.
