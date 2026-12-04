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
def _stub_backend():
    old = segment.resolve_backend
    segment.resolve_backend = lambda backend="auto": "stub"
    try:
        yield
    finally:
        segment.resolve_backend = old


def _with(hub, fn, missing=()):
    with _fakes(hub, env=VENV), _specs(missing):
        return fn()


def _cli(hub, argv, missing=()):
    buf, err = io.StringIO(), io.StringIO()
    def go():
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err), _stub_backend():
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
    code, out = _cli(_Hub([_repo()]), ["models", "status"])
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
