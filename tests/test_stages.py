"""Recomputing by stages: `Analysis.run(previous=...)` only redoes what depends on what changed."""
from __future__ import annotations

import copy
import warnings

import pandas as pd
import pytest

from modernmca.analysis import Analysis
from modernmca.project import Project


@pytest.fixture
def base(tmp_path, X_synth):
    X = X_synth.assign(Constante="x", Grupo=["a", "b"] * 30)
    X.to_csv(tmp_path / "data.csv")
    pd.DataFrame({"P1": range(60), "P2": 1}, index=X.index).to_csv(tmp_path / "weights.csv")
    p = Project({"variables": {"Grupo": {"role": "supplementary"}}, "supplementary": {"n_perm": 99},
                 "tests": {"n_perm": 99}})
    p.set_data(tmp_path / "data.csv")
    p.data["supplementary"]["weighted"] = {"labels": {}}
    p.set_data(tmp_path / "weights.csv", p.data["supplementary"]["weighted"])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        a = Analysis(p).run(statistical_tests=False)
    return a


def _new(a: Analysis, change=None) -> Analysis:
    data = copy.deepcopy(a.project.data)
    if change:
        change(data)
    b = Analysis(Project(data, a.project.path))
    b.reading = a.reading
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        b.run(statistical_tests=False, previous=a)
    b.inherit_tables(a)
    return b


def test_visual_change_redoes_nothing(base):
    base.base_tables()
    b = _new(base, lambda d: d["categories"].setdefault("Renda_alta", {}).update(color="#ff0000", marker="D"))
    assert b.model is not base.model and b.model.F_ is base.model.F_
    assert b.hac is base.hac and b.sup_categorical is base.sup_categorical
    assert b._raw_weighted is base._raw_weighted
    assert b.base_tables() is base.base_tables()


def test_warnings_of_reused_stages_remain(base):
    codes = {a.code for a in base.warnings}
    assert "warning.constant_variable" in codes
    b = _new(base, lambda d: d["figures"].update(font="Liberation Serif"))
    assert {a.code for a in b.warnings} == codes


def test_changing_k_redoes_only_hac(base):
    b = _new(base, lambda d: d["clustering"].update(k=2))
    assert b.model.F_ is base.model.F_
    assert b.hac is not base.hac and b.clusters.nunique() == 2
    assert b._raw_weighted is base._raw_weighted


def test_changing_role_redoes_everything(base):
    b = _new(base, lambda d: d["variables"].setdefault("Midia", {}).update(role="supplementary"))
    assert b.model.F_ is not base.model.F_
    assert "Midia" not in b.model.variables_
    assert b._raw_weighted is not base._raw_weighted


def test_category_label_redoes_only_tables(base):
    base.base_tables()
    b = _new(base, lambda d: d["categories"].setdefault("Renda_alta", {}).update(label="Renda: alta"))
    assert b.hac is base.hac
    assert b.base_tables() is not base.base_tables()
    assert b.base_tables()["categories"].loc["Renda_alta", "label"] == "Renda: alta"


def test_test_results_inherited_while_valid(base):
    base.associations = pd.DataFrame({"variable_a": ["a"], "variable_b": ["b"], "V_Cramer": [0.5]})
    base.cluster_x = pd.DataFrame({"x": [1]})
    b = _new(base, lambda d: d["analysis"].update(label_criterion="all"))
    assert b.associations is base.associations and b.cluster_x is base.cluster_x
    c = _new(base, lambda d: d["clustering"].update(k=2))
    assert c.associations is base.associations and c.cluster_x is None  # the cluster changed
    d = _new(base, lambda d: d["variables"].setdefault("Midia", {}).update(role="ignored"))
    assert d.associations is None


def test_result_equals_computation_from_scratch(base):
    b = _new(base, lambda d: d["clustering"].update(names={"1": "Um"}))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        c = Analysis(Project(copy.deepcopy(b.project.data), b.project.path)).run(statistical_tests=False)
    for name in ("eigenvalues", "categories", "hac_clusters", "hac_characterization", "supplementary_weighted"):
        pd.testing.assert_frame_equal(b.tables()[name], c.tables()[name])
