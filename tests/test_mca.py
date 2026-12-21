"""Propriedades da ACM (padrão, específica e difusa) em dados sintéticos."""
from __future__ import annotations

import importlib
import sys
import warnings

import numpy as np
import pandas as pd
import pytest

from modernmca import ModernMCA
from modernmca.core.avisos import AvisoACM, ErroACM


def codigos(registro) -> list[str]:
    return [w.message.codigo for w in registro if isinstance(w.message, AvisoACM)]


@pytest.fixture
def m(X_sint):
    return ModernMCA(n_components=2).fit(X_sint)


# ------------------------------------------------------------------------------------------------ geometria
def test_soma_dos_autovalores(m, X_sint):
    J = sum(X_sint[c].nunique() for c in X_sint)
    Q = X_sint.shape[1]
    assert m.eigenvalues_raw_.sum() == pytest.approx((J - Q) / Q)
    assert m.n_dims_ == J - Q


def test_contribuicoes_somam_100(m):
    contrib = m.column_contributions(m.n_dims_)
    np.testing.assert_allclose(contrib.sum(axis=0), 100)
    np.testing.assert_allclose(m.row_contributions(m.n_dims_).sum(axis=0), 100)
    np.testing.assert_allclose(m.variable_contributions(m.n_dims_).sum(axis=0), 100)


def test_categorias_no_baricentro_dos_individuos(m):
    pontos_medios = (m.Z_.T @ m.F_) / m.Z_.sum(axis=0)[:, None]
    np.testing.assert_allclose(m.G_, pontos_medios / np.sqrt(m.eigenvalues_raw_[: m.n_dims_]), atol=1e-10)


def test_formula_de_transicao_dos_individuos(m):
    Q = m.n_variables_
    np.testing.assert_allclose(m.F_, (m.Z_ @ m.G_) / Q / np.sqrt(m.eigenvalues_raw_[: m.n_dims_]), atol=1e-10)


def test_cos2_e_distancias(m):
    np.testing.assert_allclose(m.column_cos2(m.n_dims_).sum(axis=1), 1)
    np.testing.assert_allclose(m.row_cos2(m.n_dims_).sum(axis=1), 1)
    f = m.Z_.sum(axis=0) / m.Z_.shape[0]
    np.testing.assert_allclose(m.column_distances() ** 2, 1 / f - 1)  # d² = 1/f − 1 na ACM padrão
    np.testing.assert_allclose(m.column_masses_, f / m.n_variables_)


def test_eta2(m):
    eta2 = m.variable_eta2(m.n_dims_)
    lam = m.eigenvalues_raw_[: m.n_dims_]
    np.testing.assert_allclose(eta2.sum(axis=0), m.n_variables_ * lam)
    contrib = m.variable_contributions(m.n_dims_).loc[eta2.index]
    np.testing.assert_allclose(contrib.to_numpy(), 100 * eta2.to_numpy() / (m.n_variables_ * lam))
    assert ((eta2 >= 0) & (eta2 <= 1 + 1e-12)).all().all()


def test_taxas_em_todos_os_eixos(m):
    assert len(m.explained_variance_ratio_) == m.n_dims_
    assert m.row_coordinates(4).shape[1] == 4  # o plano 3×4 fica disponível
    tab = m.eigenvalues_table()
    np.testing.assert_allclose(tab["pct_greenacre"] / 100, m.explained_variance_ratio_)
    validos = m.eigenvalues_raw_[: m.n_dims_] > 1 / m.n_variables_
    assert ((tab["pct_benzecri"] > 0).to_numpy() == validos).all()
    assert m.n_eixos_interpretaveis() == validos.sum()


@pytest.mark.parametrize("correcao", ["none", "benzecri", "greenacre"])
def test_correcoes(X_sint, correcao):
    m = ModernMCA(correction=correcao).fit(X_sint)
    tab = m.eigenvalues_table()
    coluna = {"none": "pct_bruto", "benzecri": "pct_benzecri", "greenacre": "pct_greenacre"}[correcao]
    np.testing.assert_allclose(100 * m.explained_variance_ratio_, tab[coluna])
    if correcao == "benzecri":
        assert m.explained_variance_ratio_.sum() == pytest.approx(1)


def test_correcao_invalida(X_sint):
    with pytest.raises(ErroACM) as e:
        ModernMCA(correction="xyz").fit(X_sint)
    assert e.value.codigo == "erro.correcao"


def test_compara_com_prince(X_sint):
    prince = pytest.importorskip("prince")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        p = prince.MCA(n_components=4, one_hot=True, correction=None, random_state=0).fit(X_sint)
        rc, cc = p.row_coordinates(X_sint), p.column_coordinates(X_sint)
    m = ModernMCA(n_components=4).fit(X_sint)
    np.testing.assert_allclose(np.asarray(p.eigenvalues_), m.eigenvalues_raw_[:4], rtol=1e-8)
    np.testing.assert_allclose(np.abs(rc.to_numpy()), np.abs(m.row_coordinates(4).to_numpy()), atol=1e-8)
    cc.index = [i.replace("__", "_") for i in cc.index]
    np.testing.assert_allclose(np.abs(cc.loc[m.categories_].to_numpy()), np.abs(m.column_coordinates(4).to_numpy()),
                               atol=1e-8)


# ----------------------------------------------------------------------------------------- scikit-learn
def test_fit_nao_sobrescreve_n_components(X_sint):
    m = ModernMCA(n_components=50).fit(X_sint)
    assert m.get_params()["n_components"] == 50
    assert m.n_components_ == m.n_dims_


def test_clone_e_pipeline(X_sint):
    sklearn = pytest.importorskip("sklearn")
    from sklearn.base import clone
    from sklearn.pipeline import Pipeline

    m = ModernMCA(n_components=3, correction="benzecri", missing={"Renda": "drop"})
    c = clone(m)
    assert c.get_params() == m.get_params()
    coords = Pipeline([("acm", ModernMCA(n_components=3))]).fit_transform(X_sint)
    np.testing.assert_allclose(coords.to_numpy(), ModernMCA(n_components=3).fit(X_sint).row_coordinates(3), atol=1e-10)
    assert sklearn is not None


def test_sem_sklearn(X_sint, monkeypatch):
    import modernmca.core._base as base
    import modernmca.core.mca as mca_mod

    monkeypatch.setitem(sys.modules, "sklearn", None)
    monkeypatch.setitem(sys.modules, "sklearn.base", None)
    try:
        importlib.reload(base)
        assert not base.TEM_SKLEARN
        importlib.reload(mca_mod)
        m = mca_mod.ModernMCA(n_components=3)
        assert m.get_params()["n_components"] == 3
        assert "n_components=3" in repr(m)
        coords = m.fit_transform(X_sint)
        np.testing.assert_allclose(coords.to_numpy(), m.row_coordinates(3).to_numpy(), atol=1e-10)
        assert m.set_params(n_components=2).n_components == 2
    finally:
        monkeypatch.undo()
        importlib.reload(base)
        importlib.reload(mca_mod)


def test_entrada_array(X_sint):
    m = ModernMCA().fit(X_sint.to_numpy())
    assert m.categories_[0].startswith("x0_")
    assert m.row_names_ is None
    np.testing.assert_allclose(m.eigenvalues_raw_, ModernMCA().fit(X_sint).eigenvalues_raw_)


def test_apelidos_antigos(m):
    linhas = m.get_row_stats()
    assert linhas.columns[0].startswith("Dim 1 (")
    np.testing.assert_allclose(linhas.to_numpy(), m.row_coordinates().to_numpy())
    coords, contrib = m.get_column_stats()
    pd.testing.assert_frame_equal(coords, m.column_coordinates())
    pd.testing.assert_frame_equal(contrib, m.column_contributions())


# -------------------------------------------------------------------------------------------- orientação
def test_orientar_e_inverter(X_sint):
    m = ModernMCA().fit(X_sint)
    cat = m.categories_[0]
    sinal = -np.sign(m.G_[0, 0])
    F0 = m.F_.copy()
    m.orientar({0: (cat, sinal)})
    assert np.sign(m.G_[0, 0]) == sinal
    np.testing.assert_allclose(m.F_[:, 0], -F0[:, 0])
    m.inverter([0])
    np.testing.assert_allclose(m.F_, F0)
    with pytest.raises(ErroACM):
        m.orientar({0: ("nao_existe", 1)})
    with pytest.raises(ErroACM):
        m.inverter([99])


# ------------------------------------------------------------------------------------------ validação
def test_variavel_constante_excluida(X_sint):
    with pytest.warns(AvisoACM) as reg:
        m = ModernMCA().fit(X_sint.assign(Constante="sim"))
    assert "aviso.variavel_constante" in codigos(reg)
    assert m.n_variables_ == X_sint.shape[1]
    np.testing.assert_allclose(m.eigenvalues_raw_, ModernMCA().fit(X_sint).eigenvalues_raw_)


def test_poucas_variaveis(X_sint):
    with pytest.raises(ErroACM) as e:
        ModernMCA().fit(X_sint[["Renda"]])
    assert e.value.codigo == "erro.poucas_variaveis"


@pytest.fixture
def X_na(X_sint):
    X = X_sint.copy()
    X.iloc[[0, 5, 9], X.columns.get_loc("Renda")] = np.nan
    return X


def test_faltantes_erro_por_padrao(X_na):
    with pytest.raises(ErroACM) as e:
        ModernMCA().fit(X_na)
    assert e.value.codigo == "erro.faltantes"
    assert "Renda" in str(e.value)


def test_faltantes_categoria(X_na):
    with pytest.warns(AvisoACM):
        m = ModernMCA(missing="category").fit(X_na)
    assert "Renda_ND" in m.categories_
    assert not m.specific_


def test_faltantes_passiva(X_na):
    with pytest.warns(AvisoACM):
        m = ModernMCA(missing={"Renda": "passiva"}).fit(X_na)
    assert m.specific_ and m.passive_categories_ == ["Renda_ND"]
    assert np.isnan(m.column_contributions().loc["Renda_ND"]).all()


def test_faltantes_exclusao(X_na, X_sint):
    with pytest.warns(AvisoACM) as reg:
        m = ModernMCA(missing="drop").fit(X_na)
    assert "aviso.linhas_excluidas" in codigos(reg)
    assert m.F_.shape[0] == len(X_sint) - 3
    assert set(m.dropped_rows_) == set(X_na.index[[0, 5, 9]])


# ----------------------------------------------------------------------------------------- ACM específica
def test_especifica_sem_passivas_igual_padrao(X_sint):
    padrao = ModernMCA().fit(X_sint)
    vazia = ModernMCA(passive_categories=[]).fit(X_sint)
    with pytest.warns(AvisoACM):
        inexistente = ModernMCA(passive_categories=["Renda_nao_existe"]).fit(X_sint)
    for outra in (vazia, inexistente):
        assert not outra.specific_
        np.testing.assert_array_equal(outra.eigenvalues_raw_, padrao.eigenvalues_raw_)
        np.testing.assert_array_equal(outra.F_, padrao.F_)
        np.testing.assert_array_equal(outra.G_, padrao.G_)
        pd.testing.assert_frame_equal(outra.eigenvalues_table(), padrao.eigenvalues_table())


@pytest.fixture
def esp(X_sint):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return ModernMCA(n_components=3, passive_categories=["Escola_pos", "Midia_radio"]).fit(X_sint)


def test_especifica_geometria(esp):
    """A nuvem específica é a ACP de y_ik = (δ_ik − f_k)/√(Q f_k), k ativa, com pesos 1/N (Le Roux; Rouanet)."""
    N, Q = esp.Z_.shape[0], esp.n_variables_
    f = esp.Z_.sum(axis=0) / N
    ativas = esp.active_mask_
    Y = (esp.Z_[:, ativas] - f[ativas]) / np.sqrt(Q * f[ativas])
    autovalores = np.sort(np.linalg.eigvalsh(Y.T @ Y / N))[::-1][: esp.n_dims_]
    np.testing.assert_allclose(esp.eigenvalues_raw_[: esp.n_dims_], autovalores, atol=1e-12)
    assert esp.eigenvalues_raw_.sum() == pytest.approx(np.sum(1 - f[ativas]) / Q)
    D_esp = ((esp.F_[:, None, :] - esp.F_[None, :, :]) ** 2).sum(-1)
    D_y = ((Y[:, None, :] - Y[None, :, :]) ** 2).sum(-1)
    np.testing.assert_allclose(D_esp, D_y, atol=1e-10)


def test_especifica_contribuicoes_e_passivas(esp):
    contrib = esp.column_contributions(esp.n_dims_)
    np.testing.assert_allclose(contrib.sum(axis=0), 100)
    assert contrib.loc[esp.passive_categories_].isna().all().all()
    pontos_medios = (esp.Z_.T @ esp.F_) / esp.Z_.sum(axis=0)[:, None]
    np.testing.assert_allclose(esp.G_, pontos_medios / np.sqrt(esp.eigenvalues_raw_[: esp.n_dims_]), atol=1e-10)
    np.testing.assert_allclose(esp.F_.mean(axis=0), 0, atol=1e-12)


def test_especifica_taxas(esp):
    assert esp.correction_effective_ == "benzecri"
    lam = esp.eigenvalues_raw_[: esp.n_dims_]
    assert esp.threshold_ == pytest.approx(lam.mean())
    tab = esp.eigenvalues_table()
    assert "pct_greenacre" not in tab.columns
    Q = esp.n_variables_
    pseudo = np.where(lam > lam.mean(), (Q / (Q - 1) * (lam - lam.mean())) ** 2, 0)
    np.testing.assert_allclose(tab["pct_benzecri"], 100 * pseudo / pseudo.sum())


def test_especifica_aviso_greenacre(X_sint):
    with pytest.warns(AvisoACM) as reg:
        ModernMCA(correction="greenacre", passive_categories=["Escola_pos"]).fit(X_sint)
    assert "aviso.greenacre_especifica" in codigos(reg)


@pytest.mark.parametrize("passivas", [None, ["Escola_pos", "Midia_radio"]])
def test_transform_no_treino_reproduz_F(X_sint, passivas):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        m = ModernMCA(n_components=4, passive_categories=passivas).fit(X_sint)
    np.testing.assert_allclose(m.transform(X_sint).to_numpy(), m.row_coordinates(4).to_numpy(), atol=1e-10)


def test_transform_categoria_desconhecida(m, X_sint):
    novo = X_sint.iloc[:3].copy()
    novo.iloc[0, 0] = "categoria_nova"
    with pytest.warns(AvisoACM) as reg:
        coords = m.transform(novo)
    assert "aviso.categoria_desconhecida" in codigos(reg)
    z = np.zeros(len(m.categories_))
    for var in m.variables_[1:]:
        z[list(m.categories_).index(f"{var}_{novo.iloc[0][var]}")] = 1
    esperado = (z / m.n_variables_) @ m.G_[:, :2] / np.sqrt(m.eigenvalues_raw_[:2])  # divisão por Q mantida
    np.testing.assert_allclose(coords.iloc[0].to_numpy(), esperado, atol=1e-10)
    np.testing.assert_allclose(coords.iloc[1:].to_numpy(), m.row_coordinates(2).iloc[1:3].to_numpy(), atol=1e-10)


# -------------------------------------------------------------------------------------------- difusa
def test_difusa_com_bloco_disjuntivo_igual_a_padrao(X_sint):
    bloco = pd.get_dummies(X_sint["Midia"]).astype(float)
    difusa = ModernMCA(correction="none").fit_fuzzy(X_sint.drop(columns="Midia"), {"Midia": bloco})
    padrao = ModernMCA(correction="none").fit(X_sint)
    np.testing.assert_allclose(difusa.eigenvalues_raw_[: difusa.n_dims_], padrao.eigenvalues_raw_[: padrao.n_dims_])
    assert difusa.correction_effective_ == "none"


def test_difusa_valida_blocos(X_sint):
    bloco = pd.DataFrame({"a": 0.5, "b": 0.6}, index=X_sint.index)
    with pytest.raises(ErroACM) as e:
        ModernMCA().fit_fuzzy(X_sint, {"P": bloco})
    assert e.value.codigo == "erro.bloco_difuso_soma"
    with pytest.raises(ErroACM):
        ModernMCA().fit_fuzzy(X_sint, {"P": bloco.assign(a=-0.4, b=1.4)})


# ------------------------------------------------------------------------------------------- tabelas
def test_tabelas(m):
    from modernmca.core import tabelas

    cat = tabelas.tabela_categorias(m, 2, {"Renda_alta": "Renda: alta"})
    assert cat.loc["Renda_alta", "rotulo"] == "Renda: alta"
    assert {"n", "massa", "dist_centro", "Dim 1", "Contr 1", "cos2 1", "v.teste 1", "passiva"} <= set(cat.columns)
    acima = tabelas.tabela_acima_da_media(m, (0, 1))
    media = 100 / len(m.categories_)
    assert acima.attrs["media_contribuicao"] == pytest.approx(media)
    assert ((acima["Contr 1"] > media) | (acima["Contr 2"] > media)).all()
    assert acima["Contr 1"].is_monotonic_decreasing
    plano34 = tabelas.tabela_acima_da_media(m, (2, 3))
    assert "Contr 4" in plano34.columns
    ind = tabelas.tabela_individuos(m, 2)
    assert {"massa", "dist_centro", "Contr 1", "cos2 1"} <= set(ind.columns)
    var = tabelas.tabela_variaveis(m, 2)
    assert {"n_categorias", "Contr 1", "eta2 1"} <= set(var.columns)


@pytest.mark.parametrize("apelido", ["bruta", "raw", None, "Nenhuma"])
def test_correcao_bruta_por_apelido(X_sint, apelido):
    m = ModernMCA(n_components=3, correction=apelido).fit(X_sint)
    assert m.correction_effective_ == "none"
    lam = m.eigenvalues_raw_
    n = len(m.explained_variance_ratio_)
    assert np.allclose(m.explained_variance_ratio_, lam[:n] / lam.sum())
