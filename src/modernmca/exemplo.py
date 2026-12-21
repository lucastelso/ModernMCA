"""Dados de exemplo (sintéticos), usados no `--selftest` e nos testes."""
from __future__ import annotations

import numpy as np
import pandas as pd


def dados_exemplo(n: int = 60, seed: int = 1) -> pd.DataFrame:
    """Tabela de variáveis com estrutura latente (dois fatores): 6 variáveis de 2 a 4 categorias."""
    rng = np.random.default_rng(seed)
    f1, f2 = rng.normal(size=n), rng.normal(size=n)

    def corta(x, rotulos):
        cortes = np.quantile(x, np.linspace(0, 1, len(rotulos) + 1)[1:-1])
        return np.array(rotulos, dtype=object)[np.searchsorted(cortes, x)]

    def ruido():
        return rng.normal(scale=0.7, size=n)

    X = pd.DataFrame({
        "Renda": corta(f1 + ruido(), ["baixa", "media", "alta"]),
        "Escola": corta(f1 + ruido(), ["fund", "medio", "sup", "pos"]),
        "Regiao": corta(f2 + ruido(), ["norte", "sul"]),
        "Idade": corta(f2 + ruido(), ["jovem", "adulto", "idoso"]),
        "Lazer": corta(f1 + f2 + ruido(), ["nao", "sim"]),
        "Midia": corta(f1 - f2 + ruido(), ["tv", "radio", "web"]),
    }, index=[f"ind{i:03d}" for i in range(n)])
    X.index.name = "id"
    return X


# ---------------------------------------------------------------------------------------------------------------------
# Pesquisa de práticas culturais (fictícia): exemplo da documentação e do menu Ajuda → Abrir exemplo.
# Dois fatores latentes, no espírito dos espaços sociais: o volume de capital (f1) e a sua estrutura (f2: cultural
# para o lado positivo, econômico para o negativo). Os dados são inventados; servem só para mostrar o programa.

_VARIAVEIS_CULTURAIS = {
    # nome pt, nome en, combinação (f1, f2), proporções, categorias pt, categorias en, grupo pt, grupo en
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


def _corta_prop(x, props, rotulos):
    cortes = np.quantile(x, np.cumsum(props)[:-1])
    return np.array(rotulos, dtype=object)[np.searchsorted(cortes, x)]


def pesquisa_cultural(n: int = 240, seed: int = 7, idioma: str = "pt_BR") -> pd.DataFrame:
    """Pesquisa fictícia de práticas culturais: 8 variáveis ativas, 2 categóricas suplementares (sexo e faixa
    etária) e a idade (numérica). Os mesmos dados nos dois idiomas; muda só o texto das categorias."""
    en = str(idioma).lower().startswith("en")
    rng = np.random.default_rng(seed)
    f1, f2 = rng.normal(size=n), rng.normal(size=n)
    colunas = {}
    for nome, (nome_en, (a, b), props, cats, cats_en, _g, _g_en) in _VARIAVEIS_CULTURAIS.items():
        x = a * f1 + b * f2 + rng.normal(scale=0.75, size=n)
        colunas[nome_en if en else nome] = _corta_prop(x, props, cats_en if en else cats)
    idade = np.clip(np.round(45 + 9 * f1 - 5 * f2 + rng.normal(scale=11, size=n)), 18, 85).astype(int)
    sexo = np.where(rng.random(n) < 0.5 + 0.08 * np.tanh(f2), "F", "M")
    faixa = pd.cut(idade, [0, 29, 49, 200], labels=["18-29", "30-49", "50+"]).astype(str)
    colunas["Sex" if en else "Sexo"] = sexo
    colunas["Age group" if en else "Faixa etária"] = faixa
    colunas["Age" if en else "Idade"] = idade
    X = pd.DataFrame(colunas, index=[f"{'R' if en else 'E'}{i:03d}" for i in range(1, n + 1)])
    X.index.name = "id"
    return X


def projeto_pesquisa_cultural(caminho_dados, idioma: str = "pt_BR") -> dict:
    """Dicionário do `.acm.json` do exemplo: papéis, grupos da legenda, nomes das classes e figuras."""
    en = str(idioma).lower().startswith("en")
    variaveis = {}
    for nome, (nome_en, _c, _p, _cats, _cats_en, grupo, grupo_en) in _VARIAVEIS_CULTURAIS.items():
        variaveis[nome_en if en else nome] = {"papel": "ativa", "grupo": grupo_en if en else grupo}
    for nome_pt, nome_en, papel in (("Sexo", "Sex", "suplementar"), ("Faixa etária", "Age group", "suplementar"),
                                    ("Idade", "Age", "numerica")):
        variaveis[nome_en if en else nome_pt] = {"papel": papel}
    categorias = {}
    for nome, (nome_en, _c, _p, cats, cats_en, _g, _g_en) in _VARIAVEIS_CULTURAIS.items():
        var = nome_en if en else nome
        for cat in (cats_en if en else cats):
            categorias[f"{var}_{cat}"] = {"rotulo": f"{var}: {cat}"}
    sup = {"Sex_F": "Women", "Sex_M": "Men"} if en else {"Sexo_F": "Mulheres", "Sexo_M": "Homens"}
    for faixa in ("18-29", "30-49", "50+"):
        sup[f"{'Age group' if en else 'Faixa etária'}_{faixa}"] = f"{'Age' if en else 'Idade'} {faixa}"
    categorias.update({c: {"rotulo": r} for c, r in sup.items()})
    nomes = (["Low capital", "Economic pole", "Cultural pole", "Middle positions"] if en else
             ["Pouco capital", "Polo econômico", "Polo cultural", "Posições médias"])
    return {
        "dados": {"caminho": str(caminho_dados), "formato": "variaveis", "coluna_id": "id"},
        "variaveis": variaveis,
        "categorias": categorias,
        "analise": {"correcao": "greenacre", "n_eixos": 5, "plano": [0, 1],
                    "orientacao": {"0": ["Education_postgraduate" if en else "Escolaridade_pós-graduação", 1],
                                   "1": ["Income_high" if en else "Renda_alta", 1]}},
        "classificacao": {"ativa": True, "consolidar": True, "k": 4,
                          "nomes": {str(i + 1): n for i, n in enumerate(nomes)}},
        "testes": {"ativo": True, "n_perm": 2000, "seed": 42},
        "figuras": {"idioma": "en" if en else "pt_BR", "preset": "dissertacao",
                    "titulo_legenda": "Variables" if en else "Variáveis"},
    }


def escrever_exemplos(pasta) -> list:
    """Grava os dados e os projetos do exemplo (português e inglês) em `pasta`."""
    from pathlib import Path

    from .projeto import Projeto

    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    arquivos = []
    for idioma, nome in (("pt_BR", "pesquisa_cultural"), ("en", "cultural_survey")):
        csv = pasta / f"{nome}.csv"
        pesquisa_cultural(idioma=idioma).to_csv(csv, encoding="utf-8", lineterminator="\n")
        proj = Projeto(projeto_pesquisa_cultural(csv, idioma))
        proj.definir_dados(csv, proj.dados["dados"])
        arquivos += [csv, proj.salvar(pasta / f"{nome}.acm.json")]
    return arquivos


def caminho_exemplo(idioma: str = "pt_BR"):
    """Projeto de exemplo que acompanha o pacote (o da língua pedida)."""
    from pathlib import Path

    nome = "cultural_survey" if str(idioma).lower().startswith("en") else "pesquisa_cultural"
    return Path(__file__).with_name("exemplos") / f"{nome}.acm.json"
