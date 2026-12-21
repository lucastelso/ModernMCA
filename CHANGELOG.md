# Changelog

All notable changes to ModernMCA (em português: [CHANGELOG.pt-BR.md](CHANGELOG.pt-BR.md)). The format follows
[Keep a Changelog](https://keepachangelog.com/) and the project uses [semantic versioning](https://semver.org/). Every
version has a section in both files; the GitHub release notes are built from the two.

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
