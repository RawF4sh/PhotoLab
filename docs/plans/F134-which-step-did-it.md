# F134 sub-spec. Which step did it

Status: written 2026-12-14 by ticket 18 of [F131](F131-engine-programme.md), sub-feature F134. Ticket
19 builds `engine_report.py attribute` from it, ticket 20 runs it on every set, ticket 21 reads the
table. Size M. Nothing in `src/` changes: no hook, no new check, no threshold. `quality.py`,
`quality.toml` and `edit/ops.py` are read, never written.

## Goal

For a photo whose export fails a pixel check, name the step of the edit without which the check
passes. The tool renders the photo again through `Pipeline.process_one` with one step taken out,
judges each render with the judge that failed it, and counts, per set, check against step.

Where ticket 18's six points are settled:

| Point of ticket 18 | Where | The number |
|---|---|---|
| 1. What a step is | Section 1 | 8 kinds of step and 6 groups; 17 to 19 first-level steps on the pictures tried |
| 2. The method | Section 2 | one step out at a time; about 3 s a step on the analysis picture, about 30 s at full size |
| 3. At which size | Section 3 | every verdict at full size; the analysis picture only picks what to try there (3 of 8 picks held on the texture photo) |
| 4. Equal to the pipeline | Section 4 | no hook; the base render against the export: maximum difference 0 on the made-up frame and on both RAW photos |
| 5. The made-up frame | "Tests", test 1 | one fault, one cause: `op:exposure` named, 16 other steps and the look and the export not |
| 6. The table | Section 7 | check against step in counts of photos, with the columns "none alone" and "not the edit" |

## What ran before this spec

All of it in `.tmp/` (deleted after), from the checkout of this date, under `.venv/bin/python` with
`AUTOEDIT_PROFILE=` (empty). Section 9 says which parts of its reference code ran. Ticket 18
asked for a prototype on twenty failing photos; this ticket's brief allowed two, so the twenty and
the look at each photo move to ticket 20, whose Checker looks at full-size crops of the blamed step
taken out (eight of ten agreeing, or the method comes back here).

**Made-up frames** (96 × 128, the stub, `control_locks = {"exposure": 2.0}`; "Tests", test 1). The
bright frame's export fails `introduced_luma_high_clipping` and `introduced_rgb_high_clipping`, each
at 79 times its budget. Seventeen first-level steps were tried (twelve global keys, two regions,
three composition moves), then the look and the export: only `op:exposure` clears either check, on
the analysis picture, and the full-size render confirms it. The dark frame's export passes and gets
no row. The base render, written as `emit` writes it, against the export of `autoedit run`: maximum
difference 0.

**Two RAW photos of the stub baseline** (`out-engine/baseline/stub/dolomites-raw`, made from
`out-engine/tree/base`; tried from today's checkout). Two baseline runs shared the machine, so the
seconds are high, by about half going by the run logs.

| | Photo A (`introduced_rgb_low_clipping`) | Photo B (`encoded_highlight_texture_loss`) |
|---|---|---|
| Base render at full size against the export | maximum difference 0 | maximum difference 0 |
| The check on the analysis picture | reproduced (15.8 times the budget; 17.2 at full size) | reproduced (badness 1.50 at full size) |
| First-level steps | 18 | 17 |
| One step out, analysis picture | no single step clears it. The palette brings it from 15.8 to 1.34 times the budget, the colour group to 1.19; only `group:all` clears it | `op:exposure` clears it (badness 0.09, and the frame then clips at the bottom), `op:whites` (0.89), `region:skin` (0.69), `bias:exposure`, `op:shadows`, three of the skin's keys; 8 picks |
| One step out, full size | the 2 picks: the palette leaves 1.27 times the budget, `group:all` clears it | of the 8 picks, `op:exposure` (0.09), `bias:exposure` (0.83) and `op:whites` (0.94) clear it; `region:skin` does not (with every region out it still fails, badness 1.98) |
| Blame | none alone; nearest the palette | `op:exposure` |
| The chain (`on_step`, `on_stage`), analysis picture | the check first fails `after_palette`, so the chain names the palette; it cannot say that the palette alone does not clear it | `encoded_highlight_texture_loss` first fails after the `exposure` step, so the chain also names exposure; but `introduced_rgb_low_clipping` fails from `after_regions` to `after_palette` and is gone after the oversaturation gate: five intermediate verdicts the export does not have |
| Seconds | export judged 6.9, base at full size 36.6, attribution 130 (24 renders on the analysis picture, 2 at full size) | export judged 10.6, base at full size 26.7, attribution 254 (20 renders on the analysis picture, 8 at full size) |

Per render, over both photos: at full size 17 to 26 s, then 2.6 to 4.2 s to encode and 4.0 to 4.5 s
to judge; on the analysis picture 2.1 to 4.3 s with its judge, 3.1 s in the median. The chain: 9.5
to 11.2 s for its 13 judged pictures.

What the trial changed in the design: photo B's texture check was cleared by `region:skin` on the
analysis picture and not at full size, so no verdict is taken from the analysis picture (section
3); photo A has no single cause, so every row keeps its nearest step (section 7).

## Decisions

### For the owner

None. The tool reports; it decides nothing about a photo, a default or a threshold.

### Taken without the owner

| Decision | Chosen | Reverse it by |
|---|---|---|
| The method | One step out at a time (section 2); the chain is not built | Ticket 20's Checker disagrees on three or more of ten: the method comes back to ticket 18, with the chain as the other candidate |
| The size | Verdicts at full size; the analysis picture picks the steps (section 3) | `--size full`: every step tried at full size |
| No hook in `src/` | The tool stands in for `autoedit.pipeline.apply_image` during its renders and hands `process_one` the private `_retry_inputs`, so decode, masks and decision are made once per photo and size (section 4) | A one-line hook in `pipeline.py` when a change to it breaks test 1 |
| One blame per check | Of the steps that clear it, the one that leaves it furthest inside its limit; every clearing step is listed beside it, with the checks its removal makes fail | Count `cleared_by` in place of `blame` |
| Steps not covered | `lut`, `grain`, `hot_pixels`, `sky_gradient`, a reference match, a backdrop, hide on request: made outside `apply_image`, all off by default. A photo with one is attributed with the rest and lists it in `uncovered` | A kind of step of its own, when a set has them on |
| The judge of a Simple run | `tone_report.py --out`'s, unchanged (section 6) | – |

## Design

### 1. What a step is

A step is a part of the edit the tool can take out alone.

| Kind | Name | Taken out by | Made in |
|---|---|---|---|
| A global setting with an amount | `op:<key>`, one per key of the global settings whose value is not 0, less the four of "Steps not covered" | the key left out of `global_settings` in every `apply_image` call of the render | the decider, the look, Auto's fit, an instruction, the folder's bias, a lock |
| A region's settings | `region:<target>` | the region's entry left out of `regions` | `masks` of the sidecar |
| One setting of a region | `region:<target>:<key>` | the key left out of that entry's settings (of every cell, for cells) | tried for a region whose removal clears a check |
| A composition move | `move:<target>` | the entry left out of `compositional` | `composition` of the sidecar: vignettes, the sky gradient, Auto's shaped light, a placed layer |
| The palette grade | `palette` | `palette=None` | the palette picker |
| The look's own share | `look` | the decider sees the look with its multipliers 1 and its additions 0 (`_NoLook`); tried when the look has any | `looks.shape` in the rules decider |
| The folder's bias | `bias:exposure`, `bias:wb` | `exposure_bias=0.0`, `wb_bias=(0.0, 0.0)` to `process_one`; tried when the sidecar's is not 0 | `batch.py`, for consistency |
| The export | `export` | the render judged as it leaves `process_one`, before geometry, resize, grain, watermark and encoding | `emit.write_image` |

Sharpening is `op:sharpen`. The highlight knee is `op:highlight_rolloff`, and its detail-keeping
part `op:highlight_detail`. A region's or a move's target is found by its settings: the entry's
settings equal the `ops` of an item of the sidecar's `masks` or `composition`. Two items with equal
settings give one name joined by `+`; an entry with no match is named by its index.

**Groups**, tried only for a check no single step clears:

| Group | Taken out |
|---|---|
| `group:regions` | every region entry |
| `group:moves` | every composition move |
| `group:tone` | the global keys `exposure`, `highlight_rolloff`, `highlight_detail`, `shadows_ev`, `burn_ev`, `highlights`, `shadows`, `whites`, `blacks`, `contrast`, `curve`, `black_point`, `white_point` |
| `group:colour` | the global keys of `ops._COLOUR_KEYS` with `temp` and `tint`, and the palette |
| `group:detail` | the global keys `dehaze`, `clarity`, `denoise`, `denoise_stars`, `sharpen`, `sharpen_stars` |
| `group:all` | all of the above: `apply_image` gets no region, no move, no global setting and no palette, so only its gates act |

A check that only a group clears is **"none alone"**. A check that `group:all` does not clear is
**"not the edit"**: it fails on the source as the pipeline decodes and gates it, so the cause is the
decode, a gate, or the judge's own decode of the source.

### 2. The method: one step out at a time

Two methods were weighed, as ticket 18 asked.

**One step out at a time** (chosen). Per step one render through `process_one`, judged by the same
judge on the finished picture: after the regions, the moves, the global pass, the palette, the
highlight hold, the oversaturation gate, the banding gate's second render if it runs, and the
encoding. Its unit is one key, one region, one move. It names what the edit would have been without
the step, which is the question a fix asks.

**The first step after which the check fails** (not built). `on_step` hands out the picture after
each step of `ops.STEPS` in the global pass, and `on_stage` the pictures `after_regions`,
`after_composition`, `after_palette` and `after_chroma_guard`, so one render gives the chain.
Against it:

- It judges pictures the export never was: before the palette, the highlight hold, the
  oversaturation gate and the encoding. On photo B it saw a clipping check fail in five pictures in
  a row that the export passes.
- Its unit is a step of `ops.STEPS`, which bundles keys: `highlights`, `shadows`, `whites` and
  `blacks` are one step; `temp`, `tint`, `exposure` and the highlight knee another.
- It names where a check first crosses its limit. That depends on the order, and says nothing of
  whether the step alone is enough: on photo A it names the palette, which alone does not clear it.
- The regions are one picture and the moves another: it cannot split them.

On the two photos both methods pointed at the same step: the palette on photo A, exposure on photo B. The removal also
said the palette is not enough alone, and kept the key apart from its bundle.

**Order.** The first-level steps in this order: `op:` keys sorted by name, regions in the order of
`apply_image`'s entries, moves likewise, `palette`, `bias:exposure`, `bias:wb`, `look`, `export`.
After a region that clears a check: its keys one at a time. Then, for a check no single step
clears, the six groups.

**A step clears a check** when the check is not among the failures of the render without it. **The
blame** for a check is, of the steps that clear it, the one with the lowest `badness` (section 9)
after its removal; on a tie the finer name wins (`region:sky:exposure` before `region:sky`), then
the earlier step. **The nearest** is the step whose removal leaves the lowest `badness`, cleared or
not; it is kept for every check, so a check with no single cause still points somewhere.

### 3. At which size

The export was judged at full size: clipping on every pixel, the global measures on a sample of at
most 1,024 pixels, the texture on native patches of 128 pixels. A render on the analysis picture
(1,536 pixels, as `replay`) costs about a tenth, but it moves the clipping fractions and the texture
patches. On photo B, `region:skin` cleared the texture check on the analysis picture and not at full
size. So:

1. The export, judged at full size, gives the photo's failing checks.
2. **Scout.** The photo is rendered on the analysis picture, as `replay` does (`image=` the decoded
   photo downscaled to `analysis_long_edge`), judged against the source decoded with
   `raw_mode = "none"` and downscaled the same way. For each check that render reproduces, every
   step is tried there. The picks of a check: the steps that clear it there; if none, its nearest
   step and the groups that clear it.
3. **Confirm.** Every pick is tried once at full size (`image=None`, as `autoedit run`). A check
   that a pick clears there is attributed from those full-size verdicts (`size: "confirmed"`).
4. **Sweep.** A check the analysis picture does not reproduce (`size: "full_size_only"`, counted by
   check in the summary), and one no pick clears at full size (`size: "full"`), get every step at
   full size, with region keys and groups as on the analysis picture.

Every `blame`, `cleared_by` and `groups` is therefore a full-size verdict. `--size full` skips the
scout and sweeps every check at full size.

### 4. Equal to the pipeline, without a hook

`pipeline.py` imports `apply_image` into its module (`from .edit import apply_image`) and looks the
name up at each call. The tool sets `autoedit.pipeline.apply_image` to a `_Remover` for its renders
and puts the original back after (`try`/`finally` around the whole command). The `_Remover` passes
every call to the original, less the step it is told to take out; with no step it passes the call
unchanged. The render with nothing taken out is therefore the pipeline's own. Every call is seen:
the first render, the banding gate's second, the manual-mask render, each attempt of Auto's retry.

Two guards:

- **Each photo's base render is compared with its export.** The full-size render with nothing taken
  out, written by `emit.write_image` with the arguments `emit.write_outputs` uses, read back, against
  the export read back: `export_max_diff`, in levels of 255. A photo whose difference is not 0 is
  not attributed (`not_reproduced`): the tool's configuration or tree is not the run's.
- **A render that does not call the stand-in raises** `RuntimeError("the pipeline no longer calls
  apply_image through autoedit.pipeline")`, and the photo goes to `errors`.

Decode, segmentation and decision are made once per photo and size: the tool hands `process_one` the
dictionary its Auto retry uses (`_retry_inputs`, keys `images`, `raw`, `decision`), one per size.
The `look` step gets a dictionary without `decision`, so the decider runs again. For the masks, the
tool calls `pipe.use_mask_cache(RUN)`, so SAM 3 reads the run's own masks (the stub keeps none).

### 5. Seconds

From the trial, on a machine shared with two other renders: about 3 s per step on the analysis
picture and about 30 s per step at full size (render, encoding and judge). Photo B took 4.9 min: the
export judged (11 s), the base at full size (27 s), 20 steps scouted and 8 confirmed (254 s). A sweep
of its 20 steps at full size would have taken about 10 min. Photo A took 2.9 min. For ticket 20: the 52
failing exports of the two stub Dolomites sets at about 4 min each are about 3.5 h of one process;
the SAM 3 sets as many again, their masks read from the cache. The summary records the seconds per
row, so ticket 20 can choose `--limit` per set from the first one.

### 6. Which photos, and the two judges

The source of a photo is `run.json`'s `input_dir` joined with the sidecar's `image`; the export is
the sidecar's `audit.output` beside it. A source whose SHA-256 is not the sidecar's
`audit.source_sha256` goes to `errors`. `--photo NAME` (repeatable, the sidecar's `image`) keeps
those photos only; `--limit N` stops after N rows (passing photos do not count).

**The export judge** (every run), as `tone_report.py --out`: `assess_pixels(source, export, masks,
thresholds)` with the source decoded at `raw_mode = "none"`, the masks of the sidecar's
`audit.masks_path` when it names one (refused when its SHA-256 is not `audit.masks_sha256`; a run
folder of `autoedit run` names none, so `{}`), and `thresholds = style_thresholds(audit, None,
style)`. A photo whose export passes is counted and gets no row. A failing check without a
`badness` (`invalid_*`, `*_out_of_range`) is listed under `not_an_edit_check` and not attributed.
Under an Auto run, `process_one` replaces the dictionary of section 4 with its own, so these renders
decode again each time: slower, still exact.

**The Auto judge** (not with `--only-failing`; only an Auto run's sidecars have
`safety_attempts`). A photo whose sidecar has `audit.auto.safety_attempts` gets a second row: the
first attempt's failures, `safety_attempts[0]["failures"]`, judged as Auto's fault check judges
them. Its renders go through `type(pipe).process_one.__wrapped__`, past the retry:

1. The first render at a size is the Simple anchor, nothing taken out: `auto_strength=0.0`. It puts
   `cache["simple"]`.
2. Every render after it, the base included, is the first attempt as the retry makes it:
   `auto_strength=None`. Its failures are `quality.added_faults(*cache["check"], cache["simple"])[0]`;
   its measures, for `badness`, `quality.assess_pixels(*cache["check"])`, with the limits
   `cache["check"][3]`.
3. The `look` step's dictionary carries `images`, `raw` and `simple`.
4. No `export` step: the fault check reads the render before `emit`. The sidecar's
   `audit.auto.shoot`, when there is one, is passed as `auto_shoot`.

Sizes as section 3. The fault check reads the picture at the analysis size either way: after a
full-size render it reads that render downscaled, as the run did.

`--only-failing` drops the Auto judge. Under Simple there is nothing to drop.

### 7. The output

`OUT.json`, written with `_write_json` (so it starts with the tree and versions). The shape; the
numbers are made up:

```json
{
 "run": "<RUN as given>", "size": "auto",
 "summary": {
  "photos": 110, "passed": 89, "rows": 21, "not_reproduced": 0, "errors": [],
  "table": {"introduced_rgb_low_clipping": {"op:blacks": 11, "palette": 2, "none alone": 2, "not the edit": 1}},
  "table_auto": {},
  "nearest_when_none_alone": {"introduced_rgb_low_clipping": {"palette": 2}},
  "full_size_only": {"encoded_highlight_texture_loss": 1},
  "not_an_edit_check": {},
  "seconds": {"median_per_row": 240.0, "total": 5040.0}
 },
 "rows": [
  {"photo": "<image>", "judge": "export", "export_max_diff": 0.0, "uncovered": [],
   "steps_tried": ["op:blacks", "...", "export", "op:exposure"],
   "checks": {
    "encoded_highlight_texture_loss": {
     "size": "confirmed", "base": 1.50, "where": [0.41, 0.27],
     "blame": "op:exposure",
     "cleared_by": [["op:exposure", 0.09, ["introduced_rgb_low_clipping"]], ["op:whites", 0.94, []]],
     "nearest": ["op:exposure", 0.09], "groups": [], "scout": ["op:exposure", "op:whites", "region:skin"]}},
   "seconds": 291.3}
 ]
}
```

- `table[check][step]` counts the rows whose `blame` for that check is that step. A row whose check
  no single step clears counts under `"none alone"` when a group clears it, else under `"not the
  edit"`. One `OUT.json` per run folder, so one table per set and finder. Rows of the Auto judge
  count in `table_auto`, of the same shape.
- `nearest_when_none_alone[check][step]` counts, for the rows under "none alone", their nearest
  step: where to look when no single step is the cause.
- `base`, the second item of each `cleared_by` entry and of `nearest` are `badness` values: above 1
  the check fails, at 1 it is on its limit. The third item of a `cleared_by` entry lists the checks
  the base passes and the render without the step fails: taking exposure out clears the texture of
  photo B and clips its shadows.
- `groups`: the groups that clear a check no single step clears. `scout`: the picks of section 3,
  absent for a check that did not go through the scout.
- `where`: the place the check names, as shares of the frame (x, y), from the full-size base render:
  the centre of the 64-pixel block with the most newly clipped pixels for a clipping check, the
  centre of the patch with the lowest retention for the texture check, `null` for a check of the
  whole frame. Ticket 20 cuts its crops there.
- `steps_tried`: in order, the scout's steps, then the full-size ones.

The script prints, per table, one line per check and step with its count, most first, then
`attributed R rows of P photos; Q passed; N not reproduced; E errors`.

`--write DIR` also writes, per row, the full-size export with each check's blame taken out, encoded
as the export: `DIR/<stem>.without-<blame>.jpg`, with `:` and `+` in the name made `-`, one file
per distinct blame. These are ticket 20's third crop. (For an Auto row: the first attempt with the
blame taken out, encoded as the export.)

### 8. The command

```
engine_report.py attribute RUN OUT.json [--set KEY=VALUE]... [--backend B] [--configs-dir D]
                 [--only-failing] [--limit N] [--photo NAME]... [--size auto|full] [--write DIR]
```

The run configuration is built as `replay` builds it (`_config(args, None)`), so an Auto run is
attributed with `--set style=auto` and the run's other flags; section 4's comparison says when they
do not match. The exit code is 0 when the run folder was read, with errors or without; 2 when RUN
has no `run.json`.

### 9. Reference code

`_Remover`, `badness`, `_Photo`, `_sweep` and `_attribute` ran as written here on the made-up frames,
and in an earlier cut (the same flow, before `_call` and `keep` were split out) on the two photos.
`_AutoPhoto` has not run: ticket 19's last proving command is its first run. The Builder puts it into
`engine_report.py` under
a heading `# ── attribute ──`, after `replay`, keeps the names, and writes `cmd_attribute` and the
three small helpers at the end of the section around it. `autoedit` imports stay inside functions,
as elsewhere in the script.

```python
_TONE = frozenset({"exposure", "highlight_rolloff", "highlight_detail", "shadows_ev", "burn_ev",
                   "highlights", "shadows", "whites", "blacks", "contrast", "curve", "black_point",
                   "white_point"})
_DETAIL = frozenset({"dehaze", "clarity", "denoise", "denoise_stars", "sharpen", "sharpen_stars"})
_NOT_HERE = frozenset({"lut", "grain", "hot_pixels", "sky_gradient"})   # made outside apply_image
_GROUPS = ("regions", "moves", "tone", "colour", "detail", "all")
_LOOK_NEUTRAL = dict(contrast_mul=1.0, vibrance_add=0.0, saturation_add=0.0, clarity_mul=1.0,
                     dehaze_mul=1.0, exposure_mul=1.0, curve_mul=1.0, curve_add=0.0,
                     grade_shadows_temp=0.0, grade_shadows_tint=0.0, grade_highlights_temp=0.0,
                     grade_highlights_tint=0.0, dehaze_add=0.0)


def _colour_keys():
    from autoedit.edit import ops
    return frozenset(ops._COLOUR_KEYS | {"temp", "tint"})


class _Remover:
    """Stands in for `autoedit.pipeline.apply_image`: the same call, less one step.
    With `step` None the call passes unchanged."""

    def __init__(self, real):
        self.real, self.step, self.calls, self.last = real, None, 0, None

    def __call__(self, full_rgb, regions, global_settings, compositional=None, palette=None, **kw):
        regions, comp, gs = list(regions), list(compositional or []), dict(global_settings)
        self.calls += 1
        self.last = (regions, dict(gs), comp, palette)     # what the pipeline asked for
        kind, arg = self.step or (None, None)
        if kind == "op":
            gs.pop(arg, None)
        elif kind == "region":
            regions = [e for i, e in enumerate(regions) if i != arg]
        elif kind == "region_op":
            i, key = arg
            regions = [_strip(e, key) if j == i else e for j, e in enumerate(regions)]
        elif kind == "move":
            comp = [e for i, e in enumerate(comp) if i != arg]
        elif kind == "palette":
            palette = None
        elif kind == "group":
            if arg in ("regions", "all"):
                regions = []
            if arg in ("moves", "all"):
                comp = []
            if arg in ("colour", "all"):
                palette = None
            drop = {"tone": _TONE, "colour": _colour_keys(), "detail": _DETAIL}.get(arg, ())
            gs = {} if arg == "all" else {k: v for k, v in gs.items() if k not in drop}
        return self.real(full_rgb, regions, gs, compositional=comp, palette=palette, **kw)


def _strip(entry, key):
    if isinstance(entry, list):                          # the cells of one region (F2)
        return [(a, {k: v for k, v in s.items() if k != key}) for a, s in entry]
    alpha, s = entry
    return alpha, {k: v for k, v in s.items() if k != key}


def _settings_of(entry):
    return [s for _a, s in entry] if isinstance(entry, list) else [entry[1]]


def _steps(asked, result):
    """[(name, step)] of the first level, from what the base render asked apply_image for."""
    regions, gs, comp, palette = asked
    out = [(f"op:{k}", ("op", k)) for k in sorted(gs) if gs[k] and k not in _NOT_HERE]
    for i, entry in enumerate(regions):
        if any(_settings_of(entry)):
            names = sorted({m.target for s in _settings_of(entry) for m in result.masks if m.ops == s})
            out.append((f"region:{'+'.join(names) or i}", ("region", i)))
    for i, (_alpha, s) in enumerate(comp):
        if s:
            names = sorted({m.target for m in result.composition if m.ops == s})
            out.append((f"move:{'+'.join(names) or i}", ("move", i)))
    if palette is not None and palette[0] is not None and palette[1] > 0:
        out.append(("palette", ("palette", None)))
    return out


def _region_ops(asked, i):
    keys = sorted({k for s in _settings_of(asked[0][i]) for k, v in s.items() if v})
    return [(key, ("region_op", (i, key))) for key in keys]


def badness(report, name, cfg):
    """How far a check is from passing, from `assess_pixels`'s report: above 1 it fails, at 1 it is
    on its limit. None when the report holds no measure for the check."""
    m = report["metrics"]
    if name.startswith("introduced_"):                   # introduced_{luma|rgb}_{high|low}_clipping
        _, kind, end, _ = name.split("_")
        budget = cfg["clip_budget"] if end == "high" else cfg["shadow_clip_budget"]
        return m["clipping"][f"new_{kind}_{end}"] / budget
    if "comparison" not in m:
        return None
    if name == "dark_made_darker":
        s, o = m["source"], m["output"]
        return max(((s[k] - o[k]) / cfg["dark_regress"] if s[k] < cfg["dark_source"] else 0.0)
                   for k in ("fg_p50", "band_bottom_p50"))
    if name == "excessive_color_increase":
        return max(m["saturation_delta"] / cfg["sat_delta"], m["chroma_delta"] / cfg["chroma_delta"])
    if name == "severe_new_banding":
        return m["banding_increase"] / cfg["banding_fail"]
    if name == "encoded_highlight_texture_loss":
        low = m["highlight_texture"]["minimum_retention"]
        return None if low is None else cfg["texture_min_retention"] / max(low, 1e-9)
    if name == "severe_region_boundary_artifact":
        v = m["boundary_curvature_p99"]
        return None if v is None else v / cfg["halo_delta"]
    if name == "sky_edge_halo":
        v = m["sky_edge_halo"]
        return None if v is None else v / cfg["ridge_delta"]
    kind, _, region = name.partition(":")
    if kind in ("blown_light_source", "dulled_light_source"):
        word = "newly_blown" if kind.startswith("blown") else "dulled"
        return m[f"{region}_{word}_fraction"] / cfg["light_clip_fraction"]
    if kind == "skin_colour_shift":
        return m[f"{region}_colour_shift"] / cfg["skin_colour_delta"]
    if name == "dulled_white":
        return m["dulled_white_fraction"] / cfg["dulled_white_share"]
    if name == "flat_area_made_uneven":
        return m["flat_runs_broken"] / cfg["flat_run_share"]
    return None                                          # invalid_*, *_out_of_range: not an edit's


class _NoLook:
    """The decider, with the look's share taken out: its multipliers 1, its additions 0."""

    def __init__(self, inner):
        self.inner, self.name = inner, inner.name

    def decide(self, ctx):
        import dataclasses
        look = ctx.looks.get(ctx.look)
        if look is not None:
            ctx.looks = {**ctx.looks, ctx.look: dataclasses.replace(look, **_LOOK_NEUTRAL)}
        return self.inner.decide(ctx)


class _Photo:
    """A photo of a run, rendered as `autoedit run` rendered it and judged as
    `tone_report.py --out` judged its export."""
    keep = ("images", "raw")            # what the `look` step's dictionary keeps
    has_export = True

    def __init__(self, pipe, rem, path, sidecar, export):
        from autoedit.imageio import downscale_long_edge, load_image
        from autoedit.quality import load_quality_config
        from autoedit.quality_runner import style_thresholds
        self.pipe, self.rem, self.path = pipe, rem, path
        self.kw = dict(exposure_bias=float(sidecar.get("exposure_bias", 0.0)),
                       batch_group=sidecar.get("batch_group", ""),
                       wb_bias=tuple(sidecar.get("wb_bias") or (0.0, 0.0)))
        audit = sidecar.get("audit") or {}
        self.thr = style_thresholds(audit, None, sidecar.get("style"))
        self.cfg = {**load_quality_config(), **self.thr}
        self.masks = _saved_masks(audit, os.path.dirname(export))
        full = load_image(path, decode={"raw_mode": "none"})
        self.source = {"full": full, "analysis": downscale_long_edge(full, pipe.cfg.analysis_long_edge)}
        self.export = load_image(export).rgb
        self.cache, self.bases, self.last_cache = {"full": {}, "analysis": {}}, {}, None

    def base(self, size):
        """(float pixels, result, judged pixels, report, what apply_image was asked for) of the
        render with nothing taken out; made once per size."""
        if size not in self.bases:
            out, result = self.render(size, encode=False)
            asked = self.rem.last
            rgb = self.encode(out, result) if self.has_export else out
            self.bases[size] = (out, result, rgb, self.judge(size, rgb), asked)
        return self.bases[size]

    def render(self, size, step=None, bias=None, look=False, encode=True):
        from autoedit.imageio import downscale_long_edge, load_image, raw_opts_from
        cache = self.cache[size]
        if look:
            cache = {k: cache[k] for k in self.keep if k in cache}
        image = None
        if size == "analysis" and "images" not in cache:
            image = downscale_long_edge(load_image(self.path, decode=raw_opts_from(self.pipe.cfg)),
                                        self.pipe.cfg.analysis_long_edge)
        inner, calls = self.pipe.decider, self.rem.calls
        if look:
            self.pipe.decider = _NoLook(inner)
        self.rem.step = step
        try:
            out, result = self._call(image, cache, {**self.kw, **(bias or {})})
        finally:
            self.rem.step, self.pipe.decider = None, inner
        if self.rem.calls == calls:
            raise RuntimeError("the pipeline no longer calls apply_image through autoedit.pipeline")
        self.last_cache = cache
        return (self.encode(out, result) if encode and self.has_export else out), result

    def _call(self, image, cache, kw):
        return self.pipe.process_one(self.path, image=image, _retry_inputs=cache, **kw)

    def encode(self, out, result):
        """The pixels `emit.write_outputs` would write, read back as the export judge reads them."""
        import tempfile
        from autoedit import emit, watermark
        from autoedit.imageio import load_image
        cfg = self.pipe.cfg
        with tempfile.TemporaryDirectory() as tmp:
            f = os.path.join(tmp, "x." + {"jpeg": "jpg", "tiff": "tif"}.get(cfg.out_format, cfg.out_format))
            emit.write_image(out, f, cfg.out_format, cfg.quality, source=self.path, metadata=cfg.metadata,
                             long_edge=cfg.out_long_edge, watermark=watermark.args(cfg),
                             **emit.finish_args(result, cfg))
            return load_image(f).rgb

    def judge(self, size, rgb):
        from autoedit.quality import assess_pixels
        return assess_pixels(self.source[size].rgb, rgb, masks=self.masks, thresholds=self.thr)


class _AutoPhoto(_Photo):
    """A photo Auto pulled back: its first attempt, judged as Auto's fault check judged it."""
    keep = ("images", "raw", "simple")
    has_export = False

    def __init__(self, pipe, rem, path, sidecar, export):
        super().__init__(pipe, rem, path, sidecar, export)
        shoot = ((sidecar.get("audit") or {}).get("auto") or {}).get("shoot")
        if shoot:
            self.kw["auto_shoot"] = shoot

    def _call(self, image, cache, kw):
        render = type(self.pipe).process_one.__wrapped__        # past the retry
        if "simple" not in cache:                                # the Simple anchor, nothing out
            step, self.rem.step = self.rem.step, None
            try:
                render(self.pipe, self.path, image=image, auto_strength=0.0, _retry_inputs=cache, **self.kw)
            finally:
                self.rem.step = step
        return render(self.pipe, self.path, image=image, auto_strength=None, _retry_inputs=cache, **kw)

    def judge(self, size, rgb):
        from autoedit import quality
        check = self.last_cache["check"]
        report = quality.assess_pixels(*check)
        self.cfg = {**quality.load_quality_config(), **check[3]}
        added = quality.added_faults(*check, self.last_cache.get("simple"), first=report)[0]
        return {"failures": added, "metrics": report["metrics"]}


def _blame(row):
    ranked = sorted(row["cleared_by"], key=lambda t: (t[1] is None, t[1] or 0.0, -t[0].count(":")))
    return ranked[0][0] if ranked else None


def _sweep(photo, size, checks, names=None):
    """Take steps out at one size, for the checks the base render at that size fails.
    names None: every first-level step, the keys of a region that clears a check, and the groups for
    a check no single step clears. names given: only the steps and groups named (the confirmation)."""
    out, result, _rgb, base, asked = photo.base(size)
    live = [c for c in checks if c in base["failures"]]
    rows = {c: {"base": badness(base, c, photo.cfg), "cleared_by": [], "nearest": None, "groups": []}
            for c in live}
    tried = []
    if not live:
        return rows, tried
    wanted = (lambda n: True) if names is None else (lambda n: n in names)

    def trial(name, rgb, group=False):
        tried.append(name)
        report = photo.judge(size, rgb)
        new = sorted(set(report["failures"]) - set(base["failures"]))
        cleared = []
        for c in live:
            row, gone = rows[c], c not in report["failures"]
            if group:
                if gone and not row["cleared_by"]:
                    row["groups"].append(name)
                continue
            b = badness(report, c, photo.cfg)
            if b is not None and (row["nearest"] is None or b < row["nearest"][1]):
                row["nearest"] = [name, b]
            if gone:
                row["cleared_by"].append([name, b, new])
                cleared.append(c)
        return cleared

    for name, step in _steps(asked, result):
        cleared = trial(name, photo.render(size, step=step)[0]) if wanted(name) else []
        if step[0] == "region":
            for key, sub in _region_ops(asked, step[1]):        # which of the region's keys
                if (names is None and cleared) or (names is not None and f"{name}:{key}" in names):
                    trial(f"{name}:{key}", photo.render(size, step=sub)[0])
    if photo.kw["exposure_bias"] and wanted("bias:exposure"):
        trial("bias:exposure", photo.render(size, bias={"exposure_bias": 0.0})[0])
    if any(photo.kw["wb_bias"]) and wanted("bias:wb"):
        trial("bias:wb", photo.render(size, bias={"wb_bias": (0.0, 0.0)})[0])
    if _has_look(photo.pipe) and wanted("look"):
        trial("look", photo.render(size, look=True)[0])
    if photo.has_export and wanted("export"):
        trial("export", out)
    if any(not rows[c]["cleared_by"] for c in live):
        for g in _GROUPS:
            if wanted(f"group:{g}"):
                trial(f"group:{g}", photo.render(size, step=("group", g))[0], group=True)
    return rows, tried


def _attribute(photo, checks, size="auto"):
    """({check: row}, steps tried). Every verdict is made at full size; with size "auto" the
    analysis picture only picks the steps to try there."""
    rows, tried, todo = {}, [], list(checks)
    if size == "auto":
        scout, tried = _sweep(photo, "analysis", checks)
        names = set()
        for c, row in scout.items():
            pick = {t[0] for t in row["cleared_by"]} or ({row["nearest"][0]} if row["nearest"] else set())
            row["scout"] = sorted(pick | set(row["groups"]))
            names |= set(row["scout"])
        confirmed, more = _sweep(photo, "full", list(scout), names=names) if scout else ({}, [])
        tried += more
        for c, row in confirmed.items():
            if row["cleared_by"] or row["groups"]:
                rows[c] = {**row, "scout": scout[c]["scout"], "size": "confirmed"}
        todo = [c for c in checks if c not in rows]
        for c in todo:
            rows[c] = {"size": "full" if c in scout else "full_size_only"}
    if todo:
        swept, more = _sweep(photo, "full", todo)
        tried += more
        for c in todo:
            empty = {"base": None, "cleared_by": [], "nearest": None, "groups": []}
            rows[c] = {**swept.get(c, empty), "size": rows.get(c, {}).get("size", "full")}
    for row in rows.values():
        row["blame"] = _blame(row)
    return rows, tried
```

The helpers the Builder writes from their description:

- `_has_look(pipe)`: true when the run's look (`pipe.cfg.look`, else
  `styles.style_for(pipe.cfg.style, pipe.styles).look`; `pipe.looks.get(name, Look())`) differs from
  `dataclasses.replace(look, **_LOOK_NEUTRAL)`.
- `_saved_masks(audit, folder)`: the arrays of `audit["masks_path"]` (resolved against the run
  folder; `ValueError` when its SHA-256 is not `audit["masks_sha256"]`), or `{}` when the sidecar
  names none, as `tone_report.rows_from_sidecars` reads them.
- `_where(check, source, rgb, report, cfg)`: section 7's `where`. For `introduced_{kind}_{end}_clipping`,
  the newly clipped mask as `assess_pixels` counts it (luma or any channel past `highlight_level` or
  under `shadow_level` in `rgb` and not in `source`), passed to the script's `_hot_block`; for the
  texture check, the patch of `report["metrics"]["highlight_texture"]["patches"]` with the lowest
  `retention`, its centre `(x + artifact_patch_size / 2) / width`, `(y + …) / height`; else `None`.
  For a row of the Auto judge, `source` and `rgb` are `cache["check"][0]` and `[1]`.
- `_judges(sidecar, export_fails, only_failing)`: `["export"]` when the export fails, plus `"auto"`
  when the sidecar has `audit.auto.safety_attempts` and not `only_failing`.

**`cmd_attribute`**, in order: read `run.json` (absent: exit 2); build the configuration
(`_config(args, None)`) and `pipe = Pipeline.build(cfg)`, `pipe.use_mask_cache(args.run)`; enter
`_stand_in()`, a context manager of three lines that sets `autoedit.pipeline.apply_image` to a
`_Remover` of the original, yields it, and puts the original back in its `finally`.
Then per photo, in the order of `_pairs(args.run)`, inside a `try` that sends any exception to
`errors` and goes on: check the source's SHA-256; `photo = _Photo(...)`; judge the export
(`photo.judge("full", photo.export)`); the failing checks with a `badness`, the rest under
`not_an_edit_check`; `_judges(...)`; none: count it as passed. For an `"export"` row:
`export_max_diff = 255 * max |photo.base("full")[2] - photo.export|`; not 0: `not_reproduced`, no
row; else `_attribute(photo, checks, args.size)`, `where` per check from `photo.base("full")`,
`uncovered` (the keys of `_NOT_HERE` in the sidecar's `global_settings`, and a note starting
`reference match`, `backdrop:` or `hidden on request`). For an `"auto"` row: `_AutoPhoto(...)`, the
checks `safety_attempts[0]["failures"]`, no `export_max_diff`; a check the full-size base
(`photo.base("full")[3]["failures"]`) does not reproduce goes to the row's `not_reproduced` list and
is not attributed; `_attribute` on the rest likewise. `--write`:
per row, per distinct blame, one more full-size render with that step taken out (the step's
options as `_sweep` built them; keep a name-to-options map), written by `emit.write_image` as
`_Photo.encode` writes. Then the summary of section 7 and the printed lines.

## Tests

In `tests/test_engine_report.py`, made-up pictures, the stub, each a second or two.

1. **`test_attribute_names_the_one_step_that_causes_the_fault`.** Two PNGs of 96 × 128 from
   `np.random.default_rng(134)`, all three channels equal, written as `(clip(a, 0, 1) * 255 + 0.5)`
   bytes: `fault.png` is 0.35 with noise of 0.03 and its top 40 % 0.75 with noise of 0.02;
   `clean.png` is 0.10 with noise of 0.02. `batch.run(RunConfig(backend="stub",
   control_locks={"exposure": 2.0}), src, out)`. `main` cannot carry the lock (`--set` takes
   strings), so the test drives the parts: `pipe = Pipeline.build(` the same config `)`, then
   `_Photo` and `_attribute` for each photo inside `with _stand_in() as rem:`. For
   `fault.png`: the export fails `introduced_rgb_high_clipping`; `255 * max |base - export| == 0`;
   for every failing check `blame == "op:exposure"` and the names in `cleared_by` are exactly
   `["op:exposure"]`; the steps tried hold at least one `region:` and one `move:` name. For
   `clean.png`: the export's failures are empty. After the `with` block,
   `autoedit.pipeline.apply_image` is the original.
2. **`test_attribute_lists_no_photo_that_passes`.** `main(["attribute", RUN, OUT, "--backend",
   "stub", "--configs-dir", ""])` on `_stub_run(tmp_path)`, whose two exports pass: exit 0,
   `summary.photos == 2`, `summary.passed == 2`, `rows == []`, and
   `autoedit.pipeline.apply_image` is the original after.
3. **`test_badness_is_above_one_exactly_when_the_check_fails`.** Made-up float pairs of 64 × 64 from
   `np.random.default_rng(5)`, judged by `assess_pixels` with the default thresholds: `m` = 0.5
   with noise of 0.05 against `clip(m * 2.2)` (clips at the top); `m` with its first 20 rows set to
   0.03, against the same with every value under 0.05 set to 0 (clips at the bottom); `d` = 0.12
   with noise of 0.02 against `d * 0.8` (dark made darker); `m` with its red channel times 0.8,
   against its distance from its own grey mean times 3, clipped (more colour); `m` against itself
   (passes). For the names in `failures` and the five names `introduced_luma_high_clipping`,
   `introduced_rgb_low_clipping`, `dark_made_darker`, `excessive_color_increase`,
   `severe_new_banding`, wherever `badness` is not `None`: `badness > 1` exactly when the name is in
   `failures`. (This ran: the five pairs fail as named and the rule holds.)
4. **`test_attribute_judges`.** `_judges` on two sidecar dictionaries, one with
   `audit.auto.safety_attempts` and one without, with the export failing and passing, with and
   without `only_failing`: `["export"]`, `["export", "auto"]`, `["auto"]`, `[]` as section 6 says.

Test 1's `export_max_diff == 0` is ticket 19's "with nothing taken out its render equals
`process_one`'s".

## Proving commands

```
PYTHONPATH=src python3 -m pytest tests/test_engine_report.py -q
PYTHONPATH=src .venv/bin/python -m pytest tests/test_engine_report.py -q
AUTOEDIT_PROFILE= PYTHONPATH=src .venv/bin/python scripts/engine_report.py attribute \
  out-engine/baseline/stub/dolomites-raw out-engine/attribution/try.json --limit 5
```

The third: five rows, each with `export_max_diff` 0 and, for every check, a `blame` or a count under
"none alone" or "not the edit"; about 15 to 25 minutes. Then, when ticket 05 has written
`out-engine/baseline/auto/auto-31` and no SAM 3 job is running, the Auto judge's first run:
`... attribute out-engine/baseline/auto/auto-31 out-engine/attribution/try-auto.json --backend sam3
--set style=auto --set auto_unreleased=true --limit 2`: two `"auto"` rows whose full-size base
reproduces their `safety_attempts[0]["failures"]`. When that folder is not there yet, ticket 19 says so
in its Comments and ticket 20's Auto command is the first run. Then the closing checks
of the programme for a script-only ticket: both suites, compile under 3.11, the smoke run with images
byte-identical, the quick pins 0 changed, `scripts/check_public_repo.py`.

## Files

Ticket 19 touches `scripts/engine_report.py` (the module docstring gains the `attribute` line) and
`tests/test_engine_report.py`. Nothing else: not `src/`, not `tone_report.py`.

## Acceptance

- The four tests pass under both interpreters; the files compile under 3.11.
- The try on five photos: every row `export_max_diff` 0, and a blame, "none alone" or "not the
  edit" per check.
- `autoedit.pipeline.apply_image` is the original after the command, also after an error in a photo.
- `git diff --stat src/` is empty.

## Known limits

- **One step out at a time misses a cause that needs two steps.** The groups catch it as "none
  alone" and `nearest` says where most of it is (photo A: the palette, from 17.2 to 1.27 times the
  budget at full size); which pair is not searched.
- **A step is taken out where it is rendered, not where it is decided.** Decisions made before
  `apply_image` (the fit, the policies, the bias's lift budget) are made with the step present, so
  `op:exposure` takes out the exposure as rendered, not the rule that chose it. `look` and `bias:*`
  are taken out where they are made. After `apply_image`, the banding gate decides again on the new
  render, as it would.
- **A step that clears a check only at full size can be missed.** The scout's picks come from the
  analysis picture. When none holds at full size the sweep tries every step there; when one holds,
  a step the scout did not pick is not tried at full size and is not in `cleared_by`. `--size full`
  tries them all, at about 30 s a step.
- **The tool leans on two internals of `pipeline.py`:** the module-level name `apply_image` and the
  `_retry_inputs` dictionary (and, for Auto, `__wrapped__` and `cache["check"]`). Test 1 fails when
  one changes; the fix is then the one-line hook of "Decisions".

## Result

Ticket 20, 2026-12-15, tree `out-engine/tree/f134`. `--only-failing` on the baseline's six sets with
the stub and with SAM 3, and Auto's 31 (SAM 3, `style=auto`). Counts are (check, photo) pairs unless
a column says photos; "blame" is the nearest step that clears the check alone.

**Coverage.** Every failing photo of the stub and SAM 3 baselines is in a table: stub 157 (night 11,
dolomites-raw 21, dolomites-jpeg 31, swiss 19, events 38, fivek 37), SAM 3 136 (7, 17, 33, 23, 43,
13). Every export reproduced (`export_max_diff` 0), 0 errors. Auto: 14 rows of 31 photos (17
passed), 0 errors; 3 checks of the first Auto attempt, on 3 photos, were not raised again by the
tool's full-size re-render and are left out (`not_reproduced`: one flat area made uneven, one sky
edge halo, one dulled white). Two of those photos had no other failing check, so 12 of Auto's 14
failing photos have a blamed step. Why the three did not reappear is not established: the sidecar
records only the check names of each attempt, not how far over the line they were.

**Stub, per set** ((check, photo) pairs by blamed step)

| set | failing photos | exposure | blacks | contrast | palette | export | other steps | none alone | not the edit |
|---|---|---|---|---|---|---|---|---|---|
| night | 11 | 6 | 7 | 0 | 0 | 1 | 1 | 1 | 0 |
| dolomites-raw | 21 | 5 | 13 | 2 | 0 | 1 | 1 | 2 | 1 |
| dolomites-jpeg | 31 | 27 | 7 | 0 | 3 | 0 | 1 | 2 | 0 |
| swiss | 19 | 17 | 3 | 2 | 1 | 0 | 3 | 1 | 0 |
| events | 38 | 45 | 9 | 0 | 0 | 0 | 4 | 0 | 0 |
| fivek | 37 | 6 | 37 | 4 | 0 | 2 | 2 | 3 | 1 |

**Stub, check against step**, all six sets (photos)

| check | exposure | blacks | none alone | contrast | region:subject:contrast | palette | export | op:sharpen | op:highlight_rolloff | not the edit |
|---|---|---|---|---|---|---|---|---|---|---|
| dark_made_darker |  |  |  | 1 |  |  |  |  |  |  |
| highlight_texture_loss | 31 |  |  |  |  |  | 2 |  | 3 |  |
| luma_high_clipping | 18 |  |  |  |  |  |  | 1 |  |  |
| luma_low_clipping |  | 18 |  | 3 | 3 |  |  |  |  |  |
| rgb_high_clipping | 57 |  | 2 |  |  |  |  | 2 |  |  |
| rgb_low_clipping |  | 58 | 7 | 4 | 3 | 4 | 2 |  |  | 2 |

**SAM 3, per set** ((check, photo) pairs by blamed step)

| set | failing photos | exposure | blacks | contrast | palette | export | other steps | none alone | not the edit |
|---|---|---|---|---|---|---|---|---|---|
| night | 7 | 4 | 0 | 0 | 0 | 1 | 0 | 1 | 1 |
| dolomites-raw | 17 | 10 | 4 | 4 | 2 | 1 | 1 | 1 | 1 |
| dolomites-jpeg | 33 | 25 | 4 | 0 | 5 | 1 | 3 | 3 | 0 |
| swiss | 23 | 17 | 3 | 2 | 1 | 2 | 3 | 2 | 0 |
| events | 43 | 62 | 4 | 0 | 0 | 1 | 3 | 1 | 0 |
| fivek | 13 | 7 | 2 | 1 | 0 | 2 | 0 | 2 | 1 |

**SAM 3, check against step**, all six sets (photos)

| check | exposure | blacks | none alone | palette | export | contrast | op:sharpen | not the edit | op:highlights | op:highlight_rolloff | region:grass | move:sky_grad | bias:exposure |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dark_made_darker | 1 |  |  |  |  |  |  |  |  |  |  |  |  |
| excessive_color_increase |  |  |  | 2 |  |  |  |  |  |  |  |  |  |
| highlight_texture_loss | 30 |  | 1 |  | 4 |  |  |  | 1 | 1 |  | 1 |  |
| luma_high_clipping | 25 |  |  |  |  |  | 1 |  |  |  |  |  |  |
| luma_low_clipping |  | 4 |  |  |  | 1 |  |  |  |  |  |  |  |
| rgb_high_clipping | 69 |  | 3 |  |  |  | 4 |  |  |  |  |  | 1 |
| rgb_low_clipping |  | 13 | 6 | 6 | 4 | 6 |  | 3 |  |  | 1 |  |  |

**Auto (31, Auto's own checks, photos).** Flat area made uneven 8 (region sky exposure 3, region
mountain exposure 3, exposure 1, none alone 1, nearest the land region); severe region boundary 3
(exposure 2, curve 1); dulled white 3 (Auto's sky gradient 2, highlights 1); RGB high clipping 2
(exposure 2); sky edge halo 1 (region sky exposure 1). About 373 s a row.

**None alone and not the edit.** None alone: stub 9, SAM 3 10, Auto 1, almost all RGB low
clipping. Not the edit (the check fails with every step taken out): stub 2, SAM 3 3.

**Step blamed most.** Exposure, on 175 photos of the stub and SAM 3 sets (photos with at least one
check blamed on it): SAM 3 events 36, stub events 31, stub dolomites-jpeg 23, SAM 3 dolomites-jpeg
22, swiss 14 each. It owns high clipping, luma high clipping and highlight texture loss. Blacks is
second, 76 photos, almost all low clipping (stub fivek 29, stub dolomites-raw 12). On Auto's own
checks the regional exposures of sky and mountain lead (flat areas made uneven).

**Checker** (Opus, high, blind; ten photos across checks and sets, seed 20; three 256-pixel crops at
100 % of the place the check names: the original, then the export and the export with the blamed
step taken out in random order). It named the export as the faulty picture, and the step-out
picture as clean, on 10 of 10 (bar 8): highlight texture lost 4, shadows clipped 4, highlights
clipped 2. The method stays.
