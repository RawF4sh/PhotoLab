# 14. Each waiting setting, alone

Status: ready-for-agent
Blocked by: 13, 07
Spec: [F131](../F131-engine-programme.md), sub-feature F133
Who: the session

## Goal

One table of what each of the fourteen settings does by itself, on the same photos, with the same
tools. Until now each was measured in its own spec, on its own day.

## Steps

With `T=out-engine/tree/base`, `C=out-engine/bundle/configs` and `R=out-engine/bundle/runs`. One
SAM 3 job at a time; every output folder gets the cache link first. For each ARM of
`out-engine/bundle/arms.tsv` and each set S of `dolomites-raw` and `swiss-120`:

```
AUTOEDIT_PROFILE= PYTHONPATH=$T/src .venv/bin/python -m autoedit.cli run out-engine/sets/S $R/ARM/S --backend sam3 --workers 1 --configs-dir $C/ARM
AUTOEDIT_PROFILE= .venv/bin/python $T/scripts/tone_report.py out-engine/sets/S --out $R/ARM/S --json $R/ARM/S.ships.json
AUTOEDIT_PROFILE= .venv/bin/python $T/scripts/engine_report.py collect $R/ARM/S $R/ARM/S.collect.json
AUTOEDIT_PROFILE= .venv/bin/python $T/scripts/engine_report.py compare $R/base/S $R/ARM/S $R/ARM/S.compare.json
```

The `denoise` arm also takes `--config $C/denoise/run.toml` in the first line. Then the gate, for
every arm whose line in `arms.tsv` has flags:

```
AUTOEDIT_PROFILE= .venv/bin/python $T/scripts/tone_report.py out-engine/sets/dolomites-raw --render --fail-on-regression FLAGS --json $R/ARM/gate.json
```

Check first, on one photo, that an arm's folder run and its gate flags switch on the same thing:
the sidecar's `audit.run_config` shows the setting.

This is the longest measurement of the programme: fifteen arms on 230 photos. By the recorded 10 s
a photo it is about nine hours, less where the mask cache is warm.

## Record

`out-engine/bundle/ARMS.md` (private), one row per arm:

- the gate: dark made darker, pushed into clipping, photos pulled back and how far, the median EV
  against the camera;
- what ships: exports that fail the pixel check, by check; review marks; against `base`;
- photos that differ from `base` by 2 levels or more, the median and the largest difference;
- the median seconds per photo against `base`;
- pass or not: the gate reads 0 and 0, and neither failing exports nor review marks rise above
  `base`.

Each row stands beside what the setting's own spec recorded (F5 to F9, F34, F39, F44, F46, F50,
F51, F55, F71). Under Comments here: the table, counts and medians only.

## Done when

- Every arm has its row, or a line saying what failed to run and why.
- An arm that could not be switched on by its folder is named, not silently measured as `base`.
- No file of the repository changed. No git writes.

## Comments

- 2026-12-14: Partly done in the unattended run of 2026-12-14: the gate per flagged arm on dolomites-raw with the stub (out-engine/bundle/ARMS.md): no arm changes the gate's 0; rawlift moves the median EV against the camera from -1.33 to -0.80 and pulls back 14 instead of 12; highlight_hold keeps already-blown snow white (checked by hand, as designed). Left: arms needing a configs folder, other sets, SAM 3.

- 2026-12-14: All 12 flagged arms' gates finished (out-engine/bundle/ARMS.md): none changes the gate's 0; pulled back 11 (clean) to 14 (rawlift, recover) against 12; only rawlift moves the median EV against the camera (-1.33 -> -0.80). bursts and wb (configs folders) not run.
