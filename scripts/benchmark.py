"""Measures how responsive the GUI is with the fictitious example (survey of cultural practices, 240 individuals).

    uv run python scripts/benchmark.py           # empty layout cache (worst case)
    uv run python scripts/benchmark.py --warm    # runs twice; measures the second run (layouts cached)

Measures: opening the project until the first figure shows up and until the labels are adjusted; changing a colour,
the label of a category and the number of clusters; switching tabs after the precomputation. "Longest freeze" is the
longest interval in which the GUI thread did not respond (a 10 ms timer measures the delays). Fictitious data only.
"""
from __future__ import annotations

import argparse
import os
import sys
import tempfile
import time
import warnings
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--warm", action="store_true", help="measure with the layouts already cached")
    args = parser.parse_args()
    warnings.simplefilter("ignore")
    from PySide6.QtCore import QCoreApplication, QElapsedTimer, QSettings, QTimer
    from PySide6.QtWidgets import QApplication

    app = QApplication(sys.argv)
    app.setOrganizationName("ModernMCA-medicao")
    folder = Path(tempfile.mkdtemp(prefix="modernmca-medicao-"))
    QSettings.setDefaultFormat(QSettings.IniFormat)
    QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, str(folder / "config"))
    from modernmca.app.window import MainWindow
    from modernmca.i18n import set_language
    from modernmca.viz import labels

    set_language("pt_BR")
    labels.set_cache_folder(folder / "cache")

    observed: list = []
    clock = QElapsedTimer()
    clock.start()
    hits = {"last": 0, "largest": 0}

    def match():
        now = clock.elapsed()
        hits["largest"] = max(hits["largest"], now - hits["last"] - 10)
        hits["last"] = now

    pulse = QTimer()
    pulse.setInterval(10)
    pulse.timeout.connect(match)
    pulse.start()

    def wait_until(condition, limit=120.0):
        start = time.perf_counter()
        while not condition():
            QCoreApplication.processEvents()
            time.sleep(0.002)
            if time.perf_counter() - start > limit:
                raise TimeoutError
        return time.perf_counter() - start

    def run(window):
        results = {}
        canvas_showed = observed
        hits["last"], hits["largest"] = clock.elapsed(), 0
        canvas_showed.clear()
        start = time.perf_counter()
        window.open_example(folder / "example")
        wait_until(lambda: len(canvas_showed) >= 1)
        results["1st figure visible"] = canvas_showed[0][0] - start
        wait_until(lambda: any(not p for _, p in canvas_showed))
        results["1st figure with adjusted labels"] = next(t for t, p in canvas_showed if not p) - start
        results["longest freeze while opening (s)"] = hits["largest"] / 1000

        def measure(label, change):
            canvas_showed.clear()
            hits["last"], hits["largest"] = clock.elapsed(), 0
            t0 = time.perf_counter()
            change()
            window.recompute()
            wait_until(lambda: any(not p for _, p in canvas_showed))
            results[label] = time.perf_counter() - t0
            results[f"longest freeze: {label} (s)"] = hits["largest"] / 1000

        cats = window.project.data["categories"]
        measure("change a colour", lambda: cats.setdefault("Renda_alta", {}).update(color="#aa0000"))
        measure("change the label of a category", lambda: cats.setdefault("Renda_alta", {}).update(label="Renda alta*"))
        measure("change the number of clusters", lambda: window.project.data["clustering"].update(k=3))
        # precomputation of the other tabs and tab switch
        wait_until(lambda: False if window._precompute_timer.isActive() else True)
        window.wait(120_000)
        QCoreApplication.processEvents()
        canvas_showed.clear()
        t0 = time.perf_counter()
        window.figure_tabs.setCurrentIndex(1)
        wait_until(lambda: any(not p for _, p in canvas_showed))
        results["switch tab (after the precomputation)"] = time.perf_counter() - t0
        return results

    from modernmca.app.canvas import FigureWidget

    observed.clear()
    canvas_showed = observed
    show = FigureWidget.show

    def observe(self, figure):
        canvas_showed.append((time.perf_counter(), figure.pending))
        return show(self, figure)

    FigureWidget.show = observe
    window = MainWindow()
    window.confirm_on_close = False
    window.resize(1400, 900)
    window.show()
    results = run(window)
    if args.warm:
        labels.clear_cache()  # empty memory; the disk cache stays, as when the app is reopened
        window.modified = False
        window.close()
        window = MainWindow()
        window.confirm_on_close = False
        window.resize(1400, 900)
        window.show()
        results = run(window)
    print(f"Fictitious example, {'layout cache on disk' if args.warm else 'empty cache'}:")
    for name, value in results.items():
        print(f"  {name:<52s} {value:6.2f} s")
    window.modified = False
    window.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
