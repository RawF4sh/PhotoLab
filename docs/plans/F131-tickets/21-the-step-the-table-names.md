# 21. The step the table names: a fix, or none

Status: done
Blocked by: 20
Spec: [F131](../F131-engine-programme.md), sub-feature F134
Who: Planner (Fable, max)

## Goal

Decide from ticket 20's table whether one step of the edit earns a fix, and if so write its
design. `edit/ops.py` is a protected area: op math is written down by a Planner before a Builder
touches it.

## The rule

A step earns a fix when it is blamed for more than five photos of one set. If several do, the one
with the most photos. If none does, no fix is built: tickets 22 and 23 are set to `wontfix`, with
the table as the reason.

Steps the records make likely, none of them promised: the highlight knee (F50 found it by hand on
two photos); clarity, which is a single wide unsharp mask and can leave a rim along a strong edge;
a regional exposure that ends at a mask edge the picture does not have; the shadow lift on a noisy
file.

## What the design must hold

Write `docs/plans/F134-fix.md`:

- the step, the photos it is blamed for, and the mechanism, shown on two of them;
- the change: op math or a rule expression, with its bounds, and why it removes the mechanism;
- a run setting, off by default, and where it is read; rule values in `rules.toml`
  (`[opt_in.<name>…]`), never in Python;
- the tests: a math test for a new or changed op, a golden test for a changed rule, and
  `apply_ops({})` still the identity;
- the files ticket 22 may touch;
- the acceptance numbers for ticket 23: with the setting on, the blamed photos fail the check on
  half as many or fewer; no other check fails on more photos; the gate 0 and 0; seconds;
- a prototype's numbers on the blamed photos, from a copy of the tree under
  `out-engine/attribution/fixproto/`.

Then set tickets 22 and 23 to `ready-for-agent`, and add the setting to O6 of the spec.

## Done when

- Either the design exists and a prototype meets its own acceptance on the blamed photos, or the
  two tickets are `wontfix` with the reason.
- `python3 scripts/check_public_repo.py` passes. No git writes.

## Comments

- 2026-12-14: Done on a partial table (stub, first 12 failing photos each of dolomites-jpeg and dolomites-raw). Photos per step: `op:exposure` 9 (JPEG), `op:blacks` 7 (RAW), both over five; the rule takes `op:exposure`. Design: [F134 fix](../F134-fix.md), the knee follows the lift (a rule, setting `knee_follows_lift`, off; no op math). Prototype on the blamed photos with their baseline folder nudge: JPEG 9 → 3 failing an exposure check, RAW 4 → 1, no other check up, gate flags not up. Tickets 22 and 23 set to ready-for-agent.
