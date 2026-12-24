<p align="center">
  <img src="packaging/icons/modernmca_128.png" width="96" alt="ModernMCA icon">
</p>

<h1 align="center">ModernMCA</h1>

<p align="center">
  <b>Multiple Correspondence Analysis on your desktop: from a spreadsheet to publication-ready figures, without writing code.</b><br>
  A desktop app for Windows and Linux, plus a Python library with a scikit-learn interface.
</p>

<p align="center">
  <a href="https://github.com/lucastelso/ModernMCA/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/lucastelso/ModernMCA?label=download&color=2ca02c"></a>
  <a href="https://github.com/lucastelso/ModernMCA/actions/workflows/ci.yml"><img alt="Tests" src="https://github.com/lucastelso/ModernMCA/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="Python 3.12+" src="https://img.shields.io/badge/python-3.12%2B-1f77b4">
  <a href="LICENSE"><img alt="AGPL-3.0 license" src="https://img.shields.io/badge/license-AGPL--3.0-blue"></a>
  <img alt="English, French and Portuguese" src="https://img.shields.io/badge/interface-English%20%7C%20Fran%C3%A7ais%20%7C%20Portugu%C3%AAs-ff7f0e">
</p>

<p align="center">
  <b>English</b> · <a href="README.fr.md">Français</a> · <a href="README.pt-BR.md">Português</a> · <a href="docs/guide.md">User guide</a> · <a href="CHANGELOG.md">Changelog</a>
</p>

![ModernMCA main window: the cloud of categories with the inertia selector on the toolbar](docs/img/window_categories_en.png)

---

## What it does

Open a table where individuals are rows and categorical variables are columns, or a complete disjunctive (0/1) table.
ModernMCA runs the analysis, draws the figures and fills the tables while you adjust the settings. Changes are
recomputed in the background.

| | |
|---|---|
| **Inputs** | CSV, XLSX and ODS. Table of variables, or 0/1 indicator table (the 0/1 columns are grouped into variables automatically, and you can review the grouping). Explicit policy for missing values. **Recoding inside the project** (merge, rename, treat as missing) and a guide for rare categories (< 5%), without touching the data file. |
| **MCA** | Standard, **specific MCA** (passive categories, Le Roux & Rouanet) and fuzzy coding. Inertia rates: **raw**, **Benzécri** or **Greenacre**, chosen from the toolbar. |
| **Supplementary elements** | Categorical and numeric variables, supplementary individuals, and a file of weights (for example clients × clusters) projected with a permutation test. |
| **Clustering** | Ward hierarchical clustering on the first axes, number of clusters suggested by the largest jump, optional consolidation, description of the clusters by test values, typical and deviant individuals. Mixed clustering (k-means + Ward) for tens of thousands of individuals. |
| **Tests** | χ² with permutation p-value, Cramér's V, adjusted residuals, heat map of all pairs, cluster × variable, circularity test, Kruskal-Wallis and correlations for numeric variables, robustness (drop each variable in turn). |
| **Help on every number** | A **"?"** button next to each measure, parameter, test and table column explains what it measures, how to read it, what to watch out for, and the reference. When there is a result, it adds a line such as "V = 0.41: moderate association (Cohen, 1988)". |
| **Figures** | Clouds of categories and individuals, cluster outlines, one figure per cluster, dendrogram, jumps, eigenvalues and association heat map. **Individuals by category** with concentration and confidence ellipses, **trajectories** of ordinal variables, **bootstrap ellipses** of categories and any plane (1 × 3, 2 × 3…). Choose the shape, colour and label of each category, choose which **individuals get labels** (typical, borderline, highest contribution, picked by hand) and **drag labels** with the mouse. Figures appear at once; label layouts are cached. |
| **Report** | A **methods paragraph** built from the project, a draft **reading of the axes and clusters**, publication-ready tables and a single-file HTML report. |
| **Export everything** | One click writes the figures (PNG 300 dpi, SVG, PDF), every table (CSV and one XLSX workbook), an interactive HTML map, the report and the project file. |
| **Reproducible** | The whole analysis is saved in a small `.acm.json` project file, which the command line can regenerate (`modernmca generate`). |

<table>
  <tr>
    <td width="50%"><img src="docs/img/window_clusters_en.png" alt="Clustering: individuals with cluster outlines and the description of each cluster"></td>
    <td width="50%"><img src="docs/img/window_tests_en.png" alt="Tests panel: chi-square, permutation p-value, Cramér's V and the heat map of all pairs"></td>
  </tr>
  <tr>
    <td align="center"><sub>Ward clustering on the first axes, with the description of each cluster</sub></td>
    <td align="center"><sub>Association tests with permutation p-values</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/img/wizard_en.png" alt="Import assistant"></td>
    <td width="50%"><img src="docs/img/help_en.png" alt="Help window for Cramér's V"></td>
  </tr>
  <tr>
    <td align="center"><sub>The import assistant detects the format and the identifier column</sub></td>
    <td align="center"><sub>Every "?" explains the measure and reads your result</sub></td>
  </tr>
</table>

## Download

Get the files from the **[latest release](https://github.com/lucastelso/ModernMCA/releases/latest)**.

| System | File | How to install |
|---|---|---|
| Windows 10/11 (64-bit) | `ModernMCA-…-windows-x64-setup.exe` | Run the installer. It is not code-signed yet, so SmartScreen warns the first time: **More info → Run anyway**. A portable `.zip` is also available. |
| Ubuntu, Debian, Mint | `modernmca_…_amd64.deb` | `sudo apt install ./modernmca_…_amd64.deb` |
| Fedora, openSUSE, RHEL | `modernmca-…x86_64.rpm` | `sudo dnf install ./modernmca-…x86_64.rpm` |
| Any Linux from 2022 on | `ModernMCA-…-x86_64.AppImage` | `chmod +x ModernMCA-*.AppImage` and run it |

After installing, open **Help → Open example** to load a fictitious survey of cultural practices and try every panel.
The interface follows the system language (English, French or Portuguese) and the system appearance; **File → Preferences**
changes the language and switches between light and dark (also in **View → Appearance**).

<details>
<summary><b>Install from source (any system with Python 3.12+)</b></summary>

```bash
# with uv (https://docs.astral.sh/uv/)
uv tool install git+https://github.com/lucastelso/ModernMCA
modernmca-gui                # the desktop app
modernmca --selftest         # checks the installation

# or with pip, in a virtual environment
pip install git+https://github.com/lucastelso/ModernMCA
```
</details>

## Gallery

These figures were made with the fictitious example that ships with the app (Help → Open example). No code was
needed: they are the files written by **Export everything**.

<table>
  <tr>
    <td width="50%"><img src="docs/img/fig_categories_cloud_en.png" alt="Cloud of categories"></td>
    <td width="50%"><img src="docs/img/fig_individuals_cloud_en.png" alt="Cloud of individuals with clusters"></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/img/fig_dendrogram_en.png" alt="Dendrogram"></td>
    <td width="50%"><img src="docs/img/fig_associations_en.png" alt="Heat map of Cramér's V"></td>
  </tr>
</table>

## Command line

```bash
modernmca generate project.acm.json --output results/         # every figure, table and the HTML map
modernmca generate project.acm.json --output results/ --correction benzecri --formats png,pdf
modernmca --language en generate project.acm.json --output results/ --no-tests
modernmca --selftest                                          # runs a small analysis end to end
```

On Windows, the command-line program is `modernmca-cli.exe`, in the installation folder.

## Python library

`ModernMCA` is a scikit-learn transformer (`fit`, `transform`, `get_params`), so it works inside pipelines.

```python
from modernmca import ModernMCA
from modernmca.core import stattests
from modernmca.example import cultural_survey        # the fictitious example

df = cultural_survey(language="en")
active = ["Education", "Income", "Music", "Reading", "Museums", "Holidays", "Sport", "News"]

mca = ModernMCA(n_components=5, correction="greenacre").fit(df[active])   # or "benzecri", "none" (raw)
mca.eigenvalues_table()          # eigenvalue, raw, Benzécri and Greenacre rates (and cumulative)
mca.category_table(n=2)          # n, mass, distance to centre, coordinates, contributions, cos², test values
mca.variable_eta2()              # correlation ratio of each variable with each axis
mca.row_coordinates()            # coordinates of the individuals

mca.project_supplementary_categorical(df[["Sex", "Age group"]])
clusters = mca.hierarchical_clustering(n_clusters=4, consolidate=True)

r = stattests.association(df["Music"], df["Education"], n_perm=9999, seed=42)
r.summary()   # n, chi2, df, asymptotic p, permutation p, Cramér's V, % of expected counts < 5
```

Specific MCA: `ModernMCA(passive_categories=["Income_low", ...])`. Missing values: `missing="passive"`, `"category"`,
`"drop"` or `"raise"`.

To use ModernMCA inside another program (data in memory, its own messages, GUI components), see
[docs/technical/embedding.md](docs/technical/embedding.md).

## Methods

* **The indicator table and the χ² metric.** The categorical table *X* (N individuals × Q variables) becomes the
  complete disjunctive table *Z* (N × J categories). MCA is the correspondence analysis of *Z*: the singular value
  decomposition of the standardized residuals *S = (P − rcᵀ) / √(rcᵀ)*, with *P = Z / NQ*, gives the eigenvalues λ
  and the coordinates of individuals and categories, each category at the barycentre of the individuals that chose it
  (up to the factor 1/√λ).
* **Inertia rates.** The indicator table creates artificial dimensions, so raw rates (λ / Σλ) underestimate the first
  axes. **Benzécri** keeps only the axes with λ > 1/Q and re-evaluates them as
  λ̃ = (Q/(Q−1))² (λ − 1/Q)²; the rate is λ̃ / Σλ̃. **Greenacre** divides the same λ̃ by the inertia of the
  off-diagonal blocks of the Burt table, (Q/(Q−1)) (Σλ² − (J−Q)/Q²). Coordinates, contributions and clusters are the
  same under the three choices: only the reported percentage changes.
* **Specific MCA** (Le Roux & Rouanet, 2010): passive categories (missing answers, rare or uninformative categories)
  leave the computation of the axes but keep the masses of the full table. Modified rates use the mean eigenvalue as
  the threshold.
* **Supplementary elements**: categories at the barycentre of their individuals, with test values (Lebart, Morineau
  & Piron, 1995); weighted profiles with a permutation p-value; new individuals by the transition formula.
* **Clustering**: Ward's method (1963) on the axes above the threshold, the number of clusters suggested by the
  largest jump in the merge heights, and optional consolidation by reassignment to the nearest centre.
* **Tests**: χ² with a Monte Carlo permutation p-value, (b + 1)/(n_perm + 1) (Good, 2005); Cramér's V (Cramér, 1946)
  read with Cohen's (1988) conventions; adjusted standardized residuals (Agresti); Kruskal-Wallis (1952); Pearson and
  Spearman correlations with permutation p-values; the RV coefficient (Robert & Escoufier, 1976) for robustness.

<details>
<summary><b>References</b></summary>

* Benzécri, J.-P. (1979). Sur le calcul des taux d'inertie dans l'analyse d'un questionnaire. *Les Cahiers de l'Analyse des Données*, 4(3), 377–378.
* Le Roux, B., & Rouanet, H. (2010). *Multiple Correspondence Analysis*. Thousand Oaks: Sage.
* Greenacre, M. (2017). *Correspondence Analysis in Practice* (3rd ed.). Boca Raton: Chapman & Hall/CRC.
* Lebart, L., Morineau, A., & Piron, M. (1995). *Statistique exploratoire multidimensionnelle*. Paris: Dunod.
* Ward Jr., J. H. (1963). Hierarchical grouping to optimize an objective function. *JASA*, 58(301), 236–244.
* Cramér, H. (1946). *Mathematical Methods of Statistics*. Princeton University Press.
* Cohen, J. (1988). *Statistical Power Analysis for the Behavioral Sciences* (2nd ed.). Hillsdale: Erlbaum.
* Good, P. (2005). *Permutation, Parametric and Bootstrap Tests of Hypotheses* (3rd ed.). New York: Springer.
* Kruskal, W. H., & Wallis, W. A. (1952). Use of ranks in one-criterion variance analysis. *JASA*, 47(260), 583–621.
* Robert, P., & Escoufier, Y. (1976). A unifying tool for linear multivariate statistical methods: the RV-coefficient. *Applied Statistics*, 25(3), 257–265.
* Agresti, A. (2019). *An Introduction to Categorical Data Analysis* (3rd ed.). Hoboken: Wiley.
* Bussab, W. O., & Morettin, P. A. (2017). *Estatística básica* (9th ed.). São Paulo: Saraiva.
</details>

## Notable works and epistemological foundation

MCA is not just an algorithm; it is the mathematical backbone of Geometric Data Analysis (GDA), deeply intertwined with sociological theory. To understand the depth of the insights MCA can provide, it is highly recommended to study the following applications:

* **Pierre Bourdieu:** Bourdieu transformed MCA from a purely statistical tool into a profound theoretical instrument. In masterworks like *"La Distinction"* (1979) and *"Homo Academicus"* (1984), he utilized MCA to empirically construct the concept of the "Social Space" and "Fields." For Bourdieu, the spatial distances generated by MCA are direct representations of social distances, mapping how economic, cultural, and social capitals are distributed and how they shape habitus and lifestyle.

* **Frédéric Lebaron:** A prominent figure in contemporary Geometric Data Analysis, Lebaron expanded on Benzécri and Bourdieu's traditions. His works rigorously apply MCA to fields like economic sociology, demonstrating how macroeconomic beliefs and institutional power structures (e.g., central bankers, economic elites) can be mapped geometrically. He bridges the gap between robust algebraic structures and deep sociological interpretation. **(Lebaron, F. (2001). Economists and the economic order: the field of economists and the field of power in France. *European Societies*, 3(1), 91–110. <https://doi.org/10.1080/14616690120046969>)**

* **Elisa Klüger:** Showcasing the power of MCA in state and institutional analysis, Klüger reconstructs the Brazilian National Economic and Social Development Bank (BNDES) as a social space. Her work maps the massive policy inflections between neoliberalism (privatization) and state-led developmentalism (governmental investment) across the 1990s and 2000s by analyzing the trajectories of the bank's presidents and directors. By geometrically projecting the social properties of these agents (via MCA) and intersecting them with network analysis, Klüger demonstrates how macro-level shifts in economic policy are structurally rooted in the changing profiles and cleavages of the bureaucratic elite. It is a masterclass in relational sociology applied to economic institutions. **(Klüger, E. (2018). Mapping the Inflections in the Policies of the Brazilian National Economic and Social Development Bank during the 1990s and 2000s within Social Spaces and Networks. *Historical Social Research*, 43(3), 274–302. <https://doi.org/10.12759/hsr.43.2018.3.274-302>)**

* **Rodrigo Cantu:** Investigates the political and ideological cleavages within the Brazilian corporate elite during the rise of the extreme right in the late 2010s. By applying MCA to an original dataset of corporate actors, the study maps the structural opposition between government supporters and critics. The geometric projection reveals that political alignment is heavily mediated by capital volume and structure: supporters are primarily linked to smaller enterprises with lower cultural capital, whereas the more heterogeneous group of critics is structurally embedded in large corporations with higher cultural resources. This work is a prime example of using MCA to uncover the latent social determinants underlying contemporary political polarization. **(Cantu, R. (2024). Clivagens emergentes no mundo empresarial brasileiro: Apoiadores e críticos da extrema direita. *Tempo Social*, 36(3), 47–75. <https://doi.org/10.11606/0103-2070.ts.2024.226295>)**

## Development

Contributions are welcome: see **[CONTRIBUTING.md](CONTRIBUTING.md)** (how to report a problem, set up the
environment, the rules of the code and translations) and the **[technical documentation](docs/technical/index.md)**
(architecture, analysis pipeline, project file, translations, figures, GUI, tests and packaging).

```bash
uv sync                                  # environment (Python 3.14 by default)
uv run pytest                            # tests (the regression tests against private data are skipped without them)
uv run modernmca-gui                     # the app from the source tree
QT_QPA_PLATFORM=offscreen uv run python scripts/screenshots.py docs/img     # regenerate the screenshots
uv run --group packaging pyinstaller packaging/pyinstaller/modernmca.spec --noconfirm
packaging/linux/build.sh             # AppImage, .deb and .rpm from dist/modernmca
```

Pushing a `v*` tag builds the Linux and Windows packages on GitHub Actions, runs `--selftest` on each one (including
the `.deb` on Ubuntu and Debian, the `.rpm` on Fedora and the AppImage on Ubuntu 22.04) and publishes the release.
Interface strings live in `src/modernmca/i18n/` and help texts in `src/modernmca/help/`, always in every language.

## License

Copyright © 2026 Lucas ([github.com/lucastelso](https://github.com/lucastelso)).

ModernMCA is free software under the **GNU Affero General Public License, version 3 or (at your option) any later
version** (see [LICENSE](LICENSE)). You may use, study, change and share it, also commercially, but any version you
distribute, or offer to users over a network, must keep this license and come with its complete source code: the
program and its derivatives cannot be turned into closed software. Version 0.1.0 was released under the MIT License.

The packages bundle Qt through PySide6 under the LGPL-3.0 and other open-source libraries; see
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
