"""Testes de associação, Kruskal-Wallis e correlações."""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
import pytest
from scipy.stats import chi2_contingency, contingency, kruskal, pearsonr, spearmanr

from modernmca import ModernMCA
from modernmca.core import testes
from modernmca.core.avisos import AvisoACM


def amostra(n=40, seed=3, k_a=3, k_b=2, efeito=1.0):
    rng = np.random.default_rng(seed)
    a = rng.integers(0, k_a, size=n)
    b = (a * efeito + rng.normal(size=n) > 1).astype(int) if k_b == 2 else rng.integers(0, k_b, size=n)
    return (pd.Series(np.array(list("xyzw"))[a], name="A"), pd.Series(np.array(["nao", "sim", "talvez"])[b], name="B"))


@pytest.mark.parametrize("k_a,k_b", [(2, 2), (3, 2), (3, 3)])
def test_chi2_e_v_iguais_ao_scipy(k_a, k_b):
    a, b = amostra(k_a=k_a, k_b=k_b)
    r = testes.associacao(a, b, n_perm=200)
    tab = pd.crosstab(a, b)
    chi2, p, gl, esperadas = chi2_contingency(tab)
    assert (r.chi2, r.p_assintotico, r.gl) == (chi2, p, gl)
    assert r.V_Cramer == contingency.association(tab, method="cramer")
    assert r.pct_esperadas_menor_5 == pytest.approx(100 * np.mean(esperadas < 5))
    assert r.n == len(a)


@pytest.mark.parametrize("k_a,k_b,seed", [(2, 2, 1), (3, 2, 2), (3, 3, 5)])
def test_permutacao_vetorizada_igual_ao_laco_ingenuo(k_a, k_b, seed):
    a, b = amostra(n=25, seed=seed, k_a=k_a, k_b=k_b)
    r = testes.associacao(a, b, n_perm=700, seed=seed)
    assert r.p_permutacao == testes.chi2_permutacao_ingenuo(a, b, r.chi2, n_perm=700, seed=seed)


def test_permutacao_em_blocos_e_progresso(monkeypatch):
    monkeypatch.setattr(testes, "_BLOCO", 300)
    a, b = amostra(n=30)
    chamadas = []
    r = testes.associacao(a, b, n_perm=750, seed=1, progresso=lambda f, t: chamadas.append((f, t)))
    assert chamadas == [(300, 750), (600, 750), (750, 750)]
    assert r.p_permutacao == testes.chi2_permutacao_ingenuo(a, b, r.chi2, n_perm=750, seed=1)


@pytest.mark.parametrize("na,nb", [(2, 2), (2, 3), (3, 3), (4, 4), (6, 5), (9, 8)])
@pytest.mark.parametrize("yates", [True, False])
def test_chi2_em_lote_identico_ao_scipy(na, nb, yates):
    """O χ² em lote é o do `chi2_contingency`, bit a bit (sem tolerância), em tabelas de 4 a 72 caselas."""
    rng = np.random.default_rng(na * 10 + nb)
    n = 300
    a, b = rng.integers(0, na, n), rng.integers(0, nb, n)
    a[:na], b[:nb] = np.arange(na), np.arange(nb)
    k = na * nb
    esperadas = contingency.expected_freq(np.bincount(a * nb + b, minlength=k).reshape(na, nb)).reshape(1, k)
    perms = np.stack([rng.permutation(n) for _ in range(200)])
    chaves = a[None, :] * nb + b[perms] + (np.arange(200) * k)[:, None]
    tabelas = np.bincount(chaves.ravel(), minlength=200 * k).reshape(200, k)
    lote = testes._chi2_lote(tabelas, esperadas, yates and (na, nb) == (2, 2))
    um_a_um = [chi2_contingency(t.reshape(na, nb), correction=yates)[0] for t in tabelas]
    assert lote.tolist() == um_a_um


@pytest.mark.parametrize("n", [1, 5, 240])
def test_permutacao_de_indices_igual_a_permutar_o_vetor(n):
    cb = np.random.default_rng(0).integers(0, 4, n).astype(np.intp)
    rng = np.random.default_rng(42)
    blocos = np.concatenate(list(testes._blocos_indices(n, 300, 42)))
    assert all(np.array_equal(rng.permutation(cb), cb[linha]) for linha in blocos)


def test_cache_das_permutacoes_e_tabelas_grandes(monkeypatch):
    """Pares com o mesmo n reaproveitam as permutações; sem cache (matriz grande) o resultado é o mesmo."""
    testes._cache_indices.clear()
    rng = np.random.default_rng(9)
    a = pd.Series(rng.integers(0, 5, 120).astype(str), name="A")
    b = pd.Series(rng.integers(0, 6, 120).astype(str), name="B")
    c = pd.Series(rng.integers(0, 2, 120).astype(str), name="C")
    r_ab = testes.associacao(a, b, n_perm=400, seed=3)
    r_cb = testes.associacao(c, b, n_perm=400, seed=3)
    assert list(testes._cache_indices) == [(120, 400, 3)]
    monkeypatch.setattr(testes, "_CACHE_BYTES", 0)
    assert testes.associacao(a, b, n_perm=400, seed=3).p_permutacao == r_ab.p_permutacao
    for r, x in ((r_ab, a), (r_cb, c)):
        assert r.p_permutacao == testes.chi2_permutacao_ingenuo(x, b, r.chi2, n_perm=400, seed=3)


def test_residuos_ajustados_2x2():
    a, b = amostra(k_a=2, k_b=2)
    r = testes.associacao(a, b, n_perm=0)
    chi2_sem_yates = chi2_contingency(r.tabela, correction=False)[0]
    np.testing.assert_allclose(r.residuos.to_numpy() ** 2, chi2_sem_yates)  # em 2×2, r² = χ² em todas as caselas


def test_faltantes_saem_do_par():
    a, b = amostra()
    b = b.copy()
    b.iloc[:5] = np.nan
    r = testes.associacao(a, b, n_perm=0)
    assert r.n == len(a) - 5


def test_associacao_degenerada():
    a = pd.Series(["x"] * 10, name="A")
    b = pd.Series(["s", "n"] * 5, name="B")
    with pytest.warns(AvisoACM):
        r = testes.associacao(a, b, n_perm=10)
    assert np.isnan(r.chi2) and np.isnan(r.p_permutacao)


def test_matriz_associacoes_e_redundancia(X_sint):
    X = X_sint.assign(Renda2=X_sint["Renda"])
    with pytest.warns(AvisoACM) as reg:
        tab = testes.matriz_associacoes(X[["Renda", "Renda2", "Idade"]], n_perm=100, ativas=["Renda", "Renda2"])
    assert len(tab) == 3
    assert any(w.message.codigo == "aviso.redundancia" for w in reg)
    v = testes.matriz_v(tab)
    assert v.loc["Renda", "Renda2"] == pytest.approx(1)
    pd.testing.assert_frame_equal(v, v.T)


def test_classe_x_variaveis_e_circularidade(X_sint):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        classes = ModernMCA().fit(X_sint).hierarchical_clustering(3, n_eixos=2, consolidar=True)
        tab = testes.classe_x_variaveis(classes, X_sint, n_perm=200)
        circ = testes.teste_circularidade(X_sint, "Renda", n_classes=3, n_eixos=2, n_perm=200)
    assert list(tab["variavel_b"]) == list(X_sint.columns)
    assert list(circ.index) == ["com", "sem"]
    assert circ.loc["com", "V_Cramer"] >= 0


def test_kruskal_wallis():
    rng = np.random.default_rng(0)
    classes = pd.Series(np.repeat([1, 2, 3], 15))
    x = pd.Series(np.round(rng.normal(size=45) + classes * 0.5, 1))  # com empates
    r = testes.kruskal_wallis(classes, x, n_perm=2_000, seed=4)
    H, p = kruskal(*[x[classes == g] for g in (1, 2, 3)])
    assert r["H"] == pytest.approx(H) and r["p_assintotico"] == pytest.approx(p)
    rng = np.random.default_rng(4)
    xs = x.to_numpy()
    perm = [kruskal(*[xs[rng.permutation(45)][classes.to_numpy() == g] for g in (1, 2, 3)])[0] for _ in range(2_000)]
    assert r["p_permutacao"] == (np.sum(np.array(perm) >= H - 1e-9) + 1) / 2_001


def test_correlacoes_eixos(X_sint):
    m = ModernMCA(n_components=2).fit(X_sint)
    rng = np.random.default_rng(1)
    x = pd.Series(m.F_[:, 0] + rng.normal(size=len(X_sint)), index=X_sint.index)
    tab = testes.correlacoes_eixos(m.row_coordinates(2), x, n_perm=1_000, seed=2)
    r, p = pearsonr(m.F_[:, 0], x)
    rho, _ = spearmanr(m.F_[:, 0], x)
    assert tab.loc["Dim 1", "pearson_r"] == pytest.approx(r)
    assert tab.loc["Dim 1", "pearson_p_assintotico"] == pytest.approx(p)
    assert tab.loc["Dim 1", "spearman_rho"] == pytest.approx(rho)
    rng = np.random.default_rng(2)
    perm = [pearsonr(m.F_[:, 0], x.to_numpy()[rng.permutation(len(x))])[0] for _ in range(1_000)]
    assert tab.loc["Dim 1", "pearson_p_permutacao"] == (np.sum(np.abs(perm) >= abs(r) - 1e-12) + 1) / 1_001
