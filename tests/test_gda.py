"""Geometric data analysis features: ellipses, subclouds, trajectories, bootstrap, supplementary individuals in the
figures, interactive map with per-category styles and the figure builder."""
from __future__ import annotations

import os
import warnings

import numpy as np
import pandas as pd
import pytest

from modernmca.analysis import Analysis
from modernmca.core import ellipses
from modernmca.project import Project


def test_concentration_and_confidence_ellipses():
    rng = np.random.default_rng(0)
    pts = np.c_[rng.normal(0, 2, 4000), rng.normal(0, 0.5, 4000)]
    e = ellipses.concentration_ellipse(pts)
    np.testing.assert_allclose(sorted(e.semiaxes), [1.0, 4.0], rtol=0.05)  # 2 × standard deviation
    inside = (((pts - e.center) @ e.directions) ** 2 / e.semiaxes ** 2).sum(axis=1) <= 1
    assert 0.84 < inside.mean() < 0.89  # ~86% sob normalidade
    c_small = ellipses.confidence_ellipse(pts[:100])
    c_large = ellipses.confidence_ellipse(pts)
    assert c_large.semiaxes.max() < c_small.semiaxes.max()
    assert ellipses.concentration_ellipse(pts[:1]) is None
    cont = e.contour()
    np.testing.assert_allclose(cont[0], cont[-1])


@pytest.fixture(scope="module")
def analysis(tmp_path_factory):
    from modernmca.example import cultural_survey, cultural_survey_project

    folder = tmp_path_factory.mktemp("gda")
    X = cultural_survey()
    X.to_csv(folder / "data.csv")
    X.iloc[:4].drop(columns=["Idade"]).to_csv(folder / "new.csv")
    data = cultural_survey_project(folder / "data.csv")
    p = Project(data)
    p.set_data(folder / "data.csv")
    p.data["supplementary"]["individuals"] = {}
    p.set_data(folder / "new.csv", p.data["supplementary"]["individuals"])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return Analysis(p).run(statistical_tests=False)


def test_partial_bootstrap_is_deterministic(analysis):
    a = ellipses.bootstrap_categories(analysis.model, (0, 1), n_replicas=50, seed=3)
    b = ellipses.bootstrap_categories(analysis.model, (0, 1), n_replicas=50, seed=3)
    assert set(a) == {str(c) for c in analysis.model.categories_[analysis.model.active_mask_]}
    cat = "Renda_alta"
    assert a[cat].shape == (50, 2)
    np.testing.assert_array_equal(a[cat], b[cat])
    G = analysis.model.column_coordinates(2).loc[cat].to_numpy()
    np.testing.assert_allclose(np.nanmean(a[cat], axis=0), G, atol=0.15)  # replicas around the category


def test_subclouds_categorical_and_numeric(analysis):
    fig = analysis.figure({"id": "s", "kind": "subclouds", "variable": "Sexo", "ellipses": "both"}, adjust=False)
    assert set(fig.labels) == {"cat:F", "cat:M"}
    assert len(fig.ax.lines) >= 4 + 2  # two ellipses per category, plus the axes at the origin
    legend = [t.get_text() for t in fig.ax.get_legend().get_texts()]
    assert any(t.startswith("Mulheres") for t in legend)
    num = analysis.figure({"id": "n", "kind": "subclouds", "variable": "Idade"}, adjust=False)
    assert num.labels == {} and len(num.fig.axes) == 2  # colour bar


def test_trajectories_and_bootstrap_in_category_cloud(analysis):
    analysis.cfg["figures"]["orders"] = {"Renda": ["baixa", "média", "alta"]}
    assert analysis.category_order("Renda") == ["baixa", "média", "alta"]
    without = analysis.figure({"id": "c", "kind": "categories"}, adjust=False)
    with_ = analysis.figure({"id": "c", "kind": "categories", "trajectories": ["Renda"], "bootstrap": True},
                         adjust=False)
    assert len(with_.ax.lines) > len(without.ax.lines)
    row = next(l for l in with_.ax.lines if len(l.get_xdata()) == 3)
    G = analysis.model.column_coordinates(2)
    np.testing.assert_allclose(row.get_xdata(), G.loc[["Renda_baixa", "Renda_média", "Renda_alta"]].iloc[:, 0])
    assert len(with_.ax.patches) > len(without.ax.patches)  # filled bootstrap ellipses


def test_supplementary_individuals_in_cloud(analysis):
    fig = analysis.figure({"id": "individuals_cloud", "kind": "individuals"}, adjust=False)
    assert {f"new:{i}" for i in analysis.individuals_sup.index} <= set(fig.labels)
    without = analysis.figure({"id": "individuals_cloud", "kind": "individuals", "new": False}, adjust=False)
    assert not any(k.startswith("new:") for k in without.labels)


def test_interactive_map_uses_each_category_style(analysis):
    analysis.cfg["categories"]["Renda_alta"] = {"label": "Renda: alta", "color": "#ff0000", "marker": "D_hollow"}
    mapping = analysis.interactive_map()
    stroke = next(t for t in mapping["data"] if "Renda: alta" in (t.get("text") or []))
    i = list(stroke["text"]).index("Renda: alta")
    assert stroke["marker"]["color"][i] == "#ff0000" and stroke["marker"]["symbol"][i] == "diamond-open"
    analysis.cfg["categories"]["Renda_alta"] = {"label": "Renda: alta"}


def test_extras_hidden_and_options(analysis):
    f = analysis.cfg["figures"]
    f["extras"] = [{"id": "extra_1", "kind": "categories", "plane": [0, 2], "name": "Categorias (1×3)"}]
    f["hidden"] = ["jumps"]
    f["options"] = {"eigenvalues": {"title": "Inércia"}}
    ids = [e["id"] for e in analysis.figure_specs()]
    assert "extra_1" in ids and "jumps" not in ids
    assert next(e for e in analysis.figure_specs() if e["id"] == "eigenvalues")["title"] == "Inércia"
    assert "jumps" in [e["id"] for e in analysis.figure_specs(with_hidden=True)]
    fig = analysis.figure(next(e for e in analysis.figure_specs() if e["id"] == "extra_1"), adjust=False)
    assert "Eixo 3" in fig.ax.get_ylabel()
    f["extras"], f["hidden"], f["options"] = [], [], {}


# ---------------------------------------------------------------------------------------------------- interface
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture
def window(qtbot, qapp, tmp_path, X_synth):
    pytest.importorskip("pytestqt")
    from PySide6.QtCore import QSettings

    from modernmca.app.window import MainWindow

    QSettings.setDefaultFormat(QSettings.IniFormat)
    QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, str(tmp_path / "config"))
    X_synth.to_csv(tmp_path / "data.csv")
    j = MainWindow()
    j.confirm_on_close = False
    qtbot.addWidget(j)
    j.open_data(tmp_path / "data.csv", {"format": "auto", "id_column": "auto", "separator": "auto",
                                           "position": "auto", "grouping": None})
    j.project.data["figures"]["adjust_labels"] = False
    j.wait()
    j.wait()
    yield j
    j.modified = False
    j.wait()


def test_new_figure_and_manage(window):
    from modernmca.app.figure_dialogs import FigureDialog, FiguresDialog, OrderDialog

    d = FigureDialog(window)
    d.kind.setCurrentIndex(d.kind.findData("subclouds"))
    d.variable.setCurrentIndex(d.variable.findData("Regiao"))
    d.axis_y.setValue(3)
    spec = d.result()
    assert spec == {"kind": "subclouds", "plane": [0, 2], "variable": "Regiao", "ellipses": "concentration"}
    fid = window.new_figure(spec)
    window.recompute()
    window.wait()
    window.wait()
    titles = [window.figure_tabs.tabText(i) for i in range(window.figure_tabs.count())]
    assert any("Regiao" in t and "1×3" in t for t in titles)
    window.figure_tabs.setCurrentIndex([e["id"] for e in window.specs].index(fid))
    window.wait()
    window.wait()
    assert window.figure_tabs.currentWidget().figure.kind == "subclouds"

    window.figure_options("eigenvalues", {"title": "Inércia dos eixos"})
    assert window.project.figure_options("eigenvalues")["title"] == "Inércia dos eixos"
    window.hide_figure("jumps")
    g = FiguresDialog(window)
    states = {g.entries.item(i).data(0x0100): g.entries.item(i).checkState() for i in range(g.entries.count())}
    assert states.get("jumps") is not None and states["jumps"] != 2
    g.remove(fid)
    g.apply()
    assert window.project.data["figures"]["extras"] == []

    o = OrderDialog("Renda", ["alta", "baixa", "media"])
    o.entries.setCurrentRow(1)
    o.move(-1)
    assert o.order() == ["baixa", "alta", "media"]


def test_figure_menu_has_options_and_new(window):
    from modernmca.i18n import tr

    menu = window.build_figure_menu("eigenvalues", "background")
    texts = [a.text() for a in menu.actions()]
    assert tr("ui.figs.options_this") in texts and tr("ui.figs.new") in texts
