# ModernMCA: a Multiple Correspondence Analysis app

Work happens on the `app` branch (never directly on `main`), one phase at a time, with the author's review between
phases unless the author says otherwise. `docs/plano_app.md` (not versioned) holds the original plan.

## Rules

- **Development language is English**: code (modules, identifiers, comments, docstrings), tests, commit messages, CI,
  scripts and the technical documentation. The GUI languages (English, French and Brazilian Portuguese) live only in
  the translation catalogs, the help texts, the example data and the user documentation (READMEs, guides,
  changelogs), always in all three.
- Environment and dependencies only with `uv` (`uv sync`, `uv run pytest`, `uv add`). Python ≥ 3.12 (`.python-version`
  pins 3.14, the one used for the packages; CI tests 3.12, 3.14, 3.15 and the minimum versions of the dependencies).
- **The private fixtures (`tests/private_data/`) never go into git.** The repository is public. No data, results or
  sentences of the thesis in versioned files: the golden tests read everything from the fixtures (including the names
  of variables and figures, in `tests/private_data/golden_names.json`) and are skipped when the folder is missing.
  `.gitignore` also ignores the old name of the folder (`tests/dados_privados/`).
- **The golden tests run before every commit**: `uv run pytest` (with `tests/private_data/` present, no `golden` test
  may be skipped or fail).
- **GUI strings only through the translation catalog** (`modernmca.i18n.tr`, catalogs `i18n/en.py`, `i18n/fr.py` and
  `i18n/pt_BR.py`, registered in `i18n.LANGUAGE_INFO`, always with the same keys). The French texts are written with an
  ordinary space before « : ; ? ! % »; `i18n.fr.typography` turns it into the French no-break spaces. Numbers shown to
  the user go through `i18n.localize_number`/`decimal_comma` (French and Portuguese use a decimal comma): never compare
  the language with `"pt_BR"` to decide it. Core warnings and errors are raised as `MCAWarning`/`MCAError` (`core/messages.py`), with
  a code that is a catalog key. Table column names (`Dim 1`, `Ctr 1`, `v.test 1`, `pct_greenacre` etc.) are stable
  identifiers, used in the regression tests; the GUI translates the headers when showing them.
- Commits without Claude's `Co-Authored-By` line.

## Regression invariants (do not change without reviewing the golden tests)

- `project_supplementary_weighted`: the `rng.permutation` loop (one permutation per iteration, `default_rng(seed)`).
- `hierarchical_clustering`: `linkage(..., "ward")` + `fcluster(maxclust)` + the consolidation loop as it is (the tree
  can be reused, `linkage=`, but not computed another way). The mixed clustering (`mixed_hac`) only kicks in above
  `Analysis.MIXED_THRESHOLD` (8,000) individuals with the automatic method, or when the user picks it.
- Association tests: the same `rng.permutation` calls as the thesis code (the second variable is permuted), the χ² of
  `scipy.stats.chi2_contingency` (with the Yates correction in 2×2 tables, scipy's default) and Cramér's V from
  `contingency.association` (no correction).
- Matrices are read with `dtype=str` and `index_col=0`; category = `f"{variable}_{category}"`.

## Project file

`.acm.json`, schema 2 (English keys and values, `project.SCHEMA`). Schema 1 files (0.1.0 to 0.3.x, Portuguese keys)
are translated by `project.migrate_v1` on load and saved back in schema 2; `tests/data/project_v1.acm.json` (synthetic)
and the private golden project (schema 1) keep the migration tested. A new key needs a default in `project.default()`;
a renamed key needs a migration.

## Structure

- `src/modernmca/core/`: statistical core (`mca.py`: MCA; `inputs.py`: reading and recoding; `supplementary.py`;
  `hac.py`: Ward and mixed clustering; `tables.py`; `robustness.py`; `stattests.py`: association tests; `ellipses.py`:
  subcloud ellipses and partial bootstrap; `messages.py`: warnings and errors);
- `src/modernmca/viz/`: figures (matplotlib without pyplot, inside `style.context`), `subclouds.py` (individuals by
  category), `adjust.py` (label engine), `labels.py` (in-memory and disk cache of the layouts) and the interactive
  map (`interactive.py`, Plotly);
- `src/modernmca/project.py` (the `.acm.json` file), `analysis.py` (runs a project, by stages with signatures:
  `run(previous=...)` reuses what did not change; used by the CLI and the GUI), `export.py` ("Export everything"),
  `report.py` (methods text, assisted reading, HTML report; texts under the `report.*` keys), `cli.py`
  (`modernmca generate`, `modernmca --selftest`; the 0.3.x Portuguese spellings are hidden aliases);
- `src/modernmca/app/`: PySide6 GUI (`modernmca-gui`): `window.py` (main window, recomputation after a 300 ms delay in
  a single-thread QThreadPool, because matplotlib is not thread-safe), `panels.py`, `tests_panel.py`,
  `import_wizard.py`, `canvas.py` (draggable labels with blitting, figure bar), `common.py` ("?" button, guide,
  sortable tables with search, cancellable tasks), `interface.py` (start screen, instructions, warnings, undo,
  recent files, migration of the 0.3.x settings), `figure_dialogs.py` (figure builder), `recode.py` (recoding and rare
  categories), `theme.py` (light, dark or system appearance; highlight colours and auxiliary text always through
  `theme.color` and `theme.secondary_text`, never fixed colours, so they stay readable on dark).
  Statistical tests run in `tests_pool`; figures and computations that use matplotlib, in `pool`;
- `src/modernmca/help/`: texts of the "?" button (`en.py`, `fr.py`, `pt_BR.py`, same keys). Every table column, measure,
  parameter and test shown needs an entry in every language (`tests/test_help.py`). The texts are original and
  general: do not copy sentences or examples from the thesis;
- `src/modernmca/i18n/`: catalogs; `tests/`: public tests with synthetic data and `test_golden.py` with the private
  fixtures (including `tests/private_data/dissertacao.acm.json`, the golden project); `legado/`: versions of June
  2026 (historical, not translated).
- `src/modernmca/example.py` + `src/modernmca/examples/`: synthetic data of the selftest and the fictitious survey of
  cultural practices, one per language (`pesquisa_cultural`, `cultural_survey`, `enquete_culturelle`: the same data,
  only the texts change; Help → Open example, screenshots and README). After changing the generator, run
  `write_examples("src/modernmca/examples")` (`tests/test_example.py` checks the files);
- `packaging/`: PyInstaller (one-dir), AppImage/.deb/.rpm (`linux/build.sh`, nfpm), Inno Setup (`windows/`) and the
  icon (`icons/`); `.github/workflows/`: `ci.yml` (tests) and `release.yml` (tag `v*` → packages, `--selftest` in
  containers and the Release, with the notes of the changelogs);
- `README.md` (English), `README.fr.md` and `README.pt-BR.md`, `docs/guide.md`, `docs/guide.fr.md` and
  `docs/guide.pt-BR.md`, with the images of `docs/img/` (suffix `_en`, `_fr`, `_pt`), made by `scripts/screenshots.py`
  from the fictitious example (never with the private data).

Release: update the version in `pyproject.toml` and `src/modernmca/__init__.py`, write the version's section **in
every changelog** (`CHANGELOG.md`, `CHANGELOG.fr.md` and `CHANGELOG.pt-BR.md`; `tests/test_changelog.py` checks),
create the tag `vX.Y.Z` and push it; the workflow publishes the Release with a body in every language
(`packaging/release_notes.py`, which joins the sections of the changelogs and `packaging/release_notes.{en,fr,pt-BR}.md`).

GUI tests: `pytest-qt` in offscreen mode (`QT_QPA_PLATFORM=offscreen`); on windows created in a test, set
`confirm_on_close = False` (otherwise the "Save changes?" dialog hangs pytest). No code path exercised by a test may
open a modal dialog (`QMessageBox`, `exec()`): offscreen it hangs pytest. Use the status bar or methods that take the
value (e.g. `merge_categories(cats, new)`).

The automatic label adjustment uses the engine in `viz/adjust.py`, an adaptation of adjustText 1.4.0 that gives the
same positions bit for bit (`tests/test_adjust.py` and a golden test check it against adjustText, which is in the
`dev` group; do not change the engine without them). It runs 3000 iterations up to 40 labels, as in the thesis
figures, and fewer above that (`viz/labels.iteration_limit`). The layouts are cached in memory and on disk (positions
only); the tests turn the disk cache off (`tests/conftest.py`).
