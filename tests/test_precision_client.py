"""Exercise actual browser modules, including a Python-written PSD read by the client."""
import shutil
import subprocess
from pathlib import Path

from PIL import Image
import pytest

from autoedit.artwork import Layer, LayerGroup, composite, write_psd


def _run(name, *args):
    node = shutil.which("node")
    if not node:
        pytest.skip("Node is optional")
    path = Path(__file__).parent / "js" / name
    result = subprocess.run([node, "--experimental-vm-modules", str(path), *args],
                            capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stdout + result.stderr


def test_workspace_and_python_psd_round_trip(tmp_path):
    base = Image.new("RGB", (10, 8), "black")
    parent = LayerGroup(4, "Poster", True)
    child = LayerGroup(8, "Title", True, parent)
    layers = [Layer("Shape", Image.new("RGBA", (5, 4), "white"), x=1, group=child),
              Layer("Clip", Image.new("RGBA", (4, 3), "blue"), x=3, group=child, clip=True)]
    file = tmp_path / "poster.psd"
    with file.open("wb") as stream:
        write_psd(stream, base, layers, composite(base, layers), None)
    _run("precision.cjs", str(file))


def test_artwork_client():
    _run("artwork.cjs")
