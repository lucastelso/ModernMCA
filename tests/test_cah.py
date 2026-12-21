"""Classificação de Ward, consolidação, saltos, caracterização e típicos."""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
import pytest
from scipy.stats import hypergeom

from modernmca import ModernMCA
from modernmca.core import cah, tabelas


@pytest.fixture
def tres_grupos():
    rng = np.random.default_rng(0)
    centros = np.array([[0, 0], [5, 0], [0, 5]])
    F = np.vstack([c + rng.normal(scale=0.5, size=(10, 2)) for c in centros])
    return pd.DataFrame(F, index=[f"i{k}" for k in range(30)])


def test_ganhos_de_inercia_somam_a_inercia_total(tres_grupos):
    r = cah.cah_ward(tres_grupos, n_classes=3)
    total = ((tres_grupos - tres_grupos.mean()) ** 2).to_numpy().sum() / len(tres_grupos)
    assert r.ganhos_inercia.sum() == pytest.approx(total)
    assert r.inercia_total == pytest.approx(total)
    fus = tabelas.tabela_fusoes(r)
    assert fus["pct_ganho_inercia"].sum() == pytest.approx(100)
    assert len(fus) == len(tres_grupos) - 1


def test_k_sugerido_pelo_maior_salto(tres_grupos):
    r = cah.cah_ward(tres_grupos, n_classes=2)
    assert r.k_sugerido == 3
    assert r.saltos.idxmax() == 3
    assert r.n_classes == 2  # a sugestão não impõe o número de classes


def test_consolidacao(tres_grupos):
    r = cah.cah_ward(tres_grupos, n_classes=3, consolidar=True, max_iter=50)
    assert r.convergiu and 1 <= r.iteracoes_consolidacao <= 50
    assert r.pct_inercia_entre > 90
    assert sorted(r.classes.value_counts()) == [10, 10, 10]


def test_hierarchical_clustering_do_modelo(X_sint):
    m = ModernMCA().fit(X_sint)
    classes = m.hierarchical_clustering(n_classes=4, consolidar=True)
    assert classes.index.equals(X_sint.index)
    assert m.cah_.n_eixos == m.n_eixos_interpretaveis()
    assert m.linkage_.shape == (len(X_sint) - 1, 4)
    assert m.cah_.ganhos_inercia.sum() == pytest.approx(m.eigenvalues_raw_[: m.cah_.n_eixos].sum())


def test_caracterizacao_hipergeometrica(X_sint):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        classes = ModernMCA().fit(X_sint).hierarchical_clustering(3, n_eixos=2, consolidar=True)
    car = cah.caracterizar_classes(classes, X_sint, rotulos={"Renda_alta": "Renda alta"})
    linha = car[(car["classe"] == 1) & (car["categoria"] == "Renda_alta")].iloc[0]
    n, nj = len(X_sint), (X_sint["Renda"] == "alta").sum()
    nk = (classes == 1).sum()
    nkj = ((classes == 1) & (X_sint["Renda"] == "alta")).sum()
    dp = np.sqrt(nk * (n - nk) / (n - 1) * (nj / n) * (1 - nj / n))
    assert linha["v_teste"] == pytest.approx((nkj - nk * nj / n) / dp)
    assert linha["rotulo"] == "Renda alta"
    dist = hypergeom(n, nj, nk)
    assert linha["p_valor"] == pytest.approx(dist.sf(nkj - 1) if linha["v_teste"] >= 0 else dist.cdf(nkj))
    assert len(car) == 3 * sum(X_sint[c].nunique() for c in X_sint)


def test_tipicos_e_perfil(tres_grupos):
    r = cah.cah_ward(tres_grupos, n_classes=3, consolidar=True)
    tip = cah.tipicos_e_desviantes(tres_grupos, r.classes)
    assert (tip["razao"] < 1).all()
    assert tip.groupby("classe")["dist_centro_propria"].apply(lambda s: s.is_monotonic_increasing).all()
    perfil = cah.perfil_classes(r.classes, pd.DataFrame({"g": np.repeat(["a", "b", "c"], 10)}, index=tres_grupos.index))
    assert perfil.to_numpy().sum() == 30
