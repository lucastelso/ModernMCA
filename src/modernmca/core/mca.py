"""Multiple Correspondence Analysis (MCA): standard, specific and fuzzy.

The MCA is computed as the Correspondence Analysis of the complete disjunctive table Z (N individuals × K categories of
Q variables). The coordinates use the raw eigenvalues; the inertia rates can use Benzécri's modified rates or
Greenacre's adjusted inertia.

* **Specific MCA** (Le Roux; Rouanet, 2010, ch. 5): the passive categories (for example, the missing values) are left
  out of the computation of the axes, but the frequencies and Q stay those of the complete table. The passive
  categories get coordinates as supplementary ones (mean point of their individuals / √λ). The modified rates use the
  mean of the eigenvalues as threshold (like `GDAtools::modif.rate`); without passive categories the result is the
  standard MCA's.
* **Fuzzy coding** (`fit_fuzzy`; Aşan; Greenacre, 2011): blocks of proportions count as one variable each.

Supplementary elements, clustering, tables and tests live in the modules `supplementary`, `hac`, `tables`,
`robustness` and `stattests`; the methods here delegate to them.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Optional

import numpy as np
import pandas as pd

from ._base import BaseEstimator, TransformerMixin
from .inputs import encode, prepare_variables
from .messages import MCAError, warn

TOL_EIGENVALUE = 1e-12
CORRECTIONS = ("none", "benzecri", "greenacre")
#: Accepted synonyms in `correction` (the raw inertia can also be requested as "raw", "" or None).
CORRECTION_ALIASES = {"raw": "none", "": "none", "benzécri": "benzecri",
                      "bruta": "none", "nenhuma": "none"}  # Portuguese aliases of 0.3.x still accepted


def _as_dataframe(X) -> tuple[pd.DataFrame, bool]:
    if isinstance(X, pd.DataFrame):
        return X, True
    values = np.asarray(X, dtype=object)
    if values.ndim != 2:
        raise MCAError("error.input_2d", file_format=str(values.shape))
    return pd.DataFrame(values, columns=[f"x{i}" for i in range(values.shape[1])]), False


def _dim_names(n: int, prefix: str = "Dim") -> list[str]:
    return [f"{prefix} {i + 1}" for i in range(n)]


class ModernMCA(BaseEstimator, TransformerMixin):
    """MCA with a scikit-learn interface.

    Parameters
    ----------
    n_components : int
        Number of axes returned by default by the output methods. The computations use every non-trivial axis
        (`n_dims_`), and all of them are available (e.g. the plane 3×4).
    correction : {'none', 'benzecri', 'greenacre'}
        Correction of the rates in `explained_variance_ratio_`. With fuzzy coding the corrections do not apply (raw
        rate). In the specific MCA there is no Greenacre adjusted inertia: the modified rate is used (with a warning).
    passive_categories : list of category names (`f"{variable}_{category}"`) or None
        Passive categories (specific MCA).
    missing : {'raise', 'passive', 'category', 'drop'} or {variable: policy}
        Policy for missing values (see `inputs.prepare_variables`).
    missing_label : str
        Name of the category that receives the missing values in the 'passive' and 'category' policies.
    """

    def __init__(self, n_components=2, correction="greenacre", passive_categories=None, missing="raise",
                 missing_label="ND"):
        self.n_components = n_components
        self.correction = correction
        self.passive_categories = passive_categories
        self.missing = missing
        self.missing_label = missing_label

    # --------------------------------------------------------------------- fit
    def _correction(self) -> str:
        correction = str(self.correction).strip().lower()
        correction = CORRECTION_ALIASES.get(correction, correction)
        if correction not in CORRECTIONS:
            raise MCAError("error.correction", correction=self.correction, valid=list(CORRECTIONS))
        return correction

    def fit(self, X, y=None):
        """Fits the MCA from categorical variables (DataFrame or array)."""
        self._correction()
        self.warnings_ = []
        X, is_df = _as_dataframe(X)
        self.feature_names_in_ = np.asarray(X.columns, dtype=object) if is_df else None
        X, missing_passive, excluded = prepare_variables(X, self.missing, self.missing_label, self.warnings_)
        self.variables_ = list(X.columns)
        self.dropped_rows_ = excluded
        self.row_names_ = X.index.tolist() if is_df else None
        Z, categories, variables, levels = encode(X)
        self.levels_ = levels
        self.fuzzy_ = False
        self.fuzzy_blocks_ = []
        return self._fit_indicator(Z, categories, variables, Q=X.shape[1],
                                   passive=self._passive(categories, missing_passive), index=X.index)

    def fit_fuzzy(self, X_crisp: pd.DataFrame, fuzzy_blocks: Mapping[str, pd.DataFrame]):
        """Fits the MCA with disjunctive variables + fuzzy coding blocks.

        `fuzzy_blocks` maps the name of the variable to a DataFrame (same index as `X_crisp`) whose rows are
        non-negative proportions adding up to 1 (e.g. a portfolio of clients by cluster). Each block counts as ONE
        variable, with the same weight as the disjunctive ones. A block column with only zeros is dropped, with a
        warning.
        """
        self._correction()
        self.warnings_ = []
        X, missing_passive, excluded = prepare_variables(X_crisp, self.missing, self.missing_label, self.warnings_)
        self.feature_names_in_ = np.asarray(X.columns, dtype=object)
        self.variables_ = list(X.columns)
        self.dropped_rows_ = excluded
        self.row_names_ = X.index.tolist()
        Z_crisp, categories, variables, levels = encode(X)
        self.levels_ = levels
        categories = list(categories)

        blocks = [Z_crisp]
        for name, block in fuzzy_blocks.items():
            block = block.loc[X.index].astype(float)
            if (block.to_numpy() < 0).any() or block.isna().any().any():
                raise MCAError("error.fuzzy_block_negative", block=name)
            if not np.allclose(block.sum(axis=1).to_numpy(), 1.0):
                raise MCAError("error.fuzzy_block_sum", block=name)
            empty = [c for c in block.columns if block[c].sum() == 0]
            if empty:
                warn("warning.empty_column", self.warnings_, columns=[f"{name}_{c}" for c in empty])
                block = block.drop(columns=empty)
            blocks.append(block.to_numpy())
            categories += [f"{name}_{c}" for c in block.columns]
            variables += [name] * block.shape[1]
        self.fuzzy_ = True
        self.fuzzy_blocks_ = list(fuzzy_blocks)
        Q = X.shape[1] + len(fuzzy_blocks)
        return self._fit_indicator(np.hstack(blocks), np.asarray(categories), variables, Q=Q,
                                   passive=self._passive(np.asarray(categories), missing_passive), index=X.index)

    def _passive(self, categories, extras) -> list[str]:
        requested = list(self.passive_categories or [])
        unknown = [c for c in requested if c not in set(categories)]
        if unknown:
            warn("warning.unknown_passive", self.warnings_, categories=unknown)
        return [c for c in dict.fromkeys(requested + list(extras)) if c in set(categories)]

    def _fit_indicator(self, Z, categories, variables, Q, passive=(), index=None):
        from scipy.linalg import svd
        if Q < 2:
            raise MCAError("error.few_variables", q=Q)
        N, J = Z.shape
        if N < 2:
            raise MCAError("error.few_individuals", n=N)
        self.Z_ = Z
        self.categories_ = np.asarray(categories)
        self.category_variable_ = np.asarray(variables)
        self.n_variables_ = Q
        self.row_index_ = pd.Index(index) if index is not None else pd.RangeIndex(N)
        actives = ~np.isin(self.categories_, list(passive))
        self.active_mask_ = actives
        self.passive_categories_ = list(self.categories_[~actives])
        self.specific_ = bool((~actives).any())
        if not actives.any():
            raise MCAError("error.no_active")

        total_N = np.sum(Z)
        P = Z / total_N
        r = np.sum(P, axis=1)
        c = np.sum(P, axis=0)
        if (r <= 0).any() or (c <= 0).any():
            raise MCAError("error.null_mass")
        self.column_masses_ = c
        self.row_masses_ = r

        expected = np.outer(r, c)
        S = (P - expected) / np.sqrt(expected)
        S_active = S if not self.specific_ else S[:, actives]

        U, s, Vt = svd(S_active, full_matrices=False)
        lambda_raw = s ** 2
        self.eigenvalues_raw_ = lambda_raw.copy()
        self.n_dims_ = int(np.sum(lambda_raw > TOL_EIGENVALUE))
        if self.n_dims_ == 0:
            raise MCAError("error.no_axes")
        self.n_components_ = max(1, min(int(self.n_components), self.n_dims_))

        # Principal coordinates on every non-trivial dimension
        k = self.n_dims_
        self.F_ = U[:, :k] * s[:k] / np.sqrt(r)[:, None]
        G = np.empty((J, k))
        G[actives] = Vt.T[:, :k] * s[:k] / np.sqrt(c[actives])[:, None]
        if self.specific_:
            Zp = Z[:, ~actives]
            G[~actives] = (Zp.T @ self.F_) / Zp.sum(axis=0)[:, None] / s[:k]
        self.G_ = G
        self.U_ = U[:, :k].copy()
        self.V_ = Vt.T[:, :k].copy()  # rows: active categories
        self._compute_rates()
        return self

    def _compute_rates(self):
        lam = self.eigenvalues_raw_
        lam_nt = lam[: self.n_dims_]
        Q = self.n_variables_
        J = self.Z_.shape[1]
        correction = self._correction()
        if self.fuzzy_:
            effective = "none"
        elif self.specific_ and correction == "greenacre":
            warn("warning.greenacre_specific", self.warnings_)
            effective = "benzecri"
        else:
            effective = correction
        # threshold of the modified rates and of the clustering axes: 1/Q (standard) or the mean eigenvalue (specific)
        self.threshold_ = float(np.mean(lam_nt)) if self.specific_ else 1.0 / Q

        if effective in ("benzecri", "greenacre"):
            corr = np.where(lam_nt > self.threshold_, ((Q / (Q - 1.0)) * (lam_nt - self.threshold_)) ** 2, 0.0)
            if effective == "benzecri":
                total = np.sum(corr)
            else:
                total = (Q / (Q - 1.0)) * (np.sum(lam ** 2) - ((J - Q) / (Q ** 2)))
            if total <= 0:
                warn("warning.no_modified_rate", self.warnings_)
                effective, corr, total = "none", lam_nt.copy(), np.sum(lam)
        else:
            corr, total = lam_nt.copy(), np.sum(lam)
        self.correction_effective_ = effective
        self.eigenvalues_corr_ = corr
        self.total_inertia_ = total
        self.explained_variance_ratio_ = corr / total

    # ------------------------------------------------------------- orientation
    def orient(self, references: Mapping[int, tuple[str, int]]):
        """Fixes the direction of the axes by the position of reference categories: {axis (0, 1, ...): (category, +1 or
        -1)}.

        The sign of a factorial axis is arbitrary (the singular value decomposition sets it only up to a sign).
        Fixing it by a reference category keeps the reading of the plane stable across versions of the model.
        """
        self._check()
        cats = list(self.categories_)
        for axis, (category, sign) in references.items():
            axis = int(axis)
            if category not in cats:
                raise MCAError("error.nonexistent_category", category=category)
            if not 0 <= axis < self.n_dims_:
                raise MCAError("error.nonexistent_axis", axis=axis + 1, n=self.n_dims_)
            j = cats.index(category)
            if np.sign(self.G_[j, axis]) != np.sign(sign):
                self._flip_axis(axis)
        return self

    def flip(self, axes: Iterable[int]):
        """Flips the direction of the given axes (0, 1, ...)."""
        self._check()
        for axis in axes:
            if not 0 <= int(axis) < self.n_dims_:
                raise MCAError("error.nonexistent_axis", axis=int(axis) + 1, n=self.n_dims_)
            self._flip_axis(int(axis))
        return self

    def _flip_axis(self, axis: int):
        self.F_[:, axis] *= -1
        self.G_[:, axis] *= -1
        self.U_[:, axis] *= -1
        self.V_[:, axis] *= -1

    # -------------------------------------------------------------- utilities
    def _check(self):
        if not hasattr(self, "F_"):
            raise MCAError("error.not_fitted")

    def _dims(self, n: Optional[int]) -> int:
        self._check()
        return self.n_components_ if n is None else max(1, min(int(n), self.n_dims_))

    def _row_index(self):
        return self.row_index_

    @property
    def n_individuals_(self) -> int:
        return self.F_.shape[0]

    @property
    def category_counts_(self) -> np.ndarray:
        """Count (n) of each category (sum of the column of Z)."""
        return self.Z_.sum(axis=0)

    # ------------------------------------------------------------------ outputs
    def row_coordinates(self, n: Optional[int] = None) -> pd.DataFrame:
        """Principal coordinates of the individuals (columns 'Dim 1', 'Dim 2', ...)."""
        n = self._dims(n)
        return pd.DataFrame(self.F_[:, :n], index=self._row_index(), columns=_dim_names(n))

    def column_coordinates(self, n: Optional[int] = None) -> pd.DataFrame:
        """Principal coordinates of the categories (the passive ones as supplementary)."""
        n = self._dims(n)
        return pd.DataFrame(self.G_[:, :n], index=self.categories_, columns=_dim_names(n))

    def get_row_stats(self) -> pd.DataFrame:
        """Old alias: coordinates of the individuals on the `n_components_` axes, with the rate in the axis name."""
        n = self._dims(None)
        cols = [f"Dim {i + 1} ({self.explained_variance_ratio_[i] * 100:.1f}%)" for i in range(n)]
        return pd.DataFrame(self.F_[:, :n], index=self._row_index(), columns=cols)

    def get_column_stats(self) -> tuple[pd.DataFrame, pd.DataFrame]:
        """Old alias: (category coordinates, contributions in %) on the `n_components_` axes."""
        return self.column_coordinates(), self.column_contributions()

    def eigenvalues_table(self) -> pd.DataFrame:
        """Raw eigenvalues, raw % and Benzécri's and Greenacre's modified rates (every non-trivial axis)."""
        self._check()
        lam = self.eigenvalues_raw_[: self.n_dims_]
        Q = self.n_variables_
        J = self.Z_.shape[1]
        tab = pd.DataFrame({"eigenvalue": lam, "pct_raw": 100 * lam / lam.sum()}, index=_dim_names(len(lam)))
        if not self.fuzzy_:
            corr = np.where(lam > self.threshold_, ((Q / (Q - 1.0)) * (lam - self.threshold_)) ** 2, 0.0)
            total = corr.sum()
            tab["pct_benzecri"] = 100 * corr / total if total > 0 else np.nan
            if not self.specific_:
                greenacre_total = (Q / (Q - 1.0)) * (np.sum(self.eigenvalues_raw_ ** 2) - (J - Q) / Q ** 2)
                tab["pct_greenacre"] = 100 * corr / greenacre_total
            tab["pct_benzecri_cum"] = tab["pct_benzecri"].cumsum()
            if not self.specific_:
                tab["pct_greenacre_cum"] = tab["pct_greenacre"].cumsum()
        tab["pct_raw_cum"] = tab["pct_raw"].cumsum()
        return tab

    def column_contributions(self, n: Optional[int] = None) -> pd.DataFrame:
        """Contribution (%) of each category to each axis (NaN for the passive ones)."""
        n = self._dims(n)
        G = self.G_[:, :n]
        contrib = self.column_masses_[:, None] * G ** 2 / self.eigenvalues_raw_[:n]
        contrib[~self.active_mask_] = np.nan
        return pd.DataFrame(100 * contrib, index=self.categories_, columns=_dim_names(n, "Ctr"))

    def variable_contributions(self, n: Optional[int] = None) -> pd.DataFrame:
        """Contribution (%) of each variable (sum of its active categories) to each axis."""
        contrib = self.column_contributions(n)
        return contrib.groupby(self.category_variable_).sum().sort_values("Ctr 1", ascending=False)

    def column_cos2(self, n: Optional[int] = None) -> pd.DataFrame:
        """Quality of representation (cos²) of the categories."""
        n = self._dims(n)
        dist2 = np.sum(self.G_ ** 2, axis=1)
        with np.errstate(invalid="ignore", divide="ignore"):
            cos2 = self.G_[:, :n] ** 2 / dist2[:, None]
        return pd.DataFrame(cos2, index=self.categories_, columns=_dim_names(n, "cos2"))

    def column_distances(self) -> pd.Series:
        """Distance of each category to the centre of the cloud (on every non-trivial axis)."""
        self._check()
        return pd.Series(np.sqrt(np.sum(self.G_ ** 2, axis=1)), index=self.categories_, name="dist_center")

    def column_test_values(self, n: Optional[int] = None) -> pd.DataFrame:
        """Test values of the categories: v = g · sqrt(n_k (N−1) / (N − n_k)).

        |v| > 2 indicates, as a reference, a position farther from the centre than expected by chance.
        """
        n = self._dims(n)
        N = self.Z_.shape[0]
        n_k = self.Z_.sum(axis=0)
        factor = np.sqrt(n_k * (N - 1) / np.maximum(N - n_k, 1e-12))
        return pd.DataFrame(self.G_[:, :n] * factor[:, None], index=self.categories_, columns=_dim_names(n, "v.test"))

    def category_table(self, n: int = 2) -> pd.DataFrame:
        """Interpretation table of the categories: variable, count, mass, distance to the centre, coordinates,
        contributions, cos², test values and whether the category is passive."""
        n = self._dims(n)
        idx = self.categories_
        return pd.concat([
            pd.Series(self.category_variable_, index=idx, name="variable"),
            pd.Series(self.category_counts_, index=idx, name="n"),
            pd.Series(self.column_masses_, index=idx, name="mass"),
            self.column_distances(),
            self.column_coordinates(n), self.column_contributions(n),
            self.column_cos2(n), self.column_test_values(n),
            pd.Series(~self.active_mask_, index=idx, name="passive"),
        ], axis=1)

    def row_contributions(self, n: Optional[int] = None) -> pd.DataFrame:
        """Contribution (%) of each individual to each axis."""
        n = self._dims(n)
        contrib = self.row_masses_[:, None] * self.F_[:, :n] ** 2 / self.eigenvalues_raw_[:n]
        return pd.DataFrame(100 * contrib, index=self._row_index(), columns=_dim_names(n, "Ctr"))

    def row_cos2(self, n: Optional[int] = None) -> pd.DataFrame:
        """Quality of representation (cos²) of the individuals (NaN for those at the centre)."""
        n = self._dims(n)
        dist2 = np.sum(self.F_ ** 2, axis=1)
        with np.errstate(invalid="ignore", divide="ignore"):
            cos2 = np.where(dist2[:, None] > 0, self.F_[:, :n] ** 2 / dist2[:, None], np.nan)
        return pd.DataFrame(cos2, index=self._row_index(), columns=_dim_names(n, "cos2"))

    def row_distances(self) -> pd.Series:
        self._check()
        return pd.Series(np.sqrt(np.sum(self.F_ ** 2, axis=1)), index=self._row_index(), name="dist_center")

    def row_table(self, n: int = 2) -> pd.DataFrame:
        """Table of the individuals: mass, distance to the centre, coordinates, contributions and cos²."""
        n = self._dims(n)
        idx = self._row_index()
        return pd.concat([pd.Series(self.row_masses_, index=idx, name="mass"), self.row_distances(),
                          self.row_coordinates(n), self.row_contributions(n), self.row_cos2(n)], axis=1)

    def variable_eta2(self, n: Optional[int] = None) -> pd.DataFrame:
        """Correlation ratio η² between each variable and the coordinates of the individuals on each axis.

        η² = variance between the categories (mean points) / variance of the axis (λ). In the standard MCA,
        Σ_q η² = Q·λ and the contribution of the variable to the axis is η² / (Q·λ).
        """
        n = self._dims(n)
        F = self.F_[:, :n]
        N = F.shape[0]
        weights = self.Z_.sum(axis=0)
        mean_points = (self.Z_.T @ F) / weights[:, None]
        between = (weights[:, None] / N) * mean_points ** 2
        eta2 = pd.DataFrame(between, index=self.categories_).groupby(self.category_variable_, sort=False).sum()
        eta2 = eta2 / self.eigenvalues_raw_[:n]
        eta2.columns = _dim_names(n, "eta2")
        return eta2

    def variable_table(self, n: int = 2) -> pd.DataFrame:
        """Table of the variables: number of categories, contribution (%) and η² on each axis."""
        n = self._dims(n)
        contrib = self.column_contributions(n).groupby(self.category_variable_, sort=False).sum()
        n_cat = pd.Series(self.category_variable_).value_counts(sort=False).rename("n_categories")
        eta2 = self.variable_eta2(n)
        return pd.concat([n_cat, contrib, eta2], axis=1).loc[eta2.index]

    # ------------------------------------------------------- supplementary elements
    def project_supplementary_categorical(self, df_sup: pd.DataFrame, n: Optional[int] = None) -> pd.DataFrame:
        """Projects supplementary categorical variables (see `supplementary.project_categorical`)."""
        from .supplementary import project_categorical

        return project_categorical(self, df_sup, n)

    def project_supplementary_weighted(self, W: pd.DataFrame, n: Optional[int] = None, n_perm: int = 10_000,
                                       seed: int = 42, progress=None) -> pd.DataFrame:
        """Projects weighted supplementary categories, with a permutation test (see `supplementary`)."""
        from .supplementary import project_weighted

        return project_weighted(self, W, n=n, n_perm=n_perm, seed=seed, progress=progress)

    def transform(self, X):
        """Coordinates of supplementary individuals (transition formula; see `supplementary.project_individuals`)."""
        from .supplementary import project_individuals

        return project_individuals(self, X)

    # ------------------------------------------------- clustering and comparison
    def hierarchical_clustering(self, n_clusters: int = 3, n_axes: Optional[int] = None, consolidate: bool = False,
                                max_iter: int = 100, method: str = "ward", linkage=None, n_groups: int = 300,
                                seed: int = 42) -> pd.Series:
        """Ascending hierarchical clustering (Ward) on the coordinates of the individuals.

        By default it uses the axes with an eigenvalue above the threshold (1/Q; in the specific MCA, the mean of the
        eigenvalues). `consolidate`: after the cut, each individual moves to the cluster with the nearest centre,
        until none changes (at most `max_iter` steps). The full result (heights, inertia gains, jumps) is in `hac_`.
        `method`: 'ward' (every individual; `linkage` reuses a tree already computed) or 'mixed' (k-means into
        `n_groups` groups and Ward on the groups, for many individuals; see `hac.mixed_hac`).
        """
        from .hac import mixed_hac, ward_hac

        self._check()
        if n_axes is None:
            n_axes = self.n_interpretable_axes()
        Fk = self.F_[:, : max(1, n_axes)]
        if method == "mixed":
            self.hac_ = mixed_hac(Fk, n_clusters=n_clusters, consolidate=consolidate, max_iter=max_iter,
                                  index=self._row_index(), warning_list=self.warnings_, n_groups=n_groups, seed=seed)
        else:
            self.hac_ = ward_hac(Fk, n_clusters=n_clusters, consolidate=consolidate, max_iter=max_iter,
                                 index=self._row_index(), warning_list=self.warnings_, Z=linkage)
        self.linkage_ = self.hac_.linkage
        return self.hac_.clusters

    def n_interpretable_axes(self) -> int:
        """Number of axes with an eigenvalue above the threshold (1/Q, or the mean of the eigenvalues in the specific MCA)."""
        self._check()
        return max(1, int(np.sum(self.eigenvalues_raw_[: self.n_dims_] > self.threshold_)))

    @staticmethod
    def plane_similarity(A: pd.DataFrame, B: pd.DataFrame) -> dict:
        """Similarity between two configurations in the plane: RV and Procrustes (see `robustness.plane_similarity_rv`)."""
        from .robustness import plane_similarity_rv

        return plane_similarity_rv(A, B)

    @staticmethod
    def congruence(A: pd.DataFrame, B: pd.DataFrame) -> pd.Series:
        """Tucker's congruence coefficient, axis by axis (see `robustness.tucker_congruence`)."""
        from .robustness import tucker_congruence

        return tucker_congruence(A, B)
