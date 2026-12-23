"""Figure builder: add figures (other planes, individuals by category with ellipses, categories with trajectories or
bootstrap), edit the options of each figure and choose which ones show up.

Added figures go to `figures.extras`; hidden ones, to `figures.hidden`; the options of a figure of the default list,
to `figures.options[id]`. This way the default list keeps following the analysis (one focus figure per cluster, for
example)."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ..i18n import tr
from .common import with_help

KINDS = ("subclouds", "categories", "individuals")
ELLIPSES = ("concentration", "confidence", "both", "none")
OPTIONS_EDITABLE = ("title", "plane", "figsize", "ellipses", "trajectories", "bootstrap", "show_individuals",
                    "show_passive", "supplementary", "variable")


class OrderDialog(QDialog):
    """Order of the categories of a variable (drag or use the buttons), for the trajectory."""

    def __init__(self, variable: str, values: list[str], parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("ui.figs.order_title", var=variable))
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(tr("ui.figs.order_instruction")))
        self.entries = QListWidget()
        self.entries.setDragDropMode(QAbstractItemView.InternalMove)
        self.entries.addItems(list(values))
        lay.addWidget(self.entries)
        buttons = QHBoxLayout()
        for key, step in (("ui.figs.move_up", -1), ("ui.figs.move_down", 1)):
            bt = QPushButton(tr(key))
            bt.clicked.connect(lambda _=False, p=step: self.move(p))
            buttons.addWidget(bt)
        lay.addLayout(buttons)
        ok = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        ok.accepted.connect(self.accept)
        ok.rejected.connect(self.reject)
        lay.addWidget(ok)

    def move(self, step: int):
        i = self.entries.currentRow()
        j = i + step
        if i < 0 or not 0 <= j < self.entries.count():
            return
        item = self.entries.takeItem(i)
        self.entries.insertItem(j, item)
        self.entries.setCurrentRow(j)

    def order(self) -> list[str]:
        return [self.entries.item(i).text() for i in range(self.entries.count())]


class FigureDialog(QDialog):
    """New figure (or the options of an existing figure)."""

    def __init__(self, window, spec: dict | None = None, parent=None):
        super().__init__(parent or window)
        self.window = window
        self.spec = dict(spec or {})
        a = window.analysis
        self.setWindowTitle(tr("ui.figs.edit_title") if spec else tr("ui.figs.new_title"))
        lay = QVBoxLayout(self)
        form = QFormLayout()
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        self.kind = QComboBox()
        for t in KINDS:
            self.kind.addItem(tr(f"ui.figs.kind.{t}"), t)
        self.kind.setCurrentIndex(max(self.kind.findData(self.spec.get("kind", "subclouds")), 0))
        self.kind.setEnabled(not spec)
        n_dims = a.model.n_dims_ if a is not None and a.model is not None else 10
        plane = self.spec.get("plane") or (a.cfg["analysis"]["plane"] if a is not None else [0, 1])
        self.axis_x, self.axis_y = QSpinBox(), QSpinBox()
        for sp, v in ((self.axis_x, plane[0]), (self.axis_y, plane[1])):
            sp.setRange(1, max(2, n_dims))
            sp.setValue(int(v) + 1)
        plane_box = QWidget()
        hl = QHBoxLayout(plane_box)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.addWidget(self.axis_x)
        hl.addWidget(QLabel("×"))
        hl.addWidget(self.axis_y)
        self.variable = QComboBox()
        for col in (window.reading.variables.columns if window.reading is not None else []):
            self.variable.addItem(str(col), str(col))
        self.variable.setCurrentIndex(max(self.variable.findData(self.spec.get("variable")), 0))
        self.ellipses = QComboBox()
        for e in ELLIPSES:
            self.ellipses.addItem(tr(f"ui.figs.ellipses.{e}"), e)
        self.ellipses.setCurrentIndex(max(self.ellipses.findData(self.spec.get("ellipses", "concentration")), 0))
        self.trajectories = QListWidget()
        self.trajectories.setMaximumHeight(120)
        chosen = set(self.spec.get("trajectories") or [])
        actives = a.variables_by_role("active") if a is not None else []
        for var in actives:
            item = QListWidgetItem(str(var))
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Checked if var in chosen else Qt.Unchecked)
            self.trajectories.addItem(item)
        self.bt_order = QPushButton(tr("ui.figs.order"))
        self.bt_order.clicked.connect(self.sort)
        self.bootstrap = QCheckBox(tr("ui.figs.bootstrap"))
        self.bootstrap.setChecked(bool(self.spec.get("bootstrap")))
        self.individuals = QCheckBox(tr("ui.figs.show_individuals"))
        self.individuals.setChecked(bool(self.spec.get("show_individuals")))
        self.passive = QCheckBox(tr("ui.figs.show_passive"))
        self.passive.setChecked(bool(self.spec.get("show_passive")))
        self.supplementary = QCheckBox(tr("ui.figs.supplementary"))
        self.supplementary.setChecked(bool(self.spec.get("supplementary", True)))
        self.title = QLineEdit(self.spec.get("title") or "")
        self.width, self.height = QDoubleSpinBox(), QDoubleSpinBox()
        figsize = self.spec.get("figsize") or (0, 0)
        for sp, v in ((self.width, figsize[0]), (self.height, figsize[1])):
            sp.setRange(0, 80)
            sp.setDecimals(1)
            sp.setSuffix(" cm")
            sp.setSpecialValueText(tr("ui.default"))
            sp.setValue(round(float(v) * 2.54, 1))
        size_box = QWidget()
        ht = QHBoxLayout(size_box)
        ht.setContentsMargins(0, 0, 0, 0)
        ht.addWidget(self.width)
        ht.addWidget(QLabel("×"))
        ht.addWidget(self.height)
        form.addRow(tr("ui.figs.kind"), with_help(self.kind, "figure_builder"))
        form.addRow(tr("ui.figs.plane"), plane_box)
        self.variable_row = (tr("ui.figs.variable"), with_help(self.variable, "subclouds"))
        form.addRow(*self.variable_row)
        form.addRow(tr("ui.figs.ellipses"), with_help(self.ellipses, "ellipses"))
        form.addRow(tr("ui.figs.trajectories"), with_help(self.trajectories, "trajectories"))
        form.addRow("", self.bt_order)
        form.addRow("", with_help(self.bootstrap, "bootstrap_categories"))
        form.addRow("", self.individuals)
        form.addRow("", self.passive)
        form.addRow("", self.supplementary)
        form.addRow(tr("ui.figs.title"), self.title)
        form.addRow(tr("ui.figs.size"), size_box)
        self.form = form
        lay.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        self.kind.currentIndexChanged.connect(self._state)
        self._state()

    def _state(self):
        t = self.kind.currentData()
        for w, kinds in ((self.variable, ("subclouds",)), (self.ellipses, ("subclouds",)),
                         (self.trajectories, ("categories",)), (self.bt_order, ("categories",)),
                         (self.bootstrap, ("categories",)), (self.individuals, ("categories",)),
                         (self.passive, ("categories",)), (self.supplementary, ("categories",))):
            w.setEnabled(t in kinds)

    def sort(self):
        item = self.trajectories.currentItem() or next(
            (self.trajectories.item(i) for i in range(self.trajectories.count())
             if self.trajectories.item(i).checkState() == Qt.Checked), None)
        if item is None or self.window.analysis is None:
            return
        var = item.text()
        dialog = OrderDialog(var, self.window.analysis.category_order(var), self)
        if dialog.exec() == QDialog.Accepted:
            self.window.project.data["figures"].setdefault("orders", {})[var] = dialog.order()

    def result(self) -> dict:
        """The specification of the figure with what was chosen (only the options of its kind)."""
        t = self.kind.currentData()
        spec = {"kind": t, "plane": [self.axis_x.value() - 1, self.axis_y.value() - 1]}
        if self.title.text().strip():
            spec["title"] = self.title.text().strip()
        if self.width.value() > 0 and self.height.value() > 0:
            spec["figsize"] = [round(self.width.value() / 2.54, 3), round(self.height.value() / 2.54, 3)]
        if t == "subclouds":
            spec["variable"] = self.variable.currentData()
            spec["ellipses"] = self.ellipses.currentData()
        elif t == "categories":
            spec["trajectories"] = [self.trajectories.item(i).text() for i in range(self.trajectories.count())
                                    if self.trajectories.item(i).checkState() == Qt.Checked]
            spec["bootstrap"] = self.bootstrap.isChecked()
            spec["show_individuals"] = self.individuals.isChecked()
            spec["show_passive"] = self.passive.isChecked()
            spec["supplementary"] = self.supplementary.isChecked()
        elif t == "individuals":
            spec.setdefault("contours", True)
        return spec


def new_name(spec: dict, analysis) -> str:
    """Tab name of an added figure."""
    plane = spec.get("plane", [0, 1])
    suffix = f" ({plane[0] + 1}×{plane[1] + 1})"
    if spec["kind"] == "subclouds":
        var = spec.get("variable")
        name = ((analysis.cfg["variables"].get(var) or {}).get("name") if analysis is not None else None) or var
        return tr("ui.figs.name.subclouds", var=name) + suffix
    return tr(f"ui.figs.name.{spec['kind']}") + suffix


class FiguresDialog(QDialog):
    """List of the figures: tick the ones that show up; add, edit or remove."""

    def __init__(self, window, parent=None):
        super().__init__(parent or window)
        self.window = window
        self.setWindowTitle(tr("ui.figs.manage_title"))
        self.resize(520, 460)
        lay = QVBoxLayout(self)
        instruction = QLabel(tr("ui.figs.instruction"))
        instruction.setWordWrap(True)
        lay.addWidget(with_help(instruction, "figure_builder"))
        self.entries = QListWidget()
        lay.addWidget(self.entries, 1)
        buttons = QHBoxLayout()
        for key, function in (("ui.figs.new", self.new), ("ui.figs.edit", self.edit),
                              ("ui.figs.remove", self.remove)):
            bt = QPushButton(tr(key))
            bt.clicked.connect(lambda _=False, f=function: f())
            buttons.addWidget(bt)
        lay.addLayout(buttons)
        ok = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        ok.accepted.connect(self.accept)
        ok.rejected.connect(self.reject)
        lay.addWidget(ok)
        self.f = window.project.data["figures"]
        self.extras = [dict(e) for e in self.f.get("extras") or []]
        self.options = {k: dict(v) for k, v in (self.f.get("options") or {}).items()}
        self.fill(set(self.f.get("hidden") or []))

    def specs(self) -> list[dict]:
        a = self.window.analysis
        base = a._base_specs() if a is not None else []
        return base + self.extras

    def fill(self, hidden: set):
        self.entries.clear()
        for e in self.specs():
            spec = {**e, **self.options.get(e["id"], {})}
            item = QListWidgetItem(self.window.figure_title(spec))
            item.setData(Qt.UserRole, e["id"])
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Unchecked if e["id"] in hidden else Qt.Checked)
            self.entries.addItem(item)

    def _hidden(self) -> set:
        return {self.entries.item(i).data(Qt.UserRole) for i in range(self.entries.count())
                if self.entries.item(i).checkState() != Qt.Checked}

    def add(self, spec: dict) -> str:
        n = 1 + max([int(e["id"].rsplit("_", 1)[1]) for e in self.extras if e["id"].startswith("extra_")] or [0])
        spec = {**spec, "id": f"extra_{n}"}
        spec["name"] = new_name(spec, self.window.analysis)
        self.extras.append(spec)
        self.fill(self._hidden())
        return spec["id"]

    def new(self):
        dialog = FigureDialog(self.window, parent=self)
        if dialog.exec() == QDialog.Accepted:
            self.add(dialog.result())

    def edit(self, fid: str | None = None, new: dict | None = None):
        item = self.entries.currentItem()
        fid = fid or (item.data(Qt.UserRole) if item is not None else None)
        if fid is None:
            return
        extra = next((e for e in self.extras if e["id"] == fid), None)
        base = next(e for e in self.specs() if e["id"] == fid)
        if new is None:
            dialog = FigureDialog(self.window, {**base, **self.options.get(fid, {})}, parent=self)
            if dialog.exec() != QDialog.Accepted:
                return
            new = dialog.result()
        if extra is not None:
            extra.update(new)
            extra["name"] = new_name(extra, self.window.analysis)
        else:
            self.options[fid] = {**self.options.get(fid, {}),
                                **{k: v for k, v in new.items() if k in OPTIONS_EDITABLE}}
        self.fill(self._hidden())

    def remove(self, fid: str | None = None):
        item = self.entries.currentItem()
        fid = fid or (item.data(Qt.UserRole) if item is not None else None)
        if fid is None:
            return
        if any(e["id"] == fid for e in self.extras):
            self.extras = [e for e in self.extras if e["id"] != fid]
            self.options.pop(fid, None)
            self.fill(self._hidden() - {fid})
        else:
            for i in range(self.entries.count()):
                if self.entries.item(i).data(Qt.UserRole) == fid:
                    self.entries.item(i).setCheckState(Qt.Unchecked)

    def apply(self):
        """Writes the added figures, the hidden ones and the options to the project."""
        self.f["extras"] = self.extras
        self.f["hidden"] = sorted(self._hidden())
        self.f["options"] = {k: v for k, v in self.options.items() if v}
