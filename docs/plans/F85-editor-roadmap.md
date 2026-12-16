# F85–F130. Precision editing

Start from F84. Keep original files and detector results independent of user selections.
Record milestones here and add details with each implementation. Each feature's acceptance
test is the observable interaction or file result described in its row.

## Design

The existing Studio has a useful tool rail and a dense inspector. The mobile Artwork panel
leaves few controls beside the image. Three options for precise selections were considered.

| Approach | Advantage | Limitation |
|---|---|---|
| Expand every detected region into individual rows | Immediate discovery | Unbounded lists on group photos and unnecessary detection cost |
| Add a separate catalogue of masks | Easy management | Loses the visual context and makes edge work harder |
| Open a focused editor from Regions, with the image and its controls together | Space for drawing, candidates and local adjustments | Needs explicit Apply and Cancel |

Use the third. Keep the photograph central. Put mask operations above the source, object
candidates, refinement and light controls beside it, below on narrow screens. Use the existing
Safelight palette and typography. Give pointer tools keyboard alternatives. Show empty,
rejected, pending, failed and stale states. A missed search never supplies a guessed mask.

## Decisions taken without the owner

- F85–90. Keep ordinary detections combined. Request individual masks only on demand. Store
  each saved selection as an immutable source-bound local mask with editable edge parameters.
  Copying a mask shares its unchanged pixels. Editing makes a new asset. Newer masks with
  active adjustments take priority where they overlap. Never change reveal checks.
- F91–97. Keep Photo and Artwork distinct in a shared shell. A revised background requires
  a comparison and explicit confirmation. Preserve the existing export-based route.
- F98–107. Preserve editable assets in AutoEdit and describe the supported PSD subset.
- F108–115. Keep suggestions reviewable and offline. Owner examples, votes, and threshold and
  default changes stay with the owner.
- F116–123. Keep culling and delivery separate from training labels and cloud permissions.
- F124–130. Keep recovery local. Check shipped assets, both Python environments, all JS tests
  and the licensed stub run. Test with cached SAM 3 in the app, package separately and check
  the native runtimes on their own platforms before claiming release readiness.

## Delivery and acceptance

| ID | Feature | Verification |
|---|---|---|
| 85 | Individual objects | Pick a single detected person. Leave the combined detection intact. |
| 86 | Saved masks | Rename, switch off, invert, duplicate and undo independently after reopening. |
| 87 | Refine edge | Expand, contract, smooth and feather with the same mask in preview and export. |
| 88 | Drawing tools | Rectangle, ellipse, polygon and freehand outlines follow source coordinates. |
| 89 | Combinations | Add, subtract and intersect without mutating the source mask. |
| 90 | Selection quality | Show match, area, rejected results, overlap and uncertain edges. |
| 91 | Shared workspace | Switch modes without losing the current photo, view or edits. |
| 92 | Background update | Preview both backgrounds, cancel or confirm and restore an earlier revision. |
| 93 | Panels | Resize, collapse, rearrange and restore the inspector. |
| 94 | Layouts | Switch Photography, Compositing and Minimal views without changing pixels. |
| 95 | Command palette | Find available commands by keyboard and invoke the same handlers as the toolbar. |
| 96 | Shortcuts | Validate conflicts before importing a mapping. Export and reset. |
| 97 | Navigator | Drag the viewport at zoom and keep its position on preview replacement. |
| 98 | Layer masks | Hide and restore artwork without erasing it. |
| 99 | Clipping | Limit a layer to the layer beneath and release it. |
| 100 | Placed originals | Rescale repeatedly without accumulating quality loss. |
| 101 | Brushes | Save presets and replay pressure, flow, spacing, opacity and hardness. |
| 102 | Effects | Toggle shadows, outlines, inner shadows and overlays. |
| 103 | Shapes and alignment | Snap shapes, lines and layers to guides. |
| 104 | Type | Preserve multiline formatting, spacing and bounds. |
| 105 | Transforms | Preview independent scales, flips and precise rotation. |
| 106 | Stack | Persist multi-selection actions, links, locks, labels and nested folders. |
| 107 | PSD | Read back the supported relationships and warn about rasterisation. |
| 108 | Edit suggestions | Accept individual proposals and undo them independently. |
| 109 | Locks | Hold chosen controls across an automatic rerun. |
| 110 | Reference analysis | Explain measured colour, brightness, warmth and contrast differences. |
| 111 | Instructions | Apply and explain multiple targeted changes. |
| 112 | Consistency | Flag outliers among neighbouring frames for review. |
| 113 | Inspection | Show measured clipping, noise, colour and boundary warnings. |
| 114 | Personal preferences | Use explicitly approved examples only. |
| 115 | Night workflow | Compare opt-in edits on blind examples, wait for owner votes. |
| 116 | Culling | Save stars, labels and picks, including keyboard actions. |
| 117 | Stacks | Group visually similar frames without removing originals. |
| 118 | Compare | Pan and zoom two photos together. |
| 119 | Sync | Copy selected adjustments and find fresh targets on recipients. |
| 120 | Preflight | Check destinations, size estimates and conflicts before the batch. |
| 121 | Job history | Read counts after restart, request folder access again. |
| 122 | Collections | Reopen saved filters using current metadata. |
| 123 | Delivery | Export multiple variants and distinguish failures. |
| 124 | Versions | Create, compare and restore named versions. |
| 125 | Recovery | Restore interrupted work without overwriting a committed save. |
| 126 | Preview speed | Ignore stale results and avoid unnecessary renders. |
| 127 | Large documents | Limit resident buffers and verify tiled output. |
| 128 | Accessibility | Exercise keyboard, focus, accessible names and scaling. |
| 129 | Error recovery | Retry a failed action without discarding work. |
| 130 | Platform checks | Verify packaged artifacts and native desktop workflows. |

## Local build · 2026-12-13

### Photo workflow

- From **Regions → Select and mask**, find a named object and choose its number. The
  ordinary Regions result stays combined. The simple finder only returns combined areas.
  Work on the uncropped source. Arrow keys move the cursor, Shift takes a larger step,
  Space marks a point and Enter closes a polygon. Inspect the mask alone or as an outline.
- **New** makes a separate selection. Choose a saved mask or an object to replace, add,
  subtract or intersect coverage. The other mask's edge controls are applied to the copy.
  **Apply masks** writes one undoable photo change. Cancel leaves the project unchanged.
- Masks with active adjustments compete for the same pixels. A newer mask has first claim,
  then the named regions can use remaining coverage. The baseline determines any banding
  remediation. A separate regional render preserves the baseline outside the selection
  before later whole-frame finishing. This costs another render for active masks. Edge
  percentage describes the fraction of selected pixels along the boundary. It cannot
  establish the probability of a correct selection.
- Press **Cmd/Ctrl K** to search available Photo commands. In **Layout**, set the properties
  and edit-stack order, width and visibility. **? → Photoshop-style** exposes import,
  export and reset for the nine tool letters. Other keyboard commands remain fixed.
- Open **Review and versions** to compare source measurements, hold global controls,
  inspect or accept a local suggestion, preview instructions, or save and restore a
  Guided version. Fine-tune data stays with its own editor. Only explicitly approved
  global values enter the example list. Blind night comparisons never save a vote.

### Artwork workflow

Use **Artwork** to render a local background. On a later edit, compare the saved and
current backgrounds before accepting a change. New revisions keep layer coordinates.
Review placement when the crop changes. Restoring an accepted background reopens the
layers saved with it. Photo and Artwork keep separate undo stacks.

Save the editable document locally before exporting. PNG flattens the document. PSD
preserves separate pixel layers, supported blend modes, clipping, visibility and up to
two levels of pass-through folders. Type, masks, brush strokes, shapes, placed images
and effects become pixels in PSD. When a parent mixes pixel layers with child folders,
the importer wraps each run of adjacent loose layers in a visible pass-through folder.
This preserves stacking order. This reader handles a subset of 8-bit RGB PSD.

### Folder workflow

**Organize…** opens rating, collections, side-by-side comparison, stacking, adjustment
sync, preflight, delivery and job history. Stacks use colour samples. Neighbour changes
use brightness and warmth. Review both before syncing. Named adjustments are checked on
each recipient. Hand-drawn pixels and instance masks stay with their own source.

Choose formats and check the destination. Estimates use compressed source sizes and the
number of sets. The default-name check can flag existing exports. Each delivery creates a
separate folder and each failed variant has its own retry. A batch receipt retains counts
and status locally. Reopen the folder after restart to see its history.

### Storage and checks

- The local profile holds the project, immutable mask assets, artwork backgrounds, drafts
  and the latest 50 receipts per folder. Back up the profile with the source files. Replacing
  or moving a source can invalidate its mask references. Background revisions and mask
  assets take disk space and have no automatic cleanup in this build.
- The browser stores layout, brush presets, examples, stacks and collections. There are
  limits of 12 masks and 20 Guided versions per photo, 8 MiB per project and 24 layers
  and 64 MiB per artwork document. A valid pending project write can be recovered from
  **Check interrupted save**. Changes still in memory when a process exits can be lost.
- Regression tests live in `tests/test_selections.py`, `tests/test_library.py`,
  `tests/test_artwork.py`, `tests/test_precision_client.py`, `tests/js/precision.cjs`
  and `tests/js/artwork.cjs`. They use generated fixtures. Local app tests used approved
  copies outside the repository. SAM 3 used cached weights for individual people.
- Open checks include independent noise and boundary calibration, owner preferences and
  blind votes, physical pen input, spoken navigation and installation of the latest builds.
  Existing default settings, reveal thresholds and the F71 decision remain unchanged.

## Result of the follow-up checks · 2026-12-13

The second pass started at `490d618`. The shortcut tables and menu locations are in
[the app guide](../../APP_GUIDE.md). No new model, vote or default edit is required.

- **Selection and inspection (F90, F110, F113)**. Edge check compares brightness steps
  across the half-coverage contour with the median neighbouring step on the source
  preview. The overlay is thickened only after counting. Cancel and mode changes do
  not alter stored masks. The noise estimate uses native 16 × 16 patches. Rank unclipped
  patches by variation of their block means, then report the median diagonal Haar RMS
  over the quietest quarter. On JPEGs a median of individual coefficients often rounded
  to zero. Regression fixtures cover a ramp, known noise, texture and sparse quantised
  changes. These measurements describe the decoded image and cannot certify mask accuracy.
- **Workspace (F95–97, F128)**. The narrow Photo toolbar exposes More. Measured the
  toolbar at 320, 360, 414 and 719 CSS pixels and tested the commands and mask tools by
  keyboard. Centred zoom survives a preview swap and returning from Focus. The mask
  editor has its own keyboard controls. Review wraps long fields on narrow screens.
- **Artwork (F99, F101, F107, F127)**. The last valid pressure is retained when a pen
  reports zero on release. A generated PSD with loose layers on either side of a child
  group kept the order on placement, save and reopen. macOS ImageIO and Pillow read the
  4288 × 2848 composite from a separate app export. Neither test checks another editor's
  reconstruction of all layers.
- **Memory (F127)**. A 10000 × 5000 RGB base and two full-frame RGBA layers, including
  a shifted clipped layer, produced the same 700000940 bytes by SHA-256 before and after
  the writer switched to 128-row bands. Largest write fell from 50000000 to 1280000
  bytes. Peak process memory fell from 1112 to 983 MiB. The write to a hashing sink took
  0.66 and 0.83 seconds in these individual runs. This measures the Python writer under
  concurrent test load. It excludes browser memory and disk latency.
- **Versions and recovery (F124–126, F129)**. A failed version write restores the list.
  The project queue checks for identical state after earlier writes settle so that an
  immediate restore is durable. A repeated Compare made zero additional preview requests.
  Only a matching edit can supply suggestions. Closing the sheet cancels pending previews.
  The desktop and browser tests ran with isolated profiles. Folder delivery retried one
  simulated failure and produced four files and four sidecars in five attempts.

## Artwork stress and accessibility checks · 2026-12-13

- **Finding a layer (F106, F128)**. A full stack showed only four children at once on
  the 320 px panel. A temporary result list keeps the underlying selection, checked
  layers and drag order intact while searching. Choosing a result expands its group.
  Escape returns to the canvas. Checked both keyboard and pointer selection in Chrome
  and used native macOS key events for Command F, typing, Down and Return. Switching
  macOS appearance in a background window left primary and selected button fills on
  the old theme while the text changed. Those controls now switch colours together.
  On a short 320 × 540 window, moving the inspector below the image increased the
  2:1 test canvas from 34 × 17 to 292 × 146. Also checked the 559 and 560 px layouts.
- **File limits (F127, F129)**. The existing 100 MP limits apply at two different times.
  Count each placed original for Save, including duplicates. For Export, measure each
  transformed layer's padded rectangle clipped to the canvas. Check hidden layers too.
  Three 50 MP placed copies used to leave a document that could not be saved. The third
  is now refused before changing history. Two saved successfully. A separate 175,595,136
  pixel export made zero PNG encodes and zero export requests. Resizing two layers and
  retrying produced a 10000 × 5000 PNG. Moving a linked member beyond the coordinate
  range now rejects the whole move and preserves relative positions.
- **Interchange (F107, F127)**. A generated RGB grid with 24 ellipse layers in four
  groups on a 10000 × 5000 background produced a byte-identical 417,010,916 byte PSD
  before and after the size checks. Pillow verified the 24 composite centres. ImageMagick
  read all 24 layer names, bounds and centre samples in order plus the background. A
  separate three-layer RLE PSD from ImageMagick was placed, saved and exported with an
  additional paint layer. The Photoshop check below used a separate small document.
  A large export may exceed the 192 MiB placement limit. Keep the editable document.
- **Memory (F127)**. During one grid run, roughly 200 ms samples of resident memory
  peaked at 2032 MiB for the Python server and 895 MiB summed across the Chrome process
  tree. Shared pages can count more than once. This includes opening the app and
  navigating the stack. Other documents and machines may have different peaks.
  Failed imports and discarded history no longer require keeping their decoded images.
- **Pen (F101)**. A simulated pen produced 18 samples, starting at 0.25 and ending at
  0.8. Undo, redo, save and reopen reproduced the same canvas hash. The test checks
  recorded dynamics and replay. Physical pressure response still needs a tablet.

The standard JS suite exercises the size and history boundaries without large allocations.
With Playwright and Chrome already installed, `node tests/browser/artwork.cjs` also runs
a rendered check with generated layers and intercepted local requests.

## Desktop verification · 2026-12-13

- **Photoshop 2025, version 26.2.0 (F107)**. AutoEdit wrote five synthetic 8-bit
  RGB pixel layers on a 600 × 360 canvas. Photoshop renamed the clipped Detail
  layer, made Hidden visible, saved a separate PSD and reopened it. Place, Save,
  reopen and Export copy in AutoEdit preserved both changes, the clip and the
  Cover → Swatches hierarchy. Each exported PNG matched all 216,000 RGB pixels in
  its respective PSD composite. This covers flat colours and normal blend mode.
  It does not establish compatibility with editable Photoshop type or smart objects.
- **macOS accessibility (F128)**. A fresh native profile exposed the Open buttons,
  shortcut preset, search field and Settings checkboxes. Searching for Export exposed
  the shortcut and action. Escape returned to Projects. Search now announces one
  result or a count. The canvas exposes the active layer or group and tool, and
  the stack keys update a status message. The focus outline clears the match count.
  VoiceOver reached Quickstart but did not stay on for a verified spoken walkthrough.
  Check spoken labels, focus after closing dialogs and layer status with a reader.
- **Hosted checks (F130)**. [CI](https://github.com/RawF4sh/PhotoLab/actions/runs/49173173951)
  passed on Windows, Ubuntu and macOS with Python 3.11–3.13 at `490d618`.
  [Installers](https://github.com/RawF4sh/PhotoLab/actions/runs/49173173966) ran the
  frozen programs before wrapping, including a native self-test, one- and two-worker
  stub runs and a SAM package readiness check. Those jobs built an EXE, AppImage
  and DMG. They did not run the products from the final packages.
- **New package check**. After wrapping, the workflow verifies the checksum and
  filename, then runs from a temporary Windows install, a copy from a read-only
  DMG or the AppImage runtime. The window must load and a new two-worker batch
  must produce matching sidecars and exports from the synthetic inputs. Windows
  uses only a disposable hosted runner and uninstalls in cleanup. On macOS, mount
  a separate copy because the builder can still hold the original disk. A local
  DMG rehearsal loaded code and assets from the current wheel with Python and
  dependencies supplied by the development environment. The window loaded and
  both exports passed. The frozen products need the next hosted run. Signing and
  first-run OS prompts remain separate release checks.
