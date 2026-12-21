"""Elementos suplementares (ilustrativos): variáveis categóricas, categorias ponderadas e indivíduos.

Os elementos suplementares são posicionados no espaço já construído pelas variáveis ativas, sem participar do
cálculo dos eixos.
"""
from __future__ import annotations

from typing import Callable, Optional

import numpy as np
import pandas as pd

from .avisos import ErroACM, avisar
from .entradas import nome_categoria, politicas_por_variavel


def _alinhar(modelo, df: pd.DataFrame, nome: str) -> pd.DataFrame:
    """Linhas de `df` na ordem dos indivíduos do modelo (os ausentes ficam como faltantes, com aviso)."""
    indice = modelo._indice_linhas()
    faltam = indice.difference(df.index)
    if len(faltam):
        if len(faltam) == len(indice):
            raise ErroACM("erro.indice_suplementar", tabela=nome)
        avisar("aviso.suplementar_sem_linhas", modelo.avisos_, tabela=nome, n=len(faltam),
               linhas=[str(i) for i in faltam[:10]])
    return df.reindex(indice)


def projetar_categoricas(modelo, df_sup: pd.DataFrame, n: Optional[int] = None) -> pd.DataFrame:
    """Projeta variáveis categóricas suplementares.

    Para cada categoria: coordenada na escala das categorias ativas (ponto médio / √λ), ponto médio na nuvem dos
    indivíduos, efetivo e valor-teste v = coord · sqrt(n_k (N−1) / (N − n_k)), com N = nº de indivíduos.
    Os faltantes não formam categoria (os indivíduos sem valor ficam fora de todas as categorias da variável).
    """
    n = modelo._dims(n)
    F = modelo.F_[:, :n]
    lam = modelo.eigenvalues_raw_[:n]
    N = F.shape[0]
    df_sup = _alinhar(modelo, df_sup, "categoricas")
    linhas = []
    for var in df_sup.columns:
        coluna = df_sup[var]
        for cat in pd.unique(coluna.dropna()):
            mascara = (coluna == cat).to_numpy(dtype=bool)
            n_k = mascara.sum()
            ponto_medio = F[mascara].mean(axis=0)
            coord = ponto_medio / np.sqrt(lam)
            vteste = coord * np.sqrt(n_k * (N - 1) / max(N - n_k, 1e-12))
            linha = {"variavel": var, "categoria": nome_categoria(var, cat), "n": n_k}
            for i in range(n):
                linha[f"Dim {i + 1}"] = coord[i]
                linha[f"Ponto médio {i + 1}"] = ponto_medio[i]
                linha[f"v.teste {i + 1}"] = vteste[i]
            linhas.append(linha)
    if not linhas:
        raise ErroACM("erro.sem_categorias_suplementares")
    return pd.DataFrame(linhas).set_index("categoria")


def projetar_ponderadas(modelo, W: pd.DataFrame, n: Optional[int] = None, n_perm: int = 10_000, seed: int = 42,
                        progresso: Callable[[int, int], None] | None = None) -> pd.DataFrame:
    """Projeta categorias suplementares ponderadas (baricentros ponderados dos indivíduos).

    `W` tem os indivíduos nas linhas e as categorias nas colunas (ex.: nº de clientes de cada cluster em cada
    indivíduo). A coordenada de cada categoria é o baricentro dos indivíduos ponderado por W, dividido por √λ.

    Teste de permutação: as linhas de W são embaralhadas entre os indivíduos (cada perfil de pesos fica intacto, mas
    desligado da posição no espaço). O p-valor é (nº de permutações com distância à origem, no plano dos `n` eixos,
    maior ou igual à observada + 1) / (n_perm + 1); idem eixo a eixo, com |coordenada|.
    A sequência de `rng.permutation` é a do código original (regressão com a dissertação).
    """
    n = modelo._dims(n)
    F = modelo.F_[:, :n]
    lam = modelo.eigenvalues_raw_[:n]
    W = _alinhar(modelo, W, "ponderadas").astype(float)
    if W.isna().any().any():
        avisar("aviso.pesos_faltantes", modelo.avisos_, n=int(W.isna().sum().sum()))
        W = W.fillna(0.0)
    if (W.to_numpy() < 0).any():
        raise ErroACM("erro.pesos_negativos")
    vazias = [c for c in W.columns if W[c].sum() == 0]
    if vazias:
        avisar("aviso.coluna_vazia", modelo.avisos_, colunas=[str(c) for c in vazias])
        W = W.drop(columns=vazias)
    Wv = W.to_numpy()
    pesos = Wv.sum(axis=0)

    def baricentros(Wm):
        return (Wm.T @ F) / Wm.sum(axis=0)[:, None]

    obs = baricentros(Wv)
    dist_obs = np.sqrt(np.sum((obs / np.sqrt(lam)) ** 2, axis=1))
    rng = np.random.default_rng(seed)
    maiores = np.zeros(Wv.shape[1])
    maiores_eixo = np.zeros((Wv.shape[1], n))
    passo = max(1, n_perm // 100)
    for it in range(n_perm):
        Wp = Wv[rng.permutation(Wv.shape[0])]
        perm = baricentros(Wp) / np.sqrt(lam)
        maiores += np.sqrt(np.sum(perm ** 2, axis=1)) >= dist_obs - 1e-12
        maiores_eixo += np.abs(perm) >= np.abs(obs / np.sqrt(lam)) - 1e-12
        if progresso is not None and (it + 1) % passo == 0:
            progresso(it + 1, n_perm)

    tab = pd.DataFrame(index=W.columns)
    tab["peso_total"] = pesos
    for i in range(n):
        tab[f"Dim {i + 1}"] = obs[:, i] / np.sqrt(lam[i])
        tab[f"Ponto médio {i + 1}"] = obs[:, i]
    tab["distancia_plano"] = dist_obs
    tab["p_permutacao_plano"] = (maiores + 1) / (n_perm + 1)
    for i in range(n):
        tab[f"p_permutacao_{i + 1}"] = (maiores_eixo[:, i] + 1) / (n_perm + 1)
    return tab


def projetar_individuos(modelo, X, n: Optional[int] = None) -> pd.DataFrame:
    """Coordenadas de indivíduos suplementares pela fórmula de transição.

    f_i = Σ_k (z_ik / Q − c_k) g_k / √λ, somando nas categorias ativas (o termo em c_k é nulo na ACM padrão e
    centra a projeção na específica). Categoria desconhecida é ignorada, com aviso, e a divisão continua por Q.
    Os faltantes seguem a política do modelo ('passive'/'category': categoria `missing_label`; demais: ignorados).
    """
    modelo._check()
    if modelo.fuzzy_:
        raise ErroACM("erro.transform_difusa")
    if isinstance(X, pd.DataFrame):
        df = X
    else:
        valores = np.asarray(X, dtype=object)
        if valores.ndim != 2 or valores.shape[1] != len(modelo.variables_):
            raise ErroACM("erro.colunas_transform", esperadas=len(modelo.variables_))
        df = pd.DataFrame(valores, columns=modelo.variables_)
    faltam = [v for v in modelo.variables_ if v not in df.columns]
    if faltam:
        raise ErroACM("erro.variaveis_ausentes", variaveis=faltam)

    n = modelo._dims(n)
    posicao = {c: j for j, c in enumerate(modelo.categories_)}
    politicas = politicas_por_variavel(modelo.missing, modelo.variables_)
    Z_new = np.zeros((len(df), len(modelo.categories_)))
    desconhecidas: dict[str, int] = {}
    n_faltantes = 0
    for var in modelo.variables_:
        coluna = df[var].astype(object)
        if politicas[var] in ("passive", "category"):
            coluna = coluna.where(coluna.notna(), modelo.missing_label)
        for i, valor in enumerate(coluna.to_numpy()):
            if pd.isna(valor):
                n_faltantes += 1
                continue
            j = posicao.get(nome_categoria(var, valor))
            if j is None:
                chave = nome_categoria(var, valor)
                desconhecidas[chave] = desconhecidas.get(chave, 0) + 1
                continue
            Z_new[i, j] = 1.0
    if desconhecidas:
        avisar("aviso.categoria_desconhecida", modelo.avisos_, categorias=list(desconhecidas))
    if n_faltantes:
        avisar("aviso.faltantes_ignorados", modelo.avisos_, n=n_faltantes)

    ativas = modelo.active_mask_
    perfis = Z_new / modelo.n_variables_ - modelo.column_masses_
    coords = perfis[:, ativas] @ modelo.G_[ativas, :n] / np.sqrt(modelo.eigenvalues_raw_[:n])
    indice = df.index if isinstance(X, pd.DataFrame) else None
    return pd.DataFrame(coords, index=indice, columns=[f"Dim {i + 1}" for i in range(n)])
