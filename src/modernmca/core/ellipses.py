"""Ellipses of subclouds (geometric data analysis) and partial bootstrap of the categories.

* **Concentration ellipse** of a subcloud of individuals (Le Roux; Rouanet, 2010): centred on the mean point, with
  semi-axes κ·√λ, where λ are the eigenvalues of the covariance matrix of the subcloud in the plane (variance with
  weight 1/n). With κ = 2, it holds about 86% of the points of a normal distribution. It shows the spread of the
  subcloud.
* **Confidence ellipse** of the mean point: semi-axes √(χ²₂(level) · λ / n). It shows the uncertainty about the
  position of the mean point (it shrinks with the count).
* **Partial bootstrap of the categories** (Lebart, 2007): the individuals are resampled with replacement and each
  active category is placed again, by the transition formula, as the mean point of its individuals in the replica
  divided by √λ, without redoing the MCA. The cloud of the replicas of a category gives its confidence ellipse.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

CONCENTRATION_KAPPA = 2.0


@dataclass
class Ellipse:
    center: np.ndarray  # (2,)
    semiaxes: np.ndarray  # (2,)
    directions: np.ndarray  # (2, 2): columns = directions of the semi-axes
    n: int

    def contour(self, points: int = 120) -> np.ndarray:
        """Vertices of the ellipse (closed: the last one repeats the first)."""
        t = np.linspace(0, 2 * np.pi, points)
        circle = np.c_[np.cos(t), np.sin(t)] * self.semiaxes
        return self.center + circle @ self.directions.T


def _covariance(points: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    points = np.asarray(points, dtype=float).reshape(-1, 2)
    center = points.mean(axis=0)
    deviations = points - center
    return center, deviations.T @ deviations / len(points)


def concentration_ellipse(points, kappa: float = CONCENTRATION_KAPPA) -> Ellipse | None:
    """Concentration ellipse (semi-axes κ·√λ). None with fewer than 2 points."""
    points = np.asarray(points, dtype=float).reshape(-1, 2)
    if len(points) < 2:
        return None
    center, cov = _covariance(points)
    values, vectors = np.linalg.eigh(cov)
    return Ellipse(center, kappa * np.sqrt(np.clip(values, 0, None)), vectors, len(points))


def confidence_ellipse(points, level: float = 0.95) -> Ellipse | None:
    """Confidence ellipse of the mean point (semi-axes √(χ²₂(level)·λ/n)). None with fewer than 3 points."""
    from scipy.stats import chi2

    points = np.asarray(points, dtype=float).reshape(-1, 2)
    if len(points) < 3:
        return None
    center, cov = _covariance(points)
    values, vectors = np.linalg.eigh(cov)
    semiaxes = np.sqrt(chi2.ppf(level, 2) * np.clip(values, 0, None) / len(points))
    return Ellipse(center, semiaxes, vectors, len(points))


def replica_ellipse(replicas, level: float = 0.95) -> Ellipse | None:
    """Ellipse that holds, under normality, `level` of the bootstrap replicas (semi-axes √(χ²₂(level)·λ))."""
    from scipy.stats import chi2

    return concentration_ellipse(replicas, kappa=float(np.sqrt(chi2.ppf(level, 2))))


def bootstrap_categories(model, axes=(0, 1), n_replicas: int = 500, seed: int = 42,
                         progress=None) -> dict[str, np.ndarray]:
    """Partial bootstrap: {active category: replicas (n_replicas × 2) of the coordinates in the plane `axes`}.

    In each replica, N individuals are drawn with replacement (`default_rng(seed)`); the coordinate of each category
    is the mean point (on the axes of the original MCA) of the drawn individuals that have the category, divided by
    √λ. A category with no individual in a replica gets NaN in that replica."""
    x, y = axes
    F = model.F_[:, [x, y]]
    Z = model.Z_
    root = np.sqrt(model.eigenvalues_raw_[[x, y]])
    actives = np.flatnonzero(model.active_mask_)
    N = F.shape[0]
    rng = np.random.default_rng(seed)
    output = np.full((n_replicas, len(actives), 2), np.nan)
    Za = Z[:, actives]
    step = max(1, n_replicas // 50)
    for b in range(n_replicas):
        idx = rng.integers(0, N, N)
        count = np.bincount(idx, minlength=N).astype(float)  # how many times each individual was drawn
        n_cat = count @ Za
        total = (Za * count[:, None]).T @ F
        with np.errstate(invalid="ignore", divide="ignore"):
            output[b] = total / n_cat[:, None] / root
        if progress is not None and (b + 1) % step == 0:
            progress(b + 1, n_replicas)
    return {str(model.categories_[j]): output[:, k, :] for k, j in enumerate(actives)}
