"""Translation catalogs: the same keys, the same fields, coverage of the codes used in the code."""
from __future__ import annotations

import re
import string
from pathlib import Path

import pytest

from modernmca import i18n
from modernmca.core.messages import MCAError, MCAWarning

SRC = Path(__file__).parents[1] / "src" / "modernmca"


def fields(text: str) -> set[str]:
    return {name for _, name, _, _ in string.Formatter().parse(text) if name}


def test_same_keys_and_fields():
    pt, en = i18n.CATALOGS["pt_BR"], i18n.CATALOGS["en"]
    assert set(pt) == set(en)
    for key in pt:
        assert fields(pt[key]) == fields(en[key]), key


def test_used_codes_are_in_catalog():
    used = set()
    for file in SRC.rglob("*.py"):
        text = file.read_text(encoding="utf-8")
        used |= set(re.findall(r"[\"']((?:warning|error)\.[a-z0-9_]+)[\"']", text))
        used |= set(re.findall(r"\btr\(\s*\"([a-z_]+\.[a-z0-9_.]+)\"", text))
        used |= set(re.findall(r"\btr_in\([^,()]+,\s*\"([a-z_]+\.[a-z0-9_.]+)\"", text))
    assert used, "no code found"
    assert used <= set(i18n.CATALOGS["pt_BR"]), used - set(i18n.CATALOGS["pt_BR"])
    assert {"fig.supplementary", "cli.selftest_ok"} <= used  # calls to tr/tr_in are checked too


@pytest.mark.parametrize("code,language", [("pt_BR.UTF-8", "pt_BR"), ("pt-PT", "pt_BR"), ("en_US", "en"),
                                           ("de_DE.UTF-8", "en"), (None, "en")])
def test_language_of(code, language):
    assert i18n.language_of(code) == language


def test_system_language(monkeypatch):
    for var in ("LANGUAGE", "LC_ALL", "LC_MESSAGES"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("LANG", "pt_BR.UTF-8")
    assert i18n.system_language() == "pt_BR"
    monkeypatch.setenv("LANG", "en_US.UTF-8")
    assert i18n.system_language() == "en"


def test_message_follows_current_language():
    warning = MCAWarning("warning.constant_variable", variables=["a", "b"])
    i18n.set_language("pt_BR")
    assert "a, b" in str(warning) and "excluída" in str(warning)
    i18n.set_language("en")
    assert "excluded" in str(warning)
    assert "not been fitted" in str(MCAError("error.not_fitted"))
    assert i18n.tr("key.nonexistent") == "key.nonexistent"


def test_about_shows_license_and_source_code():
    from modernmca import __url__
    from modernmca.i18n import tr_in

    for language in ("pt_BR", "en"):
        text = tr_in(language, "ui.about", version="9.9", url=__url__)
        assert "AGPL" in text and f'href="{__url__}"' in text and "9.9" in text
