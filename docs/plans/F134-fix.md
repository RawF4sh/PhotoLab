# F134 fix. The knee follows the lift

Status: written 2026-12-14 by ticket 21 of [F131](F131-engine-programme.md), sub-feature F134, from
ticket 20's table ([F134 sub-spec](F134-which-step-did-it.md)). Ticket 22 builds it (Builder,
Sonnet, high), ticket 23 reviews and measures it. Size S.

Ticket 22 builds what this page says and nothing it does not say. The change is one rule
expression behind a run setting that is off. `edit/ops.py` is not changed: the highlight knee's
math stays as it is, only the strength the rules hand it changes. Not touched: `quality.py`,
`configs/quality.toml`, `edit/gates.py`, `consistency.py`, the order of the stages.

## The table, and what it is worth

Ticket 20 attributed, with the stub finder, the first 12 failing photos of each of two sets
(`out-engine/attribute/stub-dolomites-*.json`): 12 of the 21 failing exports of `dolomites-raw`
(photos 0001 to 0072 of 110) and 12 of the 31 of `dolomites-jpeg` (0001 to 0037). Every row was
reproduced (export against base render: maximum difference 0). Counted in photos, not checks:

| Set | Step blamed | Photos | Checks |
|---|---|---|---|
| dolomites-jpeg | `op:exposure` | **9** | RGB high clipping 5, luma high clipping 3, highlight texture loss 4 |
| dolomites-jpeg | `op:blacks` | 2 | RGB low clipping |
| dolomites-jpeg | `palette`, `region:subject:contrast` | 1 each | RGB low clipping |
| dolomites-jpeg | none alone (nearest: palette) | 1 | RGB low clipping |
| dolomites-raw | `op:blacks` | **7** | RGB low clipping 6, luma low clipping 2 |
| dolomites-raw | `op:exposure` | 4 | RGB high clipping 2, highlight texture loss 2 |
| dolomites-raw | `op:contrast` | 2 | RGB low clipping 1, dark made darker 1 |
| dolomites-raw | none alone / not the edit | 1 each | RGB low clipping |

**The table is partial**: 24 photos of two sets, the stub only, no SAM 3, no Auto rows, the other
seven sets not run, and 28 failing exports of these two sets not attributed. What that means for
the decision: two steps already pass the rule (more than five photos of one set), `op:exposure`
with 9 on `dolomites-jpeg` and `op:blacks` with 7 on `dolomites-raw`. More rows can only add
photos, so neither can fall back under the line; but the order between them can change, and with
19 JPEG and 9 RAW failing exports left the lead of 9 to 7 is not settled. The rule takes the step
with the most photos on the table as it stands: **`op:exposure`**. `op:blacks` is the candidate for
the programme's "second fix" row once this one is closed.

## The mechanism, shown on two photos

`op:exposure` is the global lift; removing it clears the check but takes away the brightening that
is wanted. The cause is how the lift meets the highlight knee (`ops.highlight_rolloff`):

1. The knee's ceiling `W` is 0.98 in gamma (`ops._WHITE_LIN`), and the judge's highlight line is
   0.98 too (`quality.toml: highlight_level`). The knee packs everything the lift pushes past `W`
   into the last few codes under 0.98; 0.98 × 255 = 249.9, so a pixel that lands on code 250 is
   counted as newly clipped, and the curve (+4) and the output sharpening after the knee move the
   rest across.
2. The knee's strength comes from the headroom alone,
   `clamp((0.9 - headroom_ev) * 45, 0, 40)`, times the style intensity (0.8 in these runs, so 32 at
   most). It does not know how far the lift goes past the headroom: the exposure rule lets the lift
   pass the headroom by up to 0.3 EV (trusting the knee), and the folder's brightness nudge adds up
   to 0.15 EV more after the rules (`consistency._MAX_BIAS_EV`; 6 of the 9 JPEG photos got 0.12 to
   0.15). With `kp = W·(1 − amount/200)` close to `W`, the compressed band is narrow, so highlight
   texture is flattened too (slope `2^ev · exp(−x)` deep in the tail).

**0034_dark (JPEG)**, RGB high clipping 3.6 times the budget, cleared only by `op:exposure`.
Headroom 0.197 EV; exposure 0.375 EV (rule 0.225, nudge 0.15); knee 25.3, so `kp` ≈ 0.925 gamma
(code 236). A source pixel at code 229 lands at about 247 after the knee, one at 244 at about 249;
the curve and sharpening carry them over. In the export 1.81 % of the frame is newly over 0.98,
86 % of it on codes 250 to 252, from source codes 224 to 244.

**0032_snow (JPEG)**, RGB and luma high clipping. Headroom 0.17 EV; exposure 0.301 EV; knee 26.3.
2.07 % of the frame newly over 0.98, 62 % of it on codes 250 to 252, from source codes 225 to 246.

The texture checks follow the same path: on 0010_snow, 0019_snow, 0030_snow and 0037_blue-sky the
weakest patch keeps 0.003 to 0.10 of its source contrast (the floor is 0.10).

## The change

A rule expression, not op math. With the run setting on, the knee's strength also grows with the
lift that goes past the headroom, the folder nudge counted at its largest:

```toml
# The knee follows the lift (F134 fix, run setting `knee_follows_lift`). The knee's strength also
# grows with how far the planned lift, plus the largest folder nudge (0.15 EV, which comes after the
# rules), goes past the highlight headroom: 200 per EV, at most 100. A wider knee leaves codes under
# the clip line for the curve and the sharpening, and keeps more texture in the compressed band.
[opt_in.knee_follows_lift.people.global]
highlight_rolloff = "if(pro_stats_valid > 0, clamp((0.9 - headroom_ev) * 45 + 200 * max(0, planned_exposure + 0.15 - headroom_ev), 0, 100), 0)"

[opt_in.knee_follows_lift.landscape.global]
highlight_rolloff = "if(pro_stats_valid > 0, clamp((0.9 - headroom_ev) * 45 + 200 * max(0, planned_exposure + 0.15 - headroom_ev), 0, 100), 0)"

[opt_in.knee_follows_lift.other.global]
highlight_rolloff = "if(pro_stats_valid > 0, clamp((0.9 - headroom_ev) * 45 + 200 * max(0, planned_exposure + 0.15 - headroom_ev), 0, 100), 0)"
```

**Bounds.** 0 to 100, the op's own range (`ops._RANGES["highlight_rolloff"]`); at 100 `kp` is half
of `W` in linear light (about 0.73 gamma). Where the lift plus 0.15 EV stays inside the headroom
the second term is 0 and the value is today's, except under 0.011 EV of headroom, where today's cap
of 40 becomes 40.5. Pixels under `kp` are untouched, as today. `planned_exposure` is the
intensity-scaled exposure the rules decider already exposes (`rules._eval_block`), and the style
intensity scales the result as it does today.

**Why it removes the mechanism.** A larger amount moves `kp` down and widens the band, so a pixel
lifted past `W` lands further under it: on 0034_dark the knee goes from 25.3 to 53.8, `kp` from code
236 to about 218, and the source codes 229 and 244 land near 241 and 245 instead of 247 and 249,
leaving 5 to 9 codes for the curve and the sharpening. The slope in the band rises, so texture
there keeps more of its contrast.

**What it does not cover.** A photo whose lift stays inside its headroom but is pushed over by
`whites` (0026_neutral: headroom 0.42, whites +3.1) is not changed; nor a highlight loss with no knee
at all (RAW 0001_dark: headroom 1.05 EV, knee 0). A nudge above 0.15 EV (the burst and timelapse
modes, up to 0.5, which keep their own headroom guard) is not counted. A guard on the brightness
nudge itself, as bursts and timelapse have (`consistency.py`), would be the other place to act; it
is Python, not a rule, and is left as a finding.

## The run setting

`knee_follows_lift`, a boolean, off. Read where the other opt-in rule sets are: its name joins
`pipeline._OPT_IN_RULES`, so `rules.load(path, enable=[...])` merges the three blocks only when it is
on. With it off no rule, look or pixel changes. Wiring as `measured_noise`: a field of `RunConfig`
in `contract.py`, a line in `configs/defaults.toml`, a `[setting.knee_follows_lift]` entry in
`configs/settings.toml` (label "Room under white after a lift", group `quality`, help "When the edit
brightens a photo with little room at the top, the brightest tones are eased down earlier, so they
keep their texture and do not turn pure white. Off: the brightest tones are held as before."), the
CLI flag `--knee-follows-lift` and its entry in `cli.py`'s key list and mapping, and the settings
snapshot.

## Tests

- No op changes, so no new math test; `tests/test_ops.py::test_identity_is_noop` (`apply_ops({})`
  returns its input) stays green, untouched.
- Golden test, `tests/test_rules.py`: with `enable=["knee_follows_lift"]`, `_eval_block` on the
  merged global block of each of `people`, `landscape`, `other` gives, for
  `pro_stats_valid = 1` and (`headroom_ev`, `planned_exposure`):
  (0.197, 0.225) → 67.235; (0.422, 0.167) → 21.51; (0.0, 0.3) → 100; (0.3, 0.0) → 27.0;
  (0.9, 0.0) → 0.0; and `pro_stats_valid = 0` → 0. Set `planned_exposure` through the block's own
  `exposure` key, as the existing `_eval_block` test does, or test the expression with the context
  given directly.
- Off is today: `load_rules(path)` without the setting has the same three `highlight_rolloff`
  strings as before, and none of the merged rules mention `knee_follows_lift`'s expression.
- The setting: `RunConfig().knee_follows_lift is False`; the CLI flag sets it; the settings schema
  snapshot updated.

## Files ticket 22 may touch

`src/autoedit/configs/rules.toml` (the three blocks above, after the `highlight_detail` blocks),
`src/autoedit/pipeline.py` (the name in `_OPT_IN_RULES`, nothing else), `src/autoedit/contract.py`,
`src/autoedit/cli.py`, `src/autoedit/configs/defaults.toml`, `src/autoedit/configs/settings.toml`,
`tests/snapshots/settings_schema.json`, `tests/test_rules.py`, `CHANGELOG.md`. Not `edit/ops.py`.

Proving command:
`PYTHONPATH=src python3 -m pytest tests/test_ops.py tests/test_ops_phase2.py tests/test_rules.py tests/test_settings_schema.py -q`.

## Acceptance for ticket 23

With `knee_follows_lift` on, against off, on `dolomites-jpeg` and `dolomites-raw` with the stub
(the folder runs, `tone_report.py --out`, `engine_report.py attribute --only-failing`):

- The photos blamed on `op:exposure` fail the check they were blamed for on half as many or fewer
  (JPEG: 9 → at most 4; RAW: 4 → at most 2; and the same rule over all `op:exposure` rows once the
  whole of both sets is attributed).
- No other check fails on more photos, set by set.
- The gate: `tone_report.py curated-dolomites-summer-2026/selected_raw --render --fail-on-regression
  --set knee_follows_lift=true` reports 0 dark made darker and 0 pushed into clipping.
- Seconds per photo within 5 % of off (the change is one rule; the knee does a little more work on
  the pixels between the new and the old `kp`).

## The prototype

From a copy of `out-engine/tree/f141/src` in `out-engine/attribution/fixproto/src`, with only the
three global `highlight_rolloff` rules of the copy's `rules.toml` replaced by the expression above
(the copy has no setting: its rules are the setting turned on). `.venv/bin/python`,
`AUTOEDIT_PROFILE=` empty, the stub, one worker. Each blamed photo rendered through
`batch._render_with` with the folder nudge and white balance nudge of its sidecar in the 110-photo
stub baseline, because a folder of 9 photos gets other nudges (ledger 04:57). The off renders from
`tree/f141` equal the baseline exports byte for byte (maximum difference 0 on all 9 JPEG photos).
Judged with `out-engine/tree/f134/scripts/tone_report.py --out`, the judge of ticket 03's `ships`
column.

| | Off | On |
|---|---|---|
| JPEG: photos failing an `op:exposure` check (of 9) | 9 | **3** (0026 high clipping, unchanged by design; 0030 and 0037 texture) |
| JPEG: RGB / luma high clipping, photos | 5 / 3 | 1 / 1 (0026) |
| JPEG: highlight texture loss, photos | 4 | 2 (retention 0.003 → 0.055, 0.053 → 0.088) |
| JPEG: other checks (RGB low clipping), photos | 2 | 2 |
| JPEG: dark made darker / pushed into clipping (`tone_report` flags) | 0 / 3 | 0 / 1 |
| RAW: photos failing an `op:exposure` check (of 4) | 4 | **1** (0001, no knee: headroom 1.05 EV) |
| RAW: other checks (RGB low clipping), photos | 2 | 2 |
| RAW: dark made darker / pushed into clipping | 0 / 0 | 0 / 0 |
| Seconds per JPEG photo (sidecar timing), median, machine heavily loaded | 3.5 | 3.4 |

On 0034_dark the frame newly over 0.98 goes from 1.81 % to 0.14 %, on 0032_snow from 2.07 % to
0.41 % (budget 0.5 %). What it costs in brightness: output mean −0.000 to −0.015, the 99th
percentile 0 to −0.04, the foreground median unchanged except on 0010_snow (0.903 → 0.868, a
snow foreground in the compressed band). The prototype meets its own acceptance on the blamed
photos (9 → 3, 4 → 1, no other check up, gate flags not up). Not run: the RAW `--render` gate over
the 110 RAW files, the folder runs of whole sets, SAM 3, a judged sheet; those are ticket 23's.
