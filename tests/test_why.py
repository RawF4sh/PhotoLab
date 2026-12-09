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
        assert client.get("/api/v1/why", params={"path": str(bare)}).status_code == 404
        assert client.get("/api/v1/why", params={"path": str(other / "c.jpg")}).status_code == 403
        (mine / "b.autoedit.json").write_text("[]", encoding="utf-8")     # JSON, but not a sidecar
        assert client.get("/api/v1/why", params={"path": str(bare)}).status_code == 400
    finally:
        service._ALLOWED_ROOTS.clear()
