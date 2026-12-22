"""Nuvem das categorias (com os indivíduos ao fundo e os elementos suplementares, se pedidos).

Critério padrão dos rótulos: contribuição acima da média (100/K) em ao menos um eixo do plano. As categorias abaixo
do critério ficam esmaecidas (α 0,25) ou ocultas; cada categoria pode ser forçada a mostrar ou esconder o rótulo.
A legenda usa marcadores próprios (`Line2D`), sempre opacos: não herda a transparência de uma categoria esmaecida.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

from ..i18n import tr_em
from . import estilo as est
from .marcadores import estilos_por_grupo, marcador
from .rotulos import PARAMS_CATEGORIAS, Rotulo, posicionar

CRITERIOS = ("contrib_eixos", "contrib_plano", "cos2", "vteste", "top_n", "todas", "nenhuma")


@dataclass
class FiguraACM:
    """Figura pronta, com os rótulos (para arrastar na interface e guardar os deslocamentos)."""

    fig: object
    ax: object
    tipo: str
    rotulos: dict[str, Rotulo] = field(default_factory=dict)
    #: (coleção de pontos, ids dos indivíduos) das figuras de indivíduos, para o clique direito sobre um ponto
    pontos: list = field(default_factory=list)
    #: estilo das setas dos rótulos deslocados à mão (o mesmo de `rotulos.posicionar`)
    setas: dict | None = None
    #: o ajuste automático dos rótulos ficou para depois (a figura saiu com os rótulos nas posições de partida)
    pendente: bool = False
    #: nome mostrado na dica de cada ponto (pelo id da categoria ou do indivíduo) e os eixos do plano
    nomes: dict = field(default_factory=dict)
    eixos: tuple = (0, 1)


def categorias_destacadas(modelo, eixos=(0, 1), criterio: str = "contrib_eixos", valor=None) -> set[str]:
    """Categorias ativas que atendem ao critério de rótulo no plano `eixos`."""
    x, y = eixos
    n = max(x, y) + 1
    ativas = modelo.categories_[modelo.active_mask_]
    media = 100 / len(ativas)
    contr = modelo.column_contributions(n).loc[ativas]
    cx, cy = contr.iloc[:, x], contr.iloc[:, y]
    lam = modelo.eigenvalues_raw_
    plano = (cx * lam[x] + cy * lam[y]) / (lam[x] + lam[y])
    if criterio == "contrib_eixos":
        sel = (cx > (valor or media)) | (cy > (valor or media))
    elif criterio == "contrib_plano":
        sel = plano > (valor or media)
    elif criterio == "cos2":
        cos2 = modelo.column_cos2(n).loc[ativas]
        sel = (cos2.iloc[:, x] + cos2.iloc[:, y]) >= (0.3 if valor is None else valor)
    elif criterio == "vteste":
        vt = modelo.column_test_values(n).loc[ativas]
        lim = 2 if valor is None else valor
        sel = (vt.iloc[:, x].abs() >= lim) | (vt.iloc[:, y].abs() >= lim)
    elif criterio == "top_n":
        sel = plano.index.isin(plano.nlargest(int(valor or 10)).index)
    elif criterio == "todas":
        sel = np.ones(len(ativas), dtype=bool)
    elif criterio == "nenhuma":
        sel = np.zeros(len(ativas), dtype=bool)
    else:
        raise ValueError(f"criterio: {criterio!r} (válidos: {CRITERIOS})")
    return set(np.asarray(ativas)[np.asarray(sel, dtype=bool)])


def _scatter(ax, x, y, mk: str, cor: str, tamanho: float, alpha: float, zorder: float, borda="white"):
    forma, vazado = marcador(mk)
    if vazado:
        return ax.scatter(x, y, marker=forma, s=tamanho, facecolors="none", edgecolors=cor, linewidth=1.8,
                          alpha=alpha, zorder=zorder)
    return ax.scatter(x, y, marker=forma, s=tamanho, color=cor, edgecolors=borda, linewidth=1.5, alpha=alpha,
                      zorder=zorder)


def _proxy(mk: str, cor: str, tamanho: float, rotulo: str) -> Line2D:
    forma, vazado = marcador(mk)
    return Line2D([], [], linestyle="", marker=forma, markersize=np.sqrt(tamanho), label=rotulo,
                  markerfacecolor="none" if vazado else cor, markeredgecolor=cor if vazado else "white",
                  markeredgewidth=1.8 if vazado else 1.5)


def nuvem_categorias(modelo, eixos=(0, 1), *, rotulos: Mapping[str, str] | None = None,
                     grupos: Mapping[str, str] | None = None, preset: str = "dissertacao",
                     estilos_grupo: Mapping[str, dict] | None = None, estilos_categoria: Mapping[str, dict] | None = None,
                     criterio: str = "contrib_eixos", valor_criterio=None, abaixo: str = "esmaecer",
                     forcar: Mapping[str, str] | None = None, suplementares: pd.DataFrame | None = None,
                     rotulo_suplementares: str | None = None, mostrar_individuos: bool = False,
                     rotulos_individuos: bool = True, mostrar_passivas: bool = False, titulo: str | None = None,
                     titulo_legenda: str | None = None, figsize=(14, 12), idioma: str = "pt_BR",
                     fonte: str = "DejaVu Serif", tamanho_fonte: float = 12, deslocamentos: dict | None = None,
                     ajustar: bool | str = True, trajetorias: Mapping[str, list] | None = None,
                     elipses_bootstrap: Mapping[str, np.ndarray] | None = None) -> FiguraACM:
    """Mapa das categorias no plano `eixos`.

    `grupos`: {variável: grupo de legenda} (padrão: a própria variável); os estilos padrão são atribuídos aos grupos
    em ordem alfabética (`preset` 'dissertacao' ou 'cinza') e podem ser trocados por grupo (`estilos_grupo`) ou por
    categoria (`estilos_categoria`: {'marcador', 'cor', 'tamanho'}). `abaixo`: 'esmaecer' ou 'ocultar' as categorias
    abaixo do critério. `forcar`: {categoria: 'mostrar' | 'esconder'} para o rótulo. `suplementares`: DataFrame com as
    colunas 'Dim k' (escala das categorias) e, opcionalmente, 'rotulo'. `trajetorias`: {variável: valores na ordem}
    liga as categorias de cada variável nessa ordem (útil para variáveis ordinais). `elipses_bootstrap`: {categoria:
    réplicas (n × 2)} desenha a elipse de confiança (95%) das categorias rotuladas.
    """
    rotulos, forcar = dict(rotulos or {}), dict(forcar or {})
    x, y = eixos
    n = max(x, y) + 1
    coords = modelo.column_coordinates(n)
    destacadas = categorias_destacadas(modelo, eixos, criterio, valor_criterio)
    var_de = dict(zip(modelo.categories_, modelo.category_variable_))
    grupo_de = {c: (grupos or {}).get(v, v) for c, v in var_de.items()}
    ordem_grupos = list(dict.fromkeys(grupo_de[c] for c in modelo.categories_))
    estilos = estilos_por_grupo(ordem_grupos, preset)
    for g, e in (estilos_grupo or {}).items():
        if g in estilos:
            estilos[g] = {**estilos[g], **{k: v for k, v in e.items() if v is not None}}

    with est.contexto(fonte, tamanho_fonte):
        fig, ax = est.nova_figura(figsize)
        ax.set_aspect("equal")
        est.limpar_eixos(ax, idioma)
        lista_rotulos, gx, gy = [], [], []
        pontos, nomes = [], {}

        if mostrar_individuos:
            F = modelo.row_coordinates(n)
            rx, ry = F.iloc[:, x].to_numpy(), F.iloc[:, y].to_numpy()
            col = ax.scatter(rx, ry, alpha=0.6, s=30, c="#C0C0C0", marker=".", zorder=2)
            pontos.append((col, [f"ind:{i}" for i in F.index]))
            nomes.update({f"ind:{i}": str(i) for i in F.index})
            gx += list(rx)
            gy += list(ry)
            if rotulos_individuos and len(F) <= 200:
                for nome, _x, _y in zip(F.index, rx, ry):
                    t = ax.text(_x, _y, str(nome), fontsize=8, color="#888888", fontstyle="italic", zorder=3)
                    lista_rotulos.append(Rotulo(f"ind:{nome}", _x, _y, t))

        usados = []
        for cat in modelo.categories_:
            ativa = cat not in modelo.passive_categories_
            if not ativa and not mostrar_passivas:
                continue
            g = grupo_de[cat]
            e = {**estilos[g], **{k: v for k, v in (estilos_categoria or {}).get(cat, {}).items() if v is not None}}
            _x, _y = coords.loc[cat].iloc[x], coords.loc[cat].iloc[y]
            relevante = (cat in destacadas or forcar.get(cat) == "mostrar") and ativa
            if not relevante and abaixo == "ocultar":
                continue
            esmaecida = not relevante
            col = _scatter(ax, [_x], [_y], e["marcador"], e["cor"], e["tamanho"], 0.25 if esmaecida else 1.0,
                           4 if esmaecida else 5.5)
            pontos.append((col, [cat]))
            nomes[cat] = rotulos.get(cat, cat)
            gx.append(_x)
            gy.append(_y)
            if g not in usados:
                usados.append(g)
            if esmaecida or forcar.get(cat) == "esconder":
                continue
            t = ax.text(_x, _y, rotulos.get(cat, cat), fontsize=10, color=e["cor"], fontweight="bold", zorder=5,
                        bbox=dict(facecolor="white", alpha=0.8, edgecolor="none", pad=1.5))
            lista_rotulos.append(Rotulo(cat, _x, _y, t))

        for var, ordem in (trajetorias or {}).items():
            cats = [f"{var}_{v}" for v in ordem if f"{var}_{v}" in coords.index]
            if len(cats) < 2:
                continue
            g = grupo_de.get(cats[0], var)
            ax.plot(coords.loc[cats].iloc[:, x], coords.loc[cats].iloc[:, y], color=estilos[g]["cor"], linewidth=1.3,
                    alpha=0.85, zorder=3.5)
        if elipses_bootstrap:
            from ..core.elipses import elipse_das_replicas

            for r in lista_rotulos:
                replicas = elipses_bootstrap.get(r.id)
                if replicas is None:
                    continue
                replicas = np.asarray(replicas)[:, [0, 1]] if replicas.shape[1] >= 2 else replicas
                e = elipse_das_replicas(replicas[~np.isnan(replicas).any(axis=1)])
                if e is not None:
                    cont = e.contorno()
                    cor = r.texto.get_color()
                    ax.fill(cont[:, 0], cont[:, 1], color=cor, alpha=0.08, linewidth=0, zorder=2)
                    ax.plot(cont[:, 0], cont[:, 1], color=cor, linewidth=0.9, alpha=0.7, zorder=2)
        rotulo_sup = rotulo_suplementares or tr_em(idioma, "fig.suplementares")
        tem_sup = suplementares is not None and len(suplementares) > 0
        if tem_sup:
            sx = suplementares[f"Dim {x + 1}"].to_numpy(dtype=float)
            sy = suplementares[f"Dim {y + 1}"].to_numpy(dtype=float)
            col = ax.scatter(sx, sy, marker="D", s=170, facecolors="white", edgecolors="black", linewidth=1.8, zorder=6)
            nomes_sup = suplementares["rotulo"] if "rotulo" in suplementares else suplementares.index
            pontos.append((col, [f"sup:{k}" for k in suplementares.index]))
            nomes.update({f"sup:{k}": str(n) for k, n in zip(suplementares.index, nomes_sup)})
            for chave, nome, _x, _y in zip(suplementares.index, nomes_sup, sx, sy):
                if forcar.get(f"sup:{chave}") == "esconder":
                    continue
                t = ax.text(_x, _y, str(nome), fontsize=10, color="black", fontstyle="italic", zorder=7,
                            bbox=dict(facecolor="white", alpha=0.85, edgecolor="black", linewidth=0.5, pad=1.5))
                lista_rotulos.append(Rotulo(f"sup:{chave}", _x, _y, t))
            gx += list(sx)
            gy += list(sy)

        if gx:
            mx, my = (max(gx) - min(gx)) * 0.15, (max(gy) - min(gy)) * 0.15
            ax.set_xlim(min(gx) - mx, max(gx) + mx)
            ax.set_ylim(min(gy) - my, max(gy) + my)
        artistas = posicionar(ax, lista_rotulos, gx, gy, deslocamentos, PARAMS_CATEGORIAS, ajustar)

        ax.set_xlabel(est.rotulo_eixo(modelo, x, idioma), fontsize=12, fontweight="bold")
        ax.set_ylabel(est.rotulo_eixo(modelo, y, idioma), fontsize=12, fontweight="bold")
        if titulo:
            ax.set_title(titulo, fontsize=16, fontweight="bold", pad=20)
        proxies = [_proxy(estilos[g]["marcador"], estilos[g]["cor"], estilos[g]["tamanho"], g) for g in usados]
        if tem_sup:
            proxies.append(Line2D([], [], linestyle="", marker="D", markersize=np.sqrt(170), markerfacecolor="white",
                                  markeredgecolor="black", markeredgewidth=1.8, label=rotulo_sup))
        ax.legend(handles=proxies, title=titulo_legenda or tr_em(idioma, "fig.legenda.variaveis"),
                  loc="center left", bbox_to_anchor=(1.02, 0.5), frameon=True, fontsize=10)
        fig.tight_layout()
    return FiguraACM(fig, ax, "categorias", artistas, setas=PARAMS_CATEGORIAS["arrowprops"],
                     pendente=getattr(ax, "_rotulos_pendentes", False), pontos=pontos, nomes=nomes, eixos=(x, y))
