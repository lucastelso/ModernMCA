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

# each variable: combination (f1, f2), proportions and, per language, (name, categories in scale order, legend group)
_CULTURAL_VARIABLES = [
    ((1.0, 0.5), (0.25, 0.35, 0.28, 0.12), {
        "pt_BR": ("Escolaridade", ["fundamental", "médio", "superior", "pós-graduação"], "Capital escolar"),
        "en": ("Education", ["primary", "secondary", "college", "postgraduate"], "Educational capital"),
        "fr": ("Diplôme", ["primaire", "secondaire", "supérieur", "troisième cycle"], "Capital scolaire")}),
    ((1.0, -0.7), (0.35, 0.40, 0.25), {
        "pt_BR": ("Renda", ["baixa", "média", "alta"], "Capital econômico"),
        "en": ("Income", ["low", "middle", "high"], "Economic capital"),
        "fr": ("Revenu", ["faible", "moyen", "élevé"], "Capital économique")}),
    ((0.5, 1.0), (0.32, 0.26, 0.27, 0.15), {
        "pt_BR": ("Música", ["sertanejo", "rock", "MPB", "erudita"], "Gostos"),
        "en": ("Music", ["country", "rock", "jazz", "classical"], "Tastes"),
        "fr": ("Musique", ["variété", "rock", "jazz", "classique"], "Goûts")}),
    ((0.7, 1.0), (0.35, 0.40, 0.25), {
        "pt_BR": ("Leitura", ["nenhum livro", "1 a 4 livros", "5 ou mais"], "Práticas"),
        "en": ("Reading", ["no books", "1 to 4 books", "5 or more"], "Practices"),
        "fr": ("Lecture", ["aucun livre", "1 à 4 livres", "5 ou plus"], "Pratiques")}),
    ((0.6, 1.0), (0.45, 0.35, 0.20), {
        "pt_BR": ("Museus", ["nunca", "às vezes", "com frequência"], "Práticas"),
        "en": ("Museums", ["never", "sometimes", "often"], "Practices"),
        "fr": ("Musées", ["jamais", "parfois", "souvent"], "Pratiques")}),
    ((1.0, -0.6), (0.40, 0.38, 0.22), {
        "pt_BR": ("Férias", ["em casa", "no país", "no exterior"], "Capital econômico"),
        "en": ("Holidays", ["at home", "in the country", "abroad"], "Economic capital"),
        "fr": ("Vacances", ["à la maison", "dans le pays", "à l'étranger"], "Capital économique")}),
    ((0.8, -0.9), (0.30, 0.30, 0.25, 0.15), {
        "pt_BR": ("Esporte", ["nenhum", "futebol", "academia", "golfe ou tênis"], "Práticas"),
        "en": ("Sport", ["none", "football", "gym", "golf or tennis"], "Practices"),
        "fr": ("Sport", ["aucun", "football", "salle de sport", "golf ou tennis"], "Pratiques")}),
    ((0.6, 0.6), (0.45, 0.35, 0.20), {
        "pt_BR": ("Jornal", ["TV aberta", "portais", "jornal impresso"], "Gostos"),
        "en": ("News", ["broadcast TV", "news sites", "printed paper"], "Tastes"),
        "fr": ("Information", ["télévision", "sites d'actualité", "presse écrite"], "Goûts")}),
]
# per language: names of sex, age group and age, the sex codes, the labels and the prefix of the ids
_CULTURAL_EXTRA = {
    "pt_BR": {"sex": "Sexo", "age_group": "Faixa etária", "age": "Idade", "codes": ("F", "M"),
              "sex_labels": ("Mulheres", "Homens"), "age_label": "Idade", "id": "E",
              "clusters": ["Pouco capital", "Polo econômico", "Polo cultural", "Posições médias"],
              "legend": "Variáveis", "label": "{var}: {cat}", "file": "pesquisa_cultural"},
    "en": {"sex": "Sex", "age_group": "Age group", "age": "Age", "codes": ("F", "M"),
           "sex_labels": ("Women", "Men"), "age_label": "Age", "id": "R",
           "clusters": ["Low capital", "Economic pole", "Cultural pole", "Middle positions"],
           "legend": "Variables", "label": "{var}: {cat}", "file": "cultural_survey"},
    "fr": {"sex": "Sexe", "age_group": "Tranche d'âge", "age": "Âge", "codes": ("F", "H"),
           "sex_labels": ("Femmes", "Hommes"), "age_label": "Âge", "id": "R",
           "clusters": ["Faible capital", "Pôle économique", "Pôle culturel", "Positions moyennes"],
           "legend": "Variables", "label": "{var} : {cat}", "file": "enquete_culturelle"},
}


def _example_language(language) -> str:
    from .i18n import language_of

    return language_of(str(language))


def _cut_prop(x, props, labels):
    cuts = np.quantile(x, np.cumsum(props)[:-1])
    return np.array(labels, dtype=object)[np.searchsorted(cuts, x)]


def cultural_survey(n: int = 240, seed: int = 7, language: str = "pt_BR") -> pd.DataFrame:
    """Fictitious survey of cultural practices: 8 active variables, 2 categorical supplementary ones (sex and age group)
    and age (numeric). The same data in every language; only the text of the categories changes."""
    lang = _example_language(language)
    extra = _CULTURAL_EXTRA[lang]
    rng = np.random.default_rng(seed)
    f1, f2 = rng.normal(size=n), rng.normal(size=n)
    columns = {}
    for (a, b), props, texts in _CULTURAL_VARIABLES:
        name, cats, _group = texts[lang]
        x = a * f1 + b * f2 + rng.normal(scale=0.75, size=n)
        columns[name] = _cut_prop(x, props, cats)
    age = np.clip(np.round(45 + 9 * f1 - 5 * f2 + rng.normal(scale=11, size=n)), 18, 85).astype(int)
    female, male = extra["codes"]
    sex = np.where(rng.random(n) < 0.5 + 0.08 * np.tanh(f2), female, male)
    age_band = pd.cut(age, [0, 29, 49, 200], labels=["18-29", "30-49", "50+"]).astype(str)
    columns[extra["sex"]] = sex
    columns[extra["age_group"]] = age_band
    columns[extra["age"]] = age
    X = pd.DataFrame(columns, index=[f"{extra['id']}{i:03d}" for i in range(1, n + 1)])
    X.index.name = "id"
    return X


def cultural_survey_project(data_path, language: str = "pt_BR") -> dict:
    """Dictionary of the example's `.acm.json`: roles, legend groups, cluster names and figures."""
    lang = _example_language(language)
    extra = _CULTURAL_EXTRA[lang]
    variables, categories = {}, {}
    for _c, _p, texts in _CULTURAL_VARIABLES:
        name, cats, group = texts[lang]
        variables[name] = {"role": "active", "group": group}
        for cat in cats:
            categories[f"{name}_{cat}"] = {"label": extra["label"].format(var=name, cat=cat)}
    variables[extra["sex"]] = {"role": "supplementary"}
    variables[extra["age_group"]] = {"role": "supplementary"}
    variables[extra["age"]] = {"role": "numeric"}
    for code, label in zip(extra["codes"], extra["sex_labels"]):
        categories[f"{extra['sex']}_{code}"] = {"label": label}
    for band in ("18-29", "30-49", "50+"):
        categories[f"{extra['age_group']}_{band}"] = {"label": f"{extra['age_label']} {band}"}
    education, income = _CULTURAL_VARIABLES[0][2][lang], _CULTURAL_VARIABLES[1][2][lang]
    return {
        "data": {"path": str(data_path), "format": "variables", "id_column": "id"},
        "variables": variables,
        "categories": categories,
        "analysis": {"correction": "greenacre", "n_axes": 5, "plane": [0, 1],
                     "orientation": {"0": [f"{education[0]}_{education[1][-1]}", 1],
                                     "1": [f"{income[0]}_{income[1][-1]}", 1]}},
        "clustering": {"active": True, "consolidate": True, "k": 4,
                       "names": {str(i + 1): n for i, n in enumerate(extra["clusters"])}},
        "tests": {"active": True, "n_perm": 2000, "seed": 42},
        "figures": {"language": lang, "preset": "dissertation", "legend_title": extra["legend"]},
    }


def write_examples(folder) -> list:
    """Writes the data and the projects of the example (one per language) to `folder`."""
    from pathlib import Path

    from .project import Project

    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    files = []
    for language, extra in _CULTURAL_EXTRA.items():
        csv = folder / f"{extra['file']}.csv"
        cultural_survey(language=language).to_csv(csv, encoding="utf-8", lineterminator="\n")
        proj = Project(cultural_survey_project(csv, language))
        proj.set_data(csv, proj.data["data"])
        files += [csv, proj.save(folder / f"{extra['file']}.acm.json")]
    return files


def example_path(language: str = "pt_BR"):
    """Example project shipped with the package (the one in the requested language)."""
    from pathlib import Path

    return Path(__file__).with_name("examples") / f"{_CULTURAL_EXTRA[_example_language(language)]['file']}.acm.json"
