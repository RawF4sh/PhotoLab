# 05. Photo: the Export… sheet

Status: done
Blocked by: 04
Spec: [F78](../F78-darkroom-workspace.md), Information architecture (the top bar); appendix › Export
and sharing
Who: Builder (Sonnet, medium)
Rests on: decision 8 (Export… shows the format and the Fine-tune note)

## Goal

Export… opens a small sheet that says what will be exported, as what and where, in place of exporting
at once. Nothing about how a photo is exported changes.

## Files

- `src/autoedit/web/static/app/photo.js` (the Export… button of the bar)
- `tests/js/guided_photo.cjs`
- `APP_GUIDE.md` (Photo), `CHANGELOG.md`

## What to build

The bar's Export… opens `openSheet('Export this photo', …)` with:

- what is exported: "AutoEdit's edit with your changes", plus "and the Fine-tune stage" when the photo
  has one; or, with neither, "Nothing to export yet. Run AI Edit or open Fine-tune first." and no
  button;
- "Export as": a select with the same choices and value as Folder's (`state.exportPreset`, from the
  schema; hidden until the schema lists choices; its own element id). Show it only where the export
  reads it: check whether the Fine-tune export does, and leave it out there if not;
- a line that format, size and metadata are in Settings › Output, with a link that opens Settings;
- where it goes: "AutoEdit Exports in this folder", and "Show export" when one exists;
- whether the export is current: "Export is current", "Changed since the last export" or "Not
  exported yet" (from `file.exported` and `file.dirty`);
- for a photo with Fine-tune work: "This photo has Fine-tune work, so it exports from here and not in
  a folder run.";
- a primary "Export" that calls `u.exportCurrent()` and closes the sheet when it succeeds.

Ctrl/Cmd+S still exports at once, without the sheet.

## Left out

- A per-photo export choice: the value is the folder's, as today.
- A destination picker: exports go to AutoEdit Exports, as today.
- What a preview and an export may use (cloud refine, the sentence reader): ticket 16.

## Done when

- `tests/js/guided_photo.cjs` asserts, on both routes: Export… opens the sheet and sends nothing; the
  sheet's Export sends what the button sent before this ticket; Ctrl/Cmd+S sends it without the
  sheet; a photo with nothing to export gets the sentence and no button.
- In the app (launch config `review-verify`, stub finder, a scratch copy of `test-corpus` opened from
  the console, never a button that opens a file dialog), at 1440 × 900 and 375 px wide, dark and light:
  - Export… on a fresh photo says there is nothing to export; after Run AI Edit it exports, the sheet
    closes, and reopening it says "Export is current"; a slider change makes it "Changed since the
    last export"; Ctrl/Cmd+S exports without the sheet;
  - the sheet closes with Esc, Tab stays inside it, and it fits at 375 px.
- `PYTHONPATH=src python tests/run_all.py` and `PYTHONPATH=src .venv/bin/python tests/run_all.py` are
  green and the tests stay pytest-collectable. Touch nothing under `src/` or `tests/` while a suite
  runs.
- `autoedit run ./test-corpus ./out --backend stub` completes with sidecars and a manifest.
- `python scripts/check_public_repo.py` passes. `APP_GUIDE.md` and `CHANGELOG.md` say what changed.
- No git writes: the owner gets a commit block.

## Comments

Done 2026-12-10. Built by a Builder; both suites and the stub batch pass, and the sheet opens from the bar in the app. Builder's choices: Export as shows on both routes (the Fine-tune export reads the preset too), a photo developed only by hand says "The Fine-tune stage", a failed export keeps the sheet open with the error, and an export asked while LightCraft loads runs when it is ready.

Review 2026-12-10 (Checker), fixed the same day with tickets 06 and 07: the sheet closed before a Fine-tune export was written; \"What AutoEdit set\" claimed the user's grey pick, grain and LUT; the sheet's status ignored Export as; Ask Gemini's \"Sent\" line left out the direction, brief and object names; adjustments showed raw op names.
