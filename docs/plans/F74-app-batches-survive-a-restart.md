# F74. App batches that survive a restart

Status: done 2026-12-07. Size M. Added 2026-12-07 from the review of 2026-12-06 (idea I, ranked ninth;
the eighth and higher need the owner).

## Goal

`autoedit run` resumes after a crash (finish line B.4 of `PROJECT_ASSESSMENT.md`). A batch of the
app does not: `web/jobs.py` keeps its jobs in memory ("In-memory registry (single-process
uvicorn)"), Automatic edit remembers its job in `sessionStorage`, and a window that closes during
an export loses it. After a restart the page says "This export session has ended. Look in AutoEdit
Exports for saved photos." (`modes.js`), and a new export starts over in a new folder. With the
installers (F69) the app is a window people close.

After this feature a batch of the app keeps a small record in its export folder while it runs. When
the same folder is chosen again (Automatic edit) or opened again (the Folder view), the app says
how far the batch got and offers **Finish it**, which edits the remaining photos into the same
folder with the same options and the same file names, or **Forget it**. Nothing changes for a batch
that ends normally or that the user stops: its record is removed.

## Decisions

### For the owner

None.

### Taken without the owner

| Decision | Why | To reverse |
|---|---|---|
| The record lives in the export folder as `.autoedit-batch.json`, not in the profile | It belongs to that folder's exports and goes away with them; it is found by choosing the folder again, the way a user returns to a shoot | `RECORD` in `jobs.py` |
| A batch the user stops (Cancel) keeps no record; a batch that ends with an error keeps it | Stopping is a choice; an error (a model that did not load) may pass after setup | `_end_record` in `jobs.py` |
| A batch that asks Gemini (`ai_edit`) keeps no record | Its key is never written to disk, and that path is reached only from the API since F58 | none needed |
| A photo that failed is edited again by **Finish it** | A failure may have been passing (a file still copying, a full disk) | `_kept` in `jobs.py` |
| Only the newest unfinished batch of a folder is offered | One question at a time; the others stay on disk and are offered after it | the `[0]` in `modes.js` and `folder.js` |
| A record never holds, and **Finish it** never takes from one, a key, cloud consent (`allow_cloud`), the decider or Gemini's request: a batch that used the cloud decider is finished with the rules decider | A record is only a file in a folder; anyone who can write there could otherwise turn on a cloud service. `manual_stage.issue` drops the same keys | `_NOT_KEPT` in `jobs.py` |

## Design

### T1. The record (Builder)

`src/autoedit/web/jobs.py`:

- `RECORD = ".autoedit-batch.json"`.
- `Job` gets `request: dict | None = None`: what `start` received once its keys were checked,
  as JSON values: `{"input_dir", "files", "opts", "photo_edits", "photo_marks", "photo_hide", "photo_options"}`.
  `opts` is the dict after `start` popped `gemini_api_key`, `assist_prompt` and `api_key` and
  before `edit_steps.fold`. `start` sets it unless it built an `_AutomaticAI` (then `None`: no
  record).
- `start(...)` gets a keyword `keep: dict | None = None` (source path → `{"status", "out"}`). Every
  item whose source is in `keep` starts with that status (`finished` or `review`) and `out`; the
  others start `waiting`, as today.
- `_save_record(job)`: when `job.request` is not None, write
  `{"version": 1, "created": job.created, "request": job.request, "items": [{"src", "status", "out"}]}`
  to `os.path.join(job.out_dir, RECORD)` through a `.tmp` file and `os.replace`. An item's status
  is written as is when it is `finished`, `review` or `failed`, else `waiting`. Any `OSError` is
  swallowed: a record must never fail a batch.
- `_end_record(job)`: removes the record (missing is fine) when `job.status` is `done` or
  `cancelled`; when it is `error`, writes it once more.
- In `_run`: call `_save_record(job)` right after `os.makedirs(job.out_dir, exist_ok=True)`, and
  after each photo (after `job.avg_ms` is set). Call `_end_record(job)` where the job ends: both
  `cancelled` returns, after `job.status = "done"`, and in the outer `except` after the items are
  marked. Before the photo loop, put the `out` of every item that is already `finished` or `review`
  into `taken`, so the remaining photos get the names they would have had. In the loop, an item
  that is `finished` or `review` with an existing `out` is skipped (`continue`) before it is set to
  `editing`; one whose `out` no longer exists is edited again. The consistency plan is computed
  over all the photos as today, so the remaining photos get the same biases.

### T2. Finding, finishing and forgetting a batch (Builder)

`src/autoedit/web/jobs.py`:

```python
def unfinished(folder: str) -> list[dict]:
    """Batches left unfinished in `folder`'s "AutoEdit Exports": the folder itself (the Folder
    view's batches) and its direct sub-folders (Automatic edit's), newest first. A batch running
    in this process is left out. Each: out_dir, created, total, done (photos whose export exists)."""

def resume(out_dir: str, configs_dir=None, profile=None) -> Job:
    """Finish an unfinished batch: the same request, the photos already exported kept."""
    # read the record (FileNotFoundError when there is none, ValueError when it cannot be read or
    # its version is not 1); refuse (ValueError) when a job of this process runs into out_dir;
    # keep = {src: {"status", "out"}} for items finished or in review whose out exists;
    # return start(req["input_dir"], req["files"], out_dir, req["opts"], configs_dir, profile,
    #              req["photo_edits"], req["photo_marks"], req["photo_hide"], req["photo_options"], keep=keep)

def forget(out_dir: str) -> None:
    """Remove the record of an unfinished batch; its exports stay."""
```

`start` re-checks everything a new batch is checked for (options, reference and LUT paths,
per-photo values), so a batch whose reference photo has gone answers with that error.

`src/autoedit/web/app.py`, three routes beside `/jobs`, each through `guard` and
`service.ensure_allowed` on the folder they read:

- `GET /api/v1/batches?dir=<folder>` → `{"batches": jobs.unfinished(dir)}`.
- `POST /api/v1/batches/resume` with `{"out_dir": ...}` → `jobs.snapshot(jobs.resume(out_dir, configs_dir, profile))`.
- `POST /api/v1/batches/forget` with `{"out_dir": ...}` → `{"ok": true}`.

Body parsing follows the existing POST routes of `app.py` (look at `/jobs/{job_id}/control`).
`tests/snapshots/api_v1.json` is regenerated with
`AUTOEDIT_UPDATE_SNAPSHOTS=1 PYTHONPATH=src python3 tests/run_all.py test_api_contract.py`, and
its diff must show only the three new routes.

### T3. Automatic edit offers it (Builder)

`src/autoedit/web/static/app/modes.js` (state, then `paint()`, as the rest of the file):

- `let unfinished = null;` cleared by `reset()`. At the end of a successful `choose()`, when
  `selection` is set, ask `api('/batches?dir=' + encodeURIComponent(selection.dir))` and keep
  `batches[0]` (keep `generation` as `chooseReference` does; an error leaves it `null`).
- On the selection screen, when `unfinished` is set, a `div.automatic-unfinished` above the export
  controls: `p` "An export of this folder stopped after {done} of {photoCount(total)}." and two
  buttons. **Finish it**: `snapshot = await api('/batches/resume', { out_dir })`, `remember(snapshot.id)`,
  `schedulePoll()`, with `pending` and `error` handled as `startJob` handles them. **Forget it**:
  `api('/batches/forget', { out_dir })`, then `unfinished = null`, `paint()`.
- The 404 text in `refresh` becomes: "AutoEdit closed after this export started. If it did not
  finish, choose the folder again to finish it." (A finished export's page also asks after a
  restart, so the text must hold for both.)

### T4. The Folder view offers it (Builder)

`src/autoedit/web/static/app/folder.js`:

- At the end of a successful `loadFolderPath`, when no batch is running, ask
  `api('/batches?dir=' + encodeURIComponent(path))` and keep `batches[0]` as `view.resume`
  (cleared when another folder opens).
- Where the view's note and its **Undo** button are drawn (`view.undo`), draw for `view.resume`:
  "A batch stopped after {done} of {photos(total)}." with **Finish it** and **Forget it**.
  **Finish it**: `batchSettings = new Map()`, `const s = await api('/batches/resume', { out_dir })`,
  `view.resume = null`, `applySnap(s); startStream(s.id);` (errors as `editPhotos` shows them).
  **Forget it**: `api('/batches/forget', { out_dir })`, `view.resume = null`, `paintAll()`.

`APP_GUIDE.md`, end of "Automatic edit": "If AutoEdit closes during an export, choose the same
folder again: the app says how far it got and offers **Finish it**, which edits the rest into the
same folder." And the same sentence for the Folder view where its batch is described ("Edit N
photos"), with "open the same folder again".

### Rules for the Builder

- Touch only the files in "Files". Never commit, stash, reset or switch branches. No absolute home
  path in a committed file.
- The record never holds a key or a token: `start` pops them before `request` is kept. Test it.
- Do not touch `CHANGELOG.md`, `README.md` or `docs/FEATURE_PLAN.md`; the session writes them.

## Files

`src/autoedit/web/jobs.py`, `src/autoedit/web/app.py`, `src/autoedit/web/static/app/modes.js`,
`src/autoedit/web/static/app/folder.js`, `src/autoedit/web/static/app/workspace.css` (only if the
offer needs a rule), `APP_GUIDE.md`, `tests/test_batch_resume.py` (new),
`tests/js/batch_resume.cjs` (new, modelled on `tests/js/automatic_result.cjs`), one function in
`tests/test_app_modes.py`, `tests/snapshots/api_v1.json` (regenerated).

## Config keys

None.

## Tasks

| Task | Tier | Proving command |
|---|---|---|
| T1 to T4 and the tests | Builder (Sonnet, medium) | `PYTHONPATH=src python3 tests/run_all.py test_batch_resume.py test_app_modes.py test_api_contract.py test_follow_up.py test_edit_steps.py test_named_things.py test_hide.py test_export_presets.py` |
| Check | Checker (Opus, high) | the diff against this spec |

## Tests

`tests/test_batch_resume.py` (stub backend, small JPEGs written with Pillow, the `_wait` pattern of
`tests/test_follow_up.py`):

1. `test_a_finished_batch_leaves_no_record`: a three-photo job ends `done`, and the export folder
   holds no `.autoedit-batch.json`. The same for a job cancelled before its first photo.
2. `test_finish_it_edits_only_what_is_missing`: run three photos to the end; keep the first
   export's bytes; write the record as an interrupted run would have left it (the first item
   `finished` with its `out`, the other two `waiting`) and delete their exports; `jobs.resume(out)`
   and wait. The first export's bytes are unchanged, the other two exist again under the same
   names as in the first run, the snapshot counts three exported, and the record is gone.
3. `test_unfinished_lists_newest_first_and_forget_keeps_exports`: two records, one in
   `AutoEdit Exports` and one in a sub-folder, with different `created`: `unfinished(folder)` lists
   both, newest first, with `done` counting existing exports only; `forget` removes one record and
   leaves its exports.
4. `test_the_record_holds_no_key`: a job started with `gemini_api_key`, `api_key` and
   `assist_prompt` in its options writes a record without any of them.
5. `test_resume_refuses_a_running_batch_and_a_missing_record`: `resume` on a folder without a record
   raises `FileNotFoundError`; on the folder of a job that is still running (paused) it raises
   `ValueError`.
6. `test_batch_routes(tmp_path)`: through the client of `tests/test_api_contract.py`,
   `GET /api/v1/batches?dir=` lists a record, a folder that was not approved answers 403, resume
   of a folder without a record answers 404, and forget answers `{"ok": true}`.

`tests/js/batch_resume.cjs`, run by a new function in `tests/test_app_modes.py`: Automatic edit
shows the offer after a folder is chosen when `/batches` lists one; **Finish it** posts
`/batches/resume` with its `out_dir` and starts polling the returned job; **Forget it** posts
`/batches/forget` and hides the offer. (The Folder view is walked in the app instead.)

## Acceptance checks

1. Both suites green; the smoke run completes; default exports byte-identical.
2. In the app (stub, a copy of the sample set): start Automatic edit on 5 photos, stop the server
   after two exports, start it again, choose the folder: the offer says 2 of 5; **Finish it**
   exports the other three into the same folder, and the result shows all five. The same in the
   Folder view with **Edit N photos**.

## Known limits

- Two AutoEdit windows on one folder can both finish the same batch; nothing between processes
  stops it.
- An Automatic batch started on a single photo is offered for that photo's folder.
- A batch that used the cloud decider is finished with the rules decider (see the decisions).
- A photo exported before the stop keeps its scene, review reason and Auto's choice, but not its
  shoot receipt: its name in the result reopens it under Auto with the folder's settings.
- The whole record is rewritten after each photo; with thousands of per-photo settings that is a
  large write per photo (marked `ponytail:` in `_save_record`).

## Result

Built (T1 to T4, Builder on Sonnet), checked by a Checker on Opus, closed 2026-12-07. No engine
file changed, and the default exports were byte-identical.

- **Walked in the app** with the stub, on the sample set plus two DNGs (five photos), with the
  server killed (SIGKILL) after two exports:
  - Automatic edit offered "An export of this folder stopped after 2 of 5 photos."; **Finish it**
    exported the other three into the same folder under their planned names, and the result
    showed all five.
  - The Folder view showed "A batch stopped after 2 of 5 photos." with **Finish it** and
    **Forget it**; it ended "Done: 5 photos in AutoEdit Exports".
  - Both times the first two exports were byte-identical afterwards and the record was gone.
- **Deviations by the Builder,** kept:
  - `resume` checks the record's input folder and files against the approved folders.
  - GET /batches with an empty `dir` answers an empty list.
  - The Folder view shows the offer only when no note is shown and no batch runs.
- **Changed after the walk and the check:**
  - A photo exported before the stop keeps what the result shows of it (its scene, review reason
    and whether Auto used Simple). Without it the result said "Landscape · 3 photos" under "5
    photos exported".
  - A kept export's path is spelled again from the folder being finished, and must be a file
    inside it. Through a link, or on Windows where Automatic edit joins with `/`, the names did not
    match, and a photo with the same stem could overwrite the kept export
    (`test_finish_it_through_another_spelling_keeps_the_export`).
  - A record is checked before use: its shape, the types of the restored fields, and no cloud
    options (`test_a_record_cannot_turn_on_the_cloud`).
  - One **Finish it** runs at a time, and folders are compared by their real path.
  - The record is written through a unique temporary file, which is removed if the write fails.
  - A new Folder-view batch clears the offer.
  - The 404 text holds for a finished export too: "AutoEdit closed after this export started. If
    it did not finish, choose the folder again to finish it."
  - `test_resume_refuses_a_running_batch_and_a_missing_record` passed with the running check
    removed; it now lists a real photo and checks the message.
