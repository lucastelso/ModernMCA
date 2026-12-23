"""Warnings and errors of the core, with a translatable code.

The code of each warning or error is a key of the translation catalog (`modernmca.i18n`). The message is built in the
current language when it is read, so the GUI can show it in the language chosen by the user.
"""
from __future__ import annotations

import warnings

from ..i18n import tr


class MCAWarning(UserWarning):
    """Warning of the core (`code` is the catalog key; `context`, the values of the message)."""

    def __init__(self, code: str, **context):
        self.code = code
        self.context = context
        super().__init__(code)

    def __str__(self) -> str:
        return tr(self.code, **self.context)

    def __repr__(self) -> str:
        return f"MCAWarning({self.code!r}, {self.context!r})"


class MCAError(ValueError):
    """Input or usage error, with a translatable code."""

    def __init__(self, code: str, **context):
        self.code = code
        self.context = context
        super().__init__(code)

    def __str__(self) -> str:
        return tr(self.code, **self.context)


def warn(code: str, dest: list | None = None, *, stacklevel: int = 3, **context) -> MCAWarning:
    """Issues the warning (`warnings` module) and, if `dest` is a list, keeps it there."""
    warning = MCAWarning(code, **context)
    if dest is not None:
        dest.append(warning)
    warnings.warn(warning, stacklevel=stacklevel)
    return warning
