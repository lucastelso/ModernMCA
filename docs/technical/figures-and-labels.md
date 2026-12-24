# Figures and labels

## Figure functions

The figures live in `modernmca/viz/`. Each function takes results (a fitted model, clusters, tables) and options,
and returns an `MCAFigure` (`viz/categories.py`): the matplotlib `Figure`, its axes, the labels (`{id: Label}`, for
dragging and storing offsets), the point collections with the ids of the individuals (for the right click), the names
shown in the tooltips and the plane.

| Module | Figures |
|---|---|
| `categories.py` | cloud of categories (label criterion, faded or hidden categories, supplementary points, trajectories, bootstrap ellipses) |
| `individuals.py` | cloud of individuals (clusters, contours, focus on a cluster, supplementary and new individuals, individual labels) |
| `subclouds.py` | individuals by category of a variable, with concentration or confidence ellipses, or coloured by a numeric variable |
| `hac.py` | dendrogram with the cut line, jumps plot |
| `eigenvalues.py` | eigenvalue bars with the threshold and the inertia rates |
| `associations.py` | heat map of Cramér's V |
| `interactive.py` | the interactive map: a plotly.js dictionary written to a standalone HTML |
| `markers.py`, `contours.py`, `style.py` | marker catalog and presets, smoothed cluster outlines, style helpers |

Rules:

* Figures are made with `style.new_figure(...)` (a `matplotlib.figure.Figure` with an Agg canvas, no pyplot) inside
  `with style.context(font, size):`, so the global matplotlib state is never changed.
* Texts come from the catalog in the **figure language** (`tr_in(language, ...)`); numbers on axes use
  `style.formatter(language)` and `style.decimal(...)`, which follow the decimal comma of the language.
* The default font is DejaVu Serif, which ships with matplotlib, so a figure is the same on every system.
* matplotlib's `text.parse_math` is off (`style.params`): labels such as "R$ 100 to R$ 200" must not become math text.

## The label engine

Placing labels without overlaps uses `viz/adjust.py`, an adaptation of adjustText 1.4.0 (MIT) that gives the **same
positions, bit for bit**, with the same floating-point operations, in less time. What changed is only the cost of each
iteration (overlaps read from boolean matrices instead of searches, all crossings tested at once) and a cycle shortcut:
each step is a deterministic function of the coordinates, so when a state repeats exactly the loop is periodic and the
final state is read from the history. `tests/test_adjust.py` checks the positions against adjustText on thousands of
random scenes, and a golden test checks every figure of the golden project. Do not change the engine without them;
change `adjust.VERSION` when its output changes, because it is part of the cache key.

`viz/labels.py` wraps the engine:

* `place(ax, labels, obstacles_x, obstacles_y, offsets, params, automatic)` adjusts every label (markers are
  obstacles) and then applies the manual offsets: a dragged label goes exactly where the user dropped it, and dragging
  one label never moves the others. `automatic` is `True`, `False` or `"cache"` (use a stored layout if there is
  one; otherwise leave the labels at their starting positions and set `ax._pending_labels`).
* `iteration_limit(n_labels)`: 3000 iterations up to 40 labels (as in the thesis figures), fewer above that, always
  deterministic.
* **Cache**: the result (final position of each label and which ones get an arrow) is kept in memory and on disk,
  keyed by a hash of every input of the adjustment (texts and font properties, positions, obstacles, axes transform,
  figure size and dpi, parameters, engine version; `_layout_key`). The disk cache stores only positions and indices,
  one JSON per layout, in the system cache folder (`set_cache_folder`; the GUI sets it from Qt's cache location, the
  tests turn it off).
* `current_offset(label)` gives the offset to store after a drag.

### Progressive drawing

The GUI calls `Analysis.figure(spec, progressive=True)`: with a cached layout the figure is final at once; otherwise it
shows up with the labels at their points (`MCAFigure.pending`), and the full adjustment runs next in the background
and swaps the figure when it ends. While the GUI is idle, the layouts of the other figures are computed in the
background, so switching tabs is immediate.

## Offsets and dragging

Offsets live in the project (`offsets[figure id][label id] = [dx, dy]`, in data units from the point). The canvas
(`app/canvas.py`) redraws only the dragged label and its arrow while dragging (blitting); on release it draws the same
manual arrow `labels.place` would draw, so the figure does not need to be redone, and it writes the offset to the
project.

## Exported figures

`export.save_figure` writes PNG at 300 dpi, SVG and PDF with `bbox_inches="tight"` and a white background. The GUI's
"Save figure…" and "Copy" use the same settings, so what is on screen is what goes to the file (the preview keeps
the figure size in inches and only changes its resolution).
