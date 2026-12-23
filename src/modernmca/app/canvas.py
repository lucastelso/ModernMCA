"""Canvas do matplotlib embutido, com rótulos arrastáveis e a barra da figura.

Arrastar um rótulo grava o deslocamento (dx, dy) no projeto; o rótulo passa a ser manual e não é mais reposicionado
pelo ajuste automático. Durante o arrasto só o rótulo e a sua seta são redesenhados (*blitting*); ao soltar, a seta
manual é a mesma que `rotulos.posicionar` desenha, então a figura não precisa ser refeita. O botão direito abre o menu
da janela (restaurar rótulos, rótulo de um indivíduo, rótulos desta figura).

A barra da figura tem só o que serve aqui (vista inicial, mover, zoom) e o "Salvar figura…" do programa, que grava como
o "Exportar tudo" (300 dpi, recorte justo, fundo branco), mais copiar e restaurar os rótulos.
"""
from __future__ import annotations

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT
from PySide6.QtCore import Signal
from PySide6.QtGui import QAction
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from ..i18n import tr
from ..viz.rotulos import deslocamento_atual
from .tema import texto_secundario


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


class BarraFigura(NavigationToolbar2QT):
    """Barra do matplotlib reduzida (vista inicial, voltar, avançar, mover, zoom), com as ações do programa."""

    toolitems = [t for t in NavigationToolbar2QT.toolitems if t[0] in ("Home", "Back", "Forward", "Pan", "Zoom")]

    def __init__(self, canvas, figura: "CanvasFigura"):
        super().__init__(canvas, figura, coordinates=False)
        for nome, chave in (("home", "ui.figura.inicio"), ("pan", "ui.figura.mover"), ("zoom", "ui.figura.zoom")):
            if nome in self._actions:
                self._actions[nome].setToolTip(tr(chave))
        self.addSeparator()
        for chave, sinal in (("ui.figura.salvar", figura.pedido_salvar), ("ui.figura.copiar", figura.pedido_copiar)):
            acao = QAction(tr(chave), self)
            acao.triggered.connect(lambda _=False, s=sinal: s.emit())
            self.addAction(acao)
        if figura.figura is not None and figura.figura.rotulos:
            acao = QAction(tr("ui.figura.restaurar_rotulos"), self)
            acao.setToolTip(tr("ui.figura.restaurar_todos"))
            acao.triggered.connect(lambda: figura.restaurar.emit(None))
            self.addAction(acao)


class CanvasFigura(QWidget):
    rotulo_movido = Signal(str, float, float)  # elemento, dx, dy
    restaurar = Signal(object)  # elemento ou None (todos)
    menu_pedido = Signal(str, object)  # 'rotulo' (chave), 'ponto' (id do indivíduo) ou 'fundo' (None)
    pedido_salvar = Signal()
    pedido_copiar = Signal()
    ponto_clicado = Signal(object)  # id da categoria ou do indivíduo (para selecionar a linha na tabela)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(0, 0, 0, 0)
        self.aviso = QLabel(tr("ui.figura.calculando"))
        self.lay.addWidget(self.aviso)
        self.ajustando = QLabel(tr("ui.figura.ajustando"))
        texto_secundario(self.ajustando, italico=True)
        self.ajustando.setContentsMargins(6, 2, 6, 2)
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
        self.barra = BarraFigura(self.canvas, self)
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
    def _artistas(self, chave: str) -> list:
        r = self.figura.rotulos[chave]
        return [a for a in (r.texto, r.seta) if a is not None]

    def _pegar(self, evento):
        chave = self._por_texto.get(id(evento.artist))
        if (chave is None or evento.mouseevent.xdata is None or evento.mouseevent.button != 1
                or (self.barra is not None and self.barra.mode)):
            return
        x, y = evento.artist.get_position()
        self._arrastando = (chave, x - evento.mouseevent.xdata, y - evento.mouseevent.ydata)
        # blitting: fundo sem o rótulo e a sua seta; a cada movimento, só eles são desenhados por cima
        for a in self._artistas(chave):
            a.set_animated(True)
        self.canvas.draw()
        self._fundo = self.canvas.copy_from_bbox(self.figura.fig.bbox)
        self._desenhar_arrastado(chave)

    def _desenhar_arrastado(self, chave: str):
        self.canvas.restore_region(self._fundo)
        for a in self._artistas(chave):
            self.figura.ax.draw_artist(a)
        self.canvas.blit(self.figura.fig.bbox)

    def _seguir_seta(self, chave: str):
        r = self.figura.rotulos[chave]
        x, y = r.texto.get_position()
        if r.seta is None:
            return
        if hasattr(r.seta, "xyann"):  # seta manual (annotate): o texto da anotação acompanha o rótulo
            r.seta.xyann = (x, y)
        else:  # seta automática (FancyArrowPatch): a ponta de origem acompanha o rótulo
            r.seta.set_positions((x, y), (r.x, r.y))

    def ponto_sob(self, evento):
        """(id, índice, coleção) do ponto sob o mouse, ou None."""
        if self.figura is None:
            return None
        for colecao, ids in self.figura.pontos:
            achou, info = colecao.contains(evento)
            if achou and len(info.get("ind", [])):
                k = int(info["ind"][0])
                return ids[k], k, colecao
        return None

    def dica(self, evento) -> str | None:
        """Texto da dica do ponto sob o mouse: o nome e as coordenadas no plano."""
        from ..i18n import idioma_atual

        achado = self.ponto_sob(evento)
        if achado is None:
            return None
        chave, k, colecao = achado
        vx, vy = colecao.get_offsets()[k]
        x, y = self.figura.eixos

        def num(v):
            texto = f"{v:.3f}"
            return texto.replace(".", ",") if idioma_atual() == "pt_BR" else texto

        nome = self.figura.nomes.get(chave, str(chave).removeprefix("sup:").removeprefix("ind:"))
        return tr("ui.figura.dica_ponto", nome=nome, x=x + 1, y=y + 1, vx=num(vx), vy=num(vy))

    def _mover(self, evento):
        if self._arrastando is None and evento.inaxes is not None and evento.button is None:
            from PySide6.QtGui import QCursor
            from PySide6.QtWidgets import QToolTip

            texto = self.dica(evento)
            if texto:
                QToolTip.showText(QCursor.pos(), texto, self.canvas)
            else:
                QToolTip.hideText()
            return
        if self._arrastando is None or evento.xdata is None:
            return
        chave, ox, oy = self._arrastando
        self.figura.rotulos[chave].texto.set_position((evento.xdata + ox, evento.ydata + oy))
        self._seguir_seta(chave)
        self._desenhar_arrastado(chave)

    def _soltar(self, _evento):
        if self._arrastando is None:
            return
        chave = self._arrastando[0]
        self._arrastando = None
        for a in self._artistas(chave):
            a.set_animated(False)
        self._fixar(chave)

    def _fixar(self, chave: str):
        """Depois de soltar: a seta passa a ser a manual (como em `posicionar`) e o deslocamento vai para o projeto."""
        r = self.figura.rotulos[chave]
        dx, dy = deslocamento_atual(r)
        if r.seta is not None:
            r.seta.remove()
            r.seta = None
        if self.figura.setas and (abs(dx) + abs(dy)) > 0:
            r.seta = self.figura.ax.annotate("", xy=(r.x, r.y), xytext=(r.x + dx, r.y + dy),
                                             arrowprops=self.figura.setas, zorder=2.5)
        if self.canvas is not None:
            self.canvas.draw_idle()
        self.rotulo_movido.emit(chave, dx, dy)

    def arrastar(self, chave: str, dx: float, dy: float):
        """Move um rótulo como se fosse arrastado (usado nos testes e por atalhos)."""
        r = self.figura.rotulos[chave]
        r.texto.set_position((r.x + dx, r.y + dy))
        self._fixar(chave)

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
        """Botão direito: a janela monta o menu (restaurar rótulos, rótulo do indivíduo, rótulos da figura).
        Botão esquerdo sobre um ponto (fora de um rótulo): seleciona a linha dele na tabela."""
        if self.figura is None or evento.inaxes is None:
            return
        if evento.button == 3:
            tipo, chave = self.alvo(evento)
            self.menu_pedido.emit(tipo, chave)
        elif evento.button == 1 and not (self.barra is not None and self.barra.mode):
            tipo, chave = self.alvo(evento)
            if tipo == "ponto":
                self.ponto_clicado.emit(chave)
