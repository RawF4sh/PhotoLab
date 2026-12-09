# F60 fixture: blue_hour identifies its frozen source partition.
"""Owner target lists and the isolated start of scripts/style_target.py. No network, no corpus."""

import csv
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
spec = importlib.util.spec_from_file_location("style_target_tool", ROOT / "scripts/style_target.py")
st = importlib.util.module_from_spec(spec)
spec.loader.exec_module(st)


def listed(tmp_path, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"x")
    lst = tmp_path / "list.txt"
    lst.write_text(str(path) + "\n")
    return lst


def test_owner_files_accepts_only_the_owners_own_photos(tmp_path):
    web = tmp_path / "curated-web"
    web.mkdir()
    (web / "manifest.csv").write_text("id,track,kind,role,pair,file,source,page,licence,author,sha256,bytes,fetched,query\n")
    mine = web / "owner/photos/IMG_0001.jpg"
    assert st.owner_files(listed(tmp_path, mine)) == [mine.resolve()]
    elsewhere = tmp_path / "pictures/IMG_0002.jpg"
    assert st.owner_files(listed(tmp_path, elsewhere)) == [elsewhere.resolve()]
    prints = tmp_path / "prints"
    prints.mkdir()
    (prints / "manifest.csv").write_text("photo,slot\n")      # another tool's manifest: not a corpus
    own = prints / "IMG_0003.jpg"
    assert st.owner_files(listed(tmp_path, own)) == [own.resolve()]
    refused = [
        web / "owner/brief-1.jpg",  # a brief placed straight into owner/
        web / "pairs/pair-0000000000000000/fivek-aa.tif",
        web / "looks/sunset/commons-aa.jpg",  # no SOURCES.md needed to be refused
        tmp_path / "out/cache/fivek-0123456789abcdef0123.jpg",  # a corpus id outside it
        tmp_path / "out/commons-0123456789abcdef0123.png",
        tmp_path / "out/commons-0123456789abcdef0123 (1).png",  # a renamed copy keeps the id in front
    ]
    for path in refused:
        with pytest.raises(ValueError):
            st.owner_files(listed(tmp_path, path))


def test_script_starts_isolated(tmp_path):
    manifest = tmp_path / "manifest.csv"
    manifest.write_text("id\n")
    run = subprocess.run(
        [sys.executable, "-I", str(ROOT / "scripts/style_target.py"), "--manifest", str(manifest),
         "--list", str(tmp_path / "missing.txt"), "--style", "blue_hour", "--out", str(tmp_path / "t.toml"),
         "--backend", "stub"],
        capture_output=True, text=True, cwd=tmp_path,
    )
    assert "ModuleNotFoundError" not in run.stderr and "ImportError" not in run.stderr


def target_group(tmp_path, count=14):
    """A frozen group of `count` target photos with real small files, and its list folder."""
    web = importlib.import_module("web_corpus")
    root = tmp_path / "corpus"
    rows, paths = [], []
    for number in range(count):
        row = web.candidate(
            "commons", "L", "blue_hour", "finished",
            f"https://upload.wikimedia.org/wikipedia/commons/t{number}.jpg",
            "https://commons.wikimedia.org/wiki/File:synthetic", "CC BY-SA 4.0", f"synthetic {number}",
            size=8, licence_url="https://creativecommons.org/licenses/by-sa/4.0/",
        )
        path = root / row["file"]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(f"photo {number}".encode())
        row["sha256"] = web.digest(path)
        rows.append(row)
        paths.append(path)
    with (root / "manifest.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, web.FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    folder = tmp_path / "lists"
    folder.mkdir()
    (folder / "split.json").write_text(json.dumps(
        {"blue_hour": {"target": [r["id"] for r in rows], "panel": ["p1"], "holdout": ["h1"]}}))
    return root / "manifest.csv", folder, paths


def pick(folder, paths):
    lst = folder / "pick.txt"
    lst.write_text("".join(f"{p}\n" for p in paths))
    return lst


def test_a_target_may_be_a_part_of_the_frozen_group(tmp_path):
    manifest, folder, paths = target_group(tmp_path)
    resolved = [p.resolve() for p in paths]
    assert st.finished_files(pick(folder, paths), manifest, "blue_hour") == resolved   # the whole group
    assert st.finished_files(pick(folder, paths[:12]), manifest, "blue_hour") == resolved[:12]
    with pytest.raises(ValueError, match="at least 12"):
        st.finished_files(pick(folder, paths[:11]), manifest, "blue_hour")


def test_a_target_photo_from_outside_the_group_is_refused(tmp_path):
    manifest, folder, paths = target_group(tmp_path)
    stranger = tmp_path / "stranger.jpg"
    stranger.write_bytes(b"not in the group")
    with pytest.raises(ValueError, match="frozen target group"):
        st.finished_files(pick(folder, [*paths[:12], stranger]), manifest, "blue_hour")


def test_shifted_composite_recovers_known_control_and_regional_measurements():
    import numpy as np
    from autoedit.edit.ops import apply_ops
    from autoedit.pair_goals import align, measure_pair, split_pair

    rgb = np.random.default_rng(25).uniform(.1, .4, (48, 64, 3)).astype(np.float32)
    after = np.roll(apply_ops(rgb, {"exposure": 1.5}), (3, -4), axis=(0, 1))
    pair = np.concatenate([rgb, np.zeros_like(rgb[:, :1]), after], axis=1)
    before, after, shift = align(*split_pair(pair, "horizontal"))
    assert shift == (-3, 4)
    assert np.allclose(after, apply_ops(before, {"exposure": 1.5}))
    land = np.indices(before.shape[:2])[0] > 16
    sample = measure_pair(before, after, {"land": land, "water": np.zeros_like(land)})
    assert set(sample["regions"]) == {"global", "land"}
    for r in sample["regions"].values():
        assert r["controls"] == {"exposure": 1.5}
        assert r["after"]["p50"] - r["before"]["p50"] == r["change"]["p50"]
    assert sample["distance"] > 0


def test_bolder_or_middle_third_percentiles_and_minimum():
    import numpy as np
    from autoedit.pair_goals import summarize

    # 45 distinct measurements with a known rank, global retouch and local EV limit.
    def sample(i):
        return {"distance": i, "regions": {
            "global": {"after": {"p50": i / 100}, "controls": {"exposure": i / 100}},
            "sky": {"after": {"p50": i / 200}, "controls": {"exposure": -i / 50}}}}
    values = [sample(i) for i in range(45)]
    target, limits = summarize(values[::-1], "daylight")
    assert target["meta"] == {"photos": 45, "selected": 15, "region_counts": {"global": 15, "sky": 15}}
    assert np.allclose(target["global"]["p50"], np.percentile(np.arange(30, 45) / 100, [10, 90]))
    assert limits["exposure"] == pytest.approx(np.percentile(np.arange(30, 45) / 50, 90))
    mid, _ = summarize(values, "people", middle=True)
    assert np.allclose(mid["global"]["p50"], np.percentile(np.arange(15, 30) / 100, [10, 90]))
    with pytest.raises(ValueError, match="45"):
        summarize(values[:-1], "mist")


def test_writing_a_goal_retains_neighbouring_config_and_prior_scene(tmp_path):
    import tomllib
    file = tmp_path / "auto.toml"
    file.write_text("# owner settings\n[auto]\nshoot_pull = 0.5\n[limits.sunset]\nexposure = 1.2\n"
                    "[limits.mist]\nsaturation = 44\n[scene.sunset]\nreleased = false\n")
    result = st.update_table(file, ["limits", "sunset"], {"exposure": 1.8})
    after = tomllib.loads(result)
    assert result.startswith("# owner settings\n[auto]")
    assert after["limits"] == {"sunset": {"exposure": 1.8}, "mist": {"saturation": 44}}
    assert after["scene"] == {"sunset": {"released": False}}


def test_pair_limit_uses_the_slider_that_recreates_a_known_colour_edit():
    import numpy as np
    from autoedit.edit.ops import apply_ops
    from autoedit.pair_goals import infer_controls

    rgb = np.random.default_rng(61).uniform(.1, .75, (20, 24, 3)).astype(np.float32)
    for controls in ({"tint": 50.}, {"grade_highlights_temp": 100.}):
        assert infer_controls(rgb, apply_ops(rgb, controls)) == controls


# F63: Auto's fit says why each control stopped.

def _noisy(level, size=(60, 80)):
    import numpy as np
    return np.clip(np.random.default_rng(3).normal(level, .03, (*size, 3)), 0, 1).astype(np.float32)


def _one_frame_per_reason():
    """(reason, frame, ranges, limits, options, the measure that shows the reason)."""
    import numpy as np
    clip = _noisy(.25)
    clip[::3] = .93                 # a third of the frame just under the clipping level
    strip = _noisy(.30)
    strip[:, :12] = .10             # sets the 10th percentile, which the frame's lift carries past its aim
    wide = np.concatenate([_noisy(.30, (60, 60)), _noisy(.60, (60, 20))], axis=1)
    lamps = _noisy(.25, (320, 320))
    lamps[1::2, 1::2] = .95         # bright pixels between the ones the search's sample reads
    cloud = _noisy(.45)
    cloud[:20] = 1.0                # a clipped sky
    return [
        ("inside", _noisy(.30), {"p50": [.2, .6]}, {"exposure": 1.5}, {}, "p50"),
        ("reached", _noisy(.30), {"p50": [.4, .5]}, {"exposure": 1.5}, {}, "p50"),
        ("limit", _noisy(.30), {"p50": [.4, .5]}, {"exposure": .05}, {}, "p50"),
        ("clipping", clip, {"p50": [.6, .7]}, {"exposure": 1.5}, {}, "p50"),
        ("white", cloud, {"p99": [.6, .7]}, {"whites": 80}, {"white_hold": .95}, "p99"),
        ("crossed", strip, {"p50": [.4, .5], "p10": [.11, .12]}, {"exposure": 1.5, "shadows_ev": 1},
         {"forbidden": ("shadows_ev",)}, "p10"),
        ("no_gain", wide, {"p50": [.4, .5], "p90": [.3, .32]}, {"exposure": 1.5, "highlights": 50}, {}, "p50"),
        ("scaled_back", lamps, {"p50": [.4, .5]}, {"exposure": 1.5}, {}, "p50"),
    ]


def test_the_fit_record_gives_each_reason_once_and_changes_nothing():
    from autoedit.edit import style_target as fitting
    from autoedit.quality import load_quality_config
    quality = load_quality_config()
    seen = []
    for reason, rgb, ranges, limits, options, measure in _one_frame_per_reason():
        for auto in (False, True):      # the record changes nothing, under either set of rules
            assert (fitting.fit(rgb, {}, ranges, .7, limits, quality, auto=auto, record=[], **options)
                    == fitting.fit(rgb, {}, ranges, .7, limits, quality, auto=auto, **options))
        record = []
        result = fitting.fit(rgb, {}, ranges, 1.0, limits, quality, auto=True, record=record, **options)
        assert result == fitting.fit(rgb, {}, ranges, 1.0, limits, quality, auto=True, **options)
        assert [row["measure"] for row in record] == list(ranges)
        row = next(row for row in record if row["measure"] == measure)
        assert row["reason"] == reason, (reason, row)
        assert row["control"] == fitting.CONTROLS[measure] and row["range"] == ranges[measure]
        assert row["before"] == 0.0 and row["after"] == result[0].get(row["control"], 0.0)
        seen.append(reason)
        if reason == "inside":
            assert row["start"] == row["aim"] == row["end"]
        if reason == "reached":
            assert abs(row["end"] - row["aim"]) < .01 < row["aim"] - row["start"]
        if reason == "crossed":
            assert row["end"] > row["aim"] > row["start"]     # carried past its aim by the lift
        if reason == "scaled_back":
            assert result == ({}, [])                         # the whole picture let none of it through
    assert sorted(seen) == sorted(fitting.REASONS)
    # A fit that does not run records nothing.
    for ranges, strength in (({}, 1.0), ({"hold": True}, 1.0), ({"p50": [.4, .5]}, 0.0)):
        record = []
        fitting.fit(_noisy(.30), {}, ranges, strength, {"exposure": 1.5}, quality, record=record)
        assert record == []


def test_a_row_takes_one_reason_by_precedence():
    """inside, then scaled_back, then crossed, then what ended the control's own search."""
    import numpy as np
    from autoedit.edit import style_target as fitting
    from autoedit.quality import load_quality_config
    quality = load_quality_config()

    def reasons(rgb, ranges, limits):
        record = []
        settings, _ = fitting.fit(rgb, {}, ranges, 1.0, limits, quality, auto=True, record=record)
        return settings, {row["measure"]: row for row in record}

    # Lamps between the sample's pixels let half the plan through. The colour stays inside its range,
    # so its vibrance, moved to hold it against the lift, is still `inside`.
    lamps = _noisy(.25, (320, 320)) * np.float32([1.15, 1.0, .85])
    lamps[1::2, 1::2] = .70
    chroma = fitting.features(lamps[::2, ::2])["chroma"]
    settings, rows = reasons(lamps, {"p50": [.4, .5], "chroma": [chroma - .02, chroma + .02]},
                             {"exposure": 1.5, "vibrance": 60})
    assert rows["p50"]["reason"] == "scaled_back" and 0 < settings["exposure"] == rows["p50"]["after"]
    assert rows["chroma"]["reason"] == "inside" and rows["chroma"]["after"] < 0
    # The lift carries the 10th percentile past its aim; shadows may move back 0.1 EV only.
    strip = _noisy(.30, (320, 320))
    strip[:, :48] = .10
    limits = {"exposure": 1.5, "shadows_ev": .1}
    _, rows = reasons(strip, {"p50": [.4, .5], "p10": [.11, .12]}, limits)
    assert rows["p10"]["reason"] == "crossed" and rows["p10"]["end"] > rows["p10"]["aim"]
    _, rows = reasons(strip, {"p50": [.4, .5], "p10": [.11, .12]}, {**limits, "shadows_ev": 1})
    assert rows["p10"]["reason"] == "reached"           # its own control brought it back
    strip[1::2, 1::2] = .80
    _, rows = reasons(strip, {"p50": [.4, .5], "p10": [.11, .12]}, limits)
    assert rows["p10"]["reason"] == rows["p50"]["reason"] == "scaled_back"


def test_an_auto_photo_records_its_fit_per_region_and_simple_records_nothing():
    import numpy as np
    from unittest.mock import Mock
    from autoedit.contract import RunConfig
    from autoedit.edit.style_target import REASONS
    from autoedit.imageio import Image
    from autoedit.pipeline import Pipeline
    from autoedit.segment.base import RegionMask
    rgb = np.clip(np.random.default_rng(5).normal(.3, .04, (96, 128, 3)), 0, 1).astype(np.float32)
    rgb[:40] = np.clip(rgb[:40] * [.9, 1.0, 1.25] + .15, 0, 1)
    sky = np.zeros(rgb.shape[:2], bool)
    sky[:40] = True

    def audit(**options):
        pipe = Pipeline.build(RunConfig(backend="stub", scene="daylight", **options))
        pipe.segmenter = Mock()
        pipe.segmenter.segment.return_value = [RegionMask("sky", sky, .9), RegionMask("mountain", ~sky, .9)]
        return pipe.process_one("scene.jpg", image=Image(rgb), do_apply=False)[1].audit

    measures = audit(style="auto", auto_unreleased=True)["auto"]["measures"]
    assert {(row["region"], row["table"]) for row in measures} == {("global", "global"), ("sky", "sky"),
                                                                     ("mountain", "land")}
    assert {row["reason"] for row in measures} <= set(REASONS)
    assert "measures" not in audit(style="auto")["auto"]           # an unreleased scene gives Simple
    assert "auto" not in audit(style="standard")


def test_an_auto_photo_holds_its_whites_and_the_key_turns_the_hold_off(tmp_path):
    """F66, through the pipeline: `white_hold` of auto.toml reaches the frame's fit and the
    regions' fits, and 0 leaves no trace of the hold in the sidecar."""
    import re
    import numpy as np
    from unittest.mock import Mock
    from autoedit.contract import RunConfig, config_path
    from autoedit.imageio import Image
    from autoedit.pipeline import Pipeline
    from autoedit.segment.base import RegionMask
    rng = np.random.default_rng(5)
    rgb = np.clip(rng.normal(.3, .04, (96, 128, 3)), 0, 1).astype(np.float32)        # textured land
    rgb[:40] = np.float32([.55, .62, .78]) + rng.normal(0, .002, (40, 128, 3))        # a blue sky
    rgb[4:16, 20:60] = 1.0                                                           # a white cloud
    sky = np.indices(rgb.shape[:2])[0] < 40
    text = open(config_path("auto.toml")).read()

    def run(hold):
        file = tmp_path / "auto.toml"       # whatever level the packaged file holds
        file.write_text(re.sub(r"(?m)^white_hold = .*$", f"white_hold = {hold}", text, count=1))
        assert f"white_hold = {hold}" in file.read_text()
        pipe = Pipeline.build(RunConfig(backend="stub", scene="daylight", style="auto", auto_unreleased=True,
                                        auto_path=str(file)))
        pipe.segmenter = Mock()
        pipe.segmenter.segment.return_value = [RegionMask("sky", sky, .9)]
        auto = pipe.process_one("scene.jpg", image=Image(rgb), do_apply=False)[1].audit["auto"]
        return auto["fit"], {(row["region"], row["reason"]) for row in auto["measures"]}

    fit, reasons = run(0.98)
    assert ("global", "white") in reasons and ("sky", "white") in reasons
    assert fit["global"]["whites"] == 0 and fit["sky"]["exposure"] == 0
    fit, reasons = run(0.0)
    assert "white" not in {reason for _, reason in reasons}
    assert fit["global"]["whites"] < -10 and fit["sky"]["exposure"] < 0        # the cloud would be greyed


def test_the_fit_measures_only_what_is_asked_and_reads_the_same():
    """F65: `features` and `reference_features` compute only the measures named in `keys`, each
    bit for bit as when every measure is computed, and the twelve keep their order without keys."""
    import numpy as np
    from autoedit.edit import style_target as fitting
    from autoedit.edit.reference import reference_features

    rng = np.random.default_rng(65)
    rgb = rng.random((40, 56, 3)).astype(np.float32) * 1.1 - .05     # past 0 and 1, as a trial render can be
    mask = np.zeros((40, 56), bool)
    mask[:24, 8:] = True
    twelve = ["p10", "p50", "p90", "lstd", "sat", "chroma", "warmth", "tint", "detail",
              "green_sat", "green_lum", "blue_sat"]
    asked = [{k} for k in fitting.CONTROLS] + [
        {"p50", "p99", "interquartile", "chroma", "highlight_warmth", "shadow_warmth"},
        {"p50", "highlight_warmth", "chroma"}, {"p50", "chroma"}, set(fitting.CONTROLS)]
    for region in (None, mask):
        whole = reference_features(rgb, region)
        assert list(whole) == twelve                            # every measure, in this order, when none is named
        everything = fitting.features(rgb, region)
        assert set(everything) == set(fitting.CONTROLS)
        for keys in asked:
            got = fitting.features(rgb, region, keys)
            assert all(got[k] == everything[k] for k in keys)   # bit for bit
            assert not (got.keys() & set(twelve)) - keys        # and no measure of the twelve it was not asked for
            named = {k: whole[k] for k in twelve if k in keys}
            keyed = reference_features(rgb, region, keys)
            assert keyed == named and list(keyed) == list(named)   # and in the same order


# F66: what is white in the original stays white in Auto's fit.

def test_a_white_of_the_original_holds_the_fit():
    import numpy as np
    from autoedit.edit import style_target as fitting
    from autoedit.edit.ops import apply_ops
    from autoedit.quality import load_quality_config
    quality = load_quality_config()
    cloud = _noisy(.45)
    cloud[:20] = 1.0                # a clipped sky: the brightest percentile reads 1.0
    def fit(ranges, limits, hold=.95, **options):
        return fitting.fit(cloud, {}, ranges, 1.0, limits, quality, auto=True, white_hold=hold, **options)[0]
    # Without the hold the fit greys the sky to its goal, far under the white check's level.
    assert apply_ops(cloud, fit({"p99": [.6, .7]}, {"whites": 80}, hold=0.0))[:20].max() < quality["light_dull_level"]
    # With it every control stops where the white would fall under the hold: whites, exposure,
    # and a colour grade, whose tint lowers one channel only.
    for ranges, limits in (({"p99": [.6, .7]}, {"whites": 80}), ({"p50": [.2, .3]}, {"exposure": 2.0}),
                           ({"highlight_warmth": [.2, .3]}, {"grade_highlights_temp": 180})):
        held = fit(ranges, limits)
        assert held and held != fit(ranges, limits, hold=0.0)
        assert apply_ops(cloud, held)[:20].min() >= .95 - 1e-4
    assert fit({"p99": [.6, .7]}, {"whites": 80}) == {"whites": -10.0}
    # A region's fit is held by the whites inside its own mask.
    rows = np.arange(60)[:, None] + np.zeros((1, 80), int)
    land, sky = (fit({"p50": [.2, .3]}, {"exposure": 2.0}, mask=mask) for mask in (rows >= 30, rows < 30))
    assert land["exposure"] < -1.0 and -0.2 < sky["exposure"] < 0
    # A white that Simple already lowered may stay where Simple left it, and go no lower.
    lowered = fitting.fit(cloud, {"whites": -30.0}, {"p99": [.6, .7]}, 1.0, {"whites": 80}, quality, auto=True,
                          white_hold=.95)[0]
    assert lowered == {"whites": -30.0}
    # And it holds no other control: the floor is where Simple left the white, not the hold.
    lifted = fitting.fit(cloud, {"whites": -30.0}, {"p50": [.6, .7]}, 1.0, {"exposure": 2.0}, quality, auto=True,
                         white_hold=.95)[0]
    assert lifted["whites"] == -30.0 and lifted.get("exposure", 0.0) > 0
    # As many fallen white pixels as the white check lets pass (its share of the frame), not one more.
    flat = np.full((100, 150, 3), .45, np.float32)
    flat[:10] = 1.0                 # 1,500 whites in 15,000 pixels: the share allows 3 to fall
    for fallen, ok in ((3, True), (4, False)):
        out = flat.copy()
        out[0, :fallen] = .5
        assert fitting.whites_ok(flat, flat, out, quality, .95) == ok
    # Whites between the pixels the search reads: the whole picture has the last word.
    lamps = _noisy(.45, (320, 320))
    lamps[1::2, 1::2] = 1.0
    record = []
    scaled, _ = fitting.fit(lamps, {}, {"p50": [.2, .3]}, 1.0, {"exposure": 2.0}, quality, auto=True, white_hold=.95,
                            record=record)
    assert record[0]["reason"] == "scaled_back" and apply_ops(lamps, scaled)[1::2, 1::2].min() >= .95 - 1e-4


def test_a_frame_without_a_clipped_pixel_fits_as_it_did_before_the_hold():
    """The golden: these settings are what the fit gave before F66, on both interpreters."""
    import numpy as np
    from autoedit.edit import style_target as fitting
    from autoedit.quality import load_quality_config
    quality = load_quality_config()
    down = np.linspace(0, 1, 96, dtype=np.float32)[:, None, None]
    frame = np.clip(.72 - .5 * down + np.random.default_rng(7).normal(0, .04, (96, 128, 3)), 0, .97).astype(np.float32)
    frame[..., 2] *= .92
    assert frame.max() < quality["highlight_level"]
    ranges = {"p50": [.36, .42], "p99": [.62, .70], "interquartile": [.30, .36], "chroma": [.10, .20],
              "highlight_warmth": [.02, .08]}
    limits = {"exposure": 2.0, "whites": 80, "curve": 60, "vibrance": 45, "grade_highlights_temp": 180}
    sky = np.arange(96)[:, None] + np.zeros((1, 128), int) < 40
    def same(got, want):        # key by key: the stand-in for pytest.approx in run_all.py takes plain numbers
        return got.keys() == want.keys() and all(got[k] == pytest.approx(v, abs=1e-9) for k, v in want.items())

    for hold in (0.0, .98):
        whole, _ = fitting.fit(frame, {}, ranges, 1.0, limits, quality, auto=True, white_hold=hold)
        assert same(whole, {"exposure": -0.25, "whites": 79.6875, "curve": 30.0, "vibrance": 13.359375,
                            "grade_highlights_temp": -18.984375})
        part, _ = fitting.fit(frame, {}, {"p50": [.45, .55], "chroma": [.12, .2]}, 1.0, limits, quality,
                              mask=sky, global_after=whole, auto=True, white_hold=hold)
        assert same(part, {"exposure": -0.150390625, "vibrance": 18.292236328125})
