"""Golden tests: the app reproduces the published results from the private fixtures.

Everything specific to the case (data, labels, orientation, results, names of variables and figures) is read from
`tests/private_data/`, which is not in git. Without that folder these tests are skipped. The expected tables were
written by the 0.3.x code, with Portuguese column names; `english` renames them to the current identifiers.
"""
from __future__ import annotations

import json
import re
import warnings

import numpy as np
import pandas as pd
import pytest

from modernmca import ModernMCA
from modernmca.core import hac, inputs, robustness, stattests, tables

from .conftest import PRIVATE_DIR

pytestmark = pytest.mark.golden
EXPECTED = PRIVATE_DIR / "esperado"
# names of variables, figures, table rows and expected files of the case (private)
_NAMES_FILE = PRIVATE_DIR / "golden_names.json"
NAMES = json.loads(_NAMES_FILE.read_text(encoding="utf-8")) if _NAMES_FILE.exists() else {"files": {}}
FILES = NAMES["files"]

# column (and row) names of the 0.3.x tables -> current identifiers
V1_COLUMNS = {
    "autovalor": "eigenvalue", "pct_bruto": "pct_raw", "pct_bruto_acum": "pct_raw_cum",
    "pct_benzecri_acum": "pct_benzecri_cum", "pct_greenacre_acum": "pct_greenacre_cum", "variavel": "variable",
    "rotulo": "label", "Contr": "Ctr", "v.teste": "v.test", "classe": "cluster", "tipo": "kind",
    "categoria": "category", "n_classe": "n_cluster", "n_na_classe": "n_in_cluster", "pct_na_classe": "pct_in_cluster",
    "pct_geral": "pct_overall", "v_teste": "v_test", "dist_centro_propria": "dist_own_center",
    "dist_centro_mais_proxima_outra": "dist_nearest_other_center", "razao": "ratio", "gl": "dof",
    "p_assintotico": "p_asymptotic", "p_permutacao": "p_permutation", "Ponto médio": "Mean point",
    "codigo": "code", "peso_total": "total_weight", "distancia_plano": "plane_distance",
    "p_permutacao_plano": "p_permutation_plane", "pct_mesma_classe": "pct_same_cluster", "mudam": "changes",
    "variavel_a": "variable_a", "variavel_b": "variable_b", "tabela": "table",
}


def _english_name(name):
    if not isinstance(name, str):
        return name
    m = re.fullmatch(r"(.*?)([ _])(\d+)", name)
    if m and m.group(1) in V1_COLUMNS:
        return f"{V1_COLUMNS[m.group(1)]}{m.group(2)}{m.group(3)}"
    return V1_COLUMNS.get(name, name)


def english(df: pd.DataFrame | pd.Series, index: bool = False):
    """The expected table with the current column names (and row names, with `index=True`)."""
    out = df.rename(columns=_english_name) if isinstance(df, pd.DataFrame) else df.copy()
    if index:
        out.index = [_english_name(i) for i in out.index]
    return out


def read(name: str, **kw) -> pd.DataFrame:
    return pd.read_csv(PRIVATE_DIR / name, **kw)


def expected(name: str, **kw) -> pd.DataFrame:
    return english(pd.read_csv(EXPECTED / name, **kw))


@pytest.fixture(scope="module")
def names() -> dict:
    return NAMES


@pytest.fixture(scope="module")
def cfg() -> dict:
    with open(PRIVATE_DIR / "classes.json", encoding="utf-8") as f:
        c = json.load(f)
    return {"correction": c["correcao"], "n_clusters": c["n_classes"], "hac_axes": c["EIXOS_CAH"],
            "consolidate": c["consolidar"], "n_perm": c["n_perm"], "seed": c["seed"],
            "orientation": {int(k): tuple(v) for k, v in c["ORIENTACAO"].items()},
            "cluster_names": {int(k): v for k, v in c["NOMES_CLASSES"].items()}}


@pytest.fixture(scope="module")
def X() -> pd.DataFrame:
    return read("matriz_vigente.csv", dtype=str, index_col=0)


@pytest.fixture(scope="module")
def full() -> pd.DataFrame:
    return read("matriz_completa.csv", dtype=str, index_col=0)


@pytest.fixture(scope="module")
def labels() -> dict:
    r = read("rotulos.csv", dtype=str)
    return dict(zip(r["categoria"], r["rotulo"]))


@pytest.fixture(scope="module")
def model(X, cfg) -> ModernMCA:
    return ModernMCA(n_components=2, correction=cfg["correction"]).fit(X).orient(cfg["orientation"])


@pytest.fixture(scope="module")
def clusters(model, cfg) -> pd.Series:
    """Clusters numbered as in the thesis script (named after their mean position in the plane)."""
    raw = model.hierarchical_clustering(n_clusters=cfg["n_clusters"], n_axes=cfg["hac_axes"],
                                        consolidate=cfg["consolidate"])
    means = model.row_coordinates(2).groupby(raw).mean()
    c_right = means["Dim 1"].idxmax()
    c_bottom = means.drop(index=c_right)["Dim 2"].idxmin()
    c_rest = [c for c in means.index if c not in (c_right, c_bottom)][0]
    return raw.map({c_rest: 1, c_right: 2, c_bottom: 3}).rename("cluster")


@pytest.fixture(scope="module")
def expected_associations() -> pd.DataFrame:
    return expected(FILES["associations"])


@pytest.fixture(scope="module")
def belief_variable(expected_associations, X, names) -> str:
    """The active variable tested against the clusters in the associations table."""
    row = expected_associations[(expected_associations["variable_a"] == names["cluster_variable"])
                                & expected_associations["variable_b"].isin(X.columns)]
    return row["variable_b"].iloc[0]


def compare(obtained: pd.DataFrame, expected: pd.DataFrame, decimals: int, columns=None):
    columns = columns or [c for c in expected.columns if pd.api.types.is_numeric_dtype(expected[c])]
    a = obtained.loc[expected.index, columns].astype(float).round(decimals)
    b = expected[columns].astype(float)
    pd.testing.assert_frame_equal(a, b, check_names=False, atol=10 ** -decimals * 0.51, rtol=0)


# --------------------------------------------------------------------------------------------------------------- MCA
def test_eigenvalues(model):
    esp = expected(FILES["eigenvalues"], index_col=0)
    compare(model.eigenvalues_table(), esp, 4)
    assert len(model.explained_variance_ratio_) == model.n_dims_ == len(esp)


def test_categories(model):
    esp = expected(FILES["categories"], index_col=0)
    compare(model.category_table(2), esp, 4)
    assert list(model.category_table(2).loc[esp.index, "variable"]) == list(esp["variable"])


def test_individual_coordinates(model):
    compare(model.row_coordinates(2), expected(FILES["coordinates"], index_col=0), 4)


def test_above_mean_table(model, labels):
    esp = expected(FILES["above_mean"], index_col=0)
    tab = tables.table_above_mean(model, (0, 1), labels)
    assert list(tab.index) == list(esp.index)
    compare(tab, esp, 2)
    assert list(tab["label"]) == list(esp["label"])
    assert tab.attrs["mean_contribution"] == pytest.approx(100 / 24)


@pytest.mark.parametrize("file", FILES.get("disjunctive", []))
def test_disjunctive_equals_variables(file, X, model, cfg):
    reading = inputs.load(PRIVATE_DIR / file)
    assert reading.file_format == "disjunctive"
    assert list(reading.variables.columns) == list(X.columns)
    pd.testing.assert_frame_equal(reading.variables.loc[X.index].astype(str), X.astype(str), check_dtype=False,
                                  check_names=False)
    m = ModernMCA(n_components=2, correction=cfg["correction"]).fit(reading.variables).orient(cfg["orientation"])
    np.testing.assert_allclose(m.eigenvalues_raw_[: m.n_dims_], model.eigenvalues_raw_[: model.n_dims_])
    np.testing.assert_allclose(m.row_coordinates(2).loc[X.index], model.row_coordinates(2), atol=1e-12)


# ------------------------------------------------------------------------------------------------------- clustering
def test_hac_clusters(clusters, model, cfg):
    esp = expected(FILES["clusters"], index_col=0)
    pd.testing.assert_series_equal(clusters.loc[esp.index], esp["cluster"], check_names=False)
    assert clusters.map(cfg["cluster_names"]).loc[esp.index].tolist() == esp["nome"].tolist()
    assert model.hac_.k_suggested == cfg["n_clusters"]
    assert model.hac_.converged


def test_hac_summary(model, clusters, cfg):
    esp = pd.read_csv(EXPECTED / FILES["hac_summary"], index_col=0)["valor"]
    assert model.hac_.n_axes == esp["eixos_usados"]
    assert round(model.hac_.pct_between_inertia, 1) == esp["pct_inercia_entre_classes"]
    for i in range(5):
        assert round(model.hac_.heights[i], 3) == esp[f"altura_fusao_{i + 1}"]
    for c, name in cfg["cluster_names"].items():
        assert (clusters == c).sum() == esp[f"n_{name}"]
    # Ward inertia gains: the merges add up to the total inertia of the cloud on the axes used (λ1 + λ2)
    assert model.hac_.inertia_gains.sum() == pytest.approx(model.eigenvalues_raw_[:2].sum())


def test_characterization(model, clusters, full, X, labels, cfg, names):
    esp = expected(FILES["characterization"])
    sup = pd.DataFrame({k: full[v] for k, v in names["characterization_supplementary"].items()}, index=X.index)
    char = hac.characterize_clusters(clusters.map(cfg["cluster_names"]), X, sup, labels)
    key = ["cluster", "category"]
    observed = char.set_index(key).loc[pd.MultiIndex.from_frame(esp[key])]
    esp = esp.set_index(key)
    for col, decimals in (("n_cluster", 0), ("n_in_cluster", 0), ("pct_in_cluster", 1), ("pct_overall", 1),
                          ("v_test", 2)):
        np.testing.assert_allclose(observed[col].astype(float).round(decimals), esp[col],
                                   atol=10 ** -decimals * 0.51, err_msg=col)
    assert len(char) == len(esp)


def test_typical(model, clusters, cfg):
    esp = expected(FILES["typical"], index_col=0)
    F = pd.DataFrame(model.F_[:, : cfg["hac_axes"]], index=model.row_index_)
    tab = hac.typical_and_atypical(F, clusters.map(cfg["cluster_names"]), model.row_coordinates(2))
    compare(tab, esp, 3)
    assert list(tab.index) == list(esp.index)


# ---------------------------------------------------------------------------------------------------- supplementary
def test_weighted_supplementary(model, cfg):
    esp = expected(FILES["weighted"], index_col=0)
    W = read(FILES["weights"], index_col=0)
    sup = model.project_supplementary_weighted(W, n=2, n_perm=cfg["n_perm"], seed=cfg["seed"])
    compare(sup, esp, 4)


def test_cluster_majority(model, X, names):
    esp = expected(FILES["majority"], index_col=0)
    W = read(FILES["weights"], index_col=0).loc[X.index]
    majority = W.idxmax(axis=1).rename(names["majority_name"])
    compare(model.project_supplementary_categorical(majority.to_frame(), n=2), esp, 3)


def test_supplementary_services(model, full, X, names):
    esp = expected(FILES["services"], index_col=0)
    fill = names["supplementary_services_fill"]
    sup = pd.DataFrame({k: full[v].fillna(fill[k]) if k in fill else full[v]
                        for k, v in names["supplementary_services"].items()}, index=X.index)
    observed = model.project_supplementary_categorical(sup, n=2)
    compare(observed, esp, 3)
    assert list(observed.index) == list(esp.index)


# ------------------------------------------------------------------------------------------------------------ tests
def test_associations(expected_associations, full, cfg, names):
    cluster_names = pd.read_csv(EXPECTED / FILES["clusters"], index_col=0)["nome"].reindex(full.index)
    data = full.assign(**{k: full[v] for k, v in names["association_extra_columns"].items()},
                       **{names["cluster_variable"]: cluster_names})
    pairs = list(zip(expected_associations["variable_a"], expected_associations["variable_b"]))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        observed = stattests.association_matrix(data, pairs, n_perm=cfg["n_perm"], seed=cfg["seed"])
    columns = ["n", "chi2", "dof", "p_asymptotic", "p_permutation", "V_Cramer"]
    compare(observed, expected_associations, 4, columns)
    assert observed["table"].tolist() == expected_associations["table"].tolist()


def test_capital_x_belief_20000(expected_associations, X):
    esp = english(pd.read_csv(EXPECTED / FILES["capital_belief"], index_col=0).iloc[:, 0], index=True)
    a, b = expected_associations.loc[0, ["variable_a", "variable_b"]]
    r = stattests.association(X[a], X[b], n_perm=20_000, seed=42)
    for key in ("chi2", "dof", "p_asymptotic", "p_permutation", "V_Cramer"):
        assert round(getattr(r, key), 4) == pytest.approx(esp[key], abs=1e-12), key


def test_circularity(X, clusters, belief_variable, cfg):
    esp = expected(FILES["circularity"], index_col=0)
    observed = stattests.circularity_test(X, belief_variable, n_clusters=cfg["n_clusters"], n_axes=cfg["hac_axes"],
                                          consolidate=cfg["consolidate"], n_perm=20_000, seed=42,
                                          clusters_with=clusters)
    observed.index = esp.index
    pd.testing.assert_frame_equal(observed[esp.columns].astype(float), esp.astype(float), rtol=1e-9,
                                  check_names=False)


def test_vectorized_permutation_equals_loop(expected_associations, X):
    a, b = expected_associations.loc[1, ["variable_a", "variable_b"]]  # a 2×2 table (Yates correction)
    r = stattests.association(X[a], X[b], n_perm=600, seed=7)
    assert r.p_permutation == stattests.chi2_permutation_naive(X[a], X[b], r.chi2, n_perm=600, seed=7)


# ------------------------------------------------------------------------------------------------------- robustness
def test_robustness_drop_variable(X, model, clusters, cfg, names):
    esp = expected(FILES["robustness"], index_col=0)
    rows = {label: label.split()[1] for label in esp.index if label.startswith(names["robustness_drop_prefix"])}
    variables = {code: next(v for v in X.columns if v.startswith(code + "_")) for code in rows.values()}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        tab = robustness.drop_each_variable(X[list(X.columns)], clusters_ref=clusters, n_clusters=cfg["n_clusters"],
                                            n_axes=cfg["hac_axes"], consolidate=True, reference=model)
    assert len(rows) >= 2
    for label, code in rows.items():
        row = tab.loc[variables[code]]
        assert round(row["RV"], 3) == esp.loc[label, "RV"]
        assert round(row["procrustes"], 3) == esp.loc[label, "procrustes"]
        assert round(row["pct_same_cluster"], 1) == esp.loc[label, "pct_same_cluster"]
        expected_changes = {p.split(" → ")[0] for p in str(esp.loc[label, "changes"]).split("; ")}
        changes = {p.split(": ")[0] for p in row["changes"].split("; ")}
        assert changes == expected_changes


def test_robustness_fuzzy_portfolio(X, model, names):
    esp = expected(FILES["robustness"], index_col=0)
    label = next(r for r in esp.index if names["robustness_fuzzy_marker"] in r)
    W = read(FILES["weights"], index_col=0).loc[X.index]
    fuzzy = ModernMCA(correction="none").fit_fuzzy(X, {names["fuzzy_block"]: W.div(W.sum(axis=1), axis=0)})
    sim = robustness.plane_similarity_rv(model.row_coordinates(2), fuzzy.row_coordinates(2))
    assert round(sim["RV"], 3) == esp.loc[label, "RV"]
    assert round(sim["procrustes"], 3) == esp.loc[label, "procrustes"]


def test_robustness_previous_procedure(X, clusters):
    esp = expected(FILES["robustness"], index_col=0)
    label = esp.index[esp["RV"].isna()][0]
    previous = ModernMCA().fit(X).hierarchical_clustering(n_clusters=3)
    assert (round(robustness.cluster_pairing(clusters, previous)["pct_same_cluster"], 1)
            == esp.loc[label, "pct_same_cluster"])


# --------------------------------------------------------------------------------------------------- golden project
@pytest.fixture(scope="module")
def golden_analysis():
    """The thesis project, a schema 1 file: it also tests the migration to the current schema."""
    from modernmca.analysis import Analysis
    from modernmca.project import Project

    path = PRIVATE_DIR / "dissertacao.acm.json"
    if not path.exists():
        pytest.skip("dissertacao.acm.json missing")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return Analysis(Project.load(path)).run()


def test_golden_project_reproduces_tables(golden_analysis, expected_associations, names):
    a = golden_analysis
    compare(a.model.eigenvalues_table(), expected(FILES["eigenvalues"], index_col=0), 4)
    compare(a.model.category_table(2), expected(FILES["categories"], index_col=0), 4)
    esp_cl = expected(FILES["clusters"], index_col=0)
    assert a.clusters.loc[esp_cl.index].tolist() == esp_cl["cluster"].tolist()
    assert [a.cluster_name(c) for c in esp_cl["cluster"]] == esp_cl["nome"].tolist()
    compare(a.sup_weighted, expected(FILES["weighted"], index_col=0), 4)
    tabs = a.tables()
    assert list(tabs["above_mean"].index) == list(expected(FILES["above_mean"], index_col=0).index)
    # cluster × variable, as in the thesis script (clusters by name; outsourcing without the unverified case)
    esp = expected_associations[expected_associations["variable_a"] == names["cluster_variable"]]
    for _, row in esp.iterrows():
        var = row["variable_b"] if row["variable_b"] in a.cluster_x["variable_b"].values else names["cluster_x_fallback"]
        observed = a.cluster_x.set_index("variable_b").loc[var]
        for col in ("n", "chi2", "dof", "p_asymptotic", "p_permutation", "V_Cramer"):
            assert round(float(observed[col]), 4) == pytest.approx(row[col], abs=1e-9), (var, col)


def test_golden_project_generates_figures(golden_analysis, names):
    ids = [e["id"] for e in golden_analysis.figure_specs()]
    assert set(names["golden_figures"]) <= set(ids)
    fig = golden_analysis.figure({"id": names["golden_categories_figure"], "kind": "categories",
                                  "supplementary": ["weighted"]}, adjust=False)
    assert len(fig.labels) == names["golden_categories_labels"]  # the categories above average and the clusters
    assert all(h.get_alpha() in (None, 1) for h in fig.ax.get_legend().legend_handles)


def test_golden_figures_with_engine_identical_to_adjusttext(golden_analysis, monkeypatch):
    """The figures of the golden project get their labels at the same positions, bit for bit, as adjustText 1.4.0."""
    adjust_text = pytest.importorskip("adjustText").adjust_text
    from modernmca.viz import labels as labels_mod

    def original(texts, x, y, ax, arrowprops=None, **params):
        return list(adjust_text(texts, x=x, y=y, ax=ax, arrowprops=arrowprops, **params)[1] or [])

    specs = [e for e in golden_analysis.figure_specs() if e["kind"] in ("categories", "individuals")]
    new = {}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        labels_mod.clear_cache()
        for e in specs:
            f = golden_analysis.figure(e)
            new[e["id"]] = ({k: r.text.get_position() for k, r in f.labels.items()}, len(f.ax.patches))
        monkeypatch.setattr(labels_mod, "adjust_texts", original)
        labels_mod.clear_cache()
        for e in specs:
            f = golden_analysis.figure(e)
            assert new[e["id"]] == ({k: r.text.get_position() for k, r in f.labels.items()}, len(f.ax.patches))
    labels_mod.clear_cache()
