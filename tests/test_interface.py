"""GUI that guides the user: start screen, recent files, instructions, undo/redo, warnings, tables (sort, search,
copy, save), categories in batch, tooltip and click on points and the window state."""
from __future__ import annotations

import os
import warnings

import pandas as pd
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")
pytest.importorskip("pytestqt")

from PySide6.QtCore import QSettings, Qt  # noqa: E402

from modernmca.i18n import tr  # noqa: E402

CONFIG = {"format": "auto", "id_column": "auto", "separator": "auto", "position": "auto", "grouping": None}


@pytest.fixture(autouse=True)
def _environment(tmp_path, qapp):
    QSettings.setDefaultFormat(QSettings.IniFormat)
    QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, str(tmp_path / "config"))
    qapp.setOrganizationName("ModernMCA-testes-interface")
    QSettings().clear()
    warnings.simplefilter("ignore")
    yield


@pytest.fixture
def empty(qtbot):
    from modernmca.app.window import MainWindow

    j = MainWindow()
    j.confirm_on_close = False
    qtbot.addWidget(j)
    yield j
    j.modified = False
    j.wait()


@pytest.fixture
def window(empty, tmp_path, X_synth):
    X_synth.to_csv(tmp_path / "data.csv")
    empty.open_data(tmp_path / "data.csv", CONFIG)
    empty.project.data["figures"]["adjust_labels"] = False
    empty.history.merges = 0
    empty.recompute()
    empty.wait()
    empty.wait()
    return empty


def test_start_screen_and_recent_files(empty, tmp_path, X_synth):
    assert empty.right_stack.currentWidget() is empty.start_screen
    X_synth.to_csv(tmp_path / "data.csv")
    empty.open_data(tmp_path / "data.csv", CONFIG)
    empty.wait()
    assert empty.right_stack.currentWidget() is empty.right_split
    from modernmca.app.interface import recent

    assert recent()[0] == str((tmp_path / "data.csv").resolve())
    empty.start_screen.update()
    assert empty.start_screen.entries.item(0).data(Qt.UserRole) == recent()[0]
    empty._build_recent()
    assert any(a.text() == "data.csv" for a in empty.recent_menu.actions())


def test_dismissible_instructions(empty):
    from modernmca.app.interface import show_instructions

    strip = empty.strips[0]
    assert strip.isVisibleTo(empty.panel_tabs.widget(0).widget())
    strip.dismiss()
    assert not strip.isVisibleTo(empty.panel_tabs.widget(0).widget())
    show_instructions(True, empty.strips)
    assert strip.isVisibleTo(empty.panel_tabs.widget(0).widget())
    show_instructions(False, empty.strips)
    assert not any(f.isVisibleTo(f.parentWidget()) for f in empty.strips)


def test_undo_and_redo(window):
    window.project.data["categories"].setdefault("Renda_alta", {})["color"] = "#ff0000"
    window.changed()
    window.project.data["clustering"]["k"] = 2
    window.changed()
    assert window.undo_action.isEnabled()
    window.undo()
    assert window.project.data["clustering"]["k"] is None
    assert window.project.category("Renda_alta").get("color") == "#ff0000"
    window.undo()
    assert not window.project.category("Renda_alta").get("color")
    assert not window.undo_action.isEnabled()
    window.redo()
    window.redo()
    assert window.project.data["clustering"]["k"] == 2
    assert window.clustering_panel.k.value() == 2
    window.wait()
    window.wait()
    assert window.analysis.clusters.nunique() == 2


def test_warnings_center():
    from modernmca.app.interface import warning_action, warnings_html
    from modernmca.core.messages import MCAWarning

    warning = MCAWarning("warning.constant_variable", variables=["X"])
    assert warning_action(warning) == tr("action.warning.constant_variable")
    text = warnings_html([warning])
    assert tr("ui.warnings.what_to_do") in text and "X" in text
    assert tr("ui.warnings.none") in warnings_html([])


def test_every_warning_says_what_to_do():
    from modernmca.i18n import CATALOGS

    for cat in CATALOGS.values():
        warning_list = {k for k in cat if k.startswith("warning.")}
        assert {f"action.{k}" for k in warning_list} <= set(cat)


def test_warnings_button(window):
    from modernmca.core.messages import MCAWarning

    window.show_warnings([MCAWarning("warning.missing_weights", n=3)])
    assert window.bt_warnings.isVisibleTo(window) and "1" in window.bt_warnings.text()
    window.view_warnings()
    assert "3" in window._warnings_dialog.text.toPlainText()
    window.show_warnings([])
    assert not window.bt_warnings.isVisibleTo(window)


def _view(window, name):
    return next(window.table_tabs.widget(i) for i in range(window.table_tabs.count())
                if window.table_tabs.widget(i).objectName() == f"table_{name}")


def test_tables_sort_search_copy_and_save(window, tmp_path):
    view = _view(window, "categories")
    model = view.model()
    col = list(model.df.columns).index("Ctr 1")
    view.sortByColumn(col, Qt.DescendingOrder)
    values = [model.index(r, col).data(Qt.UserRole) for r in range(model.rowCount())]
    numbers = [v for v in values if isinstance(v, float)]
    assert numbers == sorted(numbers, reverse=True)
    window.table_tabs.setCurrentWidget(view)
    window.tables_bar.search_box.setText("renda")
    assert 0 < model.rowCount() < len(model.df)
    tsv = view.tsv_text(only_selection=False)
    assert tsv.count("\n") == model.rowCount() and "Renda" in tsv
    path = window.tables_bar.save(tmp_path / "cat.csv")
    assert len(pd.read_csv(path, index_col=0)) == model.rowCount()
    window.tables_bar.save(tmp_path / "cat.xlsx")
    assert (tmp_path / "cat.xlsx").exists()
    window.tables_bar.search_box.clear()
    assert model.rowCount() == len(model.df)


def test_table_highlights(window):
    from modernmca.app.common import PandasModel

    df = pd.DataFrame({"Ctr 1": [50.0, 30.0, 20.0, None], "v.test 1": [2.5, -3.0, 0.5, 1.0],
                       "p_permutation": [0.01, 0.2, 0.04, None]})
    m = PandasModel(df)
    assert m.highlight(0, 0) == "above" and m.highlight(1, 0) is None  # mean = 100/3
    assert m.highlight(0, 1) == "positive" and m.highlight(1, 1) == "negative" and m.highlight(2, 1) is None
    assert m.highlight(0, 2) == "significant" and m.highlight(1, 2) is None
    assert m.data(m.index(0, 0), Qt.FontRole).bold()


def test_categories_frequencies_search_and_batch(window):
    pc = window.categories_panel
    i = pc.row("Renda_alta")
    n = int((window.reading.variables["Renda"] == "alta").sum())
    assert pc.table.item(i, 7).text() == str(n)
    pc.search_box.setText("regiao")
    visible = [r for r in range(pc.table.rowCount()) if not pc.table.isRowHidden(r)]
    assert visible and all("Regiao" in pc.table.item(r, 0).text() for r in visible)
    pc.search_box.clear()
    pc.apply_batch(["Renda_alta", "Renda_baixa"], marker="D", label_mode="show")
    assert window.project.category("Renda_alta")["marker"] == "D"
    assert window.project.category("Renda_baixa")["label_mode"] == "show"
    menu = pc.build_batch_menu(["Renda_alta"])
    next(a for a in menu.actions() if a.text() == tr("ui.cat.batch_default")).trigger()
    assert "marker" not in window.project.category("Renda_alta")


def test_tooltip_and_click_on_point_select_table_row(window):
    from matplotlib.backend_bases import MouseEvent

    canvas = window.figure_tabs.widget(0)
    fig = canvas.figure
    collection, ids = fig.points[0]
    x, y = fig.ax.transData.transform(collection.get_offsets()[0])
    event = MouseEvent("motion_notify_event", canvas.canvas, x, y)
    assert canvas.hint(event).startswith(fig.names[ids[0]])
    assert window.select_in_table(ids[0])
    view = window.table_tabs.currentWidget()
    row = view.selectionModel().selectedRows()[0].row()
    assert str(view.model().headerData(row, Qt.Vertical)) == str(ids[0])


def test_window_state_is_remembered(qtbot, empty):
    from modernmca.app.window import MainWindow

    empty.panel_tabs.setCurrentIndex(3)
    empty.division.setSizes([300, 1100])
    empty.close()
    new = MainWindow()
    new.confirm_on_close = False
    qtbot.addWidget(new)
    assert new.panel_tabs.currentIndex() == 3


@pytest.fixture
def theme_restored(qapp):
    """The theme applies to the whole application: each test that changes it goes back to the system's at the end."""
    from modernmca.app import theme

    yield theme
    theme.apply_theme("system", qapp, save=False)


def test_appearance_from_view_menu(window, theme_restored, qapp):
    from PySide6.QtGui import QColor, QPalette

    from modernmca.app.common import PandasModel, help_html
    from modernmca.app.panels import marker_icon

    theme = theme_restored
    light = window.palette().color(QPalette.Window).lightness()
    assert set(window.theme_actions) == {"system", "light", "dark"} and window.theme_actions["system"].isChecked()
    window.theme_actions["dark"].trigger()
    qapp.processEvents()  # the new palette reaches the widgets through events
    assert theme.current_theme() == "dark" and theme.dark() and QSettings().value("appearance") == "dark"
    assert window.theme_actions["dark"].isChecked() and not window.theme_actions["system"].isChecked()
    assert window.palette().color(QPalette.Window).lightness() < 80 < light
    # highlights and auxiliary texts readable on the dark background
    m = PandasModel(pd.DataFrame({"v.test 1": [2.5, -3.0]}))
    blue = m.data(m.index(0, 0), Qt.ForegroundRole).color()
    assert blue.lightness() > 140 and blue == theme.color("blue")
    assert theme.color("secondary").lightness() > 128 and theme.color("background") == window.palette().color(QPalette.AlternateBase)
    assert theme.color("background").name() in help_html("V_Cramer", value=0.5)
    assert marker_icon("o", "#333333").pixmap(20, 20).toImage().pixelColor(1, 1) == QColor("white")
    assert window.categories_panel.table.rowCount() > 0  # reloaded with the icons for the dark background
    window.theme_actions["light"].trigger()
    assert not theme.dark() and theme.color("blue") == QColor("#1a5fb4")
    assert marker_icon("o", "#333333").pixmap(20, 20).toImage().pixelColor(1, 1).alpha() == 0
    window.theme_actions["system"].trigger()
    qapp.processEvents()
    assert theme.current_theme() == "system" and window.palette().color(QPalette.Window).lightness() == light


def test_preferences_theme_without_reopening_window(empty, theme_restored):
    from modernmca.app.window import PreferencesDialog

    dialog = PreferencesDialog(empty)
    assert [dialog.theme.itemData(i) for i in range(dialog.theme.count())] == ["system", "light", "dark"]
    assert dialog.theme.currentData() == "system"
    dialog.deleteLater()
    assert empty.apply_preferences("", "dark") is empty  # same language: the same window, now dark
    assert theme_restored.dark() and empty.theme_actions["dark"].isChecked()
    assert PreferencesDialog(empty).theme.currentData() == "dark"


def test_saved_theme_applied_on_open(qapp, theme_restored):
    from PySide6.QtGui import QPalette

    theme = theme_restored
    assert theme.saved_theme() == "system"
    light = qapp.palette().color(QPalette.Window)
    assert theme.prepare(qapp) == "system" and qapp.palette().color(QPalette.Window) == light
    assert isinstance(qapp.style(), theme.ThemeStyle)  # the system's Fusion can be dark too
    QSettings().setValue("appearance", "dark")
    assert theme.saved_theme() == "dark"
    assert theme.prepare(qapp) == "dark" and theme.current_theme() == "dark"
    assert qapp.palette().color(QPalette.Window).lightness() < 80
    assert isinstance(qapp.style(), theme.ThemeStyle) and QSettings().value("appearance") == "dark"
    QSettings().setValue("appearance", "invalid")
    assert theme.saved_theme() == "system"


def test_instruction_strip_follows_theme(qtbot, qapp, theme_restored):
    from modernmca.app.interface import InstructionStrip

    strip = InstructionStrip("variables")
    qtbot.addWidget(strip)
    strip.resize(400, 50)
    strip.show()

    def background():
        image = strip.grab().toImage()
        return image.pixelColor(5, image.height() // 2)

    assert background().lightness() > 200
    theme_restored.apply_theme("dark", save=False)
    qapp.processEvents()
    assert background().lightness() < 80
