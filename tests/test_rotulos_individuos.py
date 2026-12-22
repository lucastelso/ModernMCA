"""Rótulos dos indivíduos: modos, rótulos forçados, texto de outra coluna, opções por figura e dendrograma."""
from __future__ import annotations

import warnings

import pytest

from modernmca.analise import Analise
from modernmca.projeto import Projeto


@pytest.fixture(scope="module")
def analise(tmp_path_factory):
    from modernmca.exemplo import pesquisa_cultural, projeto_pesquisa_cultural

    pasta = tmp_path_factory.mktemp("rotulos")
    X = pesquisa_cultural().assign(Apelido=lambda d: ["P" + i[1:] for i in d.index])
    X.to_csv(pasta / "dados.csv")
    dados = projeto_pesquisa_cultural(pasta / "dados.csv")
    dados["variaveis"]["Apelido"] = {"papel": "ignorada"}
    p = Projeto(dados)
    p.definir_dados(pasta / "dados.csv")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return Analise(p).executar(testes_estatisticos=False)


@pytest.fixture
def a(analise):
    ind = analise.cfg["figuras"]["individuos"]
    antes = dict(ind)
    yield analise
    ind.clear()
    ind.update(antes)
    analise.cfg["figuras"]["opcoes"] = {}


def _ids(a, espec):
    return a._rotulos_individuos(espec)


def test_auto_desliga_acima_de_200_e_todos_rotula_todos(a):
    espec = {"id": "nuvem_individuos", "tipo": "individuos"}
    assert len(a.modelo.row_index_) == 240
    assert _ids(a, espec) == set()
    a.cfg["figuras"]["individuos"]["rotulos"] = "todos"
    assert _ids(a, espec) == set(a.modelo.row_index_)
    a.cfg["figuras"]["individuos"]["rotulos"] = "nenhum"
    assert _ids(a, espec) == set()


def test_foco_rotula_so_a_classe_destacada(a):
    a.cfg["figuras"]["individuos"]["rotulos"] = "foco"
    espec = {"id": "destaque_classe_2", "tipo": "individuos", "destacar": 2}
    assert _ids(a, espec) == set(a.classes.index[a.classes == 2])
    assert _ids(a, {"id": "nuvem_individuos", "tipo": "individuos"}) == set()  # sem foco: como o automático


def test_tipicos_fronteira_e_contribuicao(a):
    ind = a.cfg["figuras"]["individuos"]
    ind.update(rotulos="tipicos", n=3)
    tip = _ids(a, {"id": "x", "tipo": "individuos"})
    assert len(tip) == 3 * a.classes.nunique()
    assert {a.classes[i] for i in tip} == set(a.classes.unique())
    ind["rotulos"] = "fronteira"
    fronteira = _ids(a, {"id": "x", "tipo": "individuos"})
    assert len(fronteira) == 3 * a.classes.nunique() and not (fronteira & tip)
    ind.update(rotulos="contribuicao", n=7)
    contr = _ids(a, {"id": "x", "tipo": "individuos"})
    ctr = a.modelo.row_contributions(2)
    lam = a.modelo.eigenvalues_raw_
    plano = (ctr.iloc[:, 0] * lam[0] + ctr.iloc[:, 1] * lam[1]) / (lam[0] + lam[1])
    assert contr == set(plano.nlargest(7).index)
    ind["medida"] = "cos2"
    cos2 = a.modelo.row_cos2(2).sum(axis=1)
    assert _ids(a, {"id": "x", "tipo": "individuos"}) == set(cos2.nlargest(7).index)


def test_forcar_vale_em_qualquer_modo(a):
    ind = a.cfg["figuras"]["individuos"]
    ind.update(rotulos="escolhidos", forcar={"E001": "mostrar", "E002": "mostrar"})
    assert _ids(a, {"id": "x", "tipo": "individuos"}) == {"E001", "E002"}
    ind.update(rotulos="todos", forcar={"E003": "esconder"})
    sel = _ids(a, {"id": "x", "tipo": "individuos"})
    assert "E003" not in sel and len(sel) == 239


def test_opcao_por_figura_e_texto_de_outra_coluna(a):
    a.projeto.definir_opcao_figura("destaque_classe_1", "rotulos", "foco")
    a.cfg["figuras"]["individuos"]["coluna"] = "Apelido"
    espec = next(e for e in a.especificacoes_figuras() if e["id"] == "destaque_classe_1")
    assert espec["rotulos"] == "foco"
    fig = a.figura(espec, ajustar=False)
    membros = set(a.classes.index[a.classes == 1])
    assert set(fig.rotulos) <= membros  # o id do rótulo continua o do indivíduo
    assert all(r.texto.get_text().startswith("P") for r in fig.rotulos.values())
    a.projeto.definir_opcao_figura("destaque_classe_1", "rotulos", None)
    assert "rotulos" not in next(e for e in a.especificacoes_figuras() if e["id"] == "destaque_classe_1")


def test_rotulos_das_outras_classes_podem_sair(a):
    a.cfg["figuras"]["individuos"].update(rotulos="todos", outras_classes=False)
    espec = {"id": "destaque_classe_3", "tipo": "individuos", "destacar": 3}
    fig = a.figura(espec, ajustar=False)
    assert {a.classes[i] for i in fig.rotulos} == {3}


def test_pontos_levam_os_ids_para_o_clique_direito(a):
    fig = a.figura({"id": "nuvem_individuos", "tipo": "individuos"}, ajustar=False)
    ids = [i for _, lista in fig.pontos for i in lista]
    assert sorted(ids) == sorted(a.modelo.row_index_)


def test_dendrograma_com_todas_as_folhas(a):
    a.cfg["figuras"]["individuos"].update(folhas=0, coluna="Apelido")
    fig = a.figura({"id": "dendrograma", "tipo": "dendrograma"})
    rotulos = [t.get_text() for t in fig.ax.get_xticklabels()]
    assert len(rotulos) == 240 and all(r.startswith("P") for r in rotulos)
    assert fig.fig.get_size_inches()[0] > 12
    a.cfg["figuras"]["individuos"]["folhas"] = 60
    assert len(a.figura({"id": "dendrograma", "tipo": "dendrograma"}).ax.get_xticklabels()) == 60


def test_projeto_guarda_as_escolhas(tmp_path):
    p = Projeto()
    p.forcar_rotulo_individuo("A", "mostrar")
    p.definir_opcao_figura("nuvem_individuos", "rotulos", "todos")
    p.dados["figuras"]["individuos"]["rotulos"] = "tipicos"
    p.salvar(tmp_path / "p.acm.json")
    q = Projeto.carregar(tmp_path / "p.acm.json")
    assert q.dados["figuras"]["individuos"]["forcar"] == {"A": "mostrar"}
    assert q.opcoes_figura("nuvem_individuos") == {"rotulos": "todos"}
    assert q.dados["figuras"]["individuos"]["rotulos"] == "tipicos"
    assert Projeto().dados["figuras"]["individuos"]["rotulos"] == "auto"
