# 22. Build the fix for the step the table names

Status: done
Blocked by: 21
Spec: [F134 fix](../F134-fix.md) (written by ticket 21, if it finds a step to fix), programme [F131](../F131-engine-programme.md)
Who: Builder (Sonnet, high)

## Triage

Ticket 21 sets this to `ready-for-agent` when a step is blamed for more than five photos of a
set, and to `wontfix` otherwise. Until then nothing here is built.

## What to build

What `docs/plans/F134-fix.md` says, and nothing it does not say: the change to one op or one
rule, behind a run setting that is off, with its tests.

## Files

Those the design names, among: `src/autoedit/edit/ops.py`, `src/autoedit/configs/rules.toml`,
`src/autoedit/configs/looks.toml`, `src/autoedit/pipeline.py` (reading the setting only),
`src/autoedit/contract.py`, `src/autoedit/cli.py`, `src/autoedit/configs/defaults.toml`,
`src/autoedit/configs/settings.toml`, the settings snapshot, `tests/test_ops.py`,
`tests/test_ops_phase2.py`, `tests/test_rules.py`, `CHANGELOG.md`.

Not touched: `quality.py`, `configs/quality.toml`, `edit/gates.py`, the order of the stages.

## Proving command

The one the design names; at least
`PYTHONPATH=src python3 -m pytest tests/test_ops.py tests/test_ops_phase2.py tests/test_rules.py tests/test_settings_schema.py -q`.

## Done when

- The design's tests pass: the math test, the golden test, the identity.
- With the setting off: the quick pins read 0 changed.
- `PYTHONPATH=src python3 tests/run_all.py` and `PYTHONPATH=src .venv/bin/python tests/run_all.py`
  are green and the tests stay pytest-collectable; the changed files compile under Python 3.11.
- `autoedit run ./test-corpus ./out --backend stub` completes, with images byte-identical to
  before.
- `PYTHONPATH=src python3 scripts/tone_report.py curated-dolomites-summer-2026/selected_raw --render --fail-on-regression`
  reports 0 and 0, and again with the new setting on (`--set NAME=true`).
- `python3 scripts/check_public_repo.py` passes. CHANGELOG updated.
- No git writes: the owner gets a commit block.

## Comments

- 2026-12-14 (ticket 21): ready. The fix is a rule, not op math: `edit/ops.py` is not touched. The files and tests are in [F134 fix](../F134-fix.md).

- 2026-12-14: Built from docs/plans/F134-fix.md: knee_follows_lift (off), three opt-in rule blocks for highlight_rolloff, the flag, a visible setting in group quality; golden test over three scenes. Off: test-corpus byte-identical to tree f141, sidecars differ only in run_config and config_digest. On, the 9 blamed JPEG photos: byte-identical to the design's prototype; pixel check hard failures 9 -> 4, pushed into clipping 3 -> 1, dark made darker 0. Help text shortened to fit the 140-character limit.
