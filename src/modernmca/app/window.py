"""Main window: panels on the left, figures (tabs) on the right and tables at the bottom."""
from __future__ import annotations

import copy
from pathlib import Path

from PySide6.QtCore import QLocale, QSettings, Qt, QThreadPool, QTimer
from PySide6.QtGui import QAction, QActionGroup, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QLabel,
    QMainWindow,
    QMenu,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSplitter,
    QStackedWidget,
    QStyle,
    QTabWidget,
    QToolBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from .. import __url__, __version__
from ..analysis import Analysis
from ..core import inputs
from ..core.messages import MCAError
from ..export import export_everything
from ..i18n import NATIVE_NAMES, language_of, set_language, tr
from ..project import EXTENSION, Project
from . import theme
from .canvas import FigureWidget
from .common import Bridge, MeasuresGuide, Task, pandas_table
from .import_wizard import ImportWizard
from .interface import (
    History,
    StartScreen,
    TablesBar,
    WarningsDialog,
    clear_recent,
    recent,
    remember,
    show_instructions,
    with_instruction,
)
from .panels import AnalysisPanel, CategoriesPanel, ClusteringPanel, SupplementaryPanel, VariablesPanel
from .tests_panel import TestsPanel

DELAY_MS = 300
TOOLBAR_CORRECTIONS = (("none", "ui.bar.raw"), ("benzecri", "ui.bar.benzecri"), ("greenacre", "ui.bar.greenacre"))
KNOWN_FIGURES = {"categories_cloud", "active_categories_cloud", "individuals_cloud", "supplementary_individuals",
                      "dendrogram", "jumps", "eigenvalues", "associations"}


class PreferencesDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("ui.pref.title"))
        form = QFormLayout(self)
        self.language = QComboBox()
        self.language.addItem(tr("ui.pref.system"), "")
        for code, name in NATIVE_NAMES.items():
            self.language.addItem(name, code)
        current = QSettings().value("language", "")
        self.language.setCurrentIndex(max(self.language.findData(current), 0))
        form.addRow(tr("ui.pref.language"), self.language)
        self.theme = QComboBox()
        for name in theme.THEMES:
            self.theme.addItem(tr(f"ui.theme.{name}"), name)
        self.theme.setCurrentIndex(max(self.theme.findData(theme.current_theme()), 0))
        form.addRow(tr("ui.pref.appearance"), self.theme)
        note = QLabel(tr("ui.pref.appearance_note"))
        note.setWordWrap(True)
        theme.secondary_text(note, scale=0.9)
        form.addRow(note)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)


def install_qt_translations(app, language: str):
    """Qt's own translations (standard buttons such as OK, Cancel, Close and the file dialogs)."""
    from PySide6.QtCore import QLibraryInfo, QTranslator

    for old in getattr(app, "_qt_translators", []):
        app.removeTranslator(old)
    app._qt_translators = []
    if language == "en":
        return
    folder = QLibraryInfo.path(QLibraryInfo.TranslationsPath)
    for name in ("qtbase",):
        t = QTranslator(app)
        if t.load(f"{name}_{language}", folder) or t.load(f"{name}_{language.split('_')[0]}", folder):
            app.installTranslator(t)
            app._qt_translators.append(t)


def initial_language() -> str:
    """Language saved in Preferences or, if there is none, the system's (pt* → Portuguese; others → English)."""
    saved = QSettings().value("language", "")
    return language_of(saved) if saved else language_of(QLocale.system().name())


class MainWindow(QMainWindow):
    def __init__(self, project: Project | None = None, reading=None):
        super().__init__()
        self.project = project or Project()
        self.reading = reading
        self.analysis: Analysis | None = None
        self.generation = 0
        self.modified = False
        self.confirm_on_close = True
        self.specs: list[dict] = []
        self._bridges: set = set()
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(1)  # figures and computations in series: matplotlib is not thread-safe
        self.tests_pool = QThreadPool(self)  # statistical tests (no matplotlib): they do not hold up the figures
        self.tests_pool.setMaxThreadCount(1)
        self._active: set = set()
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(DELAY_MS)
        self.timer.timeout.connect(self.recompute)
        self._precompute_timer = QTimer(self)
        self._precompute_timer.setSingleShot(True)
        self._precompute_timer.setInterval(1200)
        self._precompute_timer.timeout.connect(self._precompute)
        self.setWindowTitle("ModernMCA")
        self.resize(1440, 900)
        self.setAcceptDrops(True)

        self.variables_panel = VariablesPanel(self)
        self.categories_panel = CategoriesPanel(self)
        self.analysis_panel = AnalysisPanel(self)
        self.clustering_panel = ClusteringPanel(self)
        self.supplementary_panel = SupplementaryPanel(self)
        self.tests_panel = TestsPanel(self)
        self.panel_tabs = QTabWidget()
        self.strips = []
        for panel, key in ((self.variables_panel, "variables"), (self.categories_panel, "categories"),
                              (self.analysis_panel, "analysis"), (self.clustering_panel, "clustering"),
                              (self.supplementary_panel, "supplementary"), (self.tests_panel, "tests")):
            box, strip = with_instruction(panel, key)
            self.strips.append(strip)
            area = QScrollArea()
            area.setWidgetResizable(True)
            area.setWidget(box)
            self.panel_tabs.addTab(area, tr(f"ui.panel.{key}"))
        self.variables_panel.changed.connect(lambda: self.changed(reload=True))
        for p in (self.categories_panel, self.analysis_panel, self.clustering_panel, self.supplementary_panel):
            p.changed.connect(self.changed)
        self.tests_panel.results_changed.connect(self._test_results)

        self.figure_tabs = QTabWidget()
        self.figure_tabs.currentChanged.connect(lambda _: self.render_current())
        self.table_tabs = QTabWidget()
        self.tables_bar = TablesBar(self.table_tabs)
        self.tables_bar.message.connect(self.status_text)
        tables = QWidget()
        lay_tab = QVBoxLayout(tables)
        lay_tab.setContentsMargins(0, 0, 0, 0)
        lay_tab.addWidget(self.tables_bar)
        lay_tab.addWidget(self.table_tabs, 1)
        self.right_split = QSplitter(Qt.Vertical)
        self.right_split.addWidget(self.figure_tabs)
        self.right_split.addWidget(tables)
        self.right_split.setSizes([620, 280])
        self.start_screen = StartScreen()
        self.start_screen.open_data.connect(lambda: self.open_data())
        self.start_screen.open_project.connect(lambda: self.open_project())
        self.start_screen.open_example.connect(lambda: self.open_example())
        self.start_screen.open_recent.connect(self.open_recent)
        self.right_stack = QStackedWidget()
        self.right_stack.addWidget(self.start_screen)
        self.right_stack.addWidget(self.right_split)
        self.division = QSplitter(Qt.Horizontal)
        self.division.addWidget(self.panel_tabs)
        self.division.addWidget(self.right_stack)
        self.division.setSizes([520, 920])
        self.setCentralWidget(self.division)
        self.history = History()
        self.current_warnings: list = []

        self.progress = QProgressBar()
        self.progress.setMaximumWidth(260)
        self.progress.hide()
        self.bt_cancel = QPushButton(tr("ui.cancel"))
        self.bt_cancel.setObjectName("cancel")
        self.bt_cancel.clicked.connect(self.cancel_tasks)
        self.bt_cancel.hide()
        self.status = QLabel(tr("ui.status.start"))
        self.bt_warnings = QToolButton()
        self.bt_warnings.setObjectName("warnings")
        self.bt_warnings.setAutoRaise(True)
        self.bt_warnings.clicked.connect(self.view_warnings)
        self.bt_warnings.hide()
        self.statusBar().addWidget(self.status, 1)
        self.statusBar().addPermanentWidget(self.bt_warnings)
        self.statusBar().addPermanentWidget(self.progress)
        self.statusBar().addPermanentWidget(self.bt_cancel)
        self._menus()
        self._bar()
        self._restore_state()
        if self.project.data["data"].get("path"):
            self.load_current_project()

    # ------------------------------------------------------------------ menus
    def _menus(self):
        file = self.menuBar().addMenu(tr("ui.menu.file"))
        for key, shortcut, function in (("ui.action.open_data", QKeySequence.Open, self.open_data),
                                      ("ui.action.open_project", "Ctrl+Shift+O", self.open_project),
                                      ("ui.action.save", QKeySequence.Save, self.save_project),
                                      ("ui.action.save_as", QKeySequence.SaveAs, self.save_as),
                                      ("ui.action.export", "Ctrl+E", self.export),
                                      (None, None, None),
                                      ("ui.action.preferences", QKeySequence.Preferences, self.preferences),
                                      ("ui.action.exit", QKeySequence.Quit, self.close)):
            if key is None:
                file.addSeparator()
                continue
            action = QAction(tr(key), self)
            action.setShortcut(shortcut)
            action.triggered.connect(lambda _=False, f=function: f())
            file.addAction(action)
            if key == "ui.action.open_project":
                self.recent_menu = file.addMenu(tr("ui.menu.recent"))
                self.recent_menu.aboutToShow.connect(self._build_recent)
        edit = self.menuBar().addMenu(tr("ui.menu.edit"))
        self.undo_action = edit.addAction(tr("ui.action.undo"), self.undo)
        self.undo_action.setShortcut(QKeySequence.Undo)
        self.redo_action = edit.addAction(tr("ui.action.redo"), self.redo)
        self.redo_action.setShortcut(QKeySequence.Redo)
        self._undo_state()
        show = self.menuBar().addMenu(tr("ui.menu.view"))
        self.instructions_action = show.addAction(tr("ui.action.instructions"))
        self.instructions_action.setCheckable(True)
        self.instructions_action.setChecked(bool(QSettings().value("instructions/show", True, type=bool)))
        self.instructions_action.toggled.connect(lambda enable: show_instructions(enable, self.strips))
        appearance = show.addMenu(tr("ui.menu.appearance"))
        group = QActionGroup(self)
        self.theme_actions = {}
        for name in theme.THEMES:
            action = appearance.addAction(tr(f"ui.theme.{name}"))
            action.setCheckable(True)
            action.setChecked(name == theme.current_theme())
            action.triggered.connect(lambda _=False, n=name: self.apply_theme(n))
            group.addAction(action)
            self.theme_actions[name] = action
        show.addSeparator()
        for key, shortcut, step in (("ui.action.next_figure", "Ctrl+PgDown", 1),
                                     ("ui.action.previous_figure", "Ctrl+PgUp", -1)):
            action = show.addAction(tr(key), lambda p=step: self._switch_figure(p))
            action.setShortcut(QKeySequence(shortcut))
        for i in range(self.panel_tabs.count()):
            action = QAction(self.panel_tabs.tabText(i), self)
            action.setShortcut(QKeySequence(f"Alt+{i + 1}"))
            action.triggered.connect(lambda _=False, k=i: self.panel_tabs.setCurrentIndex(k))
            self.addAction(action)
        show.addSeparator()
        show.addAction(tr("ui.action.warnings"), self.view_warnings)
        recompute = show.addAction(tr("ui.action.recompute"), self.recompute)
        recompute.setShortcut(QKeySequence.Refresh)
        report = self.menuBar().addMenu(tr("ui.menu.report"))
        report.addAction(tr("ui.action.methods_text"), self.methods_text)
        report.addAction(tr("ui.action.export_report"), lambda: self.export_report())
        figures = self.menuBar().addMenu(tr("ui.menu.figures"))
        figures.addAction(tr("ui.figs.new"), lambda: self.new_figure())
        figures.addAction(tr("ui.figs.manage"), self.manage_figures)
        help = self.menuBar().addMenu(tr("ui.menu.help"))
        guide = QAction(tr("ui.action.guide"), self)
        guide.setShortcut(QKeySequence.HelpContents)
        guide.triggered.connect(self.guide)
        help.addAction(guide)
        example = QAction(tr("ui.action.example"), self)
        example.triggered.connect(lambda: self.open_example())
        help.addAction(example)
        about = QAction(tr("ui.action.about"), self)
        about.triggered.connect(lambda: QMessageBox.about(self, "ModernMCA", tr("ui.about", version=__version__, url=__url__)))
        help.addAction(about)

    def _bar(self):
        """Main toolbar: open, save and export, plus the inertia rate selector (raw, Benzécri or Greenacre), always in
        sync with the Analysis panel."""
        bar = QToolBar(tr("ui.bar.title"), self)
        bar.setObjectName("main_toolbar")
        bar.setMovable(False)
        bar.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        style = self.style()
        for key, icon, function in (("ui.action.open_data", QStyle.SP_DialogOpenButton, self.open_data),
                                     ("ui.action.open_project", QStyle.SP_DirOpenIcon, self.open_project),
                                     ("ui.action.save", QStyle.SP_DialogSaveButton, self.save_project),
                                     ("ui.action.export", QStyle.SP_DriveFDIcon, self.export)):
            action = bar.addAction(style.standardIcon(icon), tr(key).replace("…", ""))
            action.triggered.connect(lambda _=False, f=function: f())
        bar.addSeparator()
        bar.addWidget(QLabel(" " + tr("ui.bar.inertia") + " "))
        self.inertia_group = QActionGroup(self)
        self.inertia_group.setExclusive(True)
        self.inertia_actions = {}
        for value, key in TOOLBAR_CORRECTIONS:
            action = QAction(tr(key), self)
            action.setCheckable(True)
            action.setData(value)
            action.setToolTip(tr(f"ui.correction.{value}"))
            self.inertia_group.addAction(action)
            bar.addAction(action)
            self.inertia_actions[value] = action
        self.inertia_group.triggered.connect(self._choose_inertia)
        self.analysis_panel.correction.currentIndexChanged.connect(self._sync_inertia)
        self._sync_inertia()
        self.addToolBar(Qt.TopToolBarArea, bar)
        self.bar = bar

    def _choose_inertia(self, action):
        combo, value = self.analysis_panel.correction, action.data()
        if self.reading is None:  # without data, only store the choice (the panel has not been loaded yet)
            self.project.data["analysis"]["correction"] = value
            combo.blockSignals(True)
            combo.setCurrentIndex(max(combo.findData(value), 0))
            combo.blockSignals(False)
            return
        combo.setCurrentIndex(max(combo.findData(value), 0))  # the panel writes to the project and recomputes

    def _sync_inertia(self, *_):
        value = self.project.data["analysis"].get("correction") or "greenacre"
        action = self.inertia_actions.get(value)
        if action is not None and not action.isChecked():
            action.setChecked(True)

    # -------------------------------------------------------------------- tasks
    def run(self, function, finish, message: str = "", fail=None, pool=None):
        """Runs `function(progress)` in the background, with the progress bar and the Cancel button."""
        self.progress.setRange(0, 0)
        self.progress.show()
        self.bt_cancel.show()
        if message:
            self.status.setText(message)
        task = Task(function)

        def shutdown():
            self._bridges.discard(bridge)
            self._active.discard(task)
            if not self._active:
                self.progress.hide()
                self.bt_cancel.hide()

        def end(result):
            shutdown()
            if message and self.status.text() == message:
                self.status.setText(tr("ui.status.done"))
            finish(result)

        def error(text):
            shutdown()
            (fail or self.show_error)(text)

        def cancelled():
            shutdown()
            self.status.setText(tr("ui.status.cancelled"))

        def progress(_stage, done, total):
            if total:
                self.progress.setRange(0, total)
                self.progress.setValue(done)

        bridge = Bridge(end, error, progress, cancelled)
        bridge.task = task  # keeps the signals alive until the task ends
        self._bridges.add(bridge)
        self._active.add(task)
        task.signs.done.connect(bridge.done)
        task.signs.failed.connect(bridge.failed)
        task.signs.progress.connect(bridge.progress)
        task.signs.cancelled.connect(bridge.cancelled)
        (pool or self.pool).start(task)
        return task

    def cancel_tasks(self):
        """Asks the running tasks (and the queued ones) to stop at their next step."""
        for task in list(self._active):
            task.cancel = True

    def show_error(self, text: str):
        self.status.setText(f"<span style='color:{theme.color('error').name()}'>{text.splitlines()[0]}</span>")
        self.status.setToolTip(text)

    def status_text(self, text: str):
        self.status.setText(text)

    def show_warnings(self, warning_list):
        warning_list = list(warning_list)
        self.current_warnings = warning_list
        self.bt_warnings.setVisible(bool(warning_list))
        self.bt_warnings.setText(tr("ui.warnings.button", n=len(warning_list)))
        if warning_list:
            self.status.setText(tr("ui.status.warnings", n=len(warning_list), first=str(warning_list[0])))
            self.status.setToolTip("\n".join(str(a) for a in warning_list))

    def view_warnings(self):
        self._warnings_dialog = WarningsDialog(self.current_warnings, self)
        self._warnings_dialog.show()

    def wait(self, ms: int = 60_000) -> bool:
        """Waits for the running tasks (used in the tests and before closing)."""
        ok = self.tests_pool.waitForDone(ms) and self.pool.waitForDone(ms)
        QApplication.processEvents()
        return ok

    # ------------------------------------------------------------------ data and project
    def open_data(self, path=None, settings: dict | None = None):
        if path is None:
            path, _ = QFileDialog.getOpenFileName(self, tr("ui.action.open_data"), "", tr("ui.filter_data"))
            if not path:
                return
        if settings is None:
            wizard = ImportWizard(path, self)
            if wizard.exec() != QDialog.Accepted:
                return
            settings, reading = wizard.settings(), wizard.reading
        else:
            reading = None
        project = Project()
        project.set_data(path)
        project.data["data"].update(settings)
        self.project = project
        self.reading = reading
        remember(path)
        self.load_current_project(suggest_roles=True)

    def open_project(self, path=None):
        if path is None:
            path, _ = QFileDialog.getOpenFileName(self, tr("ui.action.open_project"), "",
                                                     tr("ui.filter_project"))
            if not path:
                return
        try:
            self.project = Project.load(path)
        except (MCAError, OSError, ValueError) as e:
            QMessageBox.warning(self, "ModernMCA", str(e))
            return
        self.reading = None
        remember(path)
        self.load_current_project()
        self.show_warnings(self.project.warnings)

    def load_current_project(self, suggest_roles: bool = False):
        d = self.project.data["data"]
        if self.reading is None:
            try:
                self.reading = inputs.load(self.project.data_path(), file_format=d["format"],
                                                 id_column=d["id_column"], separator=d["separator"],
                                                 position=d["position"], sheet=d["sheet"],
                                                 grouping=d["grouping"])
            except (MCAError, OSError) as e:
                self.show_error(str(e))
                return
        if suggest_roles:
            for var in self.reading.variables.columns:
                role = inputs.suggested_role(self.reading.variables[var])
                if role != "active":
                    self.project.data["variables"].setdefault(var, {}).setdefault("role", role)
        self.setWindowTitle(f"ModernMCA — {Path(self.project.path or self.project.data_path()).name}")
        self.load_panels()
        self.right_stack.setCurrentWidget(self.right_split)
        self.history.restart(self.project.data)
        self._undo_state()
        self.modified = False
        self.recompute()

    def variables(self):
        """The variables table with the project's recoding (the same one the analysis uses)."""
        if self.reading is None:
            return None
        import json

        V = self.reading.variables
        mapping = self.project.data.get("recoding") or {}
        key = (id(V), json.dumps(mapping, sort_keys=True, ensure_ascii=False))
        if getattr(self, "_recoded", None) is None or self._recoded[0] != key:
            self._recoded = (key, inputs.recode(V, mapping))
        return self._recoded[1]

    def recode_variable(self, variable: str, replacements: dict | None = None) -> bool:
        """Opens the recoding of a variable (or applies `replacements` directly) and recomputes."""
        if self.reading is None or variable not in self.reading.variables.columns:
            return False
        if replacements is None:
            from .recode import RecodeDialog

            dialog = RecodeDialog(variable, self.reading.variables[variable],
                                         self.project.recoding(variable), self)
            if dialog.exec() != QDialog.Accepted:
                return False
            replacements = dialog.replacements()
        self.project.set_recoding(variable, replacements)
        entry = self.project.data["variables"].setdefault(variable, {})
        if any(not str(v).strip() for v in replacements.values()) and entry.get("missing", "raise") == "raise":
            entry["missing"] = "passive"  # missing was requested: without this the analysis would stop with an error
            self.status.setText(tr("ui.recode.missing_passive", var=variable))
        self.variables_panel.load()
        self.changed(reload=True)
        return True

    def merge_categories(self, categories: list[str], new: str | None = None) -> bool:
        """Merges categories (with their current name, `variable_value`) of one variable into a category `new`."""
        cats = self.categories_panel.categories()
        var_of = {c: v for c, v, _ in cats}
        variables = {var_of.get(c) for c in categories}
        if len(categories) < 2 or len(variables) != 1 or None in variables:
            self.status.setText(tr("ui.cat.same_variable"))
            return False
        var = variables.pop()
        current = [c[len(var) + 1:] for c in categories]
        if new is None:
            from PySide6.QtWidgets import QInputDialog

            new, ok = QInputDialog.getText(self, tr("ui.cat.merge"), tr("ui.recode.merge_question"),
                                            text=" / ".join(current))
            if not ok or not new.strip():
                return False
        original = self.reading.variables[var].dropna().astype(str).unique()
        self.project.merge_categories(var, original, current, new.strip())
        self.variables_panel.load()
        self.changed(reload=True)
        return True

    def rare_categories(self):
        from .recode import RareDialog

        self._rare_dialog = RareDialog(self)
        self._rare_dialog.show()

    def load_panels(self):
        for p in (self.variables_panel, self.categories_panel, self.analysis_panel, self.clustering_panel,
                  self.supplementary_panel):
            p.load()

    def changed(self, reload: bool = False):
        self.modified = True
        if reload:
            self.categories_panel.load()
            self.analysis_panel.load()
            self.supplementary_panel.load()
        self._record_history()
        self.timer.start()

    # ------------------------------------------------------------------ undo, recent files, window state
    def _record_history(self):
        self.history.record(self.project.data)
        self._undo_state()

    def _undo_state(self):
        if hasattr(self, "undo_action"):
            self.undo_action.setEnabled(self.history.can_undo)
            self.redo_action.setEnabled(self.history.can_redo)

    def _apply_state(self, state, message: str):
        if state is None:
            return
        self.project.data = state
        self.load_panels()
        self._sync_inertia()
        self.modified = True
        self._undo_state()
        self.status.setText(tr(message))
        self.recompute()

    def undo(self):
        self._apply_state(self.history.undo(self.project.data), "ui.status.undone")

    def redo(self):
        self._apply_state(self.history.redo(self.project.data), "ui.status.redone")

    def _build_recent(self):
        self.recent_menu.clear()
        for path in recent():
            self.recent_menu.addAction(Path(path).name, lambda c=path: self.open_recent(c)).setToolTip(path)
        if not self.recent_menu.isEmpty():
            self.recent_menu.addSeparator()
        self.recent_menu.addAction(tr("ui.menu.clear_recent"), self._clear_recent)

    def _clear_recent(self):
        clear_recent()
        self.start_screen.update()

    def open_recent(self, path: str):
        if path.endswith(".json"):
            self.open_project(path)
        else:
            self.open_data(path)

    def _switch_figure(self, step: int):
        n = self.figure_tabs.count()
        if n:
            self.figure_tabs.setCurrentIndex((self.figure_tabs.currentIndex() + step) % n)

    def _restore_state(self):
        cfg = QSettings()
        geometry = cfg.value("window/geometry")
        if geometry is not None:
            self.restoreGeometry(geometry)
        for key, division in (("window/split", self.division), ("window/right_split", self.right_split)):
            state = cfg.value(key)
            if state is not None:
                division.restoreState(state)
        self.panel_tabs.setCurrentIndex(int(cfg.value("window/panel", 0) or 0))

    def _store_state(self):
        cfg = QSettings()
        cfg.setValue("window/geometry", self.saveGeometry())
        cfg.setValue("window/split", self.division.saveState())
        cfg.setValue("window/right_split", self.right_split.saveState())
        cfg.setValue("window/panel", self.panel_tabs.currentIndex())

    def save_project(self) -> bool:
        if self.project.path is None:
            return self.save_as()
        self.project.save()
        self.modified = False
        self.status.setText(tr("ui.status.saved", file=str(self.project.path)))
        return True

    def save_as(self, path=None) -> bool:
        if path is None:
            path, _ = QFileDialog.getSaveFileName(self, tr("ui.action.save_as"), "", tr("ui.filter_project"))
            if not path:
                return False
        path = str(path)
        if not path.endswith(EXTENSION):
            path = path.removesuffix(".json") + EXTENSION
        self.project.save(path)
        remember(path)
        return self.save_project()

    # ------------------------------------------------------------------ computation
    def recompute(self):
        if self.reading is None:
            return
        self.timer.stop()
        self.generation += 1
        g = self.generation
        data, path, reading = copy.deepcopy(self.project.data), self.project.path, self.reading
        previous = self.analysis

        def task(progress):
            a = Analysis(Project(data, path))
            a.reading = reading
            a.run(statistical_tests=False, progress=progress, previous=previous)
            a.inherit_tables(previous)
            return a, a.base_tables()

        def finish(result):
            if g != self.generation:
                return
            a, self._base_tables = result
            self.analysis = a
            for p in (self.analysis_panel, self.clustering_panel):
                p.result(a)
            self.tests_panel.update()
            self.update_figures()
            self.update_tables()
            if a.warnings:
                self.show_warnings(a.warnings)
            else:
                self.show_warnings([])
                self.status.setText(tr("ui.status.ready", n=len(a.model.row_index_), q=a.model.n_variables_,
                                         k=len(a.model.categories_)))
                self.status.setToolTip("")

        def fail(text):
            if g != self.generation:
                return
            self.analysis = None
            self.tests_panel.update()
            self.show_error(text)
            for i in range(self.figure_tabs.count()):
                self.figure_tabs.widget(i).message(text.splitlines()[0])

        self.run(task, finish, tr("ui.status.computing"), fail)

    def update_tables(self):
        """Shows the tables already computed (in the background) plus those of the tests. Tabs that remain are updated in
        place, keeping the scroll position and the column widths."""
        if self.analysis is None:
            return
        tabs = {**(getattr(self, "_base_tables", None) or {}), **self.analysis.test_tables()}
        views = {self.table_tabs.widget(i).objectName(): self.table_tabs.widget(i)
                  for i in range(self.table_tabs.count())}
        names = [f"table_{n}" for n in tabs]
        if names == list(views):
            for name, df in tabs.items():
                view = views[f"table_{name}"]
                scroll = view.verticalScrollBar().value()
                view.model().set_frame(df)
                view.verticalScrollBar().setValue(scroll)
            return
        current = self.table_tabs.currentWidget().objectName() if self.table_tabs.count() else None
        self.table_tabs.blockSignals(True)
        self.table_tabs.clear()
        for name, df in tabs.items():
            view = views.get(f"table_{name}")
            if view is None:
                view = pandas_table(df)
                view.setObjectName(f"table_{name}")
            else:
                view.model().set_frame(df)
            self.table_tabs.addTab(view, tr(f"ui.table.{name}"))
            if view.objectName() == current:
                self.table_tabs.setCurrentWidget(view)
        self.table_tabs.blockSignals(False)

    def _test_results(self):
        """New results of the Tests panel: tables and, if the association map appeared, its figure tab."""
        self.update_tables()
        if self.analysis is not None and ([e["id"] for e in self.analysis.figure_specs()]
                                         != [e["id"] for e in self.specs]):
            self.update_figures()

    def figure_title(self, spec: dict) -> str:
        if spec.get("name"):
            return spec["name"]
        if spec.get("title"):
            return spec["title"]
        fid = spec["id"]
        if fid.startswith("cluster_highlight_") and self.analysis is not None:
            c = int(fid.rsplit("_", 1)[1])
            name = self.analysis.cluster_name(c)
            return tr("ui.figure.highlight", name=name if name != str(c) else tr("fig.cluster", n=c))
        return tr(f"ui.figure.{fid}") if fid in KNOWN_FIGURES else fid

    def update_figures(self):
        specs = self.analysis.figure_specs()
        if [e["id"] for e in specs] != [e["id"] for e in self.specs]:
            current = self.figure_tabs.currentIndex()
            self.figure_tabs.blockSignals(True)
            self.figure_tabs.clear()
            for e in specs:
                canvas = FigureWidget()
                canvas.moved_label.connect(lambda el, dx, dy, fid=e["id"]: self.moved_label(fid, el, dx, dy))
                canvas.restore.connect(lambda el, fid=e["id"]: self.restore_labels(fid, el))
                canvas.menu_requested.connect(lambda kind, key, fid=e["id"]: self.figure_menu(fid, kind, key))
                canvas.clicked_point.connect(self.select_in_table)
                canvas.save_requested.connect(lambda fid=e["id"]: self.save_figure(fid))
                canvas.copy_requested.connect(lambda fid=e["id"]: self.copy_figure(fid))
                self.figure_tabs.addTab(canvas, self.figure_title(e))
            self.figure_tabs.setCurrentIndex(max(0, min(current, len(specs) - 1)))
            self.figure_tabs.blockSignals(False)
        else:
            for i, e in enumerate(specs):
                self.figure_tabs.setTabText(i, self.figure_title(e))
        self.specs = specs
        for i in range(self.figure_tabs.count()):
            self.figure_tabs.widget(i).outdated = True
        self.render_current()

    def render_current(self):
        """Draws the figure of the current tab in the background. It shows up at once, with the stored label layout (memory
        or disk); if there is no layout yet, it shows up with the labels at their starting positions and the full
        adjustment runs next, swapping the figure when it ends."""
        i = self.figure_tabs.currentIndex()
        if self.analysis is None or i < 0 or i >= len(self.specs):
            return
        canvas = self.figure_tabs.widget(i)
        if not canvas.outdated:
            return
        canvas.outdated = False
        canvas.requested += 1
        a, spec, g, requested = self.analysis, self.specs[i], self.generation, canvas.requested

        def draw(progressive):
            from .canvas import frame

            fig = a.figure(spec, progressive=progressive)
            frame(fig.fig)  # here, not in the GUI thread
            fig.framed = True
            return fig

        def valid():
            return g == self.generation and a is self.analysis and canvas.requested == requested

        def finish(fig):
            if not valid():
                return
            canvas.show(fig)
            if fig.pending:
                canvas.indicate_adjust(True)
                self.run(lambda _p: draw(False), finish_final, tr("ui.figure.adjusting"), fail)
            else:
                self._precompute_timer.start()

        def finish_final(fig):
            if valid():
                canvas.show(fig)
                self._precompute_timer.start()

        def fail(text):
            canvas.indicate_adjust(False)
            canvas.message(text.splitlines()[0])

        self.run(lambda _p: draw(True), finish, tr("ui.status.drawing"), fail)

    def _precompute(self):
        """With the GUI idle, computes in the background (low priority) the label layout of the other figures, so that
        switching tabs is immediate. Each figure first checks that nothing changed in the meantime."""
        if self.analysis is None or not self.project.data["figures"].get("adjust_labels", True):
            return
        a, g = self.analysis, self.generation
        for i, e in enumerate(self.specs):
            if (e["kind"] not in ("categories", "individuals", "subclouds")
                    or not self.figure_tabs.widget(i).outdated):
                continue

            def task(_p, e=e):
                if g == self.generation and a is self.analysis:
                    a.figure(e)  # only warms up the layout cache (memory and disk)

            self._run_in_background(task)

    def _run_in_background(self, function):
        """Silent task (no progress bar), with a priority below the ones requested by the user."""
        task = Task(function)
        bridge = Bridge(lambda _r: self._bridges.discard(bridge), lambda _t: self._bridges.discard(bridge))
        bridge.task = task
        self._bridges.add(bridge)
        task.signs.done.connect(bridge.done)
        task.signs.failed.connect(bridge.failed)
        self.pool.start(task, -1)

    def moved_label(self, figure: str, element: str, dx: float, dy: float):
        """The canvas already shows the label at its new place (with the manual arrow): only writes the offset to the
        project."""
        for p in (self.project, self.analysis.project if self.analysis else None):
            if p is not None:
                p.store_offset(figure, element, dx, dy)
        self.modified = True
        self._record_history()

    def restore_labels(self, figure: str, element=None):
        for p in (self.project, self.analysis.project if self.analysis else None):
            if p is not None:
                p.restore_labels(figure, element)
        self.modified = True
        self._record_history()
        self._redraw(figure)

    def _redraw(self, figure: str):
        for i, e in enumerate(self.specs):
            if e["id"] == figure:
                self.figure_tabs.widget(i).outdated = True
        self.render_current()

    def select_in_table(self, key) -> bool:
        """Shows and selects the row of a category, an individual or a supplementary element in the tables."""
        text = str(key)
        if text.startswith("sup:"):
            targets, text = ("supplementary_categorical", "supplementary_weighted"), text[4:]
        elif text.startswith("ind:"):
            targets, text = ("individuals",), text[4:]
        else:
            targets = ("categories", "individuals")
        for name in targets:
            for i in range(self.table_tabs.count()):
                view = self.table_tabs.widget(i)
                if view.objectName() != f"table_{name}":
                    continue
                df = view.model().df
                positions = [k for k, v in enumerate(df.index) if str(v) == text]
                if not positions:
                    continue
                self.tables_bar.search_box.clear()
                self.table_tabs.setCurrentIndex(i)
                model = view.model()
                row = model.mapFromSource(model.sourceModel().index(positions[0], 0)).row()
                view.selectRow(row)
                view.scrollTo(model.index(row, 0))
                return True
        return False

    # ------------------------------------------------------------------ report
    def methods_text(self):
        """Window with the methods text and the assisted reading (copy or save as Markdown)."""
        if self.analysis is None:
            return None
        from .. import report
        from .common import TextDialog

        self._methods_dialog = TextDialog(tr("ui.report.title"), report.markdown_text(self.analysis),
                                             self, help="report")
        self._methods_dialog.copied.connect(lambda: self.status.setText(tr("ui.report.copied")))
        self._methods_dialog.show()
        return self._methods_dialog

    def export_report(self, path=None):
        """Writes the report (standalone HTML, with the figures embedded)."""
        if self.analysis is None:
            return
        if path is None:
            path, _ = QFileDialog.getSaveFileName(self, tr("ui.action.export_report"), "report.html",
                                                     tr("ui.filter_report"))
            if not path:
                return
        path = Path(path)
        if path.suffix.lower() != ".html":
            path = path.with_suffix(".html")
        a = self.analysis

        def task(_p):
            from .. import report

            return report.html_report(a, path)

        self.run(task, lambda file: self.status.setText(tr("ui.status.report", file=str(file))),
                   tr("ui.status.exporting"))

    # ------------------------------------------------------------------ save and copy a figure
    def save_figure(self, figure: str, path=None):
        """Writes a figure like "Export everything" does (300 dpi, tight crop, white background), in the format of the
        extension."""
        spec = next((e for e in self.specs if e["id"] == figure), None)
        if spec is None or self.analysis is None:
            return
        if path is None:
            path, selected_filter = QFileDialog.getSaveFileName(self, tr("ui.figure.save"), f"{figure}.png",
                                                          tr("ui.filter_figure"))
            if not path:
                return
            if not Path(path).suffix:
                path += "." + ("svg" if "svg" in selected_filter.lower() else "pdf" if "pdf" in selected_filter.lower() else "png")
        path = Path(path)
        a = self.analysis

        def task(_p):
            from ..export import save_figure

            fmt = path.suffix.lstrip(".").lower() or "png"
            return save_figure(a.figure(spec).fig, path.parent, path.stem, (fmt,))[0]

        self.run(task, lambda file: self.status.setText(tr("ui.figure.saved", file=str(file))),
                   tr("ui.status.drawing"))

    def copy_figure(self, figure: str):
        """Copies the figure (PNG at 300 dpi) to the clipboard."""
        spec = next((e for e in self.specs if e["id"] == figure), None)
        if spec is None or self.analysis is None:
            return
        a = self.analysis

        def task(_p):
            import io

            from ..viz.style import DPI

            buf = io.BytesIO()
            a.figure(spec).fig.savefig(buf, format="png", dpi=DPI, bbox_inches="tight", facecolor="white")
            return buf.getvalue()

        def finish(data):
            from PySide6.QtGui import QImage

            QApplication.clipboard().setImage(QImage.fromData(data))
            self.status.setText(tr("ui.figure.copied"))

        self.run(task, finish, tr("ui.status.drawing"))

    # ------------------------------------------------------------------ figure menu
    def build_figure_menu(self, figure: str, kind: str, key=None) -> QMenu:
        """Right-click menu on a figure: restore labels, the label of an individual and the labels of this figure."""
        from .panels import LABEL_MODES

        menu = QMenu(self)
        spec = next((e for e in self.specs if e["id"] == figure), {})
        individuals = spec.get("kind") == "individuals"
        if kind == "label":
            menu.addAction(tr("ui.figure.restore_one"), lambda: self.restore_labels(figure, key))
            menu.addAction(tr("ui.figure.restore_all"), lambda: self.restore_labels(figure, None))
        if individuals and kind in ("label", "point") and not str(key).startswith("sup:"):
            if not menu.isEmpty():
                menu.addSeparator()
            texts = self.analysis.individual_texts() if self.analysis is not None else {}
            name = next((t for i, t in texts.items() if str(i) == str(key)), str(key))
            current = (self.project.data["figures"]["individuals"].get("force") or {}).get(str(key))
            for mode, label in (("show", "ui.figure.show_ind"), ("hide", "ui.figure.hide_ind"),
                                 (None, "ui.figure.auto_ind")):
                action = menu.addAction(tr(label, name=name), lambda m=mode: self.force_label(key, m))
                action.setCheckable(True)
                action.setChecked(current == mode)
        if not menu.isEmpty():
            menu.addSeparator()
        menu.addAction(tr("ui.figs.options_this"), lambda: self.figure_options(figure))
        menu.addAction(tr("ui.figs.hide_this"), lambda: self.hide_figure(figure))
        menu.addAction(tr("ui.figs.new"), lambda: self.new_figure())
        if individuals:
            menu.addSeparator()
            sub = menu.addMenu(tr("ui.figure.figure_labels"))
            current = self.project.figure_options(figure).get("labels")
            group = QActionGroup(sub)
            for mode in (None, *LABEL_MODES):
                text = tr("ui.figure.panel_default") if mode is None else tr(f"ui.labels_ind.{mode}")
                action = sub.addAction(text, lambda m=mode: self.figure_labels(figure, m))
                action.setCheckable(True)
                action.setChecked(current == mode)
                group.addAction(action)
                if mode is None:
                    sub.addSeparator()
        return menu

    def new_figure(self, spec: dict | None = None):
        """Adds a figure (another plane, individuals by category, categories with trajectories...)."""
        from .figure_dialogs import FigureDialog, FiguresDialog

        if self.analysis is None:
            return None
        if spec is None:
            dialog = FigureDialog(self)
            if dialog.exec() != QDialog.Accepted:
                return None
            spec = dialog.result()
        manager = FiguresDialog(self)
        fid = manager.add(spec)
        manager.apply()
        self.changed()
        return fid

    def manage_figures(self):
        from .figure_dialogs import FiguresDialog

        if self.analysis is None:
            return
        manager = FiguresDialog(self)
        if manager.exec() == QDialog.Accepted:
            manager.apply()
            self.changed()

    def figure_options(self, figure: str, new: dict | None = None):
        from .figure_dialogs import FiguresDialog

        manager = FiguresDialog(self)
        manager.edit(figure, new)
        manager.apply()
        self.changed()

    def hide_figure(self, figure: str):
        hidden = self.project.data["figures"].setdefault("hidden", [])
        if figure not in hidden:
            hidden.append(figure)
        self.changed()

    def figure_menu(self, figure: str, kind: str, key=None):
        from PySide6.QtGui import QCursor

        menu = self.build_figure_menu(figure, kind, key)
        if not menu.isEmpty():
            menu.exec(QCursor.pos())

    def force_label(self, individual, mode):
        """Show, hide or give back to the chosen mode the label of an individual (in every figure)."""
        self.project.force_individual_label(individual, mode)
        self.clustering_panel._individuals_state()
        self.changed()

    def figure_labels(self, figure: str, mode):
        """Individual labels mode of this figure only (None: the default of the Clustering panel)."""
        self.project.set_figure_option(figure, "labels", mode)
        self.changed()

    # ------------------------------------------------------------------ export, preferences, help
    def export(self, folder=None):
        if self.analysis is None:
            return
        if folder is None:
            folder = QFileDialog.getExistingDirectory(self, tr("ui.action.export"))
            if not folder:
                return
        a = self.analysis

        def finish(files):
            self.status.setText(tr("ui.status.exported", n=len(files), folder=str(folder)))

        self.run(lambda p: export_everything(a, folder, progress=p), finish, tr("ui.status.exporting"))

    def preferences(self):
        dialog = PreferencesDialog(self)
        if dialog.exec() != QDialog.Accepted:
            return
        self.apply_preferences(dialog.language.currentData(), dialog.theme.currentData())

    def apply_preferences(self, language: str, appearance: str):
        """Applies what changed: the theme applies at once; only a language change reopens the window."""
        if appearance != theme.current_theme():
            self.apply_theme(appearance)
        if (language or "") != (QSettings().value("language", "") or ""):
            return self.apply_language(language)
        return self

    def apply_theme(self, appearance: str):
        """Light, dark or system theme, in every open window, without recomputing anything."""
        theme.apply_theme(appearance)
        open_windows = [w for w in QApplication.topLevelWidgets() if isinstance(w, MainWindow)]
        for window in [self] + [j for j in open_windows if j is not self]:
            for name, action in getattr(window, "theme_actions", {}).items():
                action.setChecked(name == theme.current_theme())
            if window.reading is not None:
                window.categories_panel.load()  # marker icons on the new background

    def apply_language(self, language: str):
        QSettings().setValue("language", language or "")
        set_language(language or language_of(QLocale.system().name()))
        install_qt_translations(QApplication.instance(), language_of(language or QLocale.system().name()))
        new = MainWindow(self.project, self.reading)
        new.modified = self.modified
        new.confirm_on_close = self.confirm_on_close
        new.resize(self.size())
        app = QApplication.instance()
        app._windows = [j for j in getattr(app, "_windows", []) if j is not self] + [new]
        new.show()
        self.modified = False
        self.close()
        return new

    def open_example(self, folder=None):
        """Copies the fictitious example (survey of cultural practices) to a writable folder and opens it."""
        import shutil

        from PySide6.QtCore import QStandardPaths

        from ..example import example_path
        from ..i18n import current_language

        origin = example_path(current_language())
        if folder is None:
            folder = Path(QStandardPaths.writableLocation(QStandardPaths.AppDataLocation)) / "examples"
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        for file in (origin, origin.with_name(origin.name.replace(EXTENSION, ".csv"))):
            dest = folder / file.name
            if not dest.exists():
                shutil.copy2(file, dest)
        self.open_project(folder / origin.name)
        return folder / origin.name

    def guide(self):
        self._guide = MeasuresGuide(self)
        self._guide.show()

    # ------------------------------------------------------------------- events
    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        urls = event.mimeData().urls()
        if not urls:
            return
        path = urls[0].toLocalFile()
        if path.endswith(".json"):
            self.open_project(path)
        else:
            self.open_data(path)

    def closeEvent(self, event):
        if self.modified and self.confirm_on_close:
            resp = QMessageBox.question(self, "ModernMCA", tr("ui.question.save"),
                                        QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel)
            if resp == QMessageBox.Cancel or (resp == QMessageBox.Save and not self.save_project()):
                event.ignore()
                return
        self._store_state()
        self.wait(10_000)
        event.accept()
