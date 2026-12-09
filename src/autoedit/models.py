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
# ponytail: one number per system, what the extra took in an installer build's packages folder in the
# installers job of 2026-12-08 (torch 2.15.0); a venv that already has numpy adds a little less (0.7 GB
# on the development Mac). On Linux pip's torch brings Nvidia's CUDA libraries. A system without a
# number says so on the page.
_PACKAGES_GB = {"darwin": 1.0, "win32": 0.9, "linux": 5.6}
_RESTART = False                 # an install in this process replaced a package it may have loaded
# An installer build (F69) has no Python environment to install into. It carries two files beside
# the code: the wheel of pip that its Python came with, and the versions of everything it holds.
_BUILD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_build")


class Refused(PermissionError):
    """Hugging Face would not hand out the weights: no sign-in, or the licence is not accepted."""


def _hub():
    # Lazy so the core install (and the stub pipeline) never needs huggingface_hub.
    try:
        import huggingface_hub
    except Exception as exc:
        raise RuntimeError("the SAM 3 packages are not installed" + install_hint()) from exc
    return huggingface_hub


def build_file(pattern: str) -> str:
    """A file an installer build carries (`pip-*.whl`, `constraints.txt`); "" anywhere else."""
    import glob

    found = sorted(glob.glob(os.path.join(glob.escape(_BUILD), pattern)))   # a folder name may hold [ or *
    return found[-1] if found else ""


def packages_dir() -> str:
    """Where an installer build keeps the SAM 3 packages: a folder of the app's own in the user's
    cache, beside the editor's (web/lightcraft.py::release_dir). Its name says which Python it was
    filled for, so a build on another Python finds step 1 open again and the weights still there."""
    import platform

    cache = os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache")
    tag = f"cp{sys.version_info[0]}{sys.version_info[1]}-{sys.platform}-{platform.machine().lower()}"
    return os.path.join(cache, "autoedit", "packages", tag)


def use_packages() -> bool:
    """Put that folder at the end of the import path, when it is there. Only an installer build's
    launcher and install() call this. What the build holds stays first, so nothing the app itself
    runs on changes; and no `.pth` file is read, as `site.addsitedir` would."""
    folder = packages_dir()
    if os.path.isdir(folder) and folder not in sys.path:
        sys.path.append(folder)
        importlib.invalidate_caches()
    return folder in sys.path


def _environment() -> tuple[bool, bool, bool]:
    """(frozen, venv, pip): what decides whether the app may install here. A test replaces it.
    A frozen program has pip only as the wheel an installer build carries."""
    frozen = bool(getattr(sys, "frozen", False)) or not sys.executable
    return (frozen, sys.prefix != sys.base_prefix,
            bool(build_file("pip-*.whl")) if frozen else importlib.util.find_spec("pip") is not None)


def _shell(argv, windows=os.name == "nt") -> str:
    """One line to paste into a terminal."""
    if windows:  # ponytail: quoted for cmd.exe; PowerShell wants `& ` before a quoted program path
        return " ".join(f'"{a}"' if set(a) & set(' <>&|^') else a for a in argv)
    return shlex.join(argv)


def install_plan() -> dict:
    """May the app add the packages itself, and the one command to copy where it may not."""
    frozen, venv, pip = _environment()
    # A frozen program with pip is an installer build: it installs into packages_dir(), see install().
    why = ("" if pip else "frozen") if frozen else "shared" if not venv else "" if pip else "no-pip"
    argv = (["uv", "pip", "install", "--python", sys.executable] if why == "no-pip"
            else [sys.executable, "-m", "pip", "install"])
    return {"can": not why, "why": why, "gb": _PACKAGES_GB.get(sys.platform),
            "command": "" if frozen else _shell([*argv, *SAM_PACKAGES])}


def install_hint() -> str:
    """How the packages get here, for a message in a terminal: the command, or where the app does it."""
    plan = install_plan()
    if plan["command"]:
        return ": " + plan["command"]
    return (": Settings › Object selection setup in the app adds them" if plan["can"]
            else "; this build cannot add them")


def _pip(args, say) -> int:
    """pip in the Python the app runs on; every line it prints goes to `say`. A test replaces it.
    An installer build has no `python -m`: the program itself answers `--pip` with the wheel it carries."""
    import subprocess

    if getattr(sys, "frozen", False):
        # macOS tells a program built for an old system that it runs on 10.16, and pip would then
        # start "python" to ask again (pip/_vendor/packaging/tags.py). This variable gives the real version.
        argv, env = [sys.executable, "--pip"], {**os.environ, "SYSTEM_VERSION_COMPAT": "0"}
    else:
        # -P: the folder AutoEdit was started from stays off the path, so no pip.py lying there runs.
        argv, env = [sys.executable, "-P", "-m", "pip"], None
    proc = subprocess.Popen([*argv, *args], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, errors="replace", env=env)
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
    an environment of its own. The list is the constant above: nothing comes from the caller.
    An installer build has no environment: there they go into packages_dir(), whole or not at all."""
    global _RESTART
    if not install_plan()["can"]:
        raise PermissionError("AutoEdit adds packages only to an environment of its own.")
    before, tail = _versions(), []
    folder = packages_dir() if _environment()[0] else ""
    if folder:
        import shutil

        part = folder + ".part"
        shutil.rmtree(part, ignore_errors=True)      # what a stopped install left
        # --isolated: the build's pip is the app's own tool and reads no pip configuration of the
        # user's, so it asks the Python package index on every computer. Wheels only: pip then
        # never starts "python" to build a package, and this program is not one. The constraints
        # are the versions the build holds: a package it already has is not fetched in another
        # version, since the build's copy is the one that is imported.
        where = ["--isolated", "--target", part, "--only-binary", ":all:",
                 "--constraint", build_file("constraints.txt")]
    else:
        where = ["--require-virtualenv"]

    def line(text):
        tail.append(text)
        say(text)

    code = _pip(["install", *where, "--disable-pip-version-check", "--no-input",
                 "--no-cache-dir", "--progress-bar", "off", *SAM_PACKAGES], line)
    if folder and code:
        shutil.rmtree(part, ignore_errors=True)
    if folder and not code:
        had, old = os.path.isdir(folder), folder + ".old"
        shutil.rmtree(old, ignore_errors=True)
        shutil.rmtree(os.path.join(part, "bin"), ignore_errors=True)   # command wrappers: they would start AutoEdit
        try:
            if had:
                # Moved aside, not deleted in place: on Windows a loaded library's file refuses to
                # go, and a delete that stopped half way would leave a folder that reads as installed.
                os.replace(folder, old)
            os.replace(part, folder)                 # as web/lightcraft.py publishes its folder
        except OSError:
            if had and not os.path.isdir(folder):
                try:
                    os.replace(old, folder)          # the packages from before stay as they were
                except OSError:
                    pass
            shutil.rmtree(part, ignore_errors=True)  # the next Install downloads again in any case
            # ponytail: Windows holds a loaded library's file, or a virus scanner a new one; a restart frees it
            raise RuntimeError("The packages are downloaded, but a file in use kept them from being put in "
                               "place. Close AutoEdit, open it again and choose Install once more.") from None
        shutil.rmtree(old, ignore_errors=True)
        use_packages()
        _RESTART = _RESTART or had                   # code of the folder from before may be loaded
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
