# 02. Amber is your hand: the accent, status shapes, region colours, the surround, hidden help

Status: done
Blocked by: 01
Spec: [F78](../F78-darkroom-workspace.md), Direction (rules 1 and 2, the notes under Tokens)
Who: Builder (Sonnet, medium)
Rests on: decision 9 (the surround)

## Goal

After ticket 01 the accent sits on everything the old blue sat on. This ticket makes the four rules
under the token table true on the screens that exist today, with no layout change:

- the accent marks only what the user set, their changes and the primary action;
- a status has a shape as well as a colour;
- a region is drawn in its own colour, never in the accent;
- the photograph's surround follows the spec, and help that only explains a control can be hidden.

## Files

- `src/autoedit/web/static/app/app.css`, `editor.css`, `workspace.css`
- `src/autoedit/web/static/app/scenes.js` (one new function), `photo.js`, `photo_tools.js`,
  `folder.js`, `edit_steps.js`, `settings.js`, `main.js`
- `tests/js/*.cjs` only where a stand-in DOM lacks a call this ticket adds
- `APP_GUIDE.md` (Appearance), `CHANGELOG.md`

## What to build

**The accent.** It stays on `:focus-visible`, `button.primary`, ticked boxes and radios. It leaves
these rules, which become `background: var(--hover); border-color: var(--line-2); color: var(--text)`
for a pressed or current state, and `var(--text-2)` for something that is only busy:

- `app.css`: `.pv-which button[aria-pressed=true]`, `.pv-side button[aria-pressed=true]`,
  `.pv button.line[aria-pressed=true]`, `.plist button[aria-current=step]`,
  `.dot[data-status=editing]`, `.pv-busy::after`. `button.link` becomes `var(--text-2)`,
  underlined, `var(--text)` on hover.
- `editor.css`: `.editor-compare button[aria-pressed=true]`, `.editor-filmstrip
  button[aria-current=true]`, `.editor-looks button[aria-pressed=true]`, `.editor-object-list
  button[aria-pressed=true]`, `.editor-source-note`, and both rules for the current rail tab
  (`.editor-section-tab[aria-expanded=true]`).
- `workspace.css`: `.start-actions.dragging`, `.workflow-steps .current .step-number`,
  `.mode-choice:hover`, `.mode-glyph`, `.automatic-panel progress`, `.setup-steps li.current`.

**Values you set.** `input[type=range]` takes `accent-color: var(--text-2)`; `input[type=range].yours`
takes the accent, and so does the value text beside it. Toggle `yours` where the value differs from
its neutral one: `manualControls` in `photo.js` (neutral 0), the region sliders in `photo_tools.js`
(neutral 0), the Strength range in `photo.js` (the photo has its own `intensity`) and `#strength` in
`folder.js` (`state.strength !== null`), and Amount in `edit_steps.js` (neutral 1). `--mark` becomes
`var(--accent)` in both themes, since an oval the user draws is theirs, and `.pchip` gets a 2 px
accent edge on its left.

**Status shapes.** `.dot` draws a glyph through `::before`, by `data-status`: waiting `○`
(`--text-3`), editing `◐` (`--text-2`), finished `●` (`--ok`), review `▲` (`--warn`), failed `✕`
(`--bad`). The filmstrip's mark in `editor.css` becomes `▲` for review and `✕` for failed, each in its
own colour (today both are one orange dot).

**Region colours.** Add `regionColors(names)` to `scenes.js` (every script test loads that file for
real, so no stand-in changes). It returns `{ name: 'var(--region-N)' }`: sky 1, building 2, trees and
foliage 3, roof 4, snow 5, tower 6, water 7, skin 8; any other name takes the first colour that no
fixed name in this list uses, in list order, and wraps after eight (leave a `ponytail:` comment that
two regions can then share a colour, and that their names tell them apart). In `photo.js`, `tint(list,
color)` colours each layer by its name when `color` is not given; the three mask calls (`paintMasks`,
the walkthrough row, the How row) stop passing `'var(--accent)'`; the two mark calls keep
`'var(--mark)'`. In `photo_tools.js` the selected object's overlay takes its region colour through
`style.backgroundColor`, and `.editor-selected-mask` loses `background: var(--accent)`.

**The surround (decision 9).** In `app.css`: the dark block sets `--stage: #18191B`;
`html.dark-surround` becomes `#0B0B0C`; a new `html.grey-surround { --stage: #777777; }`. The light
`:root` keeps `--stage: #777777`. In `settings.js` the Appearance tick box "Dark surround" becomes a
select "Photo surround" with Theme, Mid grey and Dark, stored as `surround` (`''`, `'grey'`,
`'dark'`); a stored `dark: true` reads as Dark. `applySurround()` sets the two classes.

**Hidden help.** "Show setting descriptions" is stored (store key `help`) and sets the class
`show-help` on `<html>`: a new `applyHelp()` beside `applySurround()`, called from `main.js` at start
and on change. CSS: `.hint { display: none; }` and `html.show-help .hint { display: revert; }`. The
Settings rows' help spans take the class `hint` in place of the `hidden` attribute (the `hide_method`
row's help stays always shown), and the sheet's own listener that un-hides `.srow .help[hidden]`
goes. One sentence on the screens is a hint today: "Under Auto the scene chooses the goal. …" in the
Set scene sheet (`folder.js`). The rule for later tickets: a sentence is a hint when it only says what
a control does; it stays when it states a limit, a fact about this photo or run, a safeguard or a
status.

## Left out

- Marks only on exceptions in the Folder grid: ticket 11. Pins, the spotlight and outlines: ticket 07.
- Settings' own sliders stay neutral: Settings keeps today's look (the spec's Critique).
- The host page inside Fine-tune (`editor_host.css`, `editor_assist.css`): ticket 09.

## Done when

- `grep -n "var(--accent)" src/autoedit/web/static/app/*.css` lists only focus rules, `button.primary`,
  the tick box and radio `accent-color`, `--mark`, the `.yours` rules and the `.pchip` edge.
  `grep -n "var(--accent)" src/autoedit/web/static/app/*.js` finds nothing.
- `tests/test_next_page.py` still passes (`dark-surround` is in `app.css`; `:root` holds `--stage:
  #777777`).
- In the app (launch config `review-verify`; set `finder` to `"stub"` in the JSON under localStorage key
  `autoedit.app.v1` and reload; open a scratch copy of `test-corpus` from the console with
  `window.autoedit.loadFolderPath(…)`; never a button that opens a file dialog), dark, at 1440 × 900
  and 375 px wide:
  - open a photo, start its edit, tick Masks: two regions show in two colours and neither is amber;
  - a slider at zero is neutral, turns amber when moved and neutral again at zero; a drawn mark is amber;
  - a pressed button (Before / after, Mark) is grey, not amber; only the primary button is amber;
  - a tile's status mark is a shape, and review and failed differ in shape as well as colour;
  - Settings › Photo surround switches `getComputedStyle(document.documentElement)
    .getPropertyValue('--stage')` between `#18191B`, `#777777` and `#0B0B0C`; "Show setting
    descriptions" is still ticked after a reload and shows the Set scene sentence.
- The same walk with the colour scheme set to light: the accent is today's blue, the surround is mid
  grey under Theme, and nothing is unreadable.
- `PYTHONPATH=src python tests/run_all.py` and `PYTHONPATH=src .venv/bin/python tests/run_all.py` are
  green and the tests stay pytest-collectable. Touch nothing under `src/` or `tests/` while a suite
  runs.
- `autoedit run ./test-corpus ./out --backend stub` completes with sidecars and a manifest.
- `python scripts/check_public_repo.py` passes. `APP_GUIDE.md` and `CHANGELOG.md` say what changed.
- No git writes: the owner gets a commit block.

## Comments

Done 2026-12-10. Built by a Builder; both suites and the stub batch pass. In the app, amber (blue in light) marks only the changed strength, the dark surround follows the theme and light keeps mid grey. Builder's choices: the mask-only white needs !important, tint() takes the region list so a hovered region keeps its colour, status shapes sit on a small disc, and the practice and reference-strength sliders stay neutral. A Checker reviews it with 01 and 03.
