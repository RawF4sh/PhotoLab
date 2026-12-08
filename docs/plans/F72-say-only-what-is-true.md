# F72. Say only what is true about named things

Status: done 2026-12-07. Size S. Added 2026-12-07 from the review of 2026-12-06 (idea A, ranked first).

## Goal

The sidecar and the run's own words are how AutoEdit explains an edit, so they must not claim what
did not happen. Today three things say more than is true:

1. **The stub fakes four named things.** `segment/stub.py` maps `person`, `dress` and `suit` to its
   centred oval and `flowers` to its foliage colours ("crude aliases so presets don't all come back
   empty"). Measured on 2026-12-06: `--edit "brighten the dress a lot"` on a coastal landscape wrote
   "applied to dress (exposure +0.48)" and lifted an oval in the middle of the frame by about 21
   levels against a default run of the same photo. `--preset wedding` noted a dress, a suit and
   flowers on a landscape. The command line's default backend is the stub, and the README's own
   "Use" lines (`--preset wedding`, `--concepts "sky,skin,dress,foliage"`) pass no backend.
2. **The run's summary and the app drop what was not found.** The sidecar already records it
   (`instructions.report` sets `status = "not_found"` and writes "lake not found in this photo"),
   but `autoedit run` ends with "Done: N edited" and nothing else, and the app's Folder view ended
   "Done: 3 photos" with 0 to look at for an instruction whose thing was in none of the photos
   (`web/jobs.py` checks only `resolved_only` object controls).
3. **The setup messages contradict each other.** On a Python where SAM 3's import fails in a
   broken dependency (here: scipy's `_spropack` does not load on macOS 27), `autoedit models status`
   prints `backend "auto" would use: stub` and then `setup: nothing is missing`, and `autoedit
   doctor` blames "Transformers>=5.12 w/ SAM 3 missing" for any import error and offers to install
   Transformers again.

No pixel of a default run changes: the default style asks for sky, mountain, snow, grass, water,
skin and subject (`configs/styles.toml`), none of them one of the four aliases.

## Decisions

### For the owner

None new. Two rows of the table in `FEATURE_PLAN.md` touch this feature and stay open: whether a
look or preset name that no file defines is refused (F26), and whether the command line's default
backend becomes `auto`.

### Taken without the owner

| Decision | Why | To reverse |
|---|---|---|
| The four aliases are removed, not labelled as guesses | An edit on a centred oval is not an edit of a dress, whatever the label says. A named thing the stub cannot find is now absent, as every other unknown name already was | Put the four lines back in `_HEURISTICS` |
| The stub's run ends with one `note:` line naming what it did not look for | Without it a stub run with `--preset wedding` is silent about the dress. It prints on default stub runs too (mountain, snow, grass): true, and one line | Delete the `note:` block in `batch.py` |
| A thing not found in some photos is not a reason to mark those photos for review in the app | A wedding folder holds many photos without a bouquet. The Folder's done line counts it instead. The object controls of F56 keep their own review mark | none needed |

## Design

### T1. The stub finds only what it can find (Builder, S)

`src/autoedit/segment/stub.py`: delete the comment line "crude aliases so presets don't all come
back empty in stub mode" and the four entries `person`, `dress`, `suit`, `flowers` of `_HEURISTICS`.
Give `StubSegmenter` a class attribute next to `open_vocabulary = False`:

```python
    finds = frozenset(_HEURISTICS)   # the only names it can look for; a name outside it is absent
```

`src/autoedit/segment/__init__.py`: add and export (in `__all__`) a helper that sees through the
mask cache:

```python
def finds(segmenter) -> frozenset | None:
    """The names a backend can look for, or None when it finds any name (open vocabulary)."""
    if getattr(segmenter, "open_vocabulary", False):
        return None
    own = getattr(segmenter, "finds", None)
    if own is None and getattr(segmenter, "inner", None) is not None:
        own = getattr(segmenter.inner, "finds", None)
    return frozenset(own) if own is not None else None
```

### T2. The run says which typed instructions found nothing (Builder, S)

`src/autoedit/batch.py`, function `run`:

- In `_render` (the worker), add two keys to the returned dict:
  `"asked": [[a.source, a.target, a.status] for a in result.adjustments if a.source and a.scope != "look"]`
  and `"looked": [c.name for c in result.concepts]`.
- In `run`, keep `asked: dict[tuple[str, str], Counter]` (insertion order = first seen) and
  `looked: set[str]`. Fill both in `_record` (parallel path, from `r["asked"]` and `r["looked"]`)
  and in the serial path right after `concept_hits` is counted (from `result.adjustments` with the
  same filter, and `result.concepts`). A status of `""` is not counted.
- In the manifest, only when `asked` is not empty:
  `"instructions": [{"instruction": src, "target": tgt, "photos": sum(c.values()), "applied": c["applied"], "clamped": c["clamped"], "blocked": c["blocked"], "not_found": c["not_found"]} for (src, tgt), c in asked.items()]`.
- Right after the `Done:` line, for each entry with `not_found` or `blocked` above 0, one line:
  - nowhere applied (`applied + clamped == 0`):
    `warning: instruction "<src>": <tgt> was not found in any of the <photos> photo(s)` when every
    photo was `not_found`, else `warning: instruction "<src>": nothing applied (<n> not found, <k> blocked)`;
  - otherwise: `instruction "<src>": <tgt> not found in <n> of <photos> photo(s)`, with
    `, blocked in <k>` appended when `k` is above 0.
  "photo(s)" is "photo" for 1 and "photos" otherwise.
- Then the stub note. `names = segment.finds(pipeline.segmenter)`; when it is not None, the names
  the run looked for are `looked | {tgt for (_, tgt) in asked}` minus mark targets
  (`segment.base.parse_mark(t)` truthy), minus `instructions.GLOBAL` and minus place targets
  (`instructions.is_place(t)`). If any of them is not in `names`:
  `note: the stub looks only for <sorted names joined by ", " with " and " before the last>; it did not look for <sorted missing, joined the same way>. Named things need SAM 3: autoedit models status`.
  Store the missing names in the manifest as `"not_looked_for": [...]` (only when not empty).

`autoedit adjust` already counts its statuses; it is not changed.

### T3. The app says it too (Builder, S)

`src/autoedit/web/jobs.py`:

- `Item` gets `not_found: list[str] = field(default_factory=list)`.
- In the photo loop, right after `item.warn = item.quality_warn`, set
  `item.not_found = sorted({a.target for a in result.adjustments if a.source and a.scope != "look" and not a.resolved_only and a.status == "not_found" and not parse_mark(a.target)})`
  (`parse_mark` from `..segment.base`). The item's status is not changed by it.
- `snapshot` adds `**({"not_found": i.not_found} if i.not_found else {})` to each item.

`src/autoedit/web/static/app/folder.js`, `applySnap`, in the `s.status === 'done'` branch before
`view.note` is set: count each name over the items and add one bit per name to `bits`:

```js
    const missing = {};
    for (const i of s.items || []) for (const t of i.not_found || []) missing[t] = (missing[t] || 0) + 1;
    for (const [t, n] of Object.entries(missing)) bits.push(t + ' not found in ' + photos(n));
```

Automatic edit sends no typed instruction, so `modes.js` is not changed (F73 owns it).

### T4. Setup messages name the real fault (Builder, S)

`src/autoedit/segment/sam3.py`:

- `importable()` keeps the exception: `_IMPORT_PROBLEM = describe(exc)` (a module-level `""`
  before). Add `import_problem() -> str`: calls `importable()` and returns `_IMPORT_PROBLEM` (`""`
  when it imports).
- `failing_package(exc) -> str`: the top folder under `site-packages/` or `dist-packages/` of the
  deepest frame in `exc.__traceback__` whose file is under one of them (forward slashes; `""` when
  none). For the scipy case that is `scipy`.
- `describe(exc) -> str`: `f"{type(exc).__name__} in {pkg}: {line}"` (or without ` in {pkg}` when
  `pkg` is `""`), where `line` is the first line of `str(exc)`, cut to 200 characters.
- `transformers_has_sam3() -> bool`: `importlib.util.find_spec("transformers.models.sam3") is not None`
  inside `try` (any exception: False; `transformers` missing: False).

`src/autoedit/cli.py`:

- `_cmd_doctor`: replace the inner `try: from transformers import Sam3Model, Sam3Processor` block by
  `sam3.importable()`. When it imports, print the same lines as today. When it does not:
  if `not sam3.transformers_has_sam3()`, print today's two lines ("torch OK but Transformers>=5.12
  w/ SAM 3 missing (...)" and the install hint) with `sam3.import_problem()` in the brackets; else
  print `    sam3 backend: SAM 3 does not load in this Python: <import_problem()>` and
  `    -> its packages are installed; the one named above does not load here. The stub is used until it does.`
- `_cmd_models`, `status`: when `steps` is empty, print `setup: nothing is missing` only if
  `resolve_backend("auto") == "sam3"`; otherwise
  `setup: everything is installed, but SAM 3 does not load in this Python: <problem>. The stub is used until it loads.`
  where `<problem>` is `sam3.import_problem()`, or, when that is `""` and
  `not sam3.transformers_has_sam3()`, `Transformers has no SAM 3 (5.12 or later is needed)`.

### Rules for the Builder

- Touch only the files named in "Files", except `CHANGELOG.md`, `README.md` and
  `docs/FEATURE_PLAN.md`: the session writes those. No other test file changes: if an existing
  test fails, stop and report it.
- Never commit, stash, reset or switch branches. No absolute home path in any committed file.
- Use `python3` (the system Python) for the proving command; it has no SAM 3 that loads, which is
  the case T4 is about.

## Files

`src/autoedit/segment/stub.py`, `src/autoedit/segment/__init__.py`, `src/autoedit/segment/sam3.py`,
`src/autoedit/batch.py`, `src/autoedit/cli.py`, `src/autoedit/web/jobs.py`,
`src/autoedit/web/static/app/folder.js`, `tests/test_named_things.py` (new), `CHANGELOG.md`,
`README.md` (one sentence), `docs/FEATURE_PLAN.md` and this spec.

## Config keys

None.

## Tasks

| Task | Tier | Proving command |
|---|---|---|
| T1 to T4 and the tests | Builder (Sonnet, medium) | `PYTHONPATH=src python3 tests/run_all.py test_named_things.py test_pick.py test_marks.py test_resolve.py test_styles.py test_style.py test_geometry.py test_exact_colour.py test_search.py test_follow_up.py test_parallel.py test_defaults.py test_adjust.py` |
| CHANGELOG and README | the session | none |
| Check | Checker (Opus, high), with F73 | the diff against this spec |

`CHANGELOG.md`: a new section at the top, `## [Unreleased] — Say only what is true about named
things (F72)`, three bullets (the stub, the summary and the Folder view, the setup messages).
`README.md`: after the `autoedit run ./photos ./out --concepts ...` example block, one sentence:
"Without SAM 3 the stub backend looks only for sky, subject, skin, foliage and water; the run names
what it did not look for."

## Tests

`tests/test_named_things.py`, runnable by `tests/run_all.py` and by pytest (no fixtures but
`tmp_path`; patch with `unittest.mock.patch`):

1. `test_stub_finds_no_dress`: `StubSegmenter().segment(img, ["dress", "suit", "person", "flowers", "sky"])`
   on a small sky-over-ground image returns no mask named dress, suit, person or flowers, and
   `segment.finds(StubSegmenter())` is `{"sky", "subject", "skin", "foliage", "water"}`.
   `segment.finds` of an object with `open_vocabulary = True` is None, and through an object whose
   `inner` is a `StubSegmenter` it is the stub's set.
2. `test_run_names_an_instruction_found_nowhere(tmp_path)`: two small JPEGs (64 by 48, written with
   Pillow) in `tmp_path / "in"`; `cli.main(["run", in, out, "--backend", "stub", "--edit", "brighten the lake"])`
   with stdout captured (`contextlib.redirect_stdout`). `run.json` has
   `instructions == [{"instruction": "brighten the lake", "target": "lake", "photos": 2, "applied": 0, "clamped": 0, "blocked": 0, "not_found": 2}]`,
   `"lake"` is in `not_looked_for`, and stdout holds
   `warning: instruction "brighten the lake": lake was not found in any of the 2 photos` and a line
   that starts with `note: the stub looks only for`.
3. `test_run_without_instructions_keeps_its_manifest(tmp_path)`: the same run without `--edit` has
   no `instructions` key in `run.json`.
4. `test_folder_job_lists_what_it_did_not_find(tmp_path)`: start a job as `tests/test_follow_up.py`
   does (`jobs.start(...)` and its `_wait` pattern), with `"edit": "brighten the lake"` in the
   options and the stub backend; the finished snapshot's items carry `not_found == ["lake"]`, and
   their status is not `review` because of it.
5. `test_failing_package_is_named(tmp_path)`: `tmp_path/"site-packages"/"brokenpkg"/"__init__.py"`
   raises `ImportError("boom")`; with that `site-packages` folder on `sys.path` (removed again in
   `finally`, with `sys.modules` cleaned), the import's exception gives `failing_package == "brokenpkg"`
   and `describe` starting with `ImportError in brokenpkg: boom`.
6. `test_models_status_does_not_claim_ready`: patch `models.status` to return a dict with
   `steps == []` and the keys `_cmd_models` reads, `segment.resolve_backend` to return `"stub"`, and
   `sam3.import_problem` to return `"ImportError in scipy: boom"`; the output of
   `cli.main(["models", "status"])` holds `does not load in this Python: ImportError in scipy: boom`
   and not `nothing is missing`.
7. `test_doctor_names_the_failing_package`: patch `sam3.importable` to False,
   `sam3.import_problem` to `"ImportError in scipy: boom"` and `sam3.transformers_has_sam3` to True;
   `cli.main(["doctor"])` prints `SAM 3 does not load in this Python: ImportError in scipy: boom` and
   not `Transformers>=5.12 w/ SAM 3 missing`. With `transformers_has_sam3` False it prints the
   Transformers line. (If `doctor` needs torch to reach this branch, patch `sys.modules["torch"]`
   with a stand-in for the duration, or skip with `pytest.skip("torch")`; say which in the report.)

## Acceptance checks

1. Both suites green (`python3` and `.venv/bin/python`).
2. The smoke run of `CLAUDE.md` completes; the default exports of the reference photos (the smoke
   corpus and three free sample DNGs) are byte-identical to the baseline rendered before the
   change.
3. A stub run with `--preset wedding` on a landscape leaves the middle of the frame as a default
   run leaves it, and its summary names dress, suit and flowers among what it did not look for.
4. On the system Python, `autoedit models status` no longer says "nothing is missing", and
   `autoedit doctor` names scipy.
5. The Folder view of the app, after a stub batch with a typed instruction whose thing is in no
   photo, ends with "<thing> not found in N photos".

## Known limits

- The per-photo note still says "lake not found in this photo" under the stub, where the stub did
  not look. The run's `note:` line says it once for the whole run.
- Automatic edit can run on the stub when SAM 3 is not ready (`backend: "auto"`); its result does
  not say so. F67's readiness card on the Guided screen does.

## Result

Built as designed (T1 to T4, Builder on Sonnet), checked by a Checker on Opus, closed 2026-12-07.

- **Default pixels:** the five baseline photos (two smoke JPEGs, three DNGs), run with the stub
  before and after, gave byte-identical exports. The wedding preset no longer finds a dress, a suit
  or flowers under the stub, and its run ends with `note: the stub looks only for foliage, skin,
  sky, subject and water; it did not look for dress, flowers and suit. Named things need SAM 3:
  autoedit models status`.
- **On the system Python,** where scipy's binary is broken, `models status` now prints "setup:
  everything is installed, but SAM 3 does not load in this Python: ImportError in scipy: …", and
  `doctor` names scipy instead of Transformers.
- **In the app** (stub, a two-photo folder, "brighten the lake"): "Done: 2 photos in AutoEdit
  Exports · lake not found in 2 photos", and no photo was marked for review.
- **Changed after the check:**
  - A photo is counted once per instruction and target. "brighten and warm the sky" makes two
    adjustments and was counted twice (`_asked` in `batch.py` keeps the best status of the two).
  - A place is named as a person reads it ("the light", not `place:light`), through the new
    `instructions.shown`, in the run's lines and the Folder view.
  - When nothing was not found but some photos were blocked, the line reads `blocked in k of N
    photos`, not "not found in 0 of N".
  - `models status` says that the cached revision has no weights file when SAM 3 imports but the
    weights sit in another revision; before, it printed an empty reason.
  - The doctor test no longer uses `patch.dict(sys.modules)`, which dropped about a thousand
    modules imported during the block.
- **One test changed meaning:** `tests/test_models.py::test_cli_status_lists_the_steps` expected
  "nothing is missing" while its backend resolved to the stub, which is the claim F72 removes. Its
  `_stub_backend` now takes the backend's name, and the test asks for `sam3`.
- **Files beyond the list above:** `src/autoedit/instructions.py` (`shown`) and
  `tests/test_models.py`.
