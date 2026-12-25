"""Eigenvalue plot (inertia diagram), with the threshold of the modified rates."""
from __future__ import annotations

import numpy as np

from ..i18n import tr_in
from . import style as sty
from .categories import MCAFigure


def eigenvalue_plot(model, max_axes: int = 15, language: str = "pt_BR", font: str = "DejaVu Serif",
                        font_size: float = 12, figsize=(9, 5)) -> MCAFigure:
    """Bars of the raw eigenvalues; a dashed line at the threshold (1/Q, or the mean in the specific MCA); above each bar,
    the inertia rate of the correction in use."""
    n = min(max_axes, model.n_dims_)
    lam = model.eigenvalues_raw_[:n]
    rates = 100 * model.explained_variance_ratio_[:n]
    axes = np.arange(1, n + 1)
    pt = sty.sizes(font_size)
    with sty.context(font, font_size):
        fig, ax = sty.new_figure(figsize)
        ax.bar(axes, lam, color="#5A5959", width=0.65, zorder=3)
        for e, v, t in zip(axes, lam, rates):
            if t > 0:
                ax.text(e, v, sty.decimal(t, 1, language) + "%", ha="center", va="bottom", fontsize=pt(9))
        ax.axhline(model.threshold_, color="black", linestyle="--", linewidth=1.1)
        ax.text(n + 0.4, model.threshold_,
                tr_in(language, "fig.eigenvalues.threshold", value=sty.decimal(model.threshold_, 3, language)),
                va="bottom", ha="right", fontsize=pt(9))
        ax.set_xticks(axes)
        sty.bar_frame(ax, language)
        ax.set_xlabel(tr_in(language, "fig.eigenvalues.x"))
        ax.set_ylabel(tr_in(language, "fig.eigenvalues.y"))
        fig.tight_layout()
    return MCAFigure(fig, ax, "eigenvalues")
