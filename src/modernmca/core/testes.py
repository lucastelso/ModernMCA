"""Testes estatísticos que acompanham a ACM, adequados a amostras pequenas.

* `associacao`: tabela cruzada, χ² (com a correção de Yates nas tabelas 2×2, como o padrão do scipy), graus de
  liberdade, p-valor assintótico, **p-valor por permutação** (Monte Carlo do teste condicional exato), V de Cramér,
  parcela de caselas com frequência esperada < 5 e resíduos padronizados ajustados.
* `matriz_associacoes`: todos os pares de variáveis; aviso quando duas ativas passam do limiar de redundância.
* `classe_x_variaveis` e `teste_circularidade`: a classe da CAH contra cada variável; a associação entre a classe e uma
  variável ativa com a variável dentro e fora do modelo.
* `kruskal_wallis` e `correlacoes_eixos`: variáveis numéricas suplementares.

Permutação: permuta-se a segunda variável com `rng.permutation`, uma chamada por permutação, como no código da
dissertação. Com o mesmo `default_rng(seed)`, `rng.permutation(cb)` é igual a `cb[rng.permutation(len(cb))]`: a
sequência de permutações de índices só depende de (n, seed, n_perm) e é gerada uma vez e reaproveitada por todos os
pares (`_blocos_indices`). As tabelas são montadas com `np.bincount` sobre códigos inteiros e o χ² de todas sai de uma
vez (`_chi2_lote`), com as mesmas operações de ponto flutuante do `scipy.stats.chi2_contingency` (as margens não mudam
com a permutação, logo as esperadas também não); as estatísticas a menos de 1e-9 (relativo) do χ² observado são
recalculadas pelo próprio scipy. Os p-valores ficam idênticos aos do laço com `pd.crosstab`.
"""
from __future__ import annotations

import threading
from collections import OrderedDict
from dataclasses import dataclass, field
from itertools import combinations
from typing import Callable, Iterator

import numpy as np
import pandas as pd

from .avisos import avisar

LIMIAR_REDUNDANCIA = 0.7
_BLOCO = 2_000
_CACHE_BYTES = 64 * 2**20  # maior matriz de permutações guardada (n_perm × n índices)
_CACHE_ITENS = 4
_cache_indices: OrderedDict[tuple, np.ndarray] = OrderedDict()
_trava_cache = threading.Lock()


# ------------------------------------------------------------------------------------------------- utilidades
def _codigos(valores: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(categorias em ordem crescente, código de cada valor): a mesma ordem das linhas/colunas de `pd.crosstab`."""
    categorias = np.array(sorted(pd.unique(valores)), dtype=object)
    posicao = {c: i for i, c in enumerate(categorias)}
    return categorias, np.fromiter((posicao[v] for v in valores), dtype=np.intp, count=len(valores))


def _chi2(tabela: np.ndarray, correcao_yates: bool = True) -> float:
    from scipy.stats import chi2_contingency
    return float(chi2_contingency(tabela, correction=correcao_yates)[0])


def _chi2_lote(observadas: np.ndarray, esperadas: np.ndarray, yates: bool) -> np.ndarray:
    """χ² de Pearson de cada linha de `observadas` (m × caselas), contra as mesmas `esperadas` (1 × caselas).

    Repete, na mesma ordem, as operações do `chi2_contingency` (correção de Yates, termos e soma da tabela contígua),
    então o resultado é o mesmo, bit a bit, do que o scipy daria tabela a tabela.
    """
    o = observadas.astype(np.float64)
    if yates:
        diff = esperadas - o
        o = o + np.minimum(0.5, np.abs(diff)) * np.sign(diff)
    return ((o - esperadas) ** 2 / esperadas).sum(axis=1)


def _tipo_indice(n: int):
    return np.int16 if n <= np.iinfo(np.int16).max else np.int32 if n <= np.iinfo(np.int32).max else np.int64


def _gerar_indices(rng: np.random.Generator, n: int, m: int, tipo) -> np.ndarray:
    bloco = np.empty((m, n), dtype=tipo)
    for i in range(m):
        bloco[i] = rng.permutation(n)
    return bloco


def _blocos_indices(n: int, n_perm: int, seed) -> Iterator[np.ndarray]:
    """Blocos (m × n) das permutações de índices: a linha i é a i-ésima `rng.permutation(n)` de `default_rng(seed)`.

    A matriz inteira fica em cache (as LRU `_CACHE_ITENS` mais recentes, até `_CACHE_BYTES` cada), pois com a mesma
    semente todos os pares do mesmo tamanho usam as mesmas permutações.
    """
    tipo = _tipo_indice(n)
    if n_perm <= 0:
        return
    cacheavel = isinstance(seed, (int, np.integer)) and n_perm * n * np.dtype(tipo).itemsize <= _CACHE_BYTES
    if not cacheavel:
        rng = np.random.default_rng(seed)
        feitas = 0
        while feitas < n_perm:
            m = min(_BLOCO, n_perm - feitas)
            yield _gerar_indices(rng, n, m, tipo)
            feitas += m
        return
    chave = (n, n_perm, int(seed))
    with _trava_cache:
        todos = _cache_indices.get(chave)
        if todos is not None:
            _cache_indices.move_to_end(chave)
    if todos is None:
        todos = _gerar_indices(np.random.default_rng(seed), n, n_perm, tipo)
        todos.flags.writeable = False
        with _trava_cache:
            _cache_indices[chave] = todos
            while len(_cache_indices) > _CACHE_ITENS:
                _cache_indices.popitem(last=False)
    for inicio in range(0, n_perm, _BLOCO):
        yield todos[inicio:inicio + _BLOCO]


def residuos_ajustados(tabela: pd.DataFrame) -> pd.DataFrame:
    """Resíduos padronizados ajustados de cada casela: (o − e) / sqrt(e (1 − l/n)(1 − c/n)).

    Seguem aproximadamente a normal padrão sob independência: |r| > 2 indica casela com mais (r > 0) ou menos (r < 0)
    casos do que o esperado.
    """
    o = tabela.to_numpy(dtype=float)
    n = o.sum()
    linhas = o.sum(axis=1, keepdims=True)
    colunas = o.sum(axis=0, keepdims=True)
    e = linhas * colunas / n
    with np.errstate(invalid="ignore", divide="ignore"):
        r = (o - e) / np.sqrt(e * (1 - linhas / n) * (1 - colunas / n))
    return pd.DataFrame(r, index=tabela.index, columns=tabela.columns)


def chi2_permutacao(a: np.ndarray, b: np.ndarray, chi2_obs: float, n_perm: int = 10_000, seed: int = 42,
                    correcao_yates: bool = True, progresso: Callable[[int, int], None] | None = None) -> float:
    """p-valor do χ² por permutação de `b`: (nº de permutações com χ² ≥ observado + 1) / (n_perm + 1)."""
    from scipy.stats import contingency
    cats_a, ca = _codigos(a)
    cats_b, cb = _codigos(b)
    na, nb = len(cats_a), len(cats_b)
    k = na * nb
    observada = np.bincount(ca * nb + cb, minlength=k).reshape(na, nb)
    # Permutar b não muda as margens: as esperadas de toda tabela permutada são as da observada.
    esperadas = contingency.expected_freq(observada).reshape(1, k)
    gl = (na - 1) * (nb - 1)
    yates = correcao_yates and gl == 1
    tolerancia = 1e-9 * abs(chi2_obs)
    cache: dict[bytes, float] = {}
    maiores = 0
    feitas = 0
    for bloco in _blocos_indices(len(cb), n_perm, seed):
        m = len(bloco)
        chaves = ca[None, :] * nb + cb[bloco] + (np.arange(m) * k)[:, None]
        tabelas = np.bincount(chaves.ravel(), minlength=m * k).reshape(m, k)
        valores = _chi2_lote(tabelas, esperadas, yates) if gl > 0 else np.zeros(m)
        for i in np.flatnonzero(np.abs(valores - chi2_obs) <= tolerancia):  # empates e fronteira: decide o scipy
            chave = tabelas[i].tobytes()
            if chave not in cache:
                cache[chave] = _chi2(tabelas[i].reshape(na, nb), correcao_yates)
            valores[i] = cache[chave]
        maiores += int(np.count_nonzero(valores >= chi2_obs))
        feitas += m
        if progresso is not None:
            progresso(feitas, n_perm)
    return (maiores + 1) / (n_perm + 1)


def chi2_permutacao_ingenuo(a, b, chi2_obs: float, n_perm: int = 10_000, seed: int = 42) -> float:
    """O laço original (uma `pd.crosstab` por permutação). Lento; serve de referência nos testes."""
    from scipy.stats import chi2_contingency
    rng = np.random.default_rng(seed)
    a, b = np.asarray(a), np.asarray(b)
    perm = np.array([chi2_contingency(pd.crosstab(a, rng.permutation(b)))[0] for _ in range(n_perm)])
    return (np.sum(perm >= chi2_obs) + 1) / (n_perm + 1)


# ------------------------------------------------------------------------------------------------ associação
@dataclass
class ResultadoAssociacao:
    variavel_a: str
    variavel_b: str
    n: int
    chi2: float
    gl: int
    p_assintotico: float
    p_permutacao: float
    V_Cramer: float
    pct_esperadas_menor_5: float
    n_perm: int
    tabela: pd.DataFrame = field(repr=False)
    esperadas: pd.DataFrame = field(repr=False)
    residuos: pd.DataFrame = field(repr=False)

    def resumo(self) -> dict:
        """Os números do teste (sem as tabelas), na ordem das colunas de `matriz_associacoes`."""
        return {"variavel_a": self.variavel_a, "variavel_b": self.variavel_b, "n": self.n, "chi2": self.chi2,
                "gl": self.gl, "p_assintotico": self.p_assintotico, "p_permutacao": self.p_permutacao,
                "V_Cramer": self.V_Cramer, "pct_esperadas_menor_5": self.pct_esperadas_menor_5}

    def tabela_texto(self) -> str:
        """A tabela cruzada numa linha: 'linha: col=n, col=n; ...'."""
        return "; ".join(f"{i}: " + ", ".join(f"{c}={v}" for c, v in linha.items())
                         for i, linha in self.tabela.iterrows())


def associacao(a: pd.Series, b: pd.Series, n_perm: int = 10_000, seed: int = 42, correcao_yates: bool = True,
               progresso: Callable[[int, int], None] | None = None, avisos: list | None = None) -> ResultadoAssociacao:
    """χ² entre duas variáveis categóricas, com p-valor por permutação de `b` e V de Cramér.

    Os pares com faltante saem do teste (`dropna`). O V de Cramér usa o χ² sem correção de continuidade.
    Com uma só categoria em alguma das variáveis, o teste não se aplica (resultados NaN, com aviso).
    """
    from scipy.stats import chi2_contingency, contingency
    nome_a = str(a.name) if a.name is not None else "a"
    nome_b = str(b.name) if b.name is not None else "b"
    d = pd.concat([a.rename("a"), b.rename("b")], axis=1).dropna()
    tab = pd.crosstab(d["a"], d["b"])
    tab.index.name, tab.columns.name = nome_a, nome_b
    vazio = pd.DataFrame(index=tab.index, columns=tab.columns, dtype=float)
    if min(tab.shape) < 2:
        avisar("aviso.associacao_degenerada", avisos, a=nome_a, b=nome_b)
        return ResultadoAssociacao(nome_a, nome_b, len(d), np.nan, 0, np.nan, np.nan, np.nan, np.nan, n_perm,
                                   tab, vazio, vazio)
    chi2, p_assint, gl, esperadas = chi2_contingency(tab, correction=correcao_yates)
    va = d["a"].to_numpy(dtype=object)
    vb = d["b"].to_numpy(dtype=object)
    p_perm = chi2_permutacao(va, vb, chi2, n_perm=n_perm, seed=seed, correcao_yates=correcao_yates,
                             progresso=progresso) if n_perm > 0 else np.nan
    return ResultadoAssociacao(
        variavel_a=nome_a, variavel_b=nome_b, n=len(d), chi2=float(chi2), gl=int(gl), p_assintotico=float(p_assint),
        p_permutacao=float(p_perm), V_Cramer=float(contingency.association(tab, method="cramer")),
        pct_esperadas_menor_5=float(100 * np.mean(esperadas < 5)), n_perm=n_perm, tabela=tab,
        esperadas=pd.DataFrame(esperadas, index=tab.index, columns=tab.columns), residuos=residuos_ajustados(tab))


def matriz_associacoes(dados: pd.DataFrame, pares: list[tuple[str, str]] | None = None, n_perm: int = 10_000,
                       seed: int = 42, ativas: list[str] | None = None, limiar: float = LIMIAR_REDUNDANCIA,
                       progresso: Callable[[int, int], None] | None = None,
                       avisos: list | None = None) -> pd.DataFrame:
    """Teste de associação para cada par de variáveis (todos os pares, se `pares` for None).

    Avisa (sem impedir a análise) quando duas variáveis ativas têm V de Cramér acima de `limiar`: elas medem quase a
    mesma coisa e pesam em dobro na construção dos eixos.
    """
    pares = list(pares) if pares is not None else list(combinations(dados.columns, 2))
    linhas = []
    for i, (a, b) in enumerate(pares):
        r = associacao(dados[a], dados[b], n_perm=n_perm, seed=seed, avisos=avisos)
        linhas.append({**r.resumo(), "tabela": r.tabela_texto()})
        if progresso is not None:
            progresso(i + 1, len(pares))
    tab = pd.DataFrame(linhas)
    if ativas is not None and len(tab):
        ativas = set(ativas)
        redundantes = tab[tab["variavel_a"].isin(ativas) & tab["variavel_b"].isin(ativas) & (tab["V_Cramer"] > limiar)]
        for _, linha in redundantes.iterrows():
            avisar("aviso.redundancia", avisos, a=linha["variavel_a"], b=linha["variavel_b"],
                   v=f"{linha['V_Cramer']:.2f}", limiar=limiar)
    return tab


def matriz_v(tabela: pd.DataFrame, valor: str = "V_Cramer") -> pd.DataFrame:
    """Matriz quadrada (simétrica) de `valor` a partir da tabela longa de `matriz_associacoes`."""
    nomes = list(dict.fromkeys(list(tabela["variavel_a"]) + list(tabela["variavel_b"])))
    m = pd.DataFrame(np.nan, index=nomes, columns=nomes)
    for _, linha in tabela.iterrows():
        m.loc[linha["variavel_a"], linha["variavel_b"]] = m.loc[linha["variavel_b"], linha["variavel_a"]] = linha[valor]
    if valor == "V_Cramer":
        for nome in nomes:
            m.loc[nome, nome] = 1.0
    return m


def classe_x_variaveis(classes: pd.Series, dados: pd.DataFrame, n_perm: int = 10_000, seed: int = 42,
                       avisos: list | None = None) -> pd.DataFrame:
    """Associação entre a classe da CAH e cada variável de `dados`."""
    classes = classes.rename(classes.name or "classe")
    return pd.DataFrame([{**associacao(classes, dados[v].reindex(classes.index), n_perm=n_perm, seed=seed,
                                       avisos=avisos).resumo()} for v in dados.columns])


def teste_circularidade(X: pd.DataFrame, variavel: str, n_classes: int, n_eixos: int | None = None,
                        consolidar: bool = True, parametros_acm: dict | None = None, n_perm: int = 20_000,
                        seed: int = 42, classes_com: pd.Series | None = None,
                        avisos: list | None = None, metodo_cah: str = "ward") -> pd.DataFrame:
    """Associação entre a classe e uma variável ativa, com a variável dentro ('com') e fora ('sem') do modelo.

    Se a associação só existe quando a variável ajuda a construir o espaço, ela é em parte circular: as classes
    foram formadas também por ela. `classes_com` permite passar a partição já obtida com o modelo completo.
    """
    from .mca import ModernMCA

    parametros_acm = parametros_acm or {}
    if classes_com is None:
        classes_com = ModernMCA(**parametros_acm).fit(X).hierarchical_clustering(n_classes, n_eixos, consolidar,
                                                                                 metodo=metodo_cah)
    sem = ModernMCA(**parametros_acm).fit(X.drop(columns=[variavel]))
    classes_sem = sem.hierarchical_clustering(n_classes, n_eixos, consolidar, metodo=metodo_cah)
    linhas = {}
    for nome, c in (("com", classes_com), ("sem", classes_sem)):
        r = associacao(c, X[variavel].reindex(c.index), n_perm=n_perm, seed=seed, avisos=avisos)
        linhas[nome] = {k: v for k, v in r.resumo().items() if k not in ("variavel_a", "variavel_b")}
    return pd.DataFrame(linhas).T.rename_axis("modelo")


# -------------------------------------------------------------------------------------- numéricas suplementares
def _permutacoes(x: np.ndarray, n_perm: int, seed):
    """Blocos de `x` permutado: `x[rng.permutation(len(x))]` a cada permutação, com `default_rng(seed)`."""
    for bloco in _blocos_indices(len(x), n_perm, seed):
        yield x[bloco]


def kruskal_wallis(classes: pd.Series, x: pd.Series, n_perm: int = 10_000, seed: int = 42) -> dict:
    """Kruskal-Wallis (H) de uma variável numérica entre as classes, com p-valor assintótico e por permutação.

    A permutação embaralha os valores de `x` entre os indivíduos (H ≥ observado conta a favor da hipótese nula).
    """
    from scipy.stats import kruskal, rankdata
    d = pd.concat([classes.rename("g"), pd.to_numeric(x, errors="coerce").rename("x")], axis=1).dropna()
    grupos = [g["x"].to_numpy() for _, g in d.groupby("g")]
    if len(grupos) < 2 or len(d) < 3:
        return {"n": len(d), "H": np.nan, "gl": len(grupos) - 1, "p_assintotico": np.nan, "p_permutacao": np.nan}
    if d["x"].nunique() < 2:
        return {"n": len(d), "H": np.nan, "gl": len(grupos) - 1, "p_assintotico": np.nan, "p_permutacao": np.nan}
    H, p = kruskal(*grupos)
    _, cg = _codigos(d["g"].to_numpy(dtype=object))
    k = cg.max() + 1
    n_g = np.bincount(cg, minlength=k)
    postos = rankdata(d["x"].to_numpy())
    N = len(postos)
    t = np.unique(postos, return_counts=True)[1]
    correcao = 1 - np.sum(t ** 3 - t) / (N ** 3 - N)

    def h(somas):
        return (12 / (N * (N + 1)) * np.sum(somas ** 2 / n_g, axis=-1) - 3 * (N + 1)) / correcao

    H_obs = h(np.bincount(cg, weights=postos, minlength=k))
    maiores = 0
    for bloco in _permutacoes(postos, n_perm, seed):
        m = len(bloco)
        chaves = cg[None, :] + (np.arange(m) * k)[:, None]
        somas = np.bincount(chaves.ravel(), weights=bloco.ravel(), minlength=m * k).reshape(m, k)
        maiores += int(np.sum(h(somas) >= H_obs - 1e-12 * abs(H_obs)))
    return {"n": N, "H": float(H), "gl": k - 1, "p_assintotico": float(p),
            "p_permutacao": (maiores + 1) / (n_perm + 1) if n_perm > 0 else np.nan}


def _r_linhas(x: np.ndarray, Y: np.ndarray) -> np.ndarray:
    xc = x - x.mean()
    Yc = Y - Y.mean(axis=1, keepdims=True)
    return (Yc @ xc) / (np.sqrt((Yc ** 2).sum(axis=1)) * np.sqrt((xc ** 2).sum()))


def correlacoes_eixos(coordenadas: pd.DataFrame, x: pd.Series, n_perm: int = 10_000, seed: int = 42) -> pd.DataFrame:
    """Correlação de Pearson e de Spearman entre uma variável numérica e as coordenadas de cada eixo.

    p-valores assintóticos (scipy) e por permutação (bilateral: |r permutado| ≥ |r observado|).
    """
    from scipy.stats import pearsonr, rankdata, spearmanr
    d = pd.concat([coordenadas, pd.to_numeric(x, errors="coerce").rename("__x__")], axis=1).dropna()
    xv = d.pop("__x__").to_numpy(dtype=float)
    linhas = {}
    for eixo in d.columns:
        f = d[eixo].to_numpy(dtype=float)
        r, p_r = pearsonr(f, xv)
        rho, p_rho = spearmanr(f, xv)
        postos_f = rankdata(f)
        postos_x = rankdata(xv)
        maiores_r = maiores_rho = 0
        for bloco in _permutacoes(np.column_stack([xv, postos_x]), n_perm, seed):
            maiores_r += int(np.sum(np.abs(_r_linhas(f, bloco[:, :, 0])) >= abs(r) - 1e-12))
            maiores_rho += int(np.sum(np.abs(_r_linhas(postos_f, bloco[:, :, 1])) >= abs(rho) - 1e-12))
        linhas[eixo] = {"n": len(xv), "pearson_r": float(r), "pearson_p_assintotico": float(p_r),
                        "pearson_p_permutacao": (maiores_r + 1) / (n_perm + 1),
                        "spearman_rho": float(rho), "spearman_p_assintotico": float(p_rho),
                        "spearman_p_permutacao": (maiores_rho + 1) / (n_perm + 1)}
    return pd.DataFrame(linhas).T
