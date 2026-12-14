"""Read-only measurements for the inspector. Never feed these back into the edit."""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageFilter


def noise_sample(rgb):
    """Estimate luminance noise in native pixels, using a bounded stratified sample.

    Rank 16 px patches by variation in their 4 px block means. Use the quietest
    quarter to limit texture. The diagonal Haar coefficients cancel planar ramps
    and have unit gain for independent noise. Take the median of patch RMS
    values so isolated edges carry little weight and repeated JPEG samples
    don't mask the variation within a patch.
    Return levels on a 0–255 scale. A decoded image is not a sensor measurement.
    """
    h, w = rgb.shape[:2]
    if min(h, w) < 16:
        return None

    def positions(length):
        starts = np.linspace(0, length-16, min(32, length//16), dtype=int)
        return starts[:, None] + np.arange(16)

    y, x = positions(h), positions(w)
    patches = rgb[y[:, None, :, None], x[None, :, None, :]].reshape(-1, 16, 16, 3)
    lum = patches @ np.array([.2126, .7152, .0722], dtype=np.float32)
    usable = (lum.min(axis=(1, 2)) > 0) & (lum.max(axis=(1, 2)) < 1)
    lum = lum[usable]
    if not len(lum):
        return None
    blocks = lum.reshape(-1, 4, 4, 4, 4).mean(axis=(2, 4))
    quiet = lum[np.argsort(blocks.std(axis=(1, 2)))[:max(1, len(lum)//4)]]
    diff = quiet[:, ::2] - quiet[:, 1::2]
    diagonal = (diff[:, :, ::2] - diff[:, :, 1::2]) / 2
    sigma = np.median(np.sqrt(np.mean(diagonal**2, axis=(1, 2))))
    return {"levels": float(sigma * 255), "patches": len(quiet)}


def boundary(rgb, alpha):
    """Mark low-contrast crossings of the half-coverage contour in preview coordinates.

    Compare adjacent pixels on opposite sides to the typical adjacent change
    in this source. The comparison is descriptive, never a detector cutoff.
    """
    if alpha.shape != rgb.shape[:2]:
        raise ValueError("Mask and source dimensions differ")
    inside = alpha >= 128
    lum = rgb @ np.array([.2126, .7152, .0722], dtype=np.float32)
    samples = []
    for axis in (0, 1):
        change = np.abs(np.diff(lum, axis=axis))
        if change.size:
            samples.append(change[::4, ::4].ravel())
    typical = float(np.median(np.concatenate(samples))) if samples else 0.0
    marked = np.zeros_like(inside)
    counts = total = 0
    for axis in (0, 1):
        crossing = np.diff(inside, axis=axis)
        quiet = crossing & (np.abs(np.diff(lum, axis=axis)) <= typical)
        counts += int(quiet.sum())
        total += int(crossing.sum())
        a = marked if axis == 0 else marked.T
        a[:-1] |= quiet if axis == 0 else quiet.T
        a[1:] |= quiet if axis == 0 else quiet.T
    # Thicken for display only, after counting the original crossings.
    overlay = Image.fromarray(marked.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(3))
    return {"low": counts, "total": total, "typical": 255 * typical}, np.asarray(overlay)
