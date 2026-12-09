import subprocess
import sys
import types
import urllib.request
from pathlib import Path
from unittest.mock import patch

from autoedit.web import desktop

ROOT = Path(__file__).resolve().parent.parent


class _Event(list):
    """A pywebview window event: handlers are added with +=."""
    def __iadd__(self, handler):
        self.append(handler)
        return self


def _window():
    """What pywebview's create_window returns, as far as desktop.run uses it."""
    return types.SimpleNamespace(events=types.SimpleNamespace(loaded=_Event()))


def _have_server():
    try:
        import fastapi, uvicorn  # noqa: F401
        return True
    except ImportError:
        return False


def test_free_port():
    assert isinstance(desktop.free_port(), int) and desktop.free_port() > 0


def test_desktop_origin_survives_relaunch(tmp_path):
    with patch.dict('os.environ', {'AUTOEDIT_PROFILE': ''}):
        assert desktop._profile_port(None) == desktop._DESKTOP_PORT
        assert desktop._profile_port(str(tmp_path)) == desktop._profile_port(str(tmp_path / '.'))
        assert desktop._profile_port(str(tmp_path)) != desktop._profile_port(None)
    with patch.dict('os.environ', {'XDG_CONFIG_HOME': str(tmp_path), 'APPDATA': str(tmp_path)}, clear=True):
        default = tmp_path / 'autoedit'
        assert desktop._profile_port(None) == desktop._profile_port(str(default))


def test_start_server_answers():
    if not _have_server():
        return
    url, server, thread = desktop.start_server(str(ROOT / "configs"))
    try:
        assert url.endswith(desktop.PAGE)
        assert urllib.request.urlopen(url, timeout=10).status == 200
    finally:
        server.should_exit = True
        thread.join(timeout=5)


def test_run_without_webview_names_the_extra():
    saved = sys.modules.get("webview")
    sys.modules["webview"] = None
    try:
        try:
            desktop.run(str(ROOT / "configs"))
        except ImportError as e:
            assert "[app] extra" in str(e)
        else:
            raise AssertionError("expected ImportError")
    finally:
        if saved is None:
            sys.modules.pop("webview", None)
        else:
            sys.modules["webview"] = saved


def test_run_opens_page_and_stops_server():
    if not _have_server():
        return
    calls = []
    fake = types.ModuleType("webview")
    fake.settings = {"ALLOW_DOWNLOADS": False}
    fake.create_window = lambda *a, **k: calls.append(("window", a, k, dict(fake.settings))) or _window()
    fake.start = lambda **k: calls.append(("start", k))
    saved = sys.modules.get("webview")
    sys.modules["webview"] = fake
    try:
        with patch.object(desktop, '_profile_port', return_value=0):
            desktop.run(str(ROOT / "configs"), debug=True)
    finally:
        if saved is None:
            sys.modules.pop("webview", None)
        else:
            sys.modules["webview"] = saved
    assert calls[0][1][1].endswith(desktop.PAGE)
    assert calls[0][3] == {"ALLOW_DOWNLOADS": True}     # a recipe's "Export" is a file the page makes (F56)
    assert calls[0][2]["text_select"] == True          # else pywebview adds a style the page's CSP refuses
    assert calls[1] == ("start", {"debug": True, "private_mode": False})


def test_server_thread_stops_after_run_also_when_webview_raises():
    if not _have_server():
        return
    import threading

    def go(start):
        fake = types.ModuleType("webview")
        fake.create_window = lambda *a, **k: _window()
        fake.start = start
        saved = sys.modules.get("webview")
        sys.modules["webview"] = fake
        try:
            with patch.object(desktop, '_profile_port', return_value=0):
                desktop.run(str(ROOT / "configs"))
        finally:
            sys.modules.pop("webview", None)
            if saved is not None:
                sys.modules["webview"] = saved

    def boom(**k):
        raise RuntimeError("no window")

    for start in (lambda **k: None, boom):
        before = {t for t in threading.enumerate()}
        try:
            go(start)
        except RuntimeError:
            pass
        assert [t for t in threading.enumerate() if t not in before and t.is_alive()] == []


def test_app_help_parses():
    r = subprocess.run([sys.executable, "-m", "autoedit.cli", "app", "--help"], capture_output=True,
                       text=True, env={"PYTHONPATH": str(ROOT / "src"), "PATH": ""})
    assert r.returncode == 0 and "--debug" in r.stdout, r.stderr


def test_server_picker_uses_the_window_dialog():
    # `autoedit app` sets service.NATIVE_PICKER so /api/v1/pick opens on the window, not in Finder.
    from autoedit.web import service
    seen = []
    old = service.NATIVE_PICKER
    service.NATIVE_PICKER = lambda kind: seen.append(kind) or None
    try:
        assert service._pick_native("folder") is None and seen == ["folder"]
    finally:
        service.NATIVE_PICKER = old


def test_self_test_shows_the_page_and_closes_by_itself():
    # F69: the installer job's proof that a window opens. No real window: a stand-in for pywebview.
    if not _have_server():
        return

    class Event:
        def __init__(self):
            self.handlers = []

        def __iadd__(self, handler):
            self.handlers.append(handler)
            return self

    def go(load):
        seen = {}
        window = types.SimpleNamespace(events=types.SimpleNamespace(loaded=Event()),
                                       destroy=lambda: seen.setdefault("destroyed", True))
        fake = types.ModuleType("webview")
        fake.create_window = lambda *a, **k: seen.setdefault("kwargs", k) and window
        fake.start = lambda **k: [h() for h in window.events.loaded.handlers] if load else None
        saved = sys.modules.get("webview")
        sys.modules["webview"] = fake
        try:
            with patch.object(desktop, '_profile_port', return_value=0):
                return desktop.run(str(ROOT / "configs"), self_test=True), seen
        finally:
            sys.modules.pop("webview", None)
            if saved is not None:
                sys.modules["webview"] = saved

    import threading
    before = set(threading.enumerate())
    ok, seen = go(load=True)
    assert ok == True and seen["destroyed"] and seen["kwargs"]["confirm_close"] == False
    ok, seen = go(load=False)                      # a window whose page never loaded
    assert ok == False and "destroyed" not in seen
    assert [t for t in threading.enumerate() if t not in before and t.is_alive()] == []   # the watchdog too

    # A Linux installer build turns Chromium's sandbox off for Qt's web view. Once a page has loaded,
    # Qt has read the setting, and programs the app opens later must not inherit it.
    import os
    os.environ["QTWEBENGINE_DISABLE_SANDBOX"] = "1"
    try:
        go(load=False)
        assert os.environ.get("QTWEBENGINE_DISABLE_SANDBOX") == "1"      # not loaded: Qt may still need it
        go(load=True)
        assert "QTWEBENGINE_DISABLE_SANDBOX" not in os.environ
    finally:
        os.environ.pop("QTWEBENGINE_DISABLE_SANDBOX", None)
