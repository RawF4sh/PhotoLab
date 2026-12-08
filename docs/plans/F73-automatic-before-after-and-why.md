# F73. Before and after, and why, in Automatic edit's result

Status: done 2026-12-07. Size M. Added 2026-12-07 from the review of 2026-12-06 (idea E, ranked fourth).

## Goal

A first-time user judges AutoEdit on the screen that follows their first batch. Today that screen
shows a count, the AI receipt, the scenes, the folder path, a strip of at most six 72-pixel export
thumbnails and **Show exports** (which opens Finder) (`web/static/app/modes.js`, `drawJob`).
Nothing there shows what changed, nothing says why, and **Open original in Photo editor** lists only
the photos Auto edited (`auto_shoot`). The sidecar's notes are first-class (`CLAUDE.md`,
Conventions), but the app's main path never shows them.

After this feature every exported photo in the result has a tile: the export, a **Before** button
that shows the original in its place, a **Why** button that lists the notes of its sidecar, and its
name, which opens the photo in Photo editor. No pixel and no engine path changes.

## Decisions

### For the owner

None.

### Taken without the owner

| Decision | Why | To reverse |
|---|---|---|
| The Why list shows the sidecar's own notes, without "not detected → skipped" and "export:" lines, at most 12 | They are the record the engine keeps; rewriting them in plainer words is a feature of its own (CLAUDE.md calls it the future "explain this edit") | `service.why_lines` |
| 12 tiles first, then **Show all N photos** | A folder of hundreds of thumbnails at once loads hundreds of decodes | `SHOWN` in `modes.js` |
| A Simple export opens its original in Photo editor as it is; an Auto or saved-Style export opens as F68's scene list opens it (`reopenGroup`) | `reopenGroup` gives a photo without a shoot receipt the style `auto`, which is wrong for a Simple export | `openPhoto` in `modes.js` |

## Design

### T1. The route (Builder)

`src/autoedit/web/service.py`, two functions:

```python
def why_lines(notes: list[str], cap: int = 12) -> list[str]:
    """A photo's sidecar notes as the app shows them: in order, without the names the run looked
    for and did not find ("… not detected → skipped") and without the export's own lines."""
    kept = [str(n).strip() for n in notes
            if str(n).strip() and not str(n).rstrip().endswith("not detected → skipped")
            and not str(n).startswith("export:")]
    if len(kept) > cap:
        return kept[:cap] + [f"and {len(kept) - cap} more in the .autoedit.json file"]
    return kept


def why(export_path: str) -> dict:
    """What the sidecar beside an export says about it. The caller checks the path first."""
    sidecar = os.path.splitext(export_path)[0] + ".autoedit.json"
    if not os.path.isfile(sidecar):
        raise FileNotFoundError(f"no explanation beside {os.path.basename(export_path)}")
    with open(sidecar, encoding="utf-8") as fh:
        doc = json.load(fh)
    return {"lines": why_lines(doc.get("notes") or []),
            "review": bool(doc.get("needs_review")),
            "review_reason": str(doc.get("review_reason") or ""),
            "scene": str(doc.get("scene") or "")}
```

`src/autoedit/web/app.py`, beside `/thumb`:

```python
    @api.get("/why")
    def why(path: str):
        def go():
            service.ensure_allowed(path)
            return service.why(path)
        return guard(go)
```

A path outside the approved roots answers 403 through `guard`, a missing sidecar 404.

### T2. The result screen (Builder)

`src/autoedit/web/static/app/modes.js`. The screen is drawn from state by `paint()`, as the rest of
the file is: a click changes state and calls `paint()`; no node is changed in place, so the test's
stand-in DOM works.

- State next to `snapshot`: `const SHOWN = 12; let shown = SHOWN; const before = new Set(); const whyOf = new Map();`
  (`whyOf`: export path → `{open, lines, error}`). `reset()` sets `shown = SHOWN` and clears both.
- `compareTile(item)`: a `figure.automatic-compare` holding
  - an `img` with `src: thumbUrl(flipped ? item.src : item.out, 320)`,
    `alt: (flipped ? 'Original ' : 'Edited ') + item.name`, `loading: 'lazy'`, where
    `flipped = before.has(item.out)`;
  - a `figcaption` with `button(item.name, () => openPhoto(item), 'link')`, a **Before** button
    (`'aria-pressed': String(flipped)`, click: add or delete `item.out` in `before`, `paint()`) and a
    **Why** button (`'aria-expanded': String(!!open)`, click: `toggleWhy(item)`);
  - when open, a `ul.automatic-why` with one `li` per line: `'Marked for review: ' + (review_reason || 'see the sidecar')`
    first when `review`, then the lines; `'No change was noted.'` when both are empty; the error's
    message on failure; `'Loading…'` while it loads.
- `toggleWhy(item)`: closes an open list; otherwise marks it open, paints, and on the first open
  fetches `api('/why?path=' + encodeURIComponent(item.out))` once (keep `generation` as `chooseReference`
  does, so a reply after **Choose more photos** is dropped), stores the reply or the error, paints.
- `compareList(items)`: `div.automatic-compares` with `items.slice(0, shown).map(compareTile)` and,
  when there are more, `button('Show all ' + photoCount(items.length), () => { shown = items.length; paint(); })`.
- `openPhoto(item)`: when `item.auto_shoot`, `item.style` or `'auto_simple' in item`, call
  `reopenGroup(item)` (Auto and saved Styles, as today). Otherwise open the original as it is:
  ```js
    const {loadPhotoPath} = await import('./folder.js');
    const previousMode = state.editorMode;
    state.editorMode = true; state.editorTool = '';
    if (!await loadPhotoPath(item.src)) { state.editorMode = previousMode; }
  ```
- In `drawJob`: replace `previewStrip(s.items.filter(i => i.out).slice(0, 6).map(...))` with
  `compareList(s.items.filter(i => i.out))`, and remove the `details` block "Open original in Photo
  editor" (every tile opens its photo now). Everything else in `drawJob` stays.

`src/autoedit/web/static/app/workspace.css`, after the `.automatic-thumbs` rules:

```css
.automatic-compares { display: grid; grid-template-columns: repeat(auto-fill, minmax(160px, 1fr)); gap: .75rem; width: 100%; }
.automatic-compare { margin: 0; display: grid; gap: .35rem; align-content: start; }
.automatic-compare img { width: 100%; aspect-ratio: 4 / 3; object-fit: cover; background: var(--raised); border-radius: var(--r-s); }
.automatic-compare figcaption { display: flex; flex-wrap: wrap; gap: .35rem; align-items: center; }
.automatic-compare figcaption .link { overflow-wrap: anywhere; text-align: start; }
.automatic-why { margin: 0; padding-inline-start: 1.1rem; font-size: .9em; }
.automatic-why li { overflow-wrap: anywhere; margin-bottom: .2rem; }
```

`APP_GUIDE.md`, "Automatic edit": replace "The result screen links to the saved files." with "The
result screen shows each export: **Before** shows the original in its place, **Why** lists what the
edit did, from the photo's `.autoedit.json` file, and the photo's name opens it in Photo editor."

### Rules for the Builder

- Touch only the files in "Files". Keep `previewStrip`: the selection screen still uses it.
- Never commit, stash, reset or switch branches. No absolute home path in a committed file.
- Do not touch `CHANGELOG.md`, `README.md` or `docs/FEATURE_PLAN.md`; the session writes them.

## Files

`src/autoedit/web/service.py`, `src/autoedit/web/app.py`, `src/autoedit/web/static/app/modes.js`,
`src/autoedit/web/static/app/workspace.css`, `APP_GUIDE.md`, `tests/test_why.py` (new),
`tests/js/automatic_result.cjs` (new), one test function in `tests/test_app_modes.py`, and
`tests/snapshots/api_v1.json` (regenerated: only `GET /api/v1/why` is added).

## Config keys

None.

## Tasks

| Task | Tier | Proving command |
|---|---|---|
| T1, T2 and the tests | Builder (Sonnet, medium) | `PYTHONPATH=src python3 tests/run_all.py test_why.py test_app_modes.py test_api_contract.py test_app_reopen.py` |
| Check | Checker (Opus, high), with F72 | the diff against this spec |

## Tests

`tests/test_why.py`:

1. `test_why_lines_keep_what_changed`: `why_lines(["mountain: not detected → skipped", "sky: luma 0.56 → 0.69", "export: EXIF kept (metadata = shareable)"]) == ["sky: luma 0.56 → 0.69"]`;
   twenty lines give the first twelve and `"and 8 more in the .autoedit.json file"`.
2. `test_why_route_reads_the_sidecar(tmp_path)`: a tiny JPEG `a.jpg` and `a.autoedit.json`
   (`notes`, `needs_review: true`, `review_reason`, `scene`) in `tmp_path`; with
   `service.approve_root(str(tmp_path))` and the client of `tests/test_api_contract.py`,
   `GET /api/v1/why?path=<a.jpg>` answers 200 with the filtered lines, `review` true and the
   reason; an export without a sidecar answers 404; a path in a folder that was not approved
   answers 403.

`tests/js/automatic_result.cjs`, modelled on `tests/js/automatic_settings.cjs` (same stand-in DOM
and module loading), run by a new `test_automatic_result_compares_explains_and_opens` in
`tests/test_app_modes.py` through `_run`:

1. A finished snapshot with 14 exported items draws 12 tiles and **Show all 14 photos**; the
   button draws 14.
2. **Before** on a tile switches its image to the original's thumbnail URL, and back.
3. **Why** asks `/why?path=<export>` once, shows "Marked for review: …" first for a reviewed photo,
   and a second open does not ask again.
4. A Simple item's name opens Photo editor without changing the photo's saved values; an item with
   `auto_shoot` goes through `reopenGroup` as before.

## Acceptance checks

1. Both suites green; the smoke run completes; default exports byte-identical (no engine change).
2. In the app (stub, sample set): after Automatic edit each export has a tile; **Before** shows the
   original; **Why** lists the sidecar's lines; the name opens Photo editor; at 375 px the tiles
   wrap and nothing overflows.

## Known limits

- The notes are the engine's own words ("sky: luma 0.56 → 0.69"). Plain words are a later feature.
- The Folder view's result is not changed: its grid already shows each photo.

## Result

Built as designed (T1 and T2, Builder on Sonnet), checked by a Checker on Opus, closed 2026-12-07.
No engine file changed, and the default exports were byte-identical.

- **Walked in the app** with the stub on the sample set, under Simple and under Auto:
  - each export has a tile;
  - **Before** swaps in the original and sets `aria-pressed`;
  - **Why** asks `/why` once and lists the sidecar's lines (under Auto it ends "Auto is not ready
    for landscape. Used Simple.");
  - a Simple name opens Photo editor on the original, and an Auto name opens it through
    `reopenGroup`;
  - at 375 px the tiles wrap into two columns and nothing overflows.
- **Changed after the check:**
  - A tile's click repaints the screen, and it closed every open section (the AI receipt, **Check
    the scene**, **Review**) and dropped the keyboard focus. `keepOpen` now keeps the sections
    open across `paint()`, and `paint()` gives focus back to the button with the same `data-key`
    (walked with real clicks and with Tab and Enter).
  - The tile buttons are labelled with their photo ("Before: 01-morning.jpg").
  - `openPhoto` catches errors as `reopenGroup` does.
  - `why()` checks the sidecar's own path and refuses JSON that is not an object (400).
  - A tile's name has its own line, so every caption wraps the same way.
  - `tests/test_why.py` keeps its unapproved folder inside its own temp folder and clears the
    approved roots and `AUTOEDIT_ALLOW_ANY_PATH` first, as the other route tests do.
