"""Export everything: figures (PNG at 300 dpi, SVG, PDF), tables (CSV and an XLSX with one sheet per table),
interactive map (HTML), report (HTML with methods, assisted reading, figures and formatted tables), the methods text
in Markdown and the project (.acm.json)."""
from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pandas as pd

from .viz.style import DPI


def save_figure(fig, folder: Path, name: str, formats=("png", "svg", "pdf")) -> list[Path]:
    paths = []
    for fmt in formats:
        path = folder / f"{name}.{fmt}"
        fig.savefig(path, dpi=DPI, bbox_inches="tight", facecolor="white")
        paths.append(path)
    return paths


def _sheet_name(name: str, used: set) -> str:
    base = name[:31]
    sheet, i = base, 2
    while sheet in used:
        sheet = f"{base[:28]}_{i}"
        i += 1
    used.add(sheet)
    return sheet


def write_xlsx(tabs: dict[str, pd.DataFrame], path: Path) -> Path:
    """One sheet per table. In the table of the categories above average, the contributions above 100/K are in bold,
    with the note '100/K = x' below."""
    from openpyxl.styles import Font

    used: set = set()
    with pd.ExcelWriter(path, engine="openpyxl") as xl:
        for name, tab in tabs.items():
            sheet = _sheet_name(name, used)
            tab.to_excel(xl, sheet_name=sheet)
            if name == "above_mean" and "mean_contribution" in tab.attrs:
                ws = xl.sheets[sheet]
                mean = tab.attrs["mean_contribution"]
                offset = tab.index.nlevels
                for j, col in enumerate(tab.columns):
                    if not str(col).startswith("Ctr"):
                        continue
                    for i, value in enumerate(tab[col]):
                        if pd.notna(value) and value > mean:
                            ws.cell(row=i + 2, column=j + 1 + offset).font = Font(bold=True)
                ws.cell(row=len(tab) + 3, column=1, value=f"100/K = {mean:.2f}")
    return path


def export_everything(analysis, folder, formats=("png", "svg", "pdf"), html: bool = True,
                  progress: Callable[[str, int, int], None] | None = None) -> list[Path]:
    """Writes everything the analysis produces to `folder` and returns the list of files."""
    folder = Path(folder)
    (folder / "figures").mkdir(parents=True, exist_ok=True)
    (folder / "tables").mkdir(parents=True, exist_ok=True)
    files: list[Path] = []
    specs = analysis.figure_specs()
    images = {}
    for i, spec in enumerate(specs):
        if progress:
            progress("figures", i, len(specs))
        fig = analysis.figure(spec).fig
        saved = save_figure(fig, folder / "figures", spec["id"], formats)
        files += saved
        images.update({spec["id"]: f"figures/{c.name}" for c in saved if c.suffix in (".png", ".svg")})
    tabs = analysis.tables()
    for name, tab in tabs.items():
        path = folder / "tables" / f"{name}.csv"
        tab.to_csv(path)
        files.append(path)
    files.append(write_xlsx(tabs, folder / "tables.xlsx"))
    from . import report

    md_path = folder / "methods.md"
    md_path.write_text(report.markdown_text(analysis), encoding="utf-8")
    files.append(md_path)
    if html:
        from .viz.interactive import save_html

        files.append(save_html(analysis.interactive_map(), folder / "interactive_map.html"))
        files.append(report.html_report(analysis, folder / "report.html",
                                                 images=images if images else None))
    files.append(analysis.project.__class__(analysis.project.data, analysis.project.path)
                    .save(folder / "project.acm.json"))
    if progress:
        progress("figures", len(specs), len(specs))
    return files
