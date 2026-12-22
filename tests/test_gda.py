"""Recursos de análise geométrica de dados: elipses, subnuvens, trajetórias, bootstrap, indivíduos suplementares nas
figuras, mapa interativo com os estilos por categoria e construtor de figuras."""
from __future__ import annotations

import os
import warnings

import numpy as np
import pandas as pd
import pytest

from modernmca.analise import Analise
from modernmca.core import elipses
from modernmca.projeto import Projeto


def test_elipse_de_concentracao_e_de_confianca():
    rng = np.random.default_rng(0)
    pts = np.c_[rng.normal(0, 2, 4000), rng.normal(0, 0.5, 4000)]
    e = elipses.elipse_concentracao(pts)
    np.testing.assert_allclose(sorted(e.semieixos), [1.0, 4.0], rtol=0.05)  # 2 × desvio-padrão
    dentro = (((pts - e.centro) @ e.direcoes) ** 2 / e.semieixos ** 2).sum(axis=1) <= 1
    assert 0.84 < dentro.mean() < 0.89  # ~86% sob normalidade
    c_pequeno = elipses.elipse_confianca(pts[:100])
    c_grande = elipses.elipse_confianca(pts)
    assert c_grande.semieixos.max() < c_pequeno.semieixos.max()
    assert elipses.elipse_concentracao(pts[:1]) is None
    cont = e.contorno()
    np.testing.assert_allclose(cont[0], cont[-1])


@pytest.fixture(scope="module")
def analise(tmp_path_factory):
    from modernmca.exemplo import pesquisa_cultural, projeto_pesquisa_cultural

    pasta = tmp_path_factory.mktemp("gda")
    X = pesquisa_cultural()
    X.to_csv(pasta / "dados.csv")
    X.iloc[:4].drop(columns=["Idade"]).to_csv(pasta / "novos.csv")
    dados = projeto_pesquisa_cultural(pasta / "dados.csv")
    p = Projeto(dados)
    p.definir_dados(pasta / "dados.csv")
    p.dados["suplementares"]["individuos"] = {}
    p.definir_dados(pasta / "novos.csv", p.dados["suplementares"]["individuos"])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return Analise(p).executar(testes_estatisticos=False)


def test_bootstrap_parcial_deterministico(analise):
    a = elipses.bootstrap_categorias(analise.modelo, (0, 1), n_replicas=50, seed=3)
    b = elipses.bootstrap_categorias(analise.modelo, (0, 1), n_replicas=50, seed=3)
    assert set(a) == {str(c) for c in analise.modelo.categories_[analise.modelo.active_mask_]}
    cat = "Renda_alta"
    assert a[cat].shape == (50, 2)
    np.testing.assert_array_equal(a[cat], b[cat])
    G = analise.modelo.column_coordinates(2).loc[cat].to_numpy()
    np.testing.assert_allclose(np.nanmean(a[cat], axis=0), G, atol=0.15)  # réplicas em torno da categoria


def test_subnuvens_categorica_e_numerica(analise):
    fig = analise.figura({"id": "s", "tipo": "subnuvens", "variavel": "Sexo", "elipses": "ambas"}, ajustar=False)
    assert set(fig.rotulos) == {"cat:F", "cat:M"}
    assert len(fig.ax.lines) >= 4 + 2  # duas elipses por categoria, mais os eixos na origem
    legenda = [t.get_text() for t in fig.ax.get_legend().get_texts()]
    assert any(t.startswith("Mulheres") for t in legenda)
    num = analise.figura({"id": "n", "tipo": "subnuvens", "variavel": "Idade"}, ajustar=False)
    assert num.rotulos == {} and len(num.fig.axes) == 2  # barra de cor


def test_trajetorias_e_bootstrap_na_nuvem_das_categorias(analise):
    analise.cfg["figuras"]["ordens"] = {"Renda": ["baixa", "média", "alta"]}
    assert analise.ordem_categorias("Renda") == ["baixa", "média", "alta"]
    sem = analise.figura({"id": "c", "tipo": "categorias"}, ajustar=False)
    com = analise.figura({"id": "c", "tipo": "categorias", "trajetorias": ["Renda"], "bootstrap": True},
                         ajustar=False)
    assert len(com.ax.lines) > len(sem.ax.lines)
    linha = next(l for l in com.ax.lines if len(l.get_xdata()) == 3)
    G = analise.modelo.column_coordinates(2)
    np.testing.assert_allclose(linha.get_xdata(), G.loc[["Renda_baixa", "Renda_média", "Renda_alta"]].iloc[:, 0])
    assert len(com.ax.patches) > len(sem.ax.patches)  # elipses de bootstrap preenchidas


def test_individuos_suplementares_na_nuvem(analise):
    fig = analise.figura({"id": "nuvem_individuos", "tipo": "individuos"}, ajustar=False)
    assert {f"novo:{i}" for i in analise.individuos_sup.index} <= set(fig.rotulos)
    sem = analise.figura({"id": "nuvem_individuos", "tipo": "individuos", "novos": False}, ajustar=False)
    assert not any(k.startswith("novo:") for k in sem.rotulos)


def test_mapa_interativo_usa_o_estilo_de_cada_categoria(analise):
    analise.cfg["categorias"]["Renda_alta"] = {"rotulo": "Renda: alta", "cor": "#ff0000", "marcador": "D_vazado"}
    mapa = analise.mapa_interativo()
    traco = next(t for t in mapa["data"] if "Renda: alta" in (t.get("text") or []))
    i = list(traco["text"]).index("Renda: alta")
    assert traco["marker"]["color"][i] == "#ff0000" and traco["marker"]["symbol"][i] == "diamond-open"
    analise.cfg["categorias"]["Renda_alta"] = {"rotulo": "Renda: alta"}


def test_extras_ocultas_e_opcoes(analise):
    f = analise.cfg["figuras"]
    f["extras"] = [{"id": "extra_1", "tipo": "categorias", "plano": [0, 2], "nome": "Categorias (1×3)"}]
    f["ocultas"] = ["saltos"]
    f["opcoes"] = {"autovalores": {"titulo": "Inércia"}}
    ids = [e["id"] for e in analise.especificacoes_figuras()]
    assert "extra_1" in ids and "saltos" not in ids
    assert next(e for e in analise.especificacoes_figuras() if e["id"] == "autovalores")["titulo"] == "Inércia"
    assert "saltos" in [e["id"] for e in analise.especificacoes_figuras(com_ocultas=True)]
    fig = analise.figura(next(e for e in analise.especificacoes_figuras() if e["id"] == "extra_1"), ajustar=False)
    assert "Eixo 3" in fig.ax.get_ylabel()
    f["extras"], f["ocultas"], f["opcoes"] = [], [], {}


# ---------------------------------------------------------------------------------------------------- interface
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture
def janela(qtbot, qapp, tmp_path, X_sint):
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
    yield j
    j.modificado = False
    j.esperar()


def test_nova_figura_e_gerenciar(janela):
    from modernmca.app.figuras import DialogoFigura, DialogoFiguras, DialogoOrdem

    d = DialogoFigura(janela)
    d.tipo.setCurrentIndex(d.tipo.findData("subnuvens"))
    d.variavel.setCurrentIndex(d.variavel.findData("Regiao"))
    d.eixo_y.setValue(3)
    espec = d.resultado()
    assert espec == {"tipo": "subnuvens", "plano": [0, 2], "variavel": "Regiao", "elipses": "concentracao"}
    fid = janela.nova_figura(espec)
    janela.recalcular()
    janela.esperar()
    janela.esperar()
    titulos = [janela.abas_figuras.tabText(i) for i in range(janela.abas_figuras.count())]
    assert any("Regiao" in t and "1×3" in t for t in titulos)
    janela.abas_figuras.setCurrentIndex([e["id"] for e in janela.especs].index(fid))
    janela.esperar()
    janela.esperar()
    assert janela.abas_figuras.currentWidget().figura.tipo == "subnuvens"

    janela.opcoes_figura("autovalores", {"titulo": "Inércia dos eixos"})
    assert janela.projeto.opcoes_figura("autovalores")["titulo"] == "Inércia dos eixos"
    janela.esconder_figura("saltos")
    g = DialogoFiguras(janela)
    estados = {g.lista.item(i).data(0x0100): g.lista.item(i).checkState() for i in range(g.lista.count())}
    assert estados.get("saltos") is not None and estados["saltos"] != 2
    g.remover(fid)
    g.aplicar()
    assert janela.projeto.dados["figuras"]["extras"] == []

    o = DialogoOrdem("Renda", ["alta", "baixa", "media"])
    o.lista.setCurrentRow(1)
    o.mover(-1)
    assert o.ordem() == ["baixa", "alta", "media"]


def test_menu_da_figura_tem_opcoes_e_nova(janela):
    from modernmca.i18n import tr

    menu = janela.montar_menu_figura("autovalores", "fundo")
    textos = [a.text() for a in menu.actions()]
    assert tr("ui.figs.opcoes_desta") in textos and tr("ui.figs.nova") in textos
