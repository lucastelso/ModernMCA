# ModernMCA technical documentation

This is the documentation for people who want to read, change or extend the code. Users should start with the
[user guide](../guide.md); contributors with [CONTRIBUTING.md](../../CONTRIBUTING.md).

| Document | What it covers |
|---|---|
| [Architecture](architecture.md) | The packages, the layers and how data flows from a file to the figures |
| [Analysis pipeline](analysis-pipeline.md) | `Analysis.run`, its stages, their signatures and what reuses what |
| [Project file](project-format.md) | The `.acm.json` schema 2 and the migration of schema 1 files |
| [Translations and help](i18n-and-help.md) | Catalogs, warning codes, the "?" texts, number formatting, adding a language |
| [Figures and labels](figures-and-labels.md) | The figure functions, the label engine and its caches |
| [GUI](gui.md) | The PySide6 application: window, panels, background tasks, theme, settings |
| [Testing](testing.md) | The test suite, the private golden tests, GUI tests and CI |
| [Using ModernMCA from another app](embedding.md) | Data in memory, catalogs of another app, the stable interface |
| [Packaging and release](packaging-and-release.md) | PyInstaller, the Linux and Windows packages, the release workflow, Nuitka |

Conventions used throughout the code:

* Everything is in English (identifiers, comments, docstrings, commit messages). The GUI languages live in the
  catalogs and help texts only.
* `uv` manages the environment: `uv sync`, `uv run pytest`, `uv run modernmca-gui`.
* Numbers are never formatted for display by hand: use `modernmca.i18n.localize_number`.
* Colours in the GUI come from `modernmca.app.theme` (`color`, `secondary_text`), never fixed values.
* Result tables use stable column identifiers (`Dim 1`, `Ctr 1`, `v.test 1`, `pct_greenacre`…); the GUI and the
  report translate the headers when showing them, the exported files keep the identifiers.
