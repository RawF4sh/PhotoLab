# 09. Photo: the Fine-tune bay

Status: done
Blocked by: 08
Spec: [F78](../F78-darkroom-workspace.md), LightCraft (Fine-tune)
Who: Builder (Sonnet, medium)
Rests on: decision 4 (name the second crop "crop in Fine-tune"), decision 8 (the first-use download
prompt), decision 20 (two 100% controls stay)

## Goal

LightCraft is shown as what it is: a separate editor in a bay with a dashed edge, one way out, and its
limits said while it opens. How it loads, saves, exports and undoes does not change.

## Files

- `src/autoedit/web/static/app/photo.js` (the Fine-tune part of `mount` and `selectSection`),
  `editor_manual.js` (the wording of its status line, and one callback), `editor.css`
- the host page inside the bay: `editor.html`, `editor_host.css`, `editor_assist.css`, and the words in
  `editor_host.js`
- `tests/js/editor_download.cjs`, `tests/js/editor_export.cjs`, `tests/js/guided_photo.cjs` where they
  read a changed word
- `APP_GUIDE.md`, `CHANGELOG.md`

## What to build

**The bay.** `u.native.frame` and `u.native.status` sit inside a `div` with a 1 px dashed `--line-2`
edge, 12 px in from the stage. Above the frame, in AutoEdit's own page: "LightCraft <version> · its
own editor, with its own panels and colours" (the version from `/editor/status`) and the one exit,
"Done, back to AutoEdit", which calls `selectSection('ai')` and so saves through `u.native.leave()`
as leaving does today. The rail stays usable; choosing another tool is the same exit.

**While it opens.** `editor_manual.js` already knows the two states: `display(false)` while LightCraft
loads or opens the photo, `display(true)` once the frame shows. `createManualPanel` takes one more
callback, `onDisplay(visible)`, called from `display`; Photo sets `data-bay="opening"` or
`data-bay="open"` on the workspace from it and removes the attribute when Fine-tune is left. While
the bay is opening:

- the inspector stays and shows "This photo's stages": Original, then AutoEdit when the photo has that
  stage, then Fine-tune ("saved" when the photo has Fine-tune work, "new" otherwise); "Opens in about
  9 to 12 seconds."; "AutoEdit's safety checks do not cover this stage."; and, when it applies, the
  line of ticket 04's rule C about what Fine-tune starts from, under the AutoEdit stage;
- the bay shows "Opening LightCraft…" (today "Opening manual controls…") with "While it opens":
  - "LightCraft keeps its own panels and colours. They cannot be restyled or closed."
  - "Its brushes and spot tools need a mouse or trackpad."
  - "Undo works across AutoEdit and Fine-tune."
  - "It has its own crop, the crop in Fine-tune. The Crop tool is separate."
  - "A photo with Fine-tune work exports only from Photo."
  - when `/editor/status` answers `ready: false`: "The first time, AutoEdit offers a verified
    download of the editor, about <download_mb> MB. After that it works offline." (without the size
    when the answer has none).

When the bay is open, the inspector and the Say bar step aside and the bay takes the work area. The
edit strip and the filmstrip stay. The frame also shows when the host page asks something (the
download, Try again, Recover): that is the open state too, and the question is the host page's own.

**The host page** keeps its own layout and stays dark in both themes. Its hard-coded colours take
Safelight's values (`#0E0F10`, `#131416`, `#202225`, `#25272B`, `#34373C`, `#EBEAE7`, `#B5B8BC`); its
focus ring takes `#D9A15B`; `button.ai-primary` in `editor_assist.css` becomes a neutral raised
button, since Gemini's button never wears an accent. Words: where the host page says "Photo editor"
or "photo editor" it says "Fine-tune" or "the Fine-tune editor" ("Download the Fine-tune editor?",
"Fine-tune is LightCraft <version>, a separate open-source editor. …", "Fine-tune could not open",
"Opening the Fine-tune editor…"); the link of the page when it is opened on its own reads "Back to
AutoEdit" (its address changes in ticket 14). "Inspect at 100%" and "Before / After" stay in the host
page's own row inside the bay.

**The notice** in AI Edit for a photo with Fine-tune work reads "This preview is without the
Fine-tune work." with "View with Fine-tune".

## Left out

- LightCraft's own panels, colours and tools: they cannot be restyled.
- A separate window, and AutoEdit's own curves or mixer: the spec names both as not proposed.
- One control for the stage's 100% and Fine-tune's "Inspect at 100%": the bay covers the stage
  toolbar, so each keeps its own (decision 20).
- The download itself: the Builder never presses "Download and open".

## Done when

- `grep -rni "photo editor" src/autoedit/web/static/app/editor.html
  src/autoedit/web/static/app/editor_host.js src/autoedit/web/static/app/editor_manual.js` finds
  nothing, and `grep -n "b4e6c8\|a4dfbe" src/autoedit/web/static/app/*.css` finds nothing.
- `tests/js/editor_download.cjs` still asserts that nothing is downloaded before the button is
  pressed and that the prompt names the LightCraft version.
- In the app (launch config `review-verify`, stub finder, a scratch copy of `test-corpus` opened from
  the console, never a button that opens a file dialog), at 1440 × 900 and 375 px wide, dark and light:
  - choosing Fine-tune shows the dashed bay, the stages in the inspector and the list of limits;
  - if the editor is already on this computer: when it is ready the inspector and the Say bar step
    aside, the strip and the filmstrip stay, "Done, back to AutoEdit" returns to AI Edit with the
    work saved, the strip then shows "Fine-tune", and Undo steps back across both;
  - if it is not: the host page's prompt shows inside the bay in Safelight's colours. Stop there, do
    not press "Download and open", and say in this ticket's comments that the open state was not
    seen;
  - a photo taken straight to Fine-tune lists the stages Original and Fine-tune; a photo with its edit
    showing lists all three (rule C of ticket 04).
- `PYTHONPATH=src python tests/run_all.py` and `PYTHONPATH=src .venv/bin/python tests/run_all.py` are
  green and the tests stay pytest-collectable. Touch nothing under `src/` or `tests/` while a suite
  runs.
- `autoedit run ./test-corpus ./out --backend stub` completes with sidecars and a manifest.
- `python scripts/check_public_repo.py` passes. `APP_GUIDE.md` and `CHANGELOG.md` say what changed.
- No git writes: the owner gets a commit block.

## Comments

Done 2026-12-10. Built by a Builder; both suites and the stub batch pass. In the app LightCraft opened inside the frame at 1440 and 375 px and "Done, back to AutoEdit" returned to AI Edit. Builder's choices: editor_sidebar.js also changed (the inspector has to stay while it opens), the stage views are hidden under the frame, and a failed opening keeps the list below the error and Try again.
