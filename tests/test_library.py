"""Local measurement, locks, culling and recovery on synthetic sources only."""
from pathlib import Path
from unittest.mock import patch

import numpy as np
from PIL import Image
import pytest

from autoedit.web import jobs, library, projects, service


def photo(tmp_path):
    src = str(tmp_path / "photo.png")
    Image.new("RGB", (96, 64), (150, 80, 85)).save(src)
    service.approve_root(str(tmp_path))
    return src


def test_locks_override_replanning_including_zero(tmp_path):
    src = photo(tmp_path)
    for exposure in (.5, -.2):
        opts = dict(backend="stub", photo_settings={"exposure": exposure},
                    control_locks={"exposure": 0, "contrast": 3})
        result = service._edit(src, opts, None, str(tmp_path))["result"]
        assert result.global_settings.get("exposure", 0) == 0
        assert result.global_settings["contrast"] == 3
        assert any("Held controls" in n for n in result.notes)
    for bad in ({"other": 1}, {"contrast": True}, {"exposure": 50}):
        with pytest.raises(ValueError):
            service.make_cfg({"control_locks": bad})


def test_culling_versions_and_interruption(tmp_path):
    src = photo(tmp_path)
    root = str(tmp_path)
    original = dict(version=1, files={src: dict(rating=4, color="Orange", pick="Pick",
        versions=[{"name": "First", "values": {"control_locks": {"exposure": 0}}}])})
    projects.save(root, original, root)
    assert projects.load(root, root) == original
    for bad in ({"rating": False}, {"rating": 6}, {"color": "Other"}, {"pick": "Bad"},
                {"versions": [{"name": "x", "values": {"api_key": "forbidden"}}]}):
        with pytest.raises(ValueError):
            projects.save(root, dict(version=1, files={src: bad}), root)
    from os import replace
    def failure(path, destination):
        if str(destination).endswith(".json"):
            raise OSError("interrupted")
        replace(path, destination)
    draft = dict(version=1, photos={src: {"sliders": {"exposure": .5}}})
    with patch.object(projects.os, "replace", side_effect=failure):
        with pytest.raises(OSError):
            projects.save(root, draft, root)
    assert projects.load(root, root) == original
    assert projects.recover(root, root) == draft
    projects.save(root, original, root)
    assert projects.recover(root, root) == draft


def test_local_review_and_preflight(tmp_path):
    src = photo(tmp_path)
    body = dict(dir=str(tmp_path), files=[src])
    info = library.handle("measure", body)["items"][0]
    assert info["warmth"] > 0 and len(info["samples"]) == 192
    assert info["detail"] == 0
    assert library.measure(np.ones((4, 4, 3)))["highlights"] == 1
    out = tmp_path / "AutoEdit Exports"
    assert library.handle("preflight", body)["estimate"] == Path(src).stat().st_size
    assert not out.exists()
    out.mkdir()
    (out / "photo.jpg").touch()
    assert library.handle("preflight", body)["items"][0]["conflict"]
    with pytest.raises(ValueError):
        library.handle("measure", dict(body, files=[str(tmp_path.parent / "stray.jpg")]))


def test_receipts_are_counts_only(tmp_path):
    src = photo(tmp_path)
    folder = str(tmp_path)
    item = jobs.Item(name="photo.png", src=src, status="finished")
    job = jobs.Job(id="receipt", out_dir=folder, opts={"api_key": "never-save"},
                   items=[item], status="done", request={"files": [src]})
    jobs._end_record(job, folder)
    job.id, job.request, job.status = "no-resume", None, "cancelled"
    jobs._end_record(job, folder)
    history = library.handle("history", {"dir": folder}, folder)
    assert {r["status"] for r in history["runs"]} == {"done", "cancelled"}
    assert not (tmp_path / jobs.RECORD).exists()
    assert history["runs"][0]["finished"] == 1
    assert "never-save" not in str(history) and "photo.png" not in str(history)
