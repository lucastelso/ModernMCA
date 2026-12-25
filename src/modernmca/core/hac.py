"""Ascending hierarchical clustering (Ward) on the MCA coordinates, consolidation and characterization of clusters.

* `ward_hac`: Ward tree (scipy), cut into k clusters (`fcluster`), optional consolidation (each individual moves to
  the cluster with the nearest centre, until stable), heights and inertia gains of each merge, jumps and the k
  suggested by the largest jump, between-cluster inertia.
* `characterize_clusters`: over- and under-represented categories in each cluster, by the hypergeometric test value
  (Lebart; Morineau; Piron, 1995).
* `typical_and_atypical`: distance of each individual to the centre of its own cluster and to the centre of the
  nearest cluster.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .inputs import category_name
from .messages import MCAError, warn


@dataclass
class HACResult:
    """Result of the clustering. Heights and gains go from the last merge to the first."""

    clusters: pd.Series
    cut_clusters: pd.Series
    linkage: np.ndarray
    n_axes: int
    heights: np.ndarray
    inertia_gains: np.ndarray
    jumps: pd.Series
    k_suggested: int
    total_inertia: float
    between_inertia: float
    consolidation_iterations: int
    converged: bool
    #: mixed clustering: k-means group of each individual (the leaves of the tree are the groups) and the size of each group
    groups: np.ndarray | None = None
    group_sizes: np.ndarray | None = None

    @property
    def mixed(self) -> bool:
        return self.groups is not None

    @property
    def pct_between_inertia(self) -> float:
        return 100 * self.between_inertia / self.total_inertia if self.total_inertia > 0 else np.nan

    @property
    def n_clusters(self) -> int:
        return int(self.clusters.nunique())

    def table_merges(self) -> pd.DataFrame:
        """One row per merge (from the last to the first): number of clusters after the merge, height (Ward, scipy),
        inertia gain Δ = h²/(2N) and its share (%) of the total inertia."""
        n = len(self.heights)
        return pd.DataFrame({
            "n_clusters_after": np.arange(1, n + 1),
            "height": self.heights,
            "inertia_gain": self.inertia_gains,
            "pct_inertia_gain": 100 * self.inertia_gains / self.total_inertia,
        }, index=pd.RangeIndex(1, n + 1, name="merge"))

    def summary(self, names: Mapping | None = None, n_heights: int = 5) -> pd.Series:
        """Axes used, % of between-cluster inertia, size of each cluster and the last merge heights."""
        cont = self.clusters.value_counts().sort_index()
        return pd.Series({
            "axes_used": self.n_axes,
            "pct_between_cluster_inertia": self.pct_between_inertia,
            "k_suggested": self.k_suggested,
            **{f"n_{(names or {}).get(c, c)}": int(v) for c, v in cont.items()},
            **{f"merge_height_{i + 1}": h for i, h in enumerate(self.heights[:n_heights])},
        }, name="value")


def between_cluster_inertia(F: np.ndarray, labels: np.ndarray) -> tuple[float, float]:
    """(total inertia, between-cluster inertia) of the cloud F with weights 1/N."""
    F = np.asarray(F, dtype=float)
    N = F.shape[0]
    center = F.mean(axis=0)
    total = ((F - center) ** 2).sum() / N
    between = sum((labels == g).sum() * ((F[labels == g].mean(axis=0) - center) ** 2).sum()
                for g in np.unique(labels)) / N
    return float(total), float(between)


def height_jumps(heights_desc: np.ndarray, k_max: int = 6) -> pd.Series:
    """Height jump that defines k clusters: h(merge from k to k−1) − h(merge from k+1 to k), for k = 2..k_max."""
    k_max = min(k_max, len(heights_desc))
    return pd.Series({k: heights_desc[k - 2] - heights_desc[k - 1] for k in range(2, k_max + 1)}, name="jump",
                     dtype=float)


def _nearest(F: np.ndarray, centers: np.ndarray, block: int = 4096) -> np.ndarray:
    """Position of the centre nearest to each row; the first one if there is a tie."""
    return np.concatenate([((F[i:i + block, None, :] - centers[None]) ** 2).sum(axis=-1).argmin(axis=1)
                           for i in range(0, len(F), block)])


def ward_hac(F, n_clusters: int = 3, consolidate: bool = False, max_iter: int = 100, k_max: int = 6,
             index=None, warning_list: list | None = None, Z: np.ndarray | None = None) -> HACResult:
    """Ward clustering of the rows of `F` (coordinates on the chosen axes), cut into `n_clusters`.

    The algorithm (scipy's Ward linkage, `fcluster` with 'maxclust' and the consolidation loop) is the same as in the
    original code, to reproduce the partitions already published; `max_iter` only bounds the loop. `Z` (optional) is
    the linkage already computed for the same `F` (it avoids redoing it when only the cut changes).
    """
    from scipy.cluster.hierarchy import fcluster, linkage
    if index is None and isinstance(F, (pd.DataFrame, pd.Series)):
        index = F.index
    Fk = np.asarray(F, dtype=float)
    if Fk.ndim == 1:
        Fk = Fk[:, None]
    N = Fk.shape[0]
    if N < 2:
        raise MCAError("error.few_individuals", n=N)
    n_clusters = int(n_clusters)
    if not 1 <= n_clusters <= N:
        raise MCAError("error.n_clusters", k=n_clusters, n=N)
    index = pd.RangeIndex(N) if index is None else pd.Index(index)

    if Z is None:
        Z = linkage(Fk, method="ward")
    labels = fcluster(Z, t=n_clusters, criterion="maxclust")
    cut = labels.copy()
    iterations, converged = 0, True
    if consolidate:
        converged = False
        while iterations < max_iter:
            groups = np.unique(labels)
            centers = np.array([Fk[labels == g].mean(axis=0) for g in groups])
            new = groups[_nearest(Fk, centers)]
            iterations += 1
            if (new == labels).all():
                converged = True
                break
            labels = new
        if not converged:
            warn("warning.consolidation_not_converged", warning_list, max_iter=max_iter)
    if len(np.unique(labels)) < len(np.unique(cut)):
        warn("warning.cluster_emptied", warning_list, before=len(np.unique(cut)), after=len(np.unique(labels)))

    heights = Z[::-1, 2].copy()
    total, between = between_cluster_inertia(Fk, labels)
    jumps = height_jumps(heights, k_max)
    return HACResult(
        clusters=pd.Series(labels, index=index, name="cluster"),
        cut_clusters=pd.Series(cut, index=index, name="cluster"),
        linkage=Z, n_axes=Fk.shape[1], heights=heights, inertia_gains=heights ** 2 / (2 * N),
        jumps=jumps, k_suggested=int(jumps.idxmax()) if len(jumps) else 1,
        total_inertia=total, between_inertia=between, consolidation_iterations=iterations, converged=converged)


def weighted_ward(centers: np.ndarray, sizes: np.ndarray) -> np.ndarray:
    """Ward linkage (scipy format) of groups with a centre and a size: the distance between two groups is
    √(2·n_a·n_b/(n_a+n_b))·‖c_a − c_b‖, the same as scipy's Ward (with sizes 1 it gives the same tree). The 4th column
    counts the leaves (groups) of each merge, as scipy requires; the sizes only enter the distances."""
    C = np.asarray(centers, dtype=float).copy()
    n = np.asarray(sizes, dtype=float).copy()
    m = len(C)
    if m < 2:
        return np.empty((0, 4))
    ids = np.arange(m)
    leaves = np.ones(m)
    active = np.ones(m, dtype=bool)
    D = (n[:, None] * n[None, :] / (n[:, None] + n[None, :])) * ((C[:, None, :] - C[None, :, :]) ** 2).sum(-1)
    np.fill_diagonal(D, np.inf)
    Z = np.empty((m - 1, 4))
    proximo = m
    for step in range(m - 1):
        i, j = divmod(int(np.argmin(D)), m)
        if i > j:
            i, j = j, i
        delta = D[i, j]
        Z[step] = [min(ids[i], ids[j]), max(ids[i], ids[j]), np.sqrt(2 * delta), leaves[i] + leaves[j]]
        C[i] = (n[i] * C[i] + n[j] * C[j]) / (n[i] + n[j])
        n[i] += n[j]
        leaves[i] += leaves[j]
        ids[i] = proximo
        proximo += 1
        active[j] = False
        D[j, :] = D[:, j] = np.inf
        row = (n[i] * n / (n[i] + n)) * ((C - C[i]) ** 2).sum(axis=1)
        row[~active] = np.inf
        row[i] = np.inf
        D[i, :] = D[:, i] = row
    return Z


def _kmeans_plus_plus(X: np.ndarray, k: int, rng: np.random.Generator) -> np.ndarray:
    """Initial centres of k-means++ (Arthur; Vassilvitskii, 2007), with the smallest distance of each point updated at
    each new centre (cost proportional to k·N)."""
    N = len(X)
    centers = [X[int(rng.integers(N))]]
    d2 = ((X - centers[0]) ** 2).sum(axis=1)
    for _ in range(1, k):
        total = d2.sum()
        i = int(rng.integers(N)) if total <= 0 else int(rng.choice(N, p=d2 / total))
        centers.append(X[i])
        d2 = np.minimum(d2, ((X - X[i]) ** 2).sum(axis=1))
    return np.vstack(centers)


def mixed_hac(F, n_clusters: int = 3, consolidate: bool = False, max_iter: int = 100, k_max: int = 6, index=None,
              warning_list: list | None = None, n_groups: int = 300, seed: int = 42) -> HACResult:
    """Mixed clustering, for many individuals: k-means into `n_groups` groups (`default_rng(seed)`), weighted Ward on the
    centres of the groups (the leaves of the tree) and the cut into `n_clusters`. Memory grows with the number of
    groups, not with the number of individuals. The (optional) consolidation moves each individual to the nearest
    cluster centre."""
    from scipy.cluster.hierarchy import fcluster
    from scipy.cluster.vq import kmeans2

    if index is None and isinstance(F, (pd.DataFrame, pd.Series)):
        index = F.index
    Fk = np.asarray(F, dtype=float)
    if Fk.ndim == 1:
        Fk = Fk[:, None]
    N = Fk.shape[0]
    if N < 2:
        raise MCAError("error.few_individuals", n=N)
    n_clusters = int(n_clusters)
    if not 1 <= n_clusters <= N:
        raise MCAError("error.n_clusters", k=n_clusters, n=N)
    index = pd.RangeIndex(N) if index is None else pd.Index(index)
    rng = np.random.default_rng(seed)
    initial = _kmeans_plus_plus(Fk, min(int(n_groups), N), rng)
    _, km_labels = kmeans2(Fk, initial, minit="matrix", seed=rng)
    used, groups = np.unique(km_labels, return_inverse=True)
    sizes = np.bincount(groups)
    centers = np.vstack([Fk[groups == g].mean(axis=0) for g in range(len(used))])
    Z = weighted_ward(centers, sizes)
    k_effective = min(n_clusters, len(used))
    labels = fcluster(Z, t=k_effective, criterion="maxclust")[groups] if len(used) > 1 else np.ones(N, int)
    cut = labels.copy()
    iterations, converged = 0, True
    if consolidate:
        converged = False
        while iterations < max_iter:
            clusters_ord = np.unique(labels)
            C = np.vstack([Fk[labels == g].mean(axis=0) for g in clusters_ord])
            new = clusters_ord[np.argmin(((Fk[:, None, :] - C[None, :, :]) ** 2).sum(-1), axis=1)]
            iterations += 1
            if (new == labels).all():
                converged = True
                break
            labels = new
        if not converged:
            warn("warning.consolidation_not_converged", warning_list, max_iter=max_iter)
    if len(np.unique(labels)) < len(np.unique(cut)):
        warn("warning.cluster_emptied", warning_list, before=len(np.unique(cut)), after=len(np.unique(labels)))
    heights = Z[::-1, 2].copy()
    total, between = between_cluster_inertia(Fk, labels)
    jumps = height_jumps(heights, k_max)
    return HACResult(
        clusters=pd.Series(labels, index=index, name="cluster"),
        cut_clusters=pd.Series(cut, index=index, name="cluster"),
        linkage=Z, n_axes=Fk.shape[1], heights=heights, inertia_gains=heights ** 2 / (2 * N),
        jumps=jumps, k_suggested=int(jumps.idxmax()) if len(jumps) else 1,
        total_inertia=total, between_inertia=between, consolidation_iterations=iterations, converged=converged,
        groups=groups, group_sizes=sizes)


CHARACTERIZATION_COLUMNS = ["cluster", "kind", "variable", "category", "label", "n_cluster", "n_in_cluster",
                          "pct_in_cluster", "pct_overall", "v_test", "p_value"]


def characterize_clusters(clusters: pd.Series, actives: pd.DataFrame, supplementary: pd.DataFrame | None = None,
                         labels: Mapping[str, str] | None = None) -> pd.DataFrame:
    """Over- and under-represented categories in each cluster (hypergeometric test value).

    For category j and cluster k, with n_j individuals in the category, n_k in the cluster and n_kj in both, among
    the n individuals with a value in the variable: v = (n_kj − n_k n_j / n) / sd, where sd² = n_k (n − n_k)/(n − 1)
    · (n_j/n)(1 − n_j/n) is the hypergeometric variance. |v| ≥ 2 is the usual reference. `p_value` is the exact
    hypergeometric probability (one-sided, in the direction of the deviation).

    The counts come from one crosstab per variable and the arithmetic is vectorized, with the same operations (in
    the same order) as the cell-by-cell computation.
    """
    from scipy.stats import hypergeom
    labels = labels or {}
    cluster_order = sorted(clusters.unique())
    parts = []
    for kind, base in (("active", actives), ("supplementary", supplementary)):
        if base is None:
            continue
        base = base.reindex(clusters.index)
        for var in base.columns:
            valid = base[var].dropna()
            n_val = len(valid)
            if n_val == 0:
                continue
            cont = pd.crosstab(clusters.loc[valid.index], valid).reindex(index=cluster_order, fill_value=0)
            # output rows in the order category → cluster, as in the original loop
            nkj = cont.to_numpy(dtype=np.int64).T  # categories × clusters
            nj = nkj.sum(axis=1, keepdims=True)
            nk = nkj.sum(axis=0, keepdims=True)
            nj, nk = np.broadcast_to(nj, nkj.shape), np.broadcast_to(nk, nkj.shape)
            esp = nk * nj / n_val
            if n_val > 1:
                var_h = nk * (n_val - nk) / (n_val - 1) * (nj / n_val) * (1 - nj / n_val)
            else:
                var_h = np.zeros(nkj.shape)
            with np.errstate(invalid="ignore", divide="ignore"):
                vt = np.where(var_h > 0, (nkj - esp) / np.sqrt(np.where(var_h > 0, var_h, 1.0)), 0.0)
                pct = np.where(nk > 0, 100 * nkj / np.where(nk > 0, nk, 1), np.nan)
            above = nkj >= esp
            p = np.where(above, hypergeom.sf(nkj - 1, n_val, nj, nk), hypergeom.cdf(nkj, n_val, nj, nk))
            cats = [category_name(var, c) for c in cont.columns]
            n_cat, n_cl = nkj.shape
            parts.append(pd.DataFrame({
                "cluster": np.tile(np.asarray(cluster_order, dtype=object), n_cat),
                "kind": kind, "variable": var,
                "category": np.repeat(np.asarray(cats, dtype=object), n_cl),
                "label": np.repeat(np.asarray([labels.get(c, c) for c in cats], dtype=object), n_cl),
                "n_cluster": nk.ravel(), "n_in_cluster": nkj.ravel(), "pct_in_cluster": pct.ravel(),
                "pct_overall": (100 * nj / n_val).ravel(), "v_test": vt.ravel(), "p_value": p.ravel().astype(float)}))
    if not parts:
        return pd.DataFrame(columns=CHARACTERIZATION_COLUMNS)
    tab = pd.concat(parts, ignore_index=True)
    tab["cluster"] = tab["cluster"].infer_objects()
    return tab.sort_values(["cluster", "v_test"], ascending=[True, False], kind="stable")


def typical_and_atypical(F: pd.DataFrame, clusters: pd.Series, coordinates: pd.DataFrame | None = None) -> pd.DataFrame:
    """Distance of each individual to the centre of its cluster and to the centre of the nearest cluster (on the axes of
    `F`).

    `ratio` = own / nearest: close to 0, a typical individual; close to 1 or above, an individual on the border
    (atypical). `coordinates` (optional) is joined to the table, for example the coordinates in the plane 1×2.
    """
    F = F.loc[clusters.index]
    centers = F.groupby(clusters).mean()
    X, C = F.to_numpy(), centers.to_numpy()
    pos = centers.index.get_indexer(clusters.to_numpy())
    norm = np.linalg.norm
    own = [norm(X[i] - C[pos[i]]) for i in range(len(X))]
    other = [min((norm(X[i] - C[j]) for j in range(len(C)) if j != pos[i]), default=np.nan) for i in range(len(X))]
    dist = pd.DataFrame({"cluster": clusters, "dist_own_center": own, "dist_nearest_other_center": other},
                        index=F.index)
    dist["ratio"] = dist["dist_own_center"] / dist["dist_nearest_other_center"]
    if coordinates is not None:
        dist = dist.join(coordinates)
    return dist.sort_values(["cluster", "dist_own_center"], kind="stable")


def cluster_profiles(clusters: pd.Series, data: pd.DataFrame) -> pd.DataFrame:
    """Counts of each category in each cluster (one crosstab per variable, side by side)."""
    return pd.concat({v: pd.crosstab(clusters, data[v].reindex(clusters.index)) for v in data.columns}, axis=1)
