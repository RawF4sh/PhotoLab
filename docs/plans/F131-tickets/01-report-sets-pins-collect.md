# 01. `engine_report.py`: sets, pins and a run folder's numbers

Status: done
Spec: [F131](../F131-engine-programme.md), sub-feature F131
Who: Builder (Sonnet, medium)

## What to build

`scripts/engine_report.py`, a new script with sub-commands, and `tests/test_engine_report.py`.
This ticket builds four sub-commands. The script reports: it adds no check and no threshold.

Like the other scripts it puts the `src` beside it first on the import path, so a frozen copy of
the tree runs its own code. Every JSON it writes starts with `tree` (the `autoedit.__file__` it
loaded), the interpreter's version and the versions of numpy and Pillow. Every text file is opened
with `encoding="utf-8"`.

- **`sets NAME --folder DIR`**, **`sets NAME --list FILE`**, **`sets NAME --labels FILE`** build
  `out-engine/sets/NAME/` (`--root` names another place): one link per photo and nothing else,
  and beside the folder the manifest `NAME.tsv`: link name, source path, SHA-256 of the source,
  reference, label.
  - A list file holds one photo per line: the source, then optionally a tab and a reference (a
    path, or the word `camera`). That is the panel format of `scripts/contact_sheet.py`.
  - A labels file is a JSON list of objects with `path` (from the repository root) and
    optionally `scene`, which becomes the label.
  - `--prefix P` names the links `P000`, `P001`, … in the order of the list, with the source's
    extension. Without it a link has the source's file name, and two sources with one name are an
    error.
  - `--skip FILE`, repeatable, leaves out every source that FILE names in its first column,
    compared by real path. It keeps held-back photos out of a set.
- **`sets --check`** reads every manifest under the root: each link resolves and each hash still
  matches. One line per set: name, photos, missing, changed. Exit 1 on any missing or changed.
- **`pin RUN PINS.json`** records, for every sidecar of a run folder, under the key
  `audit.source_sha256`: the export's file name, the SHA-256 of the file, the SHA-256 of its
  decoded pixels, width and height. It refuses to overwrite a pins file without `--force`. Exports
  and sidecars are paired the way `scripts/tone_report.py --out` pairs them: use its helper, do
  not write a second way.
- **`verify RUN PINS.json`** counts: same file; same pixels with other bytes; changed pixels;
  missing; new. Exit 1 on changed or missing. It prints the environment of the pins beside its own
  when they differ.
- **`collect RUN OUT.json`** reads every sidecar and the run's manifest and writes:
  - photos, exports, failures;
  - scenes, counted; review marks per scene, with the reasons counted (`review_reason` split at
    `;`); warnings, counted; the median and the tenth percentile of `quality_score`;
  - per concept: asked, present, the median score, the share of scores within 0.05 under the
    concept's `min_score` (from `concepts.toml`, through `autoedit.concepts.load_concepts`), the
    median coverage;
  - regions found that got no edit: a concept that is present and has no entry with a setting in
    `masks`, counted by concept and scene;
  - `stage_timings_ms` per stage: median, ninetieth percentile, sum;
  - photos whose ISO is 0 or absent;
  - `decider`, counted;
  - under Auto: strengths, photos with `safety_attempts`, `fault_check.failures` and
    `fault_check.inherited` counted by check, fallbacks counted;
  - one row per photo (the first 12 characters of the source hash, scene, review, reasons,
    strength), for joins.

## Files

`scripts/engine_report.py`, `tests/test_engine_report.py` (both new). Nothing else.

## Proving command

`PYTHONPATH=src python3 -m pytest tests/test_engine_report.py -q` and
`LC_ALL=en_US.US-ASCII PYTHONPATH=src python3 tests/run_all.py test_engine_report.py`.

## Left out

`compare`, `expert`, `replay` (ticket 02); `attribute`, `masks`, `stress` (tickets 19, 25, 29).

## Done when

- Tests, with `tests/test_tone_report.py` as the template (the script is loaded by path, the
  pictures are made up in a temporary folder):
  - a stub run of two small pictures is pinned and verifies; one changed pixel in an export makes
    `verify` exit 1 with one changed; a rewritten file with the same pixels counts as "same
    pixels, other bytes" and exits 0;
  - `collect` on hand-written sidecars counts a review mark by scene, a region found and not
    edited, a score just under its threshold, and a photo with ISO 0;
  - `sets` builds links from a folder, a list and a labels file; a name clash is an error;
    `--skip` leaves a photo out; `--check` reports a changed source. A test that needs links is
    skipped where the system does not allow them.
- No absolute path and no photo's file name is written anywhere but under the `--root` and the
  output file the caller named.
- `PYTHONPATH=src python3 tests/run_all.py` and `PYTHONPATH=src .venv/bin/python tests/run_all.py`
  are green and the tests stay pytest-collectable; both files compile under Python 3.11.
- `autoedit run ./test-corpus ./out --backend stub` completes, with images byte-identical to
  before (nothing in `src/` changed).
- `python3 scripts/check_public_repo.py` passes; the two files hold no home-folder path.
- No git writes: the owner gets a commit block.

## Comments

- 2026-12-14: Built: sets, pin, verify, collect, with 4 tests. Fixed in ticket 02: a labels path resolves against the working folder, so a frozen copy of the tree finds the photos.
