"""Indivíduos por categoria de uma variável (subnuvens), com elipses de concentração ou de confiança, ou coloridos
por uma variável numérica.

É a leitura estruturada da nuvem dos indivíduos (Le Roux; Rouanet, 2010): uma variável (ativa, suplementar ou não
usada na análise) divide a nuvem em subnuvens; o ponto médio de cada uma resume a sua posição e a elipse de
concentração, a sua dispersão. Subnuvens bem separadas indicam que a variável se associa ao plano.
"""
from __future__ import annotations

from collections.abc import Mapping

import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

from ..core.elipses import elipse_concentracao, elipse_confianca
from ..i18n import tr_em
from . import estilo as est
from .categorias import FiguraACM
from .marcadores import PRESETS
from .rotulos import PARAMS_CATEGORIAS, Rotulo, posicionar

ELIPSES = ("concentracao", "confianca", "ambas", "nenhuma")


def nuvem_por_variavel(modelo, valores: pd.Series, eixos=(0, 1), *, nome_variavel: str | None = None,
                       rotulos: Mapping[str, str] | None = None, elipses: str = "concentracao",
                       preset: str = "dissertacao", figsize=(13, 11), idioma: str = "pt_BR",
                       fonte: str = "DejaVu Serif", tamanho_fonte: float = 12, deslocamentos: dict | None = None,
                       ajustar: bool | str = True, titulo: str | None = None) -> FiguraACM:
    """Nuvem dos indivíduos no plano `eixos`, por categoria de `valores` (uma Series com o índice dos indivíduos).

    Categórica: cada categoria com a sua cor, o ponto médio rotulado e a elipse (`elipses`: 'concentracao' (κ = 2),
    'confianca' (95% para o ponto médio), 'ambas' ou 'nenhuma'). Numérica (todos os valores números, com mais de 10
    valores distintos): os pontos coloridos pela escala de cor, sem elipses."""
    x, y = eixos
    coords = modelo.row_coordinates(max(eixos) + 1)
    px, py = coords.iloc[:, x], coords.iloc[:, y]
    valores = valores.reindex(coords.index)
    rotulos = dict(rotulos or {})
    numeros = pd.to_numeric(valores.astype(str).str.replace(",", ".", regex=False), errors="coerce")
    numerica = valores.notna().any() and numeros[valores.notna()].notna().all() and numeros.nunique() > 10
    var = nome_variavel or str(valores.name or "")
    cores = PRESETS.get(preset, PRESETS["dissertacao"])["cores"]

    with est.contexto(fonte, tamanho_fonte):
        fig, ax = est.nova_figura(figsize)
        ax.set_aspect("equal")
        est.limpar_eixos(ax, idioma)
        lista, ox, oy, pontos, nomes = [], list(px), list(py), [], {}
        if numerica:
            ok = numeros.notna().to_numpy()
            pts = ax.scatter(px[ok], py[ok], c=numeros[ok], cmap="viridis" if preset != "cinza" else "Greys",
                             s=60, edgecolors="black", linewidth=0.4, zorder=3)
            ax.scatter(px[~ok], py[~ok], s=30, color="#D0D0D0", zorder=2)
            barra = fig.colorbar(pts, ax=ax, fraction=0.04, pad=0.02)
            barra.set_label(var)
            barra.ax.yaxis.set_major_formatter(est.formatador(idioma))
            pontos.append((pts, list(coords.index[ok])))
        else:
            categorias = sorted(valores.dropna().astype(str).unique(), key=str)
            proxies = []
            for i, cat in enumerate(categorias):
                m = (valores.astype(str) == cat).to_numpy() & valores.notna().to_numpy()
                cor = cores[i % len(cores)]
                pts = ax.scatter(px[m], py[m], s=45, color=cor, alpha=0.55, edgecolors="white", linewidth=0.5,
                                 zorder=3)
                pontos.append((pts, list(coords.index[m])))
                xy = np.c_[px[m], py[m]]
                for tipo, funcao, estilo_linha in (("concentracao", elipse_concentracao, "-"),
                                                   ("confianca", elipse_confianca, "--")):
                    if elipses in (tipo, "ambas"):
                        e = funcao(xy)
                        if e is not None:
                            cont = e.contorno()
                            ax.plot(cont[:, 0], cont[:, 1], color=cor, linewidth=1.6, linestyle=estilo_linha,
                                    zorder=4)
                mx, my = xy.mean(axis=0) if len(xy) else (np.nan, np.nan)
                ax.scatter([mx], [my], s=170, marker="s", color=cor, edgecolors="black", linewidth=1.2, zorder=6)
                chave = f"{var}_{cat}"
                texto = rotulos.get(chave, cat)
                nomes[f"cat:{cat}"] = texto
                t = ax.text(mx, my, texto, fontsize=11, fontweight="bold", color=cor, zorder=7,
                            bbox=dict(facecolor="white", alpha=0.8, edgecolor="none", pad=1.5))
                lista.append(Rotulo(f"cat:{cat}", mx, my, t))
                ox.append(mx)
                oy.append(my)
                proxies.append(Line2D([], [], linestyle="", marker="s", markersize=10, markerfacecolor=cor,
                                      markeredgecolor="black", label=f"{texto} (n = {int(m.sum())})"))
            if elipses in ("concentracao", "ambas"):
                proxies.append(Line2D([], [], color="#555555", linestyle="-",
                                      label=tr_em(idioma, "fig.subnuvens.concentracao")))
            if elipses in ("confianca", "ambas"):
                proxies.append(Line2D([], [], color="#555555", linestyle="--",
                                      label=tr_em(idioma, "fig.subnuvens.confianca")))
            ax.legend(handles=proxies, title=var, loc="center left", bbox_to_anchor=(1.02, 0.5), frameon=False,
                      fontsize=10)
        artistas = posicionar(ax, lista, ox, oy, deslocamentos, PARAMS_CATEGORIAS, ajustar)
        ax.set_xlabel(est.rotulo_eixo(modelo, x, idioma), fontsize=12)
        ax.set_ylabel(est.rotulo_eixo(modelo, y, idioma), fontsize=12)
        if titulo:
            ax.set_title(titulo, fontsize=16, fontweight="bold", pad=20)
        fig.tight_layout()
    nomes.update({i: str(i) for i in coords.index})
    return FiguraACM(fig, ax, "subnuvens", artistas, pontos=pontos, setas=PARAMS_CATEGORIAS["arrowprops"],
                     pendente=getattr(ax, "_rotulos_pendentes", False), nomes=nomes, eixos=(x, y))
