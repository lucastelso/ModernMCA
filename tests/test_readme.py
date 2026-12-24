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


DOCS = sorted({str(p.relative_to(ROOT)) for pattern in ("README*.md", "CONTRIBUTING*.md", "CHANGELOG*.md", "docs/*.md",
                                                         "docs/technical/*.md") for p in ROOT.glob(pattern)})


@pytest.mark.parametrize("file", DOCS)
def test_relative_links_exist(file):
    """Every relative link of the documentation points to a file of the repository (anchors are not checked)."""
    text = (ROOT / file).read_text(encoding="utf-8")
    base = (ROOT / file).parent
    links = re.findall(r'\]\(([^)\s]+)\)|href="([^"]+)"|src="([^"]+)"', text)
    for target in (a or b or c for a, b, c in links):
        if re.match(r"[a-z]+:|#|mailto:", target):
            continue
        path = target.split("#", 1)[0]
        assert (base / path).exists(), f"{file}: {target}"
