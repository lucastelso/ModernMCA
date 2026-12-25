"""Ward clustering, consolidation, jumps, characterization and typical individuals."""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
import pytest
from scipy.stats import hypergeom

from modernmca import ModernMCA
from modernmca.core import hac, tables


@pytest.fixture
def three_groups():
    rng = np.random.default_rng(0)
    centers = np.array([[0, 0], [5, 0], [0, 5]])
    F = np.vstack([c + rng.normal(scale=0.5, size=(10, 2)) for c in centers])
    return pd.DataFrame(F, index=[f"i{k}" for k in range(30)])


def test_inertia_gains_sum_to_total_inertia(three_groups):
    r = hac.ward_hac(three_groups, n_clusters=3)
    total = ((three_groups - three_groups.mean()) ** 2).to_numpy().sum() / len(three_groups)
    assert r.inertia_gains.sum() == pytest.approx(total)
    assert r.total_inertia == pytest.approx(total)
    merge = tables.table_merges(r)
    assert merge["pct_inertia_gain"].sum() == pytest.approx(100)
    assert len(merge) == len(three_groups) - 1


def test_k_suggested_by_largest_jump(three_groups):
    r = hac.ward_hac(three_groups, n_clusters=2)
    assert r.k_suggested == 3
    assert r.jumps.idxmax() == 3
    assert r.n_clusters == 2  # the suggestion does not impose the number of clusters


def test_consolidation(three_groups):
    r = hac.ward_hac(three_groups, n_clusters=3, consolidate=True, max_iter=50)
    assert r.converged and 1 <= r.consolidation_iterations <= 50
    assert r.pct_between_inertia > 90
    assert sorted(r.clusters.value_counts()) == [10, 10, 10]


def test_model_hierarchical_clustering(X_synth):
    m = ModernMCA().fit(X_synth)
    clusters = m.hierarchical_clustering(n_clusters=4, consolidate=True)
    assert clusters.index.equals(X_synth.index)
    assert m.hac_.n_axes == m.n_interpretable_axes()
    assert m.linkage_.shape == (len(X_synth) - 1, 4)
    assert m.hac_.inertia_gains.sum() == pytest.approx(m.eigenvalues_raw_[: m.hac_.n_axes].sum())


def test_hypergeometric_characterization(X_synth):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        clusters = ModernMCA().fit(X_synth).hierarchical_clustering(3, n_axes=2, consolidate=True)
    char = hac.characterize_clusters(clusters, X_synth, labels={"Renda_alta": "Renda alta"})
    row = char[(char["cluster"] == 1) & (char["category"] == "Renda_alta")].iloc[0]
    n, nj = len(X_synth), (X_synth["Renda"] == "alta").sum()
    nk = (clusters == 1).sum()
    nkj = ((clusters == 1) & (X_synth["Renda"] == "alta")).sum()
    dp = np.sqrt(nk * (n - nk) / (n - 1) * (nj / n) * (1 - nj / n))
    assert row["v_test"] == pytest.approx((nkj - nk * nj / n) / dp)
    assert row["label"] == "Renda alta"
    dist = hypergeom(n, nj, nk)
    assert row["p_value"] == pytest.approx(dist.sf(nkj - 1) if row["v_test"] >= 0 else dist.cdf(nkj))
    assert len(char) == 3 * sum(X_synth[c].nunique() for c in X_synth)


def test_typical_and_profile(three_groups):
    r = hac.ward_hac(three_groups, n_clusters=3, consolidate=True)
    tip = hac.typical_and_atypical(three_groups, r.clusters)
    assert (tip["ratio"] < 1).all()
    assert tip.groupby("cluster")["dist_own_center"].apply(lambda s: s.is_monotonic_increasing).all()
    profile = hac.cluster_profiles(r.clusters, pd.DataFrame({"g": np.repeat(["a", "b", "c"], 10)}, index=three_groups.index))
    assert profile.to_numpy().sum() == 30


@pytest.mark.parametrize("decimals", [0, 1, 8])
def test_nearest_center_equals_one_by_one(decimals, monkeypatch):
    """The consolidation gives each individual the first of the nearest centres, also with ties."""
    rng = np.random.default_rng(decimals)
    F, centers = rng.normal(size=(200, 9)).round(decimals), rng.normal(size=(6, 9)).round(decimals)
    centers[4] = centers[1]
    one_by_one = [min(range(6), key=lambda g: ((x - centers[g]) ** 2).sum()) for x in F]
    assert hac._nearest(F, centers).tolist() == one_by_one == hac._nearest(F, centers, block=7).tolist()
