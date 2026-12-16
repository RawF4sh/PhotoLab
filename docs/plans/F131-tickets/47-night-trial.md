# 47. The night trial on real frames

Status: done
Blocked by: 07, 12
Spec: [F131](../F131-engine-programme.md), sub-feature F141; the trial itself is [F71](../F71-simple-on-night-frames.md)
Who: the session, then a Checker (Opus, high)

## Goal

F71's setting `gentle_nights` was built on 2026-12-13 and seen on one licensed frame. This ticket
measures it, as built, on the frames F71's own table was made on. It changes nothing in the
engine and decides nothing: D1 to D6 of F71 are the owner's.

## Limits

- The 17 held-back night photos of F61 stay shut.
- The owner's six night frames are measured and shown to nobody: they are part of the sheet F71's
  D4 keeps for the owner's vote.
- No number of `rules.toml` is tuned on what this ticket finds.

## Steps

Freeze the tree as `out-engine/tree/f141` (it holds the sheet tools of ticket 12). With
`T=out-engine/tree/f141` and `N=out-engine/night`. Eight arms: the finder (stub, SAM 3)
times `gentle_nights` (off, on) times `denoise` (off, on). For each:

```
AUTOEDIT_PROFILE= .venv/bin/python $T/scripts/tone_report.py out-engine/sets/night --render --backend BACKEND FLAGS --json $N/ARM.gate.json
AUTOEDIT_PROFILE= PYTHONPATH=$T/src .venv/bin/python -m autoedit.cli run out-engine/sets/night $N/ARM --backend BACKEND --workers 1 FLAGS2
AUTOEDIT_PROFILE= .venv/bin/python $T/scripts/tone_report.py out-engine/sets/night --out $N/ARM --json $N/ARM.ships.json
```

`FLAGS` are `--set gentle_nights=true` and `--set denoise=true` as the arm asks; `FLAGS2` are
`--gentle-nights` and `--denoise`. One SAM 3 job at a time, with the cache link.

Then the development sheets, of the 16 tuning originals only, with the retoucher's version as
the reference (`$T/scripts/contact_sheet.py --panel`, the shared sheet cache
`--cache out-engine/sheetcache`):

- Simple against `gentle_nights` with SAM 3 (the folders `base` and `nights` of
  `out-engine/bundle/configs/`);
- the same with the stub, which is the default finder;
- both with noise reduction on, with SAM 3 (the folder `denoise`, and a new folder
  `nights-denoise`: a copy of `nights` with `denoise`'s `run.toml`).

A Checker who is told nothing of the feature judges each sheet blind and names defects: a sky
that glows, crushed black, noise, a lamp that lost its light.

## Record

Per arm, for the frames F71's rule calls night frames, and apart for the owner's six: the sky's
brightness over the original's; the share of the frame under the shadow level; the darkest
tenth; the median; EV against the camera's picture; review marks; and, under the stub, the share
of pixels newly black (D6). Beside F71's prototype numbers, on its 11 night frames with SAM 3
regions (7 of them have a sky): the sky lifted 2.36 times by Simple and 1.62 times with half the
lift; the frame 0.80 EV and 0.04 EV over the camera's picture.
The three sheets' tallies with the defects named.

## Done when

- The table has its eight arms.
- The numbers are written into F71's spec as a dated addition and into the Result of F141, counts
  and medians only; O15 in the programme's spec points at them.
- No file under `src/` changed. No git writes.

## Comments

- 2026-12-14: Stub arms done in the unattended run (out-engine/night/, tree f141, all 22 night-set frames together, no frame shown): gentle_nights brings the median EV against the camera from +0.63 to +0.08 and the median from 0.218 to 0.177; the share under the shadow level rises 0.22 -> 0.29; exports failing the pixel check 11 -> 14 (15 with denoise), review marks 2 -> 5; the gate reads 0 hard and dark-made-darker 0 in all four arms. Not done: the SAM 3 arms, the split into F71's night frames and the owner six, the sheets and their blind read.

- 2026-12-14: Eight arms (tree f141, night set, 22 frames, no frame shown; out-engine/night/NIGHT.md). Rule: 11 of 16 tuning frames and 6 of 6 owner frames are night frames. On the 11, gentle_nights: EV vs camera +0.81 -> +0.13 (SAM 3; stub +0.76 -> +0.08), sky lift 2.29x -> 1.59x (F71 prototype 2.36x / 1.62x), under the shadow level 7.9 -> 12.0 %, review 2 -> 5, failing 4 -> 8 (SAM 3), stub newly black median 0.09 -> 0.67 %. Gate 0 hard / 0 dark-made-darker in all eight arms. Owner's six (aggregate): review 0, gate 0. denoise follows ISO: 0 on 12 of 16 tuning frames. Sheets (16 tuning originals, retoucher reference, blind Opus judge each): better/same/worse 3/5/8 stub, 2/5/9 SAM 3, 5/5/6 with denoise; crushed black decides most losses. Written into F71 (dated addition), the Result of F141, O15 points at them. No src change.
