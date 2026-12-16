"""Check the package smoke test without mounting images, installing or launching anything."""
import hashlib
import json
import os
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "installer"))
try:
    import check_package
finally:
    sys.path.pop(0)


def test_the_checksum_is_bound_to_exactly_one_product(tmp_path):
    package = tmp_path / "AutoEdit-check.AppImage"
    checksum = tmp_path / (package.name + ".sha256")
    package.write_bytes(b"test")
    digest = hashlib.sha256(package.read_bytes()).hexdigest()
    checksum.write_bytes(f"{digest}  other.AppImage\n".encode())
    with pytest.raises(ValueError, match="mismatch"):
        check_package.verified_package(tmp_path, "linux")
    checksum.write_bytes(f"{digest}  {package.name}\n".encode())
    assert check_package.verified_package(tmp_path, "linux") == package.resolve()
    package.write_bytes(b"edited")
    with pytest.raises(ValueError, match="mismatch"):
        check_package.verified_package(tmp_path, "linux")
    (tmp_path / "AutoEdit-stale.AppImage").touch()
    with pytest.raises(ValueError, match="found 2"):
        check_package.verified_package(tmp_path, "linux")


def test_the_windows_test_only_installs_on_hosted_runners_and_uninstalls_on_failure(tmp_path):
    setup = tmp_path / "AutoEdit-check-setup.exe"
    with patch.object(check_package.subprocess, "run") as run:
        with patch.dict(os.environ, GITHUB_ACTIONS="true", RUNNER_ENVIRONMENT="self-hosted"):
            with pytest.raises(RuntimeError, match="hosted"), check_package.unpack(setup, tmp_path, "win32"):
                pass
        run.assert_not_called()
        with patch.dict(os.environ, GITHUB_ACTIONS="true", RUNNER_ENVIRONMENT="github-hosted"):
            with pytest.raises(ValueError, match="window"), check_package.unpack(setup, tmp_path, "win32") as app:
                assert app.name == "AutoEdit.exe" and app.parent.parent == tmp_path
                raise ValueError("window failed")
        install, uninstall = [call.args[0] for call in run.call_args_list]
        assert install[0] == setup and f"/DIR={app.parent}" in install
        assert uninstall[0] == app.parent / "unins000.exe"


def test_mac_detaches_before_open_and_when_copy_fails(tmp_path):
    dmg = tmp_path / "AutoEdit-check.dmg"
    dmg.write_bytes(b"test image")
    with patch.object(check_package.subprocess, "run") as run:
        with check_package.unpack(dmg, tmp_path, "darwin") as app:
            assert app == tmp_path / "AutoEdit.app/Contents/MacOS/AutoEdit"
            attach = run.call_args_list[0].args[0]
            assert "-readonly" in attach and attach[-1] != dmg
            assert attach[-1].read_bytes() == dmg.read_bytes()
            assert run.call_args.args[0] == ["hdiutil", "detach", tmp_path / "disk"]
        run.side_effect = [None, OSError("copy"), None]
        with pytest.raises(OSError, match="copy"), check_package.unpack(dmg, tmp_path, "darwin"):
            pass
        assert run.call_args.args[0] == ["hdiutil", "detach", tmp_path / "disk"]


def test_appimage_runs_the_wrapper_and_requires_matching_sidecars(tmp_path):
    disk = tmp_path / "AutoEdit-check.AppImage"
    smoke, out = tmp_path / "smoke", tmp_path / "out"
    smoke.mkdir()
    out.mkdir()
    (smoke / "one.jpg").write_bytes(b"source")
    (out / "one.jpg").write_bytes(b"render")
    (out / "run.json").write_text(json.dumps({"processed": 1, "failed": 0, "backend": "stub", "workers": 2}))
    sidecar = out / "one.autoedit.json"
    with patch.object(check_package.subprocess, "run") as run, check_package.unpack(disk, tmp_path, "linux") as app:
        sidecar.write_text(json.dumps({"audit": {"source_sha256": "different"}}))
        with pytest.raises(ValueError, match="wrong source"):
            check_package.exercise(app, tmp_path, smoke)
        sidecar.write_text(json.dumps({"audit": {"source_sha256": hashlib.sha256(b"source").hexdigest()}}))
        check_package.exercise(app, tmp_path, smoke)
        window, batch = run.call_args_list[-2:]
        assert window.args[0] == [disk, "app", "--self-test"]
        assert batch.args[0] == [disk, "run", smoke, out, "--backend", "stub", "--workers", "2"]
        assert batch.kwargs["env"]["APPIMAGE_EXTRACT_AND_RUN"] == "1"
