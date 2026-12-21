# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller, modo one-dir (facilita cumprir a LGPL do Qt: as bibliotecas ficam como arquivos separados).

    uv run --group empacotamento pyinstaller packaging/pyinstaller/modernmca.spec --noconfirm

Gera dist/modernmca/ com:
- Linux: `modernmca` (sem argumentos abre a interface; `--selftest`, `gerar` etc. rodam a linha de comando);
- Windows: `ModernMCA.exe` (interface, sem console) e `modernmca-cli.exe` (linha de comando, com console).
"""
import fnmatch
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules, get_package_paths

RAIZ = Path(SPECPATH).resolve().parents[1]
ICONES = RAIZ / "packaging" / "icones"
WINDOWS = sys.platform.startswith("win")

datas = collect_data_files("modernmca")  # exemplos (CSV e .acm.json) e o ícone da janela
# Do plotly, só o plotly.js e o tema do mapa interativo (viz/interativo.py não importa o código Python dele).
_plotly = Path(get_package_paths("plotly")[1]) / "package_data"
datas += [(str(_plotly / "plotly.min.js"), "modernmca/viz/plotly"),
          (str(_plotly / "templates" / "plotly.json"), "modernmca/viz/plotly")]
hiddenimports = (collect_submodules("openpyxl") + collect_submodules("odf")
                 + ["matplotlib.backends.backend_qtagg", "matplotlib.backends.backend_agg",
                    "matplotlib.backends.backend_svg", "matplotlib.backends.backend_pdf"])
excludes = ["tkinter", "_tkinter", "sklearn", "prince", "IPython", "jupyter", "notebook", "pytest", "PyQt5", "PyQt6",
            "matplotlib.backends.backend_tkagg", "matplotlib.backends.backend_qt5agg", "plotly", "narwhals",
            "PySide6.QtNetwork"]

# Plugins do Qt que o app não usa. O tema GTK3 puxaria a pilha GTK inteira da máquina que compila (e o tls, o
# OpenSSL e o Kerberos): sem ele, o Qt usa o próprio estilo e o portal do desktop para os diálogos de arquivo.
PLUGINS_FORA = ["platformthemes/*gtk3*", "tls/*", "networkinformation/*", "egldeviceintegrations/*", "generic/*",
                "platforms/*eglfs*", "platforms/*linuxfb*", "platforms/*vnc*", "platforms/*vkkhrdisplay*",
                "platforms/*minimalegl*", "platforms/*direct2d*", "sqldrivers/*", "qmltooling/*",
                "wayland-graphics-integration-server/*", "wayland-graphics-integration-client/*server*",
                "imageformats/*icns*", "imageformats/*tga*", "imageformats/*tiff*", "imageformats/*wbmp*",
                "imageformats/*webp*"]
TRADUCOES_QT = ("_pt_BR.qm", "_pt.qm", "_en.qm")  # as da interface (instalar_traducoes_qt)


def _fora(destino: str) -> bool:
    d = destino.replace("\\", "/")
    if not d.startswith("PySide6/"):
        return False
    if "/plugins/" in d:
        return any(fnmatch.fnmatch(d.split("/plugins/", 1)[1], p) for p in PLUGINS_FORA)
    return "/translations/" in d and d.endswith(".qm") and not d.endswith(TRADUCOES_QT)


def _podar_orfas(binarios):
    """Linux: tira as bibliotecas que ninguém mais usa depois de retirados os plugins (as dependências deles).

    Raízes: módulos de extensão do Python, plugins do Qt e a libpython (aberta pelo executável); as demais
    bibliotecas ficam só se alguma raiz (ou biblioteca mantida) depende delas.
    """
    import subprocess

    def necessarias(caminho):  # entradas NEEDED do ELF (diretas; o objdump já é exigido pelo PyInstaller no Linux)
        saida = subprocess.run(["objdump", "-p", caminho], capture_output=True, text=True).stdout
        return [linha.split()[1] for linha in saida.splitlines() if linha.strip().startswith("NEEDED")]

    def raiz(destino):
        nome = Path(destino).name
        return (".cpython-" in nome or ".abi3.so" in nome or "/lib-dynload/" in destino or "/plugins/" in destino
                or nome.startswith("libpython"))

    por_nome = {}
    for entrada in binarios:
        por_nome.setdefault(Path(entrada[0]).name, []).append(entrada)
    mantidas = {e[0] for e in binarios if raiz(e[0])}
    fila = [e for e in binarios if e[0] in mantidas]
    while fila:
        destino, origem, _ = fila.pop()
        for nome in necessarias(origem):
            for dep in por_nome.get(nome, []):
                if dep[0] not in mantidas:
                    mantidas.add(dep[0])
                    fila.append(dep)
    return [e for e in binarios if e[0] in mantidas]

a = Analysis(
    [str(RAIZ / "packaging" / "pyinstaller" / "lancador.py")],
    pathex=[str(RAIZ / "src")],
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=excludes,
    noarchive=False,
    optimize=0,
)
a.binaries = [e for e in a.binaries if not _fora(e[0])]
a.datas = [e for e in a.datas if not _fora(e[0])]
if not WINDOWS:
    a.binaries = _podar_orfas(a.binaries)
    _presentes = {e[0] for e in a.binaries + a.datas if e[2] != "SYMLINK"}
    a.binaries = [e for e in a.binaries if e[2] != "SYMLINK" or e[1] in _presentes]  # sem links para o que saiu
    a.datas = [e for e in a.datas if e[2] != "SYMLINK" or e[1] in _presentes]
pyz = PYZ(a.pure)

executaveis = []
if WINDOWS:
    executaveis.append(EXE(pyz, a.scripts, [], exclude_binaries=True, name="ModernMCA", console=False,
                           icon=str(ICONES / "modernmca.ico"), upx=False))
    executaveis.append(EXE(pyz, a.scripts, [], exclude_binaries=True, name="modernmca-cli", console=True,
                           icon=str(ICONES / "modernmca.ico"), upx=False))
else:
    executaveis.append(EXE(pyz, a.scripts, [], exclude_binaries=True, name="modernmca", console=True, upx=False,
                           strip=True))

coll = COLLECT(*executaveis, a.binaries, a.datas, strip=not WINDOWS, upx=False, name="modernmca")
