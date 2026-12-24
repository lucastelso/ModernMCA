"""ModernMCA: Multiple Correspondence Analysis (MCA), clustering and association tests."""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .core.mca import ModernMCA

__all__ = ["ModernMCA"]
__version__ = "0.5.0"
__url__ = "https://github.com/lucastelso/ModernMCA"


def __getattr__(name: str):
    """`ModernMCA` is imported at first use: pandas and scipy are not loaded by `import modernmca.i18n`, for instance."""
    if name == "ModernMCA":
        from .core.mca import ModernMCA

        globals()[name] = ModernMCA
        return ModernMCA
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__():
    return sorted({*globals(), "ModernMCA"})
