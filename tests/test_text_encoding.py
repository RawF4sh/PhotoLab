"""Every text file the program and its tools open names its encoding.

Without one, Windows uses its code page (cp1252), which cannot write the "→" of a sidecar's notes:
every photo of the first Windows installer build failed on its sidecar.
"""
import ast
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOT_FILES = {"Image", "PILImage", "webbrowser", "os"}      # os.open takes flags, not a mode


def _unnamed(tree):
    for call in ast.walk(tree):
        if not isinstance(call, ast.Call) or any(k.arg == "encoding" for k in call.keywords):
            continue
        f, mode = call.func, next((k.value for k in call.keywords if k.arg == "mode"), None)
        if isinstance(f, ast.Name) and f.id == "open" or isinstance(f, ast.Attribute) and f.attr == "fdopen":
            mode = mode or (call.args[1] if len(call.args) > 1 else None)      # open(path, mode)
        elif isinstance(f, ast.Attribute) and f.attr == "open" and getattr(f.value, "id", "") not in NOT_FILES:
            mode = mode or (call.args[0] if call.args else None)               # path.open(mode)
        elif isinstance(f, ast.Attribute) and (f.attr == "read_text" and not call.args
                                               or f.attr == "write_text" and len(call.args) < 2):
            yield call
            continue
        else:
            continue
        if mode is None or isinstance(mode, ast.Constant) and "b" not in str(mode.value):
            yield call


def test_a_character_the_output_cannot_encode_prints_as_a_question_mark():
    env = {**os.environ, "PYTHONIOENCODING": "latin-1",      # as a Windows pipe in cp1252: no "→"
           "PYTHONPATH": os.pathsep.join([str(ROOT / "src"), os.environ.get("PYTHONPATH", "")])}
    run = subprocess.run([sys.executable, "-c", "import autoedit; print('DARK→DARKER')"],
                         env=env, capture_output=True)
    assert run.returncode == 0 and run.stdout.strip() == b"DARK?DARKER", run.stderr


def test_every_text_file_names_its_encoding():
    bug = 'with open(tmp, "w") as fh: pass\nPath(p).read_text()\nos.fdopen(fd)\nopen(p, "rb")\n'
    assert len(list(_unnamed(ast.parse(bug)))) == 3
    found = [f"{p.relative_to(ROOT)}:{c.lineno}"
             for folder in ("src/autoedit", "scripts")
             for p in sorted((ROOT / folder).rglob("*.py"))
             for c in _unnamed(ast.parse(p.read_text(encoding="utf-8")))]
    assert not found, 'name encoding="utf-8" (Windows writes its code page otherwise): ' + ", ".join(found)
