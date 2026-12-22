"""Testes de ouro: o app reproduz os resultados publicados a partir das fixtures privadas.

Tudo o que é específico do caso (dados, rótulos, orientação, resultados) é lido de `tests/dados_privados/`, que fica
fora do git. Sem a pasta, estes testes são pulados.
"""
from __future__ import annotations

import json
import warnings

import numpy as np
import pandas as pd
import pytest

from modernmca import ModernMCA
from modernmca.core import cah, entradas, robustez, tabelas, testes

from .conftest import DIR_PRIVADOS

pytestmark = pytest.mark.ouro
ESP = DIR_PRIVADOS / "esperado"


def ler(nome: str, **kw) -> pd.DataFrame:
    return pd.read_csv(DIR_PRIVADOS / nome, **kw)


@pytest.fixture(scope="module")
def cfg() -> dict:
    with open(DIR_PRIVADOS / "classes.json", encoding="utf-8") as f:
        c = json.load(f)
    c["ORIENTACAO"] = {int(k): tuple(v) for k, v in c["ORIENTACAO"].items()}
    c["NOMES_CLASSES"] = {int(k): v for k, v in c["NOMES_CLASSES"].items()}
    return c


@pytest.fixture(scope="module")
def X() -> pd.DataFrame:
    return ler("matriz_vigente.csv", dtype=str, index_col=0)


@pytest.fixture(scope="module")
def completa() -> pd.DataFrame:
    return ler("matriz_completa.csv", dtype=str, index_col=0)


@pytest.fixture(scope="module")
def rotulos() -> dict:
    r = ler("rotulos.csv", dtype=str)
    return dict(zip(r["categoria"], r["rotulo"]))


@pytest.fixture(scope="module")
def modelo(X, cfg) -> ModernMCA:
    return ModernMCA(n_components=2, correction=cfg["correcao"]).fit(X).orientar(cfg["ORIENTACAO"])


@pytest.fixture(scope="module")
def classes(modelo, cfg) -> pd.Series:
    """Classes numeradas como no script da dissertação (nomes atribuídos pela posição média no plano)."""
    brutas = modelo.hierarchical_clustering(n_classes=cfg["n_classes"], n_eixos=cfg["EIXOS_CAH"],
                                            consolidar=cfg["consolidar"])
    medias = modelo.row_coordinates(2).groupby(brutas).mean()
    c_plat = medias["Dim 1"].idxmax()
    c_esp = medias.drop(index=c_plat)["Dim 2"].idxmin()
    c_med = [c for c in medias.index if c not in (c_plat, c_esp)][0]
    return brutas.map({c_med: 1, c_plat: 2, c_esp: 3}).rename("classe")


@pytest.fixture(scope="module")
def associacoes_esperadas() -> pd.DataFrame:
    return pd.read_csv(ESP / "oferta_associacoes.csv")


@pytest.fixture(scope="module")
def var_crenca(associacoes_esperadas, X) -> str:
    """A variável ativa testada contra a classe da CAH na tabela de associações."""
    linha = associacoes_esperadas[(associacoes_esperadas["variavel_a"] == "Classe CAH")
                                  & associacoes_esperadas["variavel_b"].isin(X.columns)]
    return linha["variavel_b"].iloc[0]


def comparar(obtido: pd.DataFrame, esperado: pd.DataFrame, casas: int, colunas=None):
    colunas = colunas or [c for c in esperado.columns if pd.api.types.is_numeric_dtype(esperado[c])]
    a = obtido.loc[esperado.index, colunas].astype(float).round(casas)
    b = esperado[colunas].astype(float)
    pd.testing.assert_frame_equal(a, b, check_names=False, atol=10 ** -casas * 0.51, rtol=0)


# ---------------------------------------------------------------------------------------------- ACM
def test_autovalores(modelo):
    esp = pd.read_csv(ESP / "acm_autovalores.csv", index_col=0)
    comparar(modelo.eigenvalues_table(), esp, 4)
    assert len(modelo.explained_variance_ratio_) == modelo.n_dims_ == len(esp)


def test_categorias(modelo):
    esp = pd.read_csv(ESP / "acm_categorias.csv", index_col=0)
    comparar(modelo.category_table(2), esp, 4)
    assert list(modelo.category_table(2).loc[esp.index, "variavel"]) == list(esp["variavel"])


def test_coordenadas_individuos(modelo):
    esp = pd.read_csv(ESP / "acm_coordenadas_consultorias.csv", index_col=0)
    comparar(modelo.row_coordinates(2), esp, 4)


def test_tabela_acima_da_media(modelo, rotulos):
    esp = pd.read_csv(ESP / "acm_tabela3_categorias_relevantes.csv", index_col=0)
    tab = tabelas.tabela_acima_da_media(modelo, (0, 1), rotulos)
    assert list(tab.index) == list(esp.index)
    comparar(tab, esp, 2)
    assert list(tab["rotulo"]) == list(esp["rotulo"])
    assert tab.attrs["media_contribuicao"] == pytest.approx(100 / 24)


@pytest.mark.parametrize("arquivo", ["matriz_vigente_disjuntiva.csv", "matriz_vigente_disjuntiva_sufixo.csv"])
def test_disjuntiva_igual_a_variaveis(arquivo, X, modelo, cfg):
    leitura = entradas.carregar(DIR_PRIVADOS / arquivo)
    assert leitura.formato == "disjuntiva"
    assert list(leitura.variaveis.columns) == list(X.columns)
    pd.testing.assert_frame_equal(leitura.variaveis.loc[X.index].astype(str), X.astype(str), check_dtype=False,
                                  check_names=False)
    m = ModernMCA(n_components=2, correction=cfg["correcao"]).fit(leitura.variaveis).orientar(cfg["ORIENTACAO"])
    np.testing.assert_allclose(m.eigenvalues_raw_[: m.n_dims_], modelo.eigenvalues_raw_[: modelo.n_dims_])
    np.testing.assert_allclose(m.row_coordinates(2).loc[X.index], modelo.row_coordinates(2), atol=1e-12)


# ---------------------------------------------------------------------------------------------- CAH
def test_classes_cah(classes, modelo, cfg):
    esp = pd.read_csv(ESP / "acm_classes_cah.csv", index_col=0)
    pd.testing.assert_series_equal(classes.loc[esp.index], esp["classe"], check_names=False)
    assert classes.map(cfg["NOMES_CLASSES"]).loc[esp.index].tolist() == esp["nome"].tolist()
    assert modelo.cah_.k_sugerido == cfg["n_classes"]
    assert modelo.cah_.convergiu


def test_cah_resumo(modelo, classes, cfg):
    esp = pd.read_csv(ESP / "acm_cah_resumo.csv", index_col=0)["valor"]
    assert modelo.cah_.n_eixos == esp["eixos_usados"]
    assert round(modelo.cah_.pct_inercia_entre, 1) == esp["pct_inercia_entre_classes"]
    for i in range(5):
        assert round(modelo.cah_.alturas[i], 3) == esp[f"altura_fusao_{i + 1}"]
    for c, nome in cfg["NOMES_CLASSES"].items():
        assert (classes == c).sum() == esp[f"n_{nome}"]
    # ganho de inércia de Ward: a soma das fusões é a inércia total da nuvem nos eixos usados (λ1 + λ2)
    assert modelo.cah_.ganhos_inercia.sum() == pytest.approx(modelo.eigenvalues_raw_[:2].sum())


def test_caracterizacao(modelo, classes, completa, X, rotulos, cfg):
    esp = pd.read_csv(ESP / "acm_classes_caracterizacao.csv")
    sup = pd.DataFrame({
        "Outsourcing": completa["Outsourcing"], "Challengers": completa["V6_Ecossistema_Challengers"],
        "Servico_BI": completa["V10_Servico_BI_e_Visualizacao"],
        "Servico_Engenharia": completa["V10_Servico_Engenharia_de_Dados_e_Nuvem"],
        "Servico_IA": completa["V10_Servico_IA_e_Preditiva"]}, index=X.index)
    car = cah.caracterizar_classes(classes.map(cfg["NOMES_CLASSES"]), X, sup, rotulos)
    chave = ["classe", "categoria"]
    obt = car.set_index(chave).loc[pd.MultiIndex.from_frame(esp[chave])]
    esp = esp.set_index(chave)
    for col, casas in (("n_classe", 0), ("n_na_classe", 0), ("pct_na_classe", 1), ("pct_geral", 1), ("v_teste", 2)):
        np.testing.assert_allclose(obt[col].astype(float).round(casas), esp[col], atol=10 ** -casas * 0.51, err_msg=col)
    assert len(car) == len(esp)


def test_tipicos(modelo, classes, cfg):
    esp = pd.read_csv(ESP / "acm_classes_tipicas.csv", index_col=0)
    F = pd.DataFrame(modelo.F_[:, : cfg["EIXOS_CAH"]], index=modelo.row_index_)
    tab = cah.tipicos_e_desviantes(F, classes.map(cfg["NOMES_CLASSES"]), modelo.row_coordinates(2))
    comparar(tab, esp, 3)
    assert list(tab.index) == list(esp.index)


# ----------------------------------------------------------------------------------------- suplementares
def test_suplementares_ponderados(modelo, cfg):
    esp = pd.read_csv(ESP / "acm_clusters_suplementares_v2.csv", index_col=0)
    W = ler("carteira_v2.csv", index_col=0)
    sup = modelo.project_supplementary_weighted(W, n=2, n_perm=cfg["n_perm"], seed=cfg["seed"])
    comparar(sup, esp, 4)


def test_cluster_majoritario(modelo, X):
    esp = pd.read_csv(ESP / "acm_cluster_majoritario.csv", index_col=0)
    W = ler("carteira_v2.csv", index_col=0).loc[X.index]
    maj = W.idxmax(axis=1).rename("Cli_Majoritario")
    comparar(modelo.project_supplementary_categorical(maj.to_frame(), n=2), esp, 3)


def test_servicos_suplementares(modelo, completa, X):
    esp = pd.read_csv(ESP / "acm_servicos_suplementares.csv", index_col=0)
    sup = pd.DataFrame({
        "Servico_BI": completa["V10_Servico_BI_e_Visualizacao"],
        "Servico_Engenharia": completa["V10_Servico_Engenharia_de_Dados_e_Nuvem"],
        "Servico_IA": completa["V10_Servico_IA_e_Preditiva"],
        "Outsourcing_verificado": completa["Outsourcing"].fillna("ND"),
        "Challengers": completa["V6_Ecossistema_Challengers"]}, index=X.index)
    obt = modelo.project_supplementary_categorical(sup, n=2)
    comparar(obt, esp, 3)
    assert list(obt.index) == list(esp.index)


# ------------------------------------------------------------------------------------------------- testes
def test_associacoes(associacoes_esperadas, completa, cfg):
    dados = completa.assign(**{
        "Outsourcing (verificado)": completa["Outsourcing"],
        "Classe CAH": pd.read_csv(ESP / "acm_classes_cah.csv", index_col=0)["nome"].reindex(completa.index)})
    pares = list(zip(associacoes_esperadas["variavel_a"], associacoes_esperadas["variavel_b"]))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        obt = testes.matriz_associacoes(dados, pares, n_perm=cfg["n_perm"], seed=cfg["seed"])
    colunas = ["n", "chi2", "gl", "p_assintotico", "p_permutacao", "V_Cramer"]
    comparar(obt, associacoes_esperadas, 4, colunas)
    assert obt["tabela"].tolist() == associacoes_esperadas["tabela"].tolist()


def test_capital_x_crenca_20000(associacoes_esperadas, X):
    esp = pd.read_csv(ESP / "teste_capital_doxa.csv", index_col=0).iloc[:, 0]
    a, b = associacoes_esperadas.loc[0, ["variavel_a", "variavel_b"]]
    r = testes.associacao(X[a], X[b], n_perm=20_000, seed=42)
    for chave in ("chi2", "gl", "p_assintotico", "p_permutacao", "V_Cramer"):
        assert round(getattr(r, chave), 4) == pytest.approx(esp[chave], abs=1e-12), chave


def test_circularidade(X, classes, var_crenca, cfg):
    esp = pd.read_csv(ESP / "acm_classe_x_crenca.csv", index_col=0)
    obt = testes.teste_circularidade(X, var_crenca, n_classes=cfg["n_classes"], n_eixos=cfg["EIXOS_CAH"],
                                     consolidar=cfg["consolidar"], n_perm=20_000, seed=42, classes_com=classes)
    obt.index = esp.index
    pd.testing.assert_frame_equal(obt[esp.columns].astype(float), esp.astype(float), rtol=1e-9, check_names=False)


def test_permutacao_vetorizada_igual_ao_laco(associacoes_esperadas, X):
    a, b = associacoes_esperadas.loc[1, ["variavel_a", "variavel_b"]]  # tabela 2×2 (correção de Yates)
    r = testes.associacao(X[a], X[b], n_perm=600, seed=7)
    assert r.p_permutacao == testes.chi2_permutacao_ingenuo(X[a], X[b], r.chi2, n_perm=600, seed=7)


# ------------------------------------------------------------------------------------------------ robustez
def test_robustez_retirar_variavel(X, modelo, classes, cfg):
    esp = pd.read_csv(ESP / "acm_robustez.csv", index_col=0)
    linhas = {rotulo: rotulo.split()[1] for rotulo in esp.index if rotulo.startswith("Sem V")}
    variaveis = {codigo: next(v for v in X.columns if v.startswith(codigo + "_")) for codigo in linhas.values()}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        tab = robustez.retirar_cada_variavel(X[list(X.columns)], classes_ref=classes, n_classes=cfg["n_classes"],
                                             n_eixos=cfg["EIXOS_CAH"], consolidar=True, referencia=modelo)
    assert len(linhas) >= 2
    for rotulo, codigo in linhas.items():
        linha = tab.loc[variaveis[codigo]]
        assert round(linha["RV"], 3) == esp.loc[rotulo, "RV"]
        assert round(linha["procrustes"], 3) == esp.loc[rotulo, "procrustes"]
        assert round(linha["pct_mesma_classe"], 1) == esp.loc[rotulo, "pct_mesma_classe"]
        mudam_esp = {p.split(" → ")[0] for p in str(esp.loc[rotulo, "mudam"]).split("; ")}
        mudam = {p.split(": ")[0] for p in linha["mudam"].split("; ")}
        assert mudam == mudam_esp


def test_robustez_carteira_difusa(X, modelo):
    esp = pd.read_csv(ESP / "acm_robustez.csv", index_col=0)
    rotulo = next(r for r in esp.index if "difusa" in r)
    W = ler("carteira_v2.csv", index_col=0).loc[X.index]
    difusa = ModernMCA(correction="none").fit_fuzzy(X, {"Carteira": W.div(W.sum(axis=1), axis=0)})
    sim = robustez.similaridade_plano(modelo.row_coordinates(2), difusa.row_coordinates(2))
    assert round(sim["RV"], 3) == esp.loc[rotulo, "RV"]
    assert round(sim["procrustes"], 3) == esp.loc[rotulo, "procrustes"]


def test_robustez_procedimento_anterior(X, classes):
    esp = pd.read_csv(ESP / "acm_robustez.csv", index_col=0)
    rotulo = esp.index[esp["RV"].isna()][0]
    anterior = ModernMCA().fit(X).hierarchical_clustering(n_classes=3)
    assert round(robustez.pareamento_classes(classes, anterior)["pct_mesma_classe"], 1) == esp.loc[rotulo, "pct_mesma_classe"]


# ------------------------------------------------------------------------------------------ projeto de ouro
@pytest.fixture(scope="module")
def analise_ouro():
    from modernmca.analise import Analise
    from modernmca.projeto import Projeto

    caminho = DIR_PRIVADOS / "dissertacao.acm.json"
    if not caminho.exists():
        pytest.skip("dissertacao.acm.json ausente")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return Analise(Projeto.carregar(caminho)).executar()


def test_projeto_de_ouro_reproduz_as_tabelas(analise_ouro, associacoes_esperadas):
    a = analise_ouro
    comparar(a.modelo.eigenvalues_table(), pd.read_csv(ESP / "acm_autovalores.csv", index_col=0), 4)
    comparar(a.modelo.category_table(2), pd.read_csv(ESP / "acm_categorias.csv", index_col=0), 4)
    esp_cl = pd.read_csv(ESP / "acm_classes_cah.csv", index_col=0)
    assert a.classes.loc[esp_cl.index].tolist() == esp_cl["classe"].tolist()
    assert [a.nome_classe(c) for c in esp_cl["classe"]] == esp_cl["nome"].tolist()
    comparar(a.sup_ponderados, pd.read_csv(ESP / "acm_clusters_suplementares_v2.csv", index_col=0), 4)
    tabs = a.tabelas()
    assert list(tabs["acima_da_media"].index) == list(
        pd.read_csv(ESP / "acm_tabela3_categorias_relevantes.csv", index_col=0).index)
    # classe × variável, como no script 02 (classe pelos nomes; outsourcing sem o caso não verificado)
    esp = associacoes_esperadas[associacoes_esperadas["variavel_a"] == "Classe CAH"]
    for _, linha in esp.iterrows():
        var = linha["variavel_b"] if linha["variavel_b"] in a.classe_x["variavel_b"].values else "Outsourcing"
        obt = a.classe_x.set_index("variavel_b").loc[var]
        for col in ("n", "chi2", "gl", "p_assintotico", "p_permutacao", "V_Cramer"):
            assert round(float(obt[col]), 4) == pytest.approx(linha[col], abs=1e-9), (var, col)


def test_projeto_de_ouro_gera_as_figuras(analise_ouro):
    ids = [e["id"] for e in analise_ouro.especificacoes_figuras()]
    assert {f"acm_{n}" for n in ("nuvem_categorias", "nuvem_categorias_ativas", "nuvem_individuos",
                                 "individuos_clusters_suplementares", "destaque_plataformas", "destaque_mediadoras",
                                 "destaque_especialistas")} <= set(ids)
    fig = analise_ouro.figura({"id": "acm_nuvem_categorias", "tipo": "categorias", "suplementares": ["ponderados"]},
                              ajustar=False)
    assert len(fig.rotulos) == 15 + 8  # as 15 categorias acima da média e os 8 clusters
    assert all(h.get_alpha() in (None, 1) for h in fig.ax.get_legend().legend_handles)


def test_figuras_de_ouro_com_o_motor_identicas_ao_adjusttext(analise_ouro, monkeypatch):
    """As figuras do projeto de ouro saem com os rótulos nas mesmas posições, bit a bit, do adjustText 1.4.0."""
    adjust_text = pytest.importorskip("adjustText").adjust_text
    from modernmca.viz import rotulos as mod_rotulos

    def original(textos, x, y, ax, arrowprops=None, **params):
        return list(adjust_text(textos, x=x, y=y, ax=ax, arrowprops=arrowprops, **params)[1] or [])

    especs = [e for e in analise_ouro.especificacoes_figuras() if e["tipo"] in ("categorias", "individuos")]
    novas = {}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        mod_rotulos.limpar_cache()
        for e in especs:
            f = analise_ouro.figura(e)
            novas[e["id"]] = ({k: r.texto.get_position() for k, r in f.rotulos.items()}, len(f.ax.patches))
        monkeypatch.setattr(mod_rotulos, "ajustar_textos", original)
        mod_rotulos.limpar_cache()
        for e in especs:
            f = analise_ouro.figura(e)
            assert novas[e["id"]] == ({k: r.texto.get_position() for k, r in f.rotulos.items()}, len(f.ax.patches))
    mod_rotulos.limpar_cache()
