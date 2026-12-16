"""F132: Simple's own fault check (opt-in `fault_check`): the full-size render is judged against the decoded source."""
from unittest.mock import patch

import numpy as np

import autoedit.pipeline as pipeline
from autoedit.contract import Adjustment, RunConfig
from autoedit.imageio import Image
from autoedit.pipeline import Pipeline, _pull_back
from autoedit.quality import assess_pixels, load_quality_config

FAULT = "introduced_rgb_high_clipping"


class _FailWhileFar:
    """Fails a check while the output is farther from the source than `limit` (mean absolute difference)."""
    def __init__(self, limit, name=FAULT):
        self.limit, self.name, self.calls = limit, name, 0

    def __call__(self, source, output, masks=None, thresholds=None, prepared=None):
        self.calls += 1
        far = float(np.abs(np.asarray(output) - np.asarray(source)).mean()) > self.limit
        failures = [self.name] if far else []
        return {"passed": not failures, "failures": failures, "metrics": {}, "scopes": {}}


def _picture():
    rgb = np.broadcast_to(np.linspace(.1, .55, 96, dtype=np.float32)[None, :, None], (64, 96, 3)).copy()
    rgb[:32, :, 2] += .08
    return Image(rgb=rgb)


def _pipe(**kw):
    return Pipeline.build(RunConfig(backend="stub", compose=False, **kw))


def _render(pipe, image, **kw):
    return pipe.process_one("fault.jpg", image=image, **kw)


def _distance(image):
    off, _ = _render(_pipe(), image)
    d = float(np.abs(off - image.rgb).mean())
    assert d > 0
    return off, d


def test_pull_back_blends_toward_the_source_until_the_real_check_passes():
    source = np.broadcast_to(np.linspace(.2, .9, 64, dtype=np.float32)[None, :, None], (32, 64, 3)).copy()
    output = np.clip(source * 1.6, 0, 1)
    limits = load_quality_config()
    assert FAULT in assess_pixels(source, output, {}, limits)["failures"]
    got, audit = _pull_back(source, output, {}, limits)
    s = audit["strength"]
    assert s < 1 and audit["held"] is None and audit["failures"] and audit["attempts"][-1]["failures"] == []
    assert np.array_equal(got, source * np.float32(1 - s) + output * np.float32(s))
    assert assess_pixels(source, got, {}, limits)["passed"]


def test_a_passing_render_is_returned_untouched():
    source = np.full((16, 16, 3), .4, np.float32)
    output = source + np.float32(.01)
    got, audit = _pull_back(source, output, {}, load_quality_config())
    assert got is output and audit["strength"] == 1.0 and audit["attempts"] == [] and audit["held"] is None


def test_a_source_that_cannot_be_read_is_held():
    source = np.full((16, 16, 3), .4, np.float32)
    source[0, 0, 0] = np.nan
    output = np.full((16, 16, 3), .5, np.float32)
    got, audit = _pull_back(source, output, {}, load_quality_config())
    assert got is output and audit["held"] == "source" and audit["attempts"] == [] and audit["failures"]


def test_black_and_white_stays_neutral_when_pulled_back():
    source = np.broadcast_to(np.linspace(.2, .6, 16, dtype=np.float32)[None, :, None], (8, 16, 3)).copy()
    source[..., 0] += .1
    output = np.repeat(source.mean(axis=-1, keepdims=True), 3, axis=-1) * np.float32(1.3)
    limits = {**load_quality_config(), "remediation_factors": [.5]}
    with patch("autoedit.quality.assess_pixels", _FailWhileFar(.9 * float(np.abs(output - source).mean()))):
        got, audit = _pull_back(source, output, {}, limits, bw=True)
    assert audit["strength"] == .5 and np.allclose(got[..., 0], got[..., 1]) and np.allclose(got[..., 1], got[..., 2])


def test_setting_off_never_judges_and_changes_no_pixel():
    image = _picture()
    plain, _ = _render(_pipe(), image)
    with patch("autoedit.pipeline._pull_back", side_effect=AssertionError), \
         patch("autoedit.quality.assess_pixels", side_effect=AssertionError):
        again, result = _render(_pipe(), image)
    assert np.array_equal(plain, again)
    assert "fault_check" not in result.audit and "fault_check" not in result.stage_timings_ms
    assert result.audit["run_config"]["fault_check"] is False


def test_a_failing_photo_is_pulled_back_and_the_sidecar_says_so():
    image = _picture()
    off, d = _distance(image)
    pipe, fake = _pipe(fault_check=True), _FailWhileFar(.6 * d)
    with patch.object(pipe.decider, "decide", wraps=pipe.decider.decide) as decided, \
         patch("autoedit.quality.assess_pixels", fake):
        pixels, result = _render(pipe, image)
    assert np.array_equal(pixels, image.rgb * np.float32(.5) + off * np.float32(.5))
    assert result.audit["fault_check"] == {
        "failures": [FAULT], "strength": .5, "held": None,
        "attempts": [{"strength": .75, "failures": [FAULT]}, {"strength": .5, "failures": []}]}
    assert len([n for n in result.notes if "50%" in n and FAULT in n]) == 1
    assert not result.needs_review and decided.call_count == 1
    assert "fault_check" in result.stage_timings_ms


def test_own_edits_are_reported_and_never_pulled_back():
    image = _picture()
    cases = ({"cfg": {"control_locks": {"exposure": 0.2}}, "call": {}},
             {"cfg": {}, "call": {"adjustments": [Adjustment(target="global", ops={"exposure": 0.2}, scope="photo")]}})
    for case in cases:
        off, _ = _render(_pipe(**case["cfg"]), image, **case["call"])
        pipe = _pipe(fault_check=True, **case["cfg"])
        with patch("autoedit.quality.assess_pixels", _FailWhileFar(-1)):
            pixels, result = _render(pipe, image, **case["call"])
        audit = result.audit["fault_check"]
        assert np.array_equal(pixels, off)
        assert audit["held"] == "hand" and audit["strength"] == 1.0 and audit["attempts"] == []
        assert result.needs_review and "fault check: " + FAULT in result.review_reason
        assert len([n for n in result.notes if "your own edits" in n]) == 1


def test_the_review_gate_reads_the_pulled_back_picture():
    image = _picture()
    off, d = _distance(image)
    with patch("autoedit.quality.assess_pixels", _FailWhileFar(.6 * d)):
        _, result = _render(_pipe(fault_check=True), image)
    _, plain = _render(_pipe(), image)
    assert result.global_stats.lum_p50 < result.post_edit_stats.lum_p50 < plain.post_edit_stats.lum_p50 \
        or result.global_stats.lum_p50 > result.post_edit_stats.lum_p50 > plain.post_edit_stats.lum_p50
