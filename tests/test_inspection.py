"""F90, F113, F127. Known inputs, no personal photographs or owner labels."""
from io import BytesIO

import numpy as np
from PIL import Image

from autoedit import artwork, stats
from autoedit.web import inspection


def test_flat_ramp_noise_and_texture_are_distinguished():
    rng = np.random.default_rng(423)
    ramp = np.repeat(np.linspace(.25, .75, 512)[None, :, None], 256, 0)
    rgb = np.repeat(ramp, 3, axis=-1)
    assert inspection.noise_sample(rgb)["levels"] < 1e-5
    rgb += rng.normal(size=ramp.shape) * 5 / 255
    # Leave smooth and highly structured patches in the same native frame.
    rgb[:128, ::4] += .16
    estimate = inspection.noise_sample(rgb)
    assert abs(estimate["levels"] - 5) < .5
    assert estimate["patches"] == 128
    assert inspection.noise_sample(rgb[:10]) is None
    assert inspection.noise_sample(np.zeros_like(rgb)) is None
    assert inspection.noise_sample(np.ones_like(rgb)) is None


def test_quantised_flat_patches_still_report_sparse_variation():
    # One non-zero coefficient per four 2×2 cells. The median coefficient is zero.
    rgb = np.full((64, 64, 3), 128 / 255, dtype=np.float32)
    rgb[::4, ::4] += 4 / 255
    assert abs(inspection.noise_sample(rgb)["levels"] - 1) < .001


def test_boundary_marks_only_weak_crossings():
    pixels = np.full((24, 36, 3), .2, dtype=np.float32)
    pixels[:12, 18:] = .65
    mask = np.zeros((24, 36), dtype=np.uint8)
    mask[:, 18:] = 255
    stats, overlay = inspection.boundary(pixels, mask)
    assert stats["low"] == 12 and stats["total"] == 24
    assert overlay[19, 17] and not overlay[3, 17]
    assert not overlay[:, 5].any()
    assert np.array_equal(overlay, inspection.boundary(pixels, 255-mask)[1])
    stats, overlay = inspection.boundary(pixels, mask*0)
    assert not stats["total"] and not overlay.any()


def test_psd_channels_stream_without_changing_plane_bytes():
    class Sink(BytesIO):
        def write(self, content):
            assert len(content) <= 128 * 31
            return super().write(content)
    rgba = Image.fromarray(np.random.default_rng(17).integers(0, 256, (517, 31, 4), dtype=np.uint8))
    for band in "RGBA":
        sink = Sink()
        artwork._write_plane(sink, rgba, band)
        assert sink.getvalue() == rgba.getchannel(band).tobytes()
    base = rgba.convert("RGB")
    layers = [artwork.Layer("Ink", rgba, x=0, y=1, opacity=123)]
    merged = artwork.composite(base, layers)
    sink = BytesIO()
    artwork.write_psd(sink, base, layers, merged, None)
    sink.seek(0)
    # Read the flattened compatibility image through an independent decoder.
    with Image.open(sink) as decoded:
        assert decoded.format == "PSD"
        assert decoded.convert("RGB").tobytes() == merged.tobytes()


def test_the_inspector_uses_the_shared_estimate():
    assert inspection.noise_sample is stats.noise_sample
