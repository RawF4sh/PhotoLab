"""F76: typed amounts ("by 20 %", "+1 stop") and positions ("the left tree") in an instruction.
Runs under tests/run_all.py without pytest."""

import contextlib
import io
import json
import os

import numpy as np
from PIL import Image as PILImage

from autoedit import cli, instructions
from autoedit.concepts import load_concepts
from autoedit.contract import Adjustment
from autoedit.paths import config_path, configs_dir
from autoedit.segment.base import RegionMask, parse_position, pick_side, position_name
from autoedit.segment.resolve import ResolvedRegions


def _vocab():
    return instructions.load_vocab(os.path.join(configs_dir(), "instructions.toml"))


def _parse(text, mark=None):
    return instructions.parse(text, _vocab(), (), mark=mark)


def _ops_of(text):
    adjs, problems = _parse(text)
    assert not problems, (text, problems)
    return [(a.target, a.ops) for a in adjs]


def test_typed_amounts_read_as_expected():
    table = [
        ("brighten the sky by 20%", [("sky", {"exposure": 0.263})]),
        ("brighten the sky by 20 %", [("sky", {"exposure": 0.263})]),
        ("make the sky 20 percent brighter", [("sky", {"exposure": 0.263})]),
        ("darken the sky by 20%", [("sky", {"exposure": -0.322})]),
        ("brighten the sky +1 stop", [("sky", {"exposure": 1.0})]),
        ("brighten the sky by one stop", [("sky", {"exposure": 1.0})]),
        ("darken the water by half a stop", [("water", {"exposure": -0.5})]),
        ("darken the sky by a third of a stop", [("sky", {"exposure": -0.333})]),
        ("brighten the grass by 0.5 ev", [("grass", {"exposure": 0.5})]),
        ("brighten the grass by 0,5 ev", [("grass", {"exposure": 0.5})]),
        ("brighten the grass by 1/3 stop", [("grass", {"exposure": 0.333})]),
        ("make the sky 20% more saturated", [("sky", {"saturation": 20.0})]),
        ("warm the grass by 15%", [("grass", {"temp": 15.0})]),
        ("cool the sky by 10 percent", [("sky", {"temp": -10.0})]),
        ("brighten the sky by 1 stop and the grass",
         [("sky", {"exposure": 1.0}), ("grass", {"exposure": 1.0})]),
        ("brighten the sky by 0.5 stops, darken the grass",
         [("sky", {"exposure": 0.5}), ("grass", {"exposure": -0.30})]),
        ("darken the top by half a stop", [("place:top", {"exposure": -0.5})]),
        ("add a vignette by 1 stop", [("place:edges", {"exposure": -1.0})]),
        ("brighten the sky by a stop", [("sky", {"exposure": 1.0})]),
        ("darken the water half a stop", [("water", {"exposure": -0.5})]),
        ("brighten an ev charger", [("ev charger", {"exposure": 0.3})]),    # "an" is no number here
    ]
    for text, want in table:
        got = _ops_of(text)
        assert [t for t, _ in got] == [t for t, _ in want], (text, got)
        for (_t, g), (_t2, w) in zip(got, want):
            assert set(g) == set(w), (text, g, w)
            assert all(abs(g[k] - w[k]) < 1e-3 for k in w), (text, g, w)


def test_typed_amounts_that_are_refused():
    table = [
        ("brighten the sky to 20%", "not a level"),
        ("warm the sky by 1 stop", "a stop is a change of brightness"),
        ("deepen the sky by 20%", "one thing"),
        ("brighten the sky -1 stop", "sign"),
        ("darken the sky by 100%", "out of range"),
        ("brighten the sky by 0%", "out of range"),
        ("brighten the sky by 20% a lot", "more than one amount"),
        ("warm the sky 2x", "numbers"),
        ("brighten the 2 trees", "numbers"),
        ("don't brighten the sky by 1 stop", "negation"),
        ("brighten the sky by one and a half stops", "nothing to change"),
        ("brighten the sky and 20%", "nothing to change"),
        ("brighten a stop sign", "negation"),                 # "a" is a number only after "by"
        ("brighten the road to a stop sign", "negation"),
    ]
    for text, words in table:
        adjs, problems = _parse(text)
        assert adjs == [] and len(problems) == 1 and words in problems[0], (text, problems)


def _mask(r0, r1, c0, c1, n=100):
    m = np.zeros((n, n), bool)
    m[r0:r1, c0:c1] = True
    return m


def _rm(name, mask):
    return RegionMask(name=name, mask=mask, score=0.9, coverage=float(mask.mean()))


def _resolved(*regions, n=100):
    return ResolvedRegions(regions=list(regions), union={r.name: r.mask for r in regions},
                           detected=[], label_map=np.zeros((n, n), int), shape=(n, n))


def _plan(adjs, raw, resolved, settings):
    return instructions.plan(adjs, _vocab(), raw, [r.name for r in resolved.regions],
                             resolved, settings, {}, {})


def test_a_typed_amount_is_clamped_like_a_word():
    adjs, problems = _parse("brighten the sky +1 stop")
    assert not problems
    sky = _rm("sky", _mask(0, 50, 0, 100))
    p = _plan(adjs, [sky], _resolved(sky), {"sky": {}})
    assert abs(p.asked["sky"]["exposure"] - 0.75) < 1e-9
    instructions.report(adjs, p, p.settings)
    assert adjs[0].status == "clamped"


def test_positions_read_as_expected():
    table = [
        ("brighten the left tree", ["pos:left:tree"]),
        ("warm the tree on the right", ["pos:right:tree"]),
        ("brighten the leftmost boat", ["pos:left:boat"]),
        ("warm the boat on the far left", ["pos:left:boat"]),
        ("darken the upper lake", ["pos:top:lake"]),
        ("brighten the lowest cloud", ["pos:bottom:cloud"]),
        ("darken the left tree and the right tree", ["pos:left:tree", "pos:right:tree"]),
        ("brighten and warm the left tree", ["pos:left:tree", "pos:left:tree"]),
        ("brighten the left", ["place:left"]),
        ("brighten the left side", ["place:left"]),
        ("brighten the left side of the photo", ["place:left"]),
        ("brighten the left tree by 20%", ["pos:left:tree"]),
    ]
    for text, targets in table:
        got = _ops_of(text)
        assert [t for t, _ in got] == targets, (text, got)
    both = _ops_of("brighten and warm the left tree")
    assert list(both[0][1]) == ["exposure"] and list(both[1][1]) == ["temp"]
    (_t, ops), = _ops_of("brighten the left tree by 20%")
    assert abs(ops["exposure"] - 0.263) < 1e-3


def test_positions_that_are_refused():
    for text, why in [("brighten the top of the mountain", "a place and an object"),
                      ("brighten the left side of the tree", "a place and an object"),
                      ("brighten the leftmost", "a position needs a thing"),
                      ("brighten the leftmost everything", "a position needs a thing"),
                      ("brighten the leftmost tree at the top", "more than one position"),
                      # a part of a thing, with a filler word before "of" (checker, F76)
                      ("brighten the left part of the sky", "a place and an object"),
                      ("brighten the top half of the mountain", "a place and an object"),
                      ("brighten the left bit of the sky", "a place and an object"),
                      ("brighten the bottom part of the lake", "a place and an object"),
                      ("brighten the leftmost part of the sky", "a place and an object")]:
        adjs, problems = _parse(text)
        assert adjs == [] and len(problems) == 1 and why in problems[0], (text, problems)
    adjs, problems = _parse("brighten the left one", mark=((0.58, 0.12, 0.92, 0.94), "auto"))
    assert adjs == [] and any("another place than the mark" in p for p in problems), problems


def test_a_positioned_thing_keeps_the_noun_as_typed():
    # With the run's concepts "tree" is the concept "trees", but one tree is picked: "the left tree".
    vocab = _vocab()
    (adj,), problems = instructions.parse("warm the left tree", vocab, ("trees",))
    assert not problems and adj.target == "pos:left:tree" and instructions.shown(adj.target) == "the left tree"
    (adj,), _ = instructions.parse("warm the tree", vocab, ("trees",))
    assert adj.target == "trees"


def test_pick_side():
    two = [_mask(0, 10, 0, 3, 10), _mask(0, 10, 7, 10, 10)]
    assert pick_side(two, "left") == 0 and pick_side(two, "right") == 1
    rows = [_mask(0, 3, 0, 10, 10), _mask(7, 10, 0, 10, 10)]
    assert pick_side(rows, "top") == 0 and pick_side(rows, "bottom") == 1
    lone = [_mask(0, 10, 0, 3, 10)]
    assert pick_side(lone, "left") == 0 and pick_side(lone, "right") is None
    assert pick_side([np.zeros((10, 10), bool), lone[0]], "left") == 1    # an empty one does not count
    assert pick_side([np.zeros((10, 10), bool), lone[0]], "right") is None
    assert pick_side([], "left") is None
    sliver, tree = _mask(40, 50, 0, 1, 100), _mask(20, 80, 20, 40, 100)     # 10 px at the edge, 1200 px
    assert pick_side([tree, sliver], "left") == 1                    # without a share the sliver wins
    assert pick_side([tree, sliver], "left", min_share=0.25) == 0    # with one, the tree that is seen
    assert pick_side([tree, sliver], "right", min_share=0.25) is None   # alone, and not on the right


def test_position_names():
    assert position_name("left", "tree") == "pos:left:tree"
    assert parse_position("pos:left:tree") == ("left", "tree")
    for bad in ("tree", "pos:middle:tree", "pos:left:"):
        assert parse_position(bad) is None, bad
    for side, concept in (("middle", "tree"), ("left", "")):
        try:
            position_name(side, concept)
        except ValueError:
            continue
        raise AssertionError((side, concept))


def test_shown_and_the_report_name_a_position():
    assert instructions.shown("pos:left:tree") == "the left tree"
    assert instructions.shown("sky") == "sky" and instructions.shown("place:top") == "the top"
    subject = _rm("subject", _mask(20, 80, 20, 80))
    tree = _rm("pos:left:tree", _mask(40, 60, 40, 60))
    found = [Adjustment(target="pos:left:tree", ops={"exposure": 0.3}, source="x")]
    p = _plan(found, [subject, tree], _resolved(subject), {"subject": {}})
    notes = instructions.report(found, p, p.settings)
    assert "applied to the left tree" in notes[0], notes
    lost = [Adjustment(target="pos:left:tree", ops={"exposure": 0.3}, source="x")]
    p = _plan(lost, [subject], _resolved(subject), {"subject": {}})
    notes = instructions.report(lost, p, p.settings)
    assert "the left tree not found in this photo" in notes[0], notes
    plain = [Adjustment(target="jacket", ops={"exposure": 0.3}, source="x")]
    p = _plan(plain, [subject], _resolved(subject), {"subject": {}})
    assert "jacket not found in this photo" in instructions.report(plain, p, p.settings)[0]
    from autoedit import lessons     # the lessons name it in words too (checker, F76)
    p = _plan(lost, [subject], _resolved(subject), {"subject": {}})
    m = lessons._mask("pos:left:tree", "named", "the left tree", False, p, {})
    assert m["why"] == "No left tree was found in this photo.", m


def test_a_positioned_sky_obeys_the_sky_policy():
    _presets, meta = load_concepts(config_path("concepts.toml"))
    owners = instructions._policy_owners("pos:left:sky", meta, _vocab())
    assert "sky" in owners and owners.index("sky") < owners.index("pos:left:sky"), owners
    assert owners[-1] == "pos:left:sky"


def _jpg(p):
    a = np.zeros((48, 64, 3), np.uint8)
    a[:24] = [100, 140, 200]
    a[24:] = [90, 110, 80]
    a = np.clip(a + np.random.default_rng(1).integers(0, 12, a.shape), 0, 255).astype(np.uint8)
    PILImage.fromarray(a, "RGB").save(str(p), quality=95)


def test_the_stub_does_not_look_for_a_positioned_thing(tmp_path):
    d = tmp_path / "in"
    d.mkdir()
    _jpg(d / "a.jpg")
    out = tmp_path / "out"
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        cli.main(["run", str(d), str(out), "--backend", "stub", "--edit", "warm the left foliage"])
    with open(out / "run.json") as fh:
        manifest = json.load(fh)
    assert "pos:left:foliage" in manifest["not_looked_for"], manifest.get("not_looked_for")
    note = [ln for ln in buf.getvalue().splitlines() if ln.startswith("note: the stub looks only for")]
    assert note and "it did not look for" in note[0] and "the left foliage" in note[0], buf.getvalue()
