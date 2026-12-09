"""F62 release checks use held-out shoots and count ties in the owner's denominator."""
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import auto_release as release


def test_scene_release_requires_complete_held_out_votes():
    assert release.vote_passes({"total": 10, "expected": 10, "wins": {"autoedit": 7}})
    assert not release.vote_passes({"total": 10, "expected": 10, "wins": {"autoedit": 6}})
    assert not release.vote_passes({"total": 10, "expected": 11, "wins": {"autoedit": 10}})
    assert not release.vote_passes({"total": 10, "expected": 10, "wins": {"autoedit": 11}})
    assert not release.vote_passes({"total": 9, "expected": 9, "wins": {"autoedit": 9}})


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def test_holdout_rejects_reused_captures_and_shoots():
    dev = {"source_sha256": digest("dev"), "group": "shoot", "split": "development"}
    rows = [dict(scene="mist", group="new", source_sha256=digest(str(i)), split="holdout") for i in range(10)]
    assert release.held_out([dev, *rows], "mist") == rows
    for change in ({"source_sha256": digest("1")}, {"source_sha256": digest("dev")}, {"group": "shoot"}):
        with pytest.raises(ValueError, match="duplicate capture or development shoot"):
            release.held_out([dev, {**rows[0], **change}, *rows[1:]], "mist")


def _round(tmp_path, pairs=45):
    """Ten held-out sunsets of ten shoots beside one development capture, each rendered as Simple and
    as Auto. `pairs`: the screened pairs behind the goal, as the Auto sidecars record them."""
    rows = [{"capture_id": "previous", "source_sha256": digest("dev"), "group": "used", "split": "development"}]
    for i in range(10):
        grey = np.full((18, 24, 3), 65+i, dtype=np.uint8)
        source = tmp_path / f"photo{i}.png"
        Image.fromarray(grey).save(source)
        methods = {}
        for method, style in (("baseline","standard"), ("autoedit","auto")):
            output = tmp_path / f"{method}-{i}.png"
            Image.fromarray(grey if method == "baseline" else grey+32).save(output)
            audit = {"run_config": {"style": style, "intensity": 1 if style == "auto" else .8}, "output": output.name, "config_digest": "same"}
            if method == "autoedit":
                audit["auto"] = {"scene": "sunset", "target": "auto_sunset", "photos": pairs,
                                 "fallback": "", "fault_check": {"failures": []}}
            sidecar = output.with_suffix(".json")
            sidecar.write_text(json.dumps(dict(scene="sunset", style=style, confidence=1, image=source.name, audit=audit)))
            methods[method] = {"sidecar": sidecar.name, "path": output.name}
        rows.append(dict(capture_id=f"img{i}", source=source.name, source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                         scene="sunset", group=f"shoot{i}", split="holdout", methods=methods))
    manifest = tmp_path / "gallery-comparisons.json"
    manifest.write_text(json.dumps({"entries": rows}))
    return manifest, rows


def test_private_round_binds_checker_findings_to_candidate_and_opens_blind_gallery(tmp_path):
    manifest, rows = _round(tmp_path)
    report = release.measure(manifest, "sunset")
    assert report["visible"] and report["automatic_checks"]
    panel = {p["render_sha256"]: [] for p in report["photos"]}
    with pytest.raises(ValueError, match="checker"):
        release.gallery(manifest, "sunset", {}, tmp_path / "gallery")
    frozen = manifest.read_bytes()
    sc = tmp_path / rows[1]["methods"]["autoedit"]["sidecar"]
    sidecar = sc.read_text()
    bad = json.loads(sidecar)
    for field, value in (("photos", "45"), ("photos", -2), ("photos", 46), ("target", "auto_mist")):
        bad["audit"]["auto"][field] = value
        sc.write_text(json.dumps(bad))
        with pytest.raises(ValueError):
            release.measure(manifest, "sunset")
        bad = json.loads(sidecar)
    bad["audit"]["manual"] = {"engine":"LightCraft"}
    sc.write_text(json.dumps(bad))
    with pytest.raises(ValueError):
        release.measure(manifest, "sunset")
    sc.write_text(sidecar)
    release.gallery(manifest, "sunset", panel, tmp_path / "gallery")
    assert manifest.read_bytes() == frozen
    with (tmp_path / "gallery/manifest.csv").open() as f:
        cards = list(csv.DictReader(f))
    assert len(cards) == 20 and len({c["gallery_id"] for c in cards}) == 1
    results = tmp_path / "fixture-votes.csv"
    with results.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["gallery_id", "photo", "best_slot"])
        writer.writeheader()
        for card in (c for c in cards if c["method"] == "autoedit"):
            writer.writerow(dict(gallery_id=card["gallery_id"], photo=card["photo"], best_slot=card["slot"]))
    gallery_manifest = tmp_path / "gallery/manifest.csv"
    assert release.score_round(gallery_manifest, results)
    ballot = results.read_text()
    rows_cast = ballot.splitlines()
    assert len(rows_cast) == 11
    results.write_text("\n".join(rows_cast[:-1]) + "\n")
    assert not release.score_round(gallery_manifest, results)
    results.write_text(ballot + rows_cast[-1] + "\n")
    with pytest.raises(ValueError, match="duplicate vote"):
        release.score_round(gallery_manifest, results)
    results.write_text(ballot)
    card_file = gallery_manifest.parent / cards[0]["photo"] / f"slot{cards[0]['slot']}.jpg"
    saved_card = card_file.read_bytes()
    card_file.write_bytes(b"changed")
    with pytest.raises(ValueError, match="blind card"):
        release.score_round(gallery_manifest, results)
    card_file.write_bytes(saved_card)
    gallery_manifest.write_text(gallery_manifest.read_text() + "\n")
    with pytest.raises(ValueError, match="checked scene round"):
        release.score_round(gallery_manifest, results)


def test_release_arms_only_differ_in_style_preview_and_normal_strength():
    simple = {"style": "standard", "intensity": .8}
    auto = {"style": "auto", "intensity": 1, "auto_unreleased": True}
    assert release.matching_settings(simple, auto)
    assert release.matching_settings({**simple, "out_name": "simple-{stem}"}, auto)
    assert not release.matching_settings({**simple, "intensity": 0}, auto)
    assert not release.matching_settings(simple, {**auto, "palette": "cool_blue"})
    assert not release.matching_settings(simple, {**auto, "scene": "sunset"})


def test_high_bit_distance_uses_the_same_decoded_samples_as_the_gallery(tmp_path):
    from autoedit.imageio import load_image
    files = [tmp_path/"left.tif", tmp_path/"right.tif"]
    for f, level in zip(files, (0x3000, 0x7000)):
        Image.fromarray(np.full((20, 20), level, dtype=np.uint16)).save(f)
    views = release.image_pair(files)
    for view, name in zip(views, files):
        assert np.array_equal(view, load_image(str(name)).rgb)
    assert release.visible_distance(*views) > 5


def _clean_panel(manifest):
    return {p["render_sha256"]: [] for p in release.measure(manifest, "sunset")["photos"]}


def test_a_goal_with_fewer_than_45_screened_pairs_opens_no_gallery(tmp_path):
    for pairs in (0, 44):
        folder = tmp_path / str(pairs)
        folder.mkdir()
        manifest, _ = _round(folder, pairs)
        with pytest.raises(ValueError, match="at least 45 screened pairs"):
            release.gallery(manifest, "sunset", _clean_panel(manifest), folder / "gallery")
        assert not (folder / "gallery").exists()


def test_a_provisional_round_says_so_in_its_record_and_in_the_vote_line(tmp_path):
    # F62 ticket 29: the owner's vote may release a scene on a goal with no screened pairs.
    manifest, _ = _round(tmp_path, 0)
    release.gallery(manifest, "sunset", _clean_panel(manifest), tmp_path / "gallery", provisional=True)
    record_file = tmp_path / "gallery/scene-round.json"
    record = json.loads(record_file.read_text())
    assert (record["goal"], record["target"], record["calibration_pairs"]) == ("provisional", "auto_sunset", 0)
    gallery_manifest = tmp_path / "gallery/manifest.csv"
    with gallery_manifest.open() as f:
        cards = [c for c in csv.DictReader(f) if c["method"] == "autoedit"]

    def vote(wins):
        results = tmp_path / "fixture-votes.csv"
        with results.open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=["gallery_id", "photo", "best_slot"])
            writer.writeheader()
            for n, card in enumerate(cards):
                writer.writerow(dict(gallery_id=card["gallery_id"], photo=card["photo"],
                                     best_slot=card["slot"] if n < wins else "tie"))
        return release.vote_line(gallery_manifest, results)

    assert vote(7) == (True, "sunset: owner vote passed on the provisional goal auto_sunset (0 screened pairs).")
    assert vote(6) == (False, "sunset: owner vote has not passed on the provisional goal auto_sunset (0 screened pairs).")
    # A round record that does not name its goal is not from a checked round.
    record_file.write_text(json.dumps({k: v for k, v in record.items() if k != "goal"}))
    with pytest.raises(ValueError, match="checked scene round"):
        vote(7)


def test_provisional_is_only_for_a_goal_without_screened_pairs_and_a_measured_round_says_measured(tmp_path):
    rounds = {}
    for pairs in (44, 45):
        folder = tmp_path / str(pairs)
        folder.mkdir()
        rounds[pairs] = manifest, out = _round(folder, pairs)[0], folder / "gallery"
        with pytest.raises(ValueError, match="without --provisional"):
            release.gallery(manifest, "sunset", _clean_panel(manifest), out, provisional=True)
        assert not out.exists()
    manifest, out = rounds[45]
    release.gallery(manifest, "sunset", _clean_panel(manifest), out)
    record = json.loads((out / "scene-round.json").read_text())
    assert (record["goal"], record["target"], record["calibration_pairs"]) == ("measured", "auto_sunset", 45)


def test_why_reads_the_fit_record_from_sidecars_alone(tmp_path):
    def row(table, measure, start, end, reason, after=0.0, lo=.4, hi=.5):
        aim = start if lo <= start <= hi else .45
        return {"region": table, "table": table, "measure": measure, "range": [lo, hi], "start": start,
                "aim": aim, "end": end, "control": "exposure", "before": 0.0, "after": after, "reason": reason}
    photos = [[row("global", "p50", .30, .45, "reached"), row("sky", "chroma", .2, .3, "limit")],
              [row("global", "p50", .45, .45, "inside", after=-.3), row("sky", "chroma", .6, .6, "no_gain")],
              [row("global", "p50", .20, .25, "clipping")]]
    for i, measures in enumerate(photos):
        (tmp_path / f"secret-{i}.autoedit.json").write_text(
            json.dumps({"audit": {"auto": {"scene": "daylight", "measures": measures}}}))
    (tmp_path / "secret-simple.autoedit.json").write_text(json.dumps({"audit": {}}))
    text = release.why(tmp_path)
    assert text.splitlines()[0] == "3 photos with a recorded fit, by scene: {'daylight': 3}"
    # Shares of the way: 100 % and 20 % for the frame, 40 % and 0 % for the sky. The frame's inside
    # measure had its control moved, to hold it against another control's move.
    assert "| global p50 | 3 | 1 | 1 | 2 / 0 | 1 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 60 % |" in text
    assert "| sky chroma | 2 | 0 | 0 | 1 / 1 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 0 | 20 % |" in text
    assert "secret" not in text
    run = subprocess.run([sys.executable, "-I", str(Path(release.__file__)), "why", str(tmp_path)],
                         capture_output=True, text=True)
    assert run.returncode == 0 and run.stdout.strip() == text
    empty = tmp_path / "simple"
    empty.mkdir()
    (tmp_path / "secret-simple.autoedit.json").rename(empty / "secret-simple.autoedit.json")
    with pytest.raises(ValueError, match="records its fit"):
        release.why(empty)
