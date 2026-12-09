# 18. Release round: daylight

Status: needs-info (round 1 stopped at the visible-difference bar, 2026-11-30)
Blocked by: 03, 15
Spec: [F62](../F62-auto.md), milestone M4
Who: Session, then the owner

## What to build

As ticket 16, on held-back daylight originals.

## Done when

- As ticket 16, for daylight.
- `PYTHONPATH=src python tests/run_all.py` is green and the tests stay pytest-collectable.
- `autoedit run ./test-corpus ./out --backend stub` completes, with images byte-identical to the
  previous commit (nothing chooses Auto by default).
- `python scripts/check_public_repo.py` passes. CHANGELOG and docs updated if behaviour changed.
- No git writes: the owner gets a commit block.

## Comments

2026-11-25 — Daylight remains unreleased. No held-out release round or owner vote has been conducted on measured goals. The private round tool verifies independent shoots, encoded render pairs, per-photo fault reviews and the complete vote. The provisional development sheet does not count toward this round.

| Held-out photos | Median distance | Photos at distance ≥3 | Fault panel | Votes for Auto / total | Released |
|---:|---:|---:|---|---:|---|
| 0 | — | — | Pending | 0 / 0 | No |

2026-11-30 (session, unattended run): The first round, on the provisional goal (`auto_landscape`,
0 screened pairs), run by ticket 29's procedure. Held back: 31 public camera originals that Auto reads
as daylight; a Checker who had seen no render kept 14 landscape photographs; the pick took 13 from 13
shoots. Both renders ended with 0 failed and `src/` unchanged between them. The round stopped at the
visible-difference bar: median 1.98 against 5, and 4 of 13 photos at 3 or more against 80 %. The
automatic checks were met (no added fault, no new review mark, no photo left as Simple). No render
was opened, no panel or gallery was made, and the 13 photos are not spent. Next, by M4: the limits or
the goal are revisited before another round.

| Held-out photos | Median distance | Photos at distance ≥3 | Fault panel | Votes for Auto / total | Released |
|---:|---:|---:|---|---:|---|
| 13 | 1.98 | 4 | Not reached (bar missed) | 0 / 0 | No |

2026-11-30 (session): The next daylight round waits for owner step O1 of ticket 30: a goal for daylight
of its own. The provisional goal holds no daylight example, and none of six changes measured on
development photos meets the bar.
