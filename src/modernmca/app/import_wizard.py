"""Import wizard: detected format, id column and grouping of the 0/1 columns."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from ..core import inputs
from ..core.messages import MCAError
from ..i18n import tr
from . import theme
from .common import pandas_table, with_help


class ImportWizard(QDialog):
    def __init__(self, path, parent=None, config: dict | None = None):
        super().__init__(parent)
        self.path = path
        self.reading = None
        self._edited = False
        self.setWindowTitle(tr("ui.import.title"))
        self.resize(820, 620)
        config = config or {}
        self.raw = inputs.read_table(path)
        self.raw.columns = [str(c) for c in self.raw.columns]

        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(str(path)))
        form = QFormLayout()
        self.file_format = QComboBox()
        for value, key in (("auto", "ui.import.auto"), ("variables", "ui.import.variables"),
                             ("disjunctive", "ui.import.disjunctive")):
            self.file_format.addItem(tr(key), value)
        self.id_column = QComboBox()
        self.id_column.addItem(tr("ui.import.no_id"), None)
        for c in self.raw.columns:
            self.id_column.addItem(c, c)
        detected = inputs.detect_column_id(self.raw)
        self.id_column.setCurrentIndex(self.id_column.findData(config.get("id_column", detected)) if
                                       config.get("id_column", detected) is not None else 0)
        self.separator = QComboBox()
        for s in ("auto", "=", ":", "_"):
            self.separator.addItem(tr("ui.import.auto") if s == "auto" else s, s)
        self.position = QComboBox()
        for p, key in (("auto", "ui.import.auto"), ("validate", "ui.import.validate"),
                         ("first", "ui.import.first"), ("last", "ui.import.last")):
            self.position.addItem(tr(key), p)
        form.addRow(tr("ui.import.format"), with_help(self.file_format, "format"))
        form.addRow(tr("ui.import.id_column"), with_help(self.id_column, "id_column"))
        form.addRow(tr("ui.import.separator"), with_help(self.separator, "separator"))
        form.addRow(tr("ui.import.position"), self.position)
        lay.addLayout(form)
        self.status = QLabel()
        self.status.setWordWrap(True)
        lay.addWidget(self.status)
        lay.addWidget(QLabel(tr("ui.import.grouping")))
        self.groups = QTableWidget(0, 3)
        self.groups.setHorizontalHeaderLabels([tr("ui.import.column"), tr("ui.col.variable"),
                                               tr("ui.col.category")])
        self.groups.itemChanged.connect(self._group_edited)
        lay.addWidget(self.groups, 1)
        lay.addWidget(QLabel(tr("ui.import.preview")))
        self.preview = pandas_table()
        lay.addWidget(self.preview, 2)
        self.buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        lay.addWidget(self.buttons)
        for combo in (self.file_format, self.id_column, self.separator, self.position):
            combo.currentIndexChanged.connect(self._changed)
        self.update()

    def _changed(self):
        self._edited = False
        self.update()

    def grouping_edited(self) -> dict | None:
        if not self._edited:
            return None
        groups: dict = {}
        for i in range(self.groups.rowCount()):
            col = self.groups.item(i, 0).text()
            var = self.groups.item(i, 1).text().strip() or col
            cat = self.groups.item(i, 2).text().strip() or col
            groups.setdefault(var, {})[col] = cat
        return groups

    def _group_edited(self, _item):
        if not getattr(self, "_filling", False):
            self._edited = True
            self.update()

    def settings(self) -> dict:
        return {"format": self.file_format.currentData(), "id_column": self.id_column.currentData(),
                "separator": self.separator.currentData(), "position": self.position.currentData(),
                "grouping": self.grouping_edited()}

    def update(self):
        c = self.settings()
        try:
            self.reading = inputs.load(self.path, file_format=c["format"], id_column=c["id_column"],
                                             separator=c["separator"], position=c["position"],
                                             grouping=c["grouping"])
        except MCAError as error:
            self.reading = None
            self.status.setText(f"<span style='color:{theme.color('error').name()}'>{error}</span>")
            self.buttons.button(QDialogButtonBox.Ok).setEnabled(False)
            return
        self.buttons.button(QDialogButtonBox.Ok).setEnabled(True)
        L = self.reading
        text = tr("ui.import.detected", file_format=tr(f"ui.import.{L.file_format}"), n=len(L.variables),
                   q=L.variables.shape[1])
        if L.warnings:
            text += "<br>" + "<br>".join(str(a) for a in L.warnings)
        self.status.setText(text)
        self.preview.model().set_frame(L.variables.head(30))
        self._filling = True
        self.groups.setRowCount(0)
        if L.grouping:
            for var, mapping in L.grouping.items():
                for col, cat in mapping.items():
                    i = self.groups.rowCount()
                    self.groups.insertRow(i)
                    item = QTableWidgetItem(col)
                    item.setFlags(item.flags() & ~item.flags().ItemIsEditable)
                    self.groups.setItem(i, 0, item)
                    self.groups.setItem(i, 1, QTableWidgetItem(var))
                    self.groups.setItem(i, 2, QTableWidgetItem(cat))
        self.groups.setVisible(bool(L.grouping))
        self._filling = False
