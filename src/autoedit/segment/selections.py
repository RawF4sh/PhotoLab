"""Source-bound manual masks. Each revision points at immutable unrefined coverage."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import re
import tempfile

import numpy as np
from PIL import Image, ImageFilter, ImageOps

from .. import paths, policies

LIMIT = 12
MAX_EDGE = 1600
EDGES = {"expand": (-12, 12), "smooth": (0, 8), "feather": (0, 40)}


def edge_options(value):
    if not isinstance(value, dict) or set(value) != {*EDGES, "invert"} or type(value["invert"]) is not bool:
        raise ValueError("Invalid mask edge controls")
    for key, (lo, hi) in EDGES.items():
        if type(value[key]) is not int or not lo <= value[key] <= hi:
            raise ValueError(f"Mask {key} must be between {lo} and {hi}")
    return value


def check(value, table=None):
    if not isinstance(value, list) or len(value) > LIMIT:
        raise ValueError(f"Use at most {LIMIT} masks per photo")
    if value and table is None:
        from .. import lessons, teach
        table = teach.sliders(lessons.load(paths.config_path("lessons.toml", packaged_fallback=True)))
    checked, ids = [], set()
    for item in value:
        from .. import teach
        if (not isinstance(item, dict) or set(item) != {"id", "name", "on", "edge", "asset", "ops"}
                or not isinstance(item["id"], str) or not re.fullmatch("[a-z0-9-]{1,64}", item["id"])
                or item["id"] in ids or type(item["on"]) is not bool
                or not isinstance(item["asset"], str) or not re.fullmatch("[0-9a-f]{64}", item["asset"])
                or not isinstance(item["name"], str) or not item["name"].strip()
                or len(item["name"]) > 60 or not item["name"].isprintable() or not isinstance(item["ops"], dict)):
            raise ValueError("Invalid saved mask or duplicate mask ID")
        ids.add(item["id"])
        checked.append({**item, "edge": edge_options(item["edge"]),
                        "ops": teach.check_try({"sliders": item["ops"]}, table)["sliders"]})
    return checked


def source(path):
    stat = os.stat(path)
    stamp = (stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns)
    return hashlib.sha256(os.fsencode(os.path.realpath(path)) + str(stamp).encode()).hexdigest()


def directory(profile, token):
    return Path(paths.profile_dir(profile) or paths.default_profile_dir()) / "selections" / token


def digest(mask):
    return hashlib.sha256(str(mask.size).encode() + mask.tobytes()).hexdigest()


def save(profile, token, mask):
    if mask.mode != "L" or max(mask.size) > MAX_EDGE or not mask.getbbox():
        raise ValueError("Make a selection before saving")
    root = directory(profile, token)
    root.mkdir(parents=True, exist_ok=True)
    asset = digest(mask)
    with tempfile.NamedTemporaryFile(dir=root, delete=False) as tmp:
        try:
            mask.save(tmp, format="PNG")
            tmp.close()
            os.replace(tmp.name, root / (asset + ".png"))
        finally:
            Path(tmp.name).unlink(missing_ok=True)
    return asset


def read(profile, token, asset):
    if not isinstance(asset, str) or not re.fullmatch("[0-9a-f]{64}", asset):
        raise ValueError("Invalid mask identifier")
    try:
        with Image.open(directory(profile, token) / (asset + ".png"), formats=["PNG"]) as im:
            if im.mode == "L" and max(im.size) <= MAX_EDGE and digest(im) == asset:
                return im.copy()
    except OSError:
        pass
    raise ValueError("Mask unavailable or photo replaced. Disable this mask or select again.")


def refined(mask, edge):
    """Radii in source preview pixels. Always start at the original coverage."""
    if amount := edge["expand"]:
        # Separable square dilation/erosion, independent of radius in memory.
        raw = np.asarray(mask)
        for axis in (0, 1):
            r = abs(amount)
            padding = [(0, 0), (0, 0)]
            padding[axis] = (r, r)
            windows = np.lib.stride_tricks.sliding_window_view(
                np.pad(raw, padding, mode="edge"), 2 * r + 1, axis=axis)
            raw = (windows.max if amount > 0 else windows.min)(axis=-1)
        mask = Image.fromarray(raw)
    if radius := edge["smooth"]:
        mask = mask.filter(ImageFilter.GaussianBlur(radius)).point(lambda n: (n - 128) * 4 + 128)
    if radius := edge["feather"]:
        mask = mask.filter(ImageFilter.GaussianBlur(radius))
    return ImageOps.invert(mask) if edge["invert"] else mask


def plan(layers, path, profile, regions, meta, shape):
    token, occupied = source(path), np.zeros(shape, bool)
    planned, notes = [], []
    for item in reversed(layers):
        if not item["on"] or not item["ops"]:
            continue
        img = refined(read(profile, token, item["asset"]), item["edge"])
        alpha = np.array(img.resize(shape[::-1], Image.Resampling.BILINEAR))
        alpha[occupied] = 0
        key, ops = "mask/" + item["id"], dict(item["ops"])
        inside = alpha > 0
        owners = [r.name for r in regions if (inside & r.mask).any()]
        notes.extend(policies.enforce({key: ops}, meta, owners={key: owners}))
        if not ops or not inside.any():
            notes.append(f'Skipped mask "{item["name"]}" after overlap and policy checks.')
            continue
        occupied |= inside
        notes.append(f'Mask "{item["name"]}" ({key}) applies to {inside.mean():.1%} of the source.')
        planned.append((key, alpha, ops))
    return planned, notes


def composite(planned, full_hw, occupied=None):
    """Only materialise one full-size alpha at a time. Newer manual masks win at edges too."""
    if not planned:
        return
    if occupied is None:
        occupied = np.zeros(full_hw, bool)
    for _, mask, ops in planned:
        alpha = np.array(Image.fromarray(mask).resize(full_hw[::-1], Image.Resampling.BILINEAR), dtype=np.float32)
        alpha[occupied] = 0
        occupied |= alpha > 0
        alpha *= 1 / 255
        yield alpha, ops
