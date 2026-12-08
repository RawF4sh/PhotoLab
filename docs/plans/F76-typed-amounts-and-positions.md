# F76. Typed amounts and positions in an instruction

Status: closed 2026-12-07. Size M. Added 2026-12-07 from the review of 2026-12-06 (idea J, ranked
eleventh; it needs nothing from the owner).

## Goal

A typed instruction understands amount words ("a little", "a lot") and nothing else. F2's known
limits say so: "no numbers ("by 20 %"), no positions ("the left mountain" ...)". Today:

| Typed | What happens |
|---|---|
| `brighten the sky by 20%` | not understood (numbers are not supported) |
| `brighten the sky by one stop`, `+1 stop` | not understood (negation or exclusion): "stop" is a word that rejects a clause |
| `darken the sky by 0.5 stops` | split in two at the "." of the number |
| `warm the left tree`, `the tree on the right` | not understood (a place and an object) |
| `brighten the leftmost tree` | SAM 3 is asked for "leftmost tree" as typed, and edits every tree it finds |

After this feature:

- **A number with a unit** takes the place of the verb's own step: "brighten the sky by 20 %",
  "make the grass 15 % warmer", "darken the water by half a stop", "+0.5 EV". A percent is a
  relative change: of the light for exposure (20 % brighter is log2(1.2) = +0.26 EV), of the op's
  own scale for the others (saturation +20 is 20 % more colour, as `edit/ops.py` defines it). A
  stop changes exposure only.
- **A side picks one thing:** "warm the left tree", "the boat on the right", "the leftmost cloud",
  "the upper lake". Of everything with that name SAM 3 finds in the photo, the one whose middle lies
  furthest to that side is edited. A lone one counts only when its middle lies on that half of the
  frame. "The top of the mountain" asks for a part of a thing and stays not understood.
- The sidecar shows how each instruction was read: its note names the target in words ("the left
  tree") and the deltas it computed ("exposure +0.26").

Nothing changes for a run without `--edit`, and nothing for an instruction the parser already
understood, except the six words that now name a side (`leftmost`, `rightmost`, `topmost`,
`uppermost`, `upper`, `lower` and the others in `[positions]`), which SAM 3 was given as typed.

## Decisions

### For the owner

None.

### Taken without the owner

| Decision | Why | To reverse |
|---|---|---|
| A percent is a change of the light for exposure (log2(1 + p/100)) and of the op's own ±100 scale for the other ops; a stop is exposure only | It is what the ops mean: `contrast` and `saturation` multiply by 1 + amount/100 (`edit/ops.py`), exposure is in stops | `_ops` in `instructions.py` |
| A typed amount obeys the same ceilings as a word: the sum on one target is clamped to `[limits]` (exposure 0.75) and to the region policy, and the note says "held back by a limit" | A number must not open a way around the limits; "+1 stop" therefore gives +0.75 EV and says so | Raise `exposure` under `[limits]` in `instructions.toml` |
| A number works only with a verb that changes one op (brighten, darken, warm, cool, saturate, mute, greener, bluer, vignette, grain) | "deepen by 20 %" has three ops and no one reading | `_ops` in `instructions.py` |
| A side picks one thing: of two or more, the one whose middle lies furthest to that side; a lone one only when its middle lies on that half of the frame | "The left tree" names one tree. A sky that fills the frame is not "the sky on the left", and a lone tree on the right is not "the left tree" | `pick_side` in `segment/base.py` |
| Only a thing at least a quarter the size of the largest one found is a candidate for a side (added after the SAM 3 check) | Of 18 trees SAM 3 found in a forest, the leftmost was 0.1 % of the frame: below the bar for being found, so "the left tree" was never found where there were many trees | `side_share` of `Sam3Segmenter` in `segment/sam3.py` (0 gives the first rule alone) |
| "a" and "an" are a number only after "by" ("by a stop"); "half", "one", "a third" and the other number words count anywhere (added after the review) | "Brighten a stop sign" became a change of one stop on "sign"; before F76 it was refused | `_number_pattern` in `instructions.py` |
| A positioned thing keeps its noun as typed ("pos:left:tree"), where an unpositioned one takes the run's concept name ("trees") (added after the review) | One tree is picked: the notes said "the left trees" | the `position_name` line of `parse` in `instructions.py` |
| `leftmost`, `upper`, `lower` and the other words of `[positions]` name a side; SAM 3 got them as typed before | SAM 3 found every tree for "leftmost tree" | Remove the words from `[positions]` |
| Under the stub a positioned thing is not looked for, and the run's note says so | The stub finds regions by colour and place; it has no separate things (F72) | none: the stub never finds named things |

## Design

### T1. Numbers (Builder)

**`configs/instructions.toml`** gets a section after `[amounts]`, and the header comment a line
for it:

```toml
[numbers]
# Typed amounts (F76): "by 20 %", "+1 stop", "half a stop". A number with one of these units takes
# the place of the verb's own step. It needs a verb that changes one op. A percent changes the light
# for exposure (20 % brighter = log2(1.2) EV) and the op's own scale for the rest (saturation +20 =
# 20 % more colour); a stop is exposure only. The ceilings under [limits] still apply.
percent = ["%", "percent", "per cent", "pct"]
stops = ["stop", "stops", "ev", "f-stop", "f-stops"]
change = ["by"]          # the word before a number that marks a change ("by 20 %")
level = ["to"]           # the word that marks a level ("to 20 %"), which an instruction never sets
[numbers.words]          # a number written as a word, before its unit
"a" = 1.0
"an" = 1.0
"one" = 1.0
"two" = 2.0
"three" = 3.0
"half" = 0.5
"a half" = 0.5
"a third" = 0.3333
"one third" = 0.3333
"two thirds" = 0.6667
"a quarter" = 0.25
```

**`load_vocab`** compiles one pattern from that section (none when `percent` and `stops` are both
empty) and keeps the unit lists. An entry under `[numbers.words]` that is not a positive number is a
`ValueError`. Reference code (the hard part):

```python
def _number_pattern(numbers: dict) -> re.Pattern | None:
    """A typed amount in raw text: [by|to] [sign] number [of a] unit (F76)."""
    units = [*numbers.get("percent", []), *numbers.get("stops", [])]
    if not units:
        return None
    def alt(words):                 # a word needs \b on both sides, a symbol does not
        return "|".join(rf"\b{re.escape(w)}\b" if w[:1].isalnum() else re.escape(w)
                        for w in sorted(words, key=len, reverse=True))
    num = r"[0-9]+\s*/\s*[0-9]+|[0-9]+(?:[.,][0-9]+)?|\.[0-9]+"
    words = list(numbers.get("words", {}))
    if words:
        num += "|" + alt(words)
    preps = [*numbers.get("change", []), *numbers.get("level", [])]
    prep = rf"(?:(?P<prep>{alt(preps)})\s+)?" if preps else ""
    return re.compile(
        rf"(?<![\w.,/])(?<!\band\s){prep}(?P<sign>[+\-−])?\s*(?P<num>{num})"
        rf"(?:\s+(?:of\s+)?an?\b)?\s*(?P<unit>{alt(units)})(?![\w%])")
```

The text is already lower case when `parse` runs it. `(?<!\band\s)` keeps "one and a half stops"
from reading as half a stop (it is then not understood).

**Splitting.** Two changes so that a number survives the splits:

- `segment_split` no longer splits at a `.` or `,` that has a digit on both sides: build it from
  `(?:[;!?\n]|(?<![0-9])[.,]|[.,](?![0-9]))+` instead of `[.,;!?\n]+`, in `load_vocab` and in the
  default of `Vocab.segment_split`.
- In `alternation` (inside `load_vocab`), a joiner that is a symbol gets `(?!\s*[0-9.])` after it,
  so "+1 stop" is not split at its sign. Words keep `\b...\b`.

**`_typed(chunk, vocab)`** returns the chunk with every match replaced by a space, and the amounts
found, in text order, as tuples `(kind, value, sign, prep)`: `kind` is `"percent"` or `"stops"` by
the unit's list, `value` a float (`"0,5"` reads 0.5, `"1/3"` reads 1/3, a word by its table; a
fraction over 0 reads 0.0), `sign` +1, -1 or 0 (`−` U+2212 is minus), `prep` `"change"`, `"level"`
or `""`.

**`parse`.** In the chunk loop, before `_toks`: `chunk, typed = _typed(chunk, vocab)`; then
`amounts = typed + _take(tokens, vocab.amount_words)`. The rest of the amount logic is unchanged: a
part borrows its donor's amount, two amounts in one chunk are "more than one amount". A typed
"stop" is gone before the reject words are checked, so it no longer rejects the clause; a stray
"stop" still does.

**`_ops(verb_ops, amount)`** replaces both places that compute `ops` (the mark path and the
ordinary path) and returns the deltas or, for a number it cannot use, the reason as a string,
which becomes `why` (the clause is then not understood, as every other refusal):

```python
def _ops(verb_ops: Settings, amount) -> Settings | str:
    """The deltas of one clause: the verb's step scaled by an amount word, or a typed number (F76)."""
    if not isinstance(amount, tuple):
        scale = 1.0 if amount is None else amount
        return {op: delta * scale for op, delta in verb_ops.items()}
    kind, n, sign, prep = amount
    if prep == "level":
        return "a number is a change, not a level: say by 20 %"
    if len(verb_ops) != 1:
        return "a number needs a verb that changes one thing"
    (op, step), = verb_ops.items()
    if kind == "stops" and op != "exposure":
        return "a stop is a change of brightness"
    if sign * step < 0:
        return "the sign goes against the verb"
    if n <= 0 or (kind == "percent" and op == "exposure" and step < 0 and n >= 100):
        return "the number is out of range"
    if kind == "percent" and op == "exposure":
        return {op: math.log2(1 + n / 100) if step > 0 else math.log2(1 - n / 100)}
    return {op: math.copysign(n, step)}
```

The check "numbers are not supported" stays for digits left in a target ("brighten the 2 trees",
"warm the sky 2x").

### T2. Positions (Builder)

**`configs/instructions.toml`** gets a section after `[places.light]`, and the header comment a line
for it:

```toml
[positions]
# "the left tree", "the boat on the right" (F76): of everything with that name the run finds, the
# one whose middle lies furthest to that side; a lone one only when its middle lies on that half of
# the frame. The words of the places left, right, top and bottom mean the same in a clause that
# names a thing, unless "of" follows them: "the top of the mountain" asks for a part of a thing and
# is not understood. These words name a side only:
left = ["leftmost", "left-hand", "far left"]
right = ["rightmost", "right-hand", "far right"]
top = ["topmost", "uppermost", "upper", "highest"]
bottom = ["bottommost", "lowermost", "lower", "lowest"]
```

A key that is not one of `segment.base.SIDES`, or that is not also a place, is a `ValueError` in
`load_vocab`.

**`segment/base.py`** (next to the marks):

```python
POSITION = "pos:"   # a thing picked by the side it lies on (F76): `pos:left:tree`
SIDES = ("left", "right", "top", "bottom")


def position_name(side: str, concept: str) -> str:
    """The one spelling of a positioned thing. ValueError for an unknown side, an empty concept, or
    a concept that is itself a mark or a position."""


def parse_position(name: str) -> tuple[str, str] | None:
    """(side, concept) of a positioned name, else None (also for anything malformed)."""


def pick_side(masks, side: str) -> int | None:
    """Which of `masks` (bool, HxW) `side` names: of two or more, the one whose middle (the mean
    position of its pixels, as a share of the frame) lies furthest to that side; a lone one only
    when its middle lies on that half (left: below 0.5 of the width). Empty masks do not count.
    None when there is none."""
```

The 0.5 is the definition of "on that half", not a tuning value.

**`segment/sam3.py`**, in `segment`: a positioned name runs its concept and keeps the one instance
`pick_side` names, as a mark keeps the instances inside it:

```python
pos = parse_position(concept)
instances = self._run_concept(vision, sizes, mark[2] if mark else pos[1] if pos else concept)
if mark is not None:
    instances = [(m, s) for m, s in instances if _centre_in(m, mark[1])]
elif pos is not None:
    i = pick_side([m for m, _ in instances], pos[0])
    instances = [] if i is None else [instances[i]]
```

The stub and the cache need no change: the stub skips a name it does not know, and the cache keeps
a positioned name as it keeps any other.

**`instructions.py`**:

- `load_vocab` builds one table `where_words` of `((tokens), ("place", name))` and
  `((tokens), ("side", side))`, longest phrase first, so "far left" and "left side" win over
  "left", and "upper part" (a place) over "upper" (a side). `parse` takes it in place of
  `place_words`: `found = _take(tokens, vocab.where_words)`, `places` are the names tagged
  "place", `positions` the sides tagged "side". `place_words` stays for anything else that reads it.
- Before any `_take`, `part_of = _part_of(tokens, vocab.place_words)`: some place phrase is followed
  by the token "of" ("the top of the mountain", "the left side of the photo").
- When a chunk has no mark, exactly one place, that place is a side, a concept that is not a global
  word, and not `part_of`, the place becomes a position: `positions += places; places = []`. The
  existing place checks then do not see it.
- A part keeps `"position": positions[0] if positions else None`. In the chain of checks before
  the loop: more than one position in a chunk gives why = "more than one position"; a part with a
  position whose concept is empty, a global word or a place gives why = "a position needs a thing"
  (it comes before the loop's "no target"). Under a mark a side is still a place, so the existing
  mark refusal "the sentence names another place than the mark" covers it.
- In the loop: a part that borrows its concept from another part borrows that part's position
  too ("brighten and warm the left tree": both read the left tree). After `_canonical`,
  `target = position_name(side, target)`.
- `shown(target)` gives "the left tree" for `pos:left:tree`.
- `report` names every target with `shown`: `where` and the not-found note ("... : the left tree
  not found in this photo"). For a plain concept and for a place the words do not change.
- `_policy_owners` scans the words of the positioned concept, so "the left sky" obeys the sky
  policy: `base = parse_position(target)[1]` when there is one, the word loop runs over
  `[base, *base.split()]`, and the target itself is still last.

**Elsewhere:**

- `lessons.py::_label_kind`: a positioned target gives `(shown(target), "named")`.
- `batch.py`: the stub's note line names what it did not look for with `instructions.shown`
  ("it did not look for the left foliage"). `not_looked_for` in `run.json` keeps the target names.

### T3. Tests (Builder)

Listed under Tests. The old assertion in `tests/test_instructions.py::test_parse_rejects`
(`"brighten the sky by 20%"` gives a problem with "numbers") changes: that text now gives the sky
+0.263 EV, and `"warm the sky 2x"` gives the problem with "numbers".

### T4. Docs (the session)

`APP_GUIDE.md` (the sentence on typing what to change, about line 568, and the `--edit` line about
line 763), `README.md` (the `--edit` example), `CHANGELOG.md`, and F2's known limits (a pointer
to F76).

### Rules for the Builder

- Touch only the files under Files. No change to `edit/ops.py`, `[limits]`, the pipeline order or
  any default.
- Keep every existing test green; the one assertion named in T3 is the only one that changes.
- Never commit, stash, reset or switch branches. Put no absolute path in a committed file.

## Files

| File | Change | Task |
|---|---|---|
| `src/autoedit/configs/instructions.toml` | `[numbers]`, `[positions]`, header lines | T1, T2 |
| `src/autoedit/instructions.py` | `_number_pattern`, `_typed`, `_ops`, `_part_of`, the splits, `where_words`, positions in `parse`, `shown`, `report`, `_policy_owners` | T1, T2 |
| `src/autoedit/segment/base.py` | `POSITION`, `SIDES`, `position_name`, `parse_position`, `pick_side` | T2 |
| `src/autoedit/segment/sam3.py` | the position branch in `segment` | T2 |
| `src/autoedit/lessons.py`, `src/autoedit/batch.py` | `shown` for a positioned target | T2 |
| `tests/test_typed_instructions.py` (new), `tests/test_instructions.py`, `tests/test_sam3_glue.py` | Tests | T3 |
| `APP_GUIDE.md`, `README.md`, `CHANGELOG.md`, `docs/plans/F2-region-instructions.md` | T4 | session |

## Config keys

`[numbers]` (`percent`, `stops`, `change`, `level`, `[numbers.words]`) and `[positions]`
(`left`, `right`, `top`, `bottom`) in `instructions.toml`.

## Tasks

| Task | Tier | Proving command |
|---|---|---|
| T1 to T3 | Builder (Sonnet, medium) | `PYTHONPATH=src python3 tests/run_all.py test_typed_instructions.py test_instructions.py test_instruction_words.py test_sam3_glue.py test_marks.py test_local_translator.py test_named_things.py test_lessons.py test_adjust.py` |
| Check | Checker (Opus, high) | the same, both suites, and the stub smoke run |

## Tests

In `tests/test_typed_instructions.py` unless named:

1. `test_typed_amounts_read_as_expected`: a golden table, `parse(text, vocab, known=())`, compared
   with `pytest.approx`-free checks (`abs(a - b) < 1e-3`, the stand-alone runner has no approx):

   | Text | Adjustments (target: ops) |
   |---|---|
   | `brighten the sky by 20%` | sky: exposure +0.263 |
   | `brighten the sky by 20 %` | sky: exposure +0.263 |
   | `make the sky 20 percent brighter` | sky: exposure +0.263 |
   | `darken the sky by 20%` | sky: exposure -0.322 |
   | `brighten the sky +1 stop` | sky: exposure +1.0 |
   | `brighten the sky by one stop` | sky: exposure +1.0 |
   | `darken the water by half a stop` | water: exposure -0.5 |
   | `darken the sky by a third of a stop` | sky: exposure -0.333 |
   | `brighten the grass by 0.5 ev` | grass: exposure +0.5 |
   | `brighten the grass by 0,5 ev` | grass: exposure +0.5 |
   | `brighten the grass by 1/3 stop` | grass: exposure +0.333 |
   | `make the sky 20% more saturated` | sky: saturation +20 |
   | `warm the grass by 15%` | grass: temp +15 |
   | `cool the sky by 10 percent` | sky: temp -10 |
   | `brighten the sky by 1 stop and the grass` | sky: exposure +1.0; grass: exposure +1.0 |
   | `brighten the sky by 0.5 stops, darken the grass` | sky: exposure +0.5; grass: exposure -0.30 |
   | `darken the top by half a stop` | place:top: exposure -0.5 |
   | `add a vignette by 1 stop` | place:edges: exposure -1.0 |

2. `test_typed_amounts_that_are_refused`: no adjustment, and one problem that contains the words:

   | Text | Problem contains |
   |---|---|
   | `brighten the sky to 20%` | `not a level` |
   | `warm the sky by 1 stop` | `a stop is a change of brightness` |
   | `deepen the sky by 20%` | `one thing` |
   | `brighten the sky -1 stop` | `sign` |
   | `darken the sky by 100%` | `out of range` |
   | `brighten the sky by 0%` | `out of range` |
   | `brighten the sky by 20% a lot` | `more than one amount` |
   | `warm the sky 2x` | `numbers` |
   | `brighten the 2 trees` | `numbers` |
   | `don't brighten the sky by 1 stop` | `negation` |

3. `test_a_typed_amount_is_clamped_like_a_word`: `plan` with "brighten the sky +1 stop" on a sky
   region (reuse the helpers of `tests/test_instructions.py` or build the same small inputs) gives
   the sky exposure 0.75 and `report` sets the status `clamped`.
4. `test_positions_read_as_expected`: a golden table:

   | Text | Targets |
   |---|---|
   | `brighten the left tree` | `pos:left:tree` |
   | `warm the tree on the right` | `pos:right:tree` |
   | `brighten the leftmost boat` | `pos:left:boat` |
   | `warm the boat on the far left` | `pos:left:boat` |
   | `darken the upper lake` | `pos:top:lake` |
   | `brighten the lowest cloud` | `pos:bottom:cloud` |
   | `darken the left tree and the right tree` | `pos:left:tree`, `pos:right:tree` |
   | `brighten and warm the left tree` | `pos:left:tree` twice (exposure; temp) |
   | `brighten the left` | `place:left` (unchanged) |
   | `brighten the left side` | `place:left` (unchanged) |
   | `brighten the left side of the photo` | `place:left` (unchanged: the photo is the whole frame) |
   | `brighten the left tree by 20%` | `pos:left:tree`, exposure +0.263 |

5. `test_positions_that_are_refused`: `brighten the top of the mountain` and `brighten the left side
   of the tree` give the problem "a place and an object" (unchanged); `brighten the leftmost` and
   `brighten the leftmost everything` give "a position needs a thing"; `brighten the leftmost tree
   at the top` gives "more than one position"; `brighten the left one` with a mark (as
   `tests/test_marks.py` passes one) gives "another place than the mark".
6. `test_pick_side`: two 10x10 masks, one in columns 0 to 2 and one in columns 7 to 9: left gives 0,
   right 1; the same in rows for top and bottom; a lone mask in columns 0 to 2 gives 0 for left
   and None for right; an empty mask beside it does not count; no masks give None.
7. `test_position_names`: `position_name("left", "tree") == "pos:left:tree"`, `parse_position` of it
   gives `("left", "tree")`; `parse_position("tree")`, `parse_position("pos:middle:tree")` and
   `parse_position("pos:left:")` give None; `position_name("middle", "tree")` and
   `position_name("left", "")` raise ValueError.
8. `test_shown_and_the_report_name_a_position`: `shown("pos:left:tree") == "the left tree"`; a
   `report` note of an applied positioned adjustment says "applied to the left tree", and of one
   not found "the left tree not found in this photo"; a plain target's notes are unchanged.
9. `test_a_positioned_sky_obeys_the_sky_policy`: `_policy_owners("pos:left:sky", meta, vocab)`
   holds "sky" before the target, with `meta` from `concepts.toml`.
10. In `tests/test_sam3_glue.py`, `test_sam3_picks_one_thing_by_its_side`: with the fake processor
    (instance A top left, B bottom right), `pos:left:thing` gives a RegionMask named
    `pos:left:thing` whose mask is A only; `pos:bottom:thing` gives B; the processor was asked for
    the text "thing", never for "pos:left:thing".
11. `test_the_stub_does_not_look_for_a_positioned_thing`: `autoedit run` with the stub and
    `--edit "warm the left foliage"` (as `tests/test_named_things.py` runs one) prints "it did not
    look for the left foliage" and `run.json`'s `not_looked_for` holds `pos:left:foliage`.

## Acceptance checks

1. Both suites green; the stub smoke run completes; default exports byte-identical (no change
   without `--edit`).
2. The golden tables pass, and each refused text says why.
3. One SAM 3 run, one job at a time (`.venv/bin/python`), on a photo with two or more trees:
   `--edit "brighten the left tree by half a stop"` edits one tree, and its sidecar note says
   "applied to the left tree (exposure +0.50)".

## Known limits

- "The left part of the sky", "the top half of the mountain" (a part of a thing) are not understood.
- No middle and no size: "the middle tree", "the biggest boat" are passed to SAM 3 as typed.
- "Brighten the sky 20 % more" is refused (two amounts); "20 % brighter" and "by 20 %" work.
- "One and a half stops" is not understood (a number with nothing to change); "1.5 stops" is.
- "a" and "an" are a number only after "by": "darken the sky by a stop" works, "darken the sky a
  stop" is refused (negation: "stop" still turns a clause down when it is no unit).
- Which thing is "the left tree" can surprise when the large ones lie on one side. On the falls
  photo of the SAM 3 check, the two large trees stood right of the middle (0.71 and 0.82 across),
  and a smaller one left of it (0.24 across, 23 % of the largest one's size) was no candidate: the
  tree at 0.71 was edited.
- Side words take a word that is no thing: "darken the upper third" asks SAM 3 for "third" and
  finds nothing; "brighten the right-hand side" is refused (a position needs a thing) where "the
  right side" is a place.
- A side needs SAM 3's separate things; under the stub it is not looked for.
- "The sky on the left" reads as a side: with one sky, that whole sky when its middle lies on the
  left half, else not found. "Darken the left" (a place) darkens the left of the frame.

## Result

Closed on 2026-12-07, in the unattended run.

- **Built** by one Builder (Sonnet, medium) from this spec. The session added one refusal on the
  way: "brighten the sky by one and a half stops" was read as the target "sky by one", because the
  clause splits at "and" before its number is read; a number left alone in its part now refuses the
  clause ("a number with nothing to change").
- **Reviewed** by a Checker (Opus, high), who ran 1,526 phrases (from every test file, plus their
  own) through the old and the new parser, 4,578 parses with no concepts, with the run's concepts
  and under a mark. 443 parses differ, each a new amount, a new position, a word `[positions]` now
  takes, or text with a decimal no longer split at its point. Four findings were fixed in this
  round: a part of a thing with a filler word ("the left part of the sky", "the top half of the
  mountain") had become a positioned thing; "a stop sign" had become an amount; the lessons said
  "No pos:left:tree was found"; the notes said "the left trees". The app's object list and the
  region names in the editor now name a positioned thing in words too. After the fixes the same
  4,578 parses differ from the reviewed build in 3 places, all as intended.
- **SAM 3 check** (`.venv/bin/python`, one job at a time, three public photos from Wikimedia
  Commons in `curated-web`, `--no-consistent`): `--edit "brighten the left tree by half a stop"`.
  The first run found the left tree on none of the photos that have many trees (the side picked a
  sliver at the frame's edge), which added the size rule above. After it, each photo's note says
  "applied to the left tree (exposure +0.50)", and the pixels that differ from a run without the
  instruction cover about the tree's mask, feathered (7.2 % of the frame for a 7.0 % tree, 8.0 %
  for 6.8 %, 13.9 % for 12.4 %), on the left of the frame on two photos; the third is the falls
  photo under Known limits.
- **Tests:** `tests/test_typed_instructions.py` (the golden tables, refusals, positions, the side
  picker with and without the size rule, names in notes and lessons, the stub), and
  `test_sam3_glue.py::test_sam3_picks_one_thing_by_its_side`. The nine files of the proving
  command pass with `python3` and `.venv/bin/python` (107 tests).
- **Default output:** a run without `--edit` is byte-identical to the build before F76 (the
  Checker's smoke run, and the default export check at the end of the run).
