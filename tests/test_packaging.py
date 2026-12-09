"""The wheel ships every data file the package reads, and the version is said once (F64). No build.
The workflows use actions by commit (F69)."""
import re
import tomllib
from pathlib import Path

import autoedit

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"


def _pyproject():
    return tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))


def data_files():
    """The files the package reads from its data folders, hidden files apart, as wheel paths."""
    return {p.relative_to(SRC).as_posix() for folder in ("autoedit/configs", "autoedit/web/static")
            for p in (SRC / folder).rglob("*") if p.is_file() and not p.name.startswith(".")}


def problems(package_data):
    """What `package-data` gets wrong: data files no pattern ships, and patterns that ship nothing.
    A pattern selects as setuptools reads it: a glob in the package's folder."""
    selected = {(package, pattern): {p.relative_to(SRC).as_posix()
                                     for p in (SRC / package.replace(".", "/")).glob(pattern) if p.is_file()}
                for package, patterns in package_data.items() for pattern in patterns}
    shipped = set().union(*selected.values())
    return sorted(data_files() - shipped) + [f"{package}: {pattern} ships nothing"
                                             for (package, pattern), files in selected.items() if not files]


def test_every_data_file_is_shipped_and_losing_any_pattern_is_caught():
    package_data = _pyproject()["tool"]["setuptools"]["package-data"]
    assert data_files() and problems(package_data) == []
    for package, patterns in package_data.items():
        for pattern in patterns:
            assert problems({**package_data, package: [p for p in patterns if p != pattern]}), pattern


def test_the_package_version_is_the_projects():
    assert autoedit.__version__ == _pyproject()["project"]["version"]


def test_the_sam_packages_are_the_projects():
    from autoedit import models

    assert list(models.SAM_PACKAGES) == _pyproject()["project"]["optional-dependencies"]["sam"]


def unpinned(text):
    """The actions a workflow uses by tag or branch, which can be moved to other code; a commit cannot,
    and a workflow of this repository (./…) comes from the same commit."""
    return [line.strip() for line in text.splitlines()
            if "uses:" in line and not re.search(r"uses: ([\w.-]+/[\w.-]+@[0-9a-f]{40}|\./\S+)(\s|$)", line)]


def test_every_workflow_uses_its_actions_by_commit():
    workflows = sorted((ROOT / ".github" / "workflows").glob("*.yml"))
    assert workflows and {f.name: unpinned(f.read_text(encoding="utf-8")) for f in workflows} == {f.name: [] for f in workflows}
    assert unpinned("      - uses: actions/checkout@v4") and unpinned("        uses: pypa/gh-action-pypi-publish@release/v1")
    assert not unpinned("    uses: ./.github/workflows/installers.yml")      # release.yml calls it (F69)
