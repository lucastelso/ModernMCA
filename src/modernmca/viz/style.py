"""Figure style: serif font, 300 dpi, the decimal separator of the figure language and axis labels.

Figures are made with `matplotlib.figure.Figure` (no pyplot), inside `context(...)`, so as not to touch matplotlib's
global state (important inside the GUI). The default font is DejaVu Serif, which ships with matplotlib: so the figure
comes out the same on every system. Times New Roman and Liberation Serif are options.
"""
from __future__ import annotations

from contextlib import contextmanager

import matplotlib as mpl
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter

from ..i18n import decimal_comma, localize_number, tr_in

FONTS = ("DejaVu Serif", "Times New Roman", "Liberation Serif")
DPI = 300


def params(font: str = "DejaVu Serif", size: float = 12) -> dict:
    return {
        "font.family": "serif",
        "font.serif": [font, "DejaVu Serif"],
        "font.size": size,
        "savefig.dpi": DPI,
        # "R$ 100 mil a R$ 1 mi" must not become a formula: without this, the text between two "$" is read as mathtext
        "text.parse_math": False,
    }


@contextmanager
def context(font: str = "DejaVu Serif", size: float = 12):
    with mpl.rc_context(params(font, size)):
        yield


def new_figure(figsize=(10, 8)) -> tuple[Figure, object]:
    """A figure independent of pyplot, already with an Agg canvas (the label adjustment needs the renderer)."""
    fig = Figure(figsize=figsize)
    FigureCanvasAgg(fig)
    return fig, fig.add_subplot()


def sizes(font_size: float = 12):
    """The size of each text of a figure, in points, from the one it has in a figure with a text size of 12."""
    return lambda points: points * font_size / 12


def decimal(value: float, decimals: int = 1, language: str = "pt_BR") -> str:
    text = f"{value:.{decimals}f}"
    return localize_number(text, language)


def formatter(language: str = "pt_BR") -> FuncFormatter:
    """Axis ticks with up to 2 decimals, no trailing zeros, and the decimal comma where the language uses it."""
    comma = decimal_comma(language)

    def fmt(v, _):
        if v == 0:
            return "0"
        text = f"{v:.2f}".rstrip("0").rstrip(".")
        return text.replace(".", ",") if comma else text

    return FuncFormatter(fmt)


def axis_label(model, axis: int, language: str = "pt_BR") -> str:
    """'Axis 1 (41.5% of the corrected inertia)': the text depends on the correction actually used."""
    pct = 100 * model.explained_variance_ratio_[axis]
    return tr_in(language, f"fig.axis.{model.correction_effective_}", n=axis + 1, pct=decimal(pct, 1, language))


def clear_axes(ax, language: str = "pt_BR", grid: bool = True, origin: bool = True):
    """Default frame of the figures: no top and right spines, dotted grid, dashed axes at the origin."""
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    if grid:
        ax.grid(True, linestyle=":", alpha=0.4, zorder=0)
    if origin:
        ax.axhline(0, color="#333333", linestyle="--", linewidth=1.1, alpha=0.5, zorder=1)
        ax.axvline(0, color="#333333", linestyle="--", linewidth=1.1, alpha=0.5, zorder=1)
    ax.xaxis.set_major_formatter(formatter(language))
    ax.yaxis.set_major_formatter(formatter(language))


def bar_frame(ax, language: str = "pt_BR"):
    """Frame of the bar charts and of the dendrogram: no top and right spines, grid only on the y axis and the language's
    decimal separator only on the values (the x axis keeps its labels)."""
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", linestyle=":", alpha=0.4, zorder=0)
    ax.yaxis.set_major_formatter(formatter(language))
