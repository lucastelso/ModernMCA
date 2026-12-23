"""Texts of the "?" button: the same entries in every language and coverage of every measure, parameter and column
shown."""
from __future__ import annotations

import re
import warnings
from pathlib import Path

import pandas as pd
import pytest

from modernmca import help
from modernmca.analysis import Analysis
from modernmca.project import Project

SRC = Path(__file__).parents[1] / "src" / "modernmca"


def test_same_entries_in_every_language():
    en = help.CATALOGS["en"]
    for language, cat in help.CATALOGS.items():
        assert set(cat) == set(en), language
        for key in en:
            assert cat[key]["title"] and cat[key]["measures"], (language, key)
            assert set(cat[key]) == {"title", "measures", "reading", "caveats", "ref"}
            assert bool(cat[key]["ref"]) == bool(en[key]["ref"]), (language, key)


@pytest.fixture(scope="module")
def full_tables(tmp_path_factory):
    from modernmca.example import example_data

    folder = tmp_path_factory.mktemp("help")
    X = example_data().assign(Nota=range(60))
    X.to_csv(folder / "data.csv")
    pd.DataFrame({"P1": range(60), "P2": 1}, index=X.index).to_csv(folder / "weights.csv")
    X.iloc[:5].drop(columns="Nota").to_csv(folder / "new.csv")
    p = Project({"variables": {"Midia": {"role": "supplementary"}, "Nota": {"role": "numeric"}},
                 "tests": {"n_perm": 49, "circularity": ["Renda"]}, "supplementary": {"n_perm": 49}})
    p.set_data(folder / "data.csv")
    p.data["supplementary"]["weighted"] = {}
    p.set_data(folder / "weights.csv", p.data["supplementary"]["weighted"])
    p.data["supplementary"]["individuals"] = {}
    p.set_data(folder / "new.csv", p.data["supplementary"]["individuals"])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return Analysis(p).run().tables()


def test_every_shown_column_has_help(full_tables):
    expected = {"eigenvalues", "categories", "above_mean", "variables", "individuals", "supplementary_categorical",
                 "supplementary_weighted", "supplementary_individuals", "hac_clusters", "hac_merges", "hac_summary",
                 "hac_characterization", "hac_typical", "hac_profile", "associations", "cluster_x", "circularity",
                 "kruskal", "correlations", "robustness"}
    assert expected <= set(full_tables)
    missing = set()
    for name, tab in full_tables.items():
        index_names = [n for n in tab.index.names if n and n != "id"]  # "id" is the index of the user's data
        for col in list(tab.columns) + index_names:
            key = help.column_key(col)
            for language in help.CATALOGS:
                if help.text(key, language) is None:
                    missing.add((name, str(col), key, language))
    assert not missing, sorted(missing)


def test_keys_used_in_gui_exist():
    used = set()
    for file in (SRC / "app").glob("*.py"):
        text = file.read_text(encoding="utf-8")
        used |= set(re.findall(r'HelpButton\(\s*"([a-zA-Z0-9_]+)"', text))
        used |= set(re.findall(r'with_help\([^()]*(?:\([^()]*\))?[^()]*,\s*"([a-zA-Z0-9_]+)"\)', text))
        for entries in re.findall(r"COLUMNS = \[(.*?)\]\n", text, flags=re.S):
            used |= set(re.findall(r'\("ui\.[a-z0-9_.]+",\s*"([a-zA-Z0-9_]+)"\)', entries))
        used |= set(re.findall(r'MEASURES = \(([^)]*)\)', text) and
                      re.findall(r'"([a-zA-Z0-9_]+)"', re.findall(r'MEASURES = \(([^)]*)\)', text)[0]))
    assert len(used) > 30
    for language in help.CATALOGS:
        assert {u for u in used if help.text(u, language) is None} == set(), language


def test_concepts_requested_in_plan():
    for key in ("cos2", "eta2", "mass", "specific", "benzecri_greenacre", "residual", "pct_expected_below_5",
                  "permutation_test", "V_Cramer", "kruskal_test", "pearson_r", "spearman_rho", "RV", "hac"):
        assert help.text(key, "pt_BR") and help.text(key, "en"), key


def test_result_reading():
    assert "forte" in help.result_reading("V_Cramer", 0.52, "pt_BR")
    assert "Cohen (1988)" in help.result_reading("V_Cramer", 0.52, "pt_BR")
    assert "0,52" in help.result_reading("V_Cramer", 0.52, "pt_BR")
    assert "moderate" in help.result_reading("V_Cramer", 0.31, "en")
    assert "indício" in help.result_reading("p_permutation", 0.07, "pt_BR")
    assert "significant" in help.result_reading("p_permutation", 0.01, "en")
    assert "acima da média" in help.result_reading("contribution", 9.0, "pt_BR", mean=4.17)
    assert help.result_reading("V_Cramer", float("nan")) is None
    assert help.column_key("Ctr 2") == "contribution"
    assert help.column_key("p_permutation_1") == "p_permutation_axis"
    assert help.tooltip("V_Cramer", "pt_BR").startswith("V de Cramér:")
    assert "association forte" in help.result_reading("V_Cramer", 0.52, "fr")
    assert "0,52" in help.result_reading("V_Cramer", 0.52, "fr")
    assert help.tooltip("V_Cramer", "fr").startswith("V de Cramér\u00a0:")


def test_every_shown_column_has_translated_header(full_tables):
    """Every table column has a header in every language (except the index of the data and the columns that are user
    categories, like those of the cluster profiles)."""
    from modernmca.i18n import CATALOGS

    missing = set()
    for name, tab in full_tables.items():
        if name == "hac_profile":
            continue
        for col in tab.columns:
            if isinstance(col, tuple) or col == "table":
                continue
            m = re.fullmatch(r"(.*?)[ _](\d+)", str(col))
            for language, cat in CATALOGS.items():
                if f"col.{col}" not in cat and not (m and f"col.{m.group(1)}#" in cat):
                    missing.add((name, str(col), language))
    assert not missing, sorted(missing)
