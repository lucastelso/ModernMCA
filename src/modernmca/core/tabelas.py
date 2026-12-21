"""Tabelas de resultados da ACM e da CAH, prontas para exibir e exportar.

Os nomes das colunas são identificadores estáveis (usados nos testes de regressão); a interface traduz os
cabeçalhos. As notas de rodapé (ex.: "100/K ≈ 4,17%") vão em `DataFrame.attrs`, como números, e são redigidas na
exibição, no idioma escolhido.
"""
from __future__ import annotations

from collections.abc import Mapping

import numpy as np
import pandas as pd


def tabela_autovalores(modelo) -> pd.DataFrame:
    """Autovalores (bruto, Benzécri, Greenacre e acumulados) de todos os eixos não triviais."""
    return modelo.eigenvalues_table()


def _com_rotulos(tab: pd.DataFrame, rotulos: Mapping[str, str] | None) -> pd.DataFrame:
    tab = tab.copy()
    tab.insert(1 if "variavel" in tab.columns else 0, "rotulo",
               [(rotulos or {}).get(c, c) for c in tab.index])
    return tab


def tabela_categorias(modelo, n: int = 2, rotulos: Mapping[str, str] | None = None) -> pd.DataFrame:
    """Categorias: variável, rótulo, n, massa, distância ao centro, coordenadas, contribuições, cos², valores-teste."""
    return _com_rotulos(modelo.category_table(n), rotulos)


def tabela_individuos(modelo, n: int = 2) -> pd.DataFrame:
    """Indivíduos: massa, distância ao centro, coordenadas, contribuições e cos²."""
    return modelo.row_table(n)


def tabela_variaveis(modelo, n: int = 2) -> pd.DataFrame:
    """Variáveis: nº de categorias, contribuição (%) e η² em cada eixo."""
    return modelo.variable_table(n)


def tabela_acima_da_media(modelo, eixos: tuple[int, int] = (0, 1),
                          rotulos: Mapping[str, str] | None = None) -> pd.DataFrame:
    """Categorias com contribuição acima da média (100/K, K = nº de categorias ativas) em ao menos um eixo do plano.

    Colunas: variável, rótulo, n, coordenada e contribuição nos dois eixos, valores-teste; ordenadas pela
    contribuição no primeiro eixo do plano. `attrs['media_contribuicao']` = 100/K, para a nota da tabela.
    """
    x, y = eixos
    n = max(x, y) + 1
    cat = tabela_categorias(modelo, n, rotulos)
    cat = cat[~cat["passiva"]]
    media = 100 / len(cat)
    cx, cy = f"Contr {x + 1}", f"Contr {y + 1}"
    cols = ["variavel", "rotulo", "n", f"Dim {x + 1}", cx, f"Dim {y + 1}", cy, f"v.teste {x + 1}", f"v.teste {y + 1}"]
    tab = cat[(cat[cx] > media) | (cat[cy] > media)][cols].sort_values(cx, ascending=False, kind="stable")
    tab.attrs["media_contribuicao"] = media
    tab.attrs["acima_x"] = list(tab.index[tab[cx] > media])
    tab.attrs["acima_y"] = list(tab.index[tab[cy] > media])
    return tab


def tabela_fusoes(cah) -> pd.DataFrame:
    """Fusões da CAH (da última para a primeira): altura, ganho de inércia e % da inércia, com o salto de cada k."""
    tab = cah.tabela_fusoes()
    tab["salto"] = tab["n_classes_depois"].map(lambda k: cah.saltos.get(k + 1, np.nan))
    return tab


def tabela_classes(classes: pd.Series, nomes: Mapping | None = None) -> pd.DataFrame:
    """Classe de cada indivíduo, com o nome da classe."""
    return classes.to_frame("classe").assign(nome=classes.map(lambda c: (nomes or {}).get(c, c)))
