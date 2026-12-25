"""Heat map of Cramér's V between pairs of variables, in shades of grey."""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..core.stattests import v_matrix
from ..i18n import tr_in
from . import style as sty
from .categories import MCAFigure


def association_map(table: pd.DataFrame, names: dict | None = None, alpha: float = 0.05, language: str = "pt_BR",
                     font: str = "DejaVu Serif", font_size: float = 11, figsize=None) -> MCAFigure:
    """`table`: output of `stattests.association_matrix`. The value of V in each cell and '*' when the permutation
    p-value is below `alpha`."""
    V = v_matrix(table)
    P = v_matrix(table, "p_permutation")
    labels = [(names or {}).get(v, v) for v in V.index]
    # only the lower triangle, without the diagonal (V = 1): rows 2..k and columns 1..k-1
    V, P = V.iloc[1:, :-1], P.iloc[1:, :-1]
    rows, columns = labels[1:], labels[:-1]
    k = len(V)
    figsize = figsize or (max(6, 0.75 * k + 3), max(5, 0.7 * k + 2))
    pt = sty.sizes(font_size)
    with sty.context(font, font_size):
        fig, ax = sty.new_figure(figsize)
        mask = np.triu(np.ones((k, k), dtype=bool), 1)
        data = np.ma.array(V.to_numpy(dtype=float), mask=mask | np.isnan(V.to_numpy(dtype=float)))
        im = ax.imshow(data, cmap="Greys", vmin=0, vmax=1)
        for i in range(k):
            for j in range(i + 1):
                v = V.iat[i, j]
                if np.isnan(v):
                    continue
                mark = "*" if P.iat[i, j] < alpha else ""
                ax.text(j, i, sty.decimal(v, 2, language) + mark, ha="center", va="center", fontsize=pt(9),
                        color="white" if v > 0.55 else "black")
        ax.set_xticks(range(k))
        ax.set_yticks(range(k))
        ax.set_xticklabels(columns, rotation=45, ha="right")
        ax.set_yticklabels(rows)
        for side in ax.spines.values():
            side.set_visible(False)
        bar = fig.colorbar(im, ax=ax, fraction=0.04, pad=0.02)
        bar.set_label(tr_in(language, "fig.associations.v"))
        bar.ax.yaxis.set_major_formatter(sty.formatter(language))
        ax.set_title(tr_in(language, "fig.associations.note", alpha=sty.decimal(alpha, 2, language)),
                     fontsize=pt(9), loc="left")
        fig.tight_layout()
    return MCAFigure(fig, ax, "associations")
