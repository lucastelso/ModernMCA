"""Individuals by category of a variable (subclouds), with concentration or confidence ellipses, or coloured by a
numeric variable.

It is the structured reading of the cloud of individuals (Le Roux; Rouanet, 2010): a variable (active,
supplementary or not used in the analysis) splits the cloud into subclouds; the mean point of each one sums up its
position, and the concentration ellipse, its spread. Well separated subclouds show that the variable is associated
with the plane.
"""
from __future__ import annotations

from collections.abc import Mapping

import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

from ..core.ellipses import concentration_ellipse, confidence_ellipse
from ..i18n import tr_in
from . import style as sty
from .categories import MCAFigure
from .labels import PARAMS_CATEGORIES, Label, place
from .markers import PRESETS

ELLIPSES = ("concentration", "confidence", "both", "none")


def cloud_by_variable(model, values: pd.Series, axes=(0, 1), *, variable_name: str | None = None,
                       labels: Mapping[str, str] | None = None, ellipses: str = "concentration",
                       preset: str = "dissertation", figsize=(13, 11), language: str = "pt_BR",
                       font: str = "DejaVu Serif", font_size: float = 12, offsets: dict | None = None,
                       adjust: bool | str = True, title: str | None = None) -> MCAFigure:
    """Cloud of individuals in the plane `axes`, by category of `values` (a Series indexed by the individuals).

    Categorical: each category with its colour, its labelled mean point and the ellipse (`ellipses`: 'concentration'
    (κ = 2), 'confidence' (95% for the mean point), 'both' or 'none'). Numeric (every value a number, with more than
    10 distinct values): the points coloured by the colour scale, no ellipses."""
    x, y = axes
    coords = model.row_coordinates(max(axes) + 1)
    px, py = coords.iloc[:, x], coords.iloc[:, y]
    values = values.reindex(coords.index)
    labels = dict(labels or {})
    numbers = pd.to_numeric(values.astype(str).str.replace(",", ".", regex=False), errors="coerce")
    numeric = values.notna().any() and numbers[values.notna()].notna().all() and numbers.nunique() > 10
    var = variable_name or str(values.name or "")
    look = PRESETS.get(preset, PRESETS["dissertation"])
    colors = look["colors"]

    pt = sty.sizes(font_size)
    with sty.context(font, font_size):
        fig, ax = sty.new_figure(figsize)
        ax.set_aspect("equal")
        sty.clear_axes(ax, language)
        entries, ox, oy, points, names = [], list(px), list(py), [], {}
        if numeric:
            ok = numbers.notna().to_numpy()
            pts = ax.scatter(px[ok], py[ok], c=numbers[ok], cmap="viridis" if preset != "gray" else "Greys",
                             s=60, edgecolors="black", linewidth=0.4, zorder=3)
            ax.scatter(px[~ok], py[~ok], s=30, color="#D0D0D0", zorder=2)
            bar = fig.colorbar(pts, ax=ax, fraction=0.04, pad=0.02)
            bar.set_label(var)
            bar.ax.yaxis.set_major_formatter(sty.formatter(language))
            points.append((pts, list(coords.index[ok])))
        else:
            categories = sorted(values.dropna().astype(str).unique(), key=str)
            proxies = []
            for i, cat in enumerate(categories):
                m = (values.astype(str) == cat).to_numpy() & values.notna().to_numpy()
                color = colors[i % len(colors)]
                pts = ax.scatter(px[m], py[m], s=45, color=color, alpha=0.55, edgecolors="white", linewidth=0.5,
                                 zorder=3)
                points.append((pts, list(coords.index[m])))
                xy = np.c_[px[m], py[m]]
                for kind, function, line_style in (("concentration", concentration_ellipse, "-"),
                                                   ("confidence", confidence_ellipse, "--")):
                    if ellipses in (kind, "both"):
                        e = function(xy)
                        if e is not None:
                            cont = e.contour()
                            ax.plot(cont[:, 0], cont[:, 1], color=color, linewidth=1.6, linestyle=line_style,
                                    zorder=4)
                mx, my = xy.mean(axis=0) if len(xy) else (np.nan, np.nan)
                ax.scatter([mx], [my], s=170, marker="s", color=color, edgecolors="black", linewidth=1.2, zorder=6)
                key = f"{var}_{cat}"
                text = labels.get(key, cat)
                names[f"cat:{cat}"] = text
                t = ax.text(mx, my, text, fontsize=pt(11), fontweight="bold", color=look.get("text", color), zorder=7,
                            bbox=dict(facecolor="white", alpha=0.8, edgecolor="none", pad=1.5))
                entries.append(Label(f"cat:{cat}", mx, my, t))
                ox.append(mx)
                oy.append(my)
                proxies.append(Line2D([], [], linestyle="", marker="s", markersize=10, markerfacecolor=color,
                                      markeredgecolor="black", label=f"{text} (n = {int(m.sum())})"))
            if ellipses in ("concentration", "both"):
                proxies.append(Line2D([], [], color="#555555", linestyle="-",
                                      label=tr_in(language, "fig.subclouds.concentration")))
            if ellipses in ("confidence", "both"):
                proxies.append(Line2D([], [], color="#555555", linestyle="--",
                                      label=tr_in(language, "fig.subclouds.confidence")))
            ax.legend(handles=proxies, title=var, loc="center left", bbox_to_anchor=(1.02, 0.5), frameon=False,
                      fontsize=pt(10))
        artists = place(ax, entries, ox, oy, offsets, PARAMS_CATEGORIES, adjust)
        ax.set_xlabel(sty.axis_label(model, x, language), fontsize=pt(12))
        ax.set_ylabel(sty.axis_label(model, y, language), fontsize=pt(12))
        if title:
            ax.set_title(title, fontsize=pt(16), fontweight="bold", pad=20)
        fig.tight_layout()
    names.update({i: str(i) for i in coords.index})
    return MCAFigure(fig, ax, "subclouds", artists, points=points, arrows=PARAMS_CATEGORIES["arrowprops"],
                     pending=getattr(ax, "_pending_labels", False), names=names, axes=(x, y))
