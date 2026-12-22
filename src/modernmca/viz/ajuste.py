"""Motor do ajuste automático dos rótulos: adaptação do `adjust_text` do adjustText 1.4.0.

adjustText: MIT, © 2017 Ilya Flyamer (https://github.com/Phlya/adjustText). A função `_sobreposicoes` adapta
`overlap_intervals`, que o adjustText copiou do bioframe (MIT, © Open2C). Os textos das licenças estão em
`THIRD_PARTY_NOTICES.md`.

O algoritmo é o mesmo, passo a passo e com as mesmas operações de ponto flutuante, de modo que as posições finais são
**idênticas bit a bit** às do adjustText 1.4.0 (`tests/test_ajuste.py` confere isso em milhares de configurações e nas
figuras de exemplo). O que muda é só o custo de cada iteração e o número de iterações efetivamente calculadas:

* `_sobreposicoes` lê os pares de matrizes booleanas, na mesma ordem do original, sem `np.block` nem buscas;
* os pares que se sobrepõem em x e em y são os pares em y filtrados por uma matriz booleana das sobreposições em x
  (na ordem dos pares em y), em vez da comparação de todos com todos;
* `_remover_cruzamentos` testa todas as conexões de uma vez (como no original, as interseções são calculadas sobre as
  conexões do início do passo, e as trocas são aplicadas na mesma ordem);
* `_iterar` calcula as caixas expandidas uma vez e omite os ramos de `only_move` que não agem com "xy" (o padrão);
* **ciclo**: cada passo é função determinística das coordenadas (deslocamentos inteiros em pixels; o embaralhamento de
  rótulos coincidentes usa `default_rng(42)` novo a cada passo). Quando as coordenadas de um passo repetem, bit a bit,
  as de um passo anterior, o laço é periódico daí em diante, e o estado da última iteração é lido do histórico, sem
  calcular as demais. Se algum estado tivesse erro zero, o laço já teria parado antes.

Só os parâmetros usados pelo ModernMCA são aceitos; os demais ficam nos valores padrão do adjustText 1.4.0.
"""
from __future__ import annotations

import numpy as np
from matplotlib.patches import FancyArrowPatch

#: Versão do algoritmo (entra na chave do cache em disco dos layouts).
VERSAO = "adjustText-1.4.0/1"

_FORCE_PULL = (0.01, 0.01)
_FORCE_EXPLODE = (0.1, 0.5)
_PULL_THRESHOLD = 10
_MAX_MOVE = (10, 10)
_MIN_ARROW_LEN = 5


def _par(valor) -> tuple:
    return (valor, valor) if isinstance(valor, (int, float)) else valor


# ------------------------------------------------------------------------------------------------- sobreposições
def _sobreposicoes(starts1, ends1, starts2, ends2) -> np.ndarray:
    """Pares (i, j) de intervalos que se sobrepõem, na mesma ordem do `overlap_intervals` do bioframe.

    O original ordena os dois conjuntos por (início, fim) e devolve primeiro os pares com início1 ≤ início2 < fim1
    (pelo i ordenado e depois pelo j ordenado), depois os pares com início2 < início1 < fim2 (pelo j e depois pelo i).
    Aqui as duas condições são calculadas em matrizes booleanas e lidas na mesma ordem."""
    o1 = np.lexsort([ends1, starts1])
    o2 = np.lexsort([ends2, starts2])
    s1, e1 = starts1[o1], ends1[o1]
    s2, e2 = starts2[o2], ends2[o2]
    ia, ja = np.nonzero((s1[:, None] <= s2[None, :]) & (s2[None, :] < e1[:, None]))
    jb, ib = np.nonzero((s2[:, None] < s1[None, :]) & (s1[None, :] < e2[:, None]))
    return np.stack([np.concatenate([o1[ia], o1[ib]]), np.concatenate([o2[ja], o2[jb]])], axis=1)


def _cruza(starts1, ends1, starts2, ends2) -> np.ndarray:
    """Matriz booleana: [i, j] é verdadeiro se o par (i, j) sai de `_sobreposicoes` (sem a ordem)."""
    return (((starts1[:, None] <= starts2[None, :]) & (starts2[None, :] < ends1[:, None]))
            | ((starts2[None, :] < starts1[:, None]) & (starts1[:, None] < ends2[None, :])))


def _em_x_e_y(em_y: np.ndarray, em_x: np.ndarray) -> np.ndarray:
    """Os pares de `em_y` que se sobrepõem também em x (matriz `em_x`), na ordem de `em_y`."""
    return em_y[em_x[em_y[:, 0], em_y[:, 1]]]


def _desloc_textos(coords):
    N = coords.shape[0]
    em_x = _cruza(coords[:, 0], coords[:, 1], coords[:, 0], coords[:, 1])
    em_y = _sobreposicoes(coords[:, 2], coords[:, 3], coords[:, 2], coords[:, 3])
    em_y = em_y[em_y[:, 0] != em_y[:, 1]]
    pares = _em_x_e_y(em_y, em_x)
    if len(pares) == 0:
        return np.zeros((N)), np.zeros((N))
    diff = coords[pares[:, 1]] - coords[pares[:, 0]]
    xs = np.where(np.abs(diff[:, 0]) < np.abs(diff[:, 1]), diff[:, 0], diff[:, 1])
    ys = np.where(np.abs(diff[:, 2]) < np.abs(diff[:, 3]), diff[:, 2], diff[:, 3])
    return np.bincount(pares[:, 0], xs, minlength=N), np.bincount(pares[:, 0], ys, minlength=N)


def _desloc_estaticos(coords, estaticos):
    N = coords.shape[0]
    em_x = _cruza(coords[:, 0], coords[:, 1], estaticos[:, 0], estaticos[:, 1])
    em_y = _sobreposicoes(coords[:, 2], coords[:, 3], estaticos[:, 2], estaticos[:, 3])
    pares = _em_x_e_y(em_y, em_x)
    if len(pares) == 0:
        return np.zeros((N)), np.zeros((N))
    diff_x = coords[pares[:, 0], :2] - estaticos[pares[:, 1], -3::-1]
    diff_y = coords[pares[:, 0], 2:] - estaticos[pares[:, 1], -1:-3:-1]
    xs = np.where(np.abs(diff_x[:, 0]) < np.abs(diff_x[:, 1]), diff_x[:, 0], diff_x[:, 1])
    ys = np.where(np.abs(diff_y[:, 0]) < np.abs(diff_y[:, 1]), diff_y[:, 0], diff_y[:, 1])
    return np.bincount(pares[:, 0], xs, minlength=N), np.bincount(pares[:, 0], ys, minlength=N)


# ------------------------------------------------------------------------------------------------- passos
def _expandir(coords, fx, fy):
    meio_x = np.mean(coords[:, :2], axis=1)
    meio_y = np.mean(coords[:, 2:], axis=1)
    x = np.subtract(coords[:, :2], meio_x[:, np.newaxis]) * fx + meio_x[:, np.newaxis]
    y = np.subtract(coords[:, 2:], meio_y[:, np.newaxis]) * fy + meio_y[:, np.newaxis]
    return np.hstack([x, y])


def _aplicar(coords, dx, dy):
    coords[:, :2] = np.subtract(coords[:, :2], dx[:, np.newaxis])
    coords[:, 2:] = np.subtract(coords[:, 2:], dy[:, np.newaxis])
    return coords


def _dentro(coords, caixa):
    xmin, xmax, ymin, ymax = caixa
    dx, dy = np.zeros((coords.shape[0])), np.zeros((coords.shape[0]))
    dx[coords[:, 0] < xmin] = (xmin - coords[:, 0])[coords[:, 0] < xmin]
    dx[coords[:, 1] > xmax] = (xmax - coords[:, 1])[coords[:, 1] > xmax]
    dy[coords[:, 2] < ymin] = (ymin - coords[:, 2])[coords[:, 2] < ymin]
    dy[coords[:, 3] > ymax] = (ymax - coords[:, 3])[coords[:, 3] > ymax]
    return _aplicar(coords, -dx, -dy)


def _separar_coincidentes(coords):
    """`random_shifts` com only_move "xy": rótulos com o mesmo centro recebem um empurrão de `default_rng(42)`."""
    meios = np.hstack([np.mean(coords[:, :2], axis=1)[:, np.newaxis],
                       np.mean(coords[:, 2:], axis=1)[:, np.newaxis]])
    # caminho rápido exato: sem centros repetidos (bit a bit, com -0,0 = 0,0), nada muda
    if len({linha.tobytes() for linha in meios + 0.0}) == len(meios):
        return coords
    unicos, contagem = np.unique(meios, axis=0, return_counts=True)
    repetidos = unicos[contagem > 1]
    if len(repetidos) == 0:
        return coords
    rng = np.random.default_rng(42)
    for grupo in repetidos:
        for idx in np.argwhere(np.all(meios == grupo, axis=1)).flatten():
            desloc = (rng.random(2) - 0.5) * 2
            coords[idx] += np.asarray([desloc[0], desloc[0], desloc[1], desloc[1]])
    return coords


def _puxar(coords, alvos):
    dx = np.max(np.subtract(alvos[:, 0][:, np.newaxis], coords[:, :2]), axis=1)
    dy = np.max(np.subtract(alvos[:, 1][:, np.newaxis], coords[:, 2:]), axis=1)
    return dx, dy


def _iterar(coords, alvos, estaticos, force_text, force_static, expand, caixa):
    """Um passo do `iterate` do adjustText 1.4.0 (only_move "xy", forças de atração e limites padrão)."""
    coords = _separar_coincidentes(coords)
    expandidas = _expandir(coords, expand[0], expand[1])
    tx, ty = _desloc_textos(expandidas)
    if estaticos.shape[0] > 0:
        sx, sy = _desloc_estaticos(expandidas, estaticos)
    else:
        sx, sy = np.zeros((1)), np.zeros((1))
    erro_x = np.abs(tx) + np.abs(sx)
    erro_y = np.abs(ty) + np.abs(sy)
    erro = np.sum(np.append(erro_x, erro_y))
    px, py = _puxar(coords, alvos)
    px[np.abs(px) < _PULL_THRESHOLD] = 0
    py[np.abs(py) < _PULL_THRESHOLD] = 0
    tx *= force_text[0]
    ty *= force_text[1]
    sx *= force_static[0]
    sy *= force_static[1]
    px *= -_FORCE_PULL[0]
    py *= -_FORCE_PULL[1]
    px[erro_x != 0] = 0
    py[erro_y != 0] = 0
    dx = tx + sx + px
    dy = ty + sy + py
    dx = np.clip(np.sign(dx) * np.ceil(np.abs(dx)), -_MAX_MOVE[0], _MAX_MOVE[0])
    dy = np.clip(np.sign(dy) * np.ceil(np.abs(dy)), -_MAX_MOVE[1], _MAX_MOVE[1])
    coords = _aplicar(coords, dx, dy)
    if caixa:
        coords = _dentro(coords, caixa)
    return coords, erro


def _remover_cruzamentos(coords, alvos):
    """`remove_crossings`: troca as posições de dois rótulos cujas conexões com os pontos se cruzam."""
    c = np.hstack([np.mean(coords[:, :2], axis=1)[:, np.newaxis], np.mean(coords[:, 2:], axis=1)[:, np.newaxis],
                   alvos])
    n = len(c)
    if n < 2:
        return coords
    i, j = np.tril_indices(n, -1)  # (1,0), (2,0), (2,1), ...: a ordem dos dois laços do original
    x1, y1, x2, y2 = c[i].T
    x3, y3, x4, y4 = c[j].T
    with np.errstate(divide="ignore", invalid="ignore"):
        den = (y4 - y3) * (x2 - x1) - (x4 - x3) * (y2 - y1)
        ua = ((x4 - x3) * (y1 - y3) - (y4 - y3) * (x1 - x3)) / den
        ub = ((x2 - x1) * (y1 - y3) - (y2 - y1) * (x1 - x3)) / den
    cruzam = (den != 0) & ~((ua < 0) | (ua > 1)) & ~((ub < 0) | (ub > 1))
    for k in np.flatnonzero(cruzam):
        a, b = i[k], j[k]
        coords[a], coords[b] = coords[b].copy(), coords[a].copy()
    return coords


def _explodir(coords, estaticos, raio):
    from scipy.spatial import KDTree

    N = coords.shape[0]
    x = coords[:, [0, 1]].mean(axis=1)
    y = coords[:, [2, 3]].mean(axis=1)
    pontos = np.vstack([x, y]).T
    if estaticos.shape[0] > 0:
        ex = np.mean(estaticos[:, [0, 1]], axis=1)
        ey = np.mean(estaticos[:, [2, 3]], axis=1)
        pontos = np.vstack([pontos, np.vstack([ex, ey]).T])
    pares = KDTree(pontos).query_pairs(raio, output_type="ndarray")
    pares = pares[pares[:, 0] < N]
    pares = pares[pares[:, 0] != pares[:, 1]]
    diff = pontos[pares[:, 0]] - pontos[pares[:, 1]]
    dx = np.clip(np.bincount(pares[:, 0], diff[:, 0], minlength=N), -_MAX_MOVE[0], _MAX_MOVE[0])
    dy = np.clip(np.bincount(pares[:, 0], diff[:, 1], minlength=N), -_MAX_MOVE[1], _MAX_MOVE[1])
    return dx, dy


# ------------------------------------------------------------------------------------------------- laço
def coordenadas_iniciais(textos, ax) -> np.ndarray:
    """Caixas dos textos em pixels: (xmin, xmax, ymin, ymax) por linha, como `get_2d_coordinates`."""
    r = ax.figure.canvas.get_renderer()
    caixas = [t.get_window_extent(r).expanded(1.0, 1.0) for t in textos]
    xs = [(ax.convert_xunits(b.xmin), ax.convert_yunits(b.xmax)) for b in caixas]
    ys = [(ax.convert_xunits(b.ymin), ax.convert_yunits(b.ymax)) for b in caixas]
    return np.hstack([np.array(xs), np.array(ys)])


def laco(coords, alvos, estaticos, *, force_text, force_static, expand, caixa, iter_lim: int) -> np.ndarray:
    """Explosão inicial e laço de iterações (com o atalho dos ciclos). Devolve as caixas finais, em pixels."""
    raio = max((coords[:, 1] - coords[:, 0]).mean(), (coords[:, 3] - coords[:, 2]).mean())
    if raio > 0 and np.any(np.asarray(_FORCE_EXPLODE) > 0):
        ex, ey = _explodir(coords, estaticos, raio)
        coords = _aplicar(coords, -ex * _FORCE_EXPLODE[0], -ey * _FORCE_EXPLODE[1])
    historico = [coords.copy()]
    vistos = {coords.tobytes(): 0}
    passo = 0
    erro = np.inf
    while erro > 0:
        coords, erro = _iterar(coords, alvos, estaticos, force_text, force_static, expand, caixa)
        coords = _remover_cruzamentos(coords, alvos)
        passo += 1
        if passo == iter_lim:
            break
        chave = coords.tobytes()
        anterior = vistos.get(chave)
        if anterior is not None and erro > 0:
            periodo = passo - anterior
            return historico[anterior + (iter_lim - anterior) % periodo].copy()
        vistos[chave] = passo
        historico.append(coords.copy())
    return coords


def ajustar_textos(textos, x, y, ax, *, expand=(1.05, 1.2), force_text=(0.1, 0.2), force_static=(0.1, 0.2),
                   iter_lim: int = 3000, arrowprops: dict | None = None) -> list:
    """Equivalente a `adjustText.adjust_text(textos, x=x, y=y, ax=ax, expand=..., force_text=..., force_static=...,
    iter_lim=..., arrowprops=...)`, com os demais parâmetros no padrão. Move os textos e devolve as setas criadas."""
    if not textos:
        return []
    ax.figure.draw_without_rendering()
    transform = textos[0].get_transform()
    coords = coordenadas_iniciais(textos, ax)
    originais = [t.get_unitless_position() for t in textos]
    originais_px = transform.transform(originais)
    alvos = transform.transform(originais)
    if x is not None and y is not None:
        pontos = transform.transform(np.vstack([x, y]).T)
    else:
        pontos = np.empty((0, 2))
    pontos = np.vstack([pontos, originais_px])  # avoid_self
    estaticos = np.vstack([pontos[:, [0, 0, 1, 1]], np.empty((0, 4))])
    caixa = ax.patch.get_extents()
    caixa = caixa.xmin, caixa.xmax, caixa.ymin, caixa.ymax
    coords = laco(coords, alvos, estaticos, force_text=_par(force_text), force_static=_par(force_static),
                  expand=expand, caixa=caixa, iter_lim=int(iter_lim))

    xdist = np.min(np.abs(np.subtract(coords[:, :2], alvos[:, 0][:, np.newaxis])), axis=1)
    ydist = np.min(np.abs(np.subtract(coords[:, 2:], alvos[:, 1][:, np.newaxis])), axis=1)
    dist = np.max(np.vstack([xdist, ydist]), axis=0)
    conexoes = np.hstack([np.mean(coords[:, :2], axis=1)[:, np.newaxis],
                          np.mean(coords[:, 2:], axis=1)[:, np.newaxis], alvos])
    convertidas = np.empty_like(conexoes)
    convertidas[:, :2] = transform.inverted().transform(conexoes[:, :2])
    convertidas[:, 2:] = transform.inverted().transform(conexoes[:, 2:])
    setas = []
    for i, texto in enumerate(textos):
        meio, alvo = convertidas[i, :2], convertidas[i, 2:]
        texto.set_verticalalignment("center")
        texto.set_horizontalalignment("center")
        texto.set_position(meio)
        if arrowprops and dist[i] >= _MIN_ARROW_LEN:
            seta = FancyArrowPatch(posA=meio, posB=alvo, patchA=texto, transform=transform, **arrowprops)
            ax.add_patch(seta)
            setas.append(seta)
    return setas
