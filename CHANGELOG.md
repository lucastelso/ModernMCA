# Changelog

All notable changes to ModernMCA (en français : [CHANGELOG.fr.md](CHANGELOG.fr.md); em português:
[CHANGELOG.pt-BR.md](CHANGELOG.pt-BR.md)). The format follows [Keep a Changelog](https://keepachangelog.com/) and the
project uses [semantic versioning](https://semver.org/). Every version has a section in each file; the GitHub release
notes are built from them.

## [0.5.1] - 2026-12-25

Better figures and faster analyses of thousands of individuals. The numbers are the same as in 0.5.0.

### Added

- `docs/technical/embedding.md`: the functions that draw the figures are now among the names that another program can
  rely on.
- `viz.labels.place(..., watch=...)`: a program that no longer needs the figure can stop the placement of its labels.

### Changed

- **Text size of the figures**: the option now also reaches the labels of the categories, the legends and the titles of
  the axes, that kept a fixed size. With the default size, the figures are the same.
- **Shades of grey**: the labels are written in a dark grey, readable over the light shapes; from the seventh group or
  cluster on, the same shapes come back hollow, instead of repeating the first ones.
- **Robustness**: the comparison of planes (RV) no longer builds tables of individuals by individuals. With 5,000
  individuals and 12 variables, the variants take 12 s instead of 63 s, with the same values.
- **Clusters and numeric variables** with thousands of individuals: the consolidation and the permutation test of the
  correlations with the axes are about 4 times faster, and every permutation test takes less memory, with the same
  results.

## [0.5.0] - 2026-12-24

For programs built on ModernMCA. The desktop app and its results are the same as in 0.4.0.

### Added

- **Data in memory**: `analysis.Analysis(project, reading=..., weights=..., individuals=...)` accepts pandas tables in
  the place of the files named in the project, with the same results. `inputs.from_dataframe` prepares the main table.
- **Messages and help of another app**: `i18n.register` and `help.register` add its texts to ModernMCA's catalogs, in
  every language, so the "?" buttons and the table headers find them.
- **`stattests.index_blocks`** is now public: the seeded permutations of the tests, for other tests to use.
- `docs/technical/embedding.md` lists what another program can rely on. From this
  version on, changes to those names are described here.

### Changed

- **Lighter import**: `import modernmca`, `modernmca.i18n`, `modernmca.help` and `modernmca.app.theme` no longer load
  pandas, scipy and matplotlib; `ModernMCA` is loaded at first use.

## [0.4.0] - 2026-12-23

French, an English codebase open to contributions, and technical documentation.

### Added

- **French**: the whole interface, the "?" help, figures, the report and the command line, a French example
  (*enquête culturelle*), the README, the user guide and the changelog. The interface follows the system language
  (English, French or Portuguese); **File → Preferences** changes it, and the figure language can be chosen apart.
- **Contributing guides** in English, French and Portuguese, and the **technical documentation**
  (`docs/technical/`: architecture, analysis pipeline, project file, translations, figures and labels, GUI, tests,
  packaging).

### Changed

- **The code is now in English** (modules, functions, parameters, comments and messages for developers), so that
  anyone can read and contribute. This changes the names of the Python library: for example `modernmca.analise` is
  now `modernmca.analysis`, `core.testes` is `core.stattests`, `orientar` is `orient` and
  `hierarchical_clustering(n_classes=..., consolidar=...)` takes `n_clusters` and `consolidate`. The Portuguese names
  of the missing-value policies and corrections (`passiva`, `bruta`…) are still accepted.
- **Project files use schema 2**, with English keys. Projects saved by 0.1 to 0.3 open as before and are saved in the
  new schema (they no longer open in 0.3.x after that).
- **Command line**: `modernmca generate project.acm.json --output folder/` with `--formats`, `--no-tests`,
  `--no-html`, `--correction raw|benzecri|greenacre` and `--language`. The old Portuguese spellings (`gerar`,
  `--saida`…) still work.
- **Exported files and columns have English names**: `figures/`, `tables/`, `tables.xlsx`, `methods.md`,
  `report.html`, `interactive_map.html`, and columns such as `Ctr 1`, `v.test 1` and `variable_a` (the interface and
  the report still show the headers in your language).
- Preferences (language, appearance, recent files) are kept from the previous version.

### Fixed

- The between-cluster inertia in the Clustering panel used a decimal point in every language.
- In the cluster profiling and in cluster × variables, the type of variable and the cluster are shown in the interface
  language.

## [0.3.1] - 2026-12-23

Light or dark appearance.

### Added

- **Appearance**: light, dark or the system's, in **View → Appearance** and **File → Preferences**. It applies at
  once, without reopening the window or recomputing the analysis, and is remembered. Figures keep their white
  background, as in the exported file.

### Fixed

- Texts and highlights with fixed colours are now readable on a dark background, also when the system itself is dark:
  the result line of the help, hints and captions, the blue and red test values, rare categories, error messages,
  instruction strips, marker icons and checkboxes.
- OK in Preferences no longer reopens the window when the language did not change.

## [0.3.0] - 2026-12-23

Faster, easier to use, and with new geometric data analysis features.

### Added

- **Individual labels** in the clustering figures, in the Clustering panel: automatic (up to 200), all, none, only the
  highlighted cluster, the typical or borderline ones of each cluster, the highest contribution or cos² in the plane,
  and those picked by hand (searchable list or right-click on the point); label text from any column of the file;
  dendrogram with every leaf. Right-click to change the labels of one figure only.
- **Interface**: start screen with the steps and recent files; instruction strips in the panels; undo and redo;
  warnings centre with what to do about each one; sortable tables with search, copy (Ctrl+C), save and highlights;
  Categories panel with search, counts and batch editing; tooltips on points and click to select the row in the table;
  figure bar with Save figure (300 dpi) and Copy; Cancel button.
- **Data preparation** in the project: merge, rename and treat categories as missing without touching the file;
  warning and dialog for rare categories (< 5%).
- **New figures** (Figures → New figure…): individuals by category of any variable with concentration and confidence
  ellipses, clouds in other planes, trajectories of ordinal variables, bootstrap ellipses of categories; title and size
  per figure; supplementary individuals in the cloud of individuals.
- **Report**: methods text built from the project, assisted reading of the axes and clusters, publication-ready tables
  and an HTML report (also in Export everything, with `metodos.md`).
- **Mixed clustering** (k-means + Ward) for many individuals: 20,000 individuals in under 1 s and 0.2 GB (before, 13 s
  and 3.3 GB). Automatic above 8,000 individuals.

### Changed

- **Performance**: label placement uses its own engine with the adjustText algorithm and the same positions, up to 7
  times faster; the figure shows up at once and the labels settle afterwards; layouts are cached on disk; only what
  depends on a change is recomputed; tables are computed in the background. On the example, the first figure appears
  in about 1 s (before, 7.5 s).
- Test results stay in the panel while data, roles and clusters do not change.
- The interactive map uses the shape and colour chosen for each category.

### Fixed

- The "save" button of the figure bar wrote at screen resolution (~70 dpi); it now writes like Export everything
  (300 dpi).

## [0.2.0] - 2026-12-21

Faster tests, a lighter app, a copyleft license and a new address: <https://github.com/lucastelso/ModernMCA>.

### Changed

- **License: GNU AGPL v3 or later** (it was MIT). ModernMCA stays free software, and any version that is distributed,
  or offered to users over a network, must keep this license and come with its complete source code. Version 0.1.0
  remains under the MIT License. The About window shows the license and a link to the source code.
- **Repository renamed** to `lucastelso/ModernMCA` (the old address redirects).
- **Python 3.12 or newer** (the packages ship Python 3.14); NumPy ≥ 2.0 and pandas ≥ 2.2.2. Tested on Python 3.12,
  3.14 and 3.15, and with the oldest supported versions of the dependencies.
- Dragging a label no longer moves the other labels: the automatic layout is computed for all labels, and a dragged
  label stays exactly where it was dropped, also in the exported figures.

### Performance

- **Permutation tests about 20 times faster** (24.6 s → 1.1 s for the 55 pairs of the fictitious example, with 10,000
  permutations): the χ² of all permuted tables is computed at once, with the same floating-point operations as SciPy,
  and the permutations are shared by all pairs. The p-values are identical to those of version 0.1.0.
- Redrawing a figure after dragging a label or changing a colour is instant (about 6 s → 0.15 s): the label layout is
  kept in a cache.
- The window opens in half the time: SciPy and adjustText are loaded in the background, at the first computation.

### Packages

- **Downloads about 30% smaller** (Windows installer 101 → 71 MB, `.deb` and `.rpm` about 150 → 102 MB, AppImage
  134 → 109 MB): the GTK libraries, Qt plugins the app does not use, the Qt translations of other languages and the
  Python part of Plotly are left out; `.deb` and `.rpm` use xz compression.
- The interface is also tested in a virtual X11 display, on clean Ubuntu, Debian and Fedora installations.

### Fixed

- The Linux packages now carry every X11 (xcb) library that Qt needs: in 0.1.0 the interface did not open on systems
  without `libxcb-icccm4`, `libxcb-keysyms1` or `libxcb-shape0`.

## [0.1.0] - 2026-12-21

First release of the desktop app.

### Added

- **Desktop app** (PySide6) in English and Portuguese, following the system language, with:
  - an import assistant for CSV, XLSX and ODS, as a table of variables or a 0/1 disjunctive table, with automatic
    grouping of the 0/1 columns;
  - panels for variables (role, name, legend group, missing values), categories (label, passive, shape, colour, size,
    label mode), analysis, clustering, supplementary elements and tests;
  - an **inertia-rate selector on the toolbar: raw, Benzécri or Greenacre**;
  - a "?" button on every measure, parameter, test and table column, with a reading of the current result, plus a
    searchable guide to the measures;
  - draggable labels saved in the project, background recomputation, and **Export everything** (figures in PNG
    300 dpi, SVG and PDF, CSV and XLSX tables, interactive HTML map, project file);
  - **Help → Open example**: a fictitious survey of cultural practices.
- **Statistical core** (`modernmca.core`): standard, specific (passive categories) and fuzzy MCA; supplementary
  categories, weighted profiles with permutation tests, and supplementary individuals; Ward clustering with
  consolidation, k suggested by the largest jump, and description of the clusters by test values; χ² with permutation
  p-values, Cramér's V, adjusted residuals, Kruskal-Wallis, correlations, circularity test and robustness (RV,
  Procrustes, cluster agreement).
- **Project file** `.acm.json` and the command line: `modernmca gerar` (with `--correcao bruta|benzecri|greenacre`)
  and `modernmca --selftest`.
- **Packages**: Windows installer and portable zip, `.deb`, `.rpm` and AppImage, built and tested on GitHub Actions.

### Fixed (compared with the 2026 scripts kept in `legado/`)

- `fit` no longer overwrites `n_components`, so `get_params` and `clone` work.
- Inertia rates are computed for every axis (planes 3 × 4 and beyond), and the 1/Q threshold is the same strict
  inequality everywhere.
- Empty categories and constant variables are removed with a warning instead of distorting Q and the corrected rates;
  missing values follow an explicit policy.
- The consolidation loop of the clustering has an iteration limit; unknown categories in `transform` are ignored with
  a warning.
- The permutation tests are vectorized and give the same p-values as the original loops, with the same seed.
- The legend of the category cloud shows opaque markers.
