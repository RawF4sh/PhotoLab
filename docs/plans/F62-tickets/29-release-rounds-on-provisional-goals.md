# 29. Release rounds on the provisional goals

Status: done
Spec: [F62](../F62-auto.md), milestone M4
Who: Builder (Sonnet, medium) for the tool, then a Checker (Opus, high) on the diff. The round: the
session, a Checker for each of its two looks, then the owner.

**No owner decision blocks the build or the daylight round.** On 2026-11-30 the owner decided that
the release rounds (tickets 16 to 19) run on the goals Auto has today, and that the blind vote
decides (spec, O7). Two things still stand in the way. The release tool opens a blind gallery only
for a goal with 45 screened pairs, and Auto's goal has none. And nobody had counted which originals
on disk are still held back. This ticket settles both, and lays out the daylight round (ticket 18)
step by step, up to the point where only the owner can go on.

What the count found:

- **The owner's own photos are spent.** Every capture day of the Swiss folder and of the Dolomites
  folder holds development frames, and the card folder of tickets 25 to 28 is out.
- **What is held back is public material:** 113 camera originals from 90 shoots. 103 are camera
  samples from raw.pixls.us, 7 are FiveK originals and 3 are free RAW test files. Auto reads 31 of
  them as daylight, 6 as twilight, 1 as sunset and 5 as mist.
- **Daylight can run now.** Of the 31, a Checker's blind look takes out those that are no
  landscape photograph. By the Planner's eye 12 to 17 stay, and the round then has 11 to 16 photos,
  each from a shoot of its own. They are strangers' camera samples, not a trip and not the owner's
  photos (O1).
- **Twilight, sunset and mist wait for photos.** Each has fewer than ten before any look, and
  neither switch the owner could throw changes that (O2 to O4).

## What to build

**What stands in the way.** `scripts/auto_release.py gallery` refuses a round whose goal has fewer
than 45 screened pairs. It reads the count from every Auto sidecar (`audit.auto.photos`), which the
pipeline copies from `[<goal>.meta] photos` in `targets.toml`. All four scenes use `auto_landscape`
today, and its count is 0. The free pair source kept 20 daylight, 6 sunset, 2 twilight and 2 mist
pairs, so no scene has a measured goal and no round can reach the vote. No test holds the refusal
either: with the line deleted, the five tests of `tests/test_auto_release.py` still pass.

**The rule.** A round says what its goal rests on, and the tool checks the claim against the count.

| The goal's screened pairs | Without `--provisional` | With `--provisional` |
|---|---|---|
| 45 or more: a measured goal | gallery, recorded as `measured` (as today) | refused |
| none: a provisional goal | refused (as today) | gallery, recorded as `provisional` |
| 1 to 44: neither | refused (as today) | refused |

- The option does not lower the 45. It says "this round runs on a goal nobody measured", and the
  tool agrees only when the count is 0. A measured round cannot take it, so it can never hide what
  a round ran on. A table with 1 to 44 pairs should not exist (ticket 14 keeps such a scene on the
  broader goal) and passes neither way.
- The round record `scene-round.json` gains three fields: `goal` (`measured` or `provisional`),
  `target` (the goal's table, `auto_landscape` today) and `calibration_pairs`.
- `vote` refuses a record that does not name its goal, and prints one line with the result and
  the goal, for example
  `daylight: owner vote passed on the provisional goal auto_landscape (0 screened pairs).`
  That line is what a release decision quotes: in the scene's ticket, in the spec's table of
  rounds, and as a comment on the scene's `released` line in `auto.toml`.

**What it cannot do.** `measure`, the held-out check, the visible-difference bar, the automatic
checks, the panel check and the 7-of-10 rule are untouched. Nothing under `src/` changes: no pixel,
no default, no sidecar. The option sets no release flag. `released = true` is written by hand,
after the owner's own vote, in the scene's ticket and never in this one.

**1. `scripts/auto_release.py`**

The patch of sections 1 and 2 applies cleanly to the working tree of 2026-11-30
(`git apply --check`). The Planner built it on a copy of `src/`, `scripts/` and the test file and
ran it there (Comments).

```diff
--- a/scripts/auto_release.py
+++ b/scripts/auto_release.py
@@ -7,8 +7,12 @@
 and sidecar_sha256 in its method entry. Panel JSON maps each Auto render's SHA256 to a list of visible faults (empty
 after inspecting a clean photo). Files and individual results stay in the private round folder.
 
+A goal with no screened pairs is provisional. Its round opens a gallery only with --provisional;
+the round record and the vote line then name the goal, and so does the release decision.
+
   python -I scripts/auto_release.py measure twilight comparisons.json report.json
   python -I scripts/auto_release.py gallery twilight comparisons.json panel.json gallery
+  python -I scripts/auto_release.py gallery --provisional twilight comparisons.json panel.json gallery
   python -I scripts/auto_release.py vote gallery/manifest.csv gallery/results.csv
 """
 
@@ -149,11 +153,18 @@
             "automatic_checks": not any(p["faults"] or p["new_review"] or p["new_review_mark"] for p in photos)}
 
 
-def gallery(manifest, scene, panel, out):
+def gallery(manifest, scene, panel, out, provisional=False):
     report = measure(manifest, scene)
     if not report["visible"] or not report["automatic_checks"]:
         raise ValueError("visible difference or automatic checks missed the release bar")
-    if any(p["calibration_pairs"] < 45 for p in report["photos"]):
+    # A measured goal rests on 45 or more screened pairs. A goal with none is provisional. The
+    # owner's vote may release a scene on it (owner, 2026-11-30), but only in a round that says so.
+    first = report["photos"][0]     # measure() holds every photo of the round to one goal and one count
+    target, pairs = first["target"], first["calibration_pairs"]
+    if provisional and pairs:
+        raise ValueError("a provisional round needs a goal without screened pairs; "
+                         "a measured goal runs without --provisional")
+    if not provisional and pairs < 45:
         raise ValueError("the owner gallery requires measured goals backed by at least 45 screened pairs")
     hashes = {p["render_sha256"] for p in report["photos"]}
     if (not isinstance(panel, dict) or len(hashes) != len(report["photos"]) or set(panel) != hashes
@@ -181,7 +192,9 @@
     if result["failed"] or result["photos"] != len(rows):
         raise ValueError("blind gallery is incomplete")
     write_json(out / "scene-round.json", {"scene": scene, "gallery_id": result["gallery_id"],
-                                         "manifest_sha256": checksum(out / "manifest.csv")})
+                                         "manifest_sha256": checksum(out / "manifest.csv"),
+                                         "goal": "provisional" if provisional else "measured",
+                                         "target": target, "calibration_pairs": pairs})
 
 
 def vote_passes(result):
@@ -190,10 +203,16 @@
             and total == expected and expected >= 10 and 0 <= wins <= total and wins * 10 >= 7 * expected)
 
 
-def score_round(manifest, results):
+def round_record(manifest):
     record = json.loads((manifest.parent / "scene-round.json").read_text())
-    if record["scene"] not in LANDSCAPES or record["manifest_sha256"] != checksum(manifest):
+    if (record["scene"] not in LANDSCAPES or record["manifest_sha256"] != checksum(manifest)
+            or record.get("goal") not in {"measured", "provisional"}):
         raise ValueError("votes must use the manifest from this checked scene round")
+    return record
+
+
+def score_round(manifest, results):
+    record = round_record(manifest)
     with manifest.open(newline="") as fh:
         for row in csv.DictReader(fh):
             photo, slot = row["photo"], row["slot"]
@@ -206,6 +225,14 @@
     return vote_passes(score(str(results), str(manifest), pair=("autoedit", "baseline")))
 
 
+def vote_line(manifest, results):
+    """The owner's result and the goal the round ran on: the line a release decision quotes."""
+    passed = score_round(manifest, results)
+    record = round_record(manifest)
+    return passed, (f"{record['scene']}: owner vote {'passed' if passed else 'has not passed'} on the "
+                    f"{record['goal']} goal {record['target']} ({record['calibration_pairs']} screened pairs).")
+
+
 if __name__ == "__main__":
     parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
     commands = parser.add_subparsers(dest="action", required=True)
@@ -215,6 +242,8 @@
         sub.add_argument("manifest", type=Path)
         if command == "gallery":
             sub.add_argument("panel", type=Path)
+            sub.add_argument("--provisional", action="store_true",
+                             help="the goal has no screened pairs; the round record and the vote line say so")
         sub.add_argument("out", type=Path)
     sub = commands.add_parser("vote")
     sub.add_argument("manifest", type=Path)
@@ -223,8 +252,8 @@
     if args.action == "measure":
         write_json(args.out, measure(args.manifest, args.scene))
     elif args.action == "gallery":
-        gallery(args.manifest, args.scene, json.loads(args.panel.read_text()), args.out)
+        gallery(args.manifest, args.scene, json.loads(args.panel.read_text()), args.out, args.provisional)
     else:
-        passed = score_round(args.manifest, args.results)
-        print("Owner vote passed." if passed else "Owner vote has not passed.")
+        passed, line = vote_line(args.manifest, args.results)
+        print(line)
         raise SystemExit(0 if passed else 1)
```

The Builder changes no other line of the tool. `score_round` keeps its answer (true or false), so
the test that exists keeps its assertions.

**2. Tests** (`tests/test_auto_release.py`)

The fixture of the round test that exists moves into a helper, `_round(tmp_path, pairs=45)`; that
test keeps every assertion. Three tests are new. The first holds the refusal the tool has today,
which nothing held: it passes before the change and after it. The second is the provisional path,
from the gallery to the vote line. The third is the option's own limits.

```diff
--- a/tests/test_auto_release.py
+++ b/tests/test_auto_release.py
@@ -34,7 +34,9 @@
             release.held_out([dev, {**rows[0], **change}, *rows[1:]], "mist")
 
 
-def test_private_round_binds_checker_findings_to_candidate_and_opens_blind_gallery(tmp_path):
+def _round(tmp_path, pairs=45):
+    """Ten held-out sunsets of ten shoots beside one development capture, each rendered as Simple and
+    as Auto. `pairs`: the screened pairs behind the goal, as the Auto sidecars record them."""
     rows = [{"capture_id": "previous", "source_sha256": digest("dev"), "group": "used", "split": "development"}]
     for i in range(10):
         grey = np.full((18, 24, 3), 65+i, dtype=np.uint8)
@@ -46,7 +48,7 @@
             Image.fromarray(grey if method == "baseline" else grey+32).save(output)
             audit = {"run_config": {"style": style, "intensity": 1 if style == "auto" else .8}, "output": output.name, "config_digest": "same"}
             if method == "autoedit":
-                audit["auto"] = {"scene": "sunset", "target": "auto_sunset", "photos": 45,
+                audit["auto"] = {"scene": "sunset", "target": "auto_sunset", "photos": pairs,
                                  "fallback": "", "fault_check": {"failures": []}}
             sidecar = output.with_suffix(".json")
             sidecar.write_text(json.dumps(dict(scene="sunset", style=style, confidence=1, image=source.name, audit=audit)))
@@ -55,6 +57,11 @@
                          scene="sunset", group=f"shoot{i}", split="holdout", methods=methods))
     manifest = tmp_path / "gallery-comparisons.json"
     manifest.write_text(json.dumps({"entries": rows}))
+    return manifest, rows
+
+
+def test_private_round_binds_checker_findings_to_candidate_and_opens_blind_gallery(tmp_path):
+    manifest, rows = _round(tmp_path)
     report = release.measure(manifest, "sunset")
     assert report["visible"] and report["automatic_checks"]
     panel = {p["render_sha256"]: [] for p in report["photos"]}
@@ -127,3 +134,61 @@
     for view, name in zip(views, files):
         assert np.array_equal(view, load_image(str(name)).rgb)
     assert release.visible_distance(*views) > 5
+
+
+def _clean_panel(manifest):
+    return {p["render_sha256"]: [] for p in release.measure(manifest, "sunset")["photos"]}
+
+
+def test_a_goal_with_fewer_than_45_screened_pairs_opens_no_gallery(tmp_path):
+    for pairs in (0, 44):
+        folder = tmp_path / str(pairs)
+        folder.mkdir()
+        manifest, _ = _round(folder, pairs)
+        with pytest.raises(ValueError, match="at least 45 screened pairs"):
+            release.gallery(manifest, "sunset", _clean_panel(manifest), folder / "gallery")
+        assert not (folder / "gallery").exists()
+
+
+def test_a_provisional_round_says_so_in_its_record_and_in_the_vote_line(tmp_path):
+    # F62 ticket 29: the owner's vote may release a scene on a goal with no screened pairs.
+    manifest, _ = _round(tmp_path, 0)
+    release.gallery(manifest, "sunset", _clean_panel(manifest), tmp_path / "gallery", provisional=True)
+    record_file = tmp_path / "gallery/scene-round.json"
+    record = json.loads(record_file.read_text())
+    assert (record["goal"], record["target"], record["calibration_pairs"]) == ("provisional", "auto_sunset", 0)
+    gallery_manifest = tmp_path / "gallery/manifest.csv"
+    with gallery_manifest.open() as f:
+        cards = [c for c in csv.DictReader(f) if c["method"] == "autoedit"]
+
+    def vote(wins):
+        results = tmp_path / "fixture-votes.csv"
+        with results.open("w", newline="") as f:
+            writer = csv.DictWriter(f, fieldnames=["gallery_id", "photo", "best_slot"])
+            writer.writeheader()
+            for n, card in enumerate(cards):
+                writer.writerow(dict(gallery_id=card["gallery_id"], photo=card["photo"],
+                                     best_slot=card["slot"] if n < wins else "tie"))
+        return release.vote_line(gallery_manifest, results)
+
+    assert vote(7) == (True, "sunset: owner vote passed on the provisional goal auto_sunset (0 screened pairs).")
+    assert vote(6) == (False, "sunset: owner vote has not passed on the provisional goal auto_sunset (0 screened pairs).")
+    # A round record that does not name its goal is not from a checked round.
+    record_file.write_text(json.dumps({k: v for k, v in record.items() if k != "goal"}))
+    with pytest.raises(ValueError, match="checked scene round"):
+        vote(7)
+
+
+def test_provisional_is_only_for_a_goal_without_screened_pairs_and_a_measured_round_says_measured(tmp_path):
+    rounds = {}
+    for pairs in (44, 45):
+        folder = tmp_path / str(pairs)
+        folder.mkdir()
+        rounds[pairs] = manifest, out = _round(folder, pairs)[0], folder / "gallery"
+        with pytest.raises(ValueError, match="without --provisional"):
+            release.gallery(manifest, "sunset", _clean_panel(manifest), out, provisional=True)
+        assert not out.exists()
+    manifest, out = rounds[45]
+    release.gallery(manifest, "sunset", _clean_panel(manifest), out)
+    record = json.loads((out / "scene-round.json").read_text())
+    assert (record["goal"], record["target"], record["calibration_pairs"]) == ("measured", "auto_sunset", 45)
```

On the tree as it is, the first new test passes and the other two fail with a `TypeError`
(`gallery` has no `provisional`).

**3. Docs.**

- `CHANGELOG.md`, under "Scene-based Auto (F62)", after the entry that begins "Auto reads a camera
  JPEG taken before sunrise as twilight": "The private release tool takes a round on a provisional
  goal. `scripts/auto_release.py gallery --provisional` opens the owner's blind gallery for a goal
  with no screened pairs, and the round record and the vote line name that goal. Without the option
  a goal still needs 45 screened pairs. No scene is released by this."
- `docs/plans/F62-auto.md`, section "Running the private pair and release rounds": the sentence
  "The `gallery` command checks measured-goal provenance (to be changed so a provisional goal
  passes, per O7), automatic results and the checker's per-render verdicts before publishing a
  blind gallery." becomes "The `gallery` command checks what the goal rests on (a measured goal
  needs 45 or more screened pairs; a provisional goal has none and needs `--provisional`),
  automatic results and the checker's per-render verdicts before publishing a blind gallery." And
  "The tool reports the result. The scene release flag is a separate recorded decision." becomes
  "The tool reports the result with the goal the round ran on. The scene release flag is a
  separate recorded decision, and it names that goal."

## The originals still held back

**The rule.** A photo is held back for a scene's round when all of this holds.

1. **No record of use holds its file**, by SHA256. The records: the development record of
   2026-11-25 (the candidates of the 120, the development sheet, the development frames of the two
   trips, the owner's three examples), the 97 development labels of ticket 02, the 96 screened
   Play Raw originals, and the FiveK lists of the F60 and F61 rounds.
2. **No photo of its shoot is in those records.** A shoot is what the development labels call one:
   the capture day for the owner's photos, camera and capture day for FiveK and the test RAW files,
   source and capture day for raw.pixls.us and Wikimedia Commons.
3. **It carries a clock time.** A batch run evens out the frames of one folder and one day. A frame
   without a time has no day, and the run would even it out with unrelated frames.
4. **It is a camera original, not a finished picture.** F61 found that a round on finished
   pictures goes to the edit that does least.
5. **Auto, given the photo alone, reads it as the round's scene**, with a goal and no fallback.
   The release tool asks the same of every held-out photo (`measure`), so the round is on what
   Auto does to the photos it calls daylight, its own misreadings among them.
6. **A Checker who has seen no render does not call it "no landscape photograph"**, by the skip
   rule of the two labelled sets (people as the subject, interiors, close-ups, objects, city
   streets), with test charts and fisheye frames added.

**The owner's folders hold nothing that is held back.**

- **The Swiss folder:** 800 files, 532 frames, three capture days. All 345 RAW frames were scored
  in tickets 25 to 28, and 27 originals are in the development record. Every one of the three days
  holds both. The 187 frames that exist only as a JPEG were taken on those days.
- **The Dolomites folder:** 110 RAW frames on seven days, all in the development record and 85 of
  them in the 120. Everything else in that folder (their camera JPEGs, a second selection, ten
  set-aside frames) is from the same seven days.
- **The card folder of tickets 25 to 28:** 1,581 frames. Out, as the owner said.
- **The 96 Play Raw originals:** all were screened for M2, kept or not, and 36 are in the
  development labels.
- **The before-and-after examples the owner supplied:** small web pictures, and three of them gave
  the provisional goal.

**What else is on disk** is public material from the F60 web loop and the test folder.

| Public originals on disk | Files | Used by F62 | Their shoot used by F62 | Used only by F60 or F61, or their shoot | No clock time | Held back |
|---|---:|---:|---:|---:|---:|---:|
| FiveK originals | 150 | 81 | 23 | 39 | 0 | 7 |
| raw.pixls.us camera samples | 150 | 20 | 3 | 0 | 24 | 103 |
| Free RAW test files (`testImages/`) | 10 | 6 | 1 | 0 | 0 | 3 |
| Wikimedia Commons files | 40 | 5 | 1 | 0 | 8 | 26, all finished pictures |
| All | 350 | 112 | 28 | 39 | 32 | 113 originals from 90 shoots, and 26 finished pictures |

- **FiveK.** F62 used 81: the 65 candidates of the 120, six of them again on the development sheet,
  and 16 more among the 18 development labels. 23 more share camera and day with one of those. Of
  the other 46, the F60 and F61 rounds used 36 (measured pairs, tuning photos and F61's own
  held-back photos), and 3 share a shoot with one of those.
- **raw.pixls.us and Commons.** F60 only checked that these files decode. Ticket 02 labelled 25 of
  them.

**Per scene, as Auto reads each photo alone.** Photos, with shoots in brackets. Rule 6 is not
applied here: it is the Checker's blind look, the second step of a round.

| | Daylight | Twilight | Sunset | Mist | The broader landscape scene | No landscape for Auto |
|---|---:|---:|---:|---:|---:|---:|
| Held back: the 113 camera originals | 31 (30) | 6 (6) | 1 (1) | 5 (5) | 14 | 56 |
| With the 39 FiveK originals of F60 and F61 (O3) | 40 (38) | 20 (18) | 3 (3) | 10 (10) | 18 | 61 |
| With the 26 finished pictures (O4) | 53 (52) | 7 (7) | 1 (1) | 6 (6) | 14 | 58 |

- **Daylight: 31 photos from 30 shoots.** 14 show their own sky or light. 17 said daylight by
  default: no sky in the frame, a clipped one, or one Auto cannot read. The Planner looked at the
  31 as thumbnails, before any render exists. 12 are plainly landscape photographs, 5 are on the
  border (a road seen through a windscreen, a boat on a canal, a pond in a park) and 14 are not
  (close-ups, houses, a sign, a fisheye frame). The Checker's blind look decides. If it leaves
  fewer than ten, daylight waits as well.
- **Twilight 6, sunset 1, mist 5.** Fewer than ten before any look: these three rounds wait for
  photos from the owner (O2).
- **The owner's two switches would not start another round.** With the FiveK originals of the
  earlier rounds, twilight has 20 by Auto's reading, and by the Planner's eye most of those are
  streets and monuments at night. Mist would have 10, a skyline and a shop front among them.
  Finished pictures add next to nothing outside daylight.

**The record.** `out-webloop/f62/development.json` (2026-11-25) lists 205 captures, 201 distinct
files. It keeps all 65 FiveK originals under one group, so the tool's shoot check could not see a
FiveK shoot, and it is older than the development labels and tickets 25 to 28. The harness below
writes a fuller record beside itself, `used.json`, and leaves the old file as it is: 395 files with
their hashes and 292 shoots, 20 of them the clock days of the card folder. Every round manifest
carries those 395 rows, so the tool's own check (`held_out`: no shared file, no shared shoot) runs
against every file on record. The card folder's days have no files on record; the harness leaves
their shoots out when it builds the pool.

**The harness.** `t29_round.py` is in the Planner's scratch folder `t29/`, with the SAM 3 masks of
its scene pass (`masks/`). The session copies both into `out-webloop/f62/release/` before the
round. The harness reads the photo folders and never writes into them; it writes beside itself,
and nothing it writes is committed. Its steps are the commands of the next section.

## The daylight round (ticket 18)

Run from the repository root. SAM 3 jobs run one at a time, on `.venv/bin/python`; the session
starts the three long ones (the scene pass and the two renders) in the background. Everything a
step writes stays under `out-webloop/f62/release/`. Only counts leave that folder: no file name,
no photo, no single result.

```
R=out-webloop/f62/release
T=$R/t29_round.py
```

**Step 1. The record, the pool and the scene pass** (session).

```
mkdir -p $R && cp <t29>/t29_round.py $R/ && cp -R <t29>/masks $R/
.venv/bin/python -I $T used
.venv/bin/python -I $T pool
.venv/bin/python -I $T scenes
.venv/bin/python -I $T count
```

`<t29>` stands for the Planner's scratch folder; the session knows its path. `used` and `pool`
print the counts of the record and of the table of public originals above. `scenes` sends each of
152 photos through the real pipeline alone (decode, SAM 3, stats, scene)
and renders nothing: about ten minutes with the copied masks, about 25 without them. `count` must
print the first two rows of the per-scene table above (the third needs `scenes --finished`). If it
does not, the classifier or the photo folders have changed since 2026-11-30: stop, and record the
new counts in this ticket before going on.

**Step 2. The blind look** (Checker, Opus, high: a fresh agent that sees originals only).

```
.venv/bin/python -I $T look daylight
```

This writes numbered thumbnails of the daylight candidates into `$R/daylight/look/`. The Checker
opens every one and lists the numbers that are no landscape photograph, by rule 6, in
`$R/daylight/skip-numbers.json` (a list such as `["004", "017"]`; an empty list if none). It
judges nothing else, and it is told nothing about Auto. No render exists yet, so the look cannot
favour either edit.

**Step 3. The pick** (session).

```
.venv/bin/python -I $T pick daylight
```

At most 24 photos: one from each shoot in turn, in an order drawn from a fixed seed; within a
shoot no two frames less than ten minutes apart; one shoot for each calendar day. The pick copies
the originals into `$R/daylight/originals/` under neutral names (`daylight-01` and so on) and
cannot be repeated. They are copies, not links: the release tool resolves a link to the original's
own name, and a render's sidecar carries the name the run was given. With fewer than ten photos
the pick copies nothing and the round waits (O2).

**Step 4. The sheet: Simple and Auto** (session, in the background, one after the other).

```
AUTOEDIT_PROFILE= PYTHONPATH=src .venv/bin/python -m autoedit.cli run $R/daylight/originals $R/daylight/simple --backend sam3
AUTOEDIT_PROFILE= PYTHONPATH=src .venv/bin/python -m autoedit.cli run $R/daylight/originals $R/daylight/auto --backend sam3 --style auto --auto-unreleased
```

Full size, default settings, no profile: about 16 seconds a photo for Simple and 45 for Auto. The
two commands differ in the style and the preview option only, which is all the tool allows
(`matching_settings`). Nothing under `src/` changes between the two runs: the tool holds the
configs to that (one config digest for every render), and the session checks that
`git status --short src` prints the same before the first run and after the second. Both runs
must end with 0 failed. A failure stops the round, and ticket 18 records it as a count. Nobody
opens an export yet.

**Step 5. The bars the tool measures** (session).

```
.venv/bin/python -I $T manifest daylight
.venv/bin/python -I scripts/auto_release.py measure daylight $R/daylight/comparisons.json $R/daylight/report.json
.venv/bin/python -I $T bar daylight
```

`manifest` writes the round manifest: the development rows of `used.json` and one held-out row for
each picked photo whose Auto sidecar still says daylight. `measure` checks the round (ten or more
held-out photos, no file or shoot shared with development, both arms from the same settings) and
measures it. `bar` prints the numbers and no name:

| Bar (spec, M4 and O4) | Passes when | If it is missed |
|---|---|---|
| Visible difference from Simple | the median OKLab distance (×100) is 5 or more, and 3 or more on 80 % of the photos | **The round stops.** Ticket 18 records the median and the count at 3 or more. Nobody opens a render. Limits or goal are revisited first: a later planning step, not this ticket |
| Automatic checks | no photo with an added fault, none with a new review mark against Simple | **The round stops.** Ticket 18 records the two counts. A later planning step |

**Step 6. The fault panel** (Checker, Opus, high: a fresh agent).

```
.venv/bin/python -I $T sheet daylight
```

For each photo this writes four pictures into `$R/daylight/sheet/`: Simple beside Auto, whole
(`01-whole.jpg`) and at 100 % in three places (`01-a.jpg`: where Auto changed most, `01-b.jpg`:
the sharpest border of that change, where a halo sits, `01-c.jpg`: the brightest spot). Left is
Simple, right is Auto. The Checker opens all four for every photo, and may cut further crops from
the exports itself, read-only. It names every fault that Auto added and Simple does not have: a
halo, banding, a blotch, a blown light source or a light made grey, a wrong skin colour, or
anything else that looks broken. It does not say which edit it likes: that is the owner's vote. It
writes `$R/daylight/sheet/verdicts.json`, with an entry for every photo: `{"01": [], "02": ["a
light band along the ridge"]}`.

```
.venv/bin/python -I $T panel daylight
```

One fault on one photo and **the round stops**: ticket 18 records how many photos have a fault
and what kind, in words. The gallery command refuses such a panel in any case.

**Step 7. The blind gallery** (session).

```
.venv/bin/python -I scripts/auto_release.py gallery --provisional daylight $R/daylight/comparisons.json $R/daylight/panel.json $R/daylight/gallery
```

The session then records the counts in ticket 18 and in the spec's table of rounds: held-out
photos and shoots, the median distance, the photos at 3 or more, the panel's result, and "goal:
provisional (`auto_landscape`, 0 screened pairs)". Here the round waits for the owner (O1).

**Step 8. After the owner's vote** (session, in ticket 18).

```
.venv/bin/python -I scripts/auto_release.py vote $R/daylight/gallery/manifest.csv $R/daylight/gallery/results.csv
```

The session never writes `results.csv` and never fills in a vote. It records the tool's line in
ticket 18. Only if the line says "passed": `released = true` under `[scene.daylight]` in
`auto.toml`, with the line as a comment beside it, and then the checks of ticket 18's "Done when".
If it says "has not passed", the flag stays false.

**A round spends its photos once somebody acts on what they showed.** A round that stops at the
visible-difference bar has let two numbers out and no picture: its photos stay held back for the
repeat. A round that stops at the automatic checks or at the panel, or that loses the vote, is
mended on what its photos showed. The session then renames the round's folder (`daylight` to
`daylight-1`), puts a `spent.txt` with the reason into it and runs `used` and `pool` again: the
photos join the record of use, and the repeat needs other photos.

**The other three rounds** (tickets 16, 17 and 19) run the same eight steps with their scene's
name, once the scene has ten photos (O2).

## Tasks

Tiers as in [AGENT_ROUTING.md](../../AGENT_ROUTING.md). Every brief carries the standing rules: no
commit, stash, reset or branch switch; no download or install; no absolute local path, no personal
detail and no photo file name in a file that gets committed.

| Task | Tier | What | Proof |
|---|---|---|---|
| T1 | Builder (Sonnet, medium) | The patch of sections 1 and 2 and the two doc edits of section 3. Files: `scripts/auto_release.py`, `tests/test_auto_release.py`, `CHANGELOG.md`, `docs/plans/F62-auto.md`. No other file | `PYTHONPATH=src python3 tests/run_all.py test_auto_release.py`: 8 passed, 0 failed |
| T2 | Session | Both suites, the stub run and the public-repo check, in the background | "Done when", first four points |
| T3 | Checker (Opus, high) | The diff against this ticket, read-only | findings as `file:line` |
| R1 | Session | Step 1 | `count` prints the first two rows of this ticket's per-scene table |
| R2 | Checker (Opus, high) | Step 2, the blind look | `skip-numbers.json` |
| R3 | Session | Steps 3 and 4 | the pick's line; two runs with 0 failed |
| R4 | Session | Step 5 | the three lines of `bar`; stop here if a bar is missed |
| R5 | Checker (Opus, high) | Step 6, the fault panel | `verdicts.json`, an entry for every photo |
| R6 | Session | Step 7, and the counts into ticket 18 and the spec | the gallery folder; `scene-round.json` says `provisional` |
| — | The owner | O1, the blind vote | `results.csv` in the gallery folder |
| R7 | Session, after the owner | Step 8, in ticket 18 | the tool's line |

## Left out

- **A lower number than 45.** The 45 stands for every measured goal. The option names the one case
  the owner decided: a goal with no screened pairs at all.
- **Telling a provisional goal by its count alone, with no option.** A count of 0 would then open
  a gallery by itself. So would a measured table that lost its count, or a sidecar that never
  carried one: the tool reads a missing count as 0. The option is one word, and it puts the
  decision into the round record.
- **A check that ties a release to the goal it was voted on.** The spec asks that a released scene
  goes through its round again before a measured goal ships (M2). Nothing in the code holds that:
  `released` belongs to the scene, whichever table its route points at. Until then the comment on
  the `released` line names the goal. Bring the check with ticket 14's first measured goal for a
  released scene: its writer sets `released = false` for a scene whose route it changes.
- **A result file written by `vote`.** The line is the result, and the scene's ticket keeps it.
- **A finer shoot for the two trips.** With a new shoot after every ten minutes without a frame,
  the Swiss folder falls into ten groups, and every one holds a development frame. Nothing is
  freed.
- **The FiveK originals of the F60 and F61 rounds** (39 with their shoots), and **finished
  pictures** (26). Both are the owner's to allow (O3, O4), and neither would start a second round.
- **Photos without a clock time** (24 camera samples, 8 Commons files). Rule 3.
- **The contact sheet's panel mode for the fault panel.** It renders its own two arms from two
  config folders and has no preview option, so an unreleased scene would come out as Simple twice.
  The panel has to look at the very files the vote uses: their hashes bind the verdicts.
- **A check of fresh photos against the card folder's files.** The record holds that folder's
  twenty clock days, not its hashes. A fresh folder from the same camera and the same days is left
  out by its days.
- **What follows a missed bar:** other limits, another goal, or another bar (spec, O4). A later
  planning step.
- **The rounds for twilight, sunset and mist.** They wait for photos (O2).

## Done when

- `PYTHONPATH=src python3 tests/run_all.py test_auto_release.py` passes with 8 tests, three more
  than today, and `PYTHONPATH=src python3 -m pytest --collect-only -q tests/test_auto_release.py`
  collects 8.
- The whole suite is green on both interpreters: `PYTHONPATH=src python3 tests/run_all.py` and
  `PYTHONPATH=src .venv/bin/python tests/run_all.py`. Nobody edits `src/` or `tests/` while a
  suite runs.
- `PYTHONPATH=src python3 -m autoedit.cli run ./test-corpus <scratch>/out --backend stub`
  completes with sidecars and manifest. This ticket changes no file under `src/`, so no default
  pixel can move: `git diff --stat -- src` reads the same before T1 and after it.
- `python3 scripts/check_public_repo.py` passes. CHANGELOG and the spec's two sentences are
  updated.
- The Checker (Opus, high) has reviewed the diff against this ticket, read-only, with findings as
  `file:line`, each fixed or answered.
- The daylight round has run as far as it goes without the owner. Either it stopped at a bar, and
  ticket 18 and the spec's table hold the counts; or its gallery stands, `scene-round.json` says
  `provisional`, and ticket 18 says the vote is the owner's.
- No tone report and no contact sheet for this ticket: it changes no pixel.
- No git writes: the owner gets a commit block.
- Not part of this ticket's "done": the owner's vote, any `released = true`, and the rounds for
  twilight, sunset and mist.

## Decisions taken without the owner

| Decision | Chosen | Reverse it by |
|---|---|---|
| Is a FiveK original spent when only the F60 or F61 rounds used it? The spec says "never used for M1 to M3", and those rounds came before F62 | Spent. F61's tuning photos shaped machinery Auto still uses, and its held-back photos have been judged once | `--earlier` on `look`, `pick` and `manifest` (O3) |
| Is a finished picture an original? | No. F61 found that a round on finished pictures goes to the edit that does least | `--finished` on `scenes`, `look` and `pick` (O4) |
| What a shoot is | The keys the development labels already use: the capture day for the owner's photos, camera and day or source and day for public files | none intended: a finer key frees nothing (Left out) |
| A photo Auto reads as daylight and the eye would not | Stays in the round, unless it is no landscape photograph at all. The round is on what Auto does to the photos it calls daylight | The Checker's look also lists photos of another scene; the round is then on photos both agree on |
| Which photos a round takes | All that are held back, 24 at most: shoots in turn, frames ten minutes apart, one shoot a day, from a fixed seed | `MOST` and `APART` at the top of the harness |
| When a stopped round has spent its photos | At the automatic checks, at the panel, or with a lost vote. Not at the visible-difference bar, where no picture is opened | Mark a round that missed that bar as spent too (`spent.txt`) |
| A goal with 1 to 44 screened pairs | Refused with and without the option | The two conditions in `gallery` |
| May FiveK originals stand in a release round? The owner approved them for research evaluation only | Yes, the few that are held back: a private vote is an evaluation, and nothing of them is committed | List their numbers at the look, or drop the source in the harness's `pool` |
| Does the daylight round run on strangers' camera samples? | It is prepared up to the gallery, because the spec asks for held-back originals of the scene and these are the ones on disk. Whether a vote on them releases daylight stays with the owner | O1: the owner votes, or declines and gives photos |
| The names: `--provisional`, and `goal`, `target`, `calibration_pairs` in the round record | As written | A rename in the tool and its test |

## Owner steps

No decision blocks the build or the daylight round.

| | Step | Proposed |
|---|---|---|
| O1 | The blind vote of the daylight round, once its gallery stands. Nobody casts it for the owner. Its photos are strangers' camera samples, with a few research and test originals among them, not the owner's own | Open `out-webloop/f62/release/daylight/gallery/index.html`, choose on every photo, and save the page's `results.csv` into that folder. 7 of 10 or better for Auto releases daylight, on the provisional goal. Or decline the gallery and give daylight photos of your own (O2): the round then runs on those |
| O2 | Photos for twilight, sunset and mist. On disk are 6, 1 and 5 that Auto reads as such, before any look | One or more folders as they came off the card, RAW where there is one, from trips nothing here has used: not the Swiss or the Dolomites trip, not the card folder of tickets 25 to 28. A round needs ten photos that Auto reads as its scene, taken ten minutes apart or more, so thirty of a scene from several days is a safe number. `pool --folder <the folder>` takes them in. Kept private like the other corpora. The same folder can first confirm the scene bar of ticket 03, as long as nothing is changed because of it |
| O3 | The 39 FiveK originals that only the F60 and F61 rounds used | Leave them out, as built. They would add 9 daylight, 14 twilight, 2 sunset and 5 mist photos by Auto's reading, and still start no second round |
| O4 | The 26 finished pictures from Wikimedia Commons | Leave them out, as built. 22 of them are daylight; they would make the daylight round larger and favour Simple |
| O5 | The visible-difference bar after the first sheet (spec, O4) | Nothing to decide before step 5 has printed its numbers. If the bar is missed, the numbers are in ticket 18, and nobody has opened a render |

## Comments

2026-11-30 — Planner (Fable, max). The change to the release tool, the count of what is still held
back, and a harness for the round. Nothing in `src/`, `tests/` or `scripts/` was changed, and no
round was run.

**How the tool change was checked.** On a copy of `src/`, `scripts/` and the test file, with the
patch applied.

- The 8 tests pass on both interpreters, and pytest collects 8. On the tree as it is, the first
  new test passes and the other two fail. The whole suites were not run on the copy: no other test
  and no other script imports the tool. They are T2.
- Nine wrong builds were tried, and each fails at least one test: the option taking any count
  below 45; a count of 0 passing with no option; the 45 check gone; the option passing a measured
  goal; a record without the goal; a record that always says measured; `vote` taking a record
  without a goal; a vote line without the goal; a record without the pair count.
- The command line was run end to end on a fixture round. Without the option the gallery is
  refused (exit 1, no folder). With it the gallery is made and the record says provisional. `vote`
  prints its line and exits 0 for 8 of 10 and 1 for 6 of 10.
- No round record exists on disk, so no old record has to stay readable.

**How the count was made.** Everything was read and nothing written into a photo folder: the web
manifest (773 files), the development record, the labels of the 120 and of the 97, the lists of
the F60 and F61 rounds, the two trip folders with the capture times ticket 25 recorded, and the
card folder's list of times. Then every public original outside F62's records and shoots, 209
files, went through the real pipeline once (decode, SAM 3, stats, scene; one job, no render).
Four of them cannot be decoded; all four are among the files without a clock time. The pass took
about 50 minutes, 21 of them on two wide Commons panoramas. The harness's own `scenes` step then
ran again from the cached masks, on the 152 photos it scores by default: the same answer on every
one, in under ten minutes.

**How the harness was rehearsed.**

- `used`, `pool`, `scenes`, `count` and `look daylight` were run for real, writing into the
  scratch folder.
- `pick daylight` was run in copies of the folder, never in the one the round will use. Without a
  look it takes 24 photos from 24 shoots. With the 14 photos taken out that the Planner would call
  no landscape photograph, it takes 16 from 16 shoots; with the 5 on the border taken out as well,
  11 from 11. A second pick in the same folder is refused. `pick twilight` finds 6 and copies
  nothing.
- `pool --folder` was tried on the Swiss folder and on the ten set-aside Dolomites frames: every
  file comes out as used or as from a used day, none as held back.
- The whole chain from `pick` to `vote` was rehearsed on three development photos: Dolomites
  frames of three days that Auto reads as daylight, copied under neutral names. `pick`, the two
  render commands of step 4 with SAM 3 (0 failed; at full size about 16 seconds a photo for Simple
  and 45 for Auto), `manifest`, the tool's `measure`, `bar`, `sheet`, `panel`, the tool's `gallery`
  and `vote`. The tool ran from a copy in which the minimum of ten photos and the
  visible-difference bar were set aside for the rehearsal, and the ballot was a placeholder that
  was deleted afterwards. What it showed: sidecars of real batch runs pass every other check of
  `measure` (sidecars beside their exports, the settings of the two arms, one config digest); the
  gallery is refused without the option and made with it; the record names `auto_landscape` with 0
  screened pairs; and the gallery's own manifest carries the neutral names only.
- That rehearsal changed the pick. A first one, with links named like the originals, had passed.
  Under neutral names a link fails the tool's name check on every photo, because the tool
  resolves the link to the original. So the pick copies.
- The two render commands of step 4 were run on the smoke corpus with the stub backend. The tool
  accepts their settings as a pair (`matching_settings`), and the Auto sidecar carries
  `auto_landscape` and `photos: 0`.

**How far to trust it.**

- **The scenes are Auto's own, on single photos.** That is what the release tool asks for. It is
  not a label: of the 31 daylight answers, 17 are answers by default.
- **The landscape count is one pair of eyes on thumbnails.** The Checker's look is the one that
  counts, and it may leave fewer than ten.
- **The daylight photos are camera samples.** They come from many cameras, some of them old, and
  almost every photo is a shoot of its own. The round can show whether the owner prefers Auto on
  strangers' daylight frames. It cannot show a shoot that looks alike: with almost every photo a
  shoot of its own, the settings pull has next to nothing to pull.
- **One goal serves all four scenes.** `auto_landscape` is the goal of every round until a scene
  has its own. A scene's round differs in its clipping budget and its light moves, not in its goal.
- **The round may stop at the first bar.** The 12-photo development sheet stood at a median of
  3.88 against the 5 the bar asks for (spec). Step 5 says so without a picture being opened.

**What it will not do.** Release a scene: that is the owner's vote and ticket 18. Start the rounds
for twilight, sunset or mist: they have 6, 1 and 5 photos. Say what to change if a bar is missed.

The Planner's scratch folder `t29/` holds the patch (`t29.patch`), the harness (`t29_round.py`),
the masks of the scene pass (`masks/`) and the planning results.

2026-11-30 — Checker (Opus, high), T3, read-only. The diff of `scripts/auto_release.py` and
`tests/test_auto_release.py` is the ticket's patch line for line; the CHANGELOG entry and the
spec's two sentences read as section 3 asks. No MUST FIX, no SHOULD FIX.

- **The table holds.** 45 pairs without the option: gallery, record `measured`. 0 pairs without
  it, or 44 either way: refused before any folder is made. 0 pairs with it: gallery, record
  `provisional`, `target`, `calibration_pairs`; `vote` prints the goal and the count, and refuses a
  record without `goal`. Nothing in the tool writes outside the gallery folder and `measure`'s
  report: no `released`, no `auto.toml`, nothing under `src/` (`git diff --stat -- src` empty).
- **Mixed goals in one round** (half the photos at 0 pairs, half at 45; or only the first one
  different) are refused with and without the option, by `measure`'s rule of one goal and one
  count per round, before the gallery check reads the first photo. The existing round test holds
  that rule: without it, that test fails.
- **The tests prove what they claim.** `run_all.py test_auto_release.py`: 8 passed, 0 failed;
  pytest collects 8. Against the tool as committed, the first new test passes and the other two
  fail with a `TypeError`. Ten wrong builds on a copy, each caught by at least one test: the
  option's own check gone; the option taking 1 to 44; 0 passing without the option; the 45 check
  gone; the record always `measured`; `vote` taking a record without a goal; the vote line without
  the goal; the record without the count; the one-goal rule in `measure` gone; the option's refusal
  swallowed.
- **Public repo.** `check_public_repo.py` passes. This ticket and the CHANGELOG entry carry no
  home-folder path, no personal detail and no photo file name; the only file names are the neutral
  ones the harness writes.

NOTES, nothing to fix for this ticket:

- `auto_release.py:127` and `:164`: a sidecar without `photos` reads as 0, so `--provisional`
  opens a gallery for it, recorded as provisional with 0 pairs. The ticket leaves this out on
  purpose, and the record says what the round ran on.
- `auto_release.py:206`: `round_record` checks that `goal` is named, not that it agrees with
  `calibration_pairs`, and a record without `target` or `calibration_pairs` stops `vote` with a
  `KeyError`, not the round's `ValueError`. Only a hand-edited record can get there: `gallery`
  writes all three after its checks, and the vote line prints the count whatever the goal says.
- `16-release-twilight.md:38`: the owner's note of 2026-11-30 says the tool "still refuses" a goal
  without 45 pairs. True when written; a line pointing to this ticket would keep it from reading
  as current.

2026-11-30 (session, unattended run): T1 to T3 are done. The Builder applied the patch (8 tests in
`test_auto_release.py`; the refusal test fails with its check removed), both suites are green (1448
passed and 4 skipped; 1452 passed), the stub run completes and the public-repo check passes; the
Checker found nothing to fix. The daylight round then ran through step 5: `count` printed the
ticket's numbers (daylight 31 from 30 shoots, twilight 6, sunset 1, mist 5), the blind look kept 14,
the pick took 13 from 13 shoots, and the bar was missed (median 1.98, 4 of 13 at 3 or more). The
round stopped there, as step 5 says; ticket 18 has the counts.
