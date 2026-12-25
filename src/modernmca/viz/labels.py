"""Label placement: automatic adjustment with the markers as obstacles, plus manual offsets.

The adjustment uses the engine in `viz.adjust`, an adaptation of adjustText 1.4.0 that gives the same positions, bit
for bit, in less time. Each label has an identifier (the category or the individual). The adjustment places **every**
label, ignoring the manual offsets; then a label with a stored offset (`offsets[id] = (dx, dy)`, in data units, from
the point) goes where the user put it. So dragging a label does not move the others, and the figure comes out the
same in the GUI, in the export and on the command line.

The result of the adjustment (final position of each label and which ones get an arrow) is kept in an in-memory
cache, keyed on the inputs of the adjustment: texts and their properties, positions, obstacles, axes transform and
parameters. The adjustment is deterministic, so reusing the result gives the same figure, and redrawing after
dragging a label, changing a colour or switching tabs is instant.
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

from .adjust import VERSION, adjust_texts

PARAMS_CATEGORIES = dict(expand=(1.3, 2.4), force_static=(0.4, 0.8), force_text=(0.3, 0.8), iter_lim=3000,
                         arrowprops=dict(arrowstyle="-", color="#555555", lw=0.8, alpha=0.7))
PARAMS_INDIVIDUALS = dict(expand=(1.15, 1.9), force_static=(0.25, 0.6), force_text=(0.3, 0.8), iter_lim=3000,
                         arrowprops=dict(arrowstyle="-", color="#777777", lw=0.6))


def iteration_limit(n_labels: int, base: int = 3000) -> int:
    """Adjustment iterations: the 3000 of the thesis figures up to 40 labels; fewer above that (the cost of each
    iteration grows with the square of the number of labels). A deterministic limit, so the figure always comes out
    the same."""
    if n_labels <= 40:
        return base
    if n_labels <= 100:
        return min(base, 500)
    return min(base, 200)


_CACHE_ITEMS = 64
_cache_layout: OrderedDict[bytes, tuple] = OrderedDict()
_lock = threading.Lock()


@dataclass
class Label:
    id: str
    x: float
    y: float
    text: Text
    arrow: object = None  # the arrow joining the label to its point (automatic or from the manual offset), if any


# ----------------------------------------------------------------------------------------------- disk cache
# The layouts are also kept on disk (one JSON per layout, only positions and indices: no text), so that reopening a
# project or exporting does not redo the adjustment. "default" uses the system's cache folder; None turns it off.
_cache_folder: object = "default"
_MAX_FILES = 2000
_writes = 0


def set_cache_folder(folder):
    """Folder of the layout disk cache (None turns it off; "default", the system's cache folder)."""
    global _cache_folder
    _cache_folder = folder


def folder_cache():
    from pathlib import Path

    if _cache_folder is None:
        return None
    if _cache_folder != "default":
        return Path(_cache_folder)
    if os.environ.get("MODERNMCA_CACHE"):
        value = os.environ["MODERNMCA_CACHE"]
        return None if value in ("0", "nao", "no", "off") else Path(value)
    if sys.platform.startswith("win"):
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")) / "ModernMCA" / "cache"
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Caches" / "ModernMCA"
    else:
        base = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "ModernMCA"
    return base


def _cache_file(key: bytes):
    folder = folder_cache()
    return None if folder is None else folder / "labels" / f"{key.hex()}.json"


def _read_disk(key: bytes):
    file = _cache_file(key)
    if file is None or not file.exists():
        return None
    try:
        data = json.loads(file.read_text(encoding="utf-8"))
        return tuple(tuple(map(float, p)) for p in data["positions"]), tuple(int(i) for i in data["arrows"])
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _write_disk(key: bytes, value: tuple):
    global _writes
    file = _cache_file(key)
    if file is None:
        return
    try:
        file.parent.mkdir(parents=True, exist_ok=True)
        temporary = file.with_suffix(".tmp")
        temporary.write_text(json.dumps({"positions": value[0], "arrows": value[1]}), encoding="utf-8")
        os.replace(temporary, file)
        _writes += 1
        if _writes % 50 == 1:
            files = sorted(file.parent.glob("*.json"), key=lambda a: a.stat().st_mtime)
            for old in files[: max(0, len(files) - _MAX_FILES)]:
                old.unlink(missing_ok=True)
    except OSError:
        pass


def _layout_key(ax, texts: list[Text], obstacles_x, obstacles_y, params: dict, arrows) -> bytes:
    """Hash of the inputs of the adjustment. Call it after `draw_without_rendering` (aspect and limits applied)."""
    fig = ax.figure
    h = hashlib.blake2b(digest_size=20)
    h.update(VERSION.encode())
    h.update(repr((fig.dpi, tuple(fig.get_size_inches()), ax.get_xlim(), ax.get_ylim(), ax.get_xscale(),
                   ax.get_yscale(), tuple(ax.patch.get_extents().bounds), sorted(params.items()),
                   sorted((arrows or {}).items()))).encode())
    h.update(np.ascontiguousarray(ax.transData.get_affine().get_matrix(), dtype=float).tobytes())
    for t in texts:
        fp = t.get_fontproperties()
        h.update(repr((t.get_text(), tuple(t.get_unitless_position()), fp.get_family(), fp.get_style(),
                       fp.get_variant(), fp.get_weight(), fp.get_stretch(), fp.get_size_in_points(), fp.get_file(),
                       fp.get_math_fontfamily(), t.get_rotation(), t.get_horizontalalignment(),
                       t.get_verticalalignment(), t.get_linespacing(), t.get_wrap(), t.get_usetex())).encode())
    h.update(np.asarray(list(obstacles_x), dtype=float).tobytes())
    h.update(np.asarray(list(obstacles_y), dtype=float).tobytes())
    return h.digest()


def _store_in_memory(key: bytes, value: tuple):
    with _lock:
        _cache_layout[key] = value
        _cache_layout.move_to_end(key)
        while len(_cache_layout) > _CACHE_ITEMS:
            _cache_layout.popitem(last=False)


def _adjust(ax, texts: list[Text], obstacles_x, obstacles_y, params: dict, arrows,
             only_cache: bool = False, watch=None) -> dict[int, FancyArrowPatch] | None:
    """Automatic adjustment of `texts`, or the stored result (memory or disk) of a call with the same inputs.
    Returns the arrows created, by text index. With `only_cache`, it does not compute: it returns None if there is
    no stored layout (the texts stay where they are)."""
    ax.figure.draw_without_rendering()
    key = _layout_key(ax, texts, obstacles_x, obstacles_y, params, arrows)
    with _lock:
        stored = _cache_layout.get(key)
        if stored is not None:
            _cache_layout.move_to_end(key)
    if stored is None:
        stored = _read_disk(key)
        if stored is not None and len(stored[0]) == len(texts):
            _store_in_memory(key, stored)
        else:
            stored = None
    if stored is None:
        if only_cache:
            return None
        watched = {"watch": watch} if watch is not None else {}
        patches = adjust_texts(texts, list(obstacles_x), list(obstacles_y), ax, arrowprops=arrows, **params, **watched)
        index = {id(t): i for i, t in enumerate(texts)}
        arrows_created = {index[id(p.patchA)]: p for p in patches}
        positions = tuple(tuple(map(float, t.get_position())) for t in texts)
        value = (positions, tuple(sorted(arrows_created)))
        _store_in_memory(key, value)
        _write_disk(key, value)
        return arrows_created
    positions, with_arrow = stored
    # The same operations as at the end of adjust_text: target = original position there and back through the transform.
    transform = texts[0].get_transform()
    original = [t.get_unitless_position() for t in texts]
    targets = transform.inverted().transform(transform.transform(original))
    arrows_created = {}
    for t, position in zip(texts, positions):
        t.set_verticalalignment("center")
        t.set_horizontalalignment("center")
        t.set_position(position)
    for i in with_arrow:
        arrow = FancyArrowPatch(posA=positions[i], posB=targets[i], patchA=texts[i], transform=transform, **arrows)
        ax.add_patch(arrow)
        arrows_created[i] = arrow
    return arrows_created


def place(ax, labels: list[Label], obstacles_x, obstacles_y, offsets: dict | None = None,
               params: dict | None = None, automatic: bool | str = True, watch=None) -> dict[str, Label]:
    """Adjusts every label and then applies the manual offsets. Returns {id: Label}.

    `automatic`: True (adjusts), False (does not adjust) or "cache" (uses the stored layout, if any; otherwise leaves
    the labels at their starting positions and sets `ax._pending_labels`, for the GUI to adjust later).
    `watch()` is called at each step of the adjustment, that can take some seconds: an exception that it raises stops
    it, and nothing is stored."""
    offsets = offsets or {}
    params = dict(params or PARAMS_CATEGORIES)
    arrows = params.pop("arrowprops", None)
    ax._pending_labels = False
    if automatic and labels:
        params["iter_lim"] = iteration_limit(len(labels), params.get("iter_lim", 3000))
        arrows_auto = _adjust(ax, [r.text for r in labels], obstacles_x, obstacles_y, params, arrows,
                              only_cache=automatic == "cache", watch=watch)
        if arrows_auto is None:
            ax._pending_labels = True
            arrows_auto = {}
        for i, r in enumerate(labels):
            if i in arrows_auto:
                if r.id in offsets:
                    arrows_auto[i].remove()
                else:
                    r.arrow = arrows_auto[i]
    for r in labels:
        if r.id in offsets:
            dx, dy = offsets[r.id]
            r.text.set_position((r.x + dx, r.y + dy))
            if arrows and (abs(dx) + abs(dy)) > 0:
                r.arrow = ax.annotate("", xy=(r.x, r.y), xytext=(r.x + dx, r.y + dy), arrowprops=arrows, zorder=2.5)
    return {r.id: r for r in labels}


def clear_cache():
    """Empties the in-memory cache (the disk one stays)."""
    with _lock:
        _cache_layout.clear()


def current_offset(label: Label) -> tuple[float, float]:
    """(dx, dy) of the label relative to its point, to store in the project after it was dragged."""
    x, y = label.text.get_position()
    return float(x - label.x), float(y - label.y)
