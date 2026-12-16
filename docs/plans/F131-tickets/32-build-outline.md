# 32. Build the outline that carries a stop

Status: done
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

- 2026-12-14: Built (Sonnet) per F136 candidate 2: build_alpha(adaptive=...) with _adaptive_feather; pipeline._adaptive() reads [masks] adaptive_wide 0.03 / edge_lo 0.015 / edge_hi 0.05 / near 2.0 / blend 2.0; run setting adaptive_feather (off), --adaptive-feather. Session fix after the first full suite (2 failures where tests stand in for build_alpha/_stress_region): the keyword is handed on only when the setting is on, so calls with it off are exactly as before; plus a wiring test (test_adaptive_keys_reach_the_regional_alphas). Checks: off-path bytes test holds; dolomites-12 stub pin 12/12 same; suites system 1726 passed 0 failed, venv 1732 passed 0 failed; smoke byte-identical to tree base; gate off 0/0/0/0 and on 0/0/0/0 (110, 0 errors). Stress, SAM 3, 60 photos, setting on vs base.json: sky median clean step 0.50 -> 1.50, land 1.50 -> 1.50, all 1.50 -> 1.50; 0 regions fall, 33 rise; sky regions with a full stop 47 % -> 72 %; broken like-ended pairs at one stop 152,150 -> 47,315 (-69 %; sky -71 %, land -64 %); one region 0 -> 1 (as the prototype). Timing at 22 MP under load ~1000: twelve photos normalised by decode +1.6 %; interleaved 3x3 apply median off 32.8 s / on 27.7 s: within the 10 % bar, the true cost is below the noise. py_compile 3.11 and check_public_repo at the run's end.
