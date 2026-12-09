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
# Some of SAM 3's packages are built once for every Python 3 (safetensors, tokenizers, psutil), and on
# Windows they load python3.dll. Nothing in the build needs it, so PyInstaller left it out, and the
# first Windows build said "DLL load failed while importing _safetensors_rust". The starter puts
# the folder it goes to (sys._MEIPASS) on the search path for DLLs.
if sys.platform == "win32":
    binaries.append((os.path.join(sys.base_prefix, "python3.dll"), "."))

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
