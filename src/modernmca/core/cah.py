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
    #: CAH mista: grupo do k-means de cada indivíduo (as folhas da árvore são os grupos) e o efetivo de cada grupo
    grupos: np.ndarray | None = None
    tamanhos_grupos: np.ndarray | None = None

    @property
    def mista(self) -> bool:
        return self.grupos is not None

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
             indice=None, avisos: list | None = None, Z: np.ndarray | None = None) -> ResultadoCAH:
    """CAH de Ward sobre as linhas de `F` (coordenadas nos eixos escolhidos), cortada em `n_classes`.

    O algoritmo (linkage de Ward do scipy, `fcluster` com 'maxclust' e o laço de consolidação) é o mesmo do código
    original, para reproduzir as partições já publicadas; `max_iter` só limita o laço. `Z` (opcional) é a linkage já
    calculada para os mesmos `F` (evita refazê-la quando só muda o corte).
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

    if Z is None:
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


def ward_ponderado(centros: np.ndarray, tamanhos: np.ndarray) -> np.ndarray:
    """Linkage de Ward (formato do scipy) de grupos com centro e efetivo: a distância entre dois grupos é
    √(2·n_a·n_b/(n_a+n_b))·‖c_a − c_b‖, a mesma do Ward do scipy (com efetivos 1, dá a mesma árvore). A 4ª coluna
    conta as folhas (grupos) de cada fusão, como o scipy exige; os efetivos entram só nas distâncias."""
    C = np.asarray(centros, dtype=float).copy()
    n = np.asarray(tamanhos, dtype=float).copy()
    m = len(C)
    if m < 2:
        return np.empty((0, 4))
    ids = np.arange(m)
    folhas = np.ones(m)
    ativo = np.ones(m, dtype=bool)
    D = (n[:, None] * n[None, :] / (n[:, None] + n[None, :])) * ((C[:, None, :] - C[None, :, :]) ** 2).sum(-1)
    np.fill_diagonal(D, np.inf)
    Z = np.empty((m - 1, 4))
    proximo = m
    for passo in range(m - 1):
        i, j = divmod(int(np.argmin(D)), m)
        if i > j:
            i, j = j, i
        delta = D[i, j]
        Z[passo] = [min(ids[i], ids[j]), max(ids[i], ids[j]), np.sqrt(2 * delta), folhas[i] + folhas[j]]
        C[i] = (n[i] * C[i] + n[j] * C[j]) / (n[i] + n[j])
        n[i] += n[j]
        folhas[i] += folhas[j]
        ids[i] = proximo
        proximo += 1
        ativo[j] = False
        D[j, :] = D[:, j] = np.inf
        linha = (n[i] * n / (n[i] + n)) * ((C - C[i]) ** 2).sum(axis=1)
        linha[~ativo] = np.inf
        linha[i] = np.inf
        D[i, :] = D[:, i] = linha
    return Z


def _kmeans_mais_mais(X: np.ndarray, k: int, rng: np.random.Generator) -> np.ndarray:
    """Centros iniciais do k-means++ (Arthur; Vassilvitskii, 2007), com a menor distância de cada ponto atualizada a
    cada centro novo (custo proporcional a k·N)."""
    N = len(X)
    centros = [X[int(rng.integers(N))]]
    d2 = ((X - centros[0]) ** 2).sum(axis=1)
    for _ in range(1, k):
        soma = d2.sum()
        i = int(rng.integers(N)) if soma <= 0 else int(rng.choice(N, p=d2 / soma))
        centros.append(X[i])
        d2 = np.minimum(d2, ((X - X[i]) ** 2).sum(axis=1))
    return np.vstack(centros)


def cah_mista(F, n_classes: int = 3, consolidar: bool = False, max_iter: int = 100, k_max: int = 6, indice=None,
              avisos: list | None = None, n_grupos: int = 300, seed: int = 42) -> ResultadoCAH:
    """CAH mista, para muitos indivíduos: k-means em `n_grupos` grupos (`default_rng(seed)`), Ward ponderado sobre os
    centros dos grupos (as folhas da árvore) e o corte em `n_classes`. A memória cresce com o número de grupos, não
    com o de indivíduos. A consolidação (opcional) realoca cada indivíduo ao centro de classe mais próximo."""
    from scipy.cluster.hierarchy import fcluster
    from scipy.cluster.vq import kmeans2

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
    rng = np.random.default_rng(seed)
    iniciais = _kmeans_mais_mais(Fk, min(int(n_grupos), N), rng)
    _, rotulos_km = kmeans2(Fk, iniciais, minit="matrix", seed=rng)
    usados, grupos = np.unique(rotulos_km, return_inverse=True)
    tamanhos = np.bincount(grupos)
    centros = np.vstack([Fk[grupos == g].mean(axis=0) for g in range(len(usados))])
    Z = ward_ponderado(centros, tamanhos)
    k_efetivo = min(n_classes, len(usados))
    rotulos = fcluster(Z, t=k_efetivo, criterion="maxclust")[grupos] if len(usados) > 1 else np.ones(N, int)
    corte = rotulos.copy()
    iteracoes, convergiu = 0, True
    if consolidar:
        convergiu = False
        while iteracoes < max_iter:
            classes_ord = np.unique(rotulos)
            C = np.vstack([Fk[rotulos == g].mean(axis=0) for g in classes_ord])
            novos = classes_ord[np.argmin(((Fk[:, None, :] - C[None, :, :]) ** 2).sum(-1), axis=1)]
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
        inercia_total=total, inercia_entre=entre, iteracoes_consolidacao=iteracoes, convergiu=convergiu,
        grupos=grupos, tamanhos_grupos=tamanhos)


COLUNAS_CARACTERIZACAO = ["classe", "tipo", "variavel", "categoria", "rotulo", "n_classe", "n_na_classe",
                          "pct_na_classe", "pct_geral", "v_teste", "p_valor"]


def caracterizar_classes(classes: pd.Series, ativas: pd.DataFrame, suplementares: pd.DataFrame | None = None,
                         rotulos: Mapping[str, str] | None = None) -> pd.DataFrame:
    """Categorias sobre e sub-representadas em cada classe (valor-teste hipergeométrico).

    Para a categoria j e a classe k, com n_j indivíduos na categoria, n_k na classe e n_kj nas duas, entre os n
    indivíduos com valor na variável: v = (n_kj − n_k n_j / n) / dp, em que dp² = n_k (n − n_k)/(n − 1) ·
    (n_j/n)(1 − n_j/n) é a variância hipergeométrica. |v| ≥ 2 serve de referência. `p_valor` é a probabilidade
    hipergeométrica exata (unilateral, no sentido do desvio).

    As contagens saem de uma tabela cruzada por variável e as contas são feitas em vetor, com as mesmas operações (e
    na mesma ordem) do cálculo casela a casela.
    """
    from scipy.stats import hypergeom
    rotulos = rotulos or {}
    ordem_classes = sorted(classes.unique())
    partes = []
    for tipo, base in (("ativa", ativas), ("suplementar", suplementares)):
        if base is None:
            continue
        base = base.reindex(classes.index)
        for var in base.columns:
            validos = base[var].dropna()
            n_val = len(validos)
            if n_val == 0:
                continue
            cont = pd.crosstab(classes.loc[validos.index], validos).reindex(index=ordem_classes, fill_value=0)
            # linhas da saída na ordem categoria → classe, como no laço original
            nkj = cont.to_numpy(dtype=np.int64).T  # categorias × classes
            nj = nkj.sum(axis=1, keepdims=True)
            nk = nkj.sum(axis=0, keepdims=True)
            nj, nk = np.broadcast_to(nj, nkj.shape), np.broadcast_to(nk, nkj.shape)
            esp = nk * nj / n_val
            if n_val > 1:
                var_h = nk * (n_val - nk) / (n_val - 1) * (nj / n_val) * (1 - nj / n_val)
            else:
                var_h = np.zeros(nkj.shape)
            with np.errstate(invalid="ignore", divide="ignore"):
                vt = np.where(var_h > 0, (nkj - esp) / np.sqrt(np.where(var_h > 0, var_h, 1.0)), 0.0)
                pct = np.where(nk > 0, 100 * nkj / np.where(nk > 0, nk, 1), np.nan)
            acima = nkj >= esp
            p = np.where(acima, hypergeom.sf(nkj - 1, n_val, nj, nk), hypergeom.cdf(nkj, n_val, nj, nk))
            cats = [nome_categoria(var, c) for c in cont.columns]
            n_cat, n_cl = nkj.shape
            partes.append(pd.DataFrame({
                "classe": np.tile(np.asarray(ordem_classes, dtype=object), n_cat),
                "tipo": tipo, "variavel": var,
                "categoria": np.repeat(np.asarray(cats, dtype=object), n_cl),
                "rotulo": np.repeat(np.asarray([rotulos.get(c, c) for c in cats], dtype=object), n_cl),
                "n_classe": nk.ravel(), "n_na_classe": nkj.ravel(), "pct_na_classe": pct.ravel(),
                "pct_geral": (100 * nj / n_val).ravel(), "v_teste": vt.ravel(), "p_valor": p.ravel().astype(float)}))
    if not partes:
        return pd.DataFrame(columns=COLUNAS_CARACTERIZACAO)
    tab = pd.concat(partes, ignore_index=True)
    tab["classe"] = tab["classe"].infer_objects()
    return tab.sort_values(["classe", "v_teste"], ascending=[True, False], kind="stable")


def tipicos_e_desviantes(F: pd.DataFrame, classes: pd.Series, coordenadas: pd.DataFrame | None = None) -> pd.DataFrame:
    """Distância de cada indivíduo ao centro da sua classe e ao centro da classe mais próxima (nos eixos de `F`).

    `razao` = própria / mais próxima: perto de 0, indivíduo típico; perto de 1 ou acima, indivíduo na fronteira
    (desviante). `coordenadas` (opcional) é juntada à tabela, por exemplo as coordenadas no plano 1×2.
    """
    F = F.loc[classes.index]
    centros = F.groupby(classes).mean()
    X, C = F.to_numpy(), centros.to_numpy()
    pos = centros.index.get_indexer(classes.to_numpy())
    norma = np.linalg.norm
    propria = [norma(X[i] - C[pos[i]]) for i in range(len(X))]
    outra = [min((norma(X[i] - C[j]) for j in range(len(C)) if j != pos[i]), default=np.nan) for i in range(len(X))]
    dist = pd.DataFrame({"classe": classes, "dist_centro_propria": propria, "dist_centro_mais_proxima_outra": outra},
                        index=F.index)
    dist["razao"] = dist["dist_centro_propria"] / dist["dist_centro_mais_proxima_outra"]
    if coordenadas is not None:
        dist = dist.join(coordenadas)
    return dist.sort_values(["classe", "dist_centro_propria"], kind="stable")


def perfil_classes(classes: pd.Series, dados: pd.DataFrame) -> pd.DataFrame:
    """Contagens de cada categoria em cada classe (uma tabela cruzada por variável, lado a lado)."""
    return pd.concat({v: pd.crosstab(classes, dados[v].reindex(classes.index)) for v in dados.columns}, axis=1)
