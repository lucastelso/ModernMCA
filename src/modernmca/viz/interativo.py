"""Mapa interativo (HTML do Plotly, com o plotly.js embutido: funciona sem internet).

A figura é montada como um dicionário no formato do plotly.js (`{"data": [...], "layout": {...}}`) e gravada com o
`plotly.min.js` e o tema "plotly" lidos dos arquivos do pacote `plotly`, sem importar o código Python dele (pesado e
desnecessário aqui). No executável, os dois arquivos vão em `modernmca/viz/plotly/`.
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
                    idioma: str = "pt_BR", titulo: str | None = None,
                    estilos_categoria: Mapping[str, dict] | None = None):
    """Categorias (por grupo de legenda), indivíduos e suplementares; o hover traz coordenadas, contribuições e cos².
    `estilos_categoria` ({categoria: {'marcador', 'cor'}}) troca a forma e a cor de cada categoria, como nas figuras.

    Devolve a figura como dicionário do plotly.js (`data` e `layout`); `salvar_html` grava o HTML autônomo.
    """
    x, y = eixos
    n = max(eixos) + 1
    rotulos = rotulos or {}
    tracos: list[dict] = []
    if mostrar_individuos:
        F = modelo.row_coordinates(n)
        ctr, cos2 = modelo.row_contributions(n), modelo.row_cos2(n)
        grupos_ind = classes.reindex(F.index) if classes is not None else pd.Series(0, index=F.index)
        for c in sorted(grupos_ind.dropna().unique()):
            m = (grupos_ind == c).to_numpy()
            nome = (nomes_classes or {}).get(c, tr_em(idioma, "fig.classe", n=c)) if classes is not None \
                else tr_em(idioma, "fig.individuos")
            tracos.append(dict(
                type="scatter", x=F.iloc[m, x], y=F.iloc[m, y], mode="markers", name=str(nome),
                text=F.index[m].astype(str), marker=dict(size=8, opacity=0.7, line=dict(width=0.5, color="black")),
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
        proprios = estilos_categoria or {}

        def _cor(c):
            return (proprios.get(c) or {}).get("cor") or estilos[g]["cor"]

        def _simbolo(c):
            from .marcadores import marcador

            codigo = (proprios.get(c) or {}).get("marcador") or estilos[g]["marcador"]
            forma, vazado = marcador(codigo)
            return _PLOTLY_MARCADORES.get(forma, "circle") + ("-open" if vazado else "")

        tracos.append(dict(
            type="scatter", x=G.loc[cats].iloc[:, x], y=G.loc[cats].iloc[:, y], mode="markers+text", name=str(g),
            text=[rotulos.get(c, c) for c in cats], textposition="top center",
            textfont=dict(color=[_cor(c) for c in cats]),
            marker=dict(size=13, color=[_cor(c) for c in cats], symbol=[_simbolo(c) for c in cats]),
            customdata=np.c_[ctr.loc[cats].iloc[:, x], ctr.loc[cats].iloc[:, y],
                             cos2.loc[cats].iloc[:, x] + cos2.loc[cats].iloc[:, y]],
            hovertemplate="<b>%{text}</b><br>%{x:.3f}; %{y:.3f}<br>Contr.: %{customdata[0]:.1f}% / "
                          "%{customdata[1]:.1f}%<br>cos²: %{customdata[2]:.2f}<extra></extra>"))
    if suplementares is not None and len(suplementares):
        nomes = suplementares["rotulo"] if "rotulo" in suplementares else suplementares.index
        tracos.append(dict(
            type="scatter", x=suplementares[f"Dim {x + 1}"], y=suplementares[f"Dim {y + 1}"], mode="markers+text",
            name=tr_em(idioma, "fig.suplementares"), text=list(map(str, nomes)), textposition="bottom center",
            marker=dict(size=12, symbol="diamond-open", color="black", line=dict(width=2)),
            hovertemplate="<b>%{text}</b><br>%{x:.3f}; %{y:.3f}<extra></extra>"))
    layout = dict(
        template=json.loads(_arquivo_plotly("templates/plotly.json").read_text(encoding="utf-8")),
        plot_bgcolor="white", width=1100, height=900, legend=dict(itemsizing="constant"),
        separators=",." if est.decimal(1.5, 1, idioma) == "1,5" else ".,",
        xaxis=dict(title=dict(text=est.rotulo_eixo(modelo, x, idioma)), zeroline=True, zerolinecolor="#999",
                   gridcolor="#eee"),
        yaxis=dict(title=dict(text=est.rotulo_eixo(modelo, y, idioma)), zeroline=True, zerolinecolor="#999",
                   gridcolor="#eee", scaleanchor="x", scaleratio=1))
    if titulo:
        layout["title"] = dict(text=titulo)
    return {"data": [_simples(t) for t in tracos], "layout": layout}


def _arquivo_plotly(relativo: str) -> Path:
    """Um arquivo do pacote plotly (o plotly.js ou um tema), sem importar o plotly."""
    embutido = Path(__file__).with_name("plotly") / Path(relativo).name  # executável (PyInstaller)
    if embutido.exists():
        return embutido
    spec = importlib.util.find_spec("plotly")
    if spec is None or not spec.submodule_search_locations:
        raise ModuleNotFoundError("plotly")
    return Path(next(iter(spec.submodule_search_locations))) / "package_data" / relativo


def _simples(valor):
    """Converte arrays, séries e números do numpy em tipos do JSON (NaN e infinitos viram null)."""
    if isinstance(valor, dict):
        return {k: _simples(v) for k, v in valor.items()}
    if isinstance(valor, (pd.Series, pd.Index)):
        valor = valor.to_numpy()
    if isinstance(valor, np.ndarray):
        return [_simples(v) for v in valor.tolist()]
    if isinstance(valor, (list, tuple)):
        return [_simples(v) for v in valor]
    if isinstance(valor, np.generic):
        valor = valor.item()
    if isinstance(valor, float) and not math.isfinite(valor):
        return None
    return valor


def salvar_html(fig: dict, caminho) -> Path:
    """HTML autônomo: o plotly.js vai dentro do arquivo, que abre em qualquer navegador sem internet."""
    caminho = Path(caminho)
    div = str(uuid.uuid4())
    dados = json.dumps(_simples(fig["data"]), ensure_ascii=False, allow_nan=False).replace("</", "<\\/")
    layout = json.dumps(_simples(fig["layout"]), ensure_ascii=False, allow_nan=False).replace("</", "<\\/")
    plotly_js = _arquivo_plotly("plotly.min.js").read_text(encoding="utf-8")
    largura, altura = fig["layout"].get("width", 1100), fig["layout"].get("height", 900)
    caminho.write_text(
        "<!DOCTYPE html>\n<html>\n<head><meta charset=\"utf-8\" /></head>\n<body>\n"
        "<script type=\"text/javascript\">window.PlotlyConfig = {MathJaxConfig: 'local'};</script>\n"
        f"<script type=\"text/javascript\">{plotly_js}</script>\n"
        f"<div id=\"{div}\" class=\"plotly-graph-div\" style=\"height:{altura}px; width:{largura}px;\"></div>\n"
        f"<script type=\"text/javascript\">Plotly.newPlot(\"{div}\", {dados}, {layout}, {{\"responsive\": true}});"
        "</script>\n</body>\n</html>\n", encoding="utf-8")
    return caminho
