"""Result tables of the MCA and the clustering, ready to show and export.

The column names are stable identifiers (used in the regression tests); the GUI translates the headers. Footnotes
(e.g. "100/K ≈ 4.17%") go in `DataFrame.attrs`, as numbers, and are worded when shown, in the chosen language.
"""
from __future__ import annotations

from collections.abc import Mapping

import numpy as np
import pandas as pd


def table_eigenvalues(model) -> pd.DataFrame:
    """Eigenvalues (raw, Benzécri, Greenacre and cumulative) of every non-trivial axis."""
    return model.eigenvalues_table()


def _with_labels(tab: pd.DataFrame, labels: Mapping[str, str] | None) -> pd.DataFrame:
    tab = tab.copy()
    tab.insert(1 if "variable" in tab.columns else 0, "label",
               [(labels or {}).get(c, c) for c in tab.index])
    return tab


def table_categories(model, n: int = 2, labels: Mapping[str, str] | None = None) -> pd.DataFrame:
    """Categories: variable, label, n, mass, distance to the centre, coordinates, contributions, cos², test values."""
    return _with_labels(model.category_table(n), labels)


def table_individuals(model, n: int = 2) -> pd.DataFrame:
    """Individuals: mass, distance to the centre, coordinates, contributions and cos²."""
    return model.row_table(n)


def table_variables(model, n: int = 2) -> pd.DataFrame:
    """Variables: number of categories, contribution (%) and η² on each axis."""
    return model.variable_table(n)


def table_above_mean(model, axes: tuple[int, int] = (0, 1),
                          labels: Mapping[str, str] | None = None) -> pd.DataFrame:
    """Categories with an above-average contribution (100/K, K = number of active categories) on at least one axis of
    the plane.

    Columns: variable, label, n, coordinate and contribution on both axes, test values; sorted by the contribution on
    the first axis of the plane. `attrs['mean_contribution']` = 100/K, for the note of the table.
    """
    x, y = axes
    n = max(x, y) + 1
    cat = table_categories(model, n, labels)
    cat = cat[~cat["passive"]]
    mean = 100 / len(cat)
    cx, cy = f"Ctr {x + 1}", f"Ctr {y + 1}"
    cols = ["variable", "label", "n", f"Dim {x + 1}", cx, f"Dim {y + 1}", cy, f"v.test {x + 1}", f"v.test {y + 1}"]
    tab = cat[(cat[cx] > mean) | (cat[cy] > mean)][cols].sort_values(cx, ascending=False, kind="stable")
    tab.attrs["mean_contribution"] = mean
    tab.attrs["above_x"] = list(tab.index[tab[cx] > mean])
    tab.attrs["above_y"] = list(tab.index[tab[cy] > mean])
    return tab


def table_merges(hac) -> pd.DataFrame:
    """Clustering merges (from the last to the first): height, inertia gain and % of inertia, with the jump of each k."""
    tab = hac.table_merges()
    tab["jump"] = tab["n_clusters_after"].map(lambda k: hac.jumps.get(k + 1, np.nan))
    return tab


def table_clusters(clusters: pd.Series, names: Mapping | None = None) -> pd.DataFrame:
    """Cluster of each individual, with the name of the cluster."""
    return clusters.to_frame("cluster").assign(name=clusters.map(lambda c: (names or {}).get(c, c)))
