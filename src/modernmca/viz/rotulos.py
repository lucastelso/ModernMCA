"""Posicionamento dos rótulos: adjustText com os marcadores como obstáculos, mais deslocamentos manuais.

Cada rótulo tem um identificador (a categoria ou o indivíduo). O adjustText posiciona **todos** os rótulos, sem
olhar os deslocamentos manuais; depois, um rótulo com deslocamento guardado (`deslocamentos[id] = (dx, dy)`, em
unidades dos dados, a partir do ponto) vai para onde o usuário o pôs. Assim, arrastar um rótulo não mexe nos outros, e
a figura sai igual na interface, na exportação e na linha de comando.

O resultado do adjustText (posição final de cada rótulo e quais ganham seta) fica num cache em memória, com chave nas
entradas do ajuste: textos e suas propriedades, posições, obstáculos, transformação dos eixos e parâmetros. O ajuste é
determinístico, então reaproveitar o resultado dá a mesma figura, e redesenhar depois de arrastar um rótulo, mudar uma
cor ou trocar de aba fica instantâneo.
"""
from __future__ import annotations

import hashlib
import importlib.util
import logging
import threading
from collections import OrderedDict
from dataclasses import dataclass

import numpy as np
from matplotlib.patches import FancyArrowPatch
from matplotlib.text import Text

log = logging.getLogger(__name__)

# O adjustText importa o pyplot e o scipy.spatial: carregado só no primeiro ajuste, para o app abrir mais rápido.
adjust_text = None
TEM_ADJUSTTEXT = importlib.util.find_spec("adjustText") is not None
if not TEM_ADJUSTTEXT:  # pragma: no cover - depende do ambiente
    log.warning("adjustText não instalado: os rótulos podem se sobrepor.")


def carregar_adjusttext():
    global adjust_text
    if adjust_text is None:
        from adjustText import adjust_text as funcao

        adjust_text = funcao
    return adjust_text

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


_CACHE_ITENS = 64
_cache_layout: OrderedDict[bytes, tuple] = OrderedDict()
_trava = threading.Lock()


@dataclass
class Rotulo:
    id: str
    x: float
    y: float
    texto: Text


def _chave_layout(ax, textos: list[Text], obstaculos_x, obstaculos_y, params: dict, setas) -> bytes:
    """Hash das entradas do adjustText. Chamar depois de `draw_without_rendering` (aspecto e limites aplicados)."""
    fig = ax.figure
    h = hashlib.blake2b(digest_size=20)
    h.update(repr((fig.dpi, tuple(fig.get_size_inches()), ax.get_xlim(), ax.get_ylim(), ax.get_xscale(),
                   ax.get_yscale(), tuple(ax.patch.get_extents().bounds), sorted(params.items()),
                   sorted((setas or {}).items()))).encode())
    h.update(np.ascontiguousarray(ax.transData.get_affine().get_matrix(), dtype=float).tobytes())
    for t in textos:
        fp = t.get_fontproperties()
        h.update(repr((t.get_text(), tuple(t.get_unitless_position()), fp.get_family(), fp.get_style(),
                       fp.get_variant(), fp.get_weight(), fp.get_stretch(), fp.get_size_in_points(), fp.get_file(),
                       fp.get_math_fontfamily(), t.get_rotation(), t.get_horizontalalignment(),
                       t.get_verticalalignment(), t.get_linespacing(), t.get_wrap(), t.get_usetex())).encode())
    h.update(np.asarray(list(obstaculos_x), dtype=float).tobytes())
    h.update(np.asarray(list(obstaculos_y), dtype=float).tobytes())
    return h.digest()


def _ajustar(ax, textos: list[Text], obstaculos_x, obstaculos_y, params: dict, setas) -> dict[int, FancyArrowPatch]:
    """adjustText em `textos`, ou o resultado guardado de uma chamada com as mesmas entradas. Devolve as setas
    criadas, pelo índice do texto."""
    ax.figure.draw_without_rendering()
    chave = _chave_layout(ax, textos, obstaculos_x, obstaculos_y, params, setas)
    with _trava:
        guardado = _cache_layout.get(chave)
        if guardado is not None:
            _cache_layout.move_to_end(chave)
    if guardado is None:
        _, patches = carregar_adjusttext()(textos, x=list(obstaculos_x), y=list(obstaculos_y), ax=ax,
                                 **({"arrowprops": setas} if setas else {}), **params)
        indice = {id(t): i for i, t in enumerate(textos)}
        if any(id(getattr(p, "patchA", None)) not in indice for p in patches or []):
            return {}  # seta sem o texto de origem (adjustText recorreu ao annotate): sem cache
        setas_criadas = {indice[id(p.patchA)]: p for p in patches or []}
        posicoes = tuple(tuple(map(float, t.get_position())) for t in textos)
        with _trava:
            _cache_layout[chave] = (posicoes, tuple(sorted(setas_criadas)))
            while len(_cache_layout) > _CACHE_ITENS:
                _cache_layout.popitem(last=False)
        return setas_criadas
    posicoes, com_seta = guardado
    # As mesmas operações do fim do adjust_text: alvo = posição original ida e volta pela transformação.
    transform = textos[0].get_transform()
    originais = [t.get_unitless_position() for t in textos]
    alvos = transform.inverted().transform(transform.transform(originais))
    setas_criadas = {}
    for t, posicao in zip(textos, posicoes):
        t.set_verticalalignment("center")
        t.set_horizontalalignment("center")
        t.set_position(posicao)
    for i in com_seta:
        seta = FancyArrowPatch(posA=posicoes[i], posB=alvos[i], patchA=textos[i], transform=transform, **setas)
        ax.add_patch(seta)
        setas_criadas[i] = seta
    return setas_criadas


def posicionar(ax, rotulos: list[Rotulo], obstaculos_x, obstaculos_y, deslocamentos: dict | None = None,
               params: dict | None = None, automatico: bool = True) -> dict[str, Rotulo]:
    """Ajusta todos os rótulos e depois aplica os deslocamentos manuais. Devolve {id: Rotulo}."""
    deslocamentos = deslocamentos or {}
    params = dict(params or PARAMS_CATEGORIAS)
    setas = params.pop("arrowprops", None)
    if automatico and TEM_ADJUSTTEXT and rotulos:
        params["iter_lim"] = limite_iteracoes(len(rotulos), params.get("iter_lim", 3000))
        setas_auto = _ajustar(ax, [r.texto for r in rotulos], obstaculos_x, obstaculos_y, params, setas)
        for i, r in enumerate(rotulos):
            if r.id in deslocamentos and i in setas_auto:
                setas_auto[i].remove()
    for r in rotulos:
        if r.id in deslocamentos:
            dx, dy = deslocamentos[r.id]
            r.texto.set_position((r.x + dx, r.y + dy))
            if setas and (abs(dx) + abs(dy)) > 0:
                ax.annotate("", xy=(r.x, r.y), xytext=(r.x + dx, r.y + dy), arrowprops=setas, zorder=2.5)
    return {r.id: r for r in rotulos}


def limpar_cache():
    with _trava:
        _cache_layout.clear()


def deslocamento_atual(rotulo: Rotulo) -> tuple[float, float]:
    """(dx, dy) do rótulo em relação ao seu ponto, para guardar no projeto depois de arrastado."""
    x, y = rotulo.texto.get_position()
    return float(x - rotulo.x), float(y - rotulo.y)
