"""F81. Exercise the file formats, blending, cache identity and workspace guard."""
import base64
import io
import os
from pathlib import Path
from unittest.mock import patch

import pytest
from PIL import Image

from autoedit.artwork import Layer, composite
from autoedit.web import artwork, service


def _scene(tmp_path):
    folder = tmp_path / "AutoEdit Exports"
    folder.mkdir()
    base = folder / "view.png"
    Image.new("RGB", (7, 5), (10, 20, 40)).save(base)
    profile = tmp_path / "profile"
    profile.mkdir()
    service.approve_root(str(folder))
    return base, str(profile)


def _tile(color=(250, 160, 80, 255)):
    data = io.BytesIO()
    Image.new("RGBA", (3, 2), color).save(data, "PNG")
    return "data:image/png;base64," + base64.b64encode(data.getvalue()).decode()


def _raster(**changes):
    return dict({"name": "Title", "visible": True, "opacity": 100, "blend": "normal",
                 "x": 2, "y": 1, "png": _tile()}, **changes)


def test_artwork_blends_alpha_and_offset():
    base = Image.new("RGB", (6, 4), (64, 128, 192))
    front = Image.new("RGBA", (2, 2), (192, 64, 128, 255))
    for effect, expected in {"normal": (192, 64, 128), "multiply": (48, 32, 96),
                             "screen": (208, 160, 224), "darken": (64, 64, 128),
                             "lighten": (192, 128, 192), "difference": (128, 64, 64),
                             "overlay": (96, 65, 192)}.items():
        rendered = composite(base, [Layer("Layer", front, 1, 2, blend=effect)])
        assert rendered.getpixel((1, 2)) == expected, effect
        assert rendered.getpixel((0, 0)) == base.getpixel((0, 0))
    front.putalpha(128)
    stack = [Layer("A", front, opacity=128), Layer("B", front, visible=False)]
    assert composite(base, stack).getpixel((0, 0)) == (96, 112, 176)
    assert base.getpixel((0, 0)) == (64, 128, 192)


def test_artwork_psd_and_png_are_distinct_copies(tmp_path):
    path, profile = _scene(tmp_path)
    before = path.read_bytes()
    payload = {"path": str(path)}
    info = artwork.handle("open", payload, profile)
    assert info["width"] == 7 and info["height"] == 5 and not info["layers"]
    payload.update(digest=info["digest"], layers=[_raster(), _raster(name="Tint", blend="screen",
                   opacity=45, visible=False, png=_tile((30, 60, 90, 155)))])
    psd, png, duplicate = [Path(artwork.handle("export", dict(payload, format=fmt), profile)["path"])
                           for fmt in ("psd", "png", "png")]
    assert png != duplicate and png.read_bytes() == duplicate.read_bytes()
    assert png.parent == path.parent / "Artwork" and before == path.read_bytes()
    with Image.open(psd) as doc, Image.open(png) as flat:
        assert doc.format == "PSD" and doc.size == (7, 5)
        assert [layer[0] for layer in doc.layers] == ["Background", "Title", "Tint"]
        assert doc.layers[1][1:3] == ("RGBA", (2, 1, 5, 3))
        assert doc.tobytes() == flat.tobytes()
        assert flat.getpixel((3, 2)) == (250, 160, 80)
        assert flat.getpixel((0, 2)) == (10, 20, 40)
    assert b"8BIMscrn\x73\x00\x02\x00" in psd.read_bytes()


def test_artwork_drafts_require_matching_export_and_revision(tmp_path):
    path, profile = _scene(tmp_path)
    payload = {"path": str(path)}
    def run(action):
        return artwork.handle(action, payload, profile)
    info = run("open")
    common = dict(x=0, y=3, name="Ink", blend="overlay", opacity=50, angle=33, scale=1, visible=True)
    layers = [dict(common, kind="image", width=4, src=_tile()),
              dict(common, kind="text", text="Snow 雪", color="#ffffff", size=20, bold=True,
                   font="sans", align="center"),
              dict(common, kind="paint", strokes=[dict(size=4, color="#ff0044", erase=False, points=[[0, 4]])])]
    payload.update(digest=info["digest"], revision="", layers=layers)
    saved = run("save")
    assert saved["revision"] and run("open")["layers"] == layers
    with pytest.raises(ValueError):
        run("save")
    payload["revision"] = saved["revision"]
    payload["layers"] = []
    run("save")
    assert run("open")["layers"] == []
    Image.new("RGB", (7, 5), "red").save(path)
    assert not run("open")["revision"]
    with pytest.raises(ValueError):
        run("save")
    payload.update(format="psd", layers=[_raster()])
    with pytest.raises(ValueError):
        run("export")
    assert not (path.parent / "Artwork").exists()


def test_artwork_rejects_escape_and_malformed_layers(tmp_path):
    path, profile = _scene(tmp_path)
    payload = {"path": str(path)}
    payload["digest"] = artwork.handle("open", payload, profile)["digest"]
    with patch.object(service, "_ALLOWED_ROOTS", set()), patch.dict(os.environ, {"AUTOEDIT_ALLOW_ANY_PATH": ""}):
        for action in ("open", "save", "export"):
            with pytest.raises(PermissionError):
                artwork.handle(action, payload, profile)
    for change in ({"x": -1}, {"y": 4}, {"png": "file:///x"}, {"blend": "unknown"}, {"opacity": 200},
                   {"visible": "false"}, {"png": "data:image/png;base64,!"}, {"name": "a" * 120}):
        with pytest.raises(ValueError):
            artwork.handle("export", dict(payload, layers=[_raster(**change)], format="png"), profile)
    bad = dict(kind="image", x=1, y=0, name="A", visible=True, opacity=90, scale=1, angle=0,
               blend="normal", width=20, src="https://example.invalid/image")
    with pytest.raises(ValueError):
        artwork.handle("save", dict(payload, layers=[bad], revision=""), profile)
    with pytest.raises(ValueError):
        artwork.handle("export", dict(payload, layers=[_raster()], format="../view.png"), profile)
    assert not (path.parent / "Artwork").exists()


def test_artwork_guard_and_local_routes(tmp_path):
    try:
        from fastapi.testclient import TestClient
    except ImportError:
        return
    from autoedit.web.app import create_app
    path, profile = _scene(tmp_path)
    client = TestClient(create_app(profile=profile), base_url="http://localhost:6100")
    url = "/api/v1/artwork/open"
    body = {"path": str(path)}
    assert client.post(url, json=body, headers={"Origin": "https://example.invalid"}).status_code == 403
    assert client.post(url, json=body, headers={"Content-length": "200000000"}).status_code == 413
    assert client.post(url, json=body).json()["width"] == 7


def test_groups_round_trip_and_hidden_folder_keeps_child_switches(tmp_path):
    path, profile = _scene(tmp_path)
    info = artwork.handle("open", {"path": str(path)}, profile)
    group = dict(id=4, name="Titles 雪", visible=False)
    item = dict(name="Ink", kind="paint", visible=True, opacity=50, blend="screen",
                x=2, y=1, angle=0, scale=1, strokes=[], group=group)
    layers = [item, dict(item, name="Other", visible=False)]
    payload = dict(path=str(path), digest=info["digest"], layers=layers, revision="")
    artwork.handle("save", payload, profile)
    assert artwork.handle("open", {"path": str(path)}, profile)["layers"] == layers
    payload["layers"] = [_raster(group=group), _raster(group=group, visible=False, name="Other")]
    psd = Path(artwork.handle("export", dict(payload, format="psd"), profile)["path"])
    with Image.open(psd) as doc, Image.open(path) as original:
        assert doc.tobytes() == original.tobytes()
        assert [r[0] for r in doc.layers][:4] == ["Background", "</Layer group>", "Title", "Other"]
        assert len(doc.layers) == 5
    data = psd.read_bytes()
    assert data.count(b"8BIMlsct") == 2
    assert data.index(b"8BIMlsct\x00\x00\x00\x04\x00\x00\x00\x03") < data.index(b"Title")
    assert b"8BIMlsct\x00\x00\x00\x0c\x00\x00\x00\x01" + b"8BIMpass" in data
    assert group["name"].encode("utf-16-be") in data
    group["visible"] = True
    png = artwork.handle("export", dict(payload, format="png"), profile)
    with Image.open(png["path"]) as flat:
        assert flat.getpixel((2, 1)) == (250, 160, 80)


def test_groups_cannot_split_or_conflict():
    group = dict(id=4, name="Titles", visible=True)
    left = _raster(group=group)
    for invalid in [None, {}, dict(group, visible=1), dict(group, id=True), dict(group, id=0),
                    dict(group, name=""), dict(group, parent=2), dict(group, name="Other")]:
        with pytest.raises(ValueError):
            artwork._rasters([left, _raster(group=invalid)], (7, 5))
    with pytest.raises(ValueError):
        artwork._rasters([left, _raster(), left], (7, 5))
    # Two different groups can have the same name. Their identity is independent.
    assert len(artwork._rasters([left, _raster(group=dict(group, id=5))], (7, 5))) == 2


def test_photo_background_confirm_restore_and_copy(tmp_path):
    path = tmp_path / "source.png"
    profile = str(tmp_path / "profile")
    Path(profile).mkdir(exist_ok=True)
    service.approve_root(str(tmp_path))
    Image.new("RGB", (160, 120), "gray").save(path)
    before = path.read_bytes()

    def call(action, **kw):
        return artwork.handle(action, dict(photo=str(path), **kw), profile)
    opts = {"backend": "stub", "allow_cloud": True, "decider": "llm"}
    with patch.object(service, "_edit", wraps=service._edit) as edit:
        first = call("background", options=opts)
        assert edit.call_args.args[1]["decider"] == "rules"
        assert edit.call_args.args[1]["allow_cloud"] is False
    assert not first["current"] and not first["history"]
    a = first["digest"]
    opened = call("accept", current="", digest=a)
    layer = {"name": "Sketch", "visible": True, "opacity": 100, "blend": "normal",
             "x": 0, "y": 0, "scale": 1, "angle": 0, "kind": "paint", "strokes": []}
    call("save", digest=a, revision=opened["revision"], layers=[layer])
    second = call("background", options={**opts, "photo_settings": {"exposure": .6}})
    b = second["digest"]
    assert second["previous"] == first["proposed"] and b != a
    # Generating or dismissing the comparison does not move the active background.
    assert call("accept", digest=a, current=a)["layers"] == [layer]
    with pytest.raises(ValueError):
        call("accept", digest=b, current="")
    changed = call("accept", digest=b, current=a)
    assert changed["layers"] == [layer]
    call("save", digest=b, revision=changed["revision"], layers=[])
    with pytest.raises(ValueError):
        call("save", digest=a, revision=opened["revision"], layers=[])
    assert call("inspect", digest=a) == first["proposed"]
    assert call("accept", digest=a, current=b)["layers"] == [layer]
    out = call("export", digest=a, format="png", layers=[_raster()])
    assert Path(out["path"]).is_file() and path.read_bytes() == before
    with pytest.raises(ValueError):
        call("accept", digest="../other", current=a)


def test_clip_pixels_and_psd_metadata(tmp_path):
    base = Image.new("RGB", (8, 4), "black")
    bottom = Layer("Disc", Image.new("RGBA", (3, 3), "white"), x=2)
    top = Layer("Color", Image.new("RGBA", (8, 4), "red"), clip=True)
    result = composite(base, [bottom, top])
    assert result.getpixel((2, 0)) == (255, 0, 0)
    assert result.getpixel((0, 0)) == (0, 0, 0)
    path, profile = _scene(tmp_path)
    doc = artwork.handle("open", {"path": str(path)}, profile)
    out = artwork.handle("export", {"path": str(path), "digest": doc["digest"], "format": "psd",
                                    "layers": [_raster(), _raster(clip=True)]}, profile)
    assert b"8BIMnorm\xff\x01" in Path(out["path"]).read_bytes()


def test_artwork_controls_round_trip_and_reject_bad_values(tmp_path):
    path, profile = _scene(tmp_path)
    doc = artwork.handle("open", {"path": str(path)}, profile)
    stroke = dict(points=[[0, 1]], size=5, color="#ffffff", erase=True, dynamics=dict(
        flow=80, spacing=12, pressure=[.42], opacity=75, hardness=60))
    layer = dict(kind="shape", name="Disc", x=0, y=0, scale=1, angle=0, opacity=100, visible=True,
                 blend="normal", shape="ellipse", width=30, height=25, weight=2, color="#002233",
                 mask=[stroke], flipX=True, scaleY=.8, label="#448866", locked=True, link="pair",
                 effects={"shadow": dict(on=True, size=4, opacity=50, color="#111111")})
    body = {"path": str(path), "digest": doc["digest"], "revision": "", "layers": [layer]}
    artwork.handle("save", body, profile)
    assert artwork.handle("open", {"path": str(path)}, profile)["layers"] == [layer]
    for bad in (dict(layer, mask=[dict(stroke, dynamics={})]), dict(layer, scaleX=0),
                dict(layer, effects={"unknown": {}}), dict(layer, locked=1)):
        with pytest.raises(ValueError):
            artwork._document([bad])


def test_nested_group_visibility_and_psd_round_trip(tmp_path):
    path, profile = _scene(tmp_path)
    doc = artwork.handle("open", {"path": str(path)}, profile)
    outer = dict(id=8, visible=False, name="Outer")
    group = dict(id=4, visible=True, name="Inner", parent=outer)
    payload = {"path": str(path), "digest": doc["digest"], "layers": [_raster(group=group)]}
    out = artwork.handle("export", dict(payload, format="psd"), profile)
    with Image.open(out["path"]) as psd:
        assert [l[0] for l in psd.layers][-2:] == ["Inner", "Outer"]
        assert psd.convert("RGB").getpixel((2, 1)) == (10, 20, 40)
    with pytest.raises(ValueError):
        artwork._rasters([_raster(group=dict(group, parent=dict(outer, id=4)))], (7, 5))


def test_clipping_crosses_strip_edges_without_a_seam():
    import numpy as np
    base = Image.new("RGB", (27, 411), "black")
    matte = Image.new("RGBA", (19, 350), (0, 0, 0, 0))
    ramp = np.arange(350, dtype=np.int32) % 256
    matte.putalpha(Image.fromarray(np.repeat(ramp[:, None], 19, axis=1).astype(np.uint8)))
    layers = [Layer("Mask", matte, 3, 10), Layer("Clipped", Image.new("RGBA", (22, 399), "white"),
                                                 2, 4, clip=True)]
    result = np.asarray(composite(base, layers))
    expected = np.zeros_like(result)
    expected[10:360, 3:22] = ramp[:, None, None]
    assert np.array_equal(result, expected)
