"""Configuração comum dos testes: idioma fixo, dados sintéticos e localização das fixtures privadas."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from modernmca.i18n import definir_idioma

DIR_PRIVADOS = Path(__file__).parent / "dados_privados"


@pytest.fixture(autouse=True)
def _idioma_pt():
    definir_idioma("pt_BR")
    yield
    definir_idioma(None)


def dados_sinteticos(n: int = 60, seed: int = 1) -> pd.DataFrame:
    """Tabela de variáveis com estrutura latente (dois fatores), 6 variáveis de 2 a 4 categorias."""
    rng = np.random.default_rng(seed)
    f1, f2 = rng.normal(size=n), rng.normal(size=n)

    def corta(x, rotulos):
        cortes = np.quantile(x, np.linspace(0, 1, len(rotulos) + 1)[1:-1])
        return np.array(rotulos, dtype=object)[np.searchsorted(cortes, x)]

    ruido = lambda: rng.normal(scale=0.7, size=n)  # noqa: E731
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


@pytest.fixture
def X_sint() -> pd.DataFrame:
    return dados_sinteticos()


def pytest_collection_modifyitems(config, items):
    if DIR_PRIVADOS.exists():
        return
    pular = pytest.mark.skip(reason="tests/dados_privados/ ausente (fixtures privadas, fora do git)")
    for item in items:
        if "ouro" in item.keywords:
            item.add_marker(pular)
