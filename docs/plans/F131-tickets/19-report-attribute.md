# 19. `engine_report.py attribute`

Status: done
Blocked by: 18
Spec: [F134 sub-spec](../F134-which-step-did-it.md) (written by ticket 18), programme [F131](../F131-engine-programme.md)
Who: Builder (Sonnet, medium)

## What to build

The sub-command the sub-spec describes:

`attribute RUN OUT.json [--set KEY=VALUE]… [--backend B] [--configs-dir D] [--only-failing] [--limit N]`

For every photo of a run folder whose export fails a pixel check (and, under Auto, every photo
with `safety_attempts`), it finds the step or steps that cause each failing check, by the method
the sub-spec chose, and writes per photo: the failing checks, the step blamed for each, the
measure with and without that step, and "none alone" where no single step clears it. The summary
is the table of check against step.

It judges with `quality.assess_pixels` and the limits of `quality.toml` as they are. It changes
nothing in `src/` unless the sub-spec names a hook and a Checker agreed to it.

## Files

`scripts/engine_report.py`, `tests/test_engine_report.py`. A hook in `src/` only as the sub-spec
names it.

## Proving command

`PYTHONPATH=src python3 -m pytest tests/test_engine_report.py -q`, then
`AUTOEDIT_PROFILE= PYTHONPATH=src .venv/bin/python scripts/engine_report.py attribute out-engine/baseline/stub/dolomites-raw out-engine/attribution/try.json --limit 5`

## Done when

- Tests: on the sub-spec's made-up frame the tool names the one step that causes the fault and no
  other; with nothing taken out its render equals `process_one`'s (maximum difference 0); a
  photo that passes is not listed.
- The try on five real photos runs and names a step or "none alone" for each.
- `PYTHONPATH=src python3 tests/run_all.py` and `PYTHONPATH=src .venv/bin/python tests/run_all.py`
  are green and the tests stay pytest-collectable; the files compile under Python 3.11.
- `autoedit run ./test-corpus ./out --backend stub` completes, with images byte-identical to
  before; the quick pins read 0 changed.
- `python3 scripts/check_public_repo.py` passes.
- No git writes: the owner gets a commit block.

## Comments

- 2026-12-14: Built from docs/plans/F134-which-step-did-it.md: engine_report attribute, swapping apply_image from the script, no hook in src; 4 tests. Trial on 2 failing stub exports: base render equals the export (max diff 0); op:exposure blamed for highlight texture and high clipping, op:blacks for low clipping; about 4 minutes a photo under load. The Auto path has not run (no Auto baseline yet).
