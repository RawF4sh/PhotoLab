# 01. Look before building

Status: done
D1 to D3: taken as recommended for this private trial (unattended run, 2026-12-16)
Spec: [F145](../F145-repair-where-it-fails.md)
Who: Builder (Sonnet, high) for the private copy, then the session, then Checkers (Opus, high)

## Goal

A go or no-go for F145 before any line goes into `src/`. The prototypes say the repair clears the check.
They do not say whether it looks right, and on large white areas there is reason to doubt it.

## Steps

1. Freeze the checkout as `out-engine/tree/f145` and put the spec's code there, all of it, as written. Run the
   spec's tests from inside the copy, so that they load its own `src`. Nothing in the checkout changes.
2. Numbers, with `T=out-engine/tree/f145`, on `dolomites-jpeg`, `dolomites-raw` and `events` with the stub and on
   `events` with SAM 3 (cached masks, one job at a time):

   ```
   AUTOEDIT_PROFILE= PYTHONPATH=$T/src .venv/bin/python -m autoedit.cli run out-engine/sets/S out-engine/f145/on-BACKEND/S --backend BACKEND --workers 1 --fault-repair
   AUTOEDIT_PROFILE= .venv/bin/python $T/scripts/tone_report.py out-engine/sets/S --out out-engine/f145/on-BACKEND/S --json out-engine/f145/on-BACKEND/S.ships.json
   ```

3. The RAW lift of F146: `tone_report.py` with `--render` on `dolomites-raw`, with
   `--set raw_mode=preview_ev_headroom`, without and with `--set fault_repair=true`. Count the photos pulled back
   (28 without), and name the check behind each from `proposal_assessment` in the result's audit.
4. Two sheets with `contact_sheet.py --panel`, as the spec's Acceptance says, at least 8 of the 24 photos with large
   white areas: the repair against today, and against `--fault-check`. Each is rendered as drawn and again with every pair swapped, from the same seed:
   `.venv/bin/python out-engine/drivers/mirror_sheet.py $T <the same contact_sheet arguments>`.
   One Checker per rendering, told nothing of the feature, every verdict naming a defect.
5. Look at the dark end at 100 % and brightened four times, on five photos. Nobody has yet.
6. `out-engine/drivers/sidebias.py` splits the votes by side.

If the owner has voted for the RAW lift (O25) by then, steps 2 and 4 run with it on.

## Record

Per set: exports that fail, before and after, by check. Photos changed and the fall of their tones over 0.75. The 28
and what is left of them. Each sheet's votes by side, and every defect named.

## Done when

- The sheets meet the spec's bar, and tickets 02 and 03 are `ready-for-agent`; **or** they do not, tickets 02 to 05
  are `wontfix`, and the spec and its row say "closed without a build", with the votes.
- No photo name and no path outside the repository in this file.
- No git writes: the owner gets a commit block.

## Comments

**2026-12-16, results.** The code of the spec ran in a private copy; its tests pass, and the pins are unchanged with the
setting off. Finished exports that fail a check, before and after, and photos the repair changed:

| Set | Fail before | Fail after | Changed | New faults |
|---|---|---|---|---|
| events, SAM 3 (156) | 43 | 11 | 34 | 0 |
| events, stub (156) | 38 | 18 | 23 | 0 |
| dolomites-raw, stub (110) | 21 | 9 | 15 | 0 |
| dolomites-jpeg, stub (110) | 31 | 14 | 21 | 0 |

With the RAW lift of F146 on (110 RAW files, stub), the gate tool's own pull-back falls from 25 photos to 11.

Sheets: 24 photos of events under SAM 3, 13 of them with bright tones that fall by 4 levels or more. One judge on the
sheet as drawn, one on the swapped sheet (better / worse / same for the repair):

| Against | Total | Repair as A | Repair as B | The bar |
|---|---|---|---|---|
| Today | 6 / 6 / 36 | 3 / 3 / 18 | 3 / 3 / 18 | Met: not behind on a side, and no photo lost twice |
| F132's blend | 21 / 14 / 13 | 13 / 3 / 8 | 8 / 11 / 5 | **Missed:** behind as B |

"Greyer" was named in some single votes against the repair and never twice on one photo. Most pairs look the same.

**Not built on this.** One more test, its bar fixed before it ran: with the RAW lift on, the photos the repair frees from the
safety check's pull-back, repair against no repair. Bar: more wins than losses in the total of both sheets, and not behind on
either side. If it is missed, tickets 02 to 05 are `wontfix`.

**The last test was void, and it closes the feature.** The pull-back is the gate tool's (`quality_runner.render_safe`), not the
product's: `autoedit run` never blends a photo back unless `fault_check` is on. On the 14 photos the repair frees in the gate,
the finished exports under SAM 3 differ by 1.1 levels or less, so there was nothing to judge, and the two judges were
stopped. The repair is invisible in the product, and it missed its bar against F132. **No-go.** The code stays in the private
copy, with its tests.
