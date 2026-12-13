# F79. Photo keyboard shortcuts

Status: landed in 7353630 on 2026-12-13. Size S. See [the feature plan](../FEATURE_PLAN.md).

## Goal

Let a photographer use familiar editing keys in Safelight today. The choice is independent of
the Photo layout. It belongs to this browser or desktop profile, outside the project, recipe and
render options. The default remains AutoEdit.

## Behaviour

- Settings and the question mark key open the same keyboard reference. The choice between
  AutoEdit and Photoshop-style updates the reference, the Photo hints and the behaviour together.
- In the new preset, Ctrl/Cmd+O opens a photo and Shift with it opens a folder. In Photo,
  Ctrl/Cmd+S saves the project, including a ready Fine-tune stage. Shift with it opens the export
  sheet. A save failure must never claim success. AutoEdit keeps its folder and direct export keys.
- In Photo, use Z to toggle preview zoom, Ctrl/Cmd+0 to fit, Ctrl/Cmd+1 for preview pixels, H for
  panning, and hold Space on the zoomed canvas to pan temporarily. Keep the current tool when
  releasing Space. Backslash switches between edited and original.
- After an edit starts, C draws a crop, W selects a region, Q toggles masks, B and E add to and
  subtract from a found selection, and brackets resize the brush within its existing limits.
  A user without a selection gets a clear next step. Undo, redo and M for oval marks remain.
- Preserve form editing, dialogs, keyboard navigation and the embedded editor's own input.
  No shortcut starts cloud editing. No new pixel operations, defaults or quality thresholds.
  Only tools AutoEdit implements get shortcuts.
- [F80](F80-photo-workspace.md) adds F to enter or leave Focus and Ctrl/Cmd+Shift+N to
  create an adjustment layer. Both have clickable controls for hosts that capture the keys.

## Studio extension

Search the reference and customize the nine single-letter tool actions. The tool rail hints,
shortcut reference and dispatch all use `letterTools` from studio.js. Assignments apply as a set
so two keys can be swapped. Invalid or conflicting choices leave the current map alone. M stays
reserved for Mark. Reset restores these tool letters only. A malformed stored map uses the
defaults. The optional preset adds X for switching the active brush and Ctrl/Cmd+D for clearing a
region selection while preserving adjustments. Modifier shortcuts and Fine-tune stay separate.

## Checks

Use the real router and Photo screen in tests/js/guided_photo.cjs plus the real tools and a
Fine-tune host double. Verify default and opt-in behaviour, typing and modal exclusions, profile
persistence, bounds, undo, save errors and no export on save. Walk a licensed working copy in the
running app with the offline finder. Inspect dark, light and narrow views. Run both Python suites,
the JavaScript tests and an isolated stub batch. Keep the larger workspace proposal separate.

## Result

- In Chrome with local SAM 3, Space-drag moved the zoomed view without painting. The project
  recorded one subtraction after E and a stroke, zero after Undo, then one again after Redo.
  A focused preview kept its centre when the detailed image replaced the quick one.
- In a separate project, Fine-tune contrast changed from 0 to +16. With focus back in Photo,
  Cmd+S saved the project. Reopening restored +16 with the same settings checksum. Cmd+Shift+S
  opened the export sheet. Neither action wrote an exported image.
- In the macOS desktop app, Z, W, E and C reached zoom, selection, subtraction and crop.
  The first attempt timed out while rendering. A fresh profile passed on retry. Windows
  and Linux desktop shortcuts still need native testing.
- Both Python runs passed. The system run skipped six optional checks, all of which ran in
  the virtual environment. All 12 JavaScript scripts passed. The four isolated stub exports
  matched the previous batch byte for byte. No default shortcut or image setting changed.
