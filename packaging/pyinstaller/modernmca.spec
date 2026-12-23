# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller, one-dir mode (it makes the Qt LGPL easier to comply with: the libraries stay as separate files).

    uv run --group packaging pyinstaller packaging/pyinstaller/modernmca.spec --noconfirm

Builds dist/modernmca/ with:
- Linux: `modernmca` (without arguments it opens the GUI; `--selftest`, `generate` etc. run the command line);
- Windows: `ModernMCA.exe` (GUI, no console) and `modernmca-cli.exe` (command line, with a console).
"""
import fnmatch
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules, get_package_paths

ROOT = Path(SPECPATH).resolve().parents[1]
ICONS = ROOT / "packaging" / "icons"
WINDOWS = sys.platform.startswith("win")

datas = collect_data_files("modernmca")  # examples (CSV and .acm.json) and the window icon
# From plotly, only plotly.js and the theme of the interactive map (viz/interactive.py does not import its Python code).
_plotly = Path(get_package_paths("plotly")[1]) / "package_data"
datas += [(str(_plotly / "plotly.min.js"), "modernmca/viz/plotly"),
          (str(_plotly / "templates" / "plotly.json"), "modernmca/viz/plotly")]
hiddenimports = (collect_submodules("openpyxl") + collect_submodules("odf")
                 + ["matplotlib.backends.backend_qtagg", "matplotlib.backends.backend_agg",
                    "matplotlib.backends.backend_svg", "matplotlib.backends.backend_pdf"])
excludes = ["tkinter", "_tkinter", "sklearn", "prince", "IPython", "jupyter", "notebook", "pytest", "PyQt5", "PyQt6",
            "matplotlib.backends.backend_tkagg", "matplotlib.backends.backend_qt5agg", "plotly", "narwhals",
            "PySide6.QtNetwork"]

# Qt plugins the app does not use. The GTK3 theme would pull in the whole GTK stack of the build machine (and tls,
# OpenSSL and Kerberos): without it, Qt uses its own style and the desktop portal for the file dialogs.
PLUGINS_OUT = ["platformthemes/*gtk3*", "tls/*", "networkinformation/*", "egldeviceintegrations/*", "generic/*",
                "platforms/*eglfs*", "platforms/*linuxfb*", "platforms/*vnc*", "platforms/*vkkhrdisplay*",
                "platforms/*minimalegl*", "platforms/*direct2d*", "sqldrivers/*", "qmltooling/*",
                "wayland-graphics-integration-server/*", "wayland-graphics-integration-client/*server*",
                "imageformats/*icns*", "imageformats/*tga*", "imageformats/*tiff*", "imageformats/*wbmp*",
                "imageformats/*webp*"]
QT_TRANSLATIONS = ("_pt_BR.qm", "_pt.qm", "_en.qm", "_fr.qm")  # the GUI languages (install_qt_translations)


def _out(dest: str) -> bool:
    d = dest.replace("\\", "/")
    if not d.startswith("PySide6/"):
        return False
    if "/plugins/" in d:
        return any(fnmatch.fnmatch(d.split("/plugins/", 1)[1], p) for p in PLUGINS_OUT)
    return "/translations/" in d and d.endswith(".qm") and not d.endswith(QT_TRANSLATIONS)


def _prune_orphans(binaries):
    """Linux: drops the libraries nobody uses any more once the plugins are gone (their dependencies).

    Roots: Python extension modules, Qt plugins and libpython (opened by the executable); the other libraries stay only
    if some root (or a kept library) depends on them.
    """
    import subprocess

    def needed(path):  # NEEDED entries of the ELF (direct ones; PyInstaller already requires objdump on Linux)
        output = subprocess.run(["objdump", "-p", path], capture_output=True, text=True).stdout
        return [line.split()[1] for line in output.splitlines() if line.strip().startswith("NEEDED")]

    def root(dest):
        name = Path(dest).name
        return (".cpython-" in name or ".abi3.so" in name or "/lib-dynload/" in dest or "/plugins/" in dest
                or name.startswith("libpython"))

    by_name = {}
    for entry in binaries:
        by_name.setdefault(Path(entry[0]).name, []).append(entry)
    kept = {e[0] for e in binaries if root(e[0])}
    queue = [e for e in binaries if e[0] in kept]
    while queue:
        dest, source, _ = queue.pop()
        for name in needed(source):
            for dep in by_name.get(name, []):
                if dep[0] not in kept:
                    kept.add(dep[0])
                    queue.append(dep)
    return [e for e in binaries if e[0] in kept]

a = Analysis(
    [str(ROOT / "packaging" / "pyinstaller" / "launcher.py")],
    pathex=[str(ROOT / "src")],
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=excludes,
    noarchive=False,
    optimize=0,
)
a.binaries = [e for e in a.binaries if not _out(e[0])]
a.datas = [e for e in a.datas if not _out(e[0])]
if not WINDOWS:
    a.binaries = _prune_orphans(a.binaries)
    _present = {e[0] for e in a.binaries + a.datas if e[2] != "SYMLINK"}
    a.binaries = [e for e in a.binaries if e[2] != "SYMLINK" or e[1] in _present]  # no links to what was dropped
    a.datas = [e for e in a.datas if e[2] != "SYMLINK" or e[1] in _present]
pyz = PYZ(a.pure)

executables = []
if WINDOWS:
    executables.append(EXE(pyz, a.scripts, [], exclude_binaries=True, name="ModernMCA", console=False,
                           icon=str(ICONS / "modernmca.ico"), upx=False))
    executables.append(EXE(pyz, a.scripts, [], exclude_binaries=True, name="modernmca-cli", console=True,
                           icon=str(ICONS / "modernmca.ico"), upx=False))
else:
    executables.append(EXE(pyz, a.scripts, [], exclude_binaries=True, name="modernmca", console=True, upx=False,
                           strip=False))

# Without PyInstaller's own strip: the strip of the old binutils (Ubuntu 22.04, where the packages are built) breaks
# libraries of the wheels (scipy's OpenBLAS: "ELF load command address/offset not page-aligned").
coll = COLLECT(*executables, a.binaries, a.datas, strip=False, upx=False, name="modernmca")


def _segments_aligned(file: Path) -> bool:
    """The condition the glibc loader requires: (p_vaddr - p_offset) a multiple of the page in every LOAD segment."""
    import subprocess

    output = subprocess.run(["readelf", "-lW", str(file)], capture_output=True, text=True).stdout
    loads = [line.split() for line in output.splitlines() if line.split()[:1] == ["LOAD"]]
    return bool(loads) and all((int(c[2], 16) - int(c[1], 16)) % 4096 == 0 for c in loads)


def _checked_strip(file: Path) -> bool:
    """strip (like PyInstaller's), undone if the result could not be loaded. True if the file got smaller."""
    import shutil
    import subprocess

    original = file.with_name(file.name + ".original")
    shutil.copy2(file, original)
    done = subprocess.run(["strip", str(file)], capture_output=True).returncode == 0
    if done and _segments_aligned(file):
        smaller = file.stat().st_size < original.stat().st_size
        original.unlink()
        return smaller
    shutil.move(original, file)
    print(f"strip undone on {file.name}")
    return False


if not WINDOWS:
    _before = _after = 0
    for _file in sorted((Path(DISTPATH) / "modernmca").rglob("*")):
        if _file.is_symlink() or not _file.is_file() or _file.suffix in (".py", ".pyc", ".json", ".txt"):
            continue
        with open(_file, "rb") as _f:
            if _f.read(4) != b"\x7fELF":
                continue
        _before += _file.stat().st_size
        _checked_strip(_file)
        _after += _file.stat().st_size
    print(f"strip: {_before / 2**20:.0f} MB -> {_after / 2**20:.0f} MB")
