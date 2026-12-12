# 13. Projects

Status: done
Blocked by: 12, 16
Spec: [F78](../F78-darkroom-workspace.md), Information architecture › Projects; screen 1; appendix ›
Projects and folders
Who: Builder (Sonnet, medium)
Rests on: decision 17 (folders after a restart), decision 8 (the sample set, the readiness card,
Choose folder again and dropping, all on Projects), decision 20 (what Projects leaves out)

## Goal

One start screen, Projects, in place of three: the two-choice start, the Guided workspace start and
the Photo editor start. It shows the folders the user has worked in with what is known about each,
the ways to open something, and what this computer has ready. Opening a folder or a photo no longer
depends on which start screen it came from.

## Files

- `src/autoedit/web/static/app/modes.js` (`home` becomes Projects), `folder.js` (the `screen` export
  goes; the summary; `loadFolderPath`; `dropped`), `main.js` (routes, `render`, Esc, the root name in
  the bar), `photo.js` (`openInEditor`), `workflow.js` (`workflowSteps` goes if nothing calls it),
  `workspace.css`
- `tests/js/folder_reopen.cjs`, `tests/js/selection_setup.cjs`, and the script tests that mount the
  start screens
- `APP_GUIDE.md` (First launch, Two ways to work, the workspace start), `CHANGELOG.md`

## What to build

**The screen**, two columns at 720 px and wider, one below that.

- The side column (about 232 px, on `--panel`):
  - the three ways in: "Open folder…" (primary, `openFolderDialog`), "Open photo…"
    (`openPhotoDialog`), "Edit a folder automatically…" (`go('automatic')` until ticket 14 makes it a
    sheet);
  - "This computer": object selection (`readinessCard`, whose button opens Settings at the setup
    steps); the Fine-tune editor from `/editor/status` ("LightCraft <version>, ready", or "Not on this
    computer yet. Fine-tune offers the download, about <download_mb> MB, the first time."); and
    Cloud ("Off. Nothing leaves this computer.", or "Cloud refine is on in Settings." under the
    pill's condition, and in both cases "Ask Gemini sends only when you ask.").
- The main column (on `--bg`). A photo or folder dropped anywhere in the window still opens (today's
  `dropped`, unchanged); the main column shows a dashed edge while a file is dragged over it:
  - "Projects": one card per row of `store.recent`, newest first. A card has a mosaic of up to three
    pictures (`thumbUrl`), the folder's name, a line of counts ("24 photos · 18 raw · 1 to review",
    with failed and not-yet-edited when there are any), the scenes with their counts, and the buttons
    "Open project" (`loadFolderPath`), "Continue with <name>" when a last photo is known, and "Show
    folder" (`runTool('reveal', …)`);
  - "Recent photos": the last photo of each project, as small tiles that open that photo;
  - a card with a dashed edge, "Try a sample set", with today's button (`openSample`).

**What a card knows.** `folder.js` writes a `summary` into the folder's `recent` row when the folder's
exports have been listed and when a run ends: the count of raw photos, the photos per scene, how many
are edited, need review, failed or have an unsure scene, the last photo's path and up to three
thumbnail paths. A row without a summary (from an earlier version) shows its name, its count and
"Open project".

**After a restart (decision 17).** The server forgets which folders were approved, so a card's
pictures answer 403 until the folder is chosen again. A card cannot tell that from a folder that has
moved, so when its first picture fails for any reason it drops its mosaic, says "AutoEdit cannot
read this folder now. After a restart it needs the folder chosen again.", and its button reads
"Choose folder again". The button calls `loadFolderPath`, which already opens the "Reopen <name>"
sheet on a 403 and says what is wrong otherwise. The text and counts still come from the summary.

**One way in.** Delete what told the two modes apart:

- routes: `start` is Projects, and the bar's root reads "Projects". `workspace` and `editor` lead to
  `start`. The `screen` export of `folder.js` (the two start screens) goes, with the four-step
  strip.
- `state.editorMode` goes from every file. `go('photo', …)` no longer turns into `edit`; `edit` stays
  registered as a second name for Photo until ticket 14. Ticket 16 comes first for this reason: after
  this ticket nothing tells the two ways into Photo apart, so the rule for what a preview may use
  must no longer read them. Esc from Folder goes to Projects.
- `loadFolderPath(path, { photo })` gives an explicitly opened companion JPEG of a RAW pair its own
  row whenever a photo is named (today only in editor mode).
- "Open the saved copy" in Photo just calls `loadPhotoPath`.
- Two handoffs in `main.js` keep working without the modes. The photo the standalone Fine-tune page
  hands back (`autoedit.guided.open` in `sessionStorage`) is opened when the app starts on Projects,
  whichever of the three start hashes or none it was given. A reload on a photo reopens that photo:
  `autoedit.editor.last` is written for `#/photo/N` as it is for `#/edit/N` today, and read for both.

## Left out

- A list of exports and links to the tools on Projects: no route lists exports across folders, and
  Tools needs an open folder (decision 20). Tools and Share stay in the bar once a folder is open.
- The time a run took and the size of its exports on a card: neither is stored (decision 20).
- Remembering approved folders across restarts: that changes a security boundary and is not planned
  here (decision 17).
- A search across projects: the spec removed it. Find works inside a folder.

## Done when

- `grep -rn "editorMode\|Guided workspace\|How would you like to edit" src/autoedit/web/static/app/`
  finds nothing.
- `tests/js/folder_reopen.cjs` asserts: opening a named companion JPEG gives it its own row; a 403 on
  open still leads to the "Reopen" sheet and "Choose folder"; the summary is written to the `recent`
  row when a run ends.
- A reload on `#/photo/0` comes back to that photo, and so does a reload on `#/edit/0`.
- In the app (launch config `review-verify`, stub finder, never a button that opens a file dialog), at
  1440 × 900 and 375 px wide, dark and light:
  - `#/start` shows Projects; `#/workspace` and `#/editor` lead there; with no recent folder the list
    is replaced by one sentence and the three ways in still show;
  - after a scratch copy of `test-corpus` has been opened from the console and two photos edited,
    Projects shows its card with pictures, counts and scenes; "Open project" and "Continue with
    <name>" work; Esc from Folder returns to Projects;
  - give a `recent` row a path that does not exist (edit the JSON under localStorage key
    `autoedit.app.v1`) and reload: its card shows the "chosen again" form and nothing breaks (the
    launch configuration approves every folder, so a real 403 is covered by the script test);
  - "This computer" shows three lines, and its setup button opens Settings at the setup steps;
  - Tab order is the three ways in, This computer, the cards, the recent photos, the sample card; at
    375 px it is one column and nothing overflows.
- `PYTHONPATH=src python tests/run_all.py` and `PYTHONPATH=src .venv/bin/python tests/run_all.py` are
  green and the tests stay pytest-collectable. Touch nothing under `src/` or `tests/` while a suite
  runs.
- `autoedit run ./test-corpus ./out --backend stub` completes with sidecars and a manifest.
- `python scripts/check_public_repo.py` passes. `APP_GUIDE.md` and `CHANGELOG.md` say what changed.
- No git writes: the owner gets a commit block.

## Comments

Done 2026-12-10. Built by a Builder; both suites and the stub batch pass. In the app Projects works at 1440 and 375 px; after a folder is opened its card shows scenes, Continue with and recent photos. Builder's choices: the card summary also refreshes on opening a photo or returning, mosaics use originals so deleted exports do not mark a folder unreadable, and an unreadable card hides Continue with and Show folder.
