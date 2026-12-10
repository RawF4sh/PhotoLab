# F78. Safelight: one darkroom workspace

Status: direction approved by the owner 2026-12-10. Size L. The build is planned as tickets in
[F78-tickets](F78-tickets/); 15 of 16 tickets are done. The prototype lives on a private design canvas outside this
repository; this file is its written record.

## Goal

AutoEdit 0.3.0 works, but it reads as three tools: Automatic edit, the Guided workspace and Photo
editor, each with its own screen and its own words. Safelight turns them into one project
workspace, keeps every working capability, and gives the app a look of its own: a graphite
darkroom where the photograph leads and one warm accent marks what the user changed.

It is a design proposal. It adds no editing capability and changes no measurement, limit or safety
rule. Every mask, coverage figure, step, look and batch result it draws comes from AutoEdit 0.3.0
runs on openly licensed photos (see [Photos and data](#photos-and-data)).

## What the owner decides

1. **The direction. Approved 2026-12-10:** Safelight (the palette, the type, the rule that amber
   means "your hand") and the three-level stack below. Decisions 2 to 8 are still open; the tickets
   take the proposal written here and name the decision they rest on.
2. **Explain's step count.** Explain shows the steps the run recorded for the photo (11 for the
   photo drawn), not the seven stages of "How an edit is made". Proposal: keep the recorded steps;
   the count differs per photo.
3. **Ticked photos.** Today Set scene and Recipes act on the ticked photos. The Folder inspector
   drawn here shows one selected photo. Proposal: when photos are ticked, the inspector shows the
   ticked set, with Set scene and Recipes for all of them. Not drawn yet.
4. **Two crops.** The Crop tool frames the photo for preview, save and batch; LightCraft has its
   own crop inside Fine-tune. Both exist today. Proposal: keep both, and name the second "crop in
   Fine-tune".
5. **Your style.** Looks › Styles shows Your style and what it needs; saving a Style from finished
   photos stays in Tools › Your style. Proposal: keep that split.
6. **A photo with Fine-tune work in a folder export.** F58's decision D11 stands: such a photo
   exports only from Photo. Proposal: the Folder grid marks it "Finish in Photo", as the Folder
   screen does today.
7. **The light theme.** The app has a light theme; Safelight is drawn dark only. Proposal: design
   the light variant after the direction is approved.
8. **The places marked "Proposed:"** in the [feature map](#appendix-feature-to-screen-map), such as
   Try a sample set, the readiness card, Finish it or Forget it after a stop, and Native detail.

## Direction

Four rules, drawn on the visual-system board.

1. **The photograph leads.** Neutral graphite around every picture. The chrome is darker than the
   surround and never louder than the image.
2. **Amber is your hand.** One warm accent marks the user's actions and changes: values they set,
   their typed changes, the primary action. What AutoEdit decided on its own stays neutral.
3. **Explain where it acts.** A decision shows on the region it touched, in the step that made it
   and in the control that holds it, not in a report.
4. **Local unless you say.** Everything runs on this computer unless the user allows one of two
   options: cloud refine (Settings, their own key) or Ask Gemini. Each wears a cloud, names what it
   sends and sends nothing until allowed.

### Tokens

| Token | Value | Use | Contrast on the panel |
|---|---|---|---|
| Chrome | `#0E0F10` | top bar, tool rail, strip, filmstrip | |
| Panel | `#131416` | inspectors | |
| Surround | `#18191B` | around the photograph | |
| Raised | `#202225` | fields, chips, tiles | |
| Hover | `#2A2C30` | pointer over a control | |
| Lines | `#25272B`, `#34373C` | the only dividers | |
| Ink | `#EBEAE7`, `#B5B8BC`, `#8D9196` | primary, secondary, tertiary text | 15.3, 9.3, 5.8 to 1 |
| Safelight (accent) | `#D9A15B`, ink `#1A1207` on it | values you set, your changes, the primary action | 8.1 to 1; ink on it 8.1 to 1 |
| Needs review | `#D6C76A` with ▲ | a check failed after the edit | 10.7 to 1 |
| Done | `#8DB596` with ● | | 8.1 to 1 |
| Failed | `#E36A6A` with ✕ | | 5.7 to 1 |
| Regions | sky `#8FB3D9`, building `#C9B28A`, trees `#8FB878`, roof `#D27BB0`, snow `#D7DEE8`, tower `#B79AD9`, water `#6FB8B0`, skin `#E3A59A` | masks, pins, legends | roof 6.3 to 1 |

- A status always pairs a shape with its colour, so it never rests on hue alone.
- Region colours stay out of the accent's hue band: amber on a region would read as "yours".
- Type: Instrument Sans for everything read; Geist Mono for what is measured (figures, file names,
  values), with tabular figures so a column holds still while a slider moves. Sentence case.
- Help text that only explains a control is off by default; Settings › Show setting descriptions
  already brings it back. Text that states a limit, a fact about this photo or a safeguard stays.

## Information architecture

Start → Folder → Photo stays a stack (F58's decision D7). Safelight names the levels **Projects**,
**Folder** and **Photo**; an earlier draft used Lightroom's words, Grid and Develop, and the review
caught it.

- **Projects** (was Start, and the entry to the Guided workspace): the folders with real
  thumbnails and their scene breakdown, recent photos, Tools, and what this computer has ready
  (object selection, the Fine-tune editor, the cloud tool off). **Edit a folder automatically…**
  is a sheet, not a mode: it lists the originals before anything runs, then style, reference and
  where exports go, then **Run AI Edit & export**.
- **Folder** (was Automatic edit's result and the Folder view): the grid with tick boxes, filters
  (All, Needs review, Failed, scene, Find), Review next, Original and Edited. The inspector holds
  the folder (style, look, recipes and Plan, consistency, export) or the selected photo (scene and
  Set scene, the review reason, regions found, why it looks like this). The status line holds
  progress, Pause and Cancel during a run, then counts, time and where the exports went.
- **Photo** (was Guided photo and Photo editor): one workspace for one photo. A tool rail on the
  left (AI Edit, Regions, Light, Crop, Looks, Fine-tune, Explain, and Ask Gemini apart at the
  bottom), the photograph in the middle, an inspector per tool on the right, the "Say what to
  change" bar with Mark under the photo, the edit strip and the folder's filmstrip below. On a
  narrow screen the rail goes along the bottom, as Photo editor's tools do today.
- **Looks** opens from Photo's rail with three tabs that keep three different things apart:
  **Looks**, a finishing treatment over the edit; **Styles**, how AutoEdit decides each edit;
  **Recipes**, your own saved settings, applied by hand or by their conditions.

The top bar is the same on every level: where you are, Folder | Photo, Undo, Redo, the "On this Mac"
provenance pill ("On this computer" on Windows and Linux; "Cloud refine on" while that setting is
on), Share and Export….

## The five screens

1. **Projects and starting a folder.** Three projects, the Coastlines card with its run summary
   (24 photos, 18 raw, one to review) and scene breakdown, and the sheet for an automatic edit with
   its 24 originals listed.
2. **Folder and batch editing.** The 24 Coastlines exports from a run under Auto. Marks appear only
   on exceptions (one photo needs review, none failed). Selecting sunset-bay.jpg shows why: RGB
   shadow clipping rose from 9.88 % to 10.41 %, with its scene, its regions and their brightness
   before and after.
3. **Photo, one workspace.** DJI_0418.DNG (Tallinn), edited under Simple with the Natural look in
   7.9 s on this Mac, then two typed changes: "warm the roofs a little" (Temperature +5.0, 26 roofs
   found, 5.8 % of the photo, match 0.83, applied in full) and "darken the sky slightly" (Exposure
   −0.15 EV). A third, for water, found no water and is not applied. Drawn states: AI Edit, Light
   (the seven whole-photo controls), Crop, Fine-tune (opening and open), Explain, Ask Gemini.
4. **Region-aware editing.** The selected region stays lit and the rest of the frame dims. Six
   regions found by SAM 3 with their coverage, Water and Skin listed as not in this photo, the
   selected region's brightness before and after, what AutoEdit did there, the user's change to it,
   seven region controls, and selection brushes that never widen a found region.
5. **Looks, styles and recipes.** Fifteen looks rendered by AutoEdit on this photo, the chosen one
   full size; the styles with Auto strength and Match a reference; a recipe with a scene and
   measurement tests.

## Explainability

- **Your changes are entries, not chat.** Each typed sentence shows the control and value it became,
  what was found, and remove. Entries from a recipe or from Gemini also have a switch and an Amount.
  One sentence makes one bounded change.
- **Missing stays missing.** A name that was not found is listed as not in this photo, and a change
  for it is shown as not applied. No mask is invented.
- **The edit strip** under the photo: AutoEdit's recorded steps as bars sized by how much each moved
  the picture (in levels of 255, named none, slight, small, medium or large), then Your changes in
  amber, then the Fine-tune stage, then whether the export is current. A bar opens that step in
  Explain.
- **Explain** compares a step with the step before. The Region edits step outlines the regions it
  changed (sky, trees and snow in this run), lists each one's own adjustments and names the regions
  that had none. Every step says what was held back, even when nothing was. Try it yourself puts
  practice controls beside AutoEdit's version; a try is never exported, and "Apply practice edit"
  keeps one.

## LightCraft (Fine-tune)

What it is and what it costs, from the feature list and F58's measurements:

- LightCraft 0.21.1 is a pinned web editor. The first use offers a verified download of about
  75 MB; after that it works offline.
- Opening it took about 9 to 12 seconds in warm end-to-end runs (8.68 to 11.96 s for F58).
- It works on a 2560 px, 16-bit working copy that starts from AutoEdit's edit.

Its limits, which Safelight shows rather than hides:

- It keeps its own panels and colours. They cannot be restyled or closed.
- Its brushes and spot tools need a mouse or trackpad.
- AutoEdit's safety checks do not cover this stage.
- Undo works across AutoEdit and Fine-tune.
- A photo with Fine-tune work exports only from Photo (D11). Heal and Clone spots are recorded in
  the sidecar.

The design treats it as a foreign surface, honestly framed: a bay with a dashed edge that takes the
whole work area (the inspector and the "Say what to change" bar step aside, since LightCraft
brings its own panels), one exit ("Done, back to AutoEdit"), and the limits shown during the 9 to
12 seconds it takes to open, when there is nothing else to look at. Before it opens, the inspector
shows the photo's stages (Original, AutoEdit, Fine-tune), the opening time and that the safety
checks do not cover the stage.

Other options, not proposed: a separate window frees all of AutoEdit's chrome but loses the
filmstrip and the strip; replacing LightCraft with AutoEdit's own curves, mixer and wheels is new op
math with its own spec (F58 lists it as a risk).

## What does not change

- Selection accuracy: weak finds are dropped, no pixel is edited by two regions, brushes correct
  the selection on the uncropped frame, and a found region is never widened by guesswork.
- Missing objects stay missing, and a change for one is not applied.
- Adjustment limits: one sentence makes one bounded change, at most 0.75 stop on one thing, and a
  typed number obeys the same ceilings (F76). Every whole-photo and region control keeps its range.
- Cloud consent: Ask Gemini is optional and sends nothing until there is a key (pasted for the
  session, or set on the computer) and the user allows it; the key and the consent last for the
  session. It sends a stripped thumbnail of at most 512 pixels, the typed direction and chosen brief, the
  names of the objects found and numbers about the edit, never full-resolution photos, paths,
  project data or the photo's metadata. A failure leaves the edit as
  it is. Its button never wears the accent.
- Originals are never changed; exports go to a new folder.
- Every manual editing capability keeps a place (see the feature map).

## Critique

Two reviews of the rendered screens at 1440 × 900 and at phone width: mine and an independent one.
Every finding below was checked against the feature list before it was fixed.

**Usability.** Fixed: Show all drew no masks (the overlay was blank); the regions now show tinted in
their colours with outlines. Gemini's Ask was enabled without a key and wore the accent; it now
needs a key and the consent tick and is a neutral button, and the tick says that consent lasts for
the session, as it does today. Fine-tune left LightCraft too little room
and had two exits; it now takes the work area with one exit. Folder tiles had no tick boxes; they
show on hover, focus and when ticked, with "N ticked" and Clear. The Looks screen's apply bar said
"Use Natural" on every tab; it now follows the tab. Open: actions for the ticked set (decision 3);
the strip is small and does not scrub.

**Originality.** The three-pane layout (tools left, inspector right, filmstrip below) is the genre's
convention and stays, because photographers expect it. Grid and Develop were Lightroom's words and
are gone. What is AutoEdit's own: the region spotlight, rows for things not in the photo, typed
changes as switchable entries, amber for the user's hand, the strip of how far each step moved the
picture, the stages of a photo, and the provenance pill. Open: the palette alone is a familiar dark
graphite; the identity rests on those interactions.

**Hierarchy.** Fixed: "Needs review" used the accent, so the review mark, the Export button and the
user's values all looked alike; review now has its own colour and shape. The roof's legend colour sat
next to the accent and moved out of its hue band. The scene's confidence moved into the section
header. Open: the Looks thumbnails of quiet looks (Natural, Natural clean, Punchy) still look alike
at gallery size; the full-size preview carries the choice.

**Density.** Fixed: grey sentences that only explained a control are gone from the inspectors; lines
that state a limit or a fact stay. Status marks appear only for exceptions, so 23 identical green
dots are gone. The Fine-tune limits moved from seven bullets in the inspector to the opening wait.

**Consistency.** Fixed: the tool rail's labels were left-aligned on two screens; the two
coverage figures for the roofs (the Roof region's 7.8 % and the typed sentence's own search, 5.8 %)
are now labelled as different searches; the Looks bottom bar matches its tab; "Plan a mixed folder"
lives in Folder, with a link from Recipes. The cross-project search in Projects was not a feature
and is removed (Find works inside a folder). Open: Tools, Settings and the Share sheet keep today's
look until they are redesigned.

**Accessibility.** Every text colour passes 4.5 to 1 on its panel (see Tokens), status never rests on
colour alone, controls carry labels and pressed states, and nothing overflows at 375 px. Not yet
audited: keyboard order across the whole shell, and screen-reader names for the region pins.

How it was checked: each screen was rendered with a local stand-in for the canvas runtime and
headless Chrome at 1440 × 900 and 375 px, and every state's logic was run in Node.

## Build plan

Sixteen tickets in [F78-tickets](F78-tickets/), each one Builder's sitting. That is more than a
dozen because Photo alone holds eight tools, and two tickets (fonts and the preview rule) stand
outside the line. The app can ship after every ticket: the old screens stay until ticket 14 removes them, and no ticket touches a
protected area. The [feature map](#appendix-feature-to-screen-map) stays the list of what must keep a
place, and a ticket that moves something out of view names where it goes.

| # | Ticket | Tier | Status | After |
|---|---|---|---|---|
| 01 | [The Safelight tokens](F78-tickets/01-tokens.md) | Builder, medium | done | |
| 02 | [Amber is your hand](F78-tickets/02-amber-is-your-hand.md): the accent, status shapes, region colours, the surround, hidden help | Builder, medium | done | 01 |
| 03 | [One top bar on every level](F78-tickets/03-top-bar.md) | Builder, medium | done | 02 |
| 04 | [Photo: one layout, one tool rail, one stage](F78-tickets/04-photo-one-layout.md) | Builder, high | done | 03 |
| 05 | [Photo: the Export… sheet](F78-tickets/05-photo-export-sheet.md) | Builder, medium | done | 04 |
| 06 | [Photo: the AI Edit, Light, Crop and Ask Gemini panels](F78-tickets/06-photo-ai-edit-light-crop-gemini.md) | Builder, medium | done | 05 |
| 07 | [Photo: Regions](F78-tickets/07-photo-regions.md) | Builder, medium | done | 06 |
| 08 | [Photo: Explain and the edit strip](F78-tickets/08-photo-explain-and-strip.md) | Builder, medium | done | 07 |
| 09 | [Photo: the Fine-tune bay](F78-tickets/09-photo-fine-tune-bay.md) | Builder, medium | done | 08 |
| 10 | [Photo: Looks, Styles and Recipes](F78-tickets/10-photo-looks-styles-recipes.md) | Builder, medium | done | 09 |
| 11 | [Folder: the grid, filters, ticks and the status line](F78-tickets/11-folder-grid.md) | Builder, medium | done | 10 |
| 12 | [Folder: the inspector](F78-tickets/12-folder-inspector.md), and three more fields from the sidecar | Builder, medium | done | 11 |
| 13 | [Projects](F78-tickets/13-projects.md) | Builder, medium | done | 12 and 16 |
| 14 | ["Edit a folder automatically…" is a sheet, and the old screens go](F78-tickets/14-automatic-sheet.md) | Builder, high | done | 13 |
| 15 | [Fonts](F78-tickets/15-fonts.md): Instrument Sans and Geist Mono inside the app | Builder, medium | needs-info (decision 21) | 01 |
| 16 | [Photo follows Settings for what a preview may use](F78-tickets/16-photo-follows-settings.md) | Builder, medium | done | 04, before 13 |

A Checker (Opus, high) reviews each diff against its ticket: 04, 12, 14 and 16 one by one, the others
in small groups.

### The order, and why

- **The shell first (01 to 03).** Colours, the meaning of the accent and one top bar reach every
  screen at once and move nothing, so the app already looks like Safelight while its screens are still
  the old ones.
- **Photo next (04 to 10).** It is where the work is and where two screens become one. The risky merge
  (04) comes early, while both old ways in still exist to compare against. Looks is built here because
  it opens from Photo's rail.
- **Then Folder (11, 12) and Projects (13).** Projects needs Folder's summary of a run, and it removes
  the two start screens, so it follows them.
- **The sheet and the removals last (14).** Automatic edit's result view can go only when Folder shows
  everything it showed.
- **Two tickets stand outside the line.** 15 can run at any time after 01 once the owner says yes. 16
  can run at any time after 04, and 13 waits for it.
- **One Builder at a time, 01 to 14 in number order.** The tickets share `photo.js`, `folder.js` and
  `main.js`, and the test suite loads its tests lazily: an edit under `src/` or `tests/` while a suite
  runs gives false failures.
- **The build starts on a new branch that the owner cuts.** The current branch holds three commits
  that are not on main, and this plan and its tickets are not committed yet.

### Proving a ticket

Every ticket ends with the same checks, beside its own.

- `PYTHONPATH=src python tests/run_all.py` and `PYTHONPATH=src .venv/bin/python tests/run_all.py` are
  green and the tests stay pytest-collectable. Nothing under `src/` or `tests/` is touched while a
  suite runs. A script test builds the screens against a small stand-in for the page: a ticket that
  calls something new on a tested path extends the stand-in in the same change.
- `autoedit run ./test-corpus ./out --backend stub` completes with sidecars and a manifest.
- `python scripts/check_public_repo.py` passes, and `APP_GUIDE.md` and `CHANGELOG.md` say what changed.
- In the running app: start the launch configuration `review-verify`; set `finder` to `"stub"` in the
  JSON under the localStorage key `autoedit.app.v1` and reload; copy `test-corpus` to a scratch folder
  outside the repository and open the copy from the console with `window.autoedit.loadFolderPath(…)`,
  so no export lands in the tree. Look at 1440 × 900 and at 375 px wide, with the colour scheme dark
  and light. When a picture and the page's text disagree, read the text.
- Never press a control that opens a file dialog on the owner's screen: Open photo…, Open folder…,
  Choose photo, Choose folder, Choose reference…, Choose…, Import…, Import recipe, or any other.
- No download, no SAM 3, no git write. The session gives the owner the commit block.

### Light mode in the meantime

Safelight is drawn dark only (decision 7), and the app follows the system's setting (decision 10). So
on a computer set to light the new layout shows in today's light colours: white panels, the photo on
mid grey, and today's blue as the accent, under the same rule that it marks only what the user set.
Every new token gets a light value in ticket 01, the region colours and the status shapes are the
same in both themes, and every ticket checks its screens in light as well as dark. The Fine-tune host
page stays dark in both, as it is today.

### What changes outside the interface's files

- Ticket 12: `GET /api/v1/why` returns three more fields read from the sidecar that is already there
  (`confidence`, `regions`, `missing`), and one help sentence in `configs/settings.toml` names the
  0.15 EV limit.
- Ticket 14: three messages the server writes for the user say "Photo" in place of "Photo editor".
- Ticket 15: the app's own route serves the font files, and its content policy gains
  `font-src 'self'`.
- Ticket 08 asks an existing option of the preview route for small step pictures. No route is added
  and the engine is untouched: the same request gives the same pixels as today.

### Risks

1. **The Photo merge (04).** About forty places in one file of some 1,400 lines tell the two photo
   screens apart, the script tests lock many labels, and four rules decide what Run AI Edit writes and
   what Fine-tune and Export… act on. A wrong rule shows as a preview that does not match its export.
2. **The handover from the sheet to Folder, and the removals (14).** Four test files are rewritten;
   the sheet's run used its own style, so each photo must open as that run edited it without every
   photo being given values of its own; a reload must find the run again.
3. **Habits and promises the drawings change.** What a tick means and what a click on a tile does
   (decisions 11 and 12), the photo's surround (decision 9), and what a preview may send (decision
   13). Each can be answered the other way at the cost of one ticket.
4. **A chain through one file.** Seven tickets in a row change `photo.js`. A ticket that fails its
   check twice goes back for a new design, as the routing rules say, and the chain waits for it.
5. **Safelight is not seen on a computer set to light** until the light variant exists.

### Decisions the reading raised

Decisions 2 to 8 keep their proposals, and each ticket names the ones it rests on. These are new.
The routing rules put a spec's open decisions before the owner ahead of the build; what follows each
one is the default its ticket takes if the owner lets it stand. Decision 13 had none and was answered on
2026-12-10. Decision 21 has none: its ticket waits for the answer.

9. **The photo's surround.** The token table puts the photo on `#18191B`; the feature map says the
   photo stays on mid grey with the dark surround as an option. Default: the theme's `#18191B` under
   dark; Settings › Photo surround offers Theme, Mid grey (`#777777`) and Dark (`#0B0B0C`); the light
   theme keeps mid grey. Ticket 02.
10. **Light or dark.** Default: the app keeps following the system, so a computer set to light gets
    the interim light theme and not Safelight. The other choice is Safelight always, until the light
    variant exists. Ticket 01.
11. **What a tick means.** Today a folder opens with every photo ticked, so every tile would carry a
    tick. Default: a folder opens with none ticked; "Edit N photos" takes the ticked photos, or the
    whole folder when none is ticked; a saved project with every photo ticked opens with none; Set
    scene, Recipes and Plan need ticks. Ticket 11.
12. **A click on a tile.** Today it opens the photo. Default: it selects the photo and fills the
    inspector; a click on the selected tile, a double click or "Open as a photo" opens it. Ticket 12.
13. **What a Photo preview may use. Answered 2026-12-10: Photo follows Settings.** Guided photo
    follows Settings today and Photo editor forces every preview to stay on the computer; one screen
    needed one rule. With cloud refine on, a preview now sends the small thumbnail and the numbers
    from every way into Photo, and the pill reads "☁ Cloud refine on". The server makes Fine-tune's
    starting picture and its export on this computer with the rules alone, so a preview can differ
    from what Fine-tune starts from, and ticket 04 says so on screen. Ticket 16.
14. **The AutoEdit stage in the one Photo.** The two screens start an edit differently. Default: the
    four rules of ticket 04. An edit shows at once for a photo that has one, is in the review queue or
    failed; Run AI Edit starts it and writes a style into the photo only when it differs from the
    folder's; Fine-tune entered from a showing edit starts from that edit, as this computer's rules
    make it; Export… exports the Fine-tune stage if there is one, else the edit that is showing.
15. **A typed change.** Explainability gives every one of "Your changes" a switch and an amount. A
    typed sentence or a mark has neither today. Default: it shows what it did and where, and can be
    removed; recipe and suggested entries keep their switch and Amount. Ticket 06.
16. **A try can be kept.** A try is never exported, but "Apply practice edit" saves one today. Default: the button stays, and Explain says so. Ticket 08.
17. **Projects after a restart.** The server forgets which folders were approved when it restarts, so
    a card cannot show pictures until its folder is chosen again. Default: the card keeps its name
    and counts from a saved summary and offers "Choose folder again". Remembering approvals across
    restarts would move a security boundary and is not planned. Ticket 13.
18. **Consistency in Folder.** First drawn as a switch, "Even out brightness first". Folder has no
    such switch today: its runs always even out. Default: the inspector shows the Settings › Batch choice
    and the 0.15 EV limit, and no switch. A job already accepts the option and a project file can
    hold it, so the switch is one tick box in ticket 12 if the owner wants it.
19. **The top bar.** Drawn without Tools and the gear, and with Undo, Redo and Export… on every level.
    Default: Tools and the gear stay (Share and Tools once a folder is open); Undo, Redo and Export…
    are on Photo; Folder exports through "Edit N photos" and keeps its one undo, for Set scene, in the
    status line. The pill reads "☁ Cloud refine on" while Settings have it on, because "On this Mac"
    would not be true of a folder run then. Tickets 03 and 04.
20. **Drawn, but nothing produces it.** (The canvas stopped drawing the Natural comparison, the
    recipe value, the "Last run" line and the exports list on 2026-12-10.) Left out until there is data: a comparison with Natural at
    stage size; a recipe test's value on this photo; "N of 12 finished" for Your style; "Last run: N
    evened together"; a list of exports and links to the tools on Projects; a run's time after a
    reload; an export choice and "Change…" in the automatic sheet; and one control for the stage's
    100% and Fine-tune's "Inspect at 100%", which the bay covers. Each ticket lists what it leaves out.
21. **Fonts. No default: ticket 15 waits.** Instrument Sans and Geist Mono are not in the app, and the
    app loads nothing from the network. Shipping them needs a download into the repository, their
    licence texts, a route and a policy source for font files, and a place in the wheel and the
    installers. Until the owner says yes the app uses the system's fonts, and every ticket is checked
    with them.

Two things the build corrects without a decision. "Show setting descriptions" is not stored today and
reaches only the Settings sheet, so the rule that it brings hidden help back did not hold: ticket 02
stores it and applies it on every screen. Folder has no Style control today (the style is in Settings
› Look): ticket 12 adds the select and binds it to that same setting.

### Decisions taken without the owner (2026-12-10)

| Decision | Why | To reverse |
|---|---|---|
| Pressed and selected states use a neutral border, not amber | Amber means your hand; a pressed toggle is not an edit | the --text-2 pressed rules in app.css |
| At narrow widths the bar wraps to two rows with glyphs that keep accessible names; the tool rail sticks to the bottom and the photo keeps at least 40 % of the height | The photo was about 95 px tall at 375x667 | the narrow rules in app.css and editor.css |
| With cloud refine on, arriving on a photo (or switching it on while one is open) waits for Run AI Edit | A send and a charge need a click | the arrival wait in photo.js |
| Photo needs both cloud settings; AUTOEDIT_ALLOW_CLOUD alone no longer sends from Photo (Folder runs unchanged) | The pill read On this computer while previews were sent | the decider line in options() in photo.js |
| A change of view without an edit renders nothing new; Explain still follows Settings and makes one call | A view is not an edit; local steps would describe a different edit | the per-framing cache in photo.js |
| Light lists result.global_settings and Regions reads result.masks, with your own changes marked | result.adjustments holds only directed changes, which the tickets had wrong | the two lists in photo.js and photo_tools.js |
| A RAW's companion JPEG is left out of all photos and of Tick all | Edit N must edit the photos it counts | actOn() in main.js and tickAll in folder.js |
| The plan's defaults stand for decisions 9-12 and 14-20 | No answer was needed to build them | each is listed above with its reason |
| Fonts were not downloaded; ticket 15 stays open | A download needs your yes | nothing to reverse |

## Photos and data

- **Sources.** 30 camera raw samples from raw.pixls.us (CC0 1.0) and 16 photos from Wikimedia
  Commons (CC BY 4.0, CC BY 3.0, CC BY 2.0, CC0 and public domain). None of the owner's photos are
  used. The design canvas carries the full credits (each photo's author, licence and source link),
  as the licences ask where the photos are shown. The photos, renders and prototype are not in this
  repository.
- **Names.** File names on the screens are stand-ins. Photos shown as edited were changed by
  AutoEdit.
- **Two runs.** The Folder screen shows a folder run under Auto, where DJI_0418.DNG is "Daylight, a
  guess"; Photo, Regions and Looks show that photo edited on its own under Simple ("Landscape",
  confidence 0.60). The scene differs between the screens for that reason.
- **Masks.** The regions are SAM 3's masks from the run. The overlays on the canvas are display
  copies (resized, with drawn outlines); the coverage figures come from the run's sidecar. The roof
  change's 5.8 % is the typed sentence's own search, separate from the Roof region's 7.8 %.
- **Only mocked:** the controls themselves and one example recipe, "Old town, warm roofs", which
  holds settings from the real run.

## Appendix: feature-to-screen map

Every capability in the 0.3.0 feature list, where it is today and where it lives in Safelight.
"On the canvas" is shown (drawn on a screen), named (only mentioned) or not drawn. A cell that
starts "Proposed:" is a place the owner decides (decision 8).

### Projects and folders

| Capability | Today | In Safelight | On the canvas |
|---|---|---|---|
| Install (Windows, Linux, macOS, pipx) | Getting started › Install | Proposed: unchanged, outside the app screens | not drawn |
| First launch: start screen, Esc and back arrow | Getting started › First launch | Projects (start screen); Esc and back go up one level | shown |
| Light or dark, photo on mid grey | Getting started › First launch | Settings (unchanged); Proposed: a light variant of Safelight after approval (decision 7) | named |
| Two ways to work (Automatic edit, Photo editor, plus Guided workspace) | Getting started › Two ways to work | Merged: one project workspace of Projects, Folder, Photo | named |
| Start screen with two choices | Start | Projects; the two choices become "Edit a folder automatically…" and "Open a photo…" | shown |
| Gear, Tools and Share in the top bar | Start | Projects › top bar: Tools menu, Settings (gear), Share | shown |
| Open photo, Open folder | Automatic edit; Guided workspace › Open photo, Open folder (merged) | Projects › Open a photo…, Open a folder… | shown |
| Recent folders | Automatic edit; Guided workspace (merged) | Projects › project list | shown |
| Try a sample set | Guided workspace | Proposed: Projects › Open a folder… menu | not drawn |
| Readiness card for SAM 3 | Guided workspace | Proposed: Projects › card above the project list, linking to Settings | not drawn |
| Four editing steps on the workspace start | Guided workspace | Merged into the three levels (Projects, Folder, Photo) | named |
| Reopening a folder restores selection, changes, undo and redo | Guided workspace | Projects › project list (open a project) | named |
| Choose folder again after a restart | Guided workspace | Proposed: Projects › on the project row | not drawn |
| Drag and drop, or file picker in a browser | Guided workspace | Proposed: Projects, drop onto the list | not drawn |
| Edit a folder automatically, originals listed, Run AI Edit & export | Automatic edit | Projects › "Edit a folder automatically…" sheet | shown |
| Simple, Auto or saved Style for a run | Automatic edit | Projects › sheet › style; Folder › folder inspector › style | shown |
| Match a reference photo in a run | Automatic edit | Looks › Styles › Match a reference (also in the sheet's style choice) | named |
| Auto evens the folder out (Consistency) | Automatic edit; Folder › Edit N photos; How an edit is made › Shoot consistency (merged) | Folder › folder inspector › consistency | shown |
| Photo with a saved manual stage must be finished in the photo editor | Automatic edit | Proposed: Folder › selected photo inspector › Open as a photo, with a note in the status line | not drawn |
| Result tiles: twelve, then Show all N photos | Automatic edit | Folder › grid (all photos, paged) | shown |
| Before on a result tile | Automatic edit | Folder › Original/Edited toggle | shown |
| Why on a result tile | Automatic edit | Folder › selected photo inspector › the "why" notes | shown |
| Photo name opens it in the editor | Automatic edit | Folder › selected photo inspector › Open as a photo | shown |
| Photos per scene; Check the scene of N photos | Automatic edit | Folder › Scene filter and Needs review; Set scene | shown |
| Resume after a stop: Finish it, Forget it | Automatic edit; Folder › Edit N photos (merged) | Proposed: Folder › status line banner with Finish it and Forget it | not drawn |
| Photo grid with status dots; RAW and JPEG count as one | Folder | Folder › grid | shown |
| 100 photos per page | Folder | Folder › grid (paging) | named |
| Look, Strength for the whole folder | Folder › Side panel | Folder › folder inspector › look | shown |
| Kind of photo | Folder › Side panel | Proposed: Folder › folder inspector, beside style | not drawn |
| What to change in every photo (one sentence) | Folder › Side panel | Proposed: Folder › folder inspector, a text field | not drawn |
| Export as (preset: format, size, name, subfolder) | Folder › Side panel | Folder › folder inspector › export preset; the automatic sheet takes it from Settings › Output | shown |
| Edit N photos | Folder › Side panel | Folder › folder inspector › Edit N photos | shown |
| Find ("snow lake") | Folder › Choosing photos | Folder › Find | shown |
| Tick boxes; Shift-click a range; picks survive paging | Folder › Choosing photos | Folder › grid tick boxes, Tick all in view, "N ticked" and Clear; Shift-click ticks a range | shown |
| Capture-time groups | Folder › Choosing photos | Proposed: Folder › grid grouping when photos have timestamps | not drawn |
| Review (flagged or failed photos) | Folder › Choosing photos | Folder › Review next | shown |
| Scene note on each tile (a guess, from neighbours, unsure, set by you, not exported yet) | Folder › Scenes | Folder › selected photo inspector › scene | named |
| Hover a tile for the sentence and Simple or Auto | Folder › Scenes | Proposed: Folder › tile hover | not drawn |
| Scene filter; Unsure first | Folder › Scenes | Folder › Scene filter | shown |
| Set scene, with Undo | Folder › Scenes | Folder › selected photo inspector › Set scene with Undo | shown |
| Status filters | Folder › Scenes (Show) | Folder › All / Needs review / Failed | shown |
| Recipes applied to ticked photos | Folder › Recipes and plans | Folder › folder inspector › recipes | shown |
| Plan a mixed folder; Apply plan; first match wins | Folder › Recipes and plans | Folder › folder inspector › Plan a mixed folder | shown |
| Recipe names on each tile | Folder › Recipes and plans | Proposed: Folder › grid tile badge | not drawn |
| Failed files and missing objects listed in the plan | Folder › Recipes and plans | Folder › folder inspector › Plan; Needs review filter | named |
| Progress, Pause, Cancel; stopped run resumes | Folder › Edit N photos | Folder › status line | shown |
| Failed or look-at-this photos listed; one bad photo never stops the rest | Folder › Edit N photos | Folder › Needs review and Failed filters; status line counts | shown |
| Per-photo looks, intensity, reference choices apply in a run | Folder › Edit N photos | Proposed: Folder › selected photo inspector | not drawn |
| Run summary and export folder | Share sheet; Automatic edit | Folder › status line: counts, time, export folder, Show exports | shown |

### One photo

| Capability | Today | In Safelight | On the canvas |
|---|---|---|---|
| Open one photo | Photo editor; Guided photo (merged) | Photo; opened from Projects, Folder or Open a photo… | shown |
| Click a tile, arrows and filmstrip move between photos | Guided photo; Photo editor › Photos (merged) | Photo › filmstrip of the folder; Left/Right | shown |
| Tool choices left, or along the bottom on a narrow screen | Photo editor | Photo › left tool rail (bottom on narrow screens) | shown |
| Preview AutoEdit, Resume guided edit, Run AI Edit | Guided photo; Photo editor › AI Edit (merged) | Photo › AI Edit | shown |
| Photo in the review queue opens on its edit, with the reason | Guided photo | Photo › AI Edit; reason from Folder › selected photo inspector | named |
| Quick preview, then sharp preview up to 2560 pixels | Guided photo › Preview and before/after | Proposed: Photo › stage (no control) | not drawn |
| Hold B to see the original | Guided photo › Preview and before/after | Photo › stage › Original | shown |
| Before / after divider, arrow keys, Home and End | Guided photo; Photo editor › Adjust, AI Edit, Learn (merged) | Photo › stage › Before-after | shown |
| 100% preview | Guided photo | Photo › stage › 100% | shown |
| Inspect at 100% (full resolution, current edits) | Photo editor › Adjust | Photo › stage › 100%; Proposed: same control, full-resolution mode | named |
| Native detail crops (original and edited at full resolution) | Guided photo › Native detail | Proposed: Photo › stage › 100% | not drawn |
| Whole photo adjustments (seven sliders; zero is the baseline) | Guided photo | Photo › Light | shown |
| Undo, Redo | Guided photo › Whole photo adjustments | Photo › top bar Undo, Redo; Light | shown |
| Reset photo | Guided photo › Whole photo adjustments | Photo › Light › Reset photo | shown |
| Pick something grey (white balance) | Guided photo | Photo › Light › Pick something grey | shown |
| Edited and original stage views | Guided photo; Photo editor | Photo › stage: Edited / Before-after / Original | shown |
| Masks view | Guided photo › Masks | Photo › stage › Masks | shown |
| Say what to change (typed sentence) | Guided photo | Photo › "Say what to change" bar | shown |
| Amounts as numbers; percent and stop rules; 0.75 stop limit with "held back" note | Guided photo › Say what to change | Photo › "Say what to change" bar; held-back note in AI Edit › Your changes | named |
| Pick one of several by side ("the boat on the right") | Guided photo › Say what to change | Photo › "Say what to change" bar | named |
| Mark an oval and say what changes there | Guided photo › Mark | Photo › Mark, beside the "Say what to change" bar | shown |
| Mark without SAM 3 is an area | Guided photo › Mark | Photo › Mark (unchanged behaviour) | not drawn |
| Changes list: switch off, Amount, remove, total, Undo | Guided photo › Changes | Photo › AI Edit › Your changes | shown |
| Local style: Simple, Auto, saved Style | Photo editor › AI Edit | Photo › AI Edit › Style (Simple / Auto / Your style) | shown |
| Auto strength (0 to 150 %) | Photo editor › AI Edit | Photo › AI Edit › Auto strength | shown |
| Scene: detected scene, Detect automatically, Undo | Photo editor › AI Edit | Photo › AI Edit › Scene with Set scene | shown |
| An individual change can be adjusted, turned off or undone | Photo editor › AI Edit | Photo › AI Edit › Your changes | shown |
| Copy to similar (tone, colour, white balance, detail) | Guided photo › Copy to similar | Photo › AI Edit › Copy to similar | shown |
| Crop and straighten (aspect ratios, movable crop, angle) | Guided photo › Crop & straighten | Photo › Crop: aspect ratios, angle, edges, Draw crop on photo | shown |
| Rotation trims empty edges; same framing in preview, save and batch | Guided photo › Crop & straighten | Photo › Crop (unchanged behaviour) | named |
| Crop arrow keys | Keyboard shortcuts | Photo › Crop; keys kept | named |
| Open a RAW file (CR2 and others) | Photo editor › CR2 RAW | Projects › Open a photo…; RAW developed at preview size, then full size | named |
| Saved manual stage restored if a browser copy is cleared | Photo editor › CR2 RAW | Proposed: Photo › edit strip, a "pick the same original" prompt | not drawn |
| Manual settings saved with the project | Photo editor › Adjust | Photo › edit strip (Your changes, Fine-tune stage) | shown |
| Edit strip and exports use full-size pixels | Photo editor › Adjust | Photo › edit strip; Export… | shown |

### Regions

| Capability | Today | In Safelight | On the canvas |
|---|---|---|---|
| Objects & selections and Isolate (found regions) | Guided photo › Targeted edits; Photo editor › Isolate (merged) | Photo › Regions | shown |
| Find an object ("jacket") | Guided photo › Targeted edits | Photo › Regions › Find an object | shown |
| Object not found stays missing; no mask invented | Guided photo › Targeted edits; How an edit is made › Open-vocabulary regions | Photo › Regions › "not in this photo" rows; AI Edit › lines for things not found | shown |
| Run lists what was not looked for and typed instructions that found nothing | How an edit is made › Open-vocabulary regions | Photo › AI Edit › lines for things not found | shown |
| Select a found region | Guided photo; Photo editor › Isolate (merged) | Photo › Regions › region list with coverage | shown |
| Seven controls per region | Guided photo › Targeted edits | Photo › Regions › seven region sliders; Reset this object | shown |
| What AutoEdit did there; your change; brightness before and after | Guided photo › Targeted edits | Photo › Regions › the selected region | shown |
| Add and Subtract brushes (undoable strokes) | Guided photo; Photo editor › Isolate (merged) | Photo › Regions › Add to selection / Subtract, brush size | shown |
| Place an area on the photo | Photo editor › Isolate | Photo › Regions › Choose in photo; Mark covers ovals | named |
| Overlay of the affected area | Photo editor › Isolate | Photo › Regions › Show all, Mask only | shown |
| Stub without SAM 3 is approximate (sky, subject, skin, foliage, water only) | Guided photo; How an edit is made | Proposed: Photo › Regions, a note when SAM 3 is not set up | not drawn |
| Unfamiliar names reported as not found, never faked | How an edit is made › Open-vocabulary regions | Photo › Regions › "not in this photo" rows | shown |
| Regions found, with coverage, in the folder | Folder; Automatic edit › Why | Folder › selected photo inspector › regions found with coverage | shown |

### Looks, styles and recipes

| Capability | Today | In Safelight | On the canvas |
|---|---|---|---|
| Look (packaged looks, strength) | Folder › Side panel; How an edit is made › Looks | Looks › Looks gallery, strength; Photo › AI Edit › Look with strength | shown |
| Type a mood ("warm sunset, moody") | How an edit is made › Looks | Proposed: Looks › Looks tab, text field beside the gallery | not drawn |
| Palettes (cool blue, teal and orange, and others) | How an edit is made › Looks | Proposed: Looks › Looks gallery | not drawn |
| Surprise me (six looks on a photo) | Folder › Side panel; Learning › Variant engine (merged) | Looks › Looks › Surprise me | shown |
| Compare looks | Guided photo › Compare looks | Looks › Looks › rendered gallery | shown |
| Grain and .cube LUT | How an edit is made › Looks; Settings › Look extras | Looks › Looks › grain, LUT | shown |
| Save as a look; Import; Export; Make a card; Make a LUT (.aelook files) | Tools › Looks; Learning › Look files (merged) | Looks › Looks tab | shown |
| Simple, Auto, a Style saved from your photos | How an edit is made › Styles; Photo editor › Local style (merged) | Looks › Styles; Photo › AI Edit › Style | shown |
| Auto strength | How an edit is made › Styles | Looks › Styles › Auto strength | shown |
| Save a Style from your finished photos | Learning › A Style saved from finished photos; Tools › Your style | Looks › Styles › Your style; the form stays in Tools › Your style | named |
| Match a reference and matching strength | Guided photo › Compare looks and Match a reference; How an edit is made › Reference matching (merged) | Looks › Styles › Match a reference with matching strength | shown |
| Recipes: Save current settings | Guided photo › Recipes | Looks › Recipes › Save current settings; Photo › AI Edit › Save as recipe | shown |
| Apply a recipe | Guided photo › Recipes; Folder › Recipes and plans (merged) | Looks › Recipes; Folder › folder inspector › recipes | shown |
| Recipe export and import as JSON | Guided photo › Recipes | Looks › Recipes › Import JSON, Export JSON | shown |
| Reapplying a recipe replaces its entry | Guided photo › Recipes | Looks › Recipes (unchanged behaviour) | not drawn |
| Recipe conditions (scene, up to three tests) and fallback last | Folder › Recipes and plans | Looks › Recipes › saved recipes with conditions | shown |
| Recipe order | Folder › Recipes and plans | Looks › Recipes › recipe order | shown |
| Each destination finds its own objects | Guided photo › Recipes | Looks › Recipes (unchanged behaviour) | not drawn |
| Safety limits and review marks (banding, darkness, clipping, colour cap) | How an edit is made › Safety limits | Photo › Explain › what was held back; Folder › Needs review | named |
| Shoot consistency (at most 0.15 EV) | How an edit is made › Shoot consistency | Folder › folder inspector › consistency | shown |

### Fine-tune (LightCraft)

| Capability | Today | In Safelight | On the canvas |
|---|---|---|---|
| Adjust: LightCraft controls (tone curve, mixer, colour wheels, crop, masks, spot tools) | Photo editor › Adjust | Photo › Fine-tune: the embedded editor opens in a bay over the stage | shown |
| Heal and Clone spot tools; sidecar records spots | Photo editor › Adjust | Photo › Fine-tune (inside the editor) | named |
| First-visit download of the web editor (about 75 MB), then offline | Getting started; Photo editor › Adjust | Proposed: Photo › Fine-tune, a prompt the first time it opens | not drawn |
| Return to Adjust after AI Edit to see manual work on top | Photo editor › Adjust | Photo › edit strip: Original → AutoEdit → Fine-tune | shown |
| Before / After in Adjust | Photo editor › Adjust | Photo › stage › Before-after (merged with the guided divider) | shown |
| Crop inside LightCraft | Photo editor › Adjust | Photo › Fine-tune (inside the editor), beside the Crop tool | named |

### Explain and learning

| Capability | Today | In Safelight | On the canvas |
|---|---|---|---|
| How it was done: mask, one line per tool, what was held back, steps turned off | Guided photo › How it was done | Photo › Explain | shown |
| Learn: steps for this photo, compare a step | Photo editor › Learn | Photo › Explain › AutoEdit's steps, compare with the step before | shown |
| Try it yourself (practice sliders; never exported) | Guided photo › Try it yourself; Learning › Teaching mode (merged) | Photo › Explain › Try it yourself | shown |
| Teaching mode: one step at a time with short lessons | Learning › Teaching mode | Photo › Explain › what each step does | shown |
| Good and Not good buttons (ratings for training) | Guided photo › Ratings for training; Learning › Review labels | Proposed: Photo › Explain, shown only when the Settings option is on | not drawn |
| Review labels with tags (too dark, too blue, banding, good style) | Learning › Review labels | Proposed: Photo › Explain, beside Good and Not good | not drawn |
| The sidecar "why" notes | How an edit is made › The sidecar | Folder › selected photo inspector; Photo › Explain | shown |
| Style from your edits (history, suggest) | Learning › Style from your edits | Settings › Output › history (unchanged); `style suggest` stays command line | not drawn |
| Calibrate (vote on pairs) | Learning › Calibrate | Tools › Calibrate (unchanged) | named |
| Dataset builder, Aesthetic critic, Recipe predictor | Learning; Tools › Training | Tools › Training (unchanged); recipe predictor stays in Settings › Edit engine | named |

### Cloud and privacy

| Capability | Today | In Safelight | On the canvas |
|---|---|---|---|
| Ask Gemini (up to six adjustments; Apply selected) | Guided photo › Ask Gemini; Photo editor › Ask Gemini (merged) | Photo › Ask Gemini › Ask; proposals land in AI Edit › Your changes | shown |
| What is sent (thumbnail up to 512 pixels, numbers) and never sent | Privacy and safety › Ask Gemini | Photo › Ask Gemini › what is sent and never sent | shown |
| Key and explicit consent, held for the page session | Settings › The Gemini key; Privacy and safety | Photo › Ask Gemini › key field, consent tick | shown |
| Suggestions are proposals; a failed request leaves the local edit as it was | Photo editor › Ask Gemini | Photo › Ask Gemini (unchanged behaviour) | not drawn |
| Request a fresh suggestion if the photo changed | Guided photo › Ask Gemini | Proposed: Photo › Ask Gemini, a "ask again" note | not drawn |
| Local by default; full-resolution pixels never leave | Privacy and safety | Photo › top bar "On this Mac" | shown |
| Paths that use the network (cloud decider, Ask Gemini, editor download, SAM 3 setup) | Privacy and safety | Settings › Privacy (unchanged); Ask Gemini and Fine-tune prompts | named |
| Copy-only tools never touch originals | Privacy and safety | Tools (unchanged) | named |
| Models predict sliders only; same safety checks | Privacy and safety | Proposed: Photo › Explain, a footnote | not drawn |
| The app stays on the loopback address | Privacy and safety | Unchanged | not drawn |

### Export and sharing

| Capability | Today | In Safelight | On the canvas |
|---|---|---|---|
| Export / Save this photo (full size, with sidecar) | Photo editor › Export; Guided photo › Save this photo (merged) | Photo › top bar › Export… | shown |
| Sidecar .autoedit.json beside every export | How an edit is made › The sidecar | Folder and Photo exports; read in the "why" notes | named |
| Photo with manual adjustments must be exported from the photo editor | Photo editor › Export | Proposed: Photo › Export… and a flag on that photo in Folder | not drawn |
| Export presets | Folder › Side panel; Settings › Output | Folder › folder inspector › export preset; Settings › Output | shown |
| Output formats (JPEG, 16-bit TIFF, WebP, PNG) | Platforms and requirements | Proposed: Photo › Export… and Settings › Output | named |
| Export metadata (keep, shareable, none) | Privacy and safety › Export metadata | Settings › Output (unchanged) | named |
| Never writes an export over its source photo | Command line | Unchanged | not drawn |
| Show exports | Share sheet | Folder › status line › Show exports; Share | shown |
| Share sheet (Check before sharing, edit declaration, keyword files, gallery) | Share sheet; Privacy and safety | Share in the top bar (unchanged content) | named |

### Tools, Settings and shortcuts

| Capability | Today | In Safelight | On the canvas |
|---|---|---|---|
| Tools screen | Tools | Tools menu in the top bar (unchanged content) | named |
| Pick keepers | Tools; Learning › Pick the keepers | Tools › Pick keepers (unchanged) | named |
| Merge frames | Tools; Learning › Merge frames | Tools › Merge frames (unchanged) | named |
| Choose a subset | Tools; Learning › Culling | Tools › Choose a subset (unchanged) | named |
| Looks tool | Tools | Merged: the Looks screen's Looks tab; entry kept in Tools | named |
| Your style tool | Tools | Tools › Your style (unchanged); selection in Looks › Styles | named |
| Calibrate and Training tools | Tools | Tools (unchanged) | named |
| Settings sheet and its groups | Settings | Settings (gear) in the top bar (unchanged content) | named |
| Appearance dark surround; Show setting descriptions | Settings | Settings (unchanged); Show setting descriptions brings back the help text Safelight hides by default; Proposed: a light variant after approval (decision 7) | named |
| Batch › Consistency | Settings | Settings; also in Folder › folder inspector › consistency | shown |
| Batch › Same white balance, Colour report | Settings | Settings (unchanged); Folder inspector points there | named |
| Save photo ratings for training | Settings | Settings (unchanged); turns on Good and Not good | named |
| Object selection setup (packages, licence, model; sizes) | Settings › Object selection setup | Settings (unchanged); readiness card Proposed on Projects | named |
| Keyboard shortcuts (? shows the list) | Keyboard shortcuts | Reached from the top bar (unchanged); keys such as M, B, Ctrl/Cmd+S map to Mark, Original, Export | named |
| Command line (all commands, options, examples) | Command line | Unchanged | not drawn |
| Decode steps, formats and scene recognition | How an edit is made | Unchanged engine; formats under Platforms | not drawn |
| Platforms, GPU, optional extras, SAM 3 licence, input formats, honest limits | Platforms and requirements | Unchanged, outside the screens | not drawn |

### Merged or renamed

- Start screen → Projects
- Automatic edit → "Edit a folder automatically…" sheet, then Folder
- Guided workspace and Folder view → Projects and Folder
- Guided photo and Photo editor → Photo
- Preview AutoEdit, Run AI Edit → AI Edit
- Local style → Style (Simple / Auto / Your style)
- Changes → Your changes
- Whole photo adjustments → Light
- Objects & selections, Isolate → Regions
- Crop & straighten → Crop
- Adjust (LightCraft) → Fine-tune
- How it was done, Learn, Try it yourself → Explain
- Before / after, Before, Hold B, Masks → the stage views Edited / Before-after / Original, Masks
- Save this photo, Export → Export…
- Recipes panel and Folder recipes → Looks › Recipes
- Compare looks, Surprise me → Looks › Looks gallery
- Match a reference photo, Match a reference → Looks › Styles › Match a reference
- Review → Review next; Photos → filmstrip of the folder

### Open questions for the owner

The questions the map raised are decisions 2 to 8 in [What the owner decides](#what-the-owner-decides).
