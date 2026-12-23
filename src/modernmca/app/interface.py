"""GUI pieces that guide the user: start screen, panel instruction strips, warnings centre, tables bar (search,
copy, save), undo/redo history and the list of recent files."""
from __future__ import annotations

import copy
import time
from pathlib import Path

from PySide6.QtCore import QRectF, QSettings, Qt, Signal
from PySide6.QtGui import QPainter, QPalette
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QTextBrowser,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..i18n import CATALOGS, current_language, tr
from . import theme
from .theme import secondary_text

MAX_RECENT = 10


# --------------------------------------------------------------------------------------------- recent files
# QSettings keys of 0.3.x -> current ones (copied once, at start-up, so no preference is lost)
OLD_SETTINGS = {"idioma": "language", "aparencia": "appearance", "recentes": "recent", "janela/geometria": "window/geometry",
                "janela/divisao": "window/split", "janela/divisao_direita": "window/right_split",
                "janela/painel": "window/panel", "instrucoes/mostrar": "instructions/show"}


def migrate_settings():
    """Copies the 0.3.x preferences (Portuguese keys) to the current keys and removes the old ones."""
    cfg = QSettings()
    for old in cfg.allKeys():
        new = OLD_SETTINGS.get(old) or (f"instructions/{old.split('/', 1)[1]}" if old.startswith("instrucoes/") else None)
        if new is None:
            continue
        if not cfg.contains(new):
            cfg.setValue(new, cfg.value(old))
        cfg.remove(old)


def recent() -> list[str]:
    """Files opened last (projects and data), from the most recent to the oldest, only those that still exist."""
    entries = QSettings().value("recent", []) or []
    if isinstance(entries, str):
        entries = [entries]
    return [c for c in entries if Path(c).exists()]


def remember(path) -> None:
    path = str(Path(path).resolve())
    entries = [c for c in recent() if c != path]
    QSettings().setValue("recent", [path] + entries[: MAX_RECENT - 1])


def clear_recent() -> None:
    QSettings().setValue("recent", [])


# ------------------------------------------------------------------------------------------------- start screen
class StartScreen(QWidget):
    """What shows up in place of the figures while no data has been opened: the steps, the buttons and recent files."""

    open_data = Signal()
    open_project = Signal()
    open_example = Signal()
    open_recent = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("start_screen")
        external = QHBoxLayout(self)
        external.addStretch(1)
        column = QVBoxLayout()
        column.addStretch(1)
        title = QLabel(tr("ui.start.title"))
        font = title.font()
        font.setPointSizeF(font.pointSizeF() * 1.8)
        font.setBold(True)
        title.setFont(font)
        column.addWidget(title)
        sub = QLabel(tr("ui.start.subtitle"))
        sub.setWordWrap(True)
        column.addWidget(sub)
        steps = QLabel(tr("ui.start.steps"))
        steps.setWordWrap(True)
        steps.setTextFormat(Qt.RichText)
        column.addWidget(steps)
        buttons = QHBoxLayout()
        for key, sign in (("ui.start.open_data", self.open_data), ("ui.start.open_project", self.open_project),
                             ("ui.start.example", self.open_example)):
            bt = QPushButton(tr(key))
            bt.setMinimumHeight(34)
            bt.clicked.connect(lambda _=False, s=sign: s.emit())
            if key == "ui.start.example":
                bt.setToolTip(tr("ui.start.example_hint"))
            buttons.addWidget(bt)
        column.addLayout(buttons)
        hint = QLabel(tr("ui.start.drag"))
        secondary_text(hint)
        column.addWidget(hint)
        column.addSpacing(12)
        label = QLabel(f"<b>{tr('ui.start.recent')}</b>")
        column.addWidget(label)
        self.entries = QListWidget()
        self.entries.setMaximumHeight(170)
        self.entries.itemActivated.connect(lambda item: self.open_recent.emit(item.data(Qt.UserRole)))
        self.entries.itemDoubleClicked.connect(lambda item: self.open_recent.emit(item.data(Qt.UserRole)))
        column.addWidget(self.entries)
        column.addStretch(2)
        box = QWidget()
        box.setLayout(column)
        box.setMaximumWidth(760)
        external.addWidget(box, 4)
        external.addStretch(1)
        self.update()

    def update(self):
        self.entries.clear()
        paths = recent()
        if not paths:
            item = QListWidgetItem(tr("ui.start.no_recent"))
            item.setFlags(Qt.NoItemFlags)
            self.entries.addItem(item)
        for c in paths:
            item = QListWidgetItem(f"{Path(c).name}    —    {Path(c).parent}")
            item.setData(Qt.UserRole, c)
            item.setToolTip(c)
            self.entries.addItem(item)


# ------------------------------------------------------------------------------------------- instruction strips
class InstructionStrip(QFrame):
    """One or two sentences at the top of a panel: what it does and what to do in it. It goes away with the "×"
    (remembered across sessions) and comes back from View › Instructions in panels."""

    def __init__(self, key: str, parent=None):
        super().__init__(parent)
        self.key = key
        self.setObjectName(f"instruction_{key}")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(8, 6, 4, 6)
        text = QLabel(tr(f"ui.instr.{key}"))
        text.setWordWrap(True)
        text.setTextFormat(Qt.RichText)
        lay.addWidget(text, 1)
        close = QToolButton()
        close.setText("×")
        close.setAutoRaise(True)
        close.setToolTip(tr("ui.instr.close"))
        close.clicked.connect(self.dismiss)
        lay.addWidget(close, 0, Qt.AlignTop)
        self.update()

    def paintEvent(self, event):
        """Rounded background with the palette colours (follows theme changes; a style sheet with palette() would keep
        the colours of the previous theme)."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(self.palette().color(QPalette.Mid))
        painter.setBrush(self.palette().color(QPalette.AlternateBase))
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 4, 4)
        painter.end()

    def dismiss(self):
        QSettings().setValue(f"instructions/{self.key}", False)
        self.hide()

    def update(self):
        self.setVisible(bool(QSettings().value("instructions/show", True, type=bool))
                        and bool(QSettings().value(f"instructions/{self.key}", True, type=bool)))


def show_instructions(enable: bool, strips) -> None:
    """Turns every strip on or off (turning on also brings back the dismissed ones)."""
    QSettings().setValue("instructions/show", bool(enable))
    for strip in strips:
        if enable:
            QSettings().setValue(f"instructions/{strip.key}", True)
        strip.update()


def with_instruction(panel: QWidget, key: str) -> tuple[QWidget, InstructionStrip]:
    box = QWidget()
    lay = QVBoxLayout(box)
    lay.setContentsMargins(0, 0, 0, 0)
    strip = InstructionStrip(key)
    lay.addWidget(strip)
    lay.addWidget(panel, 1)
    return box, strip


# ------------------------------------------------------------------------------------------- warnings centre
def warning_action(warning) -> str | None:
    """What to do about a warning from the core (catalog text `action.<code>`), if there is one."""
    code = getattr(warning, "code", None)
    if not code:
        return None
    key = f"action.{code}"
    return tr(key) if key in CATALOGS.get(current_language(), CATALOGS["en"]) else None


def warnings_html(warning_list) -> str:
    import html

    if not warning_list:
        return f"<p>{html.escape(tr('ui.warnings.none'))}</p>"
    parts = [f"<p style='color:{theme.color('secondary').name()}'>{html.escape(tr('ui.warnings.instruction'))}</p>"]
    for warning in warning_list:
        parts.append(f"<p><b>⚠ {html.escape(str(warning))}</b>")
        action = warning_action(warning)
        if action:
            parts.append(f"<br>{html.escape(tr('ui.warnings.what_to_do'))} {html.escape(action)}")
        parts.append("</p>")
    return "\n".join(parts)


class WarningsDialog(QDialog):
    """Every warning of the analysis, each with what it means and what to do."""

    def __init__(self, warning_list, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("ui.warnings.title"))
        self.resize(640, 460)
        lay = QVBoxLayout(self)
        self.text = QTextBrowser()
        self.text.setHtml(warnings_html(list(warning_list)))
        lay.addWidget(self.text)
        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)


# ------------------------------------------------------------------------------------------- tables bar
class TablesBar(QWidget):
    """Search, copy and save the table of the current tab, plus the legend of the highlights."""

    message = Signal(str)

    def __init__(self, tabs, parent=None):
        super().__init__(parent)
        self.tabs = tabs
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        row = QHBoxLayout()
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText(tr("ui.tables.search"))
        self.search_box.setClearButtonEnabled(True)
        self.search_box.textChanged.connect(self.search)
        row.addWidget(self.search_box, 1)
        copy = QPushButton(tr("ui.tables.copy"))
        copy.clicked.connect(self.copy)
        save = QPushButton(tr("ui.tables.save"))
        save.clicked.connect(lambda: self.save())
        row.addWidget(copy)
        row.addWidget(save)
        lay.addLayout(row)
        legend = QLabel(tr("ui.tables.legend"))
        legend.setWordWrap(True)
        secondary_text(legend, scale=0.9)
        lay.addWidget(legend)
        tabs.currentChanged.connect(lambda _: self.search(self.search_box.text()))

    def view(self):
        return self.tabs.currentWidget()

    def search(self, text: str):
        view = self.view()
        if view is not None and hasattr(view.model(), "search"):
            view.model().search(text)

    def copy(self):
        view = self.view()
        if view is None:
            return
        view.copy(only_selection=bool(view.selectionModel().selectedIndexes()))
        self.message.emit(tr("ui.tables.copied", n=view.model().rowCount()))

    def save(self, path=None):
        view = self.view()
        if view is None:
            return None
        name = view.objectName().removeprefix("table_") or "table"
        if path is None:
            path, selected_filter = QFileDialog.getSaveFileName(self, tr("ui.tables.save"), f"{name}.csv",
                                                          tr("ui.filter_table"))
            if not path:
                return None
            if not Path(path).suffix:
                path += ".xlsx" if "xlsx" in selected_filter else ".csv"
        path = Path(path)
        df = view.df_visible()
        if path.suffix.lower() == ".xlsx":
            from ..export import write_xlsx

            write_xlsx({name: df}, path)
        else:
            df.to_csv(path)
        self.message.emit(tr("ui.tables.saved", file=str(path)))
        return path


# -------------------------------------------------------------------------------------------------- undo/redo
class History:
    """Stacks of project states for undo and redo. Consecutive changes (less than `merge` seconds apart, like clicks on
    a number box) become a single step."""

    def __init__(self, limit: int = 100, merges: float = 0.8):
        self.limit, self.merges = limit, merges
        self.restart(None)

    def restart(self, state: dict | None):
        self.undo_stack: list[dict] = []
        self.redo_stack: list[dict] = []
        self.current = copy.deepcopy(state)
        self._last = 0.0

    def record(self, state: dict):
        """Called after each change: the previous state goes to the undo stack."""
        if self.current is None or state == self.current:
            return
        now = time.monotonic()
        if not (self.undo_stack and now - self._last < self.merges):
            self.undo_stack.append(self.current)
            del self.undo_stack[: -self.limit]
        self._last = now
        self.current = copy.deepcopy(state)
        self.redo_stack.clear()

    def undo(self, state: dict) -> dict | None:
        if not self.undo_stack:
            return None
        self.record(state)
        self.redo_stack.append(copy.deepcopy(state))
        self.current = self.undo_stack.pop()
        self._last = 0.0
        return copy.deepcopy(self.current)

    def redo(self, state: dict) -> dict | None:
        if not self.redo_stack:
            return None
        self.undo_stack.append(copy.deepcopy(state))
        self.current = self.redo_stack.pop()
        self._last = 0.0
        return copy.deepcopy(self.current)

    @property
    def can_undo(self) -> bool:
        return bool(self.undo_stack)

    @property
    def can_redo(self) -> bool:
        return bool(self.redo_stack)
