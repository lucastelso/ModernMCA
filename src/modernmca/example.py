"""Example data (synthetic), used by `--selftest` and by the tests."""
from __future__ import annotations

import numpy as np
import pandas as pd


def example_data(n: int = 60, seed: int = 1) -> pd.DataFrame:
    """Table of variables with a latent structure (two factors): 6 variables with 2 to 4 categories."""
    rng = np.random.default_rng(seed)
    f1, f2 = rng.normal(size=n), rng.normal(size=n)

    def cut(x, labels):
        cuts = np.quantile(x, np.linspace(0, 1, len(labels) + 1)[1:-1])
        return np.array(labels, dtype=object)[np.searchsorted(cuts, x)]

    def noise():
        return rng.normal(scale=0.7, size=n)

    X = pd.DataFrame({
        "Renda": cut(f1 + noise(), ["baixa", "media", "alta"]),
        "Escola": cut(f1 + noise(), ["fund", "medio", "sup", "pos"]),
        "Regiao": cut(f2 + noise(), ["norte", "sul"]),
        "Idade": cut(f2 + noise(), ["jovem", "adulto", "idoso"]),
        "Lazer": cut(f1 + f2 + noise(), ["nao", "sim"]),
        "Midia": cut(f1 - f2 + noise(), ["tv", "radio", "web"]),
    }, index=[f"ind{i:03d}" for i in range(n)])
    X.index.name = "id"
    return X


# ---------------------------------------------------------------------------------------------------------------------
# Survey of cultural practices (fictitious): the example of the documentation and of Help → Open example.
# Two latent factors, in the spirit of social spaces: the volume of capital (f1) and its structure (f2: cultural
# on the positive side, economic on the negative one). The data are made up; they only serve to show the program.

_CULTURAL_VARIABLES = {
    # name pt, name en, combination (f1, f2), proportions, categories pt, categories en, group pt, group en
    "Escolaridade": ("Education", (1.0, 0.5), (0.25, 0.35, 0.28, 0.12),
                     ["fundamental", "médio", "superior", "pós-graduação"],
                     ["primary", "secondary", "college", "postgraduate"], "Capital escolar", "Educational capital"),
    "Renda": ("Income", (1.0, -0.7), (0.35, 0.40, 0.25), ["baixa", "média", "alta"], ["low", "middle", "high"],
              "Capital econômico", "Economic capital"),
    "Música": ("Music", (0.5, 1.0), (0.32, 0.26, 0.27, 0.15), ["sertanejo", "rock", "MPB", "erudita"],
               ["country", "rock", "jazz", "classical"], "Gostos", "Tastes"),
    "Leitura": ("Reading", (0.7, 1.0), (0.35, 0.40, 0.25), ["nenhum livro", "1 a 4 livros", "5 ou mais"],
                ["no books", "1 to 4 books", "5 or more"], "Práticas", "Practices"),
    "Museus": ("Museums", (0.6, 1.0), (0.45, 0.35, 0.20), ["nunca", "às vezes", "com frequência"],
               ["never", "sometimes", "often"], "Práticas", "Practices"),
    "Férias": ("Holidays", (1.0, -0.6), (0.40, 0.38, 0.22), ["em casa", "no país", "no exterior"],
               ["at home", "in the country", "abroad"], "Capital econômico", "Economic capital"),
    "Esporte": ("Sport", (0.8, -0.9), (0.30, 0.30, 0.25, 0.15), ["nenhum", "futebol", "academia", "golfe ou tênis"],
                ["none", "football", "gym", "golf or tennis"], "Práticas", "Practices"),
    "Jornal": ("News", (0.6, 0.6), (0.45, 0.35, 0.20), ["TV aberta", "portais", "jornal impresso"],
               ["broadcast TV", "news sites", "printed paper"], "Gostos", "Tastes"),
}


def _cut_prop(x, props, labels):
    cuts = np.quantile(x, np.cumsum(props)[:-1])
    return np.array(labels, dtype=object)[np.searchsorted(cuts, x)]


def cultural_survey(n: int = 240, seed: int = 7, language: str = "pt_BR") -> pd.DataFrame:
    """Fictitious survey of cultural practices: 8 active variables, 2 categorical supplementary ones (sex and age group)
    and age (numeric). The same data in every language; only the text of the categories changes."""
    en = str(language).lower().startswith("en")
    rng = np.random.default_rng(seed)
    f1, f2 = rng.normal(size=n), rng.normal(size=n)
    columns = {}
    for name, (name_en, (a, b), props, cats, cats_en, _g, _g_en) in _CULTURAL_VARIABLES.items():
        x = a * f1 + b * f2 + rng.normal(scale=0.75, size=n)
        columns[name_en if en else name] = _cut_prop(x, props, cats_en if en else cats)
    age = np.clip(np.round(45 + 9 * f1 - 5 * f2 + rng.normal(scale=11, size=n)), 18, 85).astype(int)
    sex = np.where(rng.random(n) < 0.5 + 0.08 * np.tanh(f2), "F", "M")
    age_band = pd.cut(age, [0, 29, 49, 200], labels=["18-29", "30-49", "50+"]).astype(str)
    columns["Sex" if en else "Sexo"] = sex
    columns["Age group" if en else "Faixa etária"] = age_band
    columns["Age" if en else "Idade"] = age
    X = pd.DataFrame(columns, index=[f"{'R' if en else 'E'}{i:03d}" for i in range(1, n + 1)])
    X.index.name = "id"
    return X


def cultural_survey_project(data_path, language: str = "pt_BR") -> dict:
    """Dictionary of the example's `.acm.json`: roles, legend groups, cluster names and figures."""
    en = str(language).lower().startswith("en")
    variables = {}
    for name, (name_en, _c, _p, _cats, _cats_en, group, group_en) in _CULTURAL_VARIABLES.items():
        variables[name_en if en else name] = {"role": "active", "group": group_en if en else group}
    for name_pt, name_en, role in (("Sexo", "Sex", "supplementary"), ("Faixa etária", "Age group", "supplementary"),
                                    ("Idade", "Age", "numeric")):
        variables[name_en if en else name_pt] = {"role": role}
    categories = {}
    for name, (name_en, _c, _p, cats, cats_en, _g, _g_en) in _CULTURAL_VARIABLES.items():
        var = name_en if en else name
        for cat in (cats_en if en else cats):
            categories[f"{var}_{cat}"] = {"label": f"{var}: {cat}"}
    sup = {"Sex_F": "Women", "Sex_M": "Men"} if en else {"Sexo_F": "Mulheres", "Sexo_M": "Homens"}
    for band in ("18-29", "30-49", "50+"):
        sup[f"{'Age group' if en else 'Faixa etária'}_{band}"] = f"{'Age' if en else 'Idade'} {band}"
    categories.update({c: {"label": r} for c, r in sup.items()})
    names = (["Low capital", "Economic pole", "Cultural pole", "Middle positions"] if en else
             ["Pouco capital", "Polo econômico", "Polo cultural", "Posições médias"])
    return {
        "data": {"path": str(data_path), "format": "variables", "id_column": "id"},
        "variables": variables,
        "categories": categories,
        "analysis": {"correction": "greenacre", "n_axes": 5, "plane": [0, 1],
                     "orientation": {"0": ["Education_postgraduate" if en else "Escolaridade_pós-graduação", 1],
                                    "1": ["Income_high" if en else "Renda_alta", 1]}},
        "clustering": {"active": True, "consolidate": True, "k": 4,
                       "names": {str(i + 1): n for i, n in enumerate(names)}},
        "tests": {"active": True, "n_perm": 2000, "seed": 42},
        "figures": {"language": "en" if en else "pt_BR", "preset": "dissertation",
                    "legend_title": "Variables" if en else "Variáveis"},
    }


def write_examples(folder) -> list:
    """Writes the data and the projects of the example (one per language) to `folder`."""
    from pathlib import Path

    from .project import Project

    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    files = []
    for language, name in (("pt_BR", "pesquisa_cultural"), ("en", "cultural_survey")):
        csv = folder / f"{name}.csv"
        cultural_survey(language=language).to_csv(csv, encoding="utf-8", lineterminator="\n")
        proj = Project(cultural_survey_project(csv, language))
        proj.set_data(csv, proj.data["data"])
        files += [csv, proj.save(folder / f"{name}.acm.json")]
    return files


def example_path(language: str = "pt_BR"):
    """Example project shipped with the package (the one in the requested language)."""
    from pathlib import Path

    name = "cultural_survey" if str(language).lower().startswith("en") else "pesquisa_cultural"
    return Path(__file__).with_name("examples") / f"{name}.acm.json"
