"""Data preparation in the project: recoding (merge, rename, missing) and rare categories."""
from __future__ import annotations

import os
import warnings

import numpy as np
import pandas as pd
import pytest

from modernmca.analysis import Analysis
from modernmca.core import inputs
from modernmca.project import Project


def test_recode_merges_renames_and_sets_missing():
    V = pd.DataFrame({"a": ["x", "y", "z", np.nan], "b": ["1", "2", "1", "2"]}, dtype=object)
    R = inputs.recode(V, {"a": {"x": "xy", "y": "xy", "z": ""}, "b": {"1": "um"}})
    assert R["a"].tolist()[:2] == ["xy", "xy"] and R["a"].isna().tolist() == [False, False, True, True]
    assert R["b"].tolist() == ["um", "2", "um", "2"]
    assert V["a"].tolist()[0] == "x"  # the original table does not change
    assert inputs.recode(V, {}) is V


def test_merge_already_recoded_categories():
    p = Project()
    p.merge_categories("v", ["a", "b", "c", "d"], ["a", "b"], "ab")
    assert p.recoding("v") == {"a": "ab", "b": "ab"}
    p.merge_categories("v", ["a", "b", "c", "d"], ["ab", "c"], "abc")
    assert p.recoding("v") == {"a": "abc", "b": "abc", "c": "abc"}
    p.set_recoding("v", {"a": "a"})
    assert "v" not in p.data["recoding"]


@pytest.fixture
def project(tmp_path, X_synth):
    X_synth.to_csv(tmp_path / "data.csv")
    p = Project({"tests": {"n_perm": 49}})
    p.set_data(tmp_path / "data.csv")
    return p


def _run(p):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return Analysis(p).run(statistical_tests=False)


def test_analysis_uses_recoding_and_file_is_unchanged(project, tmp_path):
    before = (tmp_path / "data.csv").read_bytes()
    project.set_recoding("Escola", {"medio": "basica", "fund": "basica"})
    a = _run(project)
    cats = set(a.model.categories_)
    assert "Escola_basica" in cats and "Escola_medio" not in cats and "Escola_fund" not in cats
    assert (tmp_path / "data.csv").read_bytes() == before
    b = Analysis(Project(project.data, project.path))
    b.reading = a.reading
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        b.run(statistical_tests=False, previous=a)
    assert b.model.F_ is a.model.F_  # same recoding: reused
    project.set_recoding("Escola", {})
    c = Analysis(Project(project.data, project.path))
    c.reading = a.reading
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        c.run(statistical_tests=False, previous=a)
    assert "Escola_medio" in set(c.model.categories_)


def test_rare_categories_warning(tmp_path, X_synth):
    X = X_synth.copy()
    X.iloc[0, X.columns.get_loc("Renda")] = "rarissima"
    X.to_csv(tmp_path / "data.csv")
    p = Project()
    p.set_data(tmp_path / "data.csv")
    a = _run(p)
    assert a.rare_categories() == ["Renda_rarissima"]
    warning = next(x for x in a.warnings if x.code == "warning.rare_categories")
    assert "Renda_rarissima" in str(warning)
    p.data["categories"]["Renda_rarissima"] = {"passive": True}
    assert _run(p).rare_categories() == []


# ---------------------------------------------------------------------------------------------------- interface
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture
def window(qtbot, qapp, tmp_path, X_synth):
    pytest.importorskip("pytestqt")
    from PySide6.QtCore import QSettings

    from modernmca.app.window import MainWindow

    QSettings.setDefaultFormat(QSettings.IniFormat)
    QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, str(tmp_path / "config"))
    X = X_synth.copy()
    X.iloc[0, X.columns.get_loc("Renda")] = "rarissima"
    X.to_csv(tmp_path / "data.csv")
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


def test_merge_categories_from_panel(window):
    assert window.merge_categories(["Renda_alta", "Renda_rarissima"], "alta")
    assert window.project.recoding("Renda") == {"rarissima": "alta"}
    cats = [c for c, _, _ in window.categories_panel.categories()]
    assert "Renda_rarissima" not in cats and "Renda_alta" in cats
    window.recompute()
    window.wait()
    window.wait()
    assert "Renda_rarissima" not in set(window.analysis.model.categories_)
    assert not window.merge_categories(["Renda_alta", "Escola_pos"], "x")  # different variables


def test_recode_dialog(window):
    from modernmca.app.recode import RecodeDialog

    d = RecodeDialog("Midia", window.reading.variables["Midia"], {}, window)
    rows = {d.table.item(i, 0).text(): i for i in range(d.table.rowCount())}
    d.table.selectRow(rows["radio"])
    d.merge_selected("audio")
    d.table.clearSelection()
    d.table.selectRow(rows["tv"])
    d.mark_selected_missing()
    assert d.replacements() == {"radio": "audio", "tv": ""}
    assert window.recode_variable("Midia", d.replacements())
    window.recompute()
    window.wait()
    window.wait()
    assert "Midia_audio" in set(window.analysis.model.categories_)
    d.original()
    assert d.replacements() == {}


def test_rare_categories_dialog(window):
    from modernmca.app.recode import RareDialog

    d = RareDialog(window)
    assert d.table.rowCount() == 1 and d.table.item(0, 0).text() == "Renda_rarissima"
    d.passive()
    assert window.project.category("Renda_rarissima")["passive"] is True
    window.recompute()
    window.wait()
    window.wait()
    assert RareDialog(window).table.rowCount() == 0
