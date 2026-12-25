"""Cloud of categories (with the individuals in the background and the supplementary elements, if requested).

Default label criterion: an above-average contribution (100/K) on at least one axis of the plane. Categories below
the criterion are faded (α 0.25) or hidden; each category can be forced to show or hide its label. The legend uses
its own markers (`Line2D`), always opaque: it does not inherit the transparency of a faded category.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

from ..i18n import tr_in
from . import style as sty
from .labels import PARAMS_CATEGORIES, Label, place
from .markers import marker, styles_by_group

CRITERIA = ("contrib_axes", "contrib_plane", "cos2", "vtest", "top_n", "all", "none")


@dataclass
class MCAFigure:
    """A finished figure, with its labels (to drag them in the GUI and store the offsets)."""

    fig: object
    ax: object
    kind: str
    labels: dict[str, Label] = field(default_factory=dict)
    #: (point collection, ids of the individuals) of the figures of individuals, for the right click on a point
    points: list = field(default_factory=list)
    #: style of the arrows of labels moved by hand (the same as `labels.place`)
    arrows: dict | None = None
    #: the automatic label adjustment was left for later (the figure came out with the labels at their starting places)
    pending: bool = False
    #: name shown in the tooltip of each point (by the id of the category or individual) and the axes of the plane
    names: dict = field(default_factory=dict)
    axes: tuple = (0, 1)


def highlighted_categories(model, axes=(0, 1), criterion: str = "contrib_axes", value=None) -> set[str]:
    """Active categories that meet the label criterion in the plane `axes`."""
    x, y = axes
    n = max(x, y) + 1
    actives = model.categories_[model.active_mask_]
    mean = 100 / len(actives)
    ctr = model.column_contributions(n).loc[actives]
    cx, cy = ctr.iloc[:, x], ctr.iloc[:, y]
    lam = model.eigenvalues_raw_
    plane = (cx * lam[x] + cy * lam[y]) / (lam[x] + lam[y])
    if criterion == "contrib_axes":
        sel = (cx > (value or mean)) | (cy > (value or mean))
    elif criterion == "contrib_plane":
        sel = plane > (value or mean)
    elif criterion == "cos2":
        cos2 = model.column_cos2(n).loc[actives]
        sel = (cos2.iloc[:, x] + cos2.iloc[:, y]) >= (0.3 if value is None else value)
    elif criterion == "vtest":
        vt = model.column_test_values(n).loc[actives]
        lim = 2 if value is None else value
        sel = (vt.iloc[:, x].abs() >= lim) | (vt.iloc[:, y].abs() >= lim)
    elif criterion == "top_n":
        sel = plane.index.isin(plane.nlargest(int(value or 10)).index)
    elif criterion == "all":
        sel = np.ones(len(actives), dtype=bool)
    elif criterion == "none":
        sel = np.zeros(len(actives), dtype=bool)
    else:
        raise ValueError(f"criterion: {criterion!r} (valid: {CRITERIA})")
    return set(np.asarray(actives)[np.asarray(sel, dtype=bool)])


def _scatter(ax, x, y, mk: str, color: str, size: float, alpha: float, zorder: float, border="white"):
    shape, hollow = marker(mk)
    if hollow:
        return ax.scatter(x, y, marker=shape, s=size, facecolors="none", edgecolors=color, linewidth=1.8,
                          alpha=alpha, zorder=zorder)
    return ax.scatter(x, y, marker=shape, s=size, color=color, edgecolors=border, linewidth=1.5, alpha=alpha,
                      zorder=zorder)


def _proxy(mk: str, color: str, size: float, label: str) -> Line2D:
    shape, hollow = marker(mk)
    return Line2D([], [], linestyle="", marker=shape, markersize=np.sqrt(size), label=label,
                  markerfacecolor="none" if hollow else color, markeredgecolor=color if hollow else "white",
                  markeredgewidth=1.8 if hollow else 1.5)


def cloud_categories(model, axes=(0, 1), *, labels: Mapping[str, str] | None = None,
                     groups: Mapping[str, str] | None = None, preset: str = "dissertation",
                     group_styles: Mapping[str, dict] | None = None, category_styles: Mapping[str, dict] | None = None,
                     criterion: str = "contrib_axes", criterion_value=None, below: str = "fade",
                     force: Mapping[str, str] | None = None, supplementary: pd.DataFrame | None = None,
                     supplementary_label: str | None = None, show_individuals: bool = False,
                     individual_labels: bool = True, show_passive: bool = False, title: str | None = None,
                     legend_title: str | None = None, figsize=(14, 12), language: str = "pt_BR",
                     font: str = "DejaVu Serif", font_size: float = 12, offsets: dict | None = None,
                     adjust: bool | str = True, trajectories: Mapping[str, list] | None = None,
                     bootstrap_ellipses: Mapping[str, np.ndarray] | None = None) -> MCAFigure:
    """Map of the categories in the plane `axes`.

    `groups`: {variable: legend group} (default: the variable itself); the default styles are assigned to the groups
    in alphabetical order (`preset` 'dissertation' or 'gray') and can be changed by group (`group_styles`) or by
    category (`category_styles`: {'marker', 'color', 'size'}). `below`: 'fade' or 'hide' the categories below the
    criterion. `force`: {category: 'show' | 'hide'} for the label. `supplementary`: DataFrame with the columns
    'Dim k' (scale of the categories) and, optionally, 'label'. `trajectories`: {variable: values in order} joins
    the categories of each variable in that order (useful for ordinal variables). `bootstrap_ellipses`: {category:
    replicas (n × 2)} draws the confidence ellipse (95%) of the labelled categories.
    """
    labels, force = dict(labels or {}), dict(force or {})
    x, y = axes
    n = max(x, y) + 1
    coords = model.column_coordinates(n)
    highlighted = highlighted_categories(model, axes, criterion, criterion_value)
    var_of = dict(zip(model.categories_, model.category_variable_))
    group_of = {c: (groups or {}).get(v, v) for c, v in var_of.items()}
    group_order = list(dict.fromkeys(group_of[c] for c in model.categories_))
    styles = styles_by_group(group_order, preset)
    for g, e in (group_styles or {}).items():
        if g in styles:
            e = {k: v for k, v in e.items() if v is not None}
            styles[g] = {**styles[g], **({"text": e["color"]} if "color" in e else {}), **e}

    pt = sty.sizes(font_size)
    with sty.context(font, font_size):
        fig, ax = sty.new_figure(figsize)
        ax.set_aspect("equal")
        sty.clear_axes(ax, language)
        label_list, gx, gy = [], [], []
        points, names = [], {}

        if show_individuals:
            F = model.row_coordinates(n)
            rx, ry = F.iloc[:, x].to_numpy(), F.iloc[:, y].to_numpy()
            col = ax.scatter(rx, ry, alpha=0.6, s=30, c="#C0C0C0", marker=".", zorder=2)
            points.append((col, [f"ind:{i}" for i in F.index]))
            names.update({f"ind:{i}": str(i) for i in F.index})
            gx += list(rx)
            gy += list(ry)
            if individual_labels and len(F) <= 200:
                for name, _x, _y in zip(F.index, rx, ry):
                    t = ax.text(_x, _y, str(name), fontsize=pt(8), color="#888888", fontstyle="italic", zorder=3)
                    label_list.append(Label(f"ind:{name}", _x, _y, t))

        used = []
        for cat in model.categories_:
            active = cat not in model.passive_categories_
            if not active and not show_passive:
                continue
            g = group_of[cat]
            own = {k: v for k, v in (category_styles or {}).get(cat, {}).items() if v is not None}
            e = {**styles[g], **({"text": own["color"]} if own.get("color") else {}), **own}
            _x, _y = coords.loc[cat].iloc[x], coords.loc[cat].iloc[y]
            relevant = (cat in highlighted or force.get(cat) == "show") and active
            if not relevant and below == "hide":
                continue
            faded = not relevant
            col = _scatter(ax, [_x], [_y], e["marker"], e["color"], e["size"], 0.25 if faded else 1.0,
                           4 if faded else 5.5)
            points.append((col, [cat]))
            names[cat] = labels.get(cat, cat)
            gx.append(_x)
            gy.append(_y)
            if g not in used:
                used.append(g)
            if faded or force.get(cat) == "hide":
                continue
            t = ax.text(_x, _y, labels.get(cat, cat), fontsize=pt(10), color=e["text"], fontweight="bold", zorder=5,
                        bbox=dict(facecolor="white", alpha=0.8, edgecolor="none", pad=1.5))
            label_list.append(Label(cat, _x, _y, t))

        for var, order in (trajectories or {}).items():
            cats = [f"{var}_{v}" for v in order if f"{var}_{v}" in coords.index]
            if len(cats) < 2:
                continue
            g = group_of.get(cats[0], var)
            ax.plot(coords.loc[cats].iloc[:, x], coords.loc[cats].iloc[:, y], color=styles[g]["color"], linewidth=1.3,
                    alpha=0.85, zorder=3.5)
        if bootstrap_ellipses:
            from ..core.ellipses import replica_ellipse

            for r in label_list:
                replicas = bootstrap_ellipses.get(r.id)
                if replicas is None:
                    continue
                replicas = np.asarray(replicas)[:, [0, 1]] if replicas.shape[1] >= 2 else replicas
                e = replica_ellipse(replicas[~np.isnan(replicas).any(axis=1)])
                if e is not None:
                    cont = e.contour()
                    color = r.text.get_color()
                    ax.fill(cont[:, 0], cont[:, 1], color=color, alpha=0.08, linewidth=0, zorder=2)
                    ax.plot(cont[:, 0], cont[:, 1], color=color, linewidth=0.9, alpha=0.7, zorder=2)
        sup_label = supplementary_label or tr_in(language, "fig.supplementary")
        has_sup = supplementary is not None and len(supplementary) > 0
        if has_sup:
            sx = supplementary[f"Dim {x + 1}"].to_numpy(dtype=float)
            sy = supplementary[f"Dim {y + 1}"].to_numpy(dtype=float)
            col = ax.scatter(sx, sy, marker="D", s=170, facecolors="white", edgecolors="black", linewidth=1.8, zorder=6)
            names_sup = supplementary["label"] if "label" in supplementary else supplementary.index
            points.append((col, [f"sup:{k}" for k in supplementary.index]))
            names.update({f"sup:{k}": str(n) for k, n in zip(supplementary.index, names_sup)})
            for key, name, _x, _y in zip(supplementary.index, names_sup, sx, sy):
                if force.get(f"sup:{key}") == "hide":
                    continue
                t = ax.text(_x, _y, str(name), fontsize=pt(10), color="black", fontstyle="italic", zorder=7,
                            bbox=dict(facecolor="white", alpha=0.85, edgecolor="black", linewidth=0.5, pad=1.5))
                label_list.append(Label(f"sup:{key}", _x, _y, t))
            gx += list(sx)
            gy += list(sy)

        if gx:
            mx, my = (max(gx) - min(gx)) * 0.15, (max(gy) - min(gy)) * 0.15
            ax.set_xlim(min(gx) - mx, max(gx) + mx)
            ax.set_ylim(min(gy) - my, max(gy) + my)
        artists = place(ax, label_list, gx, gy, offsets, PARAMS_CATEGORIES, adjust)

        ax.set_xlabel(sty.axis_label(model, x, language), fontsize=pt(12), fontweight="bold")
        ax.set_ylabel(sty.axis_label(model, y, language), fontsize=pt(12), fontweight="bold")
        if title:
            ax.set_title(title, fontsize=pt(16), fontweight="bold", pad=20)
        proxies = [_proxy(styles[g]["marker"], styles[g]["color"], styles[g]["size"], g) for g in used]
        if has_sup:
            proxies.append(Line2D([], [], linestyle="", marker="D", markersize=np.sqrt(170), markerfacecolor="white",
                                  markeredgecolor="black", markeredgewidth=1.8, label=sup_label))
        ax.legend(handles=proxies, title=legend_title or tr_in(language, "fig.legend.variables"),
                  loc="center left", bbox_to_anchor=(1.02, 0.5), frameon=True, fontsize=pt(10))
        fig.tight_layout()
    return MCAFigure(fig, ax, "categories", artists, arrows=PARAMS_CATEGORIES["arrowprops"],
                     pending=getattr(ax, "_pending_labels", False), points=points, names=names, axes=(x, y))
