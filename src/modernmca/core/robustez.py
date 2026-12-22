"""Robustez do espaço e da tipologia: comparação entre modelos e retirada de uma variável ativa de cada vez.

* `similaridade_plano`: coeficiente RV (Robert; Escoufier, 1976) e similaridade de Procrustes entre duas
  configurações de indivíduos num plano, indiferentes a rotações (úteis quando λ1 ≈ λ2 e os eixos podem girar).
* `congruencia`: coeficiente de congruência de Tucker, eixo a eixo.
* `pareamento_classes`: % de indivíduos que ficam na mesma classe, com as classes pareadas pela maior sobreposição
  (`linear_sum_assignment`).
* `retirar_cada_variavel`: refaz a ACM e a CAH sem cada variável ativa e mede RV, Procrustes e % na mesma classe.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def similaridade_plano(A: pd.DataFrame, B: pd.DataFrame) -> dict:
    """RV e Procrustes (1 − disparidade) entre as duas primeiras colunas de A e B, nos indivíduos comuns."""
    from scipy.spatial import procrustes
    comuns = A.index.intersection(B.index)
    X = A.loc[comuns].to_numpy()[:, :2]
    Y = B.loc[comuns].to_numpy()[:, :2]
    X = X - X.mean(axis=0)
    Y = Y - Y.mean(axis=0)
    sx, sy = X @ X.T, Y @ Y.T
    rv = np.trace(sx @ sy) / np.sqrt(np.trace(sx @ sx) * np.trace(sy @ sy))
    _, _, disparidade = procrustes(X, Y)
    return {"RV": float(rv), "procrustes": float(1 - disparidade)}


def congruencia(A: pd.DataFrame, B: pd.DataFrame) -> pd.Series:
    """Coeficiente de congruência de Tucker, eixo a eixo (insensível ao sinal)."""
    comuns = A.index.intersection(B.index)
    A, B = A.loc[comuns].to_numpy(), B.loc[comuns].to_numpy()
    k = min(A.shape[1], B.shape[1])
    phi = [abs(np.sum(A[:, i] * B[:, i])) / np.sqrt(np.sum(A[:, i] ** 2) * np.sum(B[:, i] ** 2)) for i in range(k)]
    return pd.Series(phi, index=[f"Dim {i + 1}" for i in range(k)], name="congruencia")


def pareamento_classes(referencia: pd.Series, outra: pd.Series) -> dict:
    """Pareia as classes de `outra` às de `referencia` pela maior sobreposição e mede a estabilidade.

    Devolve `pct_mesma_classe`, `mapa` ({classe de `outra`: classe de referência}) e `mudam` (lista de
    (indivíduo, classe de referência, classe pareada na outra partição)).
    """
    from scipy.optimize import linear_sum_assignment
    comuns = outra.index.intersection(referencia.index)
    tab = pd.crosstab(referencia.loc[comuns], outra.loc[comuns])
    lin, col = linear_sum_assignment(-tab.values)
    pct = 100 * tab.values[lin, col].sum() / len(comuns)
    mapa = {tab.columns[j]: tab.index[i] for i, j in zip(lin, col)}
    mudam = [(i, referencia[i], mapa.get(outra[i])) for i in comuns if mapa.get(outra[i]) != referencia[i]]
    return {"pct_mesma_classe": float(pct), "mapa": mapa, "mudam": mudam}


def comparar_modelos(referencia, classes_ref: pd.Series | None, outro, n_classes: int | None = None,
                     n_eixos: int | None = None, consolidar: bool = True, metodo_cah: str = "ward") -> dict:
    """RV e Procrustes do plano 1×2 e, se houver classes de referência, a % de indivíduos na mesma classe."""
    res = similaridade_plano(referencia.row_coordinates(2), outro.row_coordinates(2))
    if classes_ref is not None:
        k = n_classes or int(classes_ref.nunique())
        classes = outro.hierarchical_clustering(n_classes=k, n_eixos=n_eixos, consolidar=consolidar,
                                                metodo=metodo_cah)
        par = pareamento_classes(classes_ref, classes)
        res.update(pct_mesma_classe=par["pct_mesma_classe"], mudam=par["mudam"])
    return res


def retirar_cada_variavel(X: pd.DataFrame, parametros_acm: dict | None = None, classes_ref: pd.Series | None = None,
                          n_classes: int | None = None, n_eixos: int | None = None, consolidar: bool = True,
                          referencia=None, progresso=None, metodo_cah: str = "ward") -> pd.DataFrame:
    """Refaz a ACM (e a CAH, se houver `classes_ref`) sem cada variável ativa, uma de cada vez.

    Uma linha por variável retirada: RV e Procrustes do plano 1×2 em relação ao modelo completo, % de indivíduos que
    ficam na mesma classe e a lista dos que mudam ('indivíduo: classe de referência → classe pareada').
    """
    from .mca import ModernMCA

    parametros_acm = parametros_acm or {}
    referencia = referencia if referencia is not None else ModernMCA(**parametros_acm).fit(X)
    linhas = {}
    for i, var in enumerate(X.columns):
        outro = ModernMCA(**parametros_acm).fit(X.drop(columns=[var]))
        res = comparar_modelos(referencia, classes_ref, outro, n_classes, n_eixos, consolidar, metodo_cah)
        if "mudam" in res:
            res["mudam"] = "; ".join(f"{ind}: {de} → {para}" for ind, de, para in res["mudam"])
        linhas[var] = res
        if progresso is not None:
            progresso(i + 1, X.shape[1])
    return pd.DataFrame(linhas).T.rename_axis("variavel_retirada")
