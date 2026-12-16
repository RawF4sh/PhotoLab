# F64. A release that installs

Status: done (2026-12-09): 0.3.0 is out on the GitHub release page. Size S. Phase 13 of
[FEATURE_PLAN.md](../FEATURE_PLAN.md).

## Goal

Nobody outside can install a release, because there is none. The version is still 0.2.0, the
checkout holds no release tag, and the release job would stop at its own check, which looks in
the wheel for `autoedit/web/static/index.html`, a page that F49 deleted. Nothing installs the
built wheel and runs it, and CI never runs on Windows, one of the three platforms the owner named
for the app. This feature makes a tag produce a release whose wheel installs and runs, proves that
on every push, and adds Windows to the tests. The version number, the tag and where the release
goes stay the owner's.

## Design

**The packaging test.** `tests/test_packaging.py` reads `pyproject.toml` with `tomllib` and needs
no build. It lists the files the `package-data` patterns select, as setuptools reads them (a glob
inside the package's folder, where `*` does not cross a `/`), and the data files the package
reads: every file under `src/autoedit/configs` and `src/autoedit/web/static`, hidden files apart.
Every data file must be shipped by a pattern, and every pattern must ship a file, so a copy of
`pyproject.toml` that loses any one pattern fails; the test removes each pattern in turn.
`autoedit.__version__` must equal the project's version. The pattern `static/*` has shipped
nothing since F49 moved the page into `static/app/`, and it goes.

**The release job.** `release.yml` checks the built wheel against the checkout: every data file
the packaging test lists must be in it, so the check cannot name a file that no longer exists. It
also stops when the tag is not `v` followed by the project's version, so a wheel numbered 0.2.0
cannot go out under a tag `v0.3.0`. PyPI runs only when the repository variable `PUBLISH_TO_PYPI`
is `true`. Without it a tag makes a GitHub release with the wheel and the sdist, so either answer
of the owner's works with no edit to the job.

**The install job.** `ci.yml` gains `install` (Ubuntu, Python 3.12), on every push to `main` and
every pull request. It builds the wheel, installs it with the `ui` extra into a new environment in
the runner's temporary folder and, from there, outside the checkout:

- checks that `autoedit` is imported from that environment, not from the checkout;
- runs `autoedit doctor`;
- makes the smoke corpus with `scripts/make_smoke_corpus.py` and edits it with `autoedit run`
  and `--backend stub`, which must leave a sidecar per photo and the run's `run.json`;
- starts `autoedit ui --no-open` and requests `/` once: the answer must be the app's page.

**Windows.** `windows-latest` joins the test matrix. The test step sets `PYTHONPATH` through
`env:`, so the same command runs in PowerShell. Two changes let one Windows run show every failure
at once:

- `tests/run_all.py` counts a test file that cannot be imported as one failure and goes on. It
  used to stop the whole run there.
- `tests/test_experiments.py` is skipped where Python has no `resource` module, which is Windows.
  `autoedit.experiments` reads peak memory from it. That tool serves the quality benchmark in
  `scripts/`, not the app.

Whatever else fails on Windows is fixed, or listed in the result with its reason, after the
owner's next push.

**README.** Installing a release: the wheel from the release page with `pipx` and the `app`
extra, then `autoedit app`, or `autoedit ui` for a browser tab.

No new runtime dependency. `build` is installed in CI only.

## Files

`tests/test_packaging.py` (new), `pyproject.toml`, `tests/run_all.py`, `tests/test_experiments.py`,
`.github/workflows/ci.yml`, `.github/workflows/release.yml`, `README.md`, `CHANGELOG.md`,
`docs/FEATURE_PLAN.md` and this spec. No protected area.

## Tasks

| Task | Tier | What | Proof |
|---|---|---|---|
| T1 | Session | The packaging test, the pattern, `run_all.py`, the skip | `PYTHONPATH=src python3 -m pytest -q tests/test_packaging.py` |
| T2 | Session | `ci.yml`, `release.yml`, README | The workflows parse; the install job's script, run on the development machine |
| T3 | Session | The offline install, both suites, the stub run | "Done when" |
| T4 | Checker (Opus, high) | The diff against this spec, read-only | Findings as `file:line` |

## Done when

- `tests/test_packaging.py` passes, and fails on a copy of `pyproject.toml` that loses any one
  pattern.
- On the development machine, a wheel built into a scratch folder and installed into a fresh
  environment, with no download, completes the stub run outside the checkout and serves the app's
  page, with `autoedit` imported from that environment.
- Both suites green: `PYTHONPATH=src python3 tests/run_all.py` and
  `PYTHONPATH=src .venv/bin/python tests/run_all.py`. The stub run completes.
  `python3 scripts/check_public_repo.py` passes.
- No tone report: no op, rule or pixel changes.
- Open until the owner's next push and tag: the Windows job and the release job themselves.

## Owner

- The version number and the tag. The release job checks that they agree.
- PyPI, or the GitHub release page only. For PyPI: the repository variable `PUBLISH_TO_PYPI` set
  to `true`, and a Trusted Publisher for this repository and `release.yml` on pypi.org. Whether
  the name `autoedit` is free on PyPI was not checked: nothing was fetched.

**Answered on 2026-12-09:** 0.3.0, so the tag `v0.3.0`, on the GitHub release page only:
`PUBLISH_TO_PYPI` stays unset.

## Decisions taken without the owner

| Decision | Chosen | Reverse it by |
|---|---|---|
| Where a release goes until the owner answers | The GitHub release page. PyPI waits for `PUBLISH_TO_PYPI`, because publishing there without a Trusted Publisher fails and would stop the job before the GitHub release | Remove the `if:` of the PyPI step |
| The tag and the version | The release job stops when the tag is not `v` plus the project's version | Remove that step |
| The pattern `static/*` | Removed: it ships nothing. The test also fails on a pattern that ships nothing | Restore it and drop that check |
| A test file that cannot be imported | `run_all.py` counts it as a failure and runs the rest | Let the exception through again |
| `tests/test_experiments.py` without `resource` | Skipped, with the reason | Make `autoedit.experiments` read peak memory another way on Windows |
| Where the install job runs | Ubuntu only. The wheel is pure Python and the same on every platform; Windows runs the tests | Give `install` the test job's OS matrix |
| The Windows jobs | They count from the first push, as the plan has them: no `continue-on-error`, and no `PYTHONUTF8`, which would hide what a Windows user meets. A push can be red until their failures are fixed | `continue-on-error: ${{ matrix.os == 'windows-latest' }}` on the test job |

## Result

Built on 2026-12-02 by the session; checked by a Checker (Opus, high).

- **The packaging test** failed on the old `pyproject.toml`: `static/*` ships nothing. Without
  that pattern it passes, and it fails with either remaining pattern removed (the test removes
  each in turn).
- **Both suites green:** 1,460 passed and 4 skipped on the system Python (the four need
  `tifffile`), 1,464 passed on `.venv`. The stub run is byte-identical to the one before, with
  sidecars equal apart from timings.
- **`tests/run_all.py`**, on a scratch copy holding a test file that cannot be imported: one
  failure, the next file still runs, exit 1. `tests/test_experiments.py` is skipped when `resource`
  cannot be imported, and passes (19) when it can.
- **The offline install on the development machine.** The wheel (657 kB, 51 data files) was built
  with `python3 -m build --wheel --no-isolation` from a copy of the working tree, and installed
  into a new environment with `pip install --no-index`: nothing was downloaded. uv's cache lacked
  `fastapi`, so the environment reads the interpreter's own packages
  (`--system-site-packages`). The `install` job's script then ran as written, apart from those
  two install lines. `autoedit` loaded from the new environment; `doctor` read the packaged
  configs; the stub run left two sidecars and `run.json`; and `/` answered 200 with the app's
  page. The server was stopped afterwards. This run cannot show that the `ui` extra names every
  package the app needs, because the interpreter's packages are visible; the clean environment in
  CI can. The Checker found that the app needs nothing beyond `fastapi` and `uvicorn`.
- **The release job's check**, run on that wheel: it passes under `v0.2.0` ("all 51 data files"),
  stops under `v0.3.0`, and stops on a copy of the wheel without `static/app/index.html`.
- **The workflows parse.** GitHub has not run them yet: the Windows jobs, the install job and the
  release job wait for the owner's next push and tag.
- **The Checker** found no blocking defect. Acted on: the README now says that the window needs
  GTK or Qt on Linux, how to give pipx a newer Python, and the CHANGELOG says the test checks the
  patterns, not a built wheel. Left as they are:
  - The Windows jobs will likely fail at first. Windows writes piped output as cp1252, and
    eight `print` calls in `src` contain `→` or `—`, so a test that reaches one raises
    `UnicodeEncodeError`. That is fixed in the code after the first run (decision above).
  - CI installs the `ui` extra, as the plan says, not the `app` extra that the README names:
    `pywebview`, `rawpy` and `tifffile` are never installed from the wheel in CI.
  - `autoedit doctor` always exits 0, so its step catches a crash only.
  - pipx's direct-URL form in the README was not tried: pipx is not installed here, and nothing
    was fetched.

**2026-12-09.** The Windows tests and the install job passed on pull request 1 (2026-12-08). The
version is 0.3.0, and `CHANGELOG.md` gathers every unreleased section under it. The release job's
check, run on a wheel built from a scratch copy of the tree, passes under `v0.3.0` ("all 52 data
files") and stops under `v0.2.0`. Open: the merge of pull request 1, then the owner's tag; the
release job runs then, for the first time.

**The release (2026-12-09).** The owner merged pull request 1 and pushed the tag `v0.3.0`. The
release job ran for the first time and passed: its check printed "v0.3.0: the wheel carries all
52 data files", PyPI was skipped, and the release page carries the wheel, the sdist and F69's
three installers, each with its `.sha256`.
