"""Gráfico dos autovalores (diagrama de inércia), com o limiar das taxas modificadas."""
from __future__ import annotations

import numpy as np

from ..i18n import tr_em
from . import estilo as est
from .categorias import FiguraACM


def grafico_autovalores(modelo, max_eixos: int = 15, idioma: str = "pt_BR", fonte: str = "DejaVu Serif",
                        tamanho_fonte: float = 12, figsize=(9, 5)) -> FiguraACM:
    """Barras dos autovalores brutos; linha tracejada no limiar (1/Q, ou a média na ACM específica); acima de cada
    barra, a taxa de inércia da correção em uso."""
    n = min(max_eixos, modelo.n_dims_)
    lam = modelo.eigenvalues_raw_[:n]
    taxas = 100 * modelo.explained_variance_ratio_[:n]
    eixos = np.arange(1, n + 1)
    with est.contexto(fonte, tamanho_fonte):
        fig, ax = est.nova_figura(figsize)
        ax.bar(eixos, lam, color="#5A5959", width=0.65, zorder=3)
        for e, v, t in zip(eixos, lam, taxas):
            if t > 0:
                ax.text(e, v, est.decimal(t, 1, idioma) + "%", ha="center", va="bottom", fontsize=9)
        ax.axhline(modelo.threshold_, color="black", linestyle="--", linewidth=1.1)
        ax.text(n + 0.4, modelo.threshold_,
                tr_em(idioma, "fig.autovalores.limiar", valor=est.decimal(modelo.threshold_, 3, idioma)),
                va="bottom", ha="right", fontsize=9)
        ax.set_xticks(eixos)
        est.moldura_barras(ax, idioma)
        ax.set_xlabel(tr_em(idioma, "fig.autovalores.x"))
        ax.set_ylabel(tr_em(idioma, "fig.autovalores.y"))
        fig.tight_layout()
    return FiguraACM(fig, ax, "autovalores")
