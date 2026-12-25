"""Clustering figures: dendrogram with the cut line and the jumps plot."""
from __future__ import annotations

import numpy as np

from ..i18n import tr_in
from . import style as sty
from .categories import MCAFigure


def cut_height(hac, k: int) -> float:
    """Height between the merge that leaves k clusters and the next one (where the tree is cut into k clusters)."""
    h = hac.heights
    if k <= 1:
        return h[0] * 1.05
    if k > len(h):
        return 0.0
    return (h[k - 2] + h[k - 1]) / 2


def dendrogram(hac, k: int | None = None, names=None, language: str = "pt_BR", font: str = "DejaVu Serif",
                font_size: float = 12, figsize=None, max_leaves: int | None = 60) -> MCAFigure:
    """Ward dendrogram (in grey) with the cut line at k clusters. With more than `max_leaves` individuals, it shows only
    the last merges; `max_leaves` 0 or None shows every leaf, with the name of each individual (`names`, in the order
    of `hac.clusters`; default: the identifier). The width grows with the number of leaves."""
    from scipy.cluster.hierarchy import dendrogram
    k = k or hac.n_clusters
    names = list(map(str, names if names is not None else hac.clusters.index))
    n = len(names)
    truncate = bool(max_leaves) and n > max_leaves
    if figsize is None:
        leaves = max_leaves if truncate else n
        figsize = (min(60.0, max(12.0, 0.2 * leaves)), 7)
    pt = sty.sizes(font_size)
    with sty.context(font, font_size):
        fig, ax = sty.new_figure(figsize)
        kw = dict(truncate_mode="lastp", p=max_leaves) if truncate else dict(labels=names)
        dendrogram(hac.linkage, ax=ax, color_threshold=0, above_threshold_color="#3A3A3A",
                   leaf_rotation=90, leaf_font_size=pt(9), **kw)
        cut = cut_height(hac, k)
        ax.axhline(cut, color="black", linestyle="--", linewidth=1.2)
        ax.text(ax.get_xlim()[1], cut, f"  k = {k}", va="center", ha="left", fontsize=pt(10))
        sty.bar_frame(ax, language)
        ax.set_ylabel(tr_in(language, "fig.dendrogram.height"))
        ax.set_xlabel(tr_in(language, "fig.individuals"))
        fig.tight_layout()
    return MCAFigure(fig, ax, "dendrogram")


def jumps_plot(hac, language: str = "pt_BR", font: str = "DejaVu Serif", font_size: float = 12,
                   figsize=(8, 5)) -> MCAFigure:
    """Jump in merge height for each number of clusters; the largest jump (suggested k) highlighted."""
    with sty.context(font, font_size):
        fig, ax = sty.new_figure(figsize)
        ks = np.asarray(hac.jumps.index)
        colors = ["#2B2B2B" if kk == hac.k_suggested else "#A3A3A3" for kk in ks]
        ax.bar(ks, hac.jumps.to_numpy(), color=colors, width=0.6, zorder=3)
        ax.set_xticks(ks)
        sty.bar_frame(ax, language)
        ax.set_xlabel(tr_in(language, "fig.jumps.x"))
        ax.set_ylabel(tr_in(language, "fig.jumps.y"))
        fig.tight_layout()
    return MCAFigure(fig, ax, "jumps")
