# 10. Photo: Looks, with the tabs Looks, Styles and Recipes

Status: done
Blocked by: 09
Spec: [F78](../F78-darkroom-workspace.md), Information architecture › Looks; screen 5
Who: Builder (Sonnet, medium)
Rests on: decision 5 (saving a Style stays in Tools › Your style), decision 8 (a mood field and
palettes in the Looks tab), decision 20 (what is left out for lack of data)

## Goal

The Looks tool keeps three different things apart, each in its own tab: Looks (a finishing treatment
over the edit), Styles (how AutoEdit decides each edit) and Recipes (the user's saved settings). All
of it exists today in sheets, in Tools and in Settings; this ticket gives it one place in Photo and
removes nothing from the old places except the "Choose a look" sheet.

## Files

- `src/autoedit/web/static/app/photo.js` (the `looks` section, `chooseLooks`, `referencePanel`,
  `syncEditControls`), `presets.js` (split the builder from the sheet), `settings.js` (export `row`),
  `tools.js` (export `looksNode`), `editor.css`
- script tests that load `presets.js`, `settings.js` or `tools.js` for real, where a new export or
  call needs their stand-ins extended
- `APP_GUIDE.md`, `CHANGELOG.md`

## What to build

**The tabs.** In the `looks` section a `role="tablist"` with three `role="tab"` buttons
(`aria-selected`, arrow keys move between them) and three `role="tabpanel"` bodies. A tab's body is
built the first time it is shown.

**Looks tab.**

- The gallery: the six-per-page pictures of the "Choose a look" sheet, drawn here (`chooseLooks`
  writes into the tab; "Previous looks", "More looks" and its status line stay). The current look is
  pressed. A click applies the look to this photo with `updatePhoto`, the stage shows it full size,
  and Undo takes it back. The sheet and the "Compare looks…" button go.
- "Surprise me": fills the same grid with six looks from `/variants` with `surprise: true` for this
  photo, and shows the seed line Folder's Surprise me shows.
- "Use for all N photos in <folder>": writes the look to `state.look` and calls
  `folderSettingsChanged()`.
- "For every photo in this folder": the Settings rows `prompt` (the mood, labelled "Intent"),
  `palette`, `palette_strength`, `grain`, `grain_size`, `lut` and `lut_amount`, built by Settings'
  own `row`. Export `row` from `settings.js` with an id prefix that it passes on to `control`,
  because the same row can be open in the Settings sheet at the same time. The rows write the
  folder's settings as they do in the sheet. A `change` on this group runs the check `me.sheetClose`
  runs, so the preview follows.
- "Look files": `looksNode()` from `tools.js` as it is (the list with Export, LUT, Card and Delete,
  Import a look, Save a new look). Tools › Looks keeps its entry.

**Styles tab.**

- The styles `/local-styles` lists (Simple, Auto, saved Styles) as a group of buttons with the
  current one pressed. A click sets AI Edit's Style control and calls `applyStyle`.
- A second Strength slider bound to the same value as AI Edit's, with the same label rule and its own
  element id.
- Match a reference: `referencePanel()` moves here whole (Choose reference…, Remove, the strength).
- "Your style": the saved Styles by name, and "Save a Style from your finished photos in Tools › Your
  style" with a button that opens Tools (decision 5).

**Recipes tab.** In `presets.js` split `openPhotoPresets(options)` into the function that builds the
content and the sheet around it; the sheet keeps working for Folder. The tab embeds the content for
this photo: the recipe cards (Apply to this photo, Edit name or conditions, Export, Delete), "Save a
recipe" with its conditions, and "Import recipe". AI Edit's "Save as recipe…" and the old "Recipes"
button open this tab. Under the cards one line with a button: "Recipe order and Plan a mixed folder
are in Folder." (`go('folder')`).

Sentences that only explain a control take the class `hint`.

## Left out

- A comparison with Natural at stage size, and a recipe test's value on this photo: nothing produces
  them today (decision 20). Before / after compares a look with the original.
- "N of 12 finished" for Your style: no route counts finished photos (decision 20). Tools › Your
  style says what it needs.
- The form that saves a Style: it stays in Tools › Your style (decision 5).
- Folder's look, Surprise me and Recipes: ticket 12.

## Done when

- `grep -rn "Choose a look\|Compare looks" src/autoedit/web/static/app/` finds nothing, and
  `openPhotoPresets` still opens the sheet from Folder.
- In the app (launch config `review-verify`, stub finder, a scratch copy of `test-corpus` opened from
  the console, never a button that opens a file dialog), at 1440 × 900 and 375 px wide, dark and light:
  - Looks: six looks render on the photo, a click changes the stage and Undo reverts it; Surprise me
    renders six and shows its seed; a grain value changes the preview without a reload, and the same
    value shows in Settings › Look (do not press the LUT row's Choose…: it opens a file dialog);
  - Styles: choosing Auto changes AI Edit's Style control and the preview; the two Strength sliders
    move together; the reference controls show (do not press Choose reference…: it opens a file
    dialog);
  - Recipes: Save current settings adds a card; Apply to this photo adds entries to Your changes;
    Delete asks to confirm (do not press Import recipe: it opens a file dialog);
  - with Settings open over Photo no two elements share an id
    (`new Set([...document.querySelectorAll('[id]')].map(e => e.id)).size` equals the count);
  - the tabs work with the arrow keys, and nothing overflows at 375 px.
- `PYTHONPATH=src python tests/run_all.py` and `PYTHONPATH=src .venv/bin/python tests/run_all.py` are
  green and the tests stay pytest-collectable. Touch nothing under `src/` or `tests/` while a suite
  runs.
- `autoedit run ./test-corpus ./out --backend stub` completes with sidecars and a manifest.
- `python scripts/check_public_repo.py` passes. `APP_GUIDE.md` and `CHANGELOG.md` say what changed.
- No git writes: the owner gets a commit block.

## Comments

Done 2026-12-10. Built by a Builder; both suites and the stub batch pass. In the app the Looks, Styles and Recipes tabs render with no console errors. Builder's choices: gallery pictures re-render on return to the Looks tab rather than live, the LUT row's Choose fires a preview, folder rows redraw after a sheet closes, Match a reference starts open, and the Recipes line's button reads Go to Folder.

Review 2026-12-10 (Checker), fixed the same day: Previous looks after Surprise me asked for page -1; Surprise me could offer the current look; the gallery went stale after a folder row changed; Style buttons could lose focus; three small labels.
