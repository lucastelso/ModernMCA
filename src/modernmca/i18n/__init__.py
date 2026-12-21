"""Catálogo de tradução da interface (português do Brasil e inglês).

Todas as mensagens exibidas ao usuário passam por `tr(chave, **valores)`. Os catálogos (`pt_BR.TEXTOS` e
`en.TEXTOS`) têm as mesmas chaves; um teste confere isso e os campos `{...}` de cada mensagem.
"""
from __future__ import annotations

import locale
import os

from . import en, pt_BR

CATALOGOS: dict[str, dict[str, str]] = {"pt_BR": pt_BR.TEXTOS, "en": en.TEXTOS}
IDIOMAS = tuple(CATALOGOS)
_idioma: str | None = None


def idioma_de(codigo: str | None) -> str:
    """'pt', 'pt_BR', 'pt-PT.UTF-8'... dão 'pt_BR'; os demais códigos, 'en'."""
    return "pt_BR" if codigo and codigo.strip().lower().startswith("pt") else "en"


def idioma_do_sistema() -> str:
    """Idioma pelas variáveis de ambiente (LANGUAGE, LC_ALL, LC_MESSAGES, LANG) ou pelo locale do sistema."""
    for var in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        valor = os.environ.get(var)
        if valor and valor not in ("C", "POSIX"):
            return idioma_de(valor.split(":")[0])
    try:
        return idioma_de(locale.getlocale()[0])
    except ValueError:
        return "en"


def definir_idioma(idioma: str | None) -> str:
    """Fixa o idioma das mensagens ('pt_BR' ou 'en'; None volta ao idioma do sistema)."""
    global _idioma
    _idioma = None if idioma is None else idioma_de(idioma)
    return idioma_atual()


def idioma_atual() -> str:
    return _idioma or idioma_do_sistema()


def _formatar(valor):
    if isinstance(valor, (list, tuple, set)):
        return ", ".join(map(str, valor))
    return valor


def tr(chave: str, /, **valores) -> str:
    """Mensagem `chave` no idioma atual, com os campos preenchidos (listas viram 'a, b, c')."""
    return tr_em(idioma_atual(), chave, **valores)


def tr_em(idioma: str, chave: str, /, **valores) -> str:
    """Mensagem `chave` num idioma dado (ex.: o idioma das figuras, que pode diferir do da interface)."""
    idioma = idioma if idioma in CATALOGOS else idioma_de(idioma)
    texto = CATALOGOS[idioma].get(chave) or CATALOGOS["en"].get(chave) or chave
    if valores:
        return texto.format(**{k: _formatar(v) for k, v in valores.items()})
    return texto
