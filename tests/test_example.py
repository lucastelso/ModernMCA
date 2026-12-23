"""The fictitious example shipped with the package (Help → Open example and the README screenshots)."""
from __future__ import annotations

import warnings

import pandas as pd
import pytest

from modernmca.analysis import Analysis
from modernmca.example import cultural_survey, example_path
from modernmca.project import Project


@pytest.mark.parametrize("language", ["pt_BR", "en", "fr"])
def test_example_files_match_generator(language):
    proj = example_path(language)
    assert proj.exists()
    csv = pd.read_csv(proj.with_name(proj.name.replace(".acm.json", ".csv")), index_col=0, dtype=str)
    generated = cultural_survey(language=language).astype(str)
    pd.testing.assert_frame_equal(csv, generated, check_names=False)


@pytest.mark.parametrize("language", ["pt_BR", "en", "fr"])
def test_example_runs_and_has_the_four_clusters(language):
    p = Project.load(example_path(language))
    assert p.warnings == []  # SHA-256 confere
    p.data["figures"]["adjust_labels"] = False
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        a = Analysis(p).run(statistical_tests=False)
    assert a.model.n_variables_ == 8 and len(a.model.row_index_) == 240
    assert a.clusters.nunique() == 4
    # orientation: postgraduate on the right of axis 1, high income at the top of axis 2
    G = a.model.column_coordinates()
    pos = {"en": "Education_postgraduate", "pt_BR": "Escolaridade_pós-graduação", "fr": "Diplôme_troisième cycle"}[language]
    high = {"en": "Income_high", "pt_BR": "Renda_alta", "fr": "Revenu_élevé"}[language]
    assert G.loc[pos, "Dim 1"] > 0 and G.loc[high, "Dim 2"] > 0
