"""Figuras da classificação: dendrograma com a linha de corte e gráfico dos saltos."""
from __future__ import annotations

import numpy as np

from ..i18n import tr_em
from . import estilo as est
from .categorias import FiguraACM


def altura_corte(cah, k: int) -> float:
    """Altura entre a fusão que deixa k classes e a seguinte (onde a árvore é cortada em k classes)."""
    h = cah.alturas
    if k <= 1:
        return h[0] * 1.05
    if k > len(h):
        return 0.0
    return (h[k - 2] + h[k - 1]) / 2


def dendrograma(cah, k: int | None = None, nomes=None, idioma: str = "pt_BR", fonte: str = "DejaVu Serif",
                tamanho_fonte: float = 12, figsize=None, max_folhas: int | None = 60) -> FiguraACM:
    """Dendrograma de Ward (em cinza) com a linha de corte em k classes. Com mais de `max_folhas` indivíduos, mostra
    só as últimas fusões; `max_folhas` 0 ou None mostra todas as folhas, com o nome de cada indivíduo (`nomes`, na
    ordem de `cah.classes`; padrão: o identificador). A largura cresce com o número de folhas."""
    from scipy.cluster.hierarchy import dendrogram
    k = k or cah.n_classes
    nomes = list(map(str, nomes if nomes is not None else cah.classes.index))
    n = len(nomes)
    truncar = bool(max_folhas) and n > max_folhas
    if figsize is None:
        folhas = max_folhas if truncar else n
        figsize = (min(60.0, max(12.0, 0.2 * folhas)), 7)
    with est.contexto(fonte, tamanho_fonte):
        fig, ax = est.nova_figura(figsize)
        kw = dict(truncate_mode="lastp", p=max_folhas) if truncar else dict(labels=nomes)
        dendrogram(cah.linkage, ax=ax, color_threshold=0, above_threshold_color="#3A3A3A",
                   leaf_rotation=90, leaf_font_size=9, **kw)
        corte = altura_corte(cah, k)
        ax.axhline(corte, color="black", linestyle="--", linewidth=1.2)
        ax.text(ax.get_xlim()[1], corte, f"  k = {k}", va="center", ha="left", fontsize=10)
        est.moldura_barras(ax, idioma)
        ax.set_ylabel(tr_em(idioma, "fig.dendrograma.altura"))
        ax.set_xlabel(tr_em(idioma, "fig.individuos"))
        fig.tight_layout()
    return FiguraACM(fig, ax, "dendrograma")


def grafico_saltos(cah, idioma: str = "pt_BR", fonte: str = "DejaVu Serif", tamanho_fonte: float = 12,
                   figsize=(8, 5)) -> FiguraACM:
    """Salto na altura de fusão para cada número de classes; o maior salto (k sugerido) em destaque."""
    with est.contexto(fonte, tamanho_fonte):
        fig, ax = est.nova_figura(figsize)
        ks = np.asarray(cah.saltos.index)
        cores = ["#2B2B2B" if kk == cah.k_sugerido else "#A3A3A3" for kk in ks]
        ax.bar(ks, cah.saltos.to_numpy(), color=cores, width=0.6, zorder=3)
        ax.set_xticks(ks)
        est.moldura_barras(ax, idioma)
        ax.set_xlabel(tr_em(idioma, "fig.saltos.x"))
        ax.set_ylabel(tr_em(idioma, "fig.saltos.y"))
        fig.tight_layout()
    return FiguraACM(fig, ax, "saltos")
