# 02. `engine_report.py`: two runs compared, an expert's edit, the replay

Status: done
Blocked by: 01
Spec: [F131](../F131-engine-programme.md), sub-feature F131
Who: Builder (Sonnet, medium)

## What to build

Three more sub-commands of `scripts/engine_report.py` and one measure.

- **`compare RUN_A RUN_B OUT.json [--max-px 1024]`** pairs the exports of two run folders by
  `audit.source_sha256`, reopens both at the same size and writes per photo: the mean absolute
  difference in 8-bit levels, its 99th percentile and maximum; the visible distance
  (`visible_distance` of `scripts/auto_release.py`, OKLab times 100); the centre of the
  64-pixel block where the mean difference is largest, as shares of the frame (a place for a
  crop); and what changed in the sidecars: `scene`, `needs_review`, Auto's strength. The summary:
  photos, photos at 2 levels or more ("plainly different"), the medians, review marks gained and
  lost. A pair whose frames differ in shape is counted and left out.
- **`expert RUN MANIFEST.tsv OUT.json`** takes a set's manifest (ticket 01). For each photo with
  a reference picture it reopens the export, the reference and the decoded original, brings the
  three to one frame with `autoedit.pair_goals.align`, and writes three numbers: the distance
  from the original to the expert's edit, from the export to the expert's edit, and the share of
  the way the export closed (one minus the second over the first). A pair that does not align is
  counted and left out. The summary holds the medians and how many photos ended nearer to the
  expert than the original was.
- **`replay SET OUT_DIR [--style S] [--set KEY=VALUE]… [--backend B] [--configs-dir D] [--limit N]`**
  is the replay of F66 as a tool. For each photo of the set: decode, take the analysis picture
  (long edge `analysis_long_edge`), and run `Pipeline.process_one` with that picture as the one
  the edit is applied to; `scripts/contact_sheet.py::_render` shows how a decoded picture is
  handed in. Under a style with goals the pipeline's own retry loop runs. The same photo is
  rendered once under Simple, for the distance. The mask cache is `OUT_DIR/.autoedit-masks`
  (`Pipeline.use_mask_cache`). Per photo it writes a JSON (scene, strength, attempts,
  `fault_check`, controls, measures, the distance from Simple, the broken like-ended pairs,
  seconds, review) and both renders as JPEG at quality 95; and one summary: photos with a goal,
  photos pulled back, the median distance, the share at 3 or more, photos over 0.3 and over 1.0
  broken like-ended pairs per 10,000, and their sum.
- **The broken like-ended pairs** of F66, as a function the replay and later `stress` call. Two
  pixels one run apart are a pair when the two ends are alike in the original, whatever lies
  between them; the pair is broken when the edit moves the ends further apart than
  `flat_run_rise`. Run length, directions, `flat_run_tolerance` and `flat_run_rise` are those the
  flat-area check of `quality.py` uses, read through `load_quality_config()`. The result is the
  broken pairs per 10,000 pairs. It is a reported number: nothing fails on it, and nothing in
  `quality.py` changes. F66's private scripts under `out-webloop/f62/f66/` may be read for the
  definition it used; nothing is imported from them.

## Files

`scripts/engine_report.py`, `tests/test_engine_report.py`. Nothing in `src/`.

## Proving command

`PYTHONPATH=src python3 -m pytest tests/test_engine_report.py -q`

## Done when

- Tests on made-up pictures:
  - `compare` of a run with itself gives 0 everywhere; with one export brightened it names that
    photo as plainly different and puts the block where the change is;
  - `expert`: the "expert" is the original brightened and warmed; an export that moves the same
    way closes more than half the way, an untouched one closes none;
  - `replay` of two small pictures with the stub gives the pixels `process_one` gives when it is
    called by hand on the analysis picture (maximum difference 0);
  - the like-ended pairs: a flat sky behind a dark lattice, with an edit that brightens one side
    of an outline running through the lattice, reads over 0 while the flat-area check's own count
    of flat runs is 0; the same edit over the whole sky reads 0.
- `PYTHONPATH=src python3 tests/run_all.py` and `PYTHONPATH=src .venv/bin/python tests/run_all.py`
  are green and the tests stay pytest-collectable; the files compile under Python 3.11.
- `autoedit run ./test-corpus ./out --backend stub` completes, with images byte-identical to
  before.
- `python3 scripts/check_public_repo.py` passes; no home-folder path in the files.
- No git writes: the owner gets a commit block.

## Comments

- 2026-12-14: Built: compare, expert, replay and the broken like-ended pairs, with 4 more tests (8 in all). Simple in replay is the default style with the same --set values.
