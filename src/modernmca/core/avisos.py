"""Avisos e erros do núcleo, com código traduzível.

O código de cada aviso ou erro é uma chave do catálogo de tradução (`modernmca.i18n`). A mensagem é gerada no
idioma corrente no momento em que é lida, de modo que a interface pode exibi-la no idioma escolhido pelo usuário.
"""
from __future__ import annotations

import warnings

from ..i18n import tr


class AvisoACM(UserWarning):
    """Aviso do núcleo (`codigo` é a chave do catálogo; `contexto`, os valores da mensagem)."""

    def __init__(self, codigo: str, **contexto):
        self.codigo = codigo
        self.contexto = contexto
        super().__init__(codigo)

    def __str__(self) -> str:
        return tr(self.codigo, **self.contexto)

    def __repr__(self) -> str:
        return f"AvisoACM({self.codigo!r}, {self.contexto!r})"


class ErroACM(ValueError):
    """Erro de entrada ou de uso, com código traduzível."""

    def __init__(self, codigo: str, **contexto):
        self.codigo = codigo
        self.contexto = contexto
        super().__init__(codigo)

    def __str__(self) -> str:
        return tr(self.codigo, **self.contexto)


def avisar(codigo: str, destino: list | None = None, *, stacklevel: int = 3, **contexto) -> AvisoACM:
    """Emite o aviso (módulo `warnings`) e, se `destino` for uma lista, guarda-o nela."""
    aviso = AvisoACM(codigo, **contexto)
    if destino is not None:
        destino.append(aviso)
    warnings.warn(aviso, stacklevel=stacklevel)
    return aviso
