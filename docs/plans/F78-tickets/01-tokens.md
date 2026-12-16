# 01. The Safelight tokens

Status: done
Spec: [F78](../F78-darkroom-workspace.md), Direction › Tokens
Who: Builder (Sonnet, medium)
Rests on: decision 1 (approved), decision 7 (the light theme keeps today's colours for now),
decision 10 (the app keeps following the system's light or dark setting)

## Goal

The dark theme takes Safelight's colours, and the tokens the later tickets need exist. Nothing moves
and nothing is renamed. The light theme looks exactly as it does today.

## Files

- `src/autoedit/web/static/app/app.css`: the three token blocks at the top and the `#bar` rule.
- `CHANGELOG.md`: one line under Unreleased.

## What to build

1. In the dark block (`@media (prefers-color-scheme: dark) { :root { … } }`) set these values.

   | Token | Value |
   |---|---|
   | `--bg` | `#18191B` |
   | `--chrome` (new) | `#0E0F10` |
   | `--panel` | `#131416` |
   | `--raised` | `#202225` |
   | `--hover` | `#2A2C30` |
   | `--line` | `#25272B` |
   | `--line-2` (new) | `#34373C` |
   | `--text`, `--text-2`, `--text-3` | `#EBEAE7`, `#B5B8BC`, `#8D9196` |
   | `--accent`, `--on-accent` | `#D9A15B`, `#1A1207` |
   | `--ok`, `--warn`, `--bad` | `#8DB596`, `#D6C76A`, `#E36A6A` |

   Leave `--mark` and `--stage` as they are. Ticket 02 changes both together with what uses them.
2. In the light `:root` block add only the two new tokens, with values that change no pixel:
   `--chrome: #f7f7f7` (today's `--bg`) and `--line-2: #c8c8c8`. Every existing light value stays.
3. In the shared `:root` block (font, sizes, spacing) add:
   - `--region-1` to `--region-8`: `#8FB3D9` (sky), `#C9B28A` (building), `#8FB878` (trees),
     `#D27BB0` (roof), `#D7DEE8` (snow), `#B79AD9` (tower), `#6FB8B0` (water), `#E3A59A` (skin).
     The same in both themes. One comment names each.
   - `--mono: ui-monospace, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace`. System fonts
     only; ticket 15 puts the two named fonts in front of `--font` and `--mono`.
4. `#bar` takes `background: var(--chrome)` in place of `var(--bg)`.

## Left out

- Where the accent may be used, status shapes, region colours on masks, the surround: ticket 02.
- Any layout, label or script change: tickets 03 onward.
- A Safelight light theme: decision 7. Until then the light theme is today's palette.

## Done when

- The ticket changes `app.css` and `CHANGELOG.md` and no other file (`git diff --stat` against the
  state it started from).
- In the diff of the light `:root` block there are added lines only, and every hex in the table above
  appears in the dark block.
- `tests/test_next_page.py` still passes: `:root` holds `--stage: #777777`, and `app.css` has no
  `url(` and no `gradient`.
- In the app (see "Proving a ticket" in the spec's Build plan: launch config `review-verify`, never a
  button that opens a file dialog), with the colour scheme set to dark, at 1440 × 900 and at 375 px
  wide: `getComputedStyle(document.getElementById('bar')).backgroundColor` is `rgb(14, 15, 16)`,
  the page behind it `rgb(24, 25, 27)`, primary buttons are amber with dark text, and no text is
  unreadable. With the colour scheme set to light, the start screen, a folder and a photo look as
  they did before the change.
- `PYTHONPATH=src python tests/run_all.py` and `PYTHONPATH=src .venv/bin/python tests/run_all.py` are
  green and the tests stay pytest-collectable. Touch nothing under `src/` or `tests/` while a suite
  runs.
- `autoedit run ./test-corpus ./out --backend stub` completes with sidecars and a manifest.
- `python scripts/check_public_repo.py` passes.
- No git writes: the owner gets a commit block.

## Comments

Done 2026-12-10. The tokens and the bar are in `app.css`, with one changelog entry. Both suites pass
(1575 passed and 5 skipped with the system Python, 1580 passed in the project's environment), and the
stub batch edits both test photos. In the app: the dark bar and page have the new colours and primary
buttons are amber with dark text; light looks as before; nothing overflows at 375 px. A Checker
reviews it together with tickets 02 and 03.
