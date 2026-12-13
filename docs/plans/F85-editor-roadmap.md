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
and effects become pixels in PSD. Keep loose layers in a separate folder when importing
a parent with child folders. This reader handles a subset of 8-bit RGB PSD.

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
- Open checks include calibrated noise and boundary evidence, owner preferences and blind
  votes, real stylus and assistive technology checks, maximum-size memory measurements,
  third-party PSD compatibility and platform installers. Existing default settings, reveal
  thresholds and the F71 decision remain unchanged.
