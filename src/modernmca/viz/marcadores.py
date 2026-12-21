"""Catálogo de marcadores e os dois conjuntos de estilos pré-definidos.

Cada marcador do catálogo é uma forma preenchida do matplotlib ou a sua versão vazada (`<forma>_vazado`).
Os estilos padrão são atribuídos por grupo de legenda (por padrão, a própria variável), em ordem alfabética dos
grupos, como nas figuras da dissertação; forma, cor, tamanho e rótulo podem ser trocados por categoria.
"""
from __future__ import annotations

import matplotlib as mpl
from matplotlib.colors import to_hex

FORMAS = ("o", "s", "^", "v", "<", ">", "D", "d", "p", "h", "H", "8", "P", "X", "*")
CATALOGO: dict[str, dict] = {
    **{f: {"marker": f, "vazado": False} for f in FORMAS},
    **{f"{f}_vazado": {"marker": f, "vazado": True} for f in FORMAS},
}

PRESETS = {
    # tab10 e as formas de `plot_coordinates` (nuvem das categorias da dissertação)
    "dissertacao": {
        "marcadores": ["s", "^", "D", "v", "P", "X", "*", "<", ">"],
        "cores": [to_hex(c) for c in mpl.colormaps["tab10"].colors],
        "tamanho": 220,
    },
    # cinzas, formas e traços de contorno de `plot_individuals`
    "cinza": {
        "marcadores": ["o", "s", "^", "D", "v", "P"],
        "cores": ["#1F1F1F", "#6E6E6E", "#A8A8A8", "#4A4A4A", "#8C8C8C", "#C8C8C8"],
        "tamanho": 220,
    },
}
CLASSES = {
    "marcadores": ["o", "s", "^", "D", "v", "P"],
    "cinzas": ["#1F1F1F", "#6E6E6E", "#A8A8A8", "#4A4A4A", "#8C8C8C", "#C8C8C8"],
    "tracos": ["-", "--", ":", "-.", "-", "--"],
}


def marcador(codigo: str) -> tuple[str, bool]:
    """(forma do matplotlib, vazado?) de um código do catálogo; códigos desconhecidos viram círculo."""
    info = CATALOGO.get(codigo, CATALOGO["o"])
    return info["marker"], info["vazado"]


def estilos_por_grupo(grupos, preset: str = "dissertacao") -> dict[str, dict]:
    """Estilo padrão de cada grupo de legenda, atribuído na ordem alfabética dos grupos."""
    p = PRESETS.get(preset, PRESETS["dissertacao"])
    return {g: {"marcador": p["marcadores"][i % len(p["marcadores"])], "cor": p["cores"][i % len(p["cores"])],
                "tamanho": p["tamanho"]}
            for i, g in enumerate(sorted(set(grupos), key=str))}
