# F80. Photo workspace and AI editing

Status: proposed on 2026-12-13. Layout approval pending. Size L. See the [feature plan](../FEATURE_PLAN.md),
[Safelight](F78-darkroom-workspace.md) and [Photo shortcuts](F79-photo-shortcuts.md).

## Job

Open a folder, run a local edit on one frame, correct a selection, compare, save work, then export.
A person moving from a desktop photo editor should be able to do this without hunting through panels.
Keep Projects, Folder, existing deep links, companion JPEGs and batch recovery intact.

## Three layouts considered

| Direction | Strongest job | Cost |
|---|---|---|
| Studio, with tools on the left and docked panels on the right | Work for a long time on a photograph, with fast switching between global and region adjustments | The dock takes width. At a small size the panels need a drawer. |
| Compare, with a draggable split and no dock | Decide whether the AI edit helped, especially on night frames | Adjustments are hidden, so it should remember where to return. |
| Focus, with the photograph filling the window | Check framing, texture and edge artefacts | The current selection and the next action are harder to discover. |

Recommend Studio for Photo, with temporary Compare and Focus views. Keep the graphite surround,
light theme, Instrument Sans, Geist Mono and F78's amber for the user's changes. Keep real controls
for the cloud status and consent, a visible route back to Folder, and full keyboard access. The design
study outside the tree shows a recorded local edit. Its adjustment readouts and crop guide only
illustrate the placement of controls.

## Order of work after approval

1. **Keep the current editor live inside the proposed layout.** In the app's main.js, photo.js,
   editor_sidebar.js and editor.css, retain one mounted instance of the photo frame and each tool.
   Put file actions and the privacy indicator above it, select/crop/brush/hand/zoom on the rail,
   options for the active tool beside the view controls, and the selected region's properties in
   the dock. Keep AI Edit, Looks, Light, Explain, Say, Ask Gemini, Fine-tune, Full resolution and
   the filmstrip reachable. Changing the layout alone must request zero renders and save no edit.
2. **Show exactly what ran.** In photo.js and photo_tools.js, bind the proposed stack to the
   current preview, mask thumbnails, coverage, selected object, recorded adjustments, and project
   history. Keep the original locked. Back the whole-edit comparison with the current original
   view. A mask row selects the existing region controls. Show what was missed, where the source
   is uncropped and when the result still needs review. Derive the histogram from the displayed
   preview locally and identify its resolution. Never imply that an arbitrary layer can be moved,
   blended or muted until export supports that operation too.
3. **Keep the same working context.** Use the current split and zoom logic in photo.js. Switching
   views and returning restores the selected tool, panel scroll, crop, zoom and visible point.
   Support a visible exit and Escape. Keep Tab navigation available from controls. The shortcut
   preset and the action list should share one command map, with conflict detection and a reset
   for any later custom bindings. Leave reserved OS shortcuts and the embedded editor alone.
4. **Verify the file on disk.** In project.js, editor_manual.js and the current export sheet, keep
   save, export and AI preview distinct. Reopen an edited project with strokes and compare source
   coordinates, rendered pixels, sidecar operations and history. A change during export leaves
   the previous file accessible and marked changed. Keep F58's Photo-only export for Fine-tune.
5. **Decide separately on deeper editing tools.** LightCraft owns its embedded controls and its
   keyboard focus. Replacing it, full-resolution retouching in Photo, arbitrary image and text
   layers, blending, and editable PSD interchange each require separate file and rendering
   contracts. Define how undo, project migration, full-size export and batch editing would work
   before offering the corresponding commands.

## States and checks

- On original-only arrival, keep the picture and Run AI Edit visible. With cloud refine enabled,
  opening, comparing, changing views and saving a project must send no image. A missing model
  offers setup. A failed render keeps the last usable view and a retry. Never fabricate masks.
- With quick and detailed previews arriving out of order, the latest photo owns the pixels,
  mask, controls, Explain and histogram. A selected area stays in sight as detail loads.
- On a narrow window move the tools below the canvas and the inspector into a closable drawer.
  Restore focus to the opening control. Test 375, 900, 1280 and 1440 pixel widths, both themes,
  text zoom, reduced motion, keyboard only, macOS desktop and browser. Check a portrait frame
  and a RAW with its camera JPEG as well as a landscape.
- Extend the router, Photo, manual editor, export and folder tests. Run both Python suites,
  the JavaScript tests, offline stub batch, wheel asset check and live SAM 3 walk. Compare an
  unmodified export before and after at the byte level. Preserve the existing engine, safety
  rules, thresholds and defaults.

## Work independent of layout approval

- **Release.** Verify the local export-reload fix and F79 on the branch, then recheck CI on the
  pushed revision. Rehearse the release on clean systems. [F69](F69-installers.md) records the
  remaining installer and signing decisions. Publishing belongs to the owner.
- **Recognition and accuracy.** Preserve the actual found regions and give users an easy way to
  correct them. Check the reveal evaluation tool before asking for labels. Its seven unmeasured
  kinds still need owner-confirmed examples. A correctly displayed mask can be a false positive.
- **Photo quality.** Keep Simple as the default. Night treatment needs the F71 choices and blind
  review. Auto needs independent scene data and release results. Genre packs need representative
  originals. Personal style needs original and finished pairs. Keep the highlight, noise, black
  point and RAW choices with the photographer.
