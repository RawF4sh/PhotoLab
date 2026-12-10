# 16. Photo follows Settings for what a preview may use

Status: done
Blocked by: 04
Spec: [F78](../F78-darkroom-workspace.md), Direction (rule 4), What does not change; appendix › Cloud
and privacy
Who: Builder (Sonnet, medium)
Rests on: decision 13, answered by the owner 2026-12-10: Photo follows Settings

## The answer

The owner chose **A, Photo follows Settings** (2026-12-10).

Today the two photo screens differ. Guided photo follows the folder's Settings: with cloud refine
switched on (the edit method LLM and "Allow cloud refine"), each preview sends the small thumbnail
and the numbers to the cloud model, as a folder run does, and the sentence reader on this computer
follows Settings too. Photo editor forces every preview to stay on the computer and switches the
sentence reader off (`options()` in `photo.js`: `local_only: true, decider: 'rules', allow_cloud:
false, translator: 'off'`).

So for someone who switched cloud refine on, a photo reached through "Open photo…" now sends the
thumbnail and numbers on each preview, where Photo editor did not, and is billed to their key. The
bar's pill reads "☁ Cloud refine on" the whole time. The server still makes Fine-tune's starting
picture, the export made from Fine-tune and the full-resolution detail view on this computer with the
rules alone, so with cloud refine on a preview can differ from what Fine-tune starts from; ticket
04's line says so on screen.

Unchanged: the defaults are local, Ask Gemini keeps its own key and tick, "Edit a folder
automatically" stays local, and a photo marked local stays local.

This ticket can run at any point after ticket 04. It must be done before ticket 13, because ticket 13
removes the two ways into Photo that the rule reads today.

## Goal

Photo has one rule for what a preview and an export may use, the screen says which, and tests lock it.

## Files

- `src/autoedit/web/static/app/photo.js` (`options()`)
- `tests/js/guided_photo.cjs`
- `APP_GUIDE.md` (Core principles, Photo, Privacy and safety), `README.md` (Privacy / cloud),
  `CHANGELOG.md`

## What to build

In `options()` delete the line that adds `local_only: true, decider: 'rules',
allow_cloud: false, translator: 'off'` for the editor route. What stays:

- Settings' defaults are local (`decider: rules`, `allow_cloud: false`), so nothing leaves the computer
  unless cloud refine is switched on in Settings for this folder.
- A photo with `local_only` in its own values (set when a Gemini suggestion is applied) is still forced
  to `decider: 'rules'` and `allow_cloud: false`.
- With cloud refine on, one render is made per change, as Guided photo does today, and the pill of
  ticket 03 reads "☁ Cloud refine on".
- The guide's sentence "Run AI Edit and export work on-device" becomes true only for the default
  settings: reword it and the Privacy summary to say so.

No route is read any more: if ticket 08 has run, this removes the last use of the
`editor` argument in `options()`. The line of ticket 04's rule C about what Fine-tune starts from
needs no change: it reads the request and the answer, so it can show on every way in.

## Left out

- The cloud decider itself, its consent, key and budget: Settings and the engine, unchanged.
- "Edit a folder automatically": its job stays forced local (`modes.js`, untouched).
- Ask Gemini: unchanged.

## Done when

- `grep -n "translator: 'off'" src/autoedit/web/static/app/photo.js` finds nothing, and `options()`
  reads neither `primary` nor `editor`.
- `tests/js/guided_photo.cjs` asserts, on both routes:
  - with default settings no `/preview` body has `decider: 'llm'` or `allow_cloud: true`;
  - a photo whose own values hold `local_only: true` sends `decider: 'rules'` and `allow_cloud: false`;
  - with `decider: 'llm'` and `allow_cloud: true` in the folder's settings both routes carry them.
- `tests/js/automatic_settings.cjs` is untouched and green: the automatic job still sends
  `local_only: true`, `decider: 'rules'`, `allow_cloud: false`, `translator: 'off'`.
- In the app (launch config `review-verify`, stub finder, a scratch copy of `test-corpus` opened from
  the console, never a button that opens a file dialog), with the default settings: the network log
  shows no request to any host but the local one while previewing and exporting, at 1440 × 900 and
  375 px wide. Do not switch cloud refine on with a real key to try it: the tests cover that case.
- `PYTHONPATH=src python tests/run_all.py` and `PYTHONPATH=src .venv/bin/python tests/run_all.py` are
  green and the tests stay pytest-collectable. Touch nothing under `src/` or `tests/` while a suite
  runs.
- `autoedit run ./test-corpus ./out --backend stub` completes with sidecars and a manifest.
- `python scripts/check_public_repo.py` passes. The documents named above and `CHANGELOG.md` say what
  changed.
- No git writes: the owner gets a commit block.

## Comments

Done 2026-12-10. Built by a Builder; both suites and the stub batch pass; in the app with default settings a preview sends no cloud flags and reaches only the local server. A Checker then found billed or unannounced sends with cloud refine on, fixed the same day: Photo needs both cloud settings (the environment variable alone no longer sends from Photo), a change of view without an edit renders nothing new, switching cloud refine on in Settings waits for Run AI Edit, and the documents list exactly what sends. Open: Folder runs still honour AUTOEDIT_ALLOW_CLOUD as consent while the pill reads On this computer (unchanged behaviour).
