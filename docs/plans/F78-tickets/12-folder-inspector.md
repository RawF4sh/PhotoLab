# 12. Folder: the inspector, and three more fields from the sidecar

Status: done
Blocked by: 11
Spec: [F78](../F78-darkroom-workspace.md), Information architecture › Folder; screen 2; appendix ›
Projects and folders
Who: Builder (Sonnet, medium)
Rests on: decision 3 (the ticked set in the inspector), decision 12 (a click selects), decision 18
(consistency without an off switch), decision 8 (Kind of photo, the sentence for every photo, the
photo's own choices), decision 20 (no "last run" sentence)

## Goal

The inspector on the right of Folder holds one of three things: the folder's settings, the ticked
photos, or the one photo that is selected. Selecting a photo answers "why does it look like this"
without opening it: its scene, the review reason, the regions found with their brightness before and
after, and the run's notes. This is where the Automatic screen's Why, Before and photo link go.

This ticket has the plan's one change to a route: `GET /api/v1/why` returns three more fields.

## Files

- `src/autoedit/web/static/app/folder.js` (`sidePanel`, `tile`, `paintAll`, `openSetScene`,
  `folder.mount`), `workspace.css`
- `src/autoedit/web/service.py` (`why`), `tests/test_why.py`
- `src/autoedit/configs/settings.toml` (one help sentence)
- `tests/js/folder_scenes.cjs`, and the other script tests that load `folder.js`
- `APP_GUIDE.md`, `ARCHITECTURE.md` if it lists the route's fields, `CHANGELOG.md`

## What to build

**Which form shows.** A small row at the top of the inspector: "Folder", "N ticked" when any photo is
ticked, and the selected photo's name when one is selected. The form shown is the last one the user
reached: selecting a tile shows the photo, ticking shows the ticked set, the row switches by hand.
At 719 px and narrower the inspector is under the grid, and selecting a tile scrolls it into view.

**A click selects (decision 12).** The tile's button selects it (`aria-pressed`; its name says it is
selected and that pressing again opens it). A click on the selected tile, or a double click, opens
the photo. Esc clears the selection before it goes up a level. Back from a photo, the tile it came
from has the focus, as today.

**The folder form**, "Folder settings":

1. Style and look. A Style select, new here: the styles `/local-styles` lists (Simple, Auto, saved
   Styles). It reads and writes `state.settings.style` the way Settings does; Simple deletes the key
   and never sends `standard`; a stored style the list does not offer shows as one more option, so it
   is not replaced unseen. Then Kind of photo (`#genre`), the Look select with Strength and Reset,
   and Surprise me, as today.
2. "Changes for every photo": today's sentence field (`#runText`).
3. Recipes: "Choose a recipe…" and "Plan a mixed folder". Both open today's Recipes sheet with
   `folder: true`; the second puts the focus on the plan when the sheet has one. They act on the
   ticked photos, and with none ticked the sheet says so (ticket 11).
4. Consistency: Settings' own rows `consistency` and `consistency_wb` (`row` with an id prefix, from
   ticket 10), and under them the schema's help sentence for `consistency`, shown as a fact. Extend
   that sentence in `configs/settings.toml` with the limit: "Brightness evens out the shoot by at
   most 0.15 EV for a photo; …". No off switch is added (decision 18): Folder's runs always even out
   today, and the drawn switch would be a new control, not a moved one.
5. Export as (`#export`), "to AutoEdit Exports", and the primary "Edit N photos". When some of those
   photos have Fine-tune work, one line: "N of these have Fine-tune work and export only from Photo."

**The ticked form (decision 3)**: "N ticked", Set scene for them with its Undo, "Choose a recipe…"
(the sheet's "Apply to ticked photos") and Plan, "Edit N photos", Clear. Set scene leaves the
toolbar. "Edit N photos" is the same one primary button in the folder form and in this one; the photo
form has none.

**The photo form**:

- the name in mono, the status in words with its shape, and "Open as a photo";
- Scene: the sentence the tile carried until now (a guess, from neighbours, unsure, set by you, not
  exported yet), the confidence, and Set scene for this one photo with Undo. `openSetScene` takes the
  photos to act on. The scene line leaves the tile; the tile's hover sentence stays;
- "Why it looks like this": the review reason, then the lines of `/why`;
- "Regions found": one row per region with its colour dot (`regionColors`), name, coverage and
  brightness before → after; then one line, "Looked for and not in this photo: <names>", when there
  are any;
- the photo's own choices from the project, read only: its style, scene, look, strength and reference
  when it has them;
- "This photo has Fine-tune work. It exports only from Photo." when it does (decision 6);
- with no export: "Not exported yet." and the project's facts alone. When `/why` cannot answer: "No
  notes beside this export."

**The server.** `service.why` adds, from the same sidecar:

| Field | From the sidecar | Shape |
|---|---|---|
| `confidence` | `confidence` | a number from 0 to 1, or null |
| `regions` | `concepts` with `present` true, joined by name with `region_stats` and `post_region_stats` | at most 32 of `{name, coverage, lum, lum_after}` |
| `missing` | `concepts` with `present` false | at most 32 names |

A sidecar is a file on disk, so every value is checked: a number that is not a finite number becomes
null, a name is cut to 80 characters, and an entry of the wrong type is skipped. The four fields
`tests/test_why.py` locks today keep their meaning. Extend that test with a sidecar that holds the new
keys and one that holds junk in them.

## Left out

- "Last run: N photos evened together, M in a group of its own", and a line of its own for how far a
  photo was evened: the job reports no groups and the sidecar holds the amount only as one of its
  notes (decision 20). That note shows among the lines of "Why it looks like this".
- A switch that turns consistency off (decision 18).
- Changing a photo's own look or reference from Folder: "Open as a photo" does that.

## Done when

- `tests/test_why.py` covers the three new fields, the junk case, and the unchanged four.
- `tests/js/folder_scenes.cjs` asserts: a click selects and a second click opens; Set scene acts on the
  ticked photos from the ticked form and on the one photo from the photo form, and Undo restores
  both; Simple in the Style select removes `style` from the settings a job is sent.
- In the app (launch config `review-verify`, stub finder, a scratch copy of `test-corpus` opened from
  the console, never a button that opens a file dialog), at 1440 × 900 and 375 px wide, dark and light,
  after "Edit 2 photos":
  - selecting a tile shows its scene, the notes, and its regions with coverage and brightness before
    and after; a photo that needs review shows the reason; "Open as a photo" and a second click both
    open it;
  - ticking two photos shows "2 ticked" with Set scene and the recipes; Clear returns to the folder
    form;
  - the folder form has Style, Kind of photo when there is more than one kind, Look, Strength,
    Surprise me, the sentence field, the two recipe buttons, Consistency with its sentence, Export as
    and the one amber button;
  - with Settings open over Folder no two elements share an id;
  - Tab order inside the inspector follows the order above; at 375 px a selection scrolls the
    inspector into view.
- `PYTHONPATH=src python tests/run_all.py` and `PYTHONPATH=src .venv/bin/python tests/run_all.py` are
  green and the tests stay pytest-collectable. Touch nothing under `src/` or `tests/` while a suite
  runs.
- `autoedit run ./test-corpus ./out --backend stub` completes with sidecars and a manifest, and its
  images are byte-identical to the run before this ticket.
- `python scripts/check_public_repo.py` passes. `APP_GUIDE.md` and `CHANGELOG.md` say what changed.
- No git writes: the owner gets a commit block.

## Comments

Done 2026-12-10. Built by a Builder; both suites and the stub batch pass. In the app (stub regions) the folder form and the selected photo's scene, notes, regions and missing names show what the run recorded. /why gains confidence, regions and missing. Builder's choices: presets.js and settings.js also changed, the consistency help was shortened to fit its 140-character limit, and coverage comes from the sidecar's concepts entry.

Review 2026-12-10 (Checker), fixed the same day: Set scene's Undo vanished with the inspector form (and could undo another photo); Tick all included a RAW's companion JPEG; Ctrl/Cmd+Enter ran the folder from the photo form; an old confidence sat beside a hand-set scene; Esc cleared a hidden selection.
