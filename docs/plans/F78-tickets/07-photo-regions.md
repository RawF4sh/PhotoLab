# 07. Photo: Regions

Status: done
Blocked by: 06
Spec: [F78](../F78-darkroom-workspace.md), screen 4; What does not change (selection accuracy, missing
objects)
Who: Builder (Sonnet, medium)
Rests on: decision 8 (a note in Regions when SAM 3 is not set up)

## Goal

Regions shows what was found where it is: the selected region stays lit while the rest of the frame
dims, each found region has a pin on the photo and a row with its colour and coverage, and a name
that was not found is a row that says so. The selection itself, the brushes and their limits do not
change.

## Files

- `src/autoedit/web/static/app/photo_tools.js` (`objectPanel`, `paintObjectList`, `sync`,
  `decodeObjects`, the selection overlay), `photo.js` (the Regions section, the Masks state),
  `editor.css`
- script tests only where a stand-in for `./photo_tools.js` needs a new name
- `APP_GUIDE.md`, `CHANGELOG.md`

## What to build

**The panel** (the `isolate` section), without its "details" box:

1. "Find an object" and its field; "Choose in photo"; "Draw an oval selection" where it shows today.
2. The region list (`paintObjectList`): one row per found object with a dot in its region colour
   (`regionColors` from ticket 02), its name and its coverage in mono figures; the row is the
   button that selects it (`aria-pressed`). Then the names that were looked for and not found, as
   plain rows that read "<name> · not in this photo" (today a disabled button with a tooltip).
3. "Show all" (the same state as the stage's Masks button, owned by `photo.js`) and "Mask only".
4. The selected region: its name; "Brightness 0.54 → 0.61" from `result.region_stats` and
   `result.post_region_stats` of the current answer, by name; "What AutoEdit did here", the
   `result.adjustments` whose `target` is this region, each with the control's name and
   `valueText`; "Your change", the sentences of the answer's `walkthrough` whose mask is this region
   (read only; they are removed in AI Edit); then the seven region sliders and "Reset this object".
5. "Add to selection", "Subtract", Brush size, "Done selecting", and one line that stays visible:
   "Brushes correct the selection on the uncropped frame. A found region is never widened by
   guesswork."
6. Where the stub note shows today ("These are approximate demo regions. …"), add a button "Set up
   object selection" that calls `openSettings('setup')`.

**On the photo.** One canvas beside the brush canvas, drawn from the masks `decodeObjects` already
keeps in `decoded` (no new request):

- with a region selected: a dim layer over the frame (`rgb(8 8 9 / .58)`) with the region cut out by
  its alpha, and a 1 px outline in its colour where the alpha crosses one half. The tinted
  `div.editor-selected-mask` goes;
- with Show all on: every found region's outline in its colour, over the tints ticket 02 colours.
  `photo.js` tells the tools when `v.masks` changes (one new method on the object `createPhotoTools`
  returns);
- pins: one button per found region at the centroid of its mask, placed through `style.left` and
  `style.top` in percent, a dot in the region's colour with the name beside it at 720 px and wider
  and the dot alone below that. Each pin has `aria-label` "Select <name>, <coverage> of the photo",
  `aria-pressed`, and `tabIndex` −1: the list is the keyboard path, the pins are for the pointer.
  Pins show while the tool is Regions and no brush or crop mode is on.

Guard every canvas call so the script tests' stand-in DOM, which has no canvas, still passes.

## Left out

- Any change to what is found, to coverage figures, to `hit`, to the brush limits (100 strokes per
  object, 256 in all, 32 objects, 8192 points) or to the seven sliders' ranges.
- A mask for a name that was not found. No pin, no outline, no tint is drawn for it.
- Marks: the oval tool stays under the photo, beside the sentence box.

## Done when

- `grep -rn "editor-selected-mask" src/autoedit/web/static/app/` finds nothing.
- In the app (launch config `review-verify`, stub finder, a scratch copy of `test-corpus` opened from
  the console, never a button that opens a file dialog), at 1440 × 900 and 375 px wide, dark and light:
  - the list shows each found region with a different colour dot and its coverage; selecting one from
    the list, from its pin or with "Choose in photo" dims the rest of the frame and outlines it in the
    same colour; no colour is amber;
  - Find an object with a name the photo does not hold adds the row "… · not in this photo", draws
    nothing on the photo, and offers "Draw an oval selection";
  - the selected region shows brightness before and after, what AutoEdit did there, and its seven
    sliders; a moved slider is amber and changes only that region; Reset this object restores it;
  - Add to selection and Subtract paint as before and Undo takes a stroke back;
  - with the stub finder the note about approximate regions shows with "Set up object selection";
  - a screen reader's name for a pin is "Select <name>, <coverage> of the photo" (read it from the
    accessibility tree); Tab walks the list, not the pins;
  - at 375 px the pins are dots and nothing overflows.
- `PYTHONPATH=src python tests/run_all.py` and `PYTHONPATH=src .venv/bin/python tests/run_all.py` are
  green and the tests stay pytest-collectable. Touch nothing under `src/` or `tests/` while a suite
  runs.
- `autoedit run ./test-corpus ./out --backend stub` completes with sidecars and a manifest.
- `python scripts/check_public_repo.py` passes. `APP_GUIDE.md` and `CHANGELOG.md` say what changed.
- No git writes: the owner gets a commit block.

## Comments

Done 2026-12-10. Built by a Builder; both suites and the stub batch pass. In the app (stub regions) rows show coverage, missing names read "not in this photo", pins sit on the regions and selecting one dims the rest. The ticket's source for "What AutoEdit did here" was wrong (result.adjustments holds only directed changes); it reads result.masks. Pins, dimming and outlines are drawn only on the uncropped picture, since masks use source coordinates.
