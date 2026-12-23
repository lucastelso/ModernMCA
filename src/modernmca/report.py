"""Report of the analysis: methods text, assisted reading of the axes and clusters, and formatted tables.

* `methods_text`: a methods paragraph built from the project and the results (data, kind of MCA, inertia rates,
  interpretation criterion, clustering, supplementary elements, tests, reproducibility).
* `axis_reading` and `cluster_reading`: drafts of the interpretation (the categories that define each side of each
  axis and the over-represented categories in each cluster). They are starting points, to be revised with knowledge
  of the field.
* `publication_table`: a table with translated headers, a fixed number of decimals and the language's decimal
  separator.
* `html_report`: all of that in a single HTML file, with the figures embedded (it opens in any browser, offline).

Every text comes from the translation catalog (keys `report.*`), in the requested language.
"""
from __future__ import annotations

import base64
import datetime as dt
import html
import io
import re
from pathlib import Path

import numpy as np
import pandas as pd

from . import __url__, __version__
from .i18n import CATALOGS, language_of, tr_in


# -------------------------------------------------------------------------------------------------- utilities
def _num(value: float, decimals: int, language: str) -> str:
    text = f"{value:.{decimals}f}"
    return text.replace(".", ",") if language == "pt_BR" else text


def _list(items: list[str], language: str) -> str:
    items = [str(i) for i in items]
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    return ", ".join(items[:-1]) + tr_in(language, "report.and") + items[-1]


def _header(column, language: str) -> str:
    """Translated header of a result column (the same as in the GUI)."""
    if isinstance(column, tuple):
        return " / ".join(map(str, column))
    name = str(column)
    cat = CATALOGS[language]
    if f"col.{name}" in cat:
        return tr_in(language, f"col.{name}")
    m = re.fullmatch(r"(.*?)[ _](\d+)", name)
    if m and f"col.{m.group(1)}#" in cat:
        return tr_in(language, f"col.{m.group(1)}#", n=m.group(2))
    return name


def publication_table(df: pd.DataFrame, language: str = "pt_BR", decimals: int = 2) -> pd.DataFrame:
    """Table ready for the text: translated headers, `decimals` decimal places (p-values with 3) and the language's
    decimal separator. The values become text."""
    language = language_of(language)
    output = pd.DataFrame(index=df.index)
    for col in df.columns:
        series = df[col]
        name = str(col)
        n_decimals = 3 if name.startswith("p_") or name.startswith("p ") or "p_permutation" in name else decimals
        if pd.api.types.is_bool_dtype(series):
            values = series.map(lambda v: "✓" if v else "")
        elif pd.api.types.is_integer_dtype(series):
            values = series.map(lambda v: str(int(v)))
        elif pd.api.types.is_numeric_dtype(series):
            values = series.map(lambda v: "" if pd.isna(v) else _num(float(v), n_decimals, language))
        else:
            values = series.map(lambda v: "" if v is None or (isinstance(v, float) and np.isnan(v)) else str(v))
        output[_header(col, language)] = values
    return output


# ------------------------------------------------------------------------------------------------- methods
def _correction_name(model, language: str) -> str:
    return tr_in(language, f"report.correction.{model.correction_effective_}")


def methods_text(analysis, language: str | None = None) -> list[str]:
    """Paragraphs of the methods text (one or two sentences each)."""
    language = language_of(language or analysis.figure_language())
    a, m = analysis, analysis.model
    cfg = a.cfg
    t = []
    actives = a.variables_by_role("active")
    k_active = int(m.active_mask_.sum())
    passive = len(m.passive_categories_)
    text = tr_in(language, "report.methods.data", n=m.n_individuals_, q=m.n_variables_, k=k_active)
    if passive:
        text += " " + tr_in(language, "report.methods.passive", p=passive)
    t.append(text)
    policies = {}
    for v in actives:
        pol = a.project.variable(v).get("missing", "raise")
        if pol != "raise" and v in m.variables_:
            policies.setdefault(pol, []).append((cfg["variables"].get(v) or {}).get("name") or v)
    if policies:
        parts = [tr_in(language, f"report.missing.{pol}", variables=_list(vs, language)) for pol, vs in policies.items()]
        t.append(tr_in(language, "report.methods.missing", text="; ".join(parts)))
    if cfg.get("recoding"):
        t.append(tr_in(language, "report.methods.recoding", variables=_list(sorted(cfg["recoding"]), language)))
    t.append(tr_in(language, "report.methods.mca", kind=tr_in(language, "report.kind.specific" if m.specific_ else
                                                        "report.kind.standard"), version=__version__))
    x, y = cfg["analysis"]["plane"]
    pct = 100 * (m.explained_variance_ratio_[x] + m.explained_variance_ratio_[y])
    t.append(tr_in(language, "report.methods.inertia", correction=_correction_name(m, language), x=x + 1, y=y + 1,
                   pct=_num(pct, 1, language)))
    t.append(tr_in(language, "report.methods.interpretation", mean=_num(100 / k_active, 2, language)))
    if a.hac is not None:
        c = cfg["clustering"]
        k = a.hac.n_clusters
        if c.get("k") and int(c["k"]) != a.hac.k_suggested:
            because = tr_in(language, "report.hac.chosen", ks=a.hac.k_suggested)
        else:
            because = tr_in(language, "report.hac.jump")
        consol = tr_in(language, "report.hac.consolidation") if c.get("consolidate", True) else ""
        t.append(tr_in(language, "report.methods.hac", e=a.hac.n_axes, consol=consol, k=k, because=because,
                       pct=_num(a.hac.pct_between_inertia, 1, language)))
        if a.hac.mixed:
            t.append(tr_in(language, "report.methods.mixed_hac", g=len(a.hac.group_sizes)))
    sup = a.variables_by_role("supplementary")
    if sup:
        names = [(cfg["variables"].get(v) or {}).get("name") or v for v in sup]
        t.append(tr_in(language, "report.methods.sup", entries=_list(names, language)))
    s = cfg["supplementary"]
    if a.sup_weighted is not None:
        t.append(tr_in(language, "report.methods.weighted", n=a.sup_weighted.shape[0], n_perm=int(s["n_perm"]),
                       seed=int(s["seed"])))
    if a.individuals_sup is not None:
        t.append(tr_in(language, "report.methods.individuals_sup", n=len(a.individuals_sup)))
    if any(getattr(a, name) is not None for name in ("associations", "cluster_x", "circularity", "kruskal",
                                                    "correlations", "robustness")):
        tst = cfg["tests"]
        t.append(tr_in(language, "report.methods.tests", n_perm=int(tst["n_perm"]), seed=int(tst["seed"])))
    if a.robustness is not None:
        t.append(tr_in(language, "report.methods.robustness"))
    sha = (cfg["data"].get("sha256") or "")[:12]
    t.append(tr_in(language, "report.methods.reproduction", sha=sha or "—"))
    return t


# -------------------------------------------------------------------------------------------------- assisted reading
def axis_reading(analysis, language: str | None = None, n_max: int = 6) -> list[str]:
    """One sentence per axis of the plane: the categories with an above-average contribution on each side, and the
    variables that contribute most."""
    language = language_of(language or analysis.figure_language())
    m = analysis.model
    plane = analysis.cfg["analysis"]["plane"]
    n = max(plane) + 1
    actives = m.categories_[m.active_mask_]
    mean = 100 / len(actives)
    ctr = m.column_contributions(n).loc[actives]
    coords = m.column_coordinates(n).loc[actives]
    lbls = analysis.project.labels()
    variables = m.variable_contributions(n)
    names_var = {v: (analysis.cfg["variables"].get(v) or {}).get("name") or v for v in variables.index}
    sentences = []
    for axis in plane:
        c = ctr.iloc[:, axis]
        above = c[c > mean].sort_values(ascending=False)
        sides = {}
        for side, sign in (("neg", -1), ("pos", 1)):
            cats = [k for k in above.index if np.sign(coords.loc[k].iloc[axis]) == sign][:n_max]
            sides[side] = _list([lbls.get(k, k) for k in cats], language)
        pct = _num(100 * m.explained_variance_ratio_[axis], 1, language)
        if sides["neg"] and sides["pos"]:
            sentence = tr_in(language, "report.axis.opposes", n=axis + 1, pct=pct, neg=sides["neg"], pos=sides["pos"])
        elif sides["neg"] or sides["pos"]:
            side = "neg" if sides["neg"] else "pos"
            sentence = tr_in(language, f"report.axis.one_side.{side}", n=axis + 1, pct=pct, cats=sides[side])
        else:
            sentence = tr_in(language, "report.axis.none", n=axis + 1, pct=pct)
        col = variables.iloc[:, axis].sort_values(ascending=False).head(3)
        top = [f"{names_var[v]} ({_num(val, 1, language)}%)" for v, val in col.items()]
        sentence += " " + tr_in(language, "report.axis.variables", entries=_list(top, language))
        sentences.append(sentence)
    return sentences


def cluster_reading(analysis, language: str | None = None, n_max: int = 5, limit: float = 2.0) -> list[str]:
    """One sentence per cluster: its size and the over-represented categories (test value ≥ `limit`)."""
    language = language_of(language or analysis.figure_language())
    if analysis.clusters is None:
        return []
    tabs = analysis.base_tables()
    char = tabs.get("hac_characterization")
    n_total = len(analysis.clusters)
    sentences = []
    for c in sorted(analysis.clusters.unique()):
        name = analysis.cluster_name(c)
        n = int((analysis.clusters == c).sum())
        sub = char[(char["cluster"] == name) & (char["v_test"] >= limit)].sort_values("v_test", ascending=False)
        cats = [tr_in(language, "report.cluster.cat", cat=r["label"], pct=_num(r["pct_in_cluster"], 0, language),
                      general=_num(r["pct_overall"], 0, language)) for _, r in sub.head(n_max).iterrows()]
        label = name if name != str(c) else tr_in(language, "fig.cluster", n=c)
        if cats:
            sentences.append(tr_in(language, "report.cluster", name=label, n=n, pct=_num(100 * n / n_total, 0, language),
                                cats="; ".join(cats)))
        else:
            sentences.append(tr_in(language, "report.cluster.none", name=label, n=n,
                                pct=_num(100 * n / n_total, 0, language)))
    return sentences


def citation(language: str = "pt_BR") -> str:
    return tr_in(language_of(language), "report.cite", version=__version__, year=dt.date.today().year, url=__url__)


def markdown_text(analysis, language: str | None = None) -> str:
    """Methods, assisted reading and citation in Markdown (to paste into a text editor)."""
    language = language_of(language or analysis.figure_language())
    parts = [f"## {tr_in(language, 'report.sec.methods')}", "", " ".join(methods_text(analysis, language)), "",
              f"## {tr_in(language, 'report.sec.reading')}", "", f"*{tr_in(language, 'report.draft')}*", ""]
    parts += [f"- {f}" for f in axis_reading(analysis, language)]
    clusters = cluster_reading(analysis, language)
    if clusters:
        parts += [""] + [f"- {f}" for f in clusters]
    parts += ["", f"## {tr_in(language, 'report.sec.cite')}", "", citation(language), ""]
    return "\n".join(parts)


# ------------------------------------------------------------------------------------------------- HTML
_STYLE = """
body { font-family: Georgia, 'DejaVu Serif', serif; max-width: 980px; margin: 2em auto; padding: 0 1em; color: #222;
       line-height: 1.45; }
h1 { font-size: 1.7em; } h2 { margin-top: 1.8em; border-bottom: 1px solid #ccc; padding-bottom: .2em; }
.note { color: #666; font-style: italic; } figure { margin: 1.5em 0; text-align: center; }
figure img { max-width: 100%; } figcaption { color: #555; font-size: .95em; }
table { border-collapse: collapse; margin: .8em 0 1.6em; font-size: .9em; }
th, td { border-bottom: 1px solid #ddd; padding: .25em .6em; text-align: right; }
th:first-child, td:first-child { text-align: left; } thead th { border-bottom: 2px solid #444; }
caption { text-align: left; font-weight: bold; margin-bottom: .3em; }
"""


def _table_html(df: pd.DataFrame, title: str) -> str:
    table = df.to_html(escape=True, border=0, index=True)
    return table.replace(">", f"><caption>{html.escape(title)}</caption>", 1)  # right after <table ...>


def figure_name(analysis, spec: dict, language: str) -> str:
    """Name of a figure (the same as the GUI tabs)."""
    if spec.get("name") or spec.get("title"):
        return str(spec.get("name") or spec.get("title"))
    fid = spec["id"]
    if fid.startswith("cluster_highlight_"):
        c = int(fid.rsplit("_", 1)[1])
        name = analysis.cluster_name(c)
        return tr_in(language, "ui.figure.highlight", name=name if name != str(c) else tr_in(language, "fig.cluster", n=c))
    key = f"ui.figure.{fid}"
    return tr_in(language, key) if key in CATALOGS[language] else fid


def _figure_png(fig) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150, bbox_inches="tight", facecolor="white")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def report_tables(analysis, language: str) -> list[tuple[str, pd.DataFrame]]:
    """The tables of the report, already formatted for publication."""
    tabs = analysis.base_tables()
    m = analysis.model
    output = []
    auto = tabs["eigenvalues"]
    corr = {"benzecri": "pct_benzecri", "greenacre": "pct_greenacre"}.get(m.correction_effective_, "pct_raw")
    cols = ["eigenvalue", "pct_raw"] + ([corr, f"{corr}_cum"] if corr != "pct_raw" else ["pct_raw_cum"])
    output.append((tr_in(language, "report.tab.eigenvalues"),
                  publication_table(auto[[c for c in cols if c in auto]].head(10), language, 3)))
    above = tabs["above_mean"]
    output.append((tr_in(language, "report.tab.above", mean=_num(above.attrs.get("mean_contribution", 0), 2, language)),
                  publication_table(above.drop(columns=["variable"], errors="ignore").set_index("label"), language)))
    output.append((tr_in(language, "report.tab.variables"), publication_table(tabs["variables"], language)))
    if "supplementary_categorical" in tabs:
        sup = tabs["supplementary_categorical"]
        cols = ["label", "n"] + [c for c in sup.columns if str(c).startswith(("Dim ", "v.test "))]
        output.append((tr_in(language, "report.tab.supplementary"),
                      publication_table(sup[[c for c in cols if c in sup]].set_index("label"), language)))
    if "hac_characterization" in tabs:
        char = tabs["hac_characterization"]
        char = char[char["v_test"] >= 2]
        cols = ["cluster", "label", "pct_in_cluster", "pct_overall", "v_test", "p_value"]
        output.append((tr_in(language, "report.tab.clusters"),
                      publication_table(char[cols].set_index("cluster"), language)))
    return output


def html_report(analysis, path, language: str | None = None, figures: bool = True,
                   images: dict | None = None) -> Path:
    """Writes the full report (methods, assisted reading, figures, tables, reproducibility) to an HTML file.

    Without `images`, the figures are embedded (PNG at 150 dpi): the file is standalone. With `images` ({figure id:
    path relative to the HTML}), the report points to the files already written (what Export everything does)."""
    language = language_of(language or analysis.figure_language())
    path = Path(path)
    e = html.escape
    parts = [f"<!DOCTYPE html><html lang=\"{'pt-BR' if language == 'pt_BR' else 'en'}\"><head><meta charset=\"utf-8\">",
              f"<title>{e(tr_in(language, 'report.title'))}</title><style>{_STYLE}</style></head><body>",
              f"<h1>{e(tr_in(language, 'report.title'))}</h1>",
              f"<p class=\"note\">{e(tr_in(language, 'report.generated', date=dt.date.today().isoformat(), version=__version__))}"
              "</p>",
              f"<h2>{e(tr_in(language, 'report.sec.methods'))}</h2>",
              "<p>" + e(" ".join(methods_text(analysis, language))) + "</p>",
              f"<h2>{e(tr_in(language, 'report.sec.reading'))}</h2>",
              f"<p class=\"note\">{e(tr_in(language, 'report.draft'))}</p>",
              "<ul>" + "".join(f"<li>{e(f)}</li>" for f in axis_reading(analysis, language)) + "</ul>"]
    clusters = cluster_reading(analysis, language)
    if clusters:
        parts.append("<ul>" + "".join(f"<li>{e(f)}</li>" for f in clusters) + "</ul>")
    if figures:
        parts.append(f"<h2>{e(tr_in(language, 'report.sec.figures'))}</h2>")
        for spec in analysis.figure_specs():
            legend = figure_name(analysis, spec, language)
            if images is not None:
                if spec["id"] not in images:
                    continue
                font = e(str(images[spec["id"]]).replace("\\", "/"))
            else:
                try:
                    fig = analysis.figure(spec)
                except Exception:  # noqa: BLE001 - a figure that does not apply (associations without the test) is left out
                    continue
                font = f"data:image/png;base64,{_figure_png(fig.fig)}"
            parts.append(f"<figure><img alt=\"{e(str(legend))}\" src=\"{font}\">"
                          f"<figcaption>{e(str(legend))}</figcaption></figure>")
    parts.append(f"<h2>{e(tr_in(language, 'report.sec.tables'))}</h2>")
    for title, tab in report_tables(analysis, language):
        parts.append(_table_html(tab, title))
    parts.append(f"<h2>{e(tr_in(language, 'report.sec.cite'))}</h2><p>{e(citation(language))}</p>")
    parts.append("</body></html>")
    path.write_text("\n".join(parts), encoding="utf-8")
    return path
