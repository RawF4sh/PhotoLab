# Changelog

All notable changes to this project are documented here. Format follows
[Keep a Changelog](https://keepachangelog.com/); this project uses [SemVer](https://semver.org/).

## [Unreleased]

### Added

- **Generate a new version** on the Photo screen, under Gemini (F152). Gemini's image model makes a new
  picture from your edit and a prompt you write; AutoEdit then carries that change onto the full-size
  photo on this computer, and you save the result as a new file. Each request is paid on your own key,
  needs its own tick, and sends one copy of at most 2560 pixels without metadata. The key is typed for
  the session, never read from the environment and never stored. At most 10 requests an app session.
  The full-size step needs OpenCV (`autoedit[accel]`); the installers do not carry it yet. The Gemini
  client and the transfer engine come from the owner's PhotoLab editor.

## [0.4.3] — 2026-12-17

### Changed

- Without SAM 3 the app now shows the way to it (F151). Every photo edited without it reads "rough regions",
  with **Set up object selection** beside it; the same button is on the Projects page and, after a run that
  asked for a thing by name, in Folder's result line. When the setup is done, the open photo is edited again
  with SAM 3 by itself, except a preview that Cloud refine would bill.

### Fixed

- The app said "No car was found in this photo" when it had never looked (F151). Without SAM 3 it looks only
  for foliage, skin, sky, subject and water. Any other name now reads "not looked for", with that reason, in
  Photo, Explain, Regions, adjustment layers and Folder. A thing SAM 3 did find but that is smaller than a typed change
  needs (0.3 % of the picture) now reads "too small" instead of "not found", in the app and in the command line's notes.
  No edit changes.

## [0.4.2] — 2026-12-16

### Fixed

- Without SAM 3, warm rock and dry grass no longer make a photo one "of people" (F149). The built-in finder
  knows skin only by its colour, and more than half of the mountain photos in our test sets were edited with
  the rules for people. Now that colour decides no scene and gets no automatic edit. Without SAM 3 a portrait
  is not recognised either: choose the scene "people" for it (`--scene people`) and its skin is edited as
  before. A skin mask you brushed counts as found. Edits with SAM 3 are unchanged.

## [0.4.1] — 2026-12-16

### Fixed

- Without SAM 3, an edit could leave a faint oval in a smooth sky (F148). The built-in finder cannot find a
  subject: it takes an oval in the middle of every frame, and the automatic edit changed the picture
  inside it. With a saved style, the land was edited around it. Now no rule edits that oval, and the sky
  and the land are edited whole. Your own changes to "subject" still apply; made with the region's sliders,
  they now leave out the parts of the oval that are sky, skin, greenery or water. Edits without SAM 3 look
  slightly different in the middle of the frame. Edits with SAM 3 are unchanged.

## [0.4.0] — 2026-12-16

One darkroom workspace, Safelight: Projects, Folder and Photo in place of the Automatic edit, the
Guided workspace and the Photo editor. Photo opens in Studio, with editable adjustment layers, and
an export can go on to Artwork for type, paint, placed images and layered PSD files. RAW files come
out brighter, closer to the camera's own picture. The automatic edit of a JPEG is unchanged: every
other new engine setting below is off unless you turn it on.

### Added

- A fit that holds without a price (F138, ticket 38, Auto only): `auto.toml` gets a `[fit]` table. `hold = "range"` asks nothing of a measure that starts inside its goal's range (no control is spent holding it where it began; one an earlier control carried out is brought back to the range edge); `loss = "width"` counts each distance in widths of the measure's own range (measured and not kept: the packaged value is `"plain"`, which reaches further toward contrast on the 31 daylight photos). Absent table or the values `"start"` and `"plain"` are the fit as before, to the bit; a saved Style's fit ignores the keys. The loader refuses any other key or value, and a `fit` that is not a table. Auto is unreleased (behind `auto_unreleased`): no default pixel changes; Simple is untouched.
- A limit for regions that touch (F138, ticket 39, Auto only): `neighbour_ev` under `[limits.landscape]` in `auto.toml` (0 to 6 stops; absent means no limit) leaves two regions that share an edge no further apart in exposure than that, the region Auto lifted giving way; a gap the rules left is not touched. The sidecar's `audit.auto.neighbours` records each pair's gaps when the key is set. A saved Style ignores it. No default pixel changes; Simple is untouched.
- Soft edges that follow the picture (F136, opt-in): `--adaptive-feather` / `adaptive_feather = true` feathers a region's edge as before where it lies on an edge of the photo and much wider where the photo has none, so a strong edit on a sky or a land area leaves no seam; the five keys are under `[masks]` in `rules.toml`. On the 60 stress photos the sky's median clean step went from half a stop to one and a half in the prototype. Off by default: no pixel changes. Not offered in the app. With the setting on and a rule set that lacks its `[masks]` keys, the run now stops with an error instead of feathering as before.
- The knee follows the lift (F134, opt-in): `--knee-follows-lift` / `knee_follows_lift = true` widens the highlight knee with the lift that goes past a photo's headroom (a rule, no new op math), so brightened highlights keep room under white and more texture instead of clipping. Off by default: no pixel changes.
- Measured noise (F140, opt-in): `--measured-noise` / `measured_noise = true` makes the noise reduction and sharpening rules read the luma noise measured in the photo (and the whole planned lift, the shadow lift included) instead of its EXIF ISO, so a file with no ISO is decided by its grain. Every sidecar now shows the new `global_stats.noise_levels` (0 when not measured: a picture handed in by the app, or a RAW half-size development). The noise estimate moved to `stats.py`; the inspector uses the same one. Off by default: no pixel changes. Not offered in the app.
- Simple's fault check (F132, opt-in): `--fault-check` / `fault_check = true` judges each finished photo with the pixel check and blends a failing edit back toward the original until it passes; the sidecar's `audit.fault_check` and one note say what failed and how much was kept. Photos with your own edits are reported, never pulled back. Off by default: no pixel changes.
- The contact sheet and blind-test tools read a `run.toml` in an arm's configs folder as the run file, so a sheet arm can switch on settings such as `denoise` that a configs folder alone cannot.
- `scripts/engine_report.py` (F131), a measuring tool for the engine's own development. It
  builds photo sets as folders of links, pins and verifies exports, collects and compares runs,
  and replays Auto. Three more sub-commands: `attribute` names the edit step behind each failing
  pixel check (F134); `masks` measures whether a mask holds when the picture is mirrored or the
  RAW file is swapped for its JPEG; `stress` measures the strongest regional exposure a mask
  carries before an edge check fails. None of them changes the product.
- `scripts/tone_report.py --out DIR` with a relative folder no longer marks every photo as an error.
- **Artwork** opens on a current AI or Fine-tune export. Compose editable type, paint and
  placed images, sample colours, resize and rotate layers, and use seven blend modes. Save
  locally, export a PNG or layered 8-bit PSD, and place compatible RGB PSD pixel layers.
- **Layer groups** keep related artwork together. Move, scale, rotate, duplicate or hide a
  group in one step. Navigate the stack with the keyboard. Compatible PSD files retain
  a single level of Pass Through folders. Drag layers between folders or use the Group field.
- **Regions** explains missing masks using the active score and area limits. A repeated search
  reuses the selected result without writing an empty adjustment into the project.

- Search the keyboard reference, reassign nine tool letters, check for conflicts or reset the
  Photoshop-style preset. X switches between Brush and Erase. Ctrl/Cmd+D clears the selection.
- **Tools → Your style → Check pairs** counts candidates before loading a model or saving a Style.
  It reports the minimum still needed. Saving checks the actual scenes and alignment.
- Photo opens in **Studio**. A tool rail, a local RGB histogram, **Properties**, **History**
  and an edit stack surround the picture. **Compare** and **Focus** temporarily hide the panels.
  The Photoshop-style preset adds F for Focus and Ctrl/Cmd+Shift+N for a new adjustment layer.
- Add, rename, disable or delete adjustment layers for a whole photo or a detected region.
  Correct a selection with Brush and Erase, or ignore and restore the mask. The same changes
  follow the photo through project save, preview, Folder and export.
- **Gentler night shadows** is an optional trial under Image quality and `--gentle-nights`.
  It starts off and preserves the existing review checks.

- Choose **Settings → Keyboard shortcuts…** or press **?** for a Photoshop-style preset.
  The new keys select regions, adjust mask brushes, crop, zoom and pan. Ctrl/Cmd+S saves the
  project and Ctrl/Cmd+Shift+S opens Export. AutoEdit's original keys remain the default.

### Changed

- **RAW files are brighter by default** (F146). `raw_mode` is now `preview_ev_headroom`: a RAW file is
  lifted toward the brightness of the camera's own picture, as far as its highlights allow. A lifted photo
  keeps its depth: the curve rule now counts the lift (`decode_ev` in the sidecar's `global_stats`). JPEGs,
  and RAW files with no room for a lift, are unchanged. A RAW photo edited by hand in an earlier version may
  open brighter, with its sliders as they were. `raw_mode = "none"`, `--raw-mode none` or RAW method: None in Settings gives the old result.
- "Recover blown highlights" works with the new RAW default: a photo that gets no lift is developed and
  recovered as before.
- Seven tuning values of the pipeline moved out of the code into config, at today's values, so no
  pixel changes: the banding remedy (`[banding.remedy]` of `rules.toml`: the two damping strengths,
  the two score caps and the long edge the banding is measured at), the neutral allowances of
  `[guard]`, the finish strength and midground band of the new `[reference]` table, and `lift_cap`
  of `[auto]` in `auto.toml`. A file without the keys keeps the old values.
- SAM 3's three thresholds (`score_threshold`, `mask_threshold`, `side_share`) now live in
  `[segmenter.sam3]` of `configs/concepts.toml`, at today's values. The mask cache keeps its file
  names at those values and takes another name when one changes.
- The interface is set in **Instrument Sans**, its numbers and file names in **Geist Mono**. Both
  ship inside the app (and the installers' notices) under the SIL Open Font License 1.1; nothing is
  loaded from the network, and the system fonts remain the fallback.
- **Edit a folder automatically…** is a sheet on Projects, not a screen: it starts on the open
  folder, lists every original and runs the same local-only job. **Folder** follows the run, also
  after a reload, and shows its results; a photo opened afterwards starts from the run's style. The
  Automatic edit result screen and the `#/automatic` and `#/edit/N` addresses are gone (they lead to
  Projects and Photo). In the default preset Ctrl/Cmd+O opens a folder. The app has three levels, **Projects**,
  **Folder** and **Photo**.
- On Projects, a card from before this version shows only **Open project**, card buttons name their
  folder to a screen reader, and card pictures are asked for again after a restart.
- One start screen, **Projects**, replaces the two-choice start, the Guided workspace start and the
  Photo editor start. A card per recent folder shows pictures, counts and scenes, with **Open
  project**, **Continue with** the last photo and **Show folder**; beside them are the three ways in
  and what this computer has ready. Esc from Folder goes to Projects. Opening a companion JPEG of a
  RAW pair gives it its own tile from any way in. The old `#/workspace` and `#/editor` addresses
  lead to Projects.
- On Folder, the panel on the right holds the folder's settings, the ticked photos or the one photo
  you selected. A click now selects a tile; a second click opens it, and Esc clears the selection.
  The photo form shows its scene and confidence, **Set scene**, why it looks like this, the regions
  found with brightness before and after, and the photo's own choices. The folder form gained
  **Style** and **Consistency**. **Set scene** moved from above the grid into the panel, and the
  scene line moved off the tiles. `GET /api/v1/why` also returns `confidence`, `regions` and
  `missing`.
- On Folder, each photo is shown whole with its name under it, and only a photo that needs review,
  failed or is being edited has a mark. Above the grid are **Tick all in view**, the chips **All**,
  **Needs review** and **Failed**, **Find by what is in the photos** (moved from the top bar),
  **Original | Edited** and **Review next**. A new folder starts with no photo ticked (a saved one
  with all ticked opens with none) and **Edit N photos** then takes all of them; applying or planning
  recipes still needs ticks. The status line moved to the bottom and gained **Show exports** and the
  time a run took. The "Start with one photo" strip is gone.
- Photo follows Settings from every way in. If cloud refine is on, a photo opened through **Photo
  editor** now sends the thumbnail and numbers on **Run AI Edit**, each change, **Explain** (or a
  click on a step; one more call), the first uncropped view of a cropped or rotated photo (one more
  call) and export; before, it stayed on the computer. Typed sentences the built-in reader cannot
  read go to the cloud sentence reader when Settings says so. An export is a fresh cloud decision and
  may differ from the preview, and **Copy to similar** is refused after it. Arriving on a photo or
  turning cloud refine on sends nothing, other changes of view send nothing, an unticked **Allow
  cloud refine** keeps Photo and Folder's **Edit N photos** local even when the server's environment
  allows the cloud, an export waits for **Run AI Edit** as the preview does, and Looks pictures and
  practice always use this computer's rules. The default settings are still local.
- On Photo, **Looks** has three tabs. **Looks** draws the six-per-page gallery in the panel (the
  look picker sheet is gone), with **Surprise me**, **Use for all N photos**, the folder's intent,
  palette, grain and LUT rows, and the look files. **Styles** has the Styles, the strength, **Match
  a reference** and your saved Styles. **Recipes** shows the recipes themselves; **Save as recipe…**
  opens it.
- On Photo, **Fine-tune** shows LightCraft in a bay with a dashed edge, with its version, one way
  out (**Done, back to AutoEdit**) and, while it opens, this photo's stages and its limits. Its
  setup page uses the app's dark colours and says "Fine-tune" instead of "Photo editor". The notice
  in AI Edit reads **View with Fine-tune**. Loading, saving, export and undo are unchanged.
- On Photo, **Explain** is one form from every way in: the recorded steps with how far each moved
  the picture and what was held back, your changes, and **Try it yourself**. A new edit strip under
  the photo shows a bar per step, **Yours · N**, Fine-tune and whether the export is current;
  **Link original** moved there. The Good / Not good buttons moved to Explain and gained tags. The
  engine and its pixels are unchanged.
- On Photo, **Regions** shows what was found where it is: the selected region stays lit and outlined
  while the rest dims, each region has a pin on the photo and a row with its colour and coverage, and
  a name that was not found reads "not in this photo". The selected region shows its brightness
  before and after and what AutoEdit did there. **Show all** matches **Masks**. With the stub finder
  there is a **Set up object selection** button. What is found and how brushes work are unchanged.
- On Photo, AI Edit, Light, Crop and Ask Gemini are plain sections. AI Edit has the strength, the
  **Look** and one **Your changes** list, where each typed sentence shows what it became. Light lists
  **What AutoEdit set**. **Ask for suggestions** stays off until you allow it and there is a key.
- On Photo, **Export…** first opens a sheet: what will be exported, **Export as**, where it goes and
  whether the last export is current, then **Export**. Ctrl/Cmd + S exports at once in the AutoEdit preset.
- Guided photo and Photo editor are one **Photo** workspace: a tool rail (AI Edit, Regions, Light,
  Crop, Looks, Fine-tune, Explain, Ask Gemini), the views **Edited**, **Before / after** and
  **Original** with **Masks**, **100%** and **Full resolution…** above the photo, **Say what to
  change** and **Mark** below it, and the filmstrip always shown. **Undo**, **Redo** and
  **Export…** are in the top bar. "Adjust" is now Fine-tune, "Isolate" Regions, "Learn" Explain,
  "Local style" Style, and "Save this photo" Export….
- A photo with an edit of its own opens on it; with cloud refine on it waits for **Run AI Edit**,
  so browsing sends nothing. **Run AI Edit** no longer pins the folder's style on
  the photo, and does not mark an exported photo as changed. Fine-tune entered from a showing edit
  starts from that edit.
- Every screen has the same top bar: where you are, **Folder | Photo** (back to the photo that was
  open last), the screen's own controls, a pill that says edits run on this computer (or **Cloud
  refine on**, which opens Settings), **Share**, **Tools** and Settings. The start screen now has
  Settings. Share and Tools show once a folder is open. In a narrow window the bar stays one row and
  shows symbols in place of some words.
- The dark theme takes the Safelight colours: graphite surfaces, an amber accent and a darker top
  bar. The light theme looks as before.
- The accent colour now marks only what you set, your changes and the main action; pressed buttons,
  current tabs and links are grey. Status marks differ by shape as well as colour, each region mask
  has its own colour, and your ovals and chips carry the accent.
- Settings has **Photo surround** (Theme, Mid grey, Dark) in place of the "Dark surround" tick box,
  and **Show setting descriptions** is remembered.
- **Cloud refine** says when it was not used. A photo that the built-in rules decided, because
  sending was not allowed, there was no working key, the run's call or spending limit was reached
  or the request failed, says so in its sidecar: `decider: "rules"`, no `model`, one note, and one
  word of a fixed list in `audit.llm_fallback`. Before, such a photo could say `decider: "llm"`.
  `run.json` counts these photos and the run prints one line. What is sent to the cloud model is
  unchanged.
- `autoedit adjust` refuses a re-render that would replace the cloud model's edit with the rules'
  edit, and re-renders a photo the rules decided once the model answers again.

### Fixed

- Artwork can draw the photo and later edits even when a desktop window stops delivering
  animation frames. Closing the editor cancels pending redraws.
- Reloading Folder in the same tab restores the completed run's counts and **Show exports**.
  A fresh app session still requires access to the folder.
- Your style skips disabled, zero-strength and cancelled adjustments and counts mask corrections.
  A file cannot serve as its own finished version.
- The reveal evaluation page keeps imported ticks and shows disputes for candidate terms.
  Scoring includes only successful or reusable measurements for the requested files.
- At 100%, Photo keeps the area you were inspecting when the sharper preview arrives.
- Brush size shows the actual starting value of the slider.
- After a reload, **Show export** and the **Edited** grid keep the last export in a preset
  subfolder even when an older JPEG is still in **AutoEdit Exports**. Missing files and
  older copies no longer read as current.
- On Windows, two render workers can no longer overwrite each other's line in the edit history.
- **Edit N photos** keeps a companion JPEG's earlier export and sidecar when editing its RAW
  into the same folder. Each source gets its own file name.
- **Finish it** can retry a photo after a batch stops between writing the image and its notes.
  Folder keeps the existing image and saves the retry under the next free name.
- Folder no longer shows a green **Done** message when a batch has failed photos. If all
  photos fail, the status line says **No photos exported**.
- Changing **Export as** in Folder no longer leaves a hidden companion JPEG's old export
  marked as current when you reopen it.
- When SAM 3 finds none of the requested objects, Regions suggests trying another name or
  drawing an oval. Setup advice stays with the demo finder.
- A region pin stays inside the selection even when several separate objects share one mask.
- Opening a paired JPEG no longer gives it the RAW's export, or vice versa. Reopening a project
  after **Edit N photos** brings back the finished counts and **Show exports** in the same session.
- The automatic folder sheet becomes available again when a pending batch cannot start or finishes.
- Gemini's connection timeout stays within its budget even when two clock readings are identical.
- The Windows installer's `.sha256` ends its line in LF, as the other two do, so `sha256sum -c`
  and `shasum -c` read it on every system. Python wrote it with CR LF on Windows.

## [0.3.0] — 2026-12-09

The first release, on the GitHub release page: the wheel, and an unsigned installer for
Windows, for Linux and for macOS on Apple Silicon. No earlier version was released, so 0.2.0's
changes, further down, ship here too.

### The installers in the release (F69)

- A tag now builds the three installers (macOS, Windows, Linux) and attaches each, with its
  `.sha256`, to the GitHub release. A leg that fails stops the release. The files are unsigned
  until the signing secrets exist.
- The README's Install part offers the Windows installer and the Linux AppImage; the macOS
  `.dmg` is for testers until it is signed.
- The macOS app's bundle identifier is `io.github.rawf4sh.autoedit`, for good: macOS keys the
  window's storage and the app's folder permissions to it.

### What the first CI run found

- The Windows app runs SAM 3 after `autoedit models install`: the build now carries `python3.dll`.
  On Windows, safetensors, tokenizers and psutil load it, because their wheels are built once for
  every Python 3. Before, doctor said "DLL load failed while importing _safetensors_rust". macOS and
  Linux need no such file.
- `scripts/raw_benchmark.py` runs on Python 3.11: one line nested quotes in an f-string in a way only
  Python 3.12 reads. Every file in the repository now compiles on 3.11.
- The page and `autoedit models status` say the SAM 3 packages' size before Install on Windows (about
  0.9 GB) and Linux (about 5.6 GB) as well, measured by the first installer builds. On Linux pip's
  torch brings Nvidia's CUDA libraries, about 3 GB of the download. The Mac's figure is now 1.0 GB
  (it was 0.7 GB, measured in a venv that already had numpy, with an older torch).
- The app's window no longer asks pywebview to stop text selection. The page's security policy
  refused that style anyway, so text was selectable before too, and the Linux window printed the
  refusal as an error.
- `autoedit doctor` (and Check this computer in the app) no longer calls the profile's `projects`
  and `samples` folders "not a config file, ignored": the app makes both itself.
- Every text file AutoEdit and its scripts write or read (the sidecar, `run.json`, XMP, CSV and JSON
  reports) is UTF-8 on every system. Windows used its code page (cp1252), which has no "→": the
  first Windows installer build failed every photo on its sidecar. `tests/test_text_encoding.py`
  keeps every open of a text file naming its encoding.
- Printing never stops the program: where output to a pipe or a file takes a code page without a
  character (cp1252 has no "→"), the character prints as "?". UTF-8 output, as on macOS, Linux and
  a Windows console, is unchanged.
- `scripts/check_public_repo.py --history` accepts `noreply@github.com`, the address GitHub commits
  a pull request's test merge with; before, the privacy scan failed on every pull request.
- Without OpenCV (an installer build, or an install without the `accel` extra) a blur keeps its
  running sums in float64, as OpenCV does. In float32 they strayed up to 8e-5 on a 6000-pixel row,
  under a fiftieth of an 8-bit step, but enough that a weight meant to be 1 or 0 was neither; the
  fallback now lands within 6e-8 of OpenCV, and its peak memory on a 24 MP picture falls from about
  460 MB to 133 MB, for about a tenth more time. With OpenCV nothing changes.

### One render path for the evaluation tools (F77)

- A blind sheet (`scripts/blindtest.py`) and a calibration round (`autoedit calibrate`) now finish
  an edit as an export does: the grain and the straightening an export gets are in the picture you
  vote on. `emit.finish_args` names these steps once, for the export, the contact sheet, the blind
  test and calibrate. Every slot of one photo in a blind sheet is framed alike, so a cut and turned
  slot does not give AutoEdit away. The long edge, the watermark and the metadata stay the
  export's own, and the checks and `metrics.csv` still judge the picture before the finishing steps.
- `scripts/blindtest.py --genre NAME` renders as `autoedit run --genre NAME` does; an unknown name
  is one line, not a traceback.
- `scripts/tone_report.py --out` reads a folder that `autoedit run` or the app wrote: a row per
  export; the run's failures, two sidecars of one photo, and in a folder of `autoedit run` a
  missing sidecar, are errors. Before, it found no rows there and called the run's
  `run.json` a broken manifest. For this, the sidecar of every export now records the SHA-256 of
  its source (`audit.source_sha256`); folders written before keep failing that check, as they did.
- With the defaults (no grain, no straightening) every export and every blind slot is byte-identical.

### Typed amounts and positions in an instruction (F76)

- An instruction may give its amount as a number: "brighten the sky by 20 %", "darken the water
  by half a stop", "brighten the grass by 0.5 ev", "brighten the sky +1 stop", "make the sky 20 %
  more saturated". A percent changes the light for exposure (20 % brighter is log2(1.2) = +0.26 EV,
  20 % darker −0.32 EV) and the op's own scale for the others (saturation +20); a stop changes
  exposure only. A number needs a verb that changes one op ("deepen by 20 %" is refused). It obeys
  the same ceilings as a word: "+1 stop" gives +0.75 EV and the note says it was held back. Before,
  a number was refused, "stop" turned a clause down as a negation, and "0.5" split a clause at its
  point.
- A side picks one of several things: "warm the left tree", "the boat on the right", "the leftmost
  cloud", "the upper lake". Of the things SAM 3 finds by that name that are at least a quarter the
  size of the largest, the one whose middle lies furthest to that side is edited; a lone one only
  when it lies on that half of the frame. The stub finds no separate things, so it does not look
  for a positioned thing and says so. Before, SAM 3 was asked for "leftmost tree" as typed and
  edited every tree.
- `leftmost`, `upper`, `lower` and the other words of the new `[positions]` table now name a side;
  the new `[numbers]` table holds the units and number words. "The left part of the sky" and "the
  top of the mountain" (a part of a thing) stay not understood.
- A run without `--edit` is unchanged: every export is byte-identical.

### App batches that survive a restart (F74)

- A batch of the app (Automatic edit, or **Edit N photos** in the Folder view) keeps a small record,
  `.autoedit-batch.json`, in its export folder while it runs. If AutoEdit closes or stops during the
  batch, choosing the same folder again (Automatic edit) or opening it again (the Folder view) says
  how far it got and offers **Finish it**, which edits the remaining photos into the same folder
  with the same options and the same file names, or **Forget it**. The photos already exported are
  not written again. Before, the batch was lost with the window and a new one started over in a new
  folder.
- A batch that ends, or that is stopped with **Stop**, leaves no record; one that ends with an error
  keeps it. The record holds no key and no consent to a cloud service, and **Finish it** takes
  neither from a record: a batch that used the cloud decider is finished with the rules decider. A
  batch that asks Gemini keeps no record.
- New routes: `GET /api/v1/batches?dir=`, `POST /api/v1/batches/resume` and
  `POST /api/v1/batches/forget`.
- No engine change: every export is byte-identical.

### Before and after, and why, in Automatic edit's result (F73)

- The result of Automatic edit shows a tile per export, twelve first and then **Show all N
  photos**. **Before** shows the original in the export's place, **Why** lists the notes of the
  photo's `.autoedit.json` file (without the names it looked for and did not find, and without the
  export's own lines), and the photo's name opens it in Photo editor. Before, the screen showed at
  most six small exports, and only Auto's photos could be opened from it.
- `GET /api/v1/why?path=<export>` answers what the sidecar beside an export says: its lines, whether
  it is marked for review and why, and its scene.
- No engine change: every export is byte-identical.

### Say only what is true about named things (F72)

- The stub no longer passes its centred oval off as a dress, a suit or a person, nor its foliage
  colours as flowers. With the stub, `--edit "brighten the dress"` wrote "applied to dress" and
  lifted the middle of the frame; now the dress is not found, as every other name the stub does not
  know already was. A default run is unchanged.
- `autoedit run` ends with a line per typed instruction that found nothing (`warning: instruction
  "brighten the lake": lake was not found in any of the 2 photos`), and `run.json` counts each
  instruction's photos (`instructions`), each photo once however many changes the instruction asks
  for. A place reads as a person says it ("the light", not `place:light`). A run on the stub names
  the things it did not look for.
- The Folder view's done line names each typed instruction that found nothing ("lake not found in
  3 photos"). A thing missing from some photos of a folder is not a reason to look at them, so
  their status does not change.
- `autoedit models status` no longer says "setup: nothing is missing" when SAM 3 is installed but
  does not load, and `autoedit doctor` names the package that fails to load (on a Python with a
  broken scipy: scipy) instead of blaming Transformers. When the cached revision of SAM 3 has no
  weights file, `models status` says that instead.

### Test folders are removed after a run

- `tests/run_all.py` removes the temporary folders of the tests that passed when the run ends. It
  left one per test that asked for one, and a developer's `.tmp` had grown to over 120,000 of them.
  A failing test keeps its folder and names it.

### A Style saved from your own edits (F70), off until you save one

- `autoedit style save NAME ORIGINALS FINISHED` measures your finished photos against Simple's
  edit of their originals, per scene and per part of the picture (the frame, the sky, the land),
  and writes a Style into your profile: one goal per scene in `targets.toml`, the Style in
  `styles.toml`. Numbers, the label you typed and the tables' names: no pixels, no file names. In
  the app: Tools › Your style › **Save a Style from your finished photos**, from two folders or
  from the photos of a folder that you finished in Photo editor.
- The Style stands beside Simple and Auto: `--style NAME`, `autoedit styles`, **Local style** in
  Photo editor and Automatic edit. Limits, fault checks and strength are Auto's.
- A scene needs 12 finished photos for a goal of its own (`[save] min_photos` in `style.toml`).
  With fewer, the Style is Auto for that scene and says so: Simple today, Auto's goal once Auto
  is released for the scene.
- A goal is a range of where your finished photos end. Where you carry a measure one way beyond
  Simple's edit on 70 % of a scene's photos, the range starts at your median, and a photo short
  of it is brought there (`[save] band`, `min_share`, `min_move`, `aim`).
- A saved Style in a profile is checked whole before a run: a plain name, known keys only,
  finite numbers inside fixed limits. A profile's `styles.toml` or `targets.toml` over 256 kB is
  refused unread.
- `autoedit style delete NAME`, and **Delete** in Tools. A photo that still names a deleted Style
  is edited as Simple: a run that names a style no table holds now runs as Simple, where it ran
  the natural look with the generic things to find.
- `scripts/pair_goals.py` is now `autoedit.pair_goals`.
- Fixed: the word "null" on the Tools page, under Your style and under a tool's result that
  names no file.
- Fixed: Photo editor's **Export** of a hand-made change to a JPEG, PNG, TIFF or WebP without AI
  Edit wrote the file and then failed, so the project did not record it and the next Export
  refused. The full-size copy left LightCraft filtered to its own name, hiding the photo being
  edited, and LightCraft then would not delete the copy. Export now restores the filter, keeps
  the photo selected, and never fails over the copy's clean-up.
- Fixed: the Folder's line after a batch counted only the finished photos, not those to look at,
  which are exported too ("Done: 1 photo in AutoEdit Exports · 1 to look at" for two exported
  photos). It now counts both, as Automatic does.
- Fixed: Photo editor's note under **Scene** ran Auto's reason into the next sentence ("scene
  chosen by the user Mine has no goal of its own for twilight."). The reason now reads as a
  sentence of its own.
- Fixed: a run that names a style no table holds, such as a saved Style deleted since, said so
  nowhere. It is edited as Simple, and its sidecar now says "No style is named 'mine'. Used
  Simple."
- Fixed: a folder opened again could point a photo at the wrong export when its exports folder
  held two formats of it. It took the file whose name sorts last, such as an older TIFF beside the
  JPEG the project knew, and forgot the photo's scene. The export the project knows now stays
  while it is there.
- Fixed: the release workflow used its four actions by tag, which their owners can move to other
  code. It now names their commits, as the other workflows do, and a test fails on any workflow
  that uses an action by tag.
- Fixed: under Auto a recipe for Landscape missed most landscapes, whose scenes are finer
  (daylight, mist, sunset, twilight), and **Plan** matched a photo by its detected scene even when
  its scene was set by hand. Those scenes count as Landscape now, and a scene set by hand decides
  the match, as it decides the edit.
- Fixed: on a narrow screen the Folder's **Show** label could end one line while its menu began the
  next, in a folder with time groups. The two now wrap together, as **Scene** and **Sequence** do.
- Not shown yet: that such a Style beats Simple by eye. That waits for the owner's blind sheet.

### Installers (F69)

- The pieces for one file per system that needs no Python: a `.dmg` for macOS on Apple Silicon,
  an installer for Windows, an AppImage for Linux. `installer/` holds the launcher, the
  PyInstaller spec file, the build script and the Windows installer's script, and
  `.github/workflows/installers.yml` builds and checks the three on a pull request that touches
  them, or when started by hand. They are unsigned.
- In an installer build, **Install** under Settings › Object selection setup adds SAM 3's packages
  with the pip its Python ships, from the Python package index, into a folder of its own in your
  cache (`.cache/autoedit/packages` in your home folder).
- `autoedit models install` adds those packages from a terminal, where AutoEdit runs in an
  environment of its own. `autoedit app --self-test` opens the window, shows the page and closes.
- `scripts/check_build.py` lists what a build holds and refuses weights, photos, the editor and
  the SAM 3 packages in it.

### Scenes across a folder (F68)

- The Folder grid shows the scene each export used, on its tile: "Daylight", "Daylight · a
  guess", "Overcast or mist · from neighbours", "Landscape · unsure", "Sunset · set by you". A
  scene that is set and not exported yet says so. The tile's tooltip has the whole sentence and
  whether Simple or Auto made the edit.
- A **Scene** filter beside **Show**: every scene in the folder with its count, **Unsure** for
  the photos Auto was not sure of, and **No scene yet**. Inside a scene the unsure photos come
  first.
- **Set scene** sets the scene of the ticked photos in the current view, or hands them back to
  detection, in one step. **Undo** takes it back for the photos that were not changed since.
- Automatic edit's result lists the photos per scene and the ones to check. Each opens in Photo
  editor on AI Edit, where the Scene field is.
- Photo editor's **Scene** field shows under every style. A scene set by hand now reaches the
  preview under every style, as it already reached a batch. Before, the preview used it only
  under Auto, so a preview and its export could differ.
- A job item, the answer of `/run-one` and the manual export say how the scene was reached
  (`scene_how`) and, under Auto, whether Simple made the edit (`auto_simple`). The project keeps
  both with the export. No engine change: `autoedit run` writes the same files.
- Fixed: Photo editor's **Local style** read Simple for a photo without a style of its own under a
  folder-wide Auto, though the preview ran under Auto, and **Run AI Edit** then saved Simple for
  the photo. It now shows the style the preview runs under, and Run AI Edit keeps it.

### Selection setup inside the app (F67)

- Settings › Object selection setup shows the three steps to SAM 3 in order, and the readiness
  card names the next one: the packages, Meta's licence, the model.
- Packages: where AutoEdit runs in an environment of its own (a venv; pipx makes one), **Install**
  adds PyTorch and Transformers on a click, with the size said first (about 0.7 GB on a Mac). On
  a Python that other programs share it installs nothing and shows the one command to copy.
- Licence: its page opens in your browser. Only you can accept it.
- Model: about 3.4 GB. A Hugging Face access token can be pasted for the one download. It goes to
  Hugging Face for that download and is saved nowhere: no file, log, job record, response or
  browser storage. A refused download names the licence step, not a terminal command.
- The download takes only the files SAM 3 loads (those at the top of the repository), in the app
  and in `autoedit models download`. A download that stopped no longer reads as installed:
  Download goes on with it.
- The card says "ready" only when SAM 3 starts on this computer, not when its files are there.
- `autoedit models status` lists the missing steps. The terminal messages name `hf auth login`:
  `huggingface-cli login` no longer works in the Hugging Face library that SAM 3 needs.
- Two clicks reach the network: Install asks the Python package index, Download asks Hugging
  Face. Nothing is sent without the click, and no photo or path is part of it. The Hugging Face
  library keeps a pasted token in memory until AutoEdit closes; `SECURITY.md` has the details.

### Auto keeps what is white (F66)

- Auto's fit takes no white of the original down. A step of any control that would take a pixel
  the white check counts as white (luma over 0.98 in the original) under `[auto] white_hold`
  (0.98) in any channel is refused, as a step that clips is, and the other controls go on. The
  fit's record has an eighth reason for it, `white`. 0 turns the hold off. An `auto.toml` of your
  own needs the new key; the error names it.
- Measured on the 97 development photos at analysis size: 46 are pulled back where 61 were, the
  white check is among the faults on 5 where it was on 27, and the median distance from Simple
  rises from 2.32 to 2.71. At full size on the 31 development daylight photos: 14 pulled back
  where 18 were, and 78 full-size renders where there were 102.
- A fresh blind panel named a clear greyed white or mask fault (a rim, a hard edge, a patch) on
  4 of the 12 photos the change alters, where the panel before it named 6. The greyed whites are
  gone; rims and mask edges show on three photos that now end at a higher strength.
- Not built: a remedy for `flat_area_made_uneven`. Returning the regions to Simple keeps the
  strength and no more of the edit. Trimming the sky's outline keeps more of it and leaves the
  part of the fault that the check cannot count. The spec has the numbers.
- Simple, Auto at 0 % and an unreleased scene are byte-identical. The retry loop and the checks
  are untouched. Every sidecar's `config_digest` changes, because `auto.toml` has a new key.

### Auto's time per photo (F65)

- Measured on the 31 development daylight photos and the 12-photo sheet: an Auto folder took 6.6
  and 7.2 times as long as the same folder under Simple. Most of it is the safety loop. A photo
  that fails its fault check is rendered at full size again for every strength tried, and every
  render repeats the fit on the analysis picture.
- Auto's fit measures only what its goal names. `reference_features(rgb, mask, keys)` computes
  just the measures in `keys`, each with today's expression, and `style_target.features` passes
  its keys on. Auto's goal reads 2 of the 12 measures. No pixel changes: every export of both sets
  is byte-identical, after the same attempts. An Auto folder took 25 and 37 % less time, and Auto
  / Simple fell to 4.6 and 5.9. The runs are noisy; the spec separates the drift.
- Not built: the plan's loop that tries its strengths on the analysis picture. A try costs half a
  full-size render or more. So under the rule that no photo ends at a lower strength than today,
  the loop is slower than today's; without the rule, 6 of the 43 photos end lower.
- Tests: the measures are checked bit for bit with and without keys, and ticket 21's tests count
  the full-size renders in every case.

### A release that installs (F64)

- `tests/test_packaging.py` checks, without a build, that the `package-data` patterns select every
  file under `autoedit/configs` and `autoedit/web/static`, that every pattern selects a file, and
  that `__version__` is the project's version. The pattern `static/*`, empty since F49, is gone.
- The release job checks the wheel against the checkout's data files, not a list that had gone
  stale, and stops when the tag is not `v` plus the project's version. PyPI waits for the
  repository variable `PUBLISH_TO_PYPI`; without it a tag makes a GitHub release.
- CI builds the wheel, installs it with the `ui` extra outside the checkout, and runs
  `autoedit doctor`, a stub run on a generated smoke corpus and one request for the app's page.
  Windows joins the test matrix. `tests/run_all.py` counts a test file that cannot be imported as
  a failure and runs the rest; `tests/test_experiments.py` is skipped where Python has no
  `resource` module.
- README: installing a release with `pipx`, then `autoedit app`.

### Auto says why each control stopped (F63)

- An Auto photo's sidecar records its fit under `audit.auto.measures`: per goal measure of the
  frame and of each region, its range, where it started, the aim, where it ended, its control's
  amount before and after, and why the control stopped (`inside`, `reached`, `limit`,
  `clipping`, `crossed`, `no_gain` or `scaled_back`). No pixel, setting or note changes.
- `scripts/auto_release.py why FOLDER` prints those counts per goal measure, with the median
  share of the way to the aim, from the sidecars alone: no picture is opened and no file named.
- Fixed: an Auto photo in a shoot lists its fitted controls in the same order on every run. The
  shoot's medians were built by iterating Python sets, so the order followed the hash seed. No
  value or pixel depended on it.

### Scene-based Auto (F62)

- The local editor and Automatic workspace offer Simple and Auto. Simple is the default.
  In the editor, the scene can be corrected and the correction undone. The project keeps it
  for export. Auto uses Simple on a scene that has yet to pass its release round.
- Private evaluation runs can fit provisional landscape goals, scale the edit to 150%,
  shape light along the sky boundary and around a sunset, and pull neighboring frames toward
  their shoot's median. The sidecar records the goal, fitted controls and safety reductions.
- Auto moves a photo outside a goal's range halfway into it, up from a quarter (`aim = 0.5`).
  On the 12-photo development sheet the median difference from Simple rose from 3.72 to 3.81,
  and photos at 3 or more from 6 to 8.
- Auto's fault check names a white made grey anywhere in the frame (`dulled_white`) and a flat
  area made uneven (`flat_area_made_uneven`), for Auto alone; a photo that fails is pulled back
  by the usual factors. On the 31 development daylight photos 13 are pulled back further (median
  distance from Simple 3.41 to 2.30, photos at 3 or more 19 to 10); on the 12-photo sheet 4 are
  (median 5.52 to 2.97, photos at 3 or more 8 to 6).
- Auto reads the scene from the light on the land (capture EV plus how far the land came out from mid-grey)
  instead of the camera's setting alone, asks the segmenter for "mist" to call fog across the frame, and reads
  capture EV from LibRaw for RAW containers Pillow cannot open (metadata only, no change to a render).
  On the 97-photo development set, 59 to 73 scenes match; daylight/twilight swaps 5 to 1.
- Auto's fault check names a light made grey: a sun or lamp that is white in the original and falls
  below a luma of 0.90 (`light_dull_level`) fails `dulled_light_source`, so the photo is pulled back.
- Auto answers only for faults it adds: a check the Simple edit already fails is held against the
  Simple render instead of the original, so a photo no longer loses strength or gains a review mark
  for a fault Simple has. The sidecar lists these as `inherited`.
- Auto's own regions reach the frame edge: masks that stop a few pixels short are filled to it, so
  sky edits no longer leave a light band along the top. Simple and unreleased scenes are unchanged.
- Auto's scene follows the shoot only where a photo shows no light of its own: a photo with no sky in the
  frame, a clipped sky, or an unreadable one takes the scene its neighbours (same folder, within
  `[shoot] window_min` minutes) agree on, and a photo with its own sky keeps it. This replaces the
  one-scene-per-group vote. The sidecar's `auto` block gains `direct`.
- A photo that Auto could not give a finer scene keeps the broader landscape scene in a batch as well:
  only a photo that says daylight by default takes a scene from its neighbours, and only mist or
  sunset. On a fresh card folder the neighbours had turned 23 frames of a dawn timelapse into daylight.
- Auto calls an afterglow a sunset. Gold in a sky that is still lit and mostly warm, over land that
  came out as dark as night, used to read as twilight (`[scenes] afterglow_sky_min_ev` and
  `afterglow_min_share`). On the labelled sets this names 12 of 35 sunsets in the card folder's
  sample, up from 7, and 9 of 13 on the 120, up from 7. No label of another scene lost its answer.
- Auto reads a camera JPEG taken before sunrise as twilight. Its land read 1.7 stops more light than
  the RAW file of the same frame, because the levels were set on RAW files, so a blue sky over unlit
  land passed for daylight or for nothing. Under an open sky that is itself at dusk light, the land
  of a finished picture is now read that much lower (`[scenes] rendered_ev` and `dusk_sky_max_ev`).
  On a card folder of 1,581 camera JPEGs this names 54 of the 56 twilight labels of the sample, up
  from 47, and all 34 frames of a dawn that the owner labelled. No RAW file gets another scene.
- The private release tool takes a round on a provisional goal. `scripts/auto_release.py gallery
  --provisional` opens the owner's blind gallery for a goal with no screened pairs, and the round
  record and the vote line name that goal. Without the option a goal still needs 45 screened pairs.
  No scene is released by this.
- Colour grading extends to ±200. A new sky-edge check looks for bright ridges introduced by an
  edit. The three experimental F59 landscape styles have been retired.
- Play Raw collection records the source post, photographer and applicable licence for each original and edit. Downloaded photos stay in the private collection.
- The private pair screener can run entirely on-device. It judges the original on its own, then compares the two photos for composition, scene and edit quality. Each judgment records the local model version. When a scene has enough examples, the audit command creates an offline blind review form that saves progress and exports the reviewer's answers.
- Pair tools measure aligned, screened originals and edits. The release tool checks shoot
  separation, visible difference, faults and the completed owner's vote for each landscape scene.

### Style round two: engine changes and loop tools (F61)

- A local style may aim inside its range (`aim`, 0 to 0.5) where it used to stop at the nearest
  edge. No packaged style sets it yet; the next round tries it.
- Every control a style's target moves needs a limit in the style's `limits`. A style without one
  is refused when it is chosen. Sunset glow got a limit for temperature, Moody landscape one for
  vibrance.
- A shaped-light move may work inside several regions (`within = ["sky", "cloud"]`). They are
  joined first and feathered once. Moody's sky burn now covers the sky and its clouds.
- A band may be placed `at = "waterline"` and then needs a waterline. Moody's band at the far
  shore uses it, so it no longer lands on the lower edge of a sky.
- Loop tools for a round on unedited originals: `web_corpus.py plan` takes FiveK pairs by time of
  day; `web_corpus.py split --round 2` writes a split by shoot into `out-webloop/round-2/`;
  `web_round.py bar` answers the release bar from the blind votes; `style_target.py` takes a pick
  of at least 12 photos of a target group. A line of `round-2/kinds.txt` moves a photo to another
  kind or leaves it out, until the split is frozen. The plan takes 44 night pairs, four more than
  the split needs, because a shoot gives at most two photos to a side.
- The Blue hour round ran on 16 night originals and released nothing: see F61. Two of its changes
  are in the packaged candidate: Blue hour has no brightness range for sky or water any more (it
  greyed night skies), and the lamp rule lets go of a lit area that is mostly clipped (it turned a
  blown lit sign grey). Both act only when Blue hour is named.
- Blue hour ran a round on twilight frames, its kind, and two more changes are in the packaged
  candidate: noise reduction on, and a whole-frame lift of at most 1.0 EV. On 24 held-back photos
  it beats Standard on 11 of the 15 that differ, with one clear loss. In the owner's blind vote
  all 24 pairs looked the same, so Blue hour is not released (`tested = false`).
- Fixed: a style's `denoise` run setting never applied on the command line, because the packaged
  `defaults.toml` value counted as chosen. The app was not affected; default runs are unchanged.
- The loop's keep rule counts a review mark as new only when Standard does not give the same
  photo one for the same kinds of reason. `web_round.py score` reads that from a `vs-standard/`
  folder beside the sheets; without it every mark counts, as before.
- Standard and every default run are unchanged. The three specialized styles stay candidates.

### Local photo editor and style evaluation

- Automatic edit and Photo editor share local development. The editor opens the original,
  with AI Edit, Isolate, Learn, Adjust and optional Ask Gemini in its sidebar.
- Open photo develops supported RAWs, including Canon CR2 and CRW. Fine-tune restores
  LightCraft settings from the project. Manual exports use the full-resolution source, output
  preset and metadata policy, with spot tools and mask usage recorded in the sidecar.
- Added opt-in photographic style targets and region-shaped lighting. Standard retains its
  existing processing. Specialized styles require a passing blind evaluation to enter the menu.
- Added local tools to assemble licensed evaluation panels, verify file provenance, check
  decoding, and compare style candidates against a frozen baseline.
- Changed: Automatic edit exports each photo on its own. It no longer evens a folder's brightness
  from photo to photo, so its file equals the editor's and the command line's for one photo.
- Unchanged from the earlier Automatic and Photo editor work: a photo marked for review or as
  failed opens on its edit, Automatic follows the choices in Settings, and the first Fine-tune
  launch asks before it downloads LightCraft (about 75 MB).
- Fixed after a check of this work by a second session:
  - `autoedit adjust` and `autoedit sync` refuse a photo that was finished by hand in Photo
    editor. They used to write its export again without the manual changes.
  - A photo's own Hide setting reaches every picture made for Fine-tune.
  - A single export never replaces a file AutoEdit did not write, and never another photo's
    export of the same name: the second photo gets `-2`.
  - A run of saves in Fine-tune is one undo step. A lost manual-edit file no longer blocks its
    photo. Every retouched spot is recorded, so the edit declaration cannot miss one.
  - Export on a photo without an edit shows a notice. It used to jump into Fine-tune.
  - With a style, the frame's lift and a region's own lift share one limit (2 EV on a JPEG), and a
    region's search stays inside that region's limits. A candidate style without a label stays
    hidden, a quality config file cannot switch off the colour check, and the optional LLM decider
    is not offered the new burn op.
  - When the saved project of a folder cannot be read, `autoedit run` stops before the first
    photo and says why: it could not tell which photos were finished by hand.
  - Loop tools: a round is scored only when its sheets, controls and pairs come from the same two
    config folders; a download is bounded by the size its source listed, one bad file no longer
    stops a run, and a web page saved under a photo extension is refused; photographers are
    compared by a normalised credit; `style_target.py` runs isolated and takes owner files only
    from `owner/photos/`.
- `tests/run_all.py` prints SKIP for a test whose optional library is missing (it used to count
  as passed), and takes test file names to run a part of the suite.
- `scripts/check_public_repo.py` also fails on an absolute home-folder path in a tracked file.

### Editable changes and folder recipes (F56)

- Added a Changes list with individual amounts, toggles, undo and saved provenance.
- Gemini suggestions now contain individually selectable changes. Applying a selection keeps
  the manual sliders editable and includes the selected contributions in local preview and export.
- Extended saved presets into portable recipes with object adjustments and optional conditions.
  The folder planner previews assignments in priority order, records missing objects for review,
  and supports replanning while preserving independent edits.
- Fixed after a check against the plan: recipe **Export** also works in the desktop window, an
  empty recipe order clears a folder plan, and a suggestion that repeats your request is renamed
  from its controls instead of refused. The request text is still never stored.

### Guided photo editing and optional Gemini suggestions (F55)

#### Added

- Guided first use with sample photos, local/model readiness and collapsed advanced settings.
- Found-object sliders, arbitrary named-object requests, and undoable selection correction
  brushes. Coordinates stay attached to the uncropped source; missing objects are explicit.
- Visual crop/straighten and native-resolution before/after detail inspection, shared across
  preview, save and folder export. Rotation never fills missing edges.
- Gemini suggestions as reviewable, bounded global/object adjustments. Applying is one history
  action and leaves subsequent rendering local. Session-only keys, explicit cloud consent,
  stripped thumbnails, request limits and safe failure preserve the local workflow.
- Local named presets for look, strength and whole-photo controls, reusable on photos/folders
  while preserving per-photo overrides. Presets exclude coordinates, paths and credentials.
- Opt-in `natural_clean` candidate and `scripts/natural_review.py` for repeatable blind comparison
  with honest category coverage. The default recipe is unchanged; owner preference is still required.

Spec and verification: `docs/plans/F55-guided-photo-workflow.md`.

#### Fixed

- Reopening a saved folder after restarting the app now offers **Choose folder** instead of
  a technical access error. The native picker restores access, then the saved controls and
  history load normally. Canceling leaves the project untouched.

### Saved editing workspace (F54)

#### Added
- Main photo controls for exposure, contrast, highlights, shadows, temperature, tint and color.
  They are saved adjustments to the automatic edit, shared by previews, single exports and batches.
- Local projects restore folder choices, individual edits, selection, export state and bounded
  undo/redo history. Projects survive the desktop server changing ports; credentials are excluded.
- Visual look comparisons, a reference panel, split before/after, preview pixel zoom/pan,
  a neighboring-photo filmstrip, and quick previews followed by sharp previews.
- Single-photo opening, locally generated sample images, paged folder grids, Shift selection,
  capture-time groups and a review queue. Browser drops without a local path use the file picker.
- Copy-to-similar recipient and adjustment-category selection; unrelated edits and marks on
  recipient photos are preserved. Exposure matching can be switched off independently.

#### Changed
- Preview decode caching is bounded and invalidated by source/decode changes; stale queued
  previews can be skipped. Exports continue using full-resolution source pixels.
- Global adjustment limits include the automatic baseline; clamped adjustments are reported.

Spec and verification: `docs/plans/F54-editing-workspace.md`.

### F22 and F50–F53

#### Added
- **Hide on request** (F22), off by default: `autoedit run ... --hide plate,face` hides every
  finding of those reveal kinds in the export; `--hide-method cover|mosaic|blur` and the `hide`
  and `hide_method` settings. `cover` (default) is one flat fill in the average colour of the
  surroundings and copies nothing from under the region; `mosaic` and `blur` scale with the region and keep a trace.
  The mask is grown by a margin and never feathered inward; hiding is the last pixel step of
  apply, on the full-size picture, and the source is never changed. Methods and numbers are data
  in the `[hide]` table of `configs/reveal.toml`. The photo screen lists findings with a Hide
  button. Content rule (owner, 2026-11-22): AutoEdit never invents content; hiding a region is
  allowed when the user asks and is always reported.
- Every hidden region is in the sidecar (`reveal.hidden`: kind, box, method, trace) and the
  notes; a request that hid nothing says why (`reveal.hide_note`); `run.json` and the last line
  of a run count them. Spec and result: `docs/plans/F22-hide-on-request.md`.
- **Sky detail** (F50), off by default (`--highlight-detail`, setting `highlight_detail`): the
  highlight roll-off takes its gain from the level around each bright pixel, so faint cloud and snow
  keep their contrast. With `raw_recover` it keeps 0066 and 0103 at their full edit (tone gate: no
  photo pulled back that the default leaves alone). Replaces an earlier, unreleased texture step
  for the same failure. Spec: `docs/plans/F50-sky-highlight-pull.md`.
- **Fast analysis** (F51), off by default (`--fast-analysis`, `[decode] fast_analysis`): the edit is
  decided on LibRaw's half-size development and applied to the full one; previews come faster.
  Spec: `docs/plans/F51-fast-analysis-decode.md`.
- **Lens vignette** (F52), off by default: `autoedit lens-profile FOLDER` builds a per-lens profile
  (camera and lens model names and numbers only) by comparing each RAW with its camera JPEG; 
  `--lens-vignette` applies it at decode, as strong as the camera's own correction. Spec:
  `docs/plans/F52-lens-vignette-profiles.md`.
- **Reveal check measurement** (F53): `scripts/eval_reveal.py` measures each word on its own and
  recommends thresholds by the new rule; it changes no setting until the owner labels new photos.
  Spec: `docs/plans/F53-reveal-check-precision.md`.

#### Changed
- Previews encode their lossless WebP at the lowest effort (same pixels, about 10x faster), and RAW
  thumbnails decode at half size (F51).
- The desktop app's folder and file dialogs open on its own window (`autoedit app`), and a second
  click no longer opens a second dialog.
- The reveal findings are built by one function that can also return their masks; the report
  is unchanged.
- The "Never" line of the plan now reads: AutoEdit never invents content.

### A minimal interface for the browser and the desktop (F49)

#### Added
- **A new interface** at `/` (`web/static/app/`): Start, Folder, Photo, Tools, Settings and a Share
  sheet, light or dark with the system, the photo on a mid grey. Spec: `docs/plans/UI-minimal.md`.
- **`autoedit app`** opens the same interface in a native window (pywebview, extra `[app]`) on a free
  loopback port. On Linux it needs a GTK or Qt web view.
- **`POST /api/v1/tools/{name}`** and **`GET /api/v1/tools/jobs/{id}`** run find, keywords, declare,
  gallery, check, sync, merge, pick, looks, calibrate, models, doctor and more as jobs
  (`web/tools_jobs.py`).
- A UI batch writes a minimal `run.json` (`input_dir`) so adjust, sync and declare find their sources.

#### Changed
- Pages carry `script-src 'self'` and `frame-ancestors 'none'`.
- README, ARCHITECTURE and APP_GUIDE describe the new interface; APP_GUIDE is shorter and organised by screen.

#### Removed
- **Breaking:** Studio (`/`, `studio.html`), the classic page (`/classic`) and AutoEdit Lab (`/lab`).
- **Breaking:** the pre-v1 `/api/...` mount. Only `/api/v1/...` remains; scripts must update their paths.

### Highlight recovery follow-ups, a faster loader

#### Changed
- **`--raw-recover`** (F44) no longer changes exposure headroom: `stats` undoes the recovery shoulder
  on its p99.5 (`imageio.unshoulder`), so the edit brightens as it would without recovery. With the
  `recovered_highlight` rules this keeps 0109, 0028 and 0033 at their full edit; 0066 and 0103 are
  still pulled back (the edit flattens recovered cloud in a bright sky, see the F44 spec).
- **Faster decoding, same pixels:** integer images convert to float in place with no clip pass; the
  linear RAW modes encode through a 65536-entry table; the colour-fringe fix (`--lens-ca`) measures
  the green channel once for red and blue. JPEG and TIFF load 30 to 55 % faster, the linear RAW modes
  about 20 %, the default RAW decode about 6 % (LibRaw's demosaic is most of it), the colour-fringe
  fix about 34 %. Output is byte-identical on every decode option.

### Highlight recovery, colour fringes, copy edits, watermark, gallery (F44–F48)

#### Added
- **`--raw-recover`** (F44): RAW highlights that the default decode clips to flat white get their
  brightness back from a second LibRaw decode, shaded under white by one shoulder. Off by default;
  only with `raw_mode = "none"`. A new stat, `recovered_highlight` (the share recovery rebuilt), feeds
  the global `highlights` and `whites` rules, so recovered highlights are held as clipped ones were;
  it is 0 without recovery, so default output does not change.
- **`--lens-ca`** (F46): lateral colour fringes are measured per photo and red and blue are scaled
  onto green, at full resolution before analysis. Off by default. Vignette correction was measured
  and left out (a fit on one frame is off by as much as the vignette).
- **`autoedit sync PHOTO`** (F47): copies one photo's own changes to the photos of the same scene
  taken within 10 minutes, and moves their exposure toward it (at most 1 EV). Marks, crop,
  straighten and LLM decisions are never copied. `[sync]` in `rules.toml`.
- **Watermark** (F48): a text line or a PNG logo in a corner of the export, set only in an export
  preset of your own (`watermark`, `watermark_logo`, `watermark_corner`, `watermark_size`,
  `watermark_opacity`). Drawn on the export only; `autoedit declare` lists it.
- **`autoedit gallery FOLDER [-o DIR]`** (F48): a static `gallery.html` of the exports with
  thumbnails, relative links and captions; tiles of photos with reveal findings carry a warning.
- F45 (dehaze by distance) was measured and is already covered by the dark-channel dehaze and the
  region rules; nothing was built.

### Edge masks, exit code, search, edit declaration, timelapse (F39–F43)

#### Added
- **`--snap-edges`** (F39): region masks that stop a few pixels short of the frame edge are
  extended to it, so a region edit leaves no thin unedited rim. Off by default; `[masks]
  snap_edge_px` in `rules.toml`.
- **`autoedit run --strict`** (F40): ends with 1 when any photo failed. Without it, 0 as before.
- **`autoedit find FOLDER WORD ...`** and **`autoedit keywords FOLDER`** (F41): search a run's
  sidecars by scene and detected concepts ("snow lake"), and write the concepts as keywords into a
  `.xmp` beside each export. Reveal kinds (people, faces, plates…) are searchable but never keywords.
- **`autoedit declare FOLDER`** (F42): `declaration.html` and `.json`, per photo what was changed
  (whole photo, regions, shapes, geometry, look, repairs, other steps) with SHA-256 hashes of the
  source and the export, for contests and news desks. No signing.
- **`--consistency timelapse`** (F43): evens out frame-to-frame brightness in a timelapse while
  keeping the slow change of light and real steps. Off by default.

### Reveal check (F21)

#### Added
- **`autoedit check FOLDER [--out DIR] [--strict]`** and **`autoedit run ... --reveal-check`**: a
  report of what a photo may give away before it is shared — number plates, writing, people,
  faces, screens, documents and more, found by SAM 3 — and which file metadata (GPS position,
  serial number, names, capture time) is in the source and in the export, never its values.
  `reveal.html` in the output folder; a `reveal` block in each sidecar and in `run.json`. Kinds,
  words and thresholds in `configs/reveal.toml`; seven kinds with no measured photo are marked
  "may miss". Off by default; the check never changes a pixel. Without SAM 3 the picture part
  reports "not run".
- Studio: **Check before sharing** in Settings draws the findings over the preview.

### Night sky tools (F31)

#### Added
- **`--night-sky`** and the **`astro`** pack (untested): night frames keep their darkness, lose a
  town's glow in the sky, get stuck pixels repaired, and keep their stars through noise reduction
  and sharpening. Four new op values: `hot_pixels`, `sky_gradient`, `denoise_stars`, `sharpen_stars`.

### Exact colour and clean backgrounds (F34)

#### Added
- **`--neutral X,Y`** and **`--neutral-from FILE`**: a grey or white spot sets the white balance of one
  photo or the whole set; refused with its numbers when it cannot be met.
- **`--backdrop`**: a light backdrop evened out and taken to a set white; the product untouched.
- **`--consistency-wb`** evens white balance across a group; **`--colour-report`** reports how far
  each photo's subject colour is from its group's. All off by default.

### Merge frames (F33)

#### Added
- **`autoedit merge FOLDER`**: sets of frames from a tripod (exposure brackets, repeats against
  noise, focus series, star trails) merged into one TIFF each, with a record of the frames used.
  Hand-held sets that are too far off are refused; things that moved are flagged. Settings in
  `configs/merge.toml`.

### AutoEdit Lab (F38)

#### Added
- **`/lab`**, a minimal second page beside Studio: say what to change (sentences and ovals),
  looks and Surprise me, strength, straighten and crop, hold for the original, "How it was done"
  and "Try it yourself", export one photo or edit the checked ones. Studio and the API unchanged.

### Straighten and crop (F32)

#### Added
- **`--straighten`** levels a clear waterline or horizon by up to 5 degrees (SAM 3's water and
  sky masks), and **`--aspect W:H`** crops to a shape placed on the subject; `aspect` in an
  export preset too. Both off by default; the sidecar's `geometry` gives the angle and the share
  kept. Done to the finished picture at the export, after every check.

### Genre packs (F30)

#### Added
- **`--genre NAME`** and `autoedit genres list`: a genre pack names the things to find, a look,
  opt-in rule sets and run settings, as data in `configs/genres.toml`; own packs in the profile.
  Two packs, `landscape` (the same bytes as `--preset landscape`) and `alpine` (adds the
  highlight hold). Both are marked untested: each pulls one photo of the tone gate back that a run
  without a genre does not, so no menu offers them yet. `GET /api/v1/genres` lists them.

### Teaching mode (F29) and Pick the keepers (F35)

#### Added
- **Teaching mode** as engine and API: `"steps"` on `POST /preview` replays the edit one step at a
  time with a lesson on each tool (the last step equals the preview, byte for byte); `"try"` renders
  your own slider version and compares it with the engine's, with facts from the existing checks.
  Every op now has a lesson in `lessons.toml`.
- **`autoedit pick FOLDER`**: ranks the frames of each burst by the sharpness of the subject and
  their exposure, writes a ranking and a contact sheet, and copies the picks only with `--copy`.
  Source files are never moved or changed.

### Look files (F28)

#### Added
- **`autoedit looks export NAME`** writes a look as one `.aelook` file (TOML), with its palette
  and habits if asked; **`autoedit looks import FILE`** checks a file from someone else whole
  (known keys, limits, 16 kB, a plain name) before anything is written; **`autoedit looks card`**
  renders a look on your photos as a before-and-after sheet to show or share.

### Style from your edits (F27)

A run without `--history` and without a habit look renders and writes the same as before.

#### Added
- **A local history of your own changes** (`--history`, off by default): one line per export in
  the profile's `history.jsonl`, holding no paths, file names, pixels or typed words.
  `autoedit history status`, `autoedit history clear --yes`.
- **`autoedit style suggest`**: habits found in the history (12 photos, 3 days, 70 % by default,
  in `style.toml`), worded as a question; `--yes NAME` saves them into a new look.
- **A look can carry habits** (a `habit` table per scene and target), replayed as typed
  instructions within `[limits]`.

### Surprise me (F26)

#### Added
- **Six looks you would not have picked**, drawn from the look library by a seed: a Surprise
  button in Studio, `"surprise": true` on `POST /api/variants`, and `--look surprise --seed N`
  (it prints the six and runs the batch with the first). The pick is a named look, so a batch can
  be repeated; the sidecar records the name, never the word "surprise".

### LUT files (F25)

A run without a LUT, or with an identity LUT, renders the same bytes as before.

#### Added
- **`.cube` LUT files**: `--lut FILE.cube` and `--lut-amount N` (0 to 100). The LUT is laid over
  the finished picture (after the oversaturation gate, before the review check), with tetrahedral
  interpolation, so greys stay grey. The reader is strict: text only, 16 MB at most, known
  keywords only, finite numbers, the right number of rows. The sidecar names the file and its
  digest, never its folder. In an API request the file must lie in a picked folder.
- **`autoedit looks lut NAME -o FILE.cube`** writes the whole-picture colour part of a look as a
  33-point LUT for other programs; the file lists what it leaves out (region edits, the rules'
  per-photo decisions, clarity, sharpening, grain).

### Black and white, and film looks (F24)

A run with one of the five old looks renders the same bytes as before.

#### Added
- **Black and white with a choice of how colours turn grey**: an op `bw` with six colour weights
  (red, yellow, green, cyan, blue, magenta). A weight lightens or darkens its colour, and never
  darkens the shadows. A full black and white export is exactly grey after every later step.
- **Eight looks**, chosen with `--look`: `bw_classic`, `bw_red_filter` (darker blue skies),
  `bw_soft`, `film_warm`, `film_cool`, `film_faded`, `cross_process`, `instant`. The film casts are
  mild by design: the oversaturation gate allows about 5 of 255 on neutral tones.
- A look can lift its blacks for a faded look (`dehaze_add`).

### Grain (F23)

A run without grain renders the same bytes as before.

#### Added
- **Film grain**, off by default: `--grain N` (0 to 100) and `--grain-size`, a look's `grain`, or
  "add grain" / "more grain" / "grainy" in the instruction boxes. Luma only, strongest in the
  midtones, the same pattern on every rerun of a photo. It is added to the written picture after
  the resize, so a web export and a full-size export look alike, and after every check, so no
  gate mistakes it for noise or banding. Grain is for the whole photo: "add grain to the sky" is
  refused with a reason.

### Point and tell (F37)

A run without a mark or an instruction renders the same bytes as before.

#### Added
- **Mark a spot and say what to change.** In Studio, the Mark button lets you drag an oval on the
  photo and type a sentence for it: "make this guy more purple", "brighten this a little". A
  sentence that names a thing edits that thing along its outline: SAM 3 finds everything with that
  name, and the oval picks what has its centre inside it. Any other sentence edits the oval itself,
  soft at the edge. Each mark is a chip with an "Oval only" switch, Undo and remove; marks are kept
  when the page reloads and are used by the batch.
- **"Show me how"** on every chip of "Edit this version": the mask, each tool with what was asked
  and what was applied, a short lesson on each tool, what was held back and why, and a switch that
  shows the photo without the change. The lesson texts are data in `configs/lessons.toml`.
- **The same without a browser:** `autoedit adjust PHOTO --mark X0,Y0,X1,Y1 --edit "…"`, with
  `--mark-kind auto|area` and `--explain`, which prints the walk-through. In the API the preview,
  run-one and jobs routes take `photo_marks`.
- **Skin and snow keep their limits inside a mark:** where the run found them as regions, and for a
  named thing also where it did not (a small or distant person). A circled glacier takes no colour.
- `scripts/eval_marks.py` measures what a mark finds on a file of hand-drawn boxes. On 51 boxes on
  16 photos, the name with the oval picking the instance was right on 29 of 37 things (a box
  prompt alone: 18) and gave no thing on 12 of 13 boxes that held only part of something bigger. A
  new mark on a photo that has had a preview costs 0.5 s of segmentation.

#### Changed
- **Skin has a tint limit** (`tint = 6` in `[concept.skin] max`). A typed colour change on skin
  ("make the skin pinker") is held there; before, nothing limited it. No rule sets tint on a
  region, so a run without instructions renders as before.
- **Named places keep the limits of skin and snow too.** "Make the top pink" used to tint the snow
  and the skin under the gradient. Now those parts get the change after their policy and the rest
  gets it in full. "Darken the top" and "add a vignette" render as before.

#### Fixed
- **A preview of a photo above 4096 pixels is analysed on the picture the export analyses.** It
  used to analyse a smaller copy, so a mask could differ between preview and export (measured: an
  overlap of 0.92 on a 22 megapixel photo; now 1.00). A single-photo export of a previewed photo
  now also finds its masks in memory. Exports themselves are unchanged.

### Faster segmentation (F36)

#### Changed
- **SAM 3 reads each photo once.** The image encoder used to run once per concept. It now runs
  once per photo, and every concept is a light pass on its output. A photo with seven concepts
  takes 4.1 s to segment instead of 16.6 s (16 photos, Apple M1 Max). Every mask is identical to
  before, so the output does not change.
- **A thing named later on the same photo skips the encoder.** In Studio, a follow-up such as
  "brighten the jacket" spends 0.5 s in segmentation.
- **Less GPU memory held between photos on Apple Silicon:** 12.1 GB instead of 15.5 GB.

#### Removed
- `kornia` and `colour-science` from the `accel` extra, and the `cli` extra (`typer`, `rich`).
  Nothing imported them, and `pip install '.[accel]'` no longer installs torch.

### Free-text instructions (F20)

#### Added
- **Colour and size words:** "make the sky pinker", purple, golden, teal, green, bluer; "a bigger
  gradient", "a smaller vignette", "a wider glow".
- **A small model on your computer reads what the word list misses** (Ollama with
  `qwen3.5:9b`, `--translator auto|local|off`, a switch in Studio's settings). It fills in the same
  bounded form a typed instruction gives, for the run-wide instructions and for "Edit this
  version"; only the sentence is sent, and only to this computer. Without Ollama nothing changes.
  On 40 test sentences it read 24 of the 26 it was given correctly, and never turned a "don't" into
  an edit.

#### Changed
- The cap on warming or cooling one target by instruction rose from 20 to 50 (colour words need it).

### Shaped light and follow-up edits (F18, F19)

#### Added
- **Shapes by instruction:** `--edit` (and Studio) understand places, not only objects: "darken
  the top with a gradient", "brighten the center", "warm the left side", "add a vignette", "add a
  warm glow where the sun is". The sun is found by SAM 3; with no sun in the frame the glow is
  reported as not found and nothing changes.
- **Automatic sun glow** (`--light-shaping`, off by default): a soft warm lift around the sun.
- **New mask shapes:** gradients at any angle and a soft round glow (`edit/mask.py`).
- **Follow-up edits in Studio:** type a change under the preview and it is added on top of the
  edit; each change is a chip you can remove, with Undo and Start over; the list is kept when the
  page reloads and is used by the batch. A box "Instructions for every photo" applies to all.
- **"What it did"** in Studio: a window with everything the current preview did, step by step.

### Personal style and interface groundwork (F12 to F17)

A default run renders the same bytes as before.

#### Added
- **Taste calibration** (`autoedit calibrate PHOTOS --out DIR`, then `--continue DIR`). The
  command picks a diverse handful of your photos and renders blind pairs that differ along one
  dimension of the look (brightness, depth, colour, warmth). You vote on a self-contained page;
  each round moves the look toward what you chose and uses a smaller step. The result is saved
  as a look in your profile (`--look calibrated`). The dimensions and step sizes are data in
  `configs/calibrate.toml`.
- **Model manager** (`autoedit models status | download | remove`): shows whether the SAM 3
  packages and weights are present and how much disk they use, fetches the weights on request,
  and removes them with `--yes`. Nothing is downloaded unless you run `download`.
- **Versioned API**: every JSON route of the local web app is also served under `/api/v1`, with
  one error shape (`{"error", "code"}`), `GET /api/v1/version`, and
  `GET /api/v1/jobs/{id}/events` as a server-sent event stream. The old `/api/...` paths keep
  working. The route list is pinned by a snapshot test.
- **More input formats**: AVIF (Pillow 11.3 or later), and HEIC and HEIF with the optional extra
  `pip install 'autoedit[heif]'`. Without the extra a HEIC photo fails by itself with a message
  that names the extra; the rest of the batch runs. `autoedit doctor` lists both.
- **Settings schema** (`autoedit settings`, `autoedit settings --json`,
  `GET /api/v1/settings/schema`): every run setting with its label, group, type, default, range
  or choices and a one-line help text, so that an interface can build its controls from it. The
  words live in `configs/settings.toml`; a test fails when a setting is added without them.
- `ARCHITECTURE.md`: a section "Adding a segmenter".

#### Changed
- **LLM decider (optional, off by default, your own key).** The default model is
  `claude-haiku-5-5`. The request no longer sends `temperature` (current models reject it), uses
  a strict tool schema, and treats a refusal like any other failure: the rules decide. The budget
  cap counts the real token usage with two price settings (`[llm] input_usd_per_mtok`,
  `output_usd_per_mtok`) and now defaults to 1.00 USD per run. With the LLM decider active, a
  clause of `--edit` that the local parser did not understand is translated by the model into
  the same bounded structure the parser produces; only the text of that clause is sent.

### Workflow features (F8 to F11)

A default run renders the same bytes as before: every item below is a new option or command.

#### Added
- **Export presets** (`--export NAME`, `autoedit exports`, `configs/exports.toml`): `full`, `web`,
  `social`, `archive` and `webp`. A preset sets the format, quality, long edge, file name pattern,
  subfolder and metadata mode in one word; a flag given with it wins over it.
- **Output options**: `--long-edge PIXELS` (never upscales), `--name "{stem}_{style}_{n}"`,
  `--subdir NAME`, and `--format webp|png` next to JPEG and TIFF. Every format carries the sRGB
  profile.
- **Shoot consistency for bursts** (`--consistency bursts`, `[run] consistency`). Shots taken
  within 30 seconds of each other that repeat one framing (same orientation, and thumbnails that
  match once the sky-over-ground layout is taken out) form a burst; a RAW file and its JPEG count
  as one shot. Each burst photo is decided once without rendering and then nudged toward the
  burst's median exposure and white balance, inside bounds (`[consistency]` in `rules.toml`). A
  nudge never cuts below what the rules decided and never pushes a frame into clipping. The
  default mode, `brightness`, is unchanged.
- **User config layer** (`--profile DIR`, `AUTOEDIT_PROFILE`, `~/.config/autoedit`). A profile
  folder holds TOML files with only your differences; they are merged key by key over the
  packaged files, so changing one value no longer means copying a whole file. With no profile
  nothing changes.
- **`autoedit looks list | save | delete`**: manage your own looks in the profile, for example
  `autoedit looks save warm --from natural --set vibrance_add=6`.
- **`backend = "auto"`** (`--backend auto`): SAM 3 when it is installed and its weights are in the
  local cache, the stub otherwise. `autoedit doctor` says which one that is. The default backend
  is unchanged.
- **Look flag `preserve_exposure`** in `looks.toml`: a look that is dark on purpose can opt out of
  the "dark photo made darker" review flag, like the "moody" prompt words do. No packaged look
  sets it.
- Sidecars record `wb_bias` and the new output settings; `autoedit adjust` re-renders a photo
  from a preset subfolder and reproduces burst nudges exactly.

#### Security and safety (found in review, fixed before release)
- A file name pattern can only use the plain fields `{stem}`, `{style}` and `{n}`, and the filled
  name must be a plain file name. Before, a style name such as `../../x` together with
  `--name "{style}-{stem}"` wrote exports outside the output folder, also through a web request.
- A run refuses to write an export over a source photo: its own or another input of the run,
  compared by file identity, so that `IMG_1.JPG` on a case-insensitive disk and a sibling file of
  another format are covered too. The photo concerned fails with a message; the rest of the
  batch runs.
- A subfolder that is a symlink leading out of the output folder is refused.
- The LLM instruction translation never receives a clause that the local parser rejected as a
  negation or an exclusion ("don't brighten the face"), and a value from the model that is not a
  finite number is dropped.
- `autoedit adjust` finds its run folder from the subfolder recorded in the sidecar instead of
  guessing from the parent folder, which could re-render another run's photo over an export.
- A profile look with a value that is not a finite number is rejected; it rendered a black image.
- `backend = "auto"` only chooses SAM 3 when the installed Transformers has it and the weights
  file is in the cache; before, it could choose a backend that then failed on every photo.
- An explicit value in a run file wins over an export preset; `--export ""` switches a preset off.

#### Changed
- `tests/run_all.py`: the stand-in used when pytest is not installed now also provides
  `pytest.approx` and `.value` on `pytest.raises(...) as e`, and tests never read a developer's
  own profile.

### Image quality, three opt-in features (F5, F6, F7)

Each of these changes how a photo looks, so each ships switched off and waits for a blind vote.
A default run renders the same bytes as before.

#### Added
- **Black and white point** (`--levels`, `[run] levels`). A new op pair `black_point` and
  `white_point`: the op measures where the darkest and brightest tones of the frame sit after the
  lifts and pulls them toward a true black and a clean white. It reshapes only the darkest and the
  brightest tenth of the frame, so the body of the picture does not move and a dark photo cannot
  come out darker; it adds no clipping. The effect is small (the black floor drops by 6 to 10
  levels of 255 on washed frames). A rule drives the black point; the white point is available to
  `autoedit adjust`.
- **Highlight hold** (`--highlight-hold`, `[run] highlight_hold`). Where the source is near white
  in all three channels, the edit may not darken the pixel, with a smooth ramp from 0.80 to 0.985.
  A blown sky stays white instead of turning light grey (measured: 231 to 254 of 255).
- **Noise reduction** (`--denoise`, `[run] denoise`). A new op `denoise`, chroma first, placed
  before sharpening; a rule scales it with ISO (from 800, full from 6400) and with the exposure
  lift. Both of its filters follow the grain measured on the frame, so a clean frame keeps its
  fine detail. Measured at ISO 12,800 on a RAW file: colour noise in dark flat areas 24.7 to 0.1 levels,
  luma noise 17.9 to 7.5 (the level of the source).
- Opt-in rule sets in `rules.toml`: `[opt_in.NAME.<scene>.<block>]` tables join the rules only
  when the run setting NAME is on, so a feature that is off cannot leak into a tool that reads
  the rules file directly.
- `scripts/tone_report.py --set KEY=VALUE`: run the tone gate with any run setting switched on.

#### Changed
- With `denoise` active, the oversaturation gate compares the edit with the denoised source.
  Against the raw source it stamped the source's colour noise back onto the result.

#### Known limits
- With the highlight hold on, a frame whose source is more than 5 % blown is flagged for review:
  the review gate counts clipping that the source already had.
- Noise reduction keys on the EXIF ISO. A file without it gets none from the rule.

### Throughput (F4)

#### Added
- Per-pixel work runs on row strips in threads (`edit/par.py`). A 22 MP render went from 18 to
  24 s down to 8 to 11 s on the development machine, with byte-identical output.
- `--threads N` (`[performance] threads`, `AUTOEDIT_THREADS`): threads inside one render; 0, the
  default, is one per core.
- `--workers N` (`[performance] workers`): render processes for a batch; 0 picks half the cores,
  at most 4. The default stays 1. With a model backend the parent segments each photo, one at a
  time, into the mask cache, and the workers render from it without loading the model. Eight
  22 MP photos: 136 s on one core, 70 s with threads, 44 s with two workers, 33 s with four.
- `ops.STEPS`: the frozen op order as data.

#### Changed
- The guarded global pass (skin or snow guard) computes the steps before the first guarded op
  once instead of twice. Same pixels.
- `run.json` records `workers`.

### Per-photo adjustments (F3)

#### Added
- `autoedit adjust <photo-or-sidecar> --set sky.exposure=-0.3 --edit "warm the grass a little"`:
  renders one photo again with the settings of its run plus its own adjustments. `--reset` drops
  them. A re-render without adjustments gives the bytes of the batch output.
- A mask cache on disk (`<out>/.autoedit-masks/`, every backend except the stub; `--no-mask-cache`
  or `[segment] mask_cache = false` turns it off): `adjust`, a resumed batch and a later run with
  another style do not segment again. The cache is never unpickled.
- Each sidecar records its run settings (`audit.run_config`, without file paths and without the
  API key), the shoot-consistency nudge (`exposure_bias`), the exported file name and a digest of
  the config files. Per-photo adjustments are stored with `scope: "photo"`.

#### Changed
- `emit.write_outputs` replaces three copies of the write-image, note, write-sidecar sequence.
- Every sidecar has an `adjustments` list, empty when nothing was directed.

#### Known limits
- `adjust` finds the source photo through `run.json` in the output folder, or takes `--source`.
  A sidecar never stores a folder path.
- A run that used the LLM decider needs `--allow-cloud` for a re-render, and the model is asked
  again, so the result can differ from the batch.
- A full re-run renders every photo from the run settings; `--resume` keeps adjusted photos.

### Region instructions (F2)

#### Added
- `--edit "brighten the jacket, darken the sky slightly"` (`[run] edit` in a run file, `edit` in the
  Studio API): plain-language instructions for named regions, parsed locally with no LLM. Any
  concept the segmenter can find may be named, including one that has no rule block.
- `configs/instructions.toml`: the vocabulary as data. Eight verbs (brighten, darken, warm, cool,
  saturate, mute, soften, deepen) with their word forms, amount words (slightly, a little, much),
  and a limit per op.
- An instruction is a delta on top of the rule baseline. A named thing inside another region (a
  jacket inside `subject`) keeps that region's settings and gets the delta on top. No pixel is
  edited by two regions, and region policies apply to the sum.
- The sidecar lists every instruction under `adjustments` with a status (`applied`, `clamped`,
  `not_found`) and one line in `notes`. A clause that was not understood is named, never guessed.

#### Changed
- `paths.config_path` falls back to the packaged file when the active configs folder does not
  have it, so a local tuning copy made before a feature added a config file keeps working.

#### Known limits
- The grammar is small: verb, optional amount, target, joined by "and" or commas. A negation
  ("don't brighten the sky") is rejected.
- Each instructed region costs one more full-frame pass at apply time.
- A region edit runs before the global pass, so a global op that measures the whole frame
  (dehaze) can shift far pixels by a small amount.
- Without SAM 3 the stub segmenter finds a handful of concepts; everything else is reported as
  not found.

### Export keeps camera data (F1)

#### Added
- Edited files carry the source photo's EXIF (capture time, camera, lens, exposure settings,
  artist, copyright) and an embedded sRGB ICC profile. Before, an export had neither.
- Run setting `metadata` (`--metadata`, `[output] metadata` in `defaults.toml`, `metadata` in the
  Studio API): `keep`, `shareable` (the default: the GPS block and the serial numbers of the camera
  and the lens are removed) or `none` (no EXIF).
- Under `keep` and `shareable`, each sidecar's `notes` records what the export did with the
  metadata.

#### Changed
- In the copied EXIF, orientation is reset to upright, pixel size and colour space describe the
  exported file, and `Software` names AutoEdit. The maker note and the embedded thumbnail are not
  copied.

#### Known limits
- `shareable` keeps the names the photographer entered: the artist, the copyright and an owner name
  set in the camera. `none` writes no camera data at all.
- A 16-bit TIFF carries the profile and the basic tags only (camera, capture time, artist,
  copyright). XMP and IPTC blocks (ratings, keywords, captions) are not copied.

### Screenshot loop: depth without haze, neutral colour

Eight changes, each judged blind on a frozen 16-photo panel through the real pipeline with the
SAM 3 backend (three more were tried and rejected). Every rule has a comment in the TOML and a
golden test. The tone report on the 110-RAW Dolomites corpus stays at 0 dark→darker, 0 pushed
into clipping.

#### Added
- `shadows_ev` edit op (`edit/ops.py::shadow_lift`): a black-pinned shadow lift in stops, a
  bounded gain that fades to zero at mid-grey. Inert unless a rules file sets it.
- Look fields `curve_mul` and `exposure_mul` (default 1.0): a look's tonal mood can now scale
  rule values that already carry the safety fades.
- `scripts/contact_sheet.py --panel`: blind A/B contact sheets of two configs dirs (Original |
  A | B | Reference, random side per row, key in a separate JSON), 100% crop sheets, blind-safe
  `facts.txt`, and `--tally` to score written verdicts.

#### Changed
- **Black anchor.** The additive `shadows` lift is paired with an equal negative `blacks`, so
  opening the shadows no longer raises the black floor into a grey veil. The older "deepen
  washed blacks" term only acts on frames without a dark tail.
- **Dark foregrounds** the highlight headroom keeps `exposure` from reaching are opened by
  `shadows_ev` (half of the denied exposure, up to 1.5 stops).
- **Depth follows the lift.** A `curve` rule scales the filmic curve with the exposure actually
  spent, on frames that have no deep shadows of their own.
- **Highlight pull-downs capped** (global highlights ≥ −10, whites ≥ −4; snow region −4…−10 /
  −4…0): white snow and overcast sky are no longer flattened to grey.
- **No unrequested cool grade.** The auto palette no longer infers `cool_blue`
  (`[auto.cool_blue] warmth_veto = -1.0`); `--palette cool_blue` and prompt cues still work.
- **Regions cannot become patches.** Regional exposure lifts are capped at +0.15 EV, the
  mountain region's additive shadow lift is gone, its dehaze fades on dark regions and its local
  contrast uses the end-pinned curve.
- **Output sharpening halved** and no longer repeated per region.
- **`cinematic_preserved`** is colour-neutral (no cool shadow grade, no saturation push, no extra
  dehaze) and takes its depth from `curve_mul`.

#### Known limits
- Within the darkness gate, `cinematic_preserved` differs visibly from `natural` only on photos
  the rules lift. A mood darker than the source needs the gate's opt-out.
- Washed, headroom-limited frames still lack a true black point; that needs a tone-curve op.
- RAW output still sits about 1.3 EV under the camera's own render (`raw_mode = "none"`).

### Auditable autonomous quality workflow

#### Added
- Recursive capture selection, immutable source/artifact provenance, isolated errors,
  bounded safety fallback, native export assessment, and strict resume in
  `scripts/quality_workflow.py`.
- Shared source-relative RGB/luminance clipping, texture, color, gradient, edge and
  finite-pixel assessment. Missing measurements remain unavailable. Observational
  intermediate-stage audits expose damage hidden by later tone operations.
- Separate development-first and bounded-optimization experiments, six RAW controls,
  fixed-mask component comparisons, frozen tuning/holdout protocols, and shard merging.
- Two-arm blind galleries with candidate-specific decode, opaque identities,
  independent random streams, explicit photo ties, strict vote validation and exact binomial scoring.

#### Changed
- Preview-derived experimental RAW development falls back to zero lift with an
  explicit reason; RGB channels determine available headroom. JPEG/TIFF decoding
  and production rendering order are preserved.
- Strict tone reports now fail on added RGB or shadow clipping, invalid exports,
  incomplete sidecars, and source/artifact hash failures.

#### Fixed
- Preserve accepted resume provenance across setup failures, interruptions and transient verification errors without weakening artifact hash checks.
- Reject malformed/nonfinite safety configuration instead of allowing invalid budgets.
- Snapshot per-image options and preserve fixed-mask safety separately from resegmented checks.
- Record actual backend, optional runtime dependencies, and encoding-only remediation reasons.

See [the workflow guide](docs/QUALITY_WORKFLOW.md) for commands, migration and rollback.
The current production default remains in place; numerical gains are not evidence
of aesthetic superiority.

### Shared highlight budget

#### Fixed
- White-point lifts now use highlight headroom remaining after the planned exposure adjustment,
  including intensity. The rules evaluator makes `planned_exposure` available before later rules
  regardless of TOML key order, with an independent value per global/region block. This fixes the
  neutral-frame regression introduced by the highlight knee while preserving its foreground lift.
- `tone_report.py --fail-on-regression` now rejects partial reports. Failed renders, missing or
  invalid sidecars and measurement errors stay isolated but are counted and named in the report.

#### Added
- Tone rows retain any-channel RGB clipping changes and review reasons alongside luminance metrics.
- Blind galleries record public configuration, config/source hashes, backend metadata (revision
  when exposed by the runtime) and
  pipeline sidecars with mask-aware safety results. JPEG quality follows the resolved config
  (95 by default) and supports `--quality`. Whole-frame comparison metrics and blind shuffling remain.

#### Validation and remaining issues
- 322 tests pass; stub CLI smoke emits a JPEG, sidecar and manifest. Full 110-RAW stub report
  is complete with 0 dark→darker and 0 luminance-clipping regressions; three separate RGB
  review flags remain. Real SAM checks confirm two of those RGB flags (0008 and 0042).
- Thirteen SAM risk cases and four native exports pass the tone gates with no review flags.
  A fresh 24-photo/72-variant baseline/camera/AutoEdit gallery also passes both AutoEdit tone
  gates and RGB review, with verified source/config hashes and 23 burst groups. These sets overlap.
- Native crop inspection confirms a remaining defect: regional exposure can flatten bright
  snow texture before global rolloff moves it below the clipping threshold. A region-only knee
  tune did not preserve useful 8-bit highlight amplitude and was not adopted. Reproduction,
  crops and exact results are under `out-validation-2026-09-06/`; no new human rankings exist.

### Highlight detail and clipping review

#### Fixed
- Highlight headroom now measures the 99.5th percentile of per-pixel max(R,G,B), protecting
  individual color channels that the previous luminance estimate could miss. Both positive
  white-point terms use the existing headroom guard; negative highlight recovery stays active.
- Global contrast now fades with highlight headroom in every scene. This prevents the finishing
  pass from consuming the headroom protected by the exposure rules on bright snow/backgrounds.
  Full contrast needs one stop of headroom; legacy stats retain their previous settings.
- New clipping above a configurable 0.5 percentage-point budget triggers review regardless of
  the overall quality score or absolute clipping fraction. Both luminance and any-channel RGB
  clipping are compared with the source, with before/after values in the warning.
- Regression coverage includes contrast goldens across scenes, a bright-tail image through the
  full finishing stack, and a deliberately clipping recipe routed into the review queue.

#### Validation
- 307 tests passed; stub CLI smoke emitted images, sidecars and a run manifest.
- All 110 Dolomites RAWs rendered with the default natural recipe, RAW mode `none` and stub
  backend at 1024px: 0 dark→darker and 0 pushed-into-clipping (previously 0 and 4).
  The four original failures also pass RGB clipping review; one other photo remains flagged
  by the stricter RGB check.

### Studio region controls and preview fidelity

#### Fixed
- Studio sends added/enabled concepts to preview and batch, preserving disabled selections across
  photos. An explicit empty concept list disables region editing instead of restoring defaults.
- Masks displays actual arbitrated region footprints from the preview's segmentation pass, with
  transparent backgrounds and colors matching the concept controls. Stale masks are cleared.
- Preview and variants honor the same RAW development options as export; Studio exposes the
  mode in Settings. Segmentation cache keys include proxy pixels so changing development cannot
  reuse stale masks. The default RAW mode and tone rules are unchanged.
- “None” selects zero photos and disables Run. An explicit empty API selection is rejected before
  a job or output folder is created; omitting `files` still scans the input folder.

### Dark-RAW diagnosis: objective tone gate + EV-correct exposure

A 204-photo two-way blind test on Dolomites CR2s left dark frames dark or darker. Reproduced on the
in-repo 110-pair corpus (`curated-dolomites-summer-2026/selected_raw` + camera JPGs): the libraw
render AutoEdit starts from sits a median **1.4–1.8 EV under the camera's own embedded preview on
every file**; the exposure rule then treated a luma *difference* as stops (0.3 EV asked where ≈3 EV
was the deficit), shadows only responded to clipped pixels, and contrast/blacks (pivot 0.5) erased
the little lift that was applied. The quality gate scored a dark→darker edit 0.94. See
`PROJECT_ASSESSMENT.md`.

#### Added
- `scripts/tone_report.py` + `autoedit/tonemetrics.py`: objective pass/fail numbers for any folder —
  mean/percentile luma, sky-excluded foreground, top/middle/bottom bands, dark-pixel coverage,
  clipping, distance to the camera render, and two flags: **dark photo made darker** and **bright
  photo pushed into clipping**. Reads sidecars (`--out`) or renders in memory (`--render`);
  `--fail-on-regression` makes it an unattended gate.
- New stats (`stats.py`/`contract.py`): `lum_p99`, `headroom_ev` (stops before the 99.5th
  percentile clips), `dark_cov`, `band_top/mid/bottom_p50`; post-edit **regional** stats and
  `decode_ev` in the sidecar, plus a `name: luma a → b` note per region.
- **RAW development candidates** (`imageio.RAW_MODES`, `defaults.toml [decode]`, `--raw-mode`):
  `none` (unchanged default) | `libraw_auto` | `preview_ev` (match the embedded camera preview's
  linear median) | `preview_ev_headroom` (same, capped so ≤ clip_budget reaches white) |
  `tone_target`. `imageio.camera_preview()` exposes the camera render every RAW carries.
- `scripts/raw_benchmark.py`: ranks the development candidates over a RAW folder against the camera
  preview (median |EV gap|, clip violations, dark-scene recovery, per-category consistency,
  outliers, optional pipeline regressions) and names a recommendation — it never flips the default.
- Rules sandbox: safe `log2` / `log`. Blind-test harness: `camera` arm (`--vs-camera`),
  `--stratify N` by source-brightness tercile, burst grouping with per-group significance,
  `metrics.csv` per gallery, `--configs-a/--configs-b`, and a sample-size (power) line.
- Darkness-regression safety gate (`gates.assess`, `rules.toml [quality_gate]`): a dark source made
  materially darker is flagged for review unless the prompt asks for dark (`preserve_terms`).
  `compose.toml` `min_coverage` (a 3% sliver of sky no longer earns a half-frame grad).

#### Added (follow-up pass)
- **Highlight knee** op `highlight_rolloff` (`edit/ops.py`): a soft shoulder in linear light whose
  asymptote is the clip level, applied inside the exposure pass so a lift compresses into white
  instead of clipping. Rule: strength rises as `headroom_ev` falls; the exposure cap gains up to
  0.3 EV when the knee is on. Measured on the highlight-risk subset: −0.16 EV closer to the
  camera render, no new dark→darker, ≤ 1 marginal clip flag.
- `edit/filters.py`: OpenCV fast path for box blur / erosion when the `accel` extra is installed
  (identical numerics to ~5e-6; a 22 MP stub run went 28 s → 21 s). numpy stays the reference.
- `apply_ops` runs white balance → exposure → knee as one linear pass (`ops.light`); the
  standalone `white_balance`/`exposure` ops remain.
- README: first-run SAM 3 notes (gated weights, `huggingface-cli login`, MPS/CUDA/CPU, rawpy).

#### Removed
- `emit = "editable" | "both"`: accepted but never implemented (no XMP hand-off exists). Only
  `baked` remains; `--emit editable` now fails at argument parsing instead of silently writing
  nothing.

#### Changed
- `rules.toml` exposure is **EV-correct**: `0.6·2.2·log2(target/fg_p50)`, capped by `headroom_ev`
  (landscape/other/people; `other` keeps the subject-first priority). Shadows respond to the
  foreground-median deficit and dark coverage, not only to clipped pixels. Contrast and blacks fade
  to zero on dark sources. Mountain/grass/foliage region lifts are EV-correct and relative to the
  foreground median so they compose with the global lift. Legacy zero-filled stats reproduce the old
  output exactly (all new terms sit behind `pro_stats_valid`).
- Tests: 311 (was 265), including per-op proof that no tone op erases a dark-frame lift and
  knee math / routing / rule goldens.

### Pro-tone retune (blind-test-driven)

Two blind tests on real photos (see `scripts/blindtest.py`) established the diagnosis: the engine
architecture was sound (AutoEdit beat a competent global-auto baseline 10/12 on hard blown-sky
photos, p≈0.02), but the *policy* was timid and one auto-decision was actively wrong — the auto
`cool_blue` palette fired at 72–85% strength on scenes with measured positive warmth, fighting the
photo's actual light. On easy, evenly-lit photos the engine was correct but visually indistinguishable
from a decent auto — "they look identical."

#### Added
- `scripts/blindtest.py --rules-a/--rules-b`: config-A-vs-config-B blind mode (shared cached
  segmenter, one SAM pass per photo) — the instrument every rule change below was measured
  through. `score()` now reports an exact binomial p-value and derives method names from the
  manifest instead of a hardcoded 3-way constant. Galleries with more than two methods require
  a predeclared `--pair METHOD_A METHOD_B`; significance output explicitly states its independent-
  photo assumption.
- **New stats** (`stats.py`/`contract.py`): `fg_lum`/`fg_p50` (sky-excluded foreground tone —
  calibrated at ~0.28 vs a sky-skewed `mean_lum` of ~0.6 on real alpine photos); `veil` (a true
  atmospheric-haze estimate — requires lifted-dark-channel *and* smooth *and* desaturated *and*
  not-near-white, so bright snow/high-key scenes score near 0 where the legacy dark-channel
  `haze` stat reads 0.5–0.7); `detail_rms`; `dark_p10`; `snow_cov`/`sky_cov`/`water_cov`;
  `wb_temp_correction`/`wb_tint_correction`/`wb_confidence` (region-aware white-balance signal),
  plus `pro_stats_valid`/`subj_cov` availability signals that distinguish absent stats from a
  legitimate measured zero.
- **Region-aware auto white balance**: measures the colour cast on a natural gray card — SAM's
  `snow` region when present (full confidence), else bright near-neutral pixels (reduced
  confidence). The correction is asymmetric and warmth-preserving: up to +12 warm for a
  blue/overcast cast, floored at −5 cool, fading to zero as the scene's measured warmth rises —
  golden-hour light is read as a subject, never neutralized as a cast.

#### Changed
- **Auto-palette restraint**: the automatic `cool_blue` grade now has a hard warmth veto (skipped
  outright at measured warmth ≥0.008) and every inferred grade is capped end-to-end, even when
  global intensity exceeds 1 (cool_blue ≤40%, others ≤55%) — an unrequested color decision should
  whisper, never fight the photo.
- **Percentile-driven tone policy** ("visibly finished," not just corrected): exposure now targets
  the sky-excluded foreground median; a deliberate black/white point is set from measured
  percentiles on washed/flat frames; contrast adapts to the measured tonal spread; clarity adapts
  to measured local detail; `natural`'s filmic curve strengthened (2.0 → 5.0). Every new expression
  is guarded by the explicit `pro_stats_valid` marker, so legitimate zero-valued measurements use
  the new policy while a sidecar or config lacking the new stats reproduces the previous output.
- 255 dependency-free tests (was 231).

## [0.2.0] — Unreleased — Pivot to standalone open-vocabulary editor

Research established that segmentation-driven auto-masking is already commoditized (Lightroom
Adaptive Presets + Imagen/Aftershoot/Evoto), with **open-vocabulary** region targeting the
only unoccupied lane. Since SAM masks can't enter Lightroom, the product became a standalone
Python tool. Full rationale + design in the approved plan
(`~/.claude/plans/linked-mixing-engelbart.md`).

### Added
- Python package `autoedit` (`src/autoedit/`): decode → SAM 3 segment → resolve (priority
  arbitration, absence gating) → per-region stats → scene → decide → apply → emit.
- Backends behind a `Segmenter` protocol: `StubSegmenter` (heuristic, GPU-free, runs now)
  and `Sam3Segmenter` (real open-vocab, `[sam]` extra, lazy torch).
- Decision layer: `RulesDecider` (sandboxed-AST rule evaluator) + `LlmDecider` (Claude
  structured tool-use, refine/propose, cost caps, graceful fallback to rules).
- Pixel apply engine (`edit/`): WB→exposure→tone→contrast→dehaze→clarity→vibrance, guided
  mask feather, priority compositing, identity no-op.
- `autoedit` CLI (`run` / `doctor` / `presets`), batch orchestrator with per-image error
  isolation + `--resume` + run manifest, sidecar JSON with "why" notes.
- Config-as-data (rules, looks, concepts, defaults); zero-dependency test runner
  (`tests/run_all.py`); Python CI.
- **Styles + brief** (`styles.toml`, `--style`/`--prompt`): pick a look + describe intent
  instead of training on a catalog; brief threaded to the LLM decider.
- **Adjustment vocabulary**: filmic curve, targeted HSL (skin/green/blue), color grading
  (split-tone); styles inject global curve + grade.
- **Compositional masks** (`compose.toml`, `edit/mask.py`): radial vignette + linear sky
  grad placed by reasoning about the scene; `--no-compose`.
- **BYO-key cloud consent**: the LLM path is gated behind `--allow-cloud` + a key, with a
  disclosure and transparent fallback to local rules.
- **Local web app** (`autoedit ui`, `[ui]` extra): FastAPI backend + browser UI over the
  batch engine (pick folder → style → brief → before/after preview → run).
- **Packaging**: configs bundled in the package (`paths.py` resolver) so `pip install
  autoedit` works anywhere; PyPI release workflow; `CONTRIBUTING.md`; refreshed issue
  templates + `FUNDING.yml`. 40 tests passing.

### Changed
- Preview before/after ships as **lossless WebP** (pixel-exact like PNG — the anti-banding
  dither survives — at a much smaller payload); previews render at full resolution (≤4096px).
- `/api/pick` is now **POST** (it registers a trust-boundary root, so it must sit behind the
  origin guard). Quality-gate thresholds moved to data (`rules.toml [quality_gate]`); default
  JPEG export quality aligned at 95 everywhere (preserves the dither).
- Analysis proxies and the dehaze working image resize in **float** (no uint8+dither
  round-trip), so 16-bit sources keep precision through stats.
- New `--no-consistent` flag (CLI parity with the UI's batch-consistency toggle); `doctor`
  prints the resolved configs dir; CLI `train-aesthetic` delegates to `critic.train_from_csv`.

### Fixed (full-codebase review, 2026-07)
- **Safety ordering**: region policies (forbidden ops / caps) are re-enforced after the
  reference tuner — a warm reference can no longer re-introduce e.g. `temp` on snow.
- `[guard].max_chroma_increase` sat inside `[banding]`, so the documented oversaturation
  knob was dead (defaults coincidentally matched). Moved where the engine reads it.
- TIFFs decoded via tifffile now honor the EXIF orientation tag; RAW files carry their
  ISO/exposure-bias EXIF priors; CMYK-with-ICC converts through the correct profile.
- Same-stem sources (`IMG_001.dng` + `IMG_001.jpg`, cross-folder files) no longer silently
  overwrite each other's outputs, sidecars, or dataset-workspace files; image/sidecar/label
  writes are **atomic** (`os.replace`) so a crash never leaves truncated files `--resume` trusts.
- Dataset pairing is **burst-safe**: exact stems match before edit-suffix stripping, so
  `IMG_1-2.jpg` (a different shot) pairs with its own target; bare `copy` no longer mangles stems.
- Review labels survive crashes and concurrent saves (lock + atomic JSON + recovery from the
  append-only CSV). The sidecar reports banding-damped settings that actually rendered; the
  reference image decodes once per run instead of 2-3× per photo.
- Background jobs: controls are no-ops on finished jobs, empty inputs error instead of a
  silent 0-item "done", the registry is capped; curate/critic results count decode failures.
- Classic UI picker updated for the POST route; `compose.toml` typos in `shape`/`from` fail
  loudly; `RunConfig` validates enums/ranges.

### Security (review hardening)
- **Host-header check on every request** (DNS-rebinding defense) alongside the existing
  localhost Origin check on mutations; thumbnail `px` clamped so `/api/thumb` can't serve
  full-resolution images; default output paths resolve inside approved roots *before* the
  trust-boundary check; empty paths fail closed; `api_key` is excluded from every
  serialization path (sidecars, manifests, `model_dump`, `repr`).
- New attack-shaped tests: `..` traversal, symlink escape, foreign-Host/cross-origin
  requests, secret-leak, LLM merge clamping. Suite grew 188 → 231 tests.

### Removed
- Rust engine (`engine/`), Lua Lightroom plugin (`plugin/`), duplicated `rules/`, Rust
  scripts and release workflow — superseded by the standalone Python design.

### Notes
- `PLAN.md` / `OVERVIEW.md` describe the prior Lightroom-plugin product (v0.1) and are kept
  for history; see `README.md` for the current product.

<!--
Per-release template:

## [0.1.0] - YYYY-MM-DD
### Added
### Changed
### Fixed
-->
