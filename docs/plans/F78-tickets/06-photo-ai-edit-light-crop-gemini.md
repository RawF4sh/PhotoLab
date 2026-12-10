# 06. Photo: the AI Edit, Light, Crop and Ask Gemini panels

Status: done
Blocked by: 05
Spec: [F78](../F78-darkroom-workspace.md), screen 3; Explainability (the first two points); What does
not change (cloud consent)
Who: Builder (Sonnet, medium)
Rests on: decision 15 (a typed change shows its facts and can be removed), decision 4 (two crops),
decision 8 (the "ask again" note)

## Goal

Ticket 04 put today's controls under the right tools. This ticket gives four inspectors the shape
drawn: sections with a small heading, no nested "details" boxes, facts where they belong. No request
changes.

## Files

- `src/autoedit/web/static/app/photo.js` (`editPanel`, `drawChips`, `paintHow`, `manualControls`),
  `photo_tools.js` (`framingPanel`, `assistPanel`), `edit_steps.js` (the heading), `editor.css`
- `tests/js/guided_photo.cjs` and `tests/js/edit_step_selection.cjs` where labels or the stand-in DOM
  are touched
- `APP_GUIDE.md`, `CHANGELOG.md`

## What to build

**AI Edit**, top to bottom:

1. Style (Simple, Auto, saved Styles), then the Strength slider. Its label follows the style: "Auto
   strength" under Auto or a saved Style (`likeAuto`), "Look strength" otherwise. "Use folder
   strength" stays.
2. Scene: the select with "Detect automatically", and the scene note.
3. Run AI Edit, while the edit is not showing.
4. Look: the select, which moves here from the Looks tool where ticket 04 put it (one select, one
   id), and "All looks…" which opens the Looks tool.
5. **Your changes**, one heading for both lists:
   - typed sentences and marks (`drawChips`). Under each sentence show what it became, from the
     answer's `walkthrough` entries whose `sources` hold that sentence: the control and value, what
     was found, the parts, and anything held back. These are the lines `paintHow` builds today; move
     them into one small function and use it in both places. A sentence whose target was not found
     reads "not found · not applied". Each entry keeps its remove button and nothing more (decision
     15);
   - recipe and suggested entries (`changesPanel` in `edit_steps.js`), which keep their switch, Amount,
     Remove, missing-object line and limits line. Its own "Changes" heading goes;
   - the lines for things not understood or not looked for (`u.probs`);
   - when the list is empty: "Type a sentence under the photo to add one. One sentence, one bounded
     change: at most 0.75 stop on one thing."
6. Copy to similar…, and "Save as recipe…" (it opens Recipes, as the Recipes button does today).
7. The share check, the rating buttons (until ticket 08 moves them), the saved note, "Open the saved
   copy", the browser-copy row and the Fine-tune notice.

**Light**: "Whole photo" with the seven sliders (a zero still reads "Auto" or "No added change"); then
"What AutoEdit set", a read-only list of `result.adjustments` with `target === 'global'` from the
current answer, each with the slider's name and `fmtVal`; then Pick something grey with its chip,
the copied chip, and Reset photo.

**Crop**: the Crop & straighten controls without their "details" box: Aspect, Draw crop on photo,
"Edges, in percent of the frame", Angle, Preview framing, Reset framing. Two lines that stay visible:
"Rotation trims the edges that have no picture. It does not fill them in." and "Fine-tune has its own
crop, for that stage only."

**Ask Gemini**: the panel without its "details" box, under a heading with the cloud. Keep every
control: Photographic brief, Your direction, the session key, the consent tick, the suggestions with
their tick boxes, Apply selected, Dismiss, and the "photo changed, ask again" note. Changes:

- the lines from the spec's "What does not change", as facts: what is sent (a stripped preview of at
  most 512 pixels and numbers about the edit), what is never sent (full-resolution photos, paths,
  project data, the photo's metadata), and that a failure leaves the edit as it is;
- the tick reads "Send a small preview and editing measurements to Gemini when I ask, for this
  session";
- the button reads "Ask for suggestions", keeps the class `line` (it never wears the accent), and is
  disabled until the tick is on and there is a key (typed, or `has_server_key`). Today it is enabled
  and refuses at the click.

Sentences that only explain a control take the class `hint` (ticket 02).

## Left out

- A switch and an Amount on a typed sentence: they do not exist today and would be a new editing
  capability (decision 15). Recipe and suggested entries keep theirs.
- Rows for slider changes in Your changes: the sliders show them, in amber, in Light and Regions.
- The Looks tool's inside: ticket 10. Regions: ticket 07.

## Done when

- With a photo's edit showing, `document.querySelectorAll('#editor-panel-ai details, #editor-panel-light
  details, #editor-panel-crop details, #editor-panel-gemini details').length` is 0.
- In the app (launch config `review-verify`, stub finder, a scratch copy of `test-corpus` opened from
  the console, never a button that opens a file dialog), at 1440 × 900 and 375 px wide, dark and light:
  - a typed "brighten the sky a little" shows the control and value it became and what was found; a
    sentence about something the photo does not hold reads "not found · not applied", and Masks shows
    no region for it; removing an entry restores the picture;
  - Light lists what AutoEdit set, and a moved slider is amber; Reset photo and Undo restore it;
  - Crop: an aspect, an angle and Draw crop on photo work as before, and the arrow keys still move
    the crop;
  - Ask Gemini: the button is disabled until the tick is on and some text is in the key field, and it
    is never amber. Do not press it: it would call the network.
- `PYTHONPATH=src python tests/run_all.py` and `PYTHONPATH=src .venv/bin/python tests/run_all.py` are
  green and the tests stay pytest-collectable. Touch nothing under `src/` or `tests/` while a suite
  runs.
- `autoedit run ./test-corpus ./out --backend stub` completes with sidecars and a manifest.
- `python scripts/check_public_repo.py` passes. `APP_GUIDE.md` and `CHANGELOG.md` say what changed.
- No git writes: the owner gets a commit block.

## Comments

Done 2026-12-10. Built by a Builder; both suites and the stub batch pass. In the app a change for a missing object reads "not found · not applied", and Ask for suggestions stays disabled and neutral until the tick and a key. The ticket's source for Light's values was wrong (result.adjustments holds only the user's changes); the panel lists result.global_settings and says when those include the user's own.
