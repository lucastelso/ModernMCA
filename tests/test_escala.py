"""Escala: CAH mista (k-means + Ward ponderado) para muitos indivíduos e reaproveitamento da árvore de Ward."""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
import pytest

from modernmca import ModernMCA
from modernmca.analise import Analise
from modernmca.core import cah
from modernmca.projeto import Projeto


def test_ward_ponderado_com_efetivos_1_e_o_ward_do_scipy():
    from scipy.cluster.hierarchy import fcluster, linkage

    rng = np.random.default_rng(0)
    pts = rng.normal(size=(60, 3))
    Z = cah.ward_ponderado(pts, np.ones(60))
    esperado = linkage(pts, method="ward")
    np.testing.assert_allclose(np.sort(Z[:, 2]), np.sort(esperado[:, 2]), rtol=1e-10)
    a = fcluster(Z, 4, "maxclust")
    b = fcluster(esperado, 4, "maxclust")
    assert pd.crosstab(a, b).gt(0).sum(axis=1).eq(1).all()  # mesmas classes (a menos da numeração)


def test_cah_mista_acha_grupos_separados():
    rng = np.random.default_rng(1)
    centros = np.array([[0, 0], [8, 0], [0, 8]])
    pts = np.vstack([c + rng.normal(size=(400, 2)) for c in centros])
    verdade = np.repeat([0, 1, 2], 400)
    r = cah.cah_mista(pts, 3, consolidar=True, n_grupos=50, seed=3)
    assert r.mista and len(r.tamanhos_grupos) == 50 and r.k_sugerido == 3
    tab = pd.crosstab(verdade, r.classes.to_numpy())
    assert (tab.max(axis=1) == 400).all()
    s = cah.cah_mista(pts, 3, consolidar=True, n_grupos=50, seed=3)
    assert (s.classes.to_numpy() == r.classes.to_numpy()).all()  # reproduzível


def test_arvore_reaproveitada_da_o_mesmo_resultado(X_sint):
    m = ModernMCA().fit(X_sint)
    m.hierarchical_clustering(2, None, False)
    arvore = m.cah_.linkage
    com = m.hierarchical_clustering(3, None, True, linkage=arvore).to_numpy()
    sem = ModernMCA().fit(X_sint).hierarchical_clustering(3, None, True).to_numpy()
    assert (com == sem).all()


def test_metodo_automatico(tmp_path, X_sint, monkeypatch):
    X_sint.to_csv(tmp_path / "dados.csv")
    p = Projeto()
    p.definir_dados(tmp_path / "dados.csv")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        a = Analise(p).executar(testes_estatisticos=False)
        assert a.metodo_cah() == "ward" and not a.cah.mista
        monkeypatch.setattr(Analise, "LIMIAR_MISTA", 10)
        b = Analise(Projeto(p.dados, p.caminho)).executar(testes_estatisticos=False)
    assert b.metodo_cah() == "mista" and b.cah.mista
    fig = b.figura({"id": "dendrograma", "tipo": "dendrograma"})
    assert all(t.get_text().startswith("G") for t in fig.ax.get_xticklabels())
    from modernmca import relatorio

    assert any("k-means" in f for f in relatorio.texto_metodos(b, "pt_BR"))
