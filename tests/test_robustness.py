"""Similarity between planes, cluster pairing and dropping variables."""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
import pytest

from modernmca import ModernMCA
from modernmca.core import robustness


def test_similarity_invariant_to_rotation(X_synth):
    A = ModernMCA().fit(X_synth).row_coordinates(2)
    ang = 0.7
    R = np.array([[np.cos(ang), -np.sin(ang)], [np.sin(ang), np.cos(ang)]])
    B = pd.DataFrame(A.to_numpy() @ R * 3, index=A.index)
    sim = robustness.plane_similarity_rv(A, B)
    assert sim["RV"] == pytest.approx(1) and sim["procrustes"] == pytest.approx(1)
    assert robustness.tucker_congruence(A, -A).to_numpy() == pytest.approx(1)


def test_rv_is_the_ratio_of_the_products_of_scalar_products(X_synth):
    """The definition, with the matrices N × N that the function does without."""
    A = ModernMCA().fit(X_synth).row_coordinates(2)
    B = ModernMCA().fit(X_synth.iloc[:, 1:]).row_coordinates(2)
    X, Y = (T.to_numpy() - T.to_numpy().mean(axis=0) for T in (A, B))
    sx, sy = X @ X.T, Y @ Y.T
    expected = np.trace(sx @ sy) / np.sqrt(np.trace(sx @ sx) * np.trace(sy @ sy))
    assert robustness.plane_similarity_rv(A, B)["RV"] == pytest.approx(expected, rel=1e-12)


def test_pairing_ignores_cluster_numbers():
    ref = pd.Series([1, 1, 2, 2, 3, 3], index=list("abcdef"))
    other = pd.Series([3, 3, 1, 1, 2, 1], index=list("abcdef"))
    pair = robustness.cluster_pairing(ref, other)
    assert pair["pct_same_cluster"] == pytest.approx(100 * 5 / 6)
    assert pair["changes"] == [("f", 3, 2)]


def test_drop_each_variable(X_synth):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        m = ModernMCA().fit(X_synth)
        clusters = m.hierarchical_clustering(3, n_axes=2, consolidate=True)
        tab = robustness.drop_each_variable(X_synth, clusters_ref=clusters, n_axes=2, reference=m)
    assert list(tab.index) == list(X_synth.columns)
    assert ((tab["RV"] > 0) & (tab["RV"] <= 1 + 1e-12)).all()
    assert ((tab["pct_same_cluster"] >= 0) & (tab["pct_same_cluster"] <= 100)).all()
