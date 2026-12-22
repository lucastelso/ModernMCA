"""Elipses das subnuvens (análise geométrica de dados) e bootstrap parcial das categorias.

* **Elipse de concentração** de uma subnuvem de indivíduos (Le Roux; Rouanet, 2010): centrada no ponto médio, com
  semieixos κ·√λ, em que λ são os autovalores da matriz de covariância da subnuvem no plano (variância com peso 1/n).
  Com κ = 2, contém cerca de 86% dos pontos de uma distribuição normal. Mostra a dispersão da subnuvem.
* **Elipse de confiança** do ponto médio: semieixos √(χ²₂(nível) · λ / n). Mostra a incerteza sobre a posição do
  ponto médio (encolhe com o efetivo).
* **Bootstrap parcial das categorias** (Lebart, 2007): os indivíduos são reamostrados com reposição e cada categoria
  ativa é reposicionada, pela fórmula de transição, como ponto médio dos seus indivíduos na réplica dividido por √λ,
  sem refazer a ACM. A nuvem das réplicas de uma categoria dá a sua elipse de confiança.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

KAPPA_CONCENTRACAO = 2.0


@dataclass
class Elipse:
    centro: np.ndarray  # (2,)
    semieixos: np.ndarray  # (2,)
    direcoes: np.ndarray  # (2, 2): colunas = direções dos semieixos
    n: int

    def contorno(self, pontos: int = 120) -> np.ndarray:
        """Vértices da elipse (fechada: o último repete o primeiro)."""
        t = np.linspace(0, 2 * np.pi, pontos)
        circulo = np.c_[np.cos(t), np.sin(t)] * self.semieixos
        return self.centro + circulo @ self.direcoes.T


def _covariancia(pontos: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    pontos = np.asarray(pontos, dtype=float).reshape(-1, 2)
    centro = pontos.mean(axis=0)
    desvios = pontos - centro
    return centro, desvios.T @ desvios / len(pontos)


def elipse_concentracao(pontos, kappa: float = KAPPA_CONCENTRACAO) -> Elipse | None:
    """Elipse de concentração (semieixos κ·√λ). None com menos de 2 pontos."""
    pontos = np.asarray(pontos, dtype=float).reshape(-1, 2)
    if len(pontos) < 2:
        return None
    centro, cov = _covariancia(pontos)
    valores, vetores = np.linalg.eigh(cov)
    return Elipse(centro, kappa * np.sqrt(np.clip(valores, 0, None)), vetores, len(pontos))


def elipse_confianca(pontos, nivel: float = 0.95) -> Elipse | None:
    """Elipse de confiança do ponto médio (semieixos √(χ²₂(nível)·λ/n)). None com menos de 3 pontos."""
    from scipy.stats import chi2

    pontos = np.asarray(pontos, dtype=float).reshape(-1, 2)
    if len(pontos) < 3:
        return None
    centro, cov = _covariancia(pontos)
    valores, vetores = np.linalg.eigh(cov)
    semieixos = np.sqrt(chi2.ppf(nivel, 2) * np.clip(valores, 0, None) / len(pontos))
    return Elipse(centro, semieixos, vetores, len(pontos))


def elipse_das_replicas(replicas, nivel: float = 0.95) -> Elipse | None:
    """Elipse que contém, sob normalidade, `nivel` das réplicas do bootstrap (semieixos √(χ²₂(nível)·λ))."""
    from scipy.stats import chi2

    return elipse_concentracao(replicas, kappa=float(np.sqrt(chi2.ppf(nivel, 2))))


def bootstrap_categorias(modelo, eixos=(0, 1), n_replicas: int = 500, seed: int = 42,
                         progresso=None) -> dict[str, np.ndarray]:
    """Bootstrap parcial: {categoria ativa: réplicas (n_replicas × 2) das coordenadas no plano `eixos`}.

    Em cada réplica, N indivíduos são sorteados com reposição (`default_rng(seed)`); a coordenada de cada categoria é
    o ponto médio (nos eixos da ACM original) dos indivíduos sorteados que têm a categoria, dividido por √λ. Uma
    categoria sem nenhum indivíduo numa réplica fica com NaN nessa réplica."""
    x, y = eixos
    F = modelo.F_[:, [x, y]]
    Z = modelo.Z_
    raiz = np.sqrt(modelo.eigenvalues_raw_[[x, y]])
    ativas = np.flatnonzero(modelo.active_mask_)
    N = F.shape[0]
    rng = np.random.default_rng(seed)
    saida = np.full((n_replicas, len(ativas), 2), np.nan)
    Za = Z[:, ativas]
    passo = max(1, n_replicas // 50)
    for b in range(n_replicas):
        idx = rng.integers(0, N, N)
        contagem = np.bincount(idx, minlength=N).astype(float)  # quantas vezes cada indivíduo saiu
        n_cat = contagem @ Za
        soma = (Za * contagem[:, None]).T @ F
        with np.errstate(invalid="ignore", divide="ignore"):
            saida[b] = soma / n_cat[:, None] / raiz
        if progresso is not None and (b + 1) % passo == 0:
            progresso(b + 1, n_replicas)
    return {str(modelo.categories_[j]): saida[:, k, :] for k, j in enumerate(ativas)}
