"""Shared test configuration: fixed language, synthetic data and the location of the private fixtures."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from modernmca.example import example_data
from modernmca.i18n import set_language
from modernmca.viz import labels

labels.set_cache_folder(None)  # the tests do not write to the user's cache (test_viz turns it on in a temporary folder)

PRIVATE_DIR = Path(__file__).parent / "private_data"


@pytest.fixture(autouse=True)
def _language_pt():
    set_language("pt_BR")
    yield
    set_language(None)


synthetic_data = example_data


@pytest.fixture
def X_synth() -> pd.DataFrame:
    return synthetic_data()


def pytest_collection_modifyitems(config, items):
    if PRIVATE_DIR.exists():
        return
    skip = pytest.mark.skip(reason="tests/private_data/ missing (private fixtures, not in git)")
    for item in items:
        if "golden" in item.keywords:
            item.add_marker(skip)
