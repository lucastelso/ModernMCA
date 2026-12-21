"""Mapa interativo (HTML do Plotly, com o plotly.js embutido: funciona sem internet)."""
from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

import numpy as np
import pandas as pd

from ..i18n import tr_em
from . import estilo as est
from .marcadores import estilos_por_grupo

_PLOTLY_MARCADORES = {"o": "circle", "s": "square", "^": "triangle-up", "v": "triangle-down", "<": "triangle-left",
                      ">": "triangle-right", "D": "diamond", "d": "diamond-tall", "p": "pentagon", "h": "hexagon",
                      "H": "hexagon2", "8": "octagon", "P": "cross", "X": "x", "*": "star"}


def mapa_interativo(modelo, eixos=(0, 1), *, rotulos: Mapping[str, str] | None = None,
                    grupos: Mapping[str, str] | None = None, preset: str = "dissertacao",
                    suplementares: pd.DataFrame | None = None, mostrar_individuos: bool = True,
                    classes: pd.Series | None = None, nomes_classes: Mapping | None = None,
                    idioma: str = "pt_BR", titulo: str | None = None):
    """Categorias (por grupo de legenda), indivíduos e suplementares; o hover traz coordenadas, contribuições e cos²."""
    import plotly.graph_objects as go

    x, y = eixos
    n = max(eixos) + 1
    rotulos = rotulos or {}
    fig = go.Figure()
    if mostrar_individuos:
        F = modelo.row_coordinates(n)
        ctr, cos2 = modelo.row_contributions(n), modelo.row_cos2(n)
        grupos_ind = classes.reindex(F.index) if classes is not None else pd.Series(0, index=F.index)
        for c in sorted(grupos_ind.dropna().unique()):
            m = (grupos_ind == c).to_numpy()
            nome = (nomes_classes or {}).get(c, tr_em(idioma, "fig.classe", n=c)) if classes is not None \
                else tr_em(idioma, "fig.individuos")
            fig.add_trace(go.Scatter(
                x=F.iloc[m, x], y=F.iloc[m, y], mode="markers", name=str(nome), text=F.index[m].astype(str),
                marker=dict(size=8, opacity=0.7, line=dict(width=0.5, color="black")),
                customdata=np.c_[ctr.iloc[m, x], ctr.iloc[m, y], cos2.iloc[m, x] + cos2.iloc[m, y]],
                hovertemplate="<b>%{text}</b><br>%{x:.3f}; %{y:.3f}<br>Contr.: %{customdata[0]:.1f}% / "
                              "%{customdata[1]:.1f}%<br>cos²: %{customdata[2]:.2f}<extra></extra>"))
    G = modelo.column_coordinates(n)
    ctr, cos2 = modelo.column_contributions(n), modelo.column_cos2(n)
    var_de = dict(zip(modelo.categories_, modelo.category_variable_))
    grupo_de = {c: (grupos or {}).get(v, v) for c, v in var_de.items()}
    ordem = list(dict.fromkeys(grupo_de[c] for c in modelo.categories_))
    estilos = estilos_por_grupo(ordem, preset)
    for g in ordem:
        cats = [c for c in modelo.categories_ if grupo_de[c] == g and c not in modelo.passive_categories_]
        if not cats:
            continue
        fig.add_trace(go.Scatter(
            x=G.loc[cats].iloc[:, x], y=G.loc[cats].iloc[:, y], mode="markers+text", name=str(g),
            text=[rotulos.get(c, c) for c in cats], textposition="top center",
            marker=dict(size=13, color=estilos[g]["cor"], symbol=_PLOTLY_MARCADORES.get(estilos[g]["marcador"])),
            customdata=np.c_[ctr.loc[cats].iloc[:, x], ctr.loc[cats].iloc[:, y],
                             cos2.loc[cats].iloc[:, x] + cos2.loc[cats].iloc[:, y]],
            hovertemplate="<b>%{text}</b><br>%{x:.3f}; %{y:.3f}<br>Contr.: %{customdata[0]:.1f}% / "
                          "%{customdata[1]:.1f}%<br>cos²: %{customdata[2]:.2f}<extra></extra>"))
    if suplementares is not None and len(suplementares):
        nomes = suplementares["rotulo"] if "rotulo" in suplementares else suplementares.index
        fig.add_trace(go.Scatter(
            x=suplementares[f"Dim {x + 1}"], y=suplementares[f"Dim {y + 1}"], mode="markers+text",
            name=tr_em(idioma, "fig.suplementares"), text=list(map(str, nomes)), textposition="bottom center",
            marker=dict(size=12, symbol="diamond-open", color="black", line=dict(width=2)),
            hovertemplate="<b>%{text}</b><br>%{x:.3f}; %{y:.3f}<extra></extra>"))
    fig.update_layout(
        title=titulo, plot_bgcolor="white", width=1100, height=900, legend=dict(itemsizing="constant"),
        separators=",." if est.decimal(1.5, 1, idioma) == "1,5" else ".,",
        xaxis=dict(title=est.rotulo_eixo(modelo, x, idioma), zeroline=True, zerolinecolor="#999", gridcolor="#eee"),
        yaxis=dict(title=est.rotulo_eixo(modelo, y, idioma), zeroline=True, zerolinecolor="#999", gridcolor="#eee",
                   scaleanchor="x", scaleratio=1))
    return fig


def salvar_html(fig, caminho) -> Path:
    caminho = Path(caminho)
    fig.write_html(caminho, include_plotlyjs=True, full_html=True)
    return caminho
