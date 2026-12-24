# GUI

The desktop app (`modernmca-gui`, entry point `app/main.py:main`) is a PySide6 application around one `MainWindow`
(`app/window.py`). It edits a `Project`, runs an `Analysis` in the background after each change and shows the figures
and tables.

## Start-up

`main()` creates the `QApplication` (organization and application name `ModernMCA`, which locate the settings),
copies the 0.3.x settings to the current keys once (`interface.migrate_settings`), applies the saved appearance
(`theme.prepare`), points the label cache to Qt's cache folder, sets the GUI language (`window.initial_language`:
the one saved in Preferences, else the system's) with Qt's own translations (`install_qt_translations`), and opens a
data or project file given on the command line.

## Window layout

* toolbar: open data, open project, save, export everything and the inertia rate selector (kept in sync with the
  Analysis panel);
* left: the panels (`app/panels.py`: Variables, Categories, Analysis, Clustering, Supplementary; `app/tests_panel.py`:
  Tests), each with an instruction strip (`interface.InstructionStrip`);
* right: one tab per figure (`app/canvas.py`: `FigureWidget` with the figure bar and draggable labels) and, below, one
  tab per table (`common.PandasTable`, sortable, with search and copy);
* status bar: progress, the Cancel button and the warnings button.

Before data are open, the right side shows the start screen (`interface.StartScreen`). Undo and redo keep snapshots of
`Project.data` (`interface.History`; consecutive changes within a short time become one step).

## Recomputing

Panels write to `window.project.data` and emit `changed`. The window restarts a 300 ms timer (`DELAY_MS`) and then
runs `Analysis(project).run(previous=current_analysis)` in the background; only the stages whose inputs changed are
recomputed (see [Analysis pipeline](analysis-pipeline.md)). When it finishes, the panels and the tabs are refreshed in
place (tables keep their scroll position and column widths), and the current figure is drawn.

### Background tasks

`common.Task` runs `function(progress)` in a `QThreadPool` and reports through a `TaskSignals` object that lives in the
GUI thread (queued connections). `window.run(function, finish, message, fail=None, pool=None)` starts one with the
progress bar and the Cancel button; the progress callback raises `Cancelled` when the user cancels, so long loops stop
at their next step.

There are two pools, each with **one thread**:

* `pool`: the analysis, the tables and every figure. matplotlib is not thread-safe, so all figure work happens in
  series in this single thread (and never in the GUI thread);
* `tests_pool`: the statistical tests of the Tests panel (no matplotlib), so a long permutation test does not hold up
  the figures.

Figures are drawn progressively: first with a cached label layout or with the labels at their points, then, if needed,
the full adjustment runs and the figure is swapped. When the GUI is idle, the layouts of the other figures are
precomputed with low priority, and each task checks that nothing changed before using its result.

## Appearance

`app/theme.py` offers the system appearance, light or dark (View › Appearance and Preferences). Light and dark use the
Fusion style with a full palette (`ThemeStyle` fixes the contrast of check boxes on dark backgrounds); "system" gives
back the style and palette the app started with. The choice applies at once to every window, without recomputing.

**Colours are never fixed in the code**: use `theme.color(name)` for highlights (`"blue"`, `"red"`, `"error"`,
`"secondary"`, `"background"`) and `theme.secondary_text(widget)` for auxiliary text, so everything stays readable on
dark backgrounds. Figures keep their white background in every theme, because they are what goes into the exported
files.

## Language

The GUI language is chosen in Preferences (saved under the `language` setting) and switching it reopens the window.
The figure language is a project setting (`figures.language`), so figures can be exported in another language. Table
headers are translated for display (`common.header`), and a few identifier values too (`common.display_value`); the
data and the exported files keep the identifiers.

## Settings

`QSettings` keys: `language`, `appearance`, `recent` (recent files), `instructions/<panel>` and `instructions/show`,
`window/geometry`, `window/split`, `window/right_split`, `window/panel`. Settings of 0.3.x (Portuguese keys) are copied
once by `interface.migrate_settings`.

## Help

Every measure, parameter, test and table column has a "?" (`common.HelpButton`, `common.with_help`,
`common.HelpHeader` in table headers) that opens `common.HelpWindow` with the entry of `modernmca.help` and, when there
is a result, the "In your result" line. Help › Guide to the measures (`common.MeasuresGuide`) lists every entry with a
search box.

## Writing GUI code

* Every visible string goes through `tr(...)`; every new measure or column needs a help entry in every language.
* No modal dialog (`QMessageBox`, `exec()`) on a code path that a test exercises: offscreen, it hangs pytest. Prefer
  the status bar, or methods that take the value as an argument (e.g. `merge_categories(categories, new)`), with the
  dialog only in the interactive wrapper.
* Long work goes to `window.run(...)` in the right pool; never block the GUI thread and never draw a figure outside
  `pool`.
* Windows created in tests set `confirm_on_close = False`, otherwise the "Save changes?" dialog hangs pytest.
