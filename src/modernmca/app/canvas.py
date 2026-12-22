"""Canvas do matplotlib embutido, com rótulos arrastáveis.

Arrastar um rótulo grava o deslocamento (dx, dy) no projeto; o rótulo passa a ser manual e não é mais reposicionado
pelo ajuste automático. O botão direito sobre um rótulo oferece "Restaurar posição automática" (dele ou de todos).
"""
from __future__ import annotations

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT
from PySide6.QtCore import Signal
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from ..i18n import tr
from ..viz.rotulos import deslocamento_atual


def enquadrar(figura, folga: float = 0.08) -> bool:
    """Aumenta a figura para caber tudo o que sai dela (legenda externa, rótulo dos eixos), como o
    `bbox_inches="tight"` da exportação faz no arquivo. Os eixos mantêm o tamanho em polegadas. Devolve True se mudou."""
    from matplotlib.backends.backend_agg import FigureCanvasAgg

    renderizador = FigureCanvasAgg(figura).get_renderer()
    caixa = figura.get_tightbbox(renderizador)
    if caixa is None:
        return False
    W, H = figura.get_size_inches()
    x0, y0 = min(caixa.x0 - folga, 0.0), min(caixa.y0 - folga, 0.0)
    x1, y1 = max(caixa.x1 + folga, W), max(caixa.y1 + folga, H)
    if x0 >= 0 and y0 >= 0 and x1 <= W and y1 <= H:
        return False
    novo_w, novo_h = x1 - x0, y1 - y0
    for ax in figura.axes:
        pos = ax.get_position()
        ax.set_position([(pos.x0 * W - x0) / novo_w, (pos.y0 * H - y0) / novo_h,
                         pos.width * W / novo_w, pos.height * H / novo_h])
    figura.set_size_inches(novo_w, novo_h)
    return True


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


class MolduraProporcional(QWidget):
    """Área branca que centraliza o canvas com a proporção original da figura. Sem ela, o Qt esticaria a figura até
    a proporção do painel, e os eixos com escala igual (`aspect="equal"`) ocupariam a margem reservada aos rótulos
    dos eixos (o rótulo do eixo x ficava cortado)."""

    def __init__(self, canvas: CanvasEscalado, parent=None):
        super().__init__(parent)
        self.canvas = canvas
        canvas.setParent(self)
        self.setAutoFillBackground(True)
        paleta = self.palette()
        paleta.setColor(QPalette.Window, QColor("white"))
        self.setPalette(paleta)
        self.setMinimumSize(120, 90)

    def resizeEvent(self, evento):
        W, H = evento.size().width(), evento.size().height()
        pw, ph = self.canvas._polegadas
        escala = min(W / pw, H / ph)
        w, h = max(1, int(pw * escala)), max(1, int(ph * escala))
        self.canvas.setGeometry((W - w) // 2, (H - h) // 2, w, h)
        super().resizeEvent(evento)


class CanvasFigura(QWidget):
    rotulo_movido = Signal(str, float, float)  # elemento, dx, dy
    restaurar = Signal(object)  # elemento ou None (todos)
    menu_pedido = Signal(str, object)  # 'rotulo' (chave), 'ponto' (id do indivíduo) ou 'fundo' (None)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(0, 0, 0, 0)
        self.aviso = QLabel(tr("ui.figura.calculando"))
        self.lay.addWidget(self.aviso)
        self.ajustando = QLabel(tr("ui.figura.ajustando"))
        self.ajustando.setStyleSheet("color:#666; font-style:italic; padding:2px 6px")
        self.ajustando.hide()
        self.lay.addWidget(self.ajustando)
        self.canvas = self.moldura = self.barra = self.figura = None
        self._arrastando = None
        self.desatualizada = True
        self.pedido = 0  # conta os pedidos de desenho: resultados de pedidos antigos são descartados

    def mostrar(self, figura_acm):
        """Troca a figura exibida (`FiguraACM`)."""
        if self.canvas is not None:
            self.lay.removeWidget(self.moldura)
            self.lay.removeWidget(self.barra)
            self.moldura.deleteLater()
            self.barra.deleteLater()
        self.aviso.hide()
        self.ajustando.hide()
        self.figura = figura_acm
        if not getattr(figura_acm, "enquadrada", False):
            enquadrar(figura_acm.fig)
        self.canvas = CanvasEscalado(figura_acm.fig)
        self.moldura = MolduraProporcional(self.canvas)
        self.barra = NavigationToolbar2QT(self.canvas, self)
        self.lay.addWidget(self.barra)
        self.lay.addWidget(self.moldura, 1)
        self._por_texto = {}
        for chave, r in figura_acm.rotulos.items():
            r.texto.set_picker(True)
            self._por_texto[id(r.texto)] = chave
        self.canvas.mpl_connect("pick_event", self._pegar)
        self.canvas.mpl_connect("button_press_event", self._apertar)
        self.canvas.mpl_connect("motion_notify_event", self._mover)
        self.canvas.mpl_connect("button_release_event", self._soltar)
        self.canvas.draw_idle()
        self.desatualizada = False

    def indicar_ajuste(self, ligado: bool):
        """Aviso discreto enquanto o ajuste dos rótulos roda em 2º plano."""
        self.ajustando.setVisible(ligado)

    def mensagem(self, texto: str):
        self.aviso.setText(texto)
        self.aviso.show()

    # ------------------------------------------------------------------ arrasto
    def _pegar(self, evento):
        chave = self._por_texto.get(id(evento.artist))
        if chave is None or evento.mouseevent.xdata is None or evento.mouseevent.button != 1:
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

    def alvo(self, evento) -> tuple[str, object]:
        """O que está sob o mouse: ('rotulo', chave), ('ponto', id do indivíduo) ou ('fundo', None)."""
        for chave, r in self.figura.rotulos.items():
            if r.texto.get_visible() and r.texto.contains(evento)[0]:
                return "rotulo", chave
        for colecao, ids in self.figura.pontos:
            achou, info = colecao.contains(evento)
            if achou and len(info.get("ind", [])):
                return "ponto", ids[int(info["ind"][0])]
        return "fundo", None

    def _apertar(self, evento):
        """Botão direito: a janela monta o menu (restaurar rótulos, rótulo do indivíduo, rótulos da figura)."""
        if evento.button != 3 or self.figura is None or evento.inaxes is None:
            return
        tipo, chave = self.alvo(evento)
        self.menu_pedido.emit(tipo, chave)
