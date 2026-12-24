# Testing

```bash
uv run pytest                       # everything (the golden tests are skipped without the private fixtures)
uv run pytest tests/test_mca.py     # one file
uv run pytest -m "not slow"         # skip the long tests
QT_QPA_PLATFORM=offscreen uv run pytest tests/test_app.py   # GUI tests without a display
```

## Layout

| Files | What they check |
|---|---|
| `test_mca.py`, `test_inputs.py`, `test_hac.py`, `test_stattests.py`, `test_robustness.py`, `test_gda.py`, `test_scale.py` | the statistical core on synthetic data: algebraic identities, comparisons with prince and scipy, specific and fuzzy MCA, clustering, tests, ellipses, mixed clustering |
| `test_project.py`, `test_stages.py`, `test_preparation.py`, `test_report.py`, `test_example.py` | the project file and its migration, recomputation by stages, recoding, the report, the shipped examples |
| `test_viz.py`, `test_adjust.py`, `test_individual_labels.py` | figures, the label engine (bit for bit against adjustText) and individual labels |
| `test_app.py`, `test_interface.py` | the GUI with pytest-qt, offscreen |
| `test_i18n.py`, `test_help.py` | catalogs and help texts: same keys in every language, coverage of every code and column |
| `test_readme.py`, `test_changelog.py` | the Python examples of the READMEs run, their images exist, the changelogs agree and the release notes build |
| `test_golden.py` | the golden tests (below) |

Synthetic data come from `modernmca.example.example_data()` (fixture `X_synth` in `conftest.py`); the fictitious
survey from `example.cultural_survey(language=...)`. `conftest.py` fixes the language to Brazilian Portuguese for every
test (`set_language("pt_BR")`) and turns the disk cache of label layouts off.

## Golden tests

ModernMCA reproduces, bit for bit, the results published in a master's thesis. `tests/test_golden.py` checks them
against **private fixtures** in `tests/private_data/`, which are never committed (the repository is public and the
thesis is not yet defended). Without that folder, the golden tests are skipped (`conftest.py` marks them), so CI runs
only the public tests.

The fixtures hold the data matrices, the labels, the cluster settings (`classes.json`), the expected tables written by
the thesis code (`esperado/*.csv`, with the 0.3.x Portuguese column names, renamed on reading by `test_golden.english`),
the thesis project file (`dissertacao.acm.json`, a schema 1 file, which also tests the migration), and
`golden_names.json` with every name specific to the case (variables, figures, expected file names, table rows). Nothing
specific to the thesis is written in the public test file.

The golden tests guard the regression invariants listed in `CLAUDE.md` (the permutation loops, Ward + `fcluster` +
consolidation, the χ² and Cramér's V calls, the reading of the matrices). With the fixtures present, **no golden test may
be skipped or fail** before a commit.

## GUI tests

GUI tests use `pytest-qt` with `QT_QPA_PLATFORM=offscreen` (CI sets it). Rules:

* windows created in a test set `confirm_on_close = False`;
* no exercised code path may open a modal dialog (`QMessageBox`, `exec()`), which hangs offscreen;
* wait for background work with `window.wait()` before asserting;
* settings written by a test (language, theme) are restored at the end.

## Continuous integration

`.github/workflows/ci.yml` runs the suite on Ubuntu with Python 3.12, 3.14 and 3.15, on Windows with Python 3.14, and
once more with the **minimum versions** of the dependencies (`uv pip install --resolution lowest-direct`), so the
declared lower bounds stay true. `release.yml` also runs the tests before building the packages.

## Benchmarks

`scripts/benchmark.py` measures how responsive the GUI is with the fictitious example (first figure, labels adjusted,
changing a colour, a label or the number of clusters, switching tabs, the longest freeze of the GUI thread);
`--warm` measures a second run with the layouts cached.
