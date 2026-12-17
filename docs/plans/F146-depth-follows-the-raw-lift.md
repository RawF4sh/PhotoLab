# F146. Depth follows the RAW lift (M)

Status: built 2026-12-16 and **on by default** by the owner's vote (O25). Follows [F131](F131-engine-programme.md),
F133 and owner votes O1 and O2 ([ticket 57](F131-tickets/57-owner-votes.md)).

## Gap

A RAW export comes out about 1.3 stops darker than the camera's own picture (median on 110 files).
The run setting `raw_mode = "preview_ev_headroom"` closes about half of that by lifting the picture
at decode, as far as its highlights allow. Judges called the result "too flat".

The cause is in the rules. `curve` gives a lifted picture its depth back: it grows with the exposure
the rules plan (`planned_exposure`). The decode lift comes before the statistics, so the rules see a
picture that needs less exposure and add less curve. Nothing tells them a lift was made.

## Change

- `GlobalStats.decode_ev`: the stops the decode lifted by. 0 for `raw_mode = "none"`, for the modes
  that do not lift and for every file that is not RAW. Never negative.
- `rules.toml`, scenes people, landscape and other: `curve` reads `planned_exposure + decode_ev`.
  The night and recipe rules are as they were.
- `contrast` is not told. It fades out when little highlight headroom is left, and a lifted picture
  has little: see "Contrast, tried and taken out".
- The AI refine's request does not carry the new number: the request is unchanged.
- `raw_mode` is `preview_ev_headroom` by default, in `defaults.toml` and `RunConfig`.
- **A RAW file that gets no lift keeps today's decode, bit for bit** (`imageio._LIFT_CURVE_EV`). See "What the
  flip turned up".
- "Recover blown highlights" used to be skipped under every lifting mode, so the new default would have switched
  it off in silence. A photo that gets no lift is now developed and recovered as under `none`.

JPEGs, and RAW files without a lift, do not change. `--raw-mode none` gives every RAW file its old result.

## Measured

On the 24 photos of the blind sheets (stub finder), medians in 8-bit levels:

| Version | 5 % | 50 % | 95 % | Middle half | 5 % to 95 % | EV against the camera |
|---|---|---|---|---|---|---|
| Today | 34 | 89 | 183 | 73 | 145 | −1.23 |
| Lift, rules as they were | 52 | 109 | 207 | 74 | 147 | −0.61 |
| **Lift, `curve` told** | 51 | 109 | 212 | 78 | 154 | −0.65 |
| Lift, `contrast` told too | 49 | 109 | 212 | 78 | 157 | −0.66 |
| Camera | 47 | 138 | 229 | 85 | 169 | 0 |

**The finished exports, at full size.** The 53 of 110 RAW files that have room for a lift (stub; `tone_report.py --out`):

| | EV against the camera | 10 % to 90 % of the tones | Fail a check | Pushed into clipping |
|---|---|---|---|---|
| Today | −1.37 | 0.403 | 11 | 0 |
| Lift, rules as they were | −0.44 | 0.430 | 16 | 1 |
| Lift, `curve` told half | −0.49 | 0.457 | 19 | 1 |
| **Lift, `curve` told** | −0.49 | 0.482 | 22 | 1 |
| Lift, `contrast` told too | −0.43 | 0.498 | 30 | 9 |

The lift swaps faults: crushed blacks go from 8 to 0 and clipping in one colour channel comes from 0 to 20. Judges did
not name it. [F145](F145-repair-where-it-fails.md) could repair such places, but nobody could see the repair, so it was not built.

**The gate**, on all 110 RAW files (stub, `tone_report.py --render`): 0 made darker and 0 pushed into clipping in every
row. It renders a reduced picture and blends a failing photo back before it scores it (`quality_runner.render_safe`). The
product does not do that, so the table above, read from finished exports, is the one that counts. Default exports are
byte-identical on the pinned photos (14).

| In the gate | EV against the camera | 10 % to 90 % of the tones | Blended back by the gate |
|---|---|---|---|
| Today | −1.33 | 0.488 | 12 |
| Lift, `curve` told | −0.83 | 0.494 | 25 (24 of them keep 75 % of the edit) |
| The same with F145's repair (a private copy) | −0.77 | 0.504 | 11 |

**Blind sheet** (SAM 3, 24 RAW files lifted 0.21 to 1.54 EV; one Opus judge on the sheet as drawn,
another on the same sheet with every pair swapped; the lift is the only difference):
**41 better, 6 worse, 1 same**. By side: 23 to 1 as A, 18 to 5 as B. 18 of the 24 photos won with both judges. One lost
with both, a dusk sky that came out pale. The other losses name a hazy meadow, flatter clouds and flatter rock.

### Contrast, tried and taken out

The first version told `contrast` of the lift too. It won its own blind sheets (40 better, 7 worse,
1 same), and the tone gate read 0 and 0, because the gate renders a reduced picture and blends failing photos back. The full-size
exports did not: 9 of 110 went over the clipping budget, against 0 today. The fade is there to
protect the highlights, and the lift does not give them room. **The gate is not enough for a
change that lifts: run `tone_report.py --out` on the finished exports too.**

## Side bias in blind sheets

Two judges given near-identical pairs voted for side A, not for an edit. Every sheet is now read by
side as well as in total, and a candidate counts as better only when it wins on both sides.
Reading the earlier sheets again: the bundle of ticket 16 holds (18 to 6 as A, 14 to 10 as B), and
so do the noise crops. The sheets behind vote O2 do not: the bundle without the lift won 11 to 4 as
A and lost 2 to 18 as B. They show no clear winner in either direction, so "keep it off" rests on
having no evidence for it, not on evidence against it.

## The stronger shadow lift (O24): leave it off

The `shadows_ev` factor at 1.0 instead of 0.5. Its gate reads 0 and 0 on 110 RAW files, and its EV against the camera moves
from −1.33 to −1.31. On 24 photos spread over the whole range of change, the totals read 26 better, 12 worse, 10 same,
and mean nothing: 23 to 0 as A, 3 to 12 as B. The same sheet with every pair swapped went 7 to 0
as A and 0 to 9 as B. Between those two judges 14 of 24 photos changed their winner, 1 chose the
stronger lift twice and none chose today's twice. The earlier 11 of 12 came from the 12 photos that change most. The
difference is too small to see on an ordinary photo, so it is not worth a vote.

## Decisions taken without the owner

| # | Decision | Why | Undo |
|---|---|---|---|
| 1 | The rules are told the lift for every lifting `raw_mode`, with no setting of their own | With no lift they are today's rules; a second switch would only offer the flat version | Remove `decode_ev` from the three `curve` lines of `rules.toml` |
| 2 | `curve` alone, at full strength | `contrast` clips; half strength saves 3 failing exports and gives up half of the depth | `0.5 * decode_ev` in the three `curve` lines |
| 3 | A RAW file without a lift keeps the old tone curve; the new one comes in over the first 0.2 stops | It greyed night skies and changed photos the owner was told would not change | `_LIFT_CURVE_EV = 0` in `imageio.py` |

## The owner's vote

**O25, 2026-12-16: yes.** A RAW file is lifted toward the camera's brightness by default.

## What the flip turned up

The lift modes encode with the sRGB curve, the plain decode with libraw's own, which keeps the shadows darker. So
the mode also changed every RAW file it did **not** lift: 57 of the 110, by 9 levels on average and 13 in the
shadows. No sheet had shown one. On 18 night files, 14 without any lift, it took the median from 0.63 to 1.39
stops brighter than the camera, with grey skies and visible noise.

Now a photo without a lift keeps libraw's curve, and the sRGB curve comes in over the first 0.2 stops of lift, so two
near frames of a burst stay near. Photos lifted 0.2 stops or more are what the judges saw (0.21 and up).

Finished exports of every RAW file in the programme's sets, whole folders, stub backend, `--raw-mode none`
against the new default:

| Set | RAW files | Lifted | EV against the camera, lifted files | Failing exports, whole set | Pushed over the clipping limit |
|---|---|---|---|---|---|
| Night | 18 | 4 | 0.56 → 0.91 | 9 → 9 | 0 → 0 |
| Other cameras (raw-playraw) | 29 | 15 | −0.23 → 0.40 | 9 → 11 | 0 → 0 |
| Swiss | 53 | 24 | −0.44 → 0.09 | 4 → 6 | 0 → 0 |
| Dolomites | 110 | 53 | −1.37 → −0.45 | 21 → 35 | 0 → 2 |
| Open files, many cameras (raw-opens) | 88 | 34 | −0.87 → −0.17 | 36 → 43 | 0 → 0 |
| **All** | **298** | **130** | **−0.93 → −0.13** | **79 → 104** | **0 → 2** |

- The 168 files without a lift export byte for byte as before.
- 35 exports fail a pixel check that passed, 10 pass one that failed. Crushed single channels fall from 62 to
  32 and crushed blacks from 23 to 8. Single-channel highlight clipping rises from 15 to 69.
- The two over the limit are snow scenes: 0.5 % and 1.4 % of the picture. A dark photo made darker: 1 → 0.
- 12 files end up more than 0.3 EV brighter than the camera that were not before. 13 that already were, the four
  lifted night files among them, go further. `--raw-mode none` is the way back for a photo like that.
- The Dolomites row differs a little from the 11 → 22 above: that run held only the 53 lifted files, and
  folder matching moves a photo by some hundredths of a stop when the whole shoot is there.
