"""Reading, format detection and validation of the MCA inputs.

Two input formats:

* **table of variables**: individuals in rows, variables in columns, categories as values;
* **complete disjunctive table** (0/1): one column per category. The columns are grouped into variables by their name
  (`variable=category`, `variable:category` or `variable_category`), and the grouping is validated: in each block,
  each row must add up to 1 (0 means a missing value).

The disjunctive table is converted into a table of variables, so that both inputs follow the same path (and give the
same result). The disjunctive coding used in the fit is our own (no `OneHotEncoder`): the categories of each variable
are in ascending order and are named `f"{variable}_{category}"`.
"""
from __future__ import annotations

import csv
import io
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from .messages import MCAError, warn

# ------------------------------------------------------------------------------------------ missing values
POLICIES_MISSING = ("raise", "passive", "category", "drop")
_POLICY_SYNONYMS = {  # the Portuguese names of 0.3.x are still accepted
    "error": "raise", "raise": "raise", "erro": "raise",
    "passive": "passive", "passiva": "passive",
    "category": "category", "nd": "category", "categoria": "category",
    "exclude": "drop", "exclusion": "drop", "drop": "drop", "excluir": "drop", "exclusao": "drop",
}


def category_name(variable, category) -> str:
    """Name of a category in the disjunctive table and in the result tables."""
    return f"{variable}_{category}"


def missing_policy(policy) -> str:
    """Normalizes the name of a missing-value policy (the Portuguese names of 0.3.x are accepted too)."""
    key = str(policy).strip().lower()
    if key not in _POLICY_SYNONYMS:
        raise MCAError("error.missing_policy", policy=policy, valid=list(POLICIES_MISSING))
    return _POLICY_SYNONYMS[key]


def policies_by_variable(missing, variables) -> dict[str, str]:
    """Missing-value policy of each variable. `missing` is a single policy or {variable: policy}
    (variables absent from the dictionary get 'raise'; the key '*' changes that default)."""
    if isinstance(missing, Mapping):
        default = missing_policy(missing.get("*", "raise"))
        return {v: missing_policy(missing.get(v, default)) for v in variables}
    pol = missing_policy(missing)
    return {v: pol for v in variables}


def _sort_levels(values) -> list:
    """Distinct categories in ascending order (numeric if all of them are numbers; otherwise alphabetical)."""
    unique = list(pd.unique(np.asarray(values, dtype=object)))
    if all(isinstance(v, (int, float, np.integer, np.floating)) and not isinstance(v, bool) for v in unique):
        return sorted(unique)
    return sorted(unique, key=str)


def prepare_variables(X: pd.DataFrame, missing="raise", missing_label="ND", warning_list: list | None = None):
    """Applies the missing-value policy and drops the constant variables.

    Returns `(X_clean, passive_categories, excluded_rows)`:

    * 'drop': rows with a missing value in the variable leave the analysis (warning);
    * 'category': the missing value becomes the category `missing_label` (active);
    * 'passive': the missing value becomes the category `missing_label`, passive (specific MCA);
    * 'raise': an error if there is a missing value.

    A variable with a single category (constant) discriminates nobody, but it would increase Q and distort the 1/Q
    threshold and Benzécri's and Greenacre's rates: it is excluded, with a warning.
    """
    X = X.astype(object).copy()
    policies = policies_by_variable(missing, X.columns)

    exclude = pd.Series(False, index=X.index)
    for var, pol in policies.items():
        if pol == "drop":
            exclude |= X[var].isna()
    excluded = list(X.index[exclude])
    if excluded:
        warn("warning.rows_excluded", warning_list, n=len(excluded), rows=[str(i) for i in excluded])
        X = X.loc[~exclude]

    with_missing = [v for v, pol in policies.items() if pol == "raise" and X[v].isna().any()]
    if with_missing:
        raise MCAError("error.missing", variables=with_missing)

    passive = []
    for var, pol in policies.items():
        if pol in ("category", "passive") and X[var].isna().any():
            n = int(X[var].isna().sum())
            X[var] = X[var].where(X[var].notna(), missing_label)
            if pol == "passive":
                passive.append(category_name(var, missing_label))
            warn("warning.missing_category" if pol == "category" else "warning.missing_passive", warning_list,
                   variable=var, n=n, label=missing_label)

    constants = [v for v in X.columns if X[v].nunique(dropna=True) < 2]
    if constants:
        warn("warning.constant_variable", warning_list, variables=constants)
        X = X.drop(columns=constants)
    return X, passive, excluded


def encode(X: pd.DataFrame):
    """Complete disjunctive table of `X` (no missing values).

    Returns `(Z, categories, variables, levels)`: the 0/1 matrix (float), the name of each column, the variable of
    each column and the categories (original values) of each variable, in column order.
    """
    n = len(X)
    blocks, categories, variables, levels = [], [], [], {}
    for var in X.columns:
        col = X[var]
        nv = _sort_levels(col.dropna().to_numpy())
        levels[var] = nv
        codes = pd.Categorical(col.to_numpy(dtype=object), categories=nv).codes
        Zq = np.zeros((n, len(nv)))
        ok = codes >= 0
        Zq[np.flatnonzero(ok), codes[ok]] = 1.0
        blocks.append(Zq)
        categories += [category_name(var, c) for c in nv]
        variables += [var] * len(nv)
    Z = np.hstack(blocks) if blocks else np.zeros((n, 0))
    return Z, np.asarray(categories), variables, levels


# ------------------------------------------------------------------------------------------------- reading
_VALUES_0 = {"0", "0.0", "0,0", "0.00"}
_VALUES_1 = {"1", "1.0", "1,0", "1.00"}


def _sniff_separator(sample: str) -> str:
    try:
        return csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
    except csv.Error:
        return ","


def read_table(source, sheet=0, sep: str | None = None, encoding: str | None = None) -> pd.DataFrame:
    """Reads CSV (detected separator), XLSX or ODS with every cell as text (empty = missing).

    `source` can be a path or a DataFrame (returned as a copy, with the values converted to text).
    """
    if isinstance(source, pd.DataFrame):
        df = source.copy()
        return df.astype(object).where(df.notna(), np.nan).map(lambda v: v if pd.isna(v) else str(v))
    path = Path(source)
    ext = path.suffix.lower()
    if ext in (".xlsx", ".xlsm", ".xls"):
        return pd.read_excel(path, sheet_name=sheet, dtype=str)
    if ext == ".ods":
        return pd.read_excel(path, sheet_name=sheet, dtype=str, engine="odf")
    raw_bytes = path.read_bytes()
    encodings = [encoding] if encoding else ["utf-8-sig", "cp1252", "latin-1"]
    for enc in encodings:
        try:
            text = raw_bytes.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:  # pragma: no cover - latin-1 decodes any byte sequence
        raise MCAError("error.encoding", file=str(path))
    sep = sep or _sniff_separator("\n".join(text.splitlines()[:20]))
    return pd.read_csv(io.StringIO(text), sep=sep, dtype=str, skipinitialspace=True)


def _binary(df: pd.DataFrame) -> pd.DataFrame | None:
    """The table converted into 0/1 integers, or None if some cell is not 0 or 1 (or is empty)."""
    if df.shape[1] == 0 or df.isna().any().any():
        return None
    values = df.astype(str).apply(lambda s: s.str.strip())
    zeros = values.isin(_VALUES_0)
    some = values.isin(_VALUES_1)
    if not (zeros | some).all().all():
        return None
    return some.astype(int)


def detect_column_id(df: pd.DataFrame) -> str | None:
    """The first column, if it identifies the individuals: distinct values, no empty ones and not only 0/1."""
    if df.shape[1] < 2 or len(df) < 2:
        return None
    first = df.columns[0]
    col = df[first]
    if col.isna().any() or col.duplicated().any():
        return None
    if _binary(df[[first]]) is not None:
        return None
    return first


def detect_format(df: pd.DataFrame) -> str:
    """'disjunctive' if every cell is 0 or 1; otherwise 'variables'."""
    return "disjunctive" if _binary(df) is not None else "variables"


# ---------------------------------------------------------------------------------------------- grouping
SEPARATORS = ("=", ":", "_")


def _common_prefix(columns: list[str], sep: str) -> str:
    parts = [c.split(sep) for c in columns]
    common = []
    for chunks in zip(*[p[:-1] for p in parts]):
        if len(set(chunks)) != 1:
            break
        common.append(chunks[0])
    return sep.join(common)


def _valid_block(B: pd.DataFrame) -> bool:
    sums = B.sum(axis=1)
    if not sums.isin([0, 1]).all() or not (sums == 1).any():
        return False
    return B.shape[1] >= 2 or bool((sums == 1).all())


def group_columns(df01: pd.DataFrame, separator: str = "auto", position: str = "auto") -> dict[str, dict[str, str]]:
    """Groups the 0/1 columns into variables: {variable: {column: category}}.

    `separator`: '=', ':', '_' or 'auto' ('=' or ':' if every column has it; otherwise '_').
    `position`: 'first' (variable before the first occurrence), 'last' (before the last one) or 'validate'
    (default with '_'): variable names can contain '_' too, and each variable is the shortest prefix whose columns
    form a valid block (rows add up to 1); its name is the longest prefix common to the columns of the block.
    """
    columns = [str(c) for c in df01.columns]
    df01 = df01.set_axis(columns, axis=1)
    if separator == "auto":
        separator = next((s for s in ("=", ":") if all(s in c for c in columns)), "_")
    if separator not in SEPARATORS:
        raise MCAError("error.separator", separator=separator, valid=list(SEPARATORS))
    if position == "auto":
        position = "validate" if separator == "_" else "first"

    groups: dict[str, dict[str, str]] = {}
    if position in ("first", "last"):
        for c in columns:
            if separator not in c:
                raise MCAError("error.column_without_separator", column=c, separator=separator)
            var, cat = c.split(separator, 1) if position == "first" else c.rsplit(separator, 1)
            groups.setdefault(var, {})[c] = cat
        for var, mapping in groups.items():
            if (df01[list(mapping)].sum(axis=1) > 1).any():
                raise MCAError("error.invalid_block", variable=var)
        return groups
    if position != "validate":
        raise MCAError("error.separator_position", position=position)

    prefixes: dict[str, list[str]] = {}
    for c in columns:
        parts = c.split(separator)
        for k in range(1, len(parts)):
            prefixes.setdefault(separator.join(parts[:k]), []).append(c)
    remaining = set(columns)
    order = sorted(prefixes, key=lambda p: (p.count(separator), columns.index(prefixes[p][0])))
    for p in order:
        block = [c for c in prefixes[p] if c in remaining]
        if not block or not _valid_block(df01[block]):
            continue
        var = _common_prefix(block, separator) if len(block) > 1 else p
        if var in groups:
            var = p
        groups[var] = {c: c[len(var) + len(separator):] for c in block}
        remaining -= set(block)
    if remaining:
        raise MCAError("error.grouping", columns=[c for c in columns if c in remaining])
    return dict(sorted(groups.items(), key=lambda kv: columns.index(next(iter(kv[1])))))


def disjunctive_to_variables(df01: pd.DataFrame, groups: Mapping[str, Mapping[str, str]],
                              warning_list: list | None = None) -> pd.DataFrame:
    """Converts the 0/1 table into a table of variables. A column with only zeros (empty category) is dropped, with a
    warning; a row with no category in a block becomes missing (warning); a row with more than one is an error."""
    df01 = df01.set_axis([str(c) for c in df01.columns], axis=1)
    data = {}
    for var, mapping in groups.items():
        cols = list(mapping)
        B = df01[cols].to_numpy(dtype=int)
        empty = [c for j, c in enumerate(cols) if B[:, j].sum() == 0]
        if empty:
            warn("warning.empty_column", warning_list, columns=empty)
        sums = B.sum(axis=1)
        if (sums > 1).any():
            raise MCAError("error.invalid_block", variable=var)
        if (sums == 0).any():
            warn("warning.rows_without_category", warning_list, variable=var, n=int((sums == 0).sum()))
        cats = np.array([mapping[c] for c in cols], dtype=object)
        data[var] = np.where(sums == 1, cats[B.argmax(axis=1)], None)
    return pd.DataFrame(data, index=df01.index).astype(object).where(lambda d: d.notna(), np.nan)


def recode(variables: pd.DataFrame, mapping: Mapping[str, Mapping[str, str]] | None) -> pd.DataFrame:
    """Applies the project's recoding: {variable: {original value: new value}}.

    Several values with the same new value become a single category (merge); an empty new value becomes missing. The
    data file does not change: the recoding is redone at each reading. Without a map, returns the table itself."""
    if not mapping or not any(mapping.values()):
        return variables
    V = variables.copy()
    for var, replacements in mapping.items():
        if var not in V.columns or not replacements:
            continue
        replacements = {str(k): v for k, v in replacements.items()}

        def new(value, replacements=replacements):
            if pd.isna(value):
                return value
            v = replacements.get(str(value), value)
            return np.nan if v is None or (isinstance(v, str) and not v.strip()) else (v.strip() if isinstance(v, str) else v)

        V[var] = V[var].map(new).astype(object)
    return V


def suggested_role(column: pd.Series, max_categories: int = 15) -> str:
    """Initial role of a column: 'numeric' (numbers with more than `max_categories` distinct values), 'ignored' (one
    distinct value per row, like a code) or 'active'."""
    valid = column.dropna()
    distinct = valid.nunique()
    numbers = pd.to_numeric(valid.astype(str).str.replace(",", ".", regex=False), errors="coerce")
    if len(valid) and numbers.notna().all() and distinct > max_categories:
        return "numeric"
    if len(valid) > 2 and distinct == len(column):
        return "ignored"
    return "active"


# ---------------------------------------------------------------------------------------------- loading
@dataclass
class Reading:
    """Result of `load`: the table of variables ready for the MCA and what was detected."""

    variables: pd.DataFrame
    file_format: str
    id_column: str | None
    grouping: dict[str, dict[str, str]] | None
    raw: pd.DataFrame
    warnings: list = field(default_factory=list)


def from_dataframe(table: pd.DataFrame) -> Reading:
    """The reading of a table of variables that is already in memory (individuals × variables, identified by the
    index): the same result as `load` gives for the same table in a file, with the index in the first column."""
    name = str(table.index.name or "id")
    while name in set(map(str, table.columns)):
        name += "_"
    raw = table.rename(index=str, columns=str).rename_axis(name).reset_index()
    return load(raw, file_format="variables", id_column=name)


def load(source, file_format: str = "auto", id_column="auto", separator: str = "auto", position: str = "auto",
             sheet=0, grouping: Mapping[str, Mapping[str, str]] | None = None) -> Reading:
    """Reads a file (or DataFrame), detects the id column and the format and returns the table of variables.

    `id_column`: 'auto', None (no identifier) or the name of the column. `file_format`: 'auto', 'disjunctive' or
    'variables'. `grouping` (optional) replaces the automatic grouping of the 0/1 columns.
    If the table is 0/1 but the columns do not form valid blocks, it is read as a table of variables (warning).
    """
    warning_list: list = []
    raw = read_table(source, sheet=sheet)
    raw.columns = [str(c) for c in raw.columns]
    if id_column == "auto":
        id_column = detect_column_id(raw)
    if id_column is not None:
        if id_column not in raw.columns:
            raise MCAError("error.nonexistent_column", column=id_column)
        data = raw.set_index(id_column)
        if data.index.duplicated().any():
            raise MCAError("error.duplicate_id", column=id_column,
                          values=list(data.index[data.index.duplicated()].unique()[:5]))
    else:
        data = raw.copy()
        data.index = pd.RangeIndex(1, len(data) + 1)
    data = data.dropna(how="all")

    automatic = file_format == "auto"
    if automatic:
        file_format = detect_format(data)
    if file_format == "disjunctive":
        df01 = _binary(data)
        if df01 is None:
            raise MCAError("error.not_binary")
        try:
            groups = dict(grouping) if grouping is not None else group_columns(df01, separator, position)
        except MCAError as error:
            if grouping is not None or not automatic or error.code != "error.grouping":
                raise
            warn("warning.binary_as_variables", warning_list, columns=error.context.get("columns", []))
            return Reading(data.astype(object).where(data.notna(), np.nan), "variables", id_column, None, raw, warning_list)
        variables = disjunctive_to_variables(df01, groups, warning_list)
        return Reading(variables, "disjunctive", id_column, groups, raw, warning_list)
    if file_format != "variables":
        raise MCAError("error.format", file_format=file_format)
    variables = data.astype(object).map(lambda v: v.strip() if isinstance(v, str) else v)
    variables = variables.where(variables.notna() & (variables != ""), np.nan)
    return Reading(variables, "variables", id_column, None, raw, warning_list)
