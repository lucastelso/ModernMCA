# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller, modo one-dir (facilita cumprir a LGPL do Qt: as bibliotecas ficam como arquivos separados).

    uv run --group empacotamento pyinstaller packaging/pyinstaller/modernmca.spec --noconfirm

Gera dist/modernmca/ com:
- Linux: `modernmca` (sem argumentos abre a interface; `--selftest`, `gerar` etc. rodam a linha de comando);
- Windows: `ModernMCA.exe` (interface, sem console) e `modernmca-cli.exe` (linha de comando, com console).
"""
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

RAIZ = Path(SPECPATH).resolve().parents[1]
ICONES = RAIZ / "packaging" / "icones"
WINDOWS = sys.platform.startswith("win")

datas = collect_data_files("modernmca")  # exemplos (CSV e .acm.json) e o ícone da janela
datas += collect_data_files("plotly", includes=["package_data/**"])  # plotly.min.js do HTML interativo
hiddenimports = (collect_submodules("openpyxl") + collect_submodules("odf")
                 + ["matplotlib.backends.backend_qtagg", "matplotlib.backends.backend_agg",
                    "matplotlib.backends.backend_svg", "matplotlib.backends.backend_pdf"])
excludes = ["tkinter", "_tkinter", "sklearn", "prince", "IPython", "jupyter", "notebook", "pytest", "PyQt5", "PyQt6",
            "matplotlib.backends.backend_tkagg", "matplotlib.backends.backend_qt5agg"]

a = Analysis(
    [str(RAIZ / "packaging" / "pyinstaller" / "lancador.py")],
    pathex=[str(RAIZ / "src")],
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=excludes,
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

executaveis = []
if WINDOWS:
    executaveis.append(EXE(pyz, a.scripts, [], exclude_binaries=True, name="ModernMCA", console=False,
                           icon=str(ICONES / "modernmca.ico"), upx=False))
    executaveis.append(EXE(pyz, a.scripts, [], exclude_binaries=True, name="modernmca-cli", console=True,
                           icon=str(ICONES / "modernmca.ico"), upx=False))
else:
    executaveis.append(EXE(pyz, a.scripts, [], exclude_binaries=True, name="modernmca", console=True, upx=False,
                           strip=False))

coll = COLLECT(*executaveis, a.binaries, a.datas, strip=False, upx=False, name="modernmca")
