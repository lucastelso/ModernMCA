"""Mapa de calor do V de Cramér entre os pares de variáveis, em tons de cinza."""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..core.testes import matriz_v
from ..i18n import tr_em
from . import estilo as est
from .categorias import FiguraACM


def mapa_associacoes(tabela: pd.DataFrame, nomes: dict | None = None, alfa: float = 0.05, idioma: str = "pt_BR",
                     fonte: str = "DejaVu Serif", tamanho_fonte: float = 11, figsize=None) -> FiguraACM:
    """`tabela`: saída de `testes.matriz_associacoes`. Valor de V em cada casela e '*' quando o p-valor por
    permutação é menor que `alfa`."""
    V = matriz_v(tabela)
    P = matriz_v(tabela, "p_permutacao")
    rotulos = [(nomes or {}).get(v, v) for v in V.index]
    # só o triângulo inferior, sem a diagonal (V = 1): linhas 2..k e colunas 1..k-1
    V, P = V.iloc[1:, :-1], P.iloc[1:, :-1]
    linhas, colunas = rotulos[1:], rotulos[:-1]
    k = len(V)
    figsize = figsize or (max(6, 0.75 * k + 3), max(5, 0.7 * k + 2))
    with est.contexto(fonte, tamanho_fonte):
        fig, ax = est.nova_figura(figsize)
        mascara = np.triu(np.ones((k, k), dtype=bool), 1)
        dados = np.ma.array(V.to_numpy(dtype=float), mask=mascara | np.isnan(V.to_numpy(dtype=float)))
        im = ax.imshow(dados, cmap="Greys", vmin=0, vmax=1)
        for i in range(k):
            for j in range(i + 1):
                v = V.iat[i, j]
                if np.isnan(v):
                    continue
                marca = "*" if P.iat[i, j] < alfa else ""
                ax.text(j, i, est.decimal(v, 2, idioma) + marca, ha="center", va="center", fontsize=9,
                        color="white" if v > 0.55 else "black")
        ax.set_xticks(range(k))
        ax.set_yticks(range(k))
        ax.set_xticklabels(colunas, rotation=45, ha="right")
        ax.set_yticklabels(linhas)
        for lado in ax.spines.values():
            lado.set_visible(False)
        barra = fig.colorbar(im, ax=ax, fraction=0.04, pad=0.02)
        barra.set_label(tr_em(idioma, "fig.associacoes.v"))
        barra.ax.yaxis.set_major_formatter(est.formatador(idioma))
        ax.set_title(tr_em(idioma, "fig.associacoes.nota", alfa=est.decimal(alfa, 2, idioma)), fontsize=9, loc="left")
        fig.tight_layout()
    return FiguraACM(fig, ax, "associacoes")
