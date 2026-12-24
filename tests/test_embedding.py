"""Use of ModernMCA from another app: data in memory, catalogs of the app and light imports."""
from __future__ import annotations

import subprocess
import sys
import warnings

import numpy as np
import pandas as pd
import pytest

import modernmca
from modernmca import help, i18n
from modernmca.analysis import Analysis
from modernmca.core import inputs
from modernmca.core.messages import MCAError
from modernmca.project import Project

SETTINGS = {"variables": {"Midia": {"role": "supplementary"}, "Nota": {"role": "numeric"}},
            "supplementary": {"n_perm": 99}, "tests": {"n_perm": 99}}


def _run(analysis: Analysis, **options) -> Analysis:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return analysis.run(**options)


@pytest.fixture
def tables(X_synth):
    X = X_synth.assign(Nota=np.arange(60) / 4)
    X.iloc[3, 0] = np.nan
    X.iloc[4, 1] = "  " + str(X.iloc[4, 1])
    W = pd.DataFrame({"P1": np.arange(60) / 7, "P2": 1}, index=X.index)
    return X, W, X_synth.iloc[:5].drop(columns="Midia").rename(index=lambda i: f"new {i}")


def _settings():
    import copy
    return {**copy.deepcopy(SETTINGS), "variables": {**SETTINGS["variables"]}}


def test_data_in_memory_give_the_same_results_as_files(tables, tmp_path):
    X, W, new = tables
    project = Project(_settings())
    first = X.columns[0]
    project.data["variables"][first] = {"missing": "category"}
    in_memory = _run(Analysis(Project(project.data), reading=X, weights=W, individuals=new))
    for name, table in (("data", X), ("weights", W), ("new", new)):
        table.to_csv(tmp_path / f"{name}.csv")
    project.set_data(tmp_path / "data.csv")
    for section, name in (("weighted", "weights"), ("individuals", "new")):
        project.data["supplementary"][section] = {}
        project.set_data(tmp_path / f"{name}.csv", project.data["supplementary"][section])
    from_files = _run(Analysis(project))
    a, b = in_memory.tables(), from_files.tables()
    assert set(a) == set(b) and {"supplementary_weighted", "supplementary_individuals", "correlations"} <= set(a)
    for name in a:
        pd.testing.assert_frame_equal(a[name], b[name], check_names=False, obj=name)


def test_stages_reused_with_data_in_memory(tables):
    X, W, new = tables
    reading = inputs.from_dataframe(X.drop(X.index[3]))
    base = _run(Analysis(Project(_settings()), reading, W, new), statistical_tests=False)
    same = _run(Analysis(Project(_settings()), reading, W.copy(), new.copy()), statistical_tests=False, previous=base)
    assert same.model.F_ is base.model.F_ and same._raw_weighted is base._raw_weighted
    assert same.individuals_sup is base.individuals_sup
    changed = W.copy()
    changed.iloc[0, 0] += 1
    other = _run(Analysis(Project(_settings()), reading, changed, new), statistical_tests=False, previous=base)
    assert other.model.F_ is base.model.F_ and other._raw_weighted is not base._raw_weighted
    assert other.load_data(reload=True) is reading  # there is no file to read again


def test_table_in_memory_with_repeated_individuals_or_id_column(X_synth):
    with pytest.raises(MCAError):
        inputs.from_dataframe(pd.concat([X_synth, X_synth.iloc[:1]]))
    named = X_synth.assign(id="x")
    assert list(inputs.from_dataframe(named.rename_axis(None)).variables.columns) == list(named.columns)


@pytest.fixture
def restore_catalogs():
    messages = {k: dict(v) for k, v in i18n.CATALOGS.items()}
    entries, aliases = {k: dict(v) for k, v in help.CATALOGS.items()}, dict(help._ALIASES)
    yield
    for current, saved in ((i18n.CATALOGS, messages), (help.CATALOGS, entries)):
        for language in current:
            current[language].clear()
            current[language].update(saved[language])
    help._ALIASES.clear()
    help._ALIASES.update(aliases)


def test_messages_of_another_app(restore_catalogs):
    catalogs = {"en": {"app.hello": "Hello {name}"}, "fr": {"app.hello": "Bonjour {name}"},
                "pt_BR": {"app.hello": "Olá, {name}"}}
    i18n.register(catalogs)
    i18n.register(catalogs)  # registering twice changes nothing
    assert i18n.tr_in("fr", "app.hello", name="Ana") == "Bonjour Ana"
    with pytest.raises(ValueError, match="expected"):
        i18n.register({"en": {}})
    with pytest.raises(ValueError, match="differ"):
        i18n.register({**catalogs, "fr": {}})
    before = i18n.tr_in("en", "ui.help.reading")
    with pytest.raises(ValueError, match="already exist"):
        i18n.register({language: {"ui.help.reading": "x"} for language in i18n.LANGUAGES})
    assert i18n.tr_in("en", "ui.help.reading") == before


def test_help_of_another_app(restore_catalogs):
    entry = {"title": "E–I index", "measures": "Ties outside against inside.", "reading": "", "caveats": "", "ref": ""}
    help.register({language: {"ei_index": entry} for language in help.CATALOGS}, columns={"EI": "ei_index"})
    assert help.column_key("EI") == "ei_index" and "E–I index" in help.tooltip("ei_index", "en")
    with pytest.raises(ValueError, match="fields"):
        help.register({language: {"other": {"title": "x"}} for language in help.CATALOGS})
    with pytest.raises(ValueError, match="columns"):
        help.register({language: {} for language in help.CATALOGS}, columns={"Ctr": "ei_index"})


def test_catalogs_and_theme_do_not_load_the_statistical_libraries():
    code = ("import sys, modernmca, modernmca.i18n, modernmca.help, modernmca.app.theme; "
            "print([m for m in ('pandas', 'scipy', 'matplotlib', 'modernmca.core') if m in sys.modules])")
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert result.stdout.strip() == "[]"
    from modernmca.core.mca import ModernMCA

    assert modernmca.ModernMCA is ModernMCA and "ModernMCA" in dir(modernmca)
    with pytest.raises(AttributeError):
        modernmca.nonexistent  # noqa: B018
