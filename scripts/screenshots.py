"""Makes the README screenshots from the fictitious example (`modernmca.example`).

    QT_QPA_PLATFORM=offscreen uv run python scripts/screenshots.py docs/img

Creates, for each language: the start screen, the window with the cloud of categories, the cloud of individuals with
the clusters, the Tests panel with the association map and the "?" help window. It also exports figures as PNG (among
them, the individuals by category with the concentration ellipses).
"""
from __future__ import annotations

import os
import sys
import warnings
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
SUFFIX = {"pt_BR": "pt", "en": "en", "fr": "fr"}  # language -> suffix of the image files


def _neutral_copy(project: Path) -> Path:
    """Copies the example to a temporary folder, so that no personal path shows up in the screenshots."""
    import shutil
    import tempfile

    folder = Path(tempfile.mkdtemp(prefix="example_"))
    csv = project.with_name(project.name.replace(".acm.json", ".csv"))
    for file in (project, csv):
        shutil.copy2(file, folder / file.name)
    return folder / project.name


def _wait(app, window, times=4):
    for _ in range(times):
        window.wait()
        app.processEvents()


def capture(folder: Path, language: str):
    from PySide6.QtCore import QSettings
    from PySide6.QtWidgets import QApplication

    from modernmca.app.common import HelpWindow
    from modernmca.app.window import MainWindow, install_qt_translations
    from modernmca.example import example_path
    from modernmca.i18n import set_language

    app = QApplication.instance() or QApplication(sys.argv)
    app.setOrganizationName("ModernMCA-screenshots")
    QSettings().setValue("language", language)
    QSettings().remove("recent")  # the start screen comes out without file paths
    QSettings().remove("window")
    for key in QSettings().allKeys():
        if key.startswith("instructions/"):
            QSettings().remove(key)
    set_language(language)
    install_qt_translations(app, language)
    suffix = SUFFIX[language]
    j = MainWindow()
    j.confirm_on_close = False
    j.resize(1680, 1050)
    j.show()
    j.division.setSizes([500, 1180])
    j.right_split.setSizes([760, 250])
    app.processEvents()
    j.grab().save(str(folder / f"start_{suffix}.png"))
    j.open_project(_neutral_copy(example_path(language)))
    _wait(app, j)
    j.recompute()
    _wait(app, j)
    ids = [e["id"] for e in j.specs]

    def figure_tab(fid):
        j.figure_tabs.setCurrentIndex(ids.index(fid))
        _wait(app, j)

    def table_tab(name):
        for i in range(j.table_tabs.count()):
            if j.table_tabs.widget(i).objectName() == f"table_{name}":
                j.table_tabs.setCurrentIndex(i)

    j.panel_tabs.setCurrentIndex(2)  # Analysis
    figure_tab("categories_cloud")
    table_tab("categories")
    j.grab().save(str(folder / f"window_categories_{suffix}.png"))

    j.panel_tabs.setCurrentIndex(3)  # Clustering, with the typical individuals of each cluster labelled
    pc = j.clustering_panel
    pc.n_labels.setValue(3)
    pc.labels_mode.setCurrentIndex(pc.labels_mode.findData("typical"))
    j.recompute()
    _wait(app, j)
    figure_tab("individuals_cloud")
    _wait(app, j, 6)
    table_tab("hac_characterization")
    j.grab().save(str(folder / f"window_clusters_{suffix}.png"))

    j.panel_tabs.setCurrentIndex(5)  # Tests
    pt = j.tests_panel
    pt.var_a.setCurrentIndex(0)
    pt.var_b.setCurrentIndex(2)
    pt.test_pair()
    _wait(app, j, 4)
    pt.all_pairs()
    _wait(app, j, 6)
    ids = [e["id"] for e in j.specs]
    pt.tabs.setCurrentWidget(pt.tab_pairs)
    if "associations" in ids:
        figure_tab("associations")
    table_tab("associations")
    j.grab().save(str(folder / f"window_tests_{suffix}.png"))

    from modernmca.app.import_wizard import ImportWizard
    from modernmca.example import example_path as _ex

    csv = _neutral_copy(_ex(language)).with_suffix("").with_suffix(".csv")
    wizard = ImportWizard(csv)
    wizard.resize(980, 640)
    wizard.show()
    app.processEvents()
    wizard.grab().save(str(folder / f"wizard_{suffix}.png"))
    wizard.close()

    help = HelpWindow("V_Cramer", 0.41, j)
    help.resize(560, 520)
    help.show()
    app.processEvents()
    help.grab().save(str(folder / f"help_{suffix}.png"))
    help.close()
    QSettings().remove("recent")
    j.close()
    app.processEvents()


def export_figures(folder: Path, language: str):
    """README gallery: figures exported by the program (the same as "Export everything", at a lower resolution)."""
    from modernmca.analysis import Analysis
    from modernmca.example import _CULTURAL_EXTRA, example_path
    from modernmca.i18n import set_language
    from modernmca.project import Project

    set_language(language)
    suffix = SUFFIX[language]
    a = Analysis(Project.load(example_path(language))).run()
    specs = a.figure_specs() + [{"id": "subclouds", "kind": "subclouds", "ellipses": "concentration",
                                "variable": _CULTURAL_EXTRA[language]["age_group"]}]
    for spec in specs:
        if spec["id"] in ("categories_cloud", "individuals_cloud", "dendrogram", "associations", "subclouds"):
            fig = a.figure(spec).fig
            fig.savefig(folder / f"fig_{spec['id']}_{suffix}.png", dpi=90, bbox_inches="tight", facecolor="white")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    folder = Path(argv[0] if argv else "docs/img")
    folder.mkdir(parents=True, exist_ok=True)
    warnings.simplefilter("ignore")
    for language in SUFFIX:
        capture(folder, language)
        export_figures(folder, language)
    print("\n".join(sorted(str(p) for p in folder.glob("*.png"))))


if __name__ == "__main__":
    main()
