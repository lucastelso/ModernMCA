"""Aparência da interface: a do sistema, clara ou escura (Preferências e menu Exibir › Aparência).

"Clara" e "escura" usam o estilo Fusion (`EstiloTema`) com uma paleta completa, igual em todos os sistemas; "a do sistema" devolve o
estilo e a paleta com que o programa abriu. As figuras continuam com fundo branco nos três casos, porque são as que
vão para o arquivo exportado.
"""
from __future__ import annotations

from PySide6.QtCore import QRectF, QSettings, Qt
from PySide6.QtGui import QColor, QPainter, QPalette, QPen
from PySide6.QtWidgets import QApplication, QProxyStyle, QStyle

TEMAS = ("sistema", "claro", "escuro")
CHAVE = "aparencia"

# (ativo/inativo, desativado) de cada papel da paleta
_CLARO = {
    QPalette.Window: ("#efefef", "#efefef"),
    QPalette.WindowText: ("#1e1e1e", "#9e9e9e"),
    QPalette.Base: ("#ffffff", "#f4f4f4"),
    QPalette.AlternateBase: ("#f6f6f6", "#f0f0f0"),
    QPalette.ToolTipBase: ("#ffffdc", "#ffffdc"),
    QPalette.ToolTipText: ("#1e1e1e", "#1e1e1e"),
    QPalette.PlaceholderText: ("#6e6e6e", "#a8a8a8"),
    QPalette.Text: ("#1e1e1e", "#9e9e9e"),
    QPalette.Button: ("#e6e6e6", "#e6e6e6"),
    QPalette.ButtonText: ("#1e1e1e", "#9e9e9e"),
    QPalette.BrightText: ("#ffffff", "#ffffff"),
    QPalette.Light: ("#ffffff", "#ffffff"),
    QPalette.Midlight: ("#f4f4f4", "#f4f4f4"),
    QPalette.Mid: ("#b4b4b4", "#b4b4b4"),
    QPalette.Dark: ("#9c9c9c", "#9c9c9c"),
    QPalette.Shadow: ("#6e6e6e", "#6e6e6e"),
    QPalette.Highlight: ("#2f75c4", "#c8c8c8"),
    QPalette.HighlightedText: ("#ffffff", "#6e6e6e"),
    QPalette.Link: ("#1a5fb4", "#7f9cc4"),
    QPalette.LinkVisited: ("#613583", "#9c86ad"),
}
_ESCURO = {
    QPalette.Window: ("#2b2b2e", "#2b2b2e"),
    QPalette.WindowText: ("#e8e8e8", "#7c7c80"),
    QPalette.Base: ("#1f1f22", "#262629"),
    QPalette.AlternateBase: ("#36363a", "#303034"),
    QPalette.ToolTipBase: ("#3c3c40", "#3c3c40"),
    QPalette.ToolTipText: ("#f0f0f0", "#f0f0f0"),
    QPalette.PlaceholderText: ("#a0a0a6", "#6c6c70"),
    QPalette.Text: ("#e8e8e8", "#7c7c80"),
    QPalette.Button: ("#3a3a3e", "#333336"),
    QPalette.ButtonText: ("#e8e8e8", "#7c7c80"),
    QPalette.BrightText: ("#ff8080", "#ff8080"),
    QPalette.Light: ("#55555a", "#55555a"),
    QPalette.Midlight: ("#46464b", "#46464b"),
    QPalette.Mid: ("#303034", "#303034"),
    QPalette.Dark: ("#19191b", "#19191b"),
    QPalette.Shadow: ("#000000", "#000000"),
    QPalette.Highlight: ("#3d7fd6", "#46464b"),
    QPalette.HighlightedText: ("#ffffff", "#9a9a9e"),
    QPalette.Link: ("#78aeed", "#5f7fa8"),
    QPalette.LinkVisited: ("#c09ee8", "#8a7aa0"),
}
# cores de destaque legíveis em cada fundo: (clara, escura)
_DESTAQUES = {"azul": ("#1a5fb4", "#78aeed"), "vermelho": ("#a51d2d", "#ff7b72"), "erro": ("#aa0000", "#ff7b72")}


class EstiloTema(QProxyStyle):
    """Fusion com a borda das caixas de seleção e dos botões de opção visível no fundo escuro (o Fusion a desenha
    com uma cor tirada do fundo da janela, que no escuro some sobre o fundo das tabelas)."""

    def __init__(self):
        super().__init__("Fusion")

    def drawPrimitive(self, elemento, opcao, pintor, widget=None):
        super().drawPrimitive(elemento, opcao, pintor, widget)
        if elemento not in (QStyle.PE_IndicatorCheckBox, QStyle.PE_IndicatorRadioButton):
            return
        if opcao.palette.color(QPalette.Window).lightness() >= 128:
            return
        borda = QColor(opcao.palette.color(QPalette.PlaceholderText))
        borda.setAlpha(190)
        pintor.save()
        pintor.setRenderHint(QPainter.Antialiasing)
        pintor.setPen(QPen(borda, 1))
        pintor.setBrush(Qt.NoBrush)
        r = QRectF(opcao.rect).adjusted(0.5, 0.5, -1.5, -1.5)
        if elemento == QStyle.PE_IndicatorRadioButton:
            pintor.drawEllipse(r)
        else:
            pintor.drawRoundedRect(r, 1.5, 1.5)
        pintor.restore()


def paleta(tema: str) -> QPalette:
    cores = _ESCURO if tema == "escuro" else _CLARO
    p = QPalette()
    for papel, (normal, desativado) in cores.items():
        for grupo in (QPalette.Active, QPalette.Inactive):
            p.setColor(grupo, papel, QColor(normal))
        p.setColor(QPalette.Disabled, papel, QColor(desativado))
    if hasattr(QPalette, "Accent"):  # Qt ≥ 6.6
        for grupo in (QPalette.Active, QPalette.Inactive, QPalette.Disabled):
            p.setColor(grupo, QPalette.Accent, p.color(grupo, QPalette.Highlight))
    return p


def tema_salvo() -> str:
    tema = str(QSettings().value(CHAVE, "sistema") or "sistema")
    return tema if tema in TEMAS else "sistema"


def aplicar_tema(tema: str, app: QApplication | None = None, *, salvar: bool = True) -> str:
    """Aplica o tema a toda a aplicação (sem reabrir a janela) e o guarda nas preferências."""
    app = app or QApplication.instance()
    tema = tema if tema in TEMAS else "sistema"
    if not hasattr(app, "_tema_original"):
        app._tema_original = app.style().name()
    dicas = app.styleHints()
    if tema == "sistema":
        if hasattr(dicas, "unsetColorScheme"):
            dicas.unsetColorScheme()
        app.setStyle(_estilo_do_sistema(app))
        app.setPalette(QPalette())  # paleta vazia: volta à do sistema (e segue o sistema se ele mudar)
    else:
        if hasattr(dicas, "setColorScheme"):  # Qt ≥ 6.8: barra de título e diálogos nativos no mesmo tom
            dicas.setColorScheme(Qt.ColorScheme.Dark if tema == "escuro" else Qt.ColorScheme.Light)
        app._estilo_tema = EstiloTema()  # referência guardada: o QApplication não fica com o objeto Python
        app.setStyle(app._estilo_tema)
        app.setPalette(paleta(tema))
    app._tema = tema
    if salvar:
        QSettings().setValue(CHAVE, tema)
    return tema


def _estilo_do_sistema(app):
    """O estilo com que o programa abriu; o Fusion (padrão no Linux) vai dentro do `EstiloTema`, porque o sistema
    também pode estar no escuro."""
    if app._tema_original.lower() == "fusion":
        app._estilo_tema = EstiloTema()
        return app._estilo_tema
    return app._tema_original


def preparar(app: QApplication) -> str:
    """Ao abrir o programa: guarda o estilo original e aplica a aparência salva nas Preferências."""
    if not hasattr(app, "_tema_original"):
        app._tema_original = app.style().name()
    tema = tema_salvo()
    if tema != "sistema":
        return aplicar_tema(tema, app, salvar=False)
    if app._tema_original.lower() == "fusion":
        app.setStyle(_estilo_do_sistema(app))
    app._tema = "sistema"
    return tema


def tema_atual() -> str:
    app = QApplication.instance()
    return getattr(app, "_tema", "sistema") if app is not None else "sistema"


def escuro() -> bool:
    """O fundo das janelas é escuro (tema escuro, ou o do sistema quando o sistema está no escuro)?"""
    app = QApplication.instance()
    return app is not None and app.palette().color(QPalette.Window).lightness() < 128


def cor(nome: str) -> QColor:
    """Cor de destaque legível no tema atual: 'azul', 'vermelho', 'erro', 'secundaria' (texto auxiliar) ou 'fundo'
    (fundo de um trecho destacado)."""
    if nome in _DESTAQUES:
        return QColor(_DESTAQUES[nome][1 if escuro() else 0])
    p = QApplication.palette()
    if nome == "fundo":
        return p.color(QPalette.AlternateBase)
    texto, fundo = p.color(QPalette.WindowText), p.color(QPalette.Window)
    return QColor(*(round(0.62 * a + 0.38 * b) for a, b in zip(texto.getRgb()[:3], fundo.getRgb()[:3])))


def texto_secundario(rotulo, *, italico: bool = False, escala: float = 1.0):
    """Texto auxiliar (dicas, legendas) num cinza que acompanha o tema, também quando ele muda."""
    rotulo.setForegroundRole(QPalette.PlaceholderText)
    if italico or escala != 1.0:
        fonte = rotulo.font()
        fonte.setItalic(italico)
        if escala != 1.0 and fonte.pointSizeF() > 0:
            fonte.setPointSizeF(fonte.pointSizeF() * escala)
        rotulo.setFont(fonte)
