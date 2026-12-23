"""Entry point of the GUI: `modernmca-gui [data.csv | project.acm.json]`."""
from __future__ import annotations

import sys


def main(argv=None) -> int:
    from PySide6.QtWidgets import QApplication

    argv = list(sys.argv if argv is None else argv)
    app = QApplication.instance() or QApplication(argv)
    app.setOrganizationName("ModernMCA")
    app.setApplicationName("ModernMCA")
    app.setDesktopFileName("modernmca")  # Wayland: ties the window to modernmca.desktop (icon in the task bar)
    from .interface import migrate_settings
    from .theme import prepare

    migrate_settings()
    prepare(app)  # appearance chosen in Preferences (the system's, light or dark)
    from pathlib import Path

    from PySide6.QtGui import QIcon

    icon = Path(__file__).with_name("resources") / "modernmca.png"
    if icon.exists():
        app.setWindowIcon(QIcon(str(icon)))
    from PySide6.QtCore import QStandardPaths

    from ..i18n import set_language
    from ..viz import labels
    from .window import MainWindow, initial_language, install_qt_translations

    folder_cache = QStandardPaths.writableLocation(QStandardPaths.CacheLocation)
    if folder_cache:  # label layouts kept between sessions
        labels.set_cache_folder(Path(folder_cache))

    language = initial_language()
    set_language(language)
    install_qt_translations(app, language)
    window = MainWindow()
    app._windows = [window]
    window.show()
    if len(argv) > 1:
        path = argv[1]
        if path.endswith(".json"):
            window.open_project(path)
        else:
            window.open_data(path)
    return app.exec()


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
