"""Supplementary (illustrative) elements: categorical variables, weighted categories and individuals.

The supplementary elements are placed in the space already built by the active variables, without taking part in the
computation of the axes.
"""
from __future__ import annotations

from typing import Callable, Optional

import numpy as np
import pandas as pd

from .inputs import category_name, policies_by_variable
from .messages import MCAError, warn


def _align(model, df: pd.DataFrame, name: str) -> pd.DataFrame:
    """Rows of `df` in the order of the model's individuals (absent ones become missing, with a warning)."""
    index = model._row_index()
    missing = index.difference(df.index)
    if len(missing):
        if len(missing) == len(index):
            raise MCAError("error.supplementary_index", table=name)
        warn("warning.supplementary_without_rows", model.warnings_, table=name, n=len(missing),
               rows=[str(i) for i in missing[:10]])
    return df.reindex(index)


def project_categorical(model, df_sup: pd.DataFrame, n: Optional[int] = None) -> pd.DataFrame:
    """Projects supplementary categorical variables.

    For each category: coordinate on the scale of the active categories (mean point / √λ), mean point in the cloud of
    individuals, count and test value v = coord · sqrt(n_k (N−1) / (N − n_k)), with N = number of individuals.
    Missing values do not form a category (individuals without a value stay out of every category of the variable).
    """
    n = model._dims(n)
    F = model.F_[:, :n]
    lam = model.eigenvalues_raw_[:n]
    N = F.shape[0]
    df_sup = _align(model, df_sup, "categorical")
    rows = []
    for var in df_sup.columns:
        column = df_sup[var]
        for cat in pd.unique(column.dropna()):
            mask = (column == cat).to_numpy(dtype=bool)
            n_k = mask.sum()
            mean_point = F[mask].mean(axis=0)
            coord = mean_point / np.sqrt(lam)
            vtest = coord * np.sqrt(n_k * (N - 1) / max(N - n_k, 1e-12))
            row = {"variable": var, "category": category_name(var, cat), "n": n_k}
            for i in range(n):
                row[f"Dim {i + 1}"] = coord[i]
                row[f"Mean point {i + 1}"] = mean_point[i]
                row[f"v.test {i + 1}"] = vtest[i]
            rows.append(row)
    if not rows:
        raise MCAError("error.no_supplementary_categories")
    return pd.DataFrame(rows).set_index("category")


def project_weighted(model, W: pd.DataFrame, n: Optional[int] = None, n_perm: int = 10_000, seed: int = 42,
                        progress: Callable[[int, int], None] | None = None) -> pd.DataFrame:
    """Projects weighted supplementary categories (weighted barycenters of the individuals).

    `W` has the individuals in rows and the categories in columns (e.g. number of clients of each cluster in each
    individual). The coordinate of each category is the barycenter of the individuals weighted by W, divided by √λ.

    Permutation test: the rows of W are shuffled among the individuals (each profile of weights stays intact, but
    detached from its position in the space). The p-value is (number of permutations with a distance to the origin,
    in the plane of the `n` axes, greater than or equal to the observed one + 1) / (n_perm + 1); likewise axis by axis,
    with |coordinate|. The sequence of `rng.permutation` is the original code's (regression against the thesis).
    """
    n = model._dims(n)
    F = model.F_[:, :n]
    lam = model.eigenvalues_raw_[:n]
    W = _align(model, W, "weighted").astype(float)
    if W.isna().any().any():
        warn("warning.missing_weights", model.warnings_, n=int(W.isna().sum().sum()))
        W = W.fillna(0.0)
    if (W.to_numpy() < 0).any():
        raise MCAError("error.negative_weights")
    empty = [c for c in W.columns if W[c].sum() == 0]
    if empty:
        warn("warning.empty_column", model.warnings_, columns=[str(c) for c in empty])
        W = W.drop(columns=empty)
    Wv = W.to_numpy()
    weights = Wv.sum(axis=0)

    def barycenters(Wm):
        return (Wm.T @ F) / Wm.sum(axis=0)[:, None]

    obs = barycenters(Wv)
    dist_obs = np.sqrt(np.sum((obs / np.sqrt(lam)) ** 2, axis=1))
    rng = np.random.default_rng(seed)
    largest = np.zeros(Wv.shape[1])
    largest_on_axis = np.zeros((Wv.shape[1], n))
    step = max(1, n_perm // 100)
    for it in range(n_perm):
        Wp = Wv[rng.permutation(Wv.shape[0])]
        perm = barycenters(Wp) / np.sqrt(lam)
        largest += np.sqrt(np.sum(perm ** 2, axis=1)) >= dist_obs - 1e-12
        largest_on_axis += np.abs(perm) >= np.abs(obs / np.sqrt(lam)) - 1e-12
        if progress is not None and (it + 1) % step == 0:
            progress(it + 1, n_perm)

    tab = pd.DataFrame(index=W.columns)
    tab["total_weight"] = weights
    for i in range(n):
        tab[f"Dim {i + 1}"] = obs[:, i] / np.sqrt(lam[i])
        tab[f"Mean point {i + 1}"] = obs[:, i]
    tab["plane_distance"] = dist_obs
    tab["p_permutation_plane"] = (largest + 1) / (n_perm + 1)
    for i in range(n):
        tab[f"p_permutation_{i + 1}"] = (largest_on_axis[:, i] + 1) / (n_perm + 1)
    return tab


def project_individuals(model, X, n: Optional[int] = None) -> pd.DataFrame:
    """Coordinates of supplementary individuals by the transition formula.

    f_i = Σ_k (z_ik / Q − c_k) g_k / √λ, summing over the active categories (the term in c_k is zero in the standard
    MCA and centres the projection in the specific one). An unknown category is ignored, with a warning, and the
    division is still by Q. Missing values follow the model's policy ('passive'/'category': category `missing_label`;
    others: ignored).
    """
    model._check()
    if model.fuzzy_:
        raise MCAError("error.fuzzy_transform")
    if isinstance(X, pd.DataFrame):
        df = X
    else:
        values = np.asarray(X, dtype=object)
        if values.ndim != 2 or values.shape[1] != len(model.variables_):
            raise MCAError("error.columns_transform", expected=len(model.variables_))
        df = pd.DataFrame(values, columns=model.variables_)
    missing = [v for v in model.variables_ if v not in df.columns]
    if missing:
        raise MCAError("error.missing_variables", variables=missing)

    n = model._dims(n)
    position = {c: j for j, c in enumerate(model.categories_)}
    policies = policies_by_variable(model.missing, model.variables_)
    Z_new = np.zeros((len(df), len(model.categories_)))
    unknown: dict[str, int] = {}
    n_missing = 0
    for var in model.variables_:
        column = df[var].astype(object)
        if policies[var] in ("passive", "category"):
            column = column.where(column.notna(), model.missing_label)
        for i, value in enumerate(column.to_numpy()):
            if pd.isna(value):
                n_missing += 1
                continue
            j = position.get(category_name(var, value))
            if j is None:
                key = category_name(var, value)
                unknown[key] = unknown.get(key, 0) + 1
                continue
            Z_new[i, j] = 1.0
    if unknown:
        warn("warning.unknown_category", model.warnings_, categories=list(unknown))
    if n_missing:
        warn("warning.missing_ignored", model.warnings_, n=n_missing)

    actives = model.active_mask_
    profiles = Z_new / model.n_variables_ - model.column_masses_
    coords = profiles[:, actives] @ model.G_[actives, :n] / np.sqrt(model.eigenvalues_raw_[:n])
    index = df.index if isinstance(X, pd.DataFrame) else None
    return pd.DataFrame(coords, index=index, columns=[f"Dim {i + 1}" for i in range(n)])
