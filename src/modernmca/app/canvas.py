"""Canvas do matplotlib embutido, com rótulos arrastáveis.

Arrastar um rótulo grava o deslocamento (dx, dy) no projeto; o rótulo passa a ser manual e não é mais reposicionado
pelo ajuste automático. O botão direito sobre um rótulo oferece "Restaurar posição automática" (dele ou de todos).
"""
from __future__ import annotations

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT
from PySide6.QtCore import Signal
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QLabel, QMenu, QVBoxLayout, QWidget

from ..i18n import tr
from ..viz.rotulos import deslocamento_atual


class CanvasEscalado(FigureCanvasQTAgg):
    """Canvas que mantém o tamanho da figura em polegadas e muda só a resolução ao redimensionar: a prévia fica igual
    à figura exportada (mesma proporção entre texto e pontos), apenas maior ou menor."""

    def __init__(self, figura):
        self._polegadas = figura.get_size_inches().copy()
        super().__init__(figura)

    def resizeEvent(self, evento):
        razao = self.device_pixel_ratio
        w, h = evento.size().width() * razao, evento.size().height() * razao
        if w > 0 and h > 0:
            dpi = max(10.0, min(w / self._polegadas[0], h / self._polegadas[1]))
            self.figure.set_dpi(dpi)
            self.figure._original_dpi = dpi / razao
        super().resizeEvent(evento)


class CanvasFigura(QWidget):
    rotulo_movido = Signal(str, float, float)  # elemento, dx, dy
    restaurar = Signal(object)  # elemento ou None (todos)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(0, 0, 0, 0)
        self.aviso = QLabel(tr("ui.figura.calculando"))
        self.lay.addWidget(self.aviso)
        self.canvas = self.barra = self.figura = None
        self._arrastando = None
        self.desatualizada = True

    def mostrar(self, figura_acm):
        """Troca a figura exibida (`FiguraACM`)."""
        if self.canvas is not None:
            self.lay.removeWidget(self.canvas)
            self.lay.removeWidget(self.barra)
            self.canvas.deleteLater()
            self.barra.deleteLater()
        self.aviso.hide()
        self.figura = figura_acm
        self.canvas = CanvasEscalado(figura_acm.fig)
        self.barra = NavigationToolbar2QT(self.canvas, self)
        self.lay.addWidget(self.barra)
        self.lay.addWidget(self.canvas, 1)
        self._por_texto = {}
        for chave, r in figura_acm.rotulos.items():
            r.texto.set_picker(True)
            self._por_texto[id(r.texto)] = chave
        self.canvas.mpl_connect("pick_event", self._pegar)
        self.canvas.mpl_connect("motion_notify_event", self._mover)
        self.canvas.mpl_connect("button_release_event", self._soltar)
        self.canvas.draw_idle()
        self.desatualizada = False

    def mensagem(self, texto: str):
        self.aviso.setText(texto)
        self.aviso.show()

    # ------------------------------------------------------------------ arrasto
    def _pegar(self, evento):
        chave = self._por_texto.get(id(evento.artist))
        if chave is None or evento.mouseevent.xdata is None:
            return
        if evento.mouseevent.button == 3:
            self._menu(chave)
            return
        x, y = evento.artist.get_position()
        self._arrastando = (chave, x - evento.mouseevent.xdata, y - evento.mouseevent.ydata)

    def _mover(self, evento):
        if self._arrastando is None or evento.xdata is None:
            return
        chave, ox, oy = self._arrastando
        self.figura.rotulos[chave].texto.set_position((evento.xdata + ox, evento.ydata + oy))
        self.canvas.draw_idle()

    def _soltar(self, _evento):
        if self._arrastando is None:
            return
        chave = self._arrastando[0]
        self._arrastando = None
        dx, dy = deslocamento_atual(self.figura.rotulos[chave])
        self.rotulo_movido.emit(chave, dx, dy)

    def arrastar(self, chave: str, dx: float, dy: float):
        """Move um rótulo como se fosse arrastado (usado nos testes e por atalhos)."""
        r = self.figura.rotulos[chave]
        r.texto.set_position((r.x + dx, r.y + dy))
        self.rotulo_movido.emit(chave, dx, dy)

    def _menu(self, chave: str):
        menu = QMenu(self)
        um = menu.addAction(tr("ui.figura.restaurar_um"))
        todos = menu.addAction(tr("ui.figura.restaurar_todos"))
        escolha = menu.exec(QCursor.pos())
        if escolha is um:
            self.restaurar.emit(chave)
        elif escolha is todos:
            self.restaurar.emit(None)
