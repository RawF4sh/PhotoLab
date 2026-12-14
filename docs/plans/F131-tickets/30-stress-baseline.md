# 30. The stress baseline: how strong an edit today's masks carry

Status: ready-for-agent
Blocked by: 29, 04
Spec: [F131](../F131-engine-programme.md), sub-feature F136
Who: the session

## Goal

The number F136 must move, and the decision whether F136 is needed at all.

## Steps

1. Build the set `stress`: 60 photos drawn by a recorded seed from `auto-dev` and `dolomites-raw`
   among those where SAM 3 finds a sky of at least 5 % of the frame and one more region (from the
   sidecars of ticket 04). No photo of a held-back list and none of the six night frames: crops of
   these photos go to a Checker later.
2. Freeze the tree as `out-engine/tree/f136`. With `E=out-engine/tree/f136/scripts/engine_report.py`:

   ```
   AUTOEDIT_PROFILE= .venv/bin/python $E stress out-engine/sets/stress out-engine/edges/base.json --backend sam3 --crops out-engine/edges/base-crops
   AUTOEDIT_PROFILE= .venv/bin/python $E stress out-engine/sets/stress out-engine/edges/snap.json --backend sam3 --set snap_edges=true
   ```

   The second arm is F39's setting, built and off: does it carry more.

## Record

Per region name, for both arms: the median and quartiles of the largest clean step, up and down;
the check that fails first, counted; the broken like-ended pairs at one stop; the share of
regions that carry one full stop. Under Comments, counts and medians only.

## Done when

- The table exists for both arms.
- If most regions already carry one stop (the median largest clean step is 1.0 or more for the
  sky and for the land), F136 closes with that number: tickets 31 to 33 are set to `wontfix`,
  and the spec's Result says the cap on regional edits is not held there by the masks.
- No file of the repository changed. No git writes.

## Comments

None yet.
