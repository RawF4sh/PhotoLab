# 14. "Edit a folder automatically…" is a sheet, and the old screens go

Status: done
Blocked by: 13
Spec: [F78](../F78-darkroom-workspace.md), Information architecture › Projects and Folder; screen 1;
appendix › Projects and folders, Merged or renamed
Who: Builder (Sonnet, high)
Rests on: decision 8 (Finish it and Forget it in Folder's status line), decision 20 (no export choice
and no "Change…" in the sheet)

## Goal

Automatic edit stops being a screen with its own result list. Starting it is a sheet; watching it and
looking at its results is Folder, which already does both for its own runs. After this ticket the app
has three levels and no trace of the three old modes in what the user reads.

The risk is the handover: the sheet's run uses its own style and stays local whatever Settings say,
so a photo opened afterwards must carry what the run used, or its preview will not match its export.

## Files

- `src/autoedit/web/static/app/modes.js` (most of it goes), `folder.js` (`applyBatchItem`,
  `applySnap`, `finishBatch`, `folder.mount`), `main.js` (routes, Ctrl/Cmd+O, the Keys sheet),
  `photo.js` (`state.editorTool`, and the run's values on arrival), `tools.js` (one hint),
  `editor.html` (one link), comments in `scenes.js`, `editor_host.js` and `editor.css`,
  `workspace.css` (the `.mode-…` and `.automatic-…` rules that nothing uses any more)
- `src/autoedit/web/projects.py`, `src/autoedit/web/tools_jobs.py`, `src/autoedit/batch.py` (one
  message each)
- `tests/js/automatic_result.cjs`, `automatic_settings.cjs`, `batch_resume.cjs`, `folder_reopen.cjs`,
  `guided_photo.cjs`, their Python wrappers where a name changes, `tests/test_manual_stage.py`,
  `tests/test_style_save.py`
- `APP_GUIDE.md`, `README.md`, `ARCHITECTURE.md`, `GLOSSARY.md`, `CHANGELOG.md`

## What to build

**The sheet.** `modes.js` exports `openAutomatic()`, which calls `openSheet('Edit a folder
automatically', …)` and builds, from the functions the screen has today (`choose`, `loadStyles`,
`exportControls`, `referenceControl`, `unfinishedOffer`, `previewStrip`):

1. what will be edited. With a folder open the sheet starts on that folder, built from `state.files`
   with no dialog; "Choose folder", "Choose photo" and "Try a sample set" are today's three buttons.
   Then the originals, before anything runs: the count, today's strip of the first six pictures, and
   every file name in mono in a list that scrolls inside the sheet;
2. Style (today "Local style") with "Reload styles", and Match a reference photo;
3. "Exports go to AutoEdit Exports › Automatic, with the date and time, in this folder. Originals are
   never changed.";
4. the offer to finish or forget a stopped run of this folder, when there is one. Finish it closes
   the sheet and Folder follows that run;
5. Cancel, and the primary "Run AI Edit & export".

**Starting.** When the chosen folder is not the open one, it is opened first (`loadFolderPath`), and
the job starts only if that worked; the run then uses that folder's saved Settings, as a run from the
open folder does. `startJob` sends the body it sends today, unchanged (`local_only: true`, `decider:
'rules'`, `allow_cloud: false`, `translator: 'off'`, the style, `consistent` under Auto, the
`Automatic …` folder). Then it keeps the receipt (the job's id and the folder) in `sessionStorage`,
closes the sheet and hands the snapshot to Folder.

**Folder follows the run.** `folder.js` exports `followJob(snapshot)`: the three lines `finishBatch`
ends with (`batchSettings = new Map()`, `applySnap`, `startStream`). From there the status line shows
progress, Pause, Cancel and the summary, as for Folder's own runs; the summary names the folder the
exports went to.

- A run is the sheet's when its `out_dir` is one of the `Automatic …` folders under AutoEdit Exports.
  That one test also covers Finish it after a stop, and a reload.
- The sheet's run used its own style and stayed local, so its results are not the folder's settings at
  work. For an item of such a run `applyBatchItem` records the export, the scene, the status and that
  the photo is unchanged since, as for any run, but it does not write the shoot fit into the photo's
  values. It keeps on the photo's row, in memory only, what the photo needs to open as the run edited
  it: the object `reopenGroup` builds today (`style`, `ai_enabled`, `look: ''`, `reference: ''`, the
  shoot's `intensity` and scene, `base.auto_shoot`, the item's `reopen`), for an item that carries
  `auto_shoot`, `style` or `auto_simple` (the test `openPhoto` makes today). Another run's item for
  the same photo drops it. Writing it for every photo at once would be wrong: each photo would then
  hold a look of its own and stop following the folder's.
- When such a photo is opened and has no values of its own, Photo writes that object first
  (`{ history: false }`, and the row's changed mark is put back as it was). It reads the object from
  the photo's row, so `photo.js` still does not import `folder.js`. A photo with values of its own
  opens with them and the toast "Opened this photo with its saved edits.", as today. This is what a
  click on a name in the result list does today; it now happens on any way into the photo.
  After a review: the finished run's job id is kept per folder (session storage, no key or consent),
  so these rows, the counts and the export folder come back after a reload or another folder, until a
  new run on that folder or until AutoEdit is closed.
- A row also keeps the item's `ai_status` and `ai_reason` when it has them: the status line counts
  them ("AI adjusted · 2 / Used local fallback · 1", today's words) and the photo form of the
  inspector shows the photo's own line with its reason.
- An item whose source is not a row of the grid gets a row.
- A reload leaves the page with no folder open. Once, when the app starts with a receipt, it asks for
  the job (`GET /api/v1/jobs/<id>`). A snapshot opens the folder and is followed, also when the run
  has ended meanwhile, so the project learns the exports it missed. A 404 drops the receipt and shows
  today's sentence ("AutoEdit closed after this export started. …"); opening the folder then offers
  Finish it, as it does today. The receipt is dropped when a followed run ends.

**Where the result screen's parts are now.**

| Automatic edit's result | Now |
|---|---|
| progress and "Stop export" | Folder's status line: progress, Pause, Cancel |
| twelve tiles, "Show all N photos" | the grid |
| Before on a tile | Original \| Edited (ticket 11) |
| Why on a tile | the photo form of the inspector (ticket 12) |
| a photo's name opens it | "Open as a photo", or a second click |
| photos per scene, how many unsure, how many edited with Simple | the Scene select's counts, and the summary in the status line |
| "Check the scene of N photos" | the Scene select › Unsure, which puts those photos first |
| "Review N photos" with each reason | Review next, and the reason in the inspector |
| the AI receipt | the status line's counts, and the photo's line in the inspector |
| "Show exports", the export path | the status line |
| "Choose more photos" | Projects › Edit a folder automatically… |

**What goes.** The `automatic` screen with its polling and its result view (`drawJob`, `compareTile`,
`compareList`, `toggleWhy`, `sceneReport`, `aiReceipt`), `reopenGroup`, `openPhoto`,
`state.editorTool`, and the routes `automatic` and `edit`: `#/automatic` leads to `#/start` and
`#/edit/N` to `#/photo/N`, so an old link still lands somewhere. Ctrl/Cmd+O always opens a folder.

**The names.** No "Automatic edit", "Photo editor" or "Guided" is left in the app's files, comments
included: the hint in `tools.js` says "finished in Photo", the standalone Fine-tune page's link goes
to `/#/start`, and the comments in `scenes.js`, `editor_host.js`, `editor.css` and `photo.js` name the
new places. Three messages the server writes for the user say "Photo" too (words only, no logic):
"Finish in Photo editor to include the saved manual adjustments." in `web/projects.py`, "No photo of
this folder was finished in Photo editor: …" in `web/tools_jobs.py`, and "… by hand in Photo editor
cannot be told apart. …" in `batch.py`; `tests/test_manual_stage.py` and `tests/test_style_save.py`
match the new words. `APP_GUIDE.md`'s interface chapter is rewritten around Projects, Folder and Photo;
`README.md` and `ARCHITECTURE.md` name the three levels; `GLOSSARY.md` gains Projects, Folder and
Photo, with the three old names and "Grid" and "Develop" as words to avoid.

## Left out

- An export choice in the sheet: its job never sent one, and the tests lock its body (decision 20).
  Folder's "Export as" is the place.
- "Change…" for where the exports go (decision 20).
- The time a run took, after a reload.

## Done when

- `grep -rn "Automatic edit\|Photo editor\|Guided\|editorTool\|mode-home\|automatic-compare"
  src/autoedit/web/static/app/` finds nothing, and `grep -rn "Photo editor" src/autoedit/ --include='*.py'`
  finds only comments.
- The rewritten script tests assert:
  - the sheet lists the originals before the button is enabled, and the job body holds every value
    `automatic_settings.cjs` asserts today;
  - after an Auto run no photo has values of its own until it is opened; an opened one then carries
    the run's style and shoot and is not marked changed; a photo with its own values keeps them; a
    Folder run afterwards drops what was kept;
  - the `ai_status` counts show in the status line and a photo's reason in the inspector;
  - Finish it after a stop follows the run as the sheet's, and Forget it still forgets;
  - a start with a receipt opens the folder and follows the job, a job that ended meanwhile is applied
    once, and a receipt whose job is gone shows the sentence and is dropped.
- In the app (launch config `review-verify`, stub finder, a scratch copy of `test-corpus` opened from
  the console, never a button that opens a file dialog), at 1440 × 900 and 375 px wide, dark and light:
  - Projects › "Edit a folder automatically…" opens the sheet on the open folder with both originals
    listed; choosing Auto and pressing Run closes the sheet and shows Folder with progress, then the
    summary and "Show exports";
  - a photo opened afterwards shows Auto in AI Edit's Style, and its Explain steps match the notes
    the inspector showed for it;
  - `#/automatic` and `#/edit/0` lead to Projects and to the photo; Esc from the sheet closes it;
  - the sheet fits at 375 px with its list scrolling inside it, and Tab stays inside the sheet.
- `PYTHONPATH=src python tests/run_all.py` and `PYTHONPATH=src .venv/bin/python tests/run_all.py` are
  green and the tests stay pytest-collectable. Touch nothing under `src/` or `tests/` while a suite
  runs.
- `autoedit run ./test-corpus ./out --backend stub` completes with sidecars and a manifest.
- `python scripts/check_public_repo.py` passes. The four documents and `CHANGELOG.md` say what changed.
- No git writes: the owner gets a commit block.

## Comments

Done 2026-12-10. Built by a Builder; both suites and the stub batch pass. In the app the sheet ran the sample set with local_only, rules, no cloud and no sentence reader, the result landed in Folder, the old hashes still open something, and the finished run survived a reload. A Checker found the run's results falling back to an older export after reopening, and the run record lost on reload; both fixed the same day. Builder's choices: a photo with its own edits is marked changed after a sheet run, and the full export path is a tooltip.
