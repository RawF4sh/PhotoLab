"""Measurements for the inspector.

A measure of the source picture may be fed back into the edit: `noise_sample` lives in `stats.py`
and gives the edit its `noise_levels` (F140). A read-out of the edited preview never may: it would
make the edit chase its own result."""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageFilter

from ..stats import noise_sample  # noqa: F401  (the inspector's estimate, shared with the edit)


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
