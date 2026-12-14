# 57. The votes, in order

Status: ready-for-human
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

None yet.
