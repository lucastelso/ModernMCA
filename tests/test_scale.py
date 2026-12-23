"""Scale: mixed clustering (k-means + weighted Ward) for many individuals and reuse of the Ward tree."""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
import pytest

from modernmca import ModernMCA
from modernmca.analysis import Analysis
from modernmca.core import hac
from modernmca.project import Project


def test_weighted_ward_with_unit_sizes_is_scipy_ward():
    from scipy.cluster.hierarchy import fcluster, linkage

    rng = np.random.default_rng(0)
    pts = rng.normal(size=(60, 3))
    Z = hac.weighted_ward(pts, np.ones(60))
    expected = linkage(pts, method="ward")
    np.testing.assert_allclose(np.sort(Z[:, 2]), np.sort(expected[:, 2]), rtol=1e-10)
    a = fcluster(Z, 4, "maxclust")
    b = fcluster(expected, 4, "maxclust")
    assert pd.crosstab(a, b).gt(0).sum(axis=1).eq(1).all()  # same clusters (up to the numbering)


def test_mixed_hac_finds_separated_groups():
    rng = np.random.default_rng(1)
    centers = np.array([[0, 0], [8, 0], [0, 8]])
    pts = np.vstack([c + rng.normal(size=(400, 2)) for c in centers])
    true = np.repeat([0, 1, 2], 400)
    r = hac.mixed_hac(pts, 3, consolidate=True, n_groups=50, seed=3)
    assert r.mixed and len(r.group_sizes) == 50 and r.k_suggested == 3
    tab = pd.crosstab(true, r.clusters.to_numpy())
    assert (tab.max(axis=1) == 400).all()
    s = hac.mixed_hac(pts, 3, consolidate=True, n_groups=50, seed=3)
    assert (s.clusters.to_numpy() == r.clusters.to_numpy()).all()  # reproducible


def test_reused_tree_gives_same_result(X_synth):
    m = ModernMCA().fit(X_synth)
    m.hierarchical_clustering(2, None, False)
    tree = m.hac_.linkage
    with_ = m.hierarchical_clustering(3, None, True, linkage=tree).to_numpy()
    without = ModernMCA().fit(X_synth).hierarchical_clustering(3, None, True).to_numpy()
    assert (with_ == without).all()


def test_automatic_method(tmp_path, X_synth, monkeypatch):
    X_synth.to_csv(tmp_path / "data.csv")
    p = Project()
    p.set_data(tmp_path / "data.csv")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        a = Analysis(p).run(statistical_tests=False)
        assert a.hac_method() == "ward" and not a.hac.mixed
        monkeypatch.setattr(Analysis, "MIXED_THRESHOLD", 10)
        b = Analysis(Project(p.data, p.path)).run(statistical_tests=False)
    assert b.hac_method() == "mixed" and b.hac.mixed
    fig = b.figure({"id": "dendrogram", "kind": "dendrogram"})
    assert all(t.get_text().startswith("G") for t in fig.ax.get_xticklabels())
    from modernmca import report

    assert any("k-means" in f for f in report.methods_text(b, "pt_BR"))
