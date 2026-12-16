# 39. Build the limit for regions that touch

Status: done
Blocked by: 38
Spec: [F138 sub-spec](../F138-fit.md), programme [F131](../F131-engine-programme.md)
Who: Builder (Sonnet, medium)

## What to build

`neighbour_ev` under `[limits.landscape]` in `auto.toml`: after the fit, two regions that touch
are not left further apart in exposure than this many stops; the sub-spec says which of the two
gives way and how the frame's own exposure counts. Absent, there is no limit and the fit is
today's. Skip this ticket if the sub-spec dropped the key: then set it to `wontfix`.

"Touch" is read from the arbitrated label map: two regions whose pixels are neighbours along more
than the sub-spec's share of the shorter outline.

## Files

`src/autoedit/edit/style_target.py` (`bound_fit` or beside it), `src/autoedit/configs/auto.toml`,
`src/autoedit/styles.py` (the loader's bounds for the key), `tests/test_style_target.py`,
`CHANGELOG.md`.

## Proving command

`PYTHONPATH=src python3 -m pytest tests/test_style_target.py tests/test_styles.py -q`, then the
replay of ticket 38 into `out-engine/fit/built-39`.

## Done when

- Tests: two regions that touch and were fitted 2 EV apart end within the limit; two that do not
  touch are left alone; without the key the result is bit for bit today's; a saved Style ignores
  the key.
- In the replay no photo has regions that touch further apart than the limit, and photos pulled
  back did not rise against ticket 38's replay.
- Simple's quick pins read 0 changed.
- `PYTHONPATH=src python3 tests/run_all.py` and `PYTHONPATH=src .venv/bin/python tests/run_all.py`
  are green and the tests stay pytest-collectable; the changed files compile under Python 3.11.
- `autoedit run ./test-corpus ./out --backend stub` completes, with images byte-identical to
  before.
- `python3 scripts/check_public_repo.py` passes. CHANGELOG updated.
- No git writes: the owner gets a commit block.

## Comments

- 2026-12-14: Built with ticket 38 (Sonnet): NEIGHBOUR_TOUCH 0.10, touching, exposure_gaps, limit_neighbours after the first bound_fit; [limits.landscape] neighbour_ev = 0.5 (loader: above 0, at most 6, landscape only); a saved Style ignores it; audit.auto[neighbours] only when set. 12 new tests (with 38's) green on both Pythons; without the key bit for bit today's (fixture frozen from HEAD). Replay (tree f138, SAM 3, 97; built-39b carries the neighbour record, one report line added to scripts/engine_report.py's replay record): 91 photos with touching pairs, largest gap 0.50 EV, 0 over the limit. Against ticket 38's replay: pulled back 41 -> 26, first renders failing 41 -> 26, median distance 3.03 -> 2.36, pair photos 28/12 -> 9/3. Simple's quick pin (dolomites-12 stub) 12/12 same. Full suites green (1726 / 1732).
