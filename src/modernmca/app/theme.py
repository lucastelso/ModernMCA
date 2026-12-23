"""GUI appearance: the system's, light or dark (Preferences and View › Appearance).

"Light" and "dark" use the Fusion style (`ThemeStyle`) with a full palette, the same on every system; "system" gives
back the style and palette the app started with. The figures keep their white background in all three cases, because
they are what goes into the exported file.
"""
from __future__ import annotations

from PySide6.QtCore import QRectF, QSettings, Qt
from PySide6.QtGui import QColor, QPainter, QPalette, QPen
from PySide6.QtWidgets import QApplication, QProxyStyle, QStyle

THEMES = ("system", "light", "dark")
KEY = "appearance"

# (active/inactive, disabled) of each palette role
_LIGHT = {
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
_DARK = {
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
# highlight colours readable on each background: (light, dark)
_HIGHLIGHTS = {"blue": ("#1a5fb4", "#78aeed"), "red": ("#a51d2d", "#ff7b72"), "error": ("#aa0000", "#ff7b72")}


class ThemeStyle(QProxyStyle):
    """Fusion with the border of check boxes and radio buttons visible on the dark background (Fusion draws it with a
    colour taken from the window background, which on dark disappears against the table background)."""

    def __init__(self):
        super().__init__("Fusion")

    def drawPrimitive(self, element, option, painter, widget=None):
        super().drawPrimitive(element, option, painter, widget)
        if element not in (QStyle.PE_IndicatorCheckBox, QStyle.PE_IndicatorRadioButton):
            return
        if option.palette.color(QPalette.Window).lightness() >= 128:
            return
        border = QColor(option.palette.color(QPalette.PlaceholderText))
        border.setAlpha(190)
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(border, 1))
        painter.setBrush(Qt.NoBrush)
        r = QRectF(option.rect).adjusted(0.5, 0.5, -1.5, -1.5)
        if element == QStyle.PE_IndicatorRadioButton:
            painter.drawEllipse(r)
        else:
            painter.drawRoundedRect(r, 1.5, 1.5)
        painter.restore()


def palette(theme: str) -> QPalette:
    colors = _DARK if theme == "dark" else _LIGHT
    p = QPalette()
    for role, (normal, disabled) in colors.items():
        for group in (QPalette.Active, QPalette.Inactive):
            p.setColor(group, role, QColor(normal))
        p.setColor(QPalette.Disabled, role, QColor(disabled))
    if hasattr(QPalette, "Accent"):  # Qt ≥ 6.6
        for group in (QPalette.Active, QPalette.Inactive, QPalette.Disabled):
            p.setColor(group, QPalette.Accent, p.color(group, QPalette.Highlight))
    return p


def saved_theme() -> str:
    theme = str(QSettings().value(KEY, "system") or "system")
    return theme if theme in THEMES else "system"


def apply_theme(theme: str, app: QApplication | None = None, *, save: bool = True) -> str:
    """Applies the theme to the whole application (without reopening the window) and stores it in the preferences."""
    app = app or QApplication.instance()
    theme = theme if theme in THEMES else "system"
    if not hasattr(app, "_theme_original"):
        app._theme_original = app.style().name()
    hints = app.styleHints()
    if theme == "system":
        if hasattr(hints, "unsetColorScheme"):
            hints.unsetColorScheme()
        app.setStyle(_system_style(app))
        app.setPalette(QPalette())  # empty palette: back to the system's (and it follows the system if that changes)
    else:
        if hasattr(hints, "setColorScheme"):  # Qt ≥ 6.8: title bar and native dialogs in the same tone
            hints.setColorScheme(Qt.ColorScheme.Dark if theme == "dark" else Qt.ColorScheme.Light)
        app._theme_style = ThemeStyle()  # reference kept: QApplication does not keep the Python object
        app.setStyle(app._theme_style)
        app.setPalette(palette(theme))
    app._theme = theme
    if save:
        QSettings().setValue(KEY, theme)
    return theme


def _system_style(app):
    """The style the app started with; Fusion (the default on Linux) goes inside `ThemeStyle`, because the system can
    be dark too."""
    if app._theme_original.lower() == "fusion":
        app._theme_style = ThemeStyle()
        return app._theme_style
    return app._theme_original


def prepare(app: QApplication) -> str:
    """When the app starts: keeps the original style and applies the appearance saved in Preferences."""
    if not hasattr(app, "_theme_original"):
        app._theme_original = app.style().name()
    theme = saved_theme()
    if theme != "system":
        return apply_theme(theme, app, save=False)
    if app._theme_original.lower() == "fusion":
        app.setStyle(_system_style(app))
    app._theme = "system"
    return theme


def current_theme() -> str:
    app = QApplication.instance()
    return getattr(app, "_theme", "system") if app is not None else "system"


def dark() -> bool:
    """Is the window background dark (dark theme, or the system's when the system is dark)?"""
    app = QApplication.instance()
    return app is not None and app.palette().color(QPalette.Window).lightness() < 128


def color(name: str) -> QColor:
    """Highlight colour readable in the current theme: 'blue', 'red', 'error', 'secondary' (auxiliary text) or
    'background' (background of a highlighted passage)."""
    if name in _HIGHLIGHTS:
        return QColor(_HIGHLIGHTS[name][1 if dark() else 0])
    p = QApplication.palette()
    if name == "background":
        return p.color(QPalette.AlternateBase)
    text, background = p.color(QPalette.WindowText), p.color(QPalette.Window)
    return QColor(*(round(0.62 * a + 0.38 * b) for a, b in zip(text.getRgb()[:3], background.getRgb()[:3])))


def secondary_text(label, *, italic: bool = False, scale: float = 1.0):
    """Auxiliary text (hints, captions) in a grey that follows the theme, also when it changes."""
    label.setForegroundRole(QPalette.PlaceholderText)
    if italic or scale != 1.0:
        font = label.font()
        font.setItalic(italic)
        if scale != 1.0 and font.pointSizeF() > 0:
            font.setPointSizeF(font.pointSizeF() * scale)
        label.setFont(font)
