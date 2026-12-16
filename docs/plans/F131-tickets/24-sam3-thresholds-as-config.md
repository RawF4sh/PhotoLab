# 24. SAM 3's thresholds as config

Status: done
Blocked by: 06
Spec: [F131](../F131-engine-programme.md), sub-feature F135
Who: Builder (Sonnet, medium)

## What to build

`Sam3Segmenter(model_id, device, score_threshold=0.4, mask_threshold=0.5, side_share=0.25)` takes
its three thresholds from constructor defaults, and `make_segmenter` does not pass them. They are
tuning values, so they belong in config (invariant 2). This ticket moves them without changing a
pixel.

- A new table in `configs/concepts.toml`:

  ```
  [segmenter.sam3]
  score_threshold = 0.4
  mask_threshold = 0.5
  side_share = 0.25
  ```

  with a comment saying what each does, taken from the code.
- `src/autoedit/concepts.py`: a reader for that table. A file without the table, or without a
  key, gives today's value: every frozen configs folder under `out-*` keeps rendering as it did.
  `load_concepts` keeps its return value.
- `segment/__init__.py::make_segmenter` takes the three values as optional arguments and hands
  them to `Sam3Segmenter`; `Pipeline.build` passes what the reader gives. Other callers are
  unchanged.
- **The mask cache.** A mask made with other thresholds is another mask. `segment/cache.py` names
  a cached photo by its analysis pixels only. With the values at their defaults the name stays as
  it is, so today's caches stay valid; with any other value the name carries the values too. The
  same for the cache in memory.

Torch and SAM 3 stay inside `segment/sam3.py` (invariant 3).

## Left out

`scripts/contact_sheet.py` keeps a mask cache of its own and gives both sides of a sheet one
segmenter. This ticket does not change it; ticket 27 names the trap for a candidate that changes
the thresholds.

## Files

`src/autoedit/concepts.py`, `src/autoedit/segment/__init__.py`, `src/autoedit/segment/sam3.py`
(only if a default has to move), `src/autoedit/segment/cache.py`, `src/autoedit/pipeline.py` (the
one call), `src/autoedit/configs/concepts.toml`, `tests/test_sam3_glue.py`,
`tests/test_segment_cache.py`.

## Proving command

`PYTHONPATH=src python3 -m pytest tests/test_sam3_glue.py tests/test_segment_cache.py tests/test_resolve.py -q`,
then the quick pins.

## Done when

- Tests: the reader gives 0.4, 0.5, 0.25 from the packaged file and from a file without the
  table; a changed value reaches the segmenter (with a fake in place of SAM 3); the cache keeps
  its file name at the defaults and takes another at a changed value.
- The quick pins read 0 changed, SAM 3's among them, with the mask cache of the programme still
  hit (no photo is segmented again: the segment stage's time in the sidecars is near zero).
- `PYTHONPATH=src python3 tests/run_all.py` and `PYTHONPATH=src .venv/bin/python tests/run_all.py`
  are green and the tests stay pytest-collectable; the changed files compile under Python 3.11.
- `autoedit run ./test-corpus ./out --backend stub` completes, with images byte-identical to
  before.
- `python3 scripts/check_public_repo.py` passes. CHANGELOG updated.
- No git writes: the owner gets a commit block.

## Comments

- 2026-12-14: Built: [segmenter.sam3] in concepts.toml read by load_sam3_thresholds; the cache name carries the values only when they differ from the defaults. Stub smoke byte-identical; both suites green (1651 and 1657). The SAM 3 quick pins wait for ticket 06.
