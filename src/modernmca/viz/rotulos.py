"""Posicionamento dos rótulos: adjustText com os marcadores como obstáculos, mais deslocamentos manuais.

Cada rótulo tem um identificador (a categoria ou o indivíduo). Um rótulo com deslocamento manual guardado
(`deslocamentos[id] = (dx, dy)`, em unidades dos dados, a partir do ponto) fica onde o usuário o pôs e não é mais
reposicionado pelo ajuste automático; os demais são ajustados pelo adjustText.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass

from matplotlib.text import Text

log = logging.getLogger(__name__)

try:
    from adjustText import adjust_text

    TEM_ADJUSTTEXT = True
except ImportError:  # pragma: no cover - depende do ambiente
    TEM_ADJUSTTEXT = False
    log.warning("adjustText não instalado: os rótulos podem se sobrepor.")

PARAMS_CATEGORIAS = dict(expand=(1.3, 2.4), force_static=(0.4, 0.8), force_text=(0.3, 0.8), iter_lim=3000,
                         arrowprops=dict(arrowstyle="-", color="#555555", lw=0.8, alpha=0.7))
PARAMS_INDIVIDUOS = dict(expand=(1.15, 1.9), force_static=(0.25, 0.6), force_text=(0.3, 0.8), iter_lim=3000,
                         arrowprops=dict(arrowstyle="-", color="#777777", lw=0.6))


def limite_iteracoes(n_rotulos: int, base: int = 3000) -> int:
    """Iterações do adjustText: as 3000 das figuras da dissertação até 40 rótulos; menos acima disso (o custo de
    cada iteração cresce com o quadrado do nº de rótulos). Limite determinístico, para a figura sair igual sempre."""
    if n_rotulos <= 40:
        return base
    if n_rotulos <= 100:
        return min(base, 500)
    return min(base, 200)


@dataclass
class Rotulo:
    id: str
    x: float
    y: float
    texto: Text


def posicionar(ax, rotulos: list[Rotulo], obstaculos_x, obstaculos_y, deslocamentos: dict | None = None,
               params: dict | None = None, automatico: bool = True) -> dict[str, Rotulo]:
    """Aplica os deslocamentos manuais e ajusta os demais rótulos. Devolve {id: Rotulo}."""
    deslocamentos = deslocamentos or {}
    params = dict(params or PARAMS_CATEGORIAS)
    setas = params.pop("arrowprops", None)
    livres = []
    for r in rotulos:
        if r.id in deslocamentos:
            dx, dy = deslocamentos[r.id]
            r.texto.set_position((r.x + dx, r.y + dy))
            if setas and (abs(dx) + abs(dy)) > 0:
                ax.annotate("", xy=(r.x, r.y), xytext=(r.x + dx, r.y + dy), arrowprops=setas, zorder=2.5)
        else:
            livres.append(r)
    if automatico and TEM_ADJUSTTEXT and livres:
        params["iter_lim"] = limite_iteracoes(len(livres), params.get("iter_lim", 3000))
        adjust_text([r.texto for r in livres], x=list(obstaculos_x), y=list(obstaculos_y), ax=ax,
                    **({"arrowprops": setas} if setas else {}), **params)
    return {r.id: r for r in rotulos}


def deslocamento_atual(rotulo: Rotulo) -> tuple[float, float]:
    """(dx, dy) do rótulo em relação ao seu ponto, para guardar no projeto depois de arrastado."""
    x, y = rotulo.texto.get_position()
    return float(x - rotulo.x), float(y - rotulo.y)
