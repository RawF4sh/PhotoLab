# 09. Build Simple's fault check

Status: done
Blocked by: 08
Spec: [F132 sub-spec](../F132-simple-fault-check.md) (written by ticket 08), programme [F131](../F131-engine-programme.md)
Who: Builder (Sonnet, high)

## What to build

What the sub-spec says, and nothing it does not say. In short: a run setting `fault_check`, off
by default. With it on, Simple's edit is judged by `quality.assess_pixels` as the sub-spec
defines, a photo that fails is pulled back to the strength that passes, the reason goes to
`notes` and `audit`, and a photo with the user's own work is reported and left alone.

The setting follows the pattern of the other opt-ins: a field of `RunConfig`, the flag
`--fault-check` in `cli.py`, a description in `configs/settings.toml`, `fault_check = false`
under `[run]` in `configs/defaults.toml`.

## Files

`src/autoedit/pipeline.py`, `src/autoedit/contract.py`, `src/autoedit/cli.py`,
`src/autoedit/configs/defaults.toml`, `src/autoedit/configs/settings.toml`,
`tests/test_fault_check.py` (new), `tests/test_quality_pixels.py`, the settings snapshot under
`tests/snapshots/`, `CHANGELOG.md`.

Not touched: `src/autoedit/quality.py`, `src/autoedit/configs/quality.toml`,
`src/autoedit/edit/gates.py`, `src/autoedit/edit/ops.py`, the order of the stages. Not beside
tickets 24 and 51, which edit `pipeline.py` too.

## Proving command

`PYTHONPATH=src python3 -m pytest tests/test_fault_check.py tests/test_quality_pixels.py tests/test_pipeline.py tests/test_settings_schema.py tests/test_defaults.py tests/test_cli.py -q`

## Done when

- Tests, on made-up pictures:
  - a photo whose edit fails a check is pulled back with the setting on and then passes; the
    sidecar holds the note, the strength kept and the failing check;
  - with the setting off the same photo's export is byte-identical to today's;
  - a photo with an adjustment by hand is reported and not pulled back;
  - a photo whose source already fails the check is not pulled back for it;
  - under Auto with the setting off, the sidecar's `audit.auto` is unchanged.
- `apply_ops({})` is still the identity (its test is green), and `git diff --stat` shows no
  change in the files listed as not touched.
- The quick pins: 0 changed (`out-engine/pins/README.md` has the commands).
- `PYTHONPATH=src python3 tests/run_all.py` and `PYTHONPATH=src .venv/bin/python tests/run_all.py`
  are green and the tests stay pytest-collectable; the changed files compile under Python 3.11.
- `autoedit run ./test-corpus ./out --backend stub` completes, with images byte-identical to
  before; with `--fault-check` it completes too.
- `PYTHONPATH=src python3 scripts/tone_report.py curated-dolomites-summer-2026/selected_raw --render --fail-on-regression`
  reports 0 and 0, and again with `--set fault_check=true`.
- `python3 scripts/check_public_repo.py` passes. CHANGELOG updated.
- No git writes: the owner gets a commit block.

## Comments

- 2026-12-14: Built from docs/plans/F132-simple-fault-check.md: fault_check (off) judges Simple's full-size render and blends a failing one toward the source; audit.fault_check and one note; 11 tests. Off: stub smoke byte-identical, only audit.run_config.fault_check added. After the check (ticket 10): the blend reuses the source's prepared statistics (speed), and the note says how much of the edit was kept.
