# 15. Review Auto before the release rounds

Status: done
Blocked by: 04, 05, 06, 07, 08, 09
Spec: [F62](../F62-auto.md), milestone M3
Who: Checker (Opus, high)

## What to build

An independent review of the F62 diff:

- `apply_ops({})` is still the identity, and Simple is unchanged byte for byte on the test corpus
  and the in-repo RAW corpus.
- The halo check catches the prototype's halo.
- Under Auto: no control past its limit, the darkness check off only for landscapes, fault checks on
  everywhere, the unreleased fallback works.
- What leaves the computer is unchanged.

## Done when

- Findings as `file:line` under Comments, each fixed or answered.

## Comments

2026-11-25 — Independent review found and retested six issues. A corrected people scene now reaches the baseline decider (src/autoedit/pipeline.py:512). Retries reuse the same decision and masks (src/autoedit/pipeline.py:41). Auxiliary lights reach the fault check (src/autoedit/quality.py:256). A changed control stays within its limit after backoff (src/autoedit/edit/style_target.py:142). An impossible combined regional range adds no fitted or group correction (src/autoedit/consistency.py:456). A stale landscape vote cannot exempt a portrait (src/autoedit/styles.py:162). Full release sign-off awaits the checked, measured goals in ticket 14.

Compared the two default smoke exports and all 110 native Canon RAW exports with the previous revision. All 112 encoded images matched byte for byte, with no skipped or failed files. Four full-resolution RAWs were additionally replayed from their sidecars with the final renderer and matched again. The default tone report passed on all 110 RAWs. No owner photos were submitted to an external model during this review.

2026-11-30 (owner): The release rounds run on the provisional goals, so this review signs off
against them and no longer waits for ticket 14. What is left: review everything in the F62 path that
changed since the review above (tickets 21 to 28 among it), and the change that lets the release tool
take a provisional goal.

2026-11-30 — Checker: reviewed `52de51d..8cffaac` (src, scripts, tests; tickets 21, 22, 23, 02, 25 to
28 and the aim of 0.5) against the provisional goals. No MUST FIX. One SHOULD FIX:
`tests/test_scene.py` `test_capture_ev_falls_back_to_libraw_only_for_its_own_key` never runs the
fallback in `src/autoedit/imageio.py:178`, and the in-repo CR2 files take Pillow's path, so no test
or byte check guards "only this key" for RAF, ORF, RW2, CR3, ARW or NRW files. A by-hand run with
Pillow's reader made to fail gave `{'capture_ev100': ...}` only. NOTES: the dulled-light check
(`src/autoedit/quality.py:267`) applies to every `assess_pixels` caller that passes a `sun` or
`lights` mask (LightCraft's search, the quality runner), and no default preset passes one. An
inherited fault lets the total reach Simple's excess plus one full budget (`quality.py:406`), as
ticket 21 specifies. An inherited-only first render costs three renders (`src/autoedit/pipeline.py:100`).
With `snap_edges` on, Auto's cloud mask is not snapped, though it is without it (`pipeline.py:502`
against `pipeline.py:512`). Under Auto every timed photo is now analysed before the first render
(`src/autoedit/consistency.py:534`). On the stub masks one RAW frame (3D6A4885)
gains `severe_region_boundary_artifact` at every strength down to 12.5 % and ends on Simple. Look at
it again on SAM 3 masks in the sheet.

Results. `apply_ops({})` is the identity (direct run and `test_identity_is_noop`); `edit/` is
unchanged. Simple was rendered from HEAD and from `git archive 52de51d`: both smoke exports and all
110 RAW exports match byte for byte. The tone report on HEAD found 110 of 110 complete,
0 dark→darker, 0 pushed to clipping and 0 errors. The halo check is unchanged and still catches the
prototype's halo: Dolomites `fit_regions` 0.2592 and `fit_light` 0.2110 fail, `fit_global` 0.0746
and the editor's 0.0724 pass, against a limit of 0.12. Under `--style auto --auto-unreleased` at
strengths 1.0 and 1.5 (smoke with each landscape scene, 13 RAWs), 16 Auto renders had no control,
region plus frame or move past its scene limit. People, other and zero-strength frames matched
Simple byte for byte. Fault checks ran on every landscape frame, and two pull-backs to 12.5 % and 0 %
were for added faults only. Without `--auto-unreleased`, every scene from `--scene` (people,
landscape, other and the four finer scenes) plus the detected run gave Simple byte for byte, with
the "Auto is not ready for <scene>. Used Simple." note. Nothing new leaves the computer: no changed
line touches the LLM decider, Gemini assist, the pair scripts or any network call, and `scripts/`
did not change. `run_all` passed with both Pythons (1445 + 4 skipped; 1449).

2026-11-30 (session): The SHOULD FIX is answered. `test_capture_ev_falls_back_to_libraw_only_for_its_own_key`
now runs the fallback: a RAW container Pillow cannot read gains `capture_ev100` and nothing else, and
one Pillow can read keeps its own tags. Called directly against two broken copies of `imageio.py`
(always falling back; adding an ISO), the test fails on both, and it passes on the tree. Both suites
are green (1445 passed and 4 skipped; 1449 passed). The NOTES need no change before the release
rounds: they are behaviour ticket 21 specifies, run time only, or a frame to look at again in the
round's sheet. Auto is signed off for the release rounds on the provisional goals.
