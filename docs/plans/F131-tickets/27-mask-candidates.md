# 27. Threshold candidates, and a lifted picture for SAM 3: yes or no

Status: done
Blocked by: 26
Spec: [F131](../F131-engine-programme.md), sub-feature F135
Who: Planner (Fable, max)

## Goal

Turn ticket 26's table into at most two things: candidate values for the owner (O7), and a
decision on segmenting a lifted copy of a dark RAW picture (O9).

## Thresholds

A candidate is a configs folder under `out-engine/masks/candidates/`, never a change in
`src/autoedit/configs/concepts.toml`. One is worth making when the table and the panel agree: a
concept whose scores sit just under `min_score` on many photos and whose masks the panel called
right, or one that is found often and called wrong.

For each candidate: `engine_report.py masks` again (stability must not fall), a folder run of
`dolomites-raw` and `swiss-120` with `compare` against the baseline (what changes in the
exports), `tone_report.py --out`, and the gate with `AUTOEDIT_CONFIGS_DIR` set to the folder.

A known trap: `scripts/contact_sheet.py` gives both sides of a sheet one segmenter, so it cannot
show a candidate that changes the segmenter. Check how `scripts/blindtest.py` builds its two
sides before trusting a sheet; if neither tool can show it, the evidence for O7 is the folder
runs and `compare`, and the sheet is named as missing.

## The lifted picture

SAM 3 sees a RAW file as the default decode leaves it, 1.33 EV under the camera's picture in the
median (F8). Build it only if the numbers ask for it:

- the RAW file's masks agree with the camera JPEG's clearly less than a picture agrees with its
  own mirror (the median overlap lower by 0.05 or more, or the concept found in one and not the
  other on more than 5 % of photos), and
- the lifted decode of ticket 26 closes at least half of that gap.

If yes, write `docs/plans/F135-lifted-proxy.md`: SAM 3 is given a tone-lifted copy of the analysis
picture; statistics, rules and the edit still read the real one; the stages keep their order;
behind `[segment] proxy_tone = "none"`, off; how the mask cache names the lifted picture; the
files ticket 28 may touch; acceptance: the agreement with the JPEG rises as measured, no pinned
export changes with the setting off, and the stress numbers of ticket 30 do not fall. Then set
ticket 28 to `ready-for-agent`. If no, set it to `wontfix` with the two numbers.

## Done when

- The spec's Result for F135 holds the table, the candidates with their numbers, and the yes or
  no with its two numbers.
- O7 and O9 in the spec point at the evidence.
- No value in `src/autoedit/configs/` changed. No git writes.

## Comments

- 2026-12-14: O7: no candidate (just under on 31 of 488 photo-sets, 4 judged: 3 right, 1 wrong; raising grass 0.45 to 0.50 loses 4 right to drop 1 wrong), no configs folder and no run. O9: no. RAW against camera JPEG, snow overlap 0.60 against 0.95 mirror (5 photos), one-sided 6 of 110; lifted decode closes 34 percent of the gap (0.72), one-sided 6 to 4. Under half. Result in the F131 spec, F135. Open: coverage is not in the mask rows; 11 of 16 panel photo misses fail min_coverage, not min_score.
