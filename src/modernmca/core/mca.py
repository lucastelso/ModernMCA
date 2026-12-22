"""Análise de Correspondências Múltiplas (ACM): padrão, específica e difusa.

A ACM é feita como Análise de Correspondências da tabela disjuntiva completa Z (N indivíduos × K categorias de Q
variáveis). As coordenadas usam os autovalores brutos; as taxas de inércia podem usar as taxas modificadas de
Benzécri ou a inércia ajustada de Greenacre.

* **ACM específica** (Le Roux; Rouanet, 2010, cap. 5): as categorias passivas (por exemplo, os faltantes) saem do
  cálculo dos eixos, mas as frequências e Q continuam os da tabela completa. As categorias passivas recebem
  coordenadas como suplementares (ponto médio dos seus indivíduos / √λ). As taxas modificadas usam como limiar a
  média dos autovalores (como `GDAtools::modif.rate`); sem categorias passivas o resultado é o da ACM padrão.
* **Codificação difusa** (`fit_fuzzy`; Aşan; Greenacre, 2011): blocos de proporções contam como uma variável cada.

Elementos suplementares, classificação, tabelas e testes ficam nos módulos `suplementares`, `cah`, `tabelas`,
`robustez` e `testes`; os métodos com os nomes antigos continuam aqui e delegam a eles.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Optional

import numpy as np
import pandas as pd

from ._base import BaseEstimator, TransformerMixin
from .avisos import ErroACM, avisar
from .entradas import codificar, preparar_variaveis

TOL_AUTOVALOR = 1e-12
CORRECOES = ("none", "benzecri", "greenacre")
#: Sinônimos aceitos em `correction` (a inércia bruta também pode ser pedida como "bruta", "raw" ou None).
APELIDOS_CORRECAO = {"bruta": "none", "raw": "none", "nenhuma": "none", "": "none", "benzécri": "benzecri"}


def _como_dataframe(X) -> tuple[pd.DataFrame, bool]:
    if isinstance(X, pd.DataFrame):
        return X, True
    valores = np.asarray(X, dtype=object)
    if valores.ndim != 2:
        raise ErroACM("erro.entrada_2d", formato=str(valores.shape))
    return pd.DataFrame(valores, columns=[f"x{i}" for i in range(valores.shape[1])]), False


def _dims_nomes(n: int, prefixo: str = "Dim") -> list[str]:
    return [f"{prefixo} {i + 1}" for i in range(n)]


class ModernMCA(BaseEstimator, TransformerMixin):
    """ACM compatível com o scikit-learn.

    Parâmetros
    ----------
    n_components : int
        Número de eixos devolvido por padrão pelos métodos de saída. Os cálculos usam todos os eixos não triviais
        (`n_dims_`), e todos ficam disponíveis (ex.: o plano 3×4).
    correction : {'none', 'benzecri', 'greenacre'}
        Correção das taxas em `explained_variance_ratio_`. Na codificação difusa as correções não se aplicam (taxa
        bruta). Na ACM específica não há inércia ajustada de Greenacre: usa-se a taxa modificada (com aviso).
    passive_categories : lista de nomes de categoria (`f"{variavel}_{categoria}"`) ou None
        Categorias passivas (ACM específica).
    missing : {'raise', 'passive', 'category', 'drop'} ou {variável: política}
        Política para valores faltantes (ver `entradas.preparar_variaveis`).
    missing_label : str
        Nome da categoria que recebe os faltantes nas políticas 'passive' e 'category'.
    """

    def __init__(self, n_components=2, correction="greenacre", passive_categories=None, missing="raise",
                 missing_label="ND"):
        self.n_components = n_components
        self.correction = correction
        self.passive_categories = passive_categories
        self.missing = missing
        self.missing_label = missing_label

    # ------------------------------------------------------------------ ajuste
    def _correcao(self) -> str:
        correcao = str(self.correction).strip().lower()
        correcao = APELIDOS_CORRECAO.get(correcao, correcao)
        if correcao not in CORRECOES:
            raise ErroACM("erro.correcao", correcao=self.correction, validas=list(CORRECOES))
        return correcao

    def fit(self, X, y=None):
        """Ajusta a ACM a partir de variáveis categóricas (DataFrame ou array)."""
        self._correcao()
        self.avisos_ = []
        X, eh_df = _como_dataframe(X)
        self.feature_names_in_ = np.asarray(X.columns, dtype=object) if eh_df else None
        X, passivas_faltantes, excluidas = preparar_variaveis(X, self.missing, self.missing_label, self.avisos_)
        self.variables_ = list(X.columns)
        self.dropped_rows_ = excluidas
        self.row_names_ = X.index.tolist() if eh_df else None
        Z, categorias, variaveis, niveis = codificar(X)
        self.levels_ = niveis
        self.fuzzy_ = False
        self.fuzzy_blocks_ = []
        return self._fit_indicator(Z, categorias, variaveis, Q=X.shape[1],
                                   passivas=self._passivas(categorias, passivas_faltantes), indice=X.index)

    def fit_fuzzy(self, X_crisp: pd.DataFrame, blocos_difusos: Mapping[str, pd.DataFrame]):
        """Ajusta a ACM com variáveis disjuntivas + blocos de codificação difusa.

        `blocos_difusos` mapeia o nome da variável para um DataFrame (mesmo índice de `X_crisp`) cujas linhas são
        proporções não negativas que somam 1 (ex.: carteira de clientes por cluster). Cada bloco conta como UMA
        variável, com o mesmo peso das disjuntivas. Coluna de bloco só com zeros sai, com aviso.
        """
        self._correcao()
        self.avisos_ = []
        X, passivas_faltantes, excluidas = preparar_variaveis(X_crisp, self.missing, self.missing_label, self.avisos_)
        self.feature_names_in_ = np.asarray(X.columns, dtype=object)
        self.variables_ = list(X.columns)
        self.dropped_rows_ = excluidas
        self.row_names_ = X.index.tolist()
        Z_crisp, categorias, variaveis, niveis = codificar(X)
        self.levels_ = niveis
        categorias = list(categorias)

        blocos = [Z_crisp]
        for nome, bloco in blocos_difusos.items():
            bloco = bloco.loc[X.index].astype(float)
            if (bloco.to_numpy() < 0).any() or bloco.isna().any().any():
                raise ErroACM("erro.bloco_difuso_negativo", bloco=nome)
            if not np.allclose(bloco.sum(axis=1).to_numpy(), 1.0):
                raise ErroACM("erro.bloco_difuso_soma", bloco=nome)
            vazias = [c for c in bloco.columns if bloco[c].sum() == 0]
            if vazias:
                avisar("aviso.coluna_vazia", self.avisos_, colunas=[f"{nome}_{c}" for c in vazias])
                bloco = bloco.drop(columns=vazias)
            blocos.append(bloco.to_numpy())
            categorias += [f"{nome}_{c}" for c in bloco.columns]
            variaveis += [nome] * bloco.shape[1]
        self.fuzzy_ = True
        self.fuzzy_blocks_ = list(blocos_difusos)
        Q = X.shape[1] + len(blocos_difusos)
        return self._fit_indicator(np.hstack(blocos), np.asarray(categorias), variaveis, Q=Q,
                                   passivas=self._passivas(np.asarray(categorias), passivas_faltantes), indice=X.index)

    def _passivas(self, categorias, extras) -> list[str]:
        pedidas = list(self.passive_categories or [])
        desconhecidas = [c for c in pedidas if c not in set(categorias)]
        if desconhecidas:
            avisar("aviso.passiva_desconhecida", self.avisos_, categorias=desconhecidas)
        return [c for c in dict.fromkeys(pedidas + list(extras)) if c in set(categorias)]

    def _fit_indicator(self, Z, categorias, variaveis, Q, passivas=(), indice=None):
        from scipy.linalg import svd
        if Q < 2:
            raise ErroACM("erro.poucas_variaveis", q=Q)
        N, J = Z.shape
        if N < 2:
            raise ErroACM("erro.poucos_individuos", n=N)
        self.Z_ = Z
        self.categories_ = np.asarray(categorias)
        self.category_variable_ = np.asarray(variaveis)
        self.n_variables_ = Q
        self.row_index_ = pd.Index(indice) if indice is not None else pd.RangeIndex(N)
        ativas = ~np.isin(self.categories_, list(passivas))
        self.active_mask_ = ativas
        self.passive_categories_ = list(self.categories_[~ativas])
        self.specific_ = bool((~ativas).any())
        if not ativas.any():
            raise ErroACM("erro.sem_ativas")

        total_N = np.sum(Z)
        P = Z / total_N
        r = np.sum(P, axis=1)
        c = np.sum(P, axis=0)
        if (r <= 0).any() or (c <= 0).any():
            raise ErroACM("erro.massa_nula")
        self.column_masses_ = c
        self.row_masses_ = r

        expected = np.outer(r, c)
        S = (P - expected) / np.sqrt(expected)
        S_ativa = S if not self.specific_ else S[:, ativas]

        U, s, Vt = svd(S_ativa, full_matrices=False)
        lambda_raw = s ** 2
        self.eigenvalues_raw_ = lambda_raw.copy()
        self.n_dims_ = int(np.sum(lambda_raw > TOL_AUTOVALOR))
        if self.n_dims_ == 0:
            raise ErroACM("erro.sem_eixos")
        self.n_components_ = max(1, min(int(self.n_components), self.n_dims_))

        # Coordenadas principais em todas as dimensões não triviais
        k = self.n_dims_
        self.F_ = U[:, :k] * s[:k] / np.sqrt(r)[:, None]
        G = np.empty((J, k))
        G[ativas] = Vt.T[:, :k] * s[:k] / np.sqrt(c[ativas])[:, None]
        if self.specific_:
            Zp = Z[:, ~ativas]
            G[~ativas] = (Zp.T @ self.F_) / Zp.sum(axis=0)[:, None] / s[:k]
        self.G_ = G
        self.U_ = U[:, :k].copy()
        self.V_ = Vt.T[:, :k].copy()  # linhas: categorias ativas
        self._calcular_taxas()
        return self

    def _calcular_taxas(self):
        lam = self.eigenvalues_raw_
        lam_nt = lam[: self.n_dims_]
        Q = self.n_variables_
        J = self.Z_.shape[1]
        correcao = self._correcao()
        if self.fuzzy_:
            efetiva = "none"
        elif self.specific_ and correcao == "greenacre":
            avisar("aviso.greenacre_especifica", self.avisos_)
            efetiva = "benzecri"
        else:
            efetiva = correcao
        # limiar das taxas modificadas e do nº de eixos da CAH: 1/Q (padrão) ou a média dos autovalores (específica)
        self.threshold_ = float(np.mean(lam_nt)) if self.specific_ else 1.0 / Q

        if efetiva in ("benzecri", "greenacre"):
            corr = np.where(lam_nt > self.threshold_, ((Q / (Q - 1.0)) * (lam_nt - self.threshold_)) ** 2, 0.0)
            if efetiva == "benzecri":
                total = np.sum(corr)
            else:
                total = (Q / (Q - 1.0)) * (np.sum(lam ** 2) - ((J - Q) / (Q ** 2)))
            if total <= 0:
                avisar("aviso.sem_taxa_modificada", self.avisos_)
                efetiva, corr, total = "none", lam_nt.copy(), np.sum(lam)
        else:
            corr, total = lam_nt.copy(), np.sum(lam)
        self.correction_effective_ = efetiva
        self.eigenvalues_corr_ = corr
        self.total_inertia_ = total
        self.explained_variance_ratio_ = corr / total

    # ------------------------------------------------------------- orientação
    def orientar(self, referencias: Mapping[int, tuple[str, int]]):
        """Fixa o sentido dos eixos pela posição de categorias de referência: {eixo (0, 1, ...): (categoria, +1 ou -1)}.

        O sinal de um eixo fatorial é arbitrário (a decomposição em valores singulares o determina só a menos de um
        sinal). Fixá-lo por uma categoria de referência mantém a leitura do plano estável entre versões do modelo.
        """
        self._check()
        cats = list(self.categories_)
        for eixo, (categoria, sinal) in referencias.items():
            eixo = int(eixo)
            if categoria not in cats:
                raise ErroACM("erro.categoria_inexistente", categoria=categoria)
            if not 0 <= eixo < self.n_dims_:
                raise ErroACM("erro.eixo_inexistente", eixo=eixo + 1, n=self.n_dims_)
            j = cats.index(categoria)
            if np.sign(self.G_[j, eixo]) != np.sign(sinal):
                self._inverter_eixo(eixo)
        return self

    def inverter(self, eixos: Iterable[int]):
        """Inverte o sentido dos eixos indicados (0, 1, ...)."""
        self._check()
        for eixo in eixos:
            if not 0 <= int(eixo) < self.n_dims_:
                raise ErroACM("erro.eixo_inexistente", eixo=int(eixo) + 1, n=self.n_dims_)
            self._inverter_eixo(int(eixo))
        return self

    def _inverter_eixo(self, eixo: int):
        self.F_[:, eixo] *= -1
        self.G_[:, eixo] *= -1
        self.U_[:, eixo] *= -1
        self.V_[:, eixo] *= -1

    # ------------------------------------------------------------- utilidades
    def _check(self):
        if not hasattr(self, "F_"):
            raise ErroACM("erro.nao_ajustado")

    def _dims(self, n: Optional[int]) -> int:
        self._check()
        return self.n_components_ if n is None else max(1, min(int(n), self.n_dims_))

    def _indice_linhas(self):
        return self.row_index_

    @property
    def n_individuals_(self) -> int:
        return self.F_.shape[0]

    @property
    def category_counts_(self) -> np.ndarray:
        """Efetivo (n) de cada categoria (soma da coluna de Z)."""
        return self.Z_.sum(axis=0)

    # ------------------------------------------------------------------ saídas
    def row_coordinates(self, n: Optional[int] = None) -> pd.DataFrame:
        """Coordenadas principais dos indivíduos (colunas 'Dim 1', 'Dim 2', ...)."""
        n = self._dims(n)
        return pd.DataFrame(self.F_[:, :n], index=self._indice_linhas(), columns=_dims_nomes(n))

    def column_coordinates(self, n: Optional[int] = None) -> pd.DataFrame:
        """Coordenadas principais das categorias (as passivas, como suplementares)."""
        n = self._dims(n)
        return pd.DataFrame(self.G_[:, :n], index=self.categories_, columns=_dims_nomes(n))

    def get_row_stats(self) -> pd.DataFrame:
        """Apelido antigo: coordenadas dos indivíduos nos `n_components_` eixos, com a taxa no nome do eixo."""
        n = self._dims(None)
        cols = [f"Dim {i + 1} ({self.explained_variance_ratio_[i] * 100:.1f}%)" for i in range(n)]
        return pd.DataFrame(self.F_[:, :n], index=self._indice_linhas(), columns=cols)

    def get_column_stats(self) -> tuple[pd.DataFrame, pd.DataFrame]:
        """Apelido antigo: (coordenadas das categorias, contribuições em %) nos `n_components_` eixos."""
        return self.column_coordinates(), self.column_contributions()

    def eigenvalues_table(self) -> pd.DataFrame:
        """Autovalores brutos, % bruto e taxas modificadas de Benzécri e de Greenacre (todos os eixos não triviais)."""
        self._check()
        lam = self.eigenvalues_raw_[: self.n_dims_]
        Q = self.n_variables_
        J = self.Z_.shape[1]
        tab = pd.DataFrame({"autovalor": lam, "pct_bruto": 100 * lam / lam.sum()}, index=_dims_nomes(len(lam)))
        if not self.fuzzy_:
            corr = np.where(lam > self.threshold_, ((Q / (Q - 1.0)) * (lam - self.threshold_)) ** 2, 0.0)
            soma = corr.sum()
            tab["pct_benzecri"] = 100 * corr / soma if soma > 0 else np.nan
            if not self.specific_:
                greenacre_total = (Q / (Q - 1.0)) * (np.sum(self.eigenvalues_raw_ ** 2) - (J - Q) / Q ** 2)
                tab["pct_greenacre"] = 100 * corr / greenacre_total
            tab["pct_benzecri_acum"] = tab["pct_benzecri"].cumsum()
            if not self.specific_:
                tab["pct_greenacre_acum"] = tab["pct_greenacre"].cumsum()
        tab["pct_bruto_acum"] = tab["pct_bruto"].cumsum()
        return tab

    def column_contributions(self, n: Optional[int] = None) -> pd.DataFrame:
        """Contribuição (%) de cada categoria a cada eixo (NaN para as passivas)."""
        n = self._dims(n)
        G = self.G_[:, :n]
        contrib = self.column_masses_[:, None] * G ** 2 / self.eigenvalues_raw_[:n]
        contrib[~self.active_mask_] = np.nan
        return pd.DataFrame(100 * contrib, index=self.categories_, columns=_dims_nomes(n, "Contr"))

    def variable_contributions(self, n: Optional[int] = None) -> pd.DataFrame:
        """Contribuição (%) de cada variável (soma das suas categorias ativas) a cada eixo."""
        contrib = self.column_contributions(n)
        return contrib.groupby(self.category_variable_).sum().sort_values("Contr 1", ascending=False)

    def column_cos2(self, n: Optional[int] = None) -> pd.DataFrame:
        """Qualidade de representação (cos²) das categorias."""
        n = self._dims(n)
        dist2 = np.sum(self.G_ ** 2, axis=1)
        with np.errstate(invalid="ignore", divide="ignore"):
            cos2 = self.G_[:, :n] ** 2 / dist2[:, None]
        return pd.DataFrame(cos2, index=self.categories_, columns=_dims_nomes(n, "cos2"))

    def column_distances(self) -> pd.Series:
        """Distância de cada categoria ao centro da nuvem (em todos os eixos não triviais)."""
        self._check()
        return pd.Series(np.sqrt(np.sum(self.G_ ** 2, axis=1)), index=self.categories_, name="dist_centro")

    def column_test_values(self, n: Optional[int] = None) -> pd.DataFrame:
        """Valores-teste das categorias: v = g · sqrt(n_k (N−1) / (N − n_k)).

        |v| > 2 indica, como referência, uma posição afastada do centro além do esperado ao acaso.
        """
        n = self._dims(n)
        N = self.Z_.shape[0]
        n_k = self.Z_.sum(axis=0)
        fator = np.sqrt(n_k * (N - 1) / np.maximum(N - n_k, 1e-12))
        return pd.DataFrame(self.G_[:, :n] * fator[:, None], index=self.categories_, columns=_dims_nomes(n, "v.teste"))

    def category_table(self, n: int = 2) -> pd.DataFrame:
        """Tabela de interpretação das categorias: variável, efetivo, massa, distância ao centro, coordenadas,
        contribuições, cos², valores-teste e se a categoria é passiva."""
        n = self._dims(n)
        idx = self.categories_
        return pd.concat([
            pd.Series(self.category_variable_, index=idx, name="variavel"),
            pd.Series(self.category_counts_, index=idx, name="n"),
            pd.Series(self.column_masses_, index=idx, name="massa"),
            self.column_distances(),
            self.column_coordinates(n), self.column_contributions(n),
            self.column_cos2(n), self.column_test_values(n),
            pd.Series(~self.active_mask_, index=idx, name="passiva"),
        ], axis=1)

    def row_contributions(self, n: Optional[int] = None) -> pd.DataFrame:
        """Contribuição (%) de cada indivíduo a cada eixo."""
        n = self._dims(n)
        contrib = self.row_masses_[:, None] * self.F_[:, :n] ** 2 / self.eigenvalues_raw_[:n]
        return pd.DataFrame(100 * contrib, index=self._indice_linhas(), columns=_dims_nomes(n, "Contr"))

    def row_cos2(self, n: Optional[int] = None) -> pd.DataFrame:
        """Qualidade de representação (cos²) dos indivíduos (NaN para quem está no centro)."""
        n = self._dims(n)
        dist2 = np.sum(self.F_ ** 2, axis=1)
        with np.errstate(invalid="ignore", divide="ignore"):
            cos2 = np.where(dist2[:, None] > 0, self.F_[:, :n] ** 2 / dist2[:, None], np.nan)
        return pd.DataFrame(cos2, index=self._indice_linhas(), columns=_dims_nomes(n, "cos2"))

    def row_distances(self) -> pd.Series:
        self._check()
        return pd.Series(np.sqrt(np.sum(self.F_ ** 2, axis=1)), index=self._indice_linhas(), name="dist_centro")

    def row_table(self, n: int = 2) -> pd.DataFrame:
        """Tabela dos indivíduos: massa, distância ao centro, coordenadas, contribuições e cos²."""
        n = self._dims(n)
        idx = self._indice_linhas()
        return pd.concat([pd.Series(self.row_masses_, index=idx, name="massa"), self.row_distances(),
                          self.row_coordinates(n), self.row_contributions(n), self.row_cos2(n)], axis=1)

    def variable_eta2(self, n: Optional[int] = None) -> pd.DataFrame:
        """Razão de correlação η² entre cada variável e as coordenadas dos indivíduos em cada eixo.

        η² = variância entre as categorias (pontos médios) / variância do eixo (λ). Na ACM padrão, Σ_q η² = Q·λ e a
        contribuição da variável ao eixo é η² / (Q·λ).
        """
        n = self._dims(n)
        F = self.F_[:, :n]
        N = F.shape[0]
        pesos = self.Z_.sum(axis=0)
        pontos_medios = (self.Z_.T @ F) / pesos[:, None]
        entre = (pesos[:, None] / N) * pontos_medios ** 2
        eta2 = pd.DataFrame(entre, index=self.categories_).groupby(self.category_variable_, sort=False).sum()
        eta2 = eta2 / self.eigenvalues_raw_[:n]
        eta2.columns = _dims_nomes(n, "eta2")
        return eta2

    def variable_table(self, n: int = 2) -> pd.DataFrame:
        """Tabela das variáveis: nº de categorias, contribuição (%) e η² em cada eixo."""
        n = self._dims(n)
        contrib = self.column_contributions(n).groupby(self.category_variable_, sort=False).sum()
        n_cat = pd.Series(self.category_variable_).value_counts(sort=False).rename("n_categorias")
        eta2 = self.variable_eta2(n)
        return pd.concat([n_cat, contrib, eta2], axis=1).loc[eta2.index]

    # ------------------------------------------------------ elementos suplementares
    def project_supplementary_categorical(self, df_sup: pd.DataFrame, n: Optional[int] = None) -> pd.DataFrame:
        """Projeta variáveis categóricas suplementares (ver `suplementares.projetar_categoricas`)."""
        from .suplementares import projetar_categoricas

        return projetar_categoricas(self, df_sup, n)

    def project_supplementary_weighted(self, W: pd.DataFrame, n: Optional[int] = None, n_perm: int = 10_000,
                                       seed: int = 42, progresso=None) -> pd.DataFrame:
        """Projeta categorias suplementares ponderadas, com teste de permutação (ver `suplementares`)."""
        from .suplementares import projetar_ponderadas

        return projetar_ponderadas(self, W, n=n, n_perm=n_perm, seed=seed, progresso=progresso)

    def transform(self, X):
        """Coordenadas de indivíduos suplementares (fórmula de transição; ver `suplementares.projetar_individuos`)."""
        from .suplementares import projetar_individuos

        return projetar_individuos(self, X)

    # ------------------------------------------------- classificação e comparação
    def hierarchical_clustering(self, n_classes: int = 3, n_eixos: Optional[int] = None, consolidar: bool = False,
                                max_iter: int = 100, metodo: str = "ward", linkage=None, n_grupos: int = 300,
                                seed: int = 42) -> pd.Series:
        """Classificação ascendente hierárquica (Ward) sobre as coordenadas dos indivíduos.

        Por padrão usa os eixos com autovalor acima do limiar (1/Q; na ACM específica, a média dos autovalores).
        `consolidar`: depois do corte, cada indivíduo passa à classe de centro mais próximo, até que nenhum mude
        (no máximo `max_iter` passos). O resultado completo (alturas, ganhos de inércia, saltos) fica em `cah_`.
        `metodo`: 'ward' (todos os indivíduos; `linkage` reaproveita uma árvore já calculada) ou 'mista' (k-means em
        `n_grupos` grupos e Ward sobre os grupos, para muitos indivíduos; ver `cah.cah_mista`).
        """
        from .cah import cah_mista, cah_ward

        self._check()
        if n_eixos is None:
            n_eixos = self.n_eixos_interpretaveis()
        Fk = self.F_[:, : max(1, n_eixos)]
        if metodo == "mista":
            self.cah_ = cah_mista(Fk, n_classes=n_classes, consolidar=consolidar, max_iter=max_iter,
                                  indice=self._indice_linhas(), avisos=self.avisos_, n_grupos=n_grupos, seed=seed)
        else:
            self.cah_ = cah_ward(Fk, n_classes=n_classes, consolidar=consolidar, max_iter=max_iter,
                                 indice=self._indice_linhas(), avisos=self.avisos_, Z=linkage)
        self.linkage_ = self.cah_.linkage
        return self.cah_.classes

    def n_eixos_interpretaveis(self) -> int:
        """Número de eixos com autovalor acima do limiar (1/Q, ou a média dos autovalores na ACM específica)."""
        self._check()
        return max(1, int(np.sum(self.eigenvalues_raw_[: self.n_dims_] > self.threshold_)))

    @staticmethod
    def plane_similarity(A: pd.DataFrame, B: pd.DataFrame) -> dict:
        """Similaridade entre duas configurações no plano: RV e Procrustes (ver `robustez.similaridade_plano`)."""
        from .robustez import similaridade_plano

        return similaridade_plano(A, B)

    @staticmethod
    def congruence(A: pd.DataFrame, B: pd.DataFrame) -> pd.Series:
        """Coeficiente de congruência de Tucker, eixo a eixo (ver `robustez.congruencia`)."""
        from .robustez import congruencia

        return congruencia(A, B)
