# 03. One top bar on every level

Status: done
Blocked by: 02
Spec: [F78](../F78-darkroom-workspace.md), Information architecture (the last paragraph)
Who: Builder (Sonnet, medium)
Rests on: decision 19 (the bar keeps Tools and the gear; what each level leaves out)

## Goal

Every screen has the same bar, built in one place: where you are, Folder | Photo, the screen's own
controls, the provenance pill, Share, Tools, Settings. The screens stop building their own back
button, title row and gear. No screen's content changes.

## Files

- `src/autoedit/web/static/app/main.js` (`setBar`, `render`, the constant parts)
- `folder.js`, `modes.js`, `photo.js`, `tools.js`: each `setBar(…)` call
- `app.css` (the `#bar` rules, a `.mono` class, a `.pill` class)
- `tests/js/automatic_settings.cjs` (it asserts that the Automatic screen passes the gear)
- `APP_GUIDE.md`, `CHANGELOG.md`

## What to build

1. `setBar(...nodes)` keeps its signature and now builds the whole bar. In order:
   - **Where you are**: a `nav` labelled "Where you are" with a button "AutoEdit" (`go('start')`) and,
     when `state.dir` is set and the screen is not Folder, a button with the folder's name
     (`go('folder')`). The screen's own `.title` node follows as the current level, with
     `aria-current="page"`. At 719 px and narrower the two buttons give way to one `backButton` to the
     parent level, so the bar stays one row at 375 px.
   - **Folder | Photo**: a group of two buttons with `aria-pressed`, shown when `state.dir` is set.
     Photo goes to `go('photo', { index: state.lastPhoto || 0 })`. `state.lastPhoto` is set in
     `render()` when a photo mounts, and by `loadFolderPath` from the project's saved `last_index`.
   - the nodes the screen passed;
   - **The pill**: "On this Mac" on macOS, "On this computer" elsewhere, with a title that says
     edits run on this computer. When `state.settings.decider === 'llm'` and
     `state.settings.allow_cloud` are both set it is a button that reads "☁ Cloud refine on" and
     opens Settings. It is neutral in both states and is repainted on every render and when the sheet
     closes.
   - **Share** (`openShare`) and **Tools** (`go('tools')`) when `state.dir` is set; the gear always.
2. `backButton` and `gearButton` stay exported (the script tests' stand-ins for `./main.js` list them),
   but the screens stop passing them. What each screen passes after this ticket:
   - `modes.js` `home`: its title and the "Guided workspace" link. `automatic`: its title.
   - `folder.js` `screen` (the workspace and editor start): its title. `folder.mount`: the title with
     the photo count, and the Find box.
   - `photo.js`: the title, ‹ ›, the Review queue exit, Original, and Export on the editor route. The
     "That photo is not in this folder" branch passes nothing.
   - `tools.js`: its title.
3. `app.css`: `.mono { font-family: var(--mono); font-variant-numeric: tabular-nums; }`, used for file
   names and counts in the bar; `.pill` (24 px high, `--line-2` border, `--text-2`).
4. Tab order follows the reading order above. Esc keeps going up one level, as today.

## Left out

- Undo and Redo in the bar: ticket 04, on Photo only. Folder's one undo (Set scene) stays in its
  status line. Projects has nothing to undo.
- Export… on Folder: Folder exports through "Edit N photos" (decision 19). Photo's Export… sheet is
  ticket 05.
- Tools stays a screen reached from the bar, with its content unchanged. It still needs an open
  folder, so it shows only then.
- The root level is still called AutoEdit; ticket 13 names it Projects.

## Done when

- `grep -n "backButton(\|gearButton(" src/autoedit/web/static/app/*.js` finds calls in `main.js` only.
- The start screen now has the gear (it had none). Tools and Share appear only with a folder open.
- In the app (launch config `review-verify`, stub finder, a scratch copy of `test-corpus` opened from
  the console, never a button that opens a file dialog), at 1440 × 900 and 375 px wide, dark and light:
  - start, Automatic edit, the workspace start, Folder, a photo by both routes (`#/photo/0`,
    `#/edit/0`) and Tools all show the same bar; at 375 px it is one row and nothing is cut off;
  - Folder | Photo switches both ways and returns to the photo that was open last;
  - the pill reads "On this Mac" or "On this computer"; after `state.settings` is given
    `decider: 'llm'` and `allow_cloud: true` from the console and Settings is opened and closed, it
    reads "☁ Cloud refine on";
  - Tab moves through the bar from left to right; Esc goes up one level from each screen.
- `PYTHONPATH=src python tests/run_all.py` and `PYTHONPATH=src .venv/bin/python tests/run_all.py` are
  green and the tests stay pytest-collectable. Touch nothing under `src/` or `tests/` while a suite
  runs.
- `autoedit run ./test-corpus ./out --backend stub` completes with sidecars and a manifest.
- `python scripts/check_public_repo.py` passes. `APP_GUIDE.md` and `CHANGELOG.md` say what changed.
- No git writes: the owner gets a commit block.

## Comments

Done 2026-12-10. Built by a Builder; both suites and the stub batch pass. The in-app walk found the Folder/Photo switch squeezed into the next button at 375 px; fixed with flex: none, and nothing overlaps or overflows now. Builder's choices: narrow screens show glyphs with accessible names, Automatic's title reads "Automatic edit", and narrow back from Folder goes to AutoEdit. A Checker reviews it with 01 and 02.
