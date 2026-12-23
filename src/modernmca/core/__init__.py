"""Statistical core: MCA (standard, specific and fuzzy), inputs, supplementary elements, clustering, tables,
robustness and tests."""
from .mca import ModernMCA
from .messages import MCAError, MCAWarning

__all__ = ["ModernMCA", "MCAWarning", "MCAError"]
