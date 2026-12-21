"""Ponto de entrada da interface: `modernmca-gui [dados.csv | projeto.acm.json]`."""
from __future__ import annotations

import sys


def main(argv=None) -> int:
    from PySide6.QtWidgets import QApplication

    argv = list(sys.argv if argv is None else argv)
    app = QApplication.instance() or QApplication(argv)
    app.setOrganizationName("ModernMCA")
    app.setApplicationName("ModernMCA")
    from ..i18n import definir_idioma
    from .janela import JanelaPrincipal, idioma_inicial

    definir_idioma(idioma_inicial())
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
