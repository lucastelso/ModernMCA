"""The Python code examples of the READMEs run (with the fictitious example shipped with the package)."""
from __future__ import annotations

import re
import warnings
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("file", ["README.md", "README.fr.md", "README.pt-BR.md"])
def test_readme_python_examples_run(file):
    text = (ROOT / file).read_text(encoding="utf-8")
    blocks = re.findall(r"```python\n(.*?)```", text, flags=re.S)
    assert blocks, file
    for block in blocks:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            exec(compile(block, file, "exec"), {"__name__": "readme"})


@pytest.mark.parametrize("file", ["README.md", "README.fr.md", "README.pt-BR.md", "docs/guide.md", "docs/guide.fr.md",
                                  "docs/guide.pt-BR.md"])
def test_readme_images_exist(file):
    text = (ROOT / file).read_text(encoding="utf-8")
    base = (ROOT / file).parent
    images = re.findall(r'(?:src="|\]\()([^")]+\.png)', text)
    assert images
    for img in images:
        assert (base / img).exists(), img
