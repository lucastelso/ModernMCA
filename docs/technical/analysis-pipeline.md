# Analysis pipeline

`modernmca.analysis.Analysis` runs a `Project` and keeps every result as an attribute. The GUI recomputes after each
change, so the pipeline is built to redo only what depends on what changed.

```python
from modernmca.analysis import Analysis
from modernmca.project import Project

a = Analysis(Project.load("survey.acm.json")).run()
a.model            # the fitted ModernMCA
a.clusters         # cluster of each individual (display numbering)
a.tables()         # {"eigenvalues": DataFrame, "categories": ..., "hac_clusters": ..., "associations": ...}
fig = a.figure(a.figure_specs()[0])   # an MCAFigure (fig.fig is the matplotlib Figure)
```

## Stages

`run(statistical_tests=None, progress=None, previous=None)` goes through these stages, in order:

| Stage | Result attributes | Depends on |
|---|---|---|
| `mca` | `model` | the reading of the data, active variables, MCA parameters (axes, correction, passive categories, missing policies), orientation, flipped axes, recoding |
| `hac` | `raw_clusters`, `hac` | `mca` + clustering axes, k, consolidation, method |
| `clusters` | `clusters` (renumbered) | `hac` + renumbering and names |
| `supplementary` | `sup_categorical` | `mca` + supplementary variables + plane |
| `weighted` | `sup_weighted` | `mca` + weights file (path, SHA-256, mtime) + permutations and seed |
| `individuals` | `individuals_sup` | `mca` + supplementary individuals file |
| `tests` | `associations`, `cluster_x`, `circularity`, `kruskal`, `correlations`, `robustness` | `mca` + supplementary and numeric variables + permutations, seed, redundancy threshold |
| `tables` | `tables_base()` (cached) | every stage above + category labels, cluster names, plane |

Each stage computes a **signature**, a JSON dump of exactly the inputs it depends on (`Analysis._signature`). With
`previous=` (an analysis already run on the same `Reading` object), a stage whose signature equals the previous one
is not recomputed: its results and the warnings it issued are copied (`_reuse`, `_record`). So changing a colour or a
label redoes only the figures (and the tables, for a label), while changing a role redoes everything.

The statistical tests are the slow part (thousands of permutations). In the GUI they run only on request, in the Tests
panel; `run(statistical_tests=False)` keeps the results of the previous analysis while the `tests` signature does not
change (`_inherit_tests`). The CLI and "Export everything" run them according to `tests.active` in the project.

## Clustering method

`Analysis.hac_method()` picks `"ward"` or `"mixed"`: the project's `clustering.method`, or, with `"auto"`, mixed
clustering above `Analysis.MIXED_THRESHOLD` (8,000) individuals. Ward keeps the N² distances, the mixed method only
the distances between 300 k-means groups. When k is not set, the stage first clusters with k = 2 to get the suggested
k (largest jump) and then reuses the same Ward tree (`linkage=`) for the final cut, which is the same as cutting it
directly.

## Warnings

Core warnings are `MCAWarning` objects (see [Translations and help](i18n-and-help.md)). During `run`, warnings
issued inside each stage are recorded per stage, so a reused stage still reports them; `Analysis.warnings` gathers the
reading's, the stages' and the run's warnings without duplicates. The GUI lists them in the warnings centre, with the
"what to do" text of each code (`action.<code>`).

## Tables

`Analysis.tables()` returns `tables_base()` (MCA, supplementary and clustering tables) plus the tables of the tests
that already ran. `tables_base()` is cached and recomputed only when an input changes; the GUI computes it in the
background (`Analysis.inherit_tables` reuses the previous analysis' tables when nothing changed). Table and column
names are stable identifiers (`core/tables.py`); headers are translated only for display (`app.common.header`,
`report.publication_table`).

## Figures

`Analysis.figure_specs(with_hidden=False)` returns the project's figure list (`figures.list`) or the default list
(category clouds, cloud of individuals, one focus figure per cluster, supplementary individuals, dendrogram, jumps,
eigenvalues, association map), plus the figures added by the user (`figures.extras`), without the hidden ones
(`figures.hidden`) and with the per-figure options (`figures.options[id]`) merged in.

`Analysis.figure(spec, adjust=None, progressive=False)` dispatches on `spec["kind"]`: `categories`, `individuals`,
`subclouds`, `dendrogram`, `jumps`, `eigenvalues`, `associations`. With `progressive=True` the label adjustment only
uses a stored layout; if there is none the figure comes back with `pending=True` and the GUI runs the full adjustment
afterwards (see [Figures and labels](figures-and-labels.md)). Individual labels follow the mode of the figure or of the
Clustering panel (`Analysis._individual_labels`), then the labels forced per individual.

## Command line and export

`cli.generate(project_path, output, formats, tests, html, language, correction)` loads the project, runs the analysis
and calls `export.export_everything`, which writes `figures/`, `tables/`, `tables.xlsx`, `methods.md`, `report.html`,
`interactive_map.html` and a copy of the project. `cli.selftest()` runs the synthetic example end to end and checks
two algebraic identities of the MCA (sum of the eigenvalues, contributions adding up to 100).
