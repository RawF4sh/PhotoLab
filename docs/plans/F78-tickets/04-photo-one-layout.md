# 04. Photo: one layout, one tool rail, one stage

Status: done
Blocked by: 03
Spec: [F78](../F78-darkroom-workspace.md), Information architecture › Photo; screen 3
Who: Builder (Sonnet, high)
Rests on: decision 14 (one rule for the AutoEdit stage), decision 8 (the stage's 100% holds Native
detail), decision 19 (Undo and Redo in the bar)

## Goal

Guided photo (`#/photo/N`) and Photo editor (`#/edit/N`) become one workspace: the tool rail on the
left, the photograph in the middle, one inspector per tool on the right, "Say what to change" with
Mark under the photo, the folder's filmstrip below. Both routes stay and mount the same thing. Every
control either screen has today keeps a place; the panels' insides are reshaped in tickets 06 to 10.

This is the hard ticket: `photo.js` forks on the route in about forty places. Read `screen.mount`,
`editPanel`, `compareTools`, `selectSection` and `startEditing` whole before changing anything.

## Files

- `src/autoedit/web/static/app/photo.js`, `editor_sidebar.js`, `editor.css`, `app.css` (the `.pv…`
  rules), `main.js` (one row of the Keys sheet)
- `tests/js/guided_photo.cjs`, and any other script test whose stand-in DOM or labels this touches
- `APP_GUIDE.md` (the Guided photo and Photo editor parts become Photo), `CHANGELOG.md`

## What to build

**One layout.** `screen.mount` always builds what its `editor` branch builds today:
`createEditorSidebar`, the Style and Scene controls, `u.native` (`createManualPanel`),
`u.manualNotice`, `u.exportCurrent`, and `div.pv.unified-editor`. The `is-viewing` layout,
`aside.pv-side` and their CSS go. Sizes: rail about 76 px (wide enough for "Ask Gemini" on one line
at 12 px) on `--chrome`; inspector `var(--panel-w)` on `--panel`; stage toolbar 40 px and the Say bar
on `--panel`; filmstrip 92 px on `--chrome` with 84 × 56 thumbnails. At 719 px and narrower the rail
runs along the bottom, as Photo editor's does today.

**The rail** (`editor_sidebar.js`). Ids stay, so nothing else needs renaming; three are new.

| Order | id | Label | Holds after this ticket |
|---|---|---|---|
| 1 | `ai` | AI Edit | Style, Scene, Run AI Edit, the Changes panel, Strength, Your changes, the not-found lines, the share check, Copy to similar, the rating buttons, the saved note, "Open the saved copy" |
| 2 | `isolate` | Regions | the Objects & selections panel |
| 3 | `light` (new) | Light | the seven whole-photo sliders, Pick something grey and its chip, the copied chip, Reset photo |
| 4 | `crop` (new) | Crop | the Crop & straighten panel, opened |
| 5 | `looks` (new) | Looks | the Look select, Compare looks…, Match a reference, Recipes |
| 6 | `adjust` | Fine-tune | nothing in the inspector; LightCraft takes the stage as today |
| 7 | `learn` | Explain | the How and Try panels (see "Forks that stay") |
| 8 | `gemini` | ☁ Ask Gemini | the Ask Gemini panel; set apart at the bottom of the rail |

`show('adjust')` at creation goes; `photo.js` picks the tool. The rail's "Photos" toggle goes: the
filmstrip is always shown. Selecting `light`, `crop` or `looks` behaves like `ai` does today.

**The stage toolbar** (`compareTools`), one form for both routes: a group Edited | Before / after |
Original (Edited clears the divider and the hold; Before / after is today's `u.split`; Original
latches today's `u.orig`, and B still shows the original while held), a Masks button with
`aria-pressed` that drives `v.masks` (it replaces the "Masks" and "Show all masks" tick boxes), 100%
(today's `u.zoom`) and beside it "Full resolution…" (today's Native detail button from
`me.tools.detailButton()`). "Preview AutoEdit", "Resume guided edit", "Targeted edits" and "Open
original in Photo editor" go: Run AI Edit, the Regions tool and the single workspace replace them.

**Under the photo.** `form.pv-say` (Mark, the sentence box) sits under the photo for every tool
except Fine-tune, once the edit is showing. It leaves the Isolate panel.

**The bar.** Photo passes: the title, ‹ ›, the Review queue exit, Undo, Redo, and "Export…" (primary).
Undo and Redo are built at mount: while the edit is showing they call `historyMove`; before that they
do what `u.originalHistory` does today.

**The AutoEdit stage: four rules, the same on both routes (decision 14).**

- A. *Arrival.* The edit shows at once when the photo has its own edit data (`hasLocalStage`), is in
  the review queue, carries `recipeReview`, or has status review or failed. Otherwise the stage shows
  the original and AI Edit offers Run AI Edit. The tool on arrival is the one asked for
  (`state.editorTool`), else Fine-tune when the photo has Fine-tune work (`manual`), else AI Edit.
- B. *Run AI Edit* (`applyStyle`) starts the edit and is hidden once the edit is showing; after that
  the Style and Scene controls apply directly, as today. It writes `ai_enabled: true` unless the
  photo already has a folder export (`file.exported`), `style` only when the photo has its own or the
  control differs from the folder's (`runOptions().style || 'standard'`), and `scene` as today. So a
  photo keeps following its folder's style until the user picks another for it, and looking at an
  exported photo's edit does not mark it changed.
- C. *Fine-tune.* When Fine-tune is entered while the edit is showing, on a photo with no Fine-tune
  work and no edit data of its own, write `ai_enabled: true` first (`{ history: false }`), so
  `getStage()` answers `useAI` and LightCraft starts from the edit the user was looking at. A photo
  taken straight to Fine-tune is still developed by hand alone.

  One limit must be said on screen. The server makes Fine-tune's starting picture, and the export
  made from Fine-tune, on this computer with the rules and the word list alone, whatever the request
  asks (`working_picture` in `web/editor_files.py`; this plan does not change it). Until now only
  Photo editor had Fine-tune, and its previews were made the same way. A photo reached through its
  folder follows Settings, so its preview can hold more. When the last preview request asked for
  cloud refine (`decider: 'llm'` with `allow_cloud`), or its answer holds an adjustment read by a
  model (`via`, which the "local model" mark on a chip reads today), show one visible line beside the
  Fine-tune notice in AI Edit: "Fine-tune and its export start from the edit this computer's rules
  make. Cloud refine and sentences only a model understood are not in them."
- D. *Export…* (`u.exportCurrent`, also Ctrl/Cmd+S, and `save()` without its route test): a Fine-tune
  stage, open or saved, exports through LightCraft as today; else the edit that is showing is saved
  with `save()`; else a toast says "Run AI Edit or open Fine-tune first."

**Small forks that become one.** For every photo: a RAW is decoded through
`/editor/source-preview` (`setThumbs`), the "Opening…" note shows, a failed original falls back to
`/editor/import`, the saved note carries "Show export", `refresh()` is skipped while the tool is
Fine-tune, and the frame takes the focus on arrival unless the tool is Fine-tune. The project
listener's return to the plain view after an undo (today on the editor route) happens only when that
undo removed `ai_enabled`: keep the last seen value and compare, so undoing the last change on a
folder photo leaves its edit on screen.

**Forks that stay** until their ticket, still read from the route: the forced-local line in
`options()` (ticket 16), and the two forms of the How and Try panels
with `paintHow`, `chooseStep`, `paintTry` and `setView` (ticket 08). On the guided route the Explain
tool holds the two buttons "How it was done" and "Try it yourself"; on the editor route it holds
"Learning steps".

**Words.** "Local style" becomes "Style"; "Save this photo" and "Export" become "Export…"; the Keys
sheet row becomes "Export this photo".

## Left out

- Requests keep their bodies on each route, except for rules B and C above.
- The panels' insides, the spotlight, the edit strip, the bay: tickets 06 to 10.
- `state.editorMode` and the two routes stay until tickets 13 and 14.

## Done when

- `#/photo/0` and `#/edit/0` show the same layout, rail and bar.
- `grep -rn "is-viewing\|pv-side\|Resume guided edit\|Preview AutoEdit\|Open original in Photo editor"
  src/autoedit/web/static/app/` finds nothing.
- `tests/js/guided_photo.cjs` covers, on both routes: the eight rail labels; the tool on arrival
  (AI Edit; Fine-tune with a `manual` stage; the asked tool once); rule B (under a folder-wide Auto
  the preview request carries `style: 'auto'` and the photo gets no `style` of its own; a changed
  control is saved; an exported photo is not marked changed); rule C, with its line hidden under the
  default settings and shown when the folder's settings ask for cloud refine on the guided route or
  an answer holds an adjustment with `via`; rule D's three branches.
- In the app (launch config `review-verify`, stub finder, a scratch copy of `test-corpus` opened from
  the console, never a button that opens a file dialog), at 1440 × 900 and 375 px wide, dark and light:
  - a fresh photo shows the original and Run AI Edit; after it, every tool on the rail opens its panel,
    Mark and a typed sentence work under the photo, the three stage views, Masks, 100% and Full
    resolution… work, B holds the original, ← → and the filmstrip change photo;
  - Undo and Redo in the bar step through a slider change; Export… saves and "Show export" appears;
  - nothing overflows at 375 px, and the rail is along the bottom;
  - Tab reaches the rail, the stage toolbar, the inspector, the Say bar and the filmstrip in that
    order.
- `PYTHONPATH=src python tests/run_all.py` and `PYTHONPATH=src .venv/bin/python tests/run_all.py` are
  green and the tests stay pytest-collectable. Touch nothing under `src/` or `tests/` while a suite
  runs.
- `autoedit run ./test-corpus ./out --backend stub` completes with sidecars and a manifest.
- `python scripts/check_public_repo.py` passes. `APP_GUIDE.md` and `CHANGELOG.md` say what changed.
- No git writes: the owner gets a commit block.

## Comments

Done 2026-12-10. Built by a Builder at high effort; both suites and the stub batch pass. In the app, both routes mount one layout at 1440 and 375 px with no overflow or console errors. Builder's choices: the stage views sit above the photo; Light, Crop and Looks ask for Run AI Edit first; Undo from the bar in Fine-tune saves, undoes and reopens; Mark from Explain switches to AI Edit; failed exports raise a toast; "Save" wording became "Export". Known: undoing past a Fine-tune visit can return to the original view, as rule C is written.

Review 2026-12-10 (Checker), fixed the same day: undoing Run AI Edit threw an error; Run AI Edit could write Simple before the style list loaded; arriving on a photo with cloud refine on would have sent a preview without a click (it now waits for Run AI Edit); the photo was about 95 px tall on a short phone (now at least 40dvh, rail pinned to the bottom); focus was lost leaving How or Try.
