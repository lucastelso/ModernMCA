"""Interactive map (Plotly HTML, with plotly.js embedded: it works offline).

The figure is built as a dictionary in plotly.js format (`{"data": [...], "layout": {...}}`) and written with the
`plotly.min.js` and the "plotly" theme read from the files of the `plotly` package, without importing its Python code
(heavy and unnecessary here). In the executable, both files go in `modernmca/viz/plotly/`.
"""
from __future__ import annotations

import importlib.util
import json
import math
import uuid
from collections.abc import Mapping
from pathlib import Path

import numpy as np
import pandas as pd

from ..i18n import tr_in
from . import style as sty
from .markers import styles_by_group

_PLOTLY_MARKERS = {"o": "circle", "s": "square", "^": "triangle-up", "v": "triangle-down", "<": "triangle-left",
                      ">": "triangle-right", "D": "diamond", "d": "diamond-tall", "p": "pentagon", "h": "hexagon",
                      "H": "hexagon2", "8": "octagon", "P": "cross", "X": "x", "*": "star"}


def interactive_map(model, axes=(0, 1), *, labels: Mapping[str, str] | None = None,
                    groups: Mapping[str, str] | None = None, preset: str = "dissertation",
                    supplementary: pd.DataFrame | None = None, show_individuals: bool = True,
                    clusters: pd.Series | None = None, cluster_names: Mapping | None = None,
                    language: str = "pt_BR", title: str | None = None,
                    category_styles: Mapping[str, dict] | None = None):
    """Categories (by legend group), individuals and supplementary elements; the hover shows coordinates, contributions
    and cos². `category_styles` ({category: {'marker', 'color'}}) changes the shape and colour of each category, as in
    the figures.

    Returns the figure as a plotly.js dictionary (`data` and `layout`); `save_html` writes the standalone HTML.
    """
    x, y = axes
    n = max(axes) + 1
    labels = labels or {}
    strokes: list[dict] = []
    if show_individuals:
        F = model.row_coordinates(n)
        ctr, cos2 = model.row_contributions(n), model.row_cos2(n)
        groups_ind = clusters.reindex(F.index) if clusters is not None else pd.Series(0, index=F.index)
        for c in sorted(groups_ind.dropna().unique()):
            m = (groups_ind == c).to_numpy()
            name = (cluster_names or {}).get(c, tr_in(language, "fig.cluster", n=c)) if clusters is not None \
                else tr_in(language, "fig.individuals")
            strokes.append(dict(
                type="scatter", x=F.iloc[m, x], y=F.iloc[m, y], mode="markers", name=str(name),
                text=F.index[m].astype(str), marker=dict(size=8, opacity=0.7, line=dict(width=0.5, color="black")),
                customdata=np.c_[ctr.iloc[m, x], ctr.iloc[m, y], cos2.iloc[m, x] + cos2.iloc[m, y]],
                hovertemplate="<b>%{text}</b><br>%{x:.3f}; %{y:.3f}<br>Contr.: %{customdata[0]:.1f}% / "
                              "%{customdata[1]:.1f}%<br>cos²: %{customdata[2]:.2f}<extra></extra>"))
    G = model.column_coordinates(n)
    ctr, cos2 = model.column_contributions(n), model.column_cos2(n)
    var_of = dict(zip(model.categories_, model.category_variable_))
    group_of = {c: (groups or {}).get(v, v) for c, v in var_of.items()}
    order = list(dict.fromkeys(group_of[c] for c in model.categories_))
    styles = styles_by_group(order, preset)
    for g in order:
        cats = [c for c in model.categories_ if group_of[c] == g and c not in model.passive_categories_]
        if not cats:
            continue
        own = category_styles or {}

        def _color(c):
            return (own.get(c) or {}).get("color") or styles[g]["color"]

        def _symbol(c):
            from .markers import marker

            code = (own.get(c) or {}).get("marker") or styles[g]["marker"]
            shape, hollow = marker(code)
            return _PLOTLY_MARKERS.get(shape, "circle") + ("-open" if hollow else "")

        strokes.append(dict(
            type="scatter", x=G.loc[cats].iloc[:, x], y=G.loc[cats].iloc[:, y], mode="markers+text", name=str(g),
            text=[labels.get(c, c) for c in cats], textposition="top center",
            textfont=dict(color=[_color(c) for c in cats]),
            marker=dict(size=13, color=[_color(c) for c in cats], symbol=[_symbol(c) for c in cats]),
            customdata=np.c_[ctr.loc[cats].iloc[:, x], ctr.loc[cats].iloc[:, y],
                             cos2.loc[cats].iloc[:, x] + cos2.loc[cats].iloc[:, y]],
            hovertemplate="<b>%{text}</b><br>%{x:.3f}; %{y:.3f}<br>Contr.: %{customdata[0]:.1f}% / "
                          "%{customdata[1]:.1f}%<br>cos²: %{customdata[2]:.2f}<extra></extra>"))
    if supplementary is not None and len(supplementary):
        names = supplementary["label"] if "label" in supplementary else supplementary.index
        strokes.append(dict(
            type="scatter", x=supplementary[f"Dim {x + 1}"], y=supplementary[f"Dim {y + 1}"], mode="markers+text",
            name=tr_in(language, "fig.supplementary"), text=list(map(str, names)), textposition="bottom center",
            marker=dict(size=12, symbol="diamond-open", color="black", line=dict(width=2)),
            hovertemplate="<b>%{text}</b><br>%{x:.3f}; %{y:.3f}<extra></extra>"))
    layout = dict(
        template=json.loads(_plotly_file("templates/plotly.json").read_text(encoding="utf-8")),
        plot_bgcolor="white", width=1100, height=900, legend=dict(itemsizing="constant"),
        separators=",." if sty.decimal(1.5, 1, language) == "1,5" else ".,",
        xaxis=dict(title=dict(text=sty.axis_label(model, x, language)), zeroline=True, zerolinecolor="#999",
                   gridcolor="#eee"),
        yaxis=dict(title=dict(text=sty.axis_label(model, y, language)), zeroline=True, zerolinecolor="#999",
                   gridcolor="#eee", scaleanchor="x", scaleratio=1))
    if title:
        layout["title"] = dict(text=title)
    return {"data": [_simple(t) for t in strokes], "layout": layout}


def _plotly_file(relative: str) -> Path:
    """A file of the plotly package (plotly.js or a theme), without importing plotly."""
    embedded = Path(__file__).with_name("plotly") / Path(relative).name  # executable (PyInstaller)
    if embedded.exists():
        return embedded
    spec = importlib.util.find_spec("plotly")
    if spec is None or not spec.submodule_search_locations:
        raise ModuleNotFoundError("plotly")
    return Path(next(iter(spec.submodule_search_locations))) / "package_data" / relative


def _simple(value):
    """Converts numpy arrays, series and numbers to JSON types (NaN and infinities become null)."""
    if isinstance(value, dict):
        return {k: _simple(v) for k, v in value.items()}
    if isinstance(value, (pd.Series, pd.Index)):
        value = value.to_numpy()
    if isinstance(value, np.ndarray):
        return [_simple(v) for v in value.tolist()]
    if isinstance(value, (list, tuple)):
        return [_simple(v) for v in value]
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def save_html(fig: dict, path) -> Path:
    """Standalone HTML: plotly.js goes inside the file, which opens in any browser offline."""
    path = Path(path)
    div = str(uuid.uuid4())
    data = json.dumps(_simple(fig["data"]), ensure_ascii=False, allow_nan=False).replace("</", "<\\/")
    layout = json.dumps(_simple(fig["layout"]), ensure_ascii=False, allow_nan=False).replace("</", "<\\/")
    plotly_js = _plotly_file("plotly.min.js").read_text(encoding="utf-8")
    width, height = fig["layout"].get("width", 1100), fig["layout"].get("height", 900)
    path.write_text(
        "<!DOCTYPE html>\n<html>\n<head><meta charset=\"utf-8\" /></head>\n<body>\n"
        "<script type=\"text/javascript\">window.PlotlyConfig = {MathJaxConfig: 'local'};</script>\n"
        f"<script type=\"text/javascript\">{plotly_js}</script>\n"
        f"<div id=\"{div}\" class=\"plotly-graph-div\" style=\"height:{height}px; width:{width}px;\"></div>\n"
        f"<script type=\"text/javascript\">Plotly.newPlot(\"{div}\", {data}, {layout}, {{\"responsive\": true}});"
        "</script>\n</body>\n</html>\n", encoding="utf-8")
    return path
