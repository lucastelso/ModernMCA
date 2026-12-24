"""Texts of the "?" button: what each measure, parameter, test or column measures, how to read it, caveats and a
reference.

Each entry of `pt_BR.HELP` and `en.HELP` is {"title", "measures", "reading", "caveats", "ref"}; the catalogs have the
same keys (a test checks that and the coverage of every column shown). `result_reading` words the "In your result"
line with the conventional reading of a value.
"""
from __future__ import annotations

import math
import re

from ..i18n import current_language, language_of, localize_number, tr_in
from . import en, fr, pt_BR

CATALOGS = {"en": en.HELP, "fr": fr.HELP, "pt_BR": pt_BR.HELP}

# columns whose name is not the help key
_ALIASES = {
    "Dim": "coordinate", "Mean point": "mean_point", "Ctr": "contribution", "cos2": "cos2", "v.test": "v_test",
    "eta2": "eta2", "dist_own_center": "ratio", "dist_nearest_other_center": "ratio",
    "pearson_p_asymptotic": "p_asymptotic", "spearman_p_asymptotic": "p_asymptotic",
    "pearson_p_permutation": "p_permutation", "spearman_p_permutation": "p_permutation",
    "variable_a": "variable", "variable_b": "variable", "dropped_variable": "variable", "name": "cluster",
    "n_cluster": "n", "n_in_cluster": "n", "n_categories": "n", "total_weight": "n",
    "pct_benzecri_cum": "pct_benzecri", "pct_greenacre_cum": "pct_greenacre", "pct_raw_cum": "pct_raw",
    "value": "hac_summary", "model": "circularity_test", "axis": "coordinate", "merge": "height",
    "n_clusters_after": "k", "inertia_gain": "height", "pct_inertia_gain": "height",
}


def register(catalogs: dict[str, dict[str, dict]], columns: dict[str, str] | None = None) -> None:
    """Adds the help entries of an app built on ModernMCA (`i18n.register` does the same for messages).

    `catalogs`: {language: {key: entry}}, with the same keys in every language and the fields of ModernMCA's entries.
    `columns`: table columns whose name is not the key of their entry ({column: key}).
    """
    if set(catalogs) != set(CATALOGS):
        raise ValueError(f"catalogs for {sorted(catalogs)}; expected {sorted(CATALOGS)}")
    keys, fields = set(catalogs["en"]), {"title", "measures", "reading", "caveats", "ref"}
    for language, entries_ in catalogs.items():
        if set(entries_) != keys:
            raise ValueError(f"keys that differ from English in {language!r}: {sorted(set(entries_) ^ keys)[:5]}")
        incomplete = sorted(k for k, entry in entries_.items() if set(entry) != fields)
        if incomplete:
            raise ValueError(f"entries without the fields {sorted(fields)}: {incomplete[:5]}")
        clash = sorted(k for k, entry in entries_.items() if CATALOGS[language].get(k, entry) != entry)
        if clash:
            raise ValueError(f"entries that already exist in ModernMCA: {clash[:5]}")
    clash = sorted(c for c, key in (columns or {}).items() if _ALIASES.get(c, key) != key)
    if clash:
        raise ValueError(f"columns that already have an entry in ModernMCA: {clash[:5]}")
    for language, entries_ in catalogs.items():
        CATALOGS[language].update(entries_)
    _ALIASES.update(columns or {})


def column_key(column) -> str:
    """Help key for the name of a table column ('Ctr 2' → 'contribution', 'p_permutation_1' →
    'p_permutation_axis')."""
    if isinstance(column, tuple):
        return "count"
    name = str(column)
    if re.fullmatch(r"p_permutation_\d+", name):
        return "p_permutation_axis"
    base = re.sub(r"\s\d+$", "", name)
    return _ALIASES.get(base, base)


def text(key: str, language: str | None = None) -> dict | None:
    return CATALOGS[language_of(language or current_language())].get(key)


def tooltip(key: str, language: str | None = None) -> str:
    """Short tooltip: the title and the first sentence of "what it measures"."""
    t = text(key, language)
    if not t:
        return ""
    first = t["measures"].split(". ")[0].rstrip(".") + "."
    return tr_in(language_of(language or current_language()), "help.tooltip", title=t["title"], text=first)


def entries(language: str | None = None) -> dict[str, dict]:
    return dict(CATALOGS[language_of(language or current_language())])


def _num(value: float, decimals: int, language: str) -> str:
    s = f"{value:.{decimals}f}"
    return localize_number(s, language)


def result_reading(key: str, value, language: str | None = None, **context) -> str | None:
    """The "In your result" line (e.g. 'V = 0.52: strong association by Cohen's (1988) convention'), or None."""
    language = language_of(language or current_language())
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(v):
        return None
    if key == "V_Cramer":
        level = "strong" if v >= 0.5 else "moderate" if v >= 0.3 else "weak" if v >= 0.1 else "negligible"
        return tr_in(language, f"help.result.v.{level}", v=_num(v, 2, language))
    if key in ("p_permutation", "p_asymptotic", "p_permutation_plane", "p_permutation_axis", "p_value"):
        level = "sig" if v < 0.05 else "marginal" if v < 0.10 else "not"
        return tr_in(language, f"help.result.p.{level}", p=_num(v, 4, language))
    if key == "v_test":
        return tr_in(language, "help.result.vt.high" if abs(v) > 2 else "help.result.vt.low", v=_num(v, 2, language))
    if key == "contribution" and "mean" in context:
        m = context["mean"]
        return tr_in(language, "help.result.ctr.above" if v > m else "help.result.ctr.below", v=_num(v, 2, language),
                     mean=_num(m, 2, language))
    if key == "cos2":
        return tr_in(language, "help.result.cos2.good" if v >= 0.5 else "help.result.cos2.weak", v=_num(v, 2, language))
    if key == "pct_expected_below_5":
        return tr_in(language, "help.result.esp.high" if v > 20 else "help.result.esp.low", v=_num(v, 0, language))
    if key in ("pearson_r", "spearman_rho"):
        a = abs(v)
        level = "strong" if a >= 0.5 else "moderate" if a >= 0.3 else "weak" if a >= 0.1 else "negligible"
        return tr_in(language, f"help.result.r.{level}", r=_num(v, 2, language))
    if key == "RV":
        return tr_in(language, "help.result.rv.high" if v >= 0.9 else "help.result.rv.low", v=_num(v, 3, language))
    if key == "ratio":
        return tr_in(language, "help.result.ratio.typical" if v < 0.5 else "help.result.ratio.borderline", v=_num(v, 2, language))
    if key == "residual":
        return tr_in(language, "help.result.residual.high" if abs(v) > 2 else "help.result.residual.low", v=_num(v, 2, language))
    return None
