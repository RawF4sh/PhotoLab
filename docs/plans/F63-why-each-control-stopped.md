# F63. Auto says why each control stopped

Status: done (2026-12-02). Size S. Phase 13 of [FEATURE_PLAN.md](../FEATURE_PLAN.md).

## Goal

A round of Auto that stops at the visible-difference bar cannot be explained from its sidecars.
`edit/style_target.py::fit` notes a goal measure only when it moved, so "inside its range" and
"outside, and nothing helped" look the same, and no sidecar records the aim or what held a
control. Ticket 30 of [F62](F62-auto.md) needed a private copy of the fit with counters in it to
explain the first daylight round. This feature puts that record into the sidecar and adds a
command that reads it. It changes no pixel, no setting and no note.

## Design

**The record.** `fit(..., record=None)`: given a list, `fit` appends one row per goal measure.
Without it nothing extra is computed, and with it `fit` returns the same settings and notes. A row:

| Field | What |
|---|---|
| `measure` | the goal measure (`p50`, `chroma`, ...) |
| `range` | its range in the goal table, `[lo, hi]` |
| `start`, `aim`, `end` | the measure before the fit; where the requested strength asks it to go (Auto aims halfway into the range; a measure inside its range is asked to stay where it is); and with the settings `fit` returns |
| `control`, `before`, `after` | the control that `CONTROLS` gives the measure, and its amount in the settings `fit` was given and in those it returns |
| `reason` | one name from `style_target.REASONS`, below |

`start`, `aim` and `end` are measured on the sample the search reads (the analysis picture at a
stride, about 160 pixels on the long edge, inside the region's mask), because that is the
picture the reasons are decided on. The fit's notes keep measuring the whole analysis picture, so
a note and its row can differ in the third decimal. `after` is what `fit` returned: the pipeline
may still lower it afterwards (a region's share of the lift budget, the combined limit of frame
and region, the pull toward a shoot's median), and `audit.auto.controls` holds what was applied.

**The reasons.** The search takes the goal measures one after another, in the goal table's order,
each with its own control, and bisects that control in eight steps. A step is refused when it
carries the measure past its aim or clips more pixels than the budget allows; an allowed step is
kept only when it brings the measures as a whole nearer their aims. Afterwards the plan is
checked on the whole analysis picture and scaled back to 1/2, 1/4 or 1/8, or dropped, when it
fails there.

| Reason | When |
|---|---|
| `inside` | The measure started inside its range, so nothing was asked of it. Its control can still move: when an earlier control moved the measure, the search holds it where it started |
| `reached` | The search stopped where its next step would carry the measure past its aim, or the measure was at its aim (within the fit's 1e-5) when its turn came |
| `limit` | The control ran to the end of its travel, or stood there already, or may not move: its op range, the style's limit, the region's cap, what the frame's own move leaves a region, or an op the region forbids |
| `clipping` | The nearest step the search refused clipped more pixels than the budget allows |
| `crossed` | When its turn came, another control had carried the measure past its aim, and its own control did not bring it back |
| `no_gain` | A step further than the one kept was allowed, and brought the measures as a whole no nearer their aims |
| `scaled_back` | Its control moved in the search, and the check on the whole picture let through half of the plan or less, or none of it |

One reason per row, in this order of precedence: `inside`, then `scaled_back`, then `crossed`,
then what ended the control's own search (`reached`, `clipping` or `limit`, with `no_gain` when a
further allowed step was not kept).

**The sidecar.** On an Auto photo with a goal, `pipeline.py` writes the rows of the frame's fit and
of each region's fit as `audit.auto.measures`, each with `region` (`global` for the frame) and
`table`: the part of the goal table its ranges came from (`global`; `sky` for sky and cloud;
`land` for mountain, grass, trees, foliage and rock). The notes, `audit.auto.fit`,
`audit.auto.controls` and the stage order stay as they are. A Simple photo, an unreleased scene
and a held region record nothing.

**The command.** `python -I scripts/auto_release.py why FOLDER` reads `audit.auto.measures` from
every `*.autoedit.json` in the folder and prints a Markdown table with one line per goal measure
(`table measure`): its rows, how many started inside (and of those, how many had their control
moved all the same, to hold them against another control's move), below and above, how many of
those outside ended inside the range, a count per reason, and the median share of the way,
`(end - start) / (aim - start)`, of the rows that started outside. It opens no picture and prints
no file name, so a round held back at the bar can be read.

No config key: the reasons are names, not tuning values.

## Files

`src/autoedit/edit/style_target.py`, `src/autoedit/pipeline.py`, `scripts/auto_release.py`,
`tests/test_style_target.py`, `tests/test_auto_release.py`, `CHANGELOG.md`,
`docs/FEATURE_PLAN.md` and this spec. No protected area changes: `pipeline.py` gains the record,
and its stage order stays.

## Tasks

| Task | Tier | What | Proof |
|---|---|---|---|
| T1 | Session | The record in `fit`, the rows in `pipeline.py`, `why`, their tests | `PYTHONPATH=src python3 -m pytest -q tests/test_style_target.py tests/test_auto_release.py` |
| T2 | Session | Both suites, the stub run before and after, the 31 development daylight photos before and after | "Done when" |
| T3 | Checker (Opus, high) | The diff against this spec, read-only | findings as `file:line` |

## Done when

- `tests/test_style_target.py` gives each of the seven reasons once on made-up frames, and `fit`
  returns the same settings and notes with and without the record on each; a fit that does not
  run records nothing; through the pipeline an Auto photo records rows for the frame, the sky
  and the land, and Simple and an unreleased scene record none.
- `tests/test_auto_release.py`: `why` counts the rows of made-up sidecars, prints no file name,
  runs as `python -I`, and refuses a folder without a record.
- Both suites green: `PYTHONPATH=src python3 tests/run_all.py` and
  `PYTHONPATH=src .venv/bin/python tests/run_all.py`.
- The stub run (`autoedit run ./test-corpus <scratch> --backend stub`) before and after: images
  byte-identical, sidecars equal apart from timings.
- On the 31 development daylight photos (`out-webloop/f62/daylight-dev/`, private), Auto's
  exports are byte-identical before and after, and the table that `why` prints stands below,
  beside ticket 30's.
- No tone report: no op, rule or pixel changes. `python3 scripts/check_public_repo.py` passes.

## Owner

Nothing.

## Decisions taken without the owner

| Decision | Chosen | Reverse it by |
|---|---|---|
| Where a row's numbers are measured | On the search's sample, where the reasons are decided. The whole analysis picture would cost one more render of it per fit, on every Auto photo, and F65 is about Auto's time | Measure `start` and `end` on `source` in `fit`'s `done` |
| `reached` and `crossed`, both in the plan's list | `reached`: the search held the control at the measure's aim. `crossed`: another control carried the measure past its aim and its own did not bring it back, so the end lies beyond the aim | Merge them into one name in `REASONS` |
| The strength's share of the move | `aim` is at the requested strength, so a photo pulled back to 50 % is measured against half the way. Auto searches at 100 % and scales the controls to the strength afterwards, and a measure does not answer a control in proportion: below 100 % a `reached` row can end a little short of its aim or past it | Record the aim at 100 % |
| How `why` groups | By the part of the goal table and the measure, as ticket 30 grouped frame, sky and land | Group by `region` |
| A column the plan did not name | `why` also counts the inside measures whose control moved: on the 31 development photos the highlight grade moved by up to 162 to hold a measure the goal asked nothing of | Drop the column |

## Result

Built on 2026-12-02 by the session; checked by a Checker (Opus, high).

- **Tests.** The seven reasons, the precedence between them, a partial scale-back and the fit
  without Auto's rules (`tests/test_style_target.py`); `why` (`tests/test_auto_release.py`); the
  record published after a pull-back is the one of the accepted strength
  (`tests/test_quality_pixels.py`). Both suites green: 1,457 passed and 4 skipped on the system
  Python (the four need `tifffile`), 1,461 passed on `.venv`.
- **The stub run** before and after: both exports byte-identical, both sidecars equal apart from
  timings, and no record on Simple.
- **The 31 development daylight photos**, rendered by ticket 29's command (`--style auto
  --auto-unreleased`, no profile, the same mask cache, no SAM 3 pass) from a frozen copy of the
  tree at `f6d078e` and from the tree with F63: 31 of 31 exports byte-identical. 30 of 31 sidecars
  are equal apart from timings and the new record. The 31st, a photo in a shoot, lists the same
  controls with the same values in one note, in another order. That order comes from
  `consistency.median_fit`, which builds the shoot's medians by iterating Python sets, and their
  order changes with each process's hash seed (shown on the old tree with three seeds). It was not
  F63's, and no value or pixel depends on it. `median_fit` now keeps the order its regions and
  controls are first met in (`tests/test_scene.py`).
- **The Checker** found no bug. Its three nits (two notes in this spec, one comment) and four
  gaps in the tests were closed.

### What `why` prints on the 31

30 photos carry a record; the 31st ended on Simple. The record is the accepted render's: 13
photos at full strength, 4 at 50 %, 12 at 25 % and 1 at 12.5 %. A photo that was pulled back is
measured against the aim of its strength, which can lie outside the range, so few rows end
inside while the median share is high.

| Goal measure | Rows | Inside at the start | Inside, its control moved | Below / above | Ended inside | reached | limit | clipping | crossed | no gain | scaled back | Median share of the way |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| global p50 | 30 | 21 | 0 | 2 / 7 | 6 | 0 | 0 | 1 | 0 | 8 | 0 | 90 % |
| global p99 | 30 | 1 | 0 | 12 / 17 | 5 | 15 | 4 | 0 | 3 | 7 | 0 | 99 % |
| global interquartile | 30 | 9 | 2 | 11 / 10 | 5 | 3 | 5 | 3 | 0 | 10 | 0 | 26 % |
| global chroma | 30 | 8 | 3 | 22 / 0 | 2 | 0 | 11 | 2 | 0 | 9 | 0 | 3 % |
| global highlight_warmth | 30 | 28 | 20 | 0 / 2 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 33 % |
| global shadow_warmth | 30 | 10 | 5 | 1 / 19 | 7 | 5 | 2 | 13 | 0 | 0 | 0 | 59 % |
| land p50 | 64 | 25 | 0 | 27 / 12 | 17 | 23 | 9 | 7 | 0 | 0 | 0 | 93 % |
| land chroma | 64 | 10 | 7 | 49 / 5 | 5 | 2 | 41 | 11 | 0 | 0 | 0 | 17 % |
| sky p50 | 30 | 16 | 0 | 10 / 4 | 4 | 10 | 1 | 1 | 0 | 2 | 0 | 95 % |
| sky highlight_warmth | 30 | 29 | 0 | 1 / 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 8 % |
| sky chroma | 30 | 4 | 1 | 25 / 1 | 0 | 1 | 19 | 3 | 0 | 3 | 0 | 12 % |

Ticket 30's table came from a private copy of the fit, on the first render at full strength of
the tree before ticket 31's checks. The nearest to it here is the 13 photos at full strength
alone (`why` on a folder holding only their sidecars):

| Goal measure | Rows | Inside at the start | Inside, its control moved | Below / above | Ended inside | reached | limit | clipping | crossed | no gain | scaled back | Median share of the way | Ticket 30: share, ran to the limit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| global p50 | 13 | 10 | 0 | 1 / 2 | 3 | 0 | 0 | 0 | 0 | 3 | 0 | 90 % | 71 %, 0 |
| global p99 | 13 | 1 | 0 | 7 / 5 | 5 | 4 | 1 | 0 | 2 | 5 | 0 | 87 % | 65 %, 13 |
| global interquartile | 13 | 4 | 0 | 4 / 5 | 4 | 1 | 3 | 1 | 0 | 4 | 0 | 26 % | 11 %, 6 |
| global chroma | 13 | 3 | 0 | 10 / 0 | 2 | 0 | 4 | 1 | 0 | 5 | 0 | 3 % | 9 %, 19 |
| global highlight_warmth | 13 | 13 | 7 | 0 / 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | – | not counted |
| global shadow_warmth | 13 | 5 | 3 | 1 / 7 | 6 | 3 | 1 | 4 | 0 | 0 | 0 | 83 % | 61 %, 2 |
| sky p50 | 13 | 8 | 0 | 4 / 1 | 4 | 4 | 0 | 0 | 0 | 1 | 0 | 99 % | 99 %, 2 |
| sky highlight_warmth | 13 | 12 | 0 | 1 / 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 8 % | not counted |
| sky chroma | 13 | 2 | 1 | 10 / 1 | 0 | 0 | 8 | 2 | 0 | 1 | 0 | 13 % | 6 %, 23 |
| land p50 | 26 | 13 | 0 | 9 / 4 | 11 | 7 | 3 | 3 | 0 | 0 | 0 | 99 % | 93 %, 15 |
| land chroma | 26 | 2 | 1 | 23 / 1 | 4 | 1 | 18 | 5 | 0 | 0 | 0 | 9 % | 2 %, 36 |

### What the table says

- **Colour is held by the controls' limits, not by the search.** Of the rows that start outside
  the goal's colour range, the search stopped at vibrance's limit on 11 of 22 frames, 19 of 26
  skies and 41 of 54 land regions. Frame and region share one budget of 45, so a region gets what
  the frame left. On 9 more frames a further step was allowed and not kept: more vibrance moved
  another measure away by more than it brought chroma nearer (ticket 30 counted 7 such frames).
- **Contrast is held by its cost to the other measures.** The interquartile range was held by "no
  gain" on 10 of the 21 frames that start outside: a further step of the curve moved the other
  measures away by more than it brought the range nearer. A search that moves one control per
  measure, in turn, cannot trade between them, so here the search itself could do more.
- **Cooler shadows are held by the clipping budget:** 13 of the 20 frames that start outside the
  shadow-warmth range, 19 of them warmer than it.
- **Brightness is delivered:** 90 to 99 % of the way for the frame, the sky and the land.
- **A measure inside its range is held where it started, at a price.** When an earlier control
  moves it, the search moves its control back. The highlight grade moved on 20 of the 28 frames
  whose highlight warmth started inside its range: by 5.6 in the median, and by +53 to +162 (the
  limit is 180) on 4 of the 13 at full strength. The goal asked nothing of highlight warmth on any
  of them. Ticket 30's panel named a colour cast on 14 of the 31 development photos, pink, salmon
  or cyan cloud among them; whether these grades are behind any of them is not checked here. It
  is the first thing this record suggests looking at.
- **The last step cut no plan** on the 30 at their final strength. The pull-backs come from the
  fault check, which renders the photo again at a lower strength, not from the fit.

### Then

The search needs work for contrast and for what it does to measures inside their range. Colour
waits on the limits and the shared budget, not on the search; ticket 30 measured wider limits
already. Each is a change to the fit with its own measurement, after this record: none is built
here.
