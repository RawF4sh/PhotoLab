# 28. Segment on a lifted copy of a dark RAW picture

Status: wontfix
Blocked by: 27
Spec: [F135 lifted proxy](../F135-lifted-proxy.md) (written by ticket 27, if it says yes), programme [F131](../F131-engine-programme.md)
Who: Builder (Sonnet, medium)

## Triage

Ticket 27 sets this to `ready-for-agent` when its two numbers say yes, and to `wontfix`
otherwise.

## What to build

What the sub-spec says: with `proxy_tone = "lifted"` under `[segment]`, SAM 3 is handed a
tone-lifted copy of the analysis picture. Statistics, the scene, the rules and the edit read the
real picture. The order of the stages is unchanged. Off by default.

## Files

`src/autoedit/pipeline.py` (the segment stage's input only), `src/autoedit/segment/cache.py` (the
cache's name for the lifted picture), `src/autoedit/contract.py`, `src/autoedit/cli.py`,
`src/autoedit/configs/defaults.toml`, `src/autoedit/configs/settings.toml`, the settings
snapshot, `tests/test_segment_cache.py`, `tests/test_pipeline.py`, `CHANGELOG.md`.

## Proving command

`PYTHONPATH=src python3 -m pytest tests/test_segment_cache.py tests/test_pipeline.py tests/test_settings_schema.py -q`,
then `AUTOEDIT_PROFILE= PYTHONPATH=src .venv/bin/python scripts/engine_report.py masks out-engine/sets/dolomites-raw out-engine/masks/lifted-built.json --backend sam3 --pair-with out-engine/sets/dolomites-jpeg --set proxy_tone=lifted`

## Done when

- Tests: with the setting on the segmenter receives the lifted picture and the statistics do not
  change; with it off everything is as before; the cache keeps the two apart.
- The masks' agreement with the camera JPEG's rises as the sub-spec measured.
- The quick pins read 0 changed with the setting off.
- `PYTHONPATH=src python3 tests/run_all.py` and `PYTHONPATH=src .venv/bin/python tests/run_all.py`
  are green and the tests stay pytest-collectable; the changed files compile under Python 3.11.
- `autoedit run ./test-corpus ./out --backend stub` completes, with images byte-identical to
  before.
- The tone gate reads 0 and 0 with the defaults and with `--backend sam3 --set proxy_tone=lifted`.
- `python3 scripts/check_public_repo.py` passes. CHANGELOG updated.
- No git writes: the owner gets a commit block. A Checker reviews the diff in ticket 54.

## Comments

- 2026-12-14: Ticket 27: the lifted decode closes 34 percent of the snow gap between RAW and camera JPEG (median overlap 0.60 to 0.72 against 0.95 for the mirror; one-sided photos 6 to 4 of 110), under the half the ticket asks for. Snow is found on 5 to 7 photos only. No sub-spec written.
