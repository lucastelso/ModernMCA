# Using ModernMCA from another app

ModernMCA can be the MCA engine of a larger program. This page lists what such a program may rely on. Everything else,
in particular `app/window.py` and `app/panels.py`, is internal and can change in any version.

## Data in memory

An app that keeps its own data does not need to write files for ModernMCA:

```python
from modernmca.analysis import Analysis
from modernmca.core import inputs

reading = inputs.from_dataframe(table)            # individuals × variables, identified by the index
a = Analysis(settings, reading, weights=W, individuals=new).run()
b = Analysis(changed_settings, reading, weights=W, individuals=new).run(previous=a)
```

* `settings` is a dictionary with the sections of the project file that differ from the defaults (or a `Project`);
* `weights` (individuals × supplementary categories) and `individuals` (supplementary individuals × variables) are
  optional and also identified by the index;
* what is given in memory takes the place of the file named in the project, and the results are the same as those of
  the same tables in files (`tests/test_embedding.py`);
* `run(previous=...)` reuses the stages that did not change when both analyses got the **same `Reading` object**; the
  weights and the supplementary individuals are compared by content.

## Messages and help

`i18n.register(catalogs)` and `help.register(catalogs, columns=...)` add the texts of the app to ModernMCA's catalogs,
so `tr`, the "?" buttons, the guide to the measures and the table headers find them. Every language of
`i18n.LANGUAGES` is required, with the same keys, and an existing key cannot be changed. `i18n.set_language` sets the
language of both.

## Light imports

`import modernmca`, `modernmca.i18n`, `modernmca.help` and `modernmca.app.theme` do not load pandas, scipy or matplotlib:
`modernmca.ModernMCA` is imported at first use. An app can therefore show its window before loading the analyses.

## Stable interface

| Module | What can be used |
|---|---|
| `modernmca` | `ModernMCA`, `__version__` |
| `modernmca.analysis` | `Analysis`, `read_weights` |
| `modernmca.project` | `Project`, `default` |
| `modernmca.core` | `inputs` (`load`, `from_dataframe`, `read_table`, `Reading`), `stattests` (every function without an initial underscore), `robustness`, `hac`, `supplementary`, `messages` |
| `modernmca.viz` | `style`, `markers`, `labels`; the figures `categories.cloud_categories`, `individuals.cloud_individuals`, `subclouds.cloud_by_variable`, `hac.dendrogram`, `hac.jumps_plot`, `eigenvalues.eigenvalue_plot`, that return a `categories.MCAFigure` |
| `modernmca.i18n`, `modernmca.help` | every function without an initial underscore |
| `modernmca.app.theme` | every function without an initial underscore |
| `modernmca.app.common` | `Task`, `Bridge`, `Cancelled`, `PandasTable`, `pandas_table`, `HelpButton`, `HelpWindow`, `with_help`, `MeasuresGuide`, `TextDialog` |
| `modernmca.app.canvas` | `FigureWidget`, `ScaledCanvas` |
| `modernmca.app.interface` | `InstructionStrip`, `TablesBar`, `recent`, `remember`, `clear_recent` |

A change to one of these names or to its arguments is described in the changelog.
