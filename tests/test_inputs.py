"""Reading (CSV, XLSX, ODS), format detection, grouping of the disjunctive table and faulty cases."""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
import pytest

from modernmca import ModernMCA
from modernmca.core import inputs
from modernmca.core.messages import MCAError, MCAWarning


def disjunctive(X: pd.DataFrame, sep: str) -> pd.DataFrame:
    return pd.get_dummies(X, prefix_sep=sep).astype(int)


def same_result(A: pd.DataFrame, B: pd.DataFrame):
    a, b = ModernMCA(n_components=3).fit(A), ModernMCA(n_components=3).fit(B.loc[A.index])
    np.testing.assert_allclose(a.eigenvalues_raw_, b.eigenvalues_raw_, atol=1e-12)
    np.testing.assert_allclose(a.row_coordinates(3), b.row_coordinates(3), atol=1e-10)
    assert list(a.categories_) == list(b.categories_)


# ------------------------------------------------------------------------------------------------ reading
@pytest.mark.parametrize("extension", [".csv", ".xlsx", ".ods"])
def test_read_variables_table(tmp_path, X_synth, extension):
    path = tmp_path / f"dados{extension}"
    if extension == ".csv":
        X_synth.to_csv(path, sep=";")
    else:
        X_synth.to_excel(path, engine="odf" if extension == ".ods" else None)
    reading = inputs.load(path)
    assert reading.file_format == "variables"
    assert reading.id_column == "id"
    pd.testing.assert_frame_equal(reading.variables.astype(str), X_synth.astype(str), check_names=False)
    same_result(X_synth, reading.variables)


@pytest.mark.parametrize("extension", [".csv", ".xlsx", ".ods"])
def test_read_disjunctive(tmp_path, X_synth, extension):
    path = tmp_path / f"dados{extension}"
    D = disjunctive(X_synth, "=")
    if extension == ".csv":
        D.to_csv(path)
    else:
        D.to_excel(path, engine="odf" if extension == ".ods" else None)
    reading = inputs.load(path)
    assert reading.file_format == "disjunctive"
    assert list(reading.grouping) == list(X_synth.columns)
    same_result(X_synth, reading.variables)


def test_csv_latin1_and_tab(tmp_path, X_synth):
    X = X_synth.replace({"medio": "médio"})
    path = tmp_path / "data.tsv"
    X.to_csv(path, sep="\t", encoding="latin-1")
    reading = inputs.load(path)
    assert (reading.variables["Escola"] == "médio").sum() == (X["Escola"] == "médio").sum()


def test_without_id_column(X_synth):
    reading = inputs.load(X_synth.reset_index(drop=True))
    assert reading.id_column is None
    assert list(reading.variables.index) == list(range(1, len(X_synth) + 1))


def test_duplicate_id(X_synth):
    df = X_synth.reset_index()
    df.loc[1, "id"] = df.loc[0, "id"]
    reading = inputs.load(df)  # the column is no longer detected as an identifier
    assert reading.id_column is None
    with pytest.raises(MCAError) as e:
        inputs.load(df, id_column="id")
    assert e.value.code == "error.duplicate_id"


# ------------------------------------------------------------------------------------------------ grouping
@pytest.mark.parametrize("sep", ["=", ":"])
def test_grouping_explicit_separator(X_synth, sep):
    groups = inputs.group_columns(disjunctive(X_synth, sep))
    assert list(groups) == list(X_synth.columns)
    assert set(groups["Renda"].values()) == {"baixa", "media", "alta"}


def test_grouping_underscore_with_compound_names(X_synth):
    """The variable names contain '_' too: the grouping comes from validating the blocks (rows add up to 1)."""
    X = X_synth.rename(columns={"Renda": "V1_Renda_Familiar", "Escola": "V2_Nivel_Escolar", "Regiao": "V3_Regiao",
                               "Idade": "V4_Faixa_Etaria", "Lazer": "V5_Pratica_Lazer", "Midia": "V6_Midia"})
    X = X.replace({"baixa": "Baixa_ate_2SM", "media": "Media_2_a_5SM", "alta": "Alta_acima_5SM"})
    groups = inputs.group_columns(disjunctive(X, "_"))
    assert list(groups) == list(X.columns)
    assert set(groups["V1_Renda_Familiar"].values()) == {"Baixa_ate_2SM", "Media_2_a_5SM", "Alta_acima_5SM"}
    reading = inputs.load(disjunctive(X, "_").reset_index())
    same_result(X, reading.variables)


def test_grouping_by_position(X_synth):
    D = disjunctive(X_synth.rename(columns={"Renda": "Renda_mensal"}), "_")
    groups = inputs.group_columns(D, "_", "last")
    assert "Renda_mensal" in groups
    groups = inputs.group_columns(D.drop(columns=[c for c in D if c.startswith("Renda")]), "_", "first")
    assert set(groups) == {"Escola", "Regiao", "Idade", "Lazer", "Midia"}


def test_binary_without_blocks_becomes_variables_table():
    rng = np.random.default_rng(0)
    df = pd.DataFrame(rng.integers(0, 2, size=(30, 4)), columns=["p1", "p2", "p3", "p4"])
    with pytest.warns(MCAWarning) as reg:
        reading = inputs.load(df)
    assert reading.file_format == "variables"
    assert any(w.message.code == "warning.binary_as_variables" for w in reg)
    with pytest.raises(MCAError):
        inputs.load(df, file_format="disjunctive")


# ---------------------------------------------------------------------------------------- faulty cases
def test_empty_column_in_disjunctive(X_synth):
    D = disjunctive(X_synth, "=")
    D["Renda=nenhuma"] = 0
    with pytest.warns(MCAWarning) as reg:
        reading = inputs.load(D.reset_index())
    assert any(w.message.code == "warning.empty_column" for w in reg)
    same_result(X_synth, reading.variables)


def test_row_without_category_becomes_missing(X_synth):
    D = disjunctive(X_synth, "=")
    D.loc[D.index[0], [c for c in D if c.startswith("Renda=")]] = 0
    with pytest.warns(MCAWarning):
        reading = inputs.load(D.reset_index())
    assert pd.isna(reading.variables.iloc[0]["Renda"])
    with pytest.raises(MCAError):
        ModernMCA().fit(reading.variables)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        m = ModernMCA(missing="drop").fit(reading.variables)
    assert m.F_.shape[0] == len(X_synth) - 1


def test_block_with_two_marks(X_synth):
    D = disjunctive(X_synth, "=")
    D.loc[D.index[0], [c for c in D if c.startswith("Renda=")]] = 1
    with pytest.raises(MCAError) as e:
        inputs.load(D.reset_index())
    assert e.value.code == "error.invalid_block"


def test_constant_variable_and_empty_cells(tmp_path, X_synth):
    X = X_synth.assign(Pais="Brasil")
    X.iloc[2, 0] = None
    path = tmp_path / "data.csv"
    X.to_csv(path)
    reading = inputs.load(path)
    assert pd.isna(reading.variables.iloc[2, 0])
    with pytest.warns(MCAWarning) as reg:
        m = ModernMCA(missing="category").fit(reading.variables)
    codes = {w.message.code for w in reg}
    assert {"warning.constant_variable", "warning.missing_category"} <= codes
    assert "Pais" not in m.variables_


def test_policies(X_synth):
    assert inputs.missing_policy("Passiva") == "passive"
    assert inputs.policies_by_variable({"*": "drop", "Renda": "category"}, ["Renda", "Idade"]) == {
        "Renda": "category", "Idade": "drop"}
    with pytest.raises(MCAError):
        inputs.missing_policy("ignore")


def test_coding_sorts_categories():
    X = pd.DataFrame({"a": ["z", "b", "m", "b"], "n": [10, 2, 2, 10]})
    Z, cats, variables, levels = inputs.encode(X)
    assert list(cats) == ["a_b", "a_m", "a_z", "n_2", "n_10"]
    assert levels["n"] == [2, 10]
    np.testing.assert_array_equal(Z.sum(axis=1), 2)
