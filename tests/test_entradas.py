"""Leitura (CSV, XLSX, ODS), detecção do formato, agrupamento da disjuntiva e casos com defeito."""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
import pytest

from modernmca import ModernMCA
from modernmca.core import entradas
from modernmca.core.avisos import AvisoACM, ErroACM


def disjuntiva(X: pd.DataFrame, sep: str) -> pd.DataFrame:
    return pd.get_dummies(X, prefix_sep=sep).astype(int)


def mesmo_resultado(A: pd.DataFrame, B: pd.DataFrame):
    a, b = ModernMCA(n_components=3).fit(A), ModernMCA(n_components=3).fit(B.loc[A.index])
    np.testing.assert_allclose(a.eigenvalues_raw_, b.eigenvalues_raw_, atol=1e-12)
    np.testing.assert_allclose(a.row_coordinates(3), b.row_coordinates(3), atol=1e-10)
    assert list(a.categories_) == list(b.categories_)


# ------------------------------------------------------------------------------------------------ leitura
@pytest.mark.parametrize("extensao", [".csv", ".xlsx", ".ods"])
def test_le_tabela_de_variaveis(tmp_path, X_sint, extensao):
    caminho = tmp_path / f"dados{extensao}"
    if extensao == ".csv":
        X_sint.to_csv(caminho, sep=";")
    else:
        X_sint.to_excel(caminho, engine="odf" if extensao == ".ods" else None)
    leitura = entradas.carregar(caminho)
    assert leitura.formato == "variaveis"
    assert leitura.coluna_id == "id"
    pd.testing.assert_frame_equal(leitura.variaveis.astype(str), X_sint.astype(str), check_names=False)
    mesmo_resultado(X_sint, leitura.variaveis)


@pytest.mark.parametrize("extensao", [".csv", ".xlsx", ".ods"])
def test_le_disjuntiva(tmp_path, X_sint, extensao):
    caminho = tmp_path / f"dados{extensao}"
    D = disjuntiva(X_sint, "=")
    if extensao == ".csv":
        D.to_csv(caminho)
    else:
        D.to_excel(caminho, engine="odf" if extensao == ".ods" else None)
    leitura = entradas.carregar(caminho)
    assert leitura.formato == "disjuntiva"
    assert list(leitura.agrupamento) == list(X_sint.columns)
    mesmo_resultado(X_sint, leitura.variaveis)


def test_csv_latin1_e_tabulacao(tmp_path, X_sint):
    X = X_sint.replace({"medio": "médio"})
    caminho = tmp_path / "dados.tsv"
    X.to_csv(caminho, sep="\t", encoding="latin-1")
    leitura = entradas.carregar(caminho)
    assert (leitura.variaveis["Escola"] == "médio").sum() == (X["Escola"] == "médio").sum()


def test_sem_coluna_de_identificacao(X_sint):
    leitura = entradas.carregar(X_sint.reset_index(drop=True))
    assert leitura.coluna_id is None
    assert list(leitura.variaveis.index) == list(range(1, len(X_sint) + 1))


def test_id_duplicado(X_sint):
    df = X_sint.reset_index()
    df.loc[1, "id"] = df.loc[0, "id"]
    leitura = entradas.carregar(df)  # a coluna deixa de ser detectada como identificador
    assert leitura.coluna_id is None
    with pytest.raises(ErroACM) as e:
        entradas.carregar(df, coluna_id="id")
    assert e.value.codigo == "erro.id_duplicado"


# --------------------------------------------------------------------------------------------- agrupamento
@pytest.mark.parametrize("sep", ["=", ":"])
def test_agrupamento_separador_explicito(X_sint, sep):
    grupos = entradas.agrupar_colunas(disjuntiva(X_sint, sep))
    assert list(grupos) == list(X_sint.columns)
    assert set(grupos["Renda"].values()) == {"baixa", "media", "alta"}


def test_agrupamento_sublinhado_com_nomes_compostos(X_sint):
    """Os nomes das variáveis também têm '_': o agrupamento sai da validação dos blocos (soma 1 por linha)."""
    X = X_sint.rename(columns={"Renda": "V1_Renda_Familiar", "Escola": "V2_Nivel_Escolar", "Regiao": "V3_Regiao",
                               "Idade": "V4_Faixa_Etaria", "Lazer": "V5_Pratica_Lazer", "Midia": "V6_Midia"})
    X = X.replace({"baixa": "Baixa_ate_2SM", "media": "Media_2_a_5SM", "alta": "Alta_acima_5SM"})
    grupos = entradas.agrupar_colunas(disjuntiva(X, "_"))
    assert list(grupos) == list(X.columns)
    assert set(grupos["V1_Renda_Familiar"].values()) == {"Baixa_ate_2SM", "Media_2_a_5SM", "Alta_acima_5SM"}
    leitura = entradas.carregar(disjuntiva(X, "_").reset_index())
    mesmo_resultado(X, leitura.variaveis)


def test_agrupamento_por_posicao(X_sint):
    D = disjuntiva(X_sint.rename(columns={"Renda": "Renda_mensal"}), "_")
    grupos = entradas.agrupar_colunas(D, "_", "ultimo")
    assert "Renda_mensal" in grupos
    grupos = entradas.agrupar_colunas(D.drop(columns=[c for c in D if c.startswith("Renda")]), "_", "primeiro")
    assert set(grupos) == {"Escola", "Regiao", "Idade", "Lazer", "Midia"}


def test_binaria_sem_blocos_vira_tabela_de_variaveis():
    rng = np.random.default_rng(0)
    df = pd.DataFrame(rng.integers(0, 2, size=(30, 4)), columns=["p1", "p2", "p3", "p4"])
    with pytest.warns(AvisoACM) as reg:
        leitura = entradas.carregar(df)
    assert leitura.formato == "variaveis"
    assert any(w.message.codigo == "aviso.binaria_como_variaveis" for w in reg)
    with pytest.raises(ErroACM):
        entradas.carregar(df, formato="disjuntiva")


# ---------------------------------------------------------------------------------------- casos com defeito
def test_coluna_vazia_na_disjuntiva(X_sint):
    D = disjuntiva(X_sint, "=")
    D["Renda=nenhuma"] = 0
    with pytest.warns(AvisoACM) as reg:
        leitura = entradas.carregar(D.reset_index())
    assert any(w.message.codigo == "aviso.coluna_vazia" for w in reg)
    mesmo_resultado(X_sint, leitura.variaveis)


def test_linha_sem_categoria_vira_faltante(X_sint):
    D = disjuntiva(X_sint, "=")
    D.loc[D.index[0], [c for c in D if c.startswith("Renda=")]] = 0
    with pytest.warns(AvisoACM):
        leitura = entradas.carregar(D.reset_index())
    assert pd.isna(leitura.variaveis.iloc[0]["Renda"])
    with pytest.raises(ErroACM):
        ModernMCA().fit(leitura.variaveis)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        m = ModernMCA(missing="drop").fit(leitura.variaveis)
    assert m.F_.shape[0] == len(X_sint) - 1


def test_bloco_com_duas_marcas(X_sint):
    D = disjuntiva(X_sint, "=")
    D.loc[D.index[0], [c for c in D if c.startswith("Renda=")]] = 1
    with pytest.raises(ErroACM) as e:
        entradas.carregar(D.reset_index())
    assert e.value.codigo == "erro.bloco_invalido"


def test_variavel_constante_e_celulas_vazias(tmp_path, X_sint):
    X = X_sint.assign(Pais="Brasil")
    X.iloc[2, 0] = None
    caminho = tmp_path / "dados.csv"
    X.to_csv(caminho)
    leitura = entradas.carregar(caminho)
    assert pd.isna(leitura.variaveis.iloc[2, 0])
    with pytest.warns(AvisoACM) as reg:
        m = ModernMCA(missing="category").fit(leitura.variaveis)
    codigos = {w.message.codigo for w in reg}
    assert {"aviso.variavel_constante", "aviso.faltantes_categoria"} <= codigos
    assert "Pais" not in m.variables_


def test_politicas(X_sint):
    assert entradas.politica_faltantes("Passiva") == "passive"
    assert entradas.politicas_por_variavel({"*": "drop", "Renda": "categoria"}, ["Renda", "Idade"]) == {
        "Renda": "category", "Idade": "drop"}
    with pytest.raises(ErroACM):
        entradas.politica_faltantes("ignorar")


def test_codificacao_ordena_categorias():
    X = pd.DataFrame({"a": ["z", "b", "m", "b"], "n": [10, 2, 2, 10]})
    Z, cats, variaveis, niveis = entradas.codificar(X)
    assert list(cats) == ["a_b", "a_m", "a_z", "n_2", "n_10"]
    assert niveis["n"] == [2, 10]
    np.testing.assert_array_equal(Z.sum(axis=1), 2)
