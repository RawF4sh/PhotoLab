# 03. The baseline: what ships under the stub, on every set

Status: done
Blocked by: 01, 02
Spec: [F131](../F131-engine-programme.md), sub-feature F131
Who: the session

## Goal

The first half of the baseline table: for every set on disk, what `autoedit run` writes today
with the default finder, beside what the tone gate measures. It gives finding G1 its number.

## Steps

1. Check that nothing else renders or tests (`ps`), then freeze the tree:
   `mkdir -p out-engine/tree/base && cp -R src scripts out-engine/tree/base/`. Write the commit
   (`git rev-parse HEAD`, read-only) and the date into `out-engine/LEDGER.md`.
2. Write three list files under `out-engine/sets/` with a few private lines of Python:
   - `fivek.list`: for each folder of `curated-web/pairs/`, the original (role `before` in
     `curated-web/manifest.csv`), a tab, the retoucher's version (role `after`);
   - `playraw.list`: the pairs `curated-web/auto-pairs/screen-local.json` kept, the RAW original,
     a tab, the edit;
   - `night.list`: the 16 lines of `out-webloop/round-2/panel-blue_hour.txt`, then the six
     frames of `curated-switzerland-summer-2026/selected` that F31's rule picks (median luma at
     most 0.25 and ISO at least 1600), with `camera` as their reference.
3. Build the sets, with `E=out-engine/tree/base/scripts/engine_report.py`:

   ```
   .venv/bin/python $E sets smoke --folder test-corpus
   .venv/bin/python $E sets dolomites-raw --folder curated-dolomites-summer-2026/selected_raw
   .venv/bin/python $E sets dolomites-jpeg --folder curated-dolomites-summer-2026/selected_jpeg
   .venv/bin/python $E sets swiss --folder curated-switzerland-summer-2026/selected
   .venv/bin/python $E sets events --folder eval_3way/original
   .venv/bin/python $E sets opens --folder curated-web/opens
   .venv/bin/python $E sets auto-dev --labels out-webloop/f62/scene-dev/labels.json --prefix dev-
   .venv/bin/python $E sets night --list out-engine/sets/night.list
   .venv/bin/python $E sets playraw --list out-engine/sets/playraw.list
   .venv/bin/python $E sets fivek --list out-engine/sets/fivek.list $(for f in $(find out-webloop -name 'holdout-*.txt'); do printf -- '--skip %s ' "$f"; done)
   .venv/bin/python $E sets --check
   ```

   A folder that is not on disk is written down as absent, and the run goes on without it.
4. For each set S, one after the other, with `T=out-engine/tree/base` and
   `B=out-engine/baseline/stub`:

   ```
   AUTOEDIT_PROFILE= PYTHONPATH=$T/src .venv/bin/python -m autoedit.cli run out-engine/sets/S $B/S --backend stub --workers 1
   AUTOEDIT_PROFILE= .venv/bin/python $T/scripts/tone_report.py out-engine/sets/S --out $B/S --json $B/S.ships.json
   AUTOEDIT_PROFILE= .venv/bin/python $T/scripts/tone_report.py out-engine/sets/S --render --json $B/S.gate.json
   AUTOEDIT_PROFILE= .venv/bin/python $T/scripts/tone_report.py out-engine/sets/S --render --unsafe-control --json $B/S.plain.json
   AUTOEDIT_PROFILE= .venv/bin/python $T/scripts/engine_report.py collect $B/S $B/S.collect.json
   ```

   Each command runs once, in the background, with its output in a log beside the JSON. By the
   recorded 7.1 s for a 22 MP photo, the 800 files of `swiss` take about an hour and a half.

## Record

In `out-engine/baseline/BASELINE.md` (private), one row per set:

- photos, exports written, photos that failed to render;
- **ships** (`S.ships.json`): exports that fail the pixel check (`hard_failures`), counted by
  check (`audit_failures`); dark made darker; pushed into clipping, bright and dark;
- **gate** (`S.gate.json`): the same three flags; photos pulled back (`safety_fallback` under 1)
  and how far, as a count per factor; the median EV against the camera's render;
- **plain** (`S.plain.json`): the flags and the failing checks of the edit before any pull-back;
- review marks per scene and their reasons; the median score;
- regions found, and regions found that got no edit, by concept;
- photos with ISO 0 or none;
- seconds per stage (median) and per photo.

Under Comments here: the same numbers for `dolomites-raw` and `swiss`, and the three counts that
answer G1 side by side for every set: exports that fail a check, photos the gate pulls back,
photos whose plain edit fails. Counts and medians only.

## Done when

- Every set on disk has its five files, or a line in the ledger saying why not.
- `sets --check` reports nothing missing and nothing changed after the runs: no original was
  touched.
- The three counts for G1 stand in the Comments.
- No file of the repository changed (`git status --short` shows only what tickets 01 and 02
  wrote). No git writes.

## Comments

- 2026-12-14: Partly done in the unattended run of 2026-12-14: stub folder runs, ships, gate and plain on dolomites-jpeg, dolomites-raw, events, swiss (sample of 125), night, playraw and smoke; table in the spec's Result (F131) and out-engine/baseline/BASELINE.md. Left: the remaining sets' gate, the full table.

- 2026-12-14: Finished in the second unattended run: stub fivek added (74 photos; 37 failing exports, gate 0 hard, 30 pulled back, plain 28 failing); every set on disk has its five files; sets --check exits 0 after the runs. G1 side by side (failing exports | gate pulls back | plain fails): auto-dev 19|12|10, dolomites-jpeg 31|10|10, dolomites-raw 21|12|10, events 38|12|11, fivek 37|30|28, night 11|8|7, opens 86|67|64, playraw 9|9|8, smoke 0|0|0, swiss 19|13|10. dolomites-raw: 110 photos, median EV vs camera -1.33, 18.3 s a photo; swiss (sample of 125): 19 failing, 13 pulled back, EV vs camera -0.67, 13.0 s a photo. Table: out-engine/baseline/BASELINE.md.
