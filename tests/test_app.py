"""GUI (pytest-qt, offscreen): opening both forms of the matrix, editing a category, dragging a label, saving and
reopening the project, tests, export everything and languages."""
from __future__ import annotations

import os
import warnings

import pandas as pd
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")
pytest.importorskip("pytestqt")

from PySide6.QtCore import QSettings  # noqa: E402

from modernmca.i18n import set_language  # noqa: E402

CONFIG = {"format": "auto", "id_column": "auto", "separator": "auto", "position": "auto", "grouping": None}


@pytest.fixture(autouse=True)
def _environment(tmp_path, qapp):
    QSettings.setDefaultFormat(QSettings.IniFormat)
    QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, str(tmp_path / "config"))
    qapp.setOrganizationName("ModernMCA-testes")
    warnings.simplefilter("ignore")
    yield


@pytest.fixture
def files(tmp_path, X_synth):
    X_synth.assign(Nota=range(len(X_synth))).to_csv(tmp_path / "data.csv")
    pd.get_dummies(X_synth, prefix_sep="=").astype(int).to_csv(tmp_path / "disjunctive.csv")
    return tmp_path


@pytest.fixture
def window(qtbot, files):
    from modernmca.app.window import MainWindow

    j = MainWindow()
    j.confirm_on_close = False
    qtbot.addWidget(j)
    j.project.data["figures"]["adjust_labels"] = False
    j.open_data(files / "data.csv", CONFIG)
    j.project.data["figures"]["adjust_labels"] = False
    j.project.data["tests"]["n_perm"] = 99
    j.recompute()
    j.wait()
    j.wait()
    yield j
    j.modified = False
    j.wait()


def test_open_variables_table(window):
    a = window.analysis
    assert a is not None
    assert window.project.role("Nota") == "numeric"  # suggested role: a number with many values
    assert a.model.n_variables_ == 6
    figures = [window.figure_tabs.tabText(i) for i in range(window.figure_tabs.count())]
    assert figures[0] == "Categorias" and "Dendrograma" in figures
    assert window.figure_tabs.widget(0).figure is not None
    assert window.table_tabs.count() >= 10


def test_opening_disjunctive_gives_same_result(qtbot, files, window):
    from modernmca.app.import_wizard import ImportWizard
    from modernmca.app.window import MainWindow

    wizard = ImportWizard(files / "disjunctive.csv")
    qtbot.addWidget(wizard)
    assert wizard.reading.file_format == "disjunctive"
    assert wizard.groups.rowCount() == 17
    wizard.groups.item(0, 1).setText("RendaX")  # edit the grouping
    assert wizard.settings()["grouping"] is not None
    wizard.groups.item(0, 1).setText("Escola")
    j2 = MainWindow()
    j2.confirm_on_close = False
    qtbot.addWidget(j2)
    j2.open_data(files / "disjunctive.csv", CONFIG)
    j2.wait()
    j2.wait()
    import numpy as np

    np.testing.assert_allclose(j2.analysis.model.eigenvalues_raw_, window.analysis.model.eigenvalues_raw_)
    j2.modified = False


def test_edit_category_shape_and_label(window):
    pc = window.categories_panel
    i = pc.row("Renda_alta")
    assert i >= 0
    pc.table.item(i, 1).setText("Renda: alta")
    shape = pc.table.cellWidget(i, 3)
    shape.setCurrentIndex(shape.findData("h_hollow"))
    mode = pc.table.cellWidget(i, 6)
    mode.setCurrentIndex(mode.findData("show"))
    assert window.project.category("Renda_alta") == {"label": "Renda: alta", "marker": "h_hollow",
                                                       "label_mode": "show"}
    window.recompute()
    window.wait()
    window.wait()
    fig = window.figure_tabs.widget(0).figure
    assert fig.labels["Renda_alta"].text.get_text() == "Renda: alta"
    assert "Renda: alta" in window.analysis.tables()["categories"]["label"].values


def test_drag_label_save_and_reopen(qtbot, window, tmp_path):
    from modernmca.app.window import MainWindow

    canvas = window.figure_tabs.widget(0)
    key = next(k for k in canvas.figure.labels if not k.startswith("sup:"))
    canvas.drag(key, 0.25, -0.1)
    window.wait()
    assert window.project.offsets("categories_cloud")[key] == pytest.approx((0.25, -0.1))
    from modernmca.viz.labels import current_offset

    assert current_offset(window.figure_tabs.widget(0).figure.labels[key]) == pytest.approx((0.25, -0.1))
    window.save_as(tmp_path / "project")
    assert (tmp_path / "project.acm.json").exists() and not window.modified
    j2 = MainWindow()
    j2.confirm_on_close = False
    qtbot.addWidget(j2)
    j2.open_project(tmp_path / "project.acm.json")
    j2.wait()
    j2.wait()
    assert j2.project.offsets("categories_cloud")[key] == pytest.approx((0.25, -0.1))
    assert current_offset(j2.figure_tabs.widget(0).figure.labels[key]) == pytest.approx((0.25, -0.1))
    window.restore_labels("categories_cloud", key)
    assert key not in window.project.offsets("categories_cloud")
    j2.modified = False


def test_tests_panel_and_export_everything(window, tmp_path):
    pt = window.tests_panel
    pt.var_a.setCurrentText("Renda")
    pt.var_b.setCurrentText("Escola")
    pt.test_pair()
    window.wait()
    assert pt.values["V_Cramer"].text() not in ("", "—")
    assert "V = " in pt.reading.text()
    pt.all_pairs()
    window.wait()
    assert pt.tab_pairs.model().rowCount() == 21  # 6 active + the cluster: 7 variables, 21 pairs
    pt.robustness()
    window.wait()
    tabs = [window.table_tabs.tabText(i) for i in range(window.table_tabs.count())]
    assert "Associações" in tabs and "Robustez" in tabs
    window.export(tmp_path / "output")
    window.wait(120_000)
    assert (tmp_path / "output" / "tables.xlsx").exists()
    assert "associations" in pd.ExcelFile(tmp_path / "output" / "tables.xlsx").sheet_names
    assert (tmp_path / "output" / "figures" / "categories_cloud.pdf").exists()


def test_switch_language(window):
    new = window.apply_language("en")
    new.wait()
    new.wait()
    try:
        assert new.menuBar().actions()[0].text() == "File"
        assert new.panel_tabs.tabText(0) == "Variables"
        assert QSettings().value("language") == "en"
        assert "Axis 1" in new.figure_tabs.widget(0).figure.ax.get_xlabel()
    finally:
        new.modified = False
        new.close()
        set_language("pt_BR")


def test_initial_language(monkeypatch):
    from PySide6.QtCore import QLocale

    from modernmca.app import window as mod

    monkeypatch.setattr(mod.QLocale, "system", staticmethod(lambda: QLocale("pt_BR")))
    assert mod.initial_language() == "pt_BR"
    monkeypatch.setattr(mod.QLocale, "system", staticmethod(lambda: QLocale("de_DE")))
    assert mod.initial_language() == "en"
    QSettings().setValue("language", "pt_BR")
    assert mod.initial_language() == "pt_BR"


def test_help_and_guide(qtbot):
    from modernmca.app.common import HelpButton, MeasuresGuide, help_html

    button = HelpButton("V_Cramer", value=lambda: 0.52)
    qtbot.addWidget(button)
    button.click()
    assert "No seu resultado" in button.window.text.toHtml()
    assert "forte" in button.window.text.toHtml()
    guide = MeasuresGuide()
    qtbot.addWidget(guide)
    guide.search_box.setText("Cramér")
    visible = [guide.entries.item(i).text() for i in range(guide.entries.count()) if not guide.entries.item(i).isHidden()]
    assert visible and all(isinstance(v, str) for v in visible)
    assert "Referência" in help_html("chi2")


def test_inertia_selector_in_toolbar(window):
    """Main toolbar: Raw | Benzécri | Greenacre, in sync with the Analysis panel and with the axis labels."""
    actions = window.inertia_actions
    assert set(actions) == {"none", "benzecri", "greenacre"}
    assert actions["greenacre"].isChecked()
    for value in ("none", "benzecri", "greenacre"):
        actions[value].trigger()
        assert window.project.data["analysis"]["correction"] == value
        assert window.analysis_panel.correction.currentData() == value
        assert window.timer.isActive()  # the recomputation was scheduled
        window.recompute()
        window.wait()
        window.wait()
        assert window.analysis.model.correction_effective_ == value
    window.analysis_panel.correction.setCurrentIndex(window.analysis_panel.correction.findData("benzecri"))
    assert actions["benzecri"].isChecked()


def test_translated_headers():
    from modernmca.app.common import header

    set_language("en")
    assert header("mass") == "Mass"
    assert header("Ctr 2") == "Ctr 2"
    assert header("v.test 1") == "Test value 1"
    assert header("pct_expected_below_5") == "% expected < 5"
    assert header("Renda_alta") == "Renda_alta"  # user data stay as they are
    set_language("pt_BR")
    assert header("mass") == "Massa"
    assert header("p_permutation_3") == "p perm. eixo 3"


def test_open_example(qtbot, tmp_path):
    from modernmca.app.window import MainWindow

    set_language("en")
    j = MainWindow()
    j.confirm_on_close = False
    qtbot.addWidget(j)
    j.project.data["figures"]["adjust_labels"] = False
    path = j.open_example(tmp_path)
    assert path.name == "cultural_survey.acm.json" and (tmp_path / "cultural_survey.csv").exists()
    j.project.data["figures"]["adjust_labels"] = False
    j.recompute()
    j.wait()
    j.wait()
    assert j.analysis.model.n_variables_ == 8
    assert j.analysis.clusters.nunique() == 4
    assert j.analysis.cluster_name(3) == "Cultural pole"
    j.wait()


def test_gui_in_french(qtbot, tmp_path):
    """The French GUI: menus and panels, the French example, figure axes with a decimal comma, translated headers."""
    from modernmca.app.common import header
    from modernmca.app.window import MainWindow

    set_language("fr")
    try:
        j = MainWindow()
        j.confirm_on_close = False
        qtbot.addWidget(j)
        assert j.menuBar().actions()[0].text() == "Fichier"
        assert j.panel_tabs.tabText(1) == "Modalités"
        path = j.open_example(tmp_path)
        assert path.name == "enquete_culturelle.acm.json"
        j.project.data["figures"]["adjust_labels"] = False
        j.recompute()
        j.wait()
        j.wait()
        assert j.analysis.cluster_name(3) == "Pôle culturel"
        label = j.figure_tabs.widget(0).figure.ax.get_xlabel()
        assert label.startswith("Axe 1 (") and "," in label and "\u202f% de l'inertie ajustée" in label
        assert header("mass") == "Masse" and header("v.test 1") == "Valeur-test 1"
        assert "," in j.clustering_panel.suggested.text()
        j.wait()
    finally:
        set_language("pt_BR")


def _show_figure(window, fid):
    window.recompute()
    window.wait()
    window.wait()
    i = [e["id"] for e in window.specs].index(fid)
    window.figure_tabs.setCurrentIndex(i)
    window.wait()
    window.wait()
    return window.figure_tabs.widget(i).figure


def test_individual_labels_in_panel_and_figure_menu(window):
    from modernmca.i18n import tr

    p = window.clustering_panel
    p.labels_mode.setCurrentIndex(p.labels_mode.findData("none"))
    assert window.project.data["figures"]["individuals"]["labels"] == "none"
    assert not p.n_labels.isEnabled()
    assert _show_figure(window, "individuals_cloud").labels == {}

    menu = window.build_figure_menu("individuals_cloud", "background")
    sub = menu.actions()[-1].menu()
    next(a for a in sub.actions() if a.text() == tr("ui.labels_ind.all")).trigger()
    assert window.project.figure_options("individuals_cloud") == {"labels": "all"}
    fig = _show_figure(window, "individuals_cloud")
    assert len(fig.labels) > 0

    ind = str(window.analysis.model.row_index_[0])
    menu = window.build_figure_menu("individuals_cloud", "point", ind)
    next(a for a in menu.actions() if a.text() == tr("ui.figure.hide_ind", name=ind)).trigger()
    assert window.project.data["figures"]["individuals"]["force"] == {ind: "hide"}
    assert ind not in _show_figure(window, "individuals_cloud").labels

    from modernmca.app.panels import IndividualsDialog

    dialog = IndividualsDialog(window.analysis, window.project.data["figures"]["individuals"]["force"])
    dialog.search_box.setText(ind)
    visible = [i for i in range(dialog.table.rowCount()) if not dialog.table.isRowHidden(i)]
    assert visible and all(ind in dialog.table.item(i, 0).text() for i in visible)
    dialog.all_automatic()
    dialog.search_box.setText("")
    dialog.table.selectRow(1)
    dialog.set_selected("show")
    p.set_forced(dialog.forced())
    assert window.project.data["figures"]["individuals"]["force"] == {str(window.analysis.model.row_index_[1]): "show"}


def test_right_click_finds_label_point_and_background(window):
    from matplotlib.backend_bases import MouseEvent

    window.project.data["figures"]["individuals"]["labels"] = "none"
    fig = _show_figure(window, "individuals_cloud")
    canvas = window.figure_tabs.widget(window.figure_tabs.currentIndex())
    collection, ids = fig.points[0]
    x, y = fig.ax.transData.transform(collection.get_offsets()[0])
    event = MouseEvent("button_press_event", canvas.canvas, x, y, button=3)
    assert canvas.target(event) == ("point", ids[0])
    x0, y0 = fig.ax.transAxes.transform((0.999, 0.999))
    assert canvas.target(MouseEvent("button_press_event", canvas.canvas, x0, y0, button=3))[0] == "background"


def test_tables_computed_in_background_and_updated_in_place(window):
    assert "categories" in window._base_tables
    views = [window.table_tabs.widget(i) for i in range(window.table_tabs.count())]
    window.project.data["categories"].setdefault("Renda_alta", {})["label"] = "Renda alta!"
    window.recompute()
    window.wait()
    window.wait()
    assert [window.table_tabs.widget(i) for i in range(window.table_tabs.count())] == views
    cat = next(v for v in views if v.objectName() == "table_categories").model().df
    assert cat.loc["Renda_alta", "label"] == "Renda alta!"


def test_marker_icons_are_fast():
    import time

    from modernmca.app import panels
    from modernmca.viz.markers import CATALOG

    panels._ICONS.clear()
    start = time.perf_counter()
    icons = [panels.marker_icon(c, "#123456") for c in CATALOG]
    assert time.perf_counter() - start < 0.5
    assert all(not i.isNull() for i in icons)


def test_test_results_remain_after_color_change(window):
    pt = window.tests_panel
    pt.all_pairs()
    window.wait()
    window.wait()
    assert len(pt.tab_pairs.model().df)
    model = window.analysis.model
    window.project.data["categories"].setdefault("Renda_alta", {})["color"] = "#ff0000"
    window.recompute()
    window.wait()
    window.wait()
    assert window.analysis.associations is not None and len(pt.tab_pairs.model().df)
    assert window.analysis.model.F_ is model.F_  # the MCA was not redone
    window.project.data["variables"].setdefault("Midia", {})["role"] = "ignored"
    window.recompute()
    window.wait()
    window.wait()
    assert window.analysis.associations is None and not len(pt.tab_pairs.model().df)


def test_figure_appears_before_label_adjustment(window, monkeypatch):
    from modernmca.viz import labels

    labels.clear_cache()
    window.project.data["figures"]["adjust_labels"] = True
    canvas = window.figure_tabs.widget(0)
    shown = []
    original = canvas.show
    monkeypatch.setattr(canvas, "show", lambda f: shown.append(f.pending) or original(f))
    window.recompute()
    for _ in range(4):
        window.wait()
    assert shown[:2] == [True, False]
    assert not canvas.adjusting.isVisibleTo(canvas)


def test_save_figure_writes_300_dpi(window, tmp_path):
    from PIL import Image

    window.save_figure("categories_cloud", tmp_path / "figure.png")
    window.wait()
    window.wait()
    with Image.open(tmp_path / "figure.png") as img:
        assert round(img.info["dpi"][0]) == 300
    window.save_figure("categories_cloud", tmp_path / "figure.svg")
    window.wait()
    assert (tmp_path / "figure.svg").read_text(encoding="utf-8").lstrip().startswith("<?xml")


def test_cancel_long_task(window):
    import time

    from modernmca.i18n import tr

    def long(p):
        for i in range(500):
            p("x", i, 500)
            time.sleep(0.01)
        return "end"

    done = []
    window.run(long, done.append, pool=window.tests_pool)
    assert not window.bt_cancel.isHidden()
    window.cancel_tasks()
    window.wait()
    assert done == []
    assert window.status.text() == tr("ui.status.cancelled")
    assert window.bt_cancel.isHidden()


def test_releasing_label_does_not_redo_figure(window):
    canvas = window.figure_tabs.widget(0)
    fig = canvas.figure
    key = next(k for k in fig.labels if not k.startswith("sup:"))
    canvas.drag(key, 0.2, 0.1)
    window.wait()
    assert canvas.figure is fig and not canvas.outdated
    assert fig.labels[key].arrow is not None and fig.labels[key].arrow.xyann == pytest.approx(
        fig.labels[key].text.get_position())


def test_mouse_drag_redraws_only_the_label(window):
    from matplotlib.backend_bases import MouseEvent, PickEvent

    canvas = window.figure_tabs.widget(0)
    fig = canvas.figure
    key = next(k for k in fig.labels if not k.startswith("sup:"))
    r = fig.labels[key]
    x, y = fig.ax.transData.transform(r.text.get_position())
    press = MouseEvent("button_press_event", canvas.canvas, x, y, button=1)
    canvas._grab(PickEvent("pick_event", canvas.canvas, press, r.text))
    assert r.text.get_animated()
    canvas._move(MouseEvent("motion_notify_event", canvas.canvas, x + 30, y + 20, button=1))
    canvas._release(MouseEvent("button_release_event", canvas.canvas, x + 30, y + 20, button=1))
    assert not r.text.get_animated()
    dx, dy = window.project.offsets("categories_cloud")[key]
    assert abs(dx) + abs(dy) > 0
