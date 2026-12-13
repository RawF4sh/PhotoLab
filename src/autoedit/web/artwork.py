"""Local artwork documents and copy-only output. Photo backgrounds use a separate local renderer."""
from __future__ import annotations

import base64
import hashlib
import io
import json
import os
from pathlib import Path
import re
import tempfile

from PIL import Image, ImageOps

from .. import artwork, imageio, paths
from . import projects, service

MAX_LAYERS = 24
MAX_PIXELS = 50_000_000
MAX_DOCUMENT = 64 * 1024**2
MAX_REQUEST = 96 * 1024**2


def _require(ok, message="Invalid artwork document"):
    if not ok:
        raise ValueError(message)


def _number(value, lo, hi):
    _require(type(value) in (int, float) and lo <= value <= hi)


def _string(value, limit):
    _require(isinstance(value, str) and len(value) <= limit and '\0' not in value)
    value.encode("utf-8")  # Reject isolated UTF-16 surrogates.


def _image(data, raster, budget):
    _require(isinstance(data, str))
    prefix, _, encoded = data.partition(",")
    allowed = {"data:image/png;base64": "PNG"}
    if not raster:
        allowed["data:image/jpeg;base64"] = "JPEG"
    _require(prefix in allowed, "Choose a PNG or JPEG image.")
    raw = base64.b64decode(encoded, validate=True)
    with Image.open(io.BytesIO(raw), formats=[allowed[prefix]]) as im:
        _require(max(im.size) <= 16384 and im.width * im.height <= min(budget, MAX_PIXELS),
                 "Artwork layers are too large. Reduce the image size or the number of layers.")
        if raster:
            return im.convert("RGBA")
        im.verify()
        return im.width * im.height


def _common(layer):
    _require(isinstance(layer, dict))
    _string(layer.get("name"), 100)
    _number(layer.get("opacity"), 0, 100)
    _require(type(layer.get("visible")) is bool)
    _require(isinstance(layer.get("blend"), str) and layer["blend"] in artwork.BLENDS)


def _folder(raw, nested=False):
    _require(isinstance(raw, dict))
    values = raw.copy()
    parent = None
    if not nested and "parent" in values:
        parent = _folder(values.pop("parent"), nested=True)
    _require(set(values) == {"id", "name", "visible"})
    _string(values["name"], 100)
    _require(values["name"].strip() and type(values["visible"]) is bool)
    _require(type(values["id"]) is int and 0 < values["id"] < 2**31)
    return artwork.LayerGroup(**values, parent=parent)


def _members(layers):
    """Validate contiguous folder paths, including one level of nested folders."""
    seen, previous = set(), []
    for item in layers:
        _common(item)
        layer = item.copy()
        group = _folder(layer.pop("group")) if "group" in layer else None
        chain = [] if not group else ([group.parent, group] if group.parent else [group])
        for i, folder in enumerate(chain):
            if previous[:i + 1] != chain[:i + 1]:
                _require(folder.id not in seen, "Keep each group together in the layer stack.")
                seen.add(folder.id)
        yield layer, group
        previous = chain


def _strokes(items, remaining):
    _require(isinstance(items, list) and len(items) <= 2000)
    for stroke in items:
        _require(isinstance(stroke, dict) and set(stroke) - {"dynamics"} == {"points", "size", "color", "erase"})
        _color(stroke["color"])
        _number(stroke["size"], 1, 4096)
        _require(type(stroke["erase"]) is bool)
        coords = stroke["points"]
        _require(isinstance(coords, list) and 0 < len(coords) <= remaining)
        remaining -= len(coords)
        if "dynamics" in stroke:
            d = stroke["dynamics"]
            _require(isinstance(d, dict) and set(d) == {"flow", "opacity", "hardness", "spacing", "pressure"})
            for key in ("flow", "opacity", "hardness", "spacing"):
                _number(d[key], 0 if key == "hardness" else 1, 100)
            _require(isinstance(d["pressure"], list) and len(d["pressure"]) == len(coords))
            for pressure in d["pressure"]:
                _number(pressure, 0, 1)
        for point in coords:
            _require(isinstance(point, list) and len(point) == 2)
            for value in point:
                _number(value, -1_000_000, 1_000_000)
    return remaining


def _document(layers):
    _require(isinstance(layers, list) and len(layers) <= MAX_LAYERS)
    pixels = 2 * MAX_PIXELS
    points = 100_000
    common = {"name", "kind", "opacity", "visible", "blend", "x", "y", "angle", "scale"}
    for layer, _ in _members(layers):
        for key in ("x", "y"):
            _number(layer.get(key), -100000, 100000)
        _number(layer.get("scale"), .05, 5)
        _number(layer.get("angle"), -180, 180)
        for key in ("scaleX", "scaleY"):
            _number(layer.pop(key, 1), .05, 5)
        for key in ("flipX", "flipY", "maskOff", "clip", "locked"):
            _require(type(layer.pop(key, False)) is bool)
        if "label" in layer:
            _color(layer.pop("label"))
        if "link" in layer:
            _string(layer.pop("link"), 48)
        if "mask" in layer:
            points = _strokes(layer.pop("mask"), points)
        if "effects" in layer:
            fx = layer.pop("effects")
            _require(isinstance(fx, dict) and not set(fx) - {"shadow", "outline", "inner", "overlay"})
            for effect in fx.values():
                _require(isinstance(effect, dict) and set(effect) == {"color", "size", "opacity", "on"})
                _color(effect["color"])
                _require(type(effect["on"]) is bool)
                _number(effect["size"], 1, 256)
                _number(effect["opacity"], 0, 100)
        if layer.get("kind") == "text":
            _number(layer.pop("leading", 1.15), .5, 5)
            _number(layer.pop("tracking", 0), -100, 500)
            _require(set(layer) == common | {"text", "font", "color", "size", "bold", "align"})
            _string(layer["text"], 1000)
            _require(layer["font"] in ("sans", "mono") and layer["align"] in ("left", "center", "right"))
            _require(type(layer["bold"]) is bool)
            _number(layer["size"], 1, 4096)
            _color(layer["color"])
        elif layer.get("kind") == "shape":
            _require(set(layer) == common | {"shape", "width", "height", "color", "weight"})
            _require(layer["shape"] in ("rectangle", "ellipse", "line"))
            for key in ("width", "height"):
                _number(layer[key], 1, 16384)
            _number(layer["weight"], 1, 4096)
            _color(layer["color"])
        elif layer.get("kind") == "image":
            _require(set(layer) == common | {"src", "width"})
            _number(layer["width"], 1, 16384)
            pixels -= _image(layer["src"], False, pixels)
        else:
            _require(layer.get("kind") == "paint" and set(layer) == common | {"strokes"})
            points = _strokes(layer["strokes"], points)
    return layers


def _color(value):
    _require(isinstance(value, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", value))


def _rasters(layers, size):
    _require(isinstance(layers, list) and 0 < len(layers) <= MAX_LAYERS)
    budget = 2 * MAX_PIXELS
    result = []
    for layer, group in _members(layers):
        clip = layer.pop("clip", False)
        _require(type(clip) is bool and (not clip or result), "Clipping requires a layer underneath.")
        _require(set(layer) == {"name", "x", "y", "png", "opacity", "blend", "visible"})
        x, y = layer["x"], layer["y"]
        im = _image(layer["png"], True, budget)
        budget -= im.width * im.height
        _require(type(x) is int and type(y) is int and 0 <= x <= size[0] - im.width
                 and 0 <= y <= size[1] - im.height, "Layer falls outside the export.")
        result.append(artwork.Layer(layer["name"], im, x, y, int(layer["opacity"] * 255 / 100 + .5),
                                    layer["blend"], layer["visible"], group, clip))
    return result


def _base(path):
    _require(isinstance(path, str) and path, "Choose a current export.")
    service.ensure_allowed(path)
    source = Path(path).resolve(strict=True)
    service.ensure_allowed(str(source))
    _require("AutoEdit Exports" in source.parts[:-1] and source.is_file()
             and source.suffix.lower() in {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".webp"},
             "Choose a JPEG, PNG, WebP or TIFF in AutoEdit Exports.")
    return source


def _draft(source, digest, profile):
    key = hashlib.sha256(os.fsencode(os.path.normcase(source)) + b"\0" + digest.encode()).hexdigest()
    return Path(profile or paths.profile_dir() or paths.default_profile_dir()) / "artwork" / (key + ".json")


def _read(file):
    if not file.exists():
        return [], ""
    with file.open("rb") as stream:
        data = stream.read(MAX_DOCUMENT + 1)
    _require(len(data) <= MAX_DOCUMENT, "Saved artwork exceeds 64 MB.")
    doc = json.loads(data)
    _require(isinstance(doc, dict) and doc.get("version") == 1)
    return _document(doc.get("layers")), hashlib.sha256(data).hexdigest()


def _save(file, source, profile, payload):
    layers = _document(payload.get("layers"))
    data = json.dumps({"version": 1, "layers": layers}, allow_nan=False, separators=(",", ":")).encode()
    _require(len(data) <= MAX_DOCUMENT, "Reduce placed images to keep the document under 64 MB.")
    with projects.transaction(str(source.parent), profile):
        _, revision = _read(file)
        _require(payload.get("revision") == revision,
                 "This artwork was saved in another window. Export a copy before reopening.")
        file.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=file.parent) as tmp:
            draft = Path(tmp) / "draft.json"
            draft.write_bytes(data)
            draft.replace(file)
    return {"revision": hashlib.sha256(data).hexdigest()}


def _export(source, base, payload):
    fmt = payload.get("format")
    _require(fmt in ("png", "psd"), "Choose PNG or PSD.")
    layers = _rasters(payload.get("layers"), base.size)
    merged = artwork.composite(base, layers)
    folder = source.parent / "Artwork"
    service.ensure_allowed(str(folder))
    _require(not folder.is_symlink() and folder.resolve().parent == source.parent,
             "Choose an export without a linked Artwork folder.")
    folder.mkdir(exist_ok=True)
    icc = imageio.srgb_profile()
    with tempfile.NamedTemporaryFile(dir=folder, prefix=source.stem[:48] + "-", suffix="." + fmt,
                                     delete=False) as out:
        try:
            if fmt == "png":
                merged.save(out, format="PNG", icc_profile=icc)
            else:
                artwork.write_psd(out, base, layers, merged, icc)
            out.flush()
        except Exception:
            out.close()
            Path(out.name).unlink(missing_ok=True)
            raise
    return {"path": out.name, "width": merged.width, "height": merged.height}


def handle(action, payload, profile=None, configs_dir=None):
    if "photo" in payload:
        from . import backgrounds
        return backgrounds.handle(action, payload, profile, configs_dir)
    source = _base(payload.get("path"))
    with source.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
        file = _draft(source, digest, profile)
        if action != "open":
            _require(digest == payload.get("digest"), "The base export changed. Reopen Artwork before saving.")
        if action == "save":
            return _save(file, source, profile, payload)
        _require(action in ("open", "export"))
        stream.seek(0)
        if action == "export":
            return _export(source, describe(stream, full=True), payload)
        info = describe(stream)
    layers, revision = _read(file)
    return dict(info, digest=digest, revision=revision, layers=layers)


def describe(source, full=False):
    with Image.open(source, formats=["JPEG", "PNG", "WEBP", "TIFF"]) as im:
        _require(max(im.size) <= 16384 and im.width * im.height <= MAX_PIXELS,
                 "Choose an export up to 50 megapixels and 16,384 pixels per side.")
        oriented = ImageOps.exif_transpose(im)
        size = oriented.size
        if not full:
            oriented.thumbnail((2048, 2048), Image.Resampling.LANCZOS)
        rgb = imageio._to_srgb(oriented).convert("RGB")
    if full:
        return rgb
    buf = io.BytesIO()
    rgb.save(buf, format="JPEG", quality=94)
    return {"width": size[0], "height": size[1],
            "preview": "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")}
