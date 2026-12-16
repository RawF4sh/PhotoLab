# 07. The baseline checked and written down

Status: done
Blocked by: 03, 04, 05, 06
Spec: [F131](../F131-engine-programme.md), sub-feature F131
Who: a Checker (Opus, high), then the session

## Goal

The baseline is what every later number is held against, so a second model checks it before
anything is built on it. Then it is written where the plan can cite it.

## The Checker

Read-only. It gets `out-engine/baseline/BASELINE.md`, the JSON files it was written from, and the
spec. It is asked to:

- reproduce ten numbers of the table from the JSON files, at least one from each of: what ships,
  the gate, timings, regions, scenes, Auto's replay, the panel, the expert's edit;
- run the quick check of `out-engine/pins/README.md` and report its counts;
- look for a number that cannot be right (a count over its set's size, a median outside its
  range, two rows that contradict each other);
- confirm that the text meant for committed files holds no photo's file name and no path outside
  the repository.

It reports findings, most severe first. It fixes nothing.

## The session

1. Correct what the Checker found, from the files, not from memory.
2. Write the Result of F131 into the spec: the table of the baseline, counts and medians only.
3. Rewrite the section "Where the engine stands" of `docs/FEATURE_PLAN.md` with today's date.
   Each row is checked against the code or the settings schema (`configs/settings.toml`,
   `contract.py`), never against a written list of features. Rows known to be out of date since
   2026-11-10: noise ("no denoise op"), the black and white point, white balance across a shoot,
   batch speed, resize, per-photo control, lens corrections, region instructions, the AI refine's
   model.
4. Triage by the numbers:
   - no export fails the pixel check on any set (ticket 03): tickets 08 to 11 become `wontfix`,
     with that number as the reason;
   - a set was absent: every ticket that names it gets one line under Comments.
5. Set the row of F131 in `docs/FEATURE_PLAN.md`, take the snapshot, and add the commit block to
   the handback.

## Proving command

`.venv/bin/python scripts/engine_report.py sets --check`, then the quick check of the pins.

## Done when

- The Checker's ten numbers agree with the table, or the table was corrected and re-checked.
- The spec's Result and "Where the engine stands" are written.
- `python3 scripts/check_public_repo.py` passes; the changed documents hold no home-folder path
  and no photo's file name.
- No git writes: the owner gets a commit block.

## Comments

- 2026-12-14: Checker (Opus, read-only): ten numbers reproduced from the JSON, all agree (ships, gate, timings, regions, scenes, Auto's replay, the panel unblinded, the expert's edit); no impossible number; quick stub check smoke 2/2 and dolomites-12 12/12 same file. Four statements corrected in BASELINE.md from the files: the replay sum counted photos twice (rate sum 50.1 vs F66 50.2: no change); expert 20 of 30 aligned; the timing column is a sum of stage medians and three SAM 3 rows read cached masks; held-back read as the top-level lists (one of the 31 is on a subfolder list, recorded for the owner). Committed text: no photo name, no home path. Result of F131 written in the spec; Where the engine stands dated 2026-12-15 (adaptive feather added). Triage: every set has failing exports, so tickets 08 to 11 stay; no set was absent. sets --check exit 0; check_public_repo passes.
