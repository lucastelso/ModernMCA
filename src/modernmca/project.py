"""Project file `.acm.json` (versioned schema).

It keeps everything needed to redo the analysis and the figures: the relative path and SHA-256 of the data, how the
data are read, the roles of the variables, the settings of each category, the MCA and clustering parameters, the
supplementary elements, the tests, the figures and the manual label offsets.

Schema 2 (0.4.0 on) uses English keys and values. Schema 1 files (0.1.0 to 0.3.x, Portuguese keys) are translated by
`migrate_v1` when they are opened and saved back in schema 2.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import re
from pathlib import Path

from .core.messages import MCAError, warn

SCHEMA = 2
EXTENSION = ".acm.json"
ROLES = ("active", "supplementary", "numeric", "ignored")


def default() -> dict:
    """Empty project, with the default values of each section."""
    return {
        "schema": SCHEMA,
        "data": {"path": None, "sha256": None, "format": "auto", "id_column": "auto", "separator": "auto",
                  "position": "auto", "sheet": 0, "grouping": None},
        # variable -> {"role": active|supplementary|numeric|ignored, "name", "group", "missing"}
        "variables": {},
        # variable -> {original value: new value} (merge, rename; empty = missing). The file does not change.
        "recoding": {},
        # category -> {"label", "passive", "marker", "color", "size", "label_mode": auto|show|hide}
        "categories": {},
        "analysis": {"correction": "greenacre", "n_axes": 5, "plane": [0, 1], "orientation": {}, "flip": [],
                    "label_criterion": "contrib_axes", "criterion_value": None, "below_criterion": "fade"},
        "clustering": {"active": True, "n_axes": None, "consolidate": True, "k": None, "renumber": {},
                          "names": {}, "contours": True, "method": "auto"},
        # weighted: {"path", "sha256", "labels": {column: label}, "label_prefix", "legend"}
        # individuals: {"path", "sha256"}
        "supplementary": {"weighted": None, "individuals": None, "n_perm": 10_000, "seed": 42},
        "tests": {"active": True, "n_perm": 10_000, "seed": 42, "pairs": "all", "cluster": True,
                   "circularity": [], "robustness": True, "redundancy_threshold": 0.7},
        "figures": {"preset": "dissertation", "font": "DejaVu Serif", "font_size": 12, "language": None,
                    "legend_title": None, "supplementary_legend": None, "adjust_labels": True,
                    "common_limits": {"margins": [0.09, 0.18, 0.09, 0.09], "relative": True}, "list": None,
                    # individual labels in the figures of individuals and in the dendrogram (default of every figure)
                    "individuals": {"labels": "auto", "n": 5, "measure": "contribution", "column": None,
                                   "size": 10, "other_clusters": True, "force": {}, "leaves": 60},
                    # figure id -> options that apply to it only (e.g. {"labels": "all"})
                    "options": {},
                    # figures added by the user (full specifications) and ids of the hidden figures
                    "extras": [], "hidden": [],
                    # variable -> order of the categories (trajectories of ordinal variables)
                    "orders": {},
                    "bootstrap": {"replicas": 500, "seed": 42}},
        # figure -> {element: [dx, dy]}
        "offsets": {},
    }


def _merge(base: dict, new: dict) -> dict:
    for k, v in new.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict) and k not in ("variables", "categories",
                                                                                "offsets", "orientation",
                                                                                "renumber", "names", "labels",
                                                                                "force", "options", "orders"):
            _merge(base[k], v)
        else:
            base[k] = v
    return base


def sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


# ---------------------------------------------------------------------------------------------------------------------
# Schema 1 (Portuguese keys and values, versions 0.1.0 to 0.3.x)

V1_KEYS = {
    "esquema": "schema", "dados": "data", "caminho": "path", "formato": "format", "coluna_id": "id_column",
    "separador": "separator", "posicao": "position", "planilha": "sheet", "agrupamento": "grouping",
    "variaveis": "variables", "papel": "role", "nome": "name", "grupo": "group", "faltantes": "missing",
    "recodificacao": "recoding", "categorias": "categories", "rotulo": "label", "passiva": "passive",
    "marcador": "marker", "cor": "color", "tamanho": "size", "modo_rotulo": "label_mode", "analise": "analysis",
    "correcao": "correction", "n_eixos": "n_axes", "plano": "plane", "orientacao": "orientation", "inverter": "flip",
    "criterio_rotulos": "label_criterion", "valor_criterio": "criterion_value", "abaixo_criterio": "below_criterion",
    "classificacao": "clustering", "ativa": "active", "consolidar": "consolidate", "renumerar": "renumber",
    "nomes": "names", "contornos": "contours", "metodo": "method", "suplementares": "supplementary",
    "ponderados": "weighted", "individuos": "individuals", "rotulos": "labels", "prefixo_rotulo": "label_prefix",
    "legenda": "legend", "testes": "tests", "ativo": "active", "pares": "pairs", "classe": "cluster",
    "circularidade": "circularity", "robustez": "robustness", "limiar_redundancia": "redundancy_threshold",
    "figuras": "figures", "fonte": "font", "tamanho_fonte": "font_size", "idioma": "language",
    "titulo_legenda": "legend_title", "legenda_suplementares": "supplementary_legend",
    "ajustar_rotulos": "adjust_labels", "limites_comuns": "common_limits", "margens": "margins",
    "relativas": "relative", "lista": "list", "medida": "measure", "coluna": "column",
    "outras_classes": "other_clusters", "forcar": "force", "folhas": "leaves", "opcoes": "options",
    "ocultas": "hidden", "ordens": "orders", "deslocamentos": "offsets", "tipo": "kind", "destacar": "highlight",
    "limites": "limits", "variavel": "variable", "elipses": "ellipses", "trajetorias": "trajectories",
    "novos": "new", "titulo": "title", "mostrar_individuos": "show_individuals", "mostrar_passivas": "show_passive",
    "n_rotulos": "n_labels",
}
_V1_LABEL_MODES = {"mostrar": "show", "esconder": "hide"}
_V1_INDIVIDUAL_LABELS = {"todos": "all", "nenhum": "none", "foco": "focus", "tipicos": "typical",
                         "fronteira": "borderline", "contribuicao": "contribution", "escolhidos": "chosen"}
V1_VALUES = {  # new key -> {old value: new value}
    "role": {"ativa": "active", "suplementar": "supplementary", "numerica": "numeric", "ignorada": "ignored"},
    "format": {"variaveis": "variables", "disjuntiva": "disjunctive"},
    "position": {"primeiro": "first", "ultimo": "last", "validar": "validate"},
    "label_mode": _V1_LABEL_MODES,
    "label_criterion": {"contrib_eixos": "contrib_axes", "contrib_plano": "contrib_plane", "vteste": "vtest",
                        "todas": "all", "nenhuma": "none"},
    "below_criterion": {"esmaecer": "fade", "ocultar": "hide"},
    "method": {"mista": "mixed"},
    "pairs": {"todos": "all"},
    "preset": {"dissertacao": "dissertation", "cinza": "gray"},
    "labels": _V1_INDIVIDUAL_LABELS,
    "measure": {"contribuicao": "contribution"},
    "kind": {"categorias": "categories", "individuos": "individuals", "subnuvens": "subclouds",
             "dendrograma": "dendrogram", "saltos": "jumps", "autovalores": "eigenvalues",
             "associacoes": "associations"},
    "limits": {"comuns": "common"},
    "ellipses": {"ambas": "both", "concentracao": "concentration", "confianca": "confidence", "nenhuma": "none"},
    "correction": {"bruta": "none"},
    "supplementary": {"ponderados": "weighted", "categoricas": "categorical"},
}
V1_FIGURE_IDS = {"nuvem_categorias": "categories_cloud", "nuvem_categorias_ativas": "active_categories_cloud",
                 "nuvem_individuos": "individuals_cloud", "individuos_suplementares": "supplementary_individuals",
                 "dendrograma": "dendrogram", "saltos": "jumps", "autovalores": "eigenvalues",
                 "associacoes": "associations"}
# values kept as they are: user content (names, labels, paths, colours, chosen categories...)
_V1_VERBATIM = {"path", "sha256", "id_column", "separator", "grouping", "name", "group", "missing", "recoding",
                "label", "color", "size", "orientation", "flip", "criterion_value", "renumber", "names",
                "label_prefix", "legend", "circularity", "font", "language", "legend_title", "supplementary_legend",
                "margins", "column", "orders", "highlight", "variable", "trajectories", "title", "figsize", "plane"}


def is_v1(raw: dict) -> bool:
    """A schema 1 file (Portuguese keys)."""
    return "esquema" in raw or ("schema" not in raw and bool({"dados", "variaveis", "figuras"} & set(raw)))


def _figure_id_v1(fid):
    if not isinstance(fid, str):
        return fid
    m = re.fullmatch(r"destaque_classe_(.+)", fid)
    return f"cluster_highlight_{m.group(1)}" if m else V1_FIGURE_IDS.get(fid, fid)


def _settings_v1(d: dict) -> dict:
    return {V1_KEYS.get(k, k): _value_v1(V1_KEYS.get(k, k), v) for k, v in d.items()}


def _spec_v1(spec):
    return _settings_v1(spec) if isinstance(spec, dict) else spec


def _value_v1(key: str, v):
    if v is None or key in _V1_VERBATIM:
        return v
    if key in ("variables", "categories"):  # {variable or category: settings}
        return {name: _settings_v1(s) if isinstance(s, dict) else s for name, s in v.items()}
    if key == "labels" and isinstance(v, dict):  # weighted supplementary: {column: label}
        return v
    if key == "force":  # {individual: show|hide}
        return {ind: _V1_LABEL_MODES.get(m, m) for ind, m in v.items()}
    if key == "options":  # {figure id: options}
        return {_figure_id_v1(f): _settings_v1(o) for f, o in v.items()}
    if key == "hidden":
        return [_figure_id_v1(f) for f in v]
    if key in ("list", "extras"):
        return [_spec_v1(s) for s in v]
    if key == "offsets":  # {figure id: {element: [dx, dy]}}
        return {_figure_id_v1(f): {re.sub(r"^novo:", "new:", e): xy for e, xy in els.items()}
                for f, els in v.items()}
    if key == "id":
        return _figure_id_v1(v)
    if key == "marker" and isinstance(v, str):
        return v.replace("_vazado", "_hollow")
    if isinstance(v, list) and key == "supplementary":
        return [V1_VALUES["supplementary"].get(x, x) for x in v]
    if isinstance(v, dict):
        return _settings_v1(v)
    if isinstance(v, str) and key in V1_VALUES:
        return V1_VALUES[key].get(v, v)
    return v


def migrate_v1(raw: dict) -> dict:
    """A schema 1 project (Portuguese keys and values) translated to the current schema."""
    out = _settings_v1(raw)
    out["schema"] = SCHEMA
    return out


class Project:
    """Full settings of an analysis. `data` is the dictionary of the file; `path`, where it is saved."""

    def __init__(self, data: dict | None = None, path=None):
        self.data = _merge(default(), copy.deepcopy(data or {}))
        self.path = Path(path) if path else None
        self.warnings: list = []

    # --------------------------------------------------------------------- file
    @classmethod
    def load(cls, path) -> "Project":
        path = Path(path)
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
        if is_v1(raw):
            raw = migrate_v1(raw)
        schema = raw.get("schema", 0)
        if schema > SCHEMA:
            raise MCAError("error.project_schema", version=schema, supported=SCHEMA)
        project = cls(raw, path)
        project.check_files()
        return project

    def save(self, path=None) -> Path:
        """Writes the project; the data paths are made relative to the folder of the new file."""
        dest = Path(path) if path else self.path
        if dest is None:
            raise MCAError("error.project_no_path")
        output = copy.deepcopy(self.data)
        for section in self._file_sections(output):
            if section.get("path"):
                absolute = self._absolute(section["path"])
                # always with "/": a project saved on Windows opens on Linux and vice versa
                section["path"] = Path(os.path.relpath(absolute, dest.parent.resolve())).as_posix()
        dest.parent.mkdir(parents=True, exist_ok=True)
        with open(dest, "w", encoding="utf-8") as f:
            json.dump(output, f, ensure_ascii=False, indent=2)
        self.data = output
        self.path = dest
        return dest

    @staticmethod
    def _file_sections(data: dict) -> list[dict]:
        sections = [data["data"]]
        for key in ("weighted", "individuals"):
            if data["supplementary"].get(key):
                sections.append(data["supplementary"][key])
        return sections

    def _absolute(self, path) -> Path:
        path = Path(path)
        if path.is_absolute() or self.path is None:
            return path.resolve()
        return (self.path.parent / path).resolve()

    def data_path(self, section: dict | None = None) -> Path:
        section = section if section is not None else self.data["data"]
        if not section.get("path"):
            raise MCAError("error.project_no_data")
        return self._absolute(section["path"])

    def set_data(self, path, section: dict | None = None):
        """Points the project (or a supplementary section) to a file and stores its SHA-256."""
        section = section if section is not None else self.data["data"]
        path = Path(path).resolve()
        section["path"] = str(path)
        section["sha256"] = sha256(path)
        return section

    def check_files(self) -> list:
        """Warns when a data file changed since the project was saved (different SHA-256)."""
        for section in self._file_sections(self.data):
            if not section.get("path"):
                continue
            path = self._absolute(section["path"])
            if not path.exists():
                warn("warning.project_file_missing", self.warnings, file=str(path))
            elif section.get("sha256") and sha256(path) != section["sha256"]:
                warn("warning.project_file_changed", self.warnings, file=str(path))
        return self.warnings

    # ----------------------------------------------------------------- queries
    def variable(self, name: str) -> dict:
        return self.data["variables"].get(name, {})

    def role(self, name: str) -> str:
        return self.variable(name).get("role", "active")

    def category(self, name: str) -> dict:
        return self.data["categories"].get(name, {})

    def labels(self) -> dict[str, str]:
        return {c: e["label"] for c, e in self.data["categories"].items() if e.get("label")}

    def groups(self) -> dict[str, str]:
        """{variable: legend group} (the group, else the display name, else the code of the variable)."""
        return {v: e.get("group") or e.get("name") or v for v, e in self.data["variables"].items()}

    def offsets(self, figure: str) -> dict:
        return {k: tuple(v) for k, v in self.data["offsets"].get(figure, {}).items()}

    def store_offset(self, figure: str, element: str, dx: float, dy: float):
        self.data["offsets"].setdefault(figure, {})[element] = [float(dx), float(dy)]

    def recoding(self, variable: str) -> dict:
        return dict(self.data.get("recoding", {}).get(variable, {}))

    def set_recoding(self, variable: str, replacements: dict | None):
        """Replaces the recoding of a variable ({original value: new value}; empty or None removes it)."""
        recode = self.data.setdefault("recoding", {})
        replacements = {str(k): ("" if v is None else str(v)) for k, v in (replacements or {}).items() if str(v) != str(k)}
        if replacements:
            recode[variable] = replacements
        else:
            recode.pop(variable, None)

    def merge_categories(self, variable: str, original_values, current, new: str):
        """Merges into a category `new` the original values whose current category (already recoded) is in `current`."""
        replacements = self.recoding(variable)
        current = {str(a) for a in current}
        for original in map(str, original_values):
            if str(replacements.get(original, original)) in current:
                replacements[original] = new
        self.set_recoding(variable, replacements)

    def figure_options(self, figure: str) -> dict:
        return self.data["figures"]["options"].get(figure, {})

    def set_figure_option(self, figure: str, key: str, value):
        """Option that applies to one figure only (None goes back to the panel default)."""
        options = self.data["figures"]["options"]
        if value is None:
            options.get(figure, {}).pop(key, None)
            if not options.get(figure):
                options.pop(figure, None)
        else:
            options.setdefault(figure, {})[key] = value

    def force_individual_label(self, individual, mode: str | None):
        """Label of an individual: 'show', 'hide' or None (follows the chosen mode)."""
        force = self.data["figures"]["individuals"]["force"]
        if mode is None:
            force.pop(str(individual), None)
        else:
            force[str(individual)] = mode

    def restore_labels(self, figure: str, element: str | None = None):
        """Puts one label (or every label of the figure) back at its automatic position."""
        if element is None:
            self.data["offsets"].pop(figure, None)
        else:
            self.data["offsets"].get(figure, {}).pop(element, None)
