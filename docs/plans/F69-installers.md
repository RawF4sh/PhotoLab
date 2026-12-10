# F69. Installers

Status: released in 0.3.0 (2026-12-09). Built without a build on 2026-12-04, in an unattended
run (see "Decisions taken without the owner" and "Result" at the end); first built by the job on
pull request 1 (2026-12-08); the release job builds the three and attaches them. Open: O2, D3,
O4, and Apple's programme before the README offers the `.dmg` to everyone (D1). Size L. Plan entry:
[FEATURE_PLAN.md](../FEATURE_PLAN.md), section F69.

## Goal

Installing AutoEdit needs Python and a terminal, also after [F64](F64-a-release-that-installs.md).
F69 makes one file per system that a person without Python can open:

- a `.dmg` for macOS on Apple Silicon,
- an installer for Windows,
- an AppImage for Linux.

Each brings its own Python and opens the desktop window. A build holds the core, the app and the
stub: no weights, no photo, no editor. SAM 3's packages come on first use, on the click that
[F67](F67-selection-setup.md) built, and the editor (LightCraft) as it does today. A job makes the
three files on the release tag, unsigned until the owner adds signing secrets.

No engine change. `configs/*.toml`, the pipeline order and the protected files of
`docs/AGENT_ROUTING.md` are untouched, and a stub export stays byte-identical.

## Decisions

### The owner's answers so far

1. **Platforms** (2026-11-22, [UI-minimal](UI-minimal.md)): macOS on Apple Silicon, Windows, Linux.
2. **SAM 3 and torch** (2026-11-22): not inside the installer. Downloaded on first use, from
   Settings, after the licence is accepted.
3. **Install on a click** (2026-12-03, F67): only into an environment of the app's own; the app
   never changes packages that other programs share. A pasted Hugging Face token is kept nowhere.
4. **The release** (2026-12-09): D1, unsigned first builds; D5, yes to bundling, with the
   notices file the build writes; D6, the name and publisher "AutoEdit" and the bundle
   identifier `io.github.rawf4sh.autoedit`; D9, the package index's own PyTorch, 5.6 GB on Linux.

Answer 3 named a frozen program among the places that show a command and install nothing. That
was F67's stand-in until this spec. Section 2 gives an installed app a folder of its own that
nothing else imports from, so the rule holds and the click works.

### For the owner

Each row has a default that the build takes if the owner says nothing more than "go".

| # | Decision | Recommended default | What it costs | What can go on without it |
|---|---|---|---|---|
| D1 | **Signing.** Pay, or hand out unsigned builds | Unsigned for the first builds and their testers. Pay for Apple's programme before the README offers the `.dmg` to everyone. Windows: unsigned for now | Apple Developer Program: USD 99 a year (from memory), identity check, and the certificate carries the legal name of whoever enrols; macOS and `codesign` show it. Unsigned on macOS is more than a warning: see "Found on the way", item 1. Windows: a paid signature still warns at first by Microsoft's own table, and Smart App Control refuses an unsigned program outright | Everything. Signing is switched on later by repository secrets (section 6), with no second design |
| D2 | **A yes to the build tool** on the development Mac | Yes: PyInstaller 6.22.3, its hooks package and certifi, with what they need (altgraph, macholib, `packaging`, `setuptools`), and the packages of `autoedit[app]`, from the package index into a scratch environment outside the checkout. Nothing system-wide, nothing in `.venv`. The job's two downloads for the AppImage run on the runner only | About 0.5 GB of scratch disk in all (the environment and the build's output), and one `pip install` | T1 (the product code, the launcher, the check, the tests) and the workflow file. Nothing can be built or measured on the Mac; the first build is then the job's, after the owner's push |
| D3 | **Who opens the Windows and the Linux build** | One person each, named by the owner. Linux on Ubuntu 24.04 or later, where D4's question bites | Their time: about 20 minutes with the checklist under "Owner steps" | The job's checks. Without a person the plan's "done when" stays open for that system; the file can go out marked "checked by the job only" |
| D4 | **The window on Linux** | Qt inside the AppImage (PySide6 with Qt WebEngine), with Chromium's sandbox off | An AppImage perhaps 150 MB larger (not measured), Qt's LGPL-3.0 in the notices, and a renderer that runs unsandboxed: it shows AutoEdit's own page only. Section 5 gives the two other ways: a browser tab in place of a window, or the system's WebKitGTK | macOS and Windows. The Linux leg builds the default |
| D5 | **Licences of what is bundled** | Yes to bundling, with a notices file made from the packages' own licence files | A build carries LibRaw (LGPL-2.1 or CDDL-1.0, inside rawpy), on Linux Qt (LGPL-3.0), PyInstaller's starter (GPL-2.0-or-later with an exception for built programs), certifi's list (MPL-2.0); everything else is MIT, BSD, Apache-2.0 or PSF. This is a reading of metadata, not a lawyer's review | Building and testing. Nothing is handed out before a yes |
| D6 | **Identifiers and names** | Name "AutoEdit". Publisher shown by the Windows installer: "AutoEdit". Bundle identifier: the homepage's domain of `pyproject.toml`, reversed, then `.autoedit`; or `io.github.<account>.autoedit` | Both identifiers are permanent once a build is out: macOS keys the window's storage and its folder permissions to the bundle identifier, Windows keys updates to the installer's AppId. The bundle identifier is visible on every user's Mac (in the app's `Info.plist` and in folder names under the user's Library), so a domain that carries a name puts that name there | T1 to T3 use the placeholder `org.example.autoedit`. No build is handed out before the identifier is set: changing it afterwards costs every user the window's stored state |
| D7 | **The icon** | A placeholder mark drawn by the build script, so no picture is committed (the public-repo guard refuses `.png`) | Nothing. Artwork of the owner's replaces it by one function | Everything |
| D8 | **Version and tag** | F64's open question (which number; PyPI or the release page only). The installers attach to that same release | Nothing new | Builds on a pull request and on demand. No release |
| D9 | **Which PyTorch the click takes on Windows and Linux** | What the package index serves by default, as F67 does for pipx | Windows: the default build has no GPU support. Linux: the default build brings NVIDIA's libraries, several GB, also where no NVIDIA card is (measured on 2026-12-08: 5.6 GB on disk, "Found on the way", item 15). A choice per hardware is a later feature | Everything |
| D10 | **Optional extras inside a build** | None: a build holds what the README's `pipx install "autoedit[app]"` holds | An installed app cannot add an extra later. So: no HEIC photos (`heif`), no fast blur path (`accel`: OpenCV, 125 MB on the Mac), no LLM decider (`llm`). `heif` also has a licence question, see "Found on the way", item 6 | Everything |
| D11 | **One real Install inside the built app on the Mac** | Yes, by the session, into a scratch cache: about 0.7 GB from the package index, then one SAM 3 edit with the weights this machine already has | Disk and a few minutes. It is the only local proof of section 2 | Section 2 is then proven by the job alone (`doctor` says ready), with no real edit |

### Taken without the owner

| Decision | Chosen | Reverse it by |
|---|---|---|
| The build tool | PyInstaller 6.22.3, one-folder mode, one spec file for the three systems (section 1) | Section 1's table: Briefcase is second |
| The wrappers | `hdiutil` for the `.dmg`; Inno Setup for a per-user Windows installer; `appimagetool` for the AppImage | WiX (also on the Windows runner) for an `.msi` |
| How torch arrives | The pip that Python itself ships, run by the build, into a folder of the app's own in the user's cache; the folder goes last on the import path; SAM 3 runs in the app's process, as today | Section 2's two fallbacks |
| Which pip | The wheel in the build Python's `ensurepip` (25.2 with Python 3.13.7): no download, no pin to keep | A pinned wheel fetched by the job |
| pip's flags in a build | F67's, with `--isolated --target <folder>.part --only-binary :all: --constraint <versions held>` in place of `--require-virtualenv` | Drop a flag |
| The user's pip configuration | Not read in a build (`--isolated`): the build's pip is the app's own tool, and an installed app asks the same index on every computer. F67's venv path still honours it | Drop `--isolated` |
| Versions the click takes | The ranges of the `sam` extra, held by the versions of what the build already has | Pin the SAM set too: resolve at build time with `pip install --dry-run --report` and add its versions to the constraints |
| Where the folder is | `<cache>/autoedit/packages/<tag>`, `<cache>` as the editor's (`XDG_CACHE_HOME` or `~/.cache`, on every system), `<tag>` like `cp313-darwin-arm64` | `paths._app_dir` |
| Order on the import path | What the build holds first, the folder last | Insert it first: the app's own numpy and Pillow would then change with what pip resolved |
| How much of Python and of each package a build holds | All of Python's library, and every package whole or not at all. What the wheel installs is held whole with its metadata, except the web view toolkits. What else the build environment holds (the build tools and what they need) is left out by name (sections 2 and 4) | Let PyInstaller's analysis decide: smaller, and SAM 3 fails on the first module AutoEdit never imports |
| Python for the builds | 3.13: the version SAM 3 runs on daily here | Another `python-version` in the job |
| What a build is made from | The built wheel `autoedit[app]` in a fresh environment, never the checkout or `.venv` | — |
| One program per system | No console twin on Windows. The same program answers `doctor`, `run`, `ui` and `models` for the job | A second `EXE(..., console=True)` in the spec file |
| The command line | New: `autoedit models install` and `autoedit app --self-test`, so the job can prove the install path and the window. F67 left `models install` out; its reason was a token on a command line, and this takes none | Remove the two |
| A start that fails | The trace goes to a log file, and a click that fails shows one message box | Drop `tell()` |
| Certificates | `SSL_CERT_FILE` points at certifi's list unless set: the editor's download uses `urllib`, which finds no certificates in a frozen program on a computer without Python | `truststore` |
| The configs a build reads | Its own. The launcher sets `AUTOEDIT_CONFIGS_DIR` unless set, so a `configs` folder in the start folder is not picked up | Drop the line |
| Names of the files | `AutoEdit-<version>-macos-arm64.dmg`, `-windows-x64-setup.exe`, `-linux-x86_64.AppImage`, each with a `.sha256` | — |
| Windows install | Per user, no administrator rights, into `%LOCALAPPDATA%\Programs\AutoEdit` | `PrivilegesRequired=admin` |
| Updates | None: no update check, no auto-update. A new version is a new download. UI-minimal lists auto-update as something that comes with installers, if ever; the plan's entry for F69 does not ask for it | A feature of its own |
| Uninstall | Removes the program only. The profile, the cache and the weights stay, and the README says where they are | An uninstall step that asks |
| Pins | Build tools by version in `installer/requirements.txt`; the job's two downloads by SHA-256, as `privacy.yml` pins Gitleaks; actions by commit, as `ci.yml` | `--require-hashes` with a compiled lock |
| When the job runs | On a pull request that touches the installer files, on demand, and on the tag | Tag only |
| Where things go | Sources in `installer/`, outputs in `build/installer/` (ignored). Not `packaging/`: the build script imports the library of that name | — |
| Oldest systems | macOS 14: measured in `.venv`, numpy's libraries ask for 14.0 and everything else a build holds, Python included, for 11.0. Windows 10 and 11, 64-bit. Linux x86-64 with glibc 2.35 | Older wheels or an older runner |
| Runners | `macos-15` (the oldest Apple Silicon image GitHub offers; read 2026-12-04), `windows-latest` (Windows Server 2025), `ubuntu-22.04` (the oldest Ubuntu image, for the lowest glibc) | Other labels in the job's matrix |

### Decisions taken without the owner (unattended run, 2026-12-04)

The owner was away and asked for the plan to be worked through without questions
(`docs/UNATTENDED_RUN.md`). Nothing was installed, downloaded, paid for or signed. Each owner
decision above stays open unless this table says what the run took in its place.

| Decision | What the run did | Reverse it by |
|---|---|---|
| D1 Signing | Unsigned, the default that needs no money. Signing stays off until the secrets of section 6 exist | Add the secrets |
| D2 The build tool | **Not installed**: an install is never done unattended. T2 (the first build on the Mac) did not run; nothing was frozen or measured | The owner's yes, then T2 as written |
| D3 Testers | Open | — |
| D4 The window on Linux | Qt inside the AppImage, the spec's default: `ROOTS` and the launcher's three Linux lines | Section 5's other two ways |
| D5 Bundling and notices | The build writes the notices file. Nothing is handed out, so the yes is still the owner's. Yes since 2026-12-09 | — |
| D6 Identifiers | `BUNDLE_ID` stays the placeholder `org.example.autoedit`, until the owner chose `io.github.rawf4sh.autoedit` on 2026-12-09. The Windows installer's `AppId` is a GUID made once with `uuid.uuid4()`: it names nothing and no one | Set `BUNDLE_ID` before any build is handed out; a new GUID before the first one is |
| D7 Icon | The placeholder drawn by `build.icons()` | Replace `icons()` |
| D8 Version and tag | Open (F64) | — |
| D9 Which PyTorch | What the index serves by default | A per-hardware index, a feature of its own |
| D10 Extras in a build | None | Add an extra to `ROOTS` in `installer/build.py` |
| D11 A real Install in the built app | **Not done**: no build exists, and it downloads about 0.7 GB | T3 after D2 |
| `release.yml` | **Not changed.** The installers workflow runs on a pull request that touches its files and by hand, not on the tag. A job that has never run would stop the owner's first release, the wheel included (R1 to R9), and D1, D5 and D6 come before anything is handed out | Add the `installers` job, `needs: installers` and the `files:` lines of section 6 to `release.yml` |
| README's Download part and APP_GUIDE's "Installed app" | **Held** until a release carries the files: today they would describe downloads that do not exist. Written on 2026-12-09 for 0.3.0, with the `.dmg` for testers until it is signed (D1) | Paste the texts under "The docs (T5)" |
| Signing in the job | The job reads whether a secret is set (`SIGN_MACOS`, `SIGN_WINDOWS`), never the secret, at job level. The certificate and the notary key reach only the step that imports them, and the certificate file is deleted after the import | Map the secrets at job level, as first written |
| Replacing a packages folder | Moved aside first, then the new one put in place, then the old one deleted. Deleted in place, a folder whose library Windows holds would stop half way and read as installed; moved aside, a refused move loses nothing. Test 2 has the case | Delete in place, as first written |
| The actions' commits | `checkout` and `setup-python` as in `ci.yml`; `upload-artifact` and `download-artifact` at their `v4` commits, read from GitHub's API on 2026-12-04. The two AppImage checksums were read again there and match section 5 | Other commits |

## Design

### 1. The build tool

What is needed: a program with its own Python that opens a pywebview window over a uvicorn
server, with numpy, Pillow, pydantic and rawpy, on three systems; and a way for torch to arrive
later. Facts were read on 2026-12-04 in each project's documentation; "from memory" marks what
was not.

| Tool | What it makes | The web view | Cost |
|---|---|---|---|
| **PyInstaller 6.22.3** | A folder with the program on the system it runs on (it does not build for another system); an `.app` on macOS. The `.dmg`, the installer and the AppImage are three thin wrappers | The route pywebview documents; pywebview ships its own PyInstaller hook, and the Qt hooks are PyInstaller's | A frozen import model: what the analysis does not see is missing, and the first sign is a failing import on a user's machine. Section 4 answers it with a check and by running the built program in the job. Unsigned PyInstaller programs are a known target of false alarms from Windows virus scanners (from memory). Signing steps are written by hand, about 15 lines |
| Briefcase 0.4.7 | `.dmg`, an `.msi`, and Linux packages per distribution version on the system's Python. Signing and notarisation are built in | Its documentation discourages AppImages for distribution and says binary wheels and WebKit2 apps do not work in them | The AppImage the plan asks for is the one thing it does not deliver. Linux would become a `.deb` and an `.rpm` per distribution version. A `[tool.briefcase]` layout to keep |
| Nuitka | A compiled program | No documented pywebview route | Long compiles (tens of minutes per system, from memory) for no gain here |
| cx_Freeze | Makes `.msi`, `.dmg` and AppImage itself | Little pywebview practice to lean on (from memory) | The Windows build nobody here can test would rest on the least trodden path |
| py2app | macOS only | What pywebview's guide names for macOS | A second tool beside the one for Windows and Linux |
| PyApp | A starter that unpacks a real Python and installs the project on first run | The window would run as "python" | A Rust toolchain, a first start that needs the network, and bundle, Dock name and permissions by hand (from memory) |
| Tauri, Electron | — | — | Rejected in UI-minimal: a second language and toolchain |

**Recommended: PyInstaller.** It is the path pywebview documents, it has the most prior art for
the Windows build that nobody here can test, it is one tool for three systems, and it is the only
candidate that makes an AppImage with a web view. UI-minimal already named it.

Costs, as far as they can be known before a build:

- **Size.** Measured parts on the Mac: the 27 distributions of `autoedit[app]` are 83 MB without
  compiled caches; Python's own library is 9.6 MB of source in 531 files without tests, Tk and
  IDLE, its extension modules 20.8 MB and its core library 13.4 MB as two-architecture files,
  about half of that for Apple Silicon alone. Estimate: about 110 MB unpacked and half of that
  as a `.dmg`. Windows has no pyobjc (33 MB less). Linux adds Qt: PySide6's two wheels are
  84.6 MB and 59.4 MB compressed. T2 measures the Mac; the job prints the other two. If a build
  is too large, the packages' own `tests` folders are the first thing to leave out (a `filter=`
  for `collect_submodules`, an `excludes=` for `collect_data_files`). Measured by the job on
  2026-12-08: the `.dmg` 40.9 MB, the Windows installer 34.5 MB, the AppImage 264.7 MB, which
  carries Qt (its file system is 36 % of 703 MB unpacked).
- **Upkeep.** One spec file, one build script, one launcher, one Inno Setup script, one workflow:
  about 450 lines. A new PyInstaller release arrives by a commit.
- **CI time.** Estimated 6 to 10 minutes per system for the build and its checks; the leg that
  takes the SAM 3 packages adds 3 to 10. The repository is public, so runner time is free.
  Measured on 2026-12-08: 2.5 to 3.6 minutes per system, the packages leg included.

### 2. How an installed app takes torch

F67 installs the `sam` extra into the Python environment the app runs in. A frozen program has
none: no `python -m pip`, no site-packages to write to, and inside a signed bundle nothing may
change.

Three ways were weighed.

| Way | For | Against |
|---|---|---|
| **A folder of the app's own, filled by pip, imported in the app's process** (chosen) | F67's step, button and words stay as they are. `segment/sam3.py`, `status()`, the token's path and the model kept in memory are untouched. The owner hands out nothing but the app: every package comes from the index to the user | The frozen Python must look whole to torch and Transformers (below). pip runs inside a frozen program |
| A ready-made archive of the packages per system on the release page, fetched like the editor with a pinned SHA-256 | No pip in the build. The set is exactly what the job tested | The owner becomes the distributor of torch and, on Linux, of NVIDIA's libraries, whose terms are not the usual open ones. A release file may not exceed 2 GiB, which the Linux set does. Three more files per release |
| SAM 3 in a worker process on a standalone Python fetched on the click | torch never meets the frozen program | A worker protocol, a second place for `status` and `download`, a second Python to pin and keep current, and two ways to run SAM 3 to test for ever |

**The mechanism.**

1. **The folder** is `<cache>/autoedit/packages/<tag>`. `<cache>` is the editor's root
   (`web/lightcraft.py::release_dir`): `XDG_CACHE_HOME`, else `~/.cache`, on every system. `<tag>`
   names the Python and the machine, for example `cp313-darwin-arm64`, so a later build on another
   Python finds step 1 open again and the weights still there, as `pipx reinstall` does in F67.
   Nothing but AutoEdit imports from this folder: it is the installed app's environment of its own.
2. **pip.** A build carries the wheel of pip that its Python ships in `ensurepip`, as one file.
   `models._pip` starts the program itself with `--pip`, and the launcher answers by putting that
   wheel on the path and running pip as `python -m pip` would (`runpy`). This is how
   `python -m venv` installs pip. The page cannot reach it: `models_install` still takes nothing
   from a request.
3. **The install.** pip gets `install --isolated --target <folder>.part --only-binary :all:
   --constraint <constraints.txt>`, then F67's flags and the four packages.
   - `--only-binary :all:` means wheels only. pip then never starts "python" to build a package,
     and the program is not one.
   - `constraints.txt` is written at build time: the name and version of every distribution the
     build holds. `--target` makes pip install every dependency again, also numpy and Pillow; the
     constraints make those copies the versions the build already has. The build's copy is the
     one imported, and the build carries its metadata too, so what Transformers reads about numpy
     is true of the numpy that runs. The copies in the folder are never used.
   - The folder is published whole or not at all: pip fills `<folder>.part`, and only a clean
     exit renames it, as the editor's install does. A stopped install leaves no half folder.
   - pip's own command wrappers (`bin/`) are removed: they would start AutoEdit.
4. **The import path.** The launcher appends the folder to `sys.path` when it exists, and so does
   `install()` after the rename. Appended, not inserted: what the build holds stays first, so
   numpy, Pillow and everything else AutoEdit runs on are the build's own before and after the
   click, and a stub export does not change. `sys.path.append`, not `site.addsitedir`: no `.pth`
   file in the folder is run.
5. **No restart** after a first install: nothing that was importable changed. A restart is asked
   only when a folder from before was replaced.

**What stays as it is.** `status()`, `sam3_ready()`, `download(token)`, `remove()`, the token
rules and `Sam3Segmenter` run unchanged, in the app's process. On the page nothing changes:
`install_plan()` answers `can: true` in a build, and `packagesStep` then shows F67's text and
**Install**.

| `why` | Environment | Step 1 shows |
|---|---|---|
| `""` | A venv with pip (F67) | **Install** |
| `""` | New: a frozen program that carries pip's wheel, which is what an installer build is | **Install**, the same text |
| `"shared"`, `"no-pip"` | As F67 | The command and **Copy** |
| `"frozen"` | A frozen program without the wheel | "This build of AutoEdit cannot add packages." |

In a terminal, a build names the app's step where F67 names a command: `models status` prints
"step: packages (…): Settings › Object selection setup in the app adds them", and the two other
messages follow (`install_hint()` below).

**The invariants.**

- *SAM and torch stay in `segment/sam3.py`.* No new import of either anywhere. The launcher and
  `models.py` handle a folder and a subprocess. `models.py` still imports only the standard
  library at the top (F67's test 8 holds it).
- *The stub runs with no GPU and no network.* A build holds no torch and needs none: the job runs
  a stub batch in the built program before any package arrives.
- *Weights are never bundled.* They stay in the Hugging Face cache, by F67's Download. The
  contents check refuses a weights file in a build.
- *The LLM path is off by default and degrades safely.* A build holds no `anthropic` (D10), so
  that path falls back to the rules, as with a missing package anywhere.

**Why "whole".** Code that arrives later asks more of Python than AutoEdit does. Measured in the
development `.venv`: importing the SAM 3 classes with torchvision, accelerate and the hub loads
190 standard-library modules where the app's own imports load 166. Of the 190, the app never
loads 29, among them `unittest`, `tarfile`, `pydoc`, `cProfile`, `gzip`, `mmap` and `pkgutil`. Of
the 144 numpy modules that import loads, AutoEdit loads 86. A build that held only what AutoEdit imports would
fail on the first of these, on a user's machine. So a build holds all of Python's library and
every package whole (section 4). Nothing in torch, Transformers, accelerate, the hub, tokenizers,
safetensors, sympy, networkx or numpy asks whether the program is frozen (searched in `.venv`).

**Why "or not at all".** Python looks for a package's submodules only where it found the package.
Half a package in a build would hide the whole copy that the click fetches, and the missing half
would fail to import. The build environment holds such candidates beside the wheel: PyInstaller
needs `packaging` and `setuptools`; Transformers needs the first and torch the second; and
`autoedit[app]` on macOS and Windows needs neither. So the spec file leaves out by name everything the environment
holds that the wheel did not install (`build.strangers()`: 40 names in the development
environment), and the copies the click fetches are the ones imported. On Linux QtPy needs
`packaging`; there it is part of the build and held whole.

**What ran before this spec.** `models.py` as below, against stand-ins, on both Pythons. The
launcher's `--pip` path with the real pip 25.2 from Python's own wheel, offline: it printed its
version, and `debug --verbose` listed 1,379 tags, `cp313-cp313-macosx_14_0_arm64` among them,
which is the tag of torch's wheel for the Mac. The launcher's normal path, as the job's smoke
step runs it (section 6), on the system Python: `doctor`, a stub batch on one worker and on two,
the page from `ui --no-open`, pip's tags; the step ended with exit 0 under the shell options
GitHub uses. Not run: any of it inside a frozen program.

**What the first builds have to prove.** Each has its proof and a first remedy. A task that fails
its check twice goes back to the Planner (`docs/AGENT_ROUTING.md`), with the fallback named here.

| # | Risk | Proof | First remedy | Fallback |
|---|---|---|---|---|
| R1 | torch or Transformers fails to import in the frozen program | D11 on the Mac: Install, then `doctor` says "sam3 backend: ready", then one real edit. The job's packages leg on Windows and Linux | Add the module or package it names to the spec file | The worker on a standalone Python |
| R2 | pip misbehaves inside the frozen program (tags, `sysconfig`, compiling) | `AutoEdit --pip debug --verbose` in the job lists the system's tags; the packages leg | The message names it | The ready-made archive |
| R3 | Windows: a windowed program's output does not reach a pipe, so pip's lines and the job's `doctor` are empty | The job reads `doctor` from the pipe, else from the log file; the packages leg shows pip's lines | A console twin of the program for `_pip` and the job, started without a console window | — |
| R4 | Windows: PyInstaller narrows the folders Windows searches for libraries, and torch's own do not load | The packages leg on Windows | `ctypes.windll.kernel32.SetDllDirectoryW(None)` in the launcher | The worker |
| R5 | macOS, signed builds only: the hardened runtime refuses libraries signed by others | The first signed build, same proof as R1 | The two entitlements of section 6 are there from the first signed build | — |
| R6 | Linux: Qt's window does not start (missing X11 library, the sandbox, no graphics card) | The job's window self-test under `xvfb`; the person on Ubuntu | Install the library on the runner so that it is bundled; D4 | The browser tab (section 5) |
| R7 | macOS reports 10.16 to the program and pip then starts "python" to ask again | Read in pip's source; cannot be seen before a build | Already in: `_pip` sets `SYSTEM_VERSION_COMPAT=0` for the pip it starts | — |
| R8 | Windows: the folder cannot be renamed right after pip wrote it, because a virus scanner still reads the new files | The packages leg on Windows | Try the rename again for a few seconds before giving up | — |
| R9 | A package held whole has a hole: PyInstaller skips a subpackage that fails to import while it is collected | T2 reads every "Failed to collect submodules" line of the build's log; R1's proof | Name the missing modules in the spec file | — |

**The module.** `src/autoedit/models.py`: everything not shown stays. This ran against stand-ins
on both Pythons.

```python
_RESTART = False                 # an install in this process replaced a package it may have loaded
# An installer build (F69) has no Python environment to install into. It carries two files beside
# the code: the wheel of pip that its Python came with, and the versions of everything it holds.
_BUILD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_build")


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
        had = os.path.isdir(folder)
        shutil.rmtree(folder, ignore_errors=True)
        shutil.rmtree(os.path.join(part, "bin"), ignore_errors=True)   # command wrappers: they would start AutoEdit
        try:
            os.replace(part, folder)                 # as web/lightcraft.py publishes its folder
        except OSError:
            # ponytail: Windows keeps a loaded library's file; a restart frees it
            raise RuntimeError("The packages are downloaded, but the ones from before are in use. "
                               "Close AutoEdit, open it again and choose Install once more.") from None
        use_packages()
        _RESTART = _RESTART or had                   # code of the folder from before may be loaded
    importlib.invalidate_caches()
    after = _versions()
    # ... unchanged from here: `replaced`, the failure message, the return value
```

`src/autoedit/cli.py`, four changes, all run in the prototype:

- `models status`: the packages line ends with `models.install_hint()`.
- `doctor`: the hint after "Transformers>=5.12 w/ SAM 3 missing" becomes `models.install_hint()[2:]`.
- A new `models install`: `out = models.install(print)`, then "the SAM 3 packages are installed",
  with "; close AutoEdit and open it again" when `out["restart"]`. It sits in the existing `try`,
  so a refusal prints its sentence and exits 2.
- `app --self-test` (section 3).

### 3. The launcher

`installer/launcher.py` is what PyInstaller freezes. It is not part of the package and is never
imported by it. Everything in it is something a frozen program lacks and a Python environment
has. The first and third functions and the `--pip` branch ran in the prototype; `tell()` did not.

```python
"""What an installed AutoEdit starts: the entry of the installer builds (F69).

Not part of the package and never imported by it. PyInstaller freezes this file; everything it
does is what a frozen program lacks and a Python environment has.
"""

import multiprocessing
import os
import sys


def log_path() -> str:
    cache = os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache")
    return os.path.join(cache, "autoedit", "app.log")


def streams() -> None:
    """A windowed program on Windows has no output streams, and uvicorn and print() write to them.
    They go to a log file then: the last start only. A stream that is there never fails on a
    letter its encoding lacks (a pipe on Windows is cp1252, and `doctor` prints an arrow)."""
    if sys.stdout is None or sys.stderr is None:
        os.makedirs(os.path.dirname(log_path()), exist_ok=True)
        log = open(log_path(), "w", encoding="utf-8", errors="replace", buffering=1)
        sys.stdout, sys.stderr = sys.stdout or log, sys.stderr or log
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")


def tell(text: str) -> None:
    """One message box: a windowed program that fails to start would otherwise show nothing."""
    import subprocess

    try:
        if sys.platform == "win32":
            import ctypes

            ctypes.windll.user32.MessageBoxW(None, text, "AutoEdit", 0x10)
        elif sys.platform == "darwin":
            subprocess.run(["osascript", "-e", "on run argv", "-e", 'display alert "AutoEdit" message (item 1 of argv)',
                            "-e", "end run", text], timeout=120)
        else:
            subprocess.run(["zenity", "--error", "--title=AutoEdit", "--no-markup", "--text", text], timeout=120)
    except Exception:
        pass                     # no way to show it: the log has it


def main() -> int:
    multiprocessing.freeze_support()             # batch workers start this same program
    streams()
    from autoedit import models

    if sys.argv[1:2] == ["--pip"]:               # models._pip: this build's `python -m pip`
        import runpy

        del sys.argv[1]
        sys.path.insert(0, models.build_file("pip-*.whl"))
        runpy.run_module("pip", run_name="__main__", alter_sys=True)
        return 0
    import certifi

    # urllib finds no certificates in a frozen program on a computer without Python.
    os.environ.setdefault("SSL_CERT_FILE", certifi.where())
    # The packaged configs, not a `configs` folder that happens to lie where the program was started.
    os.environ.setdefault("AUTOEDIT_CONFIGS_DIR", os.path.join(os.path.dirname(os.path.abspath(models.__file__)), "configs"))
    if sys.platform.startswith("linux"):
        os.environ.setdefault("PYWEBVIEW_GUI", "qt")
        os.environ.setdefault("QT_API", "pyside6")
        # The window shows AutoEdit's own page only. Chromium's sandbox needs a system profile
        # that a program in an AppImage cannot bring (Ubuntu 23.10 and later refuse it). D4.
        os.environ.setdefault("QTWEBENGINE_DISABLE_SANDBOX", "1")
    models.use_packages()
    from autoedit import cli

    try:
        return cli.main(sys.argv[1:] or ["app"])
    except Exception as exc:
        import traceback

        traceback.print_exc()
        if not sys.argv[1:]:                     # started by a click: say it where it can be seen
            tell(f"AutoEdit could not start.\n\n{exc}\n\nDetails: {log_path()}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
```

Notes:

- **No arguments opens the window.** With arguments the program is `autoedit`: `doctor`,
  `run … --backend stub`, `ui --no-open` and `models status` work in it. The job uses that. On
  Windows a windowed program prints nothing to a console that it was not given, so this is for
  the job and for a pipe, not a promise to users; the command line stays pipx.
- **A second start** on Windows and Linux fails on the busy port. The message box then shows the
  app's own sentence ("AutoEdit's local port … is busy. Close the other window or service and try
  again."). macOS brings the first window forward by itself.
- **`--pip` is no new door.** It runs pip as the user who started the program, as any Python
  does. Nothing on the page or in the API reaches it.

**The window self-test.** `autoedit app --self-test` opens the window without the close question,
closes it when pywebview reports the page loaded, and exits 0; a window that never loads ends
after 90 seconds with exit 1. `web/desktop.py`, run in the prototype with a stand-in for pywebview:

```python
SELF_TEST_SECONDS = 90


def run(configs_dir: str, profile: str | None = None, debug: bool = False, self_test: bool = False) -> bool:
    """Open the window and serve it until it closes. `self_test` is the installer job's proof that
    a window opens on a system: it shows the page, closes by itself and answers whether it loaded."""
    # ... unchanged: the import, the port, the server ...
    from . import service
    previous_picker, loaded, watchdog = service.NATIVE_PICKER, [], None
    try:
        # ... unchanged: the picker and ALLOW_DOWNLOADS ...
        window = webview.create_window("AutoEdit", url, width=1280, height=820, min_size=(900, 600),
                                       confirm_close=not self_test)   # a running batch would be lost
        if self_test:
            def close():
                loaded.append(True)
                window.destroy()
            window.events.loaded += close
            watchdog = threading.Timer(SELF_TEST_SECONDS, os._exit, [1])   # a window that never loads
            watchdog.daemon = True
            watchdog.start()
        webview.start(debug=debug, private_mode=False)
    finally:
        service.NATIVE_PICKER = previous_picker
        if watchdog is not None:
            watchdog.cancel()
            watchdog.join(timeout=5)
        server.should_exit = True
        thread.join(timeout=5)
    return bool(loaded) or not self_test
```

`_cmd_app` passes `self_test=args.self_test` and returns `0 if ok else 1`. The self-test proves
that a window opened and the page's document loaded. It does not prove that the page's scripts
ran or that a person can use it: the persons' checks do.

### 4. What a build holds, and the check that lists it

**Holds:**

- Python 3.13 with all of its own library, except Tk, IDLE, `turtle`, `ensurepip` and `venv`.
- What the wheel `autoedit[app]` installs: AutoEdit and, on the Mac, 27 more distributions,
  83 MB (numpy, Pillow, pydantic, fastapi, uvicorn, starlette, pywebview, rawpy, tifffile and
  what they need). And certifi, for its list of certificate authorities. Each is held whole,
  with its metadata, except the web view toolkits, which PyInstaller's own hooks collect (all of
  Qt would be 0.6 GB).
- AutoEdit's own data files: every file `tests/test_packaging.py::data_files()` lists.
- Three files made for the build: `autoedit/_build/constraints.txt`, pip's wheel beside it
  (1.75 MB), and `THIRD-PARTY-NOTICES.txt` (240,000 characters on the Mac: a short preface, then
  every distribution's own licence files).
- The icon. On Linux, Qt.

**Never holds:** torch, torchvision, Transformers, accelerate, the hub, tokenizers, safetensors;
`anthropic`, OpenCV, scipy, Tk, pytest, PyInstaller itself; model weights; a photo or RAW file;
the editor or any `.wasm` file. "Try a sample set" needs no bundled photo: `web/sample.py` draws
its three pictures. And nothing by halves: whatever else the build environment holds is left out
by name (section 2, "or not at all").

**The list.** PyInstaller keeps pure-Python modules inside the program file, so a walk of the
build's folder does not see them. The spec file therefore writes `build/installer/contents.txt`
from PyInstaller's own tables: one name per line for everything that goes in, a dotted name for a
module and a path for a file. `scripts/check_build.py` reads that list and also walks the built
folder, for what was added after PyInstaller ran. It prints the top-level names with their counts
and exits 1 on a problem. `FORBIDDEN` is also in the spec file's `excludes`, so the list a build
is made with is the list it is checked against. This is the test the plan asks for: it runs on every
build, and `tests/test_build_contents.py` runs its rules on made-up lists in both suites.

`scripts/check_build.py`, run in the prototype (standard library only):

```python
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
```

A photo suffix inside a package (a test picture in some dependency) would stop the first real
build. That is intended: the Builder looks at the file and either leaves the package's tests out
or adds a pattern to `ALLOWED` with its reason.

**The spec file.** `installer/autoedit.spec`. It parses, and its helpers ran; PyInstaller itself
did not run it.

```python
# One PyInstaller spec for the three systems (F69). Run by installer/build.py, never by hand.
import importlib.util
import os
import sys

sys.path[:0] = [SPECPATH, os.path.join(SPECPATH, os.pardir, "scripts")]
import build                                    # installer/build.py
from check_build import FORBIDDEN
from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs, collect_submodules, copy_metadata

datas, binaries, hidden = [], [], []
for dist, names in build.whole():               # a package the build holds, it holds whole, with its
    datas += copy_metadata(dist)                # metadata: SAM 3's packages arrive later and ask for
    for name in names:                          # more of numpy and Pillow than AutoEdit does
        hidden += collect_submodules(name, on_error="warn")
        datas += collect_data_files(name)
        binaries += collect_dynamic_libs(name)
for name in sorted(sys.stdlib_module_names - build.NO_STDLIB):      # the same for Python's own library
    found = importlib.util.find_spec(name)      # None: not on this system (`winreg` on macOS)
    if found is not None:                       # a plain module is only named: collecting would import it, and `antigravity` opens a browser
        hidden += collect_submodules(name, on_error="warn") if found.submodule_search_locations else [name]
datas += [(str(build.HELD / "constraints.txt"), "autoedit/_build"), (build.pip_wheel(), "autoedit/_build"),
          (str(build.HELD / "THIRD-PARTY-NOTICES.txt"), ".")]

a = Analysis([os.path.join(SPECPATH, "launcher.py")], datas=datas, binaries=binaries, hiddenimports=hidden,
             excludes=[*FORBIDDEN, *build.strangers()])
# What the build holds, for scripts/check_build.py: modules live inside the program file, where
# no walk of the folder sees them.
names = [n for n, _, _ in a.pure] + [n.replace(os.sep, "/") for n, _, _ in [*a.binaries, *a.datas]]
(build.OUT / "contents.txt").write_text("\n".join(sorted(set(names))) + "\n", encoding="utf-8")

mac, identity = sys.platform == "darwin", os.environ.get("CODESIGN_IDENTITY") or None   # unset: ad hoc on macOS
signing = dict(codesign_identity=identity, entitlements_file=str(build.HELD / "entitlements.plist") if identity else None)
exe = EXE(PYZ(a.pure), a.scripts, [], exclude_binaries=True, name=build.NAME, console=False,
          icon=str(build.HELD / "icon.ico") if sys.platform == "win32" else None,
          target_arch="arm64" if mac else None, **signing)
coll = COLLECT(exe, a.binaries, a.datas, name=build.NAME)
if mac:
    BUNDLE(coll, name=build.NAME + ".app", icon=str(build.HELD / "icon.icns"), bundle_identifier=build.BUNDLE_ID,
           version=build.version(), info_plist=build.INFO_PLIST, **signing)
```

Two things in it come from PyInstaller's source, read 2026-12-04:

- `collect_submodules` imports a plain module to see whether it exists, and imports every
  subpackage of a package, each in a process of its own. So the loop over Python's library asks
  `find_spec` first and only names a plain module. Python 3.13.7 on the Mac lists 290 names;
  without the eight of `NO_STDLIB` they are 27 packages, 247 plain modules and 8 that this
  system lacks. `antigravity` is one of the plain ones.
- A subpackage that fails to import contributes nothing, and by default only the first failure
  is reported. `on_error="warn"` reports each (R9).

### 5. One build per system

`installer/build.py` does both steps on the system it runs on. `freeze` makes the program and
runs the contents check; `wrap` makes the file to hand out and its SHA-256. The job runs the
built program between the two. The development Mac and the job run the same script.

Run in the prototype, against the development environment: `closure`, `modules`, `whole`,
`strangers`, `notices`, `icons`, `prepare`, `pip_wheel` (28 distributions held with certifi, 21
of them collected whole, 40 names left out, the three icon files written by Pillow). Not run:
`freeze` and `wrap`.

```python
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
NAME = "AutoEdit"
BUNDLE_ID = "…"                         # the owner's decision D6: permanent once a build is out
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
    out.with_name(out.name + ".sha256").write_text(f"{digest}  {out.name}\n", encoding="utf-8")
    print(f"{out.name}  {out.stat().st_size / 1e6:.1f} MB  sha256 {digest}")
    return 0


if __name__ == "__main__":
    sys.exit({"freeze": freeze, "wrap": wrap}[sys.argv[1]]() if sys.argv[1:] else print(__doc__) or 2)
```

`installer/requirements.txt`, what a build environment holds beside the wheel. The versions are
the newest on the package index on 2026-12-04. `PySide6` itself is in the list because
pywebview's `pyside6` extra names it, and `closure()` follows that extra:

```
# What a build environment holds beside the wheel `autoedit[app]` (F69). Pinned: a new release of
# a build tool arrives by a commit, not by itself.
pyinstaller==6.22.3
pyinstaller-hooks-contrib==2026.10
certifi==2026.11.20
# Linux: the window's own web view, inside the AppImage (pywebview's Qt backend).
PySide6==6.12.1 ; sys_platform == "linux"
PySide6-Essentials==6.12.1 ; sys_platform == "linux"
PySide6-Addons==6.12.1 ; sys_platform == "linux"
shiboken6==6.12.1 ; sys_platform == "linux"
QtPy==2.4.3 ; sys_platform == "linux"
```

**macOS.** The `.app`, then a `.dmg` with the app and a link to Applications, made with `hdiutil`,
which macOS has. Apple Silicon only (`target_arch="arm64"`): torch has no wheel for Intel Macs.
Without an identity PyInstaller signs ad hoc, which Apple Silicon needs to run code at all. macOS
14 or later. The window's storage belongs to the bundle identifier, so a user who moves from
`pipx` to the installed app keeps the profile and starts with fresh window storage.

**Windows.** PyInstaller's folder, then Inno Setup (`installer/windows.iss`, not run). Inno Setup
6.7.1 is on the Windows runner's image (read 2026-12-04), so the job downloads nothing. The
window is Edge WebView2 through pywebview; Windows 11 brings its runtime. The uninstaller removes
the program folder only.

```
; The Windows installer (F69). Built by installer/build.py with Inno Setup: per user, no administrator.
#define AppName "AutoEdit"
[Setup]
; Never change this id: Windows knows an installed AutoEdit by it, and an update replaces by it.
AppId={{<a GUID made once at T4 with uuid.uuid4(), then never changed>}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=AutoEdit
PrivilegesRequired=lowest
DefaultDirName={autopf}\{#AppName}
DisableProgramGroupPage=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir={#OutputDir}
OutputBaseFilename={#OutputName}
SetupIconFile={#IconFile}
UninstallDisplayIcon={app}\{#AppName}.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Files]
Source: "{#Source}\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppName}.exe"

[Run]
Filename: "{app}\{#AppName}.exe"; Description: "Open {#AppName}"; Flags: nowait postinstall skipifsilent
```

**Linux.** PyInstaller's folder becomes an AppDir (an `AppRun` script, a desktop file, the icon),
and `appimagetool` makes the AppImage. The job fetches `appimagetool` and the runtime file from
their GitHub releases and checks both against pinned SHA-256 values; the runtime is passed with
`--runtime-file`, since the tool would otherwise fetch an unpinned one while building. The
runtime is statically linked, so its project says `libfuse2` is no longer needed. A downloaded
AppImage must be made executable before it opens.

| File | Release | Bytes | SHA-256 |
|---|---|---|---|
| `appimagetool-x86_64.AppImage` of `AppImage/appimagetool` | `1.9.1` | 15,092,216 | `ed4ce84f0d9caff66f50bcca6ff6f35aae54ce8135408b3fa33abfc3cb384eb0` |
| `runtime-x86_64` of `AppImage/type2-runtime` | `20251108` | 944,632 | `2fca8b443c92510f1483a883f60061ad09b46b978b2631c807cd873a47ec260d` |

These are the values GitHub's release API gave on 2026-12-04, passed on by a tool that
summarises pages. T4 reads both again from the API before they go into the workflow. A wrong
value stops the job; it does not let another file through. Both projects also have a rolling
`continuous` release, which is not used.

An AppImage brings no web view by itself. The three ways (D4):

| Way | For | Against |
|---|---|---|
| **Qt inside** (default): PySide6 with Qt WebEngine, pywebview's Qt backend | Needs nothing from the system but glibc and X11 or Wayland. PyInstaller's Qt support is its own | Perhaps 150 MB more. LGPL-3.0. Ubuntu 23.10 and later refuse the user namespaces Chromium's sandbox needs to a program without an AppArmor profile, and an AppImage cannot bring one. So the launcher sets `QTWEBENGINE_DISABLE_SANDBOX=1`. pywebview itself does the same on Arch, Manjaro, NixOS, RHEL and Pop!_OS. The renderer shows only AutoEdit's own page from 127.0.0.1; a photo's bytes are read by Pillow and LibRaw in the unsandboxed Python process either way |
| A browser tab: the AppImage starts the server and opens the default browser, as `autoedit ui` | A third of the size, no Qt, and the browser has its own sandbox. The page already has to work in WebKit, Chromium and Firefox | Not "opens the desktop window", as the plan words it. The folder picker falls back to Tk, which a build leaves out, so it would need another |
| The system's WebKitGTK | Small. The distribution's own sandbox | PyGObject compiled into the build against whatever WebKitGTK the user's system has. Briefcase's documentation calls WebKit2 apps in AppImages unsupported |

The job installs the X11 libraries Qt asks for on the runner, so that PyInstaller bundles them:
Qt's X11 plugin does not load without `libxcb-cursor0`, for one. Built on `ubuntu-22.04`, a build
needs glibc 2.35 or later; when GitHub retires that image the floor rises with the next one.

### 6. The release job, and how signing switches on

`.github/workflows/installers.yml`, one workflow with three ways in: `workflow_call` (the tag),
`pull_request` with `paths:` (a change to the installer files, so it can be proven from a branch
before any tag exists), and `workflow_dispatch`. Not run: the session cannot push. Actions are
pinned by commit as in `ci.yml`; `<sha>` below stands for those.

```yaml
name: Installers

on:
  workflow_call:
    inputs:
      packages: {type: boolean, default: true}
  workflow_dispatch:
    inputs:
      packages: {type: boolean, default: false, description: "Also take the SAM 3 packages inside each build (slow)"}
  pull_request:
    paths: ["installer/**", "scripts/check_build.py", ".github/workflows/installers.yml", "pyproject.toml"]

permissions:
  contents: read

jobs:
  wheel:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@<sha>
        with: {persist-credentials: false}
      - uses: actions/setup-python@<sha>
        with: {python-version: "3.13"}
      - run: pip install build && python -m build --wheel
      - uses: actions/upload-artifact@<sha>
        with: {name: wheel, path: dist/*.whl}

  build:
    needs: wheel
    strategy:
      fail-fast: false
      matrix:
        os: [macos-15, windows-latest, ubuntu-22.04]
    runs-on: ${{ matrix.os }}
    defaults:
      run: {shell: bash}
    env:                                   # empty until the owner adds the secrets: then signing is on
      MACOS_CERTIFICATE_P12: ${{ secrets.MACOS_CERTIFICATE_P12 }}
      WINDOWS_SIGNING: ${{ secrets.WINDOWS_SIGNING }}
      QTWEBENGINE_CHROMIUM_FLAGS: --disable-gpu      # Linux: the runner has no graphics card
    steps:
      - uses: actions/checkout@<sha>
        with: {persist-credentials: false}
      - uses: actions/setup-python@<sha>
        with: {python-version: "3.13"}
      - uses: actions/download-artifact@<sha>
        with: {name: wheel, path: dist}
      - name: A build environment that holds the wheel and the build tools, nothing else
        run: |
          python -m venv "$RUNNER_TEMP/env"
          PY="$RUNNER_TEMP/env/bin/python"; test -x "$PY" || PY="$RUNNER_TEMP/env/Scripts/python.exe"
          "$PY" -m pip install "$(ls dist/autoedit-*.whl)[app]" -r installer/requirements.txt
          echo "PY=$PY" >> "$GITHUB_ENV"
          echo "XDG_CACHE_HOME=$RUNNER_TEMP/cache" >> "$GITHUB_ENV"
          case "$RUNNER_OS" in
            macOS)   echo "APP=build/installer/AutoEdit.app/Contents/MacOS/AutoEdit" >> "$GITHUB_ENV" ;;
            Windows) echo "APP=build/installer/AutoEdit/AutoEdit.exe" >> "$GITHUB_ENV" ;;
            *)       echo "APP=build/installer/AutoEdit/AutoEdit" >> "$GITHUB_ENV" ;;
          esac
      - name: "Linux: what Qt's window needs, and the AppImage tool, pinned"
        if: runner.os == 'Linux'
        run: |
          # Installed here so that PyInstaller finds them and puts them into the build (R6).
          sudo apt-get update
          sudo apt-get install -y xvfb libegl1 libnss3 libasound2 libxkbcommon-x11-0 libxcb-cursor0 libxcb-icccm4 \
            libxcb-image0 libxcb-keysyms1 libxcb-randr0 libxcb-render-util0 libxcb-shape0 libxcb-xinerama0 libxcb-xkb1
          curl -fsSLo "$RUNNER_TEMP/appimagetool" https://github.com/AppImage/appimagetool/releases/download/1.9.1/appimagetool-x86_64.AppImage
          curl -fsSLo "$RUNNER_TEMP/runtime" https://github.com/AppImage/type2-runtime/releases/download/20251108/runtime-x86_64
          printf '%s  %s\n' \
            ed4ce84f0d9caff66f50bcca6ff6f35aae54ce8135408b3fa33abfc3cb384eb0 "$RUNNER_TEMP/appimagetool" \
            2fca8b443c92510f1483a883f60061ad09b46b978b2631c807cd873a47ec260d "$RUNNER_TEMP/runtime" | sha256sum -c -
          chmod +x "$RUNNER_TEMP/appimagetool"
          echo "APPIMAGETOOL=$RUNNER_TEMP/appimagetool" >> "$GITHUB_ENV"
          echo "APPIMAGE_RUNTIME=$RUNNER_TEMP/runtime" >> "$GITHUB_ENV"
      - name: "macOS: the signing certificate, only when the secrets are there"
        if: runner.os == 'macOS' && env.MACOS_CERTIFICATE_P12 != ''
        env:
          P12_PASSWORD: ${{ secrets.MACOS_CERTIFICATE_PASSWORD }}
          IDENTITY: ${{ secrets.MACOS_SIGN_IDENTITY }}
          NOTARY_KEY: ${{ secrets.MACOS_NOTARY_KEY }}
          KEY_ID: ${{ secrets.MACOS_NOTARY_KEY_ID }}
          ISSUER: ${{ secrets.MACOS_NOTARY_ISSUER }}
        run: |
          # A keychain for this run only; then the names installer/build.py and the spec file read.
          KEYCHAIN="$RUNNER_TEMP/sign.keychain-db"; PASS="$(uuidgen)"
          echo "$MACOS_CERTIFICATE_P12" | base64 --decode > "$RUNNER_TEMP/cert.p12"
          echo "$NOTARY_KEY" | base64 --decode > "$RUNNER_TEMP/notary.p8"
          security create-keychain -p "$PASS" "$KEYCHAIN"
          security set-keychain-settings -lut 21600 "$KEYCHAIN"
          security unlock-keychain -p "$PASS" "$KEYCHAIN"
          security import "$RUNNER_TEMP/cert.p12" -P "$P12_PASSWORD" -A -t cert -f pkcs12 -k "$KEYCHAIN"
          security set-key-partition-list -S apple-tool:,apple: -k "$PASS" "$KEYCHAIN"
          security list-keychain -d user -s "$KEYCHAIN"
          { echo "CODESIGN_IDENTITY=$IDENTITY"; echo "NOTARY_KEY_FILE=$RUNNER_TEMP/notary.p8"
            echo "NOTARY_KEY_ID=$KEY_ID"; echo "NOTARY_ISSUER=$ISSUER"; } >> "$GITHUB_ENV"
      - name: Freeze, and check what the build holds
        run: '"$PY" installer/build.py freeze'
      - name: "macOS: no file of the build asks for a newer system than its Info.plist names"
        if: runner.os == 'macOS'
        run: |
          newest="$(find build/installer/AutoEdit.app -type f \( -name '*.so' -o -name '*.dylib' -o -name Python -o -name AutoEdit \) -print0 \
            | xargs -0 -n1 xcrun vtool -arch arm64 -show-build 2>/dev/null | awk '$1 == "minos" {print $2}' | sort -V | tail -1 || true)"
          echo "the newest macOS a file of the build asks for: $newest"
          test -n "$newest" && test "$(printf '%s\n14.0\n' "$newest" | sort -V | tail -1)" = 14.0
      - name: "The built program runs: doctor, a stub batch on one worker and on two, the page, pip's tags"
        run: |
          said() {   # what the program printed: on the pipe, or in its log where a windowed program has no streams (R3)
            "$APP" "$@" > said.txt 2>&1 || true
            test -s said.txt || { echo "::warning::'$1' printed nothing on the pipe; read from app.log (R3)"; cp "$XDG_CACHE_HOME/autoedit/app.log" said.txt; }
          }
          said doctor; cat said.txt; grep -q "AutoEdit doctor" said.txt
          "$PY" scripts/make_smoke_corpus.py smoke
          "$APP" run smoke out1 --backend stub --workers 1
          "$APP" run smoke out2 --backend stub --workers 2      # the workers are this same program, started again
          for out in out1 out2; do
            test -f "$out/run.json"
            test "$(ls "$out"/*.autoedit.json | wc -l)" -eq "$(ls smoke | wc -l)"
          done
          "$APP" ui --no-open --port 8765 > ui.log 2>&1 &
          server=$!
          for _ in $(seq 30); do curl -fsS http://127.0.0.1:8765/ -o page.html && break; sleep 1; done
          kill "$server" || true
          grep -q '<title>AutoEdit</title>' page.html
          said --pip debug --verbose; grep -m1 "cp313-cp313" said.txt
      - name: "Windows: the Edge web view is on this runner (without it the window falls back to an old engine)"
        if: runner.os == 'Windows'
        shell: pwsh
        run: (Get-ItemProperty 'HKLM:\SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}').pv
      - name: The window opens and shows the page
        run: if [ "$RUNNER_OS" = Linux ]; then xvfb-run -a "$APP" app --self-test; else "$APP" app --self-test; fi
      - name: The SAM 3 packages arrive inside the build
        if: inputs.packages || github.event_name == 'pull_request'
        run: |
          "$APP" models install
          "$APP" doctor > doctor-sam.txt 2>&1 || true
          test -s doctor-sam.txt || cp "$XDG_CACHE_HOME/autoedit/app.log" doctor-sam.txt
          cat doctor-sam.txt; grep -q "sam3 backend: ready" doctor-sam.txt
          du -sh "$XDG_CACHE_HOME/autoedit/packages"/*
      - name: "Windows: sign the program's files (the owner's provider goes here)"
        if: runner.os == 'Windows' && env.WINDOWS_SIGNING != ''
        run: echo "sign every .exe, .dll and .pyd under build/installer/AutoEdit" && exit 1
      - name: Wrap
        run: '"$PY" installer/build.py wrap'
      - name: "Windows: sign the installer"
        if: runner.os == 'Windows' && env.WINDOWS_SIGNING != ''
        run: echo "sign build/installer/AutoEdit-*-setup.exe, then write its .sha256 again" && exit 1
      - uses: actions/upload-artifact@<sha>
        with:
          name: installer-${{ runner.os }}
          if-no-files-found: error
          path: |
            build/installer/AutoEdit-*.dmg
            build/installer/AutoEdit-*-setup.exe
            build/installer/AutoEdit-*.AppImage
            build/installer/*.sha256
            build/installer/contents.txt
      - uses: actions/upload-artifact@<sha>
        if: failure()
        with:
          name: logs-${{ runner.os }}
          path: |
            build/installer/contents.txt
            build/installer/work/**/warn-*.txt
            said.txt
            doctor-sam.txt
            ui.log
            ${{ runner.temp }}/cache/autoedit/app.log
```

Notes for the Builder:

- `PY` is the build environment's Python by its path. No step relies on an activated
  environment: the paths an activation writes differ between the systems.
- `said` reads what the program printed from the pipe, or from the log where a windowed program
  has no output streams. Its `::warning::` line is how R3 shows in a run. No program is piped
  straight into `grep`: the shell runs with `pipefail`, and a `grep` that stops at the first
  match would fail the program that is still writing.
- The first stub batch runs on one worker and the second on two. `batch.py` starts its workers
  with the spawn method on every system, and in a build a worker is the program itself, started
  again; `multiprocessing.freeze_support()` at the top of the launcher is what makes that work
  (PyInstaller's start-up hook replaces it on every system, read 2026-12-04, and does not call
  it by itself).
- The macOS check reads the oldest system each library accepts. The same command on the
  libraries in `.venv` gives 14.0 for numpy and 11.0 for the others.
- Only one file per system is uploaded, never the folder: an artefact's zip loses links and the
  executable bit, and the `.dmg`, the installer and the AppImage keep them inside themselves.
- A secret cannot be read in an `if:`. It is mapped to `env` and the condition tests the variable.
- The packages leg runs on a pull request and on the tag. Started by hand it is a box to tick,
  off by default; GitHub offers that button only once the workflow is on the default branch, so
  before the merge the pull request is the only way to run it. Its last line prints the size of
  the folder: those are the numbers F67's `_PACKAGES_GB` lacks for Windows and Linux, added
  afterwards by a two-entry commit.
- If a runner cannot open a window at all, the self-test step gets `if:` for that system and a
  `::warning::` line that says so; the person's check then stands alone. Do not delete the step.
- The Windows step that reads the registry fails where the Edge web view is missing. That is
  intended: pywebview would fall back to an old engine without a word, and the self-test would
  then prove the wrong window.
- The list of Linux libraries is a first list. A library that Qt still misses shows in the
  self-test's output; add it to the `apt-get` line, so that PyInstaller bundles it.

**`release.yml`** gains a job that calls this workflow, and `publish` waits for it:

```yaml
  installers:
    uses: ./.github/workflows/installers.yml
    secrets: inherit

  publish:
    needs: installers
    # ... as today; then, before "Create GitHub Release":
      - uses: actions/download-artifact@<sha>
        with: {pattern: installer-*, path: installers}
    # ... and in "Create GitHub Release":
          files: |
            dist/*
            installers/*/AutoEdit-*
```

The three artefacts land in three folders under `installers/`, not in `dist/`: the PyPI step
uploads all of `dist/`. `installers/*/AutoEdit-*` takes the three files and their `.sha256` and
leaves the three `contents.txt` out. The tag check stays where it is, so a wrong tag still stops
the release; the installers were then built for nothing, which costs runner time only. A leg that
fails stops the whole release, the wheel included; the owner starts the failed job again from the
Actions page.

**Signing.** Unsigned is the default and needs no setting. Each row switches on by itself when
its secrets exist, on the tag and on a branch of the repository; a pull request from a fork never
sees a secret and builds unsigned.

| Secret | Switches on |
|---|---|
| `MACOS_CERTIFICATE_P12`, `MACOS_CERTIFICATE_PASSWORD`, `MACOS_SIGN_IDENTITY` | A Developer ID signature on every binary, the `.app` and the `.dmg`, under the hardened runtime with the two entitlements of `build.ENTITLEMENTS` |
| `MACOS_NOTARY_KEY`, `MACOS_NOTARY_KEY_ID`, `MACOS_NOTARY_ISSUER` | Notarisation of the `.dmg` and the stapled ticket |
| `WINDOWS_SIGNING` | The two marked steps. Their bodies depend on the provider the owner picks (Azure Artifact Signing, a certificate on a cloud key store, or SignPath Foundation), so they fail until written |

The signing identity holds a legal name: it lives in a secret and in no file of the repository.
The two entitlements are there from the first signed build because of section 2: the hardened
runtime otherwise refuses libraries that others signed, and the SAM 3 packages are exactly that.
They also mean that a signature on AutoEdit says nothing about the code the click fetches;
`SECURITY.md` says so.

### 7. What leaves the computer

F67's section 7 holds, with these differences in an installed app.

| When | Goes to | What is different from F67 |
|---|---|---|
| Opening the app, any edit with the stub, "Try a sample set" | Nowhere | — |
| Install (step 1) | pypi.org and the file hosts it links to. Always these: a build's pip reads no pip configuration | pip is the one the build's Python ships (25.2 with Python 3.13.7), so the User-Agent names that version. No index credentials can be sent, since none are read. Nothing names AutoEdit |
| Download (step 3), the licence and token links | As F67 | The hub library is the one the click fetched |
| The editor's download | github.com, as today | The certificate list is certifi's, of the build's date |
| An update check | Nothing: there is none | — |

The job itself fetches, on the runner only: the packages of the build environment from the
package index, and on Linux `appimagetool` and its runtime from GitHub. With signing on, the
`.dmg` goes to Apple for notarisation.

### 8. What is checked where

| Check | Development Mac | The job, per system | A person |
|---|---|---|---|
| The product code and the 15 tests | Both suites | The test matrix of `ci.yml` (three systems, three Pythons) | — |
| A build is made; `check_build.py` passes | T2, after D2 | macOS, Windows, Linux | — |
| The built program: `doctor`, a stub batch on one worker and on two, the page, pip's tags | T2 | All three | — |
| No file of a macOS build asks for a newer system than macOS 14 | T2 | The macOS leg. It runs on macOS 15: nobody opens a build on macOS 14 | — |
| The window opens and shows the page | `--self-test`, and the owner's eyes | `--self-test`; Linux under `xvfb` | Windows, Linux |
| Sample set, Automatic edit, an export, step 1 of the setup | The walk, against the built program's own server | — | Windows, Linux |
| The packages arrive and SAM 3 starts | D11: Install, `doctor`, one real edit | The packages leg: Install, `doctor` says ready. No edit: the job has no weights | Optional |
| The file opens as a download would | O2: the quarantine mark, on macOS 27 | — | Windows: SmartScreen. Linux: the executable bit |
| HTTPS on a computer without Python (the editor's download) | Not provable here: this Mac has Python's certificates | Not provable: the runners have Python | Windows, Linux |
| A signed build | After D1 | After the secrets | — |

Nothing in the job's column can run before the owner pushes: no tag exists, and the session
cannot push or start a run.

## Names this feature adds

No config key: `configs/*.toml` is untouched.

| Name | Where | What |
|---|---|---|
| `AUTOEDIT_CONFIGS_DIR`, `SSL_CERT_FILE`, `PYWEBVIEW_GUI`, `QT_API`, `QTWEBENGINE_DISABLE_SANDBOX` | Set by the launcher unless already set | Section 3 |
| `SYSTEM_VERSION_COMPAT` | Set by `models._pip` for the pip it starts in a build | R7 |
| `XDG_CACHE_HOME` | Read, as the editor does | The root of the packages folder and of `app.log` |
| `CODESIGN_IDENTITY`, `NOTARY_KEY_FILE`, `NOTARY_KEY_ID`, `NOTARY_ISSUER`, `APPIMAGETOOL`, `APPIMAGE_RUNTIME` | Read by `installer/build.py` and the spec file | Sections 5 and 6 |
| `autoedit models install`, `autoedit app --self-test` | `cli.py` | Sections 2 and 3 |

## Files

New: `installer/launcher.py`, `installer/build.py`, `installer/autoedit.spec`,
`installer/windows.iss`, `installer/requirements.txt`, `scripts/check_build.py`,
`tests/test_build_contents.py`, `.github/workflows/installers.yml`.

Changed: `src/autoedit/models.py`, `src/autoedit/cli.py`, `src/autoedit/web/desktop.py`,
`tests/test_models.py`, `tests/test_desktop_app.py`, `.github/workflows/release.yml`, `README.md`,
`CHANGELOG.md`, `APP_GUIDE.md`, `ARCHITECTURE.md`, `SECURITY.md`, `CONTRIBUTING.md`, `GLOSSARY.md`,
`docs/plans/UI-minimal.md`, `docs/plans/F67-selection-setup.md` (one line), `docs/FEATURE_PLAN.md`.

No new dependency of the package: `pyproject.toml` is untouched. No new static file, no change to
the page.

## Tasks

| Task | Tier | What | Proof |
|---|---|---|---|
| T0 | The session | The owner's answers written into "Decisions"; `BUNDLE_ID` filled in; the counts of both suites before the build | — |
| T1 | Builder (Sonnet, medium) | Sections 2 to 5 as written here: `models.py`, `cli.py`, `web/desktop.py`, `scripts/check_build.py`, `installer/launcher.py`, `installer/build.py`, `installer/autoedit.spec`, `installer/requirements.txt`, and tests 1 to 15. It needs no build tool and no network | `PYTHONPATH=src python3 -m pytest tests/test_models.py tests/test_desktop_app.py tests/test_build_contents.py tests/test_packaging.py -q`, then `PYTHONPATH=src .venv/bin/python tests/run_all.py test_models.py test_desktop_app.py test_build_contents.py test_packaging.py test_tools_api.py test_app_modes.py` |
| T2 | The session makes the environment (after D2); Builder (Sonnet, high) for what the first freeze shows | The first real build on the Mac. The wheel is built from a scratch copy of `pyproject.toml`, `README.md`, `LICENSE`, `MANIFEST.in` and `src/`, so that nothing is written into the checkout. A scratch environment outside the checkout with that wheel `[app]` and `installer/requirements.txt`; `freeze`; then `wrap` | `python installer/build.py freeze` exits 0 with the list printed, and every "Failed to collect submodules" line of its log is read (R9); the job's "built program runs" step, its macOS check and `app --self-test --profile <scratch>` pass against the `.app`, with `XDG_CACHE_HOME` on a scratch folder; `wrap` prints the `.dmg`'s size and SHA-256; `hdiutil attach` shows the app and the link. The sizes go into this spec |
| T3 | The session (after D11) | R1 on the Mac: in the built program, with a scratch `XDG_CACHE_HOME` and `HF_HOME` pointing at the weights this machine has: `models install`, `doctor`, then one photo with `run … --backend sam3`, and no other SAM 3 job at the same time | pip's lines appear; `doctor` says "sam3 backend: ready"; the sidecar names SAM 3; the folder's size is noted; the scratch cache is deleted |
| T4 | Builder (Sonnet, medium) | `installer/windows.iss` with its GUID, `.github/workflows/installers.yml` as in section 6 with the actions' commits and the two checksums of section 5 read again, the `installers` job in `release.yml` | Test 14; the YAML is read against section 6; the real proof is O3 |
| T5 | The session, inline | "The docs" | `python3 scripts/check_public_repo.py` |
| T6 | The session | "The walk" | Acceptance check 6 |
| T7 | Checker (Opus, high) | The diff against this spec and `CLAUDE.md`. In particular: that `--pip` cannot be reached from the page or the API; that `models_install` still takes nothing from a request; `sys.path.append`, never `site.addsitedir`; that no torch or SAM import left `segment/sam3.py`; `models.py` imports only the standard library at the top; what the launcher sets in the environment; the sandbox line and what `SECURITY.md` says of it; that no secret, legal name or local path is in a file; that the pinned downloads are checked before they run; that a pull request from a fork gets no secret | Findings as `file:line` |
| T8 | The session | The plan's rows, a "Result" section here, the commit block | — |

Then the owner's steps. A run of the job that fails comes back to the session with its logs
(O3); a fix for Windows or Linux is a Builder task (Sonnet, high), and the second failure of the
same check goes to the Planner.

For the Builders:

- No test reaches the network, the real cache or a real install. Test 11 starts the real pip only
  to ask its version, offline, from the wheel that Python itself carries, in a subprocess.
- `_fakes` in `tests/test_models.py` stays the one way to replace the four seams. The new helper
  `_build(tmp_path)` gives a test a cache of its own and a `_build` folder, and puts the
  environment and `sys.path` back.
- Stand-in paths must not look like a home folder (`/opt/AutoEdit/AutoEdit`). CI also runs on
  Windows: compare a command's parts, and in test 11 look for the wheel's name in pip's line, not
  for a whole path.
- Never build in `.venv` or from the checkout: its installed metadata is old (see "Found on the
  way", item 4), and what the environment holds is what the build holds.
- PyInstaller has never run the spec file. What the first freeze refuses is corrected in the spec
  file, and the two rules stay: a package is in a build whole or not at all, and the list the
  build is made with is the list it is checked against.
- Nothing under `build/` is committed. No edit to `src/` or `tests/` while a full suite runs.
- `BUNDLE_ID` and the installer's `AppId` are written once, after D6, and never changed.

### The docs (T5)

Texts for the default, unsigned builds. D1 and O2 change the first two paragraphs.

`README.md`, a new part at the top of Install, before the pipx line:

```
**Download.** Each release has one file per system, and a `.sha256` beside it to check the download.

- **macOS** (Apple Silicon, macOS 14 or later): open the `.dmg` and drag AutoEdit to Applications.
  These builds are not signed with an Apple Developer ID, so macOS does not open them on a
  double-click. Try to open AutoEdit once and close the message. Then open System Settings ›
  Privacy & Security, scroll to Security and choose **Open Anyway**. macOS offers this for about
  an hour and asks for your password. After that AutoEdit opens like any app.
- **Windows** 10 or 11, 64-bit: run `AutoEdit-…-setup.exe`. It installs for your user only and
  asks for no administrator rights. These builds are not signed: Windows says "Windows protected
  your PC"; choose **More info**, then **Run anyway**. A computer with Smart App Control on
  refuses unsigned programs and offers no way around it.
- **Linux** (x86-64, glibc 2.35 or later): make the `.AppImage` executable (`chmod +x`, or
  Properties › Permissions in the file manager) and open it.

The installed app has no terminal commands. Editing a thing you name needs SAM 3: Settings ›
Object selection setup adds it in three steps, on a click. An installed AutoEdit keeps its
settings in `~/.config/autoedit` (Windows: `%APPDATA%\autoedit`), and the editor, the SAM 3
packages and `app.log` in the folder `.cache/autoedit` of your home folder, on every system; the
SAM 3 model is in the Hugging Face cache. Removing the app leaves these. A new version is a new
download.
```

`CHANGELOG.md`, a new section above F68's:

```
## [Unreleased] — Installers (F69)

- One file per system that needs no Python: a `.dmg` for macOS on Apple Silicon, an installer
  for Windows, an AppImage for Linux. The release job makes them, each with a `.sha256`. They are
  unsigned for now; the README says how each system opens them.
- A build holds the app and the stub: no model, no photo, no editor. Settings › Object selection
  setup adds SAM 3's packages on a click, also in an installed app: into a folder in your cache,
  from the Python package index.
- `autoedit models install` adds those packages from a terminal, where AutoEdit runs in an
  environment of its own. `autoedit app --self-test` opens the window, shows the page and closes.
- `scripts/check_build.py` lists what a build holds and refuses weights, photos, the editor and
  the SAM 3 packages in it.
```

`SECURITY.md`, a new paragraph after the one on the selection setup:

```
The installers are made by the release job from the tagged source, each with a `.sha256` file.
Until a signing certificate is in use they are unsigned (on macOS: signed ad hoc), so the
operating system cannot say who made them: compare the checksum with the release page. An
installed AutoEdit adds the SAM 3 packages on a click with the pip that Python itself ships,
from the Python package index only, into a folder in your cache. That code then runs inside
AutoEdit, as after any install, and a signature on the app does not cover it. On Linux the
window is Qt WebEngine with Chromium's sandbox off, because an AppImage cannot bring the system
profile the sandbox needs; the window shows AutoEdit's own page only. There is no update check.
```

The other files, one or two sentences each, written by the session from this spec:

- `APP_GUIDE.md`: an "Installed app" part: what differs from `autoedit app` (no terminal, step 1
  installs into the cache folder, where `app.log` is, how to remove the packages by deleting
  `~/.cache/autoedit/packages`).
- `ARCHITECTURE.md`: the launcher and the packages folder, and under the trust boundary: `--pip`
  is reachable from the command line only; the folder is appended to the import path, and code in
  it runs with the app's rights, as a venv's does.
- `CONTRIBUTING.md`: how to make a build (`python installer/build.py freeze`, then `wrap`, in a
  fresh environment with the wheel and `installer/requirements.txt`).
- `GLOSSARY.md`: **Installer build** and **Packages folder**.
- `docs/plans/UI-minimal.md`: the U12 row and the line under the table point here.
- `docs/plans/F67-selection-setup.md`: in "Taken without the owner", the row "A frozen program"
  gets "F69: an installer build installs into a folder of its own".
- `docs/FEATURE_PLAN.md` (T8): the F69 row, and the owner's table with D1 to D11.

### The walk (T6)

On the Mac, against the program that T2 built. The native window is not the Browser pane, so the
walk drives the built program's own server: `AutoEdit ui --no-open --port <free> --profile
<scratch>` with `XDG_CACHE_HOME` and `HF_HOME` set to scratch folders. Nothing touches the real
profile, cache or weights.

1. The page loads from the frozen program; the console is clean.
2. "Try a sample set", Automatic edit, an export: the three files and their sidecars are in the
   scratch output, and the tile names the scene.
3. Settings › Object selection setup: the card says step 1 of 3. Step 1 shows "PyTorch and
   Transformers, from the Python package index. About 1 GB on this disk." and **Install**. Not
   clicked here: T3 is the real install.
4. Photo editor: the editor's download runs and a sample opens in it.
5. Settings › About › Check this computer: `doctor`'s text, with the stub in use.
6. `AutoEdit app --self-test --profile <scratch>` exits 0: a scratch profile has a port of its
   own, so an AutoEdit the owner has open is not in the way. Then the owner opens the `.app` once
   by hand (O2).
7. `AutoEdit app --profile <scratch>` started twice: the second ends with exit 1 and the
   busy-port sentence. With arguments no message box opens. The first is then stopped, and `ps`
   shows no AutoEdit left.
8. `ls` of the scratch cache: `autoedit/lightcraft-web-…` and nothing else of the app's; no
   `packages` folder before T3.

## Tests

Tests 1 to 4 in `tests/test_models.py`, 5 in `tests/test_desktop_app.py`, 6 to 15 in the new
`tests/test_build_contents.py`. All fifteen ran in the prototype. F67's tests stay as they are:
its frozen case is a frozen program without the wheel, which still may not install.

| # | Test | Asserts |
|---|---|---|
| 1 | `test_a_build_with_pip_may_install_and_one_without_may_not` | A frozen program with pip: `can`, `why == ""`, an empty command. Without: `frozen`. `install_hint()` gives the command in a venv, the app's step in a build, "cannot add them" without the wheel. The real `_environment()` says pip is there when `_build` holds `pip-*.whl`, and not when it is empty |
| 2 | `test_an_installer_build_installs_into_a_folder_of_its_own` | pip is called once with exactly `install --isolated --target <folder>.part --only-binary :all: --constraint <file>`, F67's flags and the four packages, and no `--require-virtualenv`. A leftover `.part` is gone first. Afterwards the folder holds what pip wrote, without `bin` and without `.part`; it is the last entry of `sys.path`, once; no restart. A failing pip raises with its lines, leaves the folder from before as it was and no `.part`. A second install replaces the folder whole and asks for a restart |
| 3 | `test_pip_is_started_as_this_python_or_as_the_program_itself` | With a recording stand-in for `Popen`: `[python, -P, -m, pip, …]` and no changed environment in a Python; `[program, --pip, …]` with `SYSTEM_VERSION_COMPAT=0` and the rest of the environment kept in a frozen program. Blank lines are not passed on |
| 4 | `test_cli_models_install` | In a venv: exit 0, pip's fixed arguments, its lines printed. On a shared Python: exit 2 and the sentence. `models status` in a build ends the packages line with the app's step |
| 5 | `test_self_test_shows_the_page_and_closes_by_itself` | With a stand-in for pywebview: the window is made without the close question, the loaded event destroys it and `run` answers true; a window that never loads answers false; no thread is left, the watchdog included |
| 6 | `test_the_required_files_are_the_packages_data_files` | `check_build.required()` equals `test_packaging.data_files()` |
| 7 | `test_a_good_build_passes_also_inside_a_folder_of_its_own` | A made-up list passes, also with every file under `AutoEdit.app/Contents/Resources/` |
| 8 | `test_what_a_build_never_holds_is_named` | One problem each, naming the entry, for: `torch` as a module, a submodule and a file; Transformers under `_internal/`; `anthropic`; `cv2`; `_tkinter` as an extension file; the hub; a `.safetensors` and a `.pt`; a `.CR2` and a `.jpg`; a `.wasm` and a `lightcraft-web-…` folder. Look-alikes pass: `torchless`, `PIL.ImageTk`, `numpy.testing`, `mytorch/x.py` |
| 9 | `test_a_missing_data_file_or_build_file_is_named` | Taking out any one data file, the constraints, pip's wheel or the notices gives exactly one "missing from the build" |
| 10 | `test_the_script_lists_a_folder_and_exits_1_on_a_problem` | `main([list, folder])` is 0 for a good build, and 1 after a `torch` folder is put into the walked folder |
| 11 | `test_the_launcher_answers_pip_from_the_wheel_the_build_carries` | The launcher, started in a subprocess with `--pip --version` and a `_build` folder that holds Python's own pip wheel, exits 0 and prints pip's version and the wheel's name. Skipped where Python carries no wheel |
| 12 | `test_the_launcher_gives_a_windowed_program_its_streams` | Streams that exist are kept, and an arrow printed to a cp1252 stream becomes "?" with no error and no log. With both streams missing, `print` and `stderr.write` land in `<cache>/autoedit/app.log` |
| 13 | `test_a_start_that_fails_is_said_once_and_only_after_a_click` | With `cli.main` raising: no arguments gives exit 1 and one message with the sentence and the log's path; `doctor` gives exit 1 and no message; both traces are on stderr; `SSL_CERT_FILE` and `AUTOEDIT_CONFIGS_DIR` were set, the second to the package's own `configs` |
| 14 | `test_the_build_inputs_are_pinned_and_the_spec_excludes_what_the_check_forbids` | Every requirement in `installer/requirements.txt` has `==`. The spec file compiles, imports `FORBIDDEN` and passes it in `excludes` together with `build.strangers()`. `FORBIDDEN` names torch, Transformers, the hub, `anthropic` and `cv2` |
| 15 | `test_the_closure_follows_what_a_package_requires` | `build.closure([("pydantic", ())])` holds pydantic-core and typing-extensions; Pillow is imported as `PIL`; nothing in `HOOKED` is collected whole; `NO_STDLIB` names only standard-library modules; `build.strangers()` for pydantic alone names `PIL` and none of pydantic's own modules. Skipped where `packaging` is missing |

## Acceptance checks

1. Both suites green: `PYTHONPATH=src python3 tests/run_all.py` and
   `PYTHONPATH=src .venv/bin/python tests/run_all.py`. The prototype's copy, with the system
   Python: 1,504 passed, 0 failed, 5 skipped. No edit to `src/` or `tests/` while a suite runs.
2. `autoedit run ./test-corpus <a scratch folder> --backend stub` completes with sidecars and a
   manifest, and its exports are byte-identical to a run from before the build. No tone report:
   nothing in tone, exposure or decode changes.
3. `python3 scripts/check_public_repo.py` passes, and a search for home-folder paths, a legal
   name and a signing identity in the new and changed files finds none.
4. T2: a build of the Mac exists, `check_build.py` lists it and finds no problem, and its sizes
   are written into section 1.
5. The built program on the Mac passes the job's "built program runs" step, its macOS check and
   `app --self-test --profile <scratch>`.
6. The walk: all eight points.
7. T3, if D11 is a yes: pip's lines, "sam3 backend: ready", and one edit whose sidecar names SAM 3.
8. O3: the job is green on the three systems, the packages leg included, and the three files and
   their checksums are its artefacts.
9. O4: one person on Windows and one on Linux went through the checklist; their notes are in the
   "Result" section.
10. The Checker's report is clean, or its findings are fixed and checked again.
11. The owner's steps are listed as open or done.

## Owner steps

| # | Step | Why only the owner |
|---|---|---|
| O1 | Answers to D1 to D11. "Go" takes every default | They are the owner's |
| O2 | On the Mac: open the built `.dmg` the way a download arrives, and note word for word what macOS 27 says and whether **Open Anyway** is offered. Once it is open: run Automatic edit on the sample set and say whether a second AutoEdit shows in the Dock while it works (the workers are the program itself, started again). The session never answers a system security prompt | It decides whether an unsigned macOS build is usable at all |
| O3 | Push the branch and open a pull request: the job runs on the three systems, the packages leg included. Done 2026-12-08 (pull request 1) | The session cannot push or start a run |
| O4 | Send the Windows and the Linux file to the two persons, with the checklist | D3 |
| O5 | If D1 is "pay": enrol, make the certificate and the notarisation key, add the secrets of section 6 | An account, an identity check and money |
| O6 | The version and the tag | F64 |

For O2, a download through a browser is the true test: after O3, fetch the macOS artefact from
the run's page with Safari, unzip it and open the `.dmg`. Before O3, this marks a local copy the
way a browser would:

```bash
cp build/installer/AutoEdit-*.dmg "$TMPDIR/" && cd "$TMPDIR"
xattr -w com.apple.quarantine "0083;$(printf '%x' "$(date +%s)");Safari;" AutoEdit-*.dmg
open AutoEdit-*.dmg
```

For O3, when a run fails, this brings its logs to the session:

```bash
gh run list --workflow installers.yml --limit 3
gh run view <run id> --log-failed > <a scratch file>
gh run download <run id> --dir <a scratch folder>
```

The checklist for O4, the same for both systems:

1. The system and its version. For Linux also the distribution and desktop.
2. Install or open the file. Every warning, word for word, and what had to be clicked.
3. "Try a sample set", then Automatic edit, then an export: do three files and their sidecars
   appear?
4. Settings › Object selection setup: does step 1 show a size line and **Install**? This is all
   the plan asks. If there is time and disk: click Install, and note how long it took and whether
   the card moves on to the licence.
5. In step 2, does "Open the licence page" open the system's browser?
6. Photo editor: does the editor download, and does a sample open in it?
7. Close AutoEdit and open it again: is the folder still there?
8. Open AutoEdit a second time while it is open: what happens, and what does the message say?
9. Send back the notes and the file `app.log` from `.cache/autoedit` in the home folder.

## Known limits and what is not verified

- **Nothing here was built.** PyInstaller, Inno Setup, `appimagetool`, the spec file, `freeze`,
  `wrap` and the workflow have not run. Every size beyond the measured parts is an estimate.
- **Unsigned on macOS.** What macOS 27 says to a quarantined, ad hoc signed app was read, not
  seen: Apple's help page describes **Open Anyway** in System Settings; one independent test on
  macOS 26.6.1 was only offered the Trash. O2 settles it. If Open Anyway is not offered, an
  unsigned build opens only after a terminal command, and signing is then not optional on macOS.
- **Unsigned on Windows.** SmartScreen warns. Smart App Control refuses, and Microsoft documents
  no way to allow one app. What it does to the unsigned libraries that the click fetches is not
  known. Virus scanners may flag an unsigned PyInstaller program.
- **A signature does not cover first-use code.** With signing on, the app still loads the SAM 3
  packages from a folder the user can write to, and the two entitlements are what allows it.
  Whatever can write to the user's cache folder can put code there that AutoEdit then runs, with
  the folder permissions the user gave AutoEdit. A Python environment in the home folder, which
  is what pipx makes, has the same property.
- **The newest packages of the day.** The click takes the newest versions the `sam` extra allows.
  A release of Transformers that breaks SAM 3 shows as "installed, but it does not start" until a
  new build; the reversal in the decisions table pins the set.
- **An old build and a new index.** The constraints hold a build's own versions. If a later torch
  asks for a newer version of something the build holds, pip refuses with its own message, and
  the answer is a newer AutoEdit.
- **An update of AutoEdit keeps the packages folder** when the Python is the same. If a later
  `sam` extra asks for more than the folder holds, F67's limit applies: it reads as installed and
  does not start. Deleting `~/.cache/autoedit/packages` opens step 1 again. There is no button
  for that.
- **Closing AutoEdit during an install** can leave `<folder>.part`, up to several GB on Linux.
  The next Install removes it. Two AutoEdit windows that install at the same time share that
  folder; one of them fails with pip's message.
- **Duplicates.** The folder holds second copies of numpy, Pillow and a few small packages that
  are never imported: about 35 MB on the Mac.
- **Sizes on Windows and Linux** are unmeasured until the job's packages leg has run. The page
  says so there, as in F67.
- **PyTorch on Windows** from the default index has no GPU support. **On Linux** it brings
  NVIDIA's libraries whether or not a card is there (D9).
- **Windows without the Edge WebView2 runtime** falls back to an old engine and shows a broken
  page. Windows 11 brings the runtime. Not checked: whether the runner has it; the job reads its
  version and stops without it.
- **A Windows user name with letters outside ASCII**: untested, for the app and for torch in the
  cache folder below it.
- **Long paths on Windows.** torch's files have long paths, and the cache folder puts the user's
  folder in front. Whether pip in a build writes past 260 characters where Windows has long
  paths off is untested; the job's folder is about as deep as a user's.
- **Installing again on Windows while SAM 3 is loaded.** The folder from before cannot be removed
  while its libraries are in use. The app asks for a restart, and the next Install downloads
  again.
- **macOS 14** is the oldest system a build's libraries accept. The job runs on macOS 15, the
  oldest image GitHub offers, and the development Mac on macOS 27: nobody opens a build on
  macOS 14.
- **The command line of an installed app on Windows** prints nothing in a console. Use pipx there.
- **Linux**: the AppImage has no menu entry unless the desktop adds one. What the static runtime
  still needs from the system (FUSE's helper program) was not established. Graphics drivers in
  virtual machines can leave Qt's window blank. One distribution is checked by a person.
- **The certificate list** is the build's, so an old build has an old list.
- **Not built:** Intel Macs, ARM on Windows or Linux, a universal macOS build, auto-update, file
  associations, store packages (Mac App Store, Microsoft Store, Flatpak, Snap, Homebrew, winget),
  removing the packages from inside the app.
- **The self-test** proves a loaded document, not a working page.
- **Licences** were read from the packages' metadata on the Mac. The Windows and Linux builds
  hold other distributions (pythonnet, PySide6); their notices come from the same function and
  were not read. NVIDIA's libraries are never in a build; the user fetches them.
- **From memory, not read:** Apple's yearly price; Nuitka's, cx_Freeze's and PyApp's rows in
  section 1; that virus scanners flag PyInstaller programs.

## Found on the way

1. **"Warn on first open" understates it.** The plan's entry and UI-minimal both say unsigned
   builds warn on first open. On macOS 15 and later there is no button in the warning: the user
   must find System Settings › Privacy & Security and choose Open Anyway within about an hour,
   and one test of 2026 found not even that under default settings. On Windows, Microsoft's own
   table calls an unsigned program a strong SmartScreen block, says a new paid certificate still
   warns at first, and Smart App Control blocks with no override. D1 is a larger decision than
   the entry's words suggest, and on macOS it may not be a choice (O2).
2. **"A build holds the core, the app and the stub" is not enough.** It also has to hold pip,
   a certificate list and all of Python's library, or step 1 and the editor's download cannot
   work in it.
3. **"LightCraft as it does today" needs certificates.** Its download uses `urllib`, which finds
   none in a frozen program on a computer without Python. On the development Mac and on the
   runners it would have passed and then failed for every user.
4. **The development `.venv` holds an old install of AutoEdit.** Its metadata lists extras the
   project no longer has and lacks `app`. Tests do not notice, because they import from `src`.
   A build made in `.venv` would hold the wrong things, which is one more reason to build from
   the wheel. `pip install -e .` again refreshes it; the owner's call.
5. **`release.yml` uses actions by tag** (`@v4`, `@v5`, `@v2`, `@release/v1`), while `ci.yml` and
   `privacy.yml` pin by commit. The new workflow pins by commit. Pinning `release.yml` is a small
   follow-up. Fixed since: `release.yml` names the commits its tags named on 6 December 2026
   (checkout v4.4.0, setup-python v5.6.0, gh-action-pypi-publish v1.14.3, action-gh-release
   v2.6.2), and `tests/test_packaging.py` fails on any workflow that uses an action by tag.
6. **An installed app cannot add an extra.** `doctor` answers a missing HEIC reader with a pip
   command. In an installed app HEIC photos simply do not open (D10). Bundling `pillow-heif`
   needs a licence look first: from memory its wheels carry an encoder under the GPL, and a
   decode-only sibling exists for that reason.
7. **The `app` extra has no OpenCV.** `edit/filters.py` measured its blur path 20 times faster on
   a 22 MP frame. Neither `pipx install "autoedit[app]"` nor an installer build gets it.
8. **A second start is silent** on Windows and Linux: the port is busy, and a windowed program
   shows no trace. The launcher's message box now says the app's own sentence.
9. **`paths.configs_dir()` prefers `./configs` of the start folder.** An installed app started
   from a folder with a `configs` subfolder would take its tuning from there. The launcher sets
   `AUTOEDIT_CONFIGS_DIR`.
10. **F64's note on Windows output applies here too**: `doctor` prints an arrow and a dash that a
    cp1252 pipe cannot encode. The launcher makes its streams replace such letters; the same
    lines can still fail under `pipx` on Windows. Fixed since (2026-12-08): `autoedit/__init__.py`
    does the same for every way in, `pipx` included.
11. **Inno Setup is on the Windows runner** (6.7.1), so the Windows leg downloads nothing.
12. **F67's sizes for Windows and Linux** get their numbers from this feature's job. Done
    2026-12-08: an installer build's packages folder took 992 MB on macOS, 938 MB on Windows and
    5.6 GB on Linux; `models._PACKAGES_GB` says 1.0, 0.9 and 5.6 GB.
13. **Windows needs `python3.dll`.** safetensors, tokenizers and psutil ship one wheel for every
    Python 3, and on Windows those load `python3.dll`. Nothing in the build needed it, so
    PyInstaller left it out, and after `models install` the Windows build's `doctor` said "DLL
    load failed while importing _safetensors_rust". The spec file adds it on Windows. The next
    build's `doctor` says "sam3 backend: ready".
14. **pywebview's no-select style.** With `text_select` left False, pywebview adds a style that
    stops text selection, and the page's policy (`style-src 'self'`) refuses it: the hash in the
    Linux log is that style's. So text was always selectable, and Qt printed the refusal as an
    error. `desktop.run` now passes `text_select=True`.
15. **Linux's packages are 5.6 GB.** On Linux pip's torch brings CUDA 13 and triton: 19 wheels,
    about 2.5 GB beside torch's own 539 MB, of use only with an Nvidia GPU. PyTorch publishes a
    CPU-only torch on its own package index, not measured here. Which one Linux gets is D9.
16. **R9 and R3, from the job's logs.** PyInstaller skipped two subpackages on macOS and Linux,
    numpy's test packages (they import pytest), and on Windows also `curses` (no `_curses`
    there). The app uses none of them. pip's lines do reach the pipe on Windows.

## Sources

Read on 2026-12-04 unless said otherwise.

- PyInstaller 6.22.3 documentation, pyinstaller.org: using spec files, hooks, notes about
  specific features, common issues and pitfalls. PyInstaller's source on GitHub, branch
  `develop`: `PyInstaller/utils/hooks/__init__.py` (how submodules are collected) and
  `PyInstaller/hooks/rthooks/pyi_rth_multiprocessing.py` (worker processes of a frozen program).
- Briefcase 0.4.7 documentation, briefcase.beeware.org: the macOS, Windows and Linux platform
  pages, AppImage among them.
- pywebview's freezing guide, pywebview.flowrl.com; and the source of pywebview 6.2.1, pip 25.2
  and 26.3 as installed here.
- pypi.org: torch 2.15.0, PySide6 6.12.1, QtPy 2.4.3, pyinstaller, pyinstaller-hooks-contrib,
  certifi.
- GitHub's runner images, github.com/actions/runner-images: the README (the images on offer) and
  the Windows Server 2025 list.
- github.com/AppImage/type2-runtime (README) and github.com/AppImage/appimagetool, and the
  releases of both through GitHub's API.
- Ubuntu's bug 2046844 on AppArmor and unprivileged user namespaces, bugs.launchpad.net.
- Microsoft Learn, the page on code signing options (dated 2026-10-29) and the Smart App Control
  overview; Microsoft Support, the Smart App Control questions and answers.
- Apple's macOS 27 user guide on opening an app from an unknown developer; The Eclectic Light
  Company, 2026-08-11, on what macOS 26.6.1 does with an ad hoc signed app.
- jrsoftware.org: Inno Setup's download page and licence.
- SignPath Foundation's conditions for open-source projects, signpath.org.

## Result (2026-12-04, unattended run)

**Built, without a build.** T1 and T4 as written, from the Planner's prototype, with the changes
below; T5 except the two held texts. Not run, because each needs the owner: T2 (the first build on
the Mac, after D2), T3 (one real Install in it, after D11), T6 (the walk, against a built program),
and O1 to O6. Nothing was installed or downloaded; the only network reads were GitHub's API for the
four actions' commits and the two AppImage checksums, which match section 5.

**Checks.**

- Both suites green: 1,504 passed, 5 skipped on the system Python and 1,509 passed on `.venv`
  (1,489 and 1,494 before), again after the Checker's fixes below.
- `autoedit run ./test-corpus … --backend stub` completes with sidecars and a manifest, and both
  exports hash as before (`quality-smoke-dark.jpg` `3e44a07c…`, `quality-smoke-neutral.jpg`
  `0061bac6…`). No tone report: nothing in tone, exposure or decode changed.
- The job's "built program runs" step against `installer/launcher.py` on the system Python, with a
  scratch cache and profile: `doctor`, a stub batch on one worker and on two (two sidecars each),
  the page from `ui --no-open`. Not frozen: this proves the launcher, not PyInstaller.
- `.github/workflows/installers.yml` parses; every action is pinned by commit.
- `scripts/check_public_repo.py` passes; the new files hold no home-folder path, secret or name.
- Each guard added after the review fails its test when taken out (five mutations, five failures).

**The Checker (Opus, high)** found two medium and five low points; all are fixed:

1. Medium: with signing on, the notary key and an unlocked keychain stayed available to every later
   step, the built program and the freshly fetched SAM 3 packages among them. Now
   `installer/macos-keychain.sh` makes a keychain inside the Freeze step and again inside the Wrap
   step, and deletes it, the certificate file and the notary key when that step's shell ends; the
   secrets reach those two steps only, on macOS only, and are unset once imported.
2. Medium: a refused second move (the new folder into place) left the working packages only in
   `<tag>.old`, where the next Install would delete them. The folder from before is now moved back,
   and the message no longer blames "the ones from before" when the new files are the ones in use.
3. A refused move left the whole download in `<tag>.part`; it is removed, since the next Install
   downloads again in any case.
4. `SECURITY.md` said the unsandboxed Linux window shows AutoEdit's own page only; it also shows
   the editor it fetched and the photos opened in them. And `QTWEBENGINE_DISABLE_SANDBOX` was
   inherited by every program the app opens (`xdg-open`, LightCraft's own app). `web/desktop.py` now
   drops it from the environment once the first page has loaded, when Qt has read it.
5. `--pip` in a build without the wheel put the start folder first on the import path; it now says
   "This build of AutoEdit carries no pip." and exits 2.
6. Test 2 could not tell `sys.path.append` from `site.addsitedir`; the stand-in now writes a `.pth`
   file that sets a variable if it is ever run.
7. The `--pip` child opened `app.log` with "w" and emptied the running app's log; it writes
   `pip.log`, and the job reads that one when the pipe is empty. Whether pip's lines reach the pipe
   on Windows at all (R3) is still for the job to show.

**Changed from the text above,** besides those fixes: a packages folder is replaced by moving the
old one aside first (section 2); the job holds only whether a secret is set, never the secret
(section 6); `release.yml` is unchanged, and README's Download part and APP_GUIDE's "Installed app"
wait for the first release that carries the files ("Decisions taken without the owner").

**Open, in order:** D2 then T2 (the first build; the sizes go into section 1); D11 then T3; the walk
(T6); O2 (an unsigned `.dmg` on macOS 27); O3 (a push, so the job runs on three systems); D3 and O4;
D1, D5 and D6 before anything is handed out; then the `installers` job in `release.yml`, the
README's Download part and APP_GUIDE's "Installed app".

## First build, in CI (2026-12-08)

O3 is done: pull request 1 ran the job on the three systems. Windows failed twice first: its
batches wrote sidecars in the code page (fixed by writing every text file as UTF-8, see the
changelog), then SAM 3 lacked `python3.dll` (item 13 of "Found on the way"). The third run, at
commit 0c7eaf7, passed on all three:
`check_build.py` found no problem; the built program ran `doctor`, the two stub batches and the
page; `app --self-test` opened the window; and after `models install`, `doctor` said "sam3 backend:
ready". The sizes and times are in section 1, the packages' sizes in item 12, and what the logs
showed in items 14 to 16.

This covers T2's checks on the macOS 15 runner, except `hdiutil attach`, and T3 up to `doctor`.
O2 can now fetch the run's artefact, so a build on the development Mac is needed only to try a
change before a push. Still open: T3's one photo with `--backend sam3` in a built program (it needs
the weights), the walk (T6), O2, O4 to O6, D1, D3, D5, D6 and D9.

**Open, in order:** O2 and the walk, from the run's macOS artefact; T3's photo; D9; D3 and O4; D1,
D5 and D6 before anything is handed out; then the `installers` job in `release.yml`, the README's
Download part and APP_GUIDE's "Installed app".

## The walk (T6), on the run's macOS build (2026-12-08)

The session downloaded `installer-macOS` of the run at commit d7fc23e; the `.dmg` matched the
SHA-256 beside it. `hdiutil attach` showed `AutoEdit.app` and the link to Applications, the one
check of T2 the job does not make. The app is 74 MB unpacked, signed ad hoc, asks for macOS 14.0,
and carries the placeholder bundle identifier (D6). The walk ran against `AutoEdit ui --no-open`
on a free port, with a scratch profile and `XDG_CACHE_HOME`, `HF_HOME` and `XDG_CONFIG_HOME` on
scratch folders. Every step passed:

1. The page loads from the frozen program, and the console is empty.
2. Try a sample set, then Automatic edit: three exports, three sidecars and `run.json` in the
   scratch profile's `samples/landscapes-v1/AutoEdit Exports/`. The result names the scene
   (Landscape, 3 photos), and **Why** shows each sidecar's notes. The sidecars name no model:
   the stub.
3. The setup card shows its three steps and **Install** under step 1, with "About 1 GB on this
   disk." The page prints 1.0 as 1; `models status` prints "about 1.0 GB".
4. Photo editor: **Download and open** fetched LightCraft 0.21.1 over HTTPS, so the certificates
   the build carries work. It unpacked 51 MB into the scratch cache, and the sample opened in it
   behind LightCraft's own welcome dialog.
5. Check this computer: `doctor`'s text, and "backend "auto" would use: stub". It called the
   profile's `projects` and `samples` folders "not a config file, ignored", though the app makes
   both. Fixed: `doctor` counts them as its own.
6. `app --self-test` exited 0 after 17 s.
7. A second `app` on the same profile exited 1 with the busy-port sentence, after a traceback: the
   launcher prints one for every error, so that `app.log` has it. No message box opened. After
   the first was stopped, no AutoEdit was left running.
8. The scratch cache held `autoedit/lightcraft-web-0.21.1` and nothing else, with no `packages`
   folder. The scratch `HF_HOME` stayed empty, and nothing changed in the home folder's
   `.cache/autoedit` or `.config/autoedit`.

**Open, in order:** O2, the owner opening the run's `.dmg` as a browser download marks it; T3's
photo; D9; D3 and O4; D1, D5 and D6 before anything is handed out; then the `installers` job in
`release.yml`, the README's Download part and APP_GUIDE's "Installed app".

## T3: SAM 3 in the built Mac app (2026-12-09)

The owner said yes to D11 on 2026-12-09. On the run's macOS build from the walk, with a scratch
`XDG_CACHE_HOME`, `XDG_CONFIG_HOME` and profile, and `HF_HOME` on this Mac's Hugging Face cache
with `HF_HUB_OFFLINE=1`, so that the weights were read and nothing there was fetched or written:

- `models install` exited 0 after 50 s. pip's lines appeared, about 190 MB of wheels, and the
  packages folder took 992 MB.
- `doctor` named torch on MPS, said "sam3 backend: ready", and "auto" would use SAM 3.
- `run … --backend sam3` loaded the weights, and the sidecar and `run.json` name `"backend":
  "sam3"`. On `quality-smoke-neutral.jpg`, a flat test frame, SAM 3 found none of its eight things
  (9.9 s). On the sample set's `01-morning.jpg` it found sky, mountain, snow, grass and water, and
  edited each (7.7 s).
- Nothing changed in the Hugging Face cache, or in the home folder's `.cache/autoedit` and
  `.config/autoedit`. The scratch cache was deleted.

R1, torch or Transformers failing to import in the frozen program, does not happen on the Mac: no
module is missing. On Windows and Linux the job shows `doctor` ready, but no real edit.

**Open, in order:** O2, the owner opening the run's `.dmg` as a browser download marks it; D9; D3
and O4; D1, D5 and D6 before anything is handed out; then the `installers` job in `release.yml`,
the README's Download part and APP_GUIDE's "Installed app".

## The owner's go (2026-12-09)

The owner took the defaults of D1, D5 and D9, and chose `io.github.rawf4sh.autoedit` for D6
(answer 4 above). `installer/build.py` carries the identifier. `release.yml` gains the
`installers` job of section 6, `publish` waits for it, and the release attaches
`installers/*/AutoEdit-*`: the three files and their `.sha256`. `tests/test_packaging.py` counts
a workflow of this repository (`./…`) as pinned, since it comes from the same commit.

Not run yet: a tag. The next one builds the three installers, the packages leg included, and a
leg that fails stops the release.

Later the same day the owner chose 0.3.0 on the GitHub release page only (F64). The README's
Download part and APP_GUIDE's "Installed app" are written from "The docs (T5)", with one change
that D1's default asks for: Windows and Linux are offered to everyone, and the `.dmg` to testers
until it is signed; on a Mac the README points to pipx.

**Open, in order:** the merge of pull request 1, then the owner's tag `v0.3.0`; O2, on which the
README's steps for testers rest; D3 and O4; Apple's programme before the README offers the `.dmg`
to everyone (D1).

## The first release (2026-12-09)

The owner merged pull request 1 and pushed the tag `v0.3.0`. Every leg of the release job passed,
the packages leg included, and the release page carries the three files with their `.sha256`: a
`.dmg` of 42.1 MB, a Windows installer of 34.5 MB and an AppImage of 264.7 MB. Each `.sha256`
names the hash GitHub gives for its file. The Windows one ends its line in CR LF, as Python
writes text on Windows, and `shasum -c` and `sha256sum -c` on this Mac then look for a file whose
name ends in CR. `installer/build.py` writes LF on every system from the next release, and on the
owner's yes the 0.3.0 page's file was replaced the same day by a copy with LF and the same hash.

**Open, in order:** O2, on which the README's steps for testers rest: the `.dmg`, downloaded
from the release page in a browser; D3 and O4; Apple's programme before the README offers the
`.dmg` to everyone (D1).
