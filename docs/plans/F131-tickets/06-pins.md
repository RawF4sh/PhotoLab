# 06. The pins

Status: done
Blocked by: 04, 05
Spec: [F131](../F131-engine-programme.md), sub-feature F131
Who: the session

## Goal

A pin for every default export of today's tree, so that every later ticket can show it changed
no default pixel; and the proof that a pin holds when nothing changed.

## Steps

With `E=out-engine/tree/base/scripts/engine_report.py` and `P=out-engine/pins`.

1. **Two small sets for the quick pins:** `dolomites-12`, the first twelve files of
   `dolomites-raw` by name, and `auto-6`, the first six of `auto-dev-daylight`
   (`sets … --list`).
2. **The sample of `swiss`:** `swiss-120`, drawn once: 120 photos, stratified by the source's
   median brightness in four bands, a burst kept whole (`autoedit.consistency.find_bursts`), the
   six night frames of the `night` set left out. The seed goes into the ledger.
3. **The full pins,** from the run folders that exist (no new render):

   ```
   .venv/bin/python $E pin out-engine/baseline/stub/smoke $P/smoke-stub.json
   .venv/bin/python $E pin out-engine/baseline/stub/dolomites-raw $P/dolomites-raw-stub.json
   .venv/bin/python $E pin out-engine/baseline/sam3/dolomites-raw $P/dolomites-raw-sam3.json
   .venv/bin/python $E pin out-engine/baseline/stub/dolomites-jpeg $P/dolomites-jpeg-stub.json
   .venv/bin/python $E pin out-engine/baseline/stub/events $P/events-stub.json
   .venv/bin/python $E pin out-engine/baseline/stub/opens $P/opens-stub.json
   .venv/bin/python $E pin out-engine/baseline/stub/night $P/night-stub.json
   .venv/bin/python $E pin out-engine/baseline/sam3/night $P/night-sam3.json
   .venv/bin/python $E pin out-engine/baseline/auto/auto-31 $P/auto-31.json
   ```

   and, from one new run each of `swiss-120` (stub), `dolomites-12` (stub and SAM 3) and `auto-6`
   (Auto, SAM 3): `swiss-120-stub.json`, `dolomites-12-stub.json`, `dolomites-12-sam3.json`,
   `auto-6.json`. A new run of a subset is needed because a folder's photos are evened out
   together: a photo's export depends on the folder it is in.
4. **The proof.** Run `smoke`, `dolomites-12` (stub, and SAM 3 with the shared cache) and
   `auto-6` a second time into new folders and `verify` each against its pin. Expected: 0
   changed. If the files differ and the pixels agree, the ledger says so and later tickets read
   the pixel count. If pixels differ, find the cause (threads, the order of the folder) and write
   it down before going on; a ticket then proves "unchanged" with `compare` and a maximum
   difference of 0 against a run made the same day.
5. **SAM 3 against itself.** Run `dolomites-12` with SAM 3 once more with `--no-mask-cache` and
   `compare` it with the cached run. The difference is how far SAM 3 is from itself between two
   cold runs. It is why SAM 3's pins hold only with the cache of this programme, and it is the
   floor under every later SAM 3 comparison.
6. Write `out-engine/pins/README.md` (private): the quick pins are `smoke-stub`, `dolomites-12-stub`,
   `dolomites-12-sam3`, `auto-6`; the full pins are all files; the exact commands of a quick
   check and a full check, to be copied by every later ticket.

## Record

Under Comments: the count of pinned exports per file, the result of the proof (same files, same
pixels with other bytes, changed), the difference of SAM 3 against itself (median and maximum in
levels), and the minutes a quick check and a full check take.

## Done when

- Every pin file exists and the proof reads 0 changed, or the ledger holds the cause and the
  replacement rule of step 4.
- The mask cache is not deleted or rebuilt after this ticket: the SAM 3 pins lean on it.
- No file of the repository changed. No git writes.

## Comments

- 2026-12-14: Partly done in the unattended run of 2026-12-14: pins of the stub smoke, dolomites-raw, dolomites-jpeg, events and swiss runs and the two SAM 3 Dolomites runs (out-engine/pins/); four Dolomites photos per set are duplicates by content and unpinned. Quick verify: smoke 2 of 2 same file; a 12-photo subset must be pinned from the base tree on the same subset (folder-wide brightness consistency), and then reads 12 of 12 same file. Left: the full pins verify.

- 2026-12-14: Sets dolomites-12, auto-6, swiss-120 (seed in the ledger). Pins (out-engine/pins/): smoke-stub 2, dolomites-raw-stub 106, dolomites-raw-sam3 106, dolomites-jpeg-stub 106, events-stub 156, opens-stub 186, night-stub 22, night-sam3 22, auto-31 31, swiss-120-stub 125, dolomites-12-stub 12, dolomites-12-sam3 12, auto-6 6. Proof: smoke 2/2, dolomites-12 stub 12/12, dolomites-12 SAM 3 (cached) 12/12, auto-6 6/6 same file; 0 changed. SAM 3 against itself (cold, --no-mask-cache, vs cached): 0 plainly different, max 0 levels on 12. Quick stub check about 12 min under load; SAM 3 quick check about 5 min with the cache. Commands: out-engine/pins/README.md. The mask cache is kept.
