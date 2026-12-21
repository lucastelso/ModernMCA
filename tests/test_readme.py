"""Os exemplos de código Python dos READMEs rodam (com o exemplo fictício que acompanha o pacote)."""
from __future__ import annotations

import re
import warnings
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("arquivo", ["README.md", "README.pt-BR.md"])
def test_exemplos_python_do_readme_rodam(arquivo):
    texto = (RAIZ / arquivo).read_text(encoding="utf-8")
    blocos = re.findall(r"```python\n(.*?)```", texto, flags=re.S)
    assert blocos, arquivo
    for bloco in blocos:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            exec(compile(bloco, arquivo, "exec"), {"__name__": "readme"})


@pytest.mark.parametrize("arquivo", ["README.md", "README.pt-BR.md", "docs/guide.md", "docs/guia.md"])
def test_imagens_do_readme_existem(arquivo):
    texto = (RAIZ / arquivo).read_text(encoding="utf-8")
    base = (RAIZ / arquivo).parent
    imagens = re.findall(r'(?:src="|\]\()([^")]+\.png)', texto)
    assert imagens
    for img in imagens:
        assert (base / img).exists(), img
