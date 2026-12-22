"""Preparação dos dados no projeto: recodificar (juntar, renomear, faltante) e categorias raras."""
from __future__ import annotations

import os
import warnings

import numpy as np
import pandas as pd
import pytest

from modernmca.analise import Analise
from modernmca.core import entradas
from modernmca.projeto import Projeto


def test_recodificar_junta_renomeia_e_faz_faltante():
    V = pd.DataFrame({"a": ["x", "y", "z", np.nan], "b": ["1", "2", "1", "2"]}, dtype=object)
    R = entradas.recodificar(V, {"a": {"x": "xy", "y": "xy", "z": ""}, "b": {"1": "um"}})
    assert R["a"].tolist()[:2] == ["xy", "xy"] and R["a"].isna().tolist() == [False, False, True, True]
    assert R["b"].tolist() == ["um", "2", "um", "2"]
    assert V["a"].tolist()[0] == "x"  # a tabela original não muda
    assert entradas.recodificar(V, {}) is V


def test_juntar_categorias_ja_recodificadas():
    p = Projeto()
    p.juntar_categorias("v", ["a", "b", "c", "d"], ["a", "b"], "ab")
    assert p.recodificacao("v") == {"a": "ab", "b": "ab"}
    p.juntar_categorias("v", ["a", "b", "c", "d"], ["ab", "c"], "abc")
    assert p.recodificacao("v") == {"a": "abc", "b": "abc", "c": "abc"}
    p.definir_recodificacao("v", {"a": "a"})
    assert "v" not in p.dados["recodificacao"]


@pytest.fixture
def projeto(tmp_path, X_sint):
    X_sint.to_csv(tmp_path / "dados.csv")
    p = Projeto({"testes": {"n_perm": 49}})
    p.definir_dados(tmp_path / "dados.csv")
    return p


def _executar(p):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return Analise(p).executar(testes_estatisticos=False)


def test_analise_usa_a_recodificacao_e_o_arquivo_nao_muda(projeto, tmp_path):
    antes = (tmp_path / "dados.csv").read_bytes()
    projeto.definir_recodificacao("Escola", {"medio": "basica", "fund": "basica"})
    a = _executar(projeto)
    cats = set(a.modelo.categories_)
    assert "Escola_basica" in cats and "Escola_medio" not in cats and "Escola_fund" not in cats
    assert (tmp_path / "dados.csv").read_bytes() == antes
    b = Analise(Projeto(projeto.dados, projeto.caminho))
    b.leitura = a.leitura
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        b.executar(testes_estatisticos=False, anterior=a)
    assert b.modelo.F_ is a.modelo.F_  # mesma recodificação: reaproveita
    projeto.definir_recodificacao("Escola", {})
    c = Analise(Projeto(projeto.dados, projeto.caminho))
    c.leitura = a.leitura
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        c.executar(testes_estatisticos=False, anterior=a)
    assert "Escola_medio" in set(c.modelo.categories_)


def test_aviso_de_categorias_raras(tmp_path, X_sint):
    X = X_sint.copy()
    X.iloc[0, X.columns.get_loc("Renda")] = "rarissima"
    X.to_csv(tmp_path / "dados.csv")
    p = Projeto()
    p.definir_dados(tmp_path / "dados.csv")
    a = _executar(p)
    assert a.categorias_raras() == ["Renda_rarissima"]
    aviso = next(x for x in a.avisos if x.codigo == "aviso.categorias_raras")
    assert "Renda_rarissima" in str(aviso)
    p.dados["categorias"]["Renda_rarissima"] = {"passiva": True}
    assert _executar(p).categorias_raras() == []


# ---------------------------------------------------------------------------------------------------- interface
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture
def janela(qtbot, qapp, tmp_path, X_sint):
    pytest.importorskip("pytestqt")
    from PySide6.QtCore import QSettings

    from modernmca.app.janela import JanelaPrincipal

    QSettings.setDefaultFormat(QSettings.IniFormat)
    QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, str(tmp_path / "config"))
    X = X_sint.copy()
    X.iloc[0, X.columns.get_loc("Renda")] = "rarissima"
    X.to_csv(tmp_path / "dados.csv")
    j = JanelaPrincipal()
    j.confirmar_ao_fechar = False
    qtbot.addWidget(j)
    j.abrir_dados(tmp_path / "dados.csv", {"formato": "auto", "coluna_id": "auto", "separador": "auto",
                                           "posicao": "auto", "agrupamento": None})
    j.projeto.dados["figuras"]["ajustar_rotulos"] = False
    j.esperar()
    j.esperar()
    yield j
    j.modificado = False
    j.esperar()


def test_juntar_categorias_pelo_painel(janela):
    assert janela.juntar_categorias(["Renda_alta", "Renda_rarissima"], "alta")
    assert janela.projeto.recodificacao("Renda") == {"rarissima": "alta"}
    cats = [c for c, _, _ in janela.painel_categorias.categorias()]
    assert "Renda_rarissima" not in cats and "Renda_alta" in cats
    janela.recalcular()
    janela.esperar()
    janela.esperar()
    assert "Renda_rarissima" not in set(janela.analise.modelo.categories_)
    assert not janela.juntar_categorias(["Renda_alta", "Escola_pos"], "x")  # variáveis diferentes


def test_dialogo_recodificar(janela):
    from modernmca.app.recodificar import DialogoRecodificar

    d = DialogoRecodificar("Midia", janela.leitura.variaveis["Midia"], {}, janela)
    linhas = {d.tabela.item(i, 0).text(): i for i in range(d.tabela.rowCount())}
    d.tabela.selectRow(linhas["radio"])
    d.juntar_selecionadas("audio")
    d.tabela.clearSelection()
    d.tabela.selectRow(linhas["tv"])
    d.faltante_selecionadas()
    assert d.trocas() == {"radio": "audio", "tv": ""}
    assert janela.recodificar_variavel("Midia", d.trocas())
    janela.recalcular()
    janela.esperar()
    janela.esperar()
    assert "Midia_audio" in set(janela.analise.modelo.categories_)
    d.originais()
    assert d.trocas() == {}


def test_dialogo_categorias_raras(janela):
    from modernmca.app.recodificar import DialogoRaras

    d = DialogoRaras(janela)
    assert d.tabela.rowCount() == 1 and d.tabela.item(0, 0).text() == "Renda_rarissima"
    d.passivas()
    assert janela.projeto.categoria("Renda_rarissima")["passiva"] is True
    janela.recalcular()
    janela.esperar()
    janela.esperar()
    assert DialogoRaras(janela).tabela.rowCount() == 0
