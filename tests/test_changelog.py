"""Every release comes out in every language: the changelogs have the same versions and the notes can be built."""
from __future__ import annotations

import importlib.util
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("release_notes", ROOT / "packaging" / "release_notes.py")
release_notes = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(release_notes)


def _versions(file: str) -> list[str]:
    return release_notes.versions((ROOT / file).read_text(encoding="utf-8"))


def test_changelogs_have_the_same_versions():
    assert _versions("CHANGELOG.md") == _versions("CHANGELOG.pt-BR.md") == _versions("CHANGELOG.fr.md")


def test_current_version_is_first_in_changelog():
    version = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    assert _versions("CHANGELOG.md")[0] == version
    from modernmca import __version__

    assert __version__ == version


@pytest.mark.parametrize("version", _versions("CHANGELOG.md"))
def test_release_notes_in_every_language(version):
    text = release_notes.notes(version)
    english, french, portuguese = text.split("\n---\n")
    assert english.startswith("## English") and "### Download" in english and "| System |" in english
    assert french.strip().startswith("## Français") and "| Système |" in french
    assert portuguese.strip().startswith("## Português") and "| Sistema |" in portuguese
    assert min(len(english), len(french), len(portuguese)) > 300


def test_version_without_section_fails():
    with pytest.raises(SystemExit):
        release_notes.notes("99.0.0")
