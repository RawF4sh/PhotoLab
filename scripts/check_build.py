"""What an installer build (F69) may hold, and the check that lists it.

    python scripts/check_build.py <contents.txt> [<the build's folder>]

`contents.txt` is written by installer/autoedit.spec: one name per line for everything PyInstaller
put into the build, a dotted name for a module and a path for a file. Modules are kept inside the
program file, so a walk of the folder alone would not see them; the folder is walked as well, for
what was added after PyInstaller ran. Prints what the build holds and exits 1 on a problem.

Standard library only. The spec file takes FORBIDDEN as its `excludes`, so the list a build is
made with is the list it is checked against.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"

# Importable names a build never holds. The first seven come on first use, on a click (F67,
# Settings › Object selection setup); the others are optional extras a build is made without.
FORBIDDEN = ("torch", "torchvision", "transformers", "accelerate", "huggingface_hub", "tokenizers",
             "safetensors", "anthropic", "cv2", "scipy", "tkinter", "_tkinter", "pytest", "PyInstaller")
WEIGHTS = (".safetensors", ".pt", ".pth", ".onnx", ".ckpt", ".gguf")
PHOTOS = (".jpg", ".jpeg", ".tif", ".tiff", ".heic", ".heif", ".cr2", ".cr3", ".nef", ".arw", ".dng",
          ".raf", ".orf", ".rw2")
# The editor (LightCraft) is fetched on a click and is never part of a build (web/lightcraft.py).
EDITOR = (".wasm",)
# Paths a rule above would refuse and that belong: none so far. Add a pattern with its reason.
ALLOWED: tuple[str, ...] = ()
# Beside the package's own data files: pip's wheel and the versions held (models.build_file), and
# the licences of what is bundled.
BUILD_FILES = ("autoedit/_build/constraints.txt", "autoedit/_build/pip-*.whl", "THIRD-PARTY-NOTICES.txt")


def required() -> set[str]:
    """The data files the package reads, as tests/test_packaging.py::data_files lists them."""
    return {p.relative_to(SRC).as_posix() for folder in ("autoedit/configs", "autoedit/web/static")
            for p in (SRC / folder).rglob("*") if p.is_file() and not p.name.startswith(".")}


def problems(names, need=None) -> list[str]:
    """What is wrong with a build that holds `names`: dotted module names and POSIX file paths."""
    out, names = [], [n for n in names if not any(re.fullmatch(a, n) for a in ALLOWED)]
    for name in names:
        is_path = "/" in name or name.lower().endswith(WEIGHTS + PHOTOS + EDITOR)
        parts = name.split("/") if is_path else name.split(".")[:1]
        tops = {p.split(".")[0] for p in parts}
        if tops & set(FORBIDDEN):
            out.append(f"{name}: {sorted(tops & set(FORBIDDEN))[0]} is not part of a build")
        elif name.lower().endswith(WEIGHTS):
            out.append(f"{name}: model weights are never bundled")
        elif name.lower().endswith(PHOTOS):
            out.append(f"{name}: a build holds no photo")
        elif name.lower().endswith(EDITOR) or "lightcraft-web" in name:
            out.append(f"{name}: the editor is fetched on a click, not bundled")
    for want in sorted(required() if need is None else need) + list(BUILD_FILES):
        pattern = "(.*/)?" + re.escape(want).replace(r"\*", "[^/]*")    # also inside a folder of the build
        if not any(re.fullmatch(pattern, n) for n in names):
            out.append(f"{want}: missing from the build")
    return out


def summary(names) -> str:
    """The top-level names and how many entries each has: what a build holds, on one screen."""
    tops: dict[str, int] = {}
    for n in names:
        top = re.split(r"[./]", n)[0]
        tops[top] = tops.get(top, 0) + 1
    return "\n".join(f"{count:6d}  {top}" for top, count in sorted(tops.items()))


def main(argv) -> int:
    if not argv:
        print(__doc__)
        return 2
    names = [line.strip() for line in Path(argv[0]).read_text(encoding="utf-8").splitlines() if line.strip()]
    for folder in argv[1:]:
        root = Path(folder)
        names += [p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()]
    print(summary(names))
    found = problems(names)
    for line in found:
        print("PROBLEM", line)
    print(f"{len(names)} entries, {len(found)} problem(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
