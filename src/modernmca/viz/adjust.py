"""Engine of the automatic label adjustment: an adaptation of `adjust_text` from adjustText 1.4.0.

adjustText: MIT, © 2017 Ilya Flyamer (https://github.com/Phlya/adjustText). The function `_overlaps` adapts
`overlap_intervals`, which adjustText copied from bioframe (MIT, © Open2C). The license texts are in
`THIRD_PARTY_NOTICES.md`.

The algorithm is the same, step by step and with the same floating-point operations, so the final positions are
**bit-identical** to adjustText 1.4.0's (`tests/test_adjust.py` checks this on thousands of configurations and on the
example figures). Only the cost of each iteration and the number of iterations actually computed change:

* `_overlaps` reads the pairs from boolean matrices, in the original order, without `np.block` or searches;
* the pairs that overlap in x and in y are the pairs in y filtered by a boolean matrix of the overlaps in x (in the
  order of the pairs in y), instead of comparing everything with everything;
* `_remove_crossings` tests every connection at once (as in the original, the intersections are computed on the
  connections at the start of the step, and the swaps are applied in the same order);
* `_iterate` computes the expanded boxes once and skips the `only_move` branches that do nothing with "xy" (the
  default);
* **cycle**: each step is a deterministic function of the coordinates (integer pixel shifts; the shuffling of
  coincident labels uses a new `default_rng(42)` at each step). When the coordinates of a step repeat, bit for bit,
  those of an earlier step, the loop is periodic from then on, and the state of the last iteration is read from the
  history, without computing the others. If some state had zero error, the loop would have stopped before.

Only the parameters used by ModernMCA are accepted; the others stay at adjustText 1.4.0's defaults.
"""
from __future__ import annotations

import numpy as np
from matplotlib.patches import FancyArrowPatch

#: Version of the algorithm (part of the key of the layout disk cache).
VERSION = "adjustText-1.4.0/1"

_FORCE_PULL = (0.01, 0.01)
_FORCE_EXPLODE = (0.1, 0.5)
_PULL_THRESHOLD = 10
_MAX_MOVE = (10, 10)
_MIN_ARROW_LEN = 5


def _pair(value) -> tuple:
    return (value, value) if isinstance(value, (int, float)) else value


# ------------------------------------------------------------------------------------------------- overlaps
def _overlaps(starts1, ends1, starts2, ends2) -> np.ndarray:
    """Pairs (i, j) of overlapping intervals, in the same order as bioframe's `overlap_intervals`.

    The original sorts both sets by (start, end) and returns first the pairs with start1 ≤ start2 < end1 (by sorted
    i, then by sorted j), then the pairs with start2 < start1 < end2 (by j, then by i). Here both conditions are
    computed as boolean matrices and read in the same order."""
    o1 = np.lexsort([ends1, starts1])
    o2 = np.lexsort([ends2, starts2])
    s1, e1 = starts1[o1], ends1[o1]
    s2, e2 = starts2[o2], ends2[o2]
    ia, already = np.nonzero((s1[:, None] <= s2[None, :]) & (s2[None, :] < e1[:, None]))
    jb, ib = np.nonzero((s2[:, None] < s1[None, :]) & (s1[None, :] < e2[:, None]))
    return np.stack([np.concatenate([o1[ia], o1[ib]]), np.concatenate([o2[already], o2[jb]])], axis=1)


def _crosses(starts1, ends1, starts2, ends2) -> np.ndarray:
    """Boolean matrix: [i, j] is true if the pair (i, j) comes out of `_overlaps` (without the order)."""
    return (((starts1[:, None] <= starts2[None, :]) & (starts2[None, :] < ends1[:, None]))
            | ((starts2[None, :] < starts1[:, None]) & (starts1[:, None] < ends2[None, :])))


def _in_x_and_y(in_y: np.ndarray, in_x: np.ndarray) -> np.ndarray:
    """The pairs of `in_y` that also overlap in x (matrix `in_x`), in the order of `in_y`."""
    return in_y[in_x[in_y[:, 0], in_y[:, 1]]]


def _text_offsets(coords):
    N = coords.shape[0]
    in_x = _crosses(coords[:, 0], coords[:, 1], coords[:, 0], coords[:, 1])
    in_y = _overlaps(coords[:, 2], coords[:, 3], coords[:, 2], coords[:, 3])
    in_y = in_y[in_y[:, 0] != in_y[:, 1]]
    pairs = _in_x_and_y(in_y, in_x)
    if len(pairs) == 0:
        return np.zeros((N)), np.zeros((N))
    diff = coords[pairs[:, 1]] - coords[pairs[:, 0]]
    xs = np.where(np.abs(diff[:, 0]) < np.abs(diff[:, 1]), diff[:, 0], diff[:, 1])
    ys = np.where(np.abs(diff[:, 2]) < np.abs(diff[:, 3]), diff[:, 2], diff[:, 3])
    return np.bincount(pairs[:, 0], xs, minlength=N), np.bincount(pairs[:, 0], ys, minlength=N)


def _static_offsets(coords, static):
    N = coords.shape[0]
    in_x = _crosses(coords[:, 0], coords[:, 1], static[:, 0], static[:, 1])
    in_y = _overlaps(coords[:, 2], coords[:, 3], static[:, 2], static[:, 3])
    pairs = _in_x_and_y(in_y, in_x)
    if len(pairs) == 0:
        return np.zeros((N)), np.zeros((N))
    diff_x = coords[pairs[:, 0], :2] - static[pairs[:, 1], -3::-1]
    diff_y = coords[pairs[:, 0], 2:] - static[pairs[:, 1], -1:-3:-1]
    xs = np.where(np.abs(diff_x[:, 0]) < np.abs(diff_x[:, 1]), diff_x[:, 0], diff_x[:, 1])
    ys = np.where(np.abs(diff_y[:, 0]) < np.abs(diff_y[:, 1]), diff_y[:, 0], diff_y[:, 1])
    return np.bincount(pairs[:, 0], xs, minlength=N), np.bincount(pairs[:, 0], ys, minlength=N)


# -------------------------------------------------------------------------------------------------- steps
def _expand(coords, fx, fy):
    mid_x = np.mean(coords[:, :2], axis=1)
    mid_y = np.mean(coords[:, 2:], axis=1)
    x = np.subtract(coords[:, :2], mid_x[:, np.newaxis]) * fx + mid_x[:, np.newaxis]
    y = np.subtract(coords[:, 2:], mid_y[:, np.newaxis]) * fy + mid_y[:, np.newaxis]
    return np.hstack([x, y])


def _apply(coords, dx, dy):
    coords[:, :2] = np.subtract(coords[:, :2], dx[:, np.newaxis])
    coords[:, 2:] = np.subtract(coords[:, 2:], dy[:, np.newaxis])
    return coords


def _inside(coords, box):
    xmin, xmax, ymin, ymax = box
    dx, dy = np.zeros((coords.shape[0])), np.zeros((coords.shape[0]))
    dx[coords[:, 0] < xmin] = (xmin - coords[:, 0])[coords[:, 0] < xmin]
    dx[coords[:, 1] > xmax] = (xmax - coords[:, 1])[coords[:, 1] > xmax]
    dy[coords[:, 2] < ymin] = (ymin - coords[:, 2])[coords[:, 2] < ymin]
    dy[coords[:, 3] > ymax] = (ymax - coords[:, 3])[coords[:, 3] > ymax]
    return _apply(coords, -dx, -dy)


def _split_coincident(coords):
    """`random_shifts` with only_move "xy": labels with the same centre get a push from `default_rng(42)`."""
    mids = np.hstack([np.mean(coords[:, :2], axis=1)[:, np.newaxis],
                       np.mean(coords[:, 2:], axis=1)[:, np.newaxis]])
    # exact fast path: without repeated centres (bit for bit, with -0.0 = 0.0), nothing changes
    if len({row.tobytes() for row in mids + 0.0}) == len(mids):
        return coords
    unique, count = np.unique(mids, axis=0, return_counts=True)
    repeated = unique[count > 1]
    if len(repeated) == 0:
        return coords
    rng = np.random.default_rng(42)
    for group in repeated:
        for idx in np.argwhere(np.all(mids == group, axis=1)).flatten():
            offset = (rng.random(2) - 0.5) * 2
            coords[idx] += np.asarray([offset[0], offset[0], offset[1], offset[1]])
    return coords


def _pull(coords, targets):
    dx = np.max(np.subtract(targets[:, 0][:, np.newaxis], coords[:, :2]), axis=1)
    dy = np.max(np.subtract(targets[:, 1][:, np.newaxis], coords[:, 2:]), axis=1)
    return dx, dy


def _iterate(coords, targets, static, force_text, force_static, expand, box):
    """One step of adjustText 1.4.0's `iterate` (only_move "xy", attraction forces and default limits)."""
    coords = _split_coincident(coords)
    expanded = _expand(coords, expand[0], expand[1])
    tx, ty = _text_offsets(expanded)
    if static.shape[0] > 0:
        sx, sy = _static_offsets(expanded, static)
    else:
        sx, sy = np.zeros((1)), np.zeros((1))
    error_x = np.abs(tx) + np.abs(sx)
    error_y = np.abs(ty) + np.abs(sy)
    error = np.sum(np.append(error_x, error_y))
    px, py = _pull(coords, targets)
    px[np.abs(px) < _PULL_THRESHOLD] = 0
    py[np.abs(py) < _PULL_THRESHOLD] = 0
    tx *= force_text[0]
    ty *= force_text[1]
    sx *= force_static[0]
    sy *= force_static[1]
    px *= -_FORCE_PULL[0]
    py *= -_FORCE_PULL[1]
    px[error_x != 0] = 0
    py[error_y != 0] = 0
    dx = tx + sx + px
    dy = ty + sy + py
    dx = np.clip(np.sign(dx) * np.ceil(np.abs(dx)), -_MAX_MOVE[0], _MAX_MOVE[0])
    dy = np.clip(np.sign(dy) * np.ceil(np.abs(dy)), -_MAX_MOVE[1], _MAX_MOVE[1])
    coords = _apply(coords, dx, dy)
    if box:
        coords = _inside(coords, box)
    return coords, error


def _remove_crossings(coords, targets):
    """`remove_crossings`: swaps the positions of two labels whose connections to their points cross."""
    c = np.hstack([np.mean(coords[:, :2], axis=1)[:, np.newaxis], np.mean(coords[:, 2:], axis=1)[:, np.newaxis],
                   targets])
    n = len(c)
    if n < 2:
        return coords
    i, j = np.tril_indices(n, -1)  # (1,0), (2,0), (2,1), ...: the order of the original's two loops
    x1, y1, x2, y2 = c[i].T
    x3, y3, x4, y4 = c[j].T
    with np.errstate(divide="ignore", invalid="ignore"):
        den = (y4 - y3) * (x2 - x1) - (x4 - x3) * (y2 - y1)
        ua = ((x4 - x3) * (y1 - y3) - (y4 - y3) * (x1 - x3)) / den
        ub = ((x2 - x1) * (y1 - y3) - (y2 - y1) * (x1 - x3)) / den
    cross = (den != 0) & ~((ua < 0) | (ua > 1)) & ~((ub < 0) | (ub > 1))
    for k in np.flatnonzero(cross):
        a, b = i[k], j[k]
        coords[a], coords[b] = coords[b].copy(), coords[a].copy()
    return coords


def _explode(coords, static, radius):
    from scipy.spatial import KDTree

    N = coords.shape[0]
    x = coords[:, [0, 1]].mean(axis=1)
    y = coords[:, [2, 3]].mean(axis=1)
    points = np.vstack([x, y]).T
    if static.shape[0] > 0:
        ex = np.mean(static[:, [0, 1]], axis=1)
        ey = np.mean(static[:, [2, 3]], axis=1)
        points = np.vstack([points, np.vstack([ex, ey]).T])
    pairs = KDTree(points).query_pairs(radius, output_type="ndarray")
    pairs = pairs[pairs[:, 0] < N]
    pairs = pairs[pairs[:, 0] != pairs[:, 1]]
    diff = points[pairs[:, 0]] - points[pairs[:, 1]]
    dx = np.clip(np.bincount(pairs[:, 0], diff[:, 0], minlength=N), -_MAX_MOVE[0], _MAX_MOVE[0])
    dy = np.clip(np.bincount(pairs[:, 0], diff[:, 1], minlength=N), -_MAX_MOVE[1], _MAX_MOVE[1])
    return dx, dy


# ------------------------------------------------------------------------------------------------- loop
def initial_coordinates(texts, ax) -> np.ndarray:
    """Boxes of the texts in pixels: (xmin, xmax, ymin, ymax) per row, like `get_2d_coordinates`."""
    r = ax.figure.canvas.get_renderer()
    boxes = [t.get_window_extent(r).expanded(1.0, 1.0) for t in texts]
    xs = [(ax.convert_xunits(b.xmin), ax.convert_yunits(b.xmax)) for b in boxes]
    ys = [(ax.convert_xunits(b.ymin), ax.convert_yunits(b.ymax)) for b in boxes]
    return np.hstack([np.array(xs), np.array(ys)])


def loop(coords, targets, static, *, force_text, force_static, expand, box, iter_lim: int,
         watch=None) -> np.ndarray:
    """Initial explosion and iteration loop (with the cycle shortcut). Returns the final boxes, in pixels. `watch()` is
    called at each iteration: an exception that it raises stops the loop."""
    radius = max((coords[:, 1] - coords[:, 0]).mean(), (coords[:, 3] - coords[:, 2]).mean())
    if radius > 0 and np.any(np.asarray(_FORCE_EXPLODE) > 0):
        ex, ey = _explode(coords, static, radius)
        coords = _apply(coords, -ex * _FORCE_EXPLODE[0], -ey * _FORCE_EXPLODE[1])
    history = [coords.copy()]
    seen = {coords.tobytes(): 0}
    step = 0
    error = np.inf
    while error > 0:
        if watch is not None:
            watch()
        coords, error = _iterate(coords, targets, static, force_text, force_static, expand, box)
        coords = _remove_crossings(coords, targets)
        step += 1
        if step == iter_lim:
            break
        key = coords.tobytes()
        previous = seen.get(key)
        if previous is not None and error > 0:
            period = step - previous
            return history[previous + (iter_lim - previous) % period].copy()
        seen[key] = step
        history.append(coords.copy())
    return coords


def adjust_texts(texts, x, y, ax, *, expand=(1.05, 1.2), force_text=(0.1, 0.2), force_static=(0.1, 0.2),
                   iter_lim: int = 3000, arrowprops: dict | None = None, watch=None) -> list:
    """Equivalent to `adjustText.adjust_text(texts, x=x, y=y, ax=ax, expand=..., force_text=..., force_static=...,
    iter_lim=..., arrowprops=...)`, with the other parameters at their defaults. Moves the texts and returns the
    arrows created."""
    if not texts:
        return []
    ax.figure.draw_without_rendering()
    transform = texts[0].get_transform()
    coords = initial_coordinates(texts, ax)
    original = [t.get_unitless_position() for t in texts]
    original_px = transform.transform(original)
    targets = transform.transform(original)
    if x is not None and y is not None:
        points = transform.transform(np.vstack([x, y]).T)
    else:
        points = np.empty((0, 2))
    points = np.vstack([points, original_px])  # avoid_self
    static = np.vstack([points[:, [0, 0, 1, 1]], np.empty((0, 4))])
    box = ax.patch.get_extents()
    box = box.xmin, box.xmax, box.ymin, box.ymax
    coords = loop(coords, targets, static, force_text=_pair(force_text), force_static=_pair(force_static),
                  expand=expand, box=box, iter_lim=int(iter_lim), watch=watch)

    xdist = np.min(np.abs(np.subtract(coords[:, :2], targets[:, 0][:, np.newaxis])), axis=1)
    ydist = np.min(np.abs(np.subtract(coords[:, 2:], targets[:, 1][:, np.newaxis])), axis=1)
    dist = np.max(np.vstack([xdist, ydist]), axis=0)
    connections = np.hstack([np.mean(coords[:, :2], axis=1)[:, np.newaxis],
                          np.mean(coords[:, 2:], axis=1)[:, np.newaxis], targets])
    converted = np.empty_like(connections)
    converted[:, :2] = transform.inverted().transform(connections[:, :2])
    converted[:, 2:] = transform.inverted().transform(connections[:, 2:])
    arrows = []
    for i, text in enumerate(texts):
        mid, target = converted[i, :2], converted[i, 2:]
        text.set_verticalalignment("center")
        text.set_horizontalalignment("center")
        text.set_position(mid)
        if arrowprops and dist[i] >= _MIN_ARROW_LEN:
            arrow = FancyArrowPatch(posA=mid, posB=target, patchA=text, transform=transform, **arrowprops)
            ax.add_patch(arrow)
            arrows.append(arrow)
    return arrows
