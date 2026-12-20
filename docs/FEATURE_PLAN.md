# AutoEdit feature plan

Engine first, interface later. This plan lists the engine, CLI and API features to build before the
Studio UI is rebuilt and before the desktop app and website work starts. It was written on
2026-11-10 against the code as it stands after the improvement loop (see `CHANGELOG.md`).

Features are built one at a time, in the order below, through the loop described in
[AGENT_ROUTING.md](AGENT_ROUTING.md). Each feature starts with a spec in `docs/plans/`. Update the
status column here whenever a feature moves.

Extended on 2026-11-16 with phases 8 to 11 (F21 to F35), at the owner's request: a check for
what a photo gives away, film looks and filters, a style that grows from the owner's edits, and
more kinds of photography. The kinds have their own file, [GENRES.md](GENRES.md).

F36 was added and built the same day, ahead of F21 at the owner's word ("F36 first"): F21 asks
SAM 3 for about 20 more things per photo, and F36 makes each of them a light pass.

F37 was added on 2026-11-16 and is built ahead of F21's open tasks at the owner's word ("Yes,
F37 first"), because those tasks wait for the measurement on the owner's photos. Its spec is
[F37](plans/F37-point-and-tell.md).

Extended on 2026-12-02 with phase 13 (F63 to F70), because F1 to F62 are built or closed and
every open ticket of Auto (F62) waits for the owner. Six features need nothing from the owner and
come first: what Auto records, what a pull-back costs it, a release that installs, and setup and
scenes in the app. Two need the owner: installers, and a Style from your own edits.

## Order and status

| ID | Feature | Size | Status |
|---|---|---|---|
| F1 | Export keeps metadata and colour profile | S | done |
| F2 | Region instructions | L | done |
| F3 | Per-photo adjustments | M | done |
| F4 | Throughput | M | done |
| F5 | Black and white point | M | done, off by default (`--levels`): safe, small effect |
| F6 | Highlights | M | done, off by default (`--highlight-hold`); the RAW highlight option was measured and removed |
| F7 | Noise | M | done, off by default (`--denoise`) |
| F8 | Defaults | S | done: the mechanisms exist, no default changed; three decisions wait for the owner |
| F9 | Shoot consistency v2 | M | done, off by default (`--consistency bursts`) |
| F10 | Export presets | S | done |
| F11 | User config layer | M | done |
| F12 | Taste calibration | L | done as a tool; the owner's own calibration and blind test are open |
| F13 | Settings schema | S | done |
| F14 | Model manager | M | done; a real download was not made in the unattended run |
| F15 | API contract | S | done |
| F16 | More input formats | S | done. Verified HEIC and HEIF input through JPEG export with the optional reader on 2026-12-13. [Result](plans/F16-input-formats.md) |
| F17 | LLM path refresh | S | done as code; one real call with the owner's key is open |
| F18 | Shaped light: gradients, ovals, a sun glow | M | done; the automatic glow is off by default |
| F19 | Follow-up edits | M | done |
| F20 | Free-text instructions (more words, a local model) | M | done |
| F21 | Reveal check: what a photo gives away | L | done, off by default (`--reveal-check`, `autoedit check`, "Check before sharing" in Studio); measured on 134 of the owner's photos (plates 14 of 14); seven kinds unmeasured and marked "may miss"; tiles not built; spec [F21](plans/F21-reveal-check.md) |
| F22 | Hide on request: cover, mosaic, blur | M | built, off by default (`--hide plate,face`, `--hide-method`, `hide` and `hide_method` settings, a Hide control in the app); the owner said yes to the content rule on 2026-11-22; a real photo at full size is still to be looked at; spec and result [F22](plans/F22-hide-on-request.md) |
| F23 | Grain | M | done, off by default (`--grain N`, a look's `grain`, "add grain"); the owner looks at the crops in `out-features/F23/` |
| F24 | Black and white, and film looks | M | done, off by default (`--look bw_classic`, `bw_red_filter`, `bw_soft`, `film_warm`, `film_cool`, `film_faded`, `cross_process`, `instant`); the owner looks at the sheets in `out-features/F24/` |
| F25 | LUT files | S | done, off by default (`--lut FILE.cube`, `--lut-amount N`; `autoedit looks lut NAME -o FILE.cube`); the owner tries a LUT of their own |
| F26 | Surprise me | S | done (`--look surprise --seed N`, `"surprise": true` on `POST /variants`, a Studio button) |
| F27 | Style from your edits | M | done, off by default (`history = true` under `[run]`, `autoedit style suggest`); the blind check and the Studio card are open, and no real history exists yet |
| F28 | Look files: export, import, preview card | M | done (`autoedit looks export`, `import`, `card`; CLI only); which sample photos a card shows by default waits for the owner |
| F29 | Teaching mode | M | done as engine and API (`steps` and `try` on `POST /preview`); no page until the test UI; "your style" waits for a real history (F27) |
| F30 | Genre packs | M | done for the mechanism and two packs (`--genre`, `autoedit genres list`, own packs in the profile); both packs untested by the spec's bar (one photo pulled back each); every other kind waits for photos; spec [F30](plans/F30-genre-packs.md) |
| F31 | Night sky tools | M | done, off by default (`--night-sky`, `--genre astro`, untested: 6 night photos, the bar is 20); the `astro` look has no `preserve_exposure` (an open owner question); the owner's 20 night photos and blind sheet are open; spec [F31](plans/F31-night-sky.md) |
| F32 | Geometry: straighten and crop | L | done, off by default (`--straighten`, `--aspect W:H`, `aspect` in an export preset); upright is not built: it needs photos of buildings; the owner's yes on cropping is open; spec [F32](plans/F32-geometry.md) |
| F33 | Merge frames: brackets, stacks, focus series, trails | L | done as a tool (`autoedit merge FOLDER [-o DIR]`, modes `average`, `brackets`, `focus`, `trails`); tested on made-up frames and on brackets made from real RAW files; a real bracket, night series and focus series are open, the corpora hold none; spec [F33](plans/F33-merge-frames.md) |
| F34 | Exact colour and clean backgrounds | M | done, off by default (`--neutral X,Y`, `--neutral-from FILE`, `--backdrop`, `--consistency-wb`, `--colour-report`); checked on made-up pictures only, a real set is open; spec [F34](plans/F34-exact-colour.md) |
| F35 | Pick the keepers | M | done as a tool (`autoedit pick FOLDER [-o DIR] [--copy]`); the check against the owner's own keepers on a shoot of 30 bursts is open |
| F36 | Speed and frameworks: SAM 3 reads each photo once | M | done (built before F21); a lock for SAM 3 jobs was built, measured and dropped; the worker default waits for the owner |
| F37 | Point and tell: circle a thing, say what to change, see how it was done | L | done (built before F21's open tasks; T9, the preview of a large photo, added on 2026-11-17); five things found on the way: three done on 2026-11-18 (disk cap, Studio limits from the server, the guide section), two wait for the owner (filling holes, the "bigger" message) |
| F38 | AutoEdit Lab: a minimal test UI | M | done (`/lab`, `web/static/lab.html`): a second page beside Studio for the features of the unattended run; Studio and the API unchanged; spec [F38](plans/F38-test-ui.md) |
| F39 | Masks that reach the frame edge | S | done, off by default (`--snap-edges`); spec [F39](plans/F39-edge-masks.md) |
| F40 | An exit code for failed photos | S | done (`run --strict`); the default stays 0 until the owner says otherwise; spec [F40](plans/F40-failure-exit-code.md) |
| F41 | Search by what is in the photo, and keywords | M | done (`autoedit find`, `autoedit keywords`, keywords as `.xmp` beside the export); spec [F41](plans/F41-search-and-keywords.md) |
| F42 | Edit declaration | M | done (`autoedit declare`); no signing (C2PA needs a certificate); merged frames not declared; spec [F42](plans/F42-edit-declaration.md) |
| F43 | Timelapse flicker | M | done, off by default (`--consistency timelapse`); tested on made-up frames, a real timelapse is open; spec [F43](plans/F43-timelapse-flicker.md) |
| F44 | RAW highlight recovery | M | done, off by default (`--raw-recover`); tone gate 0 and 0, and the highlight rules hold recovered highlights without adding exposure headroom. F54 restores source highlight detail: 0066 now keeps its full edit; 0103 still receives the 75% safety blend in the integrated run. Blind gallery of 48 photos, off vs on, built for the owner. spec [F44](plans/F44-raw-highlight-recovery.md), follow-up [F54](plans/F54-editing-workspace.md) |
| F45 | Dehaze by distance | S | not built: measured as covered by the existing dehaze and region rules; spec [F45](plans/F45-distance-dehaze.md) |
| F46 | Lens fixes: colour fringes | S | done, off by default (`--lens-ca`); vignette correction left out, a per-lens median over a shoot is an owner decision; spec [F46](plans/F46-lens-fixes.md) |
| F47 | Copy edits to similar photos | M | done (`autoedit sync PHOTO`); spec [F47](plans/F47-copy-edits.md) |
| F48 | Watermark and gallery | M | done (watermark keys in an export preset, off unless set; `autoedit gallery`); spec [F48](plans/F48-watermark-and-gallery.md) |
| F49 | A minimal interface, on the desktop and in the browser (replaces Studio and the Lab) | L | done (U0–U11; installers U12 wait for the owner's signing decision and are planned as F69); spec [UI-minimal](plans/UI-minimal.md) |
| F54 | A saved editing workspace | L | done: saved controls, projects/history, quick previews, visual looks/reference, comparison/zoom, folder/review navigation, selective sync and recovered highlight detail. 1,185 tests and both 110-photo RAW tone gates pass; spec [F54](plans/F54-editing-workspace.md) |
| F50 | Sky detail: a highlight roll-off that keeps faint cloud | M | done, off by default (`--highlight-detail`); with `raw_recover` 0066 and 0103 keep their full edit; tone gate 0 and 0; replaces the unreleased `recover_detail` step (owner, 2026-11-22); default by blind vote; spec [F50](plans/F50-sky-highlight-pull.md) |
| F51 | Faster previews: half-size analysis, quicker WebP, half-size thumbnails | M | done; `fast_analysis` off by default (tone gate 0 and 0, no photo newly pulled back, 0051 moves 1.7 levels); WebP and thumbnails always on (owner's yes on thumbnails); spec [F51](plans/F51-fast-analysis-decode.md) |
| F52 | Lens vignette profiles from the camera's own JPEG | M | done, off by default (`autoedit lens-profile`, `--lens-vignette`, as strong as the camera); 6 buckets cover 87 of 110 corpus photos; tone gate 0 and 0, one photo (0095) newly pulled back to 75 %, one (0065) no longer; spec [F52](plans/F52-lens-vignette-profiles.md) |
| F53 | Reveal check precision for the seven unmeasured kinds | M | Measurement tool repaired 2026-12-13. Imported marks, candidate disputes and scoring tested. Still needs owner labels, about 20 examples per kind, before calibration. [Spec](plans/F53-reveal-check-precision.md) |
| F55 | Guided photo workflow and Gemini suggestions | L | done: object selection/sliders/brushes, framing/native detail, portable presets, first-use guidance and reviewable Gemini adjustments. Reopening after an app restart has a guided recovery step. 1,233 tests and stub/browser checks pass; both earlier 110-photo RAW gates pass. Natural-clean candidate stays opt-in pending owner blind preference; spec [F55](plans/F55-guided-photo-workflow.md) |
| F56 | Editable changes, adjustable suggestions and recipes | L | done: Changes list, individually selectable suggestions, portable recipes and folder planning. Browser and export checks pass, and an independent check on 2026-11-23 found and fixed three gaps (see the spec). Open, both the owner's steps: the live Gemini assessment and the [LightCraft measurements](plans/F56-lightcraft-check.md); spec [F56](plans/F56-connected-editor-and-lightcraft.md), first and larger version [F56 full vision](plans/F56-full-vision.md) |
| F57 | AI editing modes with Gemini, and photographer references | M | built on 2026-11-24 and replaced in the interface by F58 the same day: no page asks Gemini from Automatic any more, and **Ask Gemini** in the editor is the optional path. The server side was checked on 2026-11-24 for what leaves the computer; spec [F57](plans/F57-ai-editing-modes.md) |
| F58 | Original-first photo editor and RAW import | L | built on 2026-11-24 on the fallback of its decision D1 (AutoEdit's photo screen is the editor, LightCraft opens as Fine-tune), then checked by a second session with eight fixes. Automatic edit and Photo editor share the local edit. The editor has the split comparison, Isolate, Learn and optional Ask Gemini. Fine-tune restores LightCraft's settings from the project and exports at full size through AutoEdit. Open, the owner's: the RAW brightness default (D6), whether Automatic evens a folder's brightness (D12), and LightCraft's remove and fill tools (D4); spec and results [F58](plans/F58-editor-sidebar-and-cr2.md), [probe](plans/F58-probe.md) |
| F59 | Photographer-directed local styles | L | engine built on 2026-11-24 and checked by a second session with six fixes; **no specialized style is released**. Each landscape candidate ran one round and missed its bars. Against Standard on 24 held-back photos, better / same / worse was 5 / 9 / 10 for Blue hour, 2 / 19 / 3 for Sunset glow and 3 / 0 / 21 for Moody landscape. Standard is unchanged. Next: round two in [F61](plans/F61-style-round-two.md). Open: finished portraits for Natural portrait; spec and results [F59](plans/F59-local-styles.md) |
| F60 | Web photo evaluation loop | L | tools built and first run done on 2026-11-24, checked by a second session with eleven fixes: 491 files fetched inside the approved budgets, 186 of 190 format samples opened and exported at full size, one round per landscape style, six blind galleries for the owner's vote. FiveK is used for measuring only. One photographer is on both sides of the frozen split; round two does not use the group that crossed; spec and results [F60](plans/F60-web-photo-loop.md) |
| F61 | Style round two: unedited originals and four engine changes | L | engine changes and loop tools (T1 to T8) built and checked on 2026-11-24. The FiveK originals were fetched the same day (101 pairs, 6.1 GB) and the **Blue hour round ran on 16 night originals: no release, stopped for an owner decision**, held-back photos still shut. Without its sky range the candidate won 10 of the 10 photos that differ; the owner kept that change, and it is in the packaged candidate with a fix of the lamp rule. Against Standard it stands at 1 / 8 / 7 on night frames and 4 / 9 / 3 on dusk frames, where it wins on twilight with buildings. The first round tuned and judged the styles on finished photos, where the right edit is close to none, so round two tests on RAW originals and starts from the owner's examples again. Built: a style aims inside its range, every searched control has a limit, a move may work inside several regions, a band is placed on a waterline only, FiveK pairs by time of day, a split by shoot, and the release bar as a command. On the owner's three examples the start values of round two bring the distance from the photographer's result from 0.52 to 0.42, from 0.70 to 0.37 and from 0.86 to 0.80 stops. On the owner's answer to O8 Blue hour ran a round on twilight frames (the last 49 FiveK pairs fetched): on 24 held-back photos it beats Standard on 11 of 15 decided and is closer to the retoucher, and misses the bar by one clear loss (a lit fountain blown to white). In the owner's blind vote (O9, 2026-11-25) all 24 pairs looked the same, so Blue hour is not released. No round follows here: F62 retired the three landscape styles on 2026-11-25; spec and results [F61](plans/F61-style-round-two.md) |
| F62 | Auto edits toward a scene goal | L | Implemented behind per-scene release checks. Simple is the default. The scene check is met provisionally: 79/85 sure and owner labels (92.9 %) on a card folder, with an unused folder to confirm it. Free local screening kept 30 of 96 licensed Play Raw pairs. Daylight has a 40-pair blind review ready. The release rounds run on provisional goals (owner, 2026-11-30); measured goals wait for pairs. The rounds are pending. [Spec and evidence](plans/F62-auto.md) |
| F63 | Auto says why each control stopped | S | done 2026-12-02: `fit` records one row per goal measure with one of seven reasons, written as `audit.auto.measures` on an Auto photo, and `scripts/auto_release.py why FOLDER` counts them from sidecars alone. No pixel changes: 31 of 31 development exports byte-identical. On the 31: colour is held by vibrance's limit and its shared budget, contrast by its cost to the other measures, cooler shadows by the clipping budget, and a measure inside its range can cost its control a large move (the highlight grade up to +162) to hold it; spec and result [F63](plans/F63-why-each-control-stopped.md) |
| F64 | A release that installs | S | done 2026-12-09: 0.3.0 is out on the GitHub release page only, the owner's choice, with the wheel, the sdist and the three installers. The Windows jobs and the install job passed on pull request 1 (2026-12-08). `tests/test_packaging.py` checks the `package-data` patterns and the version; the release job checks the wheel against the checkout and the tag against the version, and goes to PyPI only with `PUBLISH_TO_PYPI`; CI installs the built wheel outside the checkout and runs it; Windows joins the tests; the README installs a release with pipx. On this Mac a wheel built and installed with no download ran the stub run and served the app's page; spec and result [F64](plans/F64-a-release-that-installs.md) |
| F65 | Auto's time per photo | S | done 2026-12-02, measured first: an Auto folder took 6.6 and 7.2 times the Simple folder on the 31 development daylight photos and the 12-photo sheet, most of it the safety loop's later renders. The plan's loop on the analysis picture was measured and not built. A try costs half a full-size render or more, so under the plan's rule it is slower than today's loop, and without the rule 6 of the 43 photos end lower. Built instead: Auto's fit measures only what its goal names. Every export is byte-identical, and Auto / Simple fell to 4.6 and 5.9. Twice Simple needs F66, the loop planned again after it, and one analysis per photo; spec and result [F65](plans/F65-autos-time-per-photo.md) |
| F66 | Auto keeps the rest of its edit when one part fails a check | S | done 2026-12-03, measured first. Auto's fit takes no white of the original down: a step that would take a white under `[auto] white_hold` (0.98) in any channel is refused, as a step that clips is. On the 97 development photos 46 are pulled back where 61 were, the white check is among the faults on 5 where it was on 27, and the median distance from Simple rises from 2.32 to 2.71. At full size on the 31, 14 are pulled back where 18 were, with 78 full-size renders where there were 102; an Auto folder takes 4.0 and 4.3 times the Simple folder, where it took 4.6 and 5.9. A fresh blind panel named a clear fault of these kinds on 4 of the 12 photos the change alters, where ticket 31's second panel named 6: the greyed whites are gone, and rims and mask edges show on three photos that now end higher. No remedy for flat areas is built: the regions' try keeps no more of the edit, and a trimmed outline leaves the part of the fault the check cannot count (owner step O1). Spec and result [F66](plans/F66-auto-keeps-its-edit.md) |
| F67 | Selection setup inside the app | M | done 2026-12-03. `models.status` names the missing steps in order (the packages, Meta's licence, the weights), and Settings › Object selection setup and the readiness card show them. Install adds the four packages of the `sam` extra on a click, the size said first (0.7 GB on a Mac), and only where the app runs in an environment of its own (a venv; pipx makes one); elsewhere the step shows the one command to copy, and a frozen program says it cannot add packages. Download takes only the eight files SAM 3 loads (3.4 GB) and a pasted Hugging Face token, sent with that download only and saved in no file, log, job record, response or browser storage; the hub library keeps it in memory until AutoEdit closes. A refused download names the licence step, not a terminal command, and the terminal's words now name `hf auth login`: `huggingface-cli login` no longer works. The card says ready only when SAM 3 starts. Tested against a fake installer and a fake hub, and walked in the app against them; one real setup is the owner's (O1). Spec and result [F67](plans/F67-selection-setup.md) |
| F68 | Scenes across a folder | M | done 2026-12-03. A job item, `/run-one` and the manual export say the scene, how it was reached (`scene_how`: set by the user, the photo's own light, a daylight guess, the neighbours, the broader scene) and, under Auto, whether Simple made the edit; the project keeps them with the export. The folder grid names each export's scene on its tile, filters by scene with the unsure photos first, and **Set scene** changes the ticked photos of the view in one step, with **Undo** for the photos not changed since. Automatic edit's result counts the photos per scene and lists the unsure ones, each opening Photo editor on AI Edit. Photo editor's Scene field shows under every style, and its preview now sends a scene set by hand under every style, as a batch already did. No engine change: default exports byte-identical. Walked with the stub on the sample set and the smoke corpus, in light and dark, at 1,024 and 375 px. Spec and result [F68](plans/F68-scenes-across-a-folder.md) |
| F69 | Installers (U12 of F49) | L | built 2026-12-04 in the unattended run, without a build; released in 0.3.0 on 2026-12-09. In the tree: `installer/` (the launcher, the build script, the PyInstaller spec file, the Windows installer's script, the pinned build tools), `scripts/check_build.py` and `.github/workflows/installers.yml`, on a pull request that touches them and by hand. An installer build adds the SAM 3 packages on F67's click with the pip its Python ships, into a folder of its own in the cache, appended to the import path; `autoedit models install` and `app --self-test` are new; 15 tests. First built by the job on pull request 1 (2026-12-08): on all three systems the build passes its checks, opens its window, and after `models install` `doctor` says SAM 3 is ready; a `.dmg` of 40.9 MB, a Windows installer of 34.5 MB, an AppImage of 264.7 MB. Windows needed `python3.dll`. The walk (T6) passed on the run's macOS build the same day, and on 2026-12-09 that build installed the SAM 3 packages and edited a photo with SAM 3 (T3). On 2026-12-09 the owner chose unsigned first builds, the notices file, the package index's PyTorch (5.6 GB on Linux) and the bundle identifier `io.github.rawf4sh.autoedit`; `release.yml` now calls the job and attaches the three files. The README's Download part and APP_GUIDE's "Installed app" are written for 0.3.0, the `.dmg` for testers until it is signed. The tag `v0.3.0` built the three again, and the release carries them. Not done: O2, D3 and O4. D1 to D11 and the owner's steps: [spec](plans/F69-installers.md) |
| F70 | A Style saved from your own edits | M | Pair count and active-edit checks added 2026-12-13. Initially done 2026-12-04, off by default. `autoedit style save NAME ORIGINALS FINISHED`, or Tools › Your style from the photos finished in Photo editor, measures a goal per landscape scene from the user's finished photos against Simple's render and writes only numbers, the label and the tables' names into the profile; the Style stands beside Simple and Auto with Auto's limits, fault checks and strength, a scene without a goal of its own is edited as Auto edits it, and `style delete NAME` removes it; 24 tests. Open: the owner's blind sheet (7 of 10 against Simple) on a dozen or more own finished photos of one scene. [spec](plans/F70-style-from-your-edits.md) |
| F71 | Simple on night frames | M | Experimental Gentler night shadows built 2026-12-13, off by default. Previewed with both finders on one licensed frame. The owner's D1 to D6 decisions, representative originals and blind vote remain open. [Evidence and trial](plans/F71-simple-on-night-frames.md) |
| F72 | Say only what is true about named things | S | done 2026-12-07: the stub stops passing its centred oval off as a dress, a suit or a person, and foliage as flowers; `autoedit run` and the Folder view name each typed instruction that found nothing, and a stub run names what it did not look for; `models status` and `doctor` name the package that keeps SAM 3 from loading. Default exports byte-identical (5 photos); both suites green. [spec](plans/F72-say-only-what-is-true.md) |
| F73 | Before and after, and why, in Automatic edit's result | M | done 2026-12-07: a tile per export with **Before** (the original in its place), **Why** (the notes of its sidecar) and its name, which opens Photo editor. No engine change; walked with the stub under Simple and Auto, and at 375 px. [spec](plans/F73-automatic-before-after-and-why.md) |
| F74 | App batches that survive a restart | M | done 2026-12-07: a batch of the app keeps a record in its export folder; after the app closes or stops, choosing or opening the folder again offers **Finish it**, which edits the rest into the same folder under the same names. Walked with the stub: the server killed after 2 of 5 photos, in Automatic edit and in the Folder view. [spec](plans/F74-app-batches-survive-a-restart.md) |
| F75 | A walk through a folder of 500 photos | S | closed 2026-12-07: on 500 generated 12 MP photos the app's memory stayed flat (about 2.5 GB resident with the stub; a footprint of 11 to 16 GB with SAM 3), every photo got its export and sidecar, the result screen and the Folder view's grid load and scroll, and SAM 3 took 9.98 s a photo (median 8.91 s; B.3's bar is 20 s). No fault found. [spec](plans/F75-a-500-photo-folder.md) |
| F76 | Typed amounts and positions in an instruction | M | closed 2026-12-07: "by 20 %", "+1 stop", "by half a stop" take the place of the verb's step, under the same ceilings; "the left tree" picks one of the things SAM 3 finds. Checked with SAM 3 on three public photos. [spec](plans/F76-typed-amounts-and-positions.md) |
| F77 | One render path for the evaluation tools | M | closed 2026-12-07: a blind sheet and a calibration round show the grain and the straightening an export gets, and `tone_report.py` reads the folder of `autoedit run` or of the app. [spec](plans/F77-one-render-path-for-the-evaluation-tools.md) |
| F78 | Safelight: one darkroom workspace | L | built on 2026-12-10; not released; all 16 tickets are done. One project workspace (Projects, Folder, Photo) in place of Automatic edit, the Guided workspace and Photo editor, five screens drawn with real runs on openly licensed photos, a critique, and a map of every 0.3.0 capability: [spec](plans/F78-darkroom-workspace.md) |
| F79 | Photo keyboard shortcuts | S | landed in 7353630 on 2026-12-13. Optional Photoshop-style preset with local tool key customization and search in F80. [Spec and checks](plans/F79-photo-shortcuts.md) |
| F80 | Photo workspace and AI editing | L | approved and built locally 2026-12-13. Studio, Compare and Focus, histogram, selection correction, editable adjustment layers and history. [Spec and checks](plans/F80-photo-workspace.md) |
| F81 | Artwork layers | L | built and checked locally 2026-12-13. Text, placed images, paint, blending and layered PSD on a current export. [Spec and checks](plans/F81-artwork.md) |
| F82 | Understand a missed selection | S | built and checked locally 2026-12-13. Show detection evidence, reuse a known selection or try a different name. [Spec and checks](plans/F82-selection-misses.md) |
| F83 | Direct canvas editing | M | built and checked locally 2026-12-13. Transform handles, eyedropper and layer picking. [Spec and checks](plans/F83-canvas-tools.md) |
| F84 | Artwork layer groups | M | built and checked locally 2026-12-13. Fold, reorder, move and transform groups. Preserve single-level PSD folders. [Spec and checks](plans/F84-artwork-groups.md) |
| F85 | Individual objects | L | done locally. Six individual SAM 3 candidates in the licensed group test. [Spec](plans/F85-editor-roadmap.md) |
| F86 | Saved masks | L | done locally. Editable source-bound selections and undo. [Spec](plans/F85-editor-roadmap.md) |
| F87 | Refine edge | M | done locally. Non-destructive refinement and full-size ownership tests. [Spec](plans/F85-editor-roadmap.md) |
| F88 | Drawing tools | M | done locally. Source-space outline drawing by pointer and keyboard. [Spec](plans/F85-editor-roadmap.md) |
| F89 | Combinations | M | done locally. Add, subtract and intersect shapes, objects or saved masks. [Spec](plans/F85-editor-roadmap.md) |
| F90 | Selection quality | M | checking. Edge check maps low-contrast crossings alongside match, area and overlap. Confidence calibration needs labels. [Spec](plans/F85-editor-roadmap.md) |
| F91 | Shared workspace | L | built locally. Photo stays open while Artwork edits a local render. [Spec](plans/F85-editor-roadmap.md) |
| F92 | Background update | L | done locally. Compare, keep, accept and restore backgrounds. [Spec](plans/F85-editor-roadmap.md) |
| F93 | Panels | M | built locally. Adjust the inspector width, position and visibility. [Spec](plans/F85-editor-roadmap.md) |
| F94 | Layouts | S | built locally. Three Photo layouts stored on this device. [Spec](plans/F85-editor-roadmap.md) |
| F95 | Command palette | M | done locally. Search with Cmd/Ctrl K, toggle the edit stack and reach view actions from More on narrow screens. [Spec](plans/F85-editor-roadmap.md) |
| F96 | Shortcuts | S | built locally. Nine remappable tool keys plus fixed Photo, mask and Artwork shortcuts. [Spec](plans/F85-editor-roadmap.md) |
| F97 | Navigator | M | built locally. Centred zoom steps preserve the panned view across preview replacement and Focus. [Spec](plans/F85-editor-roadmap.md) |
| F98 | Layer masks | M | done locally. Hide, reveal and disable artwork masks. [Spec](plans/F85-editor-roadmap.md) |
| F99 | Clipping | M | built locally. Clipping chains and hidden bases covered. [Spec](plans/F85-editor-roadmap.md) |
| F100 | Placed originals | M | built locally. Reuse the original placed image when scaling. [Spec](plans/F85-editor-roadmap.md) |
| F101 | Brushes | M | checking. Emulated pen pressure, preset, undo and replay after reopening verified. Physical pen feel needs hardware testing. [Spec](plans/F85-editor-roadmap.md) |
| F102 | Effects | M | built locally. Four editable layer effects. [Spec](plans/F85-editor-roadmap.md) |
| F103 | Shapes and alignment | M | built locally. Vector primitives with centre alignment. [Spec](plans/F85-editor-roadmap.md) |
| F104 | Type | M | built locally. Multiline type with tracking and line height. [Spec](plans/F85-editor-roadmap.md) |
| F105 | Transforms | M | built locally. Axis scales, rotation and flips with undo. [Spec](plans/F85-editor-roadmap.md) |
| F106 | Stack | M | built locally. Find hidden or folded layers, manage two folder levels, link and lock. Moves keep linked positions within the save range. [Spec](plans/F85-editor-roadmap.md) |
| F107 | PSD | L | verified for the supported sample. Photoshop 26.2 edited and reopened a five-layer RGB PSD. AutoEdit preserved the nested groups, clipping and visibility and matched the saved composite pixel for pixel. [Spec](plans/F85-editor-roadmap.md) |
| F108 | Edit suggestions | M | done locally. Accept a local proposal as an undoable edit. [Spec](plans/F85-editor-roadmap.md) |
| F109 | Locks | S | done locally. Hold a global value across reruns, including zero. [Spec](plans/F85-editor-roadmap.md) |
| F110 | Reference analysis | M | built locally. Describe differences in brightness, colour, contrast and warmth with values. [Spec](plans/F85-editor-roadmap.md) |
| F111 | Instructions | M | built locally. Preview multiple instructions and report unsupported requests. [Spec](plans/F85-editor-roadmap.md) |
| F112 | Consistency | S | built locally. Rank adjacent frames by exposure and colour differences. [Spec](plans/F85-editor-roadmap.md) |
| F113 | Inspection | M | checking. Original-size noise estimate, preview detail, clipping changes and low-contrast edge inspection. Field calibration pending. [Spec](plans/F85-editor-roadmap.md) |
| F114 | Personal preferences | M | owner review. Approved examples are opt-in and stored locally. [Spec](plans/F85-editor-roadmap.md) |
| F115 | Night workflow | S | owner review. Blind night previews available. Votes pending. [Spec](plans/F85-editor-roadmap.md) |
| F116 | Culling | M | built locally. Stars, picks and colour labels. Synthetic metadata checks. [Spec](plans/F85-editor-roadmap.md) |
| F117 | Stacks | M | built locally. Rank neighbours and save non-destructive stacks. [Spec](plans/F85-editor-roadmap.md) |
| F118 | Compare | M | done locally. Linked zoom and pan. [Spec](plans/F85-editor-roadmap.md) |
| F119 | Sync | M | built locally. Recipient-specific detection for named adjustments. [Spec](plans/F85-editor-roadmap.md) |
| F120 | Preflight | M | built locally. Destination checks, conflict warnings and source-size estimates. [Spec](plans/F85-editor-roadmap.md) |
| F121 | Job history | M | done locally. Counts survive a server restart and require folder access. [Spec](plans/F85-editor-roadmap.md) |
| F122 | Collections | S | built locally. Save filters in this browser. [Spec](plans/F85-editor-roadmap.md) |
| F123 | Delivery | L | built locally. Separate delivery folders, variants and sidecars. [Spec](plans/F85-editor-roadmap.md) |
| F124 | Versions | M | done locally. Compare, restore and remove Guided versions with rollback on failed saves. [Spec](plans/F85-editor-roadmap.md) |
| F125 | Recovery | M | built locally. Recover completed draft writes after interrupted replacement. [Spec](plans/F85-editor-roadmap.md) |
| F126 | Preview speed | M | built locally. Repeated comparison reuses previews. Closed reviews cancel pending previews. [Spec](plans/F85-editor-roadmap.md) |
| F127 | Large documents | L | done locally. Verified 24 layers on a 50 MP background, identical PSD bytes, early size checks and successful retry. [Spec](plans/F85-editor-roadmap.md) |
| F128 | Accessibility | M | checking. Layer search, canvas focus, 320 px, macOS themes and native accessibility names checked. VoiceOver speech and navigation need confirmation. [Spec](plans/F85-editor-roadmap.md) |
| F129 | Error recovery | M | built locally. Delivery retries, save rollback, queued restores and oversized Artwork recovery covered. [Spec](plans/F85-editor-roadmap.md) |
| F130 | Platform checks | L | checking. Windows, Linux and macOS built and ran the frozen app at 490d618. The new test of the finished packages awaits a hosted run. [Spec](plans/F85-editor-roadmap.md) |
| F131 | The engine programme: a baseline and pinned renders, then thirteen sub-features, F132 to F144 | L | built (both unattended runs, 2026-12-14 and 2026-12-15; see the spec's Result). Baseline and pins done; behind settings that are off, in development tools, or for unreleased Auto only, with default pixels unchanged: Simple's fault check, the knee that follows the lift, the finer outline, measured noise, Auto's fit, the AI refine's fallback record, tuning values in config, and the measuring tool `engine_report.py`. Measured and closed without a build: masks, the sky between branches, colour, output sharpening. The owner's votes wait in tickets 57 and 58. 58 tickets; every pixel change is behind a setting that is off or reaches unreleased Auto only. [Spec](plans/F131-engine-programme.md), [tickets](plans/F131-tickets/) |
| F132 | Simple checks what it ships | M | built behind `fault_check` (off). Failing exports fall on every stub set but the smoke one (events 38 → 14, dolomites-raw 21 → 15) and under SAM 3 (events 43 → 13, dolomites-raw 17 → 10); the tone gate reads 0 and 0 with it on. Blind sheets prefer it off (SAM 3, 24 pairs: 2 better, 14 worse, 8 same; "too dark"), so it stays off; the vote waits in ticket 57 (O1). [Spec](plans/F131-engine-programme.md#f132-simples-fault-check-tickets-08-to-11), [sub-spec](plans/F132-simple-fault-check.md) |
| F133 | The waiting settings, together | M | measured, none made a default. Of 14 settings alone, 9 pass and 5 fail (black point, highlight hold, bursts, colour fringes, half-size analysis, which writes 59 of 110 RAW exports at half size). The passing bundle keeps the gate at 0 and cuts failing exports 21 → 18 and 19 → 13; blind sheets 19 and 13 of 24 better, 5 and 11 worse ("too flat", from the RAW lift). Vote in ticket 57 (O2, O24). [Spec](plans/F131-engine-programme.md#f133) |
| F134 | Which step did it, and the first fix | M | measured (stub, SAM 3 and Auto; every failing photo blamed but 3 Auto checks; exposure most, 175 photos; Checker 10 of 10); fix built, off [Spec](plans/F131-engine-programme.md#f134-which-step-did-it-tickets-18-to-21), [sub-spec](plans/F134-which-step-did-it.md), [fix](plans/F134-fix.md) |
| F135 | Masks, measured without labels | M | measured; the `masks` report is built, nothing else. 31 of 488 photo-sets score just under `min_score`, so no threshold candidate (O7); the lifted picture closes 34 % of the snow gap, under half, so it is not built (O9). `min_coverage` stays too: of 52 confident finds under it, judged blind, small snow and grass are mostly wrong or not worth an edit; small faces are right, but accepting them made 0 of 15 exports better and 3 worse (2026-12-16). [Spec](plans/F131-engine-programme.md#f135-masks-without-labels-tickets-24-to-28) |
| F136 | Edges that carry a strong edit | L | built behind `adaptive_feather` (off). On 60 photos the sky's clean regional step goes from 0.50 to 1.50 EV, broken like-ended pairs fall 69 %, the gate reads 0 and 0, apply time stays within 10 %; blind crops: new side faulty 2, today's 3, equal 35. Vote in ticket 57 (O10). [Spec](plans/F131-engine-programme.md#f136-edges-that-carry-a-strong-edit-tickets-29-to-33), [sub-spec](plans/F136-edges.md) |
| F137 | The sky between branches (Auto only) | M | closed without a build. No candidate halves the photos with broken pairs (10 → 8 or 9 of 14); only 12 % of the pairs lie between sky and land. [Spec](plans/F131-engine-programme.md#f137-the-sky-between-branches-tickets-34-to-36), [sub-spec](plans/F137-sky-between-branches.md) |
| F138 | A fit that trades, and holds without a price (Auto only) | L | built for unreleased Auto: `[fit]` hold and loss, `neighbour_ev`; `loss = "width"` was measured and set back to `plain`. Replay of 97: pulled back 46 → 26, median distance from Simple 2.73 → 2.36, photos over 1.0 broken pairs 12 → 3. Acceptance not met: contrast 26 % of the way on the 31 (bar 25 %) but 8 % on the replay of the 97 (bar 50 %); Auto's colour casts rose 3 → 5. [Spec](plans/F131-engine-programme.md#f138-a-fit-that-trades-tickets-37-to-40), [sub-spec](plans/F138-fit.md) |
| F139 | Colour the fit can deliver (Auto only) | M | measured, closed without a build. No arm reaches 30 % of the way on the frame; the tone and region edits hold frame chroma. [Spec](plans/F131-engine-programme.md#f139-colour-the-fit-can-deliver-m-auto-only-built-only-if-measured) |
| F140 | Noise the engine measures | M | built behind `measured_noise` (off). Strength within 10 points of the ISO rule on 20 of 28 frames, 9 of 9 frames without an ISO get a reduction; detail kept 0.99 or more; gate 0 and 0; blind crops 10 better, 10 same, 0 worse. Missed: night grain stays above the source (4.27 against 2.64 levels). Vote in ticket 57 (O14). [Spec](plans/F131-engine-programme.md#f140-measured-noise-tickets-44-to-46), [sub-spec](plans/F140-measured-noise.md) |
| F141 | Night frames: the trial on real frames | S | measured. `gentle_nights` brings the median EV against the camera from +0.81 to +0.13 on the 11 tuning frames; blind sheets 3/5/8, 2/5/9 and 5/5/6 (better/same/worse), crushed black decides most losses. Nothing of F71 changes (O15). [Spec](plans/F131-engine-programme.md#f141-the-night-trial-ticket-47) |
| F142 | Sharpening for the size that is written | M | closed without a build. Sharpening survives a 2,048 px export (edge gain 1.26 against 1.33 at full size, share kept 1.00). [Spec](plans/F131-engine-programme.md#f142-output-sharpening-tickets-48-to-50) |
| F143 | Tuning values out of Python, and a sidecar that says who decided | M | built. Seven tuning values and SAM 3's thresholds in config; the AI refine's fallback is recorded in the sidecar; the request is unchanged and default pixels are unchanged. Owner decisions O17, O21 to O23. [Spec](plans/F131-engine-programme.md#f143-tuning-values-out-of-python-and-the-ai-refines-fallback-tickets-51-to-55), [sub-spec](plans/F143-llm-fallback.md) |
| F144 | The evidence, handed back | S | built. The handback holds every sheet, decision and rollback; the owner's votes wait in tickets 57 and 58. [Spec](plans/F131-engine-programme.md#f144-the-evidence-handed-back-s) |
| F145 | Repair where it fails | M | closed without a build. In a private copy the repair cut failing exports 43 → 11 (events, SAM 3) and 21 → 9 (dolomites-raw, stub) with no new fault, but nobody could see it (6 better, 6 worse, 36 same against today), and it missed its bar against F132's blend (21 better, 14 worse, behind on one side). [Spec](plans/F145-repair-where-it-fails.md), [ticket 01](plans/F145-tickets/01-look-before-building.md) |
| F146 | Depth follows the RAW lift | M | built and on by default (owner's vote O25, 2026-12-16): `raw_mode` is `preview_ev_headroom`. A RAW file without a lift keeps its old decode bit for bit. The curve rule now knows the lift a RAW decode made, so a lifted photo keeps its depth. On 298 RAW files, 130 of them lifted: those go from −0.93 to −0.13 EV against the camera, 2 are pushed into clipping, failing exports 79 → 104 (crushed blacks go, single-channel clipping comes). Blind sheet 41 better, 6 worse, 1 same, ahead on both sides. The stronger shadow lift (O24) makes no visible difference and stays off. [Spec](plans/F146-depth-follows-the-raw-lift.md) |
| F148 | No edit inside a guessed oval | S | built, 0.4.1. The stub's `subject` is an oval in the middle of every frame, and the rules edited it, so its edge showed in smooth skies (found while testing the 0.4.0 installer). A region mask now says when it is `guessed`: it claims pixels after every found region and no rule edits it. Metering, the region list and the user's own changes keep it. Exports without SAM 3 with a visible step there: camera JPEGs 23 → 0 of 81, RAW 25 → 10 of about 155 (the rest is in the pictures, not an oval), a saved style 7 → 0 of 20. Failing exports of 298 RAW files 104 → 81. With SAM 3: 12 of 12 byte-identical. |
| F149 | Skin by colour is no evidence of people | S | built, 0.4.2. Without SAM 3, 60 of 110 Dolomites RAW files read as "people"; SAM 3 reads none. The stub's `skin` is a range of colours: over the test sets it named 250 photos that SAM 3 does not, and no threshold separates them. It is now `guessed` like the oval of F148, and a guess names no scene. A scene set to "people" keeps the skin edit; the skin-safe guard still reads the mask. Photos taken within ten minutes of each other get the same scene in 109 of 112 pairs, before 58. On the 62 Dolomites JPEGs whose scene changed, the export is nearer SAM 3's on 53 and farther on 7 (median difference 3.9 → 2.1 levels of 255). Five of the 7 read as "other", whose exposure is metered on the oval. Failing exports of 408 photos 111 → 113, the new ones by clipping in one channel on at most 1.5 % of the picture. With SAM 3: 12 of 12 pixel-identical. |
| F150 | The light rim along the ridge with a saved style | S | not built: measured, no change is worth it. After F149 the rim of a saved style is about as strong as that of an ordinary edit (`sky_edge_halo`, median 0.011 on 24 photos against 0.010 on 103; largest 0.033 against 0.051; the review mark is at 0.12), though 11 of the 24 still read a little higher than in 0.4.0. A crisper sky outline (a smaller epsilon in the guided filter, or a steeper alpha) took at most 0.9 of 8 levels off the rim on the worst of 8 photos and made another one worse. |
| F151 | The way to SAM 3, where it is missing | S | built, 0.4.3. Walked as a fresh install: the only mention of the setup was a line on Projects, a photo read "regions by stub", and "warm the car" on a photo with a car answered "No car was found", though the stub never looks for one. The preview's answer now carries `finds`, the names its finder looks for (null: any name), and a run carries `not_looked_for`; the app words a miss from them and puts **Set up object selection** beside it. A finished download or a removal makes the open photo ask for its edit again. A thing found but dropped for its size reads "too small". Open: typing a name needs 0.3 % of the picture, Find in Regions 2 %, so a small thing can be edited one way and not the other. |
| F152 | Generate a new version with Gemini, transferred to full size | L | built. From the owner's PhotoLab bundle: its Gemini image client and its transfer engine come into AutoEdit; its hosting does not. The owner allowed a copy of up to 2560 pixels to leave the computer for this one command, behind its own consent, with a key typed for the session. Walked in the browser against a stand-in for Gemini. Open, the owner's: the first real request, and whether the installers carry OpenCV; spec [F152](plans/F152-generate-with-gemini.md) |

Size: S is a few files and one short spec; M is a new op or module with its tests; L is a new
subsystem. Status values: planned, spec, building, checking, done. Two more exist since the
unattended run of 2026-11-11 ([UNATTENDED_RUN.md](UNATTENDED_RUN.md)): `done, off by default` (built
behind a setting that waits for the owner's blind vote) and `blocked` (with the reason).

## Before anything is built

These are the owner's steps, not agent work.

1. Cast the blind vote on the improvement loop (`out-loop/blind/index.html`) and score it.
2. Commit the improvement-loop change set, so features start from a clean tree. Done on
   2026-11-10.
3. Answer the open decisions at the end of this file when their feature comes up.

## Where the engine stands

Checked against the code and the settings schema on 2026-12-15.

| Area | Exists today | Gap |
|---|---|---|
| Region edits | SAM 3 masks for any named concept; rule edits for eight region types (skin, subject, sky, mountain, snow, foliage, grass, water) and their aliases; sun and lights rules are opt-in; a mask edge that widens where the photo has no edge (off by default: `--adaptive-feather`) | The rules decider skips a concept that has no rule block; only `--edit` can change it |
| Free-text intent | 31 mood terms (`--prompt`) mapped to bounded global nudges, offline; region instructions (`--edit`, "brighten the jacket") name any concept, with a place or a marked area, read by a word list, then a local model (`--translator`), then the cloud model (off by default) | A phrase outside the word list needs the local or cloud model |
| Tone | Exposure with highlight knee, shadow lift, tone, contrast, curve, dehaze, clarity; black and white point (off by default: `--levels`); `--highlight-hold` and `--highlight-detail` keep bright tones | A RAW photo ends 1.33 EV under the camera's own render in the median (F131 baseline, stub, 110 RAW photos); the shadow lift passes on half of what the headroom denies (O24) |
| Colour | Auto white balance from the rules; spot white balance (`--neutral`); one white balance across a group (off by default: `--consistency-wb`; `--consistency bursts`); OKLab palettes, targeted HSL, split-tone | A shoot is aligned only inside a group; the default `--consistency brightness` does not touch white balance |
| Noise | Denoise, chroma first (off by default: `--denoise`; `--measured-noise` is a separate opt-in; `--night-sky` spares stars); hot-pixel removal in night mode | Off by default, so the shadow lift still raises noise unless you ask for it |
| Batch | Resume, per-photo failure isolation, brightness-only consistency (up to 0.15 EV); parallel render workers (`--workers`, default 1; 0 picks half the cores, at most 4); mask cache | Workers drop to 1 with the cloud decider, or with a model backend and `--no-mask-cache` |
| Output | JPEG, PNG, WebP, 16-bit TIFF (needs `tifffile`); sidecar JSON with reasons; resize to a longest side (`--long-edge`); crop to a shape (`--aspect`); EXIF kept by `--metadata` (keep, shareable, none) and an sRGB profile | XMP and IPTC are not copied from the source; a 16-bit TIFF carries the basic text tags only; there is no editable XMP hand-off |
| Per-photo control | `autoedit adjust` re-renders one photo from its sidecar (`--set TARGET.OP=VALUE`, `--edit`, `--mark`, `--reset`); `autoedit sync` copies the changes to similar photos | Run settings still apply to a whole run; a change to one photo goes through `adjust` after the run |
| Personal style | Reference matching (`--reference`), review labels, dataset builder, recipe predictor, aesthetic critic, variants, `autoedit looks` (save, export, import), `--lut` | Training (`train-recipe`, `train-aesthetic`) is a manual command; no step feeds a vote back into a look on its own |
| Inputs | JPEG, PNG, TIFF, WebP, BMP, AVIF, camera RAW; HEIC and HEIF with the `heif` extra (`pillow-heif`); ICC converted to sRGB | Lens corrections are opt-in and partial: colour fringes (`--lens-ca`) and corner brightness for RAW (`--lens-vignette`, needs `autoedit lens-profile`); no distortion correction |
| Models | SAM 3 through Hugging Face (gated), stub fallback, `autoedit doctor`, `autoedit models install`; the cloud refine uses `claude-haiku-5-5` by default (`llm_model`) | Manual login for SAM 3; the default backend is the stub; the cloud refine is off by default (`--decider llm`, `--allow-cloud`) |

## Phase 1: directed edits

### F1. Export keeps metadata and colour profile (S)

The first feature, chosen small on purpose: it also proves the agent loop end to end.

- **Why:** an edited JPEG carries no EXIF at all, so capture time, camera, lens and copyright are
  lost and edited photos stop sorting by time in other tools. It also carries no ICC profile.
- **Build:** read the source EXIF when the export is written and write it back in `save_image`
  for JPEG and TIFF, with orientation reset to normal (the pixels are already rotated) and the
  embedded thumbnail dropped. Embed an sRGB profile. Add a run setting
  `metadata = "keep" | "shareable" | "none"`. Spec: [plans/F1-export-metadata.md](plans/F1-export-metadata.md).
- **Done when:** tests show that capture time and camera survive, orientation is normal, GPS and
  the serial numbers are gone under `shareable`, no tag is written under `none`, and the sRGB
  profile is present. The stub smoke run passes.
- **Owner:** the default `shareable` removes GPS and the camera and lens serial numbers. Decided
  on 2026-11-10 (location) and 2026-11-11 (serial numbers).
- **Dropped from the first sketch:** a setting for relative sidecar paths. Sidecars hold the file
  name only; the sketch's claim that they hold absolute paths was wrong.

### F2. Region instructions (L)

- **Why:** the product's promise is open-vocabulary region editing. Today `rules.py` skips every
  concept that has no rule block, and `decide/llm_decider.py` ignores regions the rules did not
  produce, so a custom concept gets a mask and no edit.
- **Build:**
  - An instruction vocabulary as data in a new `configs/instructions.toml`: verbs (brighten,
    darken, warm, cool, saturate, mute, soften, deepen) mapped to op deltas, and amount words
    (slightly, a little, much) mapped to a scale.
  - A local parser, text to a list of `(concept, {op: delta})`, clause by clause, with no LLM.
  - Concepts named in an instruction join the run's concept list for segmentation.
  - The deltas are added to the region's settings after `decide` and before region policies and
    gates, so every existing safety layer still applies.
  - The sidecar notes report each instruction as applied, clamped, or not found in this photo.
  - CLI `--edit "..."` and an `edit` field in the API.
- **Spec must settle:** how an instructed concept is arbitrated against the region that contains
  it (a jacket inside `subject`), since no pixel may be edited by two regions.
- **Done when:** parser golden tests pass; a stub pipeline test covers one instruction on `sky`
  and one on an absent concept; a SAM 3 contact sheet on six panel photos shows three
  instructions; identity is still a no-op; the tone gate is unchanged when no instruction is given.

### F3. Per-photo adjustments (M)

- **Why:** after a batch, one photo cannot be nudged without changing the run for all. Every
  future slider needs this.
- **Build:** the same adjustment structure as F2 (target `global` or a concept, op, delta), stored
  per photo in the sidecar. `autoedit adjust <photo-or-sidecar> --set sky.exposure=-0.3`
  re-renders from the sidecar and the mask cache without segmenting again. `--resume` keeps
  adjusted photos.
- **Done when:** a re-render with no adjustment is pixel-identical to the batch output; an
  adjustment changes only its target (pixels outside the feather are unchanged); a sidecar
  round-trip test passes.

## Phase 2: speed

### F4. Throughput (M)

- **Why:** a 22 MP photo takes 22 s, of which 19 s is the apply stage, and a batch runs one photo
  at a time. Profile of 2026-11-10: `apply_ops` runs eight times over the full frame; about 5 s
  goes to sRGB and linear conversions and 4.6 s to array reductions; there is no single hot spot.
  Faster renders also shorten every later feature's verification.
- **Build:** worker processes for the apply stage across photos, with segmentation kept serial
  (one SAM 3 job at a time). Remove redundant work in the op chain with pixel-identical output. No
  GPU port in this feature; report what one would have to cover.
- **Done when:** a before and after timing table on three photos; the measured maximum pixel
  difference against pre-change renders (goal 0); measured batch speed-up per worker; tests and
  tone gate green. Targets: 10 s or less for one 22 MP photo, and at least three times the batch
  throughput on the development machine.

### F36. Speed and frameworks (M, added 2026-11-16)

- **Why:** after F4 the slow stage was segmentation. SAM 3 ran its whole model once per concept,
  so the image encoder ran seven times on one photo. The owner also asked whether any part
  should move to another framework.
- **Build:** the image encoder runs once per photo and each concept is one light pass on its
  output. The last photo's encoder output stays in memory, so a thing named later on the same
  photo skips the encoder. Packages that nothing imports leave the extras. Spec and result:
  [F36](plans/F36-speed-and-frameworks.md).
- **Result:** segmentation of a photo with seven concepts takes 4.1 s instead of 16.6 s, with
  every mask identical. A follow-up edit that names a new thing takes 0.5 s of segmentation
  instead of about 2.2 s (the encoder plus one pass). No part needs another framework: the
  measured numbers are in the spec.
- **Measured and dropped:** a lock that lets only one SAM 3 job run at a time. Two or three
  jobs at once already finish in the time they would take one after the other, so the lock
  gains nothing. The owner dropped it on 2026-11-16.
- **Owner:** one decision is open, in the table at the end of this file.

## Phase 3: image quality

Every feature in this phase changes default pixels. Each needs the tone gate, a blind contact
sheet and the owner's vote before it becomes a default.

### F5. Black and white point (M)

- **Why:** washed frames with no highlight headroom keep a grey floor, because nothing sets a true
  black.
- **Build:** a levels-style op with pinned ends that sets black and white points from luminance
  percentiles, with soft knees, at a fixed place in the frozen op order. A rule in `rules.toml`
  drives it from existing percentile stats.
- **Done when:** math and golden tests pass; tone gate at 0 and 0; the washed panel photos
  improve on the contact sheet.

### F6. Highlights (M)

- **Why:** blown skies render light grey, about 232 of 255. A clipped area should stay white with
  a smooth shoulder. The RAW decode uses LibRaw's default highlight handling; its other modes are
  untested here.
- **Build:** measure first on the blown-sky holdout photos. Then evaluate LibRaw's highlight modes
  behind a `raw_highlight` setting, and add a roll-off rule that keeps clipped regions white.
- **Done when:** tone gate at 0 and 0; the added-clipping gate is unchanged; a contact sheet of
  the blown-sky photos.

### F7. Noise (M, measure first)

- **Why:** no denoise op exists, and the shadow lift can raise dark regions by up to 1.5 EV, which
  raises their noise too. This has not been measured.
- **Build:** step one is a measurement on the highest-ISO corpus photos (flat dark patches, before
  and after the edit). Only if noise is visible at 100 %: a denoise op that scales with ISO and
  with the lift, chroma first, placed before sharpening.
- **Done when:** the measurement is reported. If the op is built: a math test and 100 % crops of
  high-ISO photos.

### F8. Defaults (S, owner)

Three config decisions, each a small change with a gate run once the owner has decided:

- RAW development default. `raw_mode = "none"` leaves RAW output about 1.3 EV under the camera
  render.
- Whether a moody look may opt out of the darkness gate. Inside the gate, `cinematic_preserved`
  differs from `natural` only on photos the rules lift.
- Default backend `sam3` when the model is installed.

## Phase 4: batch polish

### F9. Shoot consistency v2 (M, measure first)

- **Why:** grouping uses brightness only and nudges exposure by ±0.15 EV. `consistency.py` itself
  names time, EXIF and white-balance clustering as the next step.
- **Build:** measure white-balance and exposure drift inside time-adjacent groups on the corpus
  first. Then group by capture-time gaps plus brightness and align white balance and exposure
  inside a group, bounded. The sidecar records group and bias.
- **Done when:** drift numbers before and after on two shoots; tests; a contact sheet of one group.

### F10. Export presets (S)

- **Build:** long-edge resize, WebP and PNG output, a filename template and an output subfolder.
  No extra sharpening by default.
- **Done when:** one test per option; a stub smoke run with a preset.

## Phase 5: personal style

### F11. User config layer (M)

- **Why:** there is no key-by-key overlay. A custom look means copying and maintaining a whole
  config file or folder.
- **Build:** a profile folder whose TOML files are merged key by key over the packaged ones
  (looks, styles, palettes, intents, instructions). `autoedit looks list|save|delete`. Validation
  on load with clear errors.
- **Done when:** merge tests pass (override one key, add one look, reject a bad file) and the
  packaged defaults are unchanged when no profile exists.

### F12. Taste calibration (L)

- **Why:** the improvement loop tuned the look by hand from blind sheets. The same loop can run
  for any user on their own photos.
- **Build:** `autoedit calibrate <folder>` picks a stratified sample, renders A/B pairs that differ
  along one look dimension (lift, depth, colour, warmth), reuses the blind gallery and its
  scoring, fits the look values from the votes and writes a user look into the profile from F11.
- **Done when:** a test recovers the known preference of a simulated voter, and one real run
  produces a look that wins a fresh blind test against `natural`.

## Phase 6: ready for an interface

### F13. Settings schema (S)

- **Build:** one description of every user-facing setting (label, type, range, default, group),
  generated from `RunConfig` and the looks file. `GET /api/settings/schema` and
  `autoedit settings`. A snapshot test. The future interface renders from it; Studio hardcodes
  four styles today.

### F14. Model manager (M)

- **Why:** SAM 3 needs a Hugging Face account, an accepted licence and a 3.7 GB download, all by
  hand today.
- **Build:** `autoedit models status|download|remove` with progress and resume. The licence step
  stays with the user. Document the plug point behind `segment/base.py::Segmenter` and evaluate
  one freely distributable segmenter.
- **Owner:** accept the gated flow, or fund the alternative segmenter. Read Meta's licence before
  any commercial use.

### F15. API contract (S)

- **Build:** a version prefix, an OpenAPI snapshot test, uniform error codes and progress events
  for jobs.

### F16. More input formats (S, check demand)

- **Build:** HEIC, HEIF and AVIF through an optional extra.

### F17. LLM path refresh (S)

- **Why:** the default model id `claude-haiku-4-5-20251001` predates the current Haiku, and the
  LLM can only refine regions the rules produced.
- **Build:** the current model id (read the Claude API reference first). Let the LLM translate a
  hard instruction into F2's structure. Sensible budget cap defaults.

## Phase 7: editing like a person (added 2026-11-15)

### F18. Shaped light (M)

- **Why:** editors also mask by shape and place, not only by object: a graduated filter at an
  angle, an oval, a warm glow where the sun comes in. AutoEdit placed three such moves on its
  own and none on request.
- **Build:** gradient and glow shapes, a light finder, places as instruction targets ("darken
  the top with a gradient", "add a warm glow where the sun is"), and an automatic sun glow
  behind `--light-shaping`, off by default. Spec: [F18](plans/F18-shaped-light.md).
- **Done when:** the instruction examples work on real photos; the tone gate with the setting
  on is at 0 and 0; a blind gallery for the owner's vote.

### F19. Follow-up edits (M)

- **Why:** after the edit, the owner wants to type what else should change and see it added on
  top, step by step, with undo.
- **Build:** a follow-up bar in Studio, a run-wide instruction field, per-photo follow-ups
  carried into the batch as photo-scope adjustments. Spec: [F19](plans/F19-follow-up-edits.md).
- **Done when:** the Studio walkthrough in the spec's acceptance checks passes in a browser.

### F20. Free-text instructions (M)

- **Why:** "make the sky have a bigger gradient for pink" was not understood: the instruction
  reader is a word list with no colours beyond warm and cool and no sizes.
- **Build:** colour and size words in `instructions.toml`; a small model on this computer
  (Ollama, `qwen3.5:9b`) that reads what the list misses into the same bounded form, for the
  run-wide text and for "Edit this version". Spec: [F20](plans/F20-free-text-instructions.md).
- **Done when:** 80 % of a set of 40 written phrasings come back right, no negation becomes an
  edit, and the owner's sentence works in Studio.

## Phases 8 to 11: where the engine stands (added 2026-11-16)

The owner asked for four things: a check for what a photo gives away, with a blur for it; a look
that grows out of the owner's own edits and can be shared; grain, old-film looks and filters; and
more kinds of photography, night sky first. The kinds of photography have their own file,
[GENRES.md](GENRES.md): 32 kinds, each with its plan. Checked against the code on 2026-11-16.

| Area | Exists today | Gap |
|---|---|---|
| What a photo gives away | Exports drop the GPS position and the camera and lens serial numbers by default (`metadata = "shareable"`, F1) | Nothing looks at the picture itself; names the photographer entered (artist, copyright) stay; nothing reports what was found |
| Hiding things | Nothing | No blur, mosaic or cover |
| Grain and film looks | Looks, palettes, split-tone, mood words (matte, faded) | No grain op; black and white is saturation at zero, with no choice of how colours turn grey; no LUT files |
| Personal style | Blind-vote calibration (F12), looks saved by hand (F11), a recipe predictor that needs before/after pairs | The changes a user types after an edit (F19) are kept per photo and never looked at as a habit |
| Sharing a look | A look is a few numbers in a TOML file in the profile | No file to hand to someone else, no check of a file from someone else, no picture that shows what the look does |
| Teaching | The "What it did" report: every step with its reason | A step cannot be seen alone; the user cannot try first and compare; Studio has two sliders |
| Kinds of photography | Three scenes (people, landscape, other), three concept sets (generic, wedding, landscape), rules for eight region types | One real test set (mountain landscapes). No pack for any other kind |
| Geometry | Nothing | No rotate, straighten, crop or perspective |
| Several frames into one | Bursts are found and evened in brightness (F9) | Never merged: no brackets, no stacking, no focus series |
| Picking | A scorer (`critic.py`), a diverse-subset copier (`curate`), bursts (F9) | Nothing ranks the frames of one burst |

## Phase 8: check before sharing

The feature the owner asked for most. Order matters: the check first, measured, then the blur.

### F21. Reveal check (L, measure first)

- **Why:** a photo that is posted or delivered can give away more than it should: a number plate,
  a house number, a screen, a letter on a table, a name badge, a child's school crest, the GPS
  position inside the file. Phone apps exist that blur faces and number plates in one photo at a
  time (a web search on 2026-11-16 found several; their claims were not tested). None was found
  that checks a whole shoot inside the editing run, for things the photographer names, on the
  photographer's own computer. SAM 3 makes that possible here: it finds any named thing.
- **Build:**
  - `configs/reveal.toml`: what to look for, as data. Each entry has the words given to SAM 3, a
    minimum score, and a kind (`plate`, `address`, `writing`, `screen`, `document`, `card`,
    `badge`, `people`, `face`, `child`, `key`, `code`). First list: number plate; house number, street sign;
    computer, phone and TV screen; letter, document, whiteboard, parcel label; bank and ID card,
    ticket, boarding pass; name badge; face; child; key; barcode and QR code. The user adds own
    words in the profile (F11), for example a company logo.
  - `reveal.py`: measurement only, no pixel changes. Part one runs the segmenter with the reveal
    words on the proxy and keeps each finding (kind, box, score, share of the frame). Part two
    reads the file: GPS position, serial numbers, artist and owner name, capture time, and says
    what the chosen export will still carry.
  - The result goes into the sidecar (a `reveal` block) and the manifest. A page `reveal.html` in
    the output folder shows every photo with a finding, boxes drawn. The run summary gets one
    line ("14 of 212 photos have findings"). `autoedit check FOLDER` runs the check alone.
  - Studio: a "Check before sharing" panel that draws the findings on the preview.
  - Wording: the check never says "safe". It says what it looked for and what it found. It never
    works out who a person is (no face recognition). A face that is the subject of a portrait is
    listed apart from other people in the frame.
  - With the stub segmenter only the file part runs, and the report says so. It must never print
    an empty "nothing found" for a part that did not run.
  - Off by default (`--reveal-check`). The stage order is unchanged: the check is part of
    `segment` and `stats`.
  - Later option: reading the text in the picture (an address, an email, a phone number). That
    needs a local text reader the engine does not have.
- **Spec:** [F21](plans/F21-reveal-check.md).
- **Measure first:** a labelled set of at least 100 photos (at least 20 with plates, 20 with
  screens, 20 with documents or signs, 40 with nothing). Run SAM 3 on the reveal words and write
  down, per kind, how many were found and how many false alarms came up. If fewer than 9 of 10
  readable plates are found, stop and report: the feature then needs a second detector. Also
  measure the time the extra words add per photo.
- **Done when:** the found and false-alarm rates per kind are in the spec's result; the owner has
  read the report of one real shoot; with the check off the output is byte-identical; the stub
  run still completes.

### F22. Hide on request (M)

- **Why:** the owner wants what the check finds to be blurred.
- **Build:**
  - `--hide plate,screen` hides every finding of those kinds; in Studio a finding has a Hide
    button. Nothing is hidden unless the user asks.
  - Three methods, as data in `reveal.toml`. `cover` is the default: one flat fill in the average
    colour of the region's surroundings, so nothing under the region is copied into it. `mosaic` and `blur` look softer
    and keep a trace of what was there; the interface says so. A light blur or small blocks over
    text can be read back, so both scale with the size of the region.
  - The mask is grown by a margin and never feathered inward. Hiding is the last pixel step of
    `apply`, on the full-size image. The source file is never changed.
  - The sidecar lists every hidden region (kind, box, method), and "What it did" shows it. The
    exported file must hold no second copy of the picture from before the hiding. Today's export
    copies a fixed list of metadata tags and should carry no embedded preview; a test makes sure.
  - Nothing is generated: no copied texture, no rebuilt background, nothing that looks like
    picture content.
- **Owner decision (yes, 2026-11-22):** "AutoEdit never invents content: nothing is generated,
  replaced or filled in. Hiding a region is allowed when the user asks for it, and is always
  reported." What was built is in [F22](plans/F22-hide-on-request.md).
- **Done when:** at the hide step, two different pictures under the same mask give identical
  pixels with `cover` (a test: nothing under the region is copied into the fill; the region still
  counts toward the whole-photo exposure and colour measurement, so its average can shift the edit
  slightly); pixels outside the grown mask are
  byte-identical to a run without hiding; the exported file holds no embedded preview; a real
  photo is checked at full size; default output is byte-identical.

## Phase 9: film and filters

Small features with a visible result. The owner asked for grain, an older look and "some random
filter".

### F23. Grain (M)

- **Why:** film grain has been on the Later list since the first plan.
- **Build:** an op `grain` (amount 0 to 100) with `grain_size`, the last step of `ops.STEPS`,
  after `sharpen`, so it is never sharpened or cleaned away by `denoise`. Luma grain, strongest
  in the middle tones and fading toward black and white. The pattern is seeded from the photo's
  identity, so a rerun is byte-identical. Its size follows the image's long edge and it is added
  after the export resize, so a web export and a full-size export look alike. Looks can carry it;
  the instruction words "add grain", "more grain", "grainy" map to it.
- **Done when:** a math test (zero is identity; the mean stays within 0.5 of 255; same input,
  same output; more amount, more variance); the review gate does not report grain as noise or
  banding, with `quality.toml` untouched; a sheet of 100 % crops for the owner; default output is
  byte-identical.

### F24. Black and white, and film looks (M)

- **Why:** black and white today is saturation at zero. Editors choose how each colour turns grey
  (a red filter makes a blue sky dark). Old-film looks are faded blacks, soft highlights and a
  colour cast in shadows and highlights: most ops for that exist and need looks written as data.
- **Build:** an op `bw` (amount) with a weight per colour band (red, yellow, green, blue), in the
  colour step. Looks as data: `bw_classic`, `bw_red_filter`, `bw_soft`, `film_warm`, `film_cool`,
  `film_faded`, `cross_process`, `instant`. The names say what the look does; no film brand is
  named or claimed. A second op, `halation` (a warm glow round the brightest areas), only if the
  contact sheet shows the looks need it.
- **Done when:** a math test for `bw` (grey input is unchanged; zero is identity); a golden test
  per look; the tone gate at 0 and 0 per look, where a look that means to be dark uses the
  existing `preserve_exposure` field; a contact sheet of every look on 12 photos.

### F25. LUT files (S)

- **Why:** thousands of colour filters exist as `.cube` LUT files, free and sold, and a LUT is how
  a look travels to other programs, video editors included.
- **Build:** `--lut FILE.cube` with an op `lut` (amount 0 to 100) after the colour steps. A strict
  reader: text only, a size limit, known keywords only. `autoedit looks lut NAME -o FILE.cube`
  writes the whole-picture colour part of a look as a LUT; region edits cannot live in a LUT, and
  the file says so in a comment.
- **Done when:** an identity LUT is a no-op; a known LUT matches a reference within 1 of 255; a
  broken file is refused with a clear message; the review gate runs after the LUT as after any
  edit.

### F26. Surprise me (S)

- **Why:** a quick way to see looks the user would not have picked.
- **Build:** a Studio button and `--look surprise --seed N`: six looks from the library on the
  current photo, side by side (the variants machinery exists). The user picks one; the pick is a
  named look, so the batch can be repeated.
- **Done when:** the same seed gives the same six; the sidecar records the picked look by name.

## Phase 10: your own style

### F27. Style from your edits (M, measure first)

- **Why:** the owner wants a look that builds up over time out of the photos already edited.
  Today a personal look comes from blind votes (F12) or from saving one by hand (F11). What a user
  types after an edit (F19) is the clearest sign of taste, and it is not used.
- **Build:**
  1. History. On export, one line per photo into `history.jsonl` in the profile: the scene, the
     numbers the recipe predictor already uses (`recipe.features_from_stats`), the look, and the
     user's own changes per target. No pixels, no file names, no metadata. A setting turns it
     off; `autoedit history clear` deletes it. This step is cheap and can be built at any time.
  2. Suggestions. `autoedit style suggest` and a Studio card. Per scene and target it takes the
     median of the user's changes. A suggestion appears only when the same change was made on at
     least 12 photos from at least 3 runs, in the same direction on at least 70 % of them: "You
     made the sky darker on 14 of 17 landscapes. Add it to your look?" Yes writes a new named
     look into the profile. Nothing changes without a yes.
  3. Blind check. The old look against the new one on the user's own photos, with the voting page
     of F12.
  - Later: when the change depends on the photo (dark photos get more lift), train the recipe
    predictor on the history. It stays "not now" until there is evidence.
- **Done when:** a made-up history with one planted habit gives exactly that suggestion; a history
  without a habit gives none; a yes changes the look file and nothing else; nothing leaves the
  computer.

### F28. Look files (M)

- **Why:** people give away and sell presets. An AutoEdit look is data already. It needs a file
  that travels and a picture that shows what it does.
- **Build:** `autoedit looks export NAME` writes one file (`NAME.aelook`, TOML): the look's
  values, palette, grain, black-and-white weights, a format version, optional author and licence
  lines. Never photos, paths or history. `autoedit looks import FILE` checks it the way the
  profile layer checks a config: known keys only, finite numbers inside the limits, a size limit.
  A look file is data and can never run code. `autoedit looks card NAME` renders the look on
  sample photos as one before-and-after sheet (PNG and HTML) to show or sell it.
- **Owner decision:** which sample photos. The repo has two small test images. Either the owner
  picks a dozen of their own, or a licence-free set is downloaded (a download needs a yes).
- **Done when:** export then import gives the same look; a set of hostile files (unknown keys,
  huge numbers, not-a-number, 10 MB, names that look like paths) is refused, with tests; the card
  renders with the stub segmenter; a look from someone else stays inside the limits and the
  review gate.

### F29. Teaching mode (M)

- **Why:** the owner wants the tool to teach how to edit, toward the user's own style. The "What
  it did" report says what was done and why. Teaching needs three more things: see one step
  alone, try first and compare, and be told what went wrong in numbers.
- **Build** (in Studio; the server re-renders with the code of `adjust`):
  1. Step through. The edit replayed one step at a time in editing order, each with the picture
     before and after that step and three lines from `configs/lessons.toml`: what the tool does,
     when editors use it, what to watch for.
  2. Try first. The engine's edit is hidden. The user edits with typed instructions (F19, F20)
     and a small set of sliders for the basic tools, then compares: their values beside the
     engine's, plus what the existing checks measure (blown highlights, crushed shadows, skin
     colour shift, banding, colours pushed out of range). Facts, not taste: "your version clips
     3 % of the sky".
  3. Your style. A page from the history of F27: how the user's edits differ from the baseline
     per scene, with example photos.
  - No model is needed. Later option: the local model (F20) answers "why did you darken the sky?"
    from the sidecar's reasons only.
- **Done when:** in the browser, on a real photo, the last step's picture equals the full preview
  byte for byte; the compare table matches the sidecar; a test checks that every op has a lesson.

## Phase 11: more kinds of photography

The full list and the plan for each kind is in [GENRES.md](GENRES.md). The features here are the
mechanism and the new tools that several kinds need.

### F30. Genre packs (M)

- **Why:** each kind of photography has its own things to find, its usual moves and its limits.
  The engine has three scenes and three concept sets.
- **Build:** `configs/genres.toml`. A genre names a concept set, opt-in rule sets (the
  `[opt_in.NAME...]` mechanism exists), a default look, run settings (for example noise reduction
  on) and what the reveal check looks for (F21). `--genre NAME`, `autoedit genres list`, a Studio
  menu, own genres in the profile. A genre selects data; there is no code per genre. The engine
  may suggest a genre for a folder and never applies one unasked.
- **Done when:** `--genre landscape` gives the same bytes as today's `--preset landscape`; each
  new pack has a golden test and passes the tone gate at 0 and 0 on at least 20 photos of its
  kind. A pack without test photos stays `planned`.

### F31. Night sky tools (M)

- **Why:** the owner named astrophotography. A night-sky photo breaks what the engine assumes: the
  frame is meant to be dark, city light puts a colour cast and a brightness slope across the sky,
  and stars are small bright points that noise reduction eats and sharpening swells.
- **Build** (wide night landscapes: Milky Way, aurora, star trails; not telescope work with
  calibration frames, which Siril and PixInsight do):
  - `sky_gradient`: fits a smooth surface to the sky background inside the sky mask, stars left
    out, and subtracts it per channel. Removes the cast and the slope.
  - A sky rule that lifts faint detail and holds star cores; a new curve shape only if the
    existing `curve` op cannot do it.
  - `hot_pixels`: single stuck pixels replaced by the middle value of their neighbours.
  - Star protection: `denoise` and `sharpen` work less on star cores.
  - The `astro` pack, with a look that uses `preserve_exposure`.
  - With F33: stacking for noise, and star trails.
- **Done when:** math tests per op (zero is identity; on a made-up sky with a slope and stars the
  slope is gone to within 1 of 255 and each star keeps its brightness within 2 %); the tone gate's
  behaviour on frames that are meant to be dark is written down, `quality.toml` untouched; a blind
  sheet on at least 20 night-sky photos, which the owner has to supply.

### F32. Geometry (L)

- **Why:** the engine cannot rotate, crop or straighten. A sloping horizon and leaning walls are
  the first thing an editor fixes in landscapes, seascapes, buildings and rooms.
- **Build:** `level` (rotate to the horizon, found from the boundary between the sky, water and
  ground masks; at most 5 degrees), `upright` (leaning vertical lines made vertical, limited),
  `crop` to a shape for an export preset (`aspect = "4:5"`, placed on the subject mask). Decided
  in `decide`, applied in `apply` as one resampling of the full-size image after the colour steps
  and before `sharpen` and `grain`. Off by default; the sidecar gives the angle and how much of
  the frame was cut.
- **Owner decision:** straightening cuts a little off the edges. Proposed: allowed, because
  nothing is invented; the cut is limited and reported.
- **Later:** lens corrections from a lens database.
- **Done when:** a made-up tilted horizon is level to within 0.2 degrees; a level photo is left
  alone byte for byte; a made-up leaning grid is upright; a sheet of real photos.

### F33. Merge frames (L)

- **Why:** several kinds are shot as a set of frames meant to become one picture: exposure
  brackets (a room with bright windows, a sunset), repeats against noise (night sky, a dark
  stage), focus series (macro, products), star trails.
- **Build:** `autoedit merge FOLDER`. Groups come from the burst finder of F9 plus the exposure
  data. Modes: `average` (less noise), `brackets` (per pixel, the best-exposed frames blended),
  `focus` (per pixel, the sharpest frame), `trails` (per pixel, the brightest). First version:
  frames from a tripod, aligned by a small shift. Aligning a moving sky is a second task. The
  result is one 16-bit TIFF per group, with a record of the frames used, and that file then goes
  through the normal pipeline. The stage order is unchanged.
- **Content rule:** every pixel comes from the user's own frames of the same scene. Things that
  moved between frames leave ghosts; the first version flags such a group and does not repair it.
- **Done when:** made-up tests per mode (the average of N noisy frames cuts noise by the square
  root of N within 10 %; `brackets` leaves no clipped pixel where a frame has detail; `focus`
  picks the sharp frame); one real bracket set and one real night set; groups with movement are
  flagged.

### F34. Exact colour and clean backgrounds (M)

- **Why:** products, food, copies of artwork and school portraits need colour that is right and
  the same across the set, and a backdrop that is evenly white. That is a different job from
  "make it look good".
- **Build:** a neutral pick (`--neutral x,y`, or a click in Studio on something grey or white)
  that sets the white balance for one photo or the whole set. A backdrop rule: the background
  region evened out and taken to a set white, the product untouched. Shoot consistency (F9)
  extended from brightness to white balance. A report of the colour difference between frames of
  the same product.
- **Stays out:** cutting the product out onto a new background.
- **Done when:** the picked patch is neutral within 1 of 255; a made-up uneven backdrop is even
  within 2 of 255 while pixels outside the grown mask are byte-identical; on a real set the spread
  in white balance is at least halved.

### F35. Pick the keepers (M)

- **Why:** sports, wildlife, events and weddings are shot in bursts, and most of the time goes
  into choosing. The parts exist: bursts (F9), the scorer, `curate`.
- **Build:** `autoedit pick FOLDER`. Per burst, the frames ranked by the sharpness of the subject
  mask (not of the whole frame), exposure, and the scorer when a model is there. Output: a ranking
  file and a contact sheet with the pick marked; picks are copied or tagged. No source file is
  moved or deleted. Open eyes and smiles need a face model and are not in the first version.
- **Done when:** in made-up bursts with one sharp frame, that frame is always picked; on a real
  shoot of at least 30 bursts the owner's own pick is among the tool's top two in 8 of 10 bursts;
  a hash test shows no source file changed.

## Phase 12: one editor, and edits a photographer would keep (added 2026-11-24)

The owner asked for three things: the editor redesign of F58 planned through, the features that
take the result to the level of a person editing by hand, and a loop that takes photos from the
web and makes them come out well. The owner supplied three before-and-after examples. Measured
against them, the rules of that day made moves of about half the size, could not shape light
inside the frame, and clipped the lamps when asked to match (the numbers are in
[F59](plans/F59-local-styles.md)).

All three were planned, built and checked on 2026-11-24. The editor works. The loop works. No
specialized style has passed yet.

### F58. One editor (L): built and checked

- **Why:** the Photo editor kept its edits in the browser, exported past AutoEdit, and its
  **AI Edit** button asked Gemini. Isolate and Learn lived on another screen. Some Canon RAW files
  did not open.
- **Built:** the proving step measured LightCraft as too slow to sit behind **Run AI Edit**
  (4.70 s against 4 s), so AutoEdit's own photo screen is the editor, with a sidebar of Adjust, AI
  Edit, Isolate, Learn and Ask Gemini. LightCraft opens from Adjust as Fine-tune. The AutoEdit
  project is the record for both stages, every export goes through AutoEdit, and a RAW file opens
  through AutoEdit's decoder.
- **Checked:** a photo without manual changes exports byte for byte as the command line does.
  Eight things were fixed, among them a Hide setting that did not reach Fine-tune and a retouched
  spot that the edit declaration could miss.
- **Open:** three decisions of the owner (D4, D6, D12).

### F59. Local styles (L): engine built and checked, no style released

- **Why:** the local engine needs real settings for Blue hour, Sunset glow, Moody landscape and
  Natural portrait. Mood words barely move a picture, and stronger settings alone fail the checks.
- **Built:** a style carries a target, as ranges measured on finished photos, and a search pulls a
  photo toward it inside the clipping budgets. Light is shaped inside a region, with a band at a
  waterline and a new op `burn_ev` that darkens with black pinned. Lamps and lit windows hold
  while the frame is lifted. A style may declare that it means to be darker or richer; that skips
  only the matching relative check.
- **Result of the first rounds:** all three landscape candidates lost to Standard on held-back
  photos, Moody landscape clearly. They stay candidates, to be run by name only.
- **Done when:** per style, the loop's held-back photos and the owner's blind vote pass it.

### F60. The web photo loop (L): built, first run done, checked

- **Why:** every corpus in the repository was the owner's mountain landscapes. Genre packs, night
  sky, upright and the styles all waited for other photos.
- **Built:** a fetch tool with a manifest of licence and author per file, and a loop with three
  tracks. It opens: one RAW file per camera. It looks right: one round per style, blind sheets
  judged by a checker, distance from a retoucher's result on pairs. It works in the app: the same
  photos through the editor in a browser.
- **First run:** 491 files, 186 of 190 format samples exported, RAW picker support for six more
  formats, three rounds, six galleries for the owner. No fetched file is in any commit.

### F61. Style round two (L): tools built, Blue hour round run and stopped for the owner

- **Why:** the first round tuned and judged the styles on finished web photos. On those, Blue
  hour's exposure differs from Standard's by a median of 0.00 EV, and two of Moody's three kept
  changes made a move smaller. On the owner's own examples the candidates barely differed from
  Standard.
- **Built:** a style aims inside its range, every control its search moves has a limit, a move
  may work inside several regions, and a band is placed on a waterline only. The loop takes FiveK
  RAW originals by time of day, splits them by shoot, and answers the release bar with a command.
- **First sign:** on the owner's three examples the start values of round two bring the distance
  from the photographer's result from 0.52 to 0.42 (bridge), 0.70 to 0.37 (Dolomites lake) and
  0.86 to 0.80 stops (lake at sunset). Three photos the styles were drawn from: a sign, no proof.
- **Blue hour round (2026-11-24):** five iterations on 16 FiveK night originals, each judged blind
  by an independent checker. Taking out the sky's brightness range won 10 of the 10 photos that
  differ; the owner kept it although one photo gains a review mark that Standard gives too, and
  the keep rule now counts such a mark as not new. It is packaged, with a lamp rule that leaves a
  blown lit sign white. Against
  Standard the candidate is better on 1, the same on 8 and worse on 7 night photos: Standard
  already lifts a night frame as far as it bears. On 16 dusk photos it is 4, 9 and 3, winning
  where buildings fill the frame at twilight. The held-back photos were not opened.
- **Done when:** per style, the held-back originals and the owner's blind vote pass it.

### Next

Rewritten on 2026-12-02. F62 retired Blue hour, Sunset glow and Moody landscape (ticket 08): they
can no longer be run by name, and their rounds are closed. Sunset and mist are scenes of Auto now.

1. Simple on night frames (O6 of F61, which calls it Standard): its review rule marks a black sky,
   and it lifts night shadows to a grey. Now [F71](plans/F71-simple-on-night-frames.md), a spec
   that waits for the owner's answers (D1 to D6) and a blind vote.
2. The release rounds for sunset and mist are tickets 17 and 19 of F62. They wait for the owner's
   photos of those scenes (ticket 29, O2).
3. Finished portraits from the owner or a photographer, for Natural portrait. Portraits under Auto
   come after the first released landscape scene (F62, "Left out").

## Phase 13: ready for other photographers (added 2026-12-02)

F1 to F62 are built or closed. Two things still stand between the app and a photographer who is
not its owner.

- **Auto is released for no scene.** It is the style meant to become what the app gives when
  nothing is chosen, and today it gives Simple on every photo. Every open ticket of
  [F62](plans/F62-auto.md) waits for the owner: what a daylight edit is, photos for three rounds,
  the blind votes.
- **The app installs from a clone of the repository, with a terminal.** So does SAM 3.

The order follows one rule: the loop never idles on the owner. F63 to F68 need no photo, vote or
decision from the owner. Each is proven by tests and on the development photos that are on disk
(`out-webloop/f62/`, private). F69 and F70 need the owner, and say what for. The tickets of F62 go
on as they are; nothing here plans one again. F63, F65 and F66 release no scene. They make the
next round cheaper to run, readable from its sidecars, and less likely to stop for a reason that
lies in the engine.

The rules at the end of this file hold for every feature: the spec first, both test suites, the
stub run with byte-identical default images, the public-repo check. "Done when" names what is
particular to the feature. Nothing in this phase chooses Auto by default, so no default pixel
changes. Every gap below was checked against the code on 2026-12-02.

### F63. Auto says why each control stopped (S)

The first feature, small on purpose. It changes no pixel, it is proven on photos that are on disk,
and what follows on Auto's side is specified and judged from what it records.

- **Why:** a round that stops at the visible-difference bar cannot be explained from its sidecars.
  `edit/style_target.py::fit` notes a goal measure only when it moved, so "inside its range" and
  "outside, and nothing helped" look the same, and nothing records the aim or what held a control.
  Ticket 30 needed a private copy of the fit with counters in it to explain the first daylight
  round, and left this record out until a round stops at the bar again. With the checks of ticket
  31 every scene sits under the bar on development photos (medians of 2.11 to 2.46 against 5), so
  the next round will.
- **Build:** `fit` fills an optional record, one row per goal measure: its range, where it
  started, the aim, where it ended, the control with its amount before and after, and one reason
  from a fixed list (inside the range at the start, reached, the control's limit, the clipping
  budget, the goal crossed, no gain, scaled back at the last step). `pipeline.py` writes the rows
  as `audit.auto.measures` on an Auto photo; the notes and the stage order stay as they are.
  `scripts/auto_release.py why FOLDER` prints the counts and the median share of the way per
  measure, from sidecars alone, so a held-back round can be read without opening a picture. No
  config key: the reasons are names, not tuning values.
- **Done when:** tests in `tests/test_style_target.py` give each reason once on made-up frames;
  `fit` returns the same settings and notes with and without the record; a Simple sidecar is
  unchanged; on the 31 development daylight photos Auto's exports are byte-identical before and
  after, and the table that `why` prints stands in the spec's result beside ticket 30's. No tone
  report: no op, rule or pixel changes.
- **Owner:** nothing.
- **Then:** the table says whether the search itself needs work. On a goal that holds a move, the
  fit delivered 32 % of the asked rise in brightness, 28 % of the contrast and 12 % of the chroma
  (ticket 30). Why: not known.

### F64. A release that installs (S)

- **Why:** nobody outside can install a release, because there is none. The version is still
  0.2.0, the checkout holds no release tag, and `CHANGELOG.md` has 42 sections marked unreleased.
  The release job would stop at its own check, which looks in the wheel for
  `autoedit/web/static/index.html`, a page that F49 deleted. Nothing installs the built wheel and
  runs it. CI runs the tests from the checkout on Linux and macOS; Windows, one of the three
  platforms the owner named for the app, is not checked.
- **Build:** `tests/test_packaging.py`: every file under `src/autoedit/configs` and
  `src/autoedit/web/static` is matched by a `package-data` pattern in `pyproject.toml`, and
  `__version__` equals the project's version; it needs no build. `release.yml` checks for files
  that exist. A CI job builds the wheel, installs it with the `ui` extra outside the checkout, and
  runs `autoedit doctor`, the stub run on a generated smoke corpus and one request for the app's
  page. `windows-latest` joins the test matrix; a test that fails there is fixed, or listed with
  its reason. README: installing a release with `pipx`, then `autoedit app`. No new runtime
  dependency.
- **Done when:** the packaging test passes, and fails on a copy of `pyproject.toml` that loses a
  pattern; on the development machine a wheel built into a scratch folder and installed into a
  fresh environment, with no download, completes the stub run outside the checkout and serves the
  app's page. Open until the owner's next push and tag: the Windows job and the release job
  themselves.
- **Owner:** the version number and the tag; PyPI, or the GitHub release page only (table at the
  end).

### F65. Auto's time per photo (M, measure first)

- **Why:** when Auto's fault check fails, the edit is applied again at full size for every
  strength tried: the first render, Simple, then 75, 50, 25 and 12.5 %, and Simple at the end.
  That is up to seven renders for one export (`pipeline.py::_retry_auto_faults`), though the check
  reads its picture at analysis size. A render took 5 to 17 seconds on the development sheet
  (ticket 21). Of the 30 development daylight photos with a goal, 17 end below full strength, so
  each was rendered at least three times. An Auto folder against the same folder under Simple: not
  measured. What the app gives by default cannot cost several times what it replaces, and every
  development round pays the same price.
- **Build:** measure first: seconds and full-size renders per photo, Simple against Auto, on the
  31 development daylight photos and the 12-photo sheet. Then the loop tries its strengths on the
  analysis picture, the way the pipeline already renders a small picture for the app's preview
  (`process_one(image=...)`), judged by the same `quality.assess_pixels` and `added_faults`. The
  photo is rendered at full size once, at the strength found, and judged as today; if it fails
  there, the lower strengths follow at full size.
  The strengths stay `remediation_factors`. `quality.py`, `quality.toml` and the stage order do
  not change. The loop decides which render a safety check lets out, so the Planner writes the
  spec and the Checker reviews it, as for a protected area.
- **Spec must settle:** the two pictures do not always agree. They gave the same strength on 24 of
  30 photos in ticket 30's replay; in ticket 31's, one photo of 13 failed at analysis size and
  passed at full size. No photo may end at a lower strength than today for that reason.
- **Done when:** the timing table, before and after, stands in the spec; every development photo
  ends at the strength it ends at today, or is listed with both checks; none ends with a failure
  in `fault_check`; tests with the fake check of ticket 21 count the full-size renders per case;
  the tone report on the default run is at 0 and 0. First aim: an Auto folder takes at most twice
  as long as the same folder under Simple. The measurement may move it.
- **Owner:** nothing.

### F66. Auto keeps the rest of its edit when one part fails a check (M, measure first)

- **Why:** a photo that fails a fault check is pulled back as a whole: one factor scales every
  control of the frame and of every region. Both checks of ticket 31 fail for one part of the
  edit.
  - `flat_area_made_uneven`: a region's outline lies where the photo has no edge. That is behind
    8 of the 13 pull-backs on the 31 development daylight photos. On three of them the land region
    takes in sky between branches; it is every pixel no other region claimed
    (`segment/resolve.py::landscape_regions`).
  - `dulled_white`: the goal's brightest percentile reads a clipped sky as 1.0, above its range,
    and the fit pulls `whites` down. Of the 35 development photos with white on more than 0.02 %
    of the frame, Auto at full strength takes it under 0.90 on 26.
  - The price: the 31 fall from a median distance of 3.41 from Simple to 2.30, and the 66 other
    development photos from 4.22 to 2.32. The patch stays, only fainter: the second blind panel
    still named a clear halo or blotch on 2 of the 8 photos the flat-area check had pulled back,
    and greyed or tinted cloud on all 3 that the white check alone had.
- **Build** (Auto only; each remedy is measured on the 97 development photos before it is kept):
  1. Whites: the measure of the brightest tones leaves out what is clipped in the original, or
     the fit holds `whites` there (`edit/style_target.py`).
  2. Flat areas: the region whose move breaks the flat runs loses that move alone, found by trying
     the edit without each region on the analysis picture (F65 measured such a try at half a
     full-size Auto render or more: about half of a render is work on the analysis picture, and a
     try does all of it again). Or a region outline
     that crosses a flat area of the photo is trimmed before the fit (`segment/resolve.py`). The
     spec takes the one that keeps more of the edit; `flat_runs_broken` is the score.
  - The whole-edit factors stay as the fallback. A new limit is a key in `auto.toml`. `quality.py`
    and `quality.toml` do not change, and no check is loosened. The Planner writes the spec and
    the Checker reviews it, as for a protected area.
- **Done when:** per remedy, on the 97 development photos, before and after: photos pulled back,
  the median distance from Simple and photos at 3 or more (today 2.30 and 10 of 31 on daylight,
  2.32 and 27 of 66 on the rest). A remedy is kept when fewer photos are pulled back, no photo
  ends with a failure in `fault_check` or a new review mark against Simple, and a fresh blind
  panel names a clear fault of these kinds on fewer of the photos it acted on than ticket 31's
  second panel did. A close count goes to a second panel. A golden test holds the fit of a frame
  without a clipped pixel. Simple, 0 % and an unreleased scene stay byte-identical; the tone
  report on the default run is at 0 and 0.
- **Owner:** nothing to build it. Whether a scene then passes is the owner's vote, in the rounds
  of F62.
- **Not here:** colour casts, darker land, and highlights lowered that were not white. They come
  from the goal (ticket 30, O1). Ticket 24 stays on hold as it says.

### F67. Selection setup inside the app (M)

- **Why:** editing a thing the user names is what AutoEdit is for, and it needs SAM 3. Without it
  the app works on the stub's rough regions and says so. The setup cannot be finished in the app:
  the Download button in Settings answers missing packages with `pip install '.[sam]'`
  (`models._hub`) and a refused gated download with `huggingface-cli login`
  (`models.download`). A photographer without a terminal stops there. The weights are 3.4 GB on
  the development machine (`models.status`).
- **Build:** `models.status` names the missing steps in order: the packages, the accepted licence
  and sign-in, the weights. A tool `models_install` in `web/tools_jobs.py` installs the packages
  of the `sam` extra into the environment the app runs in, on a click, with the size said first;
  where that cannot be done, the step shows the one command to copy. `models.download(token=...)`
  takes a Hugging Face token pasted for this one download and keeps it nowhere. The licence page
  opens in the browser; the app never accepts a licence for the user. Settings › Region finder
  and the readiness card show the steps. `models.py` stays lazy, the core dependencies stay as
  they are, and the stub keeps the app usable throughout. This is a second place where the app
  reaches the network, on a click only; the Checker reviews what is sent.
- **Done when:** tests against a fake hub and a fake installer, as in F14: each missing part
  gives its step; a refused download gives the sign-in step and no terminal command; after a
  download the token is in no profile file, job log, response or browser storage (a test searches
  them). A walk through the steps in the browser, against the fakes.
- **Owner:** one real setup on a machine without the packages, with the owner's own Hugging Face
  account. Two choices in the table at the end. The older decision "gated SAM 3 flow, or a second
  segmenter?" stays open; this feature serves the gated flow as it is.

### F68. Scenes across a folder (M)

- **Why:** under Auto the scene chooses the goal, so a wrong scene is a wrong edit. The scene is
  shown and corrected on one photo at a time, in Photo editor. The folder grid and Automatic edit
  show none (`static/app/folder.js`, `modes.js`), though every job item carries it. On the owner's
  card folder the scene matched 79 of 85 sure and owner labels (92.9 %) and, in a batch, 113 of
  all 147 labels (76.9 %). None of this shows while no scene is released. It shows with the first
  one.
- **Build:** the job item gains what the sidecar's `audit.auto` holds: whether Auto was sure,
  fell back to the broader scene or took the scene from its neighbours, and whether it used
  Simple (`web/jobs.py`). Folder grid: the scene on each tile, a filter per scene, the unsure
  photos first, and "Set scene" for the checked photos, which writes the per-photo `scene` that
  the project stores and a batch passes on today. Automatic edit's result: photos per scene, and
  the unsure ones as a list that opens in Photo editor. No engine change and no new setting.
- **Done when:** a test in `tests/test_jobs.py`: a batch reports each photo's scene and how sure
  Auto was, and a scene set for two photos reaches their sidecars; a walk in the browser with the
  stub, on the sample set and on a scratch copy of the smoke corpus: tiles, filter, "Set scene",
  undo, in light and dark and at 375 px.
- **Owner:** nothing.

### F69. Installers (L, owner)

- **Why:** installing needs Python and a terminal, also after F64. U12 of
  [F49](plans/UI-minimal.md) has waited since 2026-11-22 for one answer, signing. `autoedit app`
  has been opened on macOS (F58); on Windows and Linux: not checked.
- **Waits for:** F64, F67, and the three items under Owner.
- **Build:** one build per platform that brings its own Python and opens the desktop window: a
  `.dmg` for macOS on Apple Silicon, an installer for Windows, an AppImage for Linux, made by a
  job on the release tag. A build holds the core, the app and the stub: no weights, no photo.
  SAM 3 and its packages come on first use, on a click (the owner's answer of 2026-11-22), and
  LightCraft as it does today.
- **Spec must settle:** how an installed app takes torch on first use. F67 installs into a Python
  environment, and a frozen program has none.
- **Done when:** on each platform a person without Python installs the build, opens it, takes
  "Try a sample set" through Automatic edit to an export, and reaches the first step of selection
  setup; a test lists what a build holds. macOS is checked on the development machine; Windows and
  Linux by the job and by one person each on a real machine.
- **Owner:** pay for signing (an Apple Developer ID with notarisation, a Windows certificate), or
  ship unsigned builds that warn on first open; a yes to installing the build tool; who opens the
  Windows and the Linux build.

### F70. A Style saved from your own edits (M, owner)

- **Why:** the glossary names a Style that the user saves from their own fine-tuned edits. It does
  not exist. A user can save a look (F11), accept a habit as a look (F27), save a Recipe (F56), or
  train the recipe model on pairs (slider values for the whole photo; no evidence yet). None holds
  a goal per scene. Only the built-in `auto` style may name goals per scene
  (`styles.py::load_styles`), and the tool that measures a goal from before-and-after pairs is a
  script of the private rounds (`scripts/style_target.py --pairs`).
- **Waits for:** the first released scene of Auto (F62, "Left out"). A release is the proof that a
  goal and the fit beat Simple by eye. And for the owner's photos and vote, below.
- **Build:** the user's finished photos with their originals (finished in Photo editor, or two
  folders paired as `autoedit dataset` pairs them) are measured per region as the pairs mode
  measures a pair, and grouped by scene; that code moves from `scripts/pair_goals.py` into the
  package. One goal table per scene goes into the profile's `targets.toml` and a style into its
  `styles.toml`; `load_styles` accepts goals per scene on a profile style. A scene with fewer
  pairs than `[save] min_photos` in `style.toml` uses Auto's goal and says so. Only numbers are
  written: no pixels, no file names. The Style stands beside Simple and Auto under Local style and
  in `--style`; limits, fault checks and strength are Auto's. Landscape scenes first.
- **Spec must settle:** a goal is a range, and edits that differ much give a wide range that asks
  little (ticket 30 of F62). Ranges, or the user's median move: decided on F63's record.
- **Done when:** made-up edits with one planted move per scene give a Style whose render of a
  fresh frame lies nearer the planted result than Simple's; a scene with too few pairs falls back
  and says so; a hostile profile file is refused, as in F28; a test finds numbers only in the
  written files. Then the owner's blind sheet, the Style against Simple on photos it was not
  measured from: preferred on 7 of 10 or better, the bar of F62.
- **Owner:** a dozen or more own finished photos of one scene with their originals; the blind
  vote; the number in `min_photos` (proposed 12, the bar F27 uses for a habit).

### Looked at, and left where it is

- **Portraits under Auto.** They wait for the first released landscape scene and for
  before-and-after pairs of people (F62, "Left out"). The web loop does not fetch photos of people
  (F60).
- **Rounds for twilight, sunset and mist.** Their camera originals have to come from the owner
  (ticket 29, O2): 6, 1 and 5 are on disk. Of the approved web budgets, Commons has room (323 of
  600 files) and holds finished pictures; a round on finished pictures goes to the edit that does
  least (F61). Play Raw has room (96 of 300 pairs), and 769 topics gave those 96 (ticket 12).
  raw.pixls.us stands at 4.5 of 5 GB and FiveK at its 150 pairs.
- **A goal that holds a move, not a range.** It waits for ticket 30's O1.
- **A second segmenter without a gated download.** The owner's decision; every licence is
  unverified (table at the end).
- **More genre packs, tested on web photos.** The owner names the kinds first (table at the end).
- **A switch that evens a folder's brightness in Automatic edit** (D12 of F58). The owner's
  choice first.
- **From the ideas below:** Display P3 output, print help, a watch folder, brighter-than-white
  output, speech, a client's picks, a release checklist. None is built (checked on 2026-12-02),
  and none stands between the app and another photographer.

## Phase 14: what a first user meets (added 2026-12-07)

The review of 2026-12-06 ranked twelve ideas by value against cost, and the owner said to do the
next ones. This phase holds the six that need nothing from the owner, in the review's order: F72 to
F74, and F75 to F77, added the same day when the owner said to go on. The others wait for the owner
where they already stand: the first release (F64), the RAW default and the other waiting defaults
(the table at the end), OpenCV and HEIC in the installed app, photos of people, sample photos, and a
second segmenter.

- **F72. Say only what is true about named things (S).** The stub stops faking four named things,
  the run and the Folder view say which typed instructions found nothing, and the setup messages
  name the package that keeps SAM 3 from loading.
- **F73. Before and after, and why, in Automatic edit's result (M).** The screen a first-time user
  judges AutoEdit on shows each export against its original and what its sidecar says.
- **F74. App batches that survive a restart (M).** A batch of the app is lost when the window
  closes; `autoedit run` already resumes (finish line B.4).
- **F75. A walk through a folder of 500 photos (S).** F68 walked folders of up to five photos.
- **F76. Typed amounts and positions in an instruction (M).** "By 20 %", "+1 stop", "the left tree".
- **F77. One render path for the evaluation tools (M).** A vote judges the picture users get.

F72 to F74 closed together on 2026-12-07. On the final tree `.venv/bin/python tests/run_all.py`
passed 1556 tests and failed none; `python3` passed 1551, failed none and skipped 5.
F75 to F77 closed the same evening (F76, then F77, then F75). On the final tree
`.venv/bin/python tests/run_all.py` passed 1576 tests and failed none; `python3` passed 1571, failed
none and skipped 5. Every default export is byte-identical to before F72 (10 photos with a RAW).

Not taken from the review, with the reason:

- OpenCV in the `app` extra (F69, found on the way, item 7). `opencv-python` and
  `opencv-python-headless` cannot be installed together, `accel` already names the first, and the
  size an installer may grow by is the owner's.
- LightCraft's own welcome dialog inside **Adjust**. It is LightCraft's first-run screen; hiding it
  means writing LightCraft's private state.
- `run.json` keeps `input_dir` and `out_dir` as absolute paths. `autoedit adjust` reads them to find
  the originals, so they stay.

## Ideas, not planned yet (added 2026-11-16)

None has a spec. Whether people want them was not researched, except where it says so. Checked on
2026-12-02: three were built since and say so below, and phase 13 takes none of the others.

- **A record of what was edited.** The sidecar already proves that nothing was generated. Two
  uses: a one-page "edit declaration" for photo contests and news desks that limit editing, and
  Content Credentials (the C2PA standard) signed into the export. The second needs a signing
  certificate; how other programs show a self-made one has to be checked first. This fits the
  product rule better than any other idea here. The declaration is built as F42; signing is still
  an idea.
- **Search by what is in the photo.** The run already knows the regions of every photo. An index
  over the sidecars answers "all photos with snow and a lake". The same list can be written as
  keywords into the file for stock agencies, and as a first draft of an image description for
  websites. Built as F41.
- **Timelapse flicker.** A folder of frames evened in brightness from frame to frame. The
  machinery is the burst evening of F9. Built as F43.
- **Learn from a photo you admire.** Give a reference photo and get, in plain words, how it
  differs from yours (the reference matching exists). It belongs with teaching mode.
- **Speak instead of type.** A microphone button on the instruction box. Speech must be turned
  into text on this computer, which needs a local speech model.
- **Brighter-than-white output.** Phones and browsers now show photos with real highlights
  (gain-map JPEG and AVIF). The engine works in standard range; this is a large change.
- **Print help.** Sharpening for the print size, a warning for colours a printer cannot make,
  a border.
- **A delivery page.** The contact-sheet pages exist; a client gallery with picks is close. The
  page is built as F48 (`autoedit gallery`); a client's picks are not.
- **Release check.** After the reveal check: "people found in 40 photos; is a signed release on
  file?" A checklist, nothing more.
- **Needs an owner decision under the content rule, proposed to stay out:** background blur
  (fake shallow focus), skin smoothing and blemish removal, light leaks, dust, frames and
  watermarks laid over the photo, repairing dust and scratches on scans. One has been decided
  since: a watermark that the user sets in an export preset was allowed on 2026-11-19 and is built
  as F48.

## Later, or not planned

- **Later:** lens corrections for RAW, Display P3 output, a watch folder. (Film grain moved into
  the plan as F23. Of the lens corrections, colour fringes are built as F46 and vignette profiles
  as F52; distortion is not built.)
- **Proposed by the unattended run of 2026-11-11** (each is a feature of its own; three are built
  since: RAW highlight recovery as F44, masks to the frame edge as F39, the exit code as F40):
  - *RAW highlight recovery.* The RAW files hold cloud detail that the default decode clips to
    flat white (seen with LibRaw's blend mode, [F6 result](plans/F6-highlights.md)). LibRaw's
    own modes are not usable as they are: one darkens every frame, the other turns skies purple.
    A recovery needs the exposure put back after the decode, with a shoulder.
  - *Masks that reach the frame edge.* SAM 3 masks stop 1 to 12 proxy pixels short of the frame
    edge on most photos, so a region edit leaves a thin unedited rim
    ([F2 result](plans/F2-region-instructions.md)). An opt-in "snap masks to the frame edge".
  - *A source-relative review check for white areas.* With the highlight hold on, a photo whose
    source is more than 5 % white is flagged for review although the edit added no clipping. The
    check lives in a protected file.
  - *An exit code that reports failed photos.* `autoedit run` ends with 0 even when photos
    failed (it always did); a script cannot tell. Exit 1 when any photo failed.
  - *Depth on lifted dark photos.* The black point cannot give it (the quality gate protects the
    body of a dark photo); it is a matter of the look. F12's calibration is the tool for it.
- **Not now:** an XMP hand-off to Lightroom. AutoEdit's op math does not map onto Adobe's sliders.
- **Not now:** the learned recipe predictor as a default. It needs evidence first.
- **Never:** generative edits (sky replacement, object removal, inpainting) and retouching that
  invents content. AutoEdit never invents content: nothing is generated, replaced or filled in.
  Hiding a region is allowed when the user asks for it, and is always reported (F22, decided
  2026-11-22). Straightening or cropping (F32) asks the owner for a bounded exception too; it
  generates nothing and is reported in the sidecar.
- **After this plan:** the website (the Studio rebuild and the desktop shell are done as F49;
  installers are planned as F69).

## Rules for every feature

- The spec comes first and names its tests. The definition of done in `CLAUDE.md` applies.
- A feature that changes exposure, tone or decode runs the tone report gate: 0 dark to darker and
  0 pushed into clipping. Thresholds in `configs/quality.toml` are never loosened.
- A feature that changes default pixels stays behind a setting until a blind contact sheet and the
  owner's vote approve it.
- New tuning values live in TOML. A new op needs a math test; a rule change needs a golden test.
- Nothing is committed by an agent. Each finished feature ends with a commit and push block for
  the owner, on its own branch.

## Decisions for the owner

Open decisions. Each is a one-line change once it is made; the evidence is named.

| Decision | Evidence | The change, if yes |
|---|---|---|
| Highlight hold on by default? | Blind gallery `out-features/galleries/highlight-hold/`; [F6 result](plans/F6-highlights.md) (cost: more photos flagged for review) | `highlight_hold = true` under `[run]` in `defaults.toml` |
| Noise reduction on by default? | 100 % crops in `out-features/F7/`; [F7 result](plans/F7-noise.md) | `denoise = true` under `[run]` |
| Black point on by default? | `out-features/F5/`; [F5 result](plans/F5-black-white-point.md). The run's recommendation: leave it off | `levels = true` under `[run]` |
| RAW development default | Blind gallery `out-features/galleries/raw-mode/`; table in the [F8 result](plans/F8-defaults.md) | `raw_mode = "preview_ev_headroom"` under `[decode]` |
| Default backend `sam3` when it is installed? This is the default of the command line; the app already asks for `auto` (Settings › Region finder) | `autoedit models status`, `autoedit doctor` | `backend = "auto"` under `[segment]` |
| May a moody look opt out of the darkness check? | [F8 spec](plans/F8-defaults.md) | `preserve_exposure = true` under the look in `looks.toml` |
| Bursts mode as the default consistency? | [F9 result](plans/F9-shoot-consistency.md) | `consistency = "bursts"` under `[run]` |
| Gated SAM 3 flow, or a second segmenter? | The candidate list in `ARCHITECTURE.md`, "Adding a segmenter" (licences unverified) | F14 follow-up |
| What should the website do first: showcase and download, or online editing? | none yet | After this plan |
| May AutoEdit hide a region when the user asks (F22)? | Yes, 2026-11-22: [F22](plans/F22-hide-on-request.md) | Built; the "Never" line above is reworded |
| May AutoEdit straighten and crop (F32)? Both are built switched off. | `out-features/F32/` | `straighten` in `defaults.toml`; `aspect` in an export preset |
| Upright needs 20 or more photos of buildings or rooms with leaning walls (F32). Do you have some? | none | a task of its own |
| Which kinds of photography first? | [GENRES.md](GENRES.md), "Order". A pack can only be tested on photos of its kind, and the repo has mountain landscapes only | The owner names the kinds and supplies at least 20 photos of each |
| Sample photos for look cards (F28): own photos, or a licence-free set from the web? | F28 | A download needs a yes |
| Keep a local history of your own edits, on by default (F27)? | F27: no pixels, no file names, never leaves the computer | `history = true` under `[run]` |
| Do background blur, skin smoothing and overlays stay out? | "Ideas, not planned yet", last item. Proposed: they stay out | none |
| Render workers on by default? | F36, T5: twice the batch speed, and 5.3 GB per worker. Proposed: no, `--workers 0` per run | `workers = 0` under `[performance]` in `defaults.toml` |
| Read the lesson texts; which sliders should "try first" have, and how wide? (F29) | `configs/lessons.toml` | `[try.sliders]` |
| Pick the keepers: are the weights right, one pick per burst or more, tag picks for Lightroom? (F35) | `out-features/F35/swiss/contact-sheet.html` | `configs/pick.toml`; a later `--keep N` and XMP task |
| Night sky (F31): 20 night photos for the blind sheet and the pack's gate? May the `astro` look set `preserve_exposure` (it would opt night frames out of the darkness check; built without it)? Should the tone report's audit measure a night frame without its sky? | `out-features/F31/` | `tested` in `genres.toml`; `preserve_exposure` in `[astro]` of `looks.toml` |
| Exact colour: is 245 the right white for a backdrop, or pure white (which the review check flags)? The backdrop is found in pixels, not by SAM 3, and a neutral pick the white balance cannot meet is refused, not half applied: right? A real set of 20 frames is open (F34) | `out-features/F34/sheet.jpg` | `[backdrop] white` in `rules.toml` |
| Merge frames: a merged bracket is as bright as its darkest frame and ends about 0.7 EV under the middle frame after a run. Keep it linear, or add a shoulder at the middle frame's brightness? Do you have a tripod bracket, a night series and a focus series to try? (F33) | `out-features/F33/brackets/` | a `[brackets]` key in `merge.toml` |
| Genre packs: mark `landscape` and `alpine` tested? Each pulls one photo back (stub 0063_snow, SAM 3 0001_dark) that a run without a genre does not; fewer in all on the stub (8 against 11). Should `alpine` keep the highlight hold? Which kinds next? (F30) | `out-features/F30/tone-*.json` | `tested` in `configs/genres.toml` |
| Should what a look shapes be held inside the op bounds (today a profile look can push `curve` to 136 of 100)? (F28, unattended run) | [F28 spec](plans/F28-look-files.md), known limits | A clamp at the end of `looks.shape`, with a byte check |
| Are 12 photos, 3 days and 70 % the right bar for a style suggestion, and is a day the right "run"? (F27, unattended run) | [F27 spec](plans/F27-style-from-edits.md), "Measured" | `[suggest]` in `style.toml` |
| Should a look name that no file defines be refused (today it renders as the neutral look and the sidecar names it)? Should `--look surprise` render every photo six times? (F26, unattended run) | [F26 spec](plans/F26-surprise-me.md), facts 2 and 6 | A check of `cfg.look` in `Pipeline.build`; a feature of its own |
| A LUT goes past the oversaturation gate, and a black and white look with a toning LUT gives a toned black and white. Right? (F25, unattended run) | [F25 spec](plans/F25-lut-files.md), Design 3 and the decisions table | The rows of its decisions table |
| Which of F24's eight looks stay, and are the casts of `film_warm`, `film_cool` and `cross_process` strong enough? A stronger red filter? Should the prompt words "black and white" use the new op? (F24, unattended run) | `out-features/F24/bw_*.jpg`, `film_*.jpg`; [F24 result](plans/F24-bw-film-looks.md) | The values in `looks.toml`; `bw = 100` in `intents.toml` |
| Is grain 25 the right light grain, and should a packaged look carry grain? (F23, unattended run) | `out-features/F23/crops.jpg`; [F23 result](plans/F23-grain.md) | `_GRAIN_SIGMA` in `edit/ops.py`; `grain = N` in a look of `looks.toml` |
| Fill the holes inside a marked thing? | [F37 result](plans/F37-point-and-tell.md), "Found on the way": SAM 3's mask has holes on dark, even surfaces. Filling them changes what a mark edits against what SAM 3 returned | A small task of its own |
| The editor (F58): the RAW brightness default (D6); should Automatic edit even a folder's brightness again, or keep exporting each photo on its own as the build does (D12); may LightCraft's remove and fill tools be used in the manual stage (D4) | [F58](plans/F58-editor-sidebar-and-cr2.md), "Decisions for the owner" | The editor's neutral original, Automatic's exports, the edit declaration |
| Styles (F61): the review marks of Simple (Standard, there) on low-key photos, as an item of its own (O6). O2 and O4 asked for photos per style; F62 retired the three landscape styles, and photos are now asked per scene, in the next row. Answered on 2026-11-24: FiveK originals may be test photos, the bar counts decided photos, no vote on the galleries of round one | [F61](plans/F61-style-round-two.md), "Decisions for the owner" | An item of its own for the improvement loop |
| Auto (F62): what a daylight edit is, as two or three own before-and-after examples of a clear day (ticket 30, O1); camera originals of twilight, sunset and mist from trips nothing here has used (ticket 29, O2); the labels of the daylight pair review (ticket 13); then the blind vote per scene, and whether Auto becomes what the app gives when nothing is chosen (ticket 20) | [F62](plans/F62-auto.md), "Owner steps", and its tickets 13, 20, 29 and 30 | A goal table for daylight; `released = true` per scene in `auto.toml`; the default style |
| The first release since 0.2.0 (F64): which version number, and PyPI or the GitHub release page only? Answered on 2026-12-09: 0.3.0, on the GitHub release page only. Released the same day | F64. Whether the name is free on PyPI was not checked: nothing was fetched | `version` in `pyproject.toml` and `__version__`; a Trusted Publisher on PyPI |
| Selection setup in the app (F67): may the app install the SAM 3 packages into its own environment on a click, and take a Hugging Face token for the one download, kept nowhere? Answered on 2026-12-03: yes to both, an install only in an environment of the app's own (a venv; pipx makes one) with the command to copy elsewhere, and the token sent to Hugging Face for that download only. Open: one real setup on a machine without them, with the owner's own account (O1) | [F67](plans/F67-selection-setup.md), "The owner's answers" and "Owner steps"; 3.4 GB of weights on the development machine | Both steps stay in the app, or it shows the commands as before |
| A forced SAM 3 finder (F67, found on the way): with Region finder set to SAM 3 and no weights, the first edit downloads them by itself where this computer has a Hugging Face token, outside the Download button, and otherwise fails with terminal commands. Disable that choice until SAM 3 is ready, or keep it? | [F67](plans/F67-selection-setup.md), "Found on the way", item 3 | The SAM 3 choice in Settings; `Sam3Segmenter._ensure_model` |
| Installers (F69): D1 to D11 of the spec. Answered on 2026-12-09: unsigned first builds (D1; on macOS that means **Open Anyway** in System Settings, and perhaps not even that: O2), the licences with the notices file (D5), the bundle identifier `io.github.rawf4sh.autoedit` (D6), the package index's PyTorch, 5.6 GB on Linux (D9); `release.yml` now calls the `installers` job. The job's builds stand in for a first build on the Mac (D2, T2), and the walk (T6) and one real Install (T3, D11) passed on its macOS build. Open: who opens the Windows and the Linux build (D3), and Apple's programme before the README offers the `.dmg` to everyone (D1) | [F69](plans/F69-installers.md), "For the owner", "Decisions taken without the owner" and "Owner steps" | The signing secrets; `BUNDLE_ID`; `release.yml`; README's Download part |
| A Style from your own edits (F70): how many finished photos of a scene before it gets a goal of its own (proposed 12, as for a habit in F27)? A dozen or more own finished photos of one scene with their originals, and the blind vote | F70; ticket 30 of F62 on what a few examples give | `[save] min_photos` in `style.toml` |

Things only the owner can do, left open by the unattended run:

- Vote in the two blind galleries (`out-features/galleries/HOW_TO_VOTE.txt`).
- Calibrate a personal look on your own photos (`autoedit calibrate`) and blind-test it against
  `natural`.
- One real `autoedit models download` through the gated Hugging Face flow.
- One real run of the LLM path with your own key (F17).

Decisions the unattended run took without the owner are listed in each spec under "Decisions
taken without the owner", with how to reverse them. The ones that changed something an earlier
plan said:

| Decision | Why | Reverse it by |
|---|---|---|
| `raw_highlight` (LibRaw's highlight modes) was removed after it was built | Measured: one mode darkens 109 of 110 photos, the other turns skies purple ([F6 result](plans/F6-highlights.md)) | Build the "RAW highlight recovery" proposal above |
| The black point only reshapes the darkest tenth of a frame, at full strength | The first version made dark photos darker and tripped the safety check on 3 of 110 photos ([F5 result](plans/F5-black-white-point.md)) | `_LEVELS_BODY` in `edit/ops.py` and the rule in `rules.toml` |
| The highlight hold starts at 0.80, not 0.94 | 0.94 gave stepped, blotchy skies | `[highlight_hold]` in `rules.toml` |
| The calibration steps are about three times the size first specified | Smaller steps gave pairs nobody could tell apart | `configs/calibrate.toml` |
| A run refuses to write an export over a source photo (its own or another input); that photo fails, the batch goes on | Found in two reviews: an output folder that is the input folder, `--subdir` pointing back at it, upper-case extensions on a case-insensitive disk, a sibling file of another format | none intended |
| Bursts are repeats of ONE framing (same orientation, thumbnails alike without the sky-over-ground layout); RAW files and JPEGs are evened out separately | The first comparison grouped different pictures shot seconds apart ([F9 result](plans/F9-shoot-consistency.md)) | `[consistency]` in `rules.toml` |
| The LLM translation of instructions never gets a clause that was rejected as a negation or an exclusion | Found in review: it could turn "don't brighten the face" around | none intended |
| F21's T2 and T3 were built on the first part of the measurement (134 photos, no screens or documents), before the owner said whether that was enough | The owner asked for an overnight run; the check is off by default and changes no pixel | `configs/reveal.toml` per kind; a second labelled set re-runs `scripts/eval_reveal.py` on the new photos only |
| F21's seven unmeasured kinds report "may miss" and keep the default score of 0.5; on the owner's photos they raise false alarms (name badge on 10 of 137) | Missing a plate is worse than a false alarm in a check before sharing | `min_score` or `off = true` per kind in `reveal.toml` |
| Already decided earlier: default for `metadata` is `shareable` (no GPS, no serial numbers) | F1 | `[output] metadata` |
| F62 ticket 29 (2026-11-30): a release round on a provisional goal opens its blind gallery only with `--provisional`, and the round record names the goal; ten choices of the round harness (what counts as held back, a shoot is a capture day, at most 24 photos, a stopped round's photos) | The owner chose rounds on provisional goals; the choices are conservative and listed with their reversals in ticket 29 | Ticket 29, "Decisions taken without the owner" |
| F62 ticket 30 (2026-11-30): no daylight change is built and the 13 held-back photos are not rendered again; daylight's route and the visible-difference bar stay as they are | None of six measured changes meets the bar on development photos, and the goal behind daylight has no daylight example; the owner's O1 decides | Ticket 30, "Decisions taken without the owner" |
| F62 ticket 31 (2026-11-30): two Auto-only fault checks (a flat area made uneven, a white made grey) are built although they pull Auto back further, with `flat_run_rise = 0.08` and `dulled_white_share = 0.0002` | Two blind panels named faults Auto added that no check saw; the checks remove most clear halos, hard edges and blotches on development photos. Auto's scenes are unreleased and default pixels do not change | Ticket 31, "Decisions taken without the owner": remove `"auto_checks": auto_active` from the one line in `pipeline.py` |
| F69 (2026-12-04): installers built without a build. The build tool was not installed, so nothing was frozen, and the job has not run. Reversed on 2026-12-08: the job built all three on pull request 1, and T3 passed on its macOS build on 2026-12-09 | An install is never done unattended (D2); the code, the check and the workflow need no build tool | The owner's yes to D2, then T2 and T3 of the spec |
| F69: `release.yml` does not call the installers workflow; it runs on a pull request that touches its files and by hand. Reversed on 2026-12-09, on the owner's yes | A job that never ran would stop the first release, the wheel included; signing, the bundle identifier and the licences come before anything is handed out | Add the `installers` job, `needs: installers` and the `files:` lines of the spec's section 6 |
| F69: unsigned, the bundle identifier the placeholder `org.example.autoedit` (the owner chose unsigned and `io.github.rawf4sh.autoedit` on 2026-12-09), Qt inside the Linux AppImage, a drawn placeholder icon, no extras in a build; README's Download part and APP_GUIDE's "Installed app" held back (written for 0.3.0 on 2026-12-09) | The spec's defaults for choices with no effect on pixels; the docs would describe downloads that do not exist | The spec's "Decisions taken without the owner" |
| F69: a packages folder is replaced by moving the old one aside first, not by deleting it in place | A delete stopped half way by a library Windows holds would leave a folder that reads as installed | Delete in place, in `models.install` |
| F70 is built before Auto's first released scene. A goal of the Style's own is used without a release; every other scene stays behind Auto's gate | The plan let F70 wait for a release, as the proof that a goal and the fit beat Simple. A saved Style is off until someone saves one, and the owner's blind sheet is its proof | Drop `own or` in `styles.py::AutoPhoto.select`: a saved Style then waits for Auto, scene by scene |
| F70: a goal stays a range. Where the user carries a measure one way on 70 % of a scene's photos, the range starts at the median, and a saved Style brings a photo to the near edge | The plan left "ranges, or the user's median move" to the spec. F63's record and ticket 30: a wide range asks little, and a goal that holds a move missed the bar | `min_move = 1` in `[save]` of `style.toml` gives plain ranges; `aim = 0.5` gives Auto's aim |
| F70: a scene needs 12 finished photos for a goal of its own | The plan's proposal, and F27's bar for a habit | `min_photos` in `[save]` of `style.toml` |
| F70: a style name that no table holds, such as a saved Style deleted since, is edited as Simple; before, it ran the natural look with the generic things to find | Found in the walk: after a delete, Photo editor shows Simple for a photo that still names the Style, and the confirm promises it is "edited without it". Its sidecar says so since: "No style is named 'mine'. Used Simple." | `styles.style_for` returning `Style(name=name or "natural")` again |
| F72 (2026-12-07): the stub's four stand-ins (`person`, `dress`, `suit` and `flowers` read as the centred oval or as foliage) are removed; under the stub a preset that names them finds nothing | They wrote "applied to dress" and lifted the middle of any frame; no default style names them, and five default exports were byte-identical after | Put the four lines back into `_HEURISTICS` in `segment/stub.py` |
| F72: a typed instruction that found nothing is named in the run's summary and the Folder view's done line, but does not mark a photo for review | A thing missing from some photos of a folder is normal | `not_found` in `web/jobs.py` |
| F73: **Why** shows the sidecar's own notes, without the names it looked for and did not find and without the export's lines, at most 12; the result shows 12 tiles, then **Show all** | The notes are the record the engine keeps (plain words are a later feature); hundreds of thumbnails at once load hundreds of decodes | `service.why_lines`; `SHOWN` in `modes.js` |
| F73: a Simple export's name opens its original in Photo editor as it is; an Auto or saved-Style export opens as F68's scene list opens it | `reopenGroup` gives a photo without a shoot receipt the style `auto` | `openPhoto` in `modes.js` |
| F74: the record lives in the export folder as `.autoedit-batch.json`; a batch stopped with **Stop** keeps none, one that ends with an error keeps it, a batch that asks Gemini keeps none, a failed photo is edited again, and only the newest unfinished batch of a folder is offered | It belongs to that folder's exports; stopping is a choice; a key is never written to disk; a failure may have passed; one question at a time | `RECORD`, `_end_record` and `_kept` in `web/jobs.py`; the `[0]` in `modes.js` and `folder.js` |
| F74: a batch record never holds, and **Finish it** never takes from one, a key, cloud consent, the decider or Gemini's request; a batch that used the cloud decider is finished with the rules decider | A record is only a file in a folder: anyone who can write there could otherwise turn on a cloud service (`manual_stage.issue` drops the same keys) | `_NOT_KEPT` in `web/jobs.py` |
| F76 (2026-12-07): a percent changes the light for exposure (log2(1 + p/100)) and the op's own scale for the other ops; a stop is exposure only; a number needs a verb that changes one op | It is what the ops mean, and "deepen by 20 %" has three ops and no one reading | `_ops` in `instructions.py` |
| F76: a typed amount obeys the same ceilings as a word ("+1 stop" gives +0.75 EV and says it was held back) | A number must not open a way around the limits | `exposure` under `[limits]` in `instructions.toml` |
| F76: "the left tree" is, of the things SAM 3 finds at least a quarter the size of the largest, the one whose middle lies furthest left; a lone one only on that half of the frame | One tree is meant; in a forest the leftmost was a sliver below the bar for being found | `pick_side` in `segment/base.py`, `side_share` in `segment/sam3.py` |
| F76: `leftmost`, `upper`, `lower` and the other words of `[positions]` name a side; "a" and "an" are a number only after "by"; a positioned thing keeps its noun as typed | SAM 3 got "leftmost tree" as typed and edited every tree; "a stop sign" became an amount; the notes said "the left trees" | `[positions]` and `[numbers.words]` in `instructions.toml`; `_number_pattern` and `parse` in `instructions.py` |
| F77 (2026-12-07): a blind slot, a calibration slot and a contact sheet get the export's finishing steps (geometry and grain), never its delivery steps (long edge, watermark, EXIF, ICC profile) | A watermark would give AutoEdit's slot away; a vote must judge the picture users get | `finish_args` in `emit.py` |
| F77: every slot of a photo in a blind sheet is framed by the `autoedit` method's geometry; the grain is each slot's own | A cut slot among uncut ones gives the method away | The `frame` line in `blindtest.render` |
| F77: `autoedit run` records the source's SHA-256 in each sidecar (`audit.source_sha256`) | The tone report refuses a photo it cannot prove unchanged; about 30 ms for a 50 MB RAW | The line in `emit.write_outputs` |
| F77: the tone report reads a `run.json` of `autoedit run` or of the app as a run summary: a row per sidecar; each failure and two sidecars of one photo are errors, and a missing sidecar where the run counts its photos (`autoedit run`, not the app); a subfolder with its own `run.json` is another run's | It is what `autoedit run` and the app write | `_run_summary_records` in `scripts/tone_report.py` |
| F78 (2026-12-10): pressed and selected states use a neutral border, not amber | Amber means your hand; a pressed toggle is not an edit | the --text-2 pressed rules in app.css |
| F78 (2026-12-10): at narrow widths the bar wraps to two rows with glyphs that keep accessible names; the tool rail sticks to the bottom and the photo keeps at least 40 % of the height | The photo was about 95 px tall at 375x667 | the narrow rules in app.css and editor.css |
| F78 (2026-12-10): with cloud refine on, arriving on a photo (or switching it on while one is open) waits for Run AI Edit | A send and a charge need a click | the arrival wait in photo.js |
| F78 (2026-12-10): Photo needs both cloud settings; AUTOEDIT_ALLOW_CLOUD alone no longer sends from Photo or from Folder's Edit N photos | The pill read On this computer while previews were sent | the decider line in options() in photo.js |
| F78 (2026-12-10): A change of view without an edit renders nothing new; Explain still follows Settings and makes one call | A view is not an edit; local steps would describe a different edit | the per-framing cache in photo.js |
| F78 (2026-12-10): Light lists result.global_settings and Regions reads result.masks, with your own changes marked | result.adjustments holds only directed changes, which the tickets had wrong | the two lists in photo.js and photo_tools.js |
| F78 (2026-12-10): A RAW's companion JPEG is left out of all photos and of Tick all | Edit N must edit the photos it counts | actOn() in main.js and tickAll in folder.js |
| F53 (2026-12-13) Draft ticks are scoped to a folder, import and vocabulary. Candidate disagreements use measured words unless a specific config is requested | A new import must survive first load and alternate wording must be visible | `label_page` and `cmd_run` in `scripts/eval_reveal.py` |
| F71 (2026-12-13) Trial factor 0.5, opt-in only. Preserve all review rules | A single licensed night frame cannot settle D1 to D6 | `gentle_nights` in defaults.toml, the `after_dark` factors in rules.toml |
| F80 (2026-12-13) Studio as the working view with temporary Compare and Focus. Keep the AutoEdit keys by default | Frequent comparison should preserve the active editor | `createStudio` in studio.js and the keyboard preset in main.js |
| F80 Adjustment layers share the existing bounded photo edits. Ignoring a mask affects editing only | Preview, history and export need the same operations. A correction must never suppress a reveal or hide candidate | `edit_steps.py`, `segment/refine.py` and `pipeline.py` |
| F70 (2026-12-13) Count project or folder pairs before measurement and skip inactive adjustments | Avoid running inference for a set too small for any scene | `style_check` and `_style_pairs` in tools_jobs.py |
| F79 Nine editable tool letters with M reserved. Search and reset stay local | Keep user key choices out of projects and exports | `letterTools` in studio.js and `showKeys` in main.js |
| F80 Reloading Folder in the same tab rechecks its path with the service | Recover completed counts while keeping fresh-session permission checks | `handoffs` in main.js and `loadFolderPath` in folder.js |
| F81 (2026-12-13) Keep artwork on a locked export, separate from AI adjustments. Use local graphic shortcuts | Preserve the base and reserve letters only inside the workspace | Artwork in Photo |
| F81 (2026-12-13) Keep live text locally, use browser fonts and an 8-bit sRGB raster layer per title in PSD | Retain editable originals without requiring a font installation | Artwork export |
| F82 (2026-12-13) Show active score and area limits, offer manual retries and hide demo scores | A missing mask cannot establish that the subject is absent | Regions in photo_tools.js and the preview response |
| F83 (2026-12-13) Transform around the anchor, then record one change. Sample the local preview without handles | Preserve proportions, undo and the exported base | Artwork canvas |
| F81 Bound layered documents at 64 MB and raster requests at 96 MB. Accept raw or RLE 8-bit RGB PSD planes | The original limit prevented reuse of a full-size test PSD | Artwork service and art_psd.js |
| F83 Keep zoom and the two colour swatches local to an Artwork session. Use D to reset and X to swap | Leave Photo and its mask keys unchanged | Artwork tools |
| F84 (2026-12-13) Single-level pass-through groups, adjacent members, independent eye switches, local folding | Grouping must preserve layer order and visible pixels | Artwork document and layer dock |
| F84 Write PSD folder markers and reject unsupported groups on import | Keep editable pixel layers and avoid changing how blends combine | Artwork PSD reader and writer |
| F84 Follow visible rows for keyboard selection. Transform the entire group around its visible bounds | Keep a folded stack navigable and preserve alignment when hidden layers return | Artwork keyboard and canvas |
| F84 Use direct dragging and a Group field for moving layers between folders | Keep touch and keyboard access and preserve the visibility of extracted layers | Layers panel |
| F85–90 Preserve the original union and request candidates on demand. Store source-bound mask assets in the local profile | Protect existing edits, detection and history | Regions and saved selections |
| F146 Tell the curve rule the RAW decode lift, with no setting of its own, and not the contrast rule | Contrast pushed 9 of 110 full-size exports into clipping | `decode_ev` in three lines of `rules.toml` |
| F146 A RAW file without a lift keeps the old tone curve; the new one comes in over 0.2 stops | It greyed night skies, and the vote was on lifted photos | `_LIFT_CURVE_EV` in `imageio.py` |
| F146 Close the stronger shadow lift (O24) without a vote | Judges could not tell it from today's: 14 of 24 photos changed winner when the sides were swapped | None; nothing was changed |
| F148 Keep the guessed oval for metering and for the user's own changes; only the rules stop editing it | Dropping it would change the exposure of every photo edited without SAM 3, and take a region away from the app | `guessed` in `segment/stub.py` |
| F149 Without SAM 3 no photo is read as "people" on its own; the user can say so | No colour test tells skin from rock, and wrong answers outnumbered right ones by far | `_GUESSED` in `segment/stub.py` |
| F151 Offer the setup where a name fails and beside every rough edit, never in a window of its own | A reminder that interrupts is closed unread; the need shows at the first name that fails | `unlooked` in `scenes.js`, `u.setup` in `photo.js` and `folder.js` |
| F152 A copy of up to 2560 pixels may go to Google, for the Generate command only (owner, 2026-12-18) | The owner wants their PhotoLab editor inside AutoEdit, and a thumbnail is too small for a picture to come back from | Its own consent per request in `web/generate.py`; the key only from the request, never the environment; 10 requests an app session (`gemini_image.Count`) |
| F135 Leave `min_coverage` as it is; take the trial for small faces out again | 0 of 15 exports better, 3 worse | None; nothing was changed |
| F145 Close the repair without a build; D1 to D3 were taken as the spec recommends for the private trial only | It missed the bar fixed beforehand, and no judge could see it | The code and its tests are in a private copy; nothing is in `src/` |
