"""F73: the /why route returns what a photo's sidecar says, filtered, inside approved folders."""
import json
import os

from autoedit.web import service


def test_why_lines_keep_what_changed():
    assert service.why_lines(["mountain: not detected → skipped", "sky: luma 0.56 → 0.69",
                              "export: EXIF kept (metadata = shareable)"]) == ["sky: luma 0.56 → 0.69"]
    got = service.why_lines([f"n{i}: x" for i in range(20)])
    assert got[:12] == [f"n{i}: x" for i in range(12)]
    assert got[12:] == ["and 8 more in the .autoedit.json file"]


def test_why_route_reads_the_sidecar(tmp_path):
    from test_api_contract import _client
    from PIL import Image
    client = _client()
    if client is None:
        return
    mine = tmp_path / "approved"
    mine.mkdir()
    a = mine / "a.jpg"
    Image.new("RGB", (8, 8), "gray").save(a)
    (mine / "a.autoedit.json").write_text(json.dumps({
        "notes": ["sky: luma 0.56 → 0.69", "mountain: not detected → skipped"],
        "needs_review": True, "review_reason": "sky unsure", "scene": "landscape"}), encoding="utf-8")
    bare = mine / "b.jpg"
    Image.new("RGB", (8, 8), "gray").save(bare)
    other = tmp_path / "other"
    other.mkdir()
    (other / "c.jpg").write_bytes(b"x")
    service._ALLOWED_ROOTS.clear()
    os.environ.pop("AUTOEDIT_ALLOW_ANY_PATH", None)
    service.approve_root(str(mine))
    try:
        got = client.get("/api/v1/why", params={"path": str(a)})
        assert got.status_code == 200
        body = got.json()
        assert body["lines"] == ["sky: luma 0.56 → 0.69"] and body["review"] is True
        assert body["review_reason"] == "sky unsure" and body["scene"] == "landscape"
        assert body["confidence"] is None and body["regions"] == [] and body["missing"] == []
        assert client.get("/api/v1/why", params={"path": str(bare)}).status_code == 404
        assert client.get("/api/v1/why", params={"path": str(other / "c.jpg")}).status_code == 403
        (mine / "b.autoedit.json").write_text("[]", encoding="utf-8")     # JSON, but not a sidecar
        assert client.get("/api/v1/why", params={"path": str(bare)}).status_code == 400
    finally:
        service._ALLOWED_ROOTS.clear()


def _why(tmp_path, doc):
    (tmp_path / "a.autoedit.json").write_text(json.dumps(doc), encoding="utf-8")
    service._ALLOWED_ROOTS.clear()
    os.environ.pop("AUTOEDIT_ALLOW_ANY_PATH", None)
    service.approve_root(str(tmp_path))
    try:
        return service.why(str(tmp_path / "a.jpg"))
    finally:
        service._ALLOWED_ROOTS.clear()


def test_why_returns_confidence_and_regions(tmp_path):
    got = _why(tmp_path, {
        "notes": ["sky: x"], "scene": "landscape", "confidence": 0.82,
        "concepts": [{"name": "sky", "present": True, "coverage": 0.4},
                     {"name": "water", "present": True, "coverage": 0.1},
                     {"name": "skin", "present": False, "coverage": 0.0}],
        "region_stats": [{"name": "sky", "lum": 0.56}],
        "post_region_stats": [{"name": "sky", "lum": 0.69}]})
    assert got["lines"] == ["sky: x"] and got["review"] is False and got["review_reason"] == ""
    assert got["scene"] == "landscape" and got["confidence"] == 0.82 and got["missing"] == ["skin"]
    assert got["regions"] == [{"name": "sky", "coverage": 0.4, "lum": 0.56, "lum_after": 0.69},
                              {"name": "water", "coverage": 0.1, "lum": None, "lum_after": None}]


def test_why_checks_junk_in_the_new_keys(tmp_path):
    got = _why(tmp_path, {
        "confidence": 7,
        "concepts": ["sky", None, {"name": 3, "present": True}, {"name": "x", "present": "yes"},
                     {"name": "n" * 200, "present": True, "coverage": float("nan")},
                     {"name": "big", "present": True, "coverage": 10 ** 400}]
        + [{"name": f"m{i}", "present": False} for i in range(40)],
        "region_stats": {"name": "big"},
        "post_region_stats": [{"name": "big", "lum": True}]})
    assert got["confidence"] is None
    assert got["regions"] == [{"name": "n" * 80, "coverage": None, "lum": None, "lum_after": None},
                              {"name": "big", "coverage": None, "lum": None, "lum_after": None}]
    assert got["missing"] == [f"m{i}" for i in range(32)]
    assert _why(tmp_path, {"confidence": "high", "concepts": 5})["regions"] == []
