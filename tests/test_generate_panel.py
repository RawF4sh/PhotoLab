"""F152 T4: the Photo screen's "Generate a new version" section, run alone with a fake page."""
from pathlib import Path
import shutil
import subprocess


def test_generate_section():
    node = shutil.which("node")
    if node is None:
        return
    script = Path(__file__).parent / "js" / "generate.cjs"
    result = subprocess.run([node, "--experimental-vm-modules", str(script)],
                            text=True, capture_output=True, timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr
