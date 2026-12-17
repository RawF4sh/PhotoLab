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
from autoedit.styles import load_styles, local_catalog, style_for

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


def render(kw, style, scene, rgb, banding=True, **more):
    pipe = Pipeline.build(RunConfig(**kw, backend="stub", style=style, scene=scene, **more))
    if not banding:
        pipe.banding = {}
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
    # a landscape goal says that Auto reads few photos as landscape; a report without one does not
    landed = {**report, "scenes": {"landscape": {"photos": 12, "goal": True, "parts": ["global"]}}}
    assert any(line.startswith("Auto reads a photo as landscape only") for line in style_save.lines(landed))
    assert not any(line.startswith("Auto reads a photo as landscape") for line in style_save.lines(report))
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
        # Without the banding gate: it reads these tiny smooth frames as banded and halves the edit of some of the
        # three, so the distances measured the gate and not the goal.
        by_rule, by_plain, simple = (dist(render(paths.config_paths(None, p), style, "daylight", fresh, banding=False)[0], usual)
                                     for p, style in ((ruled, "mine"), (str(plain), "mine"), (None, "standard")))
        assert by_rule < by_plain and by_rule < .85 * simple, seed         # measured: .97 and .81 at worst
        assert by_plain > .8 * simple, seed                                # measured: .83 at least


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
    styles = load_styles(paths.config_paths(None, profile)["styles_path"])
    assert [row["id"] for row in local_catalog(styles)] == ["standard", "auto", "other"]
    # a photo that still names the deleted Style is edited as Simple, which Photo editor shows for it
    assert style_for("mine", styles) == style_for(None, styles) == style_for("standard", styles)
    # and its sidecar says so; a name that a table holds says nothing of the kind
    kw = paths.config_paths(None, profile)
    gone, result = render(kw, "mine", None, frame(1))
    assert "No style is named 'mine'. Used Simple." in result.notes
    for name in ("standard", "natural", "auto", "other"):
        pixels, result = render(kw, name, None, frame(1))
        assert not any(note.startswith("No style is named") for note in result.notes), name
        if name == "standard":
            assert np.array_equal(gone, pixels)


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
    with pytest.raises(ValueError, match="finished in Photo:"):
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


def test_finished_pairs_skip_disabled_and_cancelled_layers(tmp_path):
    from autoedit.web import projects, service, tools_jobs

    folder, profile = tmp_path / "shoot", tmp_path / "profile"
    exports = folder / "AutoEdit Exports"
    exports.mkdir(parents=True)
    profile.mkdir()
    service.approve_root(str(folder))
    step = {"id": "one", "label": "Light", "global": {"exposure": .2}, "regions": {},
            "on": True, "amount": 1, "origin": "manual"}
    inputs = [{"edit_steps": [{**step, "on": False}]}, {"edit_steps": [{**step, "amount": 0}]},
              {"edit_steps": [step], "sliders": {"exposure": -.2}}, {"edit_steps": [step]},
              {"mask_refinements": {"sky": [{"mode": "ignore"}]}}, {"edit_steps": [step]}]
    photos, files = {}, {}
    for i, photo in enumerate(inputs):
        source, out = folder / f"{i}.jpg", exports / f"{i}.jpg"
        source.touch()
        out.touch()
        photos[str(source)] = photo
        files[str(source)] = {"out": str(out), "status": "finished", "dirty": i == 5}
    projects.save(str(folder), {"version": 1, "photos": photos, "files": files}, str(profile))
    eligible = tools_jobs._finished_pairs(str(folder), str(profile))
    assert {os.path.basename(o) for o, _, _ in eligible} == {"3.jpg", "4.jpg"}
    result = tools_jobs.style_check({"folder": str(folder)}, None, str(profile), print)
    assert result == {"pairs": 2, "min_photos": 12, "needed": 10}


def test_style_check_counts_prior_to_inference_and_respects_profile(tmp_path):
    from autoedit.web import service, tools_jobs

    folder, edits, profile = (tmp_path / part for part in ("originals", "finished", "profile"))
    for d in (folder, edits, profile):
        d.mkdir()
    for d in (folder, edits):
        service.approve_root(str(d))
    (folder / "photo.jpg").touch()  # no decodable data and no model needed for a count
    (folder / "extra.jpg").touch()
    (edits / "photo_edit.jpg").touch()
    (profile / "style.toml").write_text("[save]\nmin_photos = 15\n", encoding="utf-8")
    args = {"folder": str(folder), "finished": str(edits), "name": "mine"}
    assert tools_jobs.style_check(args, None, str(profile), print) == {"pairs": 1, "min_photos": 15, "needed": 14}
    assert tools_jobs.style_check({**args, "finished": str(folder)}, None, str(profile), print)["pairs"] == 0
    with pytest.raises(ValueError, match="14 more"):
        tools_jobs.style_save(args, None, str(profile), print)
    assert not (profile / "styles.toml").exists()
    with pytest.raises(PermissionError):
        tools_jobs.start("style_check", {**args, "finished": str(tmp_path)}, None, str(profile))
