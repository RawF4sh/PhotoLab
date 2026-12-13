# F83. Direct canvas editing

Status: built and checked locally on 2026-12-13. Size M. Builds on [Artwork](F81-artwork.md).

## Job and directions

Position an overlay precisely without moving between inspector fields. A separate modal would
obscure the photo. Permanent handles could cover small text, especially on a phone. Instead,
offer a temporary transform tool with corner handles and rotation. Enter applies, Escape cancels
and the existing fields remain available for exact numbers. Sample the visible composite with
an eyedropper and let the user select the top visible pixel layer with a modified click.

## Decisions taken without the owner

Keep the aspect ratio and use the layer's own anchor. Preview the entire transform before
adding one undo step. Sample the local display preview, excluding selection outlines. Keyboard
commands apply only in Artwork and have visible controls or ordinary layer-list equivalents.

Use the foreground and background colour pair for new strokes and titles. Keep zoom and colour
choices in the session. Reserve D and X for the pair in Artwork.

## Result

A live browser test resized type to 125% and cancelled it, rotated to −9°, undid and redid
the change, sampled a colour, picked a paint stroke through another layer, saved and reopened.
The colour and angle survived. The window, header and dock fit at 320, 375, 719, 720, 900 and
1200 pixels. The same keyboard controls remain scoped to Artwork. Some browser and operating
system shortcuts have priority, so the corresponding actions are also buttons.
