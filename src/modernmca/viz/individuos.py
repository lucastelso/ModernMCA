"""Nuvem dos indivíduos, com as classes da CAH (marcadores e cinzas distintos), contornos e foco numa classe.

Indivíduos no mesmo ponto recebem um rótulo único ("A / B"). Com mais de 200 indivíduos os rótulos são desligados
por padrão; `rotulos` também aceita o conjunto de indivíduos a rotular (a escolha do modo fica em
`Analise._rotulos_individuos`). As figuras de foco usam a mesma escala (`limites_comuns`), para que possam ser
comparadas.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping

import numpy as np
import pandas as pd

from ..i18n import tr_em
from . import estilo as est
from .categorias import FiguraACM
from .contornos import contorno_classe, folga_padrao
from .marcadores import CLASSES
from .rotulos import PARAMS_INDIVIDUOS, Rotulo, posicionar

LIMITE_ROTULOS = 200


def limites_comuns(coords: pd.DataFrame, eixos=(0, 1), margens=(0.15, 0.3, 0.15, 0.15)):
    """((xmin, xmax), (ymin, ymax)) da nuvem dos indivíduos, com margens (esquerda, direita, baixo, cima) em
    unidades dos dados; a margem direita maior deixa espaço para os rótulos."""
    x, y = coords.iloc[:, eixos[0]], coords.iloc[:, eixos[1]]
    e, d, b, c = margens
    return (x.min() - e, x.max() + d), (y.min() - b, y.max() + c)


def nome_classe(c, nomes: Mapping | None, idioma: str) -> str:
    if nomes and c in nomes:
        return str(nomes[c])
    if nomes and str(c) in nomes:
        return str(nomes[str(c)])
    return tr_em(idioma, "fig.classe", n=c)


def nuvem_individuos(modelo, eixos=(0, 1), *, classes: pd.Series | None = None, nomes_classes: Mapping | None = None,
                     contornos: bool = False, destacar=None, limites=None, folga: float | None = None,
                     suplementares: pd.DataFrame | None = None, rotulo_suplementares: str | None = None,
                     rotulos="auto", textos: Mapping | None = None, tamanho_rotulo: float = 10,
                     rotular_outras: bool = True, novos: pd.DataFrame | None = None, rotulo_novos: str | None = None,
                     figsize=(13, 11), idioma: str = "pt_BR", fonte: str = "DejaVu Serif",
                     tamanho_fonte: float = 12, deslocamentos: dict | None = None, ajustar: bool = True,
                     titulo: str | None = None) -> FiguraACM:
    """Nuvem dos indivíduos no plano `eixos`.

    `classes`: classe de cada indivíduo (marcador e cinza próprios); `contornos`: contorno suavizado em volta de cada
    classe; `destacar`: uma classe desenhada com contorno e rótulos, com as demais esmaecidas; `limites`:
    ((xmin, xmax), (ymin, ymax)); `suplementares`: DataFrame com os PONTOS MÉDIOS ('Ponto médio k', na escala dos
    indivíduos) e, opcionalmente, 'rotulo'. `rotulos`: True, False, 'auto' (desliga com mais de 200 indivíduos) ou
    os indivíduos a rotular; `textos`: texto do rótulo de cada indivíduo (padrão: o identificador); `rotular_outras`:
    nas figuras de foco, rotular (esmaecidos) também os indivíduos das outras classes.
    """
    x, y = eixos
    coords = modelo.row_coordinates(max(eixos) + 1)
    px, py = coords.iloc[:, x], coords.iloc[:, y]
    if classes is None:
        classes = pd.Series(1, index=coords.index)
        nomes_classes = {1: tr_em(idioma, "fig.individuos")}
    classes = classes.reindex(coords.index)
    if isinstance(rotulos, str):
        rotulos = len(coords) <= LIMITE_ROTULOS
    if rotulos is True:
        rotulados = set(coords.index)
    elif rotulos is False or rotulos is None:
        rotulados = set()
    else:
        rotulados = set(rotulos) if isinstance(rotulos, Iterable) else set()
    textos = textos or {}
    folga = folga_padrao(px, py) if folga is None else folga
    esmaecido = "#D0D0D0"

    with est.contexto(fonte, tamanho_fonte):
        fig, ax = est.nova_figura(figsize)
        ax.set_aspect("equal")
        est.limpar_eixos(ax, idioma)
        for i, c in enumerate(sorted(classes.dropna().unique())):
            m = (classes == c).to_numpy()
            apagada = destacar is not None and c != destacar
            cinza = CLASSES["cinzas"][i % 6]
            pts = ax.scatter(px[m], py[m], marker=CLASSES["marcadores"][i % 6], s=110,
                             color=esmaecido if apagada else cinza, edgecolors="#9A9A9A" if apagada else "black",
                             linewidth=0.8, label=nome_classe(c, nomes_classes, idioma), zorder=3)
            pts._ids_individuos = list(coords.index[m])  # para o clique direito sobre um ponto, na interface
            if (contornos and destacar is None) or c == destacar:
                cont = contorno_classe(np.c_[px[m], py[m]], folga)
                ax.fill(cont[:, 0], cont[:, 1], color="#BDBDBD" if c == destacar else cinza,
                        alpha=0.18 if c == destacar else 0.07, zorder=2, linewidth=0)
                ax.plot(cont[:, 0], cont[:, 1], color="black",
                        linestyle="-" if c == destacar else CLASSES["tracos"][i % 6],
                        linewidth=1.6 if c == destacar else 1.1, zorder=2)

        lista = []
        pontos = []
        for colecao in ax.collections:
            if getattr(colecao, "_ids_individuos", None) is not None:
                pontos.append((colecao, colecao._ids_individuos))
        nomes_pontos = {i: str(textos.get(i, i)) for i in coords.index}
        if rotulados:
            grupos: dict[tuple, list] = {}
            for nome, _x, _y in zip(coords.index, px, py):
                if nome not in rotulados:
                    continue
                if not rotular_outras and destacar is not None and classes.get(nome) != destacar:
                    continue
                grupos.setdefault((round(_x, 6), round(_y, 6)), []).append(nome)
            for (_x, _y), nomes in grupos.items():
                apagada = destacar is not None and classes.get(nomes[0]) != destacar
                texto = " / ".join(str(textos.get(n, n)) for n in nomes)
                t = ax.text(_x, _y, texto, fontsize=tamanho_rotulo - 1 if apagada else tamanho_rotulo, zorder=4,
                            color="#A0A0A0" if apagada else "black")
                lista.append(Rotulo(str(nomes[0]), _x, _y, t))

        ox, oy = list(px), list(py)
        if suplementares is not None and len(suplementares):
            sx = suplementares[f"Ponto médio {x + 1}"].to_numpy(dtype=float)
            sy = suplementares[f"Ponto médio {y + 1}"].to_numpy(dtype=float)
            col = ax.scatter(sx, sy, marker="D", s=120, facecolors="white", edgecolors="black", linewidth=1.6,
                             zorder=5, label=rotulo_suplementares or tr_em(idioma, "fig.suplementares"))
            nomes = suplementares["rotulo"] if "rotulo" in suplementares else suplementares.index
            pontos.append((col, [f"sup:{k}" for k in suplementares.index]))
            nomes_pontos.update({f"sup:{k}": str(n) for k, n in zip(suplementares.index, nomes)})
            for chave, nome, _x, _y in zip(suplementares.index, nomes, sx, sy):
                t = ax.text(_x, _y, str(nome), fontsize=10, fontstyle="italic", zorder=6)
                lista.append(Rotulo(f"sup:{chave}", _x, _y, t))
            ox, oy = ox + list(sx), oy + list(sy)
        if novos is not None and len(novos):
            nx = novos[f"Dim {x + 1}"].to_numpy(dtype=float)
            ny = novos[f"Dim {y + 1}"].to_numpy(dtype=float)
            col = ax.scatter(nx, ny, marker="o", s=110, facecolors="none", edgecolors="black", linewidth=1.4,
                             zorder=5, label=rotulo_novos or tr_em(idioma, "fig.individuos_novos"))
            pontos.append((col, [f"novo:{k}" for k in novos.index]))
            for chave, _x, _y in zip(novos.index, nx, ny):
                nomes_pontos[f"novo:{chave}"] = str(chave)
                t = ax.text(_x, _y, str(chave), fontsize=tamanho_rotulo, fontstyle="italic", zorder=6)
                lista.append(Rotulo(f"novo:{chave}", _x, _y, t))
            ox, oy = ox + list(nx), oy + list(ny)
        if limites is not None:  # antes do ajuste dos rótulos, que usa os limites do eixo
            ax.set_xlim(*limites[0])
            ax.set_ylim(*limites[1])
        artistas = posicionar(ax, lista, ox, oy, deslocamentos, PARAMS_INDIVIDUOS, ajustar)
        ax.set_xlabel(est.rotulo_eixo(modelo, x, idioma), fontsize=12)
        ax.set_ylabel(est.rotulo_eixo(modelo, y, idioma), fontsize=12)
        if titulo:
            ax.set_title(titulo, fontsize=16, fontweight="bold", pad=20)
        if limites is not None:
            ax.set_xlim(*limites[0])
            ax.set_ylim(*limites[1])
        ax.legend(loc="center left", bbox_to_anchor=(1.02, 0.5), frameon=False, fontsize=10)
        fig.tight_layout()
    return FiguraACM(fig, ax, "individuos", artistas, pontos=pontos, setas=PARAMS_INDIVIDUOS["arrowprops"],
                     pendente=getattr(ax, "_rotulos_pendentes", False), nomes=nomes_pontos, eixos=(x, y))
