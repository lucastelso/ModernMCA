"""Statistical tests that go with the MCA, suited to small samples.

* `association`: crosstab, χ² (with the Yates correction in 2×2 tables, like scipy's default), degrees of freedom,
  asymptotic p-value, **permutation p-value** (Monte Carlo version of the exact conditional test), Cramér's V, share
  of cells with an expected count < 5 and adjusted standardized residuals.
* `association_matrix`: every pair of variables; a warning when two active ones exceed the redundancy threshold.
* `cluster_x_variables` and `circularity_test`: the clusters against each variable; the association between the
  clusters and an active variable with the variable inside and outside the model.
* `kruskal_wallis` and `axis_correlations`: numeric supplementary variables.

Permutation: the second variable is permuted with `rng.permutation`, one call per permutation, as in the thesis code.
With the same `default_rng(seed)`, `rng.permutation(cb)` equals `cb[rng.permutation(len(cb))]`: the sequence of index
permutations only depends on (n, seed, n_perm) and is generated once and reused by every pair (`index_blocks`). The
tables are built with `np.bincount` on integer codes and the χ² of all of them comes out at once (`_chi2_batch`), with
the same floating-point operations as `scipy.stats.chi2_contingency` (the margins do not change with the permutation,
so the expected counts do not either); the statistics within 1e-9 (relative) of the observed χ² are recomputed by
scipy itself. The p-values are identical to those of the loop with `pd.crosstab`.
"""
from __future__ import annotations

import threading
from collections import OrderedDict
from dataclasses import dataclass, field
from itertools import combinations
from typing import Callable, Iterator

import numpy as np
import pandas as pd

from .messages import warn

REDUNDANCY_THRESHOLD = 0.7
_BLOCK = 400  # permutations at a time: larger blocks take more memory and are not faster
_CACHE_BYTES = 64 * 2**20  # largest permutation matrix kept (n_perm × n indices)
_CACHE_ITEMS = 4
_cache_indices: OrderedDict[tuple, np.ndarray] = OrderedDict()
_cache_lock = threading.Lock()


# -------------------------------------------------------------------------------------------------- utilities
def _codes(values: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(categories in ascending order, code of each value): the same order as the rows/columns of `pd.crosstab`."""
    categories = np.array(sorted(pd.unique(values)), dtype=object)
    position = {c: i for i, c in enumerate(categories)}
    return categories, np.fromiter((position[v] for v in values), dtype=np.intp, count=len(values))


def _chi2(table: np.ndarray, yates_correction: bool = True) -> float:
    from scipy.stats import chi2_contingency
    return float(chi2_contingency(table, correction=yates_correction)[0])


def _chi2_batch(observed: np.ndarray, expected: np.ndarray, yates: bool) -> np.ndarray:
    """Pearson's χ² of each row of `observed` (m × cells), against the same `expected` (1 × cells).

    Repeats, in the same order, the operations of `chi2_contingency` (Yates correction, terms and sum over the
    contingency table), so the result is the same, bit for bit, as what scipy would give table by table.
    """
    o = observed.astype(np.float64)
    if yates:
        diff = expected - o
        o = o + np.minimum(0.5, np.abs(diff)) * np.sign(diff)
    return ((o - expected) ** 2 / expected).sum(axis=1)


def _index_dtype(n: int):
    return np.int16 if n <= np.iinfo(np.int16).max else np.int32 if n <= np.iinfo(np.int32).max else np.int64


def _generate_indices(rng: np.random.Generator, n: int, m: int, kind) -> np.ndarray:
    block = np.empty((m, n), dtype=kind)
    for i in range(m):
        block[i] = rng.permutation(n)
    return block


def index_blocks(n: int, n_perm: int, seed) -> Iterator[np.ndarray]:
    """Blocks (m × n) of index permutations: row i is the i-th `rng.permutation(n)` of `default_rng(seed)`.

    The whole matrix is cached (the `_CACHE_ITEMS` most recent ones, up to `_CACHE_BYTES` each), since with the same
    seed every pair of the same size uses the same permutations.
    """
    kind = _index_dtype(n)
    if n_perm <= 0:
        return
    cacheable = isinstance(seed, (int, np.integer)) and n_perm * n * np.dtype(kind).itemsize <= _CACHE_BYTES
    if not cacheable:
        rng = np.random.default_rng(seed)
        done = 0
        while done < n_perm:
            m = min(_BLOCK, n_perm - done)
            yield _generate_indices(rng, n, m, kind)
            done += m
        return
    key = (n, n_perm, int(seed))
    with _cache_lock:
        all_indices = _cache_indices.get(key)
        if all_indices is not None:
            _cache_indices.move_to_end(key)
    if all_indices is None:
        all_indices = _generate_indices(np.random.default_rng(seed), n, n_perm, kind)
        all_indices.flags.writeable = False
        with _cache_lock:
            _cache_indices[key] = all_indices
            while len(_cache_indices) > _CACHE_ITEMS:
                _cache_indices.popitem(last=False)
    for start in range(0, n_perm, _BLOCK):
        yield all_indices[start:start + _BLOCK]


def adjusted_residuals(table: pd.DataFrame) -> pd.DataFrame:
    """Adjusted standardized residuals of each cell: (o − e) / sqrt(e (1 − r/n)(1 − c/n)).

    Under independence they roughly follow the standard normal: |r| > 2 indicates a cell with more (r > 0) or fewer
    (r < 0) cases than expected.
    """
    o = table.to_numpy(dtype=float)
    n = o.sum()
    rows = o.sum(axis=1, keepdims=True)
    columns = o.sum(axis=0, keepdims=True)
    e = rows * columns / n
    with np.errstate(invalid="ignore", divide="ignore"):
        r = (o - e) / np.sqrt(e * (1 - rows / n) * (1 - columns / n))
    return pd.DataFrame(r, index=table.index, columns=table.columns)


def chi2_permutation(a: np.ndarray, b: np.ndarray, chi2_obs: float, n_perm: int = 10_000, seed: int = 42,
                    yates_correction: bool = True, progress: Callable[[int, int], None] | None = None) -> float:
    """Permutation p-value of the χ² (permuting `b`): (number of permutations with χ² ≥ observed + 1) / (n_perm + 1)."""
    from scipy.stats import contingency
    cats_a, ca = _codes(a)
    cats_b, cb = _codes(b)
    na, nb = len(cats_a), len(cats_b)
    k = na * nb
    observed_value = np.bincount(ca * nb + cb, minlength=k).reshape(na, nb)
    # Permuting b does not change the margins: the expected counts of every permuted table are the observed one's.
    expected = contingency.expected_freq(observed_value).reshape(1, k)
    dof = (na - 1) * (nb - 1)
    yates = yates_correction and dof == 1
    tolerance = 1e-9 * abs(chi2_obs)
    cache: dict[bytes, float] = {}
    largest = 0
    done = 0
    for block in index_blocks(len(cb), n_perm, seed):
        m = len(block)
        keys = ca[None, :] * nb + cb[block] + (np.arange(m) * k)[:, None]
        tables = np.bincount(keys.ravel(), minlength=m * k).reshape(m, k)
        values = _chi2_batch(tables, expected, yates) if dof > 0 else np.zeros(m)
        for i in np.flatnonzero(np.abs(values - chi2_obs) <= tolerance):  # ties and borderline cases: scipy decides
            key = tables[i].tobytes()
            if key not in cache:
                cache[key] = _chi2(tables[i].reshape(na, nb), yates_correction)
            values[i] = cache[key]
        largest += int(np.count_nonzero(values >= chi2_obs))
        done += m
        if progress is not None:
            progress(done, n_perm)
    return (largest + 1) / (n_perm + 1)


def chi2_permutation_naive(a, b, chi2_obs: float, n_perm: int = 10_000, seed: int = 42) -> float:
    """The original loop (one `pd.crosstab` per permutation). Slow; a reference for the tests."""
    from scipy.stats import chi2_contingency
    rng = np.random.default_rng(seed)
    a, b = np.asarray(a), np.asarray(b)
    perm = np.array([chi2_contingency(pd.crosstab(a, rng.permutation(b)))[0] for _ in range(n_perm)])
    return (np.sum(perm >= chi2_obs) + 1) / (n_perm + 1)


# ------------------------------------------------------------------------------------------------ association
@dataclass
class AssociationResult:
    variable_a: str
    variable_b: str
    n: int
    chi2: float
    dof: int
    p_asymptotic: float
    p_permutation: float
    V_Cramer: float
    pct_expected_below_5: float
    n_perm: int
    table: pd.DataFrame = field(repr=False)
    expected: pd.DataFrame = field(repr=False)
    residuals: pd.DataFrame = field(repr=False)

    def summary(self) -> dict:
        """The numbers of the test (without the tables), in the order of the columns of `association_matrix`."""
        return {"variable_a": self.variable_a, "variable_b": self.variable_b, "n": self.n, "chi2": self.chi2,
                "dof": self.dof, "p_asymptotic": self.p_asymptotic, "p_permutation": self.p_permutation,
                "V_Cramer": self.V_Cramer, "pct_expected_below_5": self.pct_expected_below_5}

    def table_text(self) -> str:
        """The crosstab in one line: 'row: col=n, col=n; ...'."""
        return "; ".join(f"{i}: " + ", ".join(f"{c}={v}" for c, v in row.items())
                         for i, row in self.table.iterrows())


def association(a: pd.Series, b: pd.Series, n_perm: int = 10_000, seed: int = 42, yates_correction: bool = True,
               progress: Callable[[int, int], None] | None = None, warning_list: list | None = None) -> AssociationResult:
    """χ² between two categorical variables, with the permutation p-value (permuting `b`) and Cramér's V.

    Pairs with a missing value are left out of the test (`dropna`). Cramér's V uses the χ² without the continuity
    correction. With a single category in one of the variables, the test does not apply (NaN results, with a warning).
    """
    from scipy.stats import chi2_contingency, contingency
    name_a = str(a.name) if a.name is not None else "a"
    name_b = str(b.name) if b.name is not None else "b"
    d = pd.concat([a.rename("a"), b.rename("b")], axis=1).dropna()
    tab = pd.crosstab(d["a"], d["b"])
    tab.index.name, tab.columns.name = name_a, name_b
    empty = pd.DataFrame(index=tab.index, columns=tab.columns, dtype=float)
    if min(tab.shape) < 2:
        warn("warning.degenerate_association", warning_list, a=name_a, b=name_b)
        return AssociationResult(name_a, name_b, len(d), np.nan, 0, np.nan, np.nan, np.nan, np.nan, n_perm,
                                   tab, empty, empty)
    chi2, p_asymp, dof, expected = chi2_contingency(tab, correction=yates_correction)
    va = d["a"].to_numpy(dtype=object)
    vb = d["b"].to_numpy(dtype=object)
    p_perm = chi2_permutation(va, vb, chi2, n_perm=n_perm, seed=seed, yates_correction=yates_correction,
                             progress=progress) if n_perm > 0 else np.nan
    return AssociationResult(
        variable_a=name_a, variable_b=name_b, n=len(d), chi2=float(chi2), dof=int(dof), p_asymptotic=float(p_asymp),
        p_permutation=float(p_perm), V_Cramer=float(contingency.association(tab, method="cramer")),
        pct_expected_below_5=float(100 * np.mean(expected < 5)), n_perm=n_perm, table=tab,
        expected=pd.DataFrame(expected, index=tab.index, columns=tab.columns), residuals=adjusted_residuals(tab))


def association_matrix(data: pd.DataFrame, pairs: list[tuple[str, str]] | None = None, n_perm: int = 10_000,
                       seed: int = 42, actives: list[str] | None = None, threshold: float = REDUNDANCY_THRESHOLD,
                       progress: Callable[[int, int], None] | None = None,
                       warning_list: list | None = None) -> pd.DataFrame:
    """Association test for each pair of variables (every pair if `pairs` is None).

    Warns (without stopping the analysis) when two active variables have a Cramér's V above `threshold`: they measure
    almost the same thing and weigh twice in the construction of the axes.
    """
    pairs = list(pairs) if pairs is not None else list(combinations(data.columns, 2))
    rows = []
    for i, (a, b) in enumerate(pairs):
        r = association(data[a], data[b], n_perm=n_perm, seed=seed, warning_list=warning_list)
        rows.append({**r.summary(), "table": r.table_text()})
        if progress is not None:
            progress(i + 1, len(pairs))
    tab = pd.DataFrame(rows)
    if actives is not None and len(tab):
        actives = set(actives)
        redundant = tab[tab["variable_a"].isin(actives) & tab["variable_b"].isin(actives) & (tab["V_Cramer"] > threshold)]
        for _, row in redundant.iterrows():
            warn("warning.redundancy", warning_list, a=row["variable_a"], b=row["variable_b"],
                   v=f"{row['V_Cramer']:.2f}", threshold=threshold)
    return tab


def v_matrix(table: pd.DataFrame, value: str = "V_Cramer") -> pd.DataFrame:
    """Square (symmetric) matrix of `value` from the long table of `association_matrix`."""
    names = list(dict.fromkeys(list(table["variable_a"]) + list(table["variable_b"])))
    m = pd.DataFrame(np.nan, index=names, columns=names)
    for _, row in table.iterrows():
        m.loc[row["variable_a"], row["variable_b"]] = m.loc[row["variable_b"], row["variable_a"]] = row[value]
    if value == "V_Cramer":
        for name in names:
            m.loc[name, name] = 1.0
    return m


def cluster_x_variables(clusters: pd.Series, data: pd.DataFrame, n_perm: int = 10_000, seed: int = 42,
                       warning_list: list | None = None) -> pd.DataFrame:
    """Association between the clusters and each variable of `data`."""
    clusters = clusters.rename(clusters.name or "cluster")
    return pd.DataFrame([{**association(clusters, data[v].reindex(clusters.index), n_perm=n_perm, seed=seed,
                                       warning_list=warning_list).summary()} for v in data.columns])


def circularity_test(X: pd.DataFrame, variable: str, n_clusters: int, n_axes: int | None = None,
                        consolidate: bool = True, mca_params: dict | None = None, n_perm: int = 20_000,
                        seed: int = 42, clusters_with: pd.Series | None = None,
                        warning_list: list | None = None, hac_method: str = "ward") -> pd.DataFrame:
    """Association between the clusters and an active variable, with the variable inside ('with') and outside
    ('without') the model.

    If the association only exists when the variable helps build the space, it is partly circular: the clusters were
    formed by it too. `clusters_with` passes the partition already obtained with the full model.
    """
    from .mca import ModernMCA

    mca_params = mca_params or {}
    if clusters_with is None:
        clusters_with = ModernMCA(**mca_params).fit(X).hierarchical_clustering(n_clusters, n_axes, consolidate,
                                                                                 method=hac_method)
    without = ModernMCA(**mca_params).fit(X.drop(columns=[variable]))
    clusters_without = without.hierarchical_clustering(n_clusters, n_axes, consolidate, method=hac_method)
    rows = {}
    for name, c in (("with", clusters_with), ("without", clusters_without)):
        r = association(c, X[variable].reindex(c.index), n_perm=n_perm, seed=seed, warning_list=warning_list)
        rows[name] = {k: v for k, v in r.summary().items() if k not in ("variable_a", "variable_b")}
    return pd.DataFrame(rows).T.rename_axis("model")


# -------------------------------------------------------------------------------------- numeric supplementary
def _permutations(x: np.ndarray, n_perm: int, seed):
    """Blocks of permuted `x`: `x[rng.permutation(len(x))]` at each permutation, with `default_rng(seed)`."""
    for block in index_blocks(len(x), n_perm, seed):
        yield x[block]


def kruskal_wallis(clusters: pd.Series, x: pd.Series, n_perm: int = 10_000, seed: int = 42) -> dict:
    """Kruskal-Wallis (H) of a numeric variable across the clusters, with the asymptotic and the permutation p-value.

    The permutation shuffles the values of `x` among the individuals (H ≥ observed counts in favour of the null
    hypothesis).
    """
    from scipy.stats import kruskal, rankdata
    d = pd.concat([clusters.rename("g"), pd.to_numeric(x, errors="coerce").rename("x")], axis=1).dropna()
    groups = [g["x"].to_numpy() for _, g in d.groupby("g")]
    if len(groups) < 2 or len(d) < 3:
        return {"n": len(d), "H": np.nan, "dof": len(groups) - 1, "p_asymptotic": np.nan, "p_permutation": np.nan}
    if d["x"].nunique() < 2:
        return {"n": len(d), "H": np.nan, "dof": len(groups) - 1, "p_asymptotic": np.nan, "p_permutation": np.nan}
    H, p = kruskal(*groups)
    _, cg = _codes(d["g"].to_numpy(dtype=object))
    k = cg.max() + 1
    n_g = np.bincount(cg, minlength=k)
    ranks = rankdata(d["x"].to_numpy())
    N = len(ranks)
    t = np.unique(ranks, return_counts=True)[1]
    correction = 1 - np.sum(t ** 3 - t) / (N ** 3 - N)

    def h(sums):
        return (12 / (N * (N + 1)) * np.sum(sums ** 2 / n_g, axis=-1) - 3 * (N + 1)) / correction

    H_obs = h(np.bincount(cg, weights=ranks, minlength=k))
    largest = 0
    for block in _permutations(ranks, n_perm, seed):
        m = len(block)
        keys = cg[None, :] + (np.arange(m) * k)[:, None]
        sums = np.bincount(keys.ravel(), weights=block.ravel(), minlength=m * k).reshape(m, k)
        largest += int(np.sum(h(sums) >= H_obs - 1e-12 * abs(H_obs)))
    return {"n": N, "H": float(H), "dof": k - 1, "p_asymptotic": float(p),
            "p_permutation": (largest + 1) / (n_perm + 1) if n_perm > 0 else np.nan}


def _standard(Y: np.ndarray) -> np.ndarray:
    """Columns with mean 0 and sum of squares 1: the product of two of them is Pearson's r."""
    Y = Y - Y.mean(axis=0)
    return Y / np.sqrt((Y ** 2).sum(axis=0))


def axis_correlations(coordinates: pd.DataFrame, x: pd.Series, n_perm: int = 10_000, seed: int = 42) -> pd.DataFrame:
    """Pearson and Spearman correlation between a numeric variable and the coordinates on each axis.

    Asymptotic p-values (scipy) and permutation ones (two-sided: |permuted r| ≥ |observed r|).
    """
    from scipy.stats import pearsonr, rankdata, spearmanr
    d = pd.concat([coordinates, pd.to_numeric(x, errors="coerce").rename("__x__")], axis=1).dropna()
    xv = d.pop("__x__").to_numpy(dtype=float)
    F = d.to_numpy(dtype=float)
    observed = {axis: (pearsonr(F[:, k], xv), spearmanr(F[:, k], xv)) for k, axis in enumerate(d.columns)}
    r, rho = (np.array([abs(both[i][0]) for both in observed.values()]) for i in (0, 1))
    largest_r = largest_rho = np.zeros(F.shape[1], dtype=int)
    with np.errstate(invalid="ignore", divide="ignore"):  # a constant axis has no correlation
        axes, axes_ranks = _standard(F), _standard(rankdata(F, axis=0))
        values, ranks = _standard(xv[:, None])[:, 0], _standard(rankdata(xv)[:, None])[:, 0]
    for block in index_blocks(len(xv), n_perm, seed):  # the same permutations for every axis
        largest_r = largest_r + (np.abs(values[block] @ axes) >= r - 1e-12).sum(axis=0)
        largest_rho = largest_rho + (np.abs(ranks[block] @ axes_ranks) >= rho - 1e-12).sum(axis=0)
    rows = {}
    for k, (axis, ((r_k, p_r), (rho_k, p_rho))) in enumerate(observed.items()):
        rows[axis] = {"n": len(xv), "pearson_r": float(r_k), "pearson_p_asymptotic": float(p_r),
                      "pearson_p_permutation": (int(largest_r[k]) + 1) / (n_perm + 1),
                      "spearman_rho": float(rho_k), "spearman_p_asymptotic": float(p_rho),
                      "spearman_p_permutation": (int(largest_rho[k]) + 1) / (n_perm + 1)}
    return pd.DataFrame(rows).T
