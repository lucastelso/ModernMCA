"""Draws the ModernMCA icon (PNG 512/256/128/64/48/32/16, ICO and SVG) in this folder.

    uv run python packaging/icons/make_icon.py
"""
from __future__ import annotations

from pathlib import Path

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.patches import FancyBboxPatch, Polygon

FOLDER = Path(__file__).resolve().parent
COLORS = {"orange": "#ff7f0e", "blue": "#1f77b4", "green": "#2ca02c", "red": "#d62728"}


def draw() -> Figure:
    fig = Figure(figsize=(5.12, 5.12), dpi=100)
    FigureCanvasAgg(fig)
    fig.patch.set_alpha(0)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    ax.add_patch(FancyBboxPatch((0.04, 0.04), 0.92, 0.92, boxstyle="round,pad=0,rounding_size=0.18",
                                facecolor="#fbfaf7", edgecolor="#3b3b3b", linewidth=6))
    # outline of a cluster (hull) and the dashed axes
    ax.add_patch(Polygon([(0.56, 0.60), (0.80, 0.66), (0.86, 0.82), (0.66, 0.86), (0.52, 0.74)], closed=True,
                         facecolor="#d9d9d9", edgecolor="#555555", linewidth=3, alpha=0.8, linestyle="--"))
    ax.plot([0.12, 0.88], [0.47, 0.47], color="#6b6b6b", linewidth=4, linestyle=(0, (4, 3)))
    ax.plot([0.47, 0.47], [0.12, 0.88], color="#6b6b6b", linewidth=4, linestyle=(0, (4, 3)))
    points = [
        (0.68, 0.74, "s", COLORS["blue"], 1900), (0.78, 0.76, "s", COLORS["blue"], 1400),
        (0.24, 0.70, "^", COLORS["orange"], 2300), (0.30, 0.25, "D", COLORS["green"], 1500),
        (0.72, 0.28, "v", COLORS["red"], 2100), (0.20, 0.38, "D", COLORS["green"], 1100),
        (0.60, 0.40, "^", COLORS["orange"], 1300),
    ]
    for x, y, m, c, s in points:
        ax.scatter([x], [y], marker=m, s=s, color=c, edgecolors="white", linewidths=3, zorder=3)
    return fig


def main():
    fig = draw()
    fig.savefig(FOLDER / "modernmca.svg", transparent=True)
    fig.savefig(FOLDER / "modernmca.png", dpi=100, transparent=True)  # 512 px
    from PIL import Image

    img = Image.open(FOLDER / "modernmca.png").convert("RGBA")
    for side in (256, 128, 64, 48, 32, 16):
        img.resize((side, side), Image.LANCZOS).save(FOLDER / f"modernmca_{side}.png")
    img.resize((256, 256), Image.LANCZOS).save(FOLDER.parents[1] / "src/modernmca/app/recursos/modernmca.png")
    img.save(FOLDER / "modernmca.ico", sizes=[(s, s) for s in (16, 24, 32, 48, 64, 128, 256)])
    print("\n".join(sorted(p.name for p in FOLDER.glob("modernmca*"))))


if __name__ == "__main__":
    main()
