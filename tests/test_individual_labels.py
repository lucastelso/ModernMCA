"""Individual labels: modes, forced labels, text from another column, per-figure options and the dendrogram."""
from __future__ import annotations

import warnings

import pytest

from modernmca.analysis import Analysis
from modernmca.project import Project


@pytest.fixture(scope="module")
def analysis(tmp_path_factory):
    from modernmca.example import cultural_survey, cultural_survey_project

    folder = tmp_path_factory.mktemp("labels")
    X = cultural_survey().assign(Apelido=lambda d: ["P" + i[1:] for i in d.index])
    X.to_csv(folder / "data.csv")
    data = cultural_survey_project(folder / "data.csv")
    data["variables"]["Apelido"] = {"role": "ignored"}
    p = Project(data)
    p.set_data(folder / "data.csv")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return Analysis(p).run(statistical_tests=False)


@pytest.fixture
def a(analysis):
    ind = analysis.cfg["figures"]["individuals"]
    before = dict(ind)
    yield analysis
    ind.clear()
    ind.update(before)
    analysis.cfg["figures"]["options"] = {}


def _ids(a, spec):
    return a._individual_labels(spec)


def test_auto_off_above_200_and_all_labels_all(a):
    spec = {"id": "individuals_cloud", "kind": "individuals"}
    assert len(a.model.row_index_) == 240
    assert _ids(a, spec) == set()
    a.cfg["figures"]["individuals"]["labels"] = "all"
    assert _ids(a, spec) == set(a.model.row_index_)
    a.cfg["figures"]["individuals"]["labels"] = "none"
    assert _ids(a, spec) == set()


def test_focus_labels_only_highlighted_cluster(a):
    a.cfg["figures"]["individuals"]["labels"] = "focus"
    spec = {"id": "cluster_highlight_2", "kind": "individuals", "highlight": 2}
    assert _ids(a, spec) == set(a.clusters.index[a.clusters == 2])
    assert _ids(a, {"id": "individuals_cloud", "kind": "individuals"}) == set()  # no focus: like automatic


def test_typical_borderline_and_contribution(a):
    ind = a.cfg["figures"]["individuals"]
    ind.update(labels="typical", n=3)
    tip = _ids(a, {"id": "x", "kind": "individuals"})
    assert len(tip) == 3 * a.clusters.nunique()
    assert {a.clusters[i] for i in tip} == set(a.clusters.unique())
    ind["labels"] = "borderline"
    borderline = _ids(a, {"id": "x", "kind": "individuals"})
    assert len(borderline) == 3 * a.clusters.nunique() and not (borderline & tip)
    ind.update(labels="contribution", n=7)
    contrib = _ids(a, {"id": "x", "kind": "individuals"})
    ctr = a.model.row_contributions(2)
    lam = a.model.eigenvalues_raw_
    plane = (ctr.iloc[:, 0] * lam[0] + ctr.iloc[:, 1] * lam[1]) / (lam[0] + lam[1])
    assert contrib == set(plane.nlargest(7).index)
    ind["measure"] = "cos2"
    cos2 = a.model.row_cos2(2).sum(axis=1)
    assert _ids(a, {"id": "x", "kind": "individuals"}) == set(cos2.nlargest(7).index)


def test_force_applies_in_any_mode(a):
    ind = a.cfg["figures"]["individuals"]
    ind.update(labels="chosen", force={"E001": "show", "E002": "show"})
    assert _ids(a, {"id": "x", "kind": "individuals"}) == {"E001", "E002"}
    ind.update(labels="all", force={"E003": "hide"})
    sel = _ids(a, {"id": "x", "kind": "individuals"})
    assert "E003" not in sel and len(sel) == 239


def test_per_figure_option_and_text_from_other_column(a):
    a.project.set_figure_option("cluster_highlight_1", "labels", "focus")
    a.cfg["figures"]["individuals"]["column"] = "Apelido"
    spec = next(e for e in a.figure_specs() if e["id"] == "cluster_highlight_1")
    assert spec["labels"] == "focus"
    fig = a.figure(spec, adjust=False)
    members = set(a.clusters.index[a.clusters == 1])
    assert set(fig.labels) <= members  # the id of the label is still the individual's
    assert all(r.text.get_text().startswith("P") for r in fig.labels.values())
    a.project.set_figure_option("cluster_highlight_1", "labels", None)
    assert "labels" not in next(e for e in a.figure_specs() if e["id"] == "cluster_highlight_1")


def test_other_cluster_labels_can_be_off(a):
    a.cfg["figures"]["individuals"].update(labels="all", other_clusters=False)
    spec = {"id": "cluster_highlight_3", "kind": "individuals", "highlight": 3}
    fig = a.figure(spec, adjust=False)
    assert {a.clusters[i] for i in fig.labels} == {3}


def test_points_carry_ids_for_right_click(a):
    fig = a.figure({"id": "individuals_cloud", "kind": "individuals"}, adjust=False)
    ids = [i for _, entries in fig.points for i in entries]
    assert sorted(ids) == sorted(a.model.row_index_)


def test_dendrogram_with_all_leaves(a):
    a.cfg["figures"]["individuals"].update(leaves=0, column="Apelido")
    fig = a.figure({"id": "dendrogram", "kind": "dendrogram"})
    labels = [t.get_text() for t in fig.ax.get_xticklabels()]
    assert len(labels) == 240 and all(r.startswith("P") for r in labels)
    assert fig.fig.get_size_inches()[0] > 12
    a.cfg["figures"]["individuals"]["leaves"] = 60
    assert len(a.figure({"id": "dendrogram", "kind": "dendrogram"}).ax.get_xticklabels()) == 60


def test_project_keeps_choices(tmp_path):
    p = Project()
    p.force_individual_label("A", "show")
    p.set_figure_option("individuals_cloud", "labels", "all")
    p.data["figures"]["individuals"]["labels"] = "typical"
    p.save(tmp_path / "p.acm.json")
    q = Project.load(tmp_path / "p.acm.json")
    assert q.data["figures"]["individuals"]["force"] == {"A": "show"}
    assert q.figure_options("individuals_cloud") == {"labels": "all"}
    assert q.data["figures"]["individuals"]["labels"] == "typical"
    assert Project().data["figures"]["individuals"]["labels"] == "auto"
