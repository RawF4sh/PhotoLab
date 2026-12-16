# F132 sub-spec. Simple checks what it ships

Status: written 2026-12-14 by ticket 08 of [F131](F131-engine-programme.md), finding G1. Ticket 09
builds it, ticket 10 reviews the diff and replays it, ticket 11 measures it on every set. Size M.

`pipeline.py` is a protected area (rule 10 of the programme). Ticket 09 builds what this page says
and nothing it does not say.

## Goal

A run setting `fault_check`, off by default. With it on, Simple's finished full-size picture is
judged by `quality.assess_pixels` against the decoded source, inside `Pipeline.process_one`, at
the end of the apply stage. A picture that fails is blended back toward the source by
`remediation_factors` of `quality.toml`, the blend `quality_runner.render_safe` makes, until it
passes. The sidecar says what failed and how much of the edit was kept. A photo that carries the
user's own edits is reported and never pulled back. With the setting off nothing changes: no pixel,
no note, no audit key (the sidecar's `audit.run_config` gains `"fault_check": false`, as for every
new run setting).

## What the baseline says

All numbers are from the run folders of ticket 03 and 04 (tree `out-engine/tree/base`), read with
short scripts, and from one two-photo trial (below). No photo name is given; counts only.

Exports of `autoedit run` that fail the pixel check, judged by `tone_report.py --out` (the encoded
export reopened, the source decoded with `raw_mode = "none"`, no masks: `autoedit run` stores none):

| Set, finder | Exports | Fail | By check | Review marks |
|---|---:|---:|---|---:|
| `dolomites-raw`, stub | 110 | 21 | low RGB clipping 16, highlight texture 4, high RGB clipping 2, low luma clipping 2, dark made darker 1 | 6, all among the 21 |
| `dolomites-raw`, SAM 3 | 110 | 17 | low RGB clipping 10, high RGB clipping 7, highlight texture 5, colour increase 1, low luma clipping 1 | 5, all among the 17 |
| `dolomites-jpeg`, stub | 110 | 31 | low RGB clipping 12, highlight texture 12, high RGB clipping 11, high luma clipping 4, low luma clipping 1 | 7, all among the 31 |
| `smoke`, stub | 2 | 0 | – | 0 |

Files: `out-engine/baseline/{stub,sam3}/dolomites-raw.ships.json`,
`out-engine/baseline/stub/dolomites-jpeg.ships.json`, `out-engine/baseline/stub/smoke.ships.json`.

The safe render of the gate (`render_safe` at 1,024 pixels) on `dolomites-jpeg` with the stub pulled
back 10 of 110 photos: 5 to 0.75, 4 to 0.5, 1 to 0 (the source). All 10 are among the 31 failing
exports; 21 failing exports were not pulled back by the gate at all
(`out-engine/baseline/stub/dolomites-jpeg.gate.json`). That is G1 in one number: the gate passes 21
photos whose export fails.

### The two-photo trial

Two `dolomites-raw` photos that fail with the stub (one on high and low RGB clipping, one on
highlight texture), from `out-engine/tree/base/src`, default `RunConfig(backend="stub")`, one
process, a throwaway script in `.tmp/` (deleted). Seconds are wall clock on a shared machine.

| | Photo 1 | Photo 2 |
|---|---|---|
| Render (`process_one`, full size) | 19.4 s | 19.1 s |
| Check at analysis size (1,536 px) | high RGB clipping (0.57 s) | passes (0.95 s) |
| Check of the full-size float render, no masks | high + low RGB clipping (3.35 s) | highlight texture (5.23 s) |
| The same, with the resolved masks | high + low RGB clipping (4.71 s) | highlight texture (4.43 s) |
| The encoded export reopened | high + low RGB clipping | highlight texture |
| Blend to 0.75, full-size float | passes (4.43 s) | passes (4.58 s) |
| Blend to 0.75, encoded | low RGB clipping | passes |
| Blend to 0.5 and 0.25, encoded | low RGB clipping (new 0.86 %, 0.82 %) | – |
| The source itself, encoded (JPEG 95, 4:4:4) | low RGB clipping (new 0.81 %) | low RGB clipping (new 1.56 %) |
| The source through the export's 8-bit dither, not encoded | passes | low RGB clipping |
| Render again at half intensity (new pipeline) | passes (19.3 s) | passes (16.4 s) |

The budget for new low clipping is 0.5 % (`shadow_clip_budget`). `emit` writes 8 bits with a
deterministic ±1 code triangular dither (`imageio._to_u8`) and JPEG adds its own error, so a
deep-shadow pixel at 6 of 255 can land at 5, below `shadow_level` 0.02 (5.1 codes). On these RAW
files the source alone, exported unchanged, fails the low clipping check. No pull-back can make
such an export pass.

## The ten points of ticket 08

### 1. Which picture is judged, against what

Judged: **the full-size float render, before encoding** (`out_rgb` at the end of apply), with the
resolved masks. Reference: **the decoded source** (`decoded` in `process_one`, the picture the edit
was applied to, before the night corrections). Under the default decode (`raw_mode = "none"`) this
is the same picture `render_safe` and `tone_report.py --out` judge against.

Agreement of the three candidates:

- Analysis size against the export: on the trial, the analysis-size check found 1 of the 3 check
  failures the export has. On `dolomites-jpeg` the 1,024-pixel float render (`plain.json`, the
  unsafe control of the gate) failed 10 photos, each of which the export fails too, and missed
  21: per check, highlight texture 0 of 12, high RGB clipping 2 of 11, high luma clipping 0 of 4,
  low RGB clipping 8 of 12, low luma clipping 1 of 1 (`dolomites-jpeg.plain.json` against
  `dolomites-jpeg.ships.json`). A reduced picture averages away small clipped areas and does not
  hold the native patches the texture check reads. It cannot make the export pass.
- Full-size float against the export: on the trial they agree on all 3 failures before a pull-back.
  After it they part on the low clipping check only, which the source itself fails once encoded.
- The encoded export: needs `emit` inside the pipeline (the pipeline writes no file; `batch.py`,
  `web/service.py` and `web/jobs.py` encode). And it would chase faults the encoder makes in the
  source: a pull-back would end on the source and still fail.

The dithered 8-bit picture (what the encoder receives) was tried as a fourth candidate: it still
disagrees with the JPEG (trial photo 1 at 0.5) and the source alone fails it (photo 2), so it would
pull photos to nothing for a fault of the export step. Not chosen.

With masks: the trial found no failure the masks add or remove. They are kept because they carry
the checks a frame-wide view misses (blown sun and lights, skin colour, the sky rim); F66 counted
those on Simple's own renders (blown light source on 4 of 97). `tone_report.py --out` has no masks
for a run of `autoedit run`, so on those checks the pipeline is stricter than the gate, never
looser.

### 2. The remedy

**Blend toward the source by `remediation_factors`, as `render_safe` does.** Chosen over rendering
again at a lower strength, because:

1. It always ends. Every check of `assess_pixels` is relative to the source, so the source passes
   against itself (`test_quality_identity_and_intentional_dark_remain_safe`); factor 0 is a floor.
   A render at lower intensity is not monotone (black point, banding damping, the chroma and
   highlight gates, composition moves) and at intensity 0 is not the source.
2. It costs one check per step: 4.4 to 4.6 s on the trial, against 16.4 to 19.3 s for a render at
   half intensity before its check.
3. It needs no second decision: the AI refine is never asked twice, the learned decider never runs
   twice, and no retry state is threaded through `process_one` (Auto's `_retry_inputs`).
4. It is the gate's own remedy, with the same factors, so with the setting on `tone_report.py
   --render` finds nothing left to pull back (point 10).

Strengths reached: both trial photos at 0.75, one step each. The gate on `dolomites-jpeg`: 0.75 on
5, 0.5 on 4, 0 on 1 (`dolomites-jpeg.gate.json`); about 1.8 steps per pulled-back photo. The side
by side look at ten photos is not done here (no renders in this ticket): ticket 10 looks at ten,
ticket 11's sheet judges them.

What a blend costs the picture: it fades every part of the edit by the same share, also parts that
had no fault. A lower intensity does the same. A regional pull-back is not in scope.

### 3. Where it lives

Simple gets its own check: a module-level function `_pull_back` in `pipeline.py`, called once,
inline, at the end of the apply stage, after the final banding verdict and **before** the hide step
(F22), so that a hidden area is hidden in the picture that ships and a blend never brings it back.
The stage order does not change. Auto's decorator `_retry_auto_faults` is not changed and not
reused: Simple re-renders nothing.

Because the check runs before the post-edit assessment, `post_stats`, `gates.assess`, the sky rim
reading, the colour report and the `final_float` stage observer all read the picture that ships.

Stored:

- `audit.fault_check` (a new top-level key, only when the setting is on and the check ran):
  `{"failures": [...], "strength": 1.0, "attempts": [{"strength": 0.75, "failures": [...]}, ...],
  "held": null}`. `failures` are those of the full render; `strength` the share of the edit kept;
  `attempts` each blend tried, in order; `held` is `null`, `"hand"` (the user's own edits),
  `"source"` (the original cannot be judged) or `"unresolved"` (no strength passed: only possible
  for a full black and white, see the reference code).
- `stage_timings_ms.fault_check`, in milliseconds. `apply_finish` still includes it (its timer
  starts before and stops after).
- One line in `notes` when the check acts or holds; none when the render passes.
- `needs_review` and `review_reason`, only when a fault remains (`held` is `"hand"` or
  `"unresolved"`), as for Auto. A photo pulled back, also to 0, gets no review mark.
- The settings in the sidecar stay what was decided and rendered; the blend is in the audit. A
  re-render from the sidecar (`autoedit adjust`) replays `run_config`, so it blends again.

### 4. Auto with the setting on

The check runs only when `auto_active` is false. Under Auto that is the render at strength 0, which
is Simple (`AutoPhoto.select`: "Auto at zero strength uses Simple"), and every photo whose scene
Auto leaves to Simple. So with the setting on, **the Simple Auto is measured against is Simple after
its own check**: `_retry_inputs["simple"]` is set from `post_proxy`, which is computed after the
pull-back. `quality.added_faults` then charges Auto for every fault the checked Simple does not have,
and Auto's loop pulls back as today; it may end on the checked Simple. No line of the Auto loop
changes.

With the setting off `_pull_back` is never called, so `audit.auto` and Auto's pixels are what they
are today. The quick pins hold Auto's six renders; a test proves the call never happens.

Left: Auto's own renders are still judged at analysis size only.

### 5. Edits by hand

The photo is held (reported, never pulled back) when any of these is set:
`self.adjustments` (a typed `--edit`), the `adjustments` argument of `process_one` (`autoedit
adjust`, the Photo editor), `cfg.control_locks`, `cfg.mask_layers`, `cfg.neutral`, `cfg.wb`. The
last two are the user's white balance pick; a blend would take part of it back (decision D1). A
look's own habits (`self.habits`) are not hand work.

### 6. Faults the source already has

Every check is relative to the source, so the source cannot fail one against itself, with two
exceptions: `source_invalid` and `source_out_of_range`, where `assess_pixels` stops before the other
checks. Then the photo is held as `"source"`: reported as the original's, not counted, no review
mark, never pulled back. A photo is pulled to 0 only for faults its edit adds at every strength above
0. Faults the encoder adds to the source (point 1) are outside the check by construction.

### 7. The other deciders

The check reads only the pictures, after the decision. The AI refine and the learned decider run
through it as the rules do, and the decider is called once per photo however far the photo is
pulled back (a test counts the calls).

### 8. The limits

`configs/quality.toml` as it is; `remediation_factors` as they are, read from
`self.style_safety` (which is `load_quality_config()`). The check passes the two declared intents
the pipeline's own review gate already passes to `gates.assess`: `preserve_exposure` (a "dark"
prompt word or look, or a style intent "darker") and `richer` (a style intent "richer"). Under
Simple both are false unless the user typed a dark word (decision D2). No threshold is added, moved
or loosened. `auto_checks` is never set by this check.

### 9. The cost

Every photo pays one full-size check: 3.35 to 5.23 s on the trial (median of four, 4.6 s) on a
22-megapixel RAW file, against a 19 s render. Only a failing photo pays the blend: 4.4 to 4.6 s per
step, about 1.8 steps on average (the gate's factors). The analysis-size check would cost 0.6 to
0.95 s but misses what the export fails (point 1).

The bar of ticket 11: on `dolomites-raw` with the stub and one worker, the median `timing_ms` per
photo rises by at most **6 s**, and no photo by more than **30 s** (the check and five steps).

### 10. The gate

With the setting on:

- `tone_report.py --render` renders through `render_safe`, which calls `process_one` at 1,024
  pixels; the check judges that same picture against the same reference (the default decode), with
  the resolved masks plus sun and lights, a superset of `render_safe`'s masks, and the same
  thresholds for Simple. So the gate's own pull-back factor should be 1.0 on every photo. Ticket 11
  records each photo where it is not.
- `tone_report.py --out` reads the encoded export. What is left between the two: the checks only
  the encoded file fails, from the 8-bit dither and the JPEG error near the clipping levels (low and
  high RGB and luma clipping) and from texture retention read on encoded patches. On the trial:
  after the check, 1 of 2 exports still fails low RGB clipping, which that photo's source fails too
  once encoded. Ticket 11 counts it on every set as: exports that fail a check while their sidecar's
  `audit.fault_check` says the full-size render passed. How the definition of done reads the gate
  stays the owner's (O4).

## Decisions

### For the owner

| | Decision | In an unattended run | The change, if yes |
|---|---|---|---|
| O1 | The fault check as Simple's default | Built, off | `fault_check = true` under `[run]` in `defaults.toml` |
| O4 | The gate of the definition of done | `CLAUDE.md` unchanged; ticket 11 records `--render` and `--out` both | One line in `CLAUDE.md` |
| D1 | A white balance pick (`neutral`, `wb`) counts as hand work | Counts: held, reported | Drop the two names from `hand` in `process_one` |
| D2 | A "dark" prompt word lets the check skip `dark_made_darker`, as `gates.assess` does; `tone_report.py --out` does not honour prompts | Honoured | Pass `preserve_exposure=False` in `fault_limits` |
| D3 | A photo pulled back to 0 (the original ships) gets a note and no review mark, as Auto ending on Simple | Note only | Add `or fault_audit["strength"] == 0` to the review condition |
| D4 | The encoded-only residue: the export's dither and JPEG error push deep shadows of the source itself past the 0.5 % budget on RAW files. Not the edit's fault; no threshold may move | Nothing built; counted by ticket 11 | A feature of its own in `emit` (for example no dither within one code of the clipping levels), after a measurement |
| D5 | The app cannot switch the setting per job: `fault_check` is not in `web/service.py::_ALLOWED` (not in ticket 09's files). A configs folder whose `defaults.toml` sets it reaches the app | As is | Add `"fault_check"` to `_ALLOWED`, an interface ticket |

The session numbers D1 to D5 in the programme's owner table when it closes F132.

### Taken without the owner

- The blend, not a lower strength (point 2). The full-size float render, not the export (point 1).
- The check sits before the hide step (privacy) and after the banding verdict.
- A full black and white blends toward the source's luma, so a pulled-back photo stays neutral.
- No new threshold, no change to `quality.py`, `quality_runner.py` or `quality.toml`.

## Design

### 1. `contract.py`

After `gentle_nights` in `RunConfig`:

```python
    fault_check: bool = False  # F132: Simple's full-size render is judged by the pixel check and a failing one blended toward the source; off → no check
```

### 2. `cli.py`

- `_flatten`: add `"fault_check"` to the tuple of `[run]` keys (beside `"gentle_nights"`).
- The overrides dict: `"fault_check": getattr(args, "fault_check", None),` after `"gentle_nights"`.
- After the `--gentle-nights` argument:

```python
    p.add_argument("--fault-check", dest="fault_check", action="store_true", default=None,
                   help="judge each finished photo with the pixel check and blend a failing one back toward the original until it passes (opt-in)")
```

`tone_report.py --set fault_check=true` works through the RunConfig field; nothing to add there.

### 3. `configs/defaults.toml`, under `[run]`, after `gentle_nights`

```toml
fault_check = false        # true: judge the full-size edit with the pixel check and blend a failing photo back toward the original (F132, opt-in)
```

### 4. `configs/settings.toml`, after `[setting.gentle_nights]`

```toml
[setting.fault_check]
label = "Check what is exported"
group = "quality"
help = "Checks each finished photo for faults the edit adds, such as new clipping, and fades a failing edit back until it passes."
```

Then the snapshot: `AUTOEDIT_UPDATE_SNAPSHOTS=1 PYTHONPATH=src python3 -m pytest tests/test_settings_schema.py -q -k snapshot`;
`git diff tests/snapshots/settings_schema.json` must show exactly one new entry, `fault_check`, bool,
default false, group quality.

### 5. `pipeline.py`

**a. A helper for the masks**, a method of `Pipeline` beside `_snap_px`, and Auto's block uses it
(the same dict as today, so Auto's pins hold):

```python
    def _fault_masks(self, resolved: ResolvedRegions, raw: list) -> dict:
        """The masks the pixel check reads: the resolved regions, and the sun and lights found with trust."""
        masks = dict(resolved.union)
        for name in ("sun", "lights"):
            trusted = [r.mask for r in raw if r.name == name and r.mask.any()
                       and r.score >= meta_for(name, self.meta).min_score]
            if trusted:
                masks[name] = np.logical_or.reduce(trusted)
        return masks
```

In the `if check_auto:` block, the six lines from `masks = dict(resolved.union)` to
`masks[name] = np.logical_or.reduce(trusted)` become `masks = self._fault_masks(resolved, raw)`.

**b. The function**, module level, after `_retry_auto_faults`. It calls `quality.assess_pixels`
through the module, so tests can patch it.

```python
def _pull_back(source: np.ndarray, output: np.ndarray, masks: dict, limits: dict,
               held: str | None = None, bw: bool = False) -> tuple[np.ndarray, dict]:
    """F132: judge the full-size render against the decoded source; blend a failing one toward it.

    The blend and its factors are those of quality_runner.render_safe. `held` names a reason not to
    pull back ("hand"): the faults are reported only. A full black and white (`bw`) is blended toward
    the source's luma, so it stays neutral; it is still judged against the source.
    """
    first = quality.assess_pixels(source, output, masks, limits)
    audit = {"failures": list(first["failures"]), "strength": 1.0, "attempts": [], "held": None}
    if first["passed"]:
        return output, audit
    if any(name.startswith("source_") for name in first["failures"]):
        audit["held"] = "source"      # the original itself cannot be read: nothing to judge against
        return output, audit
    if held:
        audit["held"] = held
        return output, audit
    base = np.repeat(luma(source)[..., None], 3, axis=-1) if bw else source
    for factor in sorted(set(limits["remediation_factors"]) | {0.0}, reverse=True):
        if factor >= 1.0:
            continue
        candidate = base.copy() if factor == 0 else base * np.float32(1.0 - factor) + output * np.float32(factor)
        check = quality.assess_pixels(source, candidate, masks, limits)
        audit["attempts"].append({"strength": factor, "failures": list(check["failures"])})
        if check["passed"]:
            audit["strength"] = factor
            return candidate.astype(np.float32, copy=False), audit
    audit["held"] = "unresolved"      # only a black and white can get here: factor 0 of a colour photo is the source
    return output, audit
```

**c. In `process_one`.** Move the two statements that compute `preserve_terms` and `preserve`
(today inside `if do_apply and out_rgb is not None:` of the post-edit assessment) up, unchanged, to
just before the new block; they read only `self.rules`, `cfg` and `look`. Then insert, after the
final banding verdict block and before the comment `# Hide on request (F22)`:

```python
        # F132: Simple checks what it ships. The full-size render is judged against the decoded source;
        # a failing one is blended back toward it, as quality_runner.render_safe does. Before the hide
        # step, so a hidden area stays hidden. Auto's own renders have their own check.
        fault_audit = None
        if cfg.fault_check and do_apply and out_rgb is not None and not auto_active \
                and out_rgb.shape == decoded.rgb.shape:
            fault_started = time.perf_counter()
            hand = bool(self.adjustments or adjustments or cfg.control_locks or cfg.mask_layers
                        or cfg.neutral is not None or cfg.wb is not None)
            fault_limits = {**self.style_safety, "preserve_exposure": preserve or "darker" in style.intent,
                            "richer": "richer" in style.intent}
            out_rgb, fault_audit = _pull_back(decoded.rgb, out_rgb, self._fault_masks(resolved, raw),
                                              fault_limits, "hand" if hand else None, bw_full)
            stage_timings["fault_check"] = (time.perf_counter() - fault_started) * 1000
            names = ", ".join(fault_audit["failures"])
            if fault_audit["held"] == "hand":
                notes_extra.append(f"fault check: the photo fails {names}; not pulled back, it carries your own edits")
            elif fault_audit["held"] == "source":
                notes_extra.append(f"fault check: not judged, the original fails {names}")
            elif fault_audit["held"]:
                notes_extra.append(f"fault check: the photo fails {names} at every strength; exported as edited")
            elif fault_audit["strength"] < 1.0:
                notes_extra.append(f"fault check: the photo failed {names}; the edit was blended back to "
                                   f"{fault_audit['strength']:.0%} toward the original")
```

`preserve` is defined whether or not `do_apply` is true after the move, so the later use is
unchanged.

In the post-edit assessment, after the block that ends with `needs_review = True` for the sky rim
(inside `if do_apply and out_rgb is not None:`):

```python
            if fault_audit is not None and fault_audit["held"] in ("hand", "unresolved"):
                reason = "fault check: " + ", ".join(fault_audit["failures"])
                needs_review = True
                review_reason = "; ".join(filter(None, (review_reason, reason)))
```

After `result.stage_timings_ms.update(stage_timings)`:

```python
        if fault_audit is not None:
            result.audit["fault_check"] = fault_audit
```

Nothing else in `pipeline.py` changes. No line of `_retry_auto_faults`.

### 6. `CHANGELOG.md`

One entry under the unreleased heading: "Simple's fault check (F132, opt-in): `--fault-check` /
`fault_check = true` judges each finished photo with the pixel check and blends a failing edit back
toward the original until it passes; the sidecar's `audit.fault_check` and one note say what failed
and how much was kept. Photos with your own edits are reported, never pulled back. Off by default:
no pixel changes."

### Rules for the Builder

- Touch only the files below. `quality.py`, `quality_runner.py`, `configs/quality.toml`,
  `edit/gates.py`, `edit/ops.py`, `batch.py`, `emit.py`, `web/` are not touched.
- Do not reorder stages; do not move the banding, LUT, backdrop or hide blocks.
- `apply_ops({})` stays the identity.
- No new config key besides `fault_check`; no threshold anywhere.

## Files

`src/autoedit/pipeline.py`, `src/autoedit/contract.py`, `src/autoedit/cli.py`,
`src/autoedit/configs/defaults.toml`, `src/autoedit/configs/settings.toml`,
`tests/test_fault_check.py` (new), `tests/test_quality_pixels.py` (two tests appended),
`tests/test_cli.py` (one test appended), `tests/snapshots/settings_schema.json` (regenerated),
`CHANGELOG.md`.

## Config keys

`[run] fault_check = false` (`--fault-check`). Factors: `remediation_factors` of `quality.toml`, as
they are.

## Tests

On made-up pictures, against the real `assess_pixels` where the math is the point and a fake where a
failure must be forced. The fake, in `tests/test_fault_check.py`:

```python
class _FailWhileFar:
    """Fails a check while the output is farther from the source than `limit` (mean absolute difference)."""
    def __init__(self, limit, name="introduced_rgb_high_clipping"):
        self.limit, self.name, self.calls = limit, name, 0

    def __call__(self, source, output, masks=None, thresholds=None, prepared=None):
        self.calls += 1
        far = float(np.abs(np.asarray(output) - np.asarray(source)).mean()) > self.limit
        failures = [self.name] if far else []
        return {"passed": not failures, "failures": failures, "metrics": {}, "scopes": {}}
```

The picture: a 64 × 96 gradient as in `_auto_fixture` of `test_quality_pixels.py`, passed as
`image=Image(rgb=...)`, with `RunConfig(backend="stub", compose=False)` and a path ending `.jpg`.
`d` = the mean absolute difference between the setting-off render and the source (assert `d > 0`).

`tests/test_fault_check.py`:

1. `test_pull_back_blends_toward_the_source_until_the_real_check_passes`: `_pull_back` with real
   `assess_pixels`; source a gradient in 0.2 to 0.9, output `np.clip(source * 1.6, 0, 1)`, masks
   `{}`, limits `load_quality_config()`. The first check fails `introduced_rgb_high_clipping` (assert
   it); the returned picture passes the real check, equals `source * np.float32(1 - s) + output *
   np.float32(s)` exactly for the returned `s < 1`, and `attempts` ends with an empty failure list.
2. `test_a_passing_render_is_returned_untouched`: output = source + 0.01 (no fault); the same array
   object comes back, `strength` 1.0, `attempts` empty.
3. `test_a_source_that_cannot_be_read_is_held`: source with one NaN; `held == "source"`, output
   returned unchanged, no attempts.
4. `test_black_and_white_stays_neutral_when_pulled_back`: `bw=True` with the fake; every pixel of the
   result has equal channels.
5. `test_setting_off_never_judges_and_changes_no_pixel`: default cfg (setting off); patch
   `autoedit.pipeline._pull_back` and `autoedit.quality.assess_pixels` with `side_effect=AssertionError`;
   `process_one` returns the same array as an unpatched run; `"fault_check"` not in `result.audit` nor in
   `result.stage_timings_ms`.
6. `test_a_failing_photo_is_pulled_back_and_the_sidecar_says_so`: setting on, fake with
   `limit = 0.6 * d`, decider wrapped (`patch.object(pipe.decider, "decide", wraps=...)`). Pixels equal
   `src * np.float32(0.5) + render * np.float32(0.5)`; `audit["fault_check"] == {"failures": [name],
   "strength": 0.5, "attempts": [{"strength": 0.75, "failures": [name]}, {"strength": 0.5,
   "failures": []}], "held": None}`; one note contains `"50%"` and the check's name; `not
   result.needs_review`; the decider was called once; `"fault_check"` in `result.stage_timings_ms`.
7. `test_own_edits_are_reported_and_never_pulled_back`: parametrized over
   `cfg.control_locks={"exposure": 0.2}` and `adjustments=[Adjustment(target="global",
   ops={"exposure": 0.2}, scope="photo")]`. Setting on, fake failing always (`limit = -1`). The
   pixels equal the same call with the setting off; `held == "hand"`, `strength == 1.0`, no
   attempts; `needs_review` and `"fault check: " + name` in `review_reason`; one note.
8. `test_the_review_gate_reads_the_pulled_back_picture`: setting on, fake as in 6;
   `result.post_edit_stats.lum_p50` lies strictly between the source's (`result.global_stats.lum_p50`)
   and that of the setting-off render.

`tests/test_quality_pixels.py`, appended (they reuse `_auto_fixture`, `_FakeAssess`, `_record`, `_run`):

9. `test_auto_with_the_setting_off_never_calls_the_simple_check`: patch `autoedit.pipeline._pull_back`
   with `side_effect=AssertionError`; run the three tables of
   `test_auto_is_pulled_back_for_a_fault_it_adds`; the results are those of that test.
10. `test_auto_with_the_setting_on_checks_only_its_simple_render`: the fixture's cfg with
    `fault_check=True`; `patch("autoedit.pipeline._pull_back", wraps=pipeline._pull_back)`; the table
    `{(None, 1.0): [halo], (0.0, 1.0): [halo]}` (the fake passes every Simple render, so nothing is
    blended); `_pull_back` is called once (the one strength-0 render) and never for a strength above
    0; `audit["auto"]["strength"] == .75`.

`tests/test_cli.py`, appended:

11. `test_fault_check_flag_and_config`: `--fault-check` gives `cfg.fault_check` true; no flag gives
    false; a configs copy whose `defaults.toml` says `fault_check = true` under `[run]` loads true.

`tests/test_settings_schema.py` needs no new test: `test_every_field_is_described_or_hidden` and the
snapshot cover the setting.

## Why the default cannot have changed

`_pull_back` is reached only through `if cfg.fault_check and ...`; `fault_audit` stays `None`, so no
note, no audit key, no review change, no timing key. The two moved statements are pure. The
`_fault_masks` helper returns the dict Auto's block built inline. Test 5 and 9 prove the call never
happens; the quick pins prove the bytes.

## Acceptance

Ticket 09 (proving commands):

```
PYTHONPATH=src python3 -m pytest tests/test_fault_check.py tests/test_quality_pixels.py tests/test_pipeline.py tests/test_settings_schema.py tests/test_defaults.py tests/test_cli.py -q
PYTHONPATH=src python3 tests/run_all.py
PYTHONPATH=src .venv/bin/python tests/run_all.py
/opt/homebrew/bin/python3.11 -m py_compile src/autoedit/pipeline.py src/autoedit/contract.py src/autoedit/cli.py tests/test_fault_check.py
autoedit run ./test-corpus ./out --backend stub                 # images byte-identical to before
autoedit run ./test-corpus ./out-fc --backend stub --fault-check  # completes; sidecars hold audit.fault_check
PYTHONPATH=src python3 scripts/tone_report.py curated-dolomites-summer-2026/selected_raw --render --fail-on-regression
PYTHONPATH=src python3 scripts/tone_report.py curated-dolomites-summer-2026/selected_raw --render --fail-on-regression --set fault_check=true
python3 scripts/check_public_repo.py
```

plus the quick pins (`out-engine/pins/README.md`): 0 changed. `git diff --stat` shows none of the
files listed as not touched.

Ticket 10 replays `dolomites-raw`, `events` and `night` with `--fault-check` and reads: photos pulled
back and their strengths, any pulled to 0, any held, any whose `audit.fault_check` ends failing
without `held` (must be 0), new review marks (must be 0), and ten pulled-back photos beside their
baseline export.

Ticket 11, per set and finder, the numbers that must hold with the setting on:

| | Baseline (setting off) | With the setting on |
|---|---|---|
| Photos whose full-size render still fails (sidecar `audit.fault_check`: last attempt failing, `held` not `"hand"`) | not measured | **0** on every set |
| Exports failing `tone_report.py --out`, `dolomites-raw` stub / SAM 3, `dolomites-jpeg` stub | 21 / 17 / 31 | at most the same; every one counted by check as encoded-only (its render passed) |
| Photos `render_safe` pulls back in `--render` (`gate-on.json`) | 10 of 110 (`dolomites-jpeg`, stub) | 0, or each named |
| Review marks | 6 / 5 / 7 | not more, and no photo gains one |
| Median `timing_ms` per photo, `dolomites-raw` stub, one worker | ticket 03's | at most +6 s; no photo above +30 s |
| `tone_report.py --render --fail-on-regression` | 0 and 0 | 0 and 0 |

## Known limits

- The encoded-only residue (D4): the check holds the render, not the encoder.
- Auto's renders are judged at analysis size only (point 4).
- `tone_report.py --out` reads no masks for `autoedit run`, so on the mask checks the gate is weaker
  than the pipeline.
- With a decode setting on (`raw_mode` other than `"none"`, `raw_recover`, `lens_*`), `decoded` is
  that decode while the gate decodes with `raw_mode = "none"`; the pipeline judges the edit, the
  gate judges edit and decode together. Ticket 11 runs the defaults only.
- Not measured here: the side by side look at ten photos (ticket 10), the per-set counts with the
  setting on (ticket 11), the prototype replay of ticket 08's proving command (ticket 10's replay is
  the first).
