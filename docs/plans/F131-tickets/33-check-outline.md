# 33. The outline reviewed, measured and shown as crops

Status: done
Blocked by: 32
Spec: [F136 sub-spec](../F136-edges.md), programme [F131](../F131-engine-programme.md)
Who: Checker (Opus, high), then the session

## The Checker

Read-only. The diff of ticket 32 against the sub-spec and invariant 4. Nothing changes with the
setting off. Findings as `file:line`, most severe first.

Then the crops. For 20 photos of the `stress` set, at one stop on the sky and one stop on the
land: three crops at 100 % along the outline, today's alpha beside the new one, sides drawn at
random by a recorded seed (cut from the `--crops` folders of the two stress runs and laid side by
side as a private montage under `out-engine/edges/`). The Checker is told nothing of the feature and asked, per pair: which
side shows a rim, a patch or a hard edge, or neither.

## The session

Freeze the tree as `out-engine/tree/f136b`. The stress table once more from the frozen tree, off
and on. Then what the setting does to a normal render: `dolomites-raw` and `swiss-120` with SAM 3
and the setting on, `tone_report.py --out`, `collect`, `compare` against the baseline. Under
Simple the regional edits are small, so few photos will differ plainly; say how many. The closing
checks, the full pins, the Result of F136 in the spec, the row in `docs/FEATURE_PLAN.md`, the
snapshot.

## Record

The stress table off and on; seconds; the crops' tally; photos of a normal render that differ
plainly. Under Comments, counts and medians only.

## Done when

- The sub-spec's acceptance numbers are met from the frozen tree, and the Checker names a fault
  on the new side on no more pairs than on today's.
- The full pins read 0 changed with the setting off.
- O10 in the spec points at the evidence.
- No git writes: the owner gets a commit block.

## Comments

- 2026-12-14: Checker (Opus): no blocking defect; off byte-identical (HEAD's mask.py beside the new, arrays equal); low: small regions keep little of their edit (the wide blur is 3 % of the long edge; a 100 px region peaks at 0.16), a faint band on land past a real edge, both from the spec's formula and recorded for the owner; fixed: the setting with a rule set lacking its keys now raises (test), the spy test now tells a missing keyword from None (16 pass, both Pythons). Stress (tree f136b): sky 0.50 -> 1.50, one full stop 47 -> 72 %, pairs -69 %. Crops: 40 pairs at 300 %, blind Opus judge: fault on the new side 2, today's 3, equal 35 (a first judge on a shrunken montage saw no difference; rebuilt larger). Normal renders, SAM 3, setting on: dolomites-raw and swiss 0 plainly different, failing 17 -> 17 and 23 -> 23, review unchanged. Result of F136 written; O10 points at it. Full pins with the final checkout in ticket 56.
