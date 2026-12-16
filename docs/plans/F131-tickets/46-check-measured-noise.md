# 46. Measured noise: review, numbers and crops

Status: done
Blocked by: 45, 12
Spec: [F140 sub-spec](../F140-measured-noise.md), programme [F131](../F131-engine-programme.md)
Who: Checker (Opus, high), then the session

## The Checker

Read-only. The diff of ticket 45 against the sub-spec: rule values in TOML, the opt-in set loaded
only with the setting on, the stages in their order, nothing changed with the setting off, the
inspector's numbers as before. Findings as `file:line`.

## The session

Freeze the tree as `out-engine/tree/f140`. Three arms as configs folders under
`out-engine/noise/configs/`: `base`; `iso` (a `run.toml` with `denoise = true`); `measured` (a
`run.toml` with `denoise = true` and `measured_noise = true`). The photos: the frames of `swiss`
at ISO 10,000 and more, the `night` set, and twenty frames of `opens` whose ISO reads 0. For each
arm and set: the folder run with SAM 3 (`--configs-dir ARM`, and `--config ARM/run.toml` where
the arm has one),
`tone_report.py --out`, `collect`, `compare` against `base`, and F7's measure of grain and of
detail kept, as the sub-spec names it. The new rule set does not read the ISO, so "a frame
with its ISO taken as 0" is every frame under `measured`: compare the strength it decides with
the strength the `iso` arm decides for the same frame, on the frames whose ISO is known.

Then the crops: 20 frames, two crops each at 100 % (one flat and dark, one textured), `iso`
against `measured`, on a sheet built with `contact_sheet.py --panel … --crops …` and the shared
sheet cache. No photo of a held-back list and none of the six night frames is on the sheet. A
Checker who is told nothing of the feature says per photo which side is cleaner without losing
detail, or that they are the same.

The closing checks, the full pins, the Result of F140, the row in `docs/FEATURE_PLAN.md`, the
snapshot.

## Record

Per arm and set: luma noise in flat dark patches before and after the edit; detail kept; the
strength decided; photos with ISO 0 and what each arm gave them; the gate; seconds; the sheet's
tally.

## Done when

- With `measured`: noise after the edit is no higher than the source's on the high-ISO and night
  frames; detail kept is 95 % or more; on the frames with a known ISO the strength decided is
  within 10 points of the `iso` arm's (the scale is 0 to 100) at the median; a frame whose ISO
  reads 0 and whose noise is as high as a known frame's gets that frame's noise reduction and
  its gentler sharpening.
- The gate reads 0 and 0; the full pins read 0 changed with the setting off.
- O14 in the spec points at the evidence.
- No git writes: the owner gets a commit block.

## Comments

- 2026-12-14: Partly done in the unattended run of 2026-12-14. Checker: no defect (rule values in TOML, opt-in only with the setting on, off is byte-identical, inspector numbers unchanged, estimate about 10 ms median on 22 MP). Numbers, stub finder only, the 22 night frames, tree f140 (out-engine/noise/): source noise median 1.63 levels; after the edit base 2.13, iso 1.90, measured 2.02; output no noisier than the source on 4, 9 and 10 of 22 frames. Measured against iso: denoise median difference 0, within 10 points on 16 of 22. So the done-when 'no higher than the source' is not met on night frames by either arm (the shadow lift raises noise more than denoise takes away). Not done: SAM 3 arms, swiss ISO 10,000+ frames, the opens ISO-0 frames, the crop sheet and its blind read, the full pins.

- 2026-12-14: Checker (first run): no defect. SAM 3, tree f140, arms base / iso / measured on night (22), swiss ISO 10,000+ (6), opens ISO 0 (20); grain by F7's measure from the exports (out-engine/noise/NOISE.md). Night grain: source 2.64, after 4.91 / 4.54 / 4.27; no noisier than the source 0 / 5 / 3 of 22 (bar missed: the shadow lift adds more than either removes). Detail kept median 0.99 or more (met). measured vs iso strength: median difference 0, 20 of 28 within 10 (met). ISO 0: measured gives 9 of 9 eligible frames at least the matching known frame's reduction and gentler sharpening, iso 0 (met). Gate 0 / 0 (met). Blind crop sheet, 20 frames (no owner frame, no held-back photo): measured better 10, same 10, worse 0. Result of F140 written; O14 points at it. Full pins with the final checkout in ticket 56.
