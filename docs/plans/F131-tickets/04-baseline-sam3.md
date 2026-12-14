# 04. The baseline with SAM 3: what ships, timings, regions, scenes

Status: ready-for-agent
Blocked by: 03
Spec: [F131](../F131-engine-programme.md), sub-feature F131
Who: the session

## Goal

The second half of the baseline table, with the finder every blind judgement so far has used. It
gives G5, G12 and G13 their numbers, and fills the mask cache every later run shares.

## Steps

1. One SAM 3 job at a time. Before the first, look at what else uses the GPU (`ps`, the
   activity of other apps): another app's load doubles the segment time. Note what was running.
2. Create the shared cache once: `mkdir -p out-engine/maskcache`. Before each run below, give its
   output folder the link: `mkdir -p $B/S && ln -s "$PWD/out-engine/maskcache" $B/S/.autoedit-masks`
   (`B=out-engine/baseline/sam3`).
3. In this order, so that the first four are segmented from cold and their times are SAM 3's
   own: `dolomites-raw`, `dolomites-jpeg`, `swiss`, `events`, then `fivek`, `playraw`, `auto-dev`,
   `night`, `smoke`. For each set S, with `T=out-engine/tree/base`:

   ```
   AUTOEDIT_PROFILE= PYTHONPATH=$T/src .venv/bin/python -m autoedit.cli run out-engine/sets/S $B/S --backend sam3 --workers 1
   AUTOEDIT_PROFILE= .venv/bin/python $T/scripts/tone_report.py out-engine/sets/S --out $B/S --json $B/S.ships.json
   AUTOEDIT_PROFILE= .venv/bin/python $T/scripts/engine_report.py collect $B/S $B/S.collect.json
   AUTOEDIT_PROFILE= .venv/bin/python $T/scripts/engine_report.py compare out-engine/baseline/stub/S $B/S $B/S.vs-stub.json
   ```

4. The gate with SAM 3, on the four sets where it is cheap enough:
   `AUTOEDIT_PROFILE= .venv/bin/python $T/scripts/tone_report.py out-engine/sets/S --render --backend sam3 --json $B/S.gate.json`
   for `dolomites-raw`, `dolomites-jpeg`, `events` and `night`.

By the recorded 10 s a photo, the whole ticket is about four hours of SAM 3.

## Record

In `out-engine/baseline/BASELINE.md`, per set:

- the rows of ticket 03 again, for SAM 3;
- **timings** from `stage_timings_ms` of the four cold sets: the median per stage and per photo
  (F36 recorded 4.1 s for the segment stage, F75 9.98 s a photo on generated pictures);
- **regions**: per concept, how often it was asked for and found, the median score, the share of
  scores within 0.05 under `min_score`, and how often a found region got no edit;
- **scenes**: on how many photos the stub and SAM 3 read another scene, as a table of pairs; and
  how far the two exports are apart (the median difference in levels);
- **people**: photos of `events` and of `swiss` on which SAM 3 finds skin. That count is all this
  programme can say about people (O19).

Under Comments here: the timings, the scene disagreement per set and the count of found regions
without an edit. Counts and medians only.

## Done when

- Every set has its files, or a line in the ledger saying why not.
- The cache folder holds one file per analysed picture, and `sets --check` is clean.
- No file of the repository changed. No git writes.

## Comments

- 2026-12-14: Partly done in the unattended run of 2026-12-14: SAM 3 folder runs and ships on dolomites-raw (17 failing exports) and dolomites-jpeg (33), others under way when the run stopped. Left: the SAM 3 gate, compare against the stub per set.
