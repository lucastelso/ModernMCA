"""Contorno suavizado de um grupo de pontos (classes da CAH)."""
from __future__ import annotations

import numpy as np


def contorno_classe(pontos: np.ndarray, folga: float, n_arco: int = 40) -> np.ndarray:
    """Envoltória convexa dos pontos alargada por um disco de raio `folga` (soma de Minkowski): uma curva fechada e
    arredondada mesmo para 1, 2 ou pontos alinhados. Devolve os vértices em ordem, fechados (o último repete o primeiro)."""
    from scipy.spatial import ConvexHull
    pontos = np.asarray(pontos, dtype=float).reshape(-1, 2)
    ang = np.linspace(0, 2 * np.pi, n_arco, endpoint=False)
    disco = np.c_[np.cos(ang), np.sin(ang)] * folga
    nuvem = (pontos[:, None, :] + disco[None, :, :]).reshape(-1, 2)
    casca = ConvexHull(nuvem)
    v = nuvem[casca.vertices]
    return np.vstack([v, v[:1]])


def folga_padrao(x, y) -> float:
    return 0.045 * max(np.ptp(x), np.ptp(y), 1e-9)
