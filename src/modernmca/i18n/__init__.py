"""Translation catalog of the GUI (English, French and Brazilian Portuguese).

Every message shown to the user goes through `tr(key, **values)`. The catalogs (`en.TEXTS`, `fr.TEXTS`,
`pt_BR.TEXTS`) have the same keys; a test checks that and the `{...}` fields of each message. A new language is one
more catalog module plus an entry in `LANGUAGE_INFO` (see docs/technical/i18n-and-help.md).
"""
from __future__ import annotations

import locale
import os

from . import en, fr, pt_BR

# code -> native name (shown in the language menus), catalog, decimal comma in numbers
LANGUAGE_INFO: dict[str, dict] = {
    "en": {"name": "English", "catalog": en.TEXTS, "decimal_comma": False},
    "fr": {"name": "Français", "catalog": fr.TEXTS, "decimal_comma": True},
    "pt_BR": {"name": "Português", "catalog": pt_BR.TEXTS, "decimal_comma": True},
}
CATALOGS: dict[str, dict[str, str]] = {code: info["catalog"] for code, info in LANGUAGE_INFO.items()}
LANGUAGES = tuple(CATALOGS)
NATIVE_NAMES = {code: info["name"] for code, info in LANGUAGE_INFO.items()}
_language: str | None = None


def register(catalogs: dict[str, dict[str, str]]) -> None:
    """Adds the messages of an app built on ModernMCA, so that `tr` and the GUI components find them.

    `catalogs` has one dictionary per language of `LANGUAGES`, all with the same keys. A key that already exists with
    another text raises `ValueError`: an app adds messages, it does not change ModernMCA's.
    """
    if set(catalogs) != set(LANGUAGES):
        raise ValueError(f"catalogs for {sorted(catalogs)}; expected {sorted(LANGUAGES)}")
    keys = set(catalogs["en"])
    for language, texts in catalogs.items():
        if set(texts) != keys:
            raise ValueError(f"keys that differ from English in {language!r}: {sorted(set(texts) ^ keys)[:5]}")
        clash = sorted(k for k, text in texts.items() if CATALOGS[language].get(k, text) != text)
        if clash:
            raise ValueError(f"keys that already exist in ModernMCA: {clash[:5]}")
    for language, texts in catalogs.items():
        CATALOGS[language].update(texts)


def language_of(code: str | None) -> str:
    """'pt', 'pt_BR', 'pt-PT.UTF-8'... give 'pt_BR'; 'fr', 'fr_CA'... give 'fr'; other codes, 'en'."""
    c = (code or "").strip().lower()
    if c.startswith("pt"):
        return "pt_BR"
    if c.startswith("fr"):
        return "fr"
    return "en"


def system_language() -> str:
    """Language from the environment variables (LANGUAGE, LC_ALL, LC_MESSAGES, LANG) or from the system locale."""
    for var in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        value = os.environ.get(var)
        if value and value not in ("C", "POSIX"):
            return language_of(value.split(":")[0])
    try:
        return language_of(locale.getlocale()[0])
    except ValueError:
        return "en"


def set_language(language: str | None) -> str:
    """Sets the language of the messages (a code of `LANGUAGES`; None goes back to the system language)."""
    global _language
    _language = None if language is None else language_of(language)
    return current_language()


def current_language() -> str:
    return _language or system_language()


def decimal_comma(language: str | None = None) -> bool:
    """Whether the language writes numbers with a decimal comma (3,14)."""
    return LANGUAGE_INFO[language_of(language or current_language())]["decimal_comma"]


def localize_number(text: str, language: str | None = None) -> str:
    """A number already formatted with a point ('3.14') in the language's form ('3,14' with a decimal comma)."""
    return text.replace(".", ",") if decimal_comma(language) else text


def _format(value):
    if isinstance(value, (list, tuple, set)):
        return ", ".join(map(str, value))
    return value


def tr(key: str, /, **values) -> str:
    """Message `key` in the current language, with its fields filled in (lists become 'a, b, c')."""
    return tr_in(current_language(), key, **values)


def tr_in(language: str, key: str, /, **values) -> str:
    """Message `key` in a given language (e.g. the figure language, which can differ from the GUI's)."""
    language = language if language in CATALOGS else language_of(language)
    text = CATALOGS[language].get(key) or CATALOGS["en"].get(key) or key
    if values:
        return text.format(**{k: _format(v) for k, v in values.items()})
    return text
