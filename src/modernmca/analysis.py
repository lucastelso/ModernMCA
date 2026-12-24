"""Running a project: data → MCA → clustering → supplementary elements → tests → tables and figures.

Used by the command line (`modernmca generate`) and by the GUI. Each stage keeps its result in an attribute, and the
figures are made on demand (`figure(spec)`), from the project's list or the default list.

Recomputing by stages: `run(previous=...)` compares the signature of each stage (the parts of the project it depends
on) with that of the previous analysis and reuses the result when nothing changed. Changing a colour, a label or the
font does not redo the MCA, the clustering or the permutations of the weighted elements; the results of tests that
already ran also stay valid while the data, the roles and the clusters are the same.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import warnings
from collections.abc import Callable
from contextlib import contextmanager
from itertools import combinations

import numpy as np
import pandas as pd

from .core import hac as hac_mod
from .core import inputs, robustness, stattests, tables
from .core.mca import ModernMCA
from .core.messages import MCAError, MCAWarning, warn
from .i18n import current_language, language_of
from .project import Project

Progress = Callable[[str, int, int], None]


def table_signature(table: pd.DataFrame) -> str:
    """Hash of the content of a table (values, index and column names), for the signature of a stage."""
    digest = hashlib.sha256(json.dumps([str(c) for c in table.columns], ensure_ascii=False).encode())
    digest.update(pd.util.hash_pandas_object(table, index=True).to_numpy().tobytes())
    return digest.hexdigest()


def read_weights(source) -> pd.DataFrame:
    """Weights table (individuals × supplementary categories). In a file, the first column identifies the individuals;
    in a DataFrame, the index does."""
    if isinstance(source, pd.DataFrame):
        return source.rename(index=str, columns=str).apply(pd.to_numeric, errors="coerce")
    raw = inputs.read_table(source)
    raw = raw.set_index(raw.columns[0])
    return raw.apply(lambda s: pd.to_numeric(s.astype(str).str.replace(",", ".", regex=False), errors="coerce"))


class Analysis:
    """Results of a project. After `run()`: `model`, `clusters` (display numbering), `hac`, `sup_categorical`,
    `sup_weighted`, `individuals_sup`, and the tests (`associations`, `cluster_x`, `circularity`, `kruskal`,
    `correlations`, `robustness`).

    The data come from the files named in the project or, for an app that keeps its own data, from memory: `reading`
    (a DataFrame of individuals × variables identified by the index, or a `Reading`), `weights` (individuals ×
    supplementary categories) and `individuals` (supplementary individuals × variables). What is given in memory takes
    the place of the file. To reuse stages with `run(previous=...)`, pass the same `Reading` object to both analyses
    (`inputs.from_dataframe` makes one)."""

    def __init__(self, project: Project | dict, reading: "inputs.Reading | pd.DataFrame | None" = None,
                 weights: pd.DataFrame | None = None, individuals: pd.DataFrame | None = None):
        self.project = project if isinstance(project, Project) else Project(project)
        self.reading = inputs.from_dataframe(reading) if isinstance(reading, pd.DataFrame) else reading
        self.weights, self.individuals = weights, individuals
        self._data_in_memory = reading is not None
        self.warnings: list = list(self.reading.warnings) if self.reading is not None else []
        self.model: ModernMCA | None = None
        self.clusters = self.raw_clusters = self.hac = None
        self.sup_categorical = self.sup_weighted = self.individuals_sup = None
        self.associations = self.cluster_x = self.circularity = self.kruskal = self.correlations = None
        self.robustness = None
        self._previous: Analysis | None = None
        self._signatures: dict[str, str] = {}
        self._stage_warnings: dict[str, list] = {}
        self._raw_weighted = None
        self._base_tables = None

    # ------------------------------------------------------------------ data
    @property
    def cfg(self) -> dict:
        return self.project.data

    def load_data(self, reload: bool = False):
        if self.reading is None or (reload and not self._data_in_memory):
            d = self.cfg["data"]
            self.reading = inputs.load(self.project.data_path(), file_format=d["format"],
                                             id_column=d["id_column"], separator=d["separator"],
                                             position=d["position"], sheet=d["sheet"],
                                             grouping=d["grouping"])
            self.warnings += self.reading.warnings
        return self.reading

    def variables(self) -> pd.DataFrame:
        """The variables table with the project's recoding applied (the file does not change)."""
        V = self.load_data().variables
        mapping = self.cfg.get("recoding") or {}
        key = (id(V), self._signature(mapping))
        stored = getattr(self, "_recoded", None)
        if stored is None or stored[0] != key:
            self._recoded = (key, inputs.recode(V, mapping))
        return self._recoded[1]

    def variables_by_role(self, role: str) -> list[str]:
        V = self.load_data().variables
        return [v for v in V.columns if self.project.role(v) == role]

    def mca_params(self) -> dict:
        a = self.cfg["analysis"]
        actives = self.variables_by_role("active")
        passive = [c for c, e in self.cfg["categories"].items() if e.get("passive")]
        return dict(n_components=int(a["n_axes"]), correction=a["correction"], passive_categories=passive or None,
                    missing={v: self.project.variable(v).get("missing", "raise") for v in actives})

    # ------------------------------------------------------------------ running
    def run(self, statistical_tests: bool | None = None, progress: Progress | None = None,
                 previous: "Analysis | None" = None) -> "Analysis":
        """Runs every stage. The warnings of each stage end up in `self.warnings`. With `previous` (an analysis already run
        with the same data), the stages whose signature did not change are reused."""
        self._previous = previous if previous is not None and previous.reading is self.reading else None
        self._signatures, self._stage_warnings = {}, {}
        try:
            with warnings.catch_warnings(record=True) as log:
                warnings.simplefilter("always", MCAWarning)
                self._run(statistical_tests, progress)
        finally:
            self._previous = None
        new = [a for entries in self._stage_warnings.values() for a in entries]
        new += [w.message for w in log if isinstance(w.message, MCAWarning)]
        seen = {id(a) for a in self.warnings}
        for warning in new:
            if id(warning) not in seen:
                seen.add(id(warning))
                self.warnings.append(warning)
        return self

    # ------------------------------------------------------------------ stages
    @staticmethod
    def _signature(obj) -> str:
        return json.dumps(obj, sort_keys=True, default=str, ensure_ascii=False)

    def signature(self, stage: str) -> str | None:
        """Signature of a stage already run ('mca', 'hac', 'supplementary', 'weighted', 'individuals', 'tests', 'clusters',
        'tables'): it changes when any input of the stage changes."""
        return self._signatures.get(stage)

    def _reuse(self, stage: str, signature: str) -> bool:
        """Stores the signature of the stage; True if the previous analysis has the same one (its warnings are copied)."""
        self._signatures[stage] = signature
        prev = self._previous
        if prev is None or prev._signatures.get(stage) != signature:
            return False
        self._stage_warnings[stage] = list(prev._stage_warnings.get(stage, []))
        return True

    @contextmanager
    def _record(self, stage: str):
        """Stores the warnings issued inside the stage (to copy them when the stage is reused)."""
        with warnings.catch_warnings(record=True) as log:
            warnings.simplefilter("always", MCAWarning)
            yield
        self._stage_warnings[stage] = [w.message for w in log if isinstance(w.message, MCAWarning)]

    @staticmethod
    def _file(project, section: dict) -> dict:
        path = project.data_path(section)
        try:
            mtime = os.path.getmtime(path)
        except OSError:
            mtime = None
        return {"path": str(path), "sha256": section.get("sha256"), "mtime": mtime}

    def _stage(self, progress, name, i, n):
        if progress is not None:
            progress(name, i, n)

    def _run(self, statistical_tests, progress):
        V = self.variables()
        a, c = self.cfg["analysis"], self.cfg["clustering"]
        actives = self.variables_by_role("active")
        if len(actives) < 2:
            raise MCAError("error.few_variables", q=len(actives))
        prev = self._previous
        params = self.mca_params()
        sig_mca = self._signature({"reading": id(self.reading), "active": actives, "params": params,
                                    "orientation": a.get("orientation") or {}, "flip": a.get("flip") or [],
                                    "recoding": self.cfg.get("recoding") or {}})
        if self._reuse("mca", sig_mca):
            self.model = copy.copy(prev.model)  # the arrays do not change; new attributes (hac_) only go to the copy
            self.model.warnings_ = list(prev.model.warnings_)
        else:
            self._stage(progress, "mca", 0, 1)
            with self._record("mca"):
                self.model = ModernMCA(**params).fit(V[actives])
                if a.get("orientation"):
                    self.model.orient({int(k): (v[0], int(v[1])) for k, v in a["orientation"].items()})
                if a.get("flip"):
                    self.model.flip(a["flip"])
                self._warn_rare()
        plane = tuple(a["plane"])
        if max(plane) >= self.model.n_dims_:
            raise MCAError("error.nonexistent_axis", axis=max(plane) + 1, n=self.model.n_dims_)

        if c.get("active", True):
            method = self.hac_method()
            sig_hac = self._signature({"mca": sig_mca, "n_axes": c.get("n_axes"), "k": c.get("k"),
                                        "consolidate": c.get("consolidate", True), "method": method})
            if self._reuse("hac", sig_hac):
                self.raw_clusters, self.hac = prev.raw_clusters, prev.hac
                self.model.hac_, self.model.linkage_ = prev.hac, prev.hac.linkage
            else:
                self._stage(progress, "hac", 0, 1)
                with self._record("hac"):
                    n_axes = c.get("n_axes")
                    k = c.get("k")
                    options = dict(method=method, seed=int(self.cfg["tests"].get("seed", 42)))
                    tree = None
                    if not k:
                        self.model.hierarchical_clustering(2, n_axes, False, **options)
                        k = self.model.hac_.k_suggested
                        tree = self.model.hac_.linkage if method == "ward" else None  # the same tree
                    self.raw_clusters = self.model.hierarchical_clustering(
                        int(k), n_axes, c.get("consolidate", True), linkage=tree, **options)
                    self.hac = self.model.hac_
            renum = {str(k_): int(v) for k_, v in (c.get("renumber") or {}).items()}
            self.clusters = self.raw_clusters.map(lambda x: renum.get(str(x), int(x))).rename("cluster")
            if self.clusters.nunique() != self.raw_clusters.nunique():
                raise MCAError("error.renumber_clusters")
        self._signatures["clusters"] = self._signature({"hac": self._signatures.get("hac"),
                                                         "renumber": c.get("renumber") or {},
                                                         "names": c.get("names") or {}})

        n_plane = max(plane) + 1
        sup = self.variables_by_role("supplementary")
        if sup:
            if self._reuse("supplementary", self._signature({"mca": sig_mca, "sup": sup, "n": n_plane})):
                self.sup_categorical = prev.sup_categorical
            else:
                self._stage(progress, "supplementary", 0, 1)
                with self._record("supplementary"):
                    self.sup_categorical = self.model.project_supplementary_categorical(V[sup], n=n_plane)
        s = self.cfg["supplementary"]
        if s.get("weighted") or self.weights is not None:
            weighted = s.get("weighted") or {}
            source = (self._file(self.project, weighted) if self.weights is None
                      else {"table": table_signature(self.weights)})
            sig = self._signature({"mca": sig_mca, "file": source, "n": n_plane,
                                    "n_perm": int(s["n_perm"]), "seed": int(s["seed"])})
            if self._reuse("weighted", sig):
                self._raw_weighted = prev._raw_weighted
            else:
                with self._record("weighted"):
                    W = read_weights(self.project.data_path(weighted) if self.weights is None else self.weights)
                    if pd.api.types.is_integer_dtype(V.index):
                        W.index = W.index.astype(int)

                    def step(i, n):
                        self._stage(progress, "weighted", i, n)
                    self._raw_weighted = self.model.project_supplementary_weighted(
                        W, n=n_plane, n_perm=int(s["n_perm"]), seed=int(s["seed"]), progress=step)
            lbls = weighted.get("labels") or {}
            self.sup_weighted = self._raw_weighted.copy()
            self.sup_weighted.insert(0, "label", [lbls.get(str(i), str(i)) for i in self.sup_weighted.index])
        if s.get("individuals") or self.individuals is not None:
            source = (self._file(self.project, s["individuals"]) if self.individuals is None
                      else {"table": table_signature(self.individuals)})
            sig = self._signature({"mca": sig_mca, "file": source})
            if self._reuse("individuals", sig):
                self.individuals_sup = prev.individuals_sup
            else:
                with self._record("individuals"):
                    ind = (inputs.load(self.project.data_path(s["individuals"])) if self.individuals is None
                           else inputs.from_dataframe(self.individuals))
                    self.individuals_sup = self.model.transform(ind.variables)

        t = self.cfg["tests"]
        self._signatures["tests"] = self._signature({
            "mca": sig_mca, "sup": sup, "numeric": self.variables_by_role("numeric"),
            "n_perm": t.get("n_perm"), "seed": t.get("seed"), "threshold": t.get("redundancy_threshold")})
        if (t.get("active", True) if statistical_tests is None else statistical_tests):
            self._tests(V, actives, sup, progress)
        elif prev is not None:
            self._inherit_tests(prev, plane)

    RARE_THRESHOLD = 5.0
    #: above this number of individuals, the 'auto' clustering method uses the mixed one (Ward keeps N² distances)
    MIXED_THRESHOLD = 8000

    def hac_method(self) -> str:
        """'ward' or 'mixed', from the method chosen in the project ('auto': mixed above MIXED_THRESHOLD individuals)."""
        method = self.cfg["clustering"].get("method", "auto")
        if method == "auto":
            return "mixed" if self.model is not None and self.model.n_individuals_ > self.MIXED_THRESHOLD else "ward"
        return "mixed" if method == "mixed" else "ward"

    def rare_categories(self) -> list[str]:
        """Active (not passive) categories with fewer than 5% of the individuals."""
        m = self.model
        n = m.n_individuals_
        return [str(c) for c, k, active in zip(m.categories_, m.category_counts_, m.active_mask_)
                if active and 100 * k / n < self.RARE_THRESHOLD]

    def _warn_rare(self):
        rare = self.rare_categories()
        if rare:
            warn("warning.rare_categories", None, categories=rare, pct=f"{self.RARE_THRESHOLD:g}")

    def _inherit_tests(self, prev: "Analysis", plane):
        """Results of the tests that already ran in the previous analysis and are still valid."""
        if prev._signatures.get("tests") != self._signatures.get("tests"):
            return
        self.associations = prev.associations
        if (prev._signatures.get("clusters") == self._signatures.get("clusters")
                and tuple(prev.cfg["analysis"]["plane"]) == plane):
            for name in ("cluster_x", "circularity", "kruskal", "correlations", "robustness"):
                setattr(self, name, getattr(prev, name))

    def _tests(self, V, actives, sup, progress):
        t, c = self.cfg["tests"], self.cfg["clustering"]
        n_perm, seed = int(t["n_perm"]), int(t["seed"])
        variables = actives + sup
        pairs = list(combinations(variables, 2)) if t.get("pairs", "all") == "all" else \
            [tuple(p) for p in t["pairs"]]
        data = V.loc[self.model.row_index_]

        def step(name):
            return lambda i, n: self._stage(progress, name, i, n)

        self.associations = stattests.association_matrix(data, pairs, n_perm=n_perm, seed=seed, actives=actives,
                                                     threshold=float(t.get("redundancy_threshold", 0.7)),
                                                     progress=step("associations"))
        if self.clusters is not None and t.get("cluster", True):
            named = self.clusters.map(self.cluster_name).rename("cluster")
            self.cluster_x = stattests.cluster_x_variables(named, data[variables], n_perm=n_perm, seed=seed)
            circ = []
            for var in t.get("circularity") or []:
                r = stattests.circularity_test(
                    V.loc[self.model.row_index_, actives], var, n_clusters=self.hac.n_clusters,
                    n_axes=c.get("n_axes"), consolidate=c.get("consolidate", True),
                    mca_params=self.mca_params(), n_perm=n_perm, seed=seed, clusters_with=self.raw_clusters,
                    hac_method=self.hac_method())
                circ.append(r.assign(variable=var).set_index("variable", append=True))
            self.circularity = pd.concat(circ) if circ else None
        numeric = self.variables_by_role("numeric")
        if numeric:
            n_plane = max(self.cfg["analysis"]["plane"]) + 1
            coords = self.model.row_coordinates(n_plane)
            kw, corr = {}, []
            for var in numeric:
                x = V.loc[self.model.row_index_, var]
                if self.clusters is not None:
                    kw[var] = stattests.kruskal_wallis(self.clusters, x, n_perm=n_perm, seed=seed)
                corr.append(stattests.axis_correlations(coords, x, n_perm=n_perm, seed=seed)
                            .assign(variable=var).rename_axis("axis").set_index("variable", append=True))
            self.kruskal = pd.DataFrame(kw).T.rename_axis("variable") if kw else None
            self.correlations = pd.concat(corr).swaplevel() if corr else None
        if t.get("robustness", True) and len(actives) > 2:
            self.robustness = robustness.drop_each_variable(
                V.loc[self.model.row_index_, actives], self.mca_params(), clusters_ref=self.clusters,
                n_clusters=self.hac.n_clusters if self.hac else None, n_axes=c.get("n_axes"),
                consolidate=c.get("consolidate", True), reference=self.model, progress=step("robustness"),
                hac_method=self.hac_method())

    # ----------------------------------------------------------------- clusters
    def cluster_name(self, c) -> str:
        names = self.cfg["clustering"].get("names") or {}
        return names.get(str(c)) or names.get(c) or str(c)

    def cluster_names(self) -> dict:
        if self.clusters is None:
            return {}
        return {int(c): self.cluster_name(c) for c in sorted(self.clusters.unique())}

    # ------------------------------------------------------------------- tables
    def tables(self) -> dict[str, pd.DataFrame]:
        """Every result table, by stable identifier."""
        return {**self.base_tables(), **self.test_tables()}

    def test_tables(self) -> dict[str, pd.DataFrame]:
        """The tables of the statistical tests that already ran (no computation: the results are in the attributes)."""
        return {name: getattr(self, name) for name in ("associations", "cluster_x", "circularity", "kruskal",
                                                       "correlations", "robustness") if getattr(self, name) is not None}

    def base_tables(self) -> dict[str, pd.DataFrame]:
        """The MCA, supplementary and clustering tables (the ones that need computing; the GUI makes them in the
        background). Kept: they are redone only when an input changes (stages, labels, cluster names or plane)."""
        sig = self._signature({k: v for k, v in self._signatures.items() if k != "tables"}
                               | {"labels": self.project.labels(), "plane": self.cfg["analysis"]["plane"],
                                  "weighted": (self.cfg["supplementary"].get("weighted") or {}).get("labels")})
        if self._base_tables is not None and self._base_tables[0] == sig:
            return self._base_tables[1]
        tabs = self._compute_base_tables()
        self._base_tables = (sig, tabs)
        return tabs

    def inherit_tables(self, previous: "Analysis | None"):
        """Reuses the tables already computed by another analysis, if the inputs are the same."""
        if previous is not None and previous._base_tables is not None and self._base_tables is None:
            self._base_tables = previous._base_tables

    def _compute_base_tables(self) -> dict[str, pd.DataFrame]:
        m = self.model
        n = max(max(self.cfg["analysis"]["plane"]) + 1, 2)
        lbls = self.project.labels()
        V = self.variables()
        out = {
            "eigenvalues": tables.table_eigenvalues(m),
            "categories": tables.table_categories(m, n, lbls),
            "above_mean": tables.table_above_mean(m, tuple(self.cfg["analysis"]["plane"]), lbls),
            "variables": tables.table_variables(m, n),
            "individuals": tables.table_individuals(m, n),
        }
        if self.sup_categorical is not None:
            out["supplementary_categorical"] = self.sup_categorical.assign(
                label=[lbls.get(i, i) for i in self.sup_categorical.index])
        if self.sup_weighted is not None:
            out["supplementary_weighted"] = self.sup_weighted
        if self.individuals_sup is not None:
            out["supplementary_individuals"] = self.individuals_sup
        if self.clusters is not None:
            names = self.cluster_names()
            out["hac_clusters"] = tables.table_clusters(self.clusters, names)
            out["hac_merges"] = tables.table_merges(self.hac)
            out["hac_summary"] = self.hac.summary().to_frame()
            named = self.clusters.map(self.cluster_name)
            actives = self.variables_by_role("active")
            sup = self.variables_by_role("supplementary")
            out["hac_characterization"] = hac_mod.characterize_clusters(
                named, V.loc[m.row_index_, actives], V.loc[m.row_index_, sup] if sup else None, lbls)
            F = pd.DataFrame(m.F_[:, : self.hac.n_axes], index=m.row_index_)
            out["hac_typical"] = hac_mod.typical_and_atypical(F, named, m.row_coordinates(2))
            out["hac_profile"] = hac_mod.cluster_profiles(named, V.loc[m.row_index_, actives + sup])
        return out

    # ------------------------------------------------------------------ figures
    def figure_language(self) -> str:
        return language_of(self.cfg["figures"].get("language") or current_language())

    def common_limits(self):
        f = self.cfg["figures"].get("common_limits") or {}
        margins = list(f.get("margins", [0.09, 0.18, 0.09, 0.09]))
        plane = tuple(self.cfg["analysis"]["plane"])
        coords = self.model.row_coordinates(max(plane) + 1)
        if f.get("relative", True):
            ax, ay = np.ptp(coords.iloc[:, plane[0]]), np.ptp(coords.iloc[:, plane[1]])
            margins = [margins[0] * ax, margins[1] * ax, margins[2] * ay, margins[3] * ay]
        from .viz.individuals import common_limits

        return common_limits(coords, plane, margins)

    def figure_specs(self, with_hidden: bool = False) -> list[dict]:
        """The project's figures (`figures.list`) or the default list, plus the added ones (`figures.extras`), without the
        hidden ones (`figures.hidden`), with the options of each figure (`figures.options`)."""
        f = self.cfg["figures"]
        options = f.get("options") or {}
        hidden = set(f.get("hidden") or [])
        base = self._base_specs() + [dict(e) for e in (f.get("extras") or [])]
        return [{**e, **options.get(e["id"], {})} for e in base if with_hidden or e["id"] not in hidden]

    def category_order(self, variable: str) -> list[str]:
        """Order of the categories of a variable for the trajectories: the one chosen in the project or the natural order."""
        chosen = (self.cfg["figures"].get("orders") or {}).get(variable)
        present = [str(v) for v in (self.model.levels_.get(variable) or [])] if self.model is not None else []
        if chosen:
            return [str(v) for v in chosen if str(v) in present] + [v for v in present
                                                                          if v not in map(str, chosen)]
        return present

    def bootstrap(self, plane) -> dict:
        """Replicas of the partial bootstrap of the categories in the plane (kept while the MCA and the plane do not
        change)."""
        from .core.ellipses import bootstrap_categories

        b = self.cfg["figures"].get("bootstrap") or {}
        n, seed = int(b.get("replicas", 500)), int(b.get("seed", 42))
        key = (self._signatures.get("mca"), tuple(plane), n, seed)
        stored = getattr(self, "_bootstrap", None)
        if stored is None or stored[0] != key:
            self._bootstrap = (key, bootstrap_categories(self.model, tuple(plane), n, seed))
        return self._bootstrap[1]

    def _base_specs(self) -> list[dict]:
        entries = self.cfg["figures"].get("list")
        if entries:
            return [dict(e) for e in entries]
        has_sup = self.sup_categorical is not None or self.sup_weighted is not None
        esp = [{"id": "categories_cloud", "kind": "categories", "supplementary": has_sup}]
        if has_sup:
            esp.append({"id": "active_categories_cloud", "kind": "categories", "supplementary": False})
        esp.append({"id": "individuals_cloud", "kind": "individuals", "contours": True, "limits": "common"})
        if self.sup_weighted is not None:
            esp.append({"id": "supplementary_individuals", "kind": "individuals", "contours": True,
                        "supplementary": True})
        if self.clusters is not None:
            esp += [{"id": f"cluster_highlight_{c}", "kind": "individuals", "highlight": c, "limits": "common"}
                    for c in sorted(self.clusters.unique())]
            esp += [{"id": "dendrogram", "kind": "dendrogram"}, {"id": "jumps", "kind": "jumps"}]
        esp.append({"id": "eigenvalues", "kind": "eigenvalues"})
        if self.associations is not None and len(self.associations):
            esp.append({"id": "associations", "kind": "associations"})
        return esp

    # ------------------------------------------------------------------ individual labels
    def individuals_config(self) -> dict:
        from .project import default

        return {**default()["figures"]["individuals"], **(self.cfg["figures"].get("individuals") or {})}

    def label_columns(self) -> list[str]:
        """Columns of the file that can give the label text of the individuals (besides the identifier)."""
        return [str(c) for c in self.reading.variables.columns] if self.reading is not None else []

    def individual_texts(self) -> dict:
        """Label text of each individual: the identifier or the value of the chosen column (empty → identifier)."""
        column = self.individuals_config().get("column")
        index = self.model.row_index_
        if not column or self.reading is None or column not in self.reading.variables.columns:
            return {i: str(i) for i in index}
        values = self.reading.variables[column].reindex(index)
        return {i: (str(v) if pd.notna(v) and str(v).strip() else str(i)) for i, v in zip(index, values)}

    def _individual_labels(self, spec: dict) -> set:
        """Individuals labelled in a figure of individuals, by the mode of the figure (`spec["labels"]`) or of the panel.

        Modes: 'auto' (all of them up to 200 individuals), 'all', 'none', 'focus' (only the highlighted cluster, in
        the focus figures; in the others, like 'auto'), 'typical' and 'borderline' (the N closest to the centre of
        their own cluster, or with the largest own/nearest ratio), 'contribution' (the N with the largest
        contribution or cos² in the plane) and 'chosen' (none besides the forced ones). After the mode, the forced
        labels of each individual apply."""
        from .viz.individuals import LABEL_LIMIT

        cfg = self.individuals_config()
        mode = spec.get("labels", cfg["labels"])
        mode = {True: "all", False: "none", None: "auto"}.get(mode, mode) if not isinstance(mode, str) else mode
        n = max(1, int(spec.get("n_labels", cfg.get("n") or 5)))
        m = self.model
        index = m.row_index_
        plane = tuple(spec.get("plane", self.cfg["analysis"]["plane"]))
        highlight = spec.get("highlight")
        if mode == "focus" and highlight is None:
            mode = "auto"
        if mode == "auto":
            sel = set(index) if len(index) <= LABEL_LIMIT else set()
        elif mode == "all":
            sel = set(index)
        elif mode == "focus":
            sel = set(self.clusters.index[self.clusters == highlight]) if self.clusters is not None else set()
        elif mode in ("typical", "borderline"):
            sel = self._typical_or_borderline(mode, n)
        elif mode == "contribution":
            x, y = plane
            k = max(plane) + 1
            lam = m.eigenvalues_raw_
            if cfg.get("measure") == "cos2":
                cos2 = m.row_cos2(k)
                value = cos2.iloc[:, x] + cos2.iloc[:, y]
            else:
                ctr = m.row_contributions(k)
                value = (ctr.iloc[:, x] * lam[x] + ctr.iloc[:, y] * lam[y]) / (lam[x] + lam[y])
            sel = set(value.fillna(-np.inf).sort_values(ascending=False, kind="stable").index[:n])
        else:  # 'none', 'chosen'
            sel = set()
        by_text = {str(i): i for i in index}
        for key, force in (cfg.get("force") or {}).items():
            ind = by_text.get(str(key))
            if ind is None:
                continue
            if force == "show":
                sel.add(ind)
            elif force == "hide":
                sel.discard(ind)
        return sel

    def _typical_or_borderline(self, mode: str, n: int) -> set:
        m = self.model
        if self.clusters is not None and self.hac is not None:
            F = pd.DataFrame(m.F_[:, : self.hac.n_axes], index=m.row_index_)
            tab = hac_mod.typical_and_atypical(F, self.clusters)
            if self.clusters.nunique() > 1:
                col, ascending = ("dist_own_center", True) if mode == "typical" else ("ratio", False)
                ordered = tab.sort_values(col, ascending=ascending, kind="stable")
                return set(ordered.groupby("cluster", sort=False).head(n).index)
        F = m.F_[:, : m.n_interpretable_axes()]
        dist = pd.Series(np.sqrt(((F - F.mean(axis=0)) ** 2).sum(axis=1)), index=m.row_index_)
        return set(dist.sort_values(ascending=mode == "typical", kind="stable").index[:n])

    def _supplementary_categories(self, requested) -> pd.DataFrame | None:
        if not requested:
            return None
        fonts = ["categorical", "weighted"] if requested is True else list(requested)
        parts = []
        lbls = self.project.labels()
        if "categorical" in fonts and self.sup_categorical is not None:
            parts.append(self.sup_categorical.assign(label=[lbls.get(i, i) for i in self.sup_categorical.index]))
        if "weighted" in fonts and self.sup_weighted is not None:
            prefix = (self.cfg["supplementary"]["weighted"] or {}).get("label_prefix") or ""
            parts.append(self.sup_weighted.assign(label=prefix + self.sup_weighted["label"].astype(str)))
        return pd.concat(parts) if parts else None

    def _supplementary_legend(self) -> str | None:
        weighted = self.cfg["supplementary"].get("weighted") or {}
        return self.cfg["figures"].get("supplementary_legend") or weighted.get("legend")

    def figure(self, spec: dict, adjust: bool | None = None, progressive: bool = False):
        """Makes a figure (`MCAFigure`) from the specification. With `progressive`, the label adjustment only uses the
        stored layout; if there is none, the figure comes out with `pending` = True (the GUI adjusts it later)."""
        from .viz import associations as viz_assoc
        from .viz import eigenvalues as viz_auto
        from .viz import hac as viz_hac
        from .viz.categories import cloud_categories
        from .viz.individuals import cloud_individuals

        f, a = self.cfg["figures"], self.cfg["analysis"]
        if adjust is None:
            adjust = spec.get("adjust_labels", f.get("adjust_labels", True))
        if adjust and progressive:
            adjust = "cache"
        common = dict(language=self.figure_language(), font=f.get("font", "DejaVu Serif"),
                     font_size=f.get("font_size", 12))
        plane = tuple(spec.get("plane", a["plane"]))
        kind = spec["kind"]
        figsize = tuple(spec["figsize"]) if spec.get("figsize") else None
        offset = self.project.offsets(spec["id"])
        if kind == "subclouds":
            from .viz.subclouds import cloud_by_variable

            var = spec.get("variable")
            V = self.variables()
            if var not in V.columns:
                raise MCAError("error.figure_variable", variable=var)
            name = (self.cfg["variables"].get(var) or {}).get("name") or var
            return cloud_by_variable(
                self.model, V[var], plane, variable_name=name, labels=self.project.labels(),
                ellipses=spec.get("ellipses", "concentration"), preset=f.get("preset", "dissertation"),
                figsize=figsize or (13, 11), offsets=offset, adjust=adjust, title=spec.get("title"),
                **common)
        if kind == "categories":
            cats = self.cfg["categories"]
            styles = {c: {k: e.get(k) for k in ("marker", "color", "size")} for c, e in cats.items()}
            force = {c: e["label_mode"] for c, e in cats.items() if e.get("label_mode") in ("show", "hide")}
            trajectories = {v: self.category_order(v) for v in spec.get("trajectories") or []}
            replicas = self.bootstrap(plane) if spec.get("bootstrap") else None
            return cloud_categories(
                self.model, plane, labels=self.project.labels(), groups=self.project.groups(),
                preset=f.get("preset", "dissertation"), category_styles=styles,
                criterion=spec.get("criterion", a["label_criterion"]),
                criterion_value=spec.get("criterion_value", a.get("criterion_value")),
                below=spec.get("below", a.get("below_criterion", "fade")), force=force,
                supplementary=self._supplementary_categories(spec.get("supplementary")),
                supplementary_label=self._supplementary_legend(),
                show_individuals=spec.get("show_individuals", False),
                show_passive=spec.get("show_passive", False), title=spec.get("title"),
                legend_title=f.get("legend_title"), figsize=figsize or (14, 12), offsets=offset,
                adjust=adjust, trajectories=trajectories, bootstrap_ellipses=replicas, **common)
        if kind == "individuals":
            limits = spec.get("limits")
            if limits == "common":
                limits = self.common_limits()
            sup = self.sup_weighted if spec.get("supplementary") else None
            use_clusters = spec.get("clusters", True) and self.clusters is not None
            ind = self.individuals_config()
            return cloud_individuals(
                self.model, plane, clusters=self.clusters if use_clusters else None,
                cluster_names=self.cluster_names(), contours=spec.get("contours", False) and use_clusters,
                highlight=spec.get("highlight"), limits=limits, supplementary=sup,
                supplementary_label=self._supplementary_legend(), labels=self._individual_labels(spec),
                texts=self.individual_texts(), label_size=float(ind.get("size") or 10),
                label_other=bool(ind.get("other_clusters", True)),
                new=self.individuals_sup if spec.get("new", True) else None,
                figsize=figsize or (13, 11), offsets=offset, adjust=adjust, title=spec.get("title"),
                **common)
        if kind == "dendrogram":
            leaves = spec.get("leaves", self.individuals_config().get("leaves", 60))
            if self.hac.mixed:  # the leaves are the k-means groups
                names = [f"G{g + 1} ({n})" for g, n in enumerate(self.hac.group_sizes)]
            else:
                texts = self.individual_texts()
                names = [texts[i] for i in self.hac.clusters.index]
            return viz_hac.dendrogram(self.hac, self.hac.n_clusters, names=names, max_leaves=int(leaves or 0),
                                       **common)
        if kind == "jumps":
            return viz_hac.jumps_plot(self.hac, **common)
        if kind == "eigenvalues":
            return viz_auto.eigenvalue_plot(self.model, **common)
        if kind == "associations":
            if self.associations is None or not len(self.associations):
                raise MCAError("error.no_associations")
            names = {v: e.get("name") for v, e in self.cfg["variables"].items() if e.get("name")}
            return viz_assoc.association_map(self.associations, names, **common)
        raise MCAError("error.figure_kind", kind=kind)

    def interactive_map(self):
        from .viz.interactive import interactive_map

        return interactive_map(self.model, tuple(self.cfg["analysis"]["plane"]), labels=self.project.labels(),
                               groups=self.project.groups(), preset=self.cfg["figures"].get("preset", "dissertation"),
                               supplementary=self._supplementary_categories(True), clusters=self.clusters,
                               cluster_names=self.cluster_names(), language=self.figure_language(),
                               category_styles=self.cfg["categories"])
