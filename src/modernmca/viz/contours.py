"""Smoothed outline of a group of points (clustering clusters)."""
from __future__ import annotations

import numpy as np


def cluster_contour(points: np.ndarray, padding: float, n_arc: int = 40) -> np.ndarray:
    """Convex hull of the points widened by a disc of radius `padding` (Minkowski sum): a closed, rounded curve even for
    1, 2 or aligned points. Returns the vertices in order, closed (the last one repeats the first)."""
    from scipy.spatial import ConvexHull
    points = np.asarray(points, dtype=float).reshape(-1, 2)
    ang = np.linspace(0, 2 * np.pi, n_arc, endpoint=False)
    disk = np.c_[np.cos(ang), np.sin(ang)] * padding
    cloud = (points[:, None, :] + disk[None, :, :]).reshape(-1, 2)
    hull = ConvexHull(cloud)
    v = cloud[hull.vertices]
    return np.vstack([v, v[:1]])


def default_padding(x, y) -> float:
    return 0.045 * max(np.ptp(x), np.ptp(y), 1e-9)
