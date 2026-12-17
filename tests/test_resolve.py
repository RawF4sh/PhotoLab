"""Mask resolution: priority arbitration (no double-edit) and absence gating."""

import numpy as np

from autoedit.concepts import ConceptMeta
from autoedit.segment.base import RegionMask
from autoedit.segment.resolve import resolve


def _meta(name, priority, min_cov=0.0):
    return ConceptMeta(name=name, priority=priority, min_score=0.0, min_coverage=min_cov, rule_region=name)


def test_priority_claims_overlap():
    a = np.zeros((10, 10), bool); a[:, 0:7] = True   # left, low priority
    b = np.zeros((10, 10), bool); b[:, 4:10] = True  # right, high priority (overlap cols 4-6)
    raw = [RegionMask("A", a, score=1.0, coverage=a.mean()),
           RegionMask("B", b, score=1.0, coverage=b.mean())]
    meta = {"A": _meta("A", 50), "B": _meta("B", 90)}

    res = resolve(raw, ["A", "B"], meta, (10, 10))
    by = {r.name: r.mask for r in res.regions}

    # higher-priority B keeps the overlap; A loses it; no pixel in both
    assert by["B"][:, 4:7].all()
    assert not by["A"][:, 4:7].any()
    assert not (by["A"] & by["B"]).any()
    # two non-overlapping regions; A∪B covers the frame so there's no background label here
    assert len(res.regions) == 2
    assert set(np.unique(res.label_map)) == {1, 2}


def test_absence_gating():
    tiny = np.zeros((10, 10), bool); tiny[0, 0] = True  # 1% coverage
    raw = [RegionMask("dress", tiny, score=1.0, coverage=tiny.mean())]
    meta = {"dress": _meta("dress", 70, min_cov=0.5)}  # require 50% -> absent

    res = resolve(raw, ["dress"], meta, (10, 10))
    assert res.regions == []
    assert "dress" not in res.union
    assert any(d.name == "dress" and not d.present for d in res.detected)


def test_a_guessed_shape_leaves_no_edge_in_a_smooth_picture(tmp_path):
    """Without SAM 3 "subject" is an oval in the middle of every frame. The rules edited it, and its edge
    showed in smooth skies (0.4.0). The user's own change to it, and a brushed mask, still count."""
    from PIL import Image as PILImage
    from autoedit.contract import Adjustment, RunConfig
    from autoedit.pipeline import Pipeline
    ramp = np.linspace(120, 215, 400)[:, None, None] * np.array([0.82, 0.92, 1.0])
    path = str(tmp_path / "sky.png")
    PILImage.fromarray(np.broadcast_to(ramp, (400, 600, 3)).round().astype(np.uint8)).save(path)
    edits = [Adjustment(target="subject", ops={"exposure": 0.4}, scope="photo", resolved_only=True)]
    for scene in ("people", "other"):
        pipe = Pipeline.build(RunConfig(backend="stub", compose=False, concepts=["subject", "skin"], scene=scene))

        def step(**kw):     # across the oval's right end, on one row: the picture itself is even there
            rgb, res = pipe.process_one(path, **kw)
            row = rgb[195:205].mean(axis=(0, 2)) * (255.0 if rgb.dtype != np.uint8 else 1.0)
            return abs(float(row[440:460].mean() - row[500:520].mean())), res
        plain, res = step()
        assert plain < 0.3 and "subject" not in {m.target for m in res.masks}
        assert "subject" in {c.name for c in res.concepts if c.present}      # still listed, still metered
        mine, _ = step(adjustments=edits)
        assert mine > 5


def test_a_guessed_shape_claims_last_and_a_brushed_one_is_no_guess():
    from dataclasses import replace
    from autoedit.segment import refine
    everything = np.ones((20, 20), bool)
    half = everything.copy()
    half[10:] = False
    oval = RegionMask("subject", everything, 0.9, 1.0, guessed=True)
    meta = {"subject": ConceptMeta("subject", 50, 0, 0), "sky": ConceptMeta("sky", 30, 0, 0)}
    sky = RegionMask("sky", half, 0.9, 0.5)
    by = lambda raw: {r.name: r for r in resolve(raw, ["subject", "sky"], meta, (20, 20)).regions}  # noqa: E731
    assert by([oval, sky])["sky"].mask.sum() == 200 and by([oval, sky])["subject"].guessed
    assert "sky" not in by([replace(oval, guessed=False), sky])
    stroke = {"subject": [{"mode": "subtract", "radius": 0.05, "points": [[0.5, 0.5]]}]}
    assert not refine.apply([oval], stroke, meta, (20, 20))[0][0].guessed


def test_warm_rock_is_no_photo_of_people(tmp_path):
    """Without SAM 3 "skin" is a range of colours that rock and dry grass share (F149). It names no scene and
    gets no rule edit; a skin mask the user brushed is no guess."""
    from PIL import Image as PILImage
    from autoedit.contract import RunConfig
    from autoedit.pipeline import Pipeline
    a = np.zeros((200, 300, 3), np.uint8)
    a[:100], a[100:] = [150, 180, 220], [170, 150, 125]
    path = str(tmp_path / "rock.png")
    PILImage.fromarray(a).save(path)
    run = lambda **kw: Pipeline.build(RunConfig(backend="stub", **kw)).process_one(path)[1]  # noqa: E731
    res = run()
    assert next(c.coverage for c in res.concepts if c.name == "skin") > .4      # still listed
    assert res.scene == "landscape" and "skin" not in {m.target for m in res.masks}
    brush = {"skin": [{"mode": "add", "radius": 0.05, "points": [[0.5, 0.8]]}]}
    assert run(mask_refinements=brush).scene == "people"
