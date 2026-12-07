# F68. Scenes across a folder

Status: done (2026-12-03); see "Result" at the end. The design ran as a prototype on a scratch
copy before this spec was written: its tests on both Pythons, and a walk in a browser with the
stub. Size M. Plan entry: [FEATURE_PLAN.md](../FEATURE_PLAN.md), section F68.

## Goal

Under Auto the scene chooses the goal, so a wrong scene is a wrong edit. Today the scene is shown
and corrected on one photo at a time, in Photo editor. The Folder grid and Automatic edit show
none, though every job item carries it. On the owner's card folder the scene matched 79 of 85
sure and owner labels (92.9 %) and, in a batch, 113 of all 147 labels (76.9 %). That leaves 34 of
147 photos with another scene than their label, and nothing in the grid says which.

After F68:

1. **An export says its scene and how it was reached.** A job item, the answer of a single export
   and the answer of the manual export carry the scene, how it was reached (the photo's own
   light, a guess, the neighbours, the broader scene, or the user) and whether Simple made the
   edit.
2. **Folder grid.** The scene on each tile. A **Scene** filter with a count per scene and an
   **Unsure** entry, the unsure photos first. **Set scene** for the ticked photos, with **Undo**.
3. **Automatic edit's result.** Photos per scene, and the unsure ones as a list. Each opens in
   Photo editor on AI Edit, where the Scene field is.
4. **Photo editor.** The Scene field shows under every style, and the preview sends a scene set
   by hand under every style, as a batch already does. A preview, an export and a tile agree.

No engine change, no new setting, no new route, no new dependency. Nothing under `src/autoedit/`
outside `web/` changes, and `autoedit run` writes the same bytes. No scene is released yet, so
every Auto photo reads "Simple made the edit" today. The grid is ready for the first release.

## Decisions

### The owner's answers

None were needed. The plan entry says "Owner: nothing", and no choice below is the owner's alone:
each has a default and a way back.

### Taken without the owner

| Decision | Chosen | Reverse it by |
|---|---|---|
| What an export's answer gains | `scene` (a job item has it today), `scene_how` (one of `user`, `direct`, `default`, `neighbours`, `broader`, or empty) and `auto_simple` (only with `audit.auto`). The same three on a job item, on `/run-one` and on the manual export | Drop the two new keys from `snapshot()` and the two answers. The page then shows the scene alone |
| Where they come from | One function, `jobs.scene_report(result)`. It reads what the sidecar holds: `result.scene`, `audit.auto`, `audit.run_config.scene`. Nothing is measured again | Nothing: there is no second source |
| "From neighbours" | Read from the reason's words. `AutoPhoto.select` appends `"; shoot agrees on <scene>"`, and the audit has no field for it. Test 2 runs the real `select` and fails when the words part ways | A key in `AutoPhoto.audit()` once an engine change is allowed. `scene_how` then reads the key, and `_FROM_SHOOT` goes |
| What "unsure" is | `scene_how` is `broader`, `default` or `neighbours`, the most doubtful first. No confidence threshold in the app: the engine's own flags decide. The daylight guess counts, because it is the one answer the engine's neighbour rule itself overrules | Take a value out of `UNSURE` in `scenes.js` |
| People and other subjects under Auto | No statement (an empty `scene_how`). Auto has no goals for them | Give them a value in `scene_how` and a row in `HOW` |
| Where "used Simple" shows | In the tile's tooltip, in the batch's Done note and per scene in Automatic edit's result. Not on the tile's face: while no scene is released it would be on every tile | Add it to the text of `sceneLine` |
| A scene set by hand | Applies under every style, in the preview and in the export alike. The batch sent it under every style already. The preview sent it only under Auto. Photo editor's Scene field shows under every style, with a hint where the style has no Auto goals | Put `o.style === 'auto' &&` back in `photo.js::options`, hide the field, and stop `folder.js::editPhotos` from sending `scene` under other styles. Without that last part a preview and its export differ again |
| Whether the scene of an export is kept | Yes, in the project's `files` map: `sceneUsed`, `sceneHow`, `autoSimple`, beside `out`. No version change: `recipeReview`, `qualityReason` and `objectChecks` came the same way | Drop the three keys from `snapshot()`, `loadProject` and `projects.py`. Tiles then show a scene only until the page reloads |
| Reading the scene back from sidecars when a folder opens | Not built. An export from before F68 shows no scene until it is exported again | Read each export's sidecar in the `/list` pass: one file read per photo |
| The tile's words | The table of section 4. Two lines at most on the tile, the whole sentence in the tile's `title` | Change `HOW` in `scenes.js` |
| The filter | A second select, **Scene**, after **Show**: All scenes, Unsure, one entry per scene in the folder, No scene yet, each with its count over the whole folder. Hidden until one export's scene is known. It filters by the scene the export used, not by the saved choice | Remove the select. `view.scene` stays empty and nothing else changes |
| "Unsure first" | Inside every Scene entry other than All scenes. All scenes keeps the folder's order, so nothing moves in a folder nobody filtered | Sort always: drop `view.scene ?` in `visibleFiles()` |
| What Set scene changes | The ticked photos of the current view, on every page of it. Not every ticked photo of the folder, as Edit N photos and Recipes take: all photos start ticked, and a filter must not reach photos nobody is looking at. The sheet says how many ticked photos stay outside | `sceneTargets = () => state.files.filter(f => f.checked)` |
| How the scene is chosen | A sheet with eight radio buttons (Detect automatically and the seven scenes), none chosen at first, then **Apply**. No select that acts on change | Nothing: it is an access rule |
| Undo | One button in the status line. It steps a photo back only where the bulk change is still its last step. The offer ends when a batch starts, a folder opens or another Set scene is applied | Remove the button. Each photo's own history still holds the step |
| While a batch runs | Set scene is disabled, as Edit N photos is. The filter works, and its views fill as exports land | Drop `running()` from the button's test |
| Automatic edit's result | **Scenes**: photos per scene with the unsure and Simple counts. **Check the scene of N photos**: the unsure ones, the most doubtful first, each a button that opens the original in Photo editor on AI Edit | Remove `sceneReport` from `drawJob` |
| How Photo editor opens on AI Edit | A one-use `state.editorTool`, set by Automatic edit, read and cleared by `photo.js` at mount. No route change | A route parameter, when a second caller needs it |
| A photo opened from that list without a shoot receipt | Opens under Auto with the folder's settings (`{style:'auto', ai_enabled:true}`), with no history step. Saved edits are never replaced | Nothing: today's code fails there |
| Where the names live | A new `static/app/scenes.js` with no imports: the scene list (it was inside `photo.js`), the words, the filter's entries and the order. Folder, Photo editor and Automatic edit load it | Move its content into `folder.js` and import from there |

## Design

### What ran before this spec

Every change below ran on a scratch copy of `src/` and `tests/`, with `autoedit.__file__` checked
to lie in the copy:

- Tests 1 to 3 and 6 on the system Python and on `.venv`; test 4 on `.venv` (it needs `tifffile`
  and is skipped on the system Python). All fail on today's tree, where the functions are missing.
- The new node harness, the additions to three harnesses and the one line in a fourth. All eight
  harnesses pass on the whole prototype, and on the state after T2 alone.
- 45 single-line reversions of the page code. Each makes its harness fail. "Tests" names 14.
- The existing tests of the nine touched test files: 44 passed and 1 skipped on the system
  Python, 45 passed on `.venv`.
- Both whole suites, on a complete copy of the tree with the prototype and tests 1 to 6 as they
  are written under "Tests": 1,494 passed on `.venv`, and 1,489 passed with 5 skipped on the
  system Python. Those are the numbers of acceptance check 1. The shoot-receipt step of test 9
  came after that run. Only `tests/test_app_reopen.py` reads its harness, and it passed again
  on both Pythons.
- A walk in a browser with the stub: all fifteen states of "The walk", on the sample set and on
  a copy of `test-corpus/`, in light and dark, at 1,024 px and at 375 px.

The code blocks are that prototype's. It is not in the repository. A Builder keeps every name
that a test, another task or a user reads: the three field names, the three project keys, the
exports of `scenes.js`, `setScene`, `undoScene`, the ids `scene-filter` and `photo-scene`, the
class names, and every text on the page.

### 1. What an export says about its scene

Three answers name an export to the page: a job item (`web/jobs.py`), the answer of `/run-one`
(`service.run_one`) and the answer of the manual stage's export (`/editor/export`,
`web/manual_stage.py::export`). All three gain the same fields from one function.

| Field | Value | Read from |
|---|---|---|
| `scene` | The engine's scene id. A job item has it today | `result.scene` |
| `scene_how` | `user`, `direct`, `default`, `neighbours`, `broader`, or empty | `audit.auto` and `audit.run_config.scene` |
| `auto_simple` | True when Simple made the edit under Auto, false when Auto did. Absent without `audit.auto` | `not audit.auto.target` |

`scene_how`, in the order the function asks:

| Value | When | Meaning |
|---|---|---|
| `user` | `run_config.scene` is set | The user chose the scene. Under any style: the pipeline lets it win over everything (`pipeline.py:532`) and, under Auto, leaves the neighbours out for that photo (`pipeline.py:557`) |
| empty | There is no `audit.auto` | A style without Auto goals. Nothing is said |
| `broader` | Auto's scene is `landscape` | Auto could not tell the light and fell back to the broader scene |
| `neighbours` | The reason holds `"; shoot agrees on "` | A daylight guess took the scene (mist or sunset) of the frames taken around it that showed their own light (`consistency.neighbour_scenes`; the window is `[shoot] window_min` in `src/autoedit/configs/auto.toml`, 10 minutes today) |
| `direct` | `audit.auto.direct` | The frame's own sky or light decided |
| `default` | Daylight without `direct` | Nothing in the frame said otherwise |
| empty | Anything else | People and other subjects |

Two readings need care.

- **The user's choice comes from `run_config.scene`, not from the reason.** `scene.classify`
  writes "scene chosen by the user" for every override, and the night-sky setting passes a night
  frame through the same override (`pipeline.py:532`; read, not run).
- **"From neighbours" comes from the reason's words.** `AutoPhoto.select` appends
  `"; shoot agrees on <scene>"` (`styles.py:172`). The audit has no field for it, and F68 may not
  change the engine. So `jobs.py` reads the words, and test 2 runs the real `select` and compares.
  `audit.auto.shoot` does not tell: each of the sample set's three frames carries
  `shoot = {scene: landscape, median: {}}`, and none took a scene from its neighbours.

`web/jobs.py`, after `_safety`:

```python
# How a photo's scene was reached (F68), as the app shows it beside the scene.
SCENE_HOW = ("user", "direct", "default", "neighbours", "broader")
# The words AutoPhoto.select adds to its reason when a photo takes the scene of its shoot. The audit
# has no field for it and F68 changes no engine code, so the words are read here. A test in
# tests/test_jobs.py runs the real select and fails when the two part ways.
_FROM_SHOOT = "; shoot agrees on "


def scene_how(auto, chosen) -> str:
    """`auto`: the sidecar's audit.auto, or None when the style has no Auto goals. `chosen`: the
    scene the user set (audit.run_config.scene), or None.

    "user": set by hand, under any style. The others are Auto's: "broader" (it could not tell the
    light and fell back to `landscape`), "neighbours" (the frame gave no sign of its own and took
    the scene of the frames around it), "direct" (the frame's own sky or light decided), "default"
    (daylight, because nothing in the frame said otherwise). "": no statement (Simple, or people
    and other subjects)."""
    if chosen:
        return "user"
    if not auto:
        return ""
    if auto.get("scene") == "landscape":
        return "broader"
    if _FROM_SHOOT in (auto.get("reason") or ""):
        return "neighbours"
    if auto.get("direct"):
        return "direct"
    return "default" if auto.get("scene") == "daylight" else ""


def scene_report(result) -> dict:
    """What a job item, the answer of /run-one and the manual export say about a photo's scene,
    read from the result as its sidecar holds it."""
    auto = result.audit.get("auto")
    out = {"scene": result.scene,
           "scene_how": scene_how(auto, (result.audit.get("run_config") or {}).get("scene"))}
    if auto:
        out["auto_simple"] = not auto.get("target")
    return out
```

`Item` gains two fields:

```python
    scene_how: str = ""              # one of SCENE_HOW, or "" when nothing says how the scene was reached
    auto_simple: bool | None = None  # under Auto: whether Simple made the edit; None without Auto
```

`_run` (line 450). `item.out, item.scene = image_out, result.scene` becomes:

```python
                report = scene_report(result)
                item.scene, item.scene_how, item.auto_simple = report["scene"], report["scene_how"], report.get("auto_simple")
                item.out = image_out          # last: a snapshot that shows the export shows its scene
```

**The order is a rule.** The page takes an item's scene at the moment it first sees its `out`
(`folder.js::applySnap` compares a receipt that holds `out` and no scene field). A snapshot taken
between two assignments must therefore never show `out` without the scene.

`snapshot()` (line 507): each item gains `"scene_how": i.scene_how` beside `"scene"`, and
`**({"auto_simple": i.auto_simple} if i.auto_simple is not None else {})`.

`service.run_one` (line 934): `from .jobs import _note_input_dir, scene_report`, and the answer
becomes `{"image_out": image_out, "sidecar": sidecar, "result": result.model_dump(), **scene_report(result)}`.

`manual_stage.export` (line 267), its last lines:

```python
        # The folder's tile says the scene of this export (F68). Without an AI stage there is none.
        report = jobs.scene_report(result) if "run_config" in result.audit else {}
        return {"image_out": image, "sidecar": sidecar, **report}
```

The manual export's result is the AI stage's result (`editor_files.working_picture`), so its scene
is the one the photo was developed under. A photo developed by hand alone (`editor_original`) has
no pipeline run: its result is built with the scene `manual` and no `run_config`, and the answer
names no scene. The answer travels unchanged through the route and `editor_native.js` to
`photo.js`'s `onExport`.

`/preview` is unchanged. Photo editor reads `scene` and `audit.auto` from it today.

### 2. What the project keeps

The page keeps the three fields on a photo's entry in `state.files` as `sceneUsed`, `sceneHow`
and `autoSimple`. The project's `files` map stores them beside `out`.

**The rule: the three fields describe the file that `exported` names.** A tile must never show a
scene its export did not use. So every writer of `exported` sets them or forgets them:

| Writer of `exported` | Where | The scene fields |
|---|---|---|
| A batch item | `folder.js::applyBatchItem` (line 190) | `noteScene(file, item)`, also when the photo changed since it was sent: the scene belongs to the export |
| A single export | `photo.js::save`, after `/run-one` (line 706) | `noteScene(me.file, j)` |
| The manual stage's export | `photo.js`, `onExport` (line 1183). It also receives the native stage's `/run-one` answer | `noteScene(file, result)`: the AI stage's scene, or none |
| Copy to similar | `photo.js::rememberCopied` | Left alone. The same file is rendered again from its own sidecar, under its own scene (`sync.py`; read, not run) |
| Opening a folder | `folder.js`, the `/list` pass (line 62) | Forgotten when the listing points the photo at a file with another name than the project knew |
| Loading the project | `project.js::loadProject` (line 201) | Restored |

`web/projects.py` (line 167). The allowed keys of a `files` entry gain three, each validated:

```python
                _object(value, {"checked", "status", "out", "dirty", "recipeReview", "qualityReason", "objectChecks",
                                "sceneUsed", "sceneHow", "autoSimple"}, "file")
                if "sceneUsed" in value:          # the scene of the export in `out` (F68)
                    _text(value["sceneUsed"], "sceneUsed", 40)
                if "sceneHow" in value:
                    from .jobs import SCENE_HOW
                    if value["sceneHow"] not in SCENE_HOW:
                        raise ValueError("unsupported sceneHow")
                if "autoSimple" in value and type(value["autoSimple"]) is not bool:
                    raise ValueError("autoSimple must be true or false")
```

`sceneUsed` is text of at most 40 characters, not one of a list: the engine also answers `night`,
and the page shows an id it does not know as it is, through `textContent`.

`project.js`. `snapshot()` (line 129), after `out`:

```js
      // F68: the scene that export used, how it was reached and whether Simple made the edit.
      ...(f.sceneUsed ? { sceneUsed: f.sceneUsed } : {}), ...(f.sceneHow ? { sceneHow: f.sceneHow } : {}),
      ...(typeof f.autoSimple === 'boolean' ? { autoSimple: f.autoSimple } : {}),
```

`loadProject` (line 201), after `out`:

```js
    if (typeof savedFile.sceneUsed === 'string') f.sceneUsed = savedFile.sceneUsed;
    if (typeof savedFile.sceneHow === 'string') f.sceneHow = savedFile.sceneHow;
    if (typeof savedFile.autoSimple === 'boolean') f.autoSimple = savedFile.autoSimple;
```

The `/list` pass of `folder.js` (line 62) re-points a photo at the export with its stem. It
compares file names, not paths: the page joins paths with `/` and the server spells them its own
way.

```js
      state.files.forEach(f => { const p = done.get(stemOf(f.name)); if (!p) return;
        if (!f.status) f.status = 'finished';
        // Another file than the project knew: its scene is not known (F68). Names, not paths: the two are spelled by different code.
        if (baseName(f.exported || '') !== baseName(p)) noteScene(f);
        f.exported = p; });
```

### 3. The shared module: `static/app/scenes.js`

New, 67 lines, no imports. The scene list moves here from `photo.js`. `pyproject.toml` ships
`static/app/*` and `app.py` serves any `/app/<name>.js` that exists, so no packaging or route
changes.

```js
// Scenes across a folder (F68): the names a photographer reads, and what a tile, the Scene filter and
// Automatic edit's result say about the scene an export used. No imports: three screens load this file.

// The Scene field's choices, in its order. '' lets AutoEdit detect the scene.
export const SCENES = [['', 'Detect automatically'], ['sunset', 'Sunset'], ['twilight', 'Twilight'], ['daylight', 'Daylight'],
  ['mist', 'Overcast or mist'], ['landscape', 'Landscape'], ['people', 'People'], ['other', 'Other']];
const NAMES = { ...Object.fromEntries(SCENES), night: 'Night' };
export const sceneName = scene => NAMES[scene || ''] || scene;

// How Auto reached a scene it was not sure of, the most doubtful first. The Unsure entry of the
// filter, the order inside a scene and Automatic edit's list all read this one list.
export const UNSURE = ['broader', 'default', 'neighbours'];
const HOW = {   // how the scene was reached: [on the tile, as a sentence]
  broader: ['unsure', 'Auto could not tell the light, so it used the broader scene.'],
  default: ['a guess', 'Nothing in the photo showed its light, so Auto took daylight.'],
  neighbours: ['from neighbours', 'The photo gave no sign of its own, so Auto took the scene of the photos taken around it.'],
  user: ['set by you', 'You set this scene.'],
};
const MADE = { true: 'Simple made the edit.', false: 'Auto made the edit.' };

// Keep on `file` what a job item or the answer of /run-one says about the export it made.
// With nothing given, the scene of the export is no longer known.
export function noteScene(file, from) {
  delete file.sceneUsed; delete file.sceneHow; delete file.autoSimple;
  if (!from || !from.scene) return file;
  file.sceneUsed = from.scene;
  if (from.scene_how) file.sceneHow = from.scene_how;
  if (typeof from.auto_simple === 'boolean') file.autoSimple = from.auto_simple;
  return file;
}

// What a tile says: {text, title}, or null when nothing is known. `chosen` is the scene saved for
// the photo. A scene reads as the export's own only when the export used it.
export function sceneLine(file, chosen) {
  const want = chosen || '', used = file.sceneUsed || '', mine = file.sceneHow === 'user';
  if (want ? !(mine && used === want) : mine) {
    return { text: sceneName(want) + ' · not exported yet',
      title: (want ? 'Scene set to ' + sceneName(want) + ', not exported yet.' : 'The scene is detected again from the next edit on.')
        + (used ? ' The export used ' + sceneName(used) + (mine ? ', set by you.' : '.') : '') };
  }
  if (!used) return null;
  const how = HOW[file.sceneHow];
  return { text: sceneName(used) + (how ? ' · ' + how[0] : ''),
    title: ['Scene: ' + sceneName(used) + '.', how && how[1], MADE[file.autoSimple]].filter(Boolean).join(' ') };
}

export const isUnsure = file => UNSURE.includes(file.sceneHow);

// The Scene filter's entries: [value, label, count], counted over every photo given. '?unsure'
// and '?none' are not scenes; a scene's value is its name. The chosen entry stays when it is empty.
export function sceneOptions(files, chosen = '') {
  const counts = {};
  for (const f of files) if (f.sceneUsed) counts[f.sceneUsed] = (counts[f.sceneUsed] || 0) + 1;
  const ids = [...new Set([...SCENES.map(([id]) => id), ...Object.keys(counts).sort(), chosen])]
    .filter(id => id && id[0] !== '?' && (counts[id] || id === chosen));
  const none = files.filter(f => !f.sceneUsed).length;
  return [['', 'All scenes', files.length], ['?unsure', 'Unsure', files.filter(isUnsure).length],
    ...ids.map(id => [id, sceneName(id), counts[id] || 0]),
    ...(none || chosen === '?none' ? [['?none', 'No scene yet', none]] : [])];
}

export const sceneMatch = (file, filter) => !filter
  || (filter === '?unsure' ? isUnsure(file) : filter === '?none' ? !file.sceneUsed : file.sceneUsed === filter);

// For Array.prototype.sort, which is stable: the unsure photos first, the rest in the order given.
const rank = file => { const at = UNSURE.indexOf(file.sceneHow); return at < 0 ? UNSURE.length : at; };
export const unsureFirst = (a, b) => rank(a) - rank(b);
```

### 4. The tile

A tile says the scene its export used and how it was reached. A scene that is chosen and not
exported yet says so, in place of the export's scene.

| What is known | On the tile | In the tile's `title` |
|---|---|---|
| No export and no choice | Nothing | Nothing |
| The photo showed its own light | `Daylight` | "Scene: Daylight. Simple made the edit." |
| Daylight because nothing said otherwise | `Daylight · a guess` | "Scene: Daylight. Nothing in the photo showed its light, so Auto took daylight. Simple made the edit." |
| The scene of the frames around it | `Overcast or mist · from neighbours` | "Scene: Overcast or mist. The photo gave no sign of its own, so Auto took the scene of the photos taken around it. Simple made the edit." |
| Auto could not tell the light | `Landscape · unsure` | "Scene: Landscape. Auto could not tell the light, so it used the broader scene. Simple made the edit." |
| People or other subjects, or a style without Auto goals | `People` | "Scene: People. Simple made the edit." Under a style without Auto goals: "Scene: People." |
| Set by hand, and the export used it | `Sunset · set by you` | "Scene: Sunset. You set this scene. Simple made the edit." |
| Set by hand, not exported with it yet | `Sunset · not exported yet` | "Scene set to Sunset, not exported yet. The export used Landscape." |
| Back to detection after an export under a scene set by hand | `Detect automatically · not exported yet` | "The scene is detected again from the next edit on. The export used Sunset, set by you." |

- "set by you" shows only when the export answered `scene_how: user` with the scene that is
  saved for the photo. Every other pairing of a choice and an export reads "not exported yet".
- "Simple made the edit." becomes "Auto made the edit." with the first released scene.
- The `title` joins the recipe review, the error and the scene sentence with " · ", as today's
  title joins the first two.

Layout. `.cell-name` becomes a stack at the tile's bottom: the Sequence mark to the right, the
scene line, then the file name on one line with an ellipsis. The scene line and the Sequence
mark share one look, white on a dark ground: they lie on a photo in both themes. The scene line
takes two lines at most, so a 109 px tile at 375 px keeps its photo, its tick box and its status
dot free.

`folder.js::tile` (line 373):

```js
  f.sceneLine = el('span', { class: 'cell-scene', hidden: true });
  f.cell = el('li', { class: 'cell' }, f.btn, f.box, f.dot, f.recipeLabel,
    el('span', { class: 'cell-name' },
      f.burst ? el('span', { class: 'burst-label', title: 'Photos taken within two seconds of the next frame' }, 'Sequence') : null,
      f.sceneLine, el('span', { class: 'cell-file' }, f.name)));
```

`paintAll`, inside the loop over the tiles, in place of the line that sets `f.btn.title`
(line 353):

```js
    const line = sceneLine(f, photo.scene);
    f.sceneLine.textContent = line ? line.text : ''; f.sceneLine.hidden = !line;
    f.btn.title = [f.recipeReview, f.error, line && line.title].filter(Boolean).join(' · ');
```

`workspace.css`. The two rules for `.cell-name` and `.burst-label` (lines 11 and 12) become:

```css
.cell-name { position: absolute; left: 0; right: 0; bottom: 0; padding: var(--sp-2); color: #fff; font-size: var(--fs-s); background: linear-gradient(transparent, rgb(0 0 0 / .72)); pointer-events: none; }
.cell-file { display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
/* Above the name: the Sequence mark to the right, then the scene the export used (F68). Each has its own dark ground. */
.burst-label, .cell-scene { display: block; width: fit-content; max-width: 100%; margin-bottom: 2px; border-radius: var(--r-s); padding: 2px 5px; font-size: 11px; line-height: 1.3; color: #fff; background: rgb(0 0 0 / .65); }
.burst-label { margin-left: auto; }
/* Two lines at most, so a narrow tile keeps its photo and its tick box; the tile's title holds the whole sentence. */
.cell-scene { display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; overflow: hidden; }
.scene-filter { display: inline-flex; align-items: center; gap: var(--sp-2); }
/* The Set scene sheet: one row per choice, each a full-height target, as are its two buttons. */
.sheet-body .scene-choices { gap: 0; }
.scene-choices label { display: flex; align-items: center; gap: var(--sp-2); min-height: 44px; }
.scene-choices ~ button { min-height: 44px; }
.automatic-scenes ul { margin: var(--sp-2) 0 0; padding-left: 1.2em; }
```

The batch's Done note gains two parts (`folder.js::applySnap`, before the line that writes
"Done: …"):

```js
    const told = (s.items || []).filter(i => i.out).map(i => noteScene({}, i));
    const doubt = told.filter(isUnsure).length, simple = told.filter(t => t.autoSimple).length;
    if (doubt) bits.push(doubt + ' with an unsure scene');
    if (simple) bits.push('Auto used Simple for ' + photos(simple));
```

It then reads, for the sample set under Auto: "Done: 3 photos in AutoEdit Exports · 3 with an
unsure scene · Auto used Simple for 3 photos".

### 5. The Scene filter and the order

A second select after **Show**, with the label **Scene** (`id="scene-filter"`).

| Entry | Value | Shows |
|---|---|---|
| `All scenes · N` | empty | Every photo, in the folder's order |
| `Unsure · n` | `?unsure` | The photos whose export is unsure of its scene. Listed at 0 too, as "Needs review · 0" is |
| `<Scene> · n` | The scene id | One entry per scene an export used, in the Scene field's order. An id the list does not know follows, by name |
| `No scene yet · n` | `?none` | Photos with no known scene: never exported, exported before F68, or developed by hand alone. Listed when there is one |

- Counts are over the whole folder, as the counts of **Show** are.
- The field is hidden until one export's scene is known.
- It filters by the scene the export used, not by the saved choice. After Set scene the photos
  stay in the view they were in and read "… · not exported yet", until they are edited again. A
  view never empties under the user's hands.
- The chosen entry stays in the list at 0, so the select never holds a value it does not show.
  The empty grid then reads "No photos match this view. Choose All and All scenes to see your
  folder."
- It combines with **Show**, **Sequence** and **Find**: a photo must pass all four. Choosing an
  entry goes back to the first page.
- **Order.** Inside every entry other than All scenes the unsure photos come first: `broader`,
  then `default`, then `neighbours`. The rest follow in the folder's order (the sort is stable).
- The sort lives in `visibleFiles()`, so the pages, a shift-click range of tick boxes and the
  focus after coming back from a photo all follow the order shown. A tile still opens its own
  photo: `paintGrid` hands each tile its index in `state.files`.
- While a batch runs the filter works. Its entries and counts change as exports land, and inside
  a scene a tile moves when its export arrives.
- The options are built again only when the set of entries changes; otherwise only their texts
  change. A progress snapshot does not tear down a select the user has open.
- It is not built with `folder.js`'s `select` helper: its options change after it is built, and
  the helper reads `e.target`.

`visibleFiles()` (line 320):

```js
function visibleFiles() {
  const shown = state.files.filter(f => (view.filter === 'all' || visibleStatus(f) === view.filter || (view.filter === 'attention' && ['review', 'failed'].includes(visibleStatus(f))))
    && (!view.hits || view.hits.has(f.path)) && (!view.burst || f.burst === view.burst) && sceneMatch(f, view.scene));
  return view.scene ? shown.sort(unsureFirst) : shown;   // inside a scene, the photos Auto was not sure of come first
}
```

`paintAll`, after the loop over the tiles:

```js
  u.setScene.disabled = !sceneTargets().length || running();
  u.undo.hidden = !view.undo;
  const entries = sceneOptions(state.files, view.scene), signature = entries.map(entry => entry[0]).join('\n');
  if (signature !== u.scene.dataset.signature) {   // the scenes in the folder change only as exports land
    u.scene.replaceChildren(...entries.map(([value]) => el('option', { value })));
    u.scene.dataset.signature = signature;
  }
  entries.forEach(([, label, count], at) => { u.scene.options[at].textContent = label + ' · ' + count; });
  u.scene.value = view.scene;
  u.sceneField.hidden = !view.scene && !state.files.some(f => f.sceneUsed);
```

`view` (line 17) and its reset in `loadFolderPath` (line 56) gain `scene: '', undo: null`.

`mount` (lines 522 to 540):

```js
    const undo = el('button', { type: 'button', hidden: true, 'aria-label': 'Undo set scene', on: { click: undoSetScene } }, 'Undo');
    const line = el('div', { class: 'statusline' }, note, undo, pause, cancel);
    const setSceneButton = el('button', { type: 'button', class: 'line', on: { click: openSetScene } }, 'Set scene');
    const scene = el('select', { id: 'scene-filter' });
    scene.addEventListener('change', () => { view.scene = scene.value; view.page = 0; paintAll(); });
    const sceneField = el('span', { class: 'scene-filter', hidden: true }, el('label', { htmlFor: 'scene-filter' }, 'Scene'), scene);
```

The tools row becomes `el('label', null, all, ' ', allText), setSceneButton, el('span', { class: 'grow' }),
burstControl, el('label', { htmlFor: 'show' }, 'Show '), filter, sceneField, review, findNote, clear`.
`view.ui` gains `setScene: setSceneButton, undo, scene, sceneField`. The empty grid's text becomes
'No photos match this view. Choose All and All scenes to see your folder.'

### 6. Set scene and Undo

**Set scene** is a button in the tools row, after the All tick box. It is enabled when at least
one ticked photo is in the current view and no batch runs.

It changes `sceneTargets()`: the ticked photos of the current view, on every page of it.

The sheet, opened with `openSheet('Set scene for N photos', …)`:

1. "For the ticked photos in this view. The next edit uses the scene; the exports stay as they
   are until then."
2. When ticked photos lie outside the view: "1 more ticked photo is outside this view and will
   not change." or "3 more ticked photos are outside this view and will not change."
3. A `<fieldset class="scene-choices">` with the legend "Scene" and eight radio buttons in the
   order of `SCENES`: Detect automatically, Sunset, Twilight, Daylight, Overcast or mist,
   Landscape, People, Other. None is chosen at first.
4. "Under Auto the scene chooses the goal. Other styles only tell people, landscape and other
   photos apart."
5. **Apply** (primary, disabled until a choice is made) and **Cancel**.

Nothing changes before **Apply**. The sheet is the page's `<dialog>`: Escape and the × close it,
and the browser puts the focus back on **Set scene**.

**Apply** calls `setScene(targets, choice)`: one `updatePhoto(path, { scene })` per photo. That
is one step in the photo's own history, the step Photo editor's Scene field makes. A photo that
already has the choice gets no step. Then the status note, which is the status line's
`role="status"` span:

- "Scene set to Sunset for 4 photos. The next edit uses it."
- "The scene is detected again for 3 photos, from the next edit on."
- "Nothing changed: these photos already had that choice." No Undo is offered then.

What follows from `updatePhoto` as it is today: an exported photo reads as changed since its
export, and its shoot fit (`base.auto_shoot`) is dropped, as when the Scene field changes in
Photo editor. Undo brings the fit back.

**Undo** is a button in the status line, before Pause and Cancel, with the name "Undo set
scene". It shows while `view.undo` holds the rows of the last Set scene. A row keeps the photo's
values before and after the change, as JSON text. `undoScene(rows)` steps a photo back with
`undoPhoto` only when both hold:

- the photo's values are still what the change left, and
- the top of its history is still what the change found.

So a photo edited since keeps its scene. That is also so when the edit was taken back by hand
(the history is two steps longer) or was made without a history step. The note reads "Undone for
4 photos." or "Undone for 1 of 4 photos. The others were changed since and keep their scene."
Afterwards the focus moves to **Set scene**: the Undo button is hidden and must not keep it. An
undone step can be redone in Photo editor.

The offer ends when a batch starts, a folder is loaded or another Set scene is applied. It
survives a visit to a photo: `view` outlives the screen.

`folder.js`, a new section before "find". `undoPhoto` joins the imports from `./project.js`, and
`SCENES, sceneName, sceneLine, sceneOptions, sceneMatch, unsureFirst, isUnsure, noteScene` come
from `./scenes.js`. `editPhotos` (line 273) sets `view.undo = null` beside `view.note = 'Starting…'`.

```js
/* ---- scenes (F68) ---------------------------------------------------------------------------- */
// "Set scene" takes the ticked photos of the view, on every page of it. Edit N photos and Recipes
// take every ticked photo of the folder; here a filter must not reach photos nobody is looking at.
const sceneTargets = () => visibleFiles().filter(f => f.checked);
const photos = n => n + (n === 1 ? ' photo' : ' photos');

// One step in each photo's own history. Returns what Undo needs: the photos that changed.
// ponytail: one updatePhoto per photo, each a search through state.files. Batch it if a folder of
// tens of thousands is slow.
export function setScene(files, scene) {
  const rows = [];
  for (const file of files) {
    const before = JSON.stringify(getPhotoValues(file.path));
    updatePhoto(file.path, { scene: scene || undefined });
    const after = JSON.stringify(getPhotoValues(file.path));
    if (after !== before) rows.push({ path: file.path, before, after });
  }
  return rows;
}

// Steps a photo back only where the bulk change is still its last step: its values are what the
// change left, and the step before them is what the change found. Returns how many went back.
export function undoScene(rows) {
  let count = 0;
  for (const row of rows) {
    if (JSON.stringify(getPhotoValues(row.path)) !== row.after
      || JSON.stringify(getPhoto(row.path).history?.at(-1)) !== row.before) continue;
    undoPhoto(row.path); count++;
  }
  return count;
}

function openSetScene() {
  const targets = sceneTargets(), outside = state.files.filter(f => f.checked).length - targets.length;
  if (!targets.length || running()) return;
  openSheet('Set scene for ' + photos(targets.length), (body, close) => {
    let choice = null;
    const apply = el('button', { type: 'button', class: 'primary', disabled: true, on: { click: () => {
      const rows = setScene(targets, choice);
      view.undo = rows.length ? rows : null; view.kind = '';
      view.note = !rows.length ? 'Nothing changed: these photos already had that choice.'
        : choice ? 'Scene set to ' + sceneName(choice) + ' for ' + photos(rows.length) + '. The next edit uses it.'
          : 'The scene is detected again for ' + photos(rows.length) + ', from the next edit on.';
      close(); paintAll();
    } } }, 'Apply');
    // No null may reach append(): the page would show it as the word.
    body.append(...[
      el('p', null, 'For the ticked photos in this view. The next edit uses the scene; the exports stay as they are until then.'),
      outside ? el('p', { class: 'fine' }, outside + ' more ticked ' + (outside === 1 ? 'photo is' : 'photos are') + ' outside this view and will not change.') : null,
      el('fieldset', { class: 'scene-choices' }, el('legend', null, 'Scene'),
        ...SCENES.map(([value, label]) => el('label', null,
          el('input', { type: 'radio', name: 'set-scene', value, on: { change: () => { choice = value; apply.disabled = false; } } }), ' ' + label))),
      el('p', { class: 'fine' }, 'Under Auto the scene chooses the goal. Other styles only tell people, landscape and other photos apart.'),
      apply, el('button', { type: 'button', class: 'line', on: { click: close } }, 'Cancel')].filter(Boolean));
  });
}

function undoSetScene() {
  const rows = view.undo || []; view.undo = null;
  const count = undoScene(rows);
  view.kind = ''; view.note = 'Undone for ' + (count === rows.length ? photos(count) + '.'
    : count + ' of ' + photos(rows.length) + '. The others were changed since and keep their scene.');
  paintAll();
  view.ui.setScene.focus();   // the Undo button is hidden now: keep the keyboard where the work is
}
```

`applyBatchItem` (line 190): `if (item.out) file.exported = item.out;` becomes
`if (item.out) { file.exported = item.out; noteScene(file, item); }`.

### 7. Photo editor: the scene under every style

Today `photo.js::options` sends a photo's scene only when the style is `auto` (line 78), the
Scene field is hidden under every other style (lines 834, 1147 and 1160), and `applyStyle` drops
the scene when the style is not `auto`. But `folder.js::editPhotos` sends a photo's `scene` with
every style, and the engine uses it under every style. So a photo with a scene previews one way
and exports another. Set scene makes that case common. F68 closes it.

Measured with the stub on the prototype: for each of the seven scenes, under the default style,
`standard`, `natural` and `auto`, the result's scene is the chosen one and `scene_how` is `user`.
Under a style without Auto goals only people, landscape and other change pixels. The finer scenes
render as landscape there.

Changes in `photo.js`:

1. Import: `import { SCENES, noteScene } from './scenes.js';`
2. `options()` (line 78): `if (p.scene) o.scene = p.scene;   // under every style, as Edit N photos sends it (F68)`
3. The note under the field (line 178). With `audit.auto` it shows the reason and the fallback,
   as today. Without it: 'Only Auto uses the finer scenes. Here the scene tells people, landscape
   and other photos apart.'
4. `save()`, after the line that sets `me.file.exported` (line 708): `noteScene(me.file, j);`
5. `syncEditControls` loses `u.sceneField.hidden = u.style.value !== 'auto';` (line 834).
6. The local `scenes` list goes (line 1141). The select's options come from `SCENES`.
7. `u.sceneField = el('div', {class:'field'}, …)`: no `hidden` (line 1147).
8. `applyStyle`: `updatePhoto(file.path, {style, scene:u.sceneOverride.value || undefined, ai_enabled:true});`
9. The style select's listener: `u.style.addEventListener('change', () => { if (me.editing) applyStyle(); });`
10. `onExport` of the manual panel (line 1183), after the line that sets `file.exported`:
    `noteScene(file, result);   // the AI stage's scene; none when the photo was developed by hand alone`
11. `mount`, its last lines (line 1318):

```js
    const tool = state.editorTool; state.editorTool = '';   // one use: Automatic edit's unsure list asks for 'ai' (F68)
    if (editor) selectSection(tool || 'adjust');
```

The Guided photo screen has no Scene field and gains none. It sends the scene through the same
`options()`, so its preview agrees with the export too.

### 8. Automatic edit's result

`modes.js::drawJob` gains `...sceneReport(s.items),` after `aiReceipt(s.items),` (line 230).

- **Scenes**: an `h3` and a list with one row per scene, in the Scene field's order. A row reads
  "Landscape · 3 photos · 3 unsure · edited with Simple". The unsure part shows when there is
  one. "edited with Simple" shows when Simple made all of them, "2 edited with Simple" when it
  made some. Under a style without Auto goals a row reads "Landscape · 3 photos".
- **Check the scene of N photos**: a `<details class="automatic-issues">`, as the lists beside
  it. The unsure photos, the most doubtful first, each a link button with the file's name,
  followed by the tile's words: "a.jpg Landscape · unsure". Absent when no photo is unsure.
- Only an item with an export and a scene counts. A job record from before F68 has no
  `scene_how`: its rows show counts alone. One with no `scene` shows no list.

A row opens the original through `reopenGroup(item, 'ai')`:

- `state.editorTool = 'ai'` is set before the photo loads. `photo.js` reads it once at mount,
  clears it and opens that section. Without it Photo editor opens on Adjust, as today.
  `editorTool` is a plain key on `state`, set as `editorMode` is.
- A photo with saved edits opens with them, and the toast says "Opened this photo with its saved
  edits.", as today.
- A photo without a shoot receipt opens under Auto with the folder's settings, with no history
  step. Today `reopenGroup` reads `item.auto_shoot.intensity` and fails there; it is only offered
  for items that have a receipt.

The list "Open original in Photo editor" stays as it is and opens on Adjust.

```js
// Photos per scene, then the ones Auto was not sure of, each a way into Photo editor (F68).
function sceneReport(items) {
  const rows = items.filter(i => i.out && i.scene).map(i => noteScene({ item: i }, i));
  if (!rows.length) return [];
  const doubt = rows.filter(isUnsure).sort(unsureFirst);
  return [el('div', { class: 'automatic-scenes' }, el('h3', null, 'Scenes'),
    el('ul', null, ...sceneOptions(rows).filter(([value]) => value && value[0] !== '?').map(([value, label, count]) => {
      const own = rows.filter(r => r.sceneUsed === value), unsure = own.filter(isUnsure).length, simple = own.filter(r => r.autoSimple).length;
      return el('li', null, el('strong', null, label), ' · ' + [photoCount(count), unsure ? unsure + ' unsure' : '',
        simple ? (simple === count ? '' : simple + ' ') + 'edited with Simple' : ''].filter(Boolean).join(' · '));
    }))),
  doubt.length ? el('details', { class: 'automatic-issues' },
    el('summary', null, 'Check the scene of ' + photoCount(doubt.length)),
    el('ul', null, ...doubt.map(r => el('li', null, button(r.item.name, () => reopenGroup(r.item, 'ai'), 'link'), ' ' + sceneLine(r).text)))) : null];
}

async function reopenGroup(item, tool = '') {
  const {loadPhotoPath} = await import('./folder.js');
  const {getPhotoValues, updatePhoto, persistProject} = await import('./project.js');
  const previousMode = state.editorMode;
  state.editorMode = true; state.editorTool = tool;   // the section Photo editor opens on, read once by photo.js
  try {
    if (!await loadPhotoPath(item.src)) { state.editorMode = previousMode; state.editorTool = ''; return; }
    const current = getPhotoValues(item.src);
    // Reopening must never replace work the photographer has already saved by hand.
    if (Object.keys(current).length) { toast('Opened this photo with its saved edits.'); return; }
    const shoot = item.auto_shoot;
    // Without a shoot receipt only the style is known: the photo opens under Auto with the folder's settings.
    updatePhoto(item.src, shoot ? {style:'auto', ai_enabled:true, look:'', reference:'', intensity:shoot.intensity,
      scene:shoot.scene_override || undefined, base:{auto_shoot:shoot}, ...(item.reopen || {})}
      : {style:'auto', ai_enabled:true}, {history:false});
    await persistProject();
  } catch (err) { toast(err.message); }
}
```

The import: `import { noteScene, sceneLine, sceneOptions, isUnsure, unsureFirst } from './scenes.js';`

### Rules for the Builders

- **Nodes come from `el()` only.** `tests/test_next_page.py` refuses `innerHTML` and its kin.
- **No `null` into `append()` or `replaceChildren()`.** `el()` drops a `null` child, the DOM
  writes it as the word. F67's walk found one. The sheet's list is filtered.
- **No `<form>`, no `<style>`, no `style` attribute.** The page's policy has `form-action 'none'`
  and `style-src 'self'`: a style set from script is refused without a word. Every rule goes into
  `workspace.css`.
- **States in words**, never by colour alone.
- **Handlers close over their nodes** and do not read `e.target`, so a node test can call them.
- **Imports.** `folder.js` gains `undoPhoto` and the names from `./scenes.js`, nothing else.
  `tests/js/edit_step_selection.cjs` stands in for `folder.js`'s imports and needs `./scenes.js`
  in its resolver. `scenes.js` imports nothing.
- **No engine file.** Nothing under `src/autoedit/` outside `web/` changes. No config file, no
  setting, no route: `tests/snapshots/api_v1.json` stays as it is.
- **The protected areas** of `docs/AGENT_ROUTING.md` are not touched.

## Files

`src/autoedit/web/jobs.py`, `service.py`, `manual_stage.py`, `projects.py`;
`src/autoedit/web/static/app/scenes.js` (new), `project.js`, `folder.js`, `photo.js`, `modes.js`,
`workspace.css`; `tests/test_jobs.py`, `tests/test_web_workspace.py`, `tests/test_manual_stage.py`,
`tests/test_app_modes.py`, `tests/js/folder_scenes.cjs` (new), `tests/js/edit_step_selection.cjs`
(one line), `tests/js/guided_photo.cjs`, `tests/js/automatic_settings.cjs`,
`tests/js/folder_reopen.cjs`; `CHANGELOG.md`, `README.md`, `APP_GUIDE.md`, `ARCHITECTURE.md`,
`GLOSSARY.md`, `docs/FEATURE_PLAN.md`.

No engine file, no config file, no new route, no new dependency, no packaging change.

## Tasks

| Task | Tier | What | Proof |
|---|---|---|---|
| T1 | Builder (Sonnet, medium) | Section 1 and the server half of section 2: `web/jobs.py`, `web/service.py`, `web/manual_stage.py`, `web/projects.py`, and tests 1 to 4 | `PYTHONPATH=src python3 -m pytest tests/test_jobs.py tests/test_web_workspace.py tests/test_manual_stage.py -q --deselect tests/test_manual_stage.py::test_a_run_of_manual_saves_is_one_undo_step_and_leaves_one_file`, then `PYTHONPATH=src .venv/bin/python tests/run_all.py test_jobs.py test_web_workspace.py test_manual_stage.py` |
| T2 | Builder (Sonnet, medium), beside T1: no file is shared | The page half of section 2 and sections 3 to 6: `scenes.js` (new), `project.js`, `folder.js`, `workspace.css`, tests 5 and 6 with `tests/js/folder_scenes.cjs` (new), and the one line in `tests/js/edit_step_selection.cjs` | `PYTHONPATH=src python3 -m pytest tests/test_app_modes.py tests/test_app_reopen.py tests/test_edit_step_client.py tests/test_guided_photo.py tests/test_recipe_rerouting.py tests/test_next_page.py -q` |
| T3 | Builder (Sonnet, medium), after T2: it imports `scenes.js`, and its harnesses load the real `folder.js` and `project.js` | Sections 7 and 8: `photo.js`, `modes.js`, and tests 7 to 9 in `tests/js/guided_photo.cjs`, `automatic_settings.cjs` and `folder_reopen.cjs` | The command of T2 |
| T4 | The session, inline (every text is written out below) | "The docs" | `grep -c "F68" CHANGELOG.md` prints 1 |
| T5 | The session | Both suites, the stub run with its hashes, the public-repo check | Acceptance checks 1 to 3 and 5 |
| T6 | The session | "The walk" | Acceptance check 4 |
| T7 | Checker (Opus, high) | The diff against this spec and `CLAUDE.md`. In particular: no file outside `web/`, the tests and the docs changed; every writer of `exported` sets or forgets the scene (the table of section 2); `item.out` is assigned after the scene fields; "set by you" shows only for an export that answered `user` with the saved scene; `_FROM_SHOOT` is the words `AutoPhoto.select` writes; Set scene is off while a batch runs and Undo keeps its two conditions; no `innerHTML`, no inline style, no `<form>`. It reruns at least five of the reversions under "Tests" | Findings as `file:line` |
| T8 | The session | The plan's row, a "Result" section here, the commit block | — |

T1's deselected test is not F68's: see "Found on the way", item 4.

For all three Builders:

- Tests use the stub only. No test loads a model or reaches the network.
- Stand-in paths must not look like a home folder: `/photos/shoot`, `/out/a.jpg`. The
  public-repo guard refuses the others.
- CI also runs on Windows. A Python test builds its paths from `tmp_path`. A node harness keeps
  to its own forward-slash stand-ins.
- In a node harness, objects made by the page belong to another realm, and `assert.deepEqual`
  fails on them. Compare `JSON.stringify` texts.
- `tests/js/folder_reopen.cjs` needs `importModuleDynamically: moduleFor` on its
  `SourceTextModule`s: `modes.js` imports `folder.js` and `project.js` on a click.
- No edit outside the task's files. When a test of another area fails, stop and report.

### The docs (T4)

`CHANGELOG.md`, a new section above F67's:

```
## [Unreleased] — Scenes across a folder (F68)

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
```

`README.md`. The paragraph that starts "**Simple** is the default local edit." becomes:

```
**Simple** is the default local edit. In **AI Edit**, choose **Auto** to see which scene the editor
detects. You can correct the scene and undo the correction, on one photo or, in the folder grid,
for all ticked photos at once (**Set scene**). The grid names each export's scene and filters by
it, with the photos Auto was not sure of first. Auto uses Simple until that scene has passed its
blind evaluation. [Auto release plan](docs/plans/F62-auto.md)
```

`APP_GUIDE.md`:

- "Automatic edit", after "The result screen links to the saved files.": "It lists the photos per
  scene and, under **Check the scene of N photos**, the ones Auto was not sure of. Each opens in
  Photo editor on **AI Edit**, where **Scene** corrects it."
- "Photo editor", after "or choose **Undo** to restore the previous edit.": "**Scene** is there
  under every style, and a scene you set goes with the preview and the export alike. Only Auto
  uses the finer scenes. The other styles tell people, landscape and other photos apart."
- "Folder (home)", three new bullets after "Per-photo looks, intensity, reference choices and
  adjustments also apply to **Edit N photos**.":

```
- Each tile names the scene its export used and how Auto came to it: nothing more when the photo
  showed its own light, **a guess** (daylight, because nothing said otherwise), **from
  neighbours** (the scene of the photos taken around it), **unsure** (Auto could not tell the
  light and used the broader scene) or **set by you**. A scene that is set and not exported yet
  reads **not exported yet**. Hover a tile for the whole sentence and for whether Simple or Auto
  made the edit.
- **Scene**, beside **Show**, filters by the scene the exports used. **Unsure** collects the
  photos to check, and inside a scene those come first. A photo stays in its view after its
  scene is changed, until it is edited again.
- **Set scene** sets the scene of the ticked photos in the current view, on every page of it, or
  returns them to detection. The next edit uses it. **Undo** in the status line takes the change
  back for the photos that were not changed since. Set scene is off while a batch runs.
```

- Web API reference, the row of `POST /api/v1/jobs`: its purpose becomes "Background edit batch +
  live progress. Each item names its `scene`, how it was reached (`scene_how`) and, under Auto,
  whether Simple made the edit (`auto_simple`)."

`ARCHITECTURE.md`, "Background jobs (`web/jobs.py`)", a new last sentence: "Each item of a
snapshot names the scene its export used, how it was reached (`scene_how`: `user`, `direct`,
`default`, `neighbours`, `broader` or empty) and, under Auto, whether Simple made the edit
(`auto_simple`). `jobs.scene_report` reads all three from the result as its sidecar holds it, and
`/run-one` and the manual export answer with the same fields (F68)."

`GLOSSARY.md`, **Scene**. After "Shown to the user, who can correct it." add: "Auto can be unsure
of it: it guessed daylight, took the scene of the photos around it, or fell back to the broader
scene."

`docs/FEATURE_PLAN.md` (T8): the F68 row's status and a link to this spec.

### The walk (T6)

With the stub, in the Browser pane. Nothing here loads a model or reaches the network.

A launcher in the session's scratch folder, never committed:

1. Copies `src/` to a frozen tree, puts it first on the path and asserts that `autoedit.__file__`
   lies in the copy.
2. Sets `AUTOEDIT_ALLOW_ANY_PATH=1` for its own process, so the page can open a scratch folder
   without the native folder dialog.
3. Serves `create_app(paths.configs_dir(), local_only=True, profile=<an empty scratch folder>)`
   with uvicorn on a free port, its output in a log file.

Beside it, a scratch copy of `test-corpus/` (its two JPEGs). Exports land in `AutoEdit Exports`
beside the photos, so the repository's own folder is never opened.

In the page:

- Never click **Open photo**, **Open folder**, **Choose photo** or **Choose folder**, and never
  press Ctrl or Cmd + O. Each opens a native dialog on the owner's screen. The sample set comes
  from **Try a sample set**. The corpus copy is opened from the page's console:
  `(await import('./app/folder.js')).loadFolderPath('<the copy>')`.
- The region finder is Stub throughout. **Try a sample set** in the Folder workspace sets it. For
  the corpus copy and for Automatic edit, set it in Settings › Object selection setup before the
  first edit. Automatic edit sends the finder as it is.
- Auto for a folder is Settings › Look › Style › `auto`.
- Read each state as text through the DOM. Read `document.visibilityState` first: when it says
  `hidden`, screenshots are stale.

The sample set, under Auto (three generated landscapes; Auto is unsure of each):

1. Folder workspace, **Try a sample set**: three tiles, no scene line, no Scene filter, **Set
   scene** enabled.
2. Style `auto`, **Edit 3 photos**. Each tile reads "Landscape · unsure", and its title "Scene:
   Landscape. Auto could not tell the light, so it used the broader scene. Simple made the
   edit." The note: "Done: 3 photos in AutoEdit Exports · 3 with an unsure scene · Auto used
   Simple for 3 photos". The Scene filter appears: "All scenes · 3", "Unsure · 3",
   "Landscape · 3".
3. Scene › Unsure, then **Set scene**: the title "Set scene for 3 photos", eight choices, none
   chosen, **Apply** disabled. Escape closes the sheet, and nothing changed.
4. **Set scene** › Sunset › **Apply**: "Scene set to Sunset for 3 photos. The next edit uses
   it." The three tiles read "Sunset · not exported yet" and stay in the Unsure view. **Undo**
   shows.
5. **Undo**: "Undone for 3 photos." The tiles read "Landscape · unsure" again, and the focus is
   on **Set scene**.
6. **Set scene** › Sunset again. Open the first tile in Photo editor without loading the folder
   again, which would end the offer: run
   `(await import('./app/main.js')).state.editorMode = true` in the console, then click the
   tile. Choose **AI Edit**: the Scene field shows Sunset. Change it to Twilight, **Run AI
   Edit**, and go back with **‹ Library**. That tile reads "Twilight · not exported yet", and
   the note and **Undo** are still there. **Undo**: "Undone for 2 of 3 photos. The others were
   changed since and keep their scene." The other two tiles read "Landscape · unsure" again,
   and the focus is on **Set scene**.

A scratch copy of `test-corpus/`, under Auto (Auto reads people and mist):

7. Open the copy, style `auto`, **Edit 2 photos**. `quality-smoke-dark.jpg` reads "People", with
   the title "Scene: People. Simple made the edit." `quality-smoke-neutral.jpg` reads "Overcast
   or mist": it showed its own light, so no words follow. The note: "Done: 2 photos in AutoEdit
   Exports · Auto used Simple for 2 photos". The filter: "All scenes · 2", "Unsure · 0",
   "Overcast or mist · 1", "People · 1".
8. Scene › People: one tile. **Set scene**: "Set scene for 1 photo" and "1 more ticked photo is
   outside this view and will not change." **Cancel**.
9. Scene › All scenes. **Set scene** › Sunset › **Apply**: both tiles read "Sunset · not
   exported yet". **Edit 2 photos**: both read "Sunset · set by you", and the filter reads "All
   scenes · 2", "Unsure · 0", "Sunset · 2". Both sidecars in `AutoEdit Exports` hold the scene
   `sunset`, also under `audit.run_config`.
10. Reload the page and open the copy again. The tiles and the filter read as in state 9.
11. Style back to Default. **Set scene** › Detect automatically › **Apply**: "The scene is
    detected again for 2 photos, from the next edit on.", and both tiles read "Detect
    automatically · not exported yet". **Edit 2 photos**: the tiles read "People" and
    "Landscape", with the titles "Scene: People." and "Scene: Landscape." The note says nothing
    about Auto.

Automatic edit:

12. Finder Stub. Automatic edit, **Try a sample set**, local style Auto, **Run AI Edit &
    export**. The result shows **Scenes** with "Landscape · 3 photos · 3 unsure · edited with
    Simple", and **Check the scene of 3 photos** with three rows, each a file name and
    "Landscape · unsure".
13. Click the first row: Photo editor opens on that photo with **AI Edit** selected and the
    **Scene** field shown. The toast reads "Opened this photo with its saved edits.": states 2
    and 6 left values on every sample photo (the shoot fit, and the first photo's own edits),
    and they are kept.
14. Back in Automatic edit: **Choose more photos**, **Try a sample set**, local style Simple,
    run. **Scenes** reads "Landscape · 3 photos", and there is no list to check.

Looks:

15. States 2 and 4, the open sheet of state 3 and state 12, in light and in dark
    (`prefers-color-scheme`), at about 1,024 px and at 375 px. No horizontal scroll. A tile's
    scene line takes two lines at most and covers neither the tick box nor the status dot (a
    tile is 109 px wide at 375 px). The sheet fits without scrolling inside it (343 by 744 px in
    the prototype); each choice and both of its buttons are at least 44 px high. **Set scene**
    and the Scene select are 40 px high, as the row's other controls, and **Undo** is as tall as
    Pause and Cancel. The console stays clean.

All fifteen states were seen in the prototype's walk, with these texts. Tests 5 and 8 hold the
texts too.

## Tests

Tests 1 and 2 in `tests/test_jobs.py`, 3 in `tests/test_web_workspace.py`, 4 in
`tests/test_manual_stage.py`, 5 and 6 in `tests/test_app_modes.py`. Tests 7 to 9 are additions
to node harnesses that existing Python tests run. The existing
`test_saved_auto_scene_reaches_batch_and_legacy_simple_is_preserved` stays.

| # | Test | Asserts |
|---|---|---|
| 1 | `test_a_batch_reports_each_scene_and_how_sure_auto_was` | A batch of four photos under Auto, two of them with a scene set (sunset, people): the items read `sunset`/`user`, `people`/`user`, `landscape`/`broader`, `landscape`/`broader`, each with `auto_simple` true, and each equals what its sidecar holds, the two set scenes included. Under `standard` with one scene set: `people`/`user` and `landscape` with an empty `scene_how`, no `auto_simple`, no `audit.auto`. `run_one` answers with the same fields. For each of the seven scenes, under the default style and under Auto, `run_one` answers that scene with `user` |
| 2 | `test_scene_how_reads_what_auto_select_writes` | The real `AutoPhoto.select`, on built `Scene` values: direct, default, broader, and empty for people and other. A daylight guess with a shoot of another scene is `neighbours`, takes that scene, and its reason holds `jobs._FROM_SHOOT`. A shoot that agrees changes nothing. A chosen scene is `user`, with or without Auto. `SCENE_HOW` is the five values |
| 3 | `test_projects_keep_the_scene_an_export_used` | A project with `sceneUsed`, `sceneHow` and `autoSimple` saves and loads unchanged. Refused with `ValueError`: a `sceneHow` outside the list or empty, an `autoSimple` that is not a bool, a `sceneUsed` that is no text or longer than 40 characters, an unknown key. The stored project is unchanged afterwards |
| 4 | `test_a_manual_export_says_the_scene_of_its_ai_stage` | Needs `tifffile`. A manual export over an AI stage under Auto with the scene mist answers `mist`, `user`, `auto_simple` true, and its sidecar holds the scene, `run_config.scene` and `audit.manual`. Over a plain AI stage: a scene, an empty `scene_how`, no `auto_simple`, equal to its sidecar. Developed by hand alone: the answer's keys are `image_out` and `sidecar`, and the sidecar's scene is `manual` |
| 5 | `test_folder_scenes_tiles_filter_set_scene_and_undo` (`tests/js/folder_scenes.cjs`) | The steps listed below |
| 6 | `test_the_scene_choices_are_the_engines` | The ids of `SCENES` in `scenes.js`, read as text, are the empty one first and then exactly the values of `RunConfig`'s `scene` |
| 7 | Additions to `tests/js/guided_photo.cjs` (run by `tests/test_guided_photo.py`) | Under Simple the Scene field is shown with the eight labels. A chosen scene reaches the preview's body under `standard`, and **Run AI Edit** keeps it. **Export** records what `/run-one` answers (`people`, `user`, no `autoSimple`). A manual export's answer with a scene is recorded; one without makes the file forget all three. `editorTool = 'ai'` opens AI Edit once and is cleared; the next mount opens Adjust |
| 8 | Additions to `tests/js/automatic_settings.cjs` (run by `tests/test_app_modes.py`) | A job with an unsure landscape, a sure mist, a landscape set by the user and a failed photo: the rows read "Overcast or mist · 1 photo" and "Landscape · 2 photos · 1 unsure · edited with Simple"; the summary reads "Check the scene of 1 photo"; its one row reads "a.jpg Landscape · unsure" and starts with a button. A job whose items have no scene shows no list |
| 9 | Additions to `tests/js/folder_reopen.cjs` (run by `tests/test_app_reopen.py`) | From the list of two unsure photos: the first row opens `#/edit/0` with `state.editorTool` `'ai'`, the photo's values are exactly `{"style":"auto","ai_enabled":true}` and its history is empty. The second row opens a photo with saved edits: the toast says so and its values are unchanged. In a second job whose items carry a shoot receipt, the first row opens its photo with the style `auto`, the receipt's intensity and `base.auto_shoot` equal to the receipt, and an empty history |

Tests 1 to 6, as they ran. Each uses the helpers and imports its file has today: `_img` and
`_wait` in `tests/test_jobs.py`, `_source` in `tests/test_manual_stage.py`, `_run` in
`tests/test_app_modes.py`.

```python
def test_a_batch_reports_each_scene_and_how_sure_auto_was(tmp_path):
    import json
    from pathlib import Path
    from autoedit.web import service

    service.approve_root(str(tmp_path))
    files = []
    for index in range(4):
        path = tmp_path / f"frame{index}.jpg"
        _img(path)
        files.append(str(path))
    chosen = {files[0]: {"scene": "sunset"}, files[1]: {"scene": "people"}}
    job = _wait(jobs.start(str(tmp_path), files, str(tmp_path / "auto"), {"backend": "stub", "style": "auto"},
                           photo_options=chosen))
    items = jobs.snapshot(job)["items"]
    assert all(i["status"] in ("finished", "review") for i in items), items
    assert [(i["scene"], i["scene_how"]) for i in items] == [
        ("sunset", "user"), ("people", "user"), ("landscape", "broader"), ("landscape", "broader")]
    assert all(i["auto_simple"] is True for i in items)        # no scene is released: Simple made each edit
    for item in items:                                         # the item says what the sidecar holds
        sidecar = json.loads(Path(item["out"]).with_suffix(".autoedit.json").read_text())
        assert sidecar["scene"] == item["scene"]
        audit = sidecar["audit"]
        assert jobs.scene_how(audit["auto"], audit["run_config"].get("scene")) == item["scene_how"]
        assert bool(audit["auto"]["fallback"]) == item["auto_simple"]
        assert audit["run_config"].get("scene") == chosen.get(item["src"], {}).get("scene")
    # Simple: a scene set by hand still reaches the sidecar; nothing is said about Auto.
    job = _wait(jobs.start(str(tmp_path), files, str(tmp_path / "simple"), {"backend": "stub", "style": "standard"},
                           photo_options={files[0]: {"scene": "people"}}))
    items = jobs.snapshot(job)["items"]
    assert [(i["scene"], i["scene_how"]) for i in items[:2]] == [("people", "user"), ("landscape", "")]
    assert all("auto_simple" not in i for i in items)
    sidecar = json.loads(Path(items[0]["out"]).with_suffix(".autoedit.json").read_text())
    assert sidecar["scene"] == "people" and "auto" not in sidecar["audit"]
    # One photo saved from Photo editor answers with the same three fields.
    saved = service.run_one(files[2], str(tmp_path / "one"), {"backend": "stub", "style": "auto", "scene": "mist"})
    assert (saved["scene"], saved["scene_how"], saved["auto_simple"]) == ("mist", "user", True)
    saved = service.run_one(files[2], str(tmp_path / "two"), {"backend": "stub"})
    assert (saved["scene"], saved["scene_how"]) == ("landscape", "") and "auto_simple" not in saved
    # A tile reads "set by you" only when the export answers with the scene that was set. So for every choice:
    for style in ({}, {"style": "auto"}):
        for scene in ("sunset", "twilight", "daylight", "mist", "landscape", "people", "other"):
            saved = service.run_one(files[3], str(tmp_path / "each"), {"backend": "stub", "scene": scene, **style})
            assert (saved["scene"], saved["scene_how"]) == (scene, "user"), (style, scene, saved["scene"])


def test_scene_how_reads_what_auto_select_writes():
    from autoedit.paths import config_path
    from autoedit.scene import Scene
    from autoedit.styles import AutoPhoto, load_auto, load_styles, style_for
    style = style_for("auto", load_styles(config_path("styles.toml")))
    cfg = load_auto(config_path("auto.toml"), style)

    def how(detected, shoot=None, chosen=None):
        choice = AutoPhoto.select(detected, style, cfg, 1.0, False, None, shoot)
        return jobs.scene_how(choice.audit(), chosen), choice

    sure = Scene("landscape", 0.8, "sunset", "gold light in the sky", True)
    guess = Scene("landscape", 0.6, "daylight", "daylight exposure or bright, well-defined highlights", False)
    lost = Scene("landscape", 0.48, "landscape", "no clear lighting signature; low confidence", False)
    assert how(sure)[0] == "direct"
    assert how(guess)[0] == "default"
    assert how(lost)[0] == "broader"
    assert how(Scene("people", 0.7))[0] == "" and how(Scene("other", 0.5))[0] == ""
    answer, choice = how(guess, {"scene": "mist", "median": {}})
    assert answer == "neighbours" and choice.scene == "mist"
    assert jobs._FROM_SHOOT in choice.reason                   # the words this module reads are the ones select writes
    # A shoot that agrees with the frame, or only carries the settings pull, changes nothing.
    assert how(guess, {"scene": "daylight", "median": {}})[0] == "default"
    assert how(sure, {"scene": "sunset", "median": {}})[0] == "direct"
    assert how(lost, {"scene": "landscape", "median": {}})[0] == "broader"
    # A scene set by hand wins, with or without Auto.
    assert how(guess, {"scene": "mist", "median": {}}, chosen="sunset")[0] == "user"
    assert jobs.scene_how(None, "people") == "user" and jobs.scene_how(None, None) == ""
    assert set(jobs.SCENE_HOW) == {"user", "direct", "default", "neighbours", "broader"}


def test_projects_keep_the_scene_an_export_used(tmp_path):
    folder = tmp_path / "photos"; folder.mkdir()
    profile = tmp_path / "profile"; profile.mkdir()
    path = str(folder / "a.jpg")
    service.approve_root(str(folder))
    data = {"version": 1, "folder": {}, "photos": {path: {"scene": "sunset", "history": [], "future": []}},
            "files": {path: {"checked": True, "status": "finished", "out": str(folder / "out.jpg"),
                             "sceneUsed": "night", "sceneHow": "broader", "autoSimple": True}}, "last_index": 0}
    projects.save(str(folder), data, str(profile))
    assert projects.load(str(folder), str(profile)) == data
    entry = data["files"][path]
    for key, bad in (("sceneHow", "certain"), ("sceneHow", ""), ("autoSimple", "yes"), ("autoSimple", 1),
                     ("sceneUsed", 7), ("sceneUsed", "x" * 41), ("sceneGuess", "sunset")):
        with pytest.raises(ValueError):
            projects.save(str(folder), {**data, "files": {path: {**entry, key: bad}}}, str(profile))
    assert projects.load(str(folder), str(profile)) == data


def test_a_manual_export_says_the_scene_of_its_ai_stage(tmp_path):
    pytest.importorskip("tifffile")
    import tifffile
    path, profile = _source(tmp_path)
    cfg = paths.configs_dir()
    checksum = manual_stage.save(path, {"light": {"exposure": .3}}, "test-base", None, profile,
                                 baseline={"light": {"exposure": 0}})["manual"]["sha256"]
    rendered = tmp_path / "returned.tif"
    tifffile.imwrite(rendered, np.full((40, 60, 3), 26000, dtype=np.uint16))

    def export(options, out):
        full = editor_files.working_picture(path, options, cfg, profile, full_size=True)
        return manual_stage.export(path, full["ticket"], checksum, rendered, str(tmp_path / out), cfg, profile)

    with patch.dict("os.environ", {"XDG_CACHE_HOME": str(tmp_path)}):
        answer = export({"backend": "stub", "style": "auto", "scene": "mist"}, "a")
        assert (answer["scene"], answer["scene_how"], answer["auto_simple"]) == ("mist", "user", True)
        sidecar = json.loads(Path(answer["sidecar"]).read_text())
        assert sidecar["scene"] == "mist" and sidecar["audit"]["run_config"]["scene"] == "mist" and sidecar["audit"]["manual"]
        answer = export({"backend": "stub"}, "b")              # a plain AI stage: the flat test colour reads as people
        assert answer["scene"] and answer["scene_how"] == "" and "auto_simple" not in answer
        assert json.loads(Path(answer["sidecar"]).read_text())["scene"] == answer["scene"]
        answer = export({"backend": "stub", "editor_original": True}, "c")     # developed by hand alone
        assert set(answer) == {"image_out", "sidecar"}
        assert json.loads(Path(answer["sidecar"]).read_text())["scene"] == "manual"


def test_folder_scenes_tiles_filter_set_scene_and_undo():
    _run("folder_scenes.cjs")


def test_the_scene_choices_are_the_engines():
    import re
    from typing import get_args
    from autoedit.contract import RunConfig
    source = (Path(__file__).parents[1] / "src" / "autoedit" / "web" / "static" / "app" / "scenes.js").read_text(encoding="utf-8")
    block = source[source.index("export const SCENES = ["):source.index("];", source.index("export const SCENES = ["))]
    offered = re.findall(r"\['([a-z]*)', '", block)
    engine = [value for part in get_args(RunConfig.model_fields["scene"].annotation) for value in get_args(part)]
    assert offered[0] == "" and sorted(offered[1:]) == sorted(engine), (offered, engine)
```

**Test 5, the harness.** It loads the real `main.js`, `folder.js`, `project.js`, `scenes.js` and
`modes.js` into a `vm` context, as `tests/js/folder_reopen.cjs` does, with that file's `Element`
stand-in. The stand-in gains `options` (its `OPTION` children), `scrollIntoView`, a
`choose(value)` that sets the value and fires `change`, and a `focus()` that records the element
in `Element.focused`. Stubs stand in for `settings.js`, `photo.js`, `tools.js`, `share.js`,
`presets.js` and `workflow.js`. The fake `fetch` answers `/groups` (five photos, `a.jpg` to
`e.jpg`, in `/photos/shoot`), `/project`, `/settings/schema`, `/list` and `/jobs`. Timers never
fire, so the batch arrives as the answer of `POST /jobs`: at once as `done`, or held as `running`
until a click on Pause posts `/jobs/job/control`, which answers with the finished batch. The
server's words per photo: a `daylight`/`direct`, b `daylight`/`default`, c `landscape`/`broader`,
d `mist`/`neighbours`, e `landscape`/`broader`, all with `auto_simple` true; a photo sent with a
scene answers that scene with `user`.

Its steps, in order:

1. Before any export: every tile's scene line is hidden, the Scene field is hidden, **Set
   scene** is enabled. Its sheet reads "Set scene for 5 photos" and holds none of "outside this
   view", `null`, `undefined`, `false`. Cancel leaves the note empty.
2. Detect automatically, applied to photos that have no scene: "Nothing changed: these photos
   already had that choice.", Undo hidden, no history on a photo.
3. **Edit 5 photos**: the tiles read "Daylight", "Daylight · a guess", "Landscape · unsure",
   "Overcast or mist · from neighbours", "Landscape · unsure". The note holds "4 with an unsure
   scene" and ends "Auto used Simple for 5 photos". The filter reads "All scenes · 5",
   "Unsure · 4", "Daylight · 2", "Overcast or mist · 1", "Landscape · 2". The title of b's tile
   holds "Simple made the edit."
4. Scene `daylight`: the order is b, a. Scene `?unsure`: c, e, b, d.
5. In the Unsure view: untick c, then shift-untick b: c, e and b are unticked, a and d are not.
   Untick d: **Set scene** is disabled although a is ticked, and "Edit 1 photo" is enabled. Tick
   all again.
6. **Set scene**: "Set scene for 4 photos", "1 more ticked photo is outside this view and will
   not change.", **Apply** disabled, the eight labels in order. Sunset, **Apply**: the scenes are
   none, sunset, sunset, sunset, sunset; the note reads "Scene set to Sunset for 4 photos. The
   next edit uses it."; the view still shows c, e, b, d, each "Sunset · not exported yet"; Undo
   shows.
7. c is edited; d is edited and put back by hand; e is changed without a history step. **Undo**:
   only b goes back. "Undone for 1 of 4 photos. The others were changed since and keep their
   scene." Undo is hidden, `Element.focused` is the Set scene button, b has one step to redo and
   no history.
8. **Set scene** › Detect automatically for the three: "The scene is detected again for 3
   photos, from the next edit on." **Undo**: "Undone for 3 photos.", and the three read sunset
   again.
9. **Set scene** › Sunset: "Scene set to Sunset for 1 photo. The next edit uses it." Scene
   `landscape` shows c and e. A held batch: Undo is hidden and **Set scene** is disabled. The
   batch finishes: the filter reads "All scenes · 5", "Unsure · 0", "Sunset · 4", "Daylight · 1",
   "Landscape · 0", its value is still `landscape`, there is no tile, and the empty text reads
   "No photos match this view. Choose All and All scenes to see your folder."
10. All scenes: a reads "Daylight", b to e read "Sunset · set by you", and the filter has no
    Landscape entry. c's scene is cleared and d's set to mist: "Detect automatically · not
    exported yet" and "Overcast or mist · not exported yet".
11. `applyBatchItem` with an export that lands after the photo changed again: the file is
    `dirty` and holds `twilight`, `direct`, `autoSimple` false, and the saved project entry holds
    exactly `checked`, `dirty`, `status`, `out`, `sceneUsed`, `sceneHow`, `autoSimple`. The next
    export under Simple (`landscape`, an empty `scene_how`): `sceneHow` and `autoSimple` are
    gone, from the file and from the saved entry.
12. Opened again from the saved project, with a listing of `a.jpg`, `b.jpg` and `e.tif`: the
    tiles read "Landscape", "Sunset · set by you", "Detect automatically · not exported yet",
    "Overcast or mist · not exported yet", "Sunset · not exported yet". e points at `e.tif`. b's
    title reads "Scene: Sunset. You set this scene. Simple made the edit."

**Reversions.** Each must make the named harness fail. All 45 of the prototype did. The Checker
reruns at least five of these:

| File | Reversion | Harness |
|---|---|---|
| `photo.js` | `options()` sends the scene only under Auto again | `guided_photo.cjs` |
| `photo.js` | `save()` loses `noteScene(me.file, j)` | `guided_photo.cjs` |
| `photo.js` | `onExport` calls `noteScene(file)` with no result | `guided_photo.cjs` |
| `folder.js` | `sceneTargets` takes every ticked photo of the folder | `folder_scenes.cjs` |
| `folder.js` | `undoScene` loses the history half of its test | `folder_scenes.cjs` |
| `folder.js` | `applyBatchItem` loses `noteScene(file, item)` | `folder_scenes.cjs` |
| `folder.js` | The `/list` pass forgets the scene always, or never | `folder_scenes.cjs` |
| `folder.js` | Set scene stays enabled while a batch runs | `folder_scenes.cjs` |
| `scenes.js` | `sceneLine` tests `want && !(mine && used === want)` | `folder_scenes.cjs` |
| `scenes.js` | `noteScene` loses its three deletes | `folder_scenes.cjs` |
| `project.js` | `loadProject` does not restore `sceneHow` | `folder_scenes.cjs` |
| `modes.js` | A row calls `reopenGroup(r.item)` with no tool | `folder_reopen.cjs` |
| `modes.js` | `reopenGroup` never takes the branch of the shoot receipt | `folder_reopen.cjs` |
| `modes.js` | `sceneReport` counts items without an export | `automatic_settings.cjs` |

## Acceptance checks

1. Both suites green: `PYTHONPATH=src python3 tests/run_all.py` and
   `PYTHONPATH=src .venv/bin/python tests/run_all.py`. The session measures them before T1; at
   F67's close they read 1,484 passed with 4 skipped, and 1,488 passed. F68 adds six tests, one
   of them skipped without `tifffile`: 1,489 passed with 5 skipped, and 1,494 passed. No edit to
   `src/` or `tests/` while a suite runs.
2. `autoedit run ./test-corpus <a scratch folder> --backend stub` completes with sidecars and a
   manifest, and its two images hash as they did before T1 (the session recorded the hashes). No
   tone report: nothing in tone, exposure or decode changes.
3. `python3 scripts/check_public_repo.py` passes, and a search for home-folder paths in the new
   and changed files finds none (the guard reads the index, so a new file is searched by hand
   until it is staged).
4. The walk: all fifteen states, with the texts given.
5. `git diff --stat` names no file under `src/autoedit/` outside `web/`, and
   `tests/snapshots/api_v1.json` is unchanged.
6. The Checker's report is clean, or its findings are fixed and checked again.

## Owner steps

None. F68 needs no photo, vote, account or decision from the owner.

## Known limits and what is not verified

- **No scene is released.** Every Auto photo reads "Simple made the edit." today. "Auto made the
  edit." has been seen only in node tests.
- **"From neighbours" and "a guess" in a real batch.** Neither shows with the stub on the two
  walk folders. Test 2 runs the real `select`, and test 5 feeds the page both values.
- **Prose read as data.** If the words of `select` change, test 2 fails. Nothing else guards it.
- **Exports from before F68** show no scene until they are exported again. They count under "No
  scene yet".
- **An older AutoEdit** refuses a project that holds the three new keys and says it could not be
  opened. Each earlier addition to the `files` map had the same effect.
- **Previous and Next in Photo editor** walk the folder's order, not the order of a Scene view.
- **Inside a scene, tiles move while a batch runs**, as their exports arrive.
- **After Undo** a photo still reads as changed since its export, as after any Undo in Photo
  editor.
- **Under a style without Auto goals** the finer scenes change no pixel, yet the tile, the
  filter and the sidecar name the scene that was set. The sheet and Photo editor's note say so.
- **A tooltip needs a pointer.** On a touch screen the whole sentence cannot be reached; the
  tile's words carry the state.
- **Copy to similar** was read, not run: it renders each photo again from its own sidecar, so
  the tile's scene stays right.
- **The manual export in a browser** was not walked: it needs the editor download and a visible
  pane. Tests 4 and 7 cover the answer and the page's use of it.
- **The walk ran in one browser**, the Browser pane. Safari and Firefox were not tried.
- **Two cases of Automatic edit's list do not occur in the walk's order**: a photo with no saved
  values, with and without a shoot receipt. By state 13 every sample photo holds values. Test 9
  holds both cases.
- **Windows.** The `/list` pass compares file names because the page and the server spell paths
  differently. Not run on Windows.
- **Large folders.** Set scene calls `updatePhoto` once per photo, and a Scene view sorts on
  every repaint. Not measured beyond five photos.
- **The scene's id in Photo editor.** Its title shows the engine's id ("mist") where the tile
  says "Overcast or mist". Left as it is.

## Found on the way

1. **A preview and its export could differ.** The preview sent a photo's scene only under Auto;
   **Edit N photos** sends it under every style. F68 closes it (section 7).
2. **`reopenGroup` fails without a shoot receipt.** It reads `item.auto_shoot.intensity`. Today
   it is offered only for items that have one. F68's list needs the other case and guards it.
3. **`item.out` was set before `item.scene`.** One statement, two assignments, and a snapshot
   can fall between them. F68 sets the scene fields first, because the page reads the scene when
   it first sees `out`.
4. **A test fails under pytest and passes under `tests/run_all.py`.**
   `tests/test_manual_stage.py::test_a_run_of_manual_saves_is_one_undo_step_and_leaves_one_file`
   filters paths by the word "manual", and pytest's temporary folder carries the test's name,
   which holds that word. Seen four times of four on the system Python. Not F68's: T1's proof
   deselects it. A fix is a filter on the folder's name instead of the whole path. Fixed since:
   the test lists only the `.manual` folders, so the project file, also named by a hash, no
   longer counts.
5. **`APP_GUIDE.md` says Automatic edit "does not even a folder's brightness from photo to
   photo".** Under Auto it sends `consistent: true` (`modes.js:107`), and the prototype's
   Automatic run under Auto gave every item a shoot receipt. Whether the sentence still holds
   under Auto was not settled. F68 leaves the sentence alone. Checked since with the stub: under
   Simple or a saved Style it holds, since Automatic edit asks for `consistent` only under Auto.
   Under Auto it does not: four photos of one folder each moved up to 0.08 toward their group,
   up to 5 levels away from the same photo run alone. **Edit N photos** sends no `consistent`,
   and a job's default is on, so it evens a folder under every style: under Simple the same four
   photos moved alike. The guide now says both.
6. **The Local style select shows Simple under a folder-wide Auto.** A photo with no style of its
   own previews under the folder's style while the select says Simple, and **Run AI Edit** then
   stores Simple for it. Seen in the prototype's walk. Not F68's. Fixed after F68 (2026-12-04):
   the select shows the style `options()` sends, and `tests/js/guided_photo.cjs` holds the case.
7. **The folder-open listing matches exports by stem.** With two formats of one photo in the
   exports folder, the photo points at whichever name comes last. F68 then forgets its scene.
   Fixed since: the export the project knows stays while it is in the folder; the name decides
   only for a photo whose export is gone or was never recorded (`tests/js/folder_scenes.cjs`).
8. **A recipe's scene condition reads the detected scene, never one set by hand**, and under a
   folder-wide Auto a finer scene does not match a "Landscape" condition. Read, not run. Fixed
   since, after a stub run showed both: a finer scene counts as Landscape, and **Plan** sends the
   scenes set by hand, which decide the match as they decide the edit (`tests/test_edit_presets.py`).
9. **A night frame's reason reads "scene chosen by the user".** The night-sky setting uses the
   classifier's override. Read, not run. F68 reads `run_config.scene` for this reason. Checked
   since with the stub, under Simple and Auto: no output says it. The words stay in the first
   `classify`, whose reason nothing reads. The sidecar names the night rules itself ("night sky:
   a night frame (median 0.07, ISO 6400): the night rules"), and under Auto the scene comes from a
   second `classify` that is given only a scene set by hand ("Auto scene: twilight (night
   exposure and low ambient light)."). Not a bug.
10. **At 375 px the "Show" label parts from its select** when the tools row wraps. So it does
    before F68. Fixed since: the label and its select sit in one span, as Scene's do, so they wrap
    together. Seen in a folder with time groups, whose Sequence menu fills the line before.
11. **A sheet opens with the focus on its × button.** So does every sheet of the page. In Set
    scene the choices are one Tab away, and the arrow keys then choose.
12. **`reopenGroup` had no test.** No test clicks a row of Automatic edit's "Open original in
    Photo editor". Test 9 now holds the function's three cases: saved edits, a shoot receipt, and
    neither.

## Result (2026-12-03)

Built as specified. The prototype the code blocks come from was compared with this spec and with
the tree it started from, line by line, and landed as it stood: T1 to T3 needed no Builder. The
Checker's four findings were then fixed by the main session.

**Checks.**

- Both suites, after the fixes: 1,489 passed with 5 skipped on the system Python, and 1,494
  passed on `.venv`, the numbers of acceptance check 1.
- `autoedit run ./test-corpus <scratch> --backend stub`: sidecars and `run.json`, and both images
  hash as before the change (`quality-smoke-dark.jpg` `3e44a07c…`, `quality-smoke-neutral.jpg`
  `0061bac6…`).
- `scripts/check_public_repo.py` passes, and a search of the new and changed files for home-folder
  paths finds none.
- No file under `src/autoedit/` outside `web/` changed; `tests/snapshots/api_v1.json` is unchanged.

**The walk (T6).** All fifteen states, with the texts of "The walk", on a frozen copy with the
stub and an empty profile. The pane was visible, so screenshots were current. Beyond the texts:

- Both sidecars of state 9 hold `sunset`, also under `audit.run_config`.
- In state 6 Photo editor's title read "01-morning · twilight" under Simple: the preview now
  carries a scene set by hand under every style.
- Layout: states 4 and 12 at 1,024 px in light and at 375 px in dark, the sheet at 800 px in dark
  and at 375 px in light. At 375 px a tile is 109 px wide and its scene line takes two lines,
  clear of the tick box and the status dot. The sheet is 343 by 744 px with nothing scrolling
  inside it, and its eight choices and two buttons are 44 px high. **Set scene** and the Scene
  select are 40 px high, as **Show** is. No horizontal scroll, no console message from the app,
  no server error.

**T7, the Checker (Opus, high).** No bug. It reran fourteen of the page-code reversions (the
`/list` one both ways) and one Python reversion (`_FROM_SHOOT`), and each made its test fail.
Four findings, all fixed:

1. *Risk.* The `/list` pass compared file names only. A photo whose export lay in a subfolder of
   AutoEdit Exports (`out_subdir`) kept that export's scene when an older file of the same name
   at the top level took its place. The pass now compares the last folder and the name.
   `folder_scenes.cjs` step 12 holds the case.
2. *Risk.* `photo.js::mount` returned early for a photo that is not in the folder before it
   cleared `state.editorTool`, so the next Photo editor could open on AI Edit. The flag is now
   read and cleared first.
3. *Nit.* Undo moved the focus to **Set scene** also when it was disabled, and the focus fell to
   the page. It now falls back to the All tick box.
4. *Nit.* Back from a photo, the fallback focus took the first tile in the folder's order, not
   the first one shown. It now takes the first one shown.

With the old name comparison put back on a scratch copy, `folder_scenes.cjs` fails. After the
fixes, in the browser with the fixed page code: a reload and a reopen of the corpus copy kept
both tiles' scenes with the server's own paths, and a photo that is not in the folder cleared the
flag, so the next Photo editor opened on Adjust.

The known limits above stand.
