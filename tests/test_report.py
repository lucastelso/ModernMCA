"""Report: methods text, assisted reading, formatted tables and the HTML (also in Export everything)."""
from __future__ import annotations

import os
import warnings

import pandas as pd
import pytest

from modernmca import report
from modernmca.analysis import Analysis
from modernmca.project import Project


@pytest.fixture(scope="module")
def analysis(tmp_path_factory):
    from modernmca.example import cultural_survey, cultural_survey_project

    folder = tmp_path_factory.mktemp("rel")
    cultural_survey().to_csv(folder / "data.csv")
    data = cultural_survey_project(folder / "data.csv")
    data["tests"]["n_perm"] = 99
    p = Project(data)
    p.set_data(folder / "data.csv")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return Analysis(p).run(statistical_tests=True)


def test_methods_text(analysis):
    text = " ".join(report.methods_text(analysis, "pt_BR"))
    assert "240 indivíduos" in text and "8 variáveis ativas" in text and "27 categorias ativas" in text
    assert "Greenacre" in text and "Ward" in text and "4 classes" in text
    assert "99 permutações" in text and "semente 42" in text
    en = " ".join(report.methods_text(analysis, "en"))
    assert "240 individuals" in en and "Ward's hierarchical clustering" in en


def test_methods_text_with_passive(analysis):
    analysis.cfg["categories"]["Renda_alta"] = {"passive": True}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        b = Analysis(Project(analysis.project.data, analysis.project.path)).run(statistical_tests=False)
    text = " ".join(report.methods_text(b, "pt_BR"))
    assert "passivas" in text and "específica" in text
    analysis.cfg["categories"]["Renda_alta"] = {"label": "Renda: alta"}


def test_axis_and_cluster_reading(analysis):
    axes = report.axis_reading(analysis, "pt_BR")
    assert len(axes) == 2 and axes[0].startswith("Eixo 1") and "opõe" in axes[0]
    m = analysis.model
    ctr = m.column_contributions(2)
    main = ctr.iloc[:, 0].idxmax()
    assert analysis.project.labels().get(main, main) in axes[0]
    clusters = report.cluster_reading(analysis, "pt_BR")
    assert len(clusters) == 4 and any("Polo cultural" in c and "Música: erudita" in c for c in clusters)


def test_publication_table():
    df = pd.DataFrame({"Ctr 1": [12.3456, None], "n": [3, 4], "p_value": [0.01234, 0.5]}, index=["a", "b"])
    pt = report.publication_table(df, "pt_BR")
    assert list(pt.columns)[1] == "n" and pt.iloc[0, 0] == "12,35" and pt.iloc[0, 2] == "0,012" and pt.iloc[1, 0] == ""
    en = report.publication_table(df, "en")
    assert en.iloc[0, 0] == "12.35"


def test_standalone_html_report(analysis, tmp_path):
    path = report.html_report(analysis, tmp_path / "rel.html", "pt_BR")
    text = path.read_text(encoding="utf-8")
    for section in ("Métodos", "Leitura assistida", "Figuras", "Tabelas", "Como citar o programa"):
        assert f"<h2>{section}</h2>" in text
    assert text.count("data:image/png;base64,") >= 5
    assert "<caption>Autovalores" in text and "Polo cultural" in text


def test_export_everything_writes_report_and_methods(analysis, tmp_path):
    from modernmca.export import export_everything

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        export_everything(analysis, tmp_path / "output", formats=("png",))
    html = (tmp_path / "output" / "report.html").read_text(encoding="utf-8")
    assert 'src="figures/categories_cloud.png"' in html and "base64" not in html
    assert (tmp_path / "output" / "methods.md").read_text(encoding="utf-8").startswith("## Métodos")


# ---------------------------------------------------------------------------------------------------- interface
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def test_methods_text_and_report_window(qtbot, qapp, tmp_path, X_synth):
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
    dialog = j.methods_text()
    assert "Métodos" in dialog.text.toPlainText()
    assert dialog.save(tmp_path / "m.md").read_text(encoding="utf-8").startswith("## Métodos")
    j.export_report(tmp_path / "r.html")
    j.wait()
    j.wait()
    assert (tmp_path / "r.html").exists()
    j.modified = False
    j.wait()
