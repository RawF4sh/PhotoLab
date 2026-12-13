# F70. A Style saved from your own edits

Status: built 2026-12-04 in the unattended run: done, off by default; open: the owner's blind sheet
(see "Result"). The spec was written without an owner answer; see "Decisions".
The design ran as a prototype on a scratch copy before this spec was written: its tests on both
Pythons, both full suites, the default stub run byte for byte, 24 single-line
reversions, and a walk of the app in a browser with the stub. Size M. Plan entry:
[FEATURE_PLAN.md](../FEATURE_PLAN.md), section F70.

## Goal

The glossary names a Style "saved by the user from their own fine-tuned edits". It does not
exist. A user can save a look (slider values), accept a habit as a look (F27) or save a Recipe
(F56). None holds a goal per scene.

After F70:

1. **Saving.** `autoedit style save NAME ORIGINALS FINISHED` pairs two folders by file name, as
   `autoedit dataset` pairs them. In the app, Tools › Your style › **Save a Style from your
   finished photos** takes the same two folders, or the photos of one folder that were finished
   in Photo editor. Each finished photo and Simple's edit of its original are measured on the
   same pixels, per part of the picture (the frame, the sky, the land), the way the pairs mode
   measures a pair. The photos are grouped by the scene Auto reads from the original.
2. **What is written.** One goal table per scene that has at least `[save] min_photos` (12)
   photos, into the profile's `targets.toml`, and the Style into its `styles.toml`. Numbers, the
   label the user typed and the tables' names. No pixels, no file names.
3. **Using it.** `--style NAME`, `autoedit styles`, and **Local style** in Photo editor and
   Automatic edit list the Style beside Simple and Auto. A photo of a scene the Style has a goal
   for is fitted to that goal inside Auto's limits, fault checks and strength. A photo of any
   other scene is edited as Auto edits it, and the sidecar and Photo editor say so.
4. **Deleting.** `autoedit style delete NAME`, and **Delete** beside the Style in Tools.

### What does not change for someone who never saves a Style

- `autoedit run` with its defaults writes the same bytes. Measured on the prototype: the two
  photos of `test-corpus/` have the same SHA-256 before and after.
- Simple and Auto make the same pixels and write the same sidecar keys. The two new keys of the
  Auto record (`own`, `note`) and the new key of a job item (`style`) are written only under a
  saved Style. `/local-styles` answers the same rows.
- No new dependency, no new route, no new run setting. New are a `[save]` table in `style.toml`,
  two subcommands of `autoedit style`, two tools behind the existing Tools route and one form.

Four things do change for everyone, and each is a refusal or a repair:

- A profile's `styles.toml` or `targets.toml` larger than 256 kB is refused unread. A saved Style
  with one scene is about 500 bytes.
- A `styles.toml` with a value of the wrong kind (`limits = 5`, a style that is not a table) is
  refused with a message. It was a traceback.
- The Tools page no longer shows the word "null" under Your style and under a tool's result
  that names no file.
- A run that names a style no table holds, such as a saved Style deleted since, is edited as
  Simple. It ran the natural look with the generic things to find (added after the walk, see
  "Result").

## Built now, without a released scene

The plan entry lets F70 wait for Auto's first released scene: "A release is the proof that a goal
and the fit beat Simple by eye." No scene is released, and all five of Auto's scenes still name
the one table `auto_landscape`. F70 is built now, in a way that needs no release:

- **Nothing is on by default.** A saved Style exists only after someone saves one, and it runs
  only where it is chosen by name.
- **A goal of the Style's own is used without a release.** Auto's release gate keeps a goal that
  nobody chose away from a user. This goal the user made and chose. `AutoPhoto.select` passes it
  (`own or released or preview`). Its proof is the owner's blind sheet, and until that vote F70's
  status is `done, off by default`.
- **A scene without a goal of its own is Auto, gate and all.** Today that is Simple, with two
  notes in the sidecar and in Photo editor: "Mine has no goal of its own for twilight." and "Auto
  is not ready for twilight. Used Simple."
- **What a release adds later, with no change of code:** for a scene the Style has no goal for,
  Auto's goal in place of Simple. The plan entry's "uses Auto's goal and says so" becomes true
  scene by scene as Auto is released. A test shows it today through Auto's preview switch
  (`auto_unreleased`).
- Auto's limits, strength rule and fault checks exist and run today under the preview switch.
  A saved Style uses them as they are.

## Decisions

### The question the plan left to the spec: ranges, or the user's median move

**A goal stays a range, in the format Auto's goals have. The range of a measure that the user
carries one way starts at the user's median, and a saved Style's own goals bring a photo to the
near edge of a range.** A photo that falls short of where the user's edits usually end is brought
to the median of where they end. The user's median is held as a place, not as a move.

The grounds, in the order they were read:

1. **F63's record** ([F63](F63-why-each-control-stopped.md)) says what the fit does with a range.
   "Brightness is delivered: 90 to 99 % of the way for the frame, the sky and the land." "Colour
   is held by the controls' limits, not by the search." "A measure inside its range is held where
   it started, at a price." So the fit reaches a place it is asked for, and a wide range asks
   nothing of most photos.
2. **Ticket 30 of F62** ([ticket 30](F62-tickets/30-daylight-needs-a-goal-of-its-own.md)) says
   what editors' pairs hold. "The direction is steady. Against Simple's render of the same photo,
   the editor's frame is brighter on 15 of 16". "Where the edits end is not steady." "A goal made
   of ranges holds where good edits end. It cannot hold that every one of them went brighter."
   Its way 6, the editors' median move beyond Simple, closed 6 % of the distance where the bolder
   third (way 5) closed 9 %, with the fit delivering "a median of 32 % of the asked rise in
   brightness". The ticket closes it: "A goal that holds a move and not a range (way 6). It is a
   change to what a goal is, and its prototype misses the bar."
3. **So:** not a goal that holds a move. That changes what a goal is and what the fit does, and
   its prototype missed the bar. Not the plain range either: it is wide and asks little, which
   the measurement below shows again. The range that starts at the median keeps the format, the
   fit and every check, and it asks for the move wherever the direction is steady.
4. **The direction is read against Simple's edit of the same original**, not against the
   original. The fit starts from Simple, so a move Simple already makes must not be counted as
   the user's. A test saves a Style from Simple's own renders of dark originals: Simple lifts the
   frame's brightness by more than 0.05, and no measure counts a move above 0.005.

**The rule** (`style_save.band`). For one measure of one part of the picture, over the photos of
one scene: `after` is the finished photo, `before` is Simple's edit of its original.

- The range is the 10th to the 90th percentile of `after` (`[save] band`).
- When `after - before > min_move` (0.01) on at least `min_share` (70 %) of the photos, the range
  starts at the median of `after`. When `before - after > min_move` on that share, it ends there.
- The Style's table holds `aim` (`[save] aim`, 0): a photo outside a range is brought to the
  range's near edge. Auto's own goals keep Auto's aim, the middle of the range.

**Measured** on made-up frames with the stub, with the prototype's final code. Fourteen pairs of
one scene, ten fresh frames. Each number is the median visible distance (mean colour difference
in Oklab, times 100) between a render and the user's usual edit of the fresh frame. Lower is
nearer. "The rule" is the default. The other columns change one setting each. The script that
made the tables ran in the scratch copy and is not part of the change. Test 6 holds its first
finding.

Originals that are alike:

| The user's edits | Simple | The rule | The rule, aim 0.5 | The plain range | The rule, band 25 to 75 | The rule nearer than Simple |
|---|---|---|---|---|---|---|
| the same move, +0.6 EV | 5.33 | 3.66 | 2.35 | 5.22 | 3.66 | 10 of 10 |
| moves that differ, 0 to +1.2 EV | 5.33 | 2.40 | 2.00 | 5.22 | 2.43 | 10 of 10 |
| one place, the frame's median at 0.42 | 8.93 | 4.57 | 4.53 | 4.81 | 4.56 | 10 of 10 |
| darker, −0.35 EV | 6.71 | 2.78 | 3.25 | 2.24 | 2.74 | 10 of 10 |
| nothing beyond Simple | 0.00 | 1.54 | 2.08 | 1.54 | 1.76 | 0 of 10 |

Originals up to one stop apart (each frame darkened by 0 to 1 EV):

| The user's edits | Simple | The rule | The rule, aim 0.5 | The plain range | The rule, band 25 to 75 | The rule nearer than Simple |
|---|---|---|---|---|---|---|
| the same move, +0.6 EV | 3.71 | 3.81 | 2.56 | 3.65 | 3.81 | 7 of 10 |
| moves that differ, 0 to +1.2 EV | 3.71 | 3.86 | 3.91 | 3.63 | 3.90 | 7 of 10 |
| one place, the frame's median at 0.42 | 11.54 | 5.27 | 4.80 | 5.42 | 5.27 | 10 of 10 |
| darker, −0.35 EV | 7.34 | 3.21 | 4.23 | 2.32 | 3.21 | 10 of 10 |
| nothing beyond Simple | 0.00 | 0.96 | 0.95 | 0.96 | 1.10 | 0 of 10 |

What the tables say:

- **The rule against the plain range.** With originals that are alike, the plain range leaves a
  brightening user where Simple is (5.22 against 5.33) and the rule halves the distance (3.66
  and 2.40). That is the wide range of ticket 30, and the rule's reason. Elsewhere the two lie
  within 0.3, except for the user who goes darker, where the plain range is nearer by 0.5 to 0.9.
- **A user who ends in one place, or goes darker, is served on every frame** of both sets.
- **A user who adds one fixed step to originals a stop apart is not served.** The Style's median
  distance is Simple's (3.81 against 3.71), and it is nearer on 7 of 10 frames. The results
  vary as the originals do, the range is wide, and the fit's record says of the frame's
  brightness "inside" on 5 frames and "no gain" on 5. A goal holds where edits end. It cannot
  hold a step. This is ticket 30's finding for one user, and the limit of this design.
- **The aim is not decided by these frames.** Of the ten rows, 0.5 is nearer in four (the
  brightening users), 0 in three (the darker user, and the user who adds nothing), and three are
  level. Under 0.5 a photo is brought past the user's median, toward the bolder edits. It lands
  nearer for the brightening users because Auto's clipping guard stops the fit short: the fit's
  record reads "clipping" for the frame's brightness on 10 of 10 alike frames. Zero is taken for
  three reasons. The median is the best single guess of where this user's edit of a photo ends.
  A Style then never carries a photo past the user's usual result. And a Style saved from edits
  that add nothing to Simple stays as near to Simple as the range allows.
- **A Style saved from Simple's own renders is not Simple** (0.96 and 1.54). The range leaves
  the outer tenth of the photos on each side outside, and those are pulled to its edge.
- **The band matters little:** 25 to 75 lies within 0.25 of 10 to 90 in every row.

An earlier run scaled every frame so that the brightest ones sat at the clipping point. There
the fit's record says "clipping" for the brightness of the frames looked at, and no way of
writing the goal came nearer than Simple by more than 0.2 for the three brightening users.
Limits and fault checks are Auto's, and they hold a saved Style back as they hold Auto.

### Decisions taken without the owner

The owner is away ([UNATTENDED_RUN.md](../UNATTENDED_RUN.md)). Each of these is the owner's to
change, and each line names the change that reverses it.

| Decision | Taken | Reverse it by |
|---|---|---|
| Photos a scene needs for a goal of its own | 12, the plan's proposal and F27's bar for a habit | `min_photos` in `[save]` of `style.toml` (a profile may hold its own) |
| Ranges, or the user's median move | Ranges that start at the median where the direction is steady | `min_move = 1` in `[save]`: every range is then the plain range. No code |
| The range's two percentiles | 10 and 90 | `band` in `[save]` |
| When a direction counts as steady | On 70 % of a scene's photos (F27's share), by more than 0.01 | `min_share`, `min_move` in `[save]` |
| Where a photo outside a range is brought | The near edge (`aim = 0.0`) | `aim = 0.5` in `[save]` for new saves, or the `aim` line of a saved Style's table |
| What a move is counted from | Simple's edit of the original | One line of `style_save.measure`: measure `before` in place of `np.clip(start, 0, 1)` |
| A goal of the user's own before Auto is released for the scene | Used | Drop `own or` in `AutoPhoto.select`: the Style then waits for Auto, scene by scene |
| Status after the build | `done, off by default`; the blind sheet stays open | — |
| A batch under a saved Style | Each photo is fitted on its own. Shoots stay Auto's | The style condition in `consistency.plan`, and then a style in the app's shoot receipts (not built) |
| What a goal measures | The measures of Auto's own goal table | The lists of `[save.measures]` |
| Saving under a name that is already a saved Style | Replaces it and says so | — |
| What "finished in Photo editor" means | The photo's saved state holds a change of the photographer's own, and an export that no later change outdated | The tuple `_HAND` in `web/tools_jobs.py` |
| Measuring in the app | With the region finder in use, holding the inference lock: previews wait | — |
| The size cap of a profile's `styles.toml` and `targets.toml` | 256 kB | The two entries of `paths._MAX_OVERLAY` |
| `scripts/pair_goals.py` | Moved to `autoedit/pair_goals.py`, no copy left behind | — |
| A run that names a style no table holds, such as a saved Style deleted since | Edited as Simple (taken after the walk; see "Result") | `styles.style_for` returning `Style(name=name or "natural")` again |

### Left out

- **A goal that holds a move** (ticket 30's way 6). It would serve the user who adds one fixed
  step. It changes what a goal is and what the fit does. If the owner's blind sheet fails, this
  is the next thing to plan, as a feature of its own.
- **People and other scenes.** "Landscape scenes first": a Style holds goals for Auto's five
  scenes (`landscape`, `sunset`, `twilight`, `daylight`, `mist`). A photo of people is Simple
  under a saved Style, as it is under Auto.
- **A shoot under a saved Style.** See the table.
- **A Style as a file to give away.** A profile can be copied by hand, which is why both files
  are checked as a look file is (F28). An export and import of their own can follow.
- **Adding photos to a saved Style.** A save measures its pairs and replaces. The measurements
  are not kept, so that only goals are written.
- **A Style from the history of F27.** The history holds slider changes, not finished pixels.
- **A note when a run names a style that does not exist.** See "Found on the way".

## Design

### What ran before this spec

A scratch copy of the working tree (HEAD `64fee2d` plus F69's uncommitted files) carried the
whole change. On its final state:

- `tests/test_style_save.py`: 24 tests pass under the system Python with pytest and under
  `.venv/bin/python tests/run_all.py`.
- Both full suites: 1528 passed, 0 failed, 5 skipped under the system Python (the untouched tree:
  1504 passed, 5 skipped), 1533 passed, 0 failed under `.venv/bin/python`.
- `autoedit run ./test-corpus OUT --backend stub`: both JPEGs byte-identical to the untouched
  tree's. On the session's machine their SHA-256 start `3e44a07cab28` and `0061bac652df`.
- Reversions: each of 24 single-line removals made the test named for it fail (the table under "Tests").
- The two node harness cases fail when their page change is taken out.
- A walk of the app with the stub, on a frozen copy: see "The walk". Its steps 1 to 9 ran on
  the code as it stood before the aim became a setting and before the two "null" repairs. Steps
  1, 2, 4 and 9 ran again on the final code.

The reference code below is that code. A Builder types it in as it stands. Checked: this spec's
own diffs and whole files, applied to the untouched tree with the three caller lines of section
2, give the prototype's tree file for file.

### 1. What a saved Style is

Two tables in the profile, written by `style_save.write`. This is what the walk's twelve made-up
pairs gave, with the stub:

```toml
# styles.toml
[mine]
label = "Mine"
aim = 0.0

[mine.targets]
daylight = "mine_daylight"
```

```toml
# targets.toml
[mine_daylight.meta]
photos = 12

[mine_daylight.global]
p50 = [0.39846, 0.42412]
p99 = [0.79561, 0.82475]
interquartile = [0.38299, 0.42923]
chroma = [0.26633, 0.28575]
highlight_warmth = [-0.30085, -0.26742]
shadow_warmth = [0.18542, 0.20402]

[mine_daylight.sky]
p50 = [0.74575, 0.77517]
highlight_warmth = [-0.28776, -0.24833]
chroma = [0.28641, 0.30417]

[mine_daylight.land]
p50 = [0.3678, 0.40001]
chroma = [0.25047, 0.28113]
```

The goal table is the format of Auto's goals, so the fit reads it unchanged. `styles.style_for`
turns the Style into Auto with these goals: `replace(auto, name, label, targets, fallback =
Auto's goals, own_aim)`. Limits, pull, strength, intent and run defaults are Auto's. The look,
the things to find and the brief are Simple's, as they are for Auto.

A style of a profile that holds `targets` under another name than `auto` is a saved Style. That
is how the loader, the catalog, the command line and the page tell one.

### 2. `pair_goals` moves into the package

`git mv scripts/pair_goals.py src/autoedit/pair_goals.py`, then:

```diff
--- a/scripts/pair_goals.py
+++ b/src/autoedit/pair_goals.py
@@ -6,10 +6,10 @@
 import numpy as np
 from PIL import Image as PILImage
 
-from autoedit.edit import style_target
-from autoedit.edit.oklab import linear_to_oklab
-from autoedit.edit.ops import OP_BOUNDS, apply_ops
-from autoedit.imageio import Image, srgb_to_linear
+from .edit import style_target
+from .edit.oklab import linear_to_oklab
+from .edit.ops import OP_BOUNDS, apply_ops
+from .imageio import Image, srgb_to_linear
 
 SCENES = ("sunset", "twilight", "daylight", "mist")
 REGIONS = ("sky", "land", "water", "mountain")
@@ -131,8 +131,9 @@
     return settings
 
 
-def measure_pair(before, after, masks):
-    """Use the same mask on both sides. Never substitute whole-image stats for a missing region."""
+def measure_pair(before, after, masks, controls=True):
+    """Use the same mask on both sides. Never substitute whole-image stats for a missing region.
+    `controls=False` leaves out the slider estimate, which only the limits of `summarize` read."""
     distance = np.linalg.norm(linear_to_oklab(srgb_to_linear(after)) -
                               linear_to_oklab(srgb_to_linear(before)), axis=2)
     regions = {}
@@ -141,7 +142,7 @@
             continue
         a, b = style_target.features(before, mask), style_target.features(after, mask)
         regions[region] = {"before": a, "after": b, "change": {k: b[k] - a[k] for k in a},
-                           "controls": infer_controls(before, after, mask)}
+                           "controls": infer_controls(before, after, mask) if controls else {}}
     return {"distance": float(distance.mean() * 100), "regions": regions}
 
 
```

`controls=False` skips the slider estimate, which takes most of a pair's time and which only the
limits of `summarize` read.

Its callers, one line each:

- `scripts/auto_pairs.py` and `scripts/style_target.py`: `import pair_goals` becomes
  `from autoedit import pair_goals`, beside the file's other `autoedit` imports.
- `tests/test_style_target.py`, three places: `from pair_goals import …` becomes
  `from autoedit.pair_goals import …`.
- `scripts/playraw_pairs.py` reaches it through `auto_pairs.pair_goals` and does not change.

No copy stays in `scripts/`. `docs/plans/F65-autos-time-per-photo.md` and ticket 30 name the old
path; they are records of finished work and stay as they are. `installer/autoedit.spec` collects
the package's submodules, so no F69 file changes.

### 3. The loaders: what a profile file may say

A profile file can come from someone else. A saved Style is therefore checked whole, the way a
look file is (F28): known keys only, a plain name, finite numbers inside fixed limits. The limits
are constants in the code, not a config file that a profile could loosen. The rest of a profile's
`styles.toml` keeps the checks it had.

`src/autoedit/styles.py`:

```diff
--- a/src/autoedit/styles.py
+++ b/src/autoedit/styles.py
@@ -3,8 +3,20 @@
 from __future__ import annotations
 
 import math
+import re
 import tomllib
 from dataclasses import dataclass, field, replace
+
+# A Style saved from the user's own edits (F70) is two tables of a profile: [NAME] in styles.toml
+# and its goals in targets.toml. A profile file can come from someone else, so every key and value
+# of a saved Style is checked and an unknown one refuses the file, as a look file does (F28). The
+# limits are constants here, not a config file a profile could loosen.
+SAVED_NAME = re.compile(r"[a-z0-9_]{1,40}")
+SAVED_KEYS = ("label", "targets", "aim")
+RESERVED = ("auto", "natural", "standard", "simple")
+GOAL_SCENES = ("landscape", "sunset", "twilight", "daylight", "mist")    # the scenes Auto has goals for
+MAX_LABEL = 40
+MAX_AIM = 0.5       # an aim lies between a range's near edge (0) and its middle
 
 
 @dataclass
@@ -16,6 +28,8 @@
     label: str = ""
     target: str = ""
     targets: dict[str, str] = field(default_factory=dict)
+    fallback: dict[str, str] = field(default_factory=dict)   # a saved Style (F70): Auto's goals, for the scenes it has none for
+    own_aim: float = 0.0     # a saved Style (F70): the aim of its own goals; `aim` stays Auto's, for the goals it borrows
     pull: float = 0.0
     aim: float = 0.0
     limits: dict = field(default_factory=dict)
@@ -33,6 +47,13 @@
 
 
 def load_styles(path: str) -> dict[str, Style]:
+    try:
+        return _load_styles(path)
+    except (TypeError, AttributeError):     # a value of the wrong kind, such as limits = 5 or concepts = 1
+        raise ValueError("styles.toml: a value has the wrong type") from None
+
+
+def _load_styles(path: str) -> dict[str, Style]:
     from .edit.ops import OP_BOUNDS             # here, not at the top: importing this module stays light
     from .edit.style_target import CONTROLS
 
@@ -40,10 +61,14 @@
         data = tomllib.load(fh)
     out = {}
     for name, body in data.items():
+        if not isinstance(body, dict):
+            raise ValueError(f"{str(name)[:40]!r}: a style must be a table")
         targets = body.get("targets", {})
-        if (not isinstance(targets, dict) or (targets and (name != "auto" or "landscape" not in targets))
+        if (not isinstance(targets, dict) or (name == "auto" and targets and "landscape" not in targets)
                 or any(not isinstance(v, str) or not v for v in targets.values())):
-            raise ValueError(f"{name}: expected Auto target names indexed by scene")
+            raise ValueError(f"{str(name)[:40]!r}: expected target names indexed by scene")
+        if targets and name != "auto":
+            _check_saved(name, body)
         limits = dict(body.get("limits", {}))
         bounds = {"exposure": 3, "shadows_ev": 2, "chroma": .90, "lights_ev": 3}
         for control in CONTROLS.values():
@@ -73,21 +98,50 @@
         out[name] = Style(
             name=name, look=str(body.get("look", "natural")), concepts=list(body.get("concepts", [])),
             brief=str(body.get("brief", "")), label=str(body.get("label", "")), target=str(body.get("target", "")),
-            targets=dict(targets), pull=_number(body.get("pull", 0), 0, 1, "pull"), aim=_number(body.get("aim", 0), 0, .5, "aim"), limits=limits, intent=intent,
+            targets=dict(targets), pull=_number(body.get("pull", 0), 0, 1, "pull"), aim=_number(body.get("aim", 0), 0, MAX_AIM, "aim"), limits=limits, intent=intent,
             tested=body.get("tested", False), available=body.get("available", True),
             run=run, moves=body.get("moves", {}),
         )
     return out
 
 
+def _check_saved(name, body):
+    """A saved Style holds a label, its goals and, if it likes, an aim: limits, strength and checks are Auto's."""
+    shown = repr(str(name)[:40])
+    if not isinstance(name, str) or not SAVED_NAME.fullmatch(name) or name in RESERVED:
+        raise ValueError(f"saved style {shown}: use 1 to 40 lowercase letters, digits and underscores, "
+                         f"and none of {', '.join(RESERVED)}")
+    unknown = [key for key in body if key not in SAVED_KEYS]
+    if unknown:
+        raise ValueError(f"saved style {shown}: unknown key {str(unknown[0])[:40]!r}; a saved style holds "
+                         f"{', '.join(SAVED_KEYS)} only")
+    label = body.get("label")
+    if not (isinstance(label, str) and label.strip() and len(label) <= MAX_LABEL and label.isprintable()):
+        raise ValueError(f"saved style {shown}: label must be one line of text, at most {MAX_LABEL} characters")
+    for scene, table in body["targets"].items():
+        if scene not in GOAL_SCENES or table != f"{name}_{scene}":
+            raise ValueError(f"saved style {shown}: a goal belongs to one of {', '.join(GOAL_SCENES)} "
+                             f"and its table is named {name}_SCENE")
+
+
 def style_for(name: str | None, styles: dict[str, Style]) -> Style:
     if name == "standard":
         name = "natural"   # same processing, including a user's existing natural style overrides
-    if name == "auto" and name in styles and styles[name].targets:
+    style = styles.get(name) if name else None
+    if style is not None and style.targets:
         simple = styles.get("natural", Style("natural"))
-        return replace(styles[name], brief=simple.brief, look=simple.look, concepts=simple.concepts)
-    if name and name in styles:
-        return styles[name]
+        if name != "auto":
+            # A saved Style (F70) is Auto with goals of its own: limits, strength and checks stay Auto's.
+            auto = styles.get("auto")
+            if auto is None or not auto.targets:
+                raise ValueError(f"{name}: a saved style needs Auto, and this styles.toml has no [auto] goals")
+            # Its own goals aim at the near edge of a range unless its table says otherwise: a photo short
+            # of where the user's edits end is brought there, and no further.
+            style = replace(auto, name=name, label=style.label, targets=style.targets, fallback=auto.targets,
+                            own_aim=style.aim)
+        return replace(style, brief=simple.brief, look=simple.look, concepts=simple.concepts)
+    if style is not None:
+        return style
-    return Style(name=name or "natural")
+    # No name, or one no table holds, such as a saved Style deleted since (F70): the photo is edited
+    # as Simple, which Photo editor shows for it.
+    return styles.get("natural", Style("natural"))
 
 
@@ -98,8 +152,9 @@
 
 
 def local_catalog(styles, candidates=False):
+    """`saved`: a Style saved from the user's edits (F70). The page gives it Auto's strength range and lists it for deleting."""
     rows = [{"id": "standard", "label": "Simple", "tested": True}]
-    rows.extend({"id": s.name, "label": s.label, "tested": s.tested}
+    rows.extend({"id": s.name, "label": s.label, "tested": s.tested, **({"saved": True} if s.targets and s.name != "auto" else {})}
                 for s in styles.values() if s.label and s.available and (s.targets or s.tested or candidates))
     return rows
 
@@ -161,6 +216,8 @@
     strength: float
     fallback: str
     direct: bool = False
+    own: bool = False       # the goal is a saved Style's own (F70)
+    note: str = ""          # a saved Style without a goal of its own for this scene says so
 
     @classmethod
     def select(cls, detected, style, cfg, requested, preview, retry=None, shoot=None):
@@ -171,23 +228,30 @@
             scene = shoot["scene"]
             reason += f"; shoot agrees on {scene}"
         options = cfg["scene"].get(scene) if detected.name == "landscape" else None
+        # A saved Style (F70) uses its own goal without a release: the user chose it. For every
+        # other scene it is Auto, released or not.
+        own = bool(options) and bool(style.fallback) and scene in style.targets
+        note = f"{style.label} has no goal of its own for {scene}." if style.fallback and not own else ""
         released = bool(options and options["released"])
         strength = requested if retry is None else min(requested, retry)
         if scene == "landscape":
             strength *= cfg["auto"]["fallback_strength"]
         fallback = ""
         target = ""
-        if not options or not (released or preview):
+        if not options or not (own or released or preview):
             fallback = f"Auto is not ready for {scene}. Used Simple."
         elif strength <= 0:
             fallback = "Auto at zero strength uses Simple."
         else:
-            target = style.targets.get(scene, style.targets["landscape"])
+            goals = style.targets if own or not style.fallback else style.fallback
+            target = goals[scene] if scene in goals else goals["landscape"]
         return cls(scene, reason, detected.confidence, released, target, requested,
-                   strength if target else 0.0, fallback, detected.direct)
+                   strength if target else 0.0, fallback, detected.direct, own, note)
 
     def audit(self):
         return {"scene": self.scene, "reason": self.reason, "confidence": self.confidence,
                 "released": self.released, "target": self.target or None,
                 "requested_strength": self.requested_strength, "strength": self.strength,
-                "fallback": self.fallback, "direct": self.direct}
+                "fallback": self.fallback, "direct": self.direct,
+                # a saved Style's two keys (F70), written only when they say something: Auto's record keeps its keys
+                **({"own": True} if self.own else {}), **({"note": self.note} if self.note else {})}
```

- A saved Style holds `label`, `targets` and `aim`. `limits`, `pull`, `look`, `intent`, `tested`
  and `run` refuse the file: those are Auto's.
- Its goal for a scene is the table `NAME_SCENE`, so it cannot name Auto's goal or another
  Style's.
- `AutoPhoto.select`: `own` is true when the scene has options in `auto.toml` and the Style
  holds a goal for it. Then the goal comes from the Style, released or not. Otherwise the Style
  behaves as Auto does, with Auto's goals (`fallback`), and `note` says that it has no goal of
  its own for the scene.
- `audit()` writes `own` and `note` only when they say something, so Auto's record keeps its
  keys.
- A profile whose `styles.toml` holds a bad saved Style refuses every run that reads the
  profile, whatever its style: exit 2, the message, nothing written. A bad `looks.toml` does the
  same. `autoedit style delete NAME` still removes the Style, and the profile runs again. Both
  ran on the prototype.

`src/autoedit/edit/style_target.py`:

```diff
--- a/src/autoedit/edit/style_target.py
+++ b/src/autoedit/edit/style_target.py
@@ -61,24 +61,42 @@
     return result
 
 
-def load(path, name):
+GOAL_TABLES = ("global", "sky", "land")     # the parts of the picture a saved Style's goal may hold (F70)
+LAND_REGIONS = ("mountain", "grass", "trees", "foliage", "rock")   # regions that take the goal's land table
+MAX_MEASURE = 2.0       # no measure leaves -2 to 2: each is a share of the range or a Lab coordinate over 100
+MAX_PHOTOS = 1_000_000
+
+
+def load(path, name, saved=False):
+    """The goal table `name`. `saved`: it belongs to a Style saved from the user's edits (F70). That
+    file can come from someone else, so every key and value is checked and an unknown one refuses
+    the goal, as a look file does (F28); the limits are the constants above."""
     with open(path, "rb") as f:
         targets = tomllib.load(f)
     if name not in targets:
         raise ValueError(f"no local style target {name!r} in targets.toml")
+    if not isinstance(targets[name], dict):
+        raise ValueError(f"{name} must be a table")
     result = {}
     for region, body in targets[name].items():
         if region == "meta":
-            continue
+            if saved and not (isinstance(body, dict) and set(body) <= {"photos"}
+                              and type(body.get("photos", 0)) is int and 0 <= body.get("photos", 0) <= MAX_PHOTOS):
+                raise ValueError(f"{name}.meta holds photos, a whole number up to {MAX_PHOTOS}, and nothing else")
+            continue
+        if saved and region not in GOAL_TABLES:
+            raise ValueError(f"{name}: unknown table {str(region)[:40]!r}; a saved style's goal holds "
+                             f"{', '.join(GOAL_TABLES)}")
         if not isinstance(body, dict):
             raise ValueError(f"{name}.{region} must be a table")
         for feature, bounds in body.items():
-            if feature == "hold" and type(bounds) is bool:
+            if feature == "hold" and type(bounds) is bool and not saved:
                 continue
             if (feature not in CONTROLS or not isinstance(bounds, list) or len(bounds) != 2
                     or not all(type(v) in (int, float) and math.isfinite(v) for v in bounds)
-                    or bounds[0] > bounds[1]):
-                raise ValueError(f"invalid style target {name}.{region}.{feature}")
+                    or bounds[0] > bounds[1]
+                    or (saved and not -MAX_MEASURE <= bounds[0] <= bounds[1] <= MAX_MEASURE)):
+                raise ValueError(f"invalid style target {name}.{region}.{str(feature)[:40]}")
         result[region] = body
     return result
 
```

`src/autoedit/paths.py`:

```diff
--- a/src/autoedit/paths.py
+++ b/src/autoedit/paths.py
@@ -47,6 +47,10 @@
 
 
 _OPTIONAL = ("instructions", "exports", "reveal", "genres", "targets", "auto")
+
+# The two profile files a saved Style lives in (F70) can come from someone else. A saved Style with
+# all five scenes is under 8 kB; a larger file is refused unread. Constants, not config.
+_MAX_OVERLAY = {"styles.toml": 256 * 1024, "targets.toml": 256 * 1024}
 
 
 def _app_dir(create: bool) -> str | None:
@@ -267,6 +271,9 @@
     path = os.path.join(profile, base_name)
     if not os.path.isfile(path):
         return None
+    limit = _MAX_OVERLAY.get(base_name)
+    if limit and os.path.getsize(path) > limit:
+        raise ValueError(f"{path}: larger than {limit // 1024} kB, not read")
     data = _load(path)
     if base_name == "looks.toml":
         _check_looks(data, path)
```

### 4. The run

`src/autoedit/pipeline.py`. The order of the stages does not change. Four places:

```diff
--- a/src/autoedit/pipeline.py
+++ b/src/autoedit/pipeline.py
@@ -227,6 +227,13 @@
             cfg = cfg.model_copy(update={"backend": segment_mod.resolve_backend(cfg.backend)})
         styles = load_styles(cfg.styles_path)
         style = style_for(cfg.style, styles)
+        if style.fallback:
+            # A saved Style (F70) takes Auto's strength: 1 unless someone chose one, and 1.5 at most.
+            # RunConfig does this for "auto" by name; which other names hold goals is known only here.
+            if "intensity" not in cfg.model_fields_set:
+                cfg = cfg.model_copy(update={"intensity": 1.0})
+            elif cfg.intensity > 1.5:
+                raise ValueError(f"{style.label}: a saved style takes Auto's strength, between 0 and 1.5")
         defaults = {k: v for k, v in style.run.items() if k not in cfg.model_fields_set}
         if defaults:
             cfg = cfg.model_copy(update=defaults)
@@ -272,8 +279,10 @@
         target = style_target.load(cfg.targets_path, style.target) if style.target else {}
         style_target.check_limits(style.name, target, style.limits)
         auto_cfg = load_auto(cfg.auto_path, style) if style.targets else {}
-        auto_targets = {key: style_target.load(cfg.targets_path, key) for key in set(style.targets.values())}
-        for name, key in style.targets.items():
+        own = set(style.targets.values()) if style.fallback else set()     # a saved Style's own goals (F70)
+        auto_targets = {key: style_target.load(cfg.targets_path, key, saved=key in own)
+                        for key in {*style.targets.values(), *style.fallback.values()}}
+        for name, key in (*style.fallback.items(), *style.targets.items()):
             limits = {**auto_cfg["limits"]["landscape"], **auto_cfg["limits"].get(name, {})}
             style_target.check_limits(key, auto_targets[key], limits)
         return cls(
@@ -372,7 +381,9 @@
         return words
 
     def _may_fit_landscape(self):
-        return self.auto_cfg and (self.cfg.auto_unreleased or any(s["released"] for s in self.auto_cfg["scene"].values()))
+        # `auto_cfg` under another name than "auto" is a saved Style (F70): it brings goals of its own.
+        return self.auto_cfg and (self.cfg.style != "auto" or self.cfg.auto_unreleased
+                                  or any(s["released"] for s in self.auto_cfg["scene"].values()))
 
     def _segment(self, image, concepts, words):
         raw = self.segmenter.segment(image, words)
@@ -570,7 +581,7 @@
                 options = self.auto_cfg["scene"][auto_scene]
                 safety = {**safety, **{k: options[k] for k in ("clip_budget", "shadow_clip_budget")}}
                 style = replace(style, target=choice.target, limits=limits, intent=("richer", "darker"),
-                                tested=choice.released)
+                                tested=choice.released, aim=style.own_aim if choice.own else style.aim)
                 chroma_max = max(chroma_max or 0.0, limits.get("chroma", 0.0))
         stage_timings["scene"] = (time.perf_counter() - stage_started) * 1000
         if on_resolved is not None:
@@ -745,9 +756,11 @@
                 if rep:
                     region_ref_note = "reference match (region): " + ", ".join(r["name"] for r in rep)
 
-        style_notes = ([f"Auto scene: {auto_scene} ({auto_audit['reason']}).",
-                        auto_audit["fallback"] or f"Auto goal: {style.target}, strength {strength:.0%}."]
-                       if auto_audit else [])
+        style_notes = []
+        if auto_audit:
+            whose = style.label if choice.own else "Auto"
+            style_notes = [f"Auto scene: {auto_scene} ({auto_audit['reason']}).", *filter(None, [choice.note]),
+                           auto_audit["fallback"] or f"{whose} goal: {style.target}, strength {strength:.0%}."]
         style_cap = None    # the style's lift budget in EV, when one applies to this photo
         measures = []       # F63: each goal measure of Auto's fit, and why its control stopped
         if target:
@@ -772,7 +785,7 @@
             for region in resolved.regions:
                 # Land goals apply only inside resolved terrestrial regions. Protected skin,
                 # snow, water and unassigned pixels keep their own treatment.
-                land = target.get("land", {}) if region.name in ("mountain", "grass", "trees", "foliage", "rock") else {}
+                land = target.get("land", {}) if region.name in style_target.LAND_REGIONS else {}
                 ranges = target.get(region.name, target.get("sky", {}) if region.name == "cloud" else land)
                 current = region_settings.get(region.name, {})
                 if ranges.get("hold"):
```

- **Strength.** `RunConfig` gives `auto` its strength by name (1 unless one was chosen, 1.5 at
  most). Which other names hold goals is known only once the styles are loaded, so
  `Pipeline.build` does the same for a saved Style.
- **Goals.** The Style's own goals are loaded with the strict checks (`saved=True`), Auto's as
  before. Both are checked against Auto's limits.
- **The aim.** A goal of the Style's own is fitted with the Style's `aim`. A goal borrowed from
  Auto keeps Auto's.
- **Notes.** "Mine goal: mine_daylight, strength 100%." under a goal of the Style's own, and
  "Mine has no goal of its own for twilight." before Auto's own line otherwise. The lines of the
  fit keep their wording ("Auto fitted global: …").

`src/autoedit/quality_runner.py` and `src/autoedit/consistency.py`:

```diff
--- a/src/autoedit/quality_runner.py
+++ b/src/autoedit/quality_runner.py
@@ -103,7 +103,7 @@
     if (not intent or not style.get("target") or not selected_style or selected_style in ("natural", "standard")
             or style.get("name") != selected_style):
         return thresholds
-    if selected_style == "auto":
+    if selected_style == "auto" or (audit or {}).get("auto") is not None:     # Auto, or a saved Style (F70)
         scene = (audit or {}).get("auto", {})
         if scene.get("fallback") or not scene.get("target") or scene.get("scene") not in (
                 "landscape", "twilight", "sunset", "daylight", "mist"):
--- a/src/autoedit/consistency.py
+++ b/src/autoedit/consistency.py
@@ -405,7 +405,9 @@
         out = _brightness_plan(images, getattr(cfg, "fast_analysis", False))
         if by_cast:
             _with_rules(pipeline, lambda: _cast_plan(out, pipeline, thr, progress))
-    if getattr(pipeline, "auto_cfg", None):
+    # Shoots are Auto's (F62). A saved Style (F70) fits each photo on its own: the app's shoot
+    # receipts carry no style, so it could not replay one.
+    if getattr(pipeline, "auto_cfg", None) and getattr(cfg, "style", "auto") == "auto":
         _with_rules(pipeline, lambda: _auto_shoots(images, out, pipeline, progress))
     return out
 
```

The quality check reads a saved Style's intent as it reads Auto's. A shoot is planned only under
`auto`.

### 5. Measuring and saving

`src/autoedit/configs/style.toml` gains a table. No number of the rule lives in Python:

```diff
--- a/src/autoedit/configs/style.toml
+++ b/src/autoedit/configs/style.toml
@@ -23,3 +23,25 @@
 landscape = "landscapes"
 people = "photos of people"
 other = "other photos"
+
+# [save]: a Style saved from your own finished photos (F70): `autoedit style save`.
+[save]
+# a scene gets a goal of its own from at least this many finished photos; with fewer the Style is Auto there
+min_photos = 12
+# a goal's range for each measure: between these two percentiles of where your finished photos end
+band = [10, 90]
+# a measure you carry one way beyond Simple's edit on at least this share of a scene's photos:
+# its range starts at the median, on Simple's side
+min_share = 0.70
+# a photo counts as carried when the measure lies more than this from Simple's edit: 0.01 is one
+# percent of the tonal range, or one unit of Lab colour, about the smallest step an eye sees
+min_move = 0.01
+# where a photo outside a range is brought to: 0 is the range's near edge, 0.5 its middle (Auto's own
+# aim). Written into the Style's table when it is saved: a Style keeps the aim it was saved with
+aim = 0.0
+
+# What a goal measures in each part of the picture: the measures of Auto's own goal (targets.toml).
+[save.measures]
+global = ["p50", "p99", "interquartile", "chroma", "highlight_warmth", "shadow_warmth"]
+sky = ["p50", "highlight_warmth", "chroma"]
+land = ["p50", "chroma"]
```

`src/autoedit/style_save.py`, new, whole:

```python
"""A Style saved from the user's own edits (F70): one goal per scene, measured from finished photos.

`save` measures each finished photo, and Simple's render of its original, the way the pairs mode
measures a pair (`pair_goals`), groups the measurements by the scene Auto reads from the original,
and writes one goal table per scene into the profile's targets.toml and the Style into its
styles.toml. A scene with fewer photos than `[save] min_photos` of style.toml gets no goal: there
the Style is Auto.

Only numbers are written, and the label the user typed: no pixels, no file names.
"""

from __future__ import annotations

import os
from dataclasses import replace

import numpy as np

from . import dataset, pair_goals, paths
from .edit import style_target
from .imageio import load_image, luma, raw_opts_from
from .styles import GOAL_SCENES, MAX_AIM, MAX_LABEL, RESERVED, SAVED_NAME, load_styles

# What the fit gives the goal's land table: Auto's own land region and the terrain regions.
_LAND = ("land", *style_target.LAND_REGIONS)


def load_config(profile: str | None = None, configs_dir: str | None = None) -> dict:
    """[save] of style.toml: the packaged table, with a configs folder's and a profile's own keys over it."""
    packaged = paths._load(os.path.join(paths._packaged(), "style.toml"))["save"]
    own = paths.read_config(os.path.join(configs_dir or paths.configs_dir(), "style.toml"), profile).get("save", {})
    conf = paths.merge(packaged, own if isinstance(own, dict) else {})
    count, share, band, measures = conf["min_photos"], conf["min_share"], conf["band"], conf["measures"]
    step, aim = conf["min_move"], conf["aim"]
    if type(count) is not int or not 1 <= count <= 10_000:
        raise ValueError("style.toml [save] min_photos must be a whole number from 1 to 10000")
    if type(share) not in (int, float) or not 0.5 < share <= 1:
        raise ValueError("style.toml [save] min_share must be above 0.5 and at most 1")
    if type(step) not in (int, float) or not 0 <= step <= 1:
        raise ValueError("style.toml [save] min_move must be from 0 to 1")
    if type(aim) not in (int, float) or not 0 <= aim <= MAX_AIM:
        raise ValueError(f"style.toml [save] aim must be from 0 to {MAX_AIM}")
    if not (isinstance(band, list) and len(band) == 2 and all(type(v) in (int, float) for v in band)
            and 0 <= band[0] < band[1] <= 100):
        raise ValueError("style.toml [save] band must be two percentiles, the lower first, from 0 to 100")
    if not (isinstance(measures, dict) and measures and set(measures) <= set(style_target.GOAL_TABLES)
            and "global" in measures and all(isinstance(names, list) and names and set(names) <= set(style_target.CONTROLS)
                                             for names in measures.values())):
        raise ValueError("style.toml [save.measures] must list goal measures for global, and optionally sky and land")
    return {"min_photos": count, "min_share": float(share), "min_move": float(step), "aim": float(aim),
            "band": [float(v) for v in band],
            "measures": {t: list(n) for t, n in measures.items()}}


def check_name(name, profile: str | None, configs_dir: str | None = None) -> bool:
    """Refuse a name a saved Style cannot take. True when the profile already holds a saved Style of that name."""
    if not isinstance(name, str) or not SAVED_NAME.fullmatch(name) or name in RESERVED:
        raise ValueError(f"style name {str(name)[:40]!r}: use 1 to 40 lowercase letters, digits and underscores, "
                         f"and none of {', '.join(RESERVED)}")
    if name in load_styles(paths.config_paths(configs_dir, None)["styles_path"]):
        raise ValueError(f"style name {name!r} is a packaged style; choose another name")
    own = _read(profile, "styles.toml").get(name)
    if own is not None and not (isinstance(own, dict) and own.get("targets")):
        raise ValueError(f"style name {name!r} is a style of your profile that was not saved from edits; choose another name")
    return own is not None


def measure(pairs, simple, reading, log=None) -> tuple[list[dict], dict[str, int]]:
    """(samples, left out). `pairs`: (original, finished, scene or None). `simple`: a pipeline of the
    Simple style. `reading`: one built with style "auto" and `auto_unreleased`, for Auto's scene and
    the regions its fit acts on. A sample is {"scene", "tables": {table: {"before": {measure: value},
    "after": {measure: value}}}}: Simple's render of the original and the finished photo, measured
    on the same pixels. A Style's fit starts from Simple, so Simple is what a move is counted from."""
    samples, left, engines = [], {}, {}
    # `reading` is wanted for the scene and the regions, not for the fit. Goals that hold no measure
    # give both and fit nothing: 0.8 s a photo instead of 3.2 s (stub, 1536 px).
    reading = replace(reading, auto_targets={name: {"global": {}} for name in reading.auto_targets})

    def skip(why):
        left[why] = left.get(why, 0) + 1

    for number, (original, finished, scene) in enumerate(pairs, 1):
        if log:
            log(f"measuring pair {number} of {len(pairs)}")
        try:
            source, edited = load_image(original, decode=raw_opts_from(simple.cfg)), load_image(finished)
        except Exception:
            skip("could not be read")
            continue
        try:
            before, after, _ = pair_goals.align(source.rgb, edited.rgb, max_edge=simple.cfg.analysis_long_edge)
        except ValueError:
            skip("cropped, or too small")
            continue
        if dataset._corr(dataset._edge_map(luma(before)), dataset._edge_map(luma(after))) < dataset.DEFAULTS["edge_corr_min"]:
            skip("not the same picture")
            continue
        masks = {}

        def collect(resolved):
            if "sky" in resolved.union:
                masks["sky"] = resolved.union["sky"]
            land = [r.mask for r in resolved.regions if r.name in _LAND]
            if land:
                masks["land"] = np.logical_or.reduce(land)

        plain, reader = simple, reading
        if scene:       # a scene set by hand holds for both runs, as it does in a render
            plain, reader = engines.setdefault(scene, tuple(
                replace(p, cfg=p.cfg.model_copy(update={"scene": scene})) for p in (simple, reading)))
        picture = replace(source, rgb=before)
        try:
            _, result = reader.process_one(original, do_apply=False, image=picture, on_resolved=collect)
            auto = result.audit.get("auto") or {}
            if not auto.get("target") or auto.get("scene") not in GOAL_SCENES:
                skip("not a landscape scene")
                continue
            start, _ = plain.process_one(original, image=picture)
        except Exception:
            skip("could not be read")
            continue
        if start.shape != before.shape:     # cannot happen with the settings `save` builds; a caller's own pipeline may crop
            skip("could not be read")
            continue
        regions = pair_goals.measure_pair(np.clip(start, 0, 1), after, masks, controls=False)["regions"]
        samples.append({"scene": auto["scene"], "tables": {table: {"before": values["before"], "after": values["after"]}
                                                           for table, values in regions.items()}})
    return samples, left


def band(before, after, conf) -> list[float]:
    """The goal's range for one measure: where the finished photos end, between the two percentiles
    of `band`. `before` is Simple's render of each original and `after` the finished photo. A measure
    the user carried one way beyond Simple, by more than `min_move`, on `min_share` of the photos
    starts at the median on Simple's side: a photo short of the user's usual result is asked to move,
    and one that is already there is left alone. Wide ranges ask little (ticket 30 of F62); the
    direction of the user's move is what narrows them."""
    low, high = conf["band"]
    moved = np.asarray(after) - np.asarray(before)
    if np.mean(moved > conf["min_move"]) >= conf["min_share"]:
        low = max(low, 50.0)
    elif np.mean(moved < -conf["min_move"]) >= conf["min_share"]:
        high = min(high, 50.0)
    return [round(float(v), 5) for v in np.percentile(after, [low, high])]


def goals(samples, conf) -> tuple[dict[str, dict], dict[str, int]]:
    """({scene: goal table}, {scene: photos}). A scene, or a part of the picture, with fewer photos
    than min_photos gets no table: a goal is never drawn from a few photos, nor from the whole
    frame for a part that is missing."""
    by_scene: dict[str, list[dict]] = {}
    for sample in samples:
        by_scene.setdefault(sample["scene"], []).append(sample["tables"])
    out = {}
    for scene, rows in by_scene.items():
        if len(rows) < conf["min_photos"]:
            continue
        goal = {"meta": {"photos": len(rows)}}
        for table, names in conf["measures"].items():
            have = [row[table] for row in rows if table in row]
            if len(have) >= conf["min_photos"]:
                goal[table] = {name: band([h["before"][name] for h in have], [h["after"][name] for h in have], conf)
                               for name in names}
        out[scene] = goal
    return out, {scene: len(rows) for scene, rows in by_scene.items()}


def _read(profile, name) -> dict:
    found = paths._overlay(name, profile)      # with the size cap of a profile's styles.toml and targets.toml
    return found[1] if found else {}


def _write(profile, name, data) -> str:
    """Beside the file, then swapped in: a reader sees the old file or the new one, never half of it."""
    path = os.path.join(profile, name)
    part = f"{path}.{os.getpid()}.part"
    with open(part, "w", encoding="utf-8") as fh:
        fh.write(paths.dump_toml(data))
    os.replace(part, path)
    return path


def _without(profile, name) -> tuple[dict, dict, bool]:
    """(styles, targets) of the profile without the saved Style `name`, and whether it was there."""
    styles, targets = _read(profile, "styles.toml"), _read(profile, "targets.toml")
    old = styles.pop(name, None)
    for scene in GOAL_SCENES:
        targets.pop(f"{name}_{scene}", None)
    return styles, targets, old is not None


def write(profile: str, name: str, label: str, tables: dict[str, dict], aim: float) -> dict:
    """Write the Style into the profile, in place of one of the same name. The goals first: a run that
    reads between the two writes finds the old Style, or none, never a Style without its goals.
    `aim`: where its own goals bring a photo that lies outside a range ([save] aim)."""
    if type(aim) not in (int, float) or not 0 <= aim <= MAX_AIM:
        raise ValueError(f"aim must be from 0 to {MAX_AIM}")
    if not (isinstance(label, str) and label.strip() and len(label) <= MAX_LABEL and label.isprintable()):
        raise ValueError(f"label must be one line of text, at most {MAX_LABEL} characters")
    if not tables or set(tables) - set(GOAL_SCENES):
        raise ValueError("a saved style needs a goal for at least one landscape scene")
    os.makedirs(profile, exist_ok=True)
    existed = [os.path.isfile(os.path.join(profile, f)) for f in ("styles.toml", "targets.toml")]
    styles, targets, replaced = _without(profile, name)
    targets.update({f"{name}_{scene}": goal for scene, goal in tables.items()})
    styles[name] = {"label": label, "aim": float(aim), "targets": {scene: f"{name}_{scene}" for scene in tables}}
    written = [_write(profile, "targets.toml", targets), _write(profile, "styles.toml", styles)]
    return {"paths": written, "replaced": replaced, "rewritten": any(existed)}


def delete(profile: str, name: str) -> dict:
    """Remove the saved Style `name` from the profile. The Style first, then its goals."""
    if not (isinstance(name, str) and SAVED_NAME.fullmatch(name)):
        raise ValueError(f"style name {str(name)[:40]!r}: use 1 to 40 lowercase letters, digits and underscores")
    own = _read(profile, "styles.toml").get(name)
    if not (isinstance(own, dict) and own.get("targets")) or name in RESERVED:
        raise ValueError(f"no saved style {name!r} in the profile")
    styles, targets, _ = _without(profile, name)
    return {"paths": [_write(profile, "styles.toml", styles), _write(profile, "targets.toml", targets)]}


def measuring_configs(cfg):
    """(Simple, the reading run) for measuring. Simple as this profile runs it, decided by the rules
    alone and in the picture's own shape: no model is asked, nothing leaves the machine, and the
    render lies on the finished photo's pixels. The reading run is Auto with its preview switch on."""
    plain = cfg.model_copy(update={"style": "standard", "scene": None, "decider": "rules", "allow_cloud": False,
                                   "translator": "off", "straighten": False, "out_aspect": None, "out_long_edge": None})
    return plain, plain.model_copy(update={"style": "auto", "auto_unreleased": True, "intensity": 1.0})


def lines(report) -> list[str]:
    """What `save` did, in the words the command line prints and the app shows."""
    left = "; ".join(f"{count} {why}" for why, count in report["left_out"].items())
    out = [f"Measured {report['measured']} of {report['pairs']} pairs" + (f" (left out: {left})" if left else "") + "."]
    for scene, row in report["scenes"].items():
        photos = f"{row['photos']} photo" + ("" if row["photos"] == 1 else "s")
        if row["goal"]:
            out.append(f"{scene}: {photos}, a goal of its own ({', '.join(row['parts'])}).")
        else:
            out.append(f"{scene}: {photos}, fewer than {report['min_photos']}: no goal of its own. There the style is "
                       f"Auto: Auto's goal once Auto is released for {scene}, Simple until then.")
    if report["replaced"]:
        out.append(f"It replaced the saved style {report['name']} that was in the profile.")
    return out


def save(pairs, cfg, profile: str, name: str, label: str | None = None, configs_dir: str | None = None,
         log=None, segmenter=None) -> dict:
    """Measure `pairs` and write the Style. `cfg`: the run settings Simple is rendered with; its style
    is not read. `segmenter`: one to use in place of a new one (the app's resident model). Returns
    what was measured and written; raises ValueError when no scene has enough photos, and then
    nothing is written."""
    from .pipeline import Pipeline

    check_name(name, profile, configs_dir)
    conf = load_config(profile, configs_dir)
    simple, reading = (Pipeline.build(c) for c in measuring_configs(cfg))
    # One region finder for both runs: SAM 3 loads its model once, and the second run of a picture reuses the first's work.
    simple.segmenter = reading.segmenter = segmenter or simple.segmenter
    samples, left = measure(pairs, simple, reading, log)
    tables, counts = goals(samples, conf)
    scenes = {scene: {"photos": count, "goal": scene in tables,
                      "parts": [t for t in tables.get(scene, {}) if t != "meta"]} for scene, count in sorted(counts.items())}
    report = {"name": name, "pairs": len(pairs), "measured": len(samples), "left_out": left,
              "min_photos": conf["min_photos"], "scenes": scenes}
    if not tables:
        seen = ", ".join(f"{scene} {count}" for scene, count in sorted(counts.items())) or "none measured"
        raise ValueError(f"no scene has {conf['min_photos']} finished photos yet ({seen}): nothing was saved")
    return {**report, **write(profile, name, label or name, tables, conf["aim"])}
```

- **Two runs per pair, one region finder.** The reading run is Auto with its preview switch: it
  gives the scene and the regions the fit acts on. Its goals are emptied first, so it fits
  nothing. Simple's run gives the render a move is counted from. Both share one segmenter, so
  SAM 3 loads once and the second run of a picture reuses the first's work.
- **No model is asked and nothing leaves the machine:** `decider = "rules"`, `allow_cloud =
  False`, `translator = "off"`. No straighten and no output size, so Simple's render lies on the
  finished photo's pixels.
- **A pair is left out and counted** when a file cannot be read, when the finished photo is
  cropped or too small (`pair_goals.align`), when it is not the same picture (the edge
  correlation of `dataset`, below 0.45), or when the original is no landscape scene.
- **Writing.** Each file is written beside itself and swapped in. The goals go first, so a run
  that reads between the two writes finds the old Style or none, never a Style without goals.
  `delete` removes the Style first, then its goals. Other tables of the two files are kept.
  Comments in them are not: the files are rewritten, and the command line says so.
- **Nothing is written** when no scene reaches `min_photos`. The error names the count per
  scene.

### 6. The command line

`src/autoedit/cli.py`:

```diff
--- a/src/autoedit/cli.py
+++ b/src/autoedit/cli.py
@@ -195,9 +195,19 @@
     for k in ("denoise", "palette", "palette_strength"):
         if k in kw and k not in chosen and k not in explicit and overrides.get(k) is None:
             del kw[k]
-    if kw.get("style") == "auto" and "intensity" not in (chosen | explicit.keys()) and overrides.get("intensity") is None:
+    if "intensity" not in (chosen | explicit.keys()) and overrides.get("intensity") is None and _has_goals(kw):
         kw.pop("intensity", None)  # Simple's packaged intensity is not an Auto slider choice
     return RunConfig(**kw)
+
+
+def _has_goals(kw: dict) -> bool:
+    """The run's style is Auto or a Style saved from the user's edits (F70): its strength is Auto's."""
+    name = kw.get("style")
+    if name == "auto" or not name or not kw.get("styles_path"):
+        return name == "auto"
+    from .styles import load_styles
+
+    return bool(getattr(load_styles(kw["styles_path"]).get(name), "targets", None))
 
 
 def _spot(text: str) -> list[float]:
@@ -796,9 +806,44 @@
         return 2
 
 
+def _cmd_style_save(args) -> int:
+    """`style save` and `style delete` (F70): a Style of goals measured from the user's finished photos."""
+    from . import dataset, style_save
+
+    try:
+        if args.style_cmd == "delete":
+            if not args.profile:
+                raise ValueError("no profile folder: there is no saved style to delete")
+            style_save.delete(args.profile, args.name)
+            print(f"deleted the saved style {args.name}")
+            return 0
+        for folder in (args.originals, args.finished):
+            if not os.path.isdir(folder):
+                raise ValueError(f"folder not found: {folder}")
+        found, _, _ = dataset.pair_by_stem(dataset._list(args.originals, args.recursive),
+                                           dataset._list(args.finished, args.recursive))
+        if not found:
+            raise ValueError("no pairs: a finished photo is matched to its original by file name (IMG_1.jpg, IMG_1_edit.jpg)")
+        scene, args.scene, args.style = args.scene, None, "standard"    # the run settings Simple is rendered with
+        profile = args.profile or paths.default_profile_dir()
+        r = style_save.save([(o, f, scene) for o, f in found], load_run_config(args), profile, args.name,
+                            args.label, args.configs_dir, log=lambda line: print(line, file=sys.stderr))
+        print("\n".join(style_save.lines(r)))
+        print(f"saved style {r['name']} in {' and '.join(r['paths'])}")
+        if r["rewritten"]:
+            print("note: the files were rewritten, so comments in them are gone")
+        print(f"Use it with: autoedit run <in> <out> --style {r['name']}   (in the app: Local style)")
+        return 0
+    except (ValueError, OSError) as e:
+        print(str(e), file=sys.stderr)
+        return 2
+
+
 def _cmd_style(args) -> int:
     from . import style
 
+    if args.style_cmd in ("save", "delete"):
+        return _cmd_style_save(args)
     try:
         ov = style.overview(args.profile, args.configs_dir, args.look)
         by_id = {s["id"]: s for s in ov["suggestions"]}
@@ -1498,6 +1543,21 @@
     ss_p.add_argument("--only", action="append", default=[], metavar="ID", help="only this suggestion (repeatable)")
     ss_p.add_argument("--configs-dir", dest="configs_dir")
     ss_p.add_argument("--profile", help="profile folder that holds the history (default: $AUTOEDIT_PROFILE, else ~/.config/autoedit)")
+    sv_p = sty2_sub.add_parser("save", help="save a Style from your finished photos and their originals (two folders)")
+    sv_p.add_argument("name", help="the Style's name for --style: lowercase letters, digits, underscores")
+    sv_p.add_argument("originals", help="folder of the originals")
+    sv_p.add_argument("finished", help="folder of your finished versions, matched to the originals by file name")
+    sv_p.add_argument("--label", help="how the app lists it (default: the name)")
+    sv_p.add_argument("--scene", choices=["landscape", "sunset", "twilight", "daylight", "mist"],
+                      help="every pair is of this scene (default: the scene Auto reads from each original)")
+    sv_p.add_argument("--recursive", action="store_true", help="also read the folders inside the two folders")
+    sv_p.add_argument("--backend", choices=["stub", "sam3", "auto"])
+    sv_p.add_argument("--device")
+    sd_p = sty2_sub.add_parser("delete", help="delete a saved Style from the profile")
+    sd_p.add_argument("name")
+    for p_ in (sv_p, sd_p):
+        p_.add_argument("--configs-dir", dest="configs_dir")
+        p_.add_argument("--profile", help="profile folder that holds the Style (default: $AUTOEDIT_PROFILE, else ~/.config/autoedit)")
     sty2_p.set_defaults(func=_cmd_style)
 
     mod_p = sub.add_parser("models", help="SAM 3 weights: status, download, remove")
@@ -1531,7 +1591,8 @@
     if hasattr(args, "profile"):
         try:
             # `looks save` and `calibrate` may create the profile folder, so a --profile that does not exist yet is fine there.
-            if args.profile and (args.cmd in ("calibrate", "lens-profile") or (args.cmd == "looks" and args.looks_cmd in ("save", "import"))):
+            if args.profile and (args.cmd in ("calibrate", "lens-profile") or (args.cmd == "looks" and args.looks_cmd in ("save", "import"))
+                                 or (args.cmd == "style" and args.style_cmd == "save")):
                 pass
             else:
                 args.profile = paths.profile_dir(args.profile)
```

- `style save` builds its settings for `standard`, whatever the user's default style is, so
  Simple is what a move is counted from.
- `--scene` says that every pair is of that scene. Without it Auto reads the scene of each
  original.
- `style save` may create the profile folder, as `looks save` may.
- `_has_goals`: under a saved Style the packaged strength of Simple is dropped, as under Auto,
  so the Style starts at 1.

### 7. The app

The server. `src/autoedit/web/tools_jobs.py` and `src/autoedit/web/jobs.py`:

```diff
--- a/src/autoedit/web/tools_jobs.py
+++ b/src/autoedit/web/tools_jobs.py
@@ -28,7 +28,7 @@
 
 # Keys that name a path: each is checked against the approved folders before a job starts.
 PATH_KEYS = ("folder", "target", "path", "out", "file", "photos", "dataset", "out_model", "input",
-             "aesthetic_model", "reference", "recipe_model", "lut", "image")
+             "aesthetic_model", "reference", "recipe_model", "lut", "image", "finished")
 
 
 @dataclass
@@ -237,6 +237,65 @@
     return {"deleted": name}
 
 
+# a Style saved from your own edits (F70)
+# What counts as a change of the photographer's own in a photo's saved state.
+_HAND = ("sliders", "edit_steps", "region_settings", "entries", "manual", "neutral")
+
+
+def _finished_pairs(folder, profile) -> list:
+    """(original, export, the scene set by hand) of the photos of `folder` finished in Photo editor: the
+    photo carries a change of the photographer's own and an export that no later change has outdated."""
+    from . import projects
+
+    project = projects.load(folder, profile) or {}
+    files = project.get("files", {})
+    pairs = []
+    for path, photo in project.get("photos", {}).items():
+        file = files.get(path) or {}
+        out = file.get("out")
+        # ponytail: a slider left at zero still counts as a change; compare with the folder's values if that ever misleads
+        if (out and not file.get("dirty") and any(photo.get(key) for key in _HAND)
+                and service.path_allowed(out) and os.path.isfile(out) and os.path.isfile(path)):
+            pairs.append((path, out, photo.get("scene")))
+    return pairs
+
+
+def style_save(p, configs_dir, profile, log):
+    from .. import dataset
+    from .. import style_save as saver
+
+    folder, finished = _folder(p), _text(p, "finished")
+    if finished:
+        if not os.path.isdir(finished):
+            raise FileNotFoundError(f"folder not found: {finished}")
+        pairs = [(o, f, None) for o, f in dataset.pair_by_stem(dataset._list(folder), dataset._list(finished))[0]]
+        if not pairs:
+            raise ValueError("No pairs: a finished photo is matched to its original by file name (IMG_1.jpg, IMG_1_edit.jpg).")
+    else:
+        pairs = _finished_pairs(folder, profile)
+        if not pairs:
+            raise ValueError("No photo of this folder was finished in Photo editor: change a photo there, save it, "
+                             "then come back. Or choose a folder of finished photos.")
+    # Simple as the app renders it, with the app's resident region finder; previews wait meanwhile.
+    cfg = service.make_cfg({"backend": _text(p, "backend"), "local_only": True}, configs_dir, profile)
+    with service.INFERENCE_LOCK:    # ponytail: held for the whole measuring; take it per pair if previews must stay live
+        report = saver.save(pairs, cfg, profile or paths.default_profile_dir(), _text(p, "name", True),
+                            _text(p, "label"), configs_dir, log, segmenter=service.shared_segmenter(cfg))
+    lines = saver.lines(report)
+    if not profile:     # the app read its profile when it started, and there was none then
+        lines.append("Restart AutoEdit to see the Style under Local style.")
+    return {"name": report["name"], "report": {"lines": lines}}     # nested: the page lists the lines itself
+
+
+def style_delete(p, configs_dir, profile, log):
+    from .. import style_save as saver
+
+    if not profile:
+        raise ValueError("There is no saved style to delete.")
+    saver.delete(profile, _text(p, "name", True))
+    return {"deleted": p["name"]}
+
+
 def looks_lut(p, configs_dir, profile, log):
     from .. import lut as lut_mod
 
@@ -402,6 +461,7 @@
     "models_download": (models_download, True),
     "models_remove": (models_remove, True), "doctor": (doctor, True),
     "rank_variants": (rank_variants, True), "train_recipe": (train_recipe, True), "reveal": (reveal, False),
+    "style_save": (style_save, True), "style_delete": (style_delete, False),
 }
 
 # Fields a tool cannot run without: checked before the job starts, so a bad body is a 400, not a failed job.
@@ -410,11 +470,12 @@
             "looks_save": ("name",), "looks_delete": ("name",), "looks_lut": ("name", "out"),
             "looks_export": ("name", "out"), "looks_import": ("file",), "looks_card": ("name", "out"),
             "calibrate_start": ("photos", "out"), "calibrate_advance": ("out",), "rank_variants": ("input",),
-            "train_recipe": ("dataset", "out_model"), "reveal": ("path",)}
+            "train_recipe": ("dataset", "out_model"), "reveal": ("path",),
+            "style_save": ("name", "folder"), "style_delete": ("name",)}
 
 
 _STR = PATH_KEYS[:5] + PATH_KEYS[6:] + ("name", "backend", "style", "look", "palette", "new_name", "mode",
-                                         "licence", "base", "author", "token")
+                                         "licence", "base", "author", "token", "label")
 _NUM = ("seed", "rounds", "ridge", "minutes", "count")
 _BOOL = ("dry_run", "force", "finish", "copy", "match_exposure")
 
--- a/src/autoedit/web/jobs.py
+++ b/src/autoedit/web/jobs.py
@@ -45,6 +45,7 @@
     reopen: dict = field(default_factory=dict)
     scene_how: str = ""              # one of SCENE_HOW, or "" when nothing says how the scene was reached
     auto_simple: bool | None = None  # under Auto: whether Simple made the edit; None without Auto
+    style: str = ""                  # the saved Style (F70) the export ran under; "" under Simple and Auto
 
 
 @dataclass
@@ -132,10 +133,12 @@
     """What a job item and the answer of /run-one say about a photo's scene, read from the result
     as its sidecar holds it."""
     auto = result.audit.get("auto")
-    out = {"scene": result.scene,
-           "scene_how": scene_how(auto, (result.audit.get("run_config") or {}).get("scene"))}
-    if auto:
+    run = result.audit.get("run_config") or {}
+    out = {"scene": result.scene, "scene_how": scene_how(auto, run.get("scene"))}
+    if auto and not auto.get("own"):     # a saved Style's own goal (F70) made the edit: neither Auto nor Simple
         out["auto_simple"] = not auto.get("target")
+    if auto and run.get("style") != "auto":
+        out["style"] = run.get("style")  # a saved Style: the style Photo editor reopens the photo under
     return out
 
 
@@ -492,6 +495,7 @@
                 emit.write_outputs(out_rgb, result, image_out, sidecar, cfg_i, item.src)
                 report = scene_report(result)
                 item.scene, item.scene_how, item.auto_simple = report["scene"], report["scene_how"], report.get("auto_simple")
+                item.style = report.get("style") or ""
                 item.out = image_out          # last: a snapshot that shows the export shows its scene
                 item.ai_status, item.ai_reason = ai_status, ai_reason
                 item.status, item.quality_warn = _safety(result)
@@ -552,6 +556,7 @@
                    "scene": i.scene, "scene_how": i.scene_how, "warn": i.warn, "quality_warn": i.quality_warn,
                    "object_checks": i.object_checks, "error": i.error,
                    **({"auto_simple": i.auto_simple} if i.auto_simple is not None else {}),
+                   **({"style": i.style} if i.style else {}),
                    **({"auto_shoot": i.auto_shoot, "reopen": i.reopen} if i.auto_shoot else {}),
                    **({"ai_status": i.ai_status} if i.ai_status else {}),
                    **({"ai_reason": i.ai_reason} if i.ai_reason else {})} for i in job.items],
```

- `finished` is a path key, so the folder of finished photos must lie in a folder the user
  picked, as every path of a tool must.
- `_finished_pairs` reads the project file of the folder. `projects.load` has already refused
  keys outside the folder. An export is read only when it lies in an approved folder.
- A job item under a saved Style carries `style`, and no `auto_simple` when the Style's own goal
  made the edit: neither Auto nor Simple did.
- The app reads its profile once, at start. When it had none then, the save creates the default
  profile and the result ends with "Restart AutoEdit to see the Style under Local style."

The page. `static/app/photo.js`, `modes.js` and `tools.js`:

```diff
--- a/src/autoedit/web/static/app/photo.js
+++ b/src/autoedit/web/static/app/photo.js
@@ -73,6 +73,10 @@
   return !!photo.ai_enabled || ['look','intensity','base','edit_steps','sliders','region_settings','mask_refinements','entries','photo_geometry','hide'].some(k =>
     photo[k] !== undefined && (typeof photo[k] !== 'object' || Object.keys(photo[k] || {}).length));
 }
+// A Style saved from the user's edits (F70) takes Auto's strength: 0 to 1.5, and 1 when none is chosen.
+let savedStyles = new Set();
+const likeAuto = style => style === 'auto' || savedStyles.has(style);
+
 function options() {   // the Folder's merge, then this photo's own look and strength
   const o = runOptions(), p = getPhoto(v.file.path);
   if (p.style) o.style = p.style;
@@ -80,7 +84,7 @@
   if (v.primary) Object.assign(o, {local_only: true, decider: 'rules', allow_cloud: false, translator: 'off'});
   if (p.look !== undefined) { if (p.look) o.look = p.look; else delete o.look; }
   if (p.intensity !== undefined) o.intensity = p.intensity;
-  if (o.style === 'auto' && o.intensity !== undefined) o.intensity = Math.min(o.intensity, 1.5);
+  if (likeAuto(o.style) && o.intensity !== undefined) o.intensity = Math.min(o.intensity, 1.5);
   if (p.reference !== undefined) { if (p.reference) o.reference = p.reference; else delete o.reference; }
   if (p.reference_strength !== undefined) o.reference_strength = p.reference_strength;
   if (p.local_only) { o.local_only = true; o.decider = 'rules'; o.allow_cloud = false; }
@@ -176,7 +180,7 @@
   v.scene = r.scene || ''; title();
   if (u.sceneNote) {
     const info = r.audit?.auto;
-    u.sceneNote.textContent = info ? [info.reason, info.fallback].filter(Boolean).join(' ') : 'Only Auto uses the finer scenes. Here the scene tells people, landscape and other photos apart.';
+    u.sceneNote.textContent = info ? [info.reason, info.note, info.fallback].filter(Boolean).join(' ') : 'Only Auto uses the finer scenes. Here the scene tells people, landscape and other photos apart.';
   }
 }
 function title() {
@@ -839,7 +843,7 @@
   }
   if (u.look) u.look.value = p.look === undefined ? state.look : p.look;
   if (u.strength) {
-    const auto = options().style === 'auto';
+    const auto = likeAuto(options().style);
     u.strength.max = auto ? 1.5 : (u.strengthMax ?? 2);
     u.strength.value = options().intensity ?? (auto ? 1 : u.defaultStrength);
     u.paintStrength();
@@ -1151,6 +1155,7 @@
         el('label',{htmlFor:'photo-scene'},'Scene'), u.sceneOverride, u.sceneNote);
       api('/local-styles').then(({styles}) => {
         if (v !== me) return;
+        savedStyles = new Set(styles.filter(s => s.saved).map(s => s.id));
         u.style.replaceChildren(...styles.map(s => el('option', {value:s.id}, s.label)));
         syncEditControls();
       }).catch(() => {});
--- a/src/autoedit/web/static/app/modes.js
+++ b/src/autoedit/web/static/app/modes.js
@@ -225,10 +225,11 @@
     // Reopening must never replace work the photographer has already saved by hand.
     if (Object.keys(current).length) { toast('Opened this photo with its saved edits.'); return; }
     const shoot = item.auto_shoot;
-    // Without a shoot receipt only the style is known: the photo opens under Auto with the folder's settings.
+    // Without a shoot receipt only the style is known: the photo opens under it with the folder's settings.
+    // `item.style` names a saved Style (F70); a shoot is Auto's, so a receipt always means Auto.
     updatePhoto(item.src, shoot ? {style:'auto', ai_enabled:true, look:'', reference:'', intensity:shoot.intensity,
       scene:shoot.scene_override || undefined, base:{auto_shoot:shoot}, ...(item.reopen || {})}
-      : {style:'auto', ai_enabled:true}, {history:false});
+      : {style:item.style || 'auto', ai_enabled:true}, {history:false});
     await persistProject();
   } catch (err) { toast(err.message); }
 }
--- a/src/autoedit/web/static/app/tools.js
+++ b/src/autoedit/web/static/app/tools.js
@@ -38,9 +38,9 @@
     else if (typeof v !== 'object' && String(v).length < 140) lines.push(nice(k) + ': ' + v);
   }
   const p = path || PATH_KEYS.map(k => r[k]).find(v => typeof v === 'string' && v);
-  out.replaceChildren(el('div', { class: 'tsum' }, ...lines.map(l => el('div', null, l))),
-    p ? revealBtn(p, btn) : null,
-    el('details', null, el('summary', null, 'Details'), el('pre', null, JSON.stringify(result, null, 2))));
+  out.replaceChildren(...[el('div', { class: 'tsum' }, ...lines.map(l => el('div', null, l))),
+    p ? revealBtn(p, btn) : null,     // replaceChildren writes a null as the word
+    el('details', null, el('summary', null, 'Details'), el('pre', null, JSON.stringify(result, null, 2)))].filter(Boolean));
 }
 
 /* ---- forms ----------------------------------------------------------------------------------- */
@@ -136,6 +136,30 @@
         { key: 'name', label: 'Name (lowercase letters, digits, underscores)', type: 'text' }], then: () => { load(); return el('span'); } }));
 }
 
+// A Style saved from your own finished photos (F70): one form, and the saved Styles with a way to delete each.
+function savedStylesNode() {
+  const list = el('div');
+  const load = async () => {
+    try {
+      const saved = ((await api('/local-styles')).styles || []).filter(s => s.saved);
+      list.replaceChildren(...saved.map(s => el('div', { class: 'trow2' }, el('span', { class: 'grow' }, s.label + ' (' + s.id + ')'),
+        el('button', { type: 'button', class: 'line', on: { click: async () => {
+          if (!confirm('Delete the Style ' + s.label + '? Photos that use it are then edited without it.')) return;
+          try { await runTool('style_delete', { name: s.id }); toast('Deleted the Style ' + s.label + '.'); load(); } catch (e) { toast(e.message); }
+        } } }, 'Delete'))));
+    } catch (e) { list.textContent = e.message; }
+  };
+  load();
+  return el('div', null, form({ title: 'Save a Style from your finished photos', tool: 'style_save', primary: 'Save the Style', quiet: true,
+    body: v => ({ ...v, backend: state.finder }),      // measured with the region finder the photos are edited with
+    fields: [{ key: 'name', label: 'Name (lowercase letters, digits, underscores)', type: 'text' },
+      { key: 'label', label: 'Shown as', type: 'text' },
+      dirField('folder', 'Originals'),
+      { key: 'finished', label: 'Finished photos', type: 'folder',
+        hint: 'Leave empty to use the photos of that folder you finished in Photo editor.' }],
+    then: (v, r) => { load(); return el('ul', null, ...((r.report || {}).lines || []).map(line => el('li', null, line))); } }), list);
+}
+
 function styleNode() {
   const root = el('div', null, el('small', null, 'Reading…'));
   (async () => {
@@ -148,7 +172,7 @@
         catch (e) { note.textContent = e.message; }
       } } }, 'Save as a look');
       const sugg = ov.suggestions || [];
-      root.replaceChildren(
+      root.replaceChildren(...[
         el('p', null, ov.on ? 'Learned from ' + ov.photos + ' photos over ' + ov.days + ' days.' : 'History is off. Turn on "Keep a history of your edits" in Settings › Output to learn your style.'),
         ...sugg.map(s => el('div', { class: 'trow2' }, el('span', null, s.ask || s.fact || s.id))),
         sugg.length ? el('div', { class: 'tin' }, name, save) : null, note,
@@ -156,10 +180,10 @@
           el('button', { type: 'button', class: 'line', on: { click: async () => {
             if (!confirm('Clear the history of your edits? This cannot be undone.')) return;
             try { await runTool('history_clear', {}); toast('History cleared.'); } catch (e) { toast(e.message); }
-          } } }, 'Clear history')));
+          } } }, 'Clear history'))].filter(Boolean));    // replaceChildren writes a null as the word
     } catch (e) { root.textContent = e.message; }
   })();
-  return root;
+  return el('div', null, root, savedStylesNode());
 }
 
 const calibrateForm = () => form({ tool: 'calibrate_start', primary: 'Start calibrating',
```

- Photo editor: a saved Style takes Auto's strength range (0 to 150 %, 100 % when none is
  chosen), and the scene note shows the record's `note`.
- A photo exported under a saved Style reopens under it. A shoot receipt still means Auto.
- Automatic edit's Local style is filled from `/local-styles` and needs no change. The
  consistency switch of `modes.js` stays `style === 'auto'`.
- The two `.filter(Boolean)` repairs: `replaceChildren` writes a `null` child as the word. Both
  places showed "null" before F70; the new form sits right under one of them.

The node harnesses, `tests/js/guided_photo.cjs` and `tests/js/folder_reopen.cjs`:

```diff
--- a/tests/js/guided_photo.cjs
+++ b/tests/js/guided_photo.cjs
@@ -40,7 +40,7 @@
     location: { assign: value => { destination = value; } },
   });
   const routes = {
-    './main.js': { el, api: async (url, body) => { requests.push([url, body]); return url === '/local-styles' ? {styles:[{id:'standard',label:'Simple'},{id:'auto',label:'Auto'}]} : url === '/run-one' ? {image_out:'/out/next.jpg', result:{scene:'people'}, scene:'people', scene_how:'user'} : {result:{}}; },
+    './main.js': { el, api: async (url, body) => { requests.push([url, body]); return url === '/local-styles' ? {styles:[{id:'standard',label:'Simple'},{id:'auto',label:'Auto'},{id:'mine',label:'Mine',saved:true}]} : url === '/run-one' ? {image_out:'/out/next.jpg', result:{scene:'people'}, scene:'people', scene_how:'user'} : {result:{}}; },
       state: { files, settings: {}, folderSliders: {} }, store: { get: (_key, fallback) => fallback }, nice: String,
       thumbUrl: path => path, loadPhotoPath: noop, go: (screen,params) => { destination = [screen,params?.index].join('/'); }, toast: noop, getSchema: () => pending, setBar: noop, backButton: noop, gearButton: noop, openSheet: noop },
     './settings.js': { runOptions: () => ({ ...folder }) }, './tools.js': { runTool: noop }, './share.js': { exportsDir: noop },
@@ -199,5 +199,19 @@
   await new Promise(resolve => setImmediate(resolve));
   assert.equal(find(n => n.id === 'photo-local-style').value, 'standard');
   screen.unmount();
+  // F70: a Style saved from your own edits stands in the list and takes Auto's strength, 150 % at most.
+  folder.style = 'mine'; activePhoto = {intensity:1.8}; requests.length = 0;
+  screen.mount(root,{index:1,editor:true});
+  await new Promise(resolve => setImmediate(resolve));
+  assert.equal(find(n => n.id === 'photo-local-style').value, 'mine');
+  assert.equal(String(find(n => n.id === 'strength').max), '1.5');
+  await button('AI Edit').fire('click');
+  await button('Run AI Edit').fire('click');
+  for (const fn of [...timers.values()]) fn();
+  await new Promise(resolve => setImmediate(resolve));
+  const mine = requests.find(([route]) => route === '/preview')[1];
+  assert.equal(mine.style, 'mine'); assert.equal(mine.intensity, 1.5);
+  assert.equal(activePhoto.style, 'mine', 'Run AI Edit keeps the saved Style');
+  screen.unmount();
 }
 check().then(() => console.log('Guided and primary original-first screens, local edit and sidebar controls pass.')).catch(error => { console.error(error); process.exitCode = 1; });
--- a/tests/js/folder_reopen.cjs
+++ b/tests/js/folder_reopen.cjs
@@ -180,6 +180,10 @@
   assert.equal(opened.style, 'auto'); assert.equal(opened.intensity, .8);
   assert.equal(JSON.stringify(opened.base.auto_shoot), JSON.stringify(shoot), 'with a receipt the fit of its shoot comes along');
   assert.equal(fitted.project.getPhoto(fitted.folderPath + '/first.jpg').history.length, 0);
+  // F70: an export made under a Style saved from your edits opens under that Style.
+  const styled = await unsureList({ ...told, style: 'mine' });
+  await styled.open(0);
+  assert.equal(styled.values(styled.folderPath + '/first.jpg'), JSON.stringify({ style: 'mine', ai_enabled: true }));
 
   const f = await fixture();
   await assert.rejects(f.main.api('/groups?dir=locked'), error => error.status === 403 && error.code === 'forbidden');
```

### Rules for the Builders

- **Type the reference code in as it stands.** It ran. Where the tree has moved since, keep the
  meaning and say so in the report. The diffs are against HEAD `64fee2d` plus F69's uncommitted
  files.
- **No edit outside the task's files.** When a test of another area fails, stop and report.
- **F69's files are not touched:** `installer/`, `.github/workflows/installers.yml`,
  `scripts/check_build.py`, `tests/test_build_contents.py`, `docs/plans/F69-installers.md`.
  `cli.py` holds uncommitted F69 lines: leave them.
- **The protected areas** of `docs/AGENT_ROUTING.md`: only `pipeline.py` is touched, at the four
  places shown. Its order of stages does not change. `edit/ops.py`, `edit/gates.py`,
  `edit/banding.py`, `quality.py`, `configs/quality.toml` and `decide/llm_decider.py` are not
  touched.
- **No number of the rule in Python.** `[save]` of `style.toml` holds them. The constants of
  `styles.py`, `style_target.py` and `paths.py` are the limits of a trust boundary and stay in
  code.
- **Tests use the stub only.** No test loads a model or reaches the network. Paths come from
  `tmp_path`: CI also runs on Windows. Stand-in paths must not look like a home folder.
- **Both Pythons.** The system Python has pytest. `.venv/bin/python` has none and runs
  `tests/run_all.py`, whose stand-in for `pytest.approx` takes plain numbers only. Its numpy
  returns `np.bool_`: never `is True` on a numpy result.
- **`run_all.py` loads tests lazily.** No edit to `src/` or `tests/` while a full suite runs.
- **The page.** Nodes come from `el()` only. No `null` into `append()` or `replaceChildren()`.
  No `innerHTML`, no `<form>`, no `style` attribute. In a node harness compare
  `JSON.stringify` texts, not objects of the page's realm.
- **Messages in plain words.** The texts in the code are the texts of the walk.

## Files

`src/autoedit/pair_goals.py` (moved from `scripts/`), `style_save.py` (new), `styles.py`,
`edit/style_target.py`, `paths.py`, `pipeline.py`, `quality_runner.py`, `consistency.py`,
`cli.py`, `configs/style.toml`; `src/autoedit/web/tools_jobs.py`, `web/jobs.py`,
`web/static/app/photo.js`, `modes.js`, `tools.js`; `scripts/auto_pairs.py`,
`scripts/style_target.py`; `tests/test_style_save.py` (new), `tests/test_style_target.py`,
`tests/js/guided_photo.cjs`, `tests/js/folder_reopen.cjs`; `CHANGELOG.md`, `README.md`,
`APP_GUIDE.md`, `ARCHITECTURE.md`, `SECURITY.md`, `docs/FEATURE_PLAN.md`.

No new dependency, no new route, no new run setting, no packaging change. `GLOSSARY.md` already
says what a Style is and does not change.

## Tasks

In this order. T1, T2 and T3 follow one another: each builds on the one before. T5 may run
beside T3.

| Task | Tier | What | Proof |
|---|---|---|---|
| T0 | The session | Before any edit: `autoedit run ./test-corpus <scratch>/before --backend stub`, and keep the SHA-256 of its two JPEGs | Two hashes kept for T6 |
| T1 | Builder (Sonnet, medium) | Section 2: move `pair_goals`, its three callers | `PYTHONPATH=src python3 -m pytest tests/test_style_target.py -q`; `grep -rnE "^import pair_goals|from pair_goals" scripts tests src` prints nothing; `PYTHONPATH=src python3 scripts/style_target.py --help` prints its help |
| T2 | Builder (Sonnet, high: the hard task) | Sections 3 to 6: `styles.py`, `edit/style_target.py`, `paths.py`, `pipeline.py`, `quality_runner.py`, `consistency.py`, `configs/style.toml`, `style_save.py` (new), `cli.py`, and `tests/test_style_save.py` up to and including `test_the_command_line_saves_runs_and_deletes` | `PYTHONPATH=src python3 -m pytest tests/test_style_save.py tests/test_style_target.py tests/test_styles.py tests/test_local_styles.py -q` (22 tests in the new file), then `PYTHONPATH=src .venv/bin/python tests/run_all.py test_style_save.py test_style_target.py test_styles.py test_local_styles.py` |
| T3 | Builder (Sonnet, medium), after T2 | Section 7: `web/tools_jobs.py`, `web/jobs.py`, `photo.js`, `modes.js`, `tools.js`, the two harness cases, and the last two tests of `tests/test_style_save.py` | `PYTHONPATH=src python3 -m pytest tests/test_style_save.py tests/test_jobs.py tests/test_tools_api.py tests/test_guided_photo.py tests/test_app_reopen.py tests/test_app_modes.py tests/test_next_page.py -q` (24 tests in the new file), then the same files under `PYTHONPATH=src .venv/bin/python tests/run_all.py` |
| T4 | The session | "The walk" | Acceptance check 5 |
| T5 | Tweaker (Haiku, low), beside T3 | "The docs": every text is written out below | `grep -c "F70" CHANGELOG.md` prints 1 |
| T6 | The session | Both suites, the stub run and its hashes against T0, the public-repo check | Acceptance checks 1 to 4 and 6 |
| T7 | Checker (Opus, high) | The diff against this spec and `CLAUDE.md`. In particular: the reversions of "Tests"; every way a profile file can reach a run passes `_check_saved` and `style_target.load(saved=True)`; no number of the rule in Python; nothing written but numbers, the label and table names; `pipeline.py` keeps its order; Simple and Auto keep their sidecar keys; F69's files untouched | Its findings |
| T8 | The session | The plan's row and the owner table's row (below), a "Result" section here, the commit block | — |

### The docs (T5)

`CHANGELOG.md`, a new section above F69's:

```
## [Unreleased] — A Style saved from your own edits (F70), off until you save one

- `autoedit style save NAME ORIGINALS FINISHED` measures your finished photos against Simple's
  edit of their originals, per scene and per part of the picture (the frame, the sky, the land),
  and writes a Style into your profile: one goal per scene in `targets.toml`, the Style in
  `styles.toml`. Numbers, the label you typed and the tables' names: no pixels, no file names. In
  the app: Tools › Your style › **Save a Style from your finished photos**, from two folders or
  from the photos of a folder that you finished in Photo editor.
- The Style stands beside Simple and Auto: `--style NAME`, `autoedit styles`, **Local style** in
  Photo editor and Automatic edit. Limits, fault checks and strength are Auto's.
- A scene needs 12 finished photos for a goal of its own (`[save] min_photos` in `style.toml`).
  With fewer, the Style is Auto for that scene and says so: Simple today, Auto's goal once Auto
  is released for the scene.
- A goal is a range of where your finished photos end. Where you carry a measure one way beyond
  Simple's edit on 70 % of a scene's photos, the range starts at your median, and a photo short
  of it is brought there (`[save] band`, `min_share`, `min_move`, `aim`).
- A saved Style in a profile is checked whole before a run: a plain name, known keys only,
  finite numbers inside fixed limits. A profile's `styles.toml` or `targets.toml` over 256 kB is
  refused unread.
- `autoedit style delete NAME`, and **Delete** in Tools.
- `scripts/pair_goals.py` is now `autoedit.pair_goals`.
- Fixed: the word "null" on the Tools page, under Your style and under a tool's result that
  names no file.
- Not shown yet: that such a Style beats Simple by eye. That waits for the owner's blind sheet.
```

`README.md`, a line after the `autoedit style suggest` line of the command list:

```
autoedit style save mine ./originals ./finished                # a Style from your finished photos: a goal per scene, numbers only; then --style mine
```

and the `style.toml` line of its config list becomes:

```
- [style.toml](src/autoedit/configs/style.toml) — when a habit in your history becomes a suggestion (12 photos, 3 days, 70 %), and how a Style is saved from your finished photos (`[save]`).
```

`APP_GUIDE.md`, a new section between "8b2. Style from your edits (F27)" and "8b3. Look files
(F28)":

```
### 8b2a. A Style saved from your finished photos (F70)

Not 8b2: a habit becomes a *look*, which is slider values. This makes a *Style*: one goal per
scene, measured from finished photos.

- **Save:** `autoedit style save NAME ORIGINALS FINISHED [--label TEXT] [--scene SCENE]
  [--recursive] [--backend stub|sam3|auto]`. A finished photo is matched to its original by file
  name (`IMG_1.jpg`, `IMG_1_edit.jpg`). In the app: Tools › Your style › **Save a Style from your
  finished photos**. Leave **Finished photos** empty to use the photos of the folder that you
  changed in Photo editor and exported since.
- **What is measured:** each finished photo and Simple's edit of its original, on the same
  pixels: the frame, the sky and the land. Photos are grouped by the scene Auto reads from the
  original, or by `--scene`. A pair that was cropped, is not the same picture, cannot be read or
  is no landscape scene is left out and counted.
- **What is written:** `targets.toml` and `styles.toml` in the profile. One goal per scene with
  at least 12 photos (`[save] min_photos`). Numbers, the label and the tables' names only.
- **Use:** `--style NAME`, or **Local style**. Strength runs from 0 to 150 % and starts at
  100 %, as Auto's does. A scene without a goal of its own is edited as Auto edits it, and the
  sidecar and the scene note say so.
- **Delete:** `autoedit style delete NAME`, or **Delete** beside the Style in Tools. A photo that
  still names the Style is then edited without it.
- Thresholds: `[save]` in `style.toml`.
```

In "Photo editor", the paragraph that starts "**AI Edit → Local style** offers" gets a new first
two sentences:

```
**AI Edit → Local style** offers **Simple**, **Auto** and each Style you saved from your finished
photos (8b2a). It shows the photo's own style, or the folder's when the photo has none and the
folder's is one of those.
```

In the Tools table, the row `| Your style | Changes you keep making, offered as a look |`
becomes:

```
| Your style | Changes you keep making, offered as a look; a Style saved from your finished photos |
```

In the CLI reference, under `# personal setup`, a new line:

```
autoedit style save NAME <originals> <finished> | delete NAME
```

`ARCHITECTURE.md`, a new paragraph after the one that ends "and a band may ask for a waterline.":

```
A Style saved from the user's finished photos (F70, `style_save.py`) is two tables of a profile:
`[NAME]` in `styles.toml` with a label, an aim and one goal name per scene, and the goals in
`targets.toml`. `styles.style_for` turns it into Auto with those goals: limits, strength, fault
checks and the fit are Auto's, the goals the user's. `AutoPhoto.select` uses a goal of the Style's
own without Auto's release, and for every other scene it does what Auto does. The goals are
measured by `pair_goals` from each finished photo and Simple's render of its original. A measure
the user carries one way starts its range at the median (`[save]` in `style.toml`). Both profile
files are checked whole at load (`styles._check_saved`, `style_target.load(saved=True)`) and
capped in size (`paths._MAX_OVERLAY`).
```

`SECURITY.md`, a new paragraph after the one on look files:

```
A Style saved from your finished photos (`autoedit style save`) is two tables in the profile's
`styles.toml` and `targets.toml`. They hold numbers, the label you typed and the tables' names:
never a photo, a path or a file name. Measuring runs on this machine with the rules decider: no
language model is asked and nothing is sent. A profile file can come from someone else, so a saved Style
is checked whole before a run: a plain name, known keys only, finite numbers inside fixed limits,
goals only for landscape scenes, and either file over 256 kB is refused unread. A saved Style
holds no limits of its own: limits, fault checks and strength are Auto's.
```

`docs/FEATURE_PLAN.md` (T8, after the checks):

- The F70 row of the status table becomes `done <date>, off by default`, with one sentence on
  what was built and "open: the owner's blind sheet (7 of 10 against Simple) on a dozen or more
  own finished photos of one scene".
- Under "Decisions for the owner", the F70 row of the first table stays: the photos, the vote
  and `min_photos` are still the owner's.
- The table of decisions the unattended run took gains three rows:

```
| F70 is built before Auto's first released scene. A goal of the Style's own is used without a release; every other scene stays behind Auto's gate | The plan let F70 wait for a release, as the proof that a goal and the fit beat Simple. A saved Style is off until someone saves one, and the owner's blind sheet is its proof | Drop `own or` in `styles.py::AutoPhoto.select`: a saved Style then waits for Auto, scene by scene |
| F70: a goal stays a range. Where the user carries a measure one way on 70 % of a scene's photos, the range starts at the median, and a saved Style brings a photo to the near edge | The plan left "ranges, or the user's median move" to the spec. F63's record and ticket 30: a wide range asks little, and a goal that holds a move missed the bar | `min_move = 1` in `[save]` of `style.toml` gives plain ranges; `aim = 0.5` gives Auto's aim |
| F70: a scene needs 12 finished photos for a goal of its own | The plan's proposal, and F27's bar for a habit | `min_photos` in `[save]` of `style.toml` |
```

### The walk (T4)

With the stub, in the Browser pane. Nothing here loads a model or reaches the network.

The launcher is the one of F68's walk: a frozen copy of `src/` first on the path, an assertion
that `autoedit.__file__` lies in the copy, `AUTOEDIT_ALLOW_ANY_PATH=1`, `AUTOEDIT_PROFILE` empty,
and `create_app(paths.configs_dir(), local_only=True, profile=<an empty scratch folder>)` served
by uvicorn on a free port. The profile folder exists, so no restart is asked for.

Made-up photos, in the session's scratch folder (`PYTHONPATH=src:tests python3 make.py <scratch>`):

```python
import os, sys
from autoedit.edit.ops import apply_ops
from test_style_save import frame, save_png

root = sys.argv[1]
for name in ("shoot", "finished", "fresh"):
    os.makedirs(os.path.join(root, name), exist_ok=True)
for i in range(12):
    rgb = frame(1 + i)
    save_png(os.path.join(root, "shoot", f"IMG_{i}.png"), rgb)
    save_png(os.path.join(root, "finished", f"IMG_{i}_edit.png"), apply_ops(rgb, {"exposure": 0.7}))
for i in range(2):
    save_png(os.path.join(root, "fresh", f"NEW_{i}.png"), frame(200 + i))
```

In the page: never a native dialog (**Open photo**, **Open folder**, **Choose photo**, **Choose
folder**, Ctrl or Cmd + O). A folder is opened from the console with
`(await import('./app/folder.js')).loadFolderPath('<folder>')`. The region finder is Stub. Read
each state as text through the DOM, and `document.visibilityState` first: when it says `hidden`,
screenshots are stale. A `confirm()` is read by replacing `window.confirm` in the console for
that click.

Steps 1 to 9 ran on the prototype with these texts; 1, 2, 4 and 9 ran again on its final code.
Steps 10 to 12 did not run.

1. Before a save, `(await import('./app/main.js')).api('/local-styles')` answers Simple and Auto,
   as today.
2. Open `shoot`. Tools › Your style shows the form **Save a Style from your finished photos**
   with **Name**, **Shown as**, **Originals** (the open folder) and **Finished photos** with its
   hint, and the button **Save the Style**. The word "null" stands nowhere on the Tools page.
3. Three refusals, each in the form's status line:
   - no finished folder: "No photo of this folder was finished in Photo editor: change a photo
     there, save it, then come back. Or choose a folder of finished photos."
   - the name `Mine`: "style name 'Mine': use 1 to 40 lowercase letters, digits and underscores,
     and none of auto, natural, standard, simple"
   - a finished folder without matching names: "No pairs: a finished photo is matched to its
     original by file name (IMG_1.jpg, IMG_1_edit.jpg)."
4. Name `mine`, shown as `Mine`, finished photos `finished`, **Save the Style**: the status counts
   "measuring pair 1 of 12" to "12 of 12". The result reads "Name: mine", "Measured 12 of 12
   pairs." and "daylight: 12 photos, a goal of its own (global, sky, land)." Below the form
   stands "Mine (mine)" with **Delete**.
5. Open `fresh`, the first photo in Photo editor, **AI Edit**: **Local style** lists Simple,
   Auto, Mine. Choose Mine and **Run AI Edit**: the photo keeps `{"style":"mine",
   "ai_enabled":true}`, the strength runs from 0 to 150 % and stands at 100 %, and the status
   reads "daylight · regions by stub".
6. **Scene** › Twilight: the scene note ends "Mine has no goal of its own for twilight. Auto is
   not ready for twilight. Used Simple."
7. A job under Mine on `fresh` (the prototype started it through the API): each item carries
   `scene` daylight, `style` mine and no `auto_simple`. The sidecar's Auto record holds `target`
   `mine_daylight`, `own` and 12 photos, and its notes hold "Mine goal: mine_daylight, strength
   100%." and lines that start "Auto fitted".
8. A preview at strength 1.8, sent through the API, answers "Mine: a saved style takes Auto's
   strength, between 0 and 1.5". The page itself never sends more than 1.5.
9. **Delete** asks "Delete the Style Mine? Photos that use it are then edited without it." and
   then says "Deleted the Style Mine." The list is empty, `/local-styles` answers Simple and
   Auto, and the photo that names the Style shows Simple under **Local style**.
10. Automatic edit's **Local style** lists Simple, Auto and Mine after a save. In the Folder
    workspace, Settings › Look › Style offers `mine`, and **Edit 2 photos** on `fresh` runs under
    it.
11. The Photo editor route. Put `[save]` with `min_photos = 1` into a `style.toml` in the walk's
    profile. Change a slider of one photo of `shoot` in Photo editor and export it. Save a Style
    with **Finished photos** empty: "Measured 1 of 1 pairs." and "daylight: 1 photo, a goal of
    its own (global, sky, land)."
12. The form and the list at a phone's width: nothing is cut off and the page does not scroll
    sideways.

## Tests

`tests/test_style_save.py`, new, 24 tests. `CLAUDE.md` asks for a golden test where a rule
changes and a math test for new math: tests 1 and 6 are the golden tests of the rule, test 4 its
math test.

| # | Test | What it holds |
|---|---|---|
| 1 | `test_a_planted_move_per_scene_brings_a_fresh_frame_nearer_than_simple` | Done-when 1. Twelve pairs with +0.9 EV for daylight and twelve with −0.35 EV for sunset: the Style's render of six fresh frames per scene lies nearer the planted result than Simple's (under 0.85 of Simple's distance; measured 0.53 and 0.60 at worst). The record names the Style's goal |
| 2 | `test_a_scene_with_too_few_pairs_falls_back_and_says_so` | Done-when 2. Three pairs of twilight: no goal. The render is Simple's, with both notes. Under the preview switch it is Auto's render. People are Simple |
| 3 | `test_only_numbers_are_written` | Done-when 4. The profile holds two files. Every leaf of `targets.toml` is a count or two floats. `styles.toml` is the label, the aim and the table names. Neither holds the folder's name or a file's |
| 4 | `test_the_range_starts_at_the_median_on_the_side_you_moved_away_from` | The rule's math, on given numbers |
| 5 | `test_a_goal_needs_min_photos_for_the_scene_and_for_each_part` | No goal from a few photos, and none for a part most photos lack |
| 6 | `test_moves_that_differ_still_ask_for_the_move` | The rule against `min_move = 1`: moves from +0.2 to +1.4 EV. The rule's render is under 0.8 of the plain range's distance and of Simple's; the plain range stays above 0.9 of Simple's |
| 7 | `test_a_move_is_counted_from_simples_render_not_from_the_original` | A Style from Simple's own renders of dark originals counts no move |
| 8 | `test_a_saved_goal_aims_at_the_near_edge_unless_its_table_says_otherwise` | The fit's record: the aim of the Style's table, Auto's own for Auto, and a save writes `[save] aim` |
| 9 | `test_a_hostile_styles_file_is_refused` | Done-when 3: each hostile `styles.toml` body of its list is a `ValueError` at `Pipeline.build` |
| 10 | `test_a_hostile_goal_is_refused` | Done-when 3: hostile goal tables |
| 11 | `test_saving_checks_the_name_and_replaces_only_its_own_style` | Names, labels, aims; other tables of both files survive; no `.part` file stays |
| 12 | `test_delete_removes_the_style_and_its_goals` | |
| 13 | `test_nothing_is_written_when_no_scene_has_enough_photos` | The profile folder is not even created |
| 14 | `test_pairs_that_cannot_be_measured_are_left_out_and_counted` | Cropped, another picture, unreadable, not a landscape |
| 15 | `test_save_settings_are_checked` | `[save]` and its bounds; the measures are Auto's |
| 16 | `test_a_saved_style_takes_autos_strength_and_autos_checks` | 1 by default, 1.5 at most, from `RunConfig` and from the command line |
| 17 | `test_measuring_asks_no_model_and_keeps_the_pictures_shape` | |
| 18 | `test_both_measuring_runs_share_one_region_finder` | |
| 19 | `test_the_quality_check_reads_a_saved_style_as_it_reads_auto` | |
| 20 | `test_the_catalog_lists_a_saved_style_beside_simple_and_auto` | |
| 21 | `test_shoots_stay_autos` | |
| 22 | `test_the_command_line_saves_runs_and_deletes` | Exit codes, the profile created by the save, twelve sidecars under the Style |
| 23 | `test_the_app_saves_a_style_from_photos_finished_in_photo_editor` (T3) | What counts as finished; an export outside the approved folders is not read; a folder nobody picked is refused |
| 24 | `test_a_job_item_says_what_made_the_edit` (T3) | |

The whole file:

```python
"""A Style saved from your own edits (F70): made-up edits with one planted move per scene."""

import argparse
import json
import os
import tomllib

from dataclasses import replace

import numpy as np
import pytest
from PIL import Image as PILImage

from autoedit import cli, consistency, paths, style_save
from autoedit.contract import RunConfig
from autoedit.edit import style_target
from autoedit.edit.oklab import linear_to_oklab
from autoedit.edit.ops import apply_ops
from autoedit.imageio import Image, load_image, srgb_to_linear
from autoedit.pipeline import Pipeline
from autoedit.styles import load_styles, local_catalog

MOVES = {"daylight": {"exposure": 0.9}, "sunset": {"exposure": -0.35}}   # one planted move per scene
FEW = 3                                                                  # pairs of twilight: too few for a goal
SECRET = "Lofoten Wedding 2031"                                          # a folder name no written file may hold
CONF = {"min_photos": 12, "min_share": .70, "min_move": .01, "aim": 0.0, "band": [10.0, 90.0],
        "measures": {"global": ["p50"], "sky": ["p50"], "land": ["p50"]}}
_STATE = {}


def frame(seed, hw=(96, 144)):
    """A sky over land, a little different for every seed."""
    rng = np.random.default_rng(seed)
    h, w = hw
    sky = np.array([.50, .60, .78]) * rng.uniform(.95, 1.05)
    land = np.array([.24, .30, .17]) * rng.uniform(.9, 1.1)
    rgb = np.empty((h, w, 3), np.float32)
    rows = int(h * rng.uniform(.38, .48))
    rgb[:rows] = sky * np.linspace(1.08, .94, rows)[:, None, None]
    rgb[rows:] = land * np.linspace(.85, 1.15, h - rows)[:, None, None]
    rgb += rng.normal(0, .012, rgb.shape)
    return np.clip(rgb, 0, 1).astype(np.float32)


def dist(a, b):
    """Mean colour difference in Oklab, times 100: scripts/auto_release.py::visible_distance."""
    lab = [linear_to_oklab(srgb_to_linear(np.clip(x, 0, 1))) for x in (a, b)]
    return float(np.linalg.norm(lab[0] - lab[1], axis=2).mean() * 100)


def save_png(path, rgb):
    PILImage.fromarray((np.clip(rgb, 0, 1) * 255 + .5).astype(np.uint8)).save(path)


def pairs_of(folder, scene, move, count, first_seed):
    os.makedirs(folder, exist_ok=True)
    out = []
    for i in range(count):
        rgb = frame(first_seed + i)
        original, finished = os.path.join(folder, f"IMG_{scene}_{i}.png"), os.path.join(folder, f"IMG_{scene}_{i}_edit.png")
        save_png(original, rgb)
        save_png(finished, apply_ops(rgb, move))
        out.append((original, finished, scene))
    return out


def measuring():
    return RunConfig(backend="stub")


def saved(tmp_path):
    """One Style for the whole file: twelve pairs of each planted move and three pairs of twilight."""
    if not _STATE:
        folder, profile = str(tmp_path / SECRET), str(tmp_path / "profile")
        pairs = [pair for n, (scene, move) in enumerate(MOVES.items()) for pair in pairs_of(folder, scene, move, 12, 1 + 100 * n)]
        pairs += pairs_of(folder, "twilight", {"exposure": 0.3}, FEW, 900)
        report = style_save.save(pairs, measuring(), profile, "mine", "Mine")
        _STATE.update(profile=profile, report=report, folder=folder, kw=paths.config_paths(None, profile))
    return _STATE


def render(kw, style, scene, rgb, **more):
    pipe = Pipeline.build(RunConfig(**kw, backend="stub", style=style, scene=scene, **more))
    return pipe.process_one("fresh.jpg", image=Image(rgb=rgb))


# the golden test of the rule: goals from planted moves pull a fresh frame toward the planted result
def test_a_planted_move_per_scene_brings_a_fresh_frame_nearer_than_simple(tmp_path):
    state = saved(tmp_path)
    for scene, move in MOVES.items():
        for seed in range(200, 206):
            fresh = frame(seed)
            planted = np.clip(apply_ops(fresh, move), 0, 1)
            simple, _ = render(state["kw"], "standard", scene, fresh)
            mine, result = render(state["kw"], "mine", scene, fresh)
            assert dist(mine, planted) < .85 * dist(simple, planted), (scene, seed)     # measured: .53 and .60 at worst
            auto = result.audit["auto"]
            assert auto["target"] == f"mine_{scene}" and auto["own"] and auto["photos"] == 12 and "note" not in auto
            assert any(note.startswith(f"Mine goal: mine_{scene}, strength ") for note in result.notes)
            assert result.audit["run_config"]["intensity"] == 1.0


def test_a_scene_with_too_few_pairs_falls_back_and_says_so(tmp_path):
    state = saved(tmp_path)
    report = state["report"]
    assert report["scenes"]["twilight"] == {"photos": FEW, "goal": False, "parts": []}
    assert report["scenes"]["daylight"] == {"photos": 12, "goal": True, "parts": ["global", "sky", "land"]}
    assert any(line.startswith("twilight: 3 photos, fewer than 12: no goal of its own.") for line in style_save.lines(report))
    assert "twilight" not in load_styles(state["kw"]["styles_path"])["mine"].targets
    fresh = frame(300)
    simple, _ = render(state["kw"], "standard", "twilight", fresh)
    mine, result = render(state["kw"], "mine", "twilight", fresh)
    assert np.array_equal(mine, simple)                      # no Auto scene is released: Simple makes the edit
    assert "Mine has no goal of its own for twilight." in result.notes
    assert "Auto is not ready for twilight. Used Simple." in result.notes
    assert "own" not in result.audit["auto"] and not result.audit["auto"]["target"]
    assert result.audit["auto"]["note"] == "Mine has no goal of its own for twilight."     # Photo editor shows it by the scene
    # what a release of Auto's twilight adds, seen through the preview switch: Auto's goal there
    later, result = render(state["kw"], "mine", "twilight", fresh, auto_unreleased=True)
    auto, by_auto = render(state["kw"], "auto", "twilight", fresh, auto_unreleased=True)
    assert np.array_equal(later, auto) and not np.array_equal(later, simple)
    assert result.audit["auto"]["target"] == by_auto.audit["auto"]["target"] and "own" not in result.audit["auto"]
    assert "Mine has no goal of its own for twilight." in result.notes
    # a photo that is no landscape is Simple under the Style, as it is under Auto
    people, result = render(state["kw"], "mine", "people", fresh)
    assert np.array_equal(people, render(state["kw"], "standard", "people", fresh)[0]) and not result.audit["auto"]["target"]


def test_only_numbers_are_written(tmp_path):
    state = saved(tmp_path)
    assert sorted(os.listdir(state["profile"])) == ["styles.toml", "targets.toml"]
    texts = {name: open(os.path.join(state["profile"], name), encoding="utf-8").read() for name in ("styles.toml", "targets.toml")}

    def leaves(value):
        return [leaf for v in value.values() for leaf in leaves(v)] if isinstance(value, dict) else [value]

    goals = tomllib.loads(texts["targets.toml"])
    assert set(goals) == {"mine_daylight", "mine_sunset"}
    for leaf in leaves(goals):       # a number of photos, or a range of two numbers: nothing else
        assert type(leaf) is int or (type(leaf) is list and len(leaf) == 2 and all(type(v) is float for v in leaf)), leaf
    assert tomllib.loads(texts["styles.toml"]) == {"mine": {"label": "Mine", "aim": 0.0, "targets": {
        "daylight": "mine_daylight", "sunset": "mine_sunset"}}}      # the label and the goals' names are the only words
    for text in texts.values():
        for word in (SECRET, "Lofoten", "Wedding", "IMG_", ".png", os.sep, str(tmp_path)):
            assert word not in text, word
        assert len(text) < 4096


def test_the_range_starts_at_the_median_on_the_side_you_moved_away_from():
    before = np.linspace(.20, .40, 11)

    def band(after):
        return style_save.band(list(before), list(after), CONF)

    def between(values, low, high):
        return [round(float(v), 5) for v in np.percentile(values, [low, high])]

    spread = before + np.linspace(.05, .15, 11)              # every photo brighter, by different amounts
    assert band(spread) == between(spread, 50, 90)
    darker = before - np.linspace(.05, .15, 11)
    assert band(darker) == between(darker, 10, 50)
    mixed = before + np.where(np.arange(11) % 2, .08, -.08)   # no steady direction: the plain range
    assert band(mixed) == between(mixed, 10, 90)
    tiny = before + .005                                     # under min_move: the photos were not moved
    assert band(tiny) == between(tiny, 10, 90)
    mostly = before + np.where(np.arange(11) < 8, .08, -.08)  # 8 of 11 is 73 %: over min_share
    assert band(mostly) == between(mostly, 50, 90)
    seldom = before + np.where(np.arange(11) < 7, .08, -.08)  # 7 of 11 is 64 %: under it
    assert band(seldom) == between(seldom, 10, 90)
    assert band(spread)[0] > band(mixed)[0] and band(darker)[1] < band(mixed)[1]     # and the range is narrower for it


def test_a_goal_needs_min_photos_for_the_scene_and_for_each_part():
    def sample(scene, parts):
        return {"scene": scene, "tables": {part: {"before": {"p50": .3}, "after": {"p50": .4}} for part in parts}}

    samples = ([sample("daylight", ("global", "sky", "land"))] * 5 + [sample("daylight", ("global", "land"))] * 7
               + [sample("mist", ("global", "sky", "land"))] * 11)
    tables, counts = style_save.goals(samples, CONF)
    assert counts == {"daylight": 12, "mist": 11}
    assert list(tables) == ["daylight"]                      # eleven photos of mist are too few
    assert list(tables["daylight"]) == ["meta", "global", "land"]    # five skies are too few: no sky table
    assert tables["daylight"]["meta"] == {"photos": 12} and tables["daylight"]["global"] == {"p50": [.4, .4]}


def test_moves_that_differ_still_ask_for_the_move(tmp_path):
    """Edits that all go brighter, by 0.2 to 1.4 EV. The plain range of where they end is wide and asks
    next to nothing (ticket 30 of F62); with the direction read from Simple the Style acts."""
    moves = np.linspace(.2, 1.4, 12)
    folder = str(tmp_path / "in")
    os.makedirs(folder)
    pairs = []
    for i, ev in enumerate(moves):
        rgb = frame(60 + i)
        original, finished = os.path.join(folder, f"IMG_{i}.png"), os.path.join(folder, f"IMG_{i}_edit.png")
        save_png(original, rgb)
        save_png(finished, apply_ops(rgb, {"exposure": float(ev)}))
        pairs.append((original, finished, "daylight"))
    ruled, plain = str(tmp_path / "ruled"), tmp_path / "plain"
    plain.mkdir()
    (plain / "style.toml").write_text("[save]\nmin_move = 1\n", encoding="utf-8")      # no photo counts as carried: the plain range
    style_save.save(pairs, measuring(), ruled, "mine")
    style_save.save(pairs, measuring(), str(plain), "mine")
    low = [tomllib.loads(open(os.path.join(p, "targets.toml"), encoding="utf-8").read())["mine_daylight"]["global"]["p50"][0]
           for p in (ruled, str(plain))]
    assert low[0] > low[1] + .02                                 # the range starts at the median, not at the tenth percentile
    for seed in range(300, 304):
        fresh = frame(seed)
        usual = np.clip(apply_ops(fresh, {"exposure": float(np.median(moves))}), 0, 1)
        by_rule, by_plain, simple = (dist(render(paths.config_paths(None, p), style, "daylight", fresh)[0], usual)
                                     for p, style in ((ruled, "mine"), (str(plain), "mine"), (None, "standard")))
        assert by_rule < .8 * by_plain and by_rule < .8 * simple, seed     # measured: .63 and .62 at worst
        assert by_plain > .9 * simple, seed                                # measured: .95 at least


def test_a_move_is_counted_from_simples_render_not_from_the_original(tmp_path):
    """Dark originals, which Simple lifts, and finished photos that are Simple's own render: the user
    did nothing beyond Simple, so nothing may read as carried."""
    folder = str(tmp_path / "in")
    os.makedirs(folder)
    simple, reading = (Pipeline.build(c) for c in style_save.measuring_configs(measuring()))
    daylight = replace(simple, cfg=simple.cfg.model_copy(update={"scene": "daylight"}))
    pairs = []
    for i in range(3):
        original, finished = os.path.join(folder, f"IMG_{i}.png"), os.path.join(folder, f"IMG_{i}_edit.png")
        save_png(original, frame(40 + i) * .35)
        save_png(finished, daylight.process_one(original)[0])
        pairs.append((original, finished, "daylight"))
    samples, left = style_save.measure(pairs, simple, reading)
    assert len(samples) == 3 and not left
    for (original, _, _), sample in zip(pairs, samples):
        start, end = sample["tables"]["global"]["before"], sample["tables"]["global"]["after"]
        assert max(abs(end[name] - start[name]) for name in end) < .005              # measured: .0006 at most
        assert end["p50"] - style_target.features(load_image(original).rgb, None)["p50"] > .05     # Simple did lift it
        assert style_save.band([start["p50"]] * 12, [end["p50"]] * 12, CONF) == [round(end["p50"], 5)] * 2


def test_a_saved_goal_aims_at_the_near_edge_unless_its_table_says_otherwise(tmp_path):
    """The fit's own record (F63) says where each measure is asked to go: from its start, by the strength, toward
    a place `aim` of the range's width in from the near edge."""
    fresh = frame(800)

    def asked(result, aim):
        strength = result.audit["auto"]["strength"]
        rows = [r for r in result.audit["auto"]["measures"] if not r["range"][0] <= r["start"] <= r["range"][1]]
        assert rows and strength > 0
        for r in rows:
            low, high = r["range"]
            place = low + aim * (high - low) if r["start"] < low else high - aim * (high - low)
            assert abs(r["aim"] - (r["start"] + strength * (place - r["start"]))) < 1e-6, (aim, r)

    for line, aim in (("", 0.0), ("aim = 0.25\n", .25), ("aim = 0.5\n", .5)):
        profile = tmp_path / f"p{len(os.listdir(tmp_path))}"
        profile.mkdir()
        (profile / "styles.toml").write_text('[mine]\nlabel = "Mine"\n' + line + '[mine.targets]\ndaylight = "mine_daylight"\n', encoding="utf-8")
        (profile / "targets.toml").write_text("[mine_daylight.meta]\nphotos = 12\n[mine_daylight.global]\np50 = [0.5, 0.7]\n", encoding="utf-8")
        asked(render(paths.config_paths(None, str(profile)), "mine", "daylight", fresh)[1], aim)
    # a save writes the aim of the save settings into the Style's table
    for line, aim in (("", 0.0), ("[save]\naim = 0.25\n", .25)):
        profile = tmp_path / f"p{len(os.listdir(tmp_path))}"
        profile.mkdir()
        (profile / "style.toml").write_text(line, encoding="utf-8")
        style_save.save(pairs_of(str(tmp_path / "in"), "daylight", {"exposure": .5}, 12, 1), measuring(), str(profile), "mine")
        assert tomllib.loads((profile / "styles.toml").read_text(encoding="utf-8"))["mine"]["aim"] == aim
    # Auto keeps its own aim, the middle of the range
    asked(render(paths.config_paths(None, None), "auto", "daylight", fresh, auto_unreleased=True)[1], .5)


def refused(text, tmp_path, name):
    """The profile file `name` with `text` in it stops the run with a ValueError; the other file stays good."""
    profile = tmp_path / f"p{len(os.listdir(tmp_path))}"
    profile.mkdir()
    good = {"styles.toml": '[mine]\nlabel = "Mine"\n[mine.targets]\ndaylight = "mine_daylight"\n',
            "targets.toml": "[mine_daylight.meta]\nphotos = 12\n[mine_daylight.global]\np50 = [0.3, 0.4]\n"}
    for file, body in good.items():
        (profile / file).write_text(text if file == name else body, encoding="utf-8")
    try:
        Pipeline.build(RunConfig(**paths.config_paths(None, str(profile)), backend="stub", style="mine"))
    except ValueError:
        return True
    return False


def test_a_hostile_styles_file_is_refused(tmp_path):
    assert not refused('[mine]\nlabel = "Mine"\n[mine.targets]\ndaylight = "mine_daylight"\n', tmp_path, "styles.toml")
    assert not refused('[mine]\nlabel = "Mine"\naim = 0.5\n[mine.targets]\ndaylight = "mine_daylight"\n', tmp_path, "styles.toml")
    goal = '[mine.targets]\ndaylight = "mine_daylight"\n'
    for text in (
        "mine = 5\n",                                                              # not a table
        goal,                                                                      # no label
        '[mine]\nlabel = 7\n' + goal, '[mine]\nlabel = ""\n' + goal, '[mine]\nlabel = "a\\nb"\n' + goal,
        f'[mine]\nlabel = "{"x" * 41}"\n' + goal,
        '[mine]\nlabel = "Mine"\npull = 1.0\n' + goal,                                # Auto's, not a Style's
        '[mine]\nlabel = "Mine"\naim = 0.6\n' + goal, '[mine]\nlabel = "Mine"\naim = -0.1\n' + goal,    # an aim lies in 0 to 0.5
        '[mine]\nlabel = "Mine"\naim = "0.2"\n' + goal, '[mine]\nlabel = "Mine"\naim = true\n' + goal,
        '[mine]\nlabel = "Mine"\nlook = "vivid"\n' + goal, '[mine]\nlabel = "Mine"\nintent = ["richer"]\n' + goal,
        '[mine]\nlabel = "Mine"\ntested = true\n' + goal, '[mine]\nlabel = "Mine"\n' + goal + "[mine.limits]\nvibrance = 100\n",
        '[mine]\nlabel = "Mine"\n' + goal + "[mine.run]\ndenoise = true\n",
        '[mine]\nlabel = "Mine"\n[mine.targets]\ndaylight = "auto_daylight"\n',     # Auto's goal, which is not released
        '[mine]\nlabel = "Mine"\n[mine.targets]\ndaylight = "mine_sunset"\n',
        '[mine]\nlabel = "Mine"\n[mine.targets]\npeople = "mine_people"\n', '[mine]\nlabel = "Mine"\n[mine.targets]\nnight = "mine_night"\n',
        '[mine]\nlabel = "Mine"\n[mine.targets]\ndaylight = 5\n', '[mine]\nlabel = "Mine"\ntargets = "mine_daylight"\n',
        '[Mine]\nlabel = "Mine"\n[Mine.targets]\ndaylight = "Mine_daylight"\n',
        '["../x"]\nlabel = "Mine"\n["../x".targets]\ndaylight = "../x_daylight"\n',
        f'[{"m" * 41}]\nlabel = "Mine"\n[{"m" * 41}.targets]\ndaylight = "{"m" * 41}_daylight"\n',
        '[simple]\nlabel = "Mine"\n[simple.targets]\ndaylight = "simple_daylight"\n',
        '[natural.targets]\ndaylight = "natural_daylight"\n', '[standard]\nlabel = "S"\n[standard.targets]\ndaylight = "standard_daylight"\n',
        "[film]\nlimits = 5\n", "[film]\nconcepts = 1\n", "[film]\nrun = 3\n",       # a wrong type is a refusal, not a traceback
        "auto = 1\n", "[auto]\ntargets = 1\n",
        '[mine]\nlabel = "Mine"\n' + goal + "# " + "x" * (257 * 1024) + "\n",       # larger than a styles.toml may be
    ):
        assert refused(text, tmp_path, "styles.toml"), text[:80]


def test_a_hostile_goal_is_refused(tmp_path):
    head = "[mine_daylight.meta]\nphotos = 12\n"
    assert not refused(head + "[mine_daylight.global]\np50 = [0.3, 0.4]\n[mine_daylight.sky]\nchroma = [0.1, 0.2]\n", tmp_path, "targets.toml")
    for text in (
        "", "mine_daylight = 5\n", "[other_daylight.global]\np50 = [0.3, 0.4]\n",   # no goal of that name
        head + "[mine_daylight.subject]\np50 = [0.3, 0.4]\n",                       # a part a saved goal cannot hold
        head + "[mine_daylight.global]\nsharpness = [0.3, 0.4]\n",                  # no such measure
        head + "[mine_daylight.global]\np50 = [0.3]\n", head + "[mine_daylight.global]\np50 = [0.3, 0.4, 0.5]\n",
        head + "[mine_daylight.global]\np50 = 0.3\n", head + '[mine_daylight.global]\np50 = ["0.3", "0.4"]\n',
        head + "[mine_daylight.global]\np50 = [true, true]\n", head + "[mine_daylight.global]\np50 = [0.5, 0.4]\n",
        head + "[mine_daylight.global]\np50 = [nan, nan]\n", head + "[mine_daylight.global]\np50 = [inf, inf]\n",
        head + "[mine_daylight.global]\np50 = [-inf, 0.4]\n", head + "[mine_daylight.global]\np50 = [0.3, 1e308]\n",
        head + "[mine_daylight.global]\np50 = [-3.0, 0.4]\n", head + "[mine_daylight.global]\np50 = [0.3, 2.5]\n",
        head + "[mine_daylight.global]\nhold = true\n", head + "[mine_daylight.sky]\nhold = true\n",   # a specialist's key
        "[mine_daylight.meta]\nphotos = 12\nfile = \"IMG_1.jpg\"\n[mine_daylight.global]\np50 = [0.3, 0.4]\n",
        '[mine_daylight.meta]\nphotos = "12"\n[mine_daylight.global]\np50 = [0.3, 0.4]\n',
        "[mine_daylight.meta]\nphotos = -1\n[mine_daylight.global]\np50 = [0.3, 0.4]\n",
        "[mine_daylight.meta]\nphotos = 1.5\n[mine_daylight.global]\np50 = [0.3, 0.4]\n",
        "[mine_daylight.meta]\nphotos = true\n[mine_daylight.global]\np50 = [0.3, 0.4]\n",
        "[mine_daylight]\nmeta = 3\n[mine_daylight.global]\np50 = [0.3, 0.4]\n",
        "[mine_daylight]\nglobal = [0.3, 0.4]\n",
        head + "[mine_daylight.global]\np50 = [0.3, 0.4]\n# " + "x" * (257 * 1024) + "\n",
    ):
        assert refused(text, tmp_path, "targets.toml"), text[:80]
    # A refused goal stops its own Style, not the photographer: Simple and Auto still run from that profile.
    profile = tmp_path / "simple-runs"
    profile.mkdir()
    (profile / "styles.toml").write_text('[mine]\nlabel = "Mine"\n[mine.targets]\ndaylight = "mine_daylight"\n', encoding="utf-8")
    (profile / "targets.toml").write_text(head + "[mine_daylight.global]\np50 = [nan, nan]\n", encoding="utf-8")
    kw = paths.config_paths(None, str(profile))
    for style in ("standard", "auto"):
        Pipeline.build(RunConfig(**kw, backend="stub", style=style))


def test_saving_checks_the_name_and_replaces_only_its_own_style(tmp_path):
    profile = tmp_path / "profile"
    profile.mkdir()
    (profile / "styles.toml").write_text('[film]\nlook = "natural"\n\n[other]\nlabel = "Other"\n\n[other.targets]\nsunset = "other_sunset"\n', encoding="utf-8")
    (profile / "targets.toml").write_text("[other_sunset.global]\np50 = [0.3, 0.4]\n", encoding="utf-8")
    for name in ("Auto", "auto", "natural", "standard", "simple", "a b", "", "x" * 41, "../x", "film", 7):
        with pytest.raises(ValueError):
            style_save.check_name(name, str(profile))
    assert style_save.check_name("mine", str(profile)) is False and style_save.check_name("other", str(profile)) is True
    goal = {"meta": {"photos": 12}, "global": {"p50": [.3, .4]}}
    for label in ("", " ", "x" * 41, "a\nb", 5):
        with pytest.raises(ValueError):
            style_save.write(str(profile), "mine", label, {"daylight": goal}, 0.0)
    for tables in ({}, {"people": goal}):
        with pytest.raises(ValueError):
            style_save.write(str(profile), "mine", "Mine", tables, 0.0)
    for aim in (-.1, .6, "0.2", True, None):
        with pytest.raises(ValueError):
            style_save.write(str(profile), "mine", "Mine", {"daylight": goal}, aim)
    first = style_save.write(str(profile), "mine", "Mine", {"daylight": goal, "mist": goal}, 0.0)
    assert first["replaced"] is False and first["rewritten"] is True
    again = style_save.write(str(profile), "mine", "Mine too", {"sunset": goal}, 0.25)
    assert again["replaced"] is True
    styles, targets = (tomllib.loads((profile / name).read_text(encoding="utf-8")) for name in ("styles.toml", "targets.toml"))
    assert styles == {"film": {"look": "natural"}, "other": {"label": "Other", "targets": {"sunset": "other_sunset"}},
                      "mine": {"label": "Mine too", "aim": 0.25, "targets": {"sunset": "mine_sunset"}}}
    assert set(targets) == {"other_sunset", "mine_sunset"}       # the first save's daylight and mist goals are gone
    assert [f for f in os.listdir(profile) if f.endswith(".part")] == []


def test_delete_removes_the_style_and_its_goals(tmp_path):
    profile = str(tmp_path / "profile")
    goal = {"meta": {"photos": 12}, "global": {"p50": [.3, .4]}}
    style_save.write(profile, "mine", "Mine", {"daylight": goal}, 0.0)
    style_save.write(profile, "other", "Other", {"sunset": goal}, 0.0)
    for name in ("auto", "nosuch", "Mine", "../x"):
        with pytest.raises(ValueError):
            style_save.delete(profile, name)
    style_save.delete(profile, "mine")
    assert set(tomllib.loads(open(os.path.join(profile, "styles.toml"), encoding="utf-8").read())) == {"other"}
    assert set(tomllib.loads(open(os.path.join(profile, "targets.toml"), encoding="utf-8").read())) == {"other_sunset"}
    assert [row["id"] for row in local_catalog(load_styles(paths.config_paths(None, profile)["styles_path"]))] == ["standard", "auto", "other"]


def test_nothing_is_written_when_no_scene_has_enough_photos(tmp_path):
    profile = str(tmp_path / "profile")
    with pytest.raises(ValueError, match="nothing was saved"):
        style_save.save(pairs_of(str(tmp_path / "in"), "daylight", {"exposure": .5}, 3, 1), measuring(), profile, "mine")
    assert not os.path.exists(profile)
    with pytest.raises(ValueError, match="packaged style|lowercase"):
        style_save.save([], measuring(), profile, "auto")


def test_pairs_that_cannot_be_measured_are_left_out_and_counted(tmp_path):
    folder = str(tmp_path / "in")
    pairs = pairs_of(folder, "daylight", {"exposure": .5}, 2, 1)
    cropped = os.path.join(folder, "cropped.png")
    save_png(cropped, frame(1)[:, :60])
    other = os.path.join(folder, "other.png")
    save_png(other, np.random.default_rng(3).random((96, 144, 3)).astype(np.float32))
    broken = os.path.join(folder, "broken.png")
    with open(broken, "w", encoding="utf-8") as fh:
        fh.write("not a picture")
    pairs += [(pairs[0][0], cropped, None), (pairs[0][0], other, None), (pairs[0][0], broken, None), (pairs[0][0], pairs[0][1], "people")]
    lines = []
    samples, left = style_save.measure(pairs, Pipeline.build(measuring()),
                                       Pipeline.build(RunConfig(backend="stub", style="auto", auto_unreleased=True)), lines.append)
    assert len(samples) == 2 and all(s["scene"] == "daylight" and set(s["tables"]) == {"global", "sky", "land"} for s in samples)
    assert left == {"cropped, or too small": 1, "not the same picture": 1, "could not be read": 1, "not a landscape scene": 1}
    assert lines[-1] == "measuring pair 6 of 6"


def test_save_settings_are_checked(tmp_path):
    assert style_save.load_config() == {"min_photos": 12, "min_share": .70, "min_move": .01, "aim": 0.0, "band": [10.0, 90.0],
                                        "measures": {"global": ["p50", "p99", "interquartile", "chroma", "highlight_warmth", "shadow_warmth"],
                                                     "sky": ["p50", "highlight_warmth", "chroma"], "land": ["p50", "chroma"]}}
    # the measures are those of Auto's own goal
    auto = style_target.load(RunConfig().targets_path, "auto_landscape")
    assert {part: sorted(names) for part, names in style_save.load_config()["measures"].items()} == {
        part: sorted(auto[part]) for part in ("global", "sky", "land")}
    profile = tmp_path / "profile"
    profile.mkdir()
    (profile / "style.toml").write_text("[save]\nmin_photos = 20\n", encoding="utf-8")
    assert style_save.load_config(str(profile))["min_photos"] == 20 and style_save.load_config(str(profile))["band"] == [10.0, 90.0]
    for text in ("min_photos = 0", "min_photos = 2.5", "min_photos = true", "min_share = 0.5", "min_share = 1.1", "min_move = -1",
                 "aim = 0.6", "aim = -0.1", 'aim = "0"', "aim = true",
                 "band = [90, 10]", "band = [10]", "band = [10, 101]", '[save.measures]\nglobal = ["sharpness"]',
                 '[save.measures]\nsubject = ["p50"]', "[save.measures]\nglobal = []"):
        (profile / "style.toml").write_text("[save]\n" + text + "\n", encoding="utf-8")
        with pytest.raises(ValueError):
            style_save.load_config(str(profile))


def test_a_saved_style_takes_autos_strength_and_autos_checks(tmp_path):
    state = saved(tmp_path)
    kw = state["kw"]
    assert Pipeline.build(RunConfig(**kw, backend="stub", style="mine")).cfg.intensity == 1.0
    assert Pipeline.build(RunConfig(**kw, backend="stub", style="mine", intensity=1.5)).cfg.intensity == 1.5
    with pytest.raises(ValueError, match="Mine: a saved style takes Auto's strength, between 0 and 1.5"):
        Pipeline.build(RunConfig(**kw, backend="stub", style="mine", intensity=1.6))
    # the command line: the packaged strength of Simple is not a choice of the user's
    args = argparse.Namespace(configs_dir=None, profile=state["profile"], style="mine", backend="stub")
    assert Pipeline.build(cli.load_run_config(args)).cfg.intensity == 1.0
    fresh = frame(400)
    zero, result = render(kw, "mine", "daylight", fresh, intensity=0.0)
    assert np.array_equal(zero, render(kw, "standard", "daylight", fresh)[0])
    assert "Auto at zero strength uses Simple." in result.notes
    # Simple and Auto read the same profile and are what they were
    plain = paths.config_paths(None, None)
    for style in ("standard", "auto"):
        assert np.array_equal(render(kw, style, "daylight", fresh)[0], render(plain, style, "daylight", fresh)[0])


def test_measuring_asks_no_model_and_keeps_the_pictures_shape():
    asked = RunConfig(backend="stub", style="vivid", scene="sunset", decider="llm", allow_cloud=True, translator="auto",
                      straighten=True, out_aspect="1:1", out_long_edge=800, intensity=0.5)
    plain, reading = style_save.measuring_configs(asked)
    for cfg in (plain, reading):
        assert (cfg.decider, cfg.allow_cloud, cfg.translator) == ("rules", False, "off")
        assert (cfg.straighten, cfg.out_aspect, cfg.out_long_edge, cfg.scene) == (False, None, None, None)
    assert (plain.style, plain.intensity) == ("standard", 0.5)             # Simple at the strength of the user's runs
    assert (reading.style, reading.auto_unreleased, reading.intensity) == ("auto", True, 1.0)


def test_both_measuring_runs_share_one_region_finder(tmp_path):
    seen = []
    kept, style_save.measure = style_save.measure, lambda pairs, simple, reading, log=None: seen.append((simple, reading)) or ([], {})
    try:
        for given in (None, object()):
            with pytest.raises(ValueError, match="nothing was saved"):
                style_save.save([], measuring(), str(tmp_path / "profile"), "mine", segmenter=given)
    finally:
        style_save.measure = kept
    (simple, reading), (with_given, also) = seen
    assert simple.segmenter is reading.segmenter and with_given.segmenter is also.segmenter is given
    assert (simple.cfg.style, reading.cfg.style) == ("standard", "auto")


def test_the_quality_check_reads_a_saved_style_as_it_reads_auto(tmp_path):
    from autoedit.quality_runner import style_thresholds

    kw, fresh = saved(tmp_path)["kw"], frame(600)
    mine = render(kw, "mine", "daylight", fresh)[1]
    auto = render(kw, "auto", "daylight", fresh, auto_unreleased=True)[1]
    assert mine.audit["auto"]["target"] == "mine_daylight" and auto.audit["auto"]["target"]
    assert style_thresholds(mine.audit, {}, "mine") == style_thresholds(auto.audit, {}, "auto") != {}


def test_the_catalog_lists_a_saved_style_beside_simple_and_auto(tmp_path):
    rows = local_catalog(load_styles(saved(tmp_path)["kw"]["styles_path"]))
    assert rows == [{"id": "standard", "label": "Simple", "tested": True}, {"id": "auto", "label": "Auto", "tested": False},
                    {"id": "mine", "label": "Mine", "tested": False, "saved": True}]


def test_shoots_stay_autos(tmp_path):
    state = saved(tmp_path)
    images = [pair[0] for pair in pairs_of(str(tmp_path / "in"), "daylight", {"exposure": .5}, 2, 1)]
    called = []
    kept, consistency._auto_shoots = consistency._auto_shoots, lambda *a: called.append(a[2].cfg.style)
    try:
        for style in ("mine", "auto", "standard"):
            pipe = Pipeline.build(RunConfig(**state["kw"], backend="stub", style=style))
            consistency.plan(images, pipe.cfg, pipe)
    finally:
        consistency._auto_shoots = kept
    assert called == ["auto"]


def test_the_command_line_saves_runs_and_deletes(tmp_path):
    originals, finished, empty = (str(tmp_path / name) for name in ("originals", "finished", "empty"))
    os.makedirs(finished)
    os.makedirs(empty)
    for _, edit, _ in pairs_of(originals, "x", {"exposure": .6}, 12, 1):
        os.replace(edit, os.path.join(finished, os.path.basename(edit)))
    profile = str(tmp_path / "profile")      # does not exist yet: `style save` creates it
    base = ["--profile", profile]
    assert cli.main(["style", "save", "Mine", originals, finished, *base]) == 2             # not a name
    assert cli.main(["style", "save", "mine", originals, str(tmp_path / "nowhere"), *base]) == 2
    assert cli.main(["style", "save", "mine", originals, empty, *base]) == 2                # no pairs
    assert not os.path.exists(profile)
    assert cli.main(["style", "save", "mine", originals, finished, "--label", "Mine", "--scene", "daylight", *base]) == 0
    assert load_styles(paths.config_paths(None, profile)["styles_path"])["mine"].targets == {"daylight": "mine_daylight"}
    export = str(tmp_path / "export")
    assert cli.main(["run", originals, export, "--backend", "stub", "--style", "mine", "--scene", "daylight", *base]) == 0
    sidecars = [f for f in os.listdir(export) if f.endswith(".autoedit.json")]
    assert len(sidecars) == 12
    with open(os.path.join(export, sidecars[0]), encoding="utf-8") as fh:
        audit = json.load(fh)["audit"]
    assert audit["auto"]["target"] == "mine_daylight" and audit["run_config"]["style"] == "mine" and audit["run_config"]["intensity"] == 1.0
    assert cli.main(["style", "delete", "mine", *base]) == 0
    assert cli.main(["style", "delete", "mine", *base]) == 2


def test_the_app_saves_a_style_from_photos_finished_in_photo_editor(tmp_path):
    from autoedit.web import projects, service, tools_jobs

    folder, profile = str(tmp_path / "shoot"), str(tmp_path / "profile")
    exports = os.path.join(folder, "AutoEdit Exports")
    os.makedirs(exports)
    os.makedirs(profile)
    service.approve_root(folder)
    photos, files = {}, {}
    for i, (original, finished, _) in enumerate(pairs_of(folder, "x", {"exposure": .6}, 14, 1)):
        out = os.path.join(exports, os.path.basename(original))
        os.replace(finished, out)
        photos[original] = {"sliders": {"exposure": .6}, **({"scene": "daylight"} if i % 2 else {})}
        files[original] = {"out": out, "status": "finished", "dirty": i == 13}     # the last one was changed after its export
    untouched = os.path.join(folder, "IMG_automatic.png")       # exported by Automatic edit, never changed by hand
    save_png(untouched, frame(50))
    files[untouched] = {"out": os.path.join(exports, "IMG_x_0.png"), "status": "finished"}
    elsewhere = os.path.join(folder, "IMG_elsewhere.png")       # its export lies outside every approved folder
    save_png(elsewhere, frame(51))
    photos[elsewhere] = {"sliders": {"exposure": .6}}
    files[elsewhere] = {"out": str(tmp_path / "IMG_elsewhere_out.png"), "status": "finished"}
    save_png(files[elsewhere]["out"], frame(51))
    projects.save(folder, {"version": 1, "photos": photos, "files": files}, profile)
    pairs = tools_jobs._finished_pairs(folder, profile)
    assert len(pairs) == 13 and sum(1 for pair in pairs if pair[2] == "daylight") == 6
    lines = []
    result = tools_jobs.style_save({"name": "mine", "label": "Mine", "folder": folder}, None, profile, lines.append)
    assert result == {"name": "mine", "report": {"lines": [
        "Measured 13 of 13 pairs.", "daylight: 13 photos, a goal of its own (global, sky, land)."]}}
    assert lines[-1] == "measuring pair 13 of 13"
    with pytest.raises(PermissionError):         # a folder of finished photos nobody picked
        tools_jobs.start("style_save", {"name": "mine", "folder": folder, "finished": str(tmp_path)}, None, profile)
    with pytest.raises(ValueError):
        tools_jobs.start("style_save", {"folder": folder}, None, profile)
    with pytest.raises(ValueError, match="finished in Photo editor"):
        os.makedirs(os.path.join(folder, "none"))
        tools_jobs.style_save({"name": "mine", "folder": os.path.join(folder, "none")}, None, profile, lines.append)
    assert tools_jobs.style_delete({"name": "mine"}, None, profile, lines.append) == {"deleted": "mine"}
    with pytest.raises(ValueError):
        tools_jobs.style_delete({"name": "mine"}, None, profile, lines.append)


def test_a_job_item_says_what_made_the_edit(tmp_path):
    from autoedit.web.jobs import scene_report

    kw, fresh = saved(tmp_path)["kw"], frame(500)
    # the Style's own goal: neither Auto nor Simple made the edit, and Photo editor reopens the photo under the Style
    assert scene_report(render(kw, "mine", "daylight", fresh)[1]) == {"scene": "daylight", "scene_how": "user", "style": "mine"}
    assert scene_report(render(kw, "mine", "twilight", fresh)[1]) == {
        "scene": "twilight", "scene_how": "user", "auto_simple": True, "style": "mine"}
    assert scene_report(render(kw, "auto", "daylight", fresh)[1]) == {"scene": "daylight", "scene_how": "user", "auto_simple": True}
    assert scene_report(render(kw, "standard", "daylight", fresh)[1]) == {"scene": "daylight", "scene_how": "user"}
```

The node cases are in section 7. `tests/test_guided_photo.py` and `tests/test_app_reopen.py` run
them.

**Reversions for the Checker.** Each takes one line out and must make the named test fail. On
the prototype: all 24 were caught, each by the test named here.

| Taken out | The test that must fail |
|---|---|
| `band`: the two lines that move `low` and `high` to 50 | 4, 6 |
| `select`: `own or` | 1 |
| `_check_saved`: the unknown-key refusal | 9 |
| `pipeline.py`: `saved=key in own` | 10 |
| `paths._MAX_OVERLAY`: its two entries | 9 or 10 |
| `consistency.plan`: the style condition | 21 |
| `Pipeline.build`: the strength block | 16 |
| `cli._has_goals`: its last line returns `False` | 16 or 22 |
| `jobs.scene_report`: `and not auto.get("own")` | 24 |
| `measuring_configs`: `"decider": "rules"` | 17 |
| `quality_runner`: the `audit` half of the condition | 19 |
| `_finished_pairs`: `not file.get("dirty")` | 23 |
| `_finished_pairs`: `service.path_allowed(out)` | 23 |
| `audit()`: the `note` key | 2 |
| `local_catalog`: the `saved` key | 20 |
| `goals`: the `min_photos` check of a scene | 5 or 2 |
| `save`: one segmenter for both runs | 18 |
| `measure`: `before` in place of `np.clip(start, 0, 1)` | 7 |
| `pipeline.py`: `aim=style.aim` in place of the Style's own aim | 8 |
| `write`: the `aim` key | 3, 8 or 11 |
| `load_styles`: an aim up to 1 | 9 |
| `SAVED_KEYS`: `limits`, `pull`, `look`, `intent`, `tested`, `run` added | 9 |
| `style_target.load`: the bound of a saved measure | 10 |
| `select`: the Style's own goals for every scene | 2 |

## Acceptance checks

1. `PYTHONPATH=src python3 tests/run_all.py` and `PYTHONPATH=src .venv/bin/python
   tests/run_all.py` are green, one after the other, with `AUTOEDIT_PROFILE` empty. The
   prototype: 1528 passed, 0 failed, 5 skipped and 1533 passed, 0 failed.
2. `PYTHONPATH=src python3 -m pytest tests/test_style_save.py -q`: 24 passed.
3. `autoedit run ./test-corpus <scratch>/after --backend stub` completes with two sidecars and a
   manifest, and its two JPEGs have the SHA-256 of T0.
4. `python3 scripts/check_public_repo.py` passes, and no changed file holds a path into a home
   folder.
5. The walk: steps 1 to 12 with the texts given.
6. `git status --short` shows the files of "Files" beside F69's, and nothing else.

No tone report: a default run's pixels do not change, and no exposure, tone or decode rule
changes. A saved Style's own pixels are judged by the owner's blind sheet.

## Owner steps

1. **Photos.** A dozen or more of your own finished photos of one scene, and their originals, in
   two folders. A finished photo is matched by file name: the same name, or the name with an
   edit suffix (`IMG_1.jpg` and `IMG_1_edit.jpg`). Not cropped: a cropped pair is left out.
2. **Save.** `autoedit style save mine ./originals ./finished --label "Mine" --scene daylight
   --backend auto`. `--scene` puts every pair into that scene; without it Auto reads the scene
   of each original, and a dozen photos can scatter over several scenes that each need twelve.
   The command prints what it measured ("Measured 14 of 14 pairs.", "daylight: 14 photos, a goal
   of its own (global, sky, land).") and the two files it wrote.
3. **Render** ten or more further originals of that scene, none of them among the measured ones,
   both ways and with the same region finder as the save:
   `autoedit run ./fresh ./out-simple --style standard --scene daylight --backend auto` and
   `autoedit run ./fresh ./out-mine --style mine --scene daylight --backend auto`.
4. **Check that the pairs are plainly different** before anyone votes
   ([UNATTENDED_RUN.md](../UNATTENDED_RUN.md): "About one 8-bit level is invisible."):

   ```
   python3 - ./out-simple ./out-mine <<'EOF'
   import os, sys
   import numpy as np
   from PIL import Image
   a, b = sys.argv[1:3]
   for name in sorted(os.listdir(a)):
       if name.lower().endswith((".jpg", ".jpeg", ".png", ".tif")) and os.path.isfile(os.path.join(b, name)):
           x, y = (np.asarray(Image.open(os.path.join(d, name)).convert("RGB"), np.float32) for d in (a, b))
           print(f"{name}: {np.abs(x - y).mean():.2f} levels")
   EOF
   ```

   A pair under about two levels is too alike to vote on. When most pairs are, the Style asks
   little of these photos: the sidecar's Auto record says per measure whether it started inside
   its range. Then save again with `aim = 0.5` in `[save]` of a `style.toml` in your profile, or
   with more photos, before making a sheet.
5. **The blind sheet.** A manifest beside the three folders,
   `{"entries": [{"capture_id": "a1", "source": "fresh/a1.jpg", "methods": {"baseline":
   "out-simple/a1.jpg", "autoedit": "out-mine/a1.jpg"}}, …]}`, then
   `python3 scripts/blindtest.py --comparison-manifest manifest.json sheet --methods
   baseline,autoedit`, the vote in the page, and
   `python3 scripts/blindtest.py --score results.csv`. The bar is F62's: the Style preferred on
   7 of 10 or better.
6. **The numbers that are yours:** `min_photos` (12), `band` (10 to 90), `aim` (0), `min_share`
   (0.70) and `min_move` (0.01), all in `[save]` of `style.toml`.

After a pass, F70 is `done` and the README may say that a saved Style beat Simple on the owner's
photos. After a fail, the next step is the goal that holds a move ("Left out").

## Known limits and what is not verified

- **Nothing here was measured on a real photo.** Every number comes from made-up frames of a sky
  over land and from the stub's regions. RAW originals, SAM 3's regions and the owner's edits
  were not used. The blind sheet is the first real evidence.
- **A goal cannot hold a fixed step.** A user who adds one step to originals that differ by a
  stop gains nothing in the median (see "Measured").
- **The aim is undecided** by the made-up frames. Zero is the careful choice, and it can leave a
  Style close to Simple.
- **A Style saved from edits that add nothing to Simple is not Simple** (0.96 to 1.54 in the
  measure above).
- **Limits and fault checks are Auto's.** Where they stop Auto they stop a saved Style: a frame
  near clipping is not brightened, and colour is held by the controls' limits (F63).
- **Goals belong to the region finder they were measured with.** A Style saved with the stub and
  run with SAM 3 meets other regions. The save does not record the finder.
- **Simple at save time is Simple under the settings of the save.** A profile that changes
  Simple later shifts what the goals were counted from.
- **Shoots.** A batch under a saved Style fits each photo on its own.
- **The Folder workspace's strength slider** goes to 200 %, and a saved Style refuses more than
  150 % with a message, as Auto does today.
- **Not walked:** steps 10 to 12 of the walk, SAM 3, Windows.
- **The app reads its profile at start.** A first save without a profile needs a restart, and
  says so.
- **After a delete the two profile files remain,** without the Style's tables.

## Found on the way

1. **A run that names a style that does not exist says nothing.** It runs the natural look with
   the generic things to find, which is not quite Simple. F70 makes this reachable from the
   page: delete a Style that a photo still names. A note in the sidecar would help. Not F70's.
   Since the build such a run is edited as Simple (see "Result"). Fixed since: its sidecar says
   "No style is named 'mine'. Used Simple." (`tests/test_style_save.py`).
2. **The word "null" on the Tools page,** in two places. Repaired in T3, since the new form sits
   under one of them.
3. **"scene chosen by the user" runs into the next sentence** of the scene note without a full
   stop. It did before F70. Fixed since: Photo editor writes Auto's reason as a sentence, capital
   and full stop (`tests/js/guided_photo.cjs`); the sidecar keeps it in brackets.
4. **F27's section is called "Style from your edits"** and makes a look. The docs of T5 tell the
   two apart.
5. **The plan entry.** "Uses Auto's goal and says so" is Simple today, because no scene of Auto
   is released. "Ranges, or the user's median move" had a third answer. `min_photos` alone does
   not decide whether a goal asks anything: the direction does. "Only numbers are written" needs
   the label and the tables' names as its exception. "Finished in Photo editor" is a route of
   the app, not of the command line. The entry does not say what a move is counted from.
6. **A profile can still change Auto's own limits** inside the loader's bounds, as it could
   before F70 (F11's layer). A saved Style's table cannot.

## Result

Built 2026-12-04 in the unattended run, from the prototype, on the working tree (HEAD `64fee2d`
plus F69's uncommitted files). Done, off by default: nothing changes until someone saves a Style.
Open: the owner's blind sheet (7 of 10 against Simple) on a dozen or more own finished photos of
one scene, and with it `min_photos`.

**Checks.**

- `tests/test_style_save.py`: 24 tests, under pytest and under `run_all.py`.
- Both full suites, one after the other, with `AUTOEDIT_PROFILE` empty, after the Checker's
  fixes: 1528 passed, 0 failed, 5 skipped under the system Python and 1533 passed, 0 failed under
  `.venv/bin/python` (1504 and 1509 before F70).
- `autoedit run ./test-corpus OUT --backend stub`: two sidecars and a manifest; both JPEGs have
  the SHA-256 of T0 (`3e44a07c…`, `0061bac6…`), also after the changes below.
- `python3 scripts/check_public_repo.py` passes; no changed or new file holds a path into a home
  folder or a personal detail (searched by hand too, since the check reads the index).

**The walk (T4)**, with the stub, on a frozen copy, in the Browser pane:

1. Before a save, `/local-styles` answers Simple and Auto.
2. The form, its four fields, the hint and **Save the Style**; "null" stands nowhere.
3. The three refusals, each with its text.
4. `mine` saved from 12 pairs: "Name: mine", "Measured 12 of 12 pairs.", "daylight: 12 photos, a
   goal of its own (global, sky, land)." and "Mine (mine)" with **Delete**. The profile holds
   numbers, the label and the tables' names.
5. Photo editor › AI Edit › **Local style** lists Simple, Auto and Mine; the photo keeps
   `{"style":"mine","ai_enabled":true}`, strength 0 to 150 % at 100 %, "daylight · regions by
   stub".
6. Scene › Twilight: "... Mine has no goal of its own for twilight. Auto is not ready for
   twilight. Used Simple."
7. **Edit 2 photos** under Mine: the daylight photo's Auto record holds `target` `mine_daylight`,
   `own` and 12 photos, its notes "Mine goal: mine_daylight, strength 100%." and lines that start
   "Auto fitted"; the twilight photo is Simple and says so.
8. A preview at strength 1.8 through the API: "Mine: a saved style takes Auto's strength, between
   0 and 1.5". At 1.5 it answers.
9. **Delete** asks "Delete the Style Mine? Photos that use it are then edited without it.", then
   says "Deleted the Style Mine."; the list is empty, `/local-styles` answers Simple and Auto, and
   the photo that names Mine shows Simple under **Local style**. The engine then ran that photo
   with the natural look and the generic things to find, not as Simple: repaired, below.
10. Automatic edit's **Local style** and Settings › Look › Style offer Mine; **Edit 2 photos**
    ran under it (step 7).
11. With `[save] min_photos = 1` in the walk profile's `style.toml`, a photo of `shoot` changed
    in Photo editor (Exposure +0.74) and exported, then a save with **Finished photos** empty:
    "Measured 1 of 1 pairs." and "daylight: 1 photo, a goal of its own (global, sky, land)."
    It needed the folder opened again after the export: see "Found on the way", 7.
12. At 375 px wide the form and the list fit, and the page does not scroll sideways.

**The Checker (Opus, high)** found nothing that blocks. Each of the 24 reversions failed the test
named for it, run on a scratch copy. Checks 3 to 8 of T7 hold:

- every route to a run reads styles through `load_styles` on the merged profile copy, so
  `_check_saved` runs, and a saved Style's goals load only in `Pipeline.build`, with
  `saved=True`;
- no number of the rule is in Python;
- `styles.toml` holds only the label, the aim and the tables' names, and `targets.toml` only
  counts and ranges;
- the stage order is kept, and so are Simple's and Auto's sidecar keys;
- F69's files are untouched.

Its five points, all taken:

1. The change to `style_for` (below) was not documented. The diff in section 3, "Four things do
   change for everyone", "Found on the way" 1 and the CHANGELOG now say it. A run with no style
   name is Simple too, so the two cases agree.
2. `style save --scene landscape` writes a goal that acts on few photos, because Auto reads a
   photo as landscape only when its light shows no other scene. The save's report now says so.
3. A save (a job) and a **Delete** (a click) in one process could write the profile at the same
   time. One lock per process now holds both, and a part file's name carries its thread. A
   command line and the app writing at once can still lose one change (a `ponytail:` note).
4. The 1.5 of a saved Style's strength copied Auto's. Both read `contract.AUTO_MAX_STRENGTH`.
5. The spec counted 25 reversions where its table has 24. Corrected.

**Changed after the prototype.**

- A run that names a style no table holds, or none, is edited as Simple (`styles.style_for`; a
  line in test 12). Walk step 9 showed Simple for a photo that still names a deleted Style while
  the engine ran something else. Recorded under "Decisions" and in the plan's table. A sidecar
  note that says so is written since ("Found on the way" 1).
- Checker points 2 to 4: a line in `style_save.lines` (asserted in test 2), the lock and the part
  file's name in `style_save`, and `AUTO_MAX_STRENGTH` in `contract.py` and `pipeline.py`.

**Found on the way, in the build.**

7. **Photo editor's Export of a photo with a manual change fails after the file is written.**
   - LightCraft refuses to clean up the full-size copy (`photo.deletePermanently`: "no photos
     selected"), so `exportPhoto` throws from its `finally`.
   - The export lies in AutoEdit Exports, but the page records nothing until the folder is
     opened again. The next **Export** says "Open or link the original through AutoEdit before
     exporting."
   - It happened twice in a row, the second time without leaving the page, with LightCraft
     0.21.1, the version F58 probed.
   - The code is in `editor_native.js` and `editor_host.js`, which F70 does not touch.
   - Fixed since: Export puts back LightCraft's filter, selects the photo again and never fails
     over the copy's clean-up (`tests/js/editor_export.cjs`).
8. **The Folder's line after a batch** reads "Done: 1 photo in AutoEdit Exports · 1 to look at"
   when both photos were exported and one of them is to look at: the count is of finished photos
   only (`folder.js`). It did before F70. Fixed since: the line counts the photos to look at too,
   as Automatic does (`tests/js/folder_scenes.cjs`).

## Decisions taken without the owner on 2026-12-13

Offer **Check pairs** beside **Save the Style**. Both use the same eligible files and profile
minimum. Checking only inspects file identities and project metadata. The number still needed
is a lower bound until Save compares framing and measures scenes. Refuse to start inference
when the total alone cannot meet the minimum. Leave the learning thresholds unchanged.

## Result of the Studio check

The previous project filter counted disabled and zero-strength layers, including cancelled
offsets, and missed brush-only corrections. Evaluate active offsets using the export fold.
Require distinct, approved files and a current export. With two licensed originals and one
export, the check reported one candidate and at least eleven more needed. Selecting the originals
as their own finished folder returned zero. No personal Style was saved.
