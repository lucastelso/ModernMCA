"""Catalog of markers and the two predefined sets of styles.

Each marker of the catalog is a filled matplotlib shape or its hollow version (`<shape>_hollow`). The default styles
are assigned by legend group (by default, the variable itself), in alphabetical order of the groups, as in the thesis
figures; shape, colour, size and label can be changed per category.
"""
from __future__ import annotations

from math import lcm

import matplotlib as mpl
from matplotlib.colors import to_hex

SHAPES = ("o", "s", "^", "v", "<", ">", "D", "d", "p", "h", "H", "8", "P", "X", "*")
CATALOG: dict[str, dict] = {
    **{f: {"marker": f, "hollow": False} for f in SHAPES},
    **{f"{f}_hollow": {"marker": f, "hollow": True} for f in SHAPES},
}

PRESETS = {
    # tab10 and the shapes of `plot_coordinates` (cloud of categories of the thesis)
    "dissertation": {
        "markers": ["s", "^", "D", "v", "P", "X", "*", "<", ">"],
        "colors": [to_hex(c) for c in mpl.colormaps["tab10"].colors],
        "size": 220,
    },
    # greys, shapes and outline strokes of `plot_individuals`
    "gray": {
        "markers": ["o", "s", "^", "D", "v", "P"],
        "colors": ["#1F1F1F", "#6E6E6E", "#A8A8A8", "#4A4A4A", "#8C8C8C", "#C8C8C8"],
        "size": 220,
        "text": "#1F1F1F",  # of the labels: the light greys of the markers cannot be read
    },
}
CLUSTERS = {
    "markers": ["o", "s", "^", "D", "v", "P"],
    "grays": ["#1F1F1F", "#6E6E6E", "#A8A8A8", "#4A4A4A", "#8C8C8C", "#C8C8C8"],
    "strokes": ["-", "--", ":", "-.", "-", "--"],
}


def marker(code: str) -> tuple[str, bool]:
    """(matplotlib shape, hollow?) of a catalog code; unknown codes become a circle."""
    info = CATALOG.get(code, CATALOG["o"])
    return info["marker"], info["hollow"]


def styles_by_group(groups, preset: str = "dissertation") -> dict[str, dict]:
    """Default style of each legend group, assigned in alphabetical order of the groups. When every pair of shape and
    colour was used, they start again with hollow shapes. `text` is the colour of the labels."""
    p = PRESETS.get(preset, PRESETS["dissertation"])
    shapes, colors = p["markers"], p["colors"]
    pairs = lcm(len(shapes), len(colors))
    styles = {}
    for i, g in enumerate(sorted(set(groups), key=str)):
        color = colors[i % len(colors)]
        styles[g] = {"marker": shapes[i % len(shapes)] + ("_hollow" if i // pairs % 2 else ""), "color": color,
                     "size": p["size"], "text": p.get("text", color)}
    return styles
