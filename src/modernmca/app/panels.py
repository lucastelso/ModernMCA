"""Settings panels: Variables, Categories, Analysis, Clustering and Supplementary.

Each panel edits `window.project.data` and emits `changed` (the window recomputes after a ~300 ms delay).
"""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QIcon, QImage, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QSpinBox,
    QStyledItemDelegate,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..i18n import current_language, tr
from ..viz.categories import CRITERIA
from ..viz.markers import CATALOG, PRESETS, marker, styles_by_group
from ..viz.style import FONTS
from . import theme
from .common import HelpHeader, with_help

_ICONS: dict = {}
_PATHS: dict = {}


def _marker_path(shape: str):
    """The outline of a matplotlib marker as a QPainterPath (coordinates in marker units, y up)."""
    if shape not in _PATHS:
        from matplotlib.markers import MarkerStyle
        from matplotlib.path import Path as MplPath
        from PySide6.QtGui import QPainterPath

        style = MarkerStyle(shape)
        path = style.get_path().transformed(style.get_transform())
        qp = QPainterPath()
        for v, code in path.iter_segments(simplify=False):
            if code == MplPath.MOVETO:
                qp.moveTo(v[0], -v[1])
            elif code == MplPath.LINETO:
                qp.lineTo(v[0], -v[1])
            elif code == MplPath.CURVE3:
                qp.quadTo(v[0], -v[1], v[2], -v[3])
            elif code == MplPath.CURVE4:
                qp.cubicTo(v[0], -v[1], v[2], -v[3], v[4], -v[5])
            elif code == MplPath.CLOSEPOLY:
                qp.closeSubpath()
        _PATHS[shape] = qp
    return _PATHS[shape]


def marker_icon(code: str, color: str = "#333333") -> QIcon:
    """Icon of a marker of the catalog (the same shape as matplotlib's, drawn directly with QPainter). In the dark theme,
    the shape sits on a white square, the background of the figures, so that a dark colour stays visible."""
    dark = theme.dark()
    key = (code, color, dark)
    if key not in _ICONS:
        from PySide6.QtGui import QPainter, QPen

        shape, hollow = marker(code)
        side = 20
        image = QImage(side, side, QImage.Format_ARGB32_Premultiplied)
        image.fill(Qt.transparent)
        painter = QPainter(image)
        painter.setRenderHint(QPainter.Antialiasing)
        if dark:
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor("white"))
            painter.drawRoundedRect(0, 0, side, side, 3, 3)
        painter.translate(side / 2, side / 2)
        painter.scale(12, 12)
        pen = QPen(QColor(color))
        pen.setWidthF((1.8 if hollow else 1.0) / 12)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush if hollow else QColor(color))
        painter.drawPath(_marker_path(shape))
        painter.end()
        _ICONS[key] = QIcon(QPixmap.fromImage(image))
    return _ICONS[key]


class Panel(QWidget):
    changed = Signal()

    def __init__(self, window):
        super().__init__()
        self.window = window
        self._blocker = False

    @property
    def project(self):
        return self.window.project

    @property
    def cfg(self) -> dict:
        return self.window.project.data

    def _emit(self):
        if not self._blocker:
            self.changed.emit()

    def load(self):
        pass

    def result(self, analysis):
        pass


def _form(parent=None) -> QFormLayout:
    """Form that fits in a narrow panel: long labels go above the field."""
    form = QFormLayout(parent) if parent is not None else QFormLayout()
    form.setRowWrapPolicy(QFormLayout.WrapLongRows)
    form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
    return form


def _combo(items, current=None) -> QComboBox:
    c = QComboBox()
    c.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
    c.setMinimumContentsLength(8)
    for value, text in items:
        c.addItem(text, value)
    i = c.findData(current)
    c.setCurrentIndex(max(i, 0))
    return c


def _item_fixed(text: str) -> QTableWidgetItem:
    item = QTableWidgetItem(text)
    item.setFlags(item.flags() & ~Qt.ItemIsEditable)
    return item


# ------------------------------------------------------------------------------------------------ variables
class VariablesPanel(Panel):
    COLUMNS = [("ui.col.variable", "variable"), ("ui.col.missing_n", "missing"), ("ui.col.role", "role"),
               ("ui.col.name", "variable"), ("ui.col.group", "group"), ("ui.col.missing", "missing")]

    def __init__(self, window):
        super().__init__(window)
        lay = QVBoxLayout(self)
        self.table = QTableWidget(0, len(self.COLUMNS))
        self.table.setHorizontalHeader(HelpHeader(lambda s: self.COLUMNS[s][1]))
        self.table.setHorizontalHeaderLabels([tr(c) for c, _ in self.COLUMNS])
        self.table.itemChanged.connect(self._text_edited)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._menu)
        lay.addWidget(self.table)

    def _menu(self, position):
        row = self.table.rowAt(position.y())
        if row < 0:
            return
        var = self.table.item(row, 0).text()
        menu = QMenu(self)
        menu.addAction(tr("ui.var.recode", var=var), lambda: self.window.recode_variable(var))
        menu.exec(self.table.viewport().mapToGlobal(position))

    def load(self):
        self._blocker = True
        reading = self.window.reading
        V = self.window.variables() if reading is not None else None
        self.table.setRowCount(0)
        if V is not None:
            for var in V.columns:
                e = self.project.variable(var)
                i = self.table.rowCount()
                self.table.insertRow(i)
                self.table.setItem(i, 0, _item_fixed(str(var)))
                self.table.setItem(i, 1, _item_fixed(str(int(V[var].isna().sum()))))
                role = _combo([(p, tr(f"ui.role.{p}")) for p in ("active", "supplementary", "numeric", "ignored")],
                               e.get("role", "active"))
                role.currentIndexChanged.connect(lambda _, v=var, c=role: self._set(v, "role", c.currentData()))
                self.table.setCellWidget(i, 2, role)
                self.table.setItem(i, 3, QTableWidgetItem(e.get("name") or ""))
                self.table.setItem(i, 4, QTableWidgetItem(e.get("group") or ""))
                miss = _combo([(p, tr(f"ui.missing.{p}")) for p in ("raise", "passive", "category", "drop")],
                              e.get("missing", "raise"))
                miss.currentIndexChanged.connect(lambda _, v=var, c=miss: self._set(v, "missing", c.currentData()))
                self.table.setCellWidget(i, 5, miss)
        self.table.resizeColumnsToContents()
        self._blocker = False

    def _set(self, var, campo, value):
        self.cfg["variables"].setdefault(var, {})[campo] = value
        self._emit()

    def _text_edited(self, item):
        if self._blocker or item.column() not in (3, 4):
            return
        var = self.table.item(item.row(), 0).text()
        campo = "name" if item.column() == 3 else "group"
        self.cfg["variables"].setdefault(var, {})[campo] = item.text().strip() or None
        self._emit()


# ----------------------------------------------------------------------------------------------- categories
class CategoriesPanel(Panel):
    COLUMNS = [("ui.col.category", "category"), ("ui.col.label", "label"), ("ui.col.passive", "passive"),
               ("ui.col.shape", "category_style"), ("ui.col.color", "category_style"),
               ("ui.col.size", "category_style"), ("ui.col.label_mode", "label_mode"),
               ("ui.col.n", "n"), ("ui.col.pct", "pct_overall")]
    RARE = 5.0  # % below which a category is highlighted as rare

    def __init__(self, window):
        super().__init__(window)
        lay = QVBoxLayout(self)
        top = QHBoxLayout()
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText(tr("ui.cat.search"))
        self.search_box.setClearButtonEnabled(True)
        self.search_box.textChanged.connect(self.apply_filter)
        top.addWidget(self.search_box, 1)
        self.bt_rare = QPushButton(tr("ui.cat.rare_categories"))
        self.bt_rare.clicked.connect(lambda: self.window.rare_categories())
        top.addWidget(with_help(self.bt_rare, "rare_categories"))
        lay.addLayout(top)
        self.table = QTableWidget(0, len(self.COLUMNS))
        self.table.setHorizontalHeader(HelpHeader(lambda s: self.COLUMNS[s][1]))
        self.table.setHorizontalHeaderLabels([tr(c) for c, _ in self.COLUMNS])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._batch_menu)
        self.table.itemChanged.connect(self._item_edited)
        lay.addWidget(self.table)

    def apply_filter(self, term: str = None):
        term = (self.search_box.text() if term is None else term).strip().lower()
        for i in range(self.table.rowCount()):
            texts = [self.table.item(i, c).text() for c in (0, 1) if self.table.item(i, c) is not None]
            self.table.setRowHidden(i, bool(term) and not any(term in t.lower() for t in texts))

    def frequencies(self) -> dict[str, int]:
        """Count of each category in the data (missing values count as '<variable>_ND')."""
        V = self.window.variables()
        output = {}
        for var in V.columns:
            count = V[var].dropna().astype(str).value_counts()
            for value, n in count.items():
                output[f"{var}_{value}"] = int(n)
            output[f"{var}_ND"] = output.get(f"{var}_ND", 0) + int(V[var].isna().sum())
        return output

    def selected(self) -> list[str]:
        rows = sorted({i.row() for i in self.table.selectedIndexes()})
        return [self.table.item(i, 0).text() for i in rows if not self.table.isRowHidden(i)]

    def _batch_menu(self, position):
        """Right click: applies shape, colour, label mode, passive or the default to every selected row."""
        row = self.table.rowAt(position.y())
        if row >= 0 and not self.table.item(row, 0).isSelected():
            self.table.selectRow(row)
        cats = self.selected()
        if not cats:
            return
        menu = self.build_batch_menu(cats)
        menu.exec(self.table.viewport().mapToGlobal(position))

    def build_batch_menu(self, cats: list[str]) -> QMenu:
        menu = QMenu(self)
        shapes = menu.addMenu(tr("ui.cat.batch_shape"))
        for code in CATALOG:
            shapes.addAction(marker_icon(code, "#333333"), code,
                             lambda c=code: self.apply_batch(cats, marker=c))
        menu.addAction(tr("ui.cat.batch_color"), lambda: self._batch_color(cats))
        modes = menu.addMenu(tr("ui.cat.batch_mode"))
        for m in ("auto", "show", "hide"):
            modes.addAction(tr(f"ui.mode.{m}"), lambda m=m: self.apply_batch(cats, label_mode=m))
        menu.addSeparator()
        menu.addAction(tr("ui.cat.batch_passive"), lambda: self.apply_batch(cats, passive=True))
        menu.addAction(tr("ui.cat.batch_active"), lambda: self.apply_batch(cats, passive=False))
        menu.addSeparator()
        menu.addAction(tr("ui.cat.batch_default"), lambda: self.apply_batch(cats, marker=None, color=None,
                                                                            size=None))
        var_of = {c: v for c, v, _ in self.categories()}
        variables = {var_of.get(c) for c in cats} - {None}
        menu.addSeparator()
        merge = menu.addAction(tr("ui.cat.merge"), lambda: self.window.merge_categories(cats))
        merge.setEnabled(len(cats) > 1 and len(variables) == 1)
        for var in sorted(variables, key=str):
            menu.addAction(tr("ui.cat.recode", var=var), lambda v=var: self.window.recode_variable(v))
        return menu

    def _batch_color(self, cats):
        color = QColorDialog.getColor(QColor("#333333"), self)
        if color.isValid():
            self.apply_batch(cats, color=color.name())

    def apply_batch(self, cats: list[str], **fields):
        actives = {c for c, _, active in self.categories() if active}
        for cat in cats:
            if cat not in actives and set(fields) & {"marker", "color", "size", "label_mode", "passive"}:
                continue
            entry = self.cfg["categories"].setdefault(cat, {})
            for campo, value in fields.items():
                if value is None:
                    entry.pop(campo, None)
                else:
                    entry[campo] = value
        self.load()
        self._emit()

    def categories(self) -> list[tuple[str, str, bool]]:
        """(category, variable, active?) of the active and supplementary variables."""
        reading = self.window.reading
        if reading is None:
            return []
        V = self.window.variables()
        output = []
        for var in V.columns:
            role = self.project.role(var)
            if role not in ("active", "supplementary"):
                continue
            values = sorted(map(str, V[var].dropna().unique()))
            pol = self.project.variable(var).get("missing", "raise")
            if role == "active" and V[var].isna().any() and pol in ("passive", "category") and "ND" not in values:
                values.append("ND")
            output += [(f"{var}_{v}", var, role == "active") for v in values]
        return output

    def _default_styles(self):
        groups = self.project.groups()
        V = self.window.variables()
        actives = [v for v in V.columns if self.project.role(v) == "active"]
        order = list(dict.fromkeys(groups.get(v, v) for v in actives))
        return styles_by_group(order, self.cfg["figures"].get("preset", "dissertation")), groups

    def load(self):
        self._blocker = True
        self.table.setRowCount(0)
        cats = self.categories()
        if cats:
            styles, groups = self._default_styles()
            freq = self.frequencies()
            total = len(self.window.reading.variables)
        for cat, var, active in cats:
            e = self.project.category(cat)
            default = styles.get(groups.get(var, var), {}) if active else {}
            i = self.table.rowCount()
            self.table.insertRow(i)
            self.table.setItem(i, 0, _item_fixed(cat))
            n = freq.get(cat, 0)
            pct = 100 * n / total if total else 0.0
            item_n = _item_fixed(str(n))
            item_pct = _item_fixed(f"{pct:.1f}".replace(".", ",") if current_language() == "pt_BR" else f"{pct:.1f}")
            for item in (item_n, item_pct):
                item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            if pct < self.RARE:
                font = item_pct.font()
                font.setBold(True)
                item_pct.setFont(font)
                item_pct.setForeground(theme.color("red"))
                item_pct.setToolTip(tr("ui.cat.rare", pct=f"{self.RARE:g}"))
            self.table.setItem(i, 7, item_n)
            self.table.setItem(i, 8, item_pct)
            self.table.setItem(i, 1, QTableWidgetItem(e.get("label") or ""))
            passive = QTableWidgetItem()
            passive.setFlags((passive.flags() | Qt.ItemIsUserCheckable) & ~Qt.ItemIsEditable)
            passive.setCheckState(Qt.Checked if e.get("passive") else Qt.Unchecked)
            if not active:
                passive.setFlags(Qt.NoItemFlags)
            self.table.setItem(i, 2, passive)
            if not active:
                continue
            color = e.get("color") or default.get("color", "#333333")
            shape = QComboBox()
            shape.addItem(marker_icon(default.get("marker", "o"), color), tr("ui.default"), None)
            for code in CATALOG:
                shape.addItem(marker_icon(code, color), code, code)
            shape.setCurrentIndex(max(shape.findData(e.get("marker")), 0))
            shape.currentIndexChanged.connect(lambda _, c=cat, w=shape: self._set(c, "marker", w.currentData()))
            self.table.setCellWidget(i, 3, shape)
            button = QPushButton(color)
            button.setStyleSheet(f"background:{color}; color:{'white' if QColor(color).lightness() < 128 else 'black'}")
            button.clicked.connect(lambda _, c=cat, b=button: self._choose_color(c, b))
            button.setContextMenuPolicy(Qt.CustomContextMenu)
            button.customContextMenuRequested.connect(lambda _, c=cat: self._default_color(c))
            self.table.setCellWidget(i, 4, button)
            size = QSpinBox()
            size.setRange(0, 1000)
            size.setSpecialValueText(tr("ui.default"))
            size.setValue(int(e.get("size") or 0))
            size.valueChanged.connect(lambda v, c=cat: self._set(c, "size", v or None))
            self.table.setCellWidget(i, 5, size)
            mode = _combo([(m, tr(f"ui.mode.{m}")) for m in ("auto", "show", "hide")], e.get("label_mode", "auto"))
            mode.currentIndexChanged.connect(lambda _, c=cat, w=mode: self._set(c, "label_mode", w.currentData()))
            self.table.setCellWidget(i, 6, mode)
        self.table.resizeColumnsToContents()
        self.apply_filter()
        self._blocker = False

    def _set(self, cat, campo, value):
        self.cfg["categories"].setdefault(cat, {})[campo] = value
        self._emit()

    def _choose_color(self, cat, button):
        color = QColorDialog.getColor(QColor(button.text()), self)
        if color.isValid():
            self._set(cat, "color", color.name())
            button.setText(color.name())
            button.setStyleSheet(f"background:{color.name()}; color:{'white' if color.lightness() < 128 else 'black'}")

    def _default_color(self, cat):
        menu = QMenu(self)
        action = menu.addAction(tr("ui.restore_default"))
        if menu.exec(self.cursor().pos()) is action:
            self._set(cat, "color", None)
            self.load()

    def _item_edited(self, item):
        if self._blocker:
            return
        cat = self.table.item(item.row(), 0).text()
        if item.column() == 1:
            self._set(cat, "label", item.text().strip() or None)
        elif item.column() == 2:
            self._set(cat, "passive", item.checkState() == Qt.Checked)

    def row(self, category: str) -> int:
        for i in range(self.table.rowCount()):
            if self.table.item(i, 0).text() == category:
                return i
        return -1


# ------------------------------------------------------------------------------------------------- analysis
class AnalysisPanel(Panel):
    def __init__(self, window):
        super().__init__(window)
        form = _form(self)
        self.correction = _combo([(c, tr(f"ui.correction.{c}")) for c in ("none", "benzecri", "greenacre")])
        self.n_axes = QSpinBox()
        self.n_axes.setRange(1, 50)
        self.axis_x, self.axis_y = QSpinBox(), QSpinBox()
        for s in (self.axis_x, self.axis_y):
            s.setRange(1, 50)
        plane = QWidget()
        hl = QHBoxLayout(plane)
        hl.setContentsMargins(0, 0, 0, 0)
        self.inv_x, self.inv_y = QCheckBox(tr("ui.analysis.flip")), QCheckBox(tr("ui.analysis.flip"))
        hl.addWidget(self.axis_x)
        hl.addWidget(self.inv_x)
        hl.addWidget(QLabel("×"))
        hl.addWidget(self.axis_y)
        hl.addWidget(self.inv_y)
        self.ori_cat = [_combo([]), _combo([])]
        self.ori_sign = [_combo([(1, "+"), (-1, "−")]), _combo([(1, "+"), (-1, "−")])]
        oris = []
        for k in range(2):
            w = QWidget()
            hl2 = QHBoxLayout(w)
            hl2.setContentsMargins(0, 0, 0, 0)
            hl2.addWidget(self.ori_cat[k], 1)
            hl2.addWidget(self.ori_sign[k])
            oris.append(w)
        self.criterion = _combo([(c, tr(f"ui.criterion.{c}")) for c in CRITERIA])
        self.criterion_value = QDoubleSpinBox()
        self.criterion_value.setRange(0, 1000)
        self.criterion_value.setDecimals(2)
        self.criterion_value.setSpecialValueText(tr("ui.default"))
        self.below = _combo([(c, tr(f"ui.below.{c}")) for c in ("fade", "hide")])
        self.preset = _combo([(p, tr(f"ui.preset.{p}")) for p in PRESETS])
        self.font = _combo([(f, f) for f in FONTS])
        self.font_size = QSpinBox()
        self.font_size.setRange(6, 30)
        self.language = _combo([(None, tr("ui.language.interface")), ("pt_BR", "Português"), ("en", "English")])
        self.adjust = QCheckBox()
        form.addRow(tr("ui.analysis.correction"), with_help(self.correction, "correction"))
        form.addRow(tr("ui.analysis.n_axes"), with_help(self.n_axes, "n_axes"))
        form.addRow(tr("ui.analysis.plane"), with_help(plane, "plane"))
        form.addRow(tr("ui.analysis.orientation_x"), with_help(oris[0], "orientation"))
        form.addRow(tr("ui.analysis.orientation_y"), with_help(oris[1], "orientation"))
        form.addRow(tr("ui.analysis.criterion"), with_help(self.criterion, "label_criterion"))
        form.addRow(tr("ui.analysis.criterion_value"), self.criterion_value)
        form.addRow(tr("ui.analysis.below"), with_help(self.below, "below_criterion"))
        form.addRow(tr("ui.analysis.preset"), with_help(self.preset, "preset"))
        form.addRow(tr("ui.analysis.font"), with_help(self.font, "font"))
        form.addRow(tr("ui.analysis.font_size"), self.font_size)
        form.addRow(tr("ui.analysis.language"), with_help(self.language, "figure_language"))
        form.addRow(tr("ui.analysis.adjust"), with_help(self.adjust, "adjust_labels"))
        for c in (self.correction, self.criterion, self.below, self.preset, self.font, self.language, *self.ori_cat,
                  *self.ori_sign):
            c.currentIndexChanged.connect(self._read)
        for s in (self.n_axes, self.axis_x, self.axis_y, self.font_size):
            s.valueChanged.connect(self._read)
        self.criterion_value.valueChanged.connect(self._read)
        for ch in (self.inv_x, self.inv_y, self.adjust):
            ch.toggled.connect(self._read)

    def load(self):
        self._blocker = True
        a, f = self.cfg["analysis"], self.cfg["figures"]
        self.correction.setCurrentIndex(max(self.correction.findData(a["correction"]), 0))
        self.n_axes.setValue(int(a["n_axes"]))
        self.axis_x.setValue(int(a["plane"][0]) + 1)
        self.axis_y.setValue(int(a["plane"][1]) + 1)
        self.inv_x.setChecked(a["plane"][0] in a.get("flip", []))
        self.inv_y.setChecked(a["plane"][1] in a.get("flip", []))
        cats = [c for c, _, active in self.window.categories_panel.categories() if active]
        for k, axis in enumerate(a["plane"]):
            combo = self.ori_cat[k]
            combo.clear()
            combo.addItem("—", None)
            for c in cats:
                combo.addItem(c, c)
            ori = (a.get("orientation") or {}).get(str(axis))
            combo.setCurrentIndex(max(combo.findData(ori[0]) if ori else 0, 0))
            self.ori_sign[k].setCurrentIndex(max(self.ori_sign[k].findData(int(ori[1])) if ori else 0, 0))
        self.criterion.setCurrentIndex(max(self.criterion.findData(a["label_criterion"]), 0))
        self.criterion_value.setValue(float(a.get("criterion_value") or 0))
        self.below.setCurrentIndex(max(self.below.findData(a.get("below_criterion", "fade")), 0))
        self.preset.setCurrentIndex(max(self.preset.findData(f.get("preset", "dissertation")), 0))
        self.font.setCurrentIndex(max(self.font.findData(f.get("font", "DejaVu Serif")), 0))
        self.font_size.setValue(int(f.get("font_size", 12)))
        self.language.setCurrentIndex(max(self.language.findData(f.get("language")), 0))
        self.adjust.setChecked(bool(f.get("adjust_labels", True)))
        self._blocker = False

    def _read(self, *_):
        if self._blocker:
            return
        a, f = self.cfg["analysis"], self.cfg["figures"]
        a["correction"] = self.correction.currentData()
        a["n_axes"] = self.n_axes.value()
        a["plane"] = [self.axis_x.value() - 1, self.axis_y.value() - 1]
        a["flip"] = [e for e, ch in zip(a["plane"], (self.inv_x, self.inv_y)) if ch.isChecked()]
        a["orientation"] = {str(e): [self.ori_cat[k].currentData(), self.ori_sign[k].currentData()]
                           for k, e in enumerate(a["plane"]) if self.ori_cat[k].currentData()}
        a["label_criterion"] = self.criterion.currentData()
        a["criterion_value"] = self.criterion_value.value() or None
        a["below_criterion"] = self.below.currentData()
        f["preset"] = self.preset.currentData()
        f["font"] = self.font.currentData()
        f["font_size"] = self.font_size.value()
        f["language"] = self.language.currentData()
        f["adjust_labels"] = self.adjust.isChecked()
        self._emit()

    def result(self, analysis):
        self.axis_x.setMaximum(analysis.model.n_dims_)
        self.axis_y.setMaximum(analysis.model.n_dims_)


# -------------------------------------------------------------------------------------------- clustering
LABEL_MODES = ("auto", "all", "none", "focus", "typical", "borderline", "contribution", "chosen")
MODES_WITH_N = ("typical", "borderline", "contribution")


class ClusteringPanel(Panel):
    def __init__(self, window):
        super().__init__(window)
        lay = QVBoxLayout(self)
        form = _form()
        self.active = QCheckBox()
        self.method = _combo([(m, tr(f"ui.hac_method.{m}")) for m in ("auto", "ward", "mixed")])
        self.n_axes = QSpinBox()
        self.n_axes.setRange(0, 50)
        self.n_axes.setSpecialValueText(tr("ui.clustering.auto_axes"))
        self.consolidate = QCheckBox()
        self.k = QSpinBox()
        self.k.setRange(0, 30)
        self.k.setSpecialValueText(tr("ui.clustering.auto_k"))
        self.suggested = QLabel()
        self.suggested.setWordWrap(True)
        self.contours = QCheckBox()
        form.addRow(tr("ui.clustering.active"), with_help(self.active, "hac"))
        form.addRow(tr("ui.clustering.method"), with_help(self.method, "hac_method"))
        form.addRow(tr("ui.clustering.n_axes"), with_help(self.n_axes, "hac_n_axes"))
        form.addRow(tr("ui.clustering.consolidate"), with_help(self.consolidate, "consolidate"))
        form.addRow(tr("ui.clustering.k"), with_help(self.k, "k"))
        form.addRow("", self.suggested)
        lay.addLayout(form)

        # individual labels and the other options of the figures of individuals
        self.individuals_group = QGroupBox(tr("ui.clustering.individuals_group"))
        fi = _form(self.individuals_group)
        self.labels_mode = _combo([(m, tr(f"ui.labels_ind.{m}")) for m in LABEL_MODES])
        self.n_labels = QSpinBox()
        self.n_labels.setRange(1, 1000)
        self.measure = _combo([(m, tr(f"ui.measure.{m}")) for m in ("contribution", "cos2")])
        self.label_column = _combo([])
        self.label_size = QSpinBox()
        self.label_size.setRange(5, 30)
        self.other_clusters = QCheckBox(tr("ui.clustering.other_clusters"))
        self.leaves = _combo([(60, tr("ui.leaves.60")), (0, tr("ui.leaves.0"))])
        self.bt_choose = QPushButton(tr("ui.clustering.choose"))
        self.bt_choose.clicked.connect(self.choose_individuals)
        self.chosen = QLabel()
        box = QWidget()
        hl = QHBoxLayout(box)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.addWidget(self.bt_choose)
        hl.addWidget(self.chosen, 1)
        fi.addRow(tr("ui.clustering.labels"), with_help(self.labels_mode, "individual_labels"))
        fi.addRow(tr("ui.clustering.n_labels"), with_help(self.n_labels, "n_labels"))
        fi.addRow(tr("ui.clustering.measure"), with_help(self.measure, "label_measure"))
        fi.addRow("", with_help(box, "choose_individuals"))
        fi.addRow(tr("ui.clustering.label_column"), with_help(self.label_column, "label_column"))
        fi.addRow(tr("ui.clustering.label_size"), with_help(self.label_size, "label_size"))
        fi.addRow(with_help(self.other_clusters, "other_clusters"))
        fi.addRow(tr("ui.clustering.leaves"), with_help(self.leaves, "dendrogram_leaves"))
        fi.addRow(tr("ui.clustering.contours"), with_help(self.contours, "contours"))
        lay.addWidget(self.individuals_group)

        lay.addWidget(QLabel(tr("ui.clustering.clusters")))
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeader(HelpHeader(lambda s: ["cluster", "cluster_names", "cluster_names", "n"][s]))
        self.table.setHorizontalHeaderLabels([tr("ui.clustering.raw"), tr("ui.clustering.number"), tr("ui.col.name"),
                                               tr("ui.col.n")])
        self.table.itemChanged.connect(self._name_edited)
        lay.addWidget(self.table)
        for ch in (self.active, self.consolidate, self.contours):
            ch.toggled.connect(self._read)
        for sp in (self.n_axes, self.k):
            sp.valueChanged.connect(self._read)
        self.method.currentIndexChanged.connect(self._read)
        for c in (self.labels_mode, self.measure, self.label_column, self.leaves):
            c.currentIndexChanged.connect(self._read_individuals)
        for sp in (self.n_labels, self.label_size):
            sp.valueChanged.connect(self._read_individuals)
        self.other_clusters.toggled.connect(self._read_individuals)

    def load(self):
        self._blocker = True
        c = self.cfg["clustering"]
        self.active.setChecked(bool(c.get("active", True)))
        self.method.setCurrentIndex(max(self.method.findData(c.get("method", "auto")), 0))
        self.n_axes.setValue(int(c.get("n_axes") or 0))
        self.consolidate.setChecked(bool(c.get("consolidate", True)))
        self.k.setValue(int(c.get("k") or 0))
        self.contours.setChecked(bool(c.get("contours", True)))
        ind = self.cfg["figures"]["individuals"]
        self.labels_mode.setCurrentIndex(max(self.labels_mode.findData(ind.get("labels", "auto")), 0))
        self.n_labels.setValue(int(ind.get("n") or 5))
        self.measure.setCurrentIndex(max(self.measure.findData(ind.get("measure", "contribution")), 0))
        self.label_column.clear()
        self.label_column.addItem(tr("ui.clustering.identifier"), None)
        reading = self.window.reading
        for col in (reading.variables.columns if reading is not None else []):
            self.label_column.addItem(str(col), str(col))
        self.label_column.setCurrentIndex(max(self.label_column.findData(ind.get("column")), 0))
        self.label_size.setValue(int(ind.get("size") or 10))
        self.other_clusters.setChecked(bool(ind.get("other_clusters", True)))
        self.leaves.setCurrentIndex(max(self.leaves.findData(int(ind.get("leaves") or 0) and 60), 0))
        self._individuals_state()
        self._blocker = False

    def _individuals_state(self):
        mode = self.labels_mode.currentData()
        self.n_labels.setEnabled(mode in MODES_WITH_N)
        self.measure.setEnabled(mode == "contribution")
        n = len(self.cfg["figures"]["individuals"].get("force") or {})
        self.chosen.setText(tr("ui.clustering.chosen", n=n) if n else "")

    def _read(self, *_):
        if self._blocker:
            return
        c = self.cfg["clustering"]
        c["active"] = self.active.isChecked()
        c["method"] = self.method.currentData()
        c["n_axes"] = self.n_axes.value() or None
        c["consolidate"] = self.consolidate.isChecked()
        c["k"] = self.k.value() or None
        c["contours"] = self.contours.isChecked()
        self._emit()

    def _read_individuals(self, *_):
        if self._blocker:
            return
        ind = self.cfg["figures"]["individuals"]
        ind["labels"] = self.labels_mode.currentData()
        ind["n"] = self.n_labels.value()
        ind["measure"] = self.measure.currentData()
        ind["column"] = self.label_column.currentData()
        ind["size"] = self.label_size.value()
        ind["other_clusters"] = self.other_clusters.isChecked()
        ind["leaves"] = self.leaves.currentData()
        self._individuals_state()
        self._emit()

    def choose_individuals(self):
        analysis = self.window.analysis
        if analysis is None:
            return
        dialog = IndividualsDialog(analysis, self.cfg["figures"]["individuals"].get("force") or {}, self)
        if dialog.exec() == QDialog.Accepted:
            self.set_forced(dialog.forced())

    def set_forced(self, force: dict):
        self.cfg["figures"]["individuals"]["force"] = dict(force)
        self._individuals_state()
        self._emit()

    def result(self, analysis):
        self._blocker = True
        self.table.setRowCount(0)
        if analysis.hac is None:
            self.suggested.setText("")
            self._blocker = False
            return
        self.suggested.setText(tr("ui.clustering.suggested", k=analysis.hac.k_suggested, n=analysis.hac.n_axes,
                                 pct=f"{analysis.hac.pct_between_inertia:.1f}"))
        raw_clusters = analysis.raw_clusters
        for raw in sorted(raw_clusters.unique()):
            shown = int(analysis.clusters[raw_clusters == raw].iloc[0])
            i = self.table.rowCount()
            self.table.insertRow(i)
            self.table.setItem(i, 0, _item_fixed(str(raw)))
            number = QSpinBox()
            number.setRange(1, 99)
            number.setValue(shown)
            number.valueChanged.connect(lambda v, b=raw, w=number: self._renumber(b, v))
            self.table.setCellWidget(i, 1, number)
            self.table.setItem(i, 2, QTableWidgetItem(analysis.cluster_name(shown) if
                                                       analysis.cluster_name(shown) != str(shown) else ""))
            self.table.setItem(i, 3, _item_fixed(str(int((raw_clusters == raw).sum()))))
        self._blocker = False

    def _renumber(self, raw, new):
        c = self.cfg["clustering"]
        renum_map = c.setdefault("renumber", {})
        old = int(renum_map.get(str(raw), raw))
        names = c.setdefault("names", {})
        if str(old) in names:
            names[str(new)] = names.pop(str(old))
        renum_map[str(raw)] = int(new)
        if len(set(renum_map.values())) == len(renum_map):
            self._emit()

    def _name_edited(self, item):
        if self._blocker or item.column() != 2:
            return
        number = self.table.cellWidget(item.row(), 1).value()
        self.cfg["clustering"].setdefault("names", {})[str(number)] = item.text().strip() or None
        self._emit()


class _ModeDelegate(QStyledItemDelegate):
    """Editor (list) of the forced label of an individual: automatic, always show or always hide."""

    def createEditor(self, parent, option, index):
        combo = QComboBox(parent)
        for m in ("auto", "show", "hide"):
            combo.addItem(tr(f"ui.mode.{m}"), m)
        return combo

    def setEditorData(self, editor, index):
        editor.setCurrentIndex(max(editor.findData(index.data(Qt.UserRole) or "auto"), 0))

    def setModelData(self, editor, model, index):
        mode = editor.currentData()
        model.setData(index, mode, Qt.UserRole)
        model.setData(index, tr(f"ui.mode.{mode}"), Qt.DisplayRole)


class IndividualsDialog(QDialog):
    """List of the individuals, with search, to force the label of each one (show/hide) in every figure."""

    def __init__(self, analysis, force: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("ui.choose.title"))
        self.resize(640, 560)
        lay = QVBoxLayout(self)
        instruction = QLabel(tr("ui.choose.instruction"))
        instruction.setWordWrap(True)
        lay.addWidget(instruction)
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText(tr("ui.choose.search"))
        self.search_box.textChanged.connect(self.apply_filter)
        lay.addWidget(self.search_box)
        texts = analysis.individual_texts()
        clusters = analysis.clusters.map(analysis.cluster_name) if analysis.clusters is not None else None
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels([tr("ui.choose.individual"), tr("ui.choose.text"),
                                               tr("ui.choose.cluster"), tr("ui.choose.label")])
        self.table.setItemDelegateForColumn(3, _ModeDelegate(self.table))
        self.table.setEditTriggers(QAbstractItemView.AllEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        index = list(analysis.model.row_index_)
        self.table.setRowCount(len(index))
        for i, ind in enumerate(index):
            self.table.setItem(i, 0, _item_fixed(str(ind)))
            self.table.setItem(i, 1, _item_fixed(texts.get(ind, str(ind))))
            self.table.setItem(i, 2, _item_fixed(str(clusters.get(ind, "")) if clusters is not None else ""))
            mode = force.get(str(ind), "auto")
            item = QTableWidgetItem(tr(f"ui.mode.{mode}"))
            item.setData(Qt.UserRole, mode)
            self.table.setItem(i, 3, item)
        self.table.resizeColumnsToContents()
        lay.addWidget(self.table, 1)
        batch_buttons = QHBoxLayout()
        for mode in ("show", "hide", "auto"):
            bt = QPushButton(tr(f"ui.mode.{mode}"))
            bt.clicked.connect(lambda _=False, m=mode: self.set_selected(m))
            batch_buttons.addWidget(bt)
        all_button = QPushButton(tr("ui.choose.all_auto"))
        all_button.clicked.connect(self.all_automatic)
        batch_buttons.addStretch(1)
        batch_buttons.addWidget(all_button)
        lay.addLayout(batch_buttons)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)

    def _set(self, row: int, mode: str):
        item = self.table.item(row, 3)
        item.setData(Qt.UserRole, mode)
        item.setText(tr(f"ui.mode.{mode}"))

    def set_selected(self, mode: str):
        for row in {i.row() for i in self.table.selectedIndexes()}:
            self._set(row, mode)

    def all_automatic(self):
        for row in range(self.table.rowCount()):
            self._set(row, "auto")

    def apply_filter(self, term: str):
        term = term.strip().lower()
        for row in range(self.table.rowCount()):
            text = (self.table.item(row, 0).text() + " " + self.table.item(row, 1).text()).lower()
            self.table.setRowHidden(row, bool(term) and term not in text)

    def forced(self) -> dict:
        output = {}
        for row in range(self.table.rowCount()):
            mode = self.table.item(row, 3).data(Qt.UserRole)
            if mode in ("show", "hide"):
                output[self.table.item(row, 0).text()] = mode
        return output


# --------------------------------------------------------------------------------------------- supplementary
class SupplementaryPanel(Panel):
    def __init__(self, window):
        super().__init__(window)
        lay = QVBoxLayout(self)
        self.info = QLabel()
        self.info.setWordWrap(True)
        lay.addWidget(with_help(self.info, "supplementary"))
        form = _form()
        self.weighted_file = QLabel()
        bt = QPushButton(tr("ui.choose"))
        bt.clicked.connect(self.choose_weighted)
        rm = QPushButton(tr("ui.remove"))
        rm.clicked.connect(lambda: self._set_weighted(None))
        w = QWidget()
        hl = QHBoxLayout(w)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.addWidget(self.weighted_file, 1)
        hl.addWidget(bt)
        hl.addWidget(rm)
        form.addRow(tr("ui.sup.weighted"), with_help(w, "weighted"))
        self.prefix = QLineEdit()
        self.legend = QLineEdit()
        self.n_perm = QSpinBox()
        self.n_perm.setRange(0, 1_000_000)
        self.n_perm.setSingleStep(1000)
        self.seed = QSpinBox()
        self.seed.setRange(0, 2_147_483_647)
        form.addRow(tr("ui.sup.prefix"), self.prefix)
        form.addRow(tr("ui.sup.legend"), self.legend)
        form.addRow(tr("ui.sup.n_perm"), with_help(self.n_perm, "n_perm"))
        form.addRow(tr("ui.sup.seed"), with_help(self.seed, "seed"))
        self.individuals_file = QLabel()
        bt2 = QPushButton(tr("ui.choose"))
        bt2.clicked.connect(self.choose_individuals)
        rm2 = QPushButton(tr("ui.remove"))
        rm2.clicked.connect(lambda: self._set_section("individuals", None))
        w2 = QWidget()
        hl2 = QHBoxLayout(w2)
        hl2.setContentsMargins(0, 0, 0, 0)
        hl2.addWidget(self.individuals_file, 1)
        hl2.addWidget(bt2)
        hl2.addWidget(rm2)
        form.addRow(tr("ui.sup.individuals"), with_help(w2, "individuals_sup"))
        lay.addLayout(form)
        lay.addWidget(QLabel(tr("ui.sup.labels")))
        self.labels = QTableWidget(0, 2)
        self.labels.setHorizontalHeaderLabels([tr("ui.import.column"), tr("ui.col.label")])
        self.labels.itemChanged.connect(self._label_edited)
        lay.addWidget(self.labels)
        for e in (self.prefix, self.legend):
            e.editingFinished.connect(self._read)
        for s in (self.n_perm, self.seed):
            s.valueChanged.connect(self._read)

    def load(self):
        self._blocker = True
        s = self.cfg["supplementary"]
        sup = [v for v in (self.window.reading.variables.columns if self.window.reading is not None else [])
               if self.project.role(v) == "supplementary"]
        self.info.setText(tr("ui.sup.variables", entries=", ".join(map(str, sup)) or "—"))
        weighted = s.get("weighted") or {}
        self.weighted_file.setText(str(weighted.get("path") or "—"))
        self.prefix.setText(weighted.get("label_prefix") or "")
        self.legend.setText(weighted.get("legend") or "")
        self.n_perm.setValue(int(s.get("n_perm", 10_000)))
        self.seed.setValue(int(s.get("seed", 42)))
        ind = s.get("individuals") or {}
        self.individuals_file.setText(str(ind.get("path") or "—"))
        self.labels.setRowCount(0)
        if weighted.get("path"):
            from ..analysis import read_weights

            try:
                columns = list(read_weights(self.project.data_path(weighted)).columns)
            except Exception:  # noqa: BLE001 - missing file: the window shows the warning
                columns = []
            for col in columns:
                i = self.labels.rowCount()
                self.labels.insertRow(i)
                self.labels.setItem(i, 0, _item_fixed(str(col)))
                self.labels.setItem(i, 1, QTableWidgetItem((weighted.get("labels") or {}).get(str(col), "")))
        self._blocker = False

    def choose_weighted(self):
        path, _ = QFileDialog.getOpenFileName(self, tr("ui.sup.weighted"), "", tr("ui.filter_data"))
        if path:
            self._set_weighted(path)

    def _set_weighted(self, path):
        s = self.cfg["supplementary"]
        if path is None:
            s["weighted"] = None
        else:
            current = s.get("weighted") or {"labels": {}, "label_prefix": "", "legend": None}
            s["weighted"] = current
            self.project.set_data(path, current)
        self.load()
        self._emit()

    def choose_individuals(self):
        path, _ = QFileDialog.getOpenFileName(self, tr("ui.sup.individuals"), "", tr("ui.filter_data"))
        if path:
            self._set_section("individuals", path)

    def _set_section(self, section, path):
        s = self.cfg["supplementary"]
        if path is None:
            s[section] = None
        else:
            s[section] = {}
            self.project.set_data(path, s[section])
        self.load()
        self._emit()

    def _read(self, *_):
        if self._blocker:
            return
        s = self.cfg["supplementary"]
        if s.get("weighted"):
            s["weighted"]["label_prefix"] = self.prefix.text()
            s["weighted"]["legend"] = self.legend.text().strip() or None
        s["n_perm"] = self.n_perm.value()
        s["seed"] = self.seed.value()
        self._emit()

    def _label_edited(self, item):
        if self._blocker or item.column() != 1 or not self.cfg["supplementary"].get("weighted"):
            return
        col = self.labels.item(item.row(), 0).text()
        lbls = self.cfg["supplementary"]["weighted"].setdefault("labels", {})
        if item.text().strip():
            lbls[col] = item.text().strip()
        else:
            lbls.pop(col, None)
        self._emit()


__all__ = ["VariablesPanel", "CategoriesPanel", "AnalysisPanel", "ClusteringPanel", "SupplementaryPanel",
           "IndividualsDialog", "LABEL_MODES", "marker_icon"]
