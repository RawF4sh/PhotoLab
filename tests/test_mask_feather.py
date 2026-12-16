"""Edge-aware feathering (Codex review F6): the guided filter must snap a mask edge to the
image boundary (less bleed/halo) rather than blurring symmetrically across it."""

import numpy as np

from autoedit.edit.filters import guided_filter
from autoedit.edit.mask import build_alpha


def test_guided_filter_follows_a_hard_edge():
    # guide: left half dark, right half bright, sharp vertical edge at x=50
    guide = np.zeros((40, 100), np.float32)
    guide[:, 50:] = 1.0
    # a rough mask that roughly covers the right half but spills 3px into the dark side
    rough = np.zeros((40, 100), np.float32)
    rough[:, 47:] = 1.0
    out = guided_filter(guide, rough, radius=8, eps=1e-4)
    # deep in the dark region the alpha should be ~0 (didn't bleed left across the edge)
    assert out[:, :40].mean() < 0.15
    # deep in the bright region it should be ~1
    assert out[:, 60:].mean() > 0.85


def test_build_alpha_guided_sharpens_vs_gaussian():
    proxy = np.zeros((20, 50), bool)
    proxy[:, 25:] = True
    guide = np.zeros((40, 100), np.float32)
    guide[:, 50:] = 1.0  # hard edge aligned with the mask boundary

    plain = build_alpha(proxy, (40, 100), 0.05)               # gaussian feather (no guide)
    guided = build_alpha(proxy, (40, 100), 0.05, guide=guide)  # edge-aware

    # transition band (how many pixels are mid-alpha) is tighter with the guide
    band = lambda a: int(((a > 0.1) & (a < 0.9)).sum())
    assert band(guided) < band(plain)


def test_build_alpha_no_guide_is_unchanged_behavior():
    proxy = np.zeros((16, 16), bool)
    proxy[4:12, 4:12] = True
    a = build_alpha(proxy, (32, 32), 0.05)
    assert a.shape == (32, 32) and 0.0 <= a.min() and a.max() <= 1.0


# --- F136: the adaptive feather (a run setting that is off) ---------------------------------------

from autoedit.edit import mask as _mask

_ADAPTIVE = {"wide": 0.03, "edge_lo": 0.015, "edge_hi": 0.05, "near": 2.0, "blend": 2.0}


def _fixed():
    """A seeded proxy mask with a few holes and a noisy ramp guide, three times the proxy's size."""
    rng = np.random.default_rng(136)
    proxy = np.zeros((48, 64), bool)
    proxy[8:40, 10:50] = True
    proxy &= rng.random((48, 64)) > 0.02
    ramp = np.linspace(0.2, 0.8, 192, dtype=np.float32)[None, :] * np.ones((144, 1), np.float32)
    guide = np.clip(ramp + rng.normal(0, 0.03, (144, 192)).astype(np.float32), 0, 1).astype(np.float32)
    return proxy, guide


def _same(a, b):
    """Byte for byte. Compared within one run: a stored hash would pin numpy's and Pillow's float
    results, which differ between builds (CI failed on every platform with hashes recorded on macOS).
    The off path against the code before F136 is proven by the export pins (ticket 33, ticket 56)."""
    return a.dtype == b.dtype == np.float32 and a.shape == b.shape and a.tobytes() == b.tobytes()


def test_adaptive_off_is_todays_alpha_to_the_byte():
    proxy, guide = _fixed()
    plain = build_alpha(proxy, (144, 192), 0.03)
    guided = build_alpha(proxy, (144, 192), 0.03, guide=guide)
    for kw in ({"adaptive": None}, {"adaptive": {**_ADAPTIVE, "wide": 0}}):
        assert _same(build_alpha(proxy, (144, 192), 0.03, guide=guide, **kw), guided)
        assert _same(build_alpha(proxy, (144, 192), 0.03, **kw), plain)   # no guide: the Gaussian feather
    # no guide: the setting changes nothing either
    assert _same(build_alpha(proxy, (144, 192), 0.03, adaptive=_ADAPTIVE), plain)
    # with a guide it does change the alpha (else the checks above prove nothing)
    assert not _same(build_alpha(proxy, (144, 192), 0.03, guide=guide, adaptive=_ADAPTIVE), guided)


def test_adaptive_stays_narrow_on_an_edge_of_the_photo():
    proxy = np.zeros((20, 50), bool)
    proxy[:, 25:] = True
    guide = np.zeros((40, 100), np.float32)
    guide[:, 50:] = 1.0  # hard edge aligned with the mask boundary
    off = build_alpha(proxy, (40, 100), 0.05, guide=guide)
    on = build_alpha(proxy, (40, 100), 0.05, guide=guide, adaptive=_ADAPTIVE)
    assert float(np.abs(on - off).mean()) < 0.02


def test_adaptive_is_wide_where_the_photo_has_no_edge():
    hw = (200, 400)
    proxy = np.zeros((50, 100), bool)
    proxy[:, 50:] = True
    guide = (0.5 + np.random.default_rng(2).normal(0, 0.002, hw)).astype(np.float32)
    off = build_alpha(proxy, hw, 0.005, guide=guide)
    on = build_alpha(proxy, hw, 0.005, guide=guide, adaptive=_ADAPTIVE)
    ramp = lambda a: int((a[100] > 0.1).sum() - (a[100] > 0.9).sum())   # pixels between alpha 0.1 and 0.9
    assert ramp(on) >= 4 * ramp(off) > 0
    assert on.dtype == np.float32 and on.shape == hw and 0.0 <= on.min() and on.max() <= 1.0


def test_adaptive_runs_with_a_guide_under_and_over_the_cap():
    proxy, guide = _fixed()
    cap = _mask._GUIDE_CAP
    try:
        for c in (cap, 64):   # 192 px long edge: no resize, then a resize
            _mask._GUIDE_CAP = c
            a = build_alpha(proxy, (144, 192), 0.03, guide=guide, adaptive=_ADAPTIVE)
            assert a.shape == (144, 192) and a.dtype == np.float32 and 0.0 <= a.min() and a.max() <= 1.0
    finally:
        _mask._GUIDE_CAP = cap
