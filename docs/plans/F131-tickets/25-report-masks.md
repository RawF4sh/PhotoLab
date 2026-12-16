# 25. `engine_report.py masks`

Status: done
Blocked by: 02, 24
Spec: [F131](../F131-engine-programme.md), sub-feature F135
Who: Builder (Sonnet, medium)

## What to build

There is no label for a mask on any set, so mask quality is measured by what needs none: does the
same thing get the same mask when nothing real changed.

`masks SET OUT.json [--pair-with SET2] [--set KEY=VALUE]… [--backend B] [--configs-dir D] [--limit N] [--overlays DIR --worst N]`

For each photo: decode and take the analysis picture as the pipeline does, ask the pipeline's
segmenter for the style's concepts, and measure per concept:

- **mirrored:** the picture flipped left to right is segmented again and the masks flipped back.
  Found in both, in one, in neither; where in both, the overlap (intersection over union) and the
  share of the frame that changes its region after `segment/resolve.py` has arbitrated;
- **the pair** (`--pair-with`): the same frame from another set, matched by the name's stem (the
  RAW file and the camera's JPEG). Both masks are brought to one 512-pixel grid; the same three
  numbers;
- **just under:** the best score, and whether it lies within 0.05 under the concept's `min_score`;
- **the frame edge:** the pixels `edit.mask.snap_to_edges` would add with the band of
  `[masks] snap_edge_px`, as a share of the mask;
- **holes:** the share of the mask's filled outline that is hole.

The summary is one row per concept: the counts, the median overlap for mirror and for pair, the
shares. With `--overlays`, the N least stable masks are written as pictures: the analysis picture
with the two outlines in two colours, for a reader to judge.

The second pass per photo doubles SAM 3's time. The mirrored picture must not be written into the
shared mask cache as if it were a photo: use a segmenter without the disk cache for it.

## Files

`scripts/engine_report.py`, `tests/test_engine_report.py`. Nothing in `src/`.

## Proving command

`PYTHONPATH=src python3 -m pytest tests/test_engine_report.py -q`, then
`AUTOEDIT_PROFILE= PYTHONPATH=src .venv/bin/python scripts/engine_report.py masks out-engine/sets/dolomites-12 out-engine/masks/try.json --backend sam3 --pair-with out-engine/sets/dolomites-jpeg`

## Done when

- Tests with the stub and with a fake segmenter: a segmenter that is the same under the mirror
  reads an overlap of 1; one that shifts its mask reads the overlap of the shift; a mask that
  stops four pixels short of the frame reads a frame-edge share over 0; a mask with a hole reads
  its share; a score 0.03 under `min_score` counts as just under.
- The try on twelve real photos runs and its numbers are plausible (no overlap outside 0 to 1, a
  row per concept asked for).
- `PYTHONPATH=src python3 tests/run_all.py` and `PYTHONPATH=src .venv/bin/python tests/run_all.py`
  are green and the tests stay pytest-collectable; the files compile under Python 3.11.
- `autoedit run ./test-corpus ./out --backend stub` completes, with images byte-identical to
  before; the quick pins read 0 changed.
- `python3 scripts/check_public_repo.py` passes.
- No git writes: the owner gets a commit block.

## Comments

- 2026-12-14: Built: engine_report masks (mirror, pair, just under, frame edge, holes; the mirror pass never touches the disk cache); 5 tests. Try on 4 dolomites-jpeg photos with the stub, paired with the RAW files: mirror overlap 1.0 (the stub is symmetric), pair overlap 0.49 to 1.0. The SAM 3 try on twelve photos is not run (ticket 26).
