"""Project file, full run (Analysis), export and command line."""
from __future__ import annotations

import json
import warnings

import pandas as pd
import pytest

from modernmca import cli
from modernmca.analysis import Analysis
from modernmca.core.messages import MCAError, MCAWarning
from modernmca.export import export_everything
from modernmca.project import SCHEMA, Project


@pytest.fixture
def project(tmp_path, X_synth):
    data = X_synth.assign(Nota=range(len(X_synth)))
    data.loc[data.index[:3], "Renda"] = None
    data.to_csv(tmp_path / "data.csv")
    weights = pd.DataFrame({"P1": range(len(X_synth)), "P2": 1}, index=X_synth.index)
    weights.to_csv(tmp_path / "weights.csv")
    p = Project({
        "variables": {"Midia": {"role": "supplementary"}, "Nota": {"role": "numeric"},
                      "Renda": {"missing": "passive", "name": "Renda familiar"},
                      "Lazer": {"group": "Estilo de vida"}, "Idade": {"group": "Estilo de vida"}},
        "categories": {"Renda_alta": {"label": "Renda: alta", "marker": "o_hollow"}},
        "analysis": {"orientation": {"0": ["Renda_alta", 1]}},
        "clustering": {"k": 3, "n_axes": 2, "names": {"1": "Primeira"}},
        "supplementary": {"weighted": {"path": None, "labels": {"P1": "Peso 1"}}, "n_perm": 99},
        "tests": {"n_perm": 99, "circularity": ["Escola"]},
        "figures": {"adjust_labels": False},
    })
    p.set_data(tmp_path / "data.csv")
    p.set_data(tmp_path / "weights.csv", p.data["supplementary"]["weighted"])
    return p


def test_save_and_load_with_relative_paths(project, tmp_path):
    dest = project.save(tmp_path / "sub" / "p.acm.json")
    raw_bytes = json.loads(dest.read_text(encoding="utf-8"))
    assert raw_bytes["schema"] == SCHEMA
    assert raw_bytes["data"]["path"] == "../data.csv"
    p2 = Project.load(dest)
    assert p2.data_path() == (tmp_path / "data.csv").resolve()
    assert p2.warnings == []
    assert p2.data["variables"]["Midia"]["role"] == "supplementary"
    assert p2.data["analysis"]["correction"] == "greenacre"  # default filled in


def test_warning_when_data_change(project, tmp_path):
    dest = project.save(tmp_path / "p.acm.json")
    with open(tmp_path / "data.csv", "a", encoding="utf-8") as f:
        f.write("\n")
    with pytest.warns(MCAWarning) as reg:
        Project.load(dest)
    assert any(w.message.code == "warning.project_file_changed" for w in reg)


def test_newer_schema(tmp_path):
    (tmp_path / "p.acm.json").write_text(json.dumps({"schema": SCHEMA + 1}), encoding="utf-8")
    with pytest.raises(MCAError):
        Project.load(tmp_path / "p.acm.json")


def test_offsets(project):
    project.store_offset("cloud", "Renda_alta", 0.1, 0.2)
    assert project.offsets("cloud") == {"Renda_alta": (0.1, 0.2)}
    project.restore_labels("cloud", "Renda_alta")
    assert project.offsets("cloud") == {}


@pytest.fixture
def analysis(project):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return Analysis(project).run()


def test_full_analysis(analysis):
    m = analysis.model
    assert m.specific_ and m.passive_categories_ == ["Renda_ND"]
    assert m.G_[list(m.categories_).index("Renda_alta"), 0] > 0  # orientation applied
    assert set(analysis.clusters.unique()) == {1, 2, 3}
    assert analysis.cluster_name(1) == "Primeira"
    assert analysis.sup_categorical.index[0].startswith("Midia_")
    assert analysis.sup_weighted.loc["P1", "label"] == "Peso 1"
    assert analysis.kruskal is not None and analysis.correlations is not None
    assert list(analysis.circularity.index.get_level_values(0)) == ["with", "without"]
    assert len(analysis.robustness) == m.n_variables_
    assert any(a.code == "warning.missing_passive" for a in analysis.warnings)
    tabs = analysis.tables()
    for name in ("eigenvalues", "categories", "above_mean", "variables", "individuals", "hac_clusters",
                 "hac_merges", "hac_characterization", "hac_typical", "associations", "cluster_x", "robustness"):
        assert name in tabs, name
    assert tabs["categories"].loc["Renda_alta", "label"] == "Renda: alta"


def test_default_figures(analysis):
    ids = [e["id"] for e in analysis.figure_specs()]
    assert ids[:2] == ["categories_cloud", "active_categories_cloud"]
    assert {"individuals_cloud", "supplementary_individuals", "cluster_highlight_1", "dendrogram", "jumps",
            "eigenvalues", "associations"} <= set(ids)
    fig = analysis.figure({"id": "categories_cloud", "kind": "categories", "supplementary": True})
    legends = [t.get_text() for t in fig.ax.get_legend().get_texts()]
    assert "Estilo de vida" in legends and "Renda familiar" in legends


def test_export_everything(analysis, tmp_path):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        files = export_everything(analysis, tmp_path / "output", formats=("png", "svg"))
    names = {a.name for a in files}
    assert {"categories_cloud.png", "categories_cloud.svg", "tables.xlsx", "interactive_map.html",
            "project.acm.json", "above_mean.csv"} <= names
    sheets = pd.ExcelFile(tmp_path / "output" / "tables.xlsx").sheet_names
    assert "above_mean" in sheets and "eigenvalues" in sheets
    from openpyxl import load_workbook

    ws = load_workbook(tmp_path / "output" / "tables.xlsx")["above_mean"]
    assert any(c.font.bold for row in ws.iter_rows(min_row=2) for c in row if c.value is not None)
    reopened = Project.load(tmp_path / "output" / "project.acm.json")
    assert reopened.data_path().exists()


def test_cli_generate_and_selftest(project, tmp_path, capsys):
    dest = project.save(tmp_path / "p.acm.json")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        assert cli.main(["generate", str(dest), "--saida", str(tmp_path / "out"), "--formatos", "png",
                         "--sem-testes", "--sem-html"]) == 0
    assert (tmp_path / "out" / "figures" / "categories_cloud.png").exists()
    assert cli.main(["--selftest"]) == 0
    assert "selftest ok" in capsys.readouterr().out


def test_association_map_without_tests_says_what_to_do(tmp_path):
    import warnings

    from modernmca.analysis import Analysis
    from modernmca.core.messages import MCAError
    from modernmca.example import example_data
    from modernmca.i18n import set_language

    example_data().to_csv(tmp_path / "d.csv")
    p = Project({"figures": {"adjust_labels": False}})
    p.set_data(tmp_path / "d.csv")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        a = Analysis(p).run(statistical_tests=False)
    set_language("en")
    with pytest.raises(MCAError, match="All pairs"):
        a.figure({"id": "associations", "kind": "associations"})
    set_language("pt_BR")


def test_command_line_does_not_abort_on_cp1252_console(monkeypatch):
    import io

    raw_bytes = io.BytesIO()
    output = io.TextIOWrapper(raw_bytes, encoding="cp1252")
    monkeypatch.setattr("sys.stdout", output)
    cli._safe_output()
    print("λ1 = 0,41; χ² = 3,2; Música")
    output.flush()
    assert "?1 = 0,41; ?² = 3,2".encode("cp1252") in raw_bytes.getvalue() and "Música".encode("cp1252") in raw_bytes.getvalue()
