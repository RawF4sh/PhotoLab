# 54. Review of the config moves and the fallback record

Status: done
Blocked by: 24, 51, 53
Spec: [F131](../F131-engine-programme.md), sub-features F135 and F143
Who: Checker (Opus, high)

## Goal

Three tickets changed code that must not change a pixel or a byte on the wire. A second model
reads each diff. Read-only: findings go back to a Builder, or to a Tweaker when they are
mechanical.

## What to check

- **Ticket 24** (SAM 3's thresholds): the values in `concepts.toml` equal the constructor's
  defaults; a configs folder without the table renders as before; the mask cache keeps its names
  at the defaults and cannot hand a mask made with other thresholds to a run; no import of torch
  or SAM 3 outside `segment/sam3.py`.
- **Ticket 51** (seven values): each key's value equals the literal it replaced, in every place
  the literal stood; what `edit/banding.py` is handed is unchanged; `[reference]` is not read as
  a scene; `edit/banding.py`, `edit/gates.py`, `quality.py` and `configs/quality.toml` are
  untouched.
- **Ticket 53** (the fallback record): against the sub-spec, point by point; the request is
  unchanged; no reason carries an error's text; the path still degrades to the rules on every
  error; it is still off by default; only a thumbnail and statistics are sent.
- **Ticket 28**, if it was built: the statistics and the edit read the real picture; the stages
  keep their order.
- The full pins, run by the Checker from a tree it froze itself.

## Done when

- A report: findings as `file:line`, most severe first, per ticket; the pins' counts.
- Nothing was edited. No git writes.
- The session then closes F143: the Result in the spec, the row in `docs/FEATURE_PLAN.md`, the
  snapshot.

## Comments

- 2026-12-14: Checked (Opus): no blocking defect; 130 focused tests pass from a frozen copy, 22 new tests fail on the old tree as they should, stub runs byte-identical (default, an old configs folder, Auto with a reference). Fixed after: the app (web/service.py), workflows.py and experiments.py now pass and key SAM 3's thresholds; a bad [banding.remedy] value names that table (test). Left as noted: two test gaps (a scene lookup ignoring [reference]; the inner walk of tuning_tag).
