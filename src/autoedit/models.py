"""Local model management for the SAM 3 backend (F14, F67): what is missing, install, download, remove.

Standard library only at module level: huggingface_hub, subprocess and importlib.metadata are
imported inside the functions that need them."""

from __future__ import annotations

import importlib.util
import os
import shlex
import sys

SAM3_REPO = "facebook/sam3"
LICENCE_URL = "https://huggingface.co/facebook/sam3"
TOKEN_URL = "https://huggingface.co/settings/tokens"
# The `sam` extra of pyproject.toml; tests/test_packaging.py holds the two together.
SAM_PACKAGES = ("transformers>=5.12", "torch>=2.4", "torchvision>=0.19", "accelerate>=1.0")
# Said on the page before a click, so known with no network (as web/lightcraft.py::BYTES).
WEIGHTS_GB = 3.4                 # facebook/sam3 in the cache of the development machine
# ponytail: what the extra adds on disk, measured on Apple Silicon only; a platform without a
# number says so on the page. Add a platform when it has been measured.
_PACKAGES_GB = {"darwin": 0.7}
_RESTART = False                 # an install in this process replaced a package it may have loaded


class Refused(PermissionError):
    """Hugging Face would not hand out the weights: no sign-in, or the licence is not accepted."""


def _hub():
    # Lazy so the core install (and the stub pipeline) never needs huggingface_hub.
    try:
        import huggingface_hub
    except Exception as exc:
        command = install_plan()["command"]
        raise RuntimeError("the SAM 3 packages are not installed"
                           + (f": {command}" if command else "; this build cannot add them")) from exc
    return huggingface_hub


def _environment() -> tuple[bool, bool, bool]:
    """(frozen, venv, pip): what decides whether the app may install here. A test replaces it."""
    return (bool(getattr(sys, "frozen", False)) or not sys.executable,
            sys.prefix != sys.base_prefix, importlib.util.find_spec("pip") is not None)


def _shell(argv, windows=os.name == "nt") -> str:
    """One line to paste into a terminal."""
    if windows:  # ponytail: quoted for cmd.exe; PowerShell wants `& ` before a quoted program path
        return " ".join(f'"{a}"' if set(a) & set(' <>&|^') else a for a in argv)
    return shlex.join(argv)


def install_plan() -> dict:
    """May the app add the packages itself, and the one command to copy where it may not."""
    frozen, venv, pip = _environment()
    why = "frozen" if frozen else "shared" if not venv else "" if pip else "no-pip"
    argv = (["uv", "pip", "install", "--python", sys.executable] if why == "no-pip"
            else [sys.executable, "-m", "pip", "install"])
    return {"can": not why, "why": why, "gb": _PACKAGES_GB.get(sys.platform),
            "command": "" if frozen else _shell([*argv, *SAM_PACKAGES])}


def _pip(args, say) -> int:
    """pip in the Python the app runs on; every line it prints goes to `say`. A test replaces it."""
    import subprocess

    # -P: the folder AutoEdit was started from stays off the path, so no pip.py lying there runs.
    proc = subprocess.Popen([sys.executable, "-P", "-m", "pip", *args], stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
    for line in proc.stdout:
        if line.strip():
            say(line.rstrip())
    return proc.wait()


def _versions() -> dict:
    """Installed distributions by name. The first on the path wins, as it does on import."""
    from importlib import metadata

    out: dict = {}
    for dist in metadata.distributions():
        try:
            out.setdefault(dist.metadata["Name"], dist.version)
        except Exception:
            pass                 # a leftover folder of a stopped install is not a package
    return out


def install(say=print) -> dict:
    """Add the packages of the `sam` extra to the environment this process runs in, and only to
    an environment of its own. The list is the constant above: nothing comes from the caller."""
    global _RESTART
    if not install_plan()["can"]:
        raise PermissionError("AutoEdit adds packages only to an environment of its own.")
    before, tail = _versions(), []

    def line(text):
        tail.append(text)
        say(text)

    code = _pip(["install", "--require-virtualenv", "--disable-pip-version-check", "--no-input",
                 "--no-cache-dir", "--progress-bar", "off", *SAM_PACKAGES], line)
    importlib.invalidate_caches()
    after = _versions()
    # ponytail: any replaced package asks for a restart; narrow to the loaded ones if that nags
    replaced = sorted(name for name, version in before.items() if name and after.get(name) != version)
    _RESTART = _RESTART or bool(replaced)
    if code:
        raise RuntimeError("The packages were not installed. pip said:\n" + "\n".join(tail[-5:]))
    return {"restart": _RESTART, "replaced": replaced}


def status(repo: str = SAM3_REPO) -> dict:
    """What the SAM 3 backend has on this machine. Reads the local cache only: no network."""
    out = {"repo": repo, "licence_url": LICENCE_URL,
           "torch": importlib.util.find_spec("torch") is not None,
           "transformers": importlib.util.find_spec("transformers") is not None,
           "hub": importlib.util.find_spec("huggingface_hub") is not None,
           "cached": False, "size_bytes": 0, "revisions": 0, "path": ""}
    if out["hub"]:
        try:
            for entry in _hub().scan_cache_dir().repos:
                if entry.repo_id == repo and entry.repo_type == "model":
                    # A download that stopped leaves the small files: only a weights file counts,
                    # as in segment.sam3_ready.
                    whole = any(f.file_name.endswith((".safetensors", ".bin"))
                                for rev in entry.revisions for f in rev.files)
                    out.update(cached=whole, size_bytes=int(entry.size_on_disk),
                               revisions=len(entry.revisions), path=str(entry.repo_path))
        except Exception:
            pass  # an unreadable cache reads as "not downloaded"; status must never fail
    # Every package of the extra, so a missing torchvision or accelerate keeps Install on offer.
    packages = out["hub"] and all(importlib.util.find_spec(p.split(">=")[0]) for p in SAM_PACKAGES)
    # An accepted licence cannot be seen from here: it counts as open until the weights are on disk.
    out.update(steps=([] if packages else ["packages"]) + ([] if out["cached"] else ["licence", "weights"]),
               install=install_plan(), restart=_RESTART, token_url=TOKEN_URL, weights_gb=WEIGHTS_GB)
    return out


# What Transformers loads for SAM 3: the config, the tokenizer and the weights at the top of the
# repository (Sam3Model.from_pretrained takes no subfolder), not the rest of it. fnmatch's `*`
# crosses "/", so the second pattern keeps every file in a subfolder out.
_FILES = ("*.json", "*.txt", "*.safetensors")
_SUBFOLDERS = ("*/*",)


def download(repo: str = SAM3_REPO, token: str | None = None) -> str:
    """Download what SAM 3 loads into the Hugging Face cache (a stopped download goes on). Returns
    the local path. `token` is for this one call: it goes to the hub library as an argument and is
    kept nowhere, the environment included; without one the library uses what this computer has.
    A gated or unauthorised repository raises Refused, with the steps for a terminal."""
    hub = _hub()
    try:
        return str(hub.snapshot_download(repo_id=repo, token=token or None, allow_patterns=list(_FILES),
                                         ignore_patterns=list(_SUBFOLDERS)))
    except Exception as exc:
        error = exc
    # Raised out here, so an error below carries none of the hub's own (its request holds the
    # token in its headers).
    status = getattr(getattr(error, "response", None), "status_code", None)
    if type(error).__name__ in ("GatedRepoError", "RepositoryNotFoundError", "LocalTokenNotFoundError") \
            or status in (401, 403):
        raise Refused(
            f"Hugging Face refused the download of {repo}. The weights are gated: accept the "
            f"licence at {LICENCE_URL} (Meta's SAM licence; read it before commercial use), "
            f"then run `hf auth login` (or set HF_TOKEN), then run this command again.")
    if token:
        raise RuntimeError(str(error).replace(token, "(token)"))
    raise error


def remove(repo: str = SAM3_REPO) -> int:
    """Delete every cached revision of the weights. Returns the bytes freed (0 if none)."""
    scan = _hub().scan_cache_dir()
    for entry in scan.repos:
        if entry.repo_id == repo and entry.repo_type == "model":
            hashes = [rev.commit_hash for rev in entry.revisions]
            scan.delete_revisions(*hashes).execute()
            return int(entry.size_on_disk)
    return 0
