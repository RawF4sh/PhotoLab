# 35. Build the sky between branches

Status: wontfix
Blocked by: 34
Spec: [F137 sub-spec](../F137-sky-between-branches.md) (written by ticket 34), programme [F131](../F131-engine-programme.md)
Who: Builder (Sonnet, high)

## What to build

What the sub-spec says, and nothing it does not say: the change to how Auto's regions are made,
behind one key under `[auto]` whose neutral value gives today's regions exactly. It reaches
Auto's own goals only. Simple does not use these regions, and a saved Style keeps today's.

## Files

`src/autoedit/segment/resolve.py`, `src/autoedit/pipeline.py` (the one call of
`landscape_regions`), `src/autoedit/configs/auto.toml`, `src/autoedit/styles.py` (the loader's
check of the new key), `tests/test_resolve.py`, `tests/test_scene.py`, `CHANGELOG.md`.

Not beside tickets 38, 39 and 42, which edit `auto.toml` and `styles.py` too.

## Proving command

`PYTHONPATH=src python3 -m pytest tests/test_resolve.py tests/test_scene.py tests/test_styles.py tests/test_local_styles.py -q`,
then `AUTOEDIT_PROFILE= PYTHONPATH=src .venv/bin/python scripts/engine_report.py replay out-engine/sets/auto-dev out-engine/lattice/built --style auto --set auto_unreleased=true --backend sam3`

## Done when

- Tests on made-up pictures: a sky behind a lattice ends in the sky's region with the key on and
  in the land's with it at its neutral value; a textured area that only resembles the sky stays
  where it was; every pixel has one region; a saved Style's regions are today's at any value of
  the key.
- With the key at its neutral value: Auto's pins read 0 changed. With the packaged value:
  Simple's pins read 0 changed (the quick pins, `auto-6` excepted and named).
- The replay's summary meets the sub-spec's numbers.
- `PYTHONPATH=src python3 tests/run_all.py` and `PYTHONPATH=src .venv/bin/python tests/run_all.py`
  are green and the tests stay pytest-collectable; the changed files compile under Python 3.11.
- `autoedit run ./test-corpus ./out --backend stub` completes, with images byte-identical to
  before.
- `python3 scripts/check_public_repo.py` passes. CHANGELOG updated.
- No git writes: the owner gets a commit block.

## Comments

- 2026-12-14: F137 closed in ticket 34 with no candidate meeting the acceptance numbers (docs/plans/F137-sky-between-branches.md).
