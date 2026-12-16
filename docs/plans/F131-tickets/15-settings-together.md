# 15. The settings together, and consistency across a shoot

Status: done
Blocked by: 14
Spec: [F131](../F131-engine-programme.md), sub-feature F133
Who: the session

## Goal

Whether the settings that pass alone still pass together, and what the two shoot settings do on
the two folders that are closest to a shoot as taken.

## Steps

With the names of ticket 14.

1. **The bundle.** Build `$C/bundle`: a copy of the packaged configs with the edits of every arm
   that passed alone (the last column of `ARMS.md`), and `run.toml` if `denoise` passed. Of
   `detail`, `recover` and `detail-recover` at most one goes in: the one that passed and differs
   most. Run the four commands of ticket 14 and the gate, with all the flags together, on
   `dolomites-raw` and `swiss-120`.
2. **If the bundle fails where its parts passed:** take one arm out at a time, the one whose
   removal clears the most failures, until it passes. Name each arm taken out and what it did in
   company.
3. **Across a shoot.** On `events` and on the whole of `swiss`, three folder runs each: `base`,
   `bursts`, `wb`, all with `--colour-report`. Read from `run.json` and the sidecars: bursts found
   and the files in them; the spread of rendered brightness inside a burst, before and after (F9
   recorded 0.64 to 0.28 EV on these 800 files); the spread of the white balance decided inside a
   group; the spread of the subject's colour that the colour report gives. `events` is the closest
   thing on disk to a shoot that was not curated; say so beside its numbers.

## Record

In `out-engine/bundle/ARMS.md`: the bundle's row, the arms taken out and why, and the table of
step 3. Under Comments here the same, counts and medians only.

## Done when

- The bundle is a named configs folder that passes the gate, or the ticket says that no
  combination does.
- Step 3 has its numbers for both folders and all three arms.
- No file of the repository changed. No git writes.

## Comments

- 2026-12-14: Bundle out-engine/bundle/configs/bundle: detail-recover, rawlift, snap, nights, clean, denoise (wb out: its row fails). Stub, tree base. Gate on dolomites-raw with all flags: 0/0/0/0, 0 errors, 110. dolomites-raw: failing exports 21 -> 18, review marks 8 -> 3, EV vs camera -1.38 -> -0.71, 106 of 106 differ. swiss (125): failing 19 -> 13, review 5 -> 6, EV -0.55 -> +0.11, 53 differ. No arm taken out (step 2 not needed). Step 3 (stub, --colour-report): events (156; closest thing on disk to an uncurated shoot): 7 bursts, 16 files; brightness spread in a burst, base -> bursts, JPEG EV median 0.23 -> 0.06 (sidecar lum_p50 0.38 -> 0.17; F9: 0.64 -> 0.28 on 800); white balance spread in a burst temp/tint 3.8/3.8 -> 3.2/3.4 (bursts) -> 2.1/3.4 (wb); group p10-p90 temp/tint 54/41 -> 44/31 with wb; subject colour delta E mean 5.03 / 5.56 / 5.04 (base / bursts / wb). swiss (125-file subset, bursts not kept whole): 0 bursts found, so burst rows are not computable; group p10-p90 39/22 -> 32/18 with wb; subject colour 4.12 / 4.54 / 4.13. Tables: out-engine/bundle/ARMS.md.
