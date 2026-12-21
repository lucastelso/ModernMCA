"""Estilo das figuras: fonte serifada, 300 dpi, separador decimal do idioma da figura e rótulos dos eixos.

As figuras são criadas com `matplotlib.figure.Figure` (sem pyplot), dentro de `contexto(...)`, para não mexer no
estado global do matplotlib (importante dentro da interface). A fonte padrão é a DejaVu Serif, que vem com o
matplotlib: assim a figura sai igual em qualquer sistema. Times New Roman e Liberation Serif ficam como opção.
"""
from __future__ import annotations

from contextlib import contextmanager

import matplotlib as mpl
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter

from ..i18n import idioma_de, tr_em

FONTES = ("DejaVu Serif", "Times New Roman", "Liberation Serif")
DPI = 300


def parametros(fonte: str = "DejaVu Serif", tamanho: float = 12) -> dict:
    return {
        "font.family": "serif",
        "font.serif": [fonte, "DejaVu Serif"],
        "font.size": tamanho,
        "savefig.dpi": DPI,
        # "R$ 100 mil a R$ 1 mi" não pode virar fórmula: sem isto, o texto entre dois "$" é lido como mathtext
        "text.parse_math": False,
    }


@contextmanager
def contexto(fonte: str = "DejaVu Serif", tamanho: float = 12):
    with mpl.rc_context(parametros(fonte, tamanho)):
        yield


def nova_figura(figsize=(10, 8)) -> tuple[Figure, object]:
    """Figura independente do pyplot, já com canvas Agg (o adjustText precisa do renderizador)."""
    fig = Figure(figsize=figsize)
    FigureCanvasAgg(fig)
    return fig, fig.add_subplot()


def decimal(valor: float, casas: int = 1, idioma: str = "pt_BR") -> str:
    texto = f"{valor:.{casas}f}"
    return texto.replace(".", ",") if idioma_de(idioma) == "pt_BR" else texto


def formatador(idioma: str = "pt_BR") -> FuncFormatter:
    """Marcas dos eixos com até 2 casas, sem zeros à direita, e vírgula decimal em português."""
    virgula = idioma_de(idioma) == "pt_BR"

    def fmt(v, _):
        if v == 0:
            return "0"
        texto = f"{v:.2f}".rstrip("0").rstrip(".")
        return texto.replace(".", ",") if virgula else texto

    return FuncFormatter(fmt)


def rotulo_eixo(modelo, eixo: int, idioma: str = "pt_BR") -> str:
    """'Eixo 1 (41,5% da inércia corrigida)': o texto depende da correção efetivamente usada."""
    pct = 100 * modelo.explained_variance_ratio_[eixo]
    return tr_em(idioma, f"fig.eixo.{modelo.correction_effective_}", n=eixo + 1, pct=decimal(pct, 1, idioma))


def limpar_eixos(ax, idioma: str = "pt_BR", grade: bool = True, origem: bool = True):
    """Moldura do padrão das figuras: sem bordas superior e direita, grade pontilhada, eixos tracejados na origem."""
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    if grade:
        ax.grid(True, linestyle=":", alpha=0.4, zorder=0)
    if origem:
        ax.axhline(0, color="#333333", linestyle="--", linewidth=1.1, alpha=0.5, zorder=1)
        ax.axvline(0, color="#333333", linestyle="--", linewidth=1.1, alpha=0.5, zorder=1)
    ax.xaxis.set_major_formatter(formatador(idioma))
    ax.yaxis.set_major_formatter(formatador(idioma))


def moldura_barras(ax, idioma: str = "pt_BR"):
    """Moldura dos gráficos de barras e do dendrograma: sem bordas superior e direita, grade só no eixo y e o
    separador decimal do idioma só nos valores (o eixo x guarda os seus rótulos)."""
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", linestyle=":", alpha=0.4, zorder=0)
    ax.yaxis.set_major_formatter(formatador(idioma))
