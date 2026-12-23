"""Data preparation inside the project: recode the categories of a variable (merge, rename, treat as missing) and
deal with rare categories. The data file does not change: the recoding lives in the `.acm.json`."""
from __future__ import annotations

import pandas as pd
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from ..i18n import current_language, tr
from .common import with_help


def _fixed(text: str) -> QTableWidgetItem:
    item = QTableWidgetItem(text)
    item.setFlags(item.flags() & ~Qt.ItemIsEditable)
    return item


def _pct(value: float) -> str:
    text = f"{value:.1f}"
    return text.replace(".", ",") if current_language() == "pt_BR" else text


class RecodeDialog(QDialog):
    """Original values of a variable, with the count and the new value of each one (editable). Several values with the
    same new value become a single category; an empty new value becomes missing."""

    def __init__(self, variable: str, column: pd.Series, replacements: dict, parent=None):
        super().__init__(parent)
        self.variable = variable
        self.setWindowTitle(tr("ui.recode.title", var=variable))
        self.resize(560, 480)
        lay = QVBoxLayout(self)
        instruction = QLabel(tr("ui.recode.instruction"))
        instruction.setWordWrap(True)
        lay.addWidget(with_help(instruction, "recoding"))
        count = column.dropna().astype(str).value_counts()
        values = sorted(count.index, key=str)
        total = len(column)
        self.table = QTableWidget(len(values), 4)
        self.table.setHorizontalHeaderLabels([tr("ui.recode.original"), tr("ui.col.n"), tr("ui.col.pct"),
                                               tr("ui.recode.new")])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        for i, value in enumerate(values):
            self.table.setItem(i, 0, _fixed(value))
            n = int(count[value])
            self.table.setItem(i, 1, _fixed(str(n)))
            self.table.setItem(i, 2, _fixed(_pct(100 * n / total if total else 0)))
            self.table.setItem(i, 3, QTableWidgetItem(str(replacements.get(value, value))))
        self.table.resizeColumnsToContents()
        lay.addWidget(self.table, 1)
        action_buttons = QHBoxLayout()
        for key, function in (("ui.recode.merge", lambda: self.merge_selected()),
                              ("ui.recode.missing", self.mark_selected_missing),
                              ("ui.recode.originals", self.original)):
            bt = QPushButton(tr(key))
            bt.clicked.connect(lambda _=False, f=function: f())
            action_buttons.addWidget(bt)
        lay.addLayout(action_buttons)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)

    def _rows(self) -> list[int]:
        return sorted({i.row() for i in self.table.selectedIndexes()})

    def merge_selected(self, name: str | None = None):
        rows = self._rows()
        if not rows:
            return
        if name is None:
            suggestion = " / ".join(self.table.item(i, 3).text() for i in rows)
            name, ok = QInputDialog.getText(self, tr("ui.recode.merge"), tr("ui.recode.merge_question"),
                                            text=suggestion)
            if not ok:
                return
        for i in rows:
            self.table.item(i, 3).setText(name.strip())

    def mark_selected_missing(self):
        for i in self._rows():
            self.table.item(i, 3).setText("")

    def original(self):
        for i in range(self.table.rowCount()):
            self.table.item(i, 3).setText(self.table.item(i, 0).text())

    def replacements(self) -> dict:
        output = {}
        for i in range(self.table.rowCount()):
            original, new = self.table.item(i, 0).text(), self.table.item(i, 3).text().strip()
            if new != original:
                output[original] = new
        return output


class RareDialog(QDialog):
    """Active categories with fewer than 5% of the individuals, with the two usual ways out: make them passive (specific
    MCA) or merge them with another category of the same variable."""

    def __init__(self, window, parent=None):
        super().__init__(parent or window)
        self.window = window
        self.setWindowTitle(tr("ui.rare.title"))
        self.resize(620, 420)
        lay = QVBoxLayout(self)
        instruction = QLabel(tr("ui.rare.instruction"))
        instruction.setWordWrap(True)
        lay.addWidget(with_help(instruction, "rare_categories"))
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels([tr("ui.col.category"), tr("ui.col.variable"), tr("ui.col.n"),
                                               tr("ui.col.pct")])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        lay.addWidget(self.table, 1)
        self.empty = QLabel()
        lay.addWidget(self.empty)
        actions = QHBoxLayout()
        self.bt_passive = QPushButton(tr("ui.rare.passive"))
        self.bt_passive.clicked.connect(lambda: self.passive())
        self.bt_recode = QPushButton(tr("ui.rare.recode"))
        self.bt_recode.clicked.connect(self.recode)
        actions.addWidget(self.bt_passive)
        actions.addWidget(self.bt_recode)
        actions.addStretch(1)
        lay.addLayout(actions)
        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        self.update()

    def update(self):
        a = self.window.analysis
        rare = a.rare_categories() if a is not None and a.model is not None else []
        self.table.setRowCount(len(rare))
        if a is not None and a.model is not None:
            m = a.model
            n_total = m.n_individuals_
            cont = dict(zip(map(str, m.categories_), m.category_counts_))
            var_of = dict(zip(map(str, m.categories_), m.category_variable_))
            for i, cat in enumerate(rare):
                self.table.setItem(i, 0, _fixed(cat))
                self.table.setItem(i, 1, _fixed(str(var_of[cat])))
                self.table.setItem(i, 2, _fixed(str(int(cont[cat]))))
                self.table.setItem(i, 3, _fixed(_pct(100 * cont[cat] / n_total)))
        self.table.resizeColumnsToContents()
        self.empty.setText(tr("ui.rare.none", pct="5") if not rare else "")
        for bt in (self.bt_passive, self.bt_recode):
            bt.setEnabled(bool(rare))

    def _selected(self) -> list[tuple[str, str]]:
        rows = sorted({i.row() for i in self.table.selectedIndexes()}) or range(self.table.rowCount())
        return [(self.table.item(i, 0).text(), self.table.item(i, 1).text()) for i in rows]

    def passive(self, categories: list[str] | None = None):
        """Marks the selected categories as passive (with no selection, every category in the list)."""
        cats = categories if categories is not None else [c for c, _ in self._selected()]
        for cat in cats:
            self.window.project.data["categories"].setdefault(cat, {})["passive"] = True
        self.window.categories_panel.load()
        self.window.changed()
        self.accept()

    def recode(self):
        selected = self._selected()
        if selected:
            self.accept()
            self.window.recode_variable(selected[0][1])
