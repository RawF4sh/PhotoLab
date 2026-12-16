# 45. Build measured noise

Status: done
Blocked by: 44
Spec: [F140 sub-spec](../F140-measured-noise.md) (written by ticket 44), programme [F131](../F131-engine-programme.md)
Who: Builder (Sonnet, high)

## What to build

What the sub-spec says, and nothing it does not say:

- the noise estimate in one shared place, imported by `web/inspection.py`;
- the statistic `noise_levels`, taken where the sub-spec says, and the rule variable
  `planned_shadows_ev`;
- the opt-in rule set `[opt_in.measured_noise.…]` in `rules.toml`, loaded only when the run
  setting `measured_noise` is on (the pattern of `_OPT_IN_RULES` in `pipeline.py`);
- the setting itself: a field of `RunConfig`, `--measured-noise`, a description in
  `settings.toml`, `measured_noise = false` in `defaults.toml`.

No tuning value in Python: the rule's numbers are in `rules.toml`.

## Files

`src/autoedit/stats.py`, `src/autoedit/contract.py`, `src/autoedit/rules.py`,
`src/autoedit/pipeline.py` (taking the statistic and loading the rule set; the stages keep their
order), `src/autoedit/web/inspection.py`, `src/autoedit/configs/rules.toml`,
`src/autoedit/cli.py`, `src/autoedit/configs/defaults.toml`, `src/autoedit/configs/settings.toml`,
the snapshots under `tests/snapshots/`, `tests/test_denoise.py`, `tests/test_rules.py`,
`tests/test_inspection.py`, `tests/test_exposure_stats.py`, `CHANGELOG.md`.

Not touched: `edit/ops.py` (the denoise op is used as it is), `quality.py`, `quality.toml`.

## Proving command

`PYTHONPATH=src python3 -m pytest tests/test_denoise.py tests/test_rules.py tests/test_inspection.py tests/test_exposure_stats.py tests/test_settings_schema.py -q`

## Done when

- Tests: the estimate reads made-up noise of three strengths in the right order and within the
  sub-spec's tolerance; a golden test for the rule set (a frame with ISO 0 and strong noise gets
  the strength its noise asks for; a clean frame gets none; a deep planned shadow lift raises the
  strength); the inspector gives the numbers it gave before.
- With the setting off: the quick pins read 0 changed, and the only difference in a sidecar is
  the new statistic, if the sub-spec takes it on every run.
- `PYTHONPATH=src python3 tests/run_all.py` and `PYTHONPATH=src .venv/bin/python tests/run_all.py`
  are green and the tests stay pytest-collectable; the changed files compile under Python 3.11.
- `autoedit run ./test-corpus ./out --backend stub` completes, with images byte-identical to
  before.
- `PYTHONPATH=src python3 scripts/tone_report.py curated-dolomites-summer-2026/selected_raw --render --fail-on-regression`
  reports 0 and 0, and again with `--set measured_noise=true --set denoise=true`.
- `python3 scripts/check_public_repo.py` passes. CHANGELOG updated.
- No git writes: the owner gets a commit block.

## Comments

- 2026-12-14: Built from docs/plans/F140-measured-noise.md: noise_levels measured on the self-decoded full-size picture (about 10 ms), planned_shadows_ev, the opt-in rule set, measured_noise (off, hidden from the app); 11 tests. Off: images byte-identical; sidecars gain noise_levels. After the full suite: noise_levels is left out of the cloud request so the request stays byte-identical (O23), and a pipeline test compares the analysis without it. Checked (ticket 46 Checker): no defect.
