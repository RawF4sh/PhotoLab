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


# F138 (ticket 38): the fit's hold and loss. Neutral is today's fit.

def _six_pictures():
    """Six made-up gradient pictures, the Auto goal table of the frame: the fit of these, frozen before F138."""
    import numpy as np
    pictures = []
    for seed in range(6):
        g = np.random.default_rng(seed)
        h, w = 90, 120
        base = np.linspace(0.05, 0.45 + 0.1 * seed % 3, w)[None, :, None] * np.ones((h, 1, 3))
        pictures.append(np.clip(base * np.array([1.0, 0.95 - 0.03 * seed, 0.85]) + g.normal(0, 0.02, (h, w, 3)), 0, 1))
    return pictures


_AUTO_FRAME = {"p50": [0.27, 0.43], "p99": [0.78, 0.84], "interquartile": [0.24, 0.33], "chroma": [0.16, 0.26],
               "highlight_warmth": [-0.24, 0.09], "shadow_warmth": [-0.13, 0.003]}
_AUTO_LIMITS = {"exposure": 2.0, "shadows_ev": 1.5, "highlights": 75, "whites": 80, "curve": 60, "contrast": 45,
                "vibrance": 45, "saturation": 40, "temp": 45, "tint": 35, "clarity": 30,
                "grade_highlights_temp": 180, "grade_shadows_temp": 140}


def _frozen():
    return json.loads((ROOT / "tests/fixtures/fit_neutral.json").read_text())


def _the_same(got, want):
    """Settings and refusals exactly; a measure of the record to 1e-6 (the interpreters differ by 1.5e-8 there)."""
    if isinstance(want, dict):
        return got.keys() == want.keys() and all(_the_same(got[k], v) for k, v in want.items())
    if isinstance(want, list):
        return len(got) == len(want) and all(_the_same(a, b) for a, b in zip(got, want))
    return abs(got - want) < 1e-6 if isinstance(want, float) and not isinstance(want, bool) else got == want


def _neutral_fit(picture, **options):
    from autoedit.edit import style_target as fitting
    from autoedit.quality import load_quality_config
    safety = {**load_quality_config(), "clip_budget": 0.008, "shadow_clip_budget": 0.012}
    record = []
    settings, _ = fitting.fit(picture, {}, _AUTO_FRAME, 1.0, _AUTO_LIMITS, safety, aim=0.5, auto=True,
                              record=record, white_hold=0.98, **options)
    return {"settings": settings, "rows": record}


def test_neutral_hold_and_loss_are_the_fit_before_f138():
    frozen = _frozen()
    for options in ({}, {"hold": "start"}, {"loss": "plain"}, {"hold": "start", "loss": "plain"}):
        for picture, want in zip(_six_pictures(), frozen):
            got = _neutral_fit(picture, **options)
            assert got["settings"] == want["settings"], options             # the settings, bit for bit
            assert _the_same(got["rows"], want["rows"]), options             # and the moves the record gives


def _chroma_frame():
    import numpy as np
    g = np.random.default_rng(3)
    return np.clip(g.normal(.30, .03, (60, 80, 3)) * np.array([1.0, .9, .75]), 0, 1).astype(np.float32)


def test_hold_range_spends_no_control_on_a_measure_that_stays_inside():
    import numpy as np
    from autoedit.edit import style_target as fitting
    from autoedit.edit.ops import apply_ops
    from autoedit.quality import load_quality_config
    quality, frame = load_quality_config(), _chroma_frame()
    limits = {"exposure": 2.0, "vibrance": 45, "saturation": 40}
    start = fitting.features(frame, None, {"chroma"})["chroma"]

    def fit(ranges, **options):
        record = []
        settings, _ = fitting.fit(frame, {}, ranges, 1.0, limits, quality, auto=True, record=record, **options)
        return settings, fitting.features(apply_ops(frame, settings), None, {"chroma"})["chroma"], record

    # The lift of the frame moves chroma a little, still inside its range: "start" spends vibrance to put it back.
    inside = {"p50": [.38, .45], "chroma": [start - .1, start + .1]}
    held, end, _ = fit(inside, hold="start")
    assert held["vibrance"] < -10 and abs(end - start) < 1e-3
    free, end, record = fit(inside, hold="range")
    assert free.get("vibrance", 0.0) == 0.0 and free["exposure"] == held["exposure"] and end > start + .01
    assert [(r["measure"], r["reason"]) for r in record] == [("p50", "reached"), ("chroma", "inside")]
    # The lift carries it out of a narrow range: its control moves, and comes back to the edge and no further.
    narrow = {"p50": [.38, .45], "chroma": [.09, .11]}
    back, end, _ = fit(narrow, hold="range")
    assert back["vibrance"] < 0 and end >= .11 - 1e-6 and end < fit({"p50": narrow["p50"]}, hold="range")[1]
    # and not as far as "start", which goes back to where the measure began
    assert back["vibrance"] > fit(narrow, hold="start")[0]["vibrance"]


def test_loss_width_counts_each_distance_in_widths_of_its_own_range():
    import numpy as np
    from autoedit.edit import style_target as fitting
    from autoedit.quality import load_quality_config
    ranges = {"narrow": [.20, .22], "wide": [.20, .40]}
    goals = {"narrow": .20, "wide": .20}
    both = {"narrow": .18, "wide": .00}                     # each one width of its own range below its edge
    closed_narrow, closed_wide = {**both, "narrow": .20}, {**both, "wide": .20}
    loss = lambda features, width: fitting._loss(features, goals, ranges, (), width)
    assert loss(closed_narrow, False) == pytest.approx(.20) and loss(closed_wide, False) == pytest.approx(.02)
    assert loss(closed_narrow, True) == pytest.approx(1.0) and loss(closed_wide, True) == pytest.approx(1.0)
    assert loss(both, True) == pytest.approx(2.0)
    assert fitting._loss({"p": 1.0}, {"p": 0.0}, {"p": [.5, .5]}, (), True) == pytest.approx(1000.0)   # the floor of a range of nothing
    # A held measure counts nothing inside its range and the distance to the nearer edge outside it.
    held = {"narrow", "wide"}
    assert fitting._loss({"narrow": .21, "wide": .3}, goals, ranges, held) == 0.0
    assert fitting._loss({"narrow": .18, "wide": .45}, goals, ranges, held) == pytest.approx(.07)
    # Through the fit: a colour measure that the frame's own lift moves, beside the one asked for.
    frame, quality = _chroma_frame(), load_quality_config()
    ask = {"p50": [.30, .60], "chroma": [.2, .21], "sat": [.3, .9]}
    plain, _ = fitting.fit(frame, {}, ask, 1.0, {"exposure": 2.0, "vibrance": 45, "saturation": 40}, quality, auto=True)
    width, _ = fitting.fit(frame, {}, ask, 1.0, {"exposure": 2.0, "vibrance": 45, "saturation": 40}, quality, auto=True,
                           loss="width")
    assert plain != width


def _auto_text():
    from autoedit.contract import config_path
    return open(config_path("auto.toml")).read()


def _without(text, *names):
    """The packaged auto.toml without the [fit] table and/or the neighbour_ev line."""
    import re
    if "fit" in names:
        text = re.sub(r"(?m)^# F138\. How the fit treats.*\n(?:#.*\n)*\[fit\]\n(?:[a-z]+ = .*\n)*\n?", "", text)
        assert "[fit]" not in text
    if "neighbour_ev" in names:
        text = re.sub(r"(?m)^# F138\. Regions that touch.*\n(?:#.*\n)*neighbour_ev = .*\n", "", text)
        assert "neighbour_ev" not in text
    return text


def test_the_loader_reads_the_fit_table_and_refuses_what_it_does_not_know(tmp_path):
    from autoedit.contract import config_path
    from autoedit.styles import load_auto, load_styles
    style = load_styles(config_path("styles.toml"))["auto"]
    good = tmp_path / "good.toml"
    good.write_text(_auto_text())
    assert load_auto(str(good), style)["fit"] == {"hold": "range", "loss": "plain"}      # the packaged values (loss set back in ticket 40)
    old = tmp_path / "old.toml"
    old.write_text(_without(_auto_text(), "fit"))
    assert "fit" not in load_auto(str(old), style)                                     # no table: today's fit
    for line, key in (('hold = "x"', "hold"), ("loss = 3", "loss"), ("hold = true", "hold"), ('loss = "plain "', "loss"),
                      ("sweeps = 2", "sweeps"), ("sweeps = 1", "sweeps")):
        bad = tmp_path / "bad.toml"
        bad.write_text(_auto_text().replace('loss = "plain"\n', 'loss = "plain"\n' + line + "\n", 1)
                       if key == "sweeps" else _auto_text().replace(f'{key} = ' + ('"range"' if key == "hold" else '"plain"'), line, 1))
        assert line in bad.read_text()
        with pytest.raises(ValueError, match=key):
            load_auto(str(bad), style)
    scalar = tmp_path / "scalar.toml"
    scalar.write_text('fit = "width"\n' + _without(_auto_text(), "fit"))       # a value, not a table
    with pytest.raises(ValueError, match="fit must be a table"):
        load_auto(str(scalar), style)


def _two_regions():
    import numpy as np
    from unittest.mock import Mock
    from autoedit.segment.base import RegionMask
    rng = np.random.default_rng(5)
    rgb = np.clip(rng.normal(.3, .04, (96, 128, 3)), 0, 1).astype(np.float32)
    rgb[:40] = np.float32([.55, .62, .78]) + rng.normal(0, .002, (40, 128, 3))
    sky = np.indices(rgb.shape[:2])[0] < 40
    return rgb, [RegionMask("sky", sky, .9), RegionMask("mountain", ~sky, .9)]


def _audit(file, style="auto", profile=None, spy=None, **more):
    """process_one on two regions with the auto.toml `file`; `spy` receives the keywords of every fit."""
    from unittest.mock import Mock
    from autoedit import paths
    from autoedit import pipeline as pipeline_module
    from autoedit.contract import RunConfig
    from autoedit.imageio import Image
    from autoedit.pipeline import Pipeline
    rgb, masks = _two_regions()
    kw = {**paths.config_paths(None, profile), "auto_path": str(file)}
    pipe = Pipeline.build(RunConfig(**kw, backend="stub", scene="daylight", style=style, auto_unreleased=True, **more))
    pipe.segmenter = Mock()
    pipe.segmenter.segment.return_value = masks
    real = pipeline_module.style_target.fit
    if spy is not None:
        pipeline_module.style_target.fit = lambda *a, **k: (spy.append(k), real(*a, **k))[1]
    try:
        return pipe.process_one("scene.jpg", image=Image(rgb), do_apply=False)[1].audit
    finally:
        pipeline_module.style_target.fit = real


def _saved_style(tmp_path):
    profile = tmp_path / "profile"
    profile.mkdir()
    (profile / "styles.toml").write_text('[mine]\nlabel = "Mine"\n[mine.targets]\ndaylight = "mine_daylight"\n', encoding="utf-8")
    (profile / "targets.toml").write_text("[mine_daylight.meta]\nphotos = 12\n[mine_daylight.global]\np50 = [0.5, 0.7]\n", encoding="utf-8")
    return str(profile)


def test_the_fit_keys_reach_auto_and_never_a_saved_style(tmp_path):
    keyed, neutral = tmp_path / "keyed.toml", tmp_path / "neutral.toml"
    keyed.write_text(_auto_text())
    neutral.write_text(_without(_auto_text(), "fit"))
    spy = []
    _audit(keyed, spy=spy)
    assert spy and all(k.get("hold") == "range" and k.get("loss") == "plain" for k in spy)
    spy = []
    _audit(neutral, spy=spy)
    assert spy and not any("hold" in k or "loss" in k for k in spy)         # the table absent: nothing is handed over
    profile = _saved_style(tmp_path)
    spy = []
    with_keys = _audit(keyed, style="mine", profile=profile, spy=spy)["auto"]
    assert with_keys.get("own") and spy and not any("hold" in k or "loss" in k for k in spy)
    without = _audit(neutral, style="mine", profile=profile)["auto"]
    assert with_keys["fit"] == without["fit"] and with_keys["measures"] == without["measures"]


# F138 (ticket 39): regions that touch are not left far apart in exposure.

def _gap(settings, a="a", b="b"):
    return settings[a]["exposure"] - settings[b]["exposure"]


def test_two_regions_fitted_two_stops_apart_each_give_way_to_the_limit():
    from autoedit.edit import style_target as fitting
    settings = {"a": {"exposure": 1.0}, "b": {"exposure": -1.0}}
    fitting.limit_neighbours(settings, {"a": {}, "b": {}}, {("a", "b"): .5}, 0.5)
    assert _gap(settings) == pytest.approx(0.5)
    assert settings["a"]["exposure"] == pytest.approx(0.25) and settings["b"]["exposure"] == pytest.approx(-0.25)   # 0.75 each


def test_the_region_auto_lifted_gives_way_and_a_gap_the_rules_left_is_not_touched():
    from autoedit.edit import style_target as fitting
    pairs = {("a", "b"): .5}
    settings = {"a": {"exposure": 0.8}, "b": {"exposure": 0.0}}
    fitting.limit_neighbours(settings, {"a": {}, "b": {"exposure": 0.0}}, pairs, 0.5)
    assert settings["a"]["exposure"] == pytest.approx(0.5) and settings["b"]["exposure"] == 0.0
    kept = {"a": {"exposure": 1.2}, "b": {"exposure": 0.0}}
    fitting.limit_neighbours(kept, {"a": {"exposure": 1.2}, "b": {"exposure": 0.0}}, pairs, 0.5)
    assert kept == {"a": {"exposure": 1.2}, "b": {"exposure": 0.0}}
    # a region without a setting is a region the rules left at 0
    bare = {"a": {"exposure": 0.8}}
    fitting.limit_neighbours(bare, {}, pairs, 0.5)
    assert bare["a"]["exposure"] == pytest.approx(0.5) and "exposure" not in bare.get("b", {})


def test_a_region_that_touches_two_others_ends_within_the_limit_for_both():
    from autoedit.edit import style_target as fitting
    settings = {"a": {"exposure": 1.5}, "b": {"exposure": -0.4}, "c": {"exposure": -0.8}}
    pairs = {("a", "b"): .5, ("a", "c"): .5}
    fitting.limit_neighbours(settings, {"a": {}, "b": {}, "c": {}}, pairs, 0.5)
    assert abs(_gap(settings, "a", "b")) <= 0.5 + 1e-6 and abs(_gap(settings, "a", "c")) <= 0.5 + 1e-6


def test_touching_reads_the_shared_outline_of_arbitrated_regions():
    import numpy as np
    from autoedit.edit import style_target as fitting
    labels = np.zeros((10, 20), int)
    labels[:, 10:] = 1                      # two halves: the whole 10-pixel seam is shared
    labels[:, 19] = 2                       # a strip at the far edge, touching the second half along its length
    regions = [("left", labels == 0), ("right", labels == 1), ("strip", labels == 2)]
    found = fitting.touching(regions, fitting.NEIGHBOUR_TOUCH)
    assert set(found) == {("left", "right"), ("right", "strip")}
    # the seam is 10 steps; the left half's outline is that seam alone, the right's the seam and the strip's
    # a seam that is the whole of the shorter outline reads 0.5 (the share counts each step from both sides)
    assert found[("left", "right")] == pytest.approx(0.5) and found[("right", "strip")] == pytest.approx(0.5)
    # A seam under a tenth of the shorter outline does not count: one step of a long, ragged edge.
    far = np.zeros((40, 40), bool)
    far[:, :20] = True
    near = ~far
    near[5:, :] = False
    spare = np.zeros_like(far)
    spare[5:, 20:] = True                    # the rest of the right side belongs to a third region
    spare[5:, :20] = False
    assert ("a", "b") not in fitting.touching([("a", far & ~spare), ("b", near)], .99)
    assert fitting.touching([("a", np.eye(6, dtype=bool)), ("b", ~np.eye(6, dtype=bool))], .0)
    assert fitting.touching([("a", labels == 0), ("b", labels == 2)], fitting.NEIGHBOUR_TOUCH) == {}
    # Two regions that do touch, along one step of a 40-step outline: seen at share 0, not at NEIGHBOUR_TOUCH.
    wide = np.zeros((20, 20), bool)
    wide[:, :10] = True
    island = np.zeros_like(wide)
    island[2:6, 12:16] = True
    island[3, 10:12] = True                   # a two-pixel bridge reaching the wide region at one step
    assert fitting.touching([("a", wide), ("b", island)], 0.0) == {("a", "b"): pytest.approx(0.025)}
    assert fitting.touching([("a", wide), ("b", island)], fitting.NEIGHBOUR_TOUCH) == {}


def test_the_neighbour_limit_reaches_auto_records_its_gaps_and_a_saved_style_ignores_it(tmp_path):
    import re
    from autoedit.contract import config_path
    text = _auto_text()
    def written(ev, name):
        file = tmp_path / name
        file.write_text(re.sub(r"(?m)^neighbour_ev = .*$", f"neighbour_ev = {ev}", text) if ev is not None
                        else _without(text, "neighbour_ev"))
        assert (ev is None) == ("neighbour_ev" not in file.read_text())
        return file
    absent = _audit(written(None, "absent.toml"))["auto"]
    assert "neighbours" not in absent
    seen = _audit(written(6, "six.toml"))["auto"]                         # 6: read the gaps without limiting
    assert [r["pair"] for r in seen["neighbours"]] == [["mountain", "sky"]]
    assert seen["neighbours"][0]["gap"] == seen["neighbours"][0]["fit_gap"]
    assert {k: v for k, v in seen.items() if k != "neighbours"} == absent    # the key at 6 leaves the photo as it was
    limit = 0.05
    cut = _audit(written(limit, "cut.toml"))["auto"]["neighbours"][0]
    assert abs(cut["fit_gap"]) > limit and abs(cut["gap"]) <= limit + 1e-9 and cut["touch"] > .1
    assert set(cut) == {"pair", "touch", "base_gap", "fit_gap", "gap"}
    profile = _saved_style(tmp_path)
    saved = _audit(written(limit, "own.toml"), style="mine", profile=profile)["auto"]
    assert saved.get("own") and "neighbours" not in saved


def test_the_loader_bounds_the_neighbour_limit_and_keeps_it_out_of_the_control_limits(tmp_path):
    import re
    from autoedit.contract import config_path
    from autoedit.styles import load_auto, load_styles
    style = load_styles(config_path("styles.toml"))["auto"]
    text = _auto_text()
    packaged = tmp_path / "packaged.toml"
    packaged.write_text(text)
    assert load_auto(str(packaged), style)["limits"]["landscape"]["neighbour_ev"] == 0.5
    old = tmp_path / "old.toml"
    old.write_text(_without(text, "neighbour_ev"))
    assert "neighbour_ev" not in load_auto(str(old), style)["limits"]["landscape"]
    for value in ("0", "-1", "7", '"a"', "true", "nan"):
        bad = tmp_path / "bad.toml"
        bad.write_text(re.sub(r"(?m)^neighbour_ev = .*$", f"neighbour_ev = {value}", text))
        with pytest.raises(ValueError, match="neighbour_ev"):
            load_auto(str(bad), style)
    scene = tmp_path / "scene.toml"
    scene.write_text(text.replace("[scene.landscape]", "[limits.sunset]\nneighbour_ev = 0.5\n\n[scene.landscape]", 1))
    assert "[limits.sunset]" in scene.read_text()
    with pytest.raises(ValueError, match="neighbour_ev"):
        load_auto(str(scene), style)
    # the dictionary the fit receives is the control limits alone
    from autoedit.contract import RunConfig
    from autoedit.pipeline import Pipeline
    seen = []
    from autoedit import pipeline as pipeline_module
    real = pipeline_module.style_target.fit
    pipeline_module.style_target.fit = lambda *a, **k: (seen.append(a[4]), real(*a, **k))[1]
    try:
        _audit(packaged)
    finally:
        pipeline_module.style_target.fit = real
    assert seen and all("neighbour_ev" not in limits for limits in seen)
