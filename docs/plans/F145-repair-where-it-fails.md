# F145. Repair where it fails (M)

Status: **closed without a build, 2026-12-16.** Ticket 01 ran the code below in a private copy. It cut the exports that fail
a check from 43 to 11 (events, SAM 3) with no new fault, and nobody could see it: 6 better, 6 worse, 36 same against
today. Against F132's blend it was 21 better, 14 worse, 13 same, but behind when shown as B, which misses the bar set below. Votes
and numbers: [ticket 01](F145-tickets/01-look-before-building.md). Worth opening again if a clipped export ever shows. Follows
owner vote O1 ([ticket 57](F131-tickets/57-owner-votes.md)), [F132](F132-simple-fault-check.md) and [F134's fix](F134-fix.md).

**Correction.** Where this page says the safety check pulls back 28 (now 25) of 110 RAW files with the lift on, that is the
gate tool (`quality_runner.render_safe`). The product does not do it.

## In short

- In a prototype, a repair that touches only the failing places cleared the pixel check on 20 of 29
  failing exports and changed the 29 by 0.00 to 1.23 levels of 255 on average. As specified below, about
  17 are expected. F132's blend of the whole photo moved its photos by a median of 3.7 to 6.5 levels,
  depending on the set.
- It is **not shown to be good enough to look at.** On photos with large white areas (snow, white
  water) it lowers the bright tones by 6 to 11 levels, and no other version that looked natural did
  clearly better. F134's knee lowered them by about 6, and readers called it "greyer, flatter, washed out".
- No reader has judged a repaired photo yet. So the first ticket is two blind sheets made from a
  private copy. If they fail, F145 closes without a build.

## Goal

A run setting `fault_repair`, off. With it on, a finished photo that fails the pixel check is repaired
where it fails, so the rest keeps its edit. It is also the second exposure fix F134's table calls for.
**A repair that clears the check but is judged "too dark" or "greyer" fails.**

## Why

**The whole-photo blend darkened photos that had nothing wrong.** Measured on F132's SAM 3 runs
(dolomites-raw, events, swiss, night): 134 photos pulled back. The export of 67 of them passes the
export check without it. 83 were triggered by the region-outline check among others, 42 by that check
alone, which `tone_report.py --out` never sees. On the blind sheet, 11 of the 14 losses are such photos.

| F132's blend, over the photos it pulled back (measured) | SAM 3 events | SAM 3 dolomites-raw | Stub dolomites-jpeg |
|---|---|---|---|
| Mean change, median, in levels | 4.5 | 6.5 | 3.7 |
| Brightness of the whole frame, median (worst) | −4.0 (−14.2) | −6.5 (−17.8) | −2.6 (−9.9) |
| Tones over 0.75, median | −4.2 | −13.4 | −1.0 |

**What "greyer" was in numbers.** Where `knee_follows_lift` changed a photo by a level or more, tones
over 0.75 fell by a median of 6.0 levels (JPEG) and 6.3 (RAW). It was judged better on 1, worse on 10.

**Part of the count is the encoder's.** Of the exports that fail a dark-end check, the original itself,
encoded alone, fails one too: 22 of 47 with the stub (dolomites-raw 13 of 16, night 7 of 7) and 7 of 22
with SAM 3. No repair of the edit is the answer to those.

## How this was measured

Failing exports of the F131 baseline were rendered again from the frozen tree; each matched its export
pixel for pixel. Candidates were applied to the full-size picture, encoded as the export is (JPEG 95)
and read by the same thresholds. SAM 3 photos used cached masks; no SAM 3 job ran. Evidence, private:
`out-engine/f145/`.

| | Measured | Not measured |
|---|---|---|
| Photos | 29 failing exports, every third of a set's list (dolomites-raw: every fourth). Stub: dolomites-jpeg 11, dolomites-raw 6 (two give identical numbers, probably one picture twice), night 4. SAM 3: events 8 | Three more of the SAM 3 events sample: one fails only once encoded, so the repair would not touch it, and two were not run. Every other set, and SAM 3 on anything but events |
| Checks on the repaired export | The five this feature repairs | Dark made darker, colour, banding, the mask checks |
| Looks | The author's own look at crops and frames | **Any blind judgement** |
| RAW lift of F146 | – | Everything (see "With the RAW lift") |

## The approaches compared

Five checks have a place in the picture: new clipping at the bright and at the dark end, each in luma
and in RGB, and lost highlight texture, read on 128-pixel patches. All candidates below act on the
full-size picture; a reduced one misses the faults (F132: the 1,024-pixel check found 10 of 31).

| | Approach | Extra render |
|---|---|---|
| W | F132: the whole photo toward the original | no |
| T | Tones only: all bright tones of the frame toward the original | no |
| A | A soft mask around the failing pixels and patches, in the failing tones, toward the original by F132's factors | no |
| H | A ceiling just under the clipping line first, then part of the original into the patches that lost texture | no |
| **R** | Part of the original into the bright tones of the patches that lost texture, then the ceiling over every pixel the edit raised | no |
| U | Undo the blamed step (exposure, blacks) only there | yes, 19 to 24 s on 22 megapixels. Not measured |

Mean change of the photo / fall of its tones over 0.75, in levels (measured; "–" was not run):

| Photo | W | T | A | H | R |
|---|---|---|---|---|---|
| SAM 3 events, white water | 6.9 / −11.1 | 1.05 / −12.8 | 0.65 / −7.9 | 0.19 / −2.4 | 0.69 / −8.6 |
| SAM 3 events, snow 1 | 3.8 / −8.0 | 0.87 / −4.8 | 0.71 / −4.7 | – | 0.51 / −3.3 |
| SAM 3 events, snow 2 | – | 1.44 / −12.5 | 2.05 / −17.8 | – | 1.23 / −10.7 |
| SAM 3 events, snow 3 | – | 0.47 / −5.9 | 0.38 / −6.8 | – | 0.33 / −5.9 |
| Stub JPEG, clipped points all over a rock wall | 6.1 / −11.5, still fails | – | 2.39 / −10.1, still fails | 0.29 / −1.6 | 0.30 / −1.4, still fails by 0.18 % |

**R is chosen.** Of the versions that look natural at 100 %, it changes the photo least on four of the five
(on white water A is level with it). Clipped points scattered over the frame cost it almost nothing,
where A spreads its mask over everything.

**H is rejected although its numbers are the best.** At 100 % it leaves white water as a flat patch. With
more of the original in it the tones turn over: the darker parts of the snow come out brighter than the
lighter ones. U needs a second full render and has the same question of where to act.

**The trade no version escapes.** Texture needs room between tones. If a white area is to keep a share of
the original's contrast under the clipping line, its darker parts must come down. On the worst window of
22 failing photos, 20, 30 and 40 % of the original lowered tones over 0.90 by a median of 3.3, 4.0 and 4.4
levels (worst 11, 15 and 19) and kept 0.14, 0.20 and 0.28 of the texture in the weakest patch. The check
asks for 0.10 after encoding.

## What R does on the 29 photos

Measured with its first values (see "Changed since the run").

| Set, finder | Run | Cleared | Still failing, and why |
|---|---|---|---|
| events, SAM 3 | 8 | 7 | 1: new RGB clipping falls from 6.9 % to 0.8 % |
| dolomites-raw, stub | 6 | 6 | – |
| dolomites-jpeg, stub | 11 | 6 | 1 by 0.18 % of RGB clipping; 4 on texture that only the encoder removes |
| night, stub | 4 | 1 | 3 at the dark end; the original alone, encoded, fails there too |
| **All** | **29** | **20** | No photo gained one of the five faults |

With the SAM 3 events photo that the repair cannot touch, it is 20 of 30.

By the step F134 blames: `op:exposure` 14 of 21 cleared, `op:blacks` 6 of 10.

| Fall of the tones over 0.75 | Photos | Median | Worst | 4 levels or more |
|---|---|---|---|---|
| SAM 3 events, failing at the bright end | 7 | 5.9 | 10.7 | 4 |
| Stub sets, failing at the bright end | 15 | 0.5 | 10.5 | 2 |
| Failing at the dark end only | 7 | 0.0 | 0.0 | 0 |

Only 12 of the 20 cleared photos lose at most 2 levels. A repair limited to those would clear about 4 in 10.

## Design

Off by default. It runs once, on the finished full-size picture, after the final banding verdict and
before F132's check and the hide step.

1. `placed_faults` reads the five checks at their own limits. None fails: the same array goes on.
2. Bright end: patches that keep less than `texture_aim` of their texture get `share` of the original back
   in their bright tones, and `share_most` where that is not enough. Then every channel the edit raised is
   eased under a ceiling `margin` levels below the line, never below its original.
3. Dark end: what the edit pushed toward black is lifted a little, never more than `past_source` levels over
   the original. The lift fades out at `dark_to` and keeps at least about half of the contrast there.
4. Each end is treated only when its own check fails. The repair is kept only if the list of failing checks
   got shorter with nothing new on it. Otherwise the photo ships as edited.

**One region per pixel, and the global ops.** The repair reads no mask and no label map and re-runs no op. It
gives each pixel of the finished picture one weight, as the banding dither does, so no pixel is edited
from two regions. `apply_ops` and the stage order do not change.

**No-op.** Off: the config table is not even read and the functions are never called. On with no failing
check: the same array object, no note. Simple only, never Auto.

**Left alone:** photos with the user's own edits (the rule F132 uses), and photos whose backdrop was evened
(F34), because evening it out is a wanted loss of texture. Faults without a place (too much colour, dark
made darker, banding) and the region outline are not this feature's.

### Changed since the run

The code below differs from what ran on the 29 photos in five ways. As written here it has run only on
made-up pictures, where tests 1 to 7 and 11 hold. Ticket 01 runs it on photos.

| Change | Why | Basis |
|---|---|---|
| It starts at the check's own limits, not inside them | "No check fails" must mean no change | 6 of the 29 renders pass and fail only once encoded. R had cleared 3 of them, so the **estimate is 17 of 29**, not 20 |
| Ceiling 4 levels under the line, was 3 | The encoder carries pixels over the line | One photo: 0.68 % to 0.49 %, limit 0.5 % |
| Dark end: a fading lift, was a blend toward the original | In crops brightened four times the blend flattened deep shadows | Two photos: 1.57 % to 0.00 %, 1.08 % to 0.31 %. **Nobody has looked at it** |
| At most 30 % of the original, was 50 % | From 40 % on, tones the edit lifted by 60 levels or more turn over, which is H's fault | Computed on a grey ramp. None of the 29 needed more than 30 %, so their results stay |
| Each end only when it fails | Smaller change | Not run on photos |

### `quality.py` (added, nothing changed)

```python
def placed_faults(source, output, limits) -> list[str]:
    """F145: the five checks of assess_pixels that have a place in the picture, alone and without masks:
    the four clipping counts and the highlight texture. Same limits, names and order."""
    from .edit import par
    hi, lo = limits["highlight_level"], limits["shadow_level"]

    def count(a, b):
        la, lb = luma(a), luma(b)
        return np.array([((lb > hi) & ~(la > hi)).sum(), ((lb < lo) & ~(la < lo)).sum(),
                         ((b > hi) & ~(a > hi)).any(axis=-1).sum(),
                         ((b < lo) & ~(a < lo)).any(axis=-1).sum()], np.int64)

    share = sum(par.each(count, source, output)) / (source.shape[0] * source.shape[1])
    names = ("introduced_luma_high_clipping", "introduced_luma_low_clipping",
             "introduced_rgb_high_clipping", "introduced_rgb_low_clipping")
    budgets = (limits["clip_budget"], limits["shadow_clip_budget"]) * 2
    faults = [n for n, s, b in zip(names, share, budgets) if s > b]
    if any(p["retention"] < limits["texture_min_retention"] for p in _texture(source, output, limits)["patches"]):
        faults.append("encoded_highlight_texture_loss")
    return faults


def lost_texture(source, output, limits, floor) -> list[dict]:
    """F145: every patch that keeps less than `floor` of its highlight texture: the check's own patches,
    and a grid without gaps over the whole frame."""
    size = int(limits["artifact_patch_size"])
    whole = int(np.ceil((max(source.shape[:2]) - size) / size)) + 1
    found = [p for grid in (limits["artifact_grid"], whole)
             for p in _texture(source, output, {**limits, "artifact_grid": grid})["patches"]]
    return [p for p in found if p["retention"] < floor]
```

### `edit/gates.py` (added; imports `box_min` and `gaussian_blur` from `.filters`, and Pillow's `Image`)

```python
def patch_area(shape, patches, size):
    """1 on each patch listed, falling smoothly to 0 over about half a patch around it (F145)."""
    b = max(1, size // 4)
    grid = np.zeros((-(-shape[0] // b), -(-shape[1] // b)), np.float32)
    for p in patches:
        grid[p["y"] // b:(p["y"] + size - 1) // b + 1, p["x"] // b:(p["x"] + size - 1) // b + 1] = 1.0
    soft = np.maximum(gaussian_blur(-box_min(-grid, 2), 2.0), grid)
    big = PILImage.fromarray(soft).resize((grid.shape[1] * b, grid.shape[0] * b), PILImage.BILINEAR)
    return np.asarray(big, dtype=np.float32)[:shape[0], :shape[1]]


def blend_back(edited, base, area, share, start, full):
    """`share` of `base` back into the edit's bright tones inside `area`: none where its brightest channel
    is under `start`, all of it from `full` (F145)."""
    def strip(out, to, a):
        t = np.clip((out.max(axis=-1) - start) / max(full - start, 1e-6), 0.0, 1.0)
        w = np.float32(share) * a * t * t * (3.0 - 2.0 * t)
        return (out + w[..., None] * (to - out)).astype(np.float32)
    return par.rows(strip, edited, base, area)


def hold_high(source, edited, line, margin, soft):
    """No channel, and no luma, the edit raised ends over `line` - `margin`, nor under its own source (F145).
    It is eased in from `soft` below that; one factor for the three channels keeps the hue."""
    top = line - margin - soft

    def strip(src, out):
        scale = np.ones(out.shape[:2], np.float32)
        for x, y in (*((src[..., k], out[..., k]) for k in range(3)), (luma(src), luma(out))):
            hit = (y > top) & (y > x)
            if hit.any():
                want = np.maximum(top + soft * (1.0 - np.exp((top - y[hit]) / soft)), x[hit])
                scale[hit] = np.minimum(scale[hit], want / y[hit])
        held = out * scale[..., None]
        return np.where(out > src, np.maximum(held, src), held).astype(np.float32)
    return par.rows(strip, source, edited)


def hold_low(source, edited, line, margin, reach, past):
    """What the edit pushed toward black is lifted by up to `line` + `margin`, fading out at `reach`, and
    never to more than `past` over its source (F145). Never lowers a value."""
    def strip(src, out):
        lift = (line + margin) * np.square(np.clip(1.0 - out / reach, 0.0, 1.0))
        most = src + past * np.clip(src / line, 0.0, 1.0)
        return np.maximum(out, np.minimum(out + lift, most)).astype(np.float32)
    return par.rows(strip, source, edited)
```

### `pipeline.py`

Beside `_pull_back`:

```python
def _repair_faults(source, output, limits, t, bw=False):
    """F145: bring the places that fail the pixel check back inside it, and nothing else."""
    first = quality.placed_faults(source, output, limits)
    audit = {"failures": first, "left": first, "share": 0.0, "patches": 0}
    if not first:
        return output, audit
    base = np.repeat(luma(source)[..., None], 3, axis=-1) if bw else source
    high, low = (any(n.endswith(f"_{end}_clipping") for n in first) for end in ("high", "low"))
    texture = "encoded_highlight_texture_loss"

    def hold(picture):
        if high:
            picture = gates.hold_high(base, picture, limits["highlight_level"], t["margin"] / 255, t["soft"] / 255)
        if low:
            picture = gates.hold_low(base, picture, limits["shadow_level"], t["margin_low"] / 255,
                                     t["dark_to"] / 255, t["past_source"] / 255)
        return picture

    repaired, share = hold(output), 0.0
    patches = quality.lost_texture(source, repaired, limits, t["texture_aim"]) if high or texture in first else []
    if patches:
        area = gates.patch_area(source.shape[:2], patches, int(limits["artifact_patch_size"]))
        aim = {**limits, "texture_min_retention": t["texture_aim"]}
        for share in (t["share"], t["share_most"]):
            repaired = hold(gates.blend_back(output, base, area, share, t["bright_from"], t["bright_full"]))
            if texture not in quality.placed_faults(source, repaired, aim):
                break
    left = quality.placed_faults(source, repaired, limits)
    if not set(left) < set(first):
        return output, audit
    audit.update(left=left, share=round(float(share), 2), patches=len(patches))
    return repaired, audit
```

`Pipeline` gets `repair_cfg: dict | None = None`, set in `build` as `backdrop_cfg` is:
`rules_mod.block(rules, "fault_repair", _REPAIR_DEFAULTS, _REPAIR_RANGES) if cfg.fault_repair else None`.

In `process_one`, just before the F132 block. Move F132's `hand = bool(...)` line up, unchanged, so both use it:

```python
        repair_audit = None
        evened = bool(backdrop_report and backdrop_report["applied"])
        if self.repair_cfg is not None and do_apply and out_rgb is not None and not auto_active \
                and not hand and not evened and out_rgb.shape == decoded.rgb.shape:
            repair_started = time.perf_counter()
            out_rgb, repair_audit = _repair_faults(decoded.rgb, out_rgb, self.style_safety, self.repair_cfg, bw_full)
            stage_timings["fault_repair"] = (time.perf_counter() - repair_started) * 1000
            fixed = [n for n in repair_audit["failures"] if n not in repair_audit["left"]]
            if fixed:
                notes_extra.append(f"fault repair: {', '.join(fixed)} repaired where it failed; the rest keeps its edit")
            elif repair_audit["failures"]:
                notes_extra.append(f"fault repair: the photo fails {', '.join(repair_audit['failures'])}; "
                                   "no repair cleared it, exported as edited")
```

`result.audit["fault_repair"] = repair_audit` beside `audit["fault_check"]`, only when it is not `None`.

### Config

`[run] fault_repair = false` (`--fault-repair`), wired as `fault_check` is: `contract.py`, `cli.py`,
`defaults.toml`, `settings.toml` (label "Repair faults where they are", group `quality`, help "When the edit
clips or flattens part of a photo, repairs only that part. Photos with your own edits are left alone.") and
the settings snapshot. The values, in `rules.toml`:

```toml
# Repair where it fails (F145, run setting `fault_repair`). Levels are of 255.
[fault_repair]
texture_aim = 0.20   # a patch that keeps less of its highlight texture is repaired until it keeps this (the check fails under 0.10)
share       = 0.20   # of the original that comes back into the bright tones of such a patch
share_most  = 0.30   # and this much where that is not enough: from 0.4 on, tones the edit lifted far can turn over
bright_from = 0.75   # the bright tones: none of it under this brightness of the brightest channel
bright_full = 0.90   # all of it from here
margin      = 4      # the ceiling lies this many levels under the check's line, for what the encoder adds
soft        = 3      # and is eased in over this many levels below it
margin_low  = 3      # the floor lies this many levels over the check's dark line
dark_to     = 32     # the lift near black fades out at this level
past_source = 2      # it goes at most this many levels over the original
```

Ranges: `texture_aim`, `bright_from`, `bright_full` 0 to 1; `share` and `share_most` 0 to 0.4; `margin` 0 to 16; `soft`
0.5 to 32; `margin_low` 0 to 6; `dark_to` 24 to 96; `past_source` 0 to 8. The defaults in Python are the same values
written as decimals (`4.0`), because `rules_mod.block` takes only whole numbers for a key whose default is an int.
`quality.toml` is not touched: no threshold moves.

## With the RAW lift (F146, `raw_mode = "preview_ev_headroom"`)

**Not measured.** If the owner votes for the lift (O25), this matters: the safety check then pulls back 28 of
110 RAW files instead of 12 (F146, stub), 26 of them to 75 % of their edit.

What the code would do, from reading it:

- The repair works against `decoded`, which is the **lifted** picture. It cannot pull a photo back toward the
  dark unlifted one, which was what made F132 "too dark" on RAW files.
- The safety check (`render_safe`) always judges against the unlifted decode, and blends toward it. So the
  repair can clear faults that the curve and contrast add, and not those the lift itself adds.
- How many of the 28 it would save is unknown. F146's gate file keeps the factor, not the check that failed.

Ticket 01 counts it. If the lift becomes the default first, ticket 01's sheets are made with the lift on.

## Cost

Measured on 22-megapixel RAW files, 2 threads, a shared and busy machine:

| | Seconds |
|---|---|
| A photo that passes: the clipping counts and 16 patches | about 0.45 (F132's check: 3.4 to 5.2) |
| A photo that is repaired, the whole repair, in CPU seconds over the 29 photos | median 4.4, most 9.8 |
| The render itself | 19 to 24 |

## Files

`src/autoedit/quality.py` (two functions added), `edit/gates.py` (four added), `pipeline.py`, `contract.py`, `cli.py`,
`configs/rules.toml`, `configs/defaults.toml`, `configs/settings.toml`, `tests/test_fault_repair.py` (new),
`tests/test_cli.py`, `tests/snapshots/settings_schema.json`, `CHANGELOG.md`. The first three are protected areas
(rule 10 of the programme): a Checker reviews the diff.

Not touched: `edit/ops.py`, `edit/banding.py`, `configs/quality.toml`, `assess_pixels`, `_pull_back`,
`_retry_auto_faults`, `quality_runner.py`, `scripts/`.

## Tests (`tests/test_fault_repair.py`)

1. `placed_faults` equals the same five names of `assess_pixels(source, output, None, limits)["failures"]` on
   six made-up pictures: clean, each clipping end, lost texture, two faults together, black and white.
2. Nothing fails: `_repair_faults` returns the **same array object** and `failures == []`.
3. `hold_high`: no raised channel over the ceiling or under its source; monotone; unchanged under `top`;
   continuous across the line.
4. `hold_low`: never lowers a value; never over source + `past`; a black source stays black; over a bright source
   the slope is at least 0.45.
5. `blend_back` with `area` 0 or `share` 0 returns its input's values. At `share_most`, a grey ramp lifted by a
   factor of 1.4 and then held stays in order.
6. A bright textured patch beside a dark half: the real check fails, then passes, and pixels more than one
   patch away from the fault are bit for bit those of the edit.
7. A repair that clears nothing is thrown away: the edit's own array comes back.
8. Off: `_repair_faults` patched to raise, `process_one` gives the same picture, and no `fault_repair` in the
   audit or the timings.
9. Not called for Auto, for a photo with own edits (as F132's test 7), or after an evened backdrop.
10. With `fault_check` on as well, F132 judges the repaired picture.
11. A black and white photo stays neutral. 12. The flag, the config key, and a value out of range is a `ValueError`.

## Tasks, in order

| Ticket | What | Who | Proving command |
|---|---|---|---|
| [01](F145-tickets/01-look-before-building.md) | The code above in a private copy; its numbers; the blind sheets. **Go or no-go** | Builder (Sonnet, high), the session, Checkers (Opus, high) | `out-engine/tree/f145/scripts/tone_report.py` and the sheets' verdicts |
| [02](F145-tickets/02-build-fault-repair.md) | Build it in `src/`, with tests | Builder (Sonnet, high) | `PYTHONPATH=src python3 -m pytest tests/test_fault_repair.py tests/test_fault_check.py tests/test_gates.py tests/test_quality_pixels.py tests/test_cli.py tests/test_settings_schema.py -q` |
| [03](F145-tickets/03-check-fault-repair.md) | Review the diff; replay on real folders | Checker (Opus, high) | `autoedit run <set> <out> --backend stub --fault-repair` |
| [04](F145-tickets/04-numbers-and-sheets.md) | Every set, the attribution again, the gate, seconds, the final sheets and gallery | The session, Checkers (Opus, high) | `scripts/engine_report.py attribute`, `scripts/tone_report.py` |
| [05](F145-tickets/05-owner-vote.md) | The vote | The owner | – |

## Acceptance

**By eye, and this decides.** Two sheets, in ticket 01 and again in ticket 04: the repair against today's export,
and against F132's pulled-back export.

- 24 development photos the repair changes, as whole frames with one 100 % crop at the largest change. At least
  8 of them have large white areas (tones over 0.75 fall by 4 levels or more), because the doubt is there.
- Rule 8 of the programme leaves out pairs that differ by under 2 levels. These frames change by about 0.5, so here
  the rule reads the crop: it must differ by 2 levels or more. Pairs left out are counted.
- **Each sheet is judged twice:** once as drawn, once with every pair swapped
  (`out-engine/drivers/mirror_sheet.py`), by two Checkers told nothing. Votes are split by side with
  `out-engine/drivers/sidebias.py`, because judges favour side A on pairs that look alike (F146).
- Against today: at least as many wins as losses **on each side**, and no photo lost with both judges for "too
  dark", "greyer", "flatter" or "washed out".
- Against F132: more wins than losses on each side.

**By number**, with the setting on (ticket 04):

| | Today (measured) | Must read | Basis |
|---|---|---|---|
| Photos blamed on `op:exposure` that still fail, stub and SAM 3 sets | 175 | at most 87 | F134's rule, half. On the sample 13 of 21 cleared (estimate at the check's own limits) |
| Photos blamed on `op:blacks` | 76 | reported, no bar | On the sample 4 of 10; in 29 of 69 dark-end failures the original fails too |
| Failing exports: stub dolomites-jpeg / dolomites-raw / events | 31 / 21 / 38 | fewer, set by set | F132 read 18 / 15 / 14 |
| Failing exports: SAM 3 events / swiss / dolomites-raw / night | 43 / 23 / 17 / 7 | fewer on the first three | F132 read 13 / 13 / 10 / 7 |
| A fault the export did not have, all checks | – | 0 | 0 of 29 on the five checks |
| `tone_report.py curated-dolomites-summer-2026/selected_raw --render --fail-on-regression`, off and on | 0 and 0 | 0 and 0 | Not run for the repair |
| Seconds per photo | – | median at most +1; no photo above +15 | 0.45 and 9.8 measured |
| The pins with the setting off | – | 0 changed | – |

## Risks and known limits

- **The main one:** in large white areas the repair may read as "greyer". Nothing here rules it out.
- With 30 % of the original the bright tones keep their order up to a lift of about 70 levels. At 86 they turn
  over by 0.7 levels (grey ramp).
- Faint texture of one or two levels does not survive the encoder: on 7 of 9 texture-only failures even the
  original keeps only 0.46 to 0.68 of it. Those exports stay failing, and nobody can see why.
- A photo whose render passes and whose export fails is not repaired (D2).
- Night exports mostly stay failing at the dark end (3 of 4).
- A look that crushes or clips on purpose is repaired too. Ticket 03 looks at the strongest one.
- The app's preview is judged at its own size, so a preview may differ from the export.
- The repair ends when the user makes an edit of their own, so a highlight can change at the first slider move.

## Decisions for the owner

| | Decision | Recommended | If not |
|---|---|---|---|
| D1 | Should F145 go on? On photos with large white areas the repair lowers the bright tones by 6 to 11 levels, as much as the knee you voted off or more. No other version that looked natural did clearly better. | Yes, as far as ticket 01: the blind sheets, from a private copy, with nothing in the product. If they fail, F145 closes without a build. | Close F145 now. |
| D2 | Should photos be repaired whose render passes the check and whose export fails only because of JPEG encoding? | No. Then a photo that passes is never changed. It leaves about 7 of 32 failing exports as they are. | Start the repair inside the limits. It would also change photos that pass today: on the JPEG set up to 26 of 79. |
| D3 | May the repair leave deep shadows up to 2 levels of 255 brighter than the original? | Yes. On RAW files the encoder pushes the original itself over the limit (13 of 16), so matching the original is not enough. | `past_source = 0`. More RAW exports stay failing. |

The vote on the default, and whether F132's `fault_check` is then still needed, come with ticket 05.

## Decisions taken without the owner

| Decision | Why | Undo |
|---|---|---|
| Blend toward the original, not toward a render with less lift | No second render | Approach U, a spec of its own |
| The full-size picture, not the analysis size | The small one misses most failures | – |
| The user's own edits are never repaired | F132's rule | Drop `hand` from the condition |
| On these sheets, rule 8 (pairs under 2 levels apart are left out) reads the crop and not the frame | The frames differ by about 0.5 levels, so no pair would be left | Read the frame; then there is no sheet |
| The blind sheet comes before the build | The open question is how it looks, and a private copy answers it | Start at ticket 02 |
