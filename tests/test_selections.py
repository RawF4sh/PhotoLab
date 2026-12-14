"""F85–90. Isolated selections, edge controls and persistence through real rendering."""
import os
from unittest.mock import patch

import numpy as np
from PIL import Image
import pytest

from autoedit.segment import selections as masks
from autoedit.segment.sam3 import Sam3Segmenter
from autoedit.web import projects, selections, service

EDGE = dict(invert=False, expand=0, smooth=0, feather=0)


def scene(tmp_path):
    src = tmp_path / "twins.png"
    Image.new("RGB", (160, 120), (93, 93, 93)).save(src)
    service.approve_root(str(tmp_path))
    def request(action, **opts):
        return selections.handle(action, dict(file=str(src), backend="stub", **opts), profile=str(tmp_path))
    raw = np.zeros((120, 160), np.uint8)
    raw[20:100, 20:60] = 255
    form = dict(source=request("open")["source"], png=service._png_alpha(raw))
    asset = request("save", **form)["asset"]
    layer = dict(id="a", name="Left", on=True, asset=asset, ops={"exposure": .5}, edge=EDGE)
    return str(src), request, form, layer


def test_individual_masks_leave_union_intact(tmp_path):
    src, request, form, _ = scene(tmp_path)
    seg = Sam3Segmenter.__new__(Sam3Segmenter)
    seg.device = "cpu"
    a = np.zeros((120, 160), bool)
    a[30:100, 10:70] = True
    b = np.roll(a, 55, axis=1)
    with patch.object(seg, "_vision", return_value=(None, None)), patch.object(
            seg, "_run_concept", return_value=[(b, .98), (a, .89), (a, .01)]):
        from autoedit.segment.cache import CachingSegmenter
        cached = CachingSegmenter(seg)
        img = service.load_image(src)
        union, = cached.segment(img, ["person"])
        with patch.object(service, "shared_segmenter", return_value=cached):
            result = request("find", name="person", source=form["source"])
        left, right = result["candidates"]
        assert 0 < left["overlap"] < 1 and left["rim"] > 0 and left["x"] < right["x"]
        assert "match below" in result["rejected"][0]["reason"]
        assert np.array_equal(a | b, union.mask) and union.instance_count == 3
        assert cached.segment(img, ["person"])[0] is union
    assert request("find", name="unicorn", source=form["source"])["candidates"] == []


def test_masks_project_render_and_export(tmp_path):
    src, request, form, layer = scene(tmp_path)
    root = str(tmp_path)
    project = dict(version=1, photos={src: {"mask_layers": [layer]}})
    projects.save(root, project, root)
    assert projects.load(root, root)["photos"][src]["mask_layers"] == [layer]
    opts = dict(backend="stub", mask_layers=[layer])
    def render(layers):
        return service._edit(src, dict(opts, mask_layers=layers), None, root)["out"]
    original = render([])
    assert np.array_equal(original, render([dict(layer, on=False)]))
    assert np.array_equal(original, render([dict(layer, ops={})]))
    edited = render([layer])
    assert np.all(edited[60, 40] > original[60, 40])
    assert np.array_equal(edited[:, 90:], original[:, 90:])
    output = service.run_one(src, root + "/out", opts, profile=root)
    assert os.path.isfile(output["sidecar"])
    with Image.open(output["image_out"]) as image:
        assert image.getpixel((40, 60))[0] > image.getpixel((120, 60))[0]
    assert request("read", asset=layer["asset"], source=form["source"])["alpha"] == form["png"]


def test_refine_and_ownership(tmp_path):
    src, request, form, layer = scene(tmp_path)
    def area(**changes):
        return request("refine", **form, edge=dict(EDGE, **changes))["area"]
    assert area(expand=-3) < area() < area(expand=3)
    assert abs(area(invert=True) + area() - 1) < 1e-5
    edge = dict(EDGE, smooth=2, feather=4)
    bigger = dict(layer, id="b", edge=edge)
    planned, notes = masks.plan([layer, bigger], src, str(tmp_path), [], {}, (120, 160))
    assert notes and planned[0][0] == "mask/b"
    assert service._png_alpha(planned[0][1]) == request("refine", **form, edge=edge)["alpha"]
    copied = dict(layer, id="c", edge=dict(EDGE, invert=True))
    planned, _ = masks.plan([layer, copied], src, str(tmp_path), [], {}, (120, 160))
    (a, _), (b, _) = masks.composite(planned, (281, 401))
    assert not ((a > 0) & (b > 0)).any()
    assert a[150, 300] == b[150, 100] == 1


def test_manual_selection_claims_pixels_before_named_region(tmp_path):
    """An overlapping named adjustment cannot re-edit a fully selected pixel."""
    src, _, _, layer = scene(tmp_path)
    from autoedit.edit import ops
    from types import SimpleNamespace
    stages = {}
    steps = SimpleNamespace(stage=lambda name, pixels: stages.update({name: pixels.copy()}),
                            step=lambda *args: None)
    opts = dict(backend="stub", mask_layers=[layer], selected_regions=["subject"],
                region_settings={"subject": {"exposure": -.4}})
    run = service._edit(src, opts, None, str(tmp_path), steps=steps)
    assert run["union"]["subject"][60, 54]
    expected = ops.apply_ops(run["work"].rgb, layer["ops"])
    assert np.allclose(stages["after_regions"][60, 54], expected[60, 54])
    assert np.all(stages["after_regions"][60, 80] < run["work"].rgb[60, 80])


def test_masks_reject_bad_assets_and_stale_identity(tmp_path):
    src, request, form, layer = scene(tmp_path)
    for bad in ([layer, layer], [dict(layer, edge=dict(EDGE, feather=-1))],
                [dict(layer, ops={"exposure": 10})], [dict(layer, asset="../other")]):
        with pytest.raises(ValueError):
            service.make_cfg({"mask_layers": bad})
    with pytest.raises(ValueError):
        request("save", source=form["source"], png=service._png_alpha(np.zeros((3, 4), np.uint8)))
    with pytest.raises(ValueError):
        request("read", asset="../other", source=form["source"])
    Image.new("RGB", (160, 120), "red").save(src)
    with pytest.raises(ValueError):
        request("save", **form)
    with pytest.raises(ValueError):
        request("read", source=request("open")["source"], asset=layer["asset"])


def test_an_inactive_selection_or_lock_is_not_a_personal_edit(tmp_path):
    from autoedit.web.tools_jobs import _hand_edited
    _, _, _, layer = scene(tmp_path)
    table, _ = service.editor_sliders()
    for item in (dict(layer, on=False), dict(layer, ops={}), dict(layer, ops={"exposure": 0})):
        assert not _hand_edited({"mask_layers": [item]}, table)
    # Holding an automatically chosen value alone does not establish a personal adjustment.
    assert not _hand_edited({"control_locks": {"contrast": 4}}, table)
    assert _hand_edited({"mask_layers": [layer]}, table)


def test_edge_check_only_adds_inspection_data(tmp_path):
    _, request, form, _ = scene(tmp_path)
    plain = request("refine", **form, edge=EDGE)
    checked = request("refine", **form, edge=EDGE, inspect=True)
    assert "boundary" not in plain and "low" not in plain
    assert all(checked[k] == value for k, value in plain.items())
    assert checked["boundary"]["low"] == checked["boundary"]["total"] == 240
    assert selections._decode(checked["low"], (160, 120)).getpixel((20, 50)) == 255
