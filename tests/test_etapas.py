"""Recálculo por etapas: `Analise.executar(anterior=...)` só refaz o que depende do que mudou."""
from __future__ import annotations

import copy
import warnings

import pandas as pd
import pytest

from modernmca.analise import Analise
from modernmca.projeto import Projeto


@pytest.fixture
def base(tmp_path, X_sint):
    X = X_sint.assign(Constante="x", Grupo=["a", "b"] * 30)
    X.to_csv(tmp_path / "dados.csv")
    pd.DataFrame({"P1": range(60), "P2": 1}, index=X.index).to_csv(tmp_path / "pesos.csv")
    p = Projeto({"variaveis": {"Grupo": {"papel": "suplementar"}}, "suplementares": {"n_perm": 99},
                 "testes": {"n_perm": 99}})
    p.definir_dados(tmp_path / "dados.csv")
    p.dados["suplementares"]["ponderados"] = {"rotulos": {}}
    p.definir_dados(tmp_path / "pesos.csv", p.dados["suplementares"]["ponderados"])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        a = Analise(p).executar(testes_estatisticos=False)
    return a


def _nova(a: Analise, mudar=None) -> Analise:
    dados = copy.deepcopy(a.projeto.dados)
    if mudar:
        mudar(dados)
    b = Analise(Projeto(dados, a.projeto.caminho))
    b.leitura = a.leitura
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        b.executar(testes_estatisticos=False, anterior=a)
    b.herdar_tabelas(a)
    return b


def test_mudanca_visual_nao_refaz_nada(base):
    base.tabelas_base()
    b = _nova(base, lambda d: d["categorias"].setdefault("Renda_alta", {}).update(cor="#ff0000", marcador="D"))
    assert b.modelo is not base.modelo and b.modelo.F_ is base.modelo.F_
    assert b.cah is base.cah and b.sup_categoricas is base.sup_categoricas
    assert b._ponderados_brutos is base._ponderados_brutos
    assert b.tabelas_base() is base.tabelas_base()


def test_avisos_das_etapas_reaproveitadas_continuam(base):
    codigos = {a.codigo for a in base.avisos}
    assert "aviso.variavel_constante" in codigos
    b = _nova(base, lambda d: d["figuras"].update(fonte="Liberation Serif"))
    assert {a.codigo for a in b.avisos} == codigos


def test_mudar_k_refaz_so_a_cah(base):
    b = _nova(base, lambda d: d["classificacao"].update(k=2))
    assert b.modelo.F_ is base.modelo.F_
    assert b.cah is not base.cah and b.classes.nunique() == 2
    assert b._ponderados_brutos is base._ponderados_brutos


def test_mudar_papel_refaz_tudo(base):
    b = _nova(base, lambda d: d["variaveis"].setdefault("Midia", {}).update(papel="suplementar"))
    assert b.modelo.F_ is not base.modelo.F_
    assert "Midia" not in b.modelo.variables_
    assert b._ponderados_brutos is not base._ponderados_brutos


def test_rotulo_de_categoria_refaz_so_as_tabelas(base):
    base.tabelas_base()
    b = _nova(base, lambda d: d["categorias"].setdefault("Renda_alta", {}).update(rotulo="Renda: alta"))
    assert b.cah is base.cah
    assert b.tabelas_base() is not base.tabelas_base()
    assert b.tabelas_base()["categorias"].loc["Renda_alta", "rotulo"] == "Renda: alta"


def test_resultados_dos_testes_sao_herdados_enquanto_valem(base):
    base.associacoes = pd.DataFrame({"variavel_a": ["a"], "variavel_b": ["b"], "V_Cramer": [0.5]})
    base.classe_x = pd.DataFrame({"x": [1]})
    b = _nova(base, lambda d: d["analise"].update(criterio_rotulos="todas"))
    assert b.associacoes is base.associacoes and b.classe_x is base.classe_x
    c = _nova(base, lambda d: d["classificacao"].update(k=2))
    assert c.associacoes is base.associacoes and c.classe_x is None  # a classe mudou
    d = _nova(base, lambda d: d["variaveis"].setdefault("Midia", {}).update(papel="ignorada"))
    assert d.associacoes is None


def test_resultado_igual_ao_calculo_do_zero(base):
    b = _nova(base, lambda d: d["classificacao"].update(nomes={"1": "Um"}))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        c = Analise(Projeto(copy.deepcopy(b.projeto.dados), b.projeto.caminho)).executar(testes_estatisticos=False)
    for nome in ("autovalores", "categorias", "cah_classes", "cah_caracterizacao", "suplementares_ponderados"):
        pd.testing.assert_frame_equal(b.tabelas()[nome], c.tabelas()[nome])
