# Changelog

All notable changes to ModernMCA (em português: [CHANGELOG.pt-BR.md](CHANGELOG.pt-BR.md)). The format follows
[Keep a Changelog](https://keepachangelog.com/) and the project uses [semantic versioning](https://semver.org/). Every
version has a section in both files; the GitHub release notes are built from the two.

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
