# 57. The votes, in order

Status: done
Blocked by: 56
Spec: [F131](../F131-engine-programme.md), "Decisions for the owner"
Who: the owner

## What waits

Each is a blind gallery the run prepared and did not vote, with a Checker's verdict beside it.
Every one shows development photos (O20). The order is by how much a yes changes.

| | Gallery | A yes changes |
|---|---|---|
| 1 | Today's Simple against Simple with the waiting settings on (ticket 16; O2) | One line in `defaults.toml` per setting kept |
| 2 | Simple with and without its fault check (ticket 11; O1) | `fault_check = true` under `[run]` |
| 3 | The fix of F134, off against on, if one was built (ticket 23; O6) | The setting its design names |
| 4 | The outline that carries a stop, as crops (ticket 33; O10) | The setting its design names |
| 5 | Noise reduction decided by ISO against by measure, as crops (ticket 46; O14) | `measured_noise = true`, and `denoise = true` if wanted |
| 6 | A resized export with and without its own sharpening, if built (ticket 50; O16) | `sharpen_resized` under `[output]` |

Score a gallery with `scripts/blindtest.py --score results.csv`.

Not galleries, and also the owner's: the default finder (O3), how the definition of done reads
its gate (O4), a configs folder that names `denoise` (O5), threshold candidates (O7), a lifted
picture for SAM 3 (O9), a saved Style and Auto's new fit (O13), F71's D1 to D6 (O15), and region
statistics for the AI refine (O17). The handback gives the evidence for each.

## Done when

- Each row has a vote or a "not now", written under Comments with the date.
- A default that changes is changed in its own commit, with its row in the plan's decision table.

## Comments


- 2026-12-16: The owner's votes, in chat.
  - Row 1 (O2): not yet. One more blind sheet first: the settings that pass alone, without the RAW lift (every "too flat" loss traced to it) and without gentler nights (it crushes blacks; F71 is open). Vote on that sheet.
  - Row 2 (O1): no. The fault check stays off. Next: a spec for a pull-back confined to the failing pixels, which is also the second exposure fix F134's table calls for.
  - Row 3 (O6): no. `knee_follows_lift` stays off.
  - Row 4 (O10): no. `adaptive_feather` stays off.
  - Row 5 (O14): first a yes, asked on a wrong premise (that it matters only when noise reduction runs). Measured: with
    `measured_noise` on and `denoise` off, all 12 stub exports of dolomites-12 change (sharpening about 2 %, median 0.1 of a
    level, worst pixel 32; no noise reduction added). Asked again: wait. It is decided with noise reduction after row 1's
    sheet, so the pins move once.
  - Row 6 (O16): not now (not built).

- 2026-12-16: Row 1's sheet (tree of the final checkout, SAM 3, the 24 photos and crops of ticket 16, two blind
  Opus judges): the settings that pass alone, without the RAW lift and gentler nights, with noise reduction
  decided by measured noise, against today. Candidate better 13, same 13, worse 22 of 48 calls (sheet a 4/10/10,
  sheet b 9/3/12; both judges prefer today on 7 photos, the candidate on 2). Losses name heavier local shadows
  ("too dark") although the candidate's average mid-tones and shadows are 1 level brighter; at 100 % neither
  judge saw a noise, detail or halo difference. The owner's vote: row 1 (O2) no, every waiting setting stays
  off; row 5 (O14) no, `measured_noise` stays off (alone it moves sharpening by about 0.1 of a level). Noise
  reduction can come back as its own question on noisy frames, where F140's crop sheet found its gain.

- 2026-12-16: All six rows voted (see the two comments above): O1, O2, O6, O10, O14 no (stay off); O16 not now (not built). No default changed, so no default commit. Next: F145, a pull-back confined to the failing pixels (the owner's follow-up to O1).
