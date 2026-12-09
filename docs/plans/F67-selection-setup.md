# F67. Selection setup inside the app

Status: done (2026-12-03). Settings › Object selection setup shows the three steps; Install adds
the packages only in an environment of the app's own, and Download takes a pasted token that is
kept nowhere. Tested against a fake installer and a fake hub, and walked in the app against
them. One real setup is the owner's (O1). Size M. Plan entry: [FEATURE_PLAN.md](../FEATURE_PLAN.md), section F67.

## Goal

Editing a thing the user names needs SAM 3: its packages, Meta's licence accepted on Hugging Face,
and 3.4 GB of weights. Today Settings answers missing packages with `pip install '.[sam]'` and a
refused download with `huggingface-cli login`. A photographer without a terminal stops there.

After F67 the app shows three steps in order, in Settings › Object selection setup and on the
readiness card. Each step has one action.

1. **Packages.** In an environment of its own the app installs them on a click, with the size
   said first. Anywhere else it installs nothing and shows the one command to copy.
2. **Licence.** The page opens in the browser. Only the user accepts it.
3. **Model.** A Hugging Face token can be pasted for the one download. It is kept nowhere.

`models.py` stays lazy, the core dependencies stay, and the stub keeps the app usable throughout.
These are two clicks that reach the network. Section 7 lists what each one sends.

## Decisions

### The owner's answers (2026-12-03)

1. **Install on a click: yes, in a venv or pipx environment only.** When the app runs in an
   environment of its own (a venv; pipx makes one), it installs on a click. In a system, conda or
   externally managed Python, or a frozen program, the step shows the one command to copy
   instead. The app never changes packages that other programs share.
2. **Token: yes, kept nowhere.** A paste field next to Download. The token goes only to Hugging
   Face, for that one download, and is saved in no profile file, log, job record, response or
   browser storage. The licence page still opens in the browser, and only the user accepts it.

Still open, and not decided here: "gated SAM 3 flow, or a second segmenter?" F67 serves the gated
flow as it is. No further owner decision stands in the way of the build. One question for the
plan's table is item 3 of "Found on the way".

### Taken without the owner

| Decision | Chosen | Reverse it by |
|---|---|---|
| What "an environment of its own" is | `sys.prefix != sys.base_prefix`, pip importable, not frozen. pip also gets `--require-virtualenv`, so pip itself refuses anywhere else | Nothing: it is the owner's rule |
| Where the package list comes from | The constant `models.SAM_PACKAGES`; a test holds it equal to the `sam` extra of `pyproject.toml`, as F64 does for the version | `importlib.metadata.requires("autoedit")`, filtered on the extra |
| pipx | Plain pip inside the pipx venv, not `pipx inject`. After `pipx reinstall` step 1 is open again and one click repeats it; the weights stay | Show `pipx inject autoedit …` as the command when `pipx_metadata.json` lies beside `pyvenv.cfg` |
| A venv without pip (uv makes these) | No install. The command is `uv pip install --python <this python> …` | Offer `python -m ensurepip` first |
| A frozen program | One sentence, no command | F69 settles how an installed app takes torch. F69: an installer build installs into a folder of its own |
| The size | A number per platform in `models.py`, measured: macOS 0.7 GB. Any other platform says "not measured". The weights are a constant, 3.4 GB | Measure Linux and Windows and add two entries |
| pip's flags | `--require-virtualenv --disable-pip-version-check --no-input --no-cache-dir --progress-bar off`, run as `python -P -m pip`: `-P` keeps the folder AutoEdit was started from off the path, so no `pip.py` lying there runs. The user's own pip configuration (index, proxy, credentials) is honoured | Drop a flag |
| Restart | Asked only when the install replaced a package that was already installed. Then Download waits for it | Always ask, in `install()` |
| A token already on this computer | Not looked at. `status` reads and detects no token: `huggingface_hub.get_token()` can reach the network and rewrite the token file (read in 1.33.0) | A bool from `os.path.isfile(hub.constants.HF_TOKEN_PATH) or "HF_TOKEN" in os.environ` |
| A refused download in the app | The tool answers `{"refused": true}` and the page has the words. The terminal words stay in `models.Refused` | Let the job fail with a message |
| The terminal's sign-in command | `hf auth login`. The brief kept the CLI's message, but `huggingface-cli login` no longer works: see "Found on the way" | Put the old words back |
| The command line | `models status` lists the steps. No `models install`, no `--token` (a token on a command line lands in the shell's history) | Add the sub-command |
| What "ready" means | SAM 3 starts, not "the files are there". The tool's answer has `ready`, asked only when nothing is missing. It costs the torch import at the first status of a fully set-up app, where it was at the first edit | Drop `ready` from the runner: the card reads the steps alone, as today |
| Progress of the download | None. The step says the size and that it takes long | `snapshot_download(tqdm_class=…)` writing to the job log |
| What the download takes | Only what Transformers loads: `allow_patterns` for `*.json`, `*.txt`, `*.safetensors`, and `ignore_patterns` `*/*`, so only the files at the top of the repository (the hub's `fnmatch` lets `*` cross `/`, and `Sam3Model.from_pretrained` takes no subfolder). `autoedit models download` changes with it | Drop both patterns: the whole repository, as F14 wrote it |
| A refusal | The hub's error classes by name (`GatedRepoError`, `RepositoryNotFoundError`, `LocalTokenNotFoundError`) or the response's HTTP status, 401 or 403. Not the error's text: a 404 for a file whose name holds `401` is no refusal | Match `401` and `403` in the text, as the first draft did |
| An error after a pasted token | A new `RuntimeError` with the token's text replaced, raised outside the `except` block, so no hub error is chained to it: the hub's errors hold their request, and its headers hold the token | `raise … from None`, which hides the hub's error from the trace and still keeps it in `__context__` |
| When the weights count as there | When a `.safetensors` or `.bin` file is in a snapshot, as `segment.sam3_ready` asks. A stopped download then shows Download again and goes on | `cached=True` for any cache entry, as today |
| What "the packages" are | All four of the `sam` extra and `huggingface_hub` can be imported (`find_spec`). A missing torchvision or accelerate opens step 1, so Install can add it; the keys `torch`, `transformers` and `hub` stay | torch, transformers and the hub only, as F14 checked |

## Design

### 1. The steps

`models.status()` keeps every key it has and gains five. It still reads this computer only.

| Key | Value |
|---|---|
| `steps` | The missing steps, in order, from `"packages"`, `"licence"`, `"weights"`. `[]` when nothing is missing |
| `install` | `install_plan()`: `{can, why, gb, command}`, see 2 and 3 |
| `restart` | True when an install in this process replaced a package, see 4 |
| `token_url`, `weights_gb` | `https://huggingface.co/settings/tokens`, `3.4` |

How each step is known with no network:

- **packages**: `find_spec` of the four packages of the `sam` extra and of `huggingface_hub`.
  Missing when any of them is. The keys `torch`, `transformers` and `hub` stay as they are.
- **weights**: the cache scan, with one change: `cached` is true only when a weights file is in
  a snapshot. A download that stopped leaves the seven small files, and today that reads as
  installed. Without `huggingface_hub` nothing is scanned (the existing test holds this) and the
  weights count as missing until step 1 is done.
- **licence**: it cannot be seen from this computer. It is listed whenever the weights are, and
  is done when they are on disk. A refused download is the only place the app learns more.

The tool `models_status` adds `ready`: `not steps and not restart and segment.sam3_ready()`.
`sam3_ready` is what `backend = "auto"` asks, so the card and the edit agree.

### 2. Where the app may install

| `why` | Environment | Step 1 shows |
|---|---|---|
| `""` (`can` is true) | A venv with pip. A pipx venv is one | **Install** |
| `"shared"` | Not a venv: system, conda, externally managed | `<python> -m pip install <packages>` and **Copy** |
| `"no-pip"` | A venv without pip | `uv pip install --python <python> <packages>` and **Copy** |
| `"frozen"` | `sys.frozen`, or no `sys.executable` | A sentence, no command |

`<python>` is `sys.executable`, quoted for the shell. `<packages>` are the four of the `sam`
extra, each quoted: `>=` is a redirect in every shell. The check on the server is the lock, not
the missing button: `install()` refuses where `can` is false, and pip is never started.

On an externally managed Python, pip itself refuses the copied command and names the ways out.
The app never shows `--break-system-packages`.

### 3. The size, said first

Both numbers are constants, as `web/lightcraft.py::BYTES` is, so the page says them before a
click and with no network.

- **Packages: about 0.7 GB on disk**, on macOS only. Measured in the development `.venv`
  (Apple Silicon, Python 3.13): the extra adds 30 distributions and 680 MB on top of
  `autoedit[app]`, torch 427 MB of it. Linux and Windows are not measured. There `gb` is `None`
  and the page says so. No number is guessed. (From memory, not checked: a Linux install that
  brings NVIDIA's libraries is several times larger.) Measured since, by F69's job on
  2026-12-08 in an installer build: 1.0 GB on macOS, 0.9 GB on Windows, 5.6 GB on Linux, where
  pip's torch brings Nvidia's libraries. `models.py` now says these three.
- **Weights: about 3.4 GB.** The cache of the development machine holds 3,444,996,474 bytes in
  one revision: `model.safetensors` (3,439,938,512) and seven small JSON and text files. These
  eight are what Transformers loads, and SAM 3 runs from them every day. The download asks for
  exactly these kinds of file (`allow_patterns`), so the size said is the size fetched. Without
  the patterns `snapshot_download` takes the whole repository. What else it holds was not looked
  up (no network); from memory it also holds Meta's original checkpoint, about as large again.
  After a download the page shows the real size from `size_bytes`.

### 4. The module

`remove()` is unchanged. This ran against fakes on both Pythons before the spec was written.

```python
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

    proc = subprocess.Popen([sys.executable, "-m", "pip", *args], stdin=subprocess.DEVNULL,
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
```

`status()` keeps its first lines, the dict and its nine keys. The rest becomes:

```python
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
```

`download()` takes the token and never keeps it, and takes only the files Transformers loads:

```python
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
```

What the installer settles:

- **Output.** Every line pip prints goes to the job's log. The page shows the last one.
- **Lock.** `models_install` is a slow tool, so it shares `_SLOW` with the download and never
  runs beside it. Photo edits use `service.INFERENCE_LOCK`: the stub keeps working meanwhile.
- **Failure.** A non-zero exit is a failed job. Its message is pip's last five lines.
- **Restart.** New packages are importable in the running process, and nothing has loaded them
  before (`sam3_ready` imports them only when all cheap checks pass). A restart is needed only
  when pip replaced a package that was installed, because the process may hold the old one.
  pip's default replaces a package only when the new ones demand it, so this is the rare path.
- **Seams.** Tests replace `_environment`, `_pip`, `_versions` and `_hub`. No test starts pip.

### 5. The token and a refused download

`web/tools_jobs.py`: `"token"` joins `_STR`, `"models_install": (models_install, True)` joins
`TOOLS`, and three runners change.

```python
def _token(p):
    """A Hugging Face token pasted for one download. Its value is never echoed."""
    t = (_text(p, "token") or "").strip()
    if t and not (t.isascii() and t.isprintable() and " " not in t and len(t) <= 256):
        raise ValueError("That does not look like a Hugging Face token.")
    return t or None


def models_status(p, configs_dir, profile, log):
    from .. import models, segment

    st = models.status()
    # Installed is not running: only the import tells (segment/sam3.py). Asked when nothing is missing.
    st["ready"] = not st["steps"] and not st["restart"] and segment.sam3_ready()
    return st


def models_install(p, configs_dir, profile, log):
    from .. import models

    return models.install(log)          # nothing from the body: the packages are a constant


def models_download(p, configs_dir, profile, log):
    from .. import models

    try:
        return {"path": models.download(token=_token(p))}
    except models.Refused:
        return {"refused": True}        # the page has the words; the terminal's stay in the CLI
```

Where the token is, and where it never is:

- **Is:** the body of one `POST /api/v1/tools/models_download`, the arguments of that job's
  thread while it runs, and the `token=` argument of `snapshot_download`.
- **Never:** a URL or query string, the `ToolJob` (it holds no payload), the job's log, result or
  error, a response, `os.environ`, a profile file, any other file AutoEdit writes, or a call to
  `huggingface_hub.login` or `get_token`. The route's validation error names fields, not values,
  and the server's access log has request lines only.
- **Scrubbed:** after a pasted token, any error comes back as a new `RuntimeError`, its text
  without the token and no hub error chained to it (`__context__` is empty too). The download
  writes nothing to the job's log.
- **Refused is its own class.** The hub can also raise a plain `PermissionError` for a folder it
  may not write. That stays a failed job with its own message.

### 6. The page

`setupSteps()` is new in `web/static/app/workflow.js`, beside `readinessCard`, which reads the
same status. `settings.js` drops `modelRow` and puts `setupSteps()` under the Region finder's
radios. `openSettings(section)` opens the section, scrolls to it and focuses its summary when
`section === 'setup'`; `folder.js` passes `readinessCard(() => openSettings('setup'))`.

An ordered list, all three steps always shown, each with its number, its title, a line that says
"Installed." or "Done." in words when it is, and one button. Above it: "Editing a thing you name
needs Meta's SAM 3 model on this computer. Three steps set it up, once. Until then AutoEdit works
with rough regions."

| Step | State | Text | Action |
|---|---|---|---|
| 1 Packages | can install | "PyTorch and Transformers, from the Python package index. About 0.7 GB on this disk." With no `gb`: "… The size on this system has not been measured. pip names each download as it goes." | **Install** |
| | running | "Starting pip…", then pip's last line | disabled |
| | failed | The job's message, line breaks kept | **Install** |
| | `shared` | "AutoEdit runs on a Python that other programs share, so it adds no packages there itself. Run this in a terminal, then open AutoEdit again:" and the command in a read-only field | **Copy** |
| | `no-pip` | "This environment has no pip, so AutoEdit cannot add the packages itself. Run this in a terminal, then open AutoEdit again:" and the command | **Copy** |
| | `frozen` | "This build of AutoEdit cannot add packages." | none |
| | `restart` | "Close AutoEdit and open it again to go on." | none |
| 2 Licence | open | "SAM 3 comes under Meta's own licence. Open its page, sign in to Hugging Face (an account is free) and accept the licence there. Only you can accept it; read it before commercial use." | link **Open the licence page** |
| 3 Model | open | "About 3.4 GB from Hugging Face. Paste an access token of your account: it is used for this one download and saved nowhere. Leave the field empty if this computer is already signed in to Hugging Face. A download that stops goes on where it stopped." Then the field, labelled "Hugging Face access token", and the link "Make a token" | **Download**, disabled while step 1 is open, a restart is due or a job runs |
| | running | "Downloading about 3.4 GB. This can take a long while. You can close Settings and go on working." | disabled |
| | refused, field was empty | "Hugging Face refused the download. Accept the licence in step 2, then paste an access token of that account here." | **Download** |
| | refused, with a token | "Hugging Face refused the download. Check that this token's account has accepted the licence in step 2 and that the whole token was pasted. If access has not been granted yet, try again later." | **Download** |
| | failed | The job's message | **Download** |
| | done | "Installed, 3.4 GB" (from `size_bytes`) | **Remove**, with today's confirm |

The two sizes in these texts come from `install.gb` and `weights_gb`. In step 1 `restart` wins
over every other state. After a refusal step 2 is marked as the current step. While the status is
read the list says "Reading…"; when it cannot be read, the message.

Under the list, when nothing is missing and `ready` is false: "SAM 3 is installed, but it does not
start on this computer. About › Check this computer says why."

The readiness card's line: "Restart AutoEdit to finish the selection setup"; or "Precise selection
needs setup: step 1 of 3, the packages" (or "step 2 of 3, the licence"); or "SAM 3 is installed
but does not start here"; or "Object selection ready". Its link opens Settings at the section.

Rules for the Builder:

- **The token.** The field is `type: 'password'`, `autocomplete: 'off'`, `spellcheck: false`,
  `maxLength: 256`, with a `<label>`. On Download the handler reads the value into a local,
  empties the field before the request leaves, and sends `{token}` only when it is not empty. The
  value never reaches `state`, `store`, `localStorage`, `sessionStorage`, a URL or the console.
- **No `<form>`.** The page's CSP has `form-action 'none'`.
- **Links.** `el('a', {href, target: '_blank', rel: 'noopener noreferrer'})`, with the URLs from
  the status. The app follows no link itself. These are the app's first outside links.
- **Copy.** `navigator.clipboard.writeText`; when that fails, select the field's text and say
  "Selected. Press Ctrl or Cmd + C."
- **A job outlives the sheet.** Its promise and last line live in a module variable, so a list
  built again shows the step as running. When a job ends, the list and the card repaint if they
  are on the page; if the list is not, a toast says the outcome. A page reload forgets the job.
- **Access.** Each state is said in words, not by colour. The line that changes has
  `role="status"`. A repaint keeps the focus inside the step it was in. Buttons are 44 px high.
- **Look.** A class `.setup-steps` in `workspace.css`, colours from the tokens of `app.css` only,
  so light and dark follow. At 375 px the steps stack and the command field scrolls inside itself.
  `.modelrow` leaves `tools.css`.
- **House rules.** Nodes come from `el()` only (`tests/test_next_page.py` refuses `innerHTML` and
  its kin). Handlers close over their nodes and do not read `e.target`, so the node test can call
  them. `folder.js` keeps its import list: two node tests stand in for `./workflow.js` with
  exactly `workflowSteps` and `readinessCard`.

### 7. What leaves the computer

| Click | Goes to | What is sent |
|---|---|---|
| Install | The package index pip is set up for (PyPI unless the user's pip configuration names another) and the file hosts it links to | Requests for the four packages and what they depend on. pip's own User-Agent: the versions of pip, Python, the operating system (on Linux also its distribution and C library), OpenSSL and setuptools, the CPU type, a Rust compiler's version if one is installed, whether it runs in CI, and `PIP_USER_AGENT_USER_DATA` if the user set it. Credentials for that index, if the user's pip configuration holds any (in its URL or a keyring), as for any install. No photo, no path, no token, nothing that names AutoEdit |
| Open the licence page, Make a token | The user's browser, to huggingface.co | A page visit by the browser, with the browser's own cookies. No referrer. The app sends nothing |
| Download | huggingface.co (or `HF_ENDPOINT`, if the user set one), then Hugging Face's file hosts | The repository's name. The hub library's User-Agent: its version and Python's; unless `HF_HUB_DISABLE_TELEMETRY` is set, also torch's version and the name of an AI coding tool when the library finds one in the environment; and `HF_HUB_USER_AGENT_ORIGIN` if the user set it. AutoEdit adds no name of its own. Unless `HF_HUB_DISABLE_TELEMETRY` is set, the library also fetches its list of AI coding tools from `/api/agent-harnesses`, at most once a day and without a token, and keeps it as `.agent_harnesses.json` in its home folder. The token as that request's authorization: the pasted one, else the one this computer already has (which the library may first renew over the network, rewriting its token file), else none. The library drops the header when a file comes from another host; for Xet storage it hands the header to its native client to renew a short-lived file token at huggingface.co. No photo, no path |
| Status, the card, Remove, Copy | Nowhere | The local cache and this Python only |

The packages' own code then runs in the app, as after any install. The two User-Agent lists and
the token's path were read in pip 26.3 and `huggingface_hub` 1.33.0, not traced on a wire. The
Checker reads them again in the installed versions. It found two things more in 1.33.0: the daily
list above, and that the library keys its cache of Xet connections by the URL and the
authorization header, so a pasted token stays in AutoEdit's memory until it closes.

### 8. The command line

`autoedit models status` prints what it prints today, then the steps:

```
step: packages (about 0.7 GB): <the command of install_plan>
step: licence: accept it at https://huggingface.co/facebook/sam3, signed in to Hugging Face
step: weights (about 3.4 GB): `hf auth login` (or set HF_TOKEN), then `autoedit models download`
```

or `setup: nothing is missing`. With no `gb` the first line says "size not measured on this
system"; in a frozen build it says "this build cannot add them" in place of a command.

`models download` keeps its flow and prints `Refused`'s text. No new sub-command and no `--token`.

`autoedit doctor` is shown in Settings › About, so its three SAM hints stop naming commands that
fail outside a checkout:

- "weights are gated … then `huggingface-cli login`" becomes "weights are gated (Meta custom SAM
  License — not MIT; check terms before commercial use); `autoedit models status` names what is
  missing."
- "-> `pip install -U '.[sam]'`" becomes "-> " and the command of `install_plan()`. pip upgrades
  a Transformers that is too old, because the requirement is not met.
- "-> stub backend works now; `pip install '.[sam]'` for real SAM 3" becomes "-> the stub backend
  works now; for SAM 3: Settings › Object selection setup in the app, or `autoedit models status`".

## Files

`src/autoedit/models.py`, `src/autoedit/web/tools_jobs.py`, `src/autoedit/cli.py`,
`src/autoedit/segment/sam3.py` (two words), `src/autoedit/web/static/app/workflow.js`,
`settings.js`, `folder.js`, `workspace.css`, `tools.css`, `tests/test_models.py`,
`tests/test_tools_api.py`, `tests/test_packaging.py`, `tests/test_app_modes.py`,
`tests/js/selection_setup.cjs` (new), `README.md`, `CHANGELOG.md`, `APP_GUIDE.md`,
`ARCHITECTURE.md`, `SECURITY.md`, `docs/plans/UI-minimal.md`, `docs/FEATURE_PLAN.md`.

No new config file, no new dependency, no new static file. `GLOSSARY.md` names nothing here.

## Tasks

| Task | Tier | What | Proof |
|---|---|---|---|
| T1 | Builder (Sonnet, medium) | Sections 1 to 5 and 8: `models.py`, `web/tools_jobs.py`, `cli.py`, and tests 1 to 15 | `PYTHONPATH=src python3 -m pytest tests/test_models.py tests/test_tools_api.py tests/test_packaging.py -q`, then `PYTHONPATH=src .venv/bin/python tests/run_all.py test_models.py test_tools_api.py test_packaging.py` |
| T2 | Builder (Sonnet, medium), beside T1: no file is shared | Section 6: the three page files, the two style sheets, test 16 | `PYTHONPATH=src python3 -m pytest tests/test_app_modes.py tests/test_app_reopen.py tests/test_edit_step_client.py tests/test_guided_photo.py tests/test_recipe_rerouting.py tests/test_next_page.py -q` |
| T3 | The session, inline (every text is written out below) | "The docs", and the two words in `segment/sam3.py` | `grep -rn "huggingface-cli" README.md src/` prints nothing |
| T4 | The session | Both suites, the stub run, the home-path search | Acceptance checks 1 to 3 |
| T5 | The session | "The walk" | Acceptance check 4 |
| T6 | Checker (Opus, high) | The diff against this spec and `CLAUDE.md`. In particular: what each click sends (section 7, read again in the installed pip and hub); every place the token passes; that `install()` cannot run outside a venv and takes nothing from a request; no `get_token(`, no `login(`, no write to `os.environ`; `models.py` imports only the standard library at the top; the field's attributes and the links' `rel` | Findings as `file:line` |
| T7 | The session | The plan's rows, a "Result" section here, the commit block | — |

For both Builders:

- No test and no command may reach the network, pip, the real Hugging Face cache or a real token.
  A helper `_fakes(hub, env, pip, versions)` in `tests/test_models.py` replaces all four seams and
  restores them in `finally`; a seam it is not given fails the test when called.
  `tests/test_tools_api.py` imports it (`from test_models import …` is a house pattern). The fake
  hub's `snapshot_download(self, repo_id, token=None)` records the token. Both runners run every
  file in one process, and `tests/run_all.py` has only `tmp_path`.
- No existing test starts `models_install`: the test over every tool stops at its 403, before a
  job starts. Add no test that starts a tool on the real seams.
- The stand-in token is built by joining pieces (`"hf_" + "Zq9" * 11`), never written as one
  literal: a secret scanner must not take it for a real one.
- Stand-in paths must not look like a home folder: `/opt/autoedit/venv/bin/python`,
  `C:\Program Files\Py\python.exe`. The public-repo guard refuses the others.
- CI also runs on Windows: compare a command's parts, not one POSIX string, except in the test
  that passes `windows=` itself.
- Never call `huggingface_hub.get_token()` or `login()`, and never write `os.environ`.

### The docs (T3)

`CHANGELOG.md`, a new section above F66's:

```
## [Unreleased] — Selection setup inside the app (F67)

- Settings › Object selection setup shows the three steps to SAM 3 in order, and the readiness
  card names the next one: the packages, Meta's licence, the model.
- Packages: where AutoEdit runs in an environment of its own (a venv; pipx makes one), **Install**
  adds PyTorch and Transformers on a click, with the size said first (about 0.7 GB on a Mac). On
  a Python that other programs share it installs nothing and shows the one command to copy.
- Licence: its page opens in your browser. Only you can accept it.
- Model: about 3.4 GB. A Hugging Face access token can be pasted for the one download. It goes to
  Hugging Face for that download and is saved nowhere: no file, log, job record, response or
  browser storage. A refused download names the licence step, not a terminal command.
- The download takes only the files SAM 3 loads, in the app and in `autoedit models download`. A
  download that stopped no longer reads as installed: Download goes on with it.
- The card says "ready" only when SAM 3 starts on this computer, not when its files are there.
- `autoedit models status` lists the missing steps. The terminal messages name `hf auth login`:
  `huggingface-cli login` no longer works in the Hugging Face library that SAM 3 needs.
- Two clicks reach the network: Install asks the Python package index, Download asks Hugging
  Face. Nothing is sent without the click, and no photo or path is part of it.
```

`README.md`, Install. After "for example `autoedit[app,sam]`." add: "SAM 3's packages can also be
added later in the app, under Settings › Object selection setup." Replace the paragraph's start,
from "**First run with SAM 3**" to "which of these steps is missing.", with:

```
**SAM 3, once per machine.** Its weights are gated on Hugging Face under Meta's SAM License and
take about 3.4 GB. In the app, Settings › Object selection setup has the three steps: add the
packages, accept the licence on Hugging Face, download the model (a Hugging Face access token can
be pasted for that one download; it is saved nowhere). In a terminal: install the `sam` extra,
accept the licence at https://huggingface.co/facebook/sam3, run `hf auth login` (or set
`HF_TOKEN`), then `autoedit models download`. `autoedit models status` names the steps that are
missing.
```

`APP_GUIDE.md`:

- Settings, after "help with individual controls.": "**Object selection setup** holds the region
  finder and the three steps to SAM 3 (packages, licence, model). The readiness card on the start
  screen names the next step."
- The bullet "The **LLM decider** is the only network path …" becomes: "Nothing reaches the
  network by itself. The paths, each behind a click or a consent: the **LLM decider** (off by
  default, explicit consent + a BYO API key, only a thumbnail + stats, degrades to rules
  otherwise), Gemini suggestions (the same consent), the editor's download, and the selection
  setup (the Python package index for the packages, Hugging Face for the model)."
- "Manage the SAM 3 weights": add "`status` also lists the setup steps that are missing. The app
  has the same steps under Settings › Object selection setup."

`ARCHITECTURE.md`:

- "`autoedit models status|download|remove` (`models.py`) manages those weights." gains: "It also
  names the setup steps that are missing. The app shows them in Settings, adds the packages on a
  click in an environment of its own, and takes a token for the one download (F67)."
- "Trust boundary & safety" gains: "Two tools reach the network, each on a click.
  `models_install` runs pip with a fixed package list, takes nothing from the request and runs
  only in a virtual environment. `models_download` hands an optional token to `huggingface_hub`
  for one call and keeps it in no file, log, job record or response."

`SECURITY.md`, a new paragraph after the first:

```
Selection setup (Settings › Object selection setup) reaches the network on two clicks. **Install**
runs pip in the app's own environment with a fixed list of packages; pip contacts the package
index it is configured for and sends its usual User-Agent (the versions of pip, Python and the
operating system). **Download** asks Hugging Face for the SAM 3 weights. A token pasted for it is
sent to Hugging Face as that download's authorization and is saved nowhere: not in a profile
file, a log, the job record, a response or the browser's storage. The app never accepts a licence
for you.
```

`docs/plans/UI-minimal.md`, the tools table's models row becomes:
``| `models_status`, `models_install`, `models_download`, `models_remove` | `token?` (download only) | `models.*` | status dict with `steps`, `install`, `restart`, `ready`; install, download and remove only on a click; a refused download is `{refused: true}` |``

`src/autoedit/segment/sam3.py`: `huggingface-cli login` becomes `hf auth login`, in the docstring
and in the error of `_ensure_model`. Nothing else there changes.

`docs/FEATURE_PLAN.md` (T7): the F67 row's status and a link to this spec. The decision row
becomes: "Selection setup in the app (F67). Answered on 2026-12-03: yes to both. The app installs
the SAM 3 packages on a click only into an environment of its own (a venv; pipx makes one) and
shows the command anywhere else. A pasted Hugging Face token serves the one download and is kept
nowhere. Open: one real setup on a machine without the packages, the owner's step O1", with this
spec as its evidence. The line "One real `autoedit models download` …" under "Things only the
owner can do" goes when O1 is done.

### The walk (T5)

Against fakes, in the Browser pane. Nothing here reaches the network, pip or the real cache.

A launcher in the session's scratch folder, never committed:

1. Copies `src/` to a frozen tree, puts it first on the path and asserts that `autoedit.__file__`
   lies in the copy.
2. Replaces `importlib.util.find_spec` for `torch`, `transformers` and `huggingface_hub` (missing
   until the fake pip "installs" them), `models._environment`, `models._pip` (prints a few lines
   with pauses, then succeeds or fails), `models._versions`, `models._hub` (a fake cache whose
   entry can hold the small files only; its `snapshot_download` succeeds for one known walk token
   and raises a class named `GatedRepoError` for anything else) and `segment.sam3_ready` (true
   when the fakes say so; no real model is loaded). It asserts that `models._pip` is the fake
   before it serves.
3. Reads the mode (environment, pip's outcome, a replaced package) from a small JSON file on each
   call, so states change without a restart.
4. Serves `create_app(paths.configs_dir(), local_only=True, profile=<an empty scratch folder>)`
   with uvicorn on a free port, its output in a log file.

States to walk, each with the list and the card read as text:

1. Fresh: the card says step 1 of 3; its link opens Settings with the section open.
2. Install: the size is on the page before the click; pip's lines show; Settings closed and
   opened again shows the step still running; then "Installed." and Download becomes enabled.
3. pip fails: its last lines show, and Install is there again.
4. A replaced package: "Close AutoEdit and open it again to go on.", Download disabled.
5. `shared`, `no-pip`, `frozen`: the sentence, the command and Copy, or the sentence alone. A
   direct `POST` of `models_install` ends as a failed job and the fake pip is not called.
6. Licence and token links: `href`, `target` and `rel` are read, not clicked (a click would reach
   the network).
7. Download with the field empty, then with a wrong token: the refusal text, no command in it,
   the field empty afterwards. With a cache entry that holds the small files only, step 3 still
   shows Download.
8. Download with the walk token: "Installed, 3.4 GB", the card says ready, Remove asks first.
9. Nothing missing but `sam3_ready` false: the "does not start" line and the card's.
10. The walk token is searched for in `localStorage`, `sessionStorage`, cookies, the IndexedDB
    list, the network log (it is in that one `POST` body and in no URL), the job's snapshot, the
    launcher's log and the profile folder. It is in none but the one body.
11. A stub edit ("Try a sample set") works in states 1, 2 and 7. In state 8 the finder is set to
    Stub first, so no real model loads.
12. Light, dark and 375 px for states 1, 5 and 7. The console stays clean.

## Tests

Tests 1 to 8, 17 and 18 in `tests/test_models.py`, 9 in `tests/test_packaging.py`, 10 to 15 in
`tests/test_tools_api.py`, 16 in `tests/test_app_modes.py`. The six tests of F14 stay. Their fake
hub takes `token=None`, `allow_patterns=None` and `ignore_patterns=None`, its revisions carry
`files` (objects with a `file_name`), and the refusal's assertion names `hf auth login`. F14's
`test_download_explains_a_gated_repo` now raises errors that carry a response with a status code
(401, 403 refused; a 404 whose text holds `401` is not) and the hub's three class names.

| # | Test | Asserts |
|---|---|---|
| 1 | `test_status_names_the_missing_steps_in_order` | Nothing installed: `["packages", "licence", "weights"]`. Packages but no weights: `["licence", "weights"]`. Weights but no torch: `["packages"]`. Weights, torch, Transformers and the hub but no torchvision: `["packages"]`. Weights but no hub: all three, since the cache cannot be read. All there: `[]`. A cache entry with the small files and no weights file is not `cached` and lists both steps, with its `size_bytes`. Every key of F14 is still there, and without the hub nothing is scanned |
| 2 | `test_install_plan_by_environment` | Venv with pip: `can`, `why == ""`. Venv without pip: `no-pip` and a command that starts with `uv pip install --python`. Not a venv: `shared` and `<python> -m pip install`. Frozen: `frozen` and an empty command. Each command ends with the four packages |
| 3 | `test_the_command_is_quoted_for_each_shell` | `_shell(…, windows=False)` and `_shell(…, windows=True)`, with a space in the Python's path: the path and every `>=` are quoted |
| 4 | `test_install_runs_pip_only_in_an_environment_of_its_own` | `shared`, `no-pip` and `frozen` raise `PermissionError` and the fake pip is not called. In a venv it is called once with exactly the fixed arguments, and every line reaches `say` |
| 5 | `test_a_failed_install_and_a_replaced_package` | A non-zero exit raises `RuntimeError` with pip's last five lines and no earlier one. A version that differs before and after gives `restart` and the name in `replaced`, and `status()["restart"]` is true. `_RESTART` is reset in `finally` |
| 6 | `test_download_passes_the_token_and_no_error_carries_it` | The token arrives as `token=`; none and `""` arrive as `None`. The hub's own `filter_repo_objects` (a copy of its rule where the hub is missing), given the patterns and ignores it was sent, keeps exactly the eight file names of section 3 from those and `sam3.pt`, `README.md`, `.gitattributes`, `sub/model.safetensors` and `onnx/config.json`. A gated error is `Refused`, a `PermissionError` that names `hf auth login` and the licence URL. An error text that holds the token comes back without it. With a token, every error is a new `RuntimeError` with no `__context__` or `__cause__`, a hub `PermissionError` included; so is `Refused`. A plain `PermissionError` from the hub without a token is not `Refused`. `os.environ` is unchanged |
| 7 | `test_cli_status_lists_the_steps` | With parts missing: the three `step:` lines in order, the command and both sizes in them. With nothing missing: `setup: nothing is missing` |
| 8 | `test_models_imports_stay_lazy` | Parsed with `ast`: every import at the top of `models.py` is in `sys.stdlib_module_names` |
| 9 | `test_the_sam_packages_are_the_projects` | `list(models.SAM_PACKAGES)` equals the `sam` extra of `pyproject.toml` |
| 10 | `test_models_install_takes_nothing_from_the_body` | A body with `packages`, `args` and `index_url` changes nothing: the fake pip gets the fixed arguments. The job's log holds pip's lines, the result has `restart` and `replaced`, and the tool is slow |
| 11 | `test_models_install_is_refused_outside_an_environment_of_its_own` | A failed job with the sentence; the fake pip is not called |
| 12 | `test_a_refused_download_names_no_terminal_command` | The result is `{"refused": True}`, and the whole snapshot holds none of `pip`, `login`, `huggingface-cli`, `hf auth`. A plain `PermissionError` from the hub is a failed job, not a refusal |
| 13 | `test_the_token_is_kept_nowhere` | With a scratch profile and a hub that both succeeds and fails with the token in its error: the token is in no response of the `POST`, no poll, the final snapshot, `vars()` of the `ToolJob`, no file under the profile folder, no value of `os.environ`, and nothing printed to stdout or stderr. The hub did receive it |
| 14 | `test_a_token_must_look_like_one` | A token that is not a string is a 400 whose text lacks the value. An inner space, a line break, a non-ASCII letter or 257 characters is a failed job with "That does not look like a Hugging Face token." and without the value, and the hub is not called. Spaces around a token are removed |
| 15 | `test_status_says_ready_only_when_sam3_would_start` | Nothing missing and a fake `sam3_ready` false: `ready` is false; true: true. With a step missing or a restart due the fake is not called |
| 16 | `test_selection_setup_shows_each_step_and_keeps_no_token` (`tests/js/selection_setup.cjs`) | For each status of section 6: the texts, and the size before any click. The command field and Copy where the app may not install. Both links' `href`, `target` and `rel`. Download sends `{token}`, the field is empty before the request resolves, and recording stand-ins for `localStorage` and `sessionStorage` saw no write. Both refusal texts hold no command. Done shows the size and Remove. The card's four lines. A list built again lets the one before go and empties its token field, and shows the end of the job; with the list in a closed sheet a toast says the end. Its stand-in for `replaceChildren` writes a `null` as text, as the DOM does, and no list holds a stray `null`, `undefined` or `false` |
| 17 | `test_environment_reads_this_python` | The real `_environment()`: `sys.prefix` unlike `sys.base_prefix` is a venv, alike is shared, `sys.frozen` or an empty `sys.executable` is frozen. Every value is put back in `finally` |
| 18 | `test_without_the_hub_the_error_names_the_command` | With `huggingface_hub` not importable, `_hub()` raises the sentence with `install_plan()`'s command, and in a frozen program the sentence without one |

## Acceptance checks

1. Both suites green: `PYTHONPATH=src python3 tests/run_all.py` and
   `PYTHONPATH=src .venv/bin/python tests/run_all.py`. Before T1, on 2026-12-03, they report
   `1466 passed, 0 failed, 4 skipped` and `1470 passed, 0 failed`. No edit to `src/` or `tests/`
   while a suite runs.
2. `autoedit run ./test-corpus <a scratch folder> --backend stub` completes with sidecars and a
   manifest. No tone report: nothing in tone, exposure or decode changes.
3. `python3 scripts/check_public_repo.py` passes, and a search for home-folder paths in the new
   and changed files finds none (the guard reads the index, so a new file is searched by hand
   until it is staged).
4. The walk: all twelve states, with the token found only in its one request body.
5. `autoedit models status` on the development machine, read-only: `setup: nothing is missing`
   in `.venv`. On the system Python it says the same and `backend "auto" would use: stub`. That
   is the case the `ready` key is for.
6. The Checker's report is clean, or its findings are fixed and checked again.
7. O1 is listed as open for the owner.

## Owner steps

| # | Step | Why only the owner |
|---|---|---|
| O1 | One real setup, on a machine or in a folder without the packages and the weights, with the owner's own Hugging Face account | It needs the account, the licence and about 5 GB of disk. It is the only place the real pip and the real hub library meet this code |

On the development Mac a scratch environment stands in for another machine and leaves the system
Python, `.venv` and the real cache alone. From the checkout:

```bash
TRY="$(mktemp -d)" && mkdir "$TRY/profile"
python3 -m venv "$TRY/env" && "$TRY/env/bin/pip" install '.[app]'
env -u HF_TOKEN HF_HOME="$TRY/hf" "$TRY/env/bin/autoedit" app --profile "$TRY/profile"
```

Then, in the app: Settings › Object selection setup, the three steps with a token made for this
test, and one edit of a thing you name. Afterwards:

```bash
grep -rIlE 'hf_[A-Za-z0-9]{30,}' "$TRY/profile" "$TRY/hf" | wc -l      # 0: the token is in no file
rm -rf "$TRY"
```

The search leaves `"$TRY/env"` out: AutoEdit and the hub library write no data there, and an
installed package ships a test file with a token-like placeholder (`transformers/testing_utils.py`),
which would count as 1.

Please note down: the size and the time pip reported; the size of `"$TRY/hf"` after the download
(about 3.4 GB is expected); whether the licence page opened in your browser from the desktop
window; whether access was granted at once; whether Hugging Face's pages match the app's words
("access token", the token page); the count above. A setup through the
README's pipx line on another computer also settles the pipx row of the decisions table. The token
can be deleted on Hugging Face afterwards. This step also closes the older open item, one real
gated download.

## Known limits and what is not verified

- **Sizes.** The package size is said on macOS only. Linux and Windows show "not measured" until
  someone measures them; F69's Windows and Linux checks are the natural place.
- **pipx.** Not installed on the development machine. That its venv has a working `python -m pip`,
  and that `pipx reinstall` drops packages added this way, is believed and not run.
- **Hugging Face's side.** The words of its licence and token pages, whether a read-only token is
  enough, how fast access is granted, and which files the repository holds were not looked up: no
  network was used for this spec. `models download` has never been run for real (F14's result
  says so). That a cache filled by `snapshot_download` with the three patterns loads offline is
  expected, because it holds the same eight files as today's; O1 is the proof.
- **The desktop window.** That a link with `target="_blank"` opens in the system browser was read
  in pywebview 6.2.1 (its default), not run. O1 notes it.
- **Windows.** The copied command is quoted for `cmd.exe`. PowerShell needs `& ` in front when
  the Python's path has a space. Unchecked, as the rest of the app on Windows (F69).
- **A venv without pip that uv did not make** gets a command that needs uv.
- **An Intel Mac** may have no torch wheel (from memory, not checked). Step 1 then fails with
  pip's own line.
- **Stopping.** There is no Cancel. Closing the app during an install can leave it half done;
  Install again is expected to finish it. Not tried.
- **During an install** that replaces a loaded package, an edit can fail for that one photo.
- **A pasted token** lives in the server's memory while the download runs, and after it in the hub
  library's cache of Xet connections, whose key holds the authorization header, until AutoEdit
  closes (read in 1.33.0). AutoEdit leaves that cache alone: it is the library's private state, and
  a release can rename it. Closing AutoEdit ends it, and the token can be deleted on Hugging Face.
  The page empties its field before the request leaves, and a list built again empties the field
  of the one before. A browser may offer to save a password field; that is the user's choice. After a download that stops, it is pasted
  again. What the hub library and its native Xet client write on their own was read, not traced:
  the client keeps log files in the hub's home folder, and on the development machine no file
  there, token files apart, holds a token-like string (counted, not read). O1's search covers it.
- **An empty token field** leaves the token to the hub library: this computer's own sign-in, which
  its `get_token()` may renew over the network first. An OAuth sign-in near its expiry is refreshed
  and written back to the token file, and with `HF_OIDC_RESOURCE` set a token is exchanged over
  OIDC (read in 1.33.0). AutoEdit calls none of it itself.
- **pip's index credentials.** If the user's pip configuration holds credentials for an index,
  pip sends them there, as it does for any install.
- **A Transformers too old for SAM 3** reads as installed. The `ready` line and `doctor` say so.

## Found on the way

1. **`huggingface-cli login` no longer works.** In the hub library on this machine (1.33.0 in
   `.venv`, read; 1.19.0 on the system Python has the same entry point) the command prints
   "deprecated and no longer works" and exits with 1. `models.py`, `doctor`, `segment/sam3.py`
   and the README all send the user to it. F67 changes them to `hf auth login`.
2. **Installed is not ready, and the card says ready.** On the system Python of the development
   machine all three packages and the weights are there, and SAM 3 does not start (a broken binary
   in a dependency). Today's card reads "Object selection ready" in that state. Hence `ready`.
3. **A forced "SAM 3" finder skips the setup.** With Region finder set to SAM 3 and no weights,
   `Sam3Segmenter._ensure_model` fetches them by itself when this computer has a token, and
   otherwise fails with terminal commands. F67 leaves this alone. A small follow-up could disable
   that radio until `ready`. Whether the app should ever download outside the Download button is
   a question for the owner's table.
4. **The README says "~850 MB".** The weights are 3.4 GB; 848 M is the parameter count. Fixed in
   the README text above.
5. **`APP_GUIDE.md` calls the LLM decider "the only network path".** Gemini suggestions and the
   editor's download exist. Fixed in the text above.
6. **`get_token()` is not a harmless bool.** In hub 1.33.0 it can refresh a token over the
   network and write the token file. `status` therefore never calls it.
7. **A stopped download reads as installed.** `status` calls any cache entry `cached`. The seven
   small files arrive in seconds, so a download that stops shows "Installed, 5 MB" and no way to
   go on. `segment.sam3_ready` already asks for a weights file; `status` now does too.
8. **`models download` takes the whole repository.** `snapshot_download` has no patterns today,
   and the 3.4 GB said everywhere is the size of the eight files Transformers loads. Section 3
   has what is known and what is not.

## Result (2026-12-03)

Built as specified, with the walk's one finding and the Checker's findings fixed or written down.
The owner answered both questions before the build (the table at the top).

**T1 and T2** (Sonnet, medium): the module, the tools and the command line, then the page. T1's
test 6 named `preprocessor_config.json` as the eighth file; the cache holds `vocab.json`, fixed.
**T3**, the docs, by the main session.

**The walk (T5).** All twelve states against the fakes, on a frozen copy, with nothing on the
network. One finding: a stray text "null" at the end of the list. `el()` drops a `null` child,
and the DOM's `replaceChildren` writes it as text. Fixed, and the node test's stand-in now does
what the DOM does. The walk token was in its one request body only: in no storage, cookie,
IndexedDB database, URL (70 read), job snapshot (13), server log (request lines only), launcher
log, profile file (none was written) or the hub's home folder. A stub preview took 833 ms while
an install ran. Light and dark at 375 px: no overflow, contrast at least 6.69, 44 px targets, a
clean console.

After the fixes, on a fresh copy: no stray text in the states read; with Settings closed during
an install a toast said the end and the card moved to step 2; with the list open, no toast; the
steady lines are no live regions; a list that was let go had its token field emptied; the
download passed `ignore_patterns` through the real tool path. The page's `visibilityState` read
"hidden" with the pane on screen, so the states were read through the DOM, not screenshots.

**T4, the Checker (Opus, high).** No MUST FIX.

- *SHOULD FIX, written down.* The hub library keys its cache of Xet connections by the URL and
  the authorization header, so a pasted token stays in AutoEdit's memory until it closes. Section
  7, the limits and `SECURITY.md` did not say so, nor that the library fetches its list of AI
  coding tools once a day, renews this computer's own sign-in behind an empty field, or that pip
  sends an index's credentials. All four are written down now; the main session confirmed the
  three of the hub library in its 1.33.0 source.
- *SHOULD FIX, fixed.* The real `_environment()` had no test: test 17.
- *NOTES, fixed.* The page's set of views grew with each list and kept its token field: a list let
  go now empties it. `raise … from None` kept the hub's error, and with it the request's headers,
  in `__context__`: the errors are raised outside the `except` block now. A refusal matched `401`
  or `403` anywhere in the text: the response's status now. pip ran with the start folder on the
  path: `-P`. Two errors in `segment/sam3.py` still sent the user to `pip install`: they name the
  setup now. `*.json` reached subfolders: `ignore_patterns` `*/*`. Steady lines were live regions:
  only what a job says is announced now. Test gaps: tests 1, 6 and 18, and F14's refusal test.
- *NOTE, left.* Chrome's console notes a password field outside a form. It is outside one on
  purpose: nothing is submitted.
- *Found while fixing.* A job that ended with Settings closed showed no toast, because a closed
  dialog keeps its content on the page. A list counts as shown only outside a closed dialog or
  section now; the node test and the walk both check it.

**Checks.** Both suites green: 1,484 passed with 4 skipped on the system Python and 1,488
passed on `.venv` (1,466 and 1,470 before F67). The four F67 test files: 42 passed on each.
The node test's three new assertions each fail on a copy with its fix taken out. A stub run of
`./test-corpus` edits both photos and writes sidecars and `run.json`. `autoedit models status`,
read-only: "setup: nothing is missing" on both Pythons; `auto` would use SAM 3 in `.venv` and the
stub on the system Python, the case `ready` is for. `check_public_repo.py` passes, and no new or
changed file holds a home-folder path.

**Owner.** O1 is open: one real setup with the owner's own Hugging Face account, as under "Owner
steps". The owner's table in `FEATURE_PLAN.md` also asks about the forced SAM 3 finder ("Found
on the way", item 3).
