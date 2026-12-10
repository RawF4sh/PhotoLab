# 11. Folder: the grid, filters, ticks and the status line

Status: done
Blocked by: 10
Spec: [F78](../F78-darkroom-workspace.md), Information architecture › Folder; screen 2; Critique
(Usability, Density)
Who: Builder (Sonnet, medium)
Rests on: decision 11 (what a tick means), decision 6 (a photo with Fine-tune work is marked "Finish
in Photo"), decision 8 (Finish it and Forget it in the status line, time groups, recipe names on a
tile)

## Goal

The Folder screen takes the drawn shape: photographs on the surround with their names under them,
marks only on exceptions, filters as chips, Original and Edited, and the status line along the
bottom. The inspector on the right keeps today's content; ticket 12 reshapes it. A click on a tile
still opens the photo in this ticket.

## Files

- `src/autoedit/web/static/app/folder.js` (`folder.mount`, `tile`, `paintGrid`, `paintAll`,
  `editPhotos`, `applySnap`, `loadFolderPath`), `project.js` (the ticks a saved project restores),
  `tools.js` (the look card's choice of photos), `presets.js` (the guard for no ticks), `main.js`
  (the photos to act on, one Keys row), `app.css` (`.folder`, `.grid`, `.cell`, `.dot`,
  `.statusline`), `workspace.css`
- `tests/js/folder_scenes.cjs`, `tests/js/folder_reopen.cjs`, `tests/js/edit_step_selection.cjs`
- `APP_GUIDE.md` (Folder), `CHANGELOG.md`

## What to build

**Layout.** The grid column on `--bg`, scrolling on its own; the inspector `var(--panel-w)` wide on
`--panel` to the right (under the grid at 719 px and narrower, as today); the status line
(`div.statusline`) leaves the top of the grid and sits along the bottom of the screen, at least 36 px
high, on `--chrome`. The "Start with one photo" strip goes: the bar's Photo switch and the tiles do
its job.

**The toolbar**, in this order:

- "Tick all in view" in place of the `#all` tick box: it ticks every photo the filters show, on every
  page. Beside it "N ticked" and "Clear" while N is above zero.
- Three chips with `aria-pressed` in place of the Show select: "All · N", "Needs review · N", "Failed
  · N" (`view.filter` `all`, `review`, `failed`). The select's fourth value, `attention`, is what
  Review next sets; while it is on, a chip "Review queue ×" shows and clears it.
- The Scene select and the Sequence select, as they are.
- Find, moved here from the bar, with the placeholder "Find by what is in the photos", its note and
  Clear.
- Original | Edited, two buttons with `aria-pressed`: under Edited a tile shows its export
  (`thumbUrl(f.exported, 320)`) when it has one. Disabled while no photo has an export.
- "Review next · N" (today's Review button; the same action).
- Set scene stays here until ticket 12.

**Tiles.** The picture whole (`object-fit: contain`) on `--raised`, 3 to 2; the name under it in mono,
no dark gradient over the picture; the scene line under the name until ticket 12 moves it. The tick
box sits top left and shows on hover, on focus inside the tile and when ticked, with a neutral
`accent-color`. Shift-click still ticks a range and ticks survive paging. The status mark shows only
for an exception or a run in progress: waiting and editing during a run, review, failed. A finished
or saved photo has no mark. The recipe names stay as the tile's badge, the Sequence label stays, and
a photo with Fine-tune work reads "Finish in Photo" (today "Finish in Photo editor").

**Ticks (decision 11).** A newly opened folder starts with no photo ticked, and a saved project in
which every photo is ticked opens with none ticked. One exported function gives "the photos to act
on": the ticked ones, or every photo when none is ticked. It sits in `main.js` beside `state`, which
every module already imports. `editPhotos`, the run button's count ("Edit N photos" keeps its
wording) and the look card in `tools.js` (its first four photos) use it. Set scene, "Apply to ticked
photos" and Plan keep reading the ticks themselves: they need an explicit choice. So that an empty
choice cannot pass for a done one, the Recipes sheet opened from Folder disables "Apply to ticked
photos" and Plan while no photo is ticked and says "Tick the photos first." (today it closes with
"Applied").

**The status line.** It holds what it holds today (the progress or summary note, Finish it and Forget
it after a stop, Undo for Set scene, Pause, Cancel) and gains:

- "Show exports" (`runTool('reveal', …)` on `view.out`, else the exports folder) once the folder has
  an export, with the export folder's name in mono;
- the time a run took, counted in the page from its start to its end and added to the "Done" note. It
  is not known after a reload and is then left out.

The Keys sheet row for Ctrl/Cmd+Enter reads "Edit the ticked photos, or all when none is ticked".

## Left out

- Selecting a tile, and the inspector's three forms: ticket 12.
- Grouping the grid by capture time beyond today's Sequence select.
- Paging stays at 100 photos a page.

## Done when

- `grep -rn "folder-guide\|id: 'all'\|Finish in Photo editor" src/autoedit/web/static/app/` finds
  nothing, and `grep -n "gradient" src/autoedit/web/static/app/*.css` finds nothing.
- `tests/js/folder_scenes.cjs` asserts: a new folder has no tick and the button reads "Edit N photos"
  for the whole folder; with two ticked it reads "Edit 2 photos" and the job holds those two; a
  project saved with every photo ticked opens with none; Set scene still needs ticks; with none
  ticked the Recipes sheet's "Apply to ticked photos" is disabled.
- In the app (launch config `review-verify`, stub finder, a scratch copy of `test-corpus` opened from
  the console, never a button that opens a file dialog), at 1440 × 900 and 375 px wide, dark and light:
  - no tile has a mark before a run; "Edit 2 photos" runs with progress, Pause and Cancel in the
    bottom line; afterwards the line gives the counts, the time and "Show exports", and only a photo
    that needs review or failed has a mark, with a shape;
  - Original | Edited swaps the pictures; the chips filter and show counts; Review next opens the
    first flagged photo when there is one;
  - a tick box appears on hover and on keyboard focus, Shift-click ticks a range, "Tick all in view"
    follows the filter, and "N ticked" with Clear appears;
  - Find with a word still filters and Clear restores the grid;
  - Tab order is toolbar, grid, pages, inspector, status line; at 375 px nothing overflows.
- `PYTHONPATH=src python tests/run_all.py` and `PYTHONPATH=src .venv/bin/python tests/run_all.py` are
  green and the tests stay pytest-collectable. Touch nothing under `src/` or `tests/` while a suite
  runs.
- `autoedit run ./test-corpus ./out --backend stub` completes with sidecars and a manifest.
- `python scripts/check_public_repo.py` passes. `APP_GUIDE.md` and `CHANGELOG.md` say what changed.
- No git writes: the owner gets a commit block.

## Comments

Done 2026-12-10. Built by a Builder; both suites and the stub batch pass. In the app the grid, toolbar and inspector work at 1440 and 375 px with no console errors. Builder's choices: a RAW's companion JPEG is left out of all photos, tick boxes always show on touch screens, export thumbnails carry a version parameter so the one-hour cache cannot show a stale export, and the whole tile opens the photo.
