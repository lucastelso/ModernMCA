"""Similaridade entre planos, pareamento de classes e retirada de variáveis."""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
import pytest

from modernmca import ModernMCA
from modernmca.core import robustez


def test_similaridade_indiferente_a_rotacao(X_sint):
    A = ModernMCA().fit(X_sint).row_coordinates(2)
    ang = 0.7
    R = np.array([[np.cos(ang), -np.sin(ang)], [np.sin(ang), np.cos(ang)]])
    B = pd.DataFrame(A.to_numpy() @ R * 3, index=A.index)
    sim = robustez.similaridade_plano(A, B)
    assert sim["RV"] == pytest.approx(1) and sim["procrustes"] == pytest.approx(1)
    assert robustez.congruencia(A, -A).to_numpy() == pytest.approx(1)


def test_pareamento_ignora_os_numeros_das_classes():
    ref = pd.Series([1, 1, 2, 2, 3, 3], index=list("abcdef"))
    outra = pd.Series([3, 3, 1, 1, 2, 1], index=list("abcdef"))
    par = robustez.pareamento_classes(ref, outra)
    assert par["pct_mesma_classe"] == pytest.approx(100 * 5 / 6)
    assert par["mudam"] == [("f", 3, 2)]


def test_retirar_cada_variavel(X_sint):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        m = ModernMCA().fit(X_sint)
        classes = m.hierarchical_clustering(3, n_eixos=2, consolidar=True)
        tab = robustez.retirar_cada_variavel(X_sint, classes_ref=classes, n_eixos=2, referencia=m)
    assert list(tab.index) == list(X_sint.columns)
    assert ((tab["RV"] > 0) & (tab["RV"] <= 1 + 1e-12)).all()
    assert ((tab["pct_mesma_classe"] >= 0) & (tab["pct_mesma_classe"] <= 100)).all()
