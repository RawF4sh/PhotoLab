# F84. Artwork layer groups

Status: built and checked locally on 2026-12-13. Size M. Extends [Artwork](F81-artwork.md) and [canvas tools](F83-canvas-tools.md).

## Job and design

Move a title, subtitle and brushwork together. Preserve each layer, the order of overlapping
pixels and individual visibility settings. The exported photo at the bottom stays locked.

| Direction | Strength | Tradeoff |
|---|---|---|
| Separate group manager | Room for membership editing | Covers the canvas and duplicates layer controls |
| Colour tags on rows | Preserves a very short list | Does not support folding or explain how adjacent layers move |
| Folder rows inside Layers | Familiar hierarchy, eye and disclosure controls next to the work | Needs careful spacing in the narrow dock |

Use folder rows and indent their contents in the existing Layers dock. Select a range from
adjacent rows, name it in a small dialog and keep editing in the same workspace. Keep existing
undo, copy, move and delete controls. Show the group name, member count and ungroup command
in the inspector. Group visibility affects the preview and the exported image, while a child's
own switch stays independent. Support keyboard and pointer operation in both themes.

## Decisions taken without the owner

- Support one level of adjacent, pass-through groups. Grouping must preserve layer order.
  Keep the locked background outside groups. Unpacking a hidden group keeps its members hidden.
- Keep folding local to the workspace. Save names, order, membership and visibility in the local
  artwork document. Older ungrouped files keep their original format.
- Traverse the visible rows with Option/Alt and brackets. Keep reordering within the current
  parent. Shift moves to either end. Offer Ungroup in the toolbar for small screens.
- Reuse the existing Transform tool. Pivot around the visible group bounds, move hidden
  members too and limit the shared scale to the range all members support. Preview from the
  original positions until Apply, then save one change to history.
- Let users adjust membership without unpacking the entire group. Use a drop line for
  reordering and highlight a folder to receive an existing layer. Offer the same choice in
  the layer inspector for keyboard and touch use. Moving out of a hidden folder keeps the
  layer hidden. A folder disappears when its last member leaves.
- Use the section divider records from the [Adobe file format specification](https://www.adobe.com/devnet-apps/photoshop/fileformatashtml/)
  for 8-bit RGB PSD folders. Refuse nested or isolated groups when placing a file to avoid a
  different appearance. PNG includes only effectively visible pixels.

## Result

The PNG on the 4,288 × 2,848 test export was byte-identical before and after grouping two
titles. With two groups and a hidden layer, placing the PSD back into Artwork restored the
folders and generated a PNG byte-identical to the separate export. Pillow and macOS ImageIO
each read the same 12,212,224 pixels from the PNG, PSD composite and re-exported PNG.
Photoshop itself remains untested.

The running app handled drag and drop, the Group field, folding, independent visibility, group
duplication, reordering, deletion and undo. Cancelling an 80% resize left the original sizes
intact. Applying a 30° rotation and undoing it restored both anchors. A separate check tried
63,180 moves and drops on all 233 six-layer arrangements. No group split or lost a member
outside the requested move.

A macOS run showed a blank canvas. Withholding the first animation frame reproduced the
symptom. A timed redraw now covers a stalled frame and ignores late callbacks. Both the
browser and the desktop window displayed the photo and edits with frames withheld. A native
drag moved the two group members together and their positions survived save and reopen.
Checked light and dark screens including 320 and 375 px widths and phone landscape.

The project Python suite passed 1,606 tests. System Python passed 1,600 and skipped six
optional TIFF and HEIC checks. All 13 JavaScript test files passed. All four stub JPEGs
matched the previous batch byte for byte.
