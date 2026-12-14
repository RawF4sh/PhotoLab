# 32. Build the outline that carries a stop

Status: ready-for-agent
Blocked by: 31
Spec: [F136 sub-spec](../F136-edges.md) (written by ticket 31), programme [F131](../F131-engine-programme.md)
Who: Builder (Sonnet, high)

## What to build

What the sub-spec says, and nothing it does not say: the chosen change to `build_alpha`, behind a
run setting that is off, with its keys under `[masks]` in `rules.toml`.

## Files

`src/autoedit/edit/mask.py`, `src/autoedit/edit/apply.py` (only if the sub-spec names it),
`src/autoedit/pipeline.py` (handing the setting on), `src/autoedit/configs/rules.toml`,
`src/autoedit/contract.py`, `src/autoedit/cli.py`, `src/autoedit/configs/defaults.toml`,
`src/autoedit/configs/settings.toml`, the settings snapshot, `tests/test_mask_feather.py`,
`tests/test_edge_masks.py`, `CHANGELOG.md`.

Not touched: `edit/ops.py`, `quality.py`, `configs/quality.toml`, the order of the stages. Not
beside any other ticket that adds a run setting.

## Proving command

`PYTHONPATH=src python3 -m pytest tests/test_mask_feather.py tests/test_edge_masks.py tests/test_settings_schema.py tests/test_render_path.py -q`,
then `AUTOEDIT_PROFILE= PYTHONPATH=src .venv/bin/python scripts/engine_report.py stress out-engine/sets/stress out-engine/edges/built.json --backend sam3 --set NAME=true`
with the setting's name.

## Done when

- The sub-spec's tests pass. With the setting off `build_alpha` returns what it returned (a test
  holds the bytes), and the quick pins read 0 changed.
- With the setting on, the stress table meets the sub-spec's numbers on the 60 photos.
- A 22 MP render takes at most 10 % longer with the setting on (the apply stage's time in the
  sidecar, the median of twelve photos).
- `PYTHONPATH=src python3 tests/run_all.py` and `PYTHONPATH=src .venv/bin/python tests/run_all.py`
  are green and the tests stay pytest-collectable; the changed files compile under Python 3.11.
- `autoedit run ./test-corpus ./out --backend stub` completes, with images byte-identical to
  before.
- The tone gate reads 0 and 0 with the defaults and with the setting on.
- `python3 scripts/check_public_repo.py` passes. CHANGELOG updated.
- No git writes: the owner gets a commit block.

## Comments

None yet.
