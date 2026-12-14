# 12. A sheet arm can carry a run file

Status: done
Blocked by: 07
Spec: [F131](../F131-engine-programme.md), sub-feature F133
Who: Builder (Sonnet, medium)

## What to build

A configs folder cannot switch noise reduction on: `cli.py::load_run_config` drops `denoise` when
only the folder's `defaults.toml` names it, so that a Style's own setting can win. The contact
sheet and the owner's gallery take configs folders only, so today neither can show noise
reduction. Three later sheets need it (F133, F140, F141).

The loader is not changed (that is O5, the owner's). Instead the two sheet tools read a run file:

- `scripts/contact_sheet.py`, panel mode: when a configs folder holds `run.toml`, it is handed to
  `load_run_config` as the run file (`config`), so what it names counts as chosen. Without the
  file nothing changes.
- `scripts/blindtest.py::make_config`: the same.
- The contact sheet's cache name (`_config_id`) already reads every `.toml` of the folder; a test
  holds it to that.

## Files

`scripts/contact_sheet.py`, `scripts/blindtest.py`, `tests/test_contact_sheet.py`,
`tests/test_blindtest.py`. Nothing in `src/`.

## Proving command

`PYTHONPATH=src python3 -m pytest tests/test_contact_sheet.py tests/test_blindtest.py -q`

## Done when

- Tests: a copy of the configs with `run.toml` holding `[run]` and `denoise = true` gives a run
  config with `denoise` on, in both tools; without the file the config is what it was; a
  `defaults.toml` that says `denoise = true` still loads with it off (the loader is unchanged);
  two folders that differ only in `run.toml` get different cache names.
- `PYTHONPATH=src python3 tests/run_all.py` and `PYTHONPATH=src .venv/bin/python tests/run_all.py`
  are green and the tests stay pytest-collectable; the files compile under Python 3.11.
- `autoedit run ./test-corpus ./out --backend stub` completes, with images byte-identical to
  before.
- `python3 scripts/check_public_repo.py` passes. The scripts' docstrings say what `run.toml` does.
- No git writes: the owner gets a commit block.

## Comments

- 2026-12-14: Built: a configs folder holding run.toml hands it to load_run_config in contact_sheet.py (panel) and blindtest.py; 3 tests. The loader is unchanged (O5).
