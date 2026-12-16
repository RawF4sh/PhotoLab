"""Build one installer for the system this runs on (F69).

    python installer/build.py freeze    # PyInstaller: build/installer/AutoEdit(.app), then the contents check
    python installer/build.py wrap      # the file to hand out (.dmg, -setup.exe, .AppImage) and its SHA-256

Run it in an environment that holds the wheel `autoedit[app]`, installer/requirements.txt and
nothing else: what that environment holds is what the build holds. Never in a checkout's `.venv`.
"""

from __future__ import annotations

import hashlib
import os
import plistlib
import re
import shutil
import subprocess
import sys
from importlib import metadata
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "build" / "installer"
HELD = OUT / "held"                     # files made for the build: constraints, notices, icons
FONTS = HERE.parent / "src/autoedit/web/static/app/fonts_license.txt"
NAME = "AutoEdit"
BUNDLE_ID = "io.github.rawf4sh.autoedit"   # the owner's decision D6 (2026-12-09): permanent once a build is out
SYSTEM = {"darwin": "macos-arm64", "win32": "windows-x64"}.get(sys.platform, "linux-x86_64")
# certifi: the launcher points urllib at its list (a frozen program finds no certificates by itself).
ROOTS = [("autoedit", ("app",)), ("certifi", ())] + ([("pywebview", ("pyside6",))] if SYSTEM.startswith("linux") else [])
# The web view of each system is left to PyInstaller's own hooks (all of Qt would be 0.6 GB).
# Every other package of the build is collected whole.
HOOKED = ("pywebview", "pyobjc", "pythonnet", "clr-loader", "pyside6", "shiboken6", "qtpy")
# Python's own library is collected whole too, except what needs Tk or belongs to a Python install.
NO_STDLIB = {"tkinter", "_tkinter", "idlelib", "turtle", "turtledemo", "ensurepip", "venv", "pydoc_data"}
INFO_PLIST = {
    "LSMinimumSystemVersion": "14.0",                    # numpy's wheels for Apple Silicon ask for macOS 14
    "NSHighResolutionCapable": True,
    "NSRequiresAquaSystemAppearance": False,             # follow dark mode
    "LSApplicationCategoryType": "public.app-category.photography",
    # What macOS shows when the app first reads such a place.
    **{f"NS{place}UsageDescription": "AutoEdit reads the photos in the folder you choose and writes the edited copies where you say."
       for place in ("DesktopFolder", "DocumentsFolder", "DownloadsFolder", "RemovableVolumes", "NetworkVolumes")},
}
# A signed build runs under the hardened runtime. The SAM 3 packages arrive on first use and are
# signed by others, and pyobjc builds its callbacks at run time (Briefcase's defaults are these two).
ENTITLEMENTS = {"com.apple.security.cs.disable-library-validation": True,
                "com.apple.security.cs.allow-unsigned-executable-memory": True}
PREFACE = """AutoEdit is released under the MIT License. This build also holds the software below, each
under its own licence.

- Python itself, under the Python Software Foundation License.
- LibRaw, inside rawpy, under LGPL-2.1 or CDDL-1.0. It is a separate library file in this build
  and can be replaced by another build of LibRaw.
- On Linux: Qt, through PySide6, under LGPL-3.0. Its libraries are separate files; `--appimage-extract`
  unpacks them.
- On Windows: Microsoft's WebView2 loader, inside pywebview, under Microsoft's own terms.
- The program's starter comes from PyInstaller (GPL-2.0-or-later with an exception that allows a
  program built with it to carry any licence).
- pip, as the wheel Python carries, under the MIT License; the licences of what pip holds are
  inside that wheel.
- certifi's list of certificate authorities, under MPL-2.0.

SAM 3, PyTorch and Transformers are not part of this build. Settings › Object selection setup
fetches them on a click, each under its own licence.
"""


def canonical(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def version() -> str:
    return metadata.version("autoedit")


def closure(roots=None) -> dict:
    """Every distribution the roots install in this environment, by canonical name."""
    from packaging.requirements import Requirement

    seen: dict = {}
    todo = [(name, frozenset(extras)) for name, extras in (ROOTS if roots is None else roots)]
    while todo:
        name, extras = todo.pop()
        dist = metadata.distribution(name)
        key = canonical(dist.metadata["Name"])
        if key in seen and extras <= seen[key][1]:
            continue
        extras = extras | (seen[key][1] if key in seen else frozenset())
        seen[key] = (dist, extras)
        for line in dist.requires or ():
            req = Requirement(line)
            if req.marker is None or any(req.marker.evaluate({"extra": e}) for e in (extras or {""})):
                todo.append((req.name, frozenset(req.extras)))
    return {key: dist for key, (dist, _) in seen.items()}


def modules(dist) -> list[str]:
    """The names a distribution is imported by, read from the files it installed."""
    tops = {str(f).replace("\\", "/").split("/")[0] for f in dist.files or () if not str(f).startswith("..")}
    return sorted({t.split(".")[0] for t in tops
                   if not t.endswith((".dist-info", ".pth", ".libs")) and t not in ("__pycache__", "bin", "share")})


def whole(roots=None) -> list[tuple[str, list[str]]]:
    """(distribution, its import names) for what the spec file collects whole."""
    return [(dist.metadata["Name"], modules(dist)) for key, dist in sorted(closure(roots).items())
            if not key.startswith(HOOKED)]


def strangers(roots=None) -> list[str]:
    """Import names of what this environment holds beside the build: the build tools and what they
    need. The spec file leaves them out by name. A package is in a build whole or not at all: half
    of `packaging` or `setuptools` would hide the whole one that the click fetches later."""
    held = closure(roots)
    mine = {m for dist in held.values() for m in modules(dist)}
    return sorted({m for dist in metadata.distributions() if canonical(dist.metadata["Name"] or "") not in held
                   for m in modules(dist)} - mine)


def pip_wheel() -> str:
    """The wheel of pip that this Python carries: what `python -m venv` installs pip from."""
    import ensurepip

    return str(Path(ensurepip.__file__).parent / "_bundled" / f"pip-{ensurepip.version()}-py3-none-any.whl")


def notices(dists) -> str:
    out = [PREFACE]
    for key, dist in sorted(dists.items()):
        licence = dist.metadata.get("License-Expression") or (dist.metadata.get("License") or "").split("\n")[0]
        out.append(f"\n{'=' * 78}\n{dist.metadata['Name']} {dist.version}  {licence}\n")
        for f in dist.files or ():
            if ".dist-info/" in str(f).replace("\\", "/") and re.match(r"(LICEN[CS]E|COPYING|NOTICE)", f.name, re.I):
                out.append(f"--- {f.name}\n" + dist.locate_file(f).read_text(encoding="utf-8", errors="replace"))
    out.append(f"\n{'=' * 78}\n" + FONTS.read_text(encoding="utf-8"))
    return "".join(out)


def icons(folder: Path) -> None:
    """A placeholder mark, drawn here so that no picture is committed (the owner's decision D7)."""
    from PIL import Image, ImageDraw

    img = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((64, 64, 960, 960), radius=200, fill=(24, 26, 32, 255))
    draw.ellipse((262, 262, 762, 762), outline=(240, 240, 240, 255), width=56)
    draw.pieslice((262, 262, 762, 762), 300, 60, fill=(240, 180, 60, 255))
    img.save(folder / "icon.icns")
    img.save(folder / "icon.ico", sizes=[(s, s) for s in (16, 24, 32, 48, 64, 128, 256)])
    img.resize((256, 256)).save(folder / "icon.png")


def prepare(roots=None) -> None:
    """Write what the spec file adds to the build: the versions held, the notices, the icons."""
    dists = closure(roots)
    HELD.mkdir(parents=True, exist_ok=True)
    (HELD / "constraints.txt").write_text("".join(f"{k}=={d.version}\n" for k, d in sorted(dists.items())),
                                          encoding="utf-8")
    (HELD / "THIRD-PARTY-NOTICES.txt").write_text(notices(dists), encoding="utf-8")
    (HELD / "entitlements.plist").write_bytes(plistlib.dumps(ENTITLEMENTS))
    icons(HELD)


def freeze() -> int:
    shutil.rmtree(OUT, ignore_errors=True)
    prepare()
    subprocess.run([sys.executable, "-m", "PyInstaller", str(HERE / "autoedit.spec"), "--noconfirm",
                    "--distpath", str(OUT), "--workpath", str(OUT / "work")], check=True)
    sys.path.insert(0, str(HERE.parent / "scripts"))
    import check_build

    built = OUT / (NAME + ".app" if sys.platform == "darwin" else NAME)
    return check_build.main([str(OUT / "contents.txt"), str(built)])


def wrap() -> int:
    out = OUT / f"{NAME}-{version()}-{SYSTEM}"
    identity = os.environ.get("CODESIGN_IDENTITY")
    if sys.platform == "darwin":
        out, stage = out.with_name(out.name + ".dmg"), OUT / "dmg"
        shutil.rmtree(stage, ignore_errors=True)
        stage.mkdir()
        subprocess.run(["ditto", str(OUT / f"{NAME}.app"), str(stage / f"{NAME}.app")], check=True)   # links and signature kept
        os.symlink("/Applications", stage / "Applications")
        subprocess.run(["hdiutil", "create", "-volname", NAME, "-srcfolder", str(stage), "-ov", "-format", "UDZO",
                        str(out)], check=True)
        if identity:
            subprocess.run(["codesign", "--sign", identity, "--timestamp", str(out)], check=True)
        if os.environ.get("NOTARY_KEY_FILE"):       # an App Store Connect key: file, key id, issuer
            subprocess.run(["xcrun", "notarytool", "submit", str(out), "--wait", "--key", os.environ["NOTARY_KEY_FILE"],
                            "--key-id", os.environ["NOTARY_KEY_ID"], "--issuer", os.environ["NOTARY_ISSUER"]], check=True)
            subprocess.run(["xcrun", "stapler", "staple", str(out)], check=True)
    elif sys.platform == "win32":
        out = out.with_name(out.name + "-setup.exe")
        iscc = shutil.which("iscc") or r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
        subprocess.run([iscc, f"/DAppVersion={version()}", f"/DSource={OUT / NAME}", f"/DOutputDir={OUT}",
                        f"/DOutputName={out.stem}", f"/DIconFile={HELD / 'icon.ico'}", str(HERE / "windows.iss")], check=True)
    else:
        out, appdir = out.with_name(out.name + ".AppImage"), OUT / f"{NAME}.AppDir"
        shutil.rmtree(appdir, ignore_errors=True)
        shutil.copytree(OUT / NAME, appdir, symlinks=True)
        (appdir / "AppRun").write_text('#!/bin/sh\nexec "$(dirname "$(readlink -f "$0")")/AutoEdit" "$@"\n', encoding="utf-8")
        (appdir / "AppRun").chmod(0o755)
        (appdir / "autoedit.desktop").write_text(
            "[Desktop Entry]\nType=Application\nName=AutoEdit\nExec=AutoEdit\nIcon=autoedit\n"
            "Categories=Graphics;Photography;\nTerminal=false\n", encoding="utf-8")
        shutil.copy(HELD / "icon.png", appdir / "autoedit.png")
        # Both files are fetched by the job and checked against a pinned SHA-256 before this runs.
        subprocess.run([os.environ["APPIMAGETOOL"], "--runtime-file", os.environ["APPIMAGE_RUNTIME"], str(appdir), str(out)],
                       env={**os.environ, "ARCH": "x86_64", "APPIMAGE_EXTRACT_AND_RUN": "1"}, check=True)
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    # LF on Windows too: with CR LF, sha256sum -c and shasum -c look for a file whose name ends in CR
    out.with_name(out.name + ".sha256").write_text(f"{digest}  {out.name}\n", encoding="utf-8", newline="\n")
    print(f"{out.name}  {out.stat().st_size / 1e6:.1f} MB  sha256 {digest}")
    return 0


if __name__ == "__main__":
    sys.exit({"freeze": freeze, "wrap": wrap}[sys.argv[1]]() if sys.argv[1:] else print(__doc__) or 2)
