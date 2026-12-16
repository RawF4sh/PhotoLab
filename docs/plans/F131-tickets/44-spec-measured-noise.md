# 44. Sub-spec: noise the engine measures

Status: done
Blocked by: 07
Spec: [F131](../F131-engine-programme.md), sub-feature F140
Who: Planner (Fable, max)

## Goal

Write `docs/plans/F140-measured-noise.md`. Today the rules know a photo's noise only by its EXIF
ISO:

- `sharpen = 7 * (1 - min(iso, 6400) / 12800)` (6 in place of 7 for people);
- with `denoise` on: `denoise = 100 * clamp((iso - 800) / 5600, 0, 1) * clamp(0.4 + 0.75 * planned_exposure, 0.4, 1)`,
  and 0 when the photo's extended statistics are not valid.

A file whose ISO reads 0 (CR3 and RAF files do, F31) is sharpened in full and never denoised. The
denoise rule counts the planned exposure and not the shadow lift, which is up to 1.5 EV and is
most of a night sky's lift (F71). The app's inspector already estimates noise from the picture
(`web/inspection.py::noise_sample`), with the note that it must never be fed back into the edit
and that it is not calibrated (F113).

## What the sub-spec must settle, each with a number

1. **Is the estimate good enough to decide on.** On the photos of `swiss` (ISO from EXIF, RAW
   files and JPEGs apart, since a camera's JPEG is already denoised): the rank correlation of the
   estimate with ISO. On made-up noise of known strength: is it linear. What else moves it:
   brightness of the frame, fine texture (a forest), sharpening in a JPEG. **Stop:** a rank
   correlation under 0.7 on the RAW files means no rule is built on it; the sub-spec then says
   what it reads instead, and tickets 45 and 46 are set to `wontfix`.
2. **Where it is taken.** From the decoded picture at its own size, before any edit: a downscale
   averages noise away. The seconds it costs on a 22 MP photo. Whether it is taken on every run
   or only with the setting on.
3. **The statistic:** `noise_levels` in `GlobalStatsModel`, what it means in one sentence, and
   what changes in the sidecar and in the settings and API snapshots.
4. **The rule set:** `[opt_in.measured_noise.<scene>.global]` with `denoise` and `sharpen`
   written in `noise_levels` and in the whole planned lift, and the new rule variable
   `planned_shadows_ev`, made the way `planned_exposure` is. First values fitted so that on the
   RAW files of `swiss` with a known ISO the new rule gives the ISO rule's strength within 10
   points (the scale is 0 to 100) at the median.
5. **The setting:** `measured_noise`, off. What it does without `denoise` (sharpening only), and
   beside `night_sky` and `gentle_nights`.
6. **The inspector's note.** The estimate moves to one shared place and the inspector imports
   it. The note is rewritten to say what may be fed back (a measure of the source) and what may
   not (a read-out of the edited preview).
7. **The measure of success:** F7's own (grain in flat dark patches, in 8-bit levels, and detail
   kept in textured patches). Name the code that measured it and reuse it.
8. The files ticket 45 may touch, its tests (a math test for the estimate, a golden test for the
   rules), and the acceptance numbers for ticket 46.

Prototypes live under `out-engine/noise/proto/`.

## Done when

- Point 1 is answered with its numbers, and the stop was applied or not.
- Ticket 45 can be built without a decision left open.
- `python3 scripts/check_public_repo.py` passes. No git writes.

## Comments

2026-12-14: sub-spec written, `docs/plans/F140-measured-noise.md`. The stop is not applied: the inspector's estimate as it is ranks the 58 `swiss` RAW files by ISO at 0.54, but read off near-black and near-white pixels and in patches of mean luma 0.6 or less it ranks them at 0.75 (camera JPEGs 0.76); the measured rule differs from the ISO rule by 0 points at the median (16 at most). Owner decisions O-F140-1 to O-F140-6 are in the sub-spec, with defaults.
