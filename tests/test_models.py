"""F14, F67: model manager and selection setup. Stand-ins replace models._hub, _environment, _pip and
_versions: nothing here touches the network, pip, the real Hugging Face cache or a real token."""

import ast
import contextlib
import fnmatch
import io
import os
import shlex
import sys
import types
from pathlib import Path

from autoedit import cli, models, segment

GB = 3_400_000_000
TOKEN = "hf_" + "Zq9" * 11
VENV, SHARED, NO_PIP, FROZEN = (False, True, True), (False, False, True), (False, True, False), (True, False, False)
PYTHON = "/opt/autoedit/venv/bin/python"
_PKGS = ("torch", "transformers", "torchvision", "accelerate", "huggingface_hub")


class GatedRepoError(Exception):
    pass


class _Hub:
    def __init__(self, repos=None, fail=None):
        self.repos = repos if repos is not None else []
        self.fail = fail
        self.downloads = []
        self.tokens = []
        self.patterns = []
        self.ignores = []
        self.deleted = []
        self.scans = 0

    def scan_cache_dir(self):
        self.scans += 1
        hub = self
        def delete_revisions(*hashes):
            return types.SimpleNamespace(execute=lambda: hub.deleted.append(hashes))
        return types.SimpleNamespace(repos=self.repos, delete_revisions=delete_revisions)

    def snapshot_download(self, repo_id, token=None, allow_patterns=None, ignore_patterns=None):
        self.downloads.append(repo_id)
        self.tokens.append(token)
        self.patterns.append(allow_patterns)
        self.ignores.append(ignore_patterns)
        if self.fail:
            raise self.fail
        return "/cache/sam3"


def _repo(repo_id="facebook/sam3", hashes=("a1", "b2"), files=("model.safetensors", "config.json")):
    return types.SimpleNamespace(
        repo_id=repo_id, repo_type="model", size_on_disk=GB, repo_path="/cache/x",
        revisions=[types.SimpleNamespace(commit_hash=h, files=[types.SimpleNamespace(file_name=f) for f in files])
                   for h in hashes])


@contextlib.contextmanager
def _fakes(hub=None, env=None, pip=None, versions=None):
    """Replace the four seams of models.py; one that is not given fails the test when called.
    A hub that is an exception is raised by `_hub()`."""
    def refuse(name):
        def f(*a, **k):
            raise AssertionError(f"models.{name} was called and this test gave no stand-in for it")
        return f

    def the_hub():
        if isinstance(hub, BaseException):
            raise hub
        return hub

    seams = {"_hub": the_hub if hub is not None else refuse("_hub"),
             "_environment": (lambda: env) if env is not None else refuse("_environment"),
             "_pip": pip or refuse("_pip"), "_versions": versions or refuse("_versions")}
    old = {k: getattr(models, k) for k in seams}
    for k, v in seams.items():
        setattr(models, k, v)
    try:
        yield
    finally:
        for k, v in old.items():
            setattr(models, k, v)


@contextlib.contextmanager
def _specs(missing=()):
    """find_spec says the packages of the extra are there, except the named ones."""
    real = models.importlib.util.find_spec
    models.importlib.util.find_spec = lambda name, *a: (None if name in missing else object()) if name in _PKGS \
        else real(name, *a)
    try:
        yield
    finally:
        models.importlib.util.find_spec = real


@contextlib.contextmanager
def _python(path):
    old = sys.executable
    sys.executable = path
    try:
        yield
    finally:
        sys.executable = old


@contextlib.contextmanager
def _stub_backend(name="stub"):
    old = segment.resolve_backend
    segment.resolve_backend = lambda backend="auto": name
    try:
        yield
    finally:
        segment.resolve_backend = old


def _with(hub, fn, missing=()):
    with _fakes(hub, env=VENV), _specs(missing):
        return fn()


def _cli(hub, argv, missing=(), backend="stub"):
    buf, err = io.StringIO(), io.StringIO()
    def go():
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err), _stub_backend(backend):
            return cli.main(argv)
    code = _with(hub, go, missing)
    return code, buf.getvalue() + err.getvalue()


def test_status_cached_and_not():
    st = _with(_Hub([_repo()]), models.status)
    assert st["cached"] and st["size_bytes"] == GB and st["revisions"] == 2
    assert not _with(_Hub([]), models.status)["cached"]

    hub = _Hub([_repo()])
    st = _with(hub, models.status, missing=("huggingface_hub",))
    assert not st["hub"] and not st["cached"] and hub.scans == 0


def test_status_names_the_missing_steps_in_order():
    everything = ("torch", "transformers", "torchvision", "accelerate", "huggingface_hub")
    assert _with(_Hub(), models.status, everything)["steps"] == ["packages", "licence", "weights"]
    assert _with(_Hub([]), models.status)["steps"] == ["licence", "weights"]
    assert _with(_Hub([_repo()]), models.status, ("torch",))["steps"] == ["packages"]
    assert _with(_Hub([_repo()]), models.status, ("torchvision",))["steps"] == ["packages"]
    # no huggingface_hub: the cache cannot be read, so the weights count as missing too
    assert _with(_Hub([_repo()]), models.status, ("huggingface_hub",))["steps"] == ["packages", "licence", "weights"]
    st = _with(_Hub([_repo()]), models.status)
    assert st["steps"] == [] and st["restart"] == False and st["token_url"] == models.TOKEN_URL
    assert st["weights_gb"] == models.WEIGHTS_GB and st["install"]["can"] == True
    # a stopped download: the small files are there, no weights file
    st = _with(_Hub([_repo(files=("config.json", "tokenizer.json"))]), models.status)
    assert st["cached"] == False and st["size_bytes"] == GB and st["steps"] == ["licence", "weights"]
    for key in ("repo", "licence_url", "torch", "transformers", "hub", "cached", "size_bytes", "revisions", "path"):
        assert key in st


def _plan(env, python=PYTHON):
    with _fakes(env=env), _python(python):
        return models.install_plan()


def test_install_plan_by_environment():
    packages = list(models.SAM_PACKAGES)
    plan = _plan(VENV)
    assert plan["can"] == True and plan["why"] == ""
    assert shlex.split(plan["command"]) == [PYTHON, "-m", "pip", "install", *packages]
    plan = _plan(NO_PIP)
    assert plan["can"] == False and plan["why"] == "no-pip"
    assert plan["command"].startswith("uv pip install --python")
    assert shlex.split(plan["command"])[-4:] == packages
    plan = _plan(SHARED)
    assert plan["can"] == False and plan["why"] == "shared"
    assert shlex.split(plan["command"]) == [PYTHON, "-m", "pip", "install", *packages]
    plan = _plan(FROZEN)
    assert plan["can"] == False and plan["why"] == "frozen" and plan["command"] == ""


def test_the_command_is_quoted_for_each_shell():
    exe = "/opt/auto edit/venv/bin/python"
    argv = [exe, "-m", "pip", "install", *models.SAM_PACKAGES]
    posix = models._shell(argv, windows=False)
    assert shlex.split(posix) == argv and "'torch>=2.4'" in posix and "'/opt/auto edit/venv/bin/python'" in posix
    win_exe = "C:\\Program Files\\Py\\python.exe"
    win = models._shell([win_exe, "-m", "pip", "install", *models.SAM_PACKAGES], windows=True)
    assert win == (f'"{win_exe}" -m pip install "transformers>=5.12" "torch>=2.4" '
                   '"torchvision>=0.19" "accelerate>=1.0"')


PIP_ARGS = ["install", "--require-virtualenv", "--disable-pip-version-check", "--no-input",
            "--no-cache-dir", "--progress-bar", "off", *models.SAM_PACKAGES]


def _same_versions():
    return {"numpy": "2.0", "torch": "2.5"}


def test_install_runs_pip_only_in_an_environment_of_its_own():
    import pytest

    calls, said = [], []

    def pip(args, say):
        calls.append(list(args))
        say("Collecting torch")
        say("Installed torch")
        return 0

    old = models._RESTART
    try:
        for env in (SHARED, NO_PIP, FROZEN):
            with _fakes(env=env, pip=pip):
                with pytest.raises(PermissionError):
                    models.install(said.append)
            assert calls == [] and said == []
        with _fakes(env=VENV, pip=pip, versions=_same_versions):
            out = models.install(said.append)
        assert calls == [PIP_ARGS] and said == ["Collecting torch", "Installed torch"]
        assert out == {"restart": False, "replaced": []}
    finally:
        models._RESTART = old


def test_a_failed_install_and_a_replaced_package():
    import pytest

    old = models._RESTART
    models._RESTART = False

    def failing(args, say):
        for i in range(1, 8):
            say(f"line {i}")
        return 1

    try:
        with _fakes(env=VENV, pip=failing, versions=_same_versions):
            with pytest.raises(RuntimeError) as e:
                models.install(lambda text: None)
        text = str(e.value)
        assert all(f"line {i}" in text for i in range(3, 8)) and "line 2" not in text and "line 1" not in text

        seen = iter([{"torch": "2.3", "numpy": "2.0"}, {"torch": "2.5", "numpy": "2.0", "new": "1"}])
        with _fakes(env=VENV, pip=lambda args, say: 0, versions=lambda: next(seen)):
            out = models.install(lambda text: None)
        assert out == {"restart": True, "replaced": ["torch"]}
        with _fakes(_Hub(), env=VENV), _specs():
            assert models.status()["restart"] == True
    finally:
        models._RESTART = old


def test_download_passes_the_token_and_no_error_carries_it():
    import pytest

    env_before = dict(os.environ)
    hub = _Hub()
    assert _with(hub, lambda: models.download(token=TOKEN)) == "/cache/sam3"
    _with(hub, models.download)
    _with(hub, lambda: models.download(token=""))
    assert hub.tokens == [TOKEN, None, None]
    # The eight files of facebook/sam3 that Transformers loads (the development machine's cache).
    names = ("config.json", "merges.txt", "model.safetensors", "processor_config.json", "special_tokens_map.json",
             "tokenizer.json", "tokenizer_config.json", "vocab.json")
    others = ("sam3.pt", "README.md", ".gitattributes", "sub/model.safetensors", "onnx/config.json")
    allow, ignore = hub.patterns[0], hub.ignores[0]
    try:
        from huggingface_hub.utils import filter_repo_objects
    except ImportError:   # the hub's rule: allowed by one pattern, ignored by none
        def filter_repo_objects(items, allow_patterns, ignore_patterns):
            return [n for n in items if any(fnmatch.fnmatchcase(n, p) for p in allow_patterns)
                    and not any(fnmatch.fnmatchcase(n, p) for p in ignore_patterns)]
    assert list(filter_repo_objects([*names, *others], allow_patterns=allow, ignore_patterns=ignore)) == list(names)

    # Raised fresh, so no error carries the hub's own (its request holds the token in its headers).
    with pytest.raises(models.Refused) as e:
        _with(_Hub(fail=GatedRepoError("nope")), lambda: models.download(token=TOKEN))
    assert isinstance(e.value, PermissionError)
    assert "hf auth login" in str(e.value) and models.LICENCE_URL in str(e.value)
    assert "huggingface-cli" not in str(e.value) and TOKEN not in str(e.value)
    assert e.value.__context__ is None and e.value.__cause__ is None

    with pytest.raises(RuntimeError) as e:
        _with(_Hub(fail=RuntimeError(f"bad header {TOKEN} here")), lambda: models.download(token=TOKEN))
    assert TOKEN not in str(e.value) and "bad header" in str(e.value)
    assert e.value.__context__ is None and e.value.__cause__ is None
    with pytest.raises(RuntimeError) as e:
        _with(_Hub(fail=PermissionError("cannot write the cache")), lambda: models.download(token=TOKEN))
    assert type(e.value) is RuntimeError and "cannot write the cache" in str(e.value) and e.value.__context__ is None

    with pytest.raises(PermissionError) as e:
        _with(_Hub(fail=PermissionError("cannot write the cache")), models.download)
    assert not isinstance(e.value, models.Refused)
    assert dict(os.environ) == env_before


def test_download_explains_a_gated_repo():
    import pytest

    def http(code, text):
        exc = Exception(text)
        exc.response = types.SimpleNamespace(status_code=code)
        return exc

    named = [type(n, (Exception,), {})("nope") for n in ("RepositoryNotFoundError", "LocalTokenNotFoundError")]
    for exc in (GatedRepoError("nope"), *named, http(401, "Unauthorized"), http(403, "Forbidden")):
        with pytest.raises(models.Refused) as e:
            _with(_Hub(fail=exc), models.download)
        assert models.LICENCE_URL in str(e.value) and "hf auth login" in str(e.value)
    for exc in (http(404, "Not found: weights-401-403.bin"), Exception("HTTP 401 in a message, no response")):
        with pytest.raises(Exception) as e:
            _with(_Hub(fail=exc), models.download)
        assert e.value is exc
    with pytest.raises(ValueError):
        _with(_Hub(fail=ValueError("other")), models.download)


def test_environment_reads_this_python():
    missing = object()
    saved = sys.prefix, sys.base_prefix, sys.executable, getattr(sys, "frozen", missing)
    try:
        sys.prefix, sys.base_prefix = "/opt/autoedit/venv", "/opt/python"
        frozen, venv, pip = models._environment()
        assert (frozen, venv) == (False, True) and pip == (models.importlib.util.find_spec("pip") is not None)
        sys.base_prefix = sys.prefix                       # a Python that other programs share
        assert models._environment()[:2] == (False, False)
        sys.frozen = True                                  # a frozen program (PyInstaller sets this)
        assert models._environment()[0] == True
        del sys.frozen
        sys.executable = ""                                # an embedded Python with no program to run
        assert models._environment()[0] == True
    finally:
        sys.prefix, sys.base_prefix, sys.executable = saved[:3]
        if saved[3] is missing:
            sys.__dict__.pop("frozen", None)
        else:
            sys.frozen = saved[3]


def test_without_the_hub_the_error_names_the_command():
    import pytest

    real_hub, missing = models._hub, object()
    saved = sys.modules.get("huggingface_hub", missing)
    sys.modules["huggingface_hub"] = None                  # `import huggingface_hub` raises ImportError
    try:
        with _fakes(env=VENV), _python(PYTHON):
            command = models.install_plan()["command"]
            with pytest.raises(RuntimeError) as e:
                real_hub()
        assert command and str(e.value) == "the SAM 3 packages are not installed: " + command
        with _fakes(env=FROZEN), pytest.raises(RuntimeError) as e:
            real_hub()
        assert str(e.value) == "the SAM 3 packages are not installed; this build cannot add them"
    finally:
        if saved is missing:
            sys.modules.pop("huggingface_hub", None)
        else:
            sys.modules["huggingface_hub"] = saved


def test_download_calls_the_hub():
    hub = _Hub()
    assert _with(hub, models.download) == "/cache/sam3"
    assert hub.downloads == ["facebook/sam3"]


def test_remove_deletes_every_revision():
    other = _repo("someone/else", ("z9",))
    hub = _Hub([other, _repo()])
    assert _with(hub, models.remove) == GB
    assert hub.deleted == [("a1", "b2")]
    hub = _Hub([other])
    assert _with(hub, models.remove) == 0 and hub.deleted == []


def test_cli_models():
    hub = _Hub([_repo()])
    code, out = _cli(hub, ["models", "status"])
    assert code == 0 and "weights:" in out
    code, out = _cli(hub, ["models", "remove"])
    assert code == 1 and hub.deleted == []
    code, out = _cli(hub, ["models", "remove", "--yes"])
    assert code == 0 and hub.deleted == [("a1", "b2")]
    code, out = _cli(_Hub(fail=GatedRepoError("x")), ["models", "download"])
    assert code == 2 and models.LICENCE_URL in out and "hf auth login" in out


def test_cli_status_lists_the_steps():
    everything = ("torch", "transformers", "torchvision", "accelerate", "huggingface_hub")
    code, out = _cli(_Hub(), ["models", "status"], everything)
    assert code == 0
    lines = [line for line in out.splitlines() if line.startswith("step:")]
    assert [line.split(":")[1].split(" (")[0].strip() for line in lines] == ["packages", "licence", "weights"]
    with _fakes(env=VENV):
        command, gb = models.install_plan()["command"], models.install_plan()["gb"]
    assert command in lines[0] and (f"{gb} GB" if gb else "not measured") in lines[0]
    assert "3.4 GB" in lines[2] and "hf auth login" in lines[2] and models.LICENCE_URL in lines[1]
    assert "setup: nothing is missing" not in out
    code, out = _cli(_Hub([_repo()]), ["models", "status"], backend="sam3")
    assert code == 0 and "setup: nothing is missing" in out and "step:" not in out


def test_missing_packages():
    err = RuntimeError("the SAM 3 packages are not installed: python -m pip install 'torch>=2.4'")
    with _fakes(err, env=VENV), _stub_backend():
        for argv in (["models", "download"], ["models", "remove"], ["models", "remove", "--yes"]):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                assert cli.main(argv) == 2
            assert "pip install" in buf.getvalue()
        with contextlib.redirect_stdout(io.StringIO()):
            assert cli.main(["models", "status"]) == 0


def test_models_imports_stay_lazy():
    tree = ast.parse(Path(models.__file__).read_text(encoding="utf-8"))
    tops = []
    for node in tree.body:
        if isinstance(node, ast.Import):
            tops += [a.name.split(".")[0] for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            tops.append((node.module or "").split(".")[0])
    assert tops and all(t in sys.stdlib_module_names for t in tops), tops


# --- F69: an installer build (a frozen program that carries pip's wheel) -------------------------

BUILD = (True, False, True)


@contextlib.contextmanager
def _build(tmp_path, files=("constraints.txt",)):
    """A cache of the test's own and a `_build` folder with the files an installer build carries.
    Everything it changed is put back: the import path too."""
    held = tmp_path / "held"
    held.mkdir(exist_ok=True)
    for name in files:
        (held / name).write_text("numpy==2.0\n", encoding="utf-8")
    old = models._BUILD, os.environ.get("XDG_CACHE_HOME"), list(sys.path)
    models._BUILD, os.environ["XDG_CACHE_HOME"] = str(held), str(tmp_path / "cache")
    try:
        yield
    finally:
        models._BUILD, sys.path[:] = old[0], old[2]
        if old[1] is None:
            del os.environ["XDG_CACHE_HOME"]
        else:
            os.environ["XDG_CACHE_HOME"] = old[1]


def test_a_build_with_pip_may_install_and_one_without_may_not(tmp_path):
    plan = _plan(BUILD)
    assert plan["can"] == True and plan["why"] == "" and plan["command"] == ""
    assert _plan(FROZEN)["why"] == "frozen"
    with _fakes(env=BUILD):
        assert models.install_hint() == ": Settings › Object selection setup in the app adds them"
    with _fakes(env=FROZEN):
        assert models.install_hint() == "; this build cannot add them"
    with _fakes(env=VENV), _python(PYTHON):
        assert models.install_hint() == ": " + models.install_plan()["command"]
    # The real _environment(): a frozen program has pip when the build carries its wheel.
    missing = object()
    saved = getattr(sys, "frozen", missing)
    sys.frozen = True
    try:
        with _build(tmp_path, files=()):
            assert models._environment()[::2] == (True, False) and models.build_file("pip-*.whl") == ""
        with _build(tmp_path, files=("pip-25.2-py3-none-any.whl", "constraints.txt")):
            assert models._environment()[::2] == (True, True)
            assert models.build_file("pip-*.whl").endswith("pip-25.2-py3-none-any.whl")
    finally:
        if saved is missing:
            del sys.frozen
        else:
            sys.frozen = saved


def test_an_installer_build_installs_into_a_folder_of_its_own(tmp_path):
    import pytest

    calls = []

    def pip(args, say):
        calls.append(list(args))
        part = Path(args[args.index("--target") + 1])
        (part / "torch").mkdir(parents=True)
        (part / "torch" / "__init__.py").write_text("", encoding="utf-8")
        (part / "bin").mkdir()
        (part / "bin" / "torchrun").write_text("", encoding="utf-8")
        (part / "run.pth").write_text("import os; os.environ['AUTOEDIT_PTH_RAN'] = '1'\n", encoding="utf-8")
        say("Successfully installed torch")
        return calls[-1] and 0

    old = models._RESTART
    models._RESTART = False
    try:
        with _build(tmp_path), _fakes(env=BUILD, pip=pip, versions=_same_versions):
            folder, before = Path(models.packages_dir()), list(sys.path)
            assert str(tmp_path / "cache") in str(folder) and not models.use_packages() and sys.path == before
            (Path(str(folder) + ".part") / "half").mkdir(parents=True)      # what a stopped install left
            out = models.install(lambda text: None)
            assert calls == [["install", "--isolated", "--target", str(folder) + ".part", "--only-binary", ":all:",
                              "--constraint", models.build_file("constraints.txt"), "--disable-pip-version-check",
                              "--no-input", "--no-cache-dir", "--progress-bar", "off", *models.SAM_PACKAGES]]
            assert "--require-virtualenv" not in calls[0]
            assert sorted(p.name for p in folder.iterdir()) == ["run.pth", "torch"]   # no wrappers, no leftover
            assert "AUTOEDIT_PTH_RAN" not in os.environ                        # appended: no .pth file is run
            assert not Path(str(folder) + ".part").exists()
            assert sys.path == before + [str(folder)]                          # last: the build's own stay first
            assert out == {"restart": False, "replaced": []}
            assert models.use_packages() and sys.path.count(str(folder)) == 1

            # A failed install leaves the folder from before as it was.
            def failing(args, say):
                Path(args[args.index("--target") + 1], "half").mkdir(parents=True)
                say("ERROR: no wheel")
                return 1

            with _fakes(env=BUILD, pip=failing, versions=_same_versions):
                with pytest.raises(RuntimeError) as e:
                    models.install(lambda text: None)
            assert "ERROR: no wheel" in str(e.value) and (folder / "torch" / "__init__.py").is_file()
            assert not Path(str(folder) + ".part").exists()                    # nothing half done stays

            # A second install replaces the folder whole, and asks for a restart.
            (folder / "old.py").write_text("", encoding="utf-8")
            out = models.install(lambda text: None)
            assert out["restart"] == True and sorted(p.name for p in folder.iterdir()) == ["run.pth", "torch"]

            # A folder in use (Windows) refuses the move aside: it stays whole, and the user is told.
            real = os.replace

            def refuse(src, dst):
                if str(src) == str(folder):
                    raise PermissionError("in use")
                return real(src, dst)

            (folder / "kept.py").write_text("", encoding="utf-8")
            os.replace = refuse
            try:
                with pytest.raises(RuntimeError) as e:
                    models.install(lambda text: None)
            finally:
                os.replace = real
            assert "in use" in str(e.value) and sorted(p.name for p in folder.iterdir()) == ["kept.py", "run.pth", "torch"]
            assert not Path(str(folder) + ".part").exists()                    # no download left behind

            # The new folder refused after the old one moved aside: the old one comes back.
            def refuse_new(src, dst):
                if str(src) == str(folder) + ".part":
                    raise PermissionError("scanned")
                return real(src, dst)

            os.replace = refuse_new
            try:
                with pytest.raises(RuntimeError):
                    models.install(lambda text: None)
            finally:
                os.replace = real
            assert sorted(p.name for p in folder.iterdir()) == ["kept.py", "run.pth", "torch"]
            assert not Path(str(folder) + ".part").exists() and not Path(str(folder) + ".old").exists()
    finally:
        models._RESTART = old


def test_pip_is_started_as_this_python_or_as_the_program_itself():
    import subprocess

    seen = []

    class Popen:
        stdout = ["Collecting torch\n", "\n"]

        def __init__(self, argv, **kw):
            seen.append((argv, kw.get("env")))

        def wait(self):
            return 0

    missing = object()
    saved = subprocess.Popen, sys.executable, getattr(sys, "frozen", missing)
    subprocess.Popen, said = Popen, []
    try:
        sys.executable = PYTHON
        assert models._pip(["install", "x"], said.append) == 0 and said == ["Collecting torch"]
        sys.executable, sys.frozen = "/opt/AutoEdit/AutoEdit", True
        models._pip(["install", "x"], said.append)
    finally:
        subprocess.Popen, sys.executable = saved[:2]
        if saved[2] is missing:
            sys.__dict__.pop("frozen", None)
        else:
            sys.frozen = saved[2]
    assert seen[0] == ([PYTHON, "-P", "-m", "pip", "install", "x"], None)
    assert seen[1][0] == ["/opt/AutoEdit/AutoEdit", "--pip", "install", "x"]
    assert seen[1][1]["SYSTEM_VERSION_COMPAT"] == "0" and seen[1][1].get("PATH") == os.environ.get("PATH")


def test_cli_models_install(tmp_path):
    calls = []
    buf = io.StringIO()
    with _fakes(env=VENV, pip=lambda args, say: calls.append(args) or say("Installed torch") or 0,
                versions=_same_versions), contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        assert cli.main(["models", "install"]) == 0
    assert calls == [PIP_ARGS] and "Installed torch" in buf.getvalue()
    buf = io.StringIO()
    with _fakes(env=SHARED), contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        assert cli.main(["models", "install"]) == 2
    assert "an environment of its own" in buf.getvalue()
    # In an installer build the status names the app's step, not a command.
    with _fakes(_Hub(), env=BUILD), _specs(_PKGS), _stub_backend():
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            assert cli.main(["models", "status"]) == 0
    line = [l for l in buf.getvalue().splitlines() if l.startswith("step: packages")][0]
    assert line.endswith(": Settings › Object selection setup in the app adds them")
