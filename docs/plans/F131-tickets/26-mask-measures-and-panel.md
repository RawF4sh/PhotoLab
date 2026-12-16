# 26. The mask measures, and a panel on the 40 least stable

Status: done
Blocked by: 25
Spec: [F131](../F131-engine-programme.md), sub-feature F135
Who: the session, then a Checker (Opus, high)

## Goal

The first numbers on how stable SAM 3's masks are on the owner's kind of photo, per concept, and
a reader's word on what the unstable ones get wrong.

## Steps

Freeze the tree as `out-engine/tree/f135`. With `E=out-engine/tree/f135/scripts/engine_report.py`
and `M=out-engine/masks`. One SAM 3 job at a time.

```
AUTOEDIT_PROFILE= .venv/bin/python $E masks out-engine/sets/dolomites-raw $M/dolomites-raw.json --backend sam3 --pair-with out-engine/sets/dolomites-jpeg --overlays $M/overlays --worst 20
AUTOEDIT_PROFILE= .venv/bin/python $E masks out-engine/sets/dolomites-raw $M/dolomites-raw-lifted.json --backend sam3 --pair-with out-engine/sets/dolomites-jpeg --set raw_mode=preview_ev_headroom
AUTOEDIT_PROFILE= .venv/bin/python $E masks out-engine/sets/swiss-120 $M/swiss-120.json --backend sam3 --overlays $M/overlays --worst 10
AUTOEDIT_PROFILE= .venv/bin/python $E masks out-engine/sets/events $M/events.json --backend sam3 --overlays $M/overlays --worst 5
AUTOEDIT_PROFILE= .venv/bin/python $E masks out-engine/sets/auto-dev $M/auto-dev.json --backend sam3 --overlays $M/overlays --worst 5
```

If the five would take more than six hours, each runs on 60 photos drawn by a recorded seed
(`--limit` on a shuffled copy of the set), and the table says so.

Then the Checker gets the 40 overlays and is asked, for each: is the first outline right, the
second, both, or neither; and what kind of miss it is: nothing there, the wrong thing, a part
missing, too much taken in, an edge in the wrong place. Photos of a held-back list and the six
night frames are not among the 40.

## Record

Per concept and set: asked, found, found in the mirror, found in the pair; the median overlap for
mirror and for pair; the share of the frame that changes its region; scores just under the
threshold; frame-edge gaps; holes. The same for the lifted RAW decode against the camera's JPEG.
The panel's forty answers by kind of miss. Under Comments, counts and medians only.

## Done when

- The table exists for the five runs, with the sample size where it was cut.
- The panel's answers are counted.
- No file of the repository changed. No git writes.

## Comments

- 2026-12-14: Five runs on the full sets (no sample cut): dolomites-raw 110, dolomites-raw lifted 110, swiss-120 125, events 156, auto-dev 97; 0 failed. Table: out-engine/masks/MASKS.md. Mirror overlap medians: sky 0.99-1.00, mountain 0.97-0.98, grass 0.93-0.96, water 0.89-0.99, snow 0.86-0.96. RAW against its camera JPEG (dolomites): sky 0.99, mountain 0.97, grass 0.93, water 0.86, snow 0.60 (found 5 of 110; one side only on 6); lifted decode: snow 0.72, one side only on 4. Just under the threshold: at most 7 photos per concept and set (grass on events). Region change medians 0.00-0.02. Panel (40 worst-first overlays, one blind Opus Checker): both right 2, first only 13, second only 15, neither 10; misses per outline: nothing there 25, part missing 14, wrong thing 6, too much taken in 5, edge in the wrong place 0.
