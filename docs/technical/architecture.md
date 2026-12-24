# Architecture

ModernMCA is a single Python package, `modernmca`, with a statistical core that does not depend on the GUI, a layer
that runs a project, figure and report modules, and two front ends: the command line and a PySide6 desktop app.

```
                      ┌──────────────┐      ┌───────────────┐
  data file ─────────▶│ core.inputs  │      │   project.py  │◀──── .acm.json
                      └──────┬───────┘      └───────┬───────┘
                             │ table of variables   │ settings
                             ▼                      ▼
                      ┌─────────────────────────────────────┐
                      │ analysis.Analysis.run(previous=...) │  stages with signatures
                      │  core.mca → core.hac → supplementary │
                      │  → stattests / robustness → tables   │
                      └──────┬───────────────┬──────────────┘
                             │               │
            ┌────────────────┘               └──────────────┐
            ▼                                               ▼
   viz.* (matplotlib figures, Plotly map)          report.py, export.py
            │                                               │
            └──────────────┬────────────────────────────────┘
                           ▼
              app/ (PySide6 GUI)     cli.py (modernmca generate, --selftest)
```

## Packages

| Path | Role |
|---|---|
| `modernmca/core/` | The statistical core. No Qt, no matplotlib, no project file: plain pandas/numpy/scipy. |
| `modernmca/analysis.py` | `Analysis`: runs a `Project` stage by stage and keeps every result; makes figures on demand. |
| `modernmca/project.py` | `Project`: the `.acm.json` file (defaults, load/save, schema migration, queries). |
| `modernmca/viz/` | Figures (matplotlib without pyplot) and the interactive map (a plotly.js dictionary). |
| `modernmca/report.py` | Methods text, assisted reading, publication tables and the HTML report. |
| `modernmca/export.py` | "Export everything": figures, CSV/XLSX tables, map, report, methods text, project copy. |
| `modernmca/cli.py` | `modernmca generate` and `modernmca --selftest`. |
| `modernmca/app/` | The desktop GUI (`modernmca-gui`). |
| `modernmca/i18n/` | Translation catalogs (`en`, `fr`, `pt_BR`) and the language registry. |
| `modernmca/help/` | Texts of the "?" buttons, per language. |
| `modernmca/example.py`, `examples/` | Synthetic data for the selftest and tests; the fictitious survey shipped with the app. |

### The core

* `core/mca.py` — `ModernMCA`, a scikit-learn transformer (`BaseEstimator`, `TransformerMixin`; scikit-learn itself
  is optional, `core/_base.py` provides minimal mixins). Standard, specific (passive categories) and fuzzy MCA, the
  three inertia rates, orientation and flipping of axes, interpretation tables, and methods that delegate to the
  modules below.
* `core/inputs.py` — reading CSV/XLSX/ODS as text, detecting the identifier column and the format (table of
  variables or 0/1 disjunctive table), grouping 0/1 columns into variables, missing-value policies, recoding.
* `core/supplementary.py` — supplementary categorical variables, weighted categories with a permutation test, and
  supplementary individuals (transition formula).
* `core/hac.py` — Ward clustering (`ward_hac`, scipy linkage + `fcluster` + consolidation), mixed clustering for many
  individuals (`mixed_hac`: k-means++ then weighted Ward), cluster characterization (hypergeometric test values),
  typical and atypical individuals, profiles.
* `core/stattests.py` — association tests (χ² with permutation p-values, Cramér's V, residuals), the association
  matrix, cluster × variables, the circularity test, Kruskal-Wallis and correlations.
* `core/robustness.py` — RV and Procrustes similarity, Tucker congruence, cluster pairing, dropping one variable at a
  time.
* `core/tables.py` — the result tables with stable column identifiers.
* `core/ellipses.py` — concentration and confidence ellipses, partial bootstrap of the categories.
* `core/messages.py` — `MCAWarning` and `MCAError`, whose code is a catalog key (see
  [Translations and help](i18n-and-help.md)).

The core never formats text for the user: it raises codes and returns numbers. That is what lets the same results
show in any language and be compared bit for bit with the thesis results.

## Data flow

1. `core.inputs.load(path)` reads every cell as text (`dtype=str`, the first column as index when it identifies the
   individuals) and returns a `Reading` with the table of variables. A disjunctive table is converted to a table of
   variables, so both inputs follow the same path. Category names are always `f"{variable}_{category}"`.
2. `Analysis` applies the project's recoding (`inputs.recode`), keeps the variables by role and fits `ModernMCA` on
   the active ones.
3. The later stages (clustering, supplementary elements, tests) take the fitted model; see
   [Analysis pipeline](analysis-pipeline.md).
4. `Analysis.tables()` returns every result table by identifier; `Analysis.figure(spec)` draws one figure from a
   specification (a dictionary with `id`, `kind` and options); `Analysis.figure_specs()` lists the project's figures.
5. The GUI shows the tables and figures and writes every change back to `Project.data`; the CLI and "Export
   everything" call `export.export_everything`.

## Dependencies

numpy, pandas, scipy (linear algebra, χ², hierarchical clustering), matplotlib (figures), openpyxl and odfpy
(spreadsheets), plotly (only its plotly.js and theme files, for the interactive map), PySide6 (GUI). scikit-learn is
optional. The `dev` group adds pytest, pytest-qt, adjustText (reference for the label engine) and prince (reference
for the MCA). The `packaging` group adds PyInstaller.

## Design decisions worth knowing

* **Regression first.** The app reproduces the published results of a thesis bit for bit; the golden tests guard the
  algorithms (see [Testing](testing.md)). The regression invariants are listed in `CLAUDE.md` and must not change
  without reviewing those tests.
* **Determinism.** Permutations use `numpy.random.default_rng(seed)` in a fixed order; the label engine is
  deterministic; the mixed clustering seeds k-means with the project seed.
* **No pyplot.** Figures are `matplotlib.figure.Figure` objects with an Agg canvas, drawn inside `viz.style.context`,
  so the global matplotlib state is never touched (important inside the GUI).
* **Stable identifiers, translated display.** Column names, table names, figure ids and project keys are English
  identifiers; only what is shown goes through the catalogs.
