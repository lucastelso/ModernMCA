"""Translation catalog of the GUI (Brazilian Portuguese and English).

Every message shown to the user goes through `tr(key, **values)`. The catalogs (`pt_BR.TEXTS` and `en.TEXTS`) have
the same keys; a test checks that and the `{...}` fields of each message.
"""
from __future__ import annotations

import locale
import os

from . import en, pt_BR

CATALOGS: dict[str, dict[str, str]] = {"pt_BR": pt_BR.TEXTS, "en": en.TEXTS}
LANGUAGES = tuple(CATALOGS)
_language: str | None = None


def language_of(code: str | None) -> str:
    """'pt', 'pt_BR', 'pt-PT.UTF-8'... give 'pt_BR'; other codes, 'en'."""
    return "pt_BR" if code and code.strip().lower().startswith("pt") else "en"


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
    """Sets the language of the messages ('pt_BR' or 'en'; None goes back to the system language)."""
    global _language
    _language = None if language is None else language_of(language)
    return current_language()


def current_language() -> str:
    return _language or system_language()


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
