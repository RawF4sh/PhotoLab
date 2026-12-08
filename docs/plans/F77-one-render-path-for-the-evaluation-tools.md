# F77. One render path for the evaluation tools

Status: closed 2026-12-07. Size M. Added 2026-12-07 from the review of 2026-12-06 (idea L,
ranked twelfth; it needs nothing from the owner).

## Goal

A vote should judge the picture users get. Today the tools that write their own pictures skip
steps that `autoedit run` takes. The known limits of F23 and F32 say so: "Tools that write their
own pictures show the edit without it: `scripts/blindtest.py`, `autoedit calibrate`,
`experiments.py`, the safety workflow." F71 found that `scripts/tone_report.py --out` cannot read
a folder that `autoedit run` wrote.

| Tool | How it writes a picture today | Grain | Straightening (geometry) |
|---|---|---|---|
| `autoedit run`, the app (`emit.write_outputs`) | `write_image` with geometry, long edge, grain, watermark, EXIF and ICC | yes | yes |
| `scripts/contact_sheet.py --panel` (`_render`) | `emit.write_image(..., grain=emit.grain_args(res, cfg), geometry=res.geometry)` | yes | yes |
| `scripts/blindtest.py` (`render`) | `save_image(rgb, slot, "jpeg", quality)` | no | no |
| `autoedit calibrate` (`calibrate._render_round`) | `save_image(rgb, slot, "jpeg", 90)` | no | no |
| `experiments.py` | `save_image(rgb, output, quality=95)`, then its checks on that file | no | no |
| The safety workflow (`quality_runner.py`) | `emit.write_image(trial, temp, fmt, quality)`, then its checks on that file | no | no |

Also, `blindtest.make_config` takes no genre (F30's known limits). And `tone_report.py <src> --out
<run folder>` on a folder `autoedit run` wrote gives 0 rows and 5 errors ("manifest integrity"),
for two reasons:
- its `run.json` is a run summary (`input_dir`, `processed`, `failures`), not the capture manifest
  `_records` expects (`selected_inputs`, `entries`, `expected`, `complete`);
- the run's sidecars record no hash of their source, and the report refuses a photo whose source
  it cannot prove unchanged ("source integrity unavailable").

After this feature:

- `emit.finish_args(result, cfg)` names the steps that finish an edit after its checks: the
  geometry and the grain. `write_outputs`, the contact sheet, the blind test and `calibrate` all
  take them from it. Grain and straightening that a run exports are therefore in a blind sheet and
  in a calibration round too.
- `scripts/blindtest.py --genre NAME` renders as `autoedit run --genre NAME` does.
- `tone_report.py --out` reads a folder `autoedit run` wrote: one row per export, and the run's
  failures as errors.
- With the defaults (no grain, no straightening) nothing changes: every export and every blind
  slot is byte-identical to before.

## Decisions

### For the owner

None.

### Taken without the owner

| Decision | Why | To reverse |
|---|---|---|
| D1. An evaluation picture gets the edit's finishing steps (geometry and grain), never the delivery steps (long edge, watermark, EXIF, ICC profile) | A watermark would mark AutoEdit's slot and give it away; a sheet has its own size; metadata is no picture | `finish_args` in `emit.py` |
| D2. Every slot of one photo in a blind sheet is framed by the geometry of the `autoedit` method's result; the grain is each slot's own | A turned and cut slot among uncut ones gives the method away; a vote compares edits of one frame | The `frame` line in `blindtest.render` |
| D3. `metrics.csv` of a blind sheet, and the checks of every tool, stay on the picture before the finishing steps | F23 decided that the checks judge the picture before the grain; the metrics compare what the edits did | none needed: unchanged |
| D4. `experiments.py` and the safety workflow keep their own pictures | Their checks judge the file they write (F23), and their workflows `global-first` and `optimized` do not go through `process_one`; with the defaults there is no grain or straightening to miss | Route their writes through `finish_args`, and let their checks see the grain |
| D5. `autoedit run` (and every other caller of `write_outputs`) records the SHA-256 of the source in the sidecar, `audit.source_sha256`, when it writes an export | The tone report refuses a photo whose source it cannot prove unchanged; the cost is one more read of each source, about 30 ms for a 50 MB RAW | The line in `write_outputs`; the report then refuses `autoedit run` folders again |
| D6. A `run.json` with `input_dir` and none of `entries`, `items`, `outputs`, `selected_inputs` is read as the summary of a run: a row per sidecar; where it counts `processed` and lists `failures` (`autoedit run`), a missing sidecar and each failure are errors | It is what `autoedit run` writes, and the app writes one with `input_dir` and `written_by` only (seen in F75); a failed photo must not vanish from the report | `_records` in `scripts/tone_report.py` |
| D7. The report's count is `processed + skipped` (added by the Builder) | A resumed run skips the photos it finished before; their sidecars are in the folder | `_run_summary_records` in `scripts/tone_report.py` |
| D8. The report does not read a subfolder that has a `run.json` of its own (added by the session) | The app puts each Automatic edit in a subfolder of the folder the Folder view exports to (seen in F75); its sidecars belong to another run | The `dirs[:]` line in `_run_summary_records` |
| D9. Every blind slot goes through `emit.write_image`; `test_blindtest.py`'s quality test now reads the quality where `save_image` gets it (added by the session) | One path, and no second branch for "nothing to finish"; the test checks the same quality one call deeper | The slot write in `blindtest.render` and that test's patch |
| D10. Two sidecars that name one photo are an error in a run folder (added after the check) | With a copy of one photo's sidecar in a subfolder, the count matches while another photo is missing; the reader of the old schema catches that by name | The `Counter` loop at the end of `_run_summary_records` |
| D11. "N of M sources could not be assessed" counts the photos the run was asked for, `total` in `run.json`, the failed ones too (added after the check) | Two edited and one failed photo read "1 of 2" | The `total` line in `_run_summary_records` |
| D12. An unknown `--genre` in the blind test is one usage line and exit code 2 (added after the check) | `autoedit run --genre` says it in one line; the blind test printed a traceback | The `try` around `make_config` in `blindtest.main` |

## Design

### T1. One list of finishing steps (Builder)

In `src/autoedit/emit.py`:

```python
def finish_args(result: Result, cfg) -> dict:
    """The steps that finish an edit after its checks, as `write_image` keywords: the geometry
    (F32) and the grain (F23). Every picture of an edit gets them, an export and an evaluation
    picture alike; the delivery steps (long edge, watermark, metadata) are the export's own (F77)."""
    return {"geometry": result.geometry, "grain": grain_args(result, cfg)}
```

`write_outputs` calls `write_image(out_rgb, image_out, cfg.out_format, cfg.quality, source=source,
metadata=cfg.metadata, long_edge=cfg.out_long_edge, watermark=mark, **finish_args(result, cfg))`
and keeps its notes about grain and the watermark as they are. Its output does not change.

`scripts/contact_sheet.py::_render` passes `**emit.finish_args(res, pipe.cfg)` in place of its two
keywords. Its output does not change.

### T2. The blind test and calibrate (Builder)

`scripts/blindtest.py::render`: after the variants of a photo are made, one frame for the photo,

```python
frame = next((res.geometry for m, (_rgb, res) in variants.items() if m == "autoedit" and res is not None), None)
```

and each slot is written with `emit.write_image(rgb, path, "jpeg", quality, geometry=frame,
grain=emit.grain_args(result, cfg_of_slot) if result is not None else None)`, where `cfg_of_slot`
is the slot's pipeline's `cfg` (the A/B modes have two) and the run's `cfg` otherwise. The check
that a slot has finite pixels, the hashes, `metrics.csv` (D3) and the sidecars stay as they are.
`render_comparison` (pre-rendered files) is unchanged: it copies pictures that another tool made.

`src/autoedit/calibrate.py::_render_round`: keep the result, `rgb, result = pipe.process_one(path,
image=img)`, and write `emit.write_image(rgb, slot_path, "jpeg", 90, **emit.finish_args(result,
pipe.cfg))`.

### T3. A genre in the blind test (Builder)

`blindtest.make_config(..., genre=None)` sets `ns.genre = genre` (`load_run_config` already reads
`args.genre`), and `main()` gets `--genre NAME`, passed to every `make_config` call (the A/B modes
included). `_config_metadata` records the genre in `run.json` if it does not already.

### T4. The tone report reads an `autoedit run` folder (Builder)

1. `emit.write_outputs`, inside `if out_rgb is not None`, before the sidecar is written:
   `result.audit["source_sha256"] = sha256_file(source)` when `source` is a file. Use
   `captures.sha256_file` if importing it into `emit.py` makes no cycle; otherwise a four-line
   helper in `emit.py`.
2. `scripts/tone_report.py::_records`: when `run.json` is the summary of a run (D6), return one
   record per `*.autoedit.json` under `out_dir` (not inside folders whose name starts with "."),
   sorted, each `{"source": os.path.join(src_dir, sidecar["image"]), "sidecar": <path>, "output":
   os.path.join(<the sidecar's folder>, sidecar["audit"]["output"])}`. Set `metadata` to
   `mode="run_summary"`, `expected=run.get("processed", <number of sidecars>)`,
   `manifest_status="complete"` when there are no failures, else `"failures"`. Record each entry of
   `run["failures"]` as an error, and an error when `processed` is given and the number of sidecars
   differs from it. A sidecar without `audit.output` (a dry run) is an error for that photo.
3. `rows_from_sidecars` then works as it does for a legacy folder: the source hash comes from the
   sidecar (`audit.source_sha256`), and the export is re-opened and assessed.

### T5. Docs (the session)

F23's and F32's known limits (a pointer: the blind test and calibrate show both since F77),
F30's known limits (the blind test takes a genre), `CHANGELOG.md`, and the line on
`tone_report.py --out` in `README.md` or `APP_GUIDE.md` if one names it.

### Rules for the Builder

- Touch only the files under Files. No change to `edit/ops.py`, `quality.py`, `quality_runner.py`,
  `experiments.py`, the gates, `quality.toml`, the pipeline order or any default.
- Keep every existing test green. A test that pins the bytes of a default blind slot or export
  must not change.
- Never commit, stash, reset or switch branches. Put no absolute path in a committed file.

## Files

| File | Task | Who |
|---|---|---|
| `src/autoedit/emit.py` | T1, T4.1 | Builder |
| `scripts/contact_sheet.py` | T1 | Builder |
| `scripts/blindtest.py` | T2, T3 | Builder |
| `src/autoedit/calibrate.py` | T2 | Builder |
| `scripts/tone_report.py` | T4.2 | Builder |
| `tests/test_render_path.py` (new) | Tests | Builder |
| `docs/plans/F23-grain.md`, `F30-genre-packs.md`, `F32-geometry.md`, `CHANGELOG.md`, README/APP_GUIDE | T5 | session |

## Config keys

None.

## Tasks

1. T1 and T2, with tests 1 to 4. Proving command:
   `PYTHONPATH=src python3 tests/run_all.py test_render_path.py test_contact_sheet.py test_blindtest.py test_calibrate.py test_grain.py test_geometry.py`
2. T3 and T4, with tests 5 to 7. Proving command:
   `PYTHONPATH=src python3 tests/run_all.py test_render_path.py test_tone_report.py test_blindtest.py test_natural_review.py test_levels.py test_genres.py test_style.py test_look_files.py test_experiments.py test_quality_runner.py test_web_round.py`
3. Both proving commands with `.venv/bin/python` too.

## Tests

In `tests/test_render_path.py`, runnable with `tests/run_all.py` and with pytest. Photos are small
generated JPEGs in `tmp_path`; the backend is the stub.

1. `finish_args` gives the result's geometry and `grain_args`' tuple; with grain 0 and no
   geometry it gives `{"geometry": None, "grain": None}`.
2. `write_outputs` writes the same bytes as before for a photo with grain and a geometry: compare
   with `write_image` called with the keywords spelled out, as `write_outputs` called it before.
3. A blind slot is what a run exports: one photo, a config with grain on (`grain` above 0),
   `blindtest.render(..., methods=("unedited", "autoedit"), max_px=<above the photo's size>,
   quality=cfg.quality)`, and `autoedit run` with `--no-consistent` on the same photo. The
   autoedit slot and the export decode to equal pixels (`np.array_equal`). The same with a result
   that carries a geometry: use a pipeline stand-in in `pipelines=` whose `process_one` returns a
   result with `Geometry` set, and check that the slot's size is the geometry's cut and that the
   unedited slot has the same size (D2).
4. A calibrate round with grain on writes slots with grain: their pixels differ from `save_image`
   of the same `rgb` and equal `write_image(rgb, ..., **finish_args(...))`.
5. `make_config(genre=<a packaged genre>)` gives a config whose `genre` is that name, and
   `--genre` reaches `render`'s config (call `main` with `--genre` on a 1-photo folder, or test the
   parser).
6. The tone report reads a run folder: `autoedit run` (stub) on two photos, then
   `rows_from_sidecars(src, out, camera=False)` gives two rows with `report_status == "assessed"`
   and no errors, and each sidecar has `audit.source_sha256`. After one source is changed on disk,
   that photo is an error ("source hash differs"). A run with a photo that fails (a file that is no
   picture) gives the failure as an error. The same folder with its `run.json` replaced by the app's
   form (`{"input_dir": ..., "written_by": "autoedit ui"}`) gives the same two rows.
7. A capture manifest of the old schema is read as before (the existing tests of
   `test_tone_report.py` cover it and must stay green).

## Acceptance checks

1. Both suites green; the stub smoke run completes; default exports byte-identical to before F77
   (the sidecar gains `audit.source_sha256`, nothing else).
2. For the same settings (full resolution, `--no-consistent`, the same quality), the AutoEdit slot
   of a blind sheet decodes to the same pixels as `autoedit run`'s export, with grain on (tests 3).
3. `python3 scripts/tone_report.py test-corpus --out <a stub run of test-corpus>` prints one row per
   photo and no errors; the same for a folder the app's Automatic edit exported.
4. A default blind sheet (no grain, no straightening) has the same slot bytes as before F77, on the
   test corpus with the stub.

## Known limits

- A folder written by `autoedit run` before F77 has no source hashes: the report refuses its photos
  ("source integrity unavailable"), as it did.
- A blind sheet edits the photo at `--max-px` (1600 by default), while `autoedit run` edits at full
  size and resizes after; the two agree at full size only. Batch consistency evens a folder in a
  run, never in a blind sheet: compare with `--no-consistent`.
- Experiments and the safety workflow still show no grain and no straightening (D4).
- The camera's own picture in a blind sheet is framed by AutoEdit's geometry (D2).
- In a folder the app exported to, the report cannot tell that a photo is missing: the folder
  gathers the exports of every batch sent to it, and the app's `run.json` counts none of them (it
  is written once, with `input_dir` only). A missing photo is one row fewer, not an error. A folder
  of `autoedit run` counts its photos, and there a missing sidecar is an error.
- With grain set (`grain` in a configs folder or a genre file, or a "grain" instruction), only the
  slots whose edit has grain show it, which can tell AutoEdit's slot apart (D2: grain on the
  unedited slot would not be the unedited photo). No packaged look or genre sets grain.
- An A/B sheet (`--rules-a`/`--rules-b`, `--configs-a`/`--configs-b`) has no `autoedit` method, so
  its slots are framed by no geometry: straightening and an aspect never show there.

## Result

Built on 2026-12-07 by a Builder (Sonnet, medium effort), T1 to T4. The session wrote T5, made the
blind test's slot write one path (D9) and dropped a second `grain_args` call in `write_outputs`.
A Checker (Opus, high effort) then checked it against this spec.

- **Bytes.** With the defaults, these are byte-identical to before F77: `autoedit run` exports
  (4 of 4), blind slots and `metrics.csv` (4 of 4), the slots of a calibration round (16 of 16) and
  contact sheets (2 of 2, and their cached renders). A sidecar gains `audit.source_sha256` and
  nothing else. The session's own check of ten photos against the last commit (the test corpus,
  three public photos, four of F75's generated landscapes and a RAW, stub): 10 of 10 exports
  byte-identical.
- **The promise.** At the same settings, the AutoEdit slot decodes to the export's pixels with
  grain 40 (2 of 2), and with grain, straightening and a 4:5 aspect: every slot of that photo then
  has the export's 400 × 320 cut. With `--genre landscape` and `--genre alpine` the slot equals
  the export of `autoedit run --genre`.
- **The report.**
  - A stub run of `test-corpus` gives 2 rows, 0 errors, complete. A resumed run (2 skipped)
    gives the same.
  - A run with a failed photo names that photo.
  - A `--dry-run` folder is refused ("sidecar records no export").
  - A folder from before F77 is refused photo by photo ("source integrity unavailable").
  - An Automatic edit of `test-corpus` through the app's `/api/v1/jobs` (live tree, stub) gives
    2 rows, 0 errors, complete.
- **Findings.** The Checker found eight:
  - Fixed: two sidecars of one photo are an error (D10); the count of photos asked for includes
    the failed ones (D11); an unknown `--genre` is one usage line (D12).
  - Three checks had no test that failed without them: the skipped count, the missing-sidecar
    count, and `--genre` through `main`. Each now has one. Weakened on a copy, each check fails a
    test, and so does D10's.
  - Written under Known limits: an app folder cannot show a missing photo; grain can give a slot
    away; an A/B sheet has no geometry.
  - The last finding was this spec's status and result.
- **Tests.** `tests/test_render_path.py` has 8 tests. The full suite passed with both Pythons:
  python3 1,571 passed, 0 failed, 5 skipped; `.venv/bin/python` 1,576 passed, 0 failed.
