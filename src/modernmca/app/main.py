"""Ponto de entrada da interface: `modernmca-gui [dados.csv | projeto.acm.json]`."""
from __future__ import annotations

import sys


def main(argv=None) -> int:
    from PySide6.QtWidgets import QApplication

    argv = list(sys.argv if argv is None else argv)
    app = QApplication.instance() or QApplication(argv)
    app.setOrganizationName("ModernMCA")
    app.setApplicationName("ModernMCA")
    app.setDesktopFileName("modernmca")  # Wayland: associa a janela ao modernmca.desktop (ícone na barra)
    from .tema import preparar

    preparar(app)  # aparência escolhida nas Preferências (a do sistema, clara ou escura)
    from pathlib import Path

    from PySide6.QtGui import QIcon

    icone = Path(__file__).with_name("recursos") / "modernmca.png"
    if icone.exists():
        app.setWindowIcon(QIcon(str(icone)))
    from PySide6.QtCore import QStandardPaths

    from ..i18n import definir_idioma
    from ..viz import rotulos
    from .janela import JanelaPrincipal, idioma_inicial, instalar_traducoes_qt

    pasta_cache = QStandardPaths.writableLocation(QStandardPaths.CacheLocation)
    if pasta_cache:  # layouts dos rótulos guardados entre sessões
        rotulos.definir_pasta_cache(Path(pasta_cache))

    idioma = idioma_inicial()
    definir_idioma(idioma)
    instalar_traducoes_qt(app, idioma)
    janela = JanelaPrincipal()
    app._janelas = [janela]
    janela.show()
    if len(argv) > 1:
        caminho = argv[1]
        if caminho.endswith(".json"):
            janela.abrir_projeto(caminho)
        else:
            janela.abrir_dados(caminho)
    return app.exec()


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
