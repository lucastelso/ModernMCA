"""Configuração comum dos testes: idioma fixo, dados sintéticos e localização das fixtures privadas."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from modernmca.exemplo import dados_exemplo
from modernmca.i18n import definir_idioma
from modernmca.viz import rotulos

rotulos.definir_pasta_cache(None)  # os testes não gravam no cache do usuário (test_viz liga numa pasta temporária)

DIR_PRIVADOS = Path(__file__).parent / "dados_privados"


@pytest.fixture(autouse=True)
def _idioma_pt():
    definir_idioma("pt_BR")
    yield
    definir_idioma(None)


dados_sinteticos = dados_exemplo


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
