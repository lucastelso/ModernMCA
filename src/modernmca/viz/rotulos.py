"""Posicionamento dos rótulos: ajuste automático com os marcadores como obstáculos, mais deslocamentos manuais.

O ajuste usa o motor de `viz.ajuste`, uma adaptação do adjustText 1.4.0 que dá as mesmas posições, bit a bit, em menos
tempo. Cada rótulo tem um identificador (a categoria ou o indivíduo). O ajuste posiciona **todos** os rótulos, sem
olhar os deslocamentos manuais; depois, um rótulo com deslocamento guardado (`deslocamentos[id] = (dx, dy)`, em
unidades dos dados, a partir do ponto) vai para onde o usuário o pôs. Assim, arrastar um rótulo não mexe nos outros, e
a figura sai igual na interface, na exportação e na linha de comando.

O resultado do ajuste (posição final de cada rótulo e quais ganham seta) fica num cache em memória, com chave nas
entradas do ajuste: textos e suas propriedades, posições, obstáculos, transformação dos eixos e parâmetros. O ajuste é
determinístico, então reaproveitar o resultado dá a mesma figura, e redesenhar depois de arrastar um rótulo, mudar uma
cor ou trocar de aba fica instantâneo.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import threading
from collections import OrderedDict
from dataclasses import dataclass

import numpy as np
from matplotlib.patches import FancyArrowPatch
from matplotlib.text import Text

from .ajuste import VERSAO, ajustar_textos

PARAMS_CATEGORIAS = dict(expand=(1.3, 2.4), force_static=(0.4, 0.8), force_text=(0.3, 0.8), iter_lim=3000,
                         arrowprops=dict(arrowstyle="-", color="#555555", lw=0.8, alpha=0.7))
PARAMS_INDIVIDUOS = dict(expand=(1.15, 1.9), force_static=(0.25, 0.6), force_text=(0.3, 0.8), iter_lim=3000,
                         arrowprops=dict(arrowstyle="-", color="#777777", lw=0.6))


def limite_iteracoes(n_rotulos: int, base: int = 3000) -> int:
    """Iterações do ajuste: as 3000 das figuras da dissertação até 40 rótulos; menos acima disso (o custo de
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
    seta: object = None  # a seta que liga o rótulo ao ponto (automática ou do deslocamento manual), se houver


# ------------------------------------------------------------------------------------------- cache em disco
# Os layouts também ficam em disco (um JSON por layout, só com posições e índices: nenhum texto), para que reabrir um
# projeto ou exportar não refaça o ajuste. "padrao" usa a pasta de cache do sistema; None desliga.
_pasta_cache: object = "padrao"
_MAX_ARQUIVOS = 2000
_gravacoes = 0


def definir_pasta_cache(pasta):
    """Pasta do cache em disco dos layouts (None desliga; "padrao", a pasta de cache do sistema)."""
    global _pasta_cache
    _pasta_cache = pasta


def pasta_cache():
    from pathlib import Path

    if _pasta_cache is None:
        return None
    if _pasta_cache != "padrao":
        return Path(_pasta_cache)
    if os.environ.get("MODERNMCA_CACHE"):
        valor = os.environ["MODERNMCA_CACHE"]
        return None if valor in ("0", "nao", "no", "off") else Path(valor)
    if sys.platform.startswith("win"):
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")) / "ModernMCA" / "cache"
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Caches" / "ModernMCA"
    else:
        base = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "ModernMCA"
    return base


def _arquivo_cache(chave: bytes):
    pasta = pasta_cache()
    return None if pasta is None else pasta / "rotulos" / f"{chave.hex()}.json"


def _ler_disco(chave: bytes):
    arquivo = _arquivo_cache(chave)
    if arquivo is None or not arquivo.exists():
        return None
    try:
        dados = json.loads(arquivo.read_text(encoding="utf-8"))
        return tuple(tuple(map(float, p)) for p in dados["posicoes"]), tuple(int(i) for i in dados["setas"])
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _gravar_disco(chave: bytes, valor: tuple):
    global _gravacoes
    arquivo = _arquivo_cache(chave)
    if arquivo is None:
        return
    try:
        arquivo.parent.mkdir(parents=True, exist_ok=True)
        temporario = arquivo.with_suffix(".tmp")
        temporario.write_text(json.dumps({"posicoes": valor[0], "setas": valor[1]}), encoding="utf-8")
        os.replace(temporario, arquivo)
        _gravacoes += 1
        if _gravacoes % 50 == 1:
            arquivos = sorted(arquivo.parent.glob("*.json"), key=lambda a: a.stat().st_mtime)
            for velho in arquivos[: max(0, len(arquivos) - _MAX_ARQUIVOS)]:
                velho.unlink(missing_ok=True)
    except OSError:
        pass


def _chave_layout(ax, textos: list[Text], obstaculos_x, obstaculos_y, params: dict, setas) -> bytes:
    """Hash das entradas do ajuste. Chamar depois de `draw_without_rendering` (aspecto e limites aplicados)."""
    fig = ax.figure
    h = hashlib.blake2b(digest_size=20)
    h.update(VERSAO.encode())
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


def _guardar_memoria(chave: bytes, valor: tuple):
    with _trava:
        _cache_layout[chave] = valor
        _cache_layout.move_to_end(chave)
        while len(_cache_layout) > _CACHE_ITENS:
            _cache_layout.popitem(last=False)


def _ajustar(ax, textos: list[Text], obstaculos_x, obstaculos_y, params: dict, setas,
             so_cache: bool = False) -> dict[int, FancyArrowPatch] | None:
    """Ajuste automático de `textos`, ou o resultado guardado (memória ou disco) de uma chamada com as mesmas entradas.
    Devolve as setas criadas, pelo índice do texto. Com `so_cache`, não calcula: devolve None se não houver layout
    guardado (os textos ficam onde estão)."""
    ax.figure.draw_without_rendering()
    chave = _chave_layout(ax, textos, obstaculos_x, obstaculos_y, params, setas)
    with _trava:
        guardado = _cache_layout.get(chave)
        if guardado is not None:
            _cache_layout.move_to_end(chave)
    if guardado is None:
        guardado = _ler_disco(chave)
        if guardado is not None and len(guardado[0]) == len(textos):
            _guardar_memoria(chave, guardado)
        else:
            guardado = None
    if guardado is None:
        if so_cache:
            return None
        patches = ajustar_textos(textos, list(obstaculos_x), list(obstaculos_y), ax, arrowprops=setas, **params)
        indice = {id(t): i for i, t in enumerate(textos)}
        setas_criadas = {indice[id(p.patchA)]: p for p in patches}
        posicoes = tuple(tuple(map(float, t.get_position())) for t in textos)
        valor = (posicoes, tuple(sorted(setas_criadas)))
        _guardar_memoria(chave, valor)
        _gravar_disco(chave, valor)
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
               params: dict | None = None, automatico: bool | str = True) -> dict[str, Rotulo]:
    """Ajusta todos os rótulos e depois aplica os deslocamentos manuais. Devolve {id: Rotulo}.

    `automatico`: True (ajusta), False (não ajusta) ou "cache" (usa o layout guardado, se houver; senão deixa os
    rótulos nas posições de partida e marca `ax._rotulos_pendentes`, para a interface ajustar depois)."""
    deslocamentos = deslocamentos or {}
    params = dict(params or PARAMS_CATEGORIAS)
    setas = params.pop("arrowprops", None)
    ax._rotulos_pendentes = False
    if automatico and rotulos:
        params["iter_lim"] = limite_iteracoes(len(rotulos), params.get("iter_lim", 3000))
        setas_auto = _ajustar(ax, [r.texto for r in rotulos], obstaculos_x, obstaculos_y, params, setas,
                              so_cache=automatico == "cache")
        if setas_auto is None:
            ax._rotulos_pendentes = True
            setas_auto = {}
        for i, r in enumerate(rotulos):
            if i in setas_auto:
                if r.id in deslocamentos:
                    setas_auto[i].remove()
                else:
                    r.seta = setas_auto[i]
    for r in rotulos:
        if r.id in deslocamentos:
            dx, dy = deslocamentos[r.id]
            r.texto.set_position((r.x + dx, r.y + dy))
            if setas and (abs(dx) + abs(dy)) > 0:
                r.seta = ax.annotate("", xy=(r.x, r.y), xytext=(r.x + dx, r.y + dy), arrowprops=setas, zorder=2.5)
    return {r.id: r for r in rotulos}


def limpar_cache():
    """Esvazia o cache em memória (o do disco continua)."""
    with _trava:
        _cache_layout.clear()


def deslocamento_atual(rotulo: Rotulo) -> tuple[float, float]:
    """(dx, dy) do rótulo em relação ao seu ponto, para guardar no projeto depois de arrastado."""
    x, y = rotulo.texto.get_position()
    return float(x - rotulo.x), float(y - rotulo.y)
