# 15. The settings together, and consistency across a shoot

Status: ready-for-agent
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

None yet.
