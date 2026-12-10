# 15. Fonts: Instrument Sans and Geist Mono, shipped inside the app

Status: needs-info
Blocked by: 01
Spec: [F78](../F78-darkroom-workspace.md), Direction › Tokens; Critique (the font note)
Who: Builder (Sonnet, medium), after the owner's yes
Rests on: decision 21 (ship the two typefaces inside the app)

## Waiting for

The owner's answer to decision 21. Nothing is downloaded before it: getting the font files is a
download into the repository, and that needs the owner's yes in so many words. Until then every other
ticket uses the system fonts and must look right with them, and this ticket stays as it is.

What the owner is asked:

1. May the font files of Instrument Sans and Geist Mono be downloaded from their publishers' own
   releases and committed? They would add a few hundred kilobytes to the repository, the wheel and
   every installer.
2. Both are believed to be under the SIL Open Font License 1.1. That is to be confirmed from the
   licence file that comes with each download before anything is committed; if either is not, this
   ticket stops and says so.

Without a yes the app keeps the system fonts for good, and nothing else in the plan changes.

## Goal

The interface is set in Instrument Sans, and its numbers and file names in Geist Mono, on every
computer and with no network: the app loads nothing from outside, so the files ship inside it.

## Files

- new, in `src/autoedit/web/static/app/`: the font files, `fonts.css`, and one text file with both
  licences and copyright lines
- `src/autoedit/web/static/app/app.css` (the two font tokens), `index.html` (one `<link>`), and
  `editor.html` only if the host page is to use them too (it need not)
- `src/autoedit/web/app.py` (`APP_CSP`, the `/app/{name}` route)
- `MANIFEST.in`, `installer/build.py` (`notices`)
- `tests/test_next_page.py`, `tests/test_packaging.py`, `tests/test_build_contents.py`,
  `scripts/check_build.py` if it needs to know the new kinds of file
- `README.md` or `ARCHITECTURE.md` where licences are named, `CHANGELOG.md`

## What to build

1. **The files.** Take each publisher's own web font files as published: no subsetting and no
   converting, so the licence's terms on changed versions do not come into it. Prefer one variable
   file per family; otherwise the weights the interface uses (regular, medium and semibold for the
   sans; regular and medium for the mono). Give them flat names the route accepts
   (`instrument_sans.woff2`, `geist_mono.woff2`, or with the weight in the name). If a publisher
   ships no WOFF2, stop and report: do not convert.
2. **The licences.** One text file beside the fonts with each family's licence text and copyright
   line, and the same text added to the installer's `THIRD-PARTY-NOTICES.txt` (`notices` in
   `installer/build.py` reads only Python packages today).
3. **The route.** `/app/{name}` accepts `woff2` beside `js` and `css`, reads those files as bytes
   (`_page` reads text) and answers `font/woff2` with the headers the route sends today.
4. **The policy.** `APP_CSP` gains `font-src 'self'` and nothing else. No other source, no `data:`.
5. **The stylesheet.** `@font-face` rules in a new `fonts.css` with `font-display: swap`, linked from
   `index.html` before `app.css`. They cannot go in `app.css`: a test keeps `url(` out of that file.
   In `app.css` the two names go in front of the stacks ticket 01 set: `--font` starts with
   "Instrument Sans" and `--mono` with "Geist Mono"; the system fonts stay as the fallback.
6. **Packaging.** `MANIFEST.in` includes `*.woff2` and the licence text under the static folder (the
   wheel's pattern already ships every file of that folder). The built app must hold them:
   `data_files()` in `tests/test_packaging.py` lists them without a change, and
   `tests/test_build_contents.py` requires what it lists.
7. **Tests.** `tests/test_next_page.py`: the policy has `font-src 'self'`; `/app/<font>` answers 200
   with `font/woff2`; a name outside the pattern still answers 404; `fonts.css` names only files that
   exist; `app.css` still has no `url(`.

## Left out

- Any font loaded from the network, and any other typeface.
- The Fine-tune host page and LightCraft's own text: LightCraft cannot be restyled.
- Changing sizes or spacing for the new faces: the tokens of ticket 01 were chosen to work with both.

## Done when

- `document.fonts.check('13px "Instrument Sans"')` and `document.fonts.check('12px "Geist Mono"')` are
  true in the running app, and the Network list shows the font files loaded from the app's own
  address and nothing from anywhere else.
- With the font rules removed by hand in the browser's inspector, no screen breaks: the fallback
  stacks hold (this is the state every other ticket was checked in).
- In the app (launch config `review-verify`, stub finder, a scratch copy of `test-corpus` opened from
  the console, never a button that opens a file dialog), at 1440 × 900 and 375 px wide, dark and
  light: Projects, Folder and Photo show the new faces, no label is cut off, and the rail's "Ask
  Gemini" still fits on one line.
- `PYTHONPATH=src python tests/run_all.py` and `PYTHONPATH=src .venv/bin/python tests/run_all.py` are
  green and the tests stay pytest-collectable. Touch nothing under `src/` or `tests/` while a suite
  runs.
- `autoedit run ./test-corpus ./out --backend stub` completes with sidecars and a manifest.
- `python scripts/check_public_repo.py` passes. `CHANGELOG.md` says what changed and names both
  licences.
- No git writes: the owner gets a commit block.

## Comments
