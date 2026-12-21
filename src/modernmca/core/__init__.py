"""Núcleo estatístico: ACM (padrão, específica e difusa), entradas, suplementares, CAH, tabelas, robustez e testes."""
from .avisos import AvisoACM, ErroACM
from .mca import ModernMCA

__all__ = ["ModernMCA", "AvisoACM", "ErroACM"]
