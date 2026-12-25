"""Association tests, Kruskal-Wallis and correlations."""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
import pytest
from scipy.stats import chi2_contingency, contingency, kruskal, pearsonr, spearmanr

from modernmca import ModernMCA
from modernmca.core import stattests
from modernmca.core.messages import MCAWarning


def sample(n=40, seed=3, k_a=3, k_b=2, effect=1.0):
    rng = np.random.default_rng(seed)
    a = rng.integers(0, k_a, size=n)
    b = (a * effect + rng.normal(size=n) > 1).astype(int) if k_b == 2 else rng.integers(0, k_b, size=n)
    return (pd.Series(np.array(list("xyzw"))[a], name="A"), pd.Series(np.array(["nao", "sim", "talvez"])[b], name="B"))


@pytest.mark.parametrize("k_a,k_b", [(2, 2), (3, 2), (3, 3)])
def test_chi2_and_v_equal_scipy(k_a, k_b):
    a, b = sample(k_a=k_a, k_b=k_b)
    r = stattests.association(a, b, n_perm=200)
    tab = pd.crosstab(a, b)
    chi2, p, dof, expected = chi2_contingency(tab)
    assert (r.chi2, r.p_asymptotic, r.dof) == (chi2, p, dof)
    assert r.V_Cramer == contingency.association(tab, method="cramer")
    assert r.pct_expected_below_5 == pytest.approx(100 * np.mean(expected < 5))
    assert r.n == len(a)


@pytest.mark.parametrize("k_a,k_b,seed", [(2, 2, 1), (3, 2, 2), (3, 3, 5)])
def test_vectorized_permutation_equals_naive_loop(k_a, k_b, seed):
    a, b = sample(n=25, seed=seed, k_a=k_a, k_b=k_b)
    r = stattests.association(a, b, n_perm=700, seed=seed)
    assert r.p_permutation == stattests.chi2_permutation_naive(a, b, r.chi2, n_perm=700, seed=seed)


def test_block_permutation_and_progress(monkeypatch):
    monkeypatch.setattr(stattests, "_BLOCK", 300)
    a, b = sample(n=30)
    calls = []
    r = stattests.association(a, b, n_perm=750, seed=1, progress=lambda f, t: calls.append((f, t)))
    assert calls == [(300, 750), (600, 750), (750, 750)]
    assert r.p_permutation == stattests.chi2_permutation_naive(a, b, r.chi2, n_perm=750, seed=1)


@pytest.mark.parametrize("na,nb", [(2, 2), (2, 3), (3, 3), (4, 4), (6, 5), (9, 8)])
@pytest.mark.parametrize("yates", [True, False])
def test_batch_chi2_identical_to_scipy(na, nb, yates):
    """The batch χ² is `chi2_contingency`'s, bit for bit (no tolerance), on tables of 4 to 72 cells."""
    rng = np.random.default_rng(na * 10 + nb)
    n = 300
    a, b = rng.integers(0, na, n), rng.integers(0, nb, n)
    a[:na], b[:nb] = np.arange(na), np.arange(nb)
    k = na * nb
    expected = contingency.expected_freq(np.bincount(a * nb + b, minlength=k).reshape(na, nb)).reshape(1, k)
    perms = np.stack([rng.permutation(n) for _ in range(200)])
    keys = a[None, :] * nb + b[perms] + (np.arange(200) * k)[:, None]
    tables = np.bincount(keys.ravel(), minlength=200 * k).reshape(200, k)
    batch = stattests._chi2_batch(tables, expected, yates and (na, nb) == (2, 2))
    one_by_one = [chi2_contingency(t.reshape(na, nb), correction=yates)[0] for t in tables]
    assert batch.tolist() == one_by_one


@pytest.mark.parametrize("n", [1, 5, 240])
def test_index_permutation_equals_permuting_vector(n):
    cb = np.random.default_rng(0).integers(0, 4, n).astype(np.intp)
    rng = np.random.default_rng(42)
    blocks = np.concatenate(list(stattests.index_blocks(n, 300, 42)))
    assert all(np.array_equal(rng.permutation(cb), cb[row]) for row in blocks)


def test_permutation_cache_and_large_tables(monkeypatch):
    """Pairs with the same n reuse the permutations; without the cache (large matrix) the result is the same."""
    stattests._cache_indices.clear()
    rng = np.random.default_rng(9)
    a = pd.Series(rng.integers(0, 5, 120).astype(str), name="A")
    b = pd.Series(rng.integers(0, 6, 120).astype(str), name="B")
    c = pd.Series(rng.integers(0, 2, 120).astype(str), name="C")
    r_ab = stattests.association(a, b, n_perm=400, seed=3)
    r_cb = stattests.association(c, b, n_perm=400, seed=3)
    assert list(stattests._cache_indices) == [(120, 400, 3)]
    monkeypatch.setattr(stattests, "_CACHE_BYTES", 0)
    assert stattests.association(a, b, n_perm=400, seed=3).p_permutation == r_ab.p_permutation
    for r, x in ((r_ab, a), (r_cb, c)):
        assert r.p_permutation == stattests.chi2_permutation_naive(x, b, r.chi2, n_perm=400, seed=3)


def test_adjusted_residuals_2x2():
    a, b = sample(k_a=2, k_b=2)
    r = stattests.association(a, b, n_perm=0)
    chi2_without_yates = chi2_contingency(r.table, correction=False)[0]
    np.testing.assert_allclose(r.residuals.to_numpy() ** 2, chi2_without_yates)  # in 2×2, r² = χ² in every cell


def test_missing_values_leave_the_pair():
    a, b = sample()
    b = b.copy()
    b.iloc[:5] = np.nan
    r = stattests.association(a, b, n_perm=0)
    assert r.n == len(a) - 5


def test_degenerate_association():
    a = pd.Series(["x"] * 10, name="A")
    b = pd.Series(["s", "n"] * 5, name="B")
    with pytest.warns(MCAWarning):
        r = stattests.association(a, b, n_perm=10)
    assert np.isnan(r.chi2) and np.isnan(r.p_permutation)


def test_association_matrix_and_redundancy(X_synth):
    X = X_synth.assign(Renda2=X_synth["Renda"])
    with pytest.warns(MCAWarning) as reg:
        tab = stattests.association_matrix(X[["Renda", "Renda2", "Idade"]], n_perm=100, actives=["Renda", "Renda2"])
    assert len(tab) == 3
    assert any(w.message.code == "warning.redundancy" for w in reg)
    v = stattests.v_matrix(tab)
    assert v.loc["Renda", "Renda2"] == pytest.approx(1)
    pd.testing.assert_frame_equal(v, v.T)


def test_cluster_x_variables_and_circularity(X_synth):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        clusters = ModernMCA().fit(X_synth).hierarchical_clustering(3, n_axes=2, consolidate=True)
        tab = stattests.cluster_x_variables(clusters, X_synth, n_perm=200)
        circ = stattests.circularity_test(X_synth, "Renda", n_clusters=3, n_axes=2, n_perm=200)
    assert list(tab["variable_b"]) == list(X_synth.columns)
    assert list(circ.index) == ["with", "without"]
    assert circ.loc["with", "V_Cramer"] >= 0


def test_kruskal_wallis():
    rng = np.random.default_rng(0)
    clusters = pd.Series(np.repeat([1, 2, 3], 15))
    x = pd.Series(np.round(rng.normal(size=45) + clusters * 0.5, 1))  # with ties
    r = stattests.kruskal_wallis(clusters, x, n_perm=2_000, seed=4)
    H, p = kruskal(*[x[clusters == g] for g in (1, 2, 3)])
    assert r["H"] == pytest.approx(H) and r["p_asymptotic"] == pytest.approx(p)
    rng = np.random.default_rng(4)
    xs = x.to_numpy()
    perm = [kruskal(*[xs[rng.permutation(45)][clusters.to_numpy() == g] for g in (1, 2, 3)])[0] for _ in range(2_000)]
    assert r["p_permutation"] == (np.sum(np.array(perm) >= H - 1e-9) + 1) / 2_001


def test_axis_correlations(X_synth):
    m = ModernMCA(n_components=2).fit(X_synth)
    rng = np.random.default_rng(1)
    x = pd.Series(m.F_[:, 0] + rng.normal(size=len(X_synth)), index=X_synth.index)
    tab = stattests.axis_correlations(m.row_coordinates(2), x, n_perm=1_000, seed=2)
    r, p = pearsonr(m.F_[:, 0], x)
    rho, _ = spearmanr(m.F_[:, 0], x)
    assert tab.loc["Dim 1", "pearson_r"] == pytest.approx(r)
    assert tab.loc["Dim 1", "pearson_p_asymptotic"] == pytest.approx(p)
    assert tab.loc["Dim 1", "spearman_rho"] == pytest.approx(rho)
    rng = np.random.default_rng(2)
    perm = [pearsonr(m.F_[:, 0], x.to_numpy()[rng.permutation(len(x))])[0] for _ in range(1_000)]
    assert tab.loc["Dim 1", "pearson_p_permutation"] == (np.sum(np.abs(perm) >= abs(r) - 1e-12) + 1) / 1_001


def test_axis_correlations_of_a_constant_axis():
    F = pd.DataFrame({"Dim 1": np.arange(12.0), "Dim 2": np.zeros(12)})
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        tab = stattests.axis_correlations(F, pd.Series(np.arange(12.0) ** 2), n_perm=200, seed=1)
    assert tab.loc["Dim 1", "spearman_rho"] == pytest.approx(1)
    assert tab.loc["Dim 1", "spearman_p_permutation"] == 1 / 201
    assert np.isnan(tab.loc["Dim 2", "pearson_r"]) and np.isnan(tab.loc["Dim 2", "spearman_rho"])
