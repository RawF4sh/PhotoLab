# 38. Build the fit's hold, loss and second sweep

Status: done
Blocked by: 37
Spec: [F138 sub-spec](../F138-fit.md) (written by ticket 37), programme [F131](../F131-engine-programme.md)
Who: Builder (Sonnet, high)

## What to build

The keys `hold`, `loss` and `sweeps` under `[fit]` in `auto.toml`, as the sub-spec defines them,
and only those the sub-spec kept. At their neutral values (`"start"`, `"plain"`, `1`) the fit is
today's, to the bit; an `auto.toml` without the `[fit]` table loads and means those values. The packaged `auto.toml` gets the sub-spec's first values. The keys reach
Auto's own goals; a saved Style's fit is today's at any value.

## Files

`src/autoedit/edit/style_target.py`, `src/autoedit/configs/auto.toml`, `src/autoedit/styles.py`
(the loader reads and checks the keys), `src/autoedit/pipeline.py` (handing them to the fit),
`tests/test_style_target.py`, `tests/test_scene.py`, `CHANGELOG.md`.

Not beside tickets 35, 39 and 42.

## Proving command

`PYTHONPATH=src python3 -m pytest tests/test_style_target.py tests/test_scene.py tests/test_auto_release.py tests/test_styles.py -q`,
then `AUTOEDIT_PROFILE= PYTHONPATH=src .venv/bin/python scripts/engine_report.py replay out-engine/sets/auto-dev out-engine/fit/built-38 --style auto --set auto_unreleased=true --backend sam3`

## Done when

- Tests on made-up pictures:
  - with every key neutral, `fit` returns what it returned before, for the cases the existing
    tests hold and for three new ones (same settings, same moves, same refusals);
  - `hold = "range"`: a measure that starts inside its range and is pushed about by another
    control, yet stays inside, moves its own control by nothing;
  - `loss = "width"`: a measure with a narrow range and one with a wide range, equally far out in
    widths, are traded evenly;
  - `sweeps = 2`: a case where the first control stops early because of a later measure ends
    nearer its goal than with one sweep;
  - the loader refuses an unknown value; a saved Style's fit ignores the keys.
- With every key neutral in a copy of the configs: Auto's pins read 0 changed. Simple's quick
  pins read 0 changed with the packaged values.
- The replay's summary is no worse than the sub-spec's prototype on photos pulled back and on
  first renders that fail.
- `PYTHONPATH=src python3 tests/run_all.py` and `PYTHONPATH=src .venv/bin/python tests/run_all.py`
  are green and the tests stay pytest-collectable; the changed files compile under Python 3.11.
- `autoedit run ./test-corpus ./out --backend stub` completes, with images byte-identical to
  before.
- `python3 scripts/check_public_repo.py` passes. CHANGELOG updated.
- No git writes: the owner gets a commit block.

## Comments

- 2026-12-14: Built (Sonnet) per F138: [fit] hold (start | range) and loss (plain | width) in style_target.fit/_loss, read and checked by load_auto, handed to Auto's own goals only (not a saved Style's); packaged auto.toml hold = range, loss = width. sweeps was dropped by the sub-spec: not built, and the loader refuses it (this ticket's sweeps test does not apply). Tests: 12 new (with 39's) plus a session test of a touching pair under the threshold (Checker finding); 26/26 in test_style_target on both Pythons; neutral fit = HEAD's fit on six made-up pictures (fixture re-derived from HEAD by the Checker). Neutral configs copy: Auto on auto-6 (SAM 3) 6/6 byte-identical to tree base's pin run; stub Auto smoke identical. Simple's quick pin 12/12 same. Replay (tree f138, neighbour_ev removed, SAM 3, 97): pulled back 46 -> 41, first renders failing 46 -> 41; on the prototype's 12: 8 and 8, equal to the prototype's hold+loss arm. Full suites green (1726 / 1732). Opus Checker: no blocking defect.
