"""Properties of the MCA (standard, specific and fuzzy) on synthetic data."""
from __future__ import annotations

import importlib
import sys
import warnings

import numpy as np
import pandas as pd
import pytest

from modernmca import ModernMCA
from modernmca.core.messages import MCAError, MCAWarning


def codes(log) -> list[str]:
    return [w.message.code for w in log if isinstance(w.message, MCAWarning)]


@pytest.fixture
def m(X_synth):
    return ModernMCA(n_components=2).fit(X_synth)


# ------------------------------------------------------------------------------------------------- geometry
def test_sum_of_eigenvalues(m, X_synth):
    J = sum(X_synth[c].nunique() for c in X_synth)
    Q = X_synth.shape[1]
    assert m.eigenvalues_raw_.sum() == pytest.approx((J - Q) / Q)
    assert m.n_dims_ == J - Q


def test_contributions_sum_100(m):
    contrib = m.column_contributions(m.n_dims_)
    np.testing.assert_allclose(contrib.sum(axis=0), 100)
    np.testing.assert_allclose(m.row_contributions(m.n_dims_).sum(axis=0), 100)
    np.testing.assert_allclose(m.variable_contributions(m.n_dims_).sum(axis=0), 100)


def test_categories_at_barycenter_of_individuals(m):
    mean_points = (m.Z_.T @ m.F_) / m.Z_.sum(axis=0)[:, None]
    np.testing.assert_allclose(m.G_, mean_points / np.sqrt(m.eigenvalues_raw_[: m.n_dims_]), atol=1e-10)


def test_transition_formula_of_individuals(m):
    Q = m.n_variables_
    np.testing.assert_allclose(m.F_, (m.Z_ @ m.G_) / Q / np.sqrt(m.eigenvalues_raw_[: m.n_dims_]), atol=1e-10)


def test_cos2_and_distances(m):
    np.testing.assert_allclose(m.column_cos2(m.n_dims_).sum(axis=1), 1)
    np.testing.assert_allclose(m.row_cos2(m.n_dims_).sum(axis=1), 1)
    f = m.Z_.sum(axis=0) / m.Z_.shape[0]
    np.testing.assert_allclose(m.column_distances() ** 2, 1 / f - 1)  # d² = 1/f − 1 in the standard MCA
    np.testing.assert_allclose(m.column_masses_, f / m.n_variables_)


def test_eta2(m):
    eta2 = m.variable_eta2(m.n_dims_)
    lam = m.eigenvalues_raw_[: m.n_dims_]
    np.testing.assert_allclose(eta2.sum(axis=0), m.n_variables_ * lam)
    contrib = m.variable_contributions(m.n_dims_).loc[eta2.index]
    np.testing.assert_allclose(contrib.to_numpy(), 100 * eta2.to_numpy() / (m.n_variables_ * lam))
    assert ((eta2 >= 0) & (eta2 <= 1 + 1e-12)).all().all()


def test_rates_on_all_axes(m):
    assert len(m.explained_variance_ratio_) == m.n_dims_
    assert m.row_coordinates(4).shape[1] == 4  # the plane 3×4 is available
    tab = m.eigenvalues_table()
    np.testing.assert_allclose(tab["pct_greenacre"] / 100, m.explained_variance_ratio_)
    valid = m.eigenvalues_raw_[: m.n_dims_] > 1 / m.n_variables_
    assert ((tab["pct_benzecri"] > 0).to_numpy() == valid).all()
    assert m.n_interpretable_axes() == valid.sum()


@pytest.mark.parametrize("correction", ["none", "benzecri", "greenacre"])
def test_corrections(X_synth, correction):
    m = ModernMCA(correction=correction).fit(X_synth)
    tab = m.eigenvalues_table()
    column = {"none": "pct_raw", "benzecri": "pct_benzecri", "greenacre": "pct_greenacre"}[correction]
    np.testing.assert_allclose(100 * m.explained_variance_ratio_, tab[column])
    if correction == "benzecri":
        assert m.explained_variance_ratio_.sum() == pytest.approx(1)


def test_invalid_correction(X_synth):
    with pytest.raises(MCAError) as e:
        ModernMCA(correction="xyz").fit(X_synth)
    assert e.value.code == "error.correction"


def test_compare_with_prince(X_synth):
    prince = pytest.importorskip("prince")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        p = prince.MCA(n_components=4, one_hot=True, correction=None, random_state=0).fit(X_synth)
        rc, cc = p.row_coordinates(X_synth), p.column_coordinates(X_synth)
    m = ModernMCA(n_components=4).fit(X_synth)
    np.testing.assert_allclose(np.asarray(p.eigenvalues_), m.eigenvalues_raw_[:4], rtol=1e-8)
    np.testing.assert_allclose(np.abs(rc.to_numpy()), np.abs(m.row_coordinates(4).to_numpy()), atol=1e-8)
    cc.index = [i.replace("__", "_") for i in cc.index]
    np.testing.assert_allclose(np.abs(cc.loc[m.categories_].to_numpy()), np.abs(m.column_coordinates(4).to_numpy()),
                               atol=1e-8)


# ----------------------------------------------------------------------------------------- scikit-learn
def test_fit_does_not_overwrite_n_components(X_synth):
    m = ModernMCA(n_components=50).fit(X_synth)
    assert m.get_params()["n_components"] == 50
    assert m.n_components_ == m.n_dims_


def test_clone_and_pipeline(X_synth):
    sklearn = pytest.importorskip("sklearn")
    from sklearn.base import clone
    from sklearn.pipeline import Pipeline

    m = ModernMCA(n_components=3, correction="benzecri", missing={"Renda": "drop"})
    c = clone(m)
    assert c.get_params() == m.get_params()
    coords = Pipeline([("mca", ModernMCA(n_components=3))]).fit_transform(X_synth)
    np.testing.assert_allclose(coords.to_numpy(), ModernMCA(n_components=3).fit(X_synth).row_coordinates(3), atol=1e-10)
    assert sklearn is not None


def test_without_sklearn(X_synth, monkeypatch):
    import modernmca.core._base as base
    import modernmca.core.mca as mca_mod

    monkeypatch.setitem(sys.modules, "sklearn", None)
    monkeypatch.setitem(sys.modules, "sklearn.base", None)
    try:
        importlib.reload(base)
        assert not base.HAS_SKLEARN
        importlib.reload(mca_mod)
        m = mca_mod.ModernMCA(n_components=3)
        assert m.get_params()["n_components"] == 3
        assert "n_components=3" in repr(m)
        coords = m.fit_transform(X_synth)
        np.testing.assert_allclose(coords.to_numpy(), m.row_coordinates(3).to_numpy(), atol=1e-10)
        assert m.set_params(n_components=2).n_components == 2
    finally:
        monkeypatch.undo()
        importlib.reload(base)
        importlib.reload(mca_mod)


def test_array_input(X_synth):
    m = ModernMCA().fit(X_synth.to_numpy())
    assert m.categories_[0].startswith("x0_")
    assert m.row_names_ is None
    np.testing.assert_allclose(m.eigenvalues_raw_, ModernMCA().fit(X_synth).eigenvalues_raw_)


def test_old_aliases(m):
    rows = m.get_row_stats()
    assert rows.columns[0].startswith("Dim 1 (")
    np.testing.assert_allclose(rows.to_numpy(), m.row_coordinates().to_numpy())
    coords, contrib = m.get_column_stats()
    pd.testing.assert_frame_equal(coords, m.column_coordinates())
    pd.testing.assert_frame_equal(contrib, m.column_contributions())


# -------------------------------------------------------------------------------------------- orientation
def test_orient_and_flip(X_synth):
    m = ModernMCA().fit(X_synth)
    cat = m.categories_[0]
    sign = -np.sign(m.G_[0, 0])
    F0 = m.F_.copy()
    m.orient({0: (cat, sign)})
    assert np.sign(m.G_[0, 0]) == sign
    np.testing.assert_allclose(m.F_[:, 0], -F0[:, 0])
    m.flip([0])
    np.testing.assert_allclose(m.F_, F0)
    with pytest.raises(MCAError):
        m.orient({0: ("not_exists", 1)})
    with pytest.raises(MCAError):
        m.flip([99])


# ------------------------------------------------------------------------------------------ validation
def test_constant_variable_excluded(X_synth):
    with pytest.warns(MCAWarning) as reg:
        m = ModernMCA().fit(X_synth.assign(Constante="sim"))
    assert "warning.constant_variable" in codes(reg)
    assert m.n_variables_ == X_synth.shape[1]
    np.testing.assert_allclose(m.eigenvalues_raw_, ModernMCA().fit(X_synth).eigenvalues_raw_)


def test_few_variables(X_synth):
    with pytest.raises(MCAError) as e:
        ModernMCA().fit(X_synth[["Renda"]])
    assert e.value.code == "error.few_variables"


@pytest.fixture
def X_in(X_synth):
    X = X_synth.copy()
    X.iloc[[0, 5, 9], X.columns.get_loc("Renda")] = np.nan
    return X


def test_missing_error_by_default(X_in):
    with pytest.raises(MCAError) as e:
        ModernMCA().fit(X_in)
    assert e.value.code == "error.missing"
    assert "Renda" in str(e.value)


def test_missing_category(X_in):
    with pytest.warns(MCAWarning):
        m = ModernMCA(missing="category").fit(X_in)
    assert "Renda_ND" in m.categories_
    assert not m.specific_


def test_missing_passive(X_in):
    with pytest.warns(MCAWarning):
        m = ModernMCA(missing={"Renda": "passive"}).fit(X_in)
    assert m.specific_ and m.passive_categories_ == ["Renda_ND"]
    assert np.isnan(m.column_contributions().loc["Renda_ND"]).all()


def test_missing_exclusion(X_in, X_synth):
    with pytest.warns(MCAWarning) as reg:
        m = ModernMCA(missing="drop").fit(X_in)
    assert "warning.rows_excluded" in codes(reg)
    assert m.F_.shape[0] == len(X_synth) - 3
    assert set(m.dropped_rows_) == set(X_in.index[[0, 5, 9]])


# ----------------------------------------------------------------------------------------- specific MCA
def test_specific_without_passive_equals_standard(X_synth):
    default = ModernMCA().fit(X_synth)
    empty = ModernMCA(passive_categories=[]).fit(X_synth)
    with pytest.warns(MCAWarning):
        nonexistent = ModernMCA(passive_categories=["Renda_nao_existe"]).fit(X_synth)
    for other in (empty, nonexistent):
        assert not other.specific_
        np.testing.assert_array_equal(other.eigenvalues_raw_, default.eigenvalues_raw_)
        np.testing.assert_array_equal(other.F_, default.F_)
        np.testing.assert_array_equal(other.G_, default.G_)
        pd.testing.assert_frame_equal(other.eigenvalues_table(), default.eigenvalues_table())


@pytest.fixture
def esp(X_synth):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return ModernMCA(n_components=3, passive_categories=["Escola_pos", "Midia_radio"]).fit(X_synth)


def test_specific_geometry(esp):
    """The specific cloud is the PCA of y_ik = (δ_ik − f_k)/√(Q f_k), k active, with weights 1/N (Le Roux; Rouanet)."""
    N, Q = esp.Z_.shape[0], esp.n_variables_
    f = esp.Z_.sum(axis=0) / N
    actives = esp.active_mask_
    Y = (esp.Z_[:, actives] - f[actives]) / np.sqrt(Q * f[actives])
    eigenvalues = np.sort(np.linalg.eigvalsh(Y.T @ Y / N))[::-1][: esp.n_dims_]
    np.testing.assert_allclose(esp.eigenvalues_raw_[: esp.n_dims_], eigenvalues, atol=1e-12)
    assert esp.eigenvalues_raw_.sum() == pytest.approx(np.sum(1 - f[actives]) / Q)
    D_esp = ((esp.F_[:, None, :] - esp.F_[None, :, :]) ** 2).sum(-1)
    D_y = ((Y[:, None, :] - Y[None, :, :]) ** 2).sum(-1)
    np.testing.assert_allclose(D_esp, D_y, atol=1e-10)


def test_specific_contributions_and_passive(esp):
    contrib = esp.column_contributions(esp.n_dims_)
    np.testing.assert_allclose(contrib.sum(axis=0), 100)
    assert contrib.loc[esp.passive_categories_].isna().all().all()
    mean_points = (esp.Z_.T @ esp.F_) / esp.Z_.sum(axis=0)[:, None]
    np.testing.assert_allclose(esp.G_, mean_points / np.sqrt(esp.eigenvalues_raw_[: esp.n_dims_]), atol=1e-10)
    np.testing.assert_allclose(esp.F_.mean(axis=0), 0, atol=1e-12)


def test_specific_rates(esp):
    assert esp.correction_effective_ == "benzecri"
    lam = esp.eigenvalues_raw_[: esp.n_dims_]
    assert esp.threshold_ == pytest.approx(lam.mean())
    tab = esp.eigenvalues_table()
    assert "pct_greenacre" not in tab.columns
    Q = esp.n_variables_
    pseudo = np.where(lam > lam.mean(), (Q / (Q - 1) * (lam - lam.mean())) ** 2, 0)
    np.testing.assert_allclose(tab["pct_benzecri"], 100 * pseudo / pseudo.sum())


def test_specific_greenacre_warning(X_synth):
    with pytest.warns(MCAWarning) as reg:
        ModernMCA(correction="greenacre", passive_categories=["Escola_pos"]).fit(X_synth)
    assert "warning.greenacre_specific" in codes(reg)


@pytest.mark.parametrize("passive", [None, ["Escola_pos", "Midia_radio"]])
def test_transform_on_training_reproduces_F(X_synth, passive):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        m = ModernMCA(n_components=4, passive_categories=passive).fit(X_synth)
    np.testing.assert_allclose(m.transform(X_synth).to_numpy(), m.row_coordinates(4).to_numpy(), atol=1e-10)


def test_transform_unknown_category(m, X_synth):
    new = X_synth.iloc[:3].copy()
    new.iloc[0, 0] = "new_category"
    with pytest.warns(MCAWarning) as reg:
        coords = m.transform(new)
    assert "warning.unknown_category" in codes(reg)
    z = np.zeros(len(m.categories_))
    for var in m.variables_[1:]:
        z[list(m.categories_).index(f"{var}_{new.iloc[0][var]}")] = 1
    expected = (z / m.n_variables_) @ m.G_[:, :2] / np.sqrt(m.eigenvalues_raw_[:2])  # division by Q kept
    np.testing.assert_allclose(coords.iloc[0].to_numpy(), expected, atol=1e-10)
    np.testing.assert_allclose(coords.iloc[1:].to_numpy(), m.row_coordinates(2).iloc[1:3].to_numpy(), atol=1e-10)


# --------------------------------------------------------------------------------------------- fuzzy
def test_fuzzy_with_disjunctive_block_equals_standard(X_synth):
    block = pd.get_dummies(X_synth["Midia"]).astype(float)
    fuzzy = ModernMCA(correction="none").fit_fuzzy(X_synth.drop(columns="Midia"), {"Midia": block})
    default = ModernMCA(correction="none").fit(X_synth)
    np.testing.assert_allclose(fuzzy.eigenvalues_raw_[: fuzzy.n_dims_], default.eigenvalues_raw_[: default.n_dims_])
    assert fuzzy.correction_effective_ == "none"


def test_fuzzy_validates_blocks(X_synth):
    block = pd.DataFrame({"a": 0.5, "b": 0.6}, index=X_synth.index)
    with pytest.raises(MCAError) as e:
        ModernMCA().fit_fuzzy(X_synth, {"P": block})
    assert e.value.code == "error.fuzzy_block_sum"
    with pytest.raises(MCAError):
        ModernMCA().fit_fuzzy(X_synth, {"P": block.assign(a=-0.4, b=1.4)})


# -------------------------------------------------------------------------------------------- tables
def test_tables(m):
    from modernmca.core import tables

    cat = tables.table_categories(m, 2, {"Renda_alta": "Renda: alta"})
    assert cat.loc["Renda_alta", "label"] == "Renda: alta"
    assert {"n", "mass", "dist_center", "Dim 1", "Ctr 1", "cos2 1", "v.test 1", "passive"} <= set(cat.columns)
    above = tables.table_above_mean(m, (0, 1))
    mean = 100 / len(m.categories_)
    assert above.attrs["mean_contribution"] == pytest.approx(mean)
    assert ((above["Ctr 1"] > mean) | (above["Ctr 2"] > mean)).all()
    assert above["Ctr 1"].is_monotonic_decreasing
    plane34 = tables.table_above_mean(m, (2, 3))
    assert "Ctr 4" in plane34.columns
    ind = tables.table_individuals(m, 2)
    assert {"mass", "dist_center", "Ctr 1", "cos2 1"} <= set(ind.columns)
    var = tables.table_variables(m, 2)
    assert {"n_categories", "Ctr 1", "eta2 1"} <= set(var.columns)


@pytest.mark.parametrize("alias", ["raw", "raw", None, "Nenhuma"])
def test_raw_correction_by_alias(X_synth, alias):
    m = ModernMCA(n_components=3, correction=alias).fit(X_synth)
    assert m.correction_effective_ == "none"
    lam = m.eigenvalues_raw_
    n = len(m.explained_variance_ratio_)
    assert np.allclose(m.explained_variance_ratio_, lam[:n] / lam.sum())
