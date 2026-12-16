# 08. Photo: Explain and the edit strip

Status: done
Blocked by: 07
Spec: [F78](../F78-darkroom-workspace.md), Explainability (the last two points); screen 3
Who: Builder (Sonnet, medium)
Rests on: decision 2 (Explain shows the recorded steps), decision 16 (Apply practice edit stays),
decision 8 (ratings, tags and the footnote in Explain; the "pick the same original" prompt on the
strip)

## Goal

"How it was done" with "Try it yourself" (Guided photo) and "Learning steps" with practice (Photo
editor) become one Explain tool, and the edit strip under the photo shows how far each recorded step
moved the picture. This removes the last place where Photo reads the route.

## Files

- `src/autoedit/web/static/app/photo.js` (`howPanel`, `tryPanel`, `paintHow`, `chooseStep`, `paintTry`,
  `setView`, `once`, the rating buttons), `photo_tools.js` (outlines for a list of regions),
  `editor.css`
- `tests/js/guided_photo.cjs`
- `APP_GUIDE.md`, `CHANGELOG.md`

## What to build

**The strip's data, without a second render.** The sharp pass of the edit preview (`once('edit')` at
edge 2560) also sends `steps: { px: 256 }`. The server records the steps during the same render and
changes no other key of the answer, so `v.answer.steps` gives each step's `title`, `kind` and `moved`
(mean change in levels of 255). Explain still asks for its own `how` answer, with full step pictures,
when it opens.

**The edit strip**: a row between the Say bar and the filmstrip, 64 px on `--chrome`, scrolling
sideways when it does not fit.

1. "AutoEdit · N steps": one button per step, a bar whose height is its size: none (under 0.05),
   slight (under 1), small (under 3), medium (under 8), large; a step with no measure (grain) is "not
   measured". One function gives the word; the heights are CSS by `data-size`. Each bar's name is
   "<title>: moved <n> levels of 255, <word>". A click opens Explain on that step.
2. "Yours · N" in amber: N counts the typed sentences and marks, the recipe and suggested entries
   that are on, the whole-photo sliders that are not zero, the regions with a slider that is not
   zero, and the framing when it is set. Its title names the parts. A click opens AI Edit.
3. "Fine-tune", when the photo has Fine-tune work. A click opens Fine-tune.
4. Whether the export is current, in the words of ticket 05's sheet.
5. For a photo dropped into a browser: "Browser copy · Link original" (the row moves here from the AI
   Edit panel; it opens today's "Link original photo" sheet).

Before the edit is showing the strip holds only the last two.

**Explain** (the `learn` section), one form:

- the list "AutoEdit · N steps" with each step's size word. The count is what the run recorded
  (decision 2);
- the chosen step (`chooseStep`): what it does (the lesson's lines), its tools and values, "Moved <n>
  levels of 255 on average", where it acted (each region with its coverage and its own adjustments),
  and for the region step the found regions that had no adjustment, by name. Then "Held back:" with
  the step's notes and the held lines of the typed changes that acted in it, or "Held back: nothing."
  Every step shows that line. While a step with regions is chosen, the photo outlines them (the canvas
  from ticket 07);
- "Compare with the step before" (today's "Compare this step"), Previous step, Next step;
- the list "Yours · N": the walkthrough rows (the shared function from ticket 06), the recipe and
  suggested entries, the slider values as "Light · <control> <value>" and "<region> · <control>
  <value>", and the Fine-tune row with what `/editor/manual` reports;
- **Try it yourself**, one panel. Started from a step it holds that step's practice controls with
  "Apply practice edit" and "Discard practice", and the line "Practice sits beside AutoEdit's
  version. It is saved only if you choose Apply practice edit." (decision 16). Started on its own it
  holds the free sliders with "Compare with AutoEdit", Reset, the facts, the table, and "Saving keeps
  AutoEdit's edit with your sentences and marks, not these sliders." The switch is `v.practice`, not
  the route;
- the rating buttons move here from AI Edit and still show only when Settings › "Save photo ratings
  for training" is on. Beside Good and Not good, toggle buttons for the tags the server knows (too
  dark, too blue, too warm, fake looking, changed content, halos, banding, good style, good
  preservation), sent as `tags` in the same `/review/labels` call. The server drops a tag it does not
  know;
- a footnote that stays visible: "Models only choose slider values. The same safety checks apply to
  what they choose."

**No route left.** Delete `primary` from the view state and every test of it. If ticket 16 has not
run yet, its one line in `options()` stays and reads the `editor` argument of `mount`; otherwise
`mount` ignores that argument.

## Left out

- Scrubbing the strip to step through the edit: the Critique leaves it open.
- New steps, new measures or a change to what a step records: the engine is untouched.
- The seven stages of "How an edit is made" as a fixed list (decision 2).

## Done when

- `grep -n "primary" src/autoedit/web/static/app/photo.js` finds only the class name of primary
  buttons.
- `tests/js/guided_photo.cjs` asserts, on both routes: the same Explain form; the sharp `/preview` body
  carries `steps` with `px: 256` and the quick one does not; a practice try sends the practice body
  and a free try the slider body; a rating sends its tags.
- In the app (launch config `review-verify`, stub finder, a scratch copy of `test-corpus` opened from
  the console, never a button that opens a file dialog), at 1440 × 900 and 375 px wide, dark and light:
  - after Run AI Edit the strip shows one bar per recorded step and "Yours · 0"; a typed sentence and
    a moved slider make it "Yours · 2" in amber; the bars are grey, not amber;
  - a bar opens Explain on that step; the step says how far it moved the picture and what was held
    back, or "nothing"; Compare with the step before splits the photo between the two;
  - practice from a step can be applied (the photo's sliders change, Undo reverts it) or discarded
    (nothing changes); the free sliders never change the saved edit;
  - with "Save photo ratings for training" off there are no rating buttons; on, Good with one tag
    answers "Noted";
  - the network log shows one `/preview` per pass, not two.
- `PYTHONPATH=src python tests/run_all.py` and `PYTHONPATH=src .venv/bin/python tests/run_all.py` are
  green and the tests stay pytest-collectable. Touch nothing under `src/` or `tests/` while a suite
  runs.
- `autoedit run ./test-corpus ./out --backend stub` completes with sidecars and a manifest.
- `python scripts/check_public_repo.py` passes. `APP_GUIDE.md` and `CHANGELOG.md` say what changed.
- No git writes: the owner gets a commit block.

## Comments

Done 2026-12-10. Built by a Builder; both suites and the stub batch pass. In the app Explain lists the recorded steps with size words and the strip draws a bar per step. Builder's choices: whole-photo step practice is "Try this step yourself", Escape goes from Try to Explain then AI Edit, step outlines use the steps answer's own masks, and the old "How it was done" link is gone with its test.
