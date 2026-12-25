"""Cloud of individuals, with the clustering clusters (distinct markers and greys), contours and focus on a cluster.

Individuals at the same point get a single label ("A / B"). With more than 200 individuals the labels are off by
default; `labels` also accepts the set of individuals to label (the choice of the mode is in
`Analysis._individual_labels`). The focus figures use the same scale (`common_limits`), so that they can be compared.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping

import numpy as np
import pandas as pd

from ..i18n import tr_in
from . import style as sty
from .categories import MCAFigure
from .contours import cluster_contour, default_padding
from .labels import PARAMS_INDIVIDUALS, Label, place
from .markers import CLUSTERS

LABEL_LIMIT = 200


def common_limits(coords: pd.DataFrame, axes=(0, 1), margins=(0.15, 0.3, 0.15, 0.15)):
    """((xmin, xmax), (ymin, ymax)) of the cloud of individuals, with margins (left, right, bottom, top) in data units;
    the larger right margin leaves room for the labels."""
    x, y = coords.iloc[:, axes[0]], coords.iloc[:, axes[1]]
    e, d, b, c = margins
    return (x.min() - e, x.max() + d), (y.min() - b, y.max() + c)


def cluster_name(c, names: Mapping | None, language: str) -> str:
    if names and c in names:
        return str(names[c])
    if names and str(c) in names:
        return str(names[str(c)])
    return tr_in(language, "fig.cluster", n=c)


def cloud_individuals(model, axes=(0, 1), *, clusters: pd.Series | None = None, cluster_names: Mapping | None = None,
                     contours: bool = False, highlight=None, limits=None, padding: float | None = None,
                     supplementary: pd.DataFrame | None = None, supplementary_label: str | None = None,
                     labels="auto", texts: Mapping | None = None, label_size: float = 10,
                     label_other: bool = True, new: pd.DataFrame | None = None, new_label: str | None = None,
                     figsize=(13, 11), language: str = "pt_BR", font: str = "DejaVu Serif",
                     font_size: float = 12, offsets: dict | None = None, adjust: bool = True,
                     title: str | None = None) -> MCAFigure:
    """Cloud of individuals in the plane `axes`.

    `clusters`: cluster of each individual (its own marker and grey); `contours`: smoothed outline around each
    cluster; `highlight`: one cluster drawn with outline and labels, the others faded; `limits`: ((xmin, xmax),
    (ymin, ymax)); `supplementary`: DataFrame with the MEAN POINTS ('Mean point k', on the scale of the individuals)
    and, optionally, 'label'. `labels`: True, False, 'auto' (off above 200 individuals) or the individuals to label;
    `texts`: label text of each individual (default: the identifier); `label_other`: in the focus figures, also label
    (faded) the individuals of the other clusters.
    """
    x, y = axes
    coords = model.row_coordinates(max(axes) + 1)
    px, py = coords.iloc[:, x], coords.iloc[:, y]
    if clusters is None:
        clusters = pd.Series(1, index=coords.index)
        cluster_names = {1: tr_in(language, "fig.individuals")}
    clusters = clusters.reindex(coords.index)
    if isinstance(labels, str):
        labels = len(coords) <= LABEL_LIMIT
    if labels is True:
        labeled = set(coords.index)
    elif labels is False or labels is None:
        labeled = set()
    else:
        labeled = set(labels) if isinstance(labels, Iterable) else set()
    texts = texts or {}
    padding = default_padding(px, py) if padding is None else padding
    faded = "#D0D0D0"

    pt = sty.sizes(font_size)
    with sty.context(font, font_size):
        fig, ax = sty.new_figure(figsize)
        ax.set_aspect("equal")
        sty.clear_axes(ax, language)
        for i, c in enumerate(sorted(clusters.dropna().unique())):
            m = (clusters == c).to_numpy()
            erased = highlight is not None and c != highlight
            gray = CLUSTERS["grays"][i % 6]
            color = faded if erased else gray
            if i // 6 % 2:  # from the seventh cluster on, the same shapes and greys, hollow
                look = {"facecolors": "none", "edgecolors": color, "linewidth": 1.8}
            else:
                look = {"color": color, "edgecolors": "#9A9A9A" if erased else "black", "linewidth": 0.8}
            pts = ax.scatter(px[m], py[m], marker=CLUSTERS["markers"][i % 6], s=110, zorder=3,
                             label=cluster_name(c, cluster_names, language), **look)
            pts._individual_ids = list(coords.index[m])  # for the right click on a point, in the GUI
            if (contours and highlight is None) or c == highlight:
                cont = cluster_contour(np.c_[px[m], py[m]], padding)
                ax.fill(cont[:, 0], cont[:, 1], color="#BDBDBD" if c == highlight else gray,
                        alpha=0.18 if c == highlight else 0.07, zorder=2, linewidth=0)
                ax.plot(cont[:, 0], cont[:, 1], color="black",
                        linestyle="-" if c == highlight else CLUSTERS["strokes"][i % 6],
                        linewidth=1.6 if c == highlight else 1.1, zorder=2)

        entries = []
        points = []
        for collection in ax.collections:
            if getattr(collection, "_individual_ids", None) is not None:
                points.append((collection, collection._individual_ids))
        point_names = {i: str(texts.get(i, i)) for i in coords.index}
        if labeled:
            groups: dict[tuple, list] = {}
            for name, _x, _y in zip(coords.index, px, py):
                if name not in labeled:
                    continue
                if not label_other and highlight is not None and clusters.get(name) != highlight:
                    continue
                groups.setdefault((round(_x, 6), round(_y, 6)), []).append(name)
            for (_x, _y), names in groups.items():
                erased = highlight is not None and clusters.get(names[0]) != highlight
                text = " / ".join(str(texts.get(n, n)) for n in names)
                t = ax.text(_x, _y, text, fontsize=label_size - 1 if erased else label_size, zorder=4,
                            color="#A0A0A0" if erased else "black")
                entries.append(Label(str(names[0]), _x, _y, t))

        ox, oy = list(px), list(py)
        if supplementary is not None and len(supplementary):
            sx = supplementary[f"Mean point {x + 1}"].to_numpy(dtype=float)
            sy = supplementary[f"Mean point {y + 1}"].to_numpy(dtype=float)
            col = ax.scatter(sx, sy, marker="D", s=120, facecolors="white", edgecolors="black", linewidth=1.6,
                             zorder=5, label=supplementary_label or tr_in(language, "fig.supplementary"))
            names = supplementary["label"] if "label" in supplementary else supplementary.index
            points.append((col, [f"sup:{k}" for k in supplementary.index]))
            point_names.update({f"sup:{k}": str(n) for k, n in zip(supplementary.index, names)})
            for key, name, _x, _y in zip(supplementary.index, names, sx, sy):
                t = ax.text(_x, _y, str(name), fontsize=pt(10), fontstyle="italic", zorder=6)
                entries.append(Label(f"sup:{key}", _x, _y, t))
            ox, oy = ox + list(sx), oy + list(sy)
        if new is not None and len(new):
            nx = new[f"Dim {x + 1}"].to_numpy(dtype=float)
            ny = new[f"Dim {y + 1}"].to_numpy(dtype=float)
            col = ax.scatter(nx, ny, marker="o", s=110, facecolors="none", edgecolors="black", linewidth=1.4,
                             zorder=5, label=new_label or tr_in(language, "fig.individuals_new"))
            points.append((col, [f"new:{k}" for k in new.index]))
            for key, _x, _y in zip(new.index, nx, ny):
                point_names[f"new:{key}"] = str(key)
                t = ax.text(_x, _y, str(key), fontsize=label_size, fontstyle="italic", zorder=6)
                entries.append(Label(f"new:{key}", _x, _y, t))
            ox, oy = ox + list(nx), oy + list(ny)
        if limits is not None:  # before the label adjustment, which uses the axis limits
            ax.set_xlim(*limits[0])
            ax.set_ylim(*limits[1])
        artists = place(ax, entries, ox, oy, offsets, PARAMS_INDIVIDUALS, adjust)
        ax.set_xlabel(sty.axis_label(model, x, language), fontsize=pt(12))
        ax.set_ylabel(sty.axis_label(model, y, language), fontsize=pt(12))
        if title:
            ax.set_title(title, fontsize=pt(16), fontweight="bold", pad=20)
        if limits is not None:
            ax.set_xlim(*limits[0])
            ax.set_ylim(*limits[1])
        ax.legend(loc="center left", bbox_to_anchor=(1.02, 0.5), frameon=False, fontsize=pt(10))
        fig.tight_layout()
    return MCAFigure(fig, ax, "individuals", artists, points=points, arrows=PARAMS_INDIVIDUALS["arrowprops"],
                     pending=getattr(ax, "_pending_labels", False), names=point_names, axes=(x, y))
