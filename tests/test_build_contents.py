"""F69: what an installer build may hold. The check runs on made-up lists: no build, no build tool."""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import check_build  # noqa: E402

from test_packaging import data_files  # noqa: E402

BUILD_FILES = ["autoedit/_build/constraints.txt", "autoedit/_build/pip-25.2-py3-none-any.whl",
               "THIRD-PARTY-NOTICES.txt"]


def _good():
    """A build as PyInstaller lists it: modules by dotted name, files by path."""
    return (["autoedit.cli", "autoedit.models", "numpy", "numpy._core.multiarray", "PIL.Image", "webview",
             "uvicorn.main", "json", "numpy/_core/_multiarray_umath.cpython-313-darwin.so", "certifi/cacert.pem"]
            + sorted(data_files()) + BUILD_FILES)


def test_the_required_files_are_the_packages_data_files():
    assert check_build.required() == data_files() and data_files()


def test_a_good_build_passes_also_inside_a_folder_of_its_own():
    assert check_build.problems(_good()) == []
    inside = ["AutoEdit.app/Contents/Resources/" + n if "/" in n or n.endswith(".txt") else n for n in _good()]
    assert check_build.problems(inside) == []


def test_what_a_build_never_holds_is_named():
    for extra, word in (("torch", "torch"), ("torch.nn.functional", "torch"), ("torch/lib/libtorch_cpu.dylib", "torch"),
                        ("_internal/transformers/__init__.py", "transformers"), ("anthropic._client", "anthropic"),
                        ("cv2/cv2.abi3.so", "cv2"), ("lib-dynload/_tkinter.cpython-313-darwin.so", "_tkinter"),
                        ("huggingface_hub.constants", "huggingface_hub"),
                        ("cache/model.safetensors", "weights"), ("sam3.pt", "weights"),
                        ("samples/IMG_0001.CR2", "photo"), ("autoedit/web/static/app/hero.jpg", "photo"),
                        ("editor/lightcraft.wasm", "editor"), ("lightcraft-web-0.21.1/index.html", "editor")):
        found = check_build.problems(_good() + [extra])
        assert len(found) == 1 and extra in found[0] and word in found[0], (extra, found)
    # Names that only look alike are fine.
    assert check_build.problems(_good() + ["torchless", "PIL.ImageTk", "numpy.testing", "mytorch/x.py"]) == []


def test_a_missing_data_file_or_build_file_is_named():
    one = sorted(data_files())[0]
    assert check_build.problems([n for n in _good() if n != one]) == [f"{one}: missing from the build"]
    for name in BUILD_FILES:
        found = check_build.problems([n for n in _good() if n != name])
        assert len(found) == 1 and "missing from the build" in found[0], name


def test_the_script_lists_a_folder_and_exits_1_on_a_problem(tmp_path):
    listing = tmp_path / "contents.txt"
    listing.write_text("\n".join(_good()) + "\n", encoding="utf-8")
    folder = tmp_path / "AutoEdit"
    (folder / "_internal").mkdir(parents=True)
    (folder / "_internal" / "base_library.zip").write_text("", encoding="utf-8")
    assert check_build.main([str(listing), str(folder)]) == 0
    (folder / "_internal" / "torch").mkdir()
    (folder / "_internal" / "torch" / "__init__.py").write_text("", encoding="utf-8")
    assert check_build.main([str(listing), str(folder)]) == 1


def test_the_launcher_answers_pip_from_the_wheel_the_build_carries(tmp_path):
    # The real pip, from the wheel Python itself carries, asked only for its version: no network.
    import ensurepip
    import os
    import shutil
    import subprocess

    import pytest

    wheel = Path(ensurepip.__file__).parent / "_bundled" / f"pip-{ensurepip.version()}-py3-none-any.whl"
    if not wheel.is_file():
        pytest.skip("this Python carries no pip wheel")
    held = tmp_path / "held"
    held.mkdir()
    shutil.copy(wheel, held / wheel.name)
    code = ("import runpy, sys; from autoedit import models; models._BUILD = sys.argv.pop(1); "
            "sys.argv[0] = 'AutoEdit'; runpy.run_path(sys.argv.pop(1), run_name='__main__')")
    r = subprocess.run([sys.executable, "-c", code, str(held), str(ROOT / "installer" / "launcher.py"),
                        "--pip", "--version"], capture_output=True, text=True, cwd=str(tmp_path),
                       env={**os.environ, "PYTHONPATH": str(ROOT / "src")})
    assert r.returncode == 0, r.stderr
    assert r.stdout.startswith(f"pip {ensurepip.version()} from {held / wheel.name}"), r.stdout

    # A build without the wheel says so, and never puts the start folder first on the path.
    empty = tmp_path / "empty"
    empty.mkdir()
    r = subprocess.run([sys.executable, "-c", code, str(empty), str(ROOT / "installer" / "launcher.py"),
                        "--pip", "--version"], capture_output=True, text=True, cwd=str(tmp_path),
                       env={**os.environ, "PYTHONPATH": str(ROOT / "src")})
    assert r.returncode == 2 and "carries no pip" in r.stderr, (r.returncode, r.stderr)


def test_the_launcher_gives_a_windowed_program_its_streams(tmp_path):
    import os

    spec = importlib.util.spec_from_file_location("autoedit_launcher", ROOT / "installer" / "launcher.py")
    launcher = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(launcher)
    import io

    saved = sys.stdout, sys.stderr, os.environ.get("XDG_CACHE_HOME")
    os.environ["XDG_CACHE_HOME"] = str(tmp_path)
    log = None
    try:
        sys.stdout = sys.stderr = piped = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")   # a pipe on Windows
        launcher.streams()
        print("an arrow \u2192")                                                              # no UnicodeEncodeError
        piped.flush()
        assert sys.stdout is piped and piped.buffer.getvalue().startswith(b"an arrow ?")
        assert not (tmp_path / "autoedit").exists()                                           # no log: the streams were there
        sys.stdout = sys.stderr = None
        launcher.streams()
        log = sys.stdout
        print("to the log")
        sys.stderr.write("and this\n")
    finally:
        sys.stdout, sys.stderr = saved[:2]
        if log is not None:
            log.close()
        if saved[2] is None:
            del os.environ["XDG_CACHE_HOME"]
        else:
            os.environ["XDG_CACHE_HOME"] = saved[2]
    assert (tmp_path / "autoedit" / "app.log").read_text(encoding="utf-8") == "to the log\nand this\n"


def _launcher():
    spec = importlib.util.spec_from_file_location("autoedit_launcher", ROOT / "installer" / "launcher.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_a_start_that_fails_is_said_once_and_only_after_a_click(tmp_path):
    import contextlib
    import io
    import os
    import types

    from autoedit import cli

    launcher, told = _launcher(), []
    launcher.tell = told.append

    def busy(argv):
        raise RuntimeError("AutoEdit's local port 18765 is busy.")

    saved = cli.main, list(sys.argv), list(sys.path), dict(os.environ), sys.modules.get("certifi")
    cli.main, os.environ["XDG_CACHE_HOME"] = busy, str(tmp_path)
    sys.modules["certifi"] = types.SimpleNamespace(where=lambda: str(tmp_path / "cacert.pem"))
    err = io.StringIO()
    try:
        with contextlib.redirect_stderr(err):
            sys.argv[:] = ["AutoEdit"]                       # a click: no arguments, so it opens the window
            assert launcher.main() == 1
            sys.argv[:] = ["AutoEdit", "doctor"]             # a terminal: the trace is enough
            assert launcher.main() == 1
        assert os.environ["SSL_CERT_FILE"] == str(tmp_path / "cacert.pem")
        assert os.environ["AUTOEDIT_CONFIGS_DIR"] == str(ROOT / "src" / "autoedit" / "configs")
    finally:
        cli.main, sys.argv[:], sys.path[:] = saved[0], saved[1], saved[2]
        os.environ.clear()
        os.environ.update(saved[3])
        if saved[4] is None:
            sys.modules.pop("certifi", None)
        else:
            sys.modules["certifi"] = saved[4]
    assert len(told) == 1 and "port 18765 is busy" in told[0] and launcher.log_path() not in ("", None)
    assert told[0].endswith(os.path.join("autoedit", "app.log")) and err.getvalue().count("Traceback") == 2


def test_the_build_inputs_are_pinned_and_the_spec_excludes_what_the_check_forbids():
    lines = [l.split("#")[0].strip() for l in (ROOT / "installer" / "requirements.txt").read_text(encoding="utf-8").splitlines()]
    assert [l for l in lines if l] and all("==" in l for l in lines if l), lines
    spec = (ROOT / "installer" / "autoedit.spec").read_text(encoding="utf-8")
    compile(spec, "autoedit.spec", "exec")
    assert "from check_build import FORBIDDEN" in spec and "excludes=[*FORBIDDEN, *build.strangers()]" in spec
    for name in ("torch", "transformers", "huggingface_hub", "anthropic", "cv2"):
        assert name in check_build.FORBIDDEN


def test_the_closure_follows_what_a_package_requires():
    import pytest

    pytest.importorskip("packaging")
    sys.path.insert(0, str(ROOT / "installer"))
    try:
        import build
    finally:
        sys.path.remove(str(ROOT / "installer"))
    held = build.closure([("pydantic", ())])
    assert {"pydantic", "pydantic-core", "typing-extensions"} <= set(held)
    assert build.modules(build.metadata.distribution("pillow")) == ["PIL"]
    assert ("pydantic", ["pydantic"]) in build.whole([("pydantic", ())])
    assert not [d for d, _ in build.whole([("pydantic", ())]) if build.canonical(d).startswith(build.HOOKED)]
    assert build.NO_STDLIB <= sys.stdlib_module_names and "json" not in build.NO_STDLIB
    away = build.strangers([("pydantic", ())])      # Pillow is here and is no part of pydantic
    assert "PIL" in away and not {"pydantic", "pydantic_core", "typing_extensions"} & set(away)


def test_the_notices_hold_both_font_licences():
    sys.path.insert(0, str(ROOT / "installer"))
    try:
        import build
    finally:
        sys.path.remove(str(ROOT / "installer"))
    text = build.notices({})
    assert "Instrument Sans Project Authors" in text and "Geist Project Authors" in text
    assert text.count("SIL OPEN FONT LICENSE Version 1.1") == 2
