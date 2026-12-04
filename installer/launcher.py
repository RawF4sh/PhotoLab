"""What an installed AutoEdit starts: the entry of the installer builds (F69).

Not part of the package and never imported by it. PyInstaller freezes this file; everything it
does is what a frozen program lacks and a Python environment has.
"""

import multiprocessing
import os
import sys


def log_path() -> str:
    cache = os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache")
    # An install's `--pip` child keeps a log of its own: opening app.log with "w" would empty the app's.
    return os.path.join(cache, "autoedit", "pip.log" if sys.argv[1:2] == ["--pip"] else "app.log")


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

        wheel = models.build_file("pip-*.whl")
        if not wheel:                            # "" would put the start folder first on the path
            print("This build of AutoEdit carries no pip.", file=sys.stderr)
            return 2
        del sys.argv[1]
        sys.path.insert(0, wheel)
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
        # that a program in an AppImage cannot bring (Ubuntu 23.10 and later refuse it).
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
