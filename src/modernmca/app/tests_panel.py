"""Tests panel: association between two variables (or every pair), heat map, clusters × variables, circularity,
numeric supplementary variables and robustness. Everything runs in the background, with a progress bar, and the
results go into "Export everything"."""
from __future__ import annotations

import html
from itertools import combinations

import pandas as pd
from PySide6.QtCore import Signal
from PySide6.QtWidgets import QComboBox, QGridLayout, QHBoxLayout, QLabel, QPushButton, QTabWidget, QVBoxLayout, QWidget

from .. import help
from ..core import robustness, stattests
from ..i18n import tr
from .canvas import FigureWidget
from .common import HelpButton, Task, format_value, pandas_table, with_help

MEASURES = ("n", "chi2", "dof", "p_asymptotic", "p_permutation", "V_Cramer", "pct_expected_below_5")


class TestsPanel(QWidget):
    results_changed = Signal()

    def __init__(self, window):
        super().__init__()
        self.window = window
        self.last = None
        lay = QVBoxLayout(self)
        top = QHBoxLayout()
        self.var_a, self.var_b = QComboBox(), QComboBox()
        self.bt_pair = QPushButton(tr("ui.tests.test_pair"))
        self.bt_all = QPushButton(tr("ui.tests.all_pairs"))
        top.addWidget(self.var_a, 1)
        top.addWidget(QLabel("×"))
        top.addWidget(self.var_b, 1)
        lay.addLayout(top)
        top_buttons = QHBoxLayout()
        top_buttons.addWidget(self.bt_pair)
        top_buttons.addWidget(with_help(self.bt_all, "association_matrix"))
        top_buttons.addStretch(1)
        lay.addLayout(top_buttons)
        grid = QGridLayout()
        self.values: dict[str, QLabel] = {}
        for i, key in enumerate(MEASURES):
            t = help.text(key)
            grid.addWidget(QLabel(t["title"] if t else key), i, 0)
            label = QLabel("—")
            self.values[key] = label
            grid.addWidget(label, i, 1)
            grid.addWidget(HelpButton(key, value=lambda c=key: getattr(self.last, c, None)), i, 2)
        self.reading = QLabel()
        self.reading.setWordWrap(True)
        grid.addWidget(self.reading, len(MEASURES), 0, 1, 3)
        lay.addLayout(grid)

        self.tabs = QTabWidget()
        self.crosstab = pandas_table()
        self.tab_residuals = pandas_table()
        self.tab_pairs = pandas_table()
        self.mapping = FigureWidget()
        self.tab_cluster = pandas_table()
        self.tab_circ = pandas_table()
        self.tab_kw = pandas_table()
        self.tab_corr = pandas_table()
        self.tab_rob = pandas_table()
        for w, key in ((self.crosstab, "ui.tests.crosstab"), (self.tab_residuals, "ui.tests.residuals"),
                         (self.tab_pairs, "ui.tests.pairs"), (self.mapping, "ui.tests.map"),
                         (self.tab_cluster, "ui.tests.cluster"), (self.tab_circ, "ui.tests.circularity"),
                         (self.tab_kw, "ui.tests.kruskal"), (self.tab_corr, "ui.tests.correlations"),
                         (self.tab_rob, "ui.tests.robustness")):
            self.tabs.addTab(w, tr(key))
        lay.addWidget(self.tabs, 1)

        low = QGridLayout()  # two lines, to fit in a narrow panel
        self.bt_cluster = QPushButton(tr("ui.tests.run_cluster"))
        self.var_circ = QComboBox()
        self.bt_circ = QPushButton(tr("ui.tests.run_circularity"))
        self.bt_num = QPushButton(tr("ui.tests.run_numeric"))
        self.bt_rob = QPushButton(tr("ui.tests.run_robustness"))
        circ = QHBoxLayout()
        circ.setContentsMargins(0, 0, 0, 0)
        circ.addWidget(self.var_circ, 1)
        circ.addWidget(with_help(self.bt_circ, "circularity_test"))
        circ_box = QWidget()
        circ_box.setLayout(circ)
        low.addWidget(with_help(self.bt_cluster, "association_test"), 0, 0)
        low.addWidget(circ_box, 0, 1)
        low.addWidget(with_help(self.bt_num, "kruskal_test"), 1, 0)
        low.addWidget(with_help(self.bt_rob, "robustness_test"), 1, 1)
        lay.addLayout(low)
        self.bt_pair.clicked.connect(self.test_pair)
        self.bt_all.clicked.connect(self.all_pairs)
        self.bt_cluster.clicked.connect(self.cluster_x)
        self.bt_circ.clicked.connect(self.circularity)
        self.bt_num.clicked.connect(self.numeric)
        self.bt_rob.clicked.connect(self.robustness)

    # ------------------------------------------------------------------- state
    @property
    def analysis(self):
        return self.window.analysis

    def _params(self):
        t = self.window.project.data["tests"]
        return int(t["n_perm"]), int(t["seed"])

    def _data(self) -> pd.DataFrame:
        a = self.analysis
        V = a.variables().loc[a.model.row_index_]
        cols = a.variables_by_role("active") + a.variables_by_role("supplementary")
        data = V[cols].copy()
        if a.clusters is not None:
            data[tr("ui.tests.cluster_col")] = a.clusters.map(a.cluster_name)
        return data

    def update(self):
        """Called after each recomputation. The results stay on screen while they are valid (same data, roles and clusters:
        the analysis inherits them from the previous one); otherwise they are cleared."""
        enabled = self.analysis is not None
        for b in (self.bt_pair, self.bt_all, self.bt_cluster, self.bt_circ, self.bt_num, self.bt_rob):
            b.setEnabled(enabled)
        sig = self.analysis.signature("tests") if enabled else None
        if sig is None or sig != getattr(self, "_sig_pair", None):
            self.last = None
            for r in self.values.values():
                r.setText("—")
            self.reading.setText("")
            for t in (self.crosstab, self.tab_residuals):
                t.model().set_frame(pd.DataFrame())
        a = self.analysis
        for t, name, without in ((self.tab_pairs, "associations", "table"), (self.tab_cluster, "cluster_x", None),
                             (self.tab_circ, "circularity", None), (self.tab_kw, "kruskal", None),
                             (self.tab_corr, "correlations", None), (self.tab_rob, "robustness", None)):
            value = getattr(a, name, None) if enabled else None
            if value is None:
                t.model().set_frame(pd.DataFrame())
            else:
                t.model().set_frame(value.drop(columns=without) if without and without in value else value)
        if not enabled or a.associations is None:
            self.mapping.message("")
            if self.mapping.canvas is not None:
                self.mapping.frame.hide()
                self.mapping.bar.hide()
        if not enabled:
            return
        data = self._data()
        for combo in (self.var_a, self.var_b):
            current = combo.currentText()
            combo.clear()
            combo.addItems(list(map(str, data.columns)))
            if current in map(str, data.columns):
                combo.setCurrentText(current)
        if self.var_b.count() > 1 and self.var_b.currentIndex() == self.var_a.currentIndex():
            self.var_b.setCurrentIndex(1)
        self.var_circ.clear()
        self.var_circ.addItems(list(map(str, self.analysis.variables_by_role("active"))))
        self.bt_cluster.setEnabled(self.analysis.clusters is not None)
        self.bt_circ.setEnabled(self.analysis.clusters is not None)
        self.bt_num.setEnabled(bool(self.analysis.variables_by_role("numeric")))

    def _run(self, function, finish):
        """The tests run in their own queue (no matplotlib), so as not to hold up the drawing of the figures."""
        self.window.run(function, finish, tr("ui.tests.running"), pool=self.window.tests_pool)

    # ------------------------------------------------------------------- tests
    def test_pair(self):
        data = self._data()
        a, b = self.var_a.currentText(), self.var_b.currentText()
        if a == b:
            return
        n_perm, seed = self._params()
        self._run(lambda p: stattests.association(data[a], data[b], n_perm=n_perm, seed=seed,
                                                progress=lambda i, n: p("permutations", i, n)), self._show_pair)

    def _show_pair(self, r):
        self.last = r
        self._sig_pair = self.analysis.signature("tests") if self.analysis is not None else None
        for key, label in self.values.items():
            label.setText(format_value(getattr(r, key)))
        rows = [help.result_reading(k, getattr(r, k)) for k in ("p_permutation", "V_Cramer",
                                                                    "pct_expected_below_5")]
        self.reading.setText("<br>".join(html.escape(x) for x in rows if x))
        self.crosstab.model().set_frame(r.table)
        self.tab_residuals.model().set_frame(r.residuals.round(2))
        self.tabs.setCurrentWidget(self.crosstab)

    def all_pairs(self):
        data = self._data()
        actives = self.analysis.variables_by_role("active")
        pairs = list(combinations(data.columns, 2))
        n_perm, seed = self._params()
        threshold = float(self.window.project.data["tests"].get("redundancy_threshold", 0.7))

        a = self.analysis
        names = {v: e.get("name") for v, e in self.window.project.data["variables"].items() if e.get("name")}

        def task(p):
            warning_list: list = []
            tab = stattests.association_matrix(data, pairs, n_perm=n_perm, seed=seed, actives=actives, threshold=threshold,
                                            progress=lambda i, n: p("pairs", i, n), warning_list=warning_list)
            return tab, warning_list

        def finish(res):
            tab, warning_list = res
            a.associations = tab
            if a is not self.analysis:
                return
            self.tab_pairs.model().set_frame(tab.drop(columns="table"))
            self.tabs.setCurrentWidget(self.tab_pairs)
            self.window.show_warnings(warning_list)
            self.results_changed.emit()

            def mapping(_p):  # the figure goes to the figures queue (matplotlib is not thread-safe)
                from ..viz.associations import association_map

                return association_map(tab, names, language=a.figure_language())

            self.window.run(mapping, self._show_map, tr("ui.status.drawing"))

        self._run(task, finish)

    def _show_map(self, fig):
        self.mapping.show(fig)
        self.mapping.frame.show()
        self.mapping.bar.show()

    def cluster_x(self):
        a = self.analysis
        data = self._data()
        col = tr("ui.tests.cluster_col")
        n_perm, seed = self._params()

        def finish(tab):
            a.cluster_x = tab
            self.tab_cluster.model().set_frame(tab)
            self.tabs.setCurrentWidget(self.tab_cluster)
            self.results_changed.emit()

        self._run(lambda p: stattests.cluster_x_variables(data[col], data.drop(columns=col), n_perm=n_perm, seed=seed),
                    finish)

    def circularity(self):
        a = self.analysis
        var = self.var_circ.currentText()
        c = self.window.project.data["clustering"]
        n_perm, seed = self._params()
        X = a.variables().loc[a.model.row_index_, a.variables_by_role("active")]

        def task(p):
            return stattests.circularity_test(X, var, n_clusters=a.hac.n_clusters, n_axes=c.get("n_axes"),
                                              consolidate=c.get("consolidate", True), mca_params=a.mca_params(),
                                              n_perm=n_perm, seed=seed, clusters_with=a.raw_clusters,
                                              hac_method=a.hac_method())

        def finish(tab):
            tab = tab.assign(variable=var).set_index("variable", append=True)
            a.circularity = tab if a.circularity is None else pd.concat(
                [a.circularity.drop(index=var, level="variable", errors="ignore"), tab])
            self.tab_circ.model().set_frame(a.circularity)
            self.tabs.setCurrentWidget(self.tab_circ)
            self.results_changed.emit()

        self._run(task, finish)

    def numeric(self):
        a = self.analysis
        n_perm, seed = self._params()
        plane = a.cfg["analysis"]["plane"]

        def task(p):
            V = a.variables().loc[a.model.row_index_]
            coords = a.model.row_coordinates(max(plane) + 1)
            kw, corr = {}, []
            for var in a.variables_by_role("numeric"):
                if a.clusters is not None:
                    kw[var] = stattests.kruskal_wallis(a.clusters, V[var], n_perm=n_perm, seed=seed)
                corr.append(stattests.axis_correlations(coords, V[var], n_perm=n_perm, seed=seed)
                            .assign(variable=var).rename_axis("axis").set_index("variable", append=True))
            return (pd.DataFrame(kw).T.rename_axis("variable") if kw else None,
                    pd.concat(corr).swaplevel() if corr else None)

        def finish(res):
            a.kruskal, a.correlations = res
            self.tab_kw.model().set_frame(a.kruskal if a.kruskal is not None else pd.DataFrame())
            self.tab_corr.model().set_frame(a.correlations if a.correlations is not None else pd.DataFrame())
            self.tabs.setCurrentWidget(self.tab_corr)
            self.results_changed.emit()

        self._run(task, finish)

    def robustness(self):
        a = self.analysis
        c = a.cfg["clustering"]
        X = a.variables().loc[a.model.row_index_, a.variables_by_role("active")]

        def task(p):
            return robustness.drop_each_variable(
                X, a.mca_params(), clusters_ref=a.clusters, n_clusters=a.hac.n_clusters if a.hac else None,
                n_axes=c.get("n_axes"), consolidate=c.get("consolidate", True), reference=a.model,
                progress=lambda i, n: p("robustness", i, n), hac_method=a.hac_method())

        def finish(tab):
            a.robustness = tab
            self.tab_rob.model().set_frame(tab)
            self.tabs.setCurrentWidget(self.tab_rob)
            self.results_changed.emit()

        self._run(task, finish)
