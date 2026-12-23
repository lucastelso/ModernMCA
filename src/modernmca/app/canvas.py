"""Embedded matplotlib canvas, with draggable labels and the figure bar.

Dragging a label writes the offset (dx, dy) to the project; the label becomes manual and is no longer moved by the
automatic adjustment. While dragging, only the label and its arrow are redrawn (*blitting*); on release, the manual
arrow is the same one `labels.place` draws, so the figure does not have to be redone. The right button opens the
window's menu (restore labels, the label of an individual, the labels of this figure).

The figure bar has only what is useful here (home view, pan, zoom) and the app's "Save figure…", which writes like
"Export everything" (300 dpi, tight crop, white background), plus copying and restoring the labels.
"""
from __future__ import annotations

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT
from PySide6.QtCore import Signal
from PySide6.QtGui import QAction, QColor, QPalette
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from ..i18n import tr
from ..viz.labels import current_offset
from .theme import secondary_text


def frame(figure, padding: float = 0.08) -> bool:
    """Enlarges the figure to fit everything that sticks out of it (outer legend, axis labels), as the export's
    `bbox_inches="tight"` does in the file. The axes keep their size in inches. Returns True if it changed."""
    from matplotlib.backends.backend_agg import FigureCanvasAgg

    renderer = FigureCanvasAgg(figure).get_renderer()
    box = figure.get_tightbbox(renderer)
    if box is None:
        return False
    W, H = figure.get_size_inches()
    x0, y0 = min(box.x0 - padding, 0.0), min(box.y0 - padding, 0.0)
    x1, y1 = max(box.x1 + padding, W), max(box.y1 + padding, H)
    if x0 >= 0 and y0 >= 0 and x1 <= W and y1 <= H:
        return False
    new_w, new_h = x1 - x0, y1 - y0
    for ax in figure.axes:
        pos = ax.get_position()
        ax.set_position([(pos.x0 * W - x0) / new_w, (pos.y0 * H - y0) / new_h,
                         pos.width * W / new_w, pos.height * H / new_h])
    figure.set_size_inches(new_w, new_h)
    return True


class ScaledCanvas(FigureCanvasQTAgg):
    """Canvas that keeps the figure size in inches and only changes the resolution when resized: the preview looks like
    the exported figure (same proportion between text and points), just bigger or smaller."""

    def __init__(self, figure):
        self._inches = figure.get_size_inches().copy()
        super().__init__(figure)

    def resizeEvent(self, event):
        ratio = self.device_pixel_ratio
        w, h = event.size().width() * ratio, event.size().height() * ratio
        if w > 0 and h > 0:
            dpi = max(10.0, min(w / self._inches[0], h / self._inches[1]))
            self.figure.set_dpi(dpi)
            self.figure._original_dpi = dpi / ratio
        super().resizeEvent(event)


class ProportionalFrame(QWidget):
    """White area that centres the canvas with the original aspect ratio of the figure. Without it, Qt would stretch the
    figure to the aspect of the panel, and axes with equal scale (`aspect="equal"`) would take the margin kept for
    the axis labels (the x axis label was cut off)."""

    def __init__(self, canvas: ScaledCanvas, parent=None):
        super().__init__(parent)
        self.canvas = canvas
        canvas.setParent(self)
        self.setAutoFillBackground(True)
        palette = self.palette()
        palette.setColor(QPalette.Window, QColor("white"))
        self.setPalette(palette)
        self.setMinimumSize(120, 90)

    def resizeEvent(self, event):
        W, H = event.size().width(), event.size().height()
        pw, ph = self.canvas._inches
        scale = min(W / pw, H / ph)
        w, h = max(1, int(pw * scale)), max(1, int(ph * scale))
        self.canvas.setGeometry((W - w) // 2, (H - h) // 2, w, h)
        super().resizeEvent(event)


class FigureBar(NavigationToolbar2QT):
    """Trimmed matplotlib toolbar (home view, back, forward, pan, zoom), with the app's actions."""

    toolitems = [t for t in NavigationToolbar2QT.toolitems if t[0] in ("Home", "Back", "Forward", "Pan", "Zoom")]

    def __init__(self, canvas, figure: "FigureWidget"):
        super().__init__(canvas, figure, coordinates=False)
        for name, key in (("home", "ui.figure.start"), ("pan", "ui.figure.move"), ("zoom", "ui.figure.zoom")):
            if name in self._actions:
                self._actions[name].setToolTip(tr(key))
        self.addSeparator()
        for key, sign in (("ui.figure.save", figure.save_requested), ("ui.figure.copy", figure.copy_requested)):
            action = QAction(tr(key), self)
            action.triggered.connect(lambda _=False, s=sign: s.emit())
            self.addAction(action)
        if figure.figure is not None and figure.figure.labels:
            action = QAction(tr("ui.figure.restore_labels"), self)
            action.setToolTip(tr("ui.figure.restore_all"))
            action.triggered.connect(lambda: figure.restore.emit(None))
            self.addAction(action)


class FigureWidget(QWidget):
    moved_label = Signal(str, float, float)  # element, dx, dy
    restore = Signal(object)  # element or None (all)
    menu_requested = Signal(str, object)  # 'label' (key), 'point' (id of the individual) or 'background' (None)
    save_requested = Signal()
    copy_requested = Signal()
    clicked_point = Signal(object)  # id of the category or of the individual (to select its row in the table)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(0, 0, 0, 0)
        self.warning = QLabel(tr("ui.figure.computing"))
        self.lay.addWidget(self.warning)
        self.adjusting = QLabel(tr("ui.figure.adjusting"))
        secondary_text(self.adjusting, italic=True)
        self.adjusting.setContentsMargins(6, 2, 6, 2)
        self.adjusting.hide()
        self.lay.addWidget(self.adjusting)
        self.canvas = self.frame = self.bar = self.figure = None
        self._dragging = None
        self.outdated = True
        self.requested = 0  # counts the draw requests: results of older requests are discarded

    def show(self, mca_figure):
        """Swaps the figure shown (`MCAFigure`)."""
        if self.canvas is not None:
            self.lay.removeWidget(self.frame)
            self.lay.removeWidget(self.bar)
            self.frame.deleteLater()
            self.bar.deleteLater()
        self.warning.hide()
        self.adjusting.hide()
        self.figure = mca_figure
        if not getattr(mca_figure, "framed", False):
            frame(mca_figure.fig)
        self.canvas = ScaledCanvas(mca_figure.fig)
        self.frame = ProportionalFrame(self.canvas)
        self.bar = FigureBar(self.canvas, self)
        self.lay.addWidget(self.bar)
        self.lay.addWidget(self.frame, 1)
        self._by_text = {}
        for key, r in mca_figure.labels.items():
            r.text.set_picker(True)
            self._by_text[id(r.text)] = key
        self.canvas.mpl_connect("pick_event", self._grab)
        self.canvas.mpl_connect("button_press_event", self._press)
        self.canvas.mpl_connect("motion_notify_event", self._move)
        self.canvas.mpl_connect("button_release_event", self._release)
        self.canvas.draw_idle()
        self.outdated = False

    def indicate_adjust(self, on: bool):
        """Discreet notice while the label adjustment runs in the background."""
        self.adjusting.setVisible(on)

    def message(self, text: str):
        self.warning.setText(text)
        self.warning.show()

    # --------------------------------------------------------------------- drag
    def _artists(self, key: str) -> list:
        r = self.figure.labels[key]
        return [a for a in (r.text, r.arrow) if a is not None]

    def _grab(self, event):
        key = self._by_text.get(id(event.artist))
        if (key is None or event.mouseevent.xdata is None or event.mouseevent.button != 1
                or (self.bar is not None and self.bar.mode)):
            return
        x, y = event.artist.get_position()
        self._dragging = (key, x - event.mouseevent.xdata, y - event.mouseevent.ydata)
        # blitting: background without the label and its arrow; at each move, only they are drawn on top
        for a in self._artists(key):
            a.set_animated(True)
        self.canvas.draw()
        self._background = self.canvas.copy_from_bbox(self.figure.fig.bbox)
        self._draw_dragged(key)

    def _draw_dragged(self, key: str):
        self.canvas.restore_region(self._background)
        for a in self._artists(key):
            self.figure.ax.draw_artist(a)
        self.canvas.blit(self.figure.fig.bbox)

    def _follow_arrow(self, key: str):
        r = self.figure.labels[key]
        x, y = r.text.get_position()
        if r.arrow is None:
            return
        if hasattr(r.arrow, "xyann"):  # manual arrow (annotate): the annotation text follows the label
            r.arrow.xyann = (x, y)
        else:  # automatic arrow (FancyArrowPatch): its source end follows the label
            r.arrow.set_positions((x, y), (r.x, r.y))

    def point_under(self, event):
        """(id, index, collection) of the point under the mouse, or None."""
        if self.figure is None:
            return None
        for collection, ids in self.figure.points:
            found, info = collection.contains(event)
            if found and len(info.get("ind", [])):
                k = int(info["ind"][0])
                return ids[k], k, collection
        return None

    def hint(self, event) -> str | None:
        """Tooltip text of the point under the mouse: its name and coordinates in the plane."""
        from ..i18n import current_language

        found = self.point_under(event)
        if found is None:
            return None
        key, k, collection = found
        vx, vy = collection.get_offsets()[k]
        x, y = self.figure.axes

        def num(v):
            text = f"{v:.3f}"
            return text.replace(".", ",") if current_language() == "pt_BR" else text

        name = self.figure.names.get(key, str(key).removeprefix("sup:").removeprefix("ind:"))
        return tr("ui.figure.point_hint", name=name, x=x + 1, y=y + 1, vx=num(vx), vy=num(vy))

    def _move(self, event):
        if self._dragging is None and event.inaxes is not None and event.button is None:
            from PySide6.QtGui import QCursor
            from PySide6.QtWidgets import QToolTip

            text = self.hint(event)
            if text:
                QToolTip.showText(QCursor.pos(), text, self.canvas)
            else:
                QToolTip.hideText()
            return
        if self._dragging is None or event.xdata is None:
            return
        key, ox, oy = self._dragging
        self.figure.labels[key].text.set_position((event.xdata + ox, event.ydata + oy))
        self._follow_arrow(key)
        self._draw_dragged(key)

    def _release(self, _event):
        if self._dragging is None:
            return
        key = self._dragging[0]
        self._dragging = None
        for a in self._artists(key):
            a.set_animated(False)
        self._pin(key)

    def _pin(self, key: str):
        """After release: the arrow becomes the manual one (as in `place`) and the offset goes to the project."""
        r = self.figure.labels[key]
        dx, dy = current_offset(r)
        if r.arrow is not None:
            r.arrow.remove()
            r.arrow = None
        if self.figure.arrows and (abs(dx) + abs(dy)) > 0:
            r.arrow = self.figure.ax.annotate("", xy=(r.x, r.y), xytext=(r.x + dx, r.y + dy),
                                             arrowprops=self.figure.arrows, zorder=2.5)
        if self.canvas is not None:
            self.canvas.draw_idle()
        self.moved_label.emit(key, dx, dy)

    def drag(self, key: str, dx: float, dy: float):
        """Moves a label as if it were dragged (used in the tests and by shortcuts)."""
        r = self.figure.labels[key]
        r.text.set_position((r.x + dx, r.y + dy))
        self._pin(key)

    def target(self, event) -> tuple[str, object]:
        """What is under the mouse: ('label', key), ('point', id of the individual) or ('background', None)."""
        for key, r in self.figure.labels.items():
            if r.text.get_visible() and r.text.contains(event)[0]:
                return "label", key
        for collection, ids in self.figure.points:
            found, info = collection.contains(event)
            if found and len(info.get("ind", [])):
                return "point", ids[int(info["ind"][0])]
        return "background", None

    def _press(self, event):
        """Right button: the window builds the menu (restore labels, the individual's label, the figure's labels).
        Left button on a point (outside a label): selects its row in the table."""
        if self.figure is None or event.inaxes is None:
            return
        if event.button == 3:
            kind, key = self.target(event)
            self.menu_requested.emit(kind, key)
        elif event.button == 1 and not (self.bar is not None and self.bar.mode):
            kind, key = self.target(event)
            if kind == "point":
                self.clicked_point.emit(key)
