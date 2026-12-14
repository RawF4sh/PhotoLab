# 49. Build sharpening for a resized export

Status: wontfix
Blocked by: 48
Spec: [F142 sub-spec](../F142-output-sharpening.md) (written by ticket 48, if it finds the gap), programme [F131](../F131-engine-programme.md)
Who: Builder (Sonnet, medium)

## Triage

Ticket 48 sets this to `ready-for-agent` when the resized export loses its sharpening, and to
`wontfix` otherwise.

## What to build

What the sub-spec says: with `sharpen_resized` over 0 under `[output]`, an export that was
resized is sharpened at its own size, in `emit.py`, after the resize and before grain and a
watermark. `ops.sharpen` is called as it is; `edit/ops.py` does not change. Off by default.

## Files

`src/autoedit/emit.py`, `src/autoedit/contract.py`, `src/autoedit/cli.py`,
`src/autoedit/configs/defaults.toml`, `src/autoedit/configs/settings.toml`, the settings
snapshot, `tests/test_emit.py`, `tests/test_export_presets.py`, `CHANGELOG.md`.

## Proving command

`PYTHONPATH=src python3 -m pytest tests/test_emit.py tests/test_export_presets.py tests/test_settings_schema.py -q`

## Done when

- Tests: a resized export with the setting on has more edge contrast than with it off, within
  the sub-spec's bound on overshoot; with the setting at 0 the export is byte for byte today's; a
  full-size export is byte for byte today's at any value; `--no-sharpen` behaves as the sub-spec
  says.
- The quick pins read 0 changed.
- `PYTHONPATH=src python3 tests/run_all.py` and `PYTHONPATH=src .venv/bin/python tests/run_all.py`
  are green and the tests stay pytest-collectable; the changed files compile under Python 3.11.
- `autoedit run ./test-corpus ./out --backend stub` completes, with images byte-identical to
  before.
- `python3 scripts/check_public_repo.py` passes. CHANGELOG updated.
- No git writes: the owner gets a commit block.

## Comments

- 2026-12-14: Not built: ticket 48 measured that sharpening survives the 2,048-pixel export (median share kept 1.00, gain 1.26 levels against 1.33 at full size); the bar was not met.
