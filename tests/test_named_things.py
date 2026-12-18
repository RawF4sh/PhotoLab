"""F72: say only what is true about named things. Stub backend, so no GPU or network."""

import contextlib
import io
import json
import os
import sys
import time
import types
from unittest.mock import patch

import numpy as np
from PIL import Image as PILImage

from autoedit import cli, segment
from autoedit.imageio import Image
from autoedit.segment import sam3
from autoedit.segment.stub import StubSegmenter
from autoedit.web import jobs


def _jpg(p):
    a = np.zeros((48, 64, 3), np.uint8)
    a[:24] = [100, 140, 200]
    a[24:] = [90, 110, 80]
    a = np.clip(a + np.random.default_rng(1).integers(0, 12, a.shape), 0, 255).astype(np.uint8)   # flat fills would band and be marked for review
    PILImage.fromarray(a, "RGB").save(str(p), quality=95)


def _main(argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli.main(argv)
    return code, buf.getvalue()


def _run(tmp_path, *extra):
    d = tmp_path / "in"
    d.mkdir()
    _jpg(d / "a.jpg")
    _jpg(d / "b.jpg")
    out = tmp_path / "out"
    _, text = _main(["run", str(d), str(out), "--backend", "stub", *extra])
    with open(out / "run.json") as fh:
        return json.load(fh), text


def test_stub_finds_no_dress():
    a = np.zeros((48, 64, 3), np.float32)
    a[:24] = [0.4, 0.55, 0.8]
    a[24:] = [0.35, 0.43, 0.3]
    img = Image(rgb=a)
    got = {m.name for m in StubSegmenter().segment(img, ["dress", "suit", "person", "flowers", "sky"])}
    assert not got & {"dress", "suit", "person", "flowers"}
    assert segment.finds(StubSegmenter()) == {"sky", "subject", "skin", "foliage", "water"}

    class Open:
        open_vocabulary = True

    class Wrapped:
        open_vocabulary = False
        inner = StubSegmenter()

    assert segment.finds(Open()) is None
    assert segment.finds(Wrapped()) == StubSegmenter.finds


def test_run_names_an_instruction_found_nowhere(tmp_path):
    m, text = _run(tmp_path, "--edit", "brighten the lake")
    assert m["instructions"] == [{"instruction": "brighten the lake", "target": "lake", "photos": 2,
                                  "applied": 0, "clamped": 0, "blocked": 0, "not_found": 2}]
    assert "lake" in m["not_looked_for"]
    assert 'warning: instruction "brighten the lake": lake was not found in any of the 2 photos' in text
    assert any(line.startswith("note: the stub looks only for") for line in text.splitlines())


def test_a_photo_counts_once_per_instruction_with_workers(tmp_path):
    # two verbs make two adjustments of one target; a place is named as a person reads it
    m, text = _run(tmp_path, "--workers", "2", "--edit", "brighten and warm the lake; brighten the sun")
    rows = {r["target"]: r for r in m["instructions"]}
    assert rows["lake"]["photos"] == 2 and rows["lake"]["not_found"] == 2
    assert rows["place:light"]["photos"] == 2 and rows["place:light"]["not_found"] == 2
    assert "lake was not found in any of the 2 photos" in text
    assert "the light was not found in any of the 2 photos" in text and "place:" not in text


def test_run_without_instructions_keeps_its_manifest(tmp_path):
    m, _ = _run(tmp_path)
    assert "instructions" not in m


def test_folder_job_lists_what_it_did_not_find(tmp_path):
    d = tmp_path / "in"
    d.mkdir()
    _jpg(d / "a.jpg")
    src = str(d / "a.jpg")
    job = jobs.start(str(d), [src], str(tmp_path / "o"), {"backend": "stub", "style": "natural",
                                                          "edit": "brighten the lake, darken the water"})
    t0 = time.time()
    while job.status not in ("done", "cancelled", "error") and time.time() - t0 < 30:
        time.sleep(0.05)
    assert job.status == "done", [i.error for i in job.items]
    snap = jobs.snapshot(job)
    assert [i["not_found"] for i in snap["items"]] == [["lake", "water"]]
    assert snap["not_looked_for"] == ["lake"]       # the stub looks for water and saw none; it knows no lake (F151)
    assert all(i["status"] != "review" for i in snap["items"])


def test_preview_says_which_names_its_finder_looks_for(tmp_path):
    from autoedit.web import service

    _jpg(tmp_path / "a.jpg")
    opts = {"backend": "stub", "photo_edit": "brighten the lake"}
    answer = service.preview(str(tmp_path / "a.jpg"), opts)
    assert answer["finds"] == sorted(segment.finds(StubSegmenter()))
    lake = next(w for w in answer["walkthrough"] if w["target"] == "lake")
    assert lake["mask"]["kind"] == "named" and not lake["mask"]["found"] and "lake" not in answer["finds"]
    with patch.object(StubSegmenter, "open_vocabulary", True):      # as SAM 3: any name is looked for
        assert service.preview(str(tmp_path / "a.jpg"), opts)["finds"] is None


def test_failing_package_is_named(tmp_path):
    pkg = tmp_path / "site-packages" / "brokenpkg"
    pkg.mkdir(parents=True)
    (pkg / "__init__.py").write_text('raise ImportError("boom")\n')
    sys.path.insert(0, str(tmp_path / "site-packages"))
    try:
        try:
            import brokenpkg  # noqa: F401
        except ImportError as exc:
            assert sam3.failing_package(exc) == "brokenpkg"
            assert sam3.describe(exc).startswith("ImportError in brokenpkg: boom")
        else:
            raise AssertionError("the import should fail")
    finally:
        sys.path.remove(str(tmp_path / "site-packages"))
        sys.modules.pop("brokenpkg", None)


def test_models_status_does_not_claim_ready():
    st = {"cached": False, "size_bytes": 0, "revisions": 0, "path": "", "torch": True,
          "transformers": True, "hub": True, "licence_url": "https://example.org/licence",
          "steps": [], "install": {"gb": 0}, "weights_gb": 0}
    with patch("autoedit.models.status", return_value=st), \
         patch("autoedit.segment.resolve_backend", return_value="stub"), \
         patch("autoedit.segment.sam3.import_problem", return_value="ImportError in scipy: boom"):
        _, text = _main(["models", "status"])
    assert "does not load in this Python: ImportError in scipy: boom" in text
    assert "nothing is missing" not in text
    with patch("autoedit.models.status", return_value=st), \
         patch("autoedit.segment.resolve_backend", return_value="stub"), \
         patch("autoedit.segment.sam3.import_problem", return_value=""), \
         patch("autoedit.segment.sam3.transformers_has_sam3", return_value=True):
        _, text = _main(["models", "status"])
    assert "revision has no weights file" in text and "does not load" not in text


def test_doctor_names_the_failing_package():
    # doctor reaches the SAM 3 branch only when torch imports: a stand-in module serves. Only that
    # one key is put back (patch.dict would also drop every module first imported meanwhile).
    old = sys.modules.get("torch")
    sys.modules["torch"] = types.ModuleType("torch")
    try:
        _doctor_lines()
    finally:
        if old is None:
            sys.modules.pop("torch", None)
        else:
            sys.modules["torch"] = old


def _doctor_lines():
    with patch("autoedit.segment.sam3.pick_device", return_value="cpu"), \
         patch("autoedit.segment.resolve_backend", return_value="stub"), \
         patch("autoedit.segment.sam3.importable", return_value=False), \
         patch("autoedit.segment.sam3.import_problem", return_value="ImportError in scipy: boom"):
        with patch("autoedit.segment.sam3.transformers_has_sam3", return_value=True):
            _, text = _main(["doctor"])
        assert "SAM 3 does not load in this Python: ImportError in scipy: boom" in text
        assert "Transformers>=5.12 w/ SAM 3 missing" not in text
        with patch("autoedit.segment.sam3.transformers_has_sam3", return_value=False):
            _, text = _main(["doctor"])
        assert "Transformers>=5.12 w/ SAM 3 missing" in text


def test_doctor_does_not_call_the_apps_own_folders_strange(tmp_path):
    """The app makes projects/ and samples/ in the profile; only a file it never reads is 'ignored'."""
    for name in ("projects", "samples"):
        (tmp_path / name).mkdir()
    (tmp_path / "notes.txt").write_text("x", encoding="utf-8")
    _, text = _main(["doctor", "--profile", str(tmp_path)])
    lines = {line.strip() for line in text.splitlines()}
    assert {"projects", "samples", "notes.txt  (not a config file, ignored)"} <= lines
