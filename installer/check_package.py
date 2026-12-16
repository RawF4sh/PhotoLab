"""Exercise the wrapped product on disposable hosted runners before uploading it."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path


def verified_package(folder: Path, platform: str) -> Path:
    suffix = {"win32": "-setup.exe", "darwin": ".dmg", "linux": ".AppImage"}[platform]
    packages = list(folder.glob("AutoEdit-*" + suffix))
    if len(packages) != 1:
        raise ValueError(f"Expected one {suffix} in {folder}, found {len(packages)}")
    package = packages[0]
    with package.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    if package.with_name(package.name + ".sha256").read_bytes() != f"{digest}  {package.name}\n".encode():
        raise ValueError(f"Checksum or file name mismatch for {package.name}")
    return package.resolve()


@contextmanager
def unpack(package: Path, work: Path, platform: str):
    if platform == "win32":
        # Inno Setup registers a per-user install even with a temporary destination.
        # Keep this off developer machines and self-hosted runners.
        if os.getenv("GITHUB_ACTIONS") != "true" or os.getenv("RUNNER_ENVIRONMENT") != "github-hosted":
            raise RuntimeError("Use a disposable GitHub-hosted runner for the Windows setup test")
        folder = work / "Installed AutoEdit"
        quiet = ["/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"]
        subprocess.run([package, *quiet, f"/DIR={folder}"], check=True)
        try:
            yield folder / "AutoEdit.exe"
        finally:
            subprocess.run([folder / "unins000.exe", *quiet], check=True)
            if (folder / "AutoEdit.exe").exists():
                raise RuntimeError("Uninstall left AutoEdit.exe behind")
    elif platform == "darwin":
        # macOS can keep the newly created image attached for writing. Mount
        # a private copy so this test never needs to eject the builder's disk.
        image = work / "install.dmg"
        shutil.copyfile(package, image)
        mount = work / "disk"
        bundle = work / "AutoEdit.app"
        subprocess.run(["hdiutil", "attach", "-readonly", "-nobrowse", "-mountpoint", mount, image], check=True)
        try:
            subprocess.run(["ditto", mount / "AutoEdit.app", bundle], check=True)
        finally:
            subprocess.run(["hdiutil", "detach", mount], check=True)
        yield bundle / "Contents/MacOS/AutoEdit"
    else:
        yield package


def exercise(app: Path, work: Path, smoke: Path):
    # The AppImage runtime extracts to temporary storage on runners without FUSE.
    env = {**os.environ, "XDG_CACHE_HOME": str(work / "cache"), "AUTOEDIT_PROFILE": str(work / "profile"),
           "APPIMAGE_EXTRACT_AND_RUN": "1"}
    options = dict(cwd=work, env=env, check=True, timeout=180)
    subprocess.run([app, "app", "--self-test"], **options)
    out = work / "out"
    subprocess.run([app, "run", smoke, out, "--backend", "stub", "--workers", "2"], **options)
    manifest = json.loads((out / "run.json").read_text(encoding="utf-8"))
    originals = sorted(smoke.glob("*.jpg"))
    if (not originals or manifest["processed"] != len(originals) or manifest["failed"]
            or manifest["backend"] != "stub" or manifest["workers"] != 2):
        raise ValueError(f"Unexpected smoke run: {manifest}")
    for source in originals:
        photo = out / source.name
        audit = json.loads(photo.with_suffix(".autoedit.json").read_text(encoding="utf-8"))["audit"]
        if not photo.stat().st_size or audit["source_sha256"] != hashlib.sha256(source.read_bytes()).hexdigest():
            raise ValueError(f"Missing output or wrong source for {source.name}")
    print(f"Window loaded and {len(originals)} smoke exports verified from {app}")


if __name__ == "__main__":
    package = verified_package(Path("build/installer"), sys.platform)
    with tempfile.TemporaryDirectory(prefix="AutoEdit smoke ") as tmp:
        work = Path(tmp).resolve()
        with unpack(package, work, sys.platform) as program:
            exercise(program, work, Path("smoke").resolve(strict=True))
