# ModernMCA user guide

[Français](guide.fr.md) · [Português](guide.pt-BR.md) · [Back to the README](../README.md)

This guide follows the app from top to bottom: opening data, the six panels on the left, the figures and tables on
the right, saving and exporting. The screenshots use the fictitious survey of cultural practices that ships with the
app (**Help → Open example**).

![Start screen](img/start_en.png)

With no data open, the **start screen** shows the four steps of the work, buttons to open data, a project or the
example, and the recent files (also in **File → Open recent**).

![Main window](img/window_categories_en.png)

The window has four parts:

1. the **toolbar**: open data, open project, save, export everything, and the **inertia rate** (Raw | Benzécri |
   Greenacre);
2. the **panels** on the left: Variables, Categories, Analysis, Clustering, Supplementary and Tests. At the top of
   each one, a strip says what it does and what to do in it (the "×" hides it; **View → Instructions in the panels**
   brings it back);
3. the **figures** on the right, one tab per figure;
4. the **tables** below the figures, one tab per table, with search, copy and save.

Every change in a panel is recomputed about 300 ms later, in the background, and only what depends on it is redone:
changing a colour or a label does not redo the MCA. **Edit → Undo** (Ctrl+Z) and **Redo** (Ctrl+Shift+Z) step back
and forth through the project changes. The status bar shows the progress, the **Cancel** button for long tasks and the
**⚠ warnings** button, which opens the warnings centre: each warning of the analysis with what it means and what to
do.

Shortcuts: Alt+1 to Alt+6 switch panels, Ctrl+PgDown and Ctrl+PgUp switch figures and F5 recalculates.

## 1. Opening data

Use **File → Open data…**, the toolbar, or drag a file onto the window. CSV (any separator, UTF-8 or Latin-1), XLSX
and ODS are accepted. Two layouts work:

* **table of variables**: one row per individual and one column per categorical variable, with the categories as
  values (`secondary`, `college`, …);
* **complete disjunctive table (0/1)**: one column per category, such as `Education_college` or `Education=college`.
  The columns are grouped into variables by a separator (`_`, `=`, `:`), at its first or last occurrence. In
  automatic mode, the grouping that makes each block sum to 1 on every row is chosen.

![Import assistant](img/wizard_en.png)

The **import assistant** shows the detected format, the identifier column (a column with one distinct value per row)
and a preview. For a 0/1 table you can rename the variable or the category of each column before confirming.

When the data opens, each column gets a suggested role: **active** for categorical columns, **supplementary
numeric** for numeric columns with many values, **ignored** for identifiers. Check them in the Variables panel.

## 2. The panels

### Variables

| Column | What it does |
|---|---|
| Role | active (builds the axes), supplementary (projected afterwards), supplementary numeric (Kruskal-Wallis and correlations) or ignored |
| Name | name shown in figures and tables |
| Legend group | variables in the same group share a marker and a colour in the cloud of categories |
| Missing values | ask (error), passive category (specific MCA), 'ND' category, or drop the row |

A constant variable and an empty category are left out with a warning: they would inflate Q and distort the rates.

Right-click a variable and choose **Recode the categories…** to open the recoding (see below).

### Categories

One row per category: **label** (as it appears in the figures), **passive** (excluded from the axes: specific MCA),
**shape**, **colour**, **size**, **figure label** (automatic, always show, always hide) and the count (**n** and
**%**). Categories with fewer than 5% of individuals show their % in red: they weigh heavily on the axes.

* The **search** at the top filters the categories by name or label.
* Select several rows and **right-click** to change the shape, colour, figure label or passive flag of all of them at
  once, or to go back to the default.
* **Merge the selected…** (right-click, with categories of the same variable) gathers the categories into one.
* **Rare categories…** lists the active categories below 5% and offers the two usual ways out: make them passive or
  merge them with another category of the same variable.

**Recoding.** The recoding of a variable shows the original values with their counts and the **new value** of each
one. Values with the same new value become a single category; an empty new value becomes missing (and the variable's
missing-value policy switches to "passive category" if it was "ask"). The data file does not change: the recoding is
stored in the project and can be undone at any time.

### Analysis

* **Inertia rate**: raw, Benzécri or Greenacre (also on the toolbar). It changes the percentage on the axis labels, in
  the eigenvalue chart and in the explained variance. Coordinates and clusters do not change. Greenacre is the usual
  choice; the eigenvalue table always shows all three. In specific MCA, Greenacre's adjusted inertia does not exist,
  so the modified rate is used, with a warning.
* **Plane**: the two axes shown (1 × 2, 3 × 4, …), with **flip** for each axis.
* **Orientation**: fixes the sign of an axis by the side of a reference category. The sign of an axis is arbitrary,
  so this keeps figures stable when the data change.
* **Label criterion**: which categories get a label and full colour, for example a contribution above the mean
  (100/K) on one of the axes of the plane. The others are faded or hidden.
* **Style, font, font size, figure language** and **adjust labels** (automatic repelling of overlapping labels).

### Clustering

Ward's hierarchical clustering on the coordinates of the first axes (by default, the axes with λ above the threshold
1/Q). The panel shows the **k suggested by the largest jump** in the merge heights and the between-cluster inertia.
The **method** can be Ward with every individual or mixed clustering (k-means into 300 groups and Ward on the groups),
which gives very similar clusters in a fraction of the time and memory when there are many individuals; on automatic,
mixed clustering kicks in above 8,000 individuals.
You choose the number of clusters, whether to **consolidate** (reassign each individual to the nearest centre), and
the display number and **name** of each cluster. The tables show the members, the merges, the description of each
cluster by test values and the typical and deviant individuals.

The **Individuals figures** box controls the labels of the individuals in the individuals cloud, the focus figures and
the dendrogram:

* **Individual labels**: automatic (everyone up to 200 individuals), all, none, only the highlighted cluster (in focus
  figures), the most typical of each cluster, the borderline ones of each cluster, the highest contribution or cos² in
  the plane, or only those picked by hand. **How many** sets N for the criteria.
* **Label text**: the identifier or any column of the file. A column with one value per row (a name, for instance) is
  marked *ignored* when the data are opened: it stays out of the analysis but can still be the label text.
* **Pick individuals…** opens a searchable list to force each label (always show or always hide). You can also
  right-click a point in the figure. Forced labels apply in any mode.
* **Label size**, **label the other clusters in focus figures** and **dendrogram leaves** (up to 60, the last merges, or
  all, each with its label).
* Right-click the background of an individuals figure to change its labels only (**Individual labels in this figure**).

![Clustering](img/window_clusters_en.png)

### Supplementary

* supplementary variables: those with the supplementary role, projected at the barycentre of their individuals, with
  test values;
* **weighted categories**: a file with individuals in rows and weights in columns (for example, the share of each
  client cluster in each firm). Each column is projected as a weighted mean, with a permutation p-value (number of
  permutations and seed are configurable);
* **supplementary individuals**: a file with new rows, placed by the transition formula. Unknown categories are
  ignored, with a warning.

### Tests

![Tests](img/window_tests_en.png)

* **Test the pair**: the crosstab, adjusted residuals, χ², degrees of freedom, asymptotic p-value, **permutation
  p-value**, Cramér's V and the share of cells with expected count below 5. A line under the values reads the result
  with the usual conventions.
* **All pairs**: the table of every pair and the heat map of Cramér's V (\* = p < 0.05 by permutation). Two active
  variables with V above 0.7 trigger a redundancy warning.
* **Cluster × variables**: the same test between the cluster and each variable.
* **Circularity**: the association between the cluster and an active variable, with that variable inside and outside
  the model. If the association survives without the variable, the clusters do not merely restate it.
* **Supplementary numeric**: Kruskal-Wallis between clusters, and Pearson and Spearman correlations with each axis.
* **Robustness**: removes each active variable in turn and measures the RV coefficient of the plane and the share of
  individuals who stay in the same cluster.

## 3. The "?" buttons

Every measure, parameter, test and table column has a **"?"**. It opens a short note: what the measure is, how to read
it, what to be careful about, and a reference. When there is already a result, a line **"In your result"** reads the
value (for example, "V = 0.41: moderate association by Cohen's (1988) convention"). **Help → Guide to the measures**
gathers every note, with a search box.

![Help window](img/help_en.png)

## 4. Figures

* **Drag a label** with the mouse to move it; the new position is saved in the project. Right-click a label to
  restore its automatic position, or every label of the figure.
* The preview keeps the proportions of the exported file, so what you see is what you get.
* The figure appears at once. When its label layout has not been computed yet, the labels start at their points and
  settle a moment later (**Adjusting labels…**). Layouts are kept in the system cache folder, so reopening a project is
  immediate, and while the program is idle it prepares the other figures in the background.
* The figure bar has home view, pan, zoom, **Save figure…** (PNG at 300 dpi, SVG or PDF, the same output as Export
  everything), **Copy** (to paste into a text editor) and **Restore labels**.
* The tabs include: categories (all and active only), individuals (with cluster outlines), one **focus** figure per
  cluster, individuals with supplementary elements, dendrogram, jumps, eigenvalues and the association heat map.
* Hover over a point to see its name and coordinates; click a point to select its row in the categories or individuals
  table.

### New figures

**Figures → New figure…** (or right-clicking a figure) adds figures to the list:

* **individuals by category of a variable**: the cloud of individuals split by the categories of any variable (active,
  supplementary or outside the analysis), with the mean point of each subcloud and the **concentration ellipse** (the
  spread of the subcloud) or the **confidence ellipse** of the mean point (95%). A numeric variable colours the points
  on a scale;
* the cloud of categories or of individuals **in another plane** (1 × 3, 2 × 3…);
* in the cloud of categories: **trajectories** of ordinal variables (the categories joined in the order of the scale,
  chosen in **Order of the categories…**), **bootstrap ellipses** of the labelled categories (the stability of each
  category's position, 500 replicates), individuals in the background and passive categories;
* title and size (in centimetres) of each figure.

![Individuals by category, with concentration ellipses](img/fig_subclouds_en.png)

**Figures → Manage figures…** lists every figure: untick those you do not want in the tabs and in Export everything,
edit the options of any of them (default figures included) or remove the added ones. Supplementary individuals, when
there are any, appear in the cloud of individuals.

### Tables

Click a header to sort (numbers sort as numbers). The bar above the tables has the **search**, **Copy table** (or
Ctrl+C, which copies the selected cells: paste them into a spreadsheet or an editor) and **Save table…** (CSV or XLSX,
only the table of the tab, in the order and with the filter on screen). In bold: contributions above average, test
values with |v| ≥ 2 (blue above expected, red below) and p-values below 0.05.

## 5. Saving and exporting

* **Save project** writes a `.acm.json` file with everything needed to redo the analysis: the data path (relative to
  the project) and its SHA-256, roles, category settings, parameters, cluster names and the label positions. If the
  data file changes, opening the project warns you.
* **Export everything** asks for a folder and writes: `figures/` (PNG at 300 dpi, SVG and PDF), `tables/` (one CSV per
  table), `tables.xlsx` (one sheet per table; in "above average", the contributions above 100/K are in bold), the
  interactive map `interactive_map.html` (it works offline) and a copy of the project.
* Export everything also writes the **report** (`report.html`) and the methods text in Markdown (`methods.md`).

### Report

**Report → Methods text and assisted reading…** opens a text built from the project and the results, with:

* the **methods paragraph**: data, type of MCA, inertia rates, interpretation criterion, clustering and the choice of
  the number of clusters, supplementary elements, tests, robustness and the data reference (SHA-256);
* the **assisted reading**: for each axis, the above-average contributing categories on each side and the variables
  contributing most; for each cluster, the over-represented categories (with the % in the cluster and overall). It is
  a draft: naming the axes and clusters calls for knowledge of the field;
* the software citation.

Copy the text or save it as Markdown. **Report → Export report (HTML)…** writes a single file with all of this, the
figures and the main tables formatted for publication (translated headers, fixed decimals).

## 6. Command line

```bash
modernmca generate project.acm.json --output results/
modernmca generate project.acm.json --output results/ --correction raw --formats png --no-html
modernmca --language en generate project.acm.json --output results/
modernmca --selftest
```

`generate` runs the analysis, the tests and the export exactly like **Export everything**. On Windows the command is
`modernmca-cli.exe`, in the installation folder.

## 7. Language and appearance

The interface opens in French when the system language is French, in Portuguese when it is Portuguese, and in
English otherwise. **File → Preferences** changes it. The figure language is set separately, in the Analysis panel,
so you can work in one language and export figures in another.

The appearance follows the system. **View → Appearance** (or **File → Preferences**) switches to **Light** or **Dark**
at once, without reopening the window or recomputing the analysis, and the choice is remembered. Figures keep their
white background in both, because they are the same ones that go to the exported file.

## 8. Troubleshooting

* **Windows: "Windows protected your PC"**: the installer is not code-signed yet. Click **More info → Run anyway**.
* **Linux: the app does not open and mentions `xcb`**: install the Qt runtime libraries
  (`sudo apt install libxcb-cursor0 libxkbcommon-x11-0` or `sudo dnf install xcb-util-cursor libxkbcommon-x11`). The
  `.deb` and `.rpm` packages install them for you.
* **Large tables**: with many labels, the automatic adjustment takes a few seconds (it already runs fewer iterations
  above 40 labels). The figure shows up right away and the labels settle when it finishes. With many individuals, pick
  a label criterion (typical, borderline, contribution) instead of labelling everyone.
* **Long tasks**: permutation tests and robustness run in their own queue; the **Cancel** button in the status bar
  stops them at the next step.
* **Many individuals**: above 8,000, clustering switches to the mixed method automatically (Ward keeps the distances
  between all pairs and becomes slow and heavy). Choose the method in the Clustering panel.
* **Check an installation**: `modernmca --selftest` runs a small analysis end to end and writes the result to a
  temporary folder.
