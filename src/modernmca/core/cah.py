"""Classificação ascendente hierárquica (Ward) sobre as coordenadas da ACM, consolidação e caracterização das classes.

* `cah_ward`: árvore de Ward (scipy), corte em k classes (`fcluster`), consolidação opcional (cada indivíduo passa à
  classe de centro mais próximo, até estabilizar), alturas e ganhos de inércia de cada fusão, saltos e o k sugerido
  pelo maior salto, inércia entre classes.
* `caracterizar_classes`: categorias sobre e sub-representadas em cada classe, pelo valor-teste hipergeométrico
  (Lebart; Morineau; Piron, 1995).
* `tipicos_e_desviantes`: distância de cada indivíduo ao centro da própria classe e ao centro da classe mais próxima.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .avisos import ErroACM, avisar
from .entradas import nome_categoria


@dataclass
class ResultadoCAH:
    """Resultado da classificação. As alturas e os ganhos estão da última fusão para a primeira."""

    classes: pd.Series
    classes_corte: pd.Series
    linkage: np.ndarray
    n_eixos: int
    alturas: np.ndarray
    ganhos_inercia: np.ndarray
    saltos: pd.Series
    k_sugerido: int
    inercia_total: float
    inercia_entre: float
    iteracoes_consolidacao: int
    convergiu: bool

    @property
    def pct_inercia_entre(self) -> float:
        return 100 * self.inercia_entre / self.inercia_total if self.inercia_total > 0 else np.nan

    @property
    def n_classes(self) -> int:
        return int(self.classes.nunique())

    def tabela_fusoes(self) -> pd.DataFrame:
        """Uma linha por fusão (da última para a primeira): nº de classes depois da fusão, altura (Ward, scipy),
        ganho de inércia Δ = h²/(2N) e a parcela (%) da inércia total."""
        n = len(self.alturas)
        return pd.DataFrame({
            "n_classes_depois": np.arange(1, n + 1),
            "altura": self.alturas,
            "ganho_inercia": self.ganhos_inercia,
            "pct_ganho_inercia": 100 * self.ganhos_inercia / self.inercia_total,
        }, index=pd.RangeIndex(1, n + 1, name="fusao"))

    def resumo(self, nomes: Mapping | None = None, n_alturas: int = 5) -> pd.Series:
        """Eixos usados, % de inércia entre classes, efetivo de cada classe e as últimas alturas de fusão."""
        cont = self.classes.value_counts().sort_index()
        return pd.Series({
            "eixos_usados": self.n_eixos,
            "pct_inercia_entre_classes": self.pct_inercia_entre,
            "k_sugerido": self.k_sugerido,
            **{f"n_{(nomes or {}).get(c, c)}": int(v) for c, v in cont.items()},
            **{f"altura_fusao_{i + 1}": h for i, h in enumerate(self.alturas[:n_alturas])},
        }, name="valor")


def inercia_entre_classes(F: np.ndarray, rotulos: np.ndarray) -> tuple[float, float]:
    """(inércia total, inércia entre classes) da nuvem F com pesos 1/N."""
    F = np.asarray(F, dtype=float)
    N = F.shape[0]
    centro = F.mean(axis=0)
    total = ((F - centro) ** 2).sum() / N
    entre = sum((rotulos == g).sum() * ((F[rotulos == g].mean(axis=0) - centro) ** 2).sum()
                for g in np.unique(rotulos)) / N
    return float(total), float(entre)


def saltos_alturas(alturas_desc: np.ndarray, k_max: int = 6) -> pd.Series:
    """Salto de altura que define k classes: h(fusão de k em k−1) − h(fusão de k+1 em k), para k = 2..k_max."""
    k_max = min(k_max, len(alturas_desc))
    return pd.Series({k: alturas_desc[k - 2] - alturas_desc[k - 1] for k in range(2, k_max + 1)}, name="salto",
                     dtype=float)


def cah_ward(F, n_classes: int = 3, consolidar: bool = False, max_iter: int = 100, k_max: int = 6,
             indice=None, avisos: list | None = None) -> ResultadoCAH:
    """CAH de Ward sobre as linhas de `F` (coordenadas nos eixos escolhidos), cortada em `n_classes`.

    O algoritmo (linkage de Ward do scipy, `fcluster` com 'maxclust' e o laço de consolidação) é o mesmo do código
    original, para reproduzir as partições já publicadas; `max_iter` só limita o laço.
    """
    from scipy.cluster.hierarchy import fcluster, linkage
    if indice is None and isinstance(F, (pd.DataFrame, pd.Series)):
        indice = F.index
    Fk = np.asarray(F, dtype=float)
    if Fk.ndim == 1:
        Fk = Fk[:, None]
    N = Fk.shape[0]
    if N < 2:
        raise ErroACM("erro.poucos_individuos", n=N)
    n_classes = int(n_classes)
    if not 1 <= n_classes <= N:
        raise ErroACM("erro.n_classes", k=n_classes, n=N)
    indice = pd.RangeIndex(N) if indice is None else pd.Index(indice)

    Z = linkage(Fk, method="ward")
    rotulos = fcluster(Z, t=n_classes, criterion="maxclust")
    corte = rotulos.copy()
    iteracoes, convergiu = 0, True
    if consolidar:
        convergiu = False
        while iteracoes < max_iter:
            centros = {g: Fk[rotulos == g].mean(axis=0) for g in np.unique(rotulos)}
            novos = np.array([min(centros, key=lambda g: ((x - centros[g]) ** 2).sum()) for x in Fk])
            iteracoes += 1
            if (novos == rotulos).all():
                convergiu = True
                break
            rotulos = novos
        if not convergiu:
            avisar("aviso.consolidacao_sem_convergir", avisos, max_iter=max_iter)
    if len(np.unique(rotulos)) < len(np.unique(corte)):
        avisar("aviso.classe_esvaziada", avisos, antes=len(np.unique(corte)), depois=len(np.unique(rotulos)))

    alturas = Z[::-1, 2].copy()
    total, entre = inercia_entre_classes(Fk, rotulos)
    saltos = saltos_alturas(alturas, k_max)
    return ResultadoCAH(
        classes=pd.Series(rotulos, index=indice, name="classe"),
        classes_corte=pd.Series(corte, index=indice, name="classe"),
        linkage=Z, n_eixos=Fk.shape[1], alturas=alturas, ganhos_inercia=alturas ** 2 / (2 * N),
        saltos=saltos, k_sugerido=int(saltos.idxmax()) if len(saltos) else 1,
        inercia_total=total, inercia_entre=entre, iteracoes_consolidacao=iteracoes, convergiu=convergiu)


def caracterizar_classes(classes: pd.Series, ativas: pd.DataFrame, suplementares: pd.DataFrame | None = None,
                         rotulos: Mapping[str, str] | None = None) -> pd.DataFrame:
    """Categorias sobre e sub-representadas em cada classe (valor-teste hipergeométrico).

    Para a categoria j e a classe k, com n_j indivíduos na categoria, n_k na classe e n_kj nas duas, entre os n
    indivíduos com valor na variável: v = (n_kj − n_k n_j / n) / dp, em que dp² = n_k (n − n_k)/(n − 1) ·
    (n_j/n)(1 − n_j/n) é a variância hipergeométrica. |v| ≥ 2 serve de referência. `p_valor` é a probabilidade
    hipergeométrica exata (unilateral, no sentido do desvio).
    """
    from scipy.stats import hypergeom
    rotulos = rotulos or {}
    linhas = []
    for tipo, base in (("ativa", ativas), ("suplementar", suplementares)):
        if base is None:
            continue
        base = base.reindex(classes.index)
        for var in base.columns:
            validos = base[var].dropna()
            n_val = len(validos)
            for cat, mask in validos.groupby(validos).groups.items():
                chave = nome_categoria(var, cat)
                membros = set(mask)
                nj = len(membros)
                for c in sorted(classes.unique()):
                    cls = set(classes.index[classes == c]) & set(validos.index)
                    nk, nkj = len(cls), len(cls & membros)
                    esp = nk * nj / n_val
                    var_h = nk * (n_val - nk) / (n_val - 1) * (nj / n_val) * (1 - nj / n_val) if n_val > 1 else 0
                    vt = (nkj - esp) / np.sqrt(var_h) if var_h > 0 else 0.0
                    dist = hypergeom(n_val, nj, nk)
                    p = dist.sf(nkj - 1) if nkj >= esp else dist.cdf(nkj)
                    linhas.append({"classe": c, "tipo": tipo, "variavel": var, "categoria": chave,
                                   "rotulo": rotulos.get(chave, chave), "n_classe": nk, "n_na_classe": nkj,
                                   "pct_na_classe": 100 * nkj / nk if nk else np.nan,
                                   "pct_geral": 100 * nj / n_val, "v_teste": vt, "p_valor": float(p)})
    return pd.DataFrame(linhas).sort_values(["classe", "v_teste"], ascending=[True, False], kind="stable")


def tipicos_e_desviantes(F: pd.DataFrame, classes: pd.Series, coordenadas: pd.DataFrame | None = None) -> pd.DataFrame:
    """Distância de cada indivíduo ao centro da sua classe e ao centro da classe mais próxima (nos eixos de `F`).

    `razao` = própria / mais próxima: perto de 0, indivíduo típico; perto de 1 ou acima, indivíduo na fronteira
    (desviante). `coordenadas` (opcional) é juntada à tabela, por exemplo as coordenadas no plano 1×2.
    """
    F = F.loc[classes.index]
    centros = F.groupby(classes).mean()
    propria = [np.linalg.norm(F.loc[i] - centros.loc[classes[i]]) for i in F.index]
    outra = [min((np.linalg.norm(F.loc[i] - centros.loc[c]) for c in centros.index if c != classes[i]), default=np.nan)
             for i in F.index]
    dist = pd.DataFrame({"classe": classes, "dist_centro_propria": propria, "dist_centro_mais_proxima_outra": outra},
                        index=F.index)
    dist["razao"] = dist["dist_centro_propria"] / dist["dist_centro_mais_proxima_outra"]
    if coordenadas is not None:
        dist = dist.join(coordenadas)
    return dist.sort_values(["classe", "dist_centro_propria"], kind="stable")


def perfil_classes(classes: pd.Series, dados: pd.DataFrame) -> pd.DataFrame:
    """Contagens de cada categoria em cada classe (uma tabela cruzada por variável, lado a lado)."""
    return pd.concat({v: pd.crosstab(classes, dados[v].reindex(classes.index)) for v in dados.columns}, axis=1)
