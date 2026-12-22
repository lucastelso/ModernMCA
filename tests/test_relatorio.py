"""Relatório: texto de métodos, leitura assistida, tabelas formatadas e o HTML (também no Exportar tudo)."""
from __future__ import annotations

import os
import warnings

import pandas as pd
import pytest

from modernmca import relatorio
from modernmca.analise import Analise
from modernmca.projeto import Projeto


@pytest.fixture(scope="module")
def analise(tmp_path_factory):
    from modernmca.exemplo import pesquisa_cultural, projeto_pesquisa_cultural

    pasta = tmp_path_factory.mktemp("rel")
    pesquisa_cultural().to_csv(pasta / "dados.csv")
    dados = projeto_pesquisa_cultural(pasta / "dados.csv")
    dados["testes"]["n_perm"] = 99
    p = Projeto(dados)
    p.definir_dados(pasta / "dados.csv")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return Analise(p).executar(testes_estatisticos=True)


def test_texto_de_metodos(analise):
    texto = " ".join(relatorio.texto_metodos(analise, "pt_BR"))
    assert "240 indivíduos" in texto and "8 variáveis ativas" in texto and "27 categorias ativas" in texto
    assert "Greenacre" in texto and "Ward" in texto and "4 classes" in texto
    assert "99 permutações" in texto and "semente 42" in texto
    en = " ".join(relatorio.texto_metodos(analise, "en"))
    assert "240 individuals" in en and "Ward's hierarchical clustering" in en


def test_texto_de_metodos_com_passivas(analise):
    analise.cfg["categorias"]["Renda_alta"] = {"passiva": True}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        b = Analise(Projeto(analise.projeto.dados, analise.projeto.caminho)).executar(testes_estatisticos=False)
    texto = " ".join(relatorio.texto_metodos(b, "pt_BR"))
    assert "passivas" in texto and "específica" in texto
    analise.cfg["categorias"]["Renda_alta"] = {"rotulo": "Renda: alta"}


def test_leitura_dos_eixos_e_das_classes(analise):
    eixos = relatorio.leitura_eixos(analise, "pt_BR")
    assert len(eixos) == 2 and eixos[0].startswith("Eixo 1") and "opõe" in eixos[0]
    m = analise.modelo
    contr = m.column_contributions(2)
    principal = contr.iloc[:, 0].idxmax()
    assert analise.projeto.rotulos().get(principal, principal) in eixos[0]
    classes = relatorio.leitura_classes(analise, "pt_BR")
    assert len(classes) == 4 and any("Polo cultural" in c and "Música: erudita" in c for c in classes)


def test_tabela_para_publicacao():
    df = pd.DataFrame({"Contr 1": [12.3456, None], "n": [3, 4], "p_valor": [0.01234, 0.5]}, index=["a", "b"])
    pt = relatorio.tabela_publicacao(df, "pt_BR")
    assert list(pt.columns)[1] == "n" and pt.iloc[0, 0] == "12,35" and pt.iloc[0, 2] == "0,012" and pt.iloc[1, 0] == ""
    en = relatorio.tabela_publicacao(df, "en")
    assert en.iloc[0, 0] == "12.35"


def test_relatorio_html_autonomo(analise, tmp_path):
    caminho = relatorio.relatorio_html(analise, tmp_path / "rel.html", "pt_BR")
    texto = caminho.read_text(encoding="utf-8")
    for secao in ("Métodos", "Leitura assistida", "Figuras", "Tabelas", "Como citar o programa"):
        assert f"<h2>{secao}</h2>" in texto
    assert texto.count("data:image/png;base64,") >= 5
    assert "<caption>Autovalores" in texto and "Polo cultural" in texto


def test_exportar_tudo_grava_relatorio_e_metodos(analise, tmp_path):
    from modernmca.exportar import exportar_tudo

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        exportar_tudo(analise, tmp_path / "saida", formatos=("png",))
    html = (tmp_path / "saida" / "relatorio.html").read_text(encoding="utf-8")
    assert 'src="figuras/nuvem_categorias.png"' in html and "base64" not in html
    assert (tmp_path / "saida" / "metodos.md").read_text(encoding="utf-8").startswith("## Métodos")


# ---------------------------------------------------------------------------------------------------- interface
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def test_janela_texto_de_metodos_e_relatorio(qtbot, qapp, tmp_path, X_sint):
    pytest.importorskip("pytestqt")
    from PySide6.QtCore import QSettings

    from modernmca.app.janela import JanelaPrincipal

    QSettings.setDefaultFormat(QSettings.IniFormat)
    QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, str(tmp_path / "config"))
    X_sint.to_csv(tmp_path / "dados.csv")
    j = JanelaPrincipal()
    j.confirmar_ao_fechar = False
    qtbot.addWidget(j)
    j.abrir_dados(tmp_path / "dados.csv", {"formato": "auto", "coluna_id": "auto", "separador": "auto",
                                           "posicao": "auto", "agrupamento": None})
    j.projeto.dados["figuras"]["ajustar_rotulos"] = False
    j.esperar()
    j.esperar()
    dialogo = j.texto_metodos()
    assert "Métodos" in dialogo.texto.toPlainText()
    assert dialogo.salvar(tmp_path / "m.md").read_text(encoding="utf-8").startswith("## Métodos")
    j.exportar_relatorio(tmp_path / "r.html")
    j.esperar()
    j.esperar()
    assert (tmp_path / "r.html").exists()
    j.modificado = False
    j.esperar()
