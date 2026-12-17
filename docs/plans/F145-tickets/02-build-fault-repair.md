# 02. Build the repair

Status: wontfix
Closed 2026-12-16 by ticket 01's no-go.
Blocked by: 01
Spec: [F145](../F145-repair-where-it-fails.md)
Who: Builder (Sonnet, high)

## Triage

`ready-for-agent` when ticket 01's sheets pass, `wontfix` when they do not.

## What to build

The run setting `fault_repair`, off, exactly as the spec's Design says, with any value ticket 01 changed. With it on,
a finished photo that fails one of the five placed checks is repaired there and nowhere else.

## Files

`src/autoedit/quality.py`, `edit/gates.py`, `pipeline.py`, `contract.py`, `cli.py`, `configs/rules.toml`,
`configs/defaults.toml`, `configs/settings.toml`, `tests/test_fault_repair.py`, `tests/test_cli.py`,
`tests/snapshots/settings_schema.json`, `CHANGELOG.md`.

Not touched: `edit/ops.py`, `edit/banding.py`, `configs/quality.toml`, `assess_pixels`, `_pull_back`,
`_retry_auto_faults`, `quality_runner.py`, `scripts/`. Never at the same time as another ticket that adds a run
setting.

## Proving command

```
PYTHONPATH=src python3 -m pytest tests/test_fault_repair.py tests/test_fault_check.py tests/test_gates.py tests/test_quality_pixels.py tests/test_cli.py tests/test_settings_schema.py -q
```

## Done when

- The spec's twelve tests exist and pass, and `apply_ops({})` is still the identity.
- The programme's closing checks pass: both suites, Python 3.11, the stub run, the quick pins with 0 changed,
  `python3 scripts/check_public_repo.py`.
- `tone_report.py curated-dolomites-summer-2026/selected_raw --render --fail-on-regression` reads 0 and 0, with the
  defaults and with `--set fault_repair=true`.
- No git writes: the owner gets a commit block.

## Comments
