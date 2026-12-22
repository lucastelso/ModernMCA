"""Gera as capturas de tela do README a partir do exemplo fictício (`modernmca.exemplo`).

    QT_QPA_PLATFORM=offscreen uv run python scripts/capturas.py docs/img

Cria, para cada idioma (pt_BR e en): a tela inicial, a janela com a nuvem de categorias, a nuvem de indivíduos com
as classes, o painel Testes com o mapa de associações e a janela de ajuda "?". Também exporta figuras em PNG (entre
elas, os indivíduos por categoria com as elipses de concentração).
"""
from __future__ import annotations

import os
import sys
import warnings
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def _copia_neutra(projeto: Path) -> Path:
    """Copia o exemplo para uma pasta temporária, para nenhum caminho pessoal aparecer nas capturas."""
    import shutil
    import tempfile

    pasta = Path(tempfile.mkdtemp(prefix="exemplo_"))
    csv = projeto.with_name(projeto.name.replace(".acm.json", ".csv"))
    for arquivo in (projeto, csv):
        shutil.copy2(arquivo, pasta / arquivo.name)
    return pasta / projeto.name


def _esperar(app, janela, vezes=4):
    for _ in range(vezes):
        janela.esperar()
        app.processEvents()


def capturar(pasta: Path, idioma: str):
    from PySide6.QtCore import QSettings
    from PySide6.QtWidgets import QApplication

    from modernmca.app.comum import JanelaAjuda
    from modernmca.app.janela import JanelaPrincipal, instalar_traducoes_qt
    from modernmca.exemplo import caminho_exemplo
    from modernmca.i18n import definir_idioma

    app = QApplication.instance() or QApplication(sys.argv)
    app.setOrganizationName("ModernMCA-capturas")
    QSettings().setValue("idioma", idioma)
    QSettings().remove("recentes")  # a tela inicial sai sem caminhos de arquivos
    QSettings().remove("janela")
    for chave in QSettings().allKeys():
        if chave.startswith("instrucoes/"):
            QSettings().remove(chave)
    definir_idioma(idioma)
    instalar_traducoes_qt(app, idioma)
    sufixo = "en" if idioma == "en" else "pt"
    j = JanelaPrincipal()
    j.confirmar_ao_fechar = False
    j.resize(1680, 1050)
    j.show()
    j.divisao.setSizes([500, 1180])
    j.divisao_direita.setSizes([760, 250])
    app.processEvents()
    j.grab().save(str(pasta / f"inicio_{sufixo}.png"))
    j.abrir_projeto(_copia_neutra(caminho_exemplo(idioma)))
    _esperar(app, j)
    j.recalcular()
    _esperar(app, j)
    ids = [e["id"] for e in j.especs]

    def aba_figura(fid):
        j.abas_figuras.setCurrentIndex(ids.index(fid))
        _esperar(app, j)

    def aba_tabela(nome):
        for i in range(j.abas_tabelas.count()):
            if j.abas_tabelas.widget(i).objectName() == f"tabela_{nome}":
                j.abas_tabelas.setCurrentIndex(i)

    j.abas_paineis.setCurrentIndex(2)  # Análise
    aba_figura("nuvem_categorias")
    aba_tabela("categorias")
    j.grab().save(str(pasta / f"janela_categorias_{sufixo}.png"))

    j.abas_paineis.setCurrentIndex(3)  # Classificação, com os indivíduos típicos de cada classe rotulados
    pc = j.painel_classificacao
    pc.n_rotulos.setValue(3)
    pc.modo_rotulos.setCurrentIndex(pc.modo_rotulos.findData("tipicos"))
    j.recalcular()
    _esperar(app, j)
    aba_figura("nuvem_individuos")
    _esperar(app, j, 6)
    aba_tabela("cah_caracterizacao")
    j.grab().save(str(pasta / f"janela_classes_{sufixo}.png"))

    j.abas_paineis.setCurrentIndex(5)  # Testes
    pt = j.painel_testes
    pt.var_a.setCurrentIndex(0)
    pt.var_b.setCurrentIndex(2)
    pt.testar_par()
    _esperar(app, j, 4)
    pt.todos_pares()
    _esperar(app, j, 6)
    ids = [e["id"] for e in j.especs]
    pt.abas.setCurrentWidget(pt.tab_pares)
    if "associacoes" in ids:
        aba_figura("associacoes")
    aba_tabela("associacoes")
    j.grab().save(str(pasta / f"janela_testes_{sufixo}.png"))

    from modernmca.app.assistente import AssistenteImportacao
    from modernmca.exemplo import caminho_exemplo as _ex

    csv = _copia_neutra(_ex(idioma)).with_suffix("").with_suffix(".csv")
    assistente = AssistenteImportacao(csv)
    assistente.resize(980, 640)
    assistente.show()
    app.processEvents()
    assistente.grab().save(str(pasta / f"assistente_{sufixo}.png"))
    assistente.close()

    ajuda = JanelaAjuda("V_Cramer", 0.41, j)
    ajuda.resize(560, 520)
    ajuda.show()
    app.processEvents()
    ajuda.grab().save(str(pasta / f"ajuda_{sufixo}.png"))
    ajuda.close()
    QSettings().remove("recentes")
    j.close()
    app.processEvents()


def exportar_figuras(pasta: Path, idioma: str):
    """Galeria do README: figuras exportadas pelo programa (as mesmas do "Exportar tudo", em resolução menor)."""
    from modernmca.analise import Analise
    from modernmca.exemplo import caminho_exemplo
    from modernmca.i18n import definir_idioma
    from modernmca.projeto import Projeto

    definir_idioma(idioma)
    sufixo = "en" if idioma == "en" else "pt"
    a = Analise(Projeto.carregar(caminho_exemplo(idioma))).executar()
    especs = a.especificacoes_figuras() + [{"id": "subnuvens", "tipo": "subnuvens", "elipses": "concentracao",
                                            "variavel": "Age group" if idioma == "en" else "Faixa etária"}]
    for espec in especs:
        if espec["id"] in ("nuvem_categorias", "nuvem_individuos", "dendrograma", "associacoes", "subnuvens"):
            fig = a.figura(espec).fig
            fig.savefig(pasta / f"fig_{espec['id']}_{sufixo}.png", dpi=90, bbox_inches="tight", facecolor="white")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    pasta = Path(argv[0] if argv else "docs/img")
    pasta.mkdir(parents=True, exist_ok=True)
    warnings.simplefilter("ignore")
    for idioma in ("pt_BR", "en"):
        capturar(pasta, idioma)
        exportar_figuras(pasta, idioma)
    print("\n".join(sorted(str(p) for p in pasta.glob("*.png"))))


if __name__ == "__main__":
    main()
