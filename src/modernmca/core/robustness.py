"""Robustness of the space and of the typology: comparison between models and dropping one active variable at a time.

* `plane_similarity_rv`: RV coefficient (Robert; Escoufier, 1976) and Procrustes similarity between two
  configurations of individuals in a plane, invariant to rotations (useful when λ1 ≈ λ2 and the axes can rotate).
* `tucker_congruence`: Tucker's congruence coefficient, axis by axis.
* `cluster_pairing`: % of individuals that stay in the same cluster, with the clusters paired by the largest overlap
  (`linear_sum_assignment`).
* `drop_each_variable`: redoes the MCA and the clustering without each active variable and measures RV, Procrustes and
  % in the same cluster.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def plane_similarity_rv(A: pd.DataFrame, B: pd.DataFrame) -> dict:
    """RV and Procrustes (1 − disparity) between the first two columns of A and B, on the common individuals."""
    from scipy.spatial import procrustes
    common = A.index.intersection(B.index)
    X = A.loc[common].to_numpy()[:, :2]
    Y = B.loc[common].to_numpy()[:, :2]
    X = X - X.mean(axis=0)
    Y = Y - Y.mean(axis=0)
    # tr(XX'YY') = ‖X'Y‖²: the same coefficient without the N × N matrices, that take minutes with thousands of rows
    rv = np.sum((X.T @ Y) ** 2) / np.sqrt(np.sum((X.T @ X) ** 2) * np.sum((Y.T @ Y) ** 2))
    _, _, disparity = procrustes(X, Y)
    return {"RV": float(rv), "procrustes": float(1 - disparity)}


def tucker_congruence(A: pd.DataFrame, B: pd.DataFrame) -> pd.Series:
    """Tucker's congruence coefficient, axis by axis (insensitive to the sign)."""
    common = A.index.intersection(B.index)
    A, B = A.loc[common].to_numpy(), B.loc[common].to_numpy()
    k = min(A.shape[1], B.shape[1])
    phi = [abs(np.sum(A[:, i] * B[:, i])) / np.sqrt(np.sum(A[:, i] ** 2) * np.sum(B[:, i] ** 2)) for i in range(k)]
    return pd.Series(phi, index=[f"Dim {i + 1}" for i in range(k)], name="tucker_congruence")


def cluster_pairing(reference: pd.Series, other: pd.Series) -> dict:
    """Pairs the clusters of `other` with those of `reference` by the largest overlap and measures the stability.

    Returns `pct_same_cluster`, `map` ({cluster of `other`: reference cluster}) and `changes` (list of
    (individual, reference cluster, paired cluster in the other partition)).
    """
    from scipy.optimize import linear_sum_assignment
    common = other.index.intersection(reference.index)
    tab = pd.crosstab(reference.loc[common], other.loc[common])
    lin, col = linear_sum_assignment(-tab.values)
    pct = 100 * tab.values[lin, col].sum() / len(common)
    mapping = {tab.columns[j]: tab.index[i] for i, j in zip(lin, col)}
    changes = [(i, reference[i], mapping.get(other[i])) for i in common if mapping.get(other[i]) != reference[i]]
    return {"pct_same_cluster": float(pct), "map": mapping, "changes": changes}


def compare_models(reference, clusters_ref: pd.Series | None, other_one, n_clusters: int | None = None,
                     n_axes: int | None = None, consolidate: bool = True, hac_method: str = "ward") -> dict:
    """RV and Procrustes of the plane 1×2 and, if there are reference clusters, the % of individuals in the same
    cluster."""
    res = plane_similarity_rv(reference.row_coordinates(2), other_one.row_coordinates(2))
    if clusters_ref is not None:
        k = n_clusters or int(clusters_ref.nunique())
        clusters = other_one.hierarchical_clustering(n_clusters=k, n_axes=n_axes, consolidate=consolidate,
                                                method=hac_method)
        pair = cluster_pairing(clusters_ref, clusters)
        res.update(pct_same_cluster=pair["pct_same_cluster"], changes=pair["changes"])
    return res


def drop_each_variable(X: pd.DataFrame, mca_params: dict | None = None, clusters_ref: pd.Series | None = None,
                          n_clusters: int | None = None, n_axes: int | None = None, consolidate: bool = True,
                          reference=None, progress=None, hac_method: str = "ward") -> pd.DataFrame:
    """Redoes the MCA (and the clustering, if there is `clusters_ref`) without each active variable, one at a time.

    One row per dropped variable: RV and Procrustes of the plane 1×2 against the full model, % of individuals that
    stay in the same cluster and the list of those that change ('individual: reference cluster → paired cluster').
    """
    from .mca import ModernMCA

    mca_params = mca_params or {}
    reference = reference if reference is not None else ModernMCA(**mca_params).fit(X)
    rows = {}
    for i, var in enumerate(X.columns):
        other_one = ModernMCA(**mca_params).fit(X.drop(columns=[var]))
        res = compare_models(reference, clusters_ref, other_one, n_clusters, n_axes, consolidate, hac_method)
        if "changes" in res:
            res["changes"] = "; ".join(f"{ind}: {before} → {after}" for ind, before, after in res["changes"])
        rows[var] = res
        if progress is not None:
            progress(i + 1, X.shape[1])
    return pd.DataFrame(rows).T.rename_axis("dropped_variable")
