# F81. Artwork layers

Status: built and checked locally on 2026-12-13. Size L. Extends [Studio](F80-photo-workspace.md).

## Job

Finish an AI or Fine-tune export with titles, placed pixels and brush corrections. Preserve the
source, the rendered base and the ability to resume each step. Never submit artwork to inference.

## Three directions

| Direction | Strength | Cost |
|---|---|---|
| Mix graphic layers into the AI adjustment stack | One list | Moving a crop or re-running a batch silently changes the canvas behind the marks. |
| Put type and paint controls in Export | A short path for a signature | The sheet covers the photo and has too little space to position artwork. |
| Open a full-window workspace on the current export | Stable coordinates and an obvious return to Photo | The first visit needs a completed export. |

Use the third. Keep the photo large on the Studio surround, with a compact tool strip, a dock for
layer order and properties, and a persistent Save and Export area. Move the dock below the canvas
on narrow screens. Keep each action reachable without a shortcut. Make editing a title, moving
a selected layer and following the save status possible without leaving the canvas.

## Decisions taken without the owner

- Keep the exported photo locked. Save editable text, embedded images and paint separately.
  Bind reopening to the exact export bytes. A changed export must never silently inherit marks.
- Use the bundled fonts and browser canvas for both preview and export rasterisation. Use full
  output dimensions for copies, 8-bit sRGB for interchange and a separate raster layer per title
  in PSD. Preserve live text in the AutoEdit document.
- Keep the usual Photo shortcuts outside the workspace and reserve conventional graphic tool
  letters inside it. Respect typing and native undo in text fields.
- Cap the local document at 64 MB and the raster request at 96 MB. The PSD imports are limited to ordinary 8-bit RGB planes.

## Result

The local SAM 3 test used a 4288 × 2848 export. A six-layer PSD, its compatibility image
and a separately exported PNG were read independently. Placing the PSD in Artwork, exporting
again and comparing the decoded RGB values gave zero differences. The 32 MB draft cap blocked
this round trip. With the revised 64 MB cap the imported document saved and reopened.

On the Fine-tune path a format change during the first render kept Artwork closed. The second
render opened the new WebP and wrote a PNG. Desktop and browser checks covered saving, returning
to Photo and reopening. Both macOS ImageIO and Pillow decoded the PNG and the PSD
compatibility image to identical pixels on two files. Adobe Photoshop itself was not tested.
PSD placement supports raw and RLE 8-bit RGB pixel layers. Some third-party features require
rasterisation in the source editor before placement.
