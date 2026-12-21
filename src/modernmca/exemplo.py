"""Dados de exemplo (sintéticos), usados no `--selftest` e nos testes."""
from __future__ import annotations

import numpy as np
import pandas as pd


def dados_exemplo(n: int = 60, seed: int = 1) -> pd.DataFrame:
    """Tabela de variáveis com estrutura latente (dois fatores): 6 variáveis de 2 a 4 categorias."""
    rng = np.random.default_rng(seed)
    f1, f2 = rng.normal(size=n), rng.normal(size=n)

    def corta(x, rotulos):
        cortes = np.quantile(x, np.linspace(0, 1, len(rotulos) + 1)[1:-1])
        return np.array(rotulos, dtype=object)[np.searchsorted(cortes, x)]

    def ruido():
        return rng.normal(scale=0.7, size=n)

    X = pd.DataFrame({
        "Renda": corta(f1 + ruido(), ["baixa", "media", "alta"]),
        "Escola": corta(f1 + ruido(), ["fund", "medio", "sup", "pos"]),
        "Regiao": corta(f2 + ruido(), ["norte", "sul"]),
        "Idade": corta(f2 + ruido(), ["jovem", "adulto", "idoso"]),
        "Lazer": corta(f1 + f2 + ruido(), ["nao", "sim"]),
        "Midia": corta(f1 - f2 + ruido(), ["tv", "radio", "web"]),
    }, index=[f"ind{i:03d}" for i in range(n)])
    X.index.name = "id"
    return X
