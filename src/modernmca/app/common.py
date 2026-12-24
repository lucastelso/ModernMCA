"""Shared GUI components: help ("?"), the measures guide, pandas tables and background tasks."""
from __future__ import annotations

import html
import math
import re
import traceback

import numpy as np
import pandas as pd
from PySide6.QtCore import (
    QAbstractTableModel,
    QModelIndex,
    QObject,
    QRect,
    QRunnable,
    QSortFilterProxyModel,
    Qt,
    Signal,
    Slot,
)
from PySide6.QtGui import QBrush, QFont, QKeySequence
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QTableView,
    QTextBrowser,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from .. import help
from ..i18n import CATALOGS, current_language, localize_number, tr
from . import theme


# ------------------------------------------------------------------------------------------------- help
def help_html(key: str, value=None, **context) -> str:
    t = help.text(key)
    if not t:
        return html.escape(key)
    parts = [f"<h3>{html.escape(t['title'])}</h3>"]
    for campo, label in (("measures", "ui.help.measures"), ("reading", "ui.help.reading"), ("caveats", "ui.help.caveats")):
        if t.get(campo):
            parts.append(f"<p><b>{tr(label)}</b> {html.escape(t[campo])}</p>")
    if value is not None:
        row = help.result_reading(key, value, **context)
        if row:
            parts.append(f"<p style='background:{theme.color('background').name()};padding:4px'>"
                          f"<b>{tr('ui.help.result')}</b> "
                          f"{html.escape(row)}</p>")
    if t.get("ref"):
        parts.append(f"<p style='color:{theme.color('secondary').name()}'><b>{tr('ui.help.ref')}</b> "
                      f"{html.escape(t['ref'])}</p>")
    return "\n".join(parts)


class HelpWindow(QDialog):
    def __init__(self, key: str, value=None, parent=None, **context):
        super().__init__(parent)
        t = help.text(key) or {"title": key}
        self.setWindowTitle(t["title"])
        self.resize(520, 380)
        lay = QVBoxLayout(self)
        self.text = QTextBrowser()
        self.text.setOpenExternalLinks(True)
        self.text.setHtml(help_html(key, value, **context))
        lay.addWidget(self.text)
        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)


class HelpButton(QToolButton):
    """A "?" button that opens the explanation of `key`; `value` (a function) adds the "In your result" line."""

    def __init__(self, key: str, value=None, parent=None, **context):
        super().__init__(parent)
        self.key, self.value, self.context = key, value, context
        self.setText("?")
        self.setFixedSize(22, 22)
        self.setToolTip(help.tooltip(key))
        self.setObjectName(f"help_{key}")
        self.clicked.connect(self.open)

    def open(self):
        value = self.value() if callable(self.value) else self.value
        self.window = HelpWindow(self.key, value, self, **self.context)
        self.window.show()


def with_help(widget: QWidget, key: str, value=None) -> QWidget:
    """The widget with a "?" button on its right."""
    box = QWidget()
    lay = QHBoxLayout(box)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.addWidget(widget, 1)
    lay.addWidget(HelpButton(key, value))
    return box


class MeasuresGuide(QDialog):
    """Every help entry, with search."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("ui.guide.title"))
        self.resize(820, 520)
        lay = QVBoxLayout(self)
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText(tr("ui.guide.search"))
        self.search_box.textChanged.connect(self.apply_filter)
        lay.addWidget(self.search_box)
        mid = QHBoxLayout()
        self.entries = QListWidget()
        self.text = QTextBrowser()
        mid.addWidget(self.entries, 1)
        mid.addWidget(self.text, 2)
        lay.addLayout(mid)
        self.help_entries = help.entries()
        for key, t in sorted(self.help_entries.items(), key=lambda kv: kv[1]["title"].lower()):
            item = QListWidgetItem(t["title"])
            item.setData(Qt.UserRole, key)
            self.entries.addItem(item)
        self.entries.currentItemChanged.connect(lambda item, _: item and self.text.setHtml(help_html(item.data(Qt.UserRole))))
        self.entries.setCurrentRow(0)

    def apply_filter(self, term: str):
        term = term.lower().strip()
        for i in range(self.entries.count()):
            item = self.entries.item(i)
            t = self.help_entries[item.data(Qt.UserRole)]
            item.setHidden(bool(term) and term not in (t["title"] + " " + t["measures"]).lower())


# ------------------------------------------------------------------------------------------------- tables
def display_value(column, value):
    """Identifier values of some result columns shown in the GUI language (the tables and files keep the identifier):
    the kind of variable in the cluster profiling and the clusters in the cluster × variables test."""
    if column == "kind" and value in ("active", "supplementary"):
        return tr(f"ui.role.{value}")
    if column in ("variable_a", "variable_b") and value == "cluster":
        return tr("ui.tests.cluster_col")
    return value


def format_value(value, language: str | None = None) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return ""
    if isinstance(value, (bool, np.bool_)):
        return "✓" if value else ""
    if isinstance(value, (int, np.integer)):
        return str(int(value))
    if isinstance(value, (float, np.floating)):
        if float(value).is_integer() and abs(value) < 1e9:
            text = str(int(value))
        else:
            text = f"{value:.4f}"
        return localize_number(text, language)
    return str(value)


def header(column) -> str:
    """Header shown for a table column, in the GUI language ('Ctr 2' → 'Ctr 2' in English, 'Contr 2' in Portuguese). The
    column names in the data and in the exported files do not change; columns without a translation (user data) stay
    as they are."""
    if isinstance(column, tuple):
        return " / ".join(map(str, column))
    name = str(column)
    cat = CATALOGS.get(current_language(), CATALOGS["en"])
    if f"col.{name}" in cat:
        return tr(f"col.{name}")
    m = re.fullmatch(r"(.*?)[ _](\d+)", name)
    if m and f"col.{m.group(1)}#" in cat:
        return tr(f"col.{m.group(1)}#", n=m.group(2))
    return name


_P_VALUES = ("p_value", "p_asymptotic", "p_permutation", "pearson_p", "spearman_p")


def _number(value) -> float | None:
    if isinstance(value, (bool, np.bool_)) or value is None:
        return None
    if isinstance(value, (int, float, np.integer, np.floating)):
        v = float(value)
        return None if math.isnan(v) else v
    return None


class PandasModel(QAbstractTableModel):
    """A read-only DataFrame for QTableView, with the tooltip of each column taken from the help and highlights:
    contribution above average in bold, |test value| ≥ 2 in bold and colour (blue > 0, red < 0) and p < 0.05 in bold.
    `Qt.UserRole` returns the raw value (to sort numbers as numbers)."""

    def __init__(self, df: pd.DataFrame | None = None, parent=None):
        super().__init__(parent)
        self.df = df if df is not None else pd.DataFrame()
        self._prepare()

    def set_frame(self, df: pd.DataFrame):
        self.beginResetModel()
        self.df = df
        self._prepare()
        self.endResetModel()

    def _prepare(self):
        """Kind of highlight of each column and, for the contributions, the mean (100/K)."""
        self._highlight: dict[int, tuple] = {}
        mean_attrs = self.df.attrs.get("mean_contribution") if hasattr(self.df, "attrs") else None
        for j, col in enumerate(self.df.columns):
            name = str(col)
            if name.startswith("Ctr "):
                valid = pd.to_numeric(self.df.iloc[:, j], errors="coerce").notna().sum()
                mean = mean_attrs if mean_attrs is not None else (100 / valid if valid else None)
                if mean:
                    self._highlight[j] = ("contribution", mean)
            elif name.startswith("v.test") or name == "v_test":
                self._highlight[j] = ("vtest", 2.0)
            elif name.startswith(_P_VALUES):
                self._highlight[j] = ("p", 0.05)

    def highlight(self, row: int, column: int) -> str | None:
        """'above', 'positive', 'negative' or 'significant' (or None) for the cell."""
        rule = self._highlight.get(column)
        if rule is None:
            return None
        v = _number(self.df.iat[row, column])
        if v is None:
            return None
        kind, limit = rule
        if kind == "contribution":
            return "above" if v > limit else None
        if kind == "vtest":
            return ("positive" if v > 0 else "negative") if abs(v) >= limit else None
        return "significant" if v < limit else None

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.df)

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else self.df.shape[1]

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        value = self.df.iat[index.row(), index.column()]
        if role == Qt.DisplayRole:
            return format_value(display_value(self.df.columns[index.column()], value))
        if role == Qt.UserRole:
            v = _number(value)
            return v if v is not None else ("" if value is None or (isinstance(value, float) and math.isnan(value))
                                            else str(value))
        if role == Qt.TextAlignmentRole and isinstance(value, (int, float, np.number)) and not isinstance(value, bool):
            return int(Qt.AlignRight | Qt.AlignVCenter)
        if role in (Qt.FontRole, Qt.ForegroundRole) and self._highlight:
            d = self.highlight(index.row(), index.column())
            if d is None:
                return None
            if role == Qt.FontRole:
                font = QFont()
                font.setBold(True)
                return font
            if d in ("positive", "negative"):
                return QBrush(theme.color("blue" if d == "positive" else "red"))
        return None

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal:
            col = self.df.columns[section]
            if role == Qt.DisplayRole:
                return header(col)
            if role == Qt.ToolTipRole:
                return help.tooltip(help.column_key(col))
        elif role == Qt.DisplayRole:
            lbls = self.df.index[section]
            return " / ".join(map(str, lbls)) if isinstance(lbls, tuple) else str(lbls)
        return None

    def help_key(self, section: int) -> str:
        return help.column_key(self.df.columns[section])


class HelpHeader(QHeaderView):
    """Horizontal header with a "?" in each column that has help; clicking the "?" opens the explanation."""

    help_requested = Signal(int)

    def __init__(self, key_of=None, parent=None):
        super().__init__(Qt.Horizontal, parent)
        self.key_of = key_of
        self.setSectionsClickable(True)

    def _key(self, section: int) -> str | None:
        if self.key_of is not None:
            return self.key_of(section)
        model = self.model()
        return model.help_key(section) if hasattr(model, "help_key") else None

    def _rectangle(self, rect: QRect) -> QRect:
        return QRect(rect.right() - 15, rect.top() + (rect.height() - 13) // 2, 13, 13)

    def paintSection(self, painter, rect, section):
        painter.save()
        super().paintSection(painter, rect, section)
        painter.restore()
        key = self._key(section)
        if key and help.text(key):
            painter.save()
            r = self._rectangle(rect)
            painter.setPen(theme.color("secondary"))
            painter.drawEllipse(r)
            font = QFont(painter.font())
            font.setPointSizeF(max(6.0, font.pointSizeF() * 0.8))
            painter.setFont(font)
            painter.drawText(r, Qt.AlignCenter, "?")
            painter.restore()

    def sectionSizeFromContents(self, section):
        size = super().sectionSizeFromContents(section)
        size.setWidth(size.width() + 18)
        return size

    def mousePressEvent(self, event):
        section = self.logicalIndexAt(event.position().toPoint())
        if section >= 0:
            x = self.sectionViewportPosition(section)
            rect = QRect(x, 0, self.sectionSize(section), self.height())
            if self._rectangle(rect).adjusted(-2, -2, 2, 2).contains(event.position().toPoint()):
                key = self._key(section)
                if key and help.text(key):
                    self.help_requested.emit(section)
                    HelpWindow(key, parent=self).show()
                    return
        super().mousePressEvent(event)


class PandasFilter(QSortFilterProxyModel):
    """Sorts by the raw values (numbers as numbers, empty ones last) and filters by the text of any column.
    Passes `set_frame`, `df` and `help_key` on to the source model (the code calls `view.model().set_frame(df)`)."""

    def __init__(self, origin: PandasModel, parent=None):
        super().__init__(parent)
        self.setSourceModel(origin)
        self.setSortRole(Qt.UserRole)
        self.setFilterKeyColumn(-1)
        self.setFilterCaseSensitivity(Qt.CaseInsensitive)
        self.setDynamicSortFilter(False)

    @property
    def df(self) -> pd.DataFrame:
        return self.sourceModel().df

    def set_frame(self, df: pd.DataFrame):
        self.sourceModel().set_frame(df)

    def help_key(self, section: int) -> str:
        return self.sourceModel().help_key(section)

    def search(self, text: str):
        """Shows only the rows where some text (row label or cell) contains `text` (case-insensitive)."""
        self._term = text.strip().lower()
        self.invalidateFilter()

    def lessThan(self, left, right):
        a, b = left.data(Qt.UserRole), right.data(Qt.UserRole)
        if isinstance(a, str) and isinstance(b, str):
            return a.lower() < b.lower()
        if isinstance(a, float) and isinstance(b, float):
            return a < b
        return isinstance(a, float)  # numbers before text and before empty cells

    def filterAcceptsRow(self, row, parent):
        term = getattr(self, "_term", "")
        if not term:
            return True
        origin = self.sourceModel()
        if term in str(origin.headerData(row, Qt.Vertical)).lower():
            return True
        return any(term in format_value(origin.df.iat[row, j]).lower() for j in range(origin.df.shape[1]))


class PandasTable(QTableView):
    """Table of a DataFrame: sortable by the header, with search (`search`) and Ctrl+C (TSV, with the header)."""

    def keyPressEvent(self, event):
        if event.matches(QKeySequence.Copy):
            self.copy()
            return
        super().keyPressEvent(event)

    def tsv_text(self, only_selection: bool = True) -> str:
        """The selected cells (or the whole visible table) as tab-separated text."""
        model = self.model()
        indices = self.selectionModel().selectedIndexes() if only_selection else []
        if indices:
            rows = sorted({i.row() for i in indices})
            columns = sorted({i.column() for i in indices})
        else:
            rows, columns = list(range(model.rowCount())), list(range(model.columnCount()))
        output = ["\t".join([""] + [str(model.headerData(c, Qt.Horizontal)) for c in columns])]
        for r in rows:
            cells = [str(model.headerData(r, Qt.Vertical))]
            cells += [str(model.index(r, c).data(Qt.DisplayRole) or "") for c in columns]
            output.append("\t".join(cells))
        return "\n".join(output)

    def copy(self, only_selection: bool = True):
        from PySide6.QtWidgets import QApplication

        QApplication.clipboard().setText(self.tsv_text(only_selection))

    def df_visible(self) -> pd.DataFrame:
        """The DataFrame in the order and with the filter shown on screen."""
        model = self.model()
        origin = model.sourceModel()
        rows = [model.mapToSource(model.index(r, 0)).row() for r in range(model.rowCount())]
        return origin.df.iloc[rows] if origin.df.shape[1] else origin.df


def pandas_table(df: pd.DataFrame | None = None) -> PandasTable:
    view = PandasTable()
    view.setModel(PandasFilter(PandasModel(df), view))
    view.setHorizontalHeader(HelpHeader())
    view.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
    view.setSortingEnabled(True)
    view.horizontalHeader().setSortIndicator(-1, Qt.AscendingOrder)
    view.setAlternatingRowColors(True)
    return view


# ------------------------------------------------------------------------------------------- 2º plano
class Cancelled(Exception):
    """Raised by the progress callback when the user cancels the task."""


class TaskSignals(QObject):
    done = Signal(object)
    failed = Signal(str)
    progress = Signal(str, int, int)
    cancelled = Signal()


class Bridge(QObject):
    """Receives the signals of a `Task` in the GUI thread (the object lives there, and the connection is queued)."""

    def __init__(self, finish, fail, progress=None, cancel=None):
        super().__init__()
        self._finish, self._fail, self._progress, self._cancel = finish, fail, progress, cancel

    @Slot()
    def cancelled(self):
        if self._cancel is not None:
            self._cancel()

    @Slot(object)
    def done(self, result):
        self._finish(result)

    @Slot(str)
    def failed(self, message):
        self._fail(message)

    @Slot(str, int, int)
    def progress(self, stage, done, total):
        if self._progress is not None:
            self._progress(stage, done, total)


class Task(QRunnable):
    """Runs `function(progress)` in a QThreadPool and returns the result through the `done` signal.

    `cancel = True` stops the task at the next call of the progress callback (or before it starts, if it is still
    queued): the `cancelled` signal is emitted instead of `done`."""

    def __init__(self, function):
        super().__init__()
        self.function = function
        self.signs = TaskSignals()
        self.cancel = False
        self.setAutoDelete(True)

    def _progress(self, stage, i, n):
        if self.cancel:
            raise Cancelled
        self._emit(self.signs.progress, stage, int(i), int(n))

    def _emit(self, sign, *args):
        try:
            sign.emit(*args)
        except RuntimeError:  # the window was closed while the task was running: nobody is left to receive the result
            pass

    def run(self):
        try:
            if self.cancel:
                raise Cancelled
            result = self.function(self._progress)
        except Cancelled:
            self._emit(self.signs.cancelled)
            return
        except Exception as error:  # noqa: BLE001 - any failure goes to the GUI
            message = str(error) if isinstance(error, ValueError) else f"{error!r}\n{traceback.format_exc()}"
            self._emit(self.signs.failed, message)
            return
        self._emit(self.signs.done, result)


class TextDialog(QDialog):
    """Markdown text to read, copy and save (methods text, assisted reading)."""

    copied = Signal()

    def __init__(self, title: str, markdown: str, parent=None, help: str | None = None):
        super().__init__(parent)
        self.markdown = markdown
        self.setWindowTitle(title)
        self.resize(760, 620)
        lay = QVBoxLayout(self)
        self.text = QTextBrowser()
        self.text.setMarkdown(markdown)
        lay.addWidget(self.text)
        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        copy = buttons.addButton(tr("ui.report.copy"), QDialogButtonBox.ActionRole)
        copy.clicked.connect(self.copy)
        save = buttons.addButton(tr("ui.report.save_md"), QDialogButtonBox.ActionRole)
        save.clicked.connect(lambda: self.save())
        buttons.rejected.connect(self.reject)
        row = QHBoxLayout()
        if help:
            row.addWidget(HelpButton(help))
        row.addWidget(buttons, 1)
        lay.addLayout(row)

    def copy(self):
        from PySide6.QtWidgets import QApplication

        QApplication.clipboard().setText(self.markdown)
        self.copied.emit()

    def save(self, path=None):
        from pathlib import Path

        from PySide6.QtWidgets import QFileDialog

        if path is None:
            path, _ = QFileDialog.getSaveFileName(self, tr("ui.report.save_md"), "methods.md",
                                                     tr("ui.filter_md"))
            if not path:
                return None
        Path(path).write_text(self.markdown, encoding="utf-8")
        return Path(path)


def bold_label(text: str) -> QLabel:
    r = QLabel(text)
    f = r.font()
    f.setBold(True)
    r.setFont(f)
    return r
