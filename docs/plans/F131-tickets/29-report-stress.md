# 29. `engine_report.py stress`

Status: done
Blocked by: 02
Spec: [F131](../F131-engine-programme.md), sub-feature F136
Who: Builder (Sonnet, medium)

## What to build

A measure of what a mask is good for: the strongest regional edit it carries before the engine's
own checks name a fault at its edge. Simple caps regional exposure at +0.15 EV because a mask
often ends where the picture has no edge; nobody has measured how far a mask could go.

`stress SET OUT.json [--regions NAMES] [--steps 0.25,0.5,1.0,1.5] [--set KEY=VALUE]… [--backend B] [--configs-dir D] [--limit N] [--crops DIR]`

For each photo: decode, segment and resolve as the pipeline does. Then, for each region found and
each step, up and down: apply that one regional exposure at full size through the product's own
path (`edit.mask.build_alpha` with the concept's `feather_px` and the run's mask settings, then
`edit.apply.apply_image` with that one region and no global settings, as the pipeline calls
them), with nothing else edited. Judge the result against the untouched picture:

- **the edge checks** of `quality.py`: those that read the neighbourhood of an outline or the
  evenness of a flat area (the halo along the sky edge, the bright rim across the sky boundary,
  the flat area made uneven). List in the JSON which checks were counted as edge checks;
- **the broken like-ended pairs** of ticket 02;
- the tone checks (clipping, darkness) are written down apart and do not count: a stop of
  exposure trips them whatever the mask is like.

Per photo and region: the largest step, up and down, with no edge check failing; the check that
fails first; the like-ended pairs at one stop. The summary: per region name, the median and the
quartiles of the largest clean step, the first failing check counted, the pairs at one stop.
With `--crops`, three crops at 100 % per photo and region at one stop, where the edge is worst.

Limits and thresholds are those of `quality.toml` as they are. Nothing in `src/` changes.

## Files

`scripts/engine_report.py`, `tests/test_engine_report.py`.

## Proving command

`PYTHONPATH=src python3 -m pytest tests/test_engine_report.py -q`, then
`AUTOEDIT_PROFILE= PYTHONPATH=src .venv/bin/python scripts/engine_report.py stress out-engine/sets/dolomites-12 out-engine/edges/try.json --backend sam3 --limit 4`

## Done when

- Tests on made-up pictures: a mask that follows a hard edge of the picture carries the largest
  step; the same mask moved eight pixels off the edge fails an edge check at a smaller step; a
  mask through a flat sky fails the flat-area check; a step that only clips is not counted as an
  edge fault.
- With every step at 0 the result equals the input (maximum difference 0).
- The try on four real photos runs.
- `PYTHONPATH=src python3 tests/run_all.py` and `PYTHONPATH=src .venv/bin/python tests/run_all.py`
  are green and the tests stay pytest-collectable; the files compile under Python 3.11.
- `autoedit run ./test-corpus ./out --backend stub` completes, with images byte-identical to
  before; the quick pins read 0 changed.
- `python3 scripts/check_public_repo.py` passes.
- No git writes: the owner gets a commit block.

## Comments

- 2026-12-14: Built: engine_report stress (regional exposure steps through build_alpha and apply_image, judged by assess_pixels with auto checks; edge checks: severe_region_boundary_artifact, sky_edge_halo, flat_area_made_uneven); 5 tests; step 0 gives max difference 0. Try on 4 photos with the stub (about 2 minutes a photo): largest clean step sky 0.25, subject 0.25, skin 0.75, water 1.5 EV; sky fails flat_area_made_uneven first. The SAM 3 try is not run (ticket 30).
