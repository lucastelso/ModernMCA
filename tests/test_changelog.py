"""Todo release sai em inglês e em português: os dois changelogs têm as mesmas versões e as notas se montam."""
from __future__ import annotations

import importlib.util
import tomllib
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("notas_release", RAIZ / "packaging" / "notas_release.py")
notas_release = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(notas_release)


def _versoes(arquivo: str) -> list[str]:
    return notas_release.versoes((RAIZ / arquivo).read_text(encoding="utf-8"))


def test_os_dois_changelogs_tem_as_mesmas_versoes():
    assert _versoes("CHANGELOG.md") == _versoes("CHANGELOG.pt-BR.md")


def test_a_versao_atual_e_a_primeira_do_changelog():
    versao = tomllib.loads((RAIZ / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    assert _versoes("CHANGELOG.md")[0] == versao
    from modernmca import __version__

    assert __version__ == versao


@pytest.mark.parametrize("versao", _versoes("CHANGELOG.md"))
def test_notas_do_release_nos_dois_idiomas(versao):
    texto = notas_release.notas(versao)
    ingles, portugues = texto.split("\n---\n")
    assert ingles.startswith("## English") and "### Download" in ingles and "| System |" in ingles
    assert portugues.strip().startswith("## Português") and "| Sistema |" in portugues
    assert len(ingles) > 300 and len(portugues) > 300


def test_versao_sem_secao_falha():
    with pytest.raises(SystemExit):
        notas_release.notas("99.0.0")
