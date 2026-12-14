"""F81. Composite explicit artwork copies over an opaque, already rendered photo.

The photo pipeline never imports this module. All operations use 8-bit sRGB, with
straight alpha on each raster and a separate layer opacity, as in a PSD.
"""
from __future__ import annotations

from dataclasses import dataclass
from struct import pack
from typing import BinaryIO

import numpy as np
from PIL import Image

BLENDS = {"normal": b"norm", "multiply": b"mul ", "screen": b"scrn",
          "overlay": b"over", "darken": b"dark", "lighten": b"lite",
          "difference": b"diff"}


@dataclass(frozen=True)
class LayerGroup:
    id: int
    name: str
    visible: bool
    parent: LayerGroup | None = None

    @property
    def shown(self):
        return self.visible and (self.parent is None or self.parent.shown)


@dataclass
class Layer:
    name: str
    image: Image.Image
    x: int = 0
    y: int = 0
    opacity: int = 255
    blend: str = "normal"
    visible: bool = True
    group: LayerGroup | None = None
    clip: bool = False


def _blend(mode, dst, src):
    if mode == "normal":
        return src
    if mode == "multiply":
        return dst * src
    if mode == "screen":
        return 1 - (1 - dst) * (1 - src)
    if mode == "overlay":
        return np.where(dst <= .5, 2 * dst * src, 1 - 2 * (1 - dst) * (1 - src))
    if mode == "darken":
        return np.minimum(dst, src)
    if mode == "lighten":
        return np.maximum(dst, src)
    if mode == "difference":
        return np.abs(dst - src)
    raise ValueError("Unsupported blend mode")


def composite(base: Image.Image, layers: list[Layer]) -> Image.Image:
    """Work in short strips, so a full-frame layer needs no frame-sized float arrays."""
    result = base.copy()
    for index, layer in enumerate(layers):
        if not layer.visible or not layer.opacity or (layer.group and not layer.group.shown):
            continue
        x, y, w, h = layer.x, layer.y, *layer.image.size
        for top in range(0, h, 128):
            bottom = min(h, top + 128)
            box = (x, y + top, x + w, y + bottom)
            dst = np.asarray(result.crop(box), np.float32) / 255
            rgba = np.asarray(layer.image.crop((0, top, w, bottom)), np.float32) / 255
            alpha = rgba[:, :, 3:] * (layer.opacity / 255)
            # PSD clipping chains use the nearest unclipped layer's transparency.
            if layer.clip:
                parent = index - 1
                while parent >= 0 and layers[parent].clip:
                    parent -= 1
                if parent < 0:
                    raise ValueError("A clipped layer needs a base.")
                under = layers[parent]
                if not under.visible or (under.group and not under.group.shown):
                    continue
                x0, y0 = x - under.x, y + top - under.y
                backing = under.image.crop((x0, y0, x0 + w, y0 + bottom - top)).getchannel("A")
                alpha *= np.asarray(backing, np.float32)[:, :, None] * (under.opacity / 65025)
            mixed = _blend(layer.blend, dst, rgba[:, :, :3])
            pixels = dst + alpha * (mixed - dst)
            result.paste(Image.fromarray((np.clip(pixels, 0, 1) * 255 + .5).astype('uint8')), box)
    return result


def _block(data):
    return pack(">I", len(data)) + data


def _record(layer: Layer, divider: int) -> bytes:
    im = layer.image
    ids = (0, 1, 2, -1) if im.mode == 'RGBA' else (0, 1, 2)
    x, y = layer.x, layer.y
    rect = pack(">iiiiH", y, x, y + im.height, x + im.width, len(ids))
    channels = b"".join(pack(">hI", band, 2 + im.width * im.height) for band in ids)
    flags = (0 if layer.visible else 2) | (0x18 if divider else 0)
    legacy = layer.name.encode("mac_roman", "replace")[:255]
    pascal = bytes([len(legacy)]) + legacy
    unicode = layer.name.encode("utf-16-be")
    extra = bytes(8) + pascal + bytes(-len(pascal) % 4)
    extra += b"8BIMluni" + _block(pack(">I", len(unicode) // 2) + unicode)
    blend = b"pass" if divider == 1 else BLENDS[layer.blend]
    if divider:
        section = pack(">I", divider) + (b"8BIMpass" if divider == 1 else b"")
        extra += b"8BIMlsct" + _block(section)
    return rect + channels + b"8BIM" + blend + pack(">BBBB", layer.opacity, int(layer.clip), flags, 0) + _block(extra)


def _stack(base, layers):
    """PSD stores the end marker below the members and the folder above them."""
    yield Layer("Background", base), 0
    empty = Image.new("RGBA", (0, 0))
    previous = []
    for layer in layers:
        group = layer.group
        chain = [] if not group else ([group.parent, group] if group.parent else [group])
        common = 0
        for a, b in zip(previous, chain):
            if a != b:
                break
            common += 1
        for folder in reversed(previous[common:]):
            yield Layer(folder.name, empty, visible=folder.visible), 1
        for _ in chain[common:]:
            yield Layer("</Layer group>", empty), 3
        yield layer, 0
        previous = chain
    for folder in reversed(previous):
        yield Layer(folder.name, empty, visible=folder.visible), 1


def _write_plane(out, image, band):
    """Stream a PSD channel in the same row order as one uncompressed plane."""
    for top in range(0, image.height, 128):
        strip = image.crop((0, top, image.width, min(top + 128, image.height)))
        out.write(strip.getchannel(band).tobytes())


def write_psd(out: BinaryIO, base: Image.Image, layers: list[Layer], merged: Image.Image, icc: bytes | None):
    """PSD v1 with independent raw RGB(A) planes and a flattened compatibility image.

    Calculate channel lengths up front. Only short strips are materialized.
    Records and channel data both run from the background to the front.
    """
    stack = list(_stack(base, layers))
    out.write(b"8BPS" + pack(">H6xHIIHH", 1, 3, base.height, base.width, 8, 3))
    out.write(_block(b""))  # Color mode data
    resources = b""
    if icc:
        resources = b"8BIM" + pack(">H2x", 1039) + _block(icc) + bytes(len(icc) % 2)
    out.write(_block(resources))
    records = pack(">h", len(stack)) + b"".join(_record(layer, kind) for layer, kind in stack)
    n = len(records) + sum(len(im.getbands()) * (2 + im.width * im.height)
                           for im in (layer.image for layer, _ in stack))
    out.write(pack(">II", 8 + n + n % 2, n + n % 2))
    out.write(records)
    for layer, divider in stack:
        for band in layer.image.getbands():
            out.write(bytes(2))  # Uncompressed channel
            if not divider:
                _write_plane(out, layer.image, band)
    out.write(bytes(n % 2 + 4))  # Even layer info, empty global mask
    out.write(bytes(2))
    for band in "RGB":
        _write_plane(out, merged, band)
