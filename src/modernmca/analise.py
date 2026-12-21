"""Execução de um projeto: dados → ACM → CAH → suplementares → testes → tabelas e figuras.

Usada pela linha de comando (`modernmca gerar`) e pela interface. Cada etapa guarda o resultado num atributo, e as
figuras são geradas sob demanda (`figura(espec)`), a partir da lista do projeto ou da lista padrão.
"""
from __future__ import annotations

import warnings
from collections.abc import Callable
from itertools import combinations

import numpy as np
import pandas as pd

from .core import cah as cah_mod
from .core import entradas, robustez, tabelas, testes
from .core.avisos import AvisoACM, ErroACM
from .core.mca import ModernMCA
from .i18n import idioma_atual, idioma_de
from .projeto import Projeto

Progresso = Callable[[str, int, int], None]


def ler_pesos(caminho) -> pd.DataFrame:
    """Tabela de pesos (indivíduos × categorias suplementares): a primeira coluna identifica os indivíduos."""
    bruta = entradas.ler_tabela(caminho)
    bruta = bruta.set_index(bruta.columns[0])
    return bruta.apply(lambda s: pd.to_numeric(s.astype(str).str.replace(",", ".", regex=False), errors="coerce"))


class Analise:
    """Resultados de um projeto. Depois de `executar()`: `modelo`, `classes` (numeração de exibição), `cah`,
    `sup_categoricas`, `sup_ponderados`, `individuos_sup`, e os testes (`associacoes`, `classe_x`,
    `circularidade`, `kruskal`, `correlacoes`, `robustez`)."""

    def __init__(self, projeto: Projeto | dict):
        self.projeto = projeto if isinstance(projeto, Projeto) else Projeto(projeto)
        self.avisos: list = []
        self.leitura = None
        self.modelo: ModernMCA | None = None
        self.classes = self.classes_brutas = self.cah = None
        self.sup_categoricas = self.sup_ponderados = self.individuos_sup = None
        self.associacoes = self.classe_x = self.circularidade = self.kruskal = self.correlacoes = None
        self.robustez = None

    # ------------------------------------------------------------------ dados
    @property
    def cfg(self) -> dict:
        return self.projeto.dados

    def carregar_dados(self, recarregar: bool = False):
        if self.leitura is None or recarregar:
            d = self.cfg["dados"]
            self.leitura = entradas.carregar(self.projeto.caminho_dados(), formato=d["formato"],
                                             coluna_id=d["coluna_id"], separador=d["separador"],
                                             posicao=d["posicao"], planilha=d["planilha"],
                                             agrupamento=d["agrupamento"])
            self.avisos += self.leitura.avisos
        return self.leitura

    def variaveis_por_papel(self, papel: str) -> list[str]:
        V = self.carregar_dados().variaveis
        return [v for v in V.columns if self.projeto.papel(v) == papel]

    def parametros_acm(self) -> dict:
        a = self.cfg["analise"]
        ativas = self.variaveis_por_papel("ativa")
        passivas = [c for c, e in self.cfg["categorias"].items() if e.get("passiva")]
        return dict(n_components=int(a["n_eixos"]), correction=a["correcao"], passive_categories=passivas or None,
                    missing={v: self.projeto.variavel(v).get("faltantes", "raise") for v in ativas})

    # ------------------------------------------------------------------ execução
    def executar(self, testes_estatisticos: bool | None = None, progresso: Progresso | None = None) -> "Analise":
        """Roda todas as etapas. Os avisos de cada etapa ficam em `self.avisos`."""
        with warnings.catch_warnings(record=True) as registro:
            warnings.simplefilter("always", AvisoACM)
            self._executar(testes_estatisticos, progresso)
        vistos = {id(a) for a in self.avisos}
        self.avisos += [w.message for w in registro if isinstance(w.message, AvisoACM) and id(w.message) not in vistos]
        return self

    def _etapa(self, progresso, nome, i, n):
        if progresso is not None:
            progresso(nome, i, n)

    def _executar(self, testes_estatisticos, progresso):
        V = self.carregar_dados().variaveis
        a, c = self.cfg["analise"], self.cfg["classificacao"]
        ativas = self.variaveis_por_papel("ativa")
        if len(ativas) < 2:
            raise ErroACM("erro.poucas_variaveis", q=len(ativas))
        self._etapa(progresso, "acm", 0, 1)
        self.modelo = ModernMCA(**self.parametros_acm()).fit(V[ativas])
        if a.get("orientacao"):
            self.modelo.orientar({int(k): (v[0], int(v[1])) for k, v in a["orientacao"].items()})
        if a.get("inverter"):
            self.modelo.inverter(a["inverter"])
        plano = tuple(a["plano"])
        if max(plano) >= self.modelo.n_dims_:
            raise ErroACM("erro.eixo_inexistente", eixo=max(plano) + 1, n=self.modelo.n_dims_)

        if c.get("ativa", True):
            self._etapa(progresso, "cah", 0, 1)
            n_eixos = c.get("n_eixos")
            k = c.get("k")
            if not k:
                self.modelo.hierarchical_clustering(2, n_eixos, False)
                k = self.modelo.cah_.k_sugerido
            self.classes_brutas = self.modelo.hierarchical_clustering(int(k), n_eixos, c.get("consolidar", True))
            self.cah = self.modelo.cah_
            renum = {str(k_): int(v) for k_, v in (c.get("renumerar") or {}).items()}
            self.classes = self.classes_brutas.map(lambda x: renum.get(str(x), int(x))).rename("classe")
            if self.classes.nunique() != self.classes_brutas.nunique():
                raise ErroACM("erro.renumerar_classes")

        n_plano = max(plano) + 1
        sup = self.variaveis_por_papel("suplementar")
        if sup:
            self._etapa(progresso, "suplementares", 0, 1)
            self.sup_categoricas = self.modelo.project_supplementary_categorical(V[sup], n=n_plano)
        s = self.cfg["suplementares"]
        if s.get("ponderados"):
            pond = s["ponderados"]
            W = ler_pesos(self.projeto.caminho_dados(pond))
            if pd.api.types.is_integer_dtype(V.index):
                W.index = W.index.astype(int)
            def passo(i, n):
                self._etapa(progresso, "ponderados", i, n)
            self.sup_ponderados = self.modelo.project_supplementary_weighted(
                W, n=n_plano, n_perm=int(s["n_perm"]), seed=int(s["seed"]), progresso=passo)
            rot = pond.get("rotulos") or {}
            self.sup_ponderados.insert(0, "rotulo", [rot.get(str(i), str(i)) for i in self.sup_ponderados.index])
        if s.get("individuos"):
            ind = entradas.carregar(self.projeto.caminho_dados(s["individuos"]))
            self.individuos_sup = self.modelo.transform(ind.variaveis)

        t = self.cfg["testes"]
        if (t.get("ativo", True) if testes_estatisticos is None else testes_estatisticos):
            self._testes(V, ativas, sup, progresso)

    def _testes(self, V, ativas, sup, progresso):
        t, c = self.cfg["testes"], self.cfg["classificacao"]
        n_perm, seed = int(t["n_perm"]), int(t["seed"])
        variaveis = ativas + sup
        pares = list(combinations(variaveis, 2)) if t.get("pares", "todos") == "todos" else \
            [tuple(p) for p in t["pares"]]
        dados = V.loc[self.modelo.row_index_]

        def passo(nome):
            return lambda i, n: self._etapa(progresso, nome, i, n)

        self.associacoes = testes.matriz_associacoes(dados, pares, n_perm=n_perm, seed=seed, ativas=ativas,
                                                     limiar=float(t.get("limiar_redundancia", 0.7)),
                                                     progresso=passo("associacoes"))
        if self.classes is not None and t.get("classe", True):
            nomeadas = self.classes.map(self.nome_classe).rename("classe")
            self.classe_x = testes.classe_x_variaveis(nomeadas, dados[variaveis], n_perm=n_perm, seed=seed)
            circ = []
            for var in t.get("circularidade") or []:
                r = testes.teste_circularidade(
                    V.loc[self.modelo.row_index_, ativas], var, n_classes=self.cah.n_classes,
                    n_eixos=c.get("n_eixos"), consolidar=c.get("consolidar", True),
                    parametros_acm=self.parametros_acm(), n_perm=n_perm, seed=seed, classes_com=self.classes_brutas)
                circ.append(r.assign(variavel=var).set_index("variavel", append=True))
            self.circularidade = pd.concat(circ) if circ else None
        numericas = self.variaveis_por_papel("numerica")
        if numericas:
            n_plano = max(self.cfg["analise"]["plano"]) + 1
            coords = self.modelo.row_coordinates(n_plano)
            kw, corr = {}, []
            for var in numericas:
                x = V.loc[self.modelo.row_index_, var]
                if self.classes is not None:
                    kw[var] = testes.kruskal_wallis(self.classes, x, n_perm=n_perm, seed=seed)
                corr.append(testes.correlacoes_eixos(coords, x, n_perm=n_perm, seed=seed)
                            .assign(variavel=var).rename_axis("eixo").set_index("variavel", append=True))
            self.kruskal = pd.DataFrame(kw).T.rename_axis("variavel") if kw else None
            self.correlacoes = pd.concat(corr).swaplevel() if corr else None
        if t.get("robustez", True) and len(ativas) > 2:
            self.robustez = robustez.retirar_cada_variavel(
                V.loc[self.modelo.row_index_, ativas], self.parametros_acm(), classes_ref=self.classes,
                n_classes=self.cah.n_classes if self.cah else None, n_eixos=c.get("n_eixos"),
                consolidar=c.get("consolidar", True), referencia=self.modelo, progresso=passo("robustez"))

    # ------------------------------------------------------------------ classes
    def nome_classe(self, c) -> str:
        nomes = self.cfg["classificacao"].get("nomes") or {}
        return nomes.get(str(c)) or nomes.get(c) or str(c)

    def nomes_classes(self) -> dict:
        if self.classes is None:
            return {}
        return {int(c): self.nome_classe(c) for c in sorted(self.classes.unique())}

    # ------------------------------------------------------------------ tabelas
    def tabelas(self) -> dict[str, pd.DataFrame]:
        """Todas as tabelas de resultado, por identificador estável."""
        m = self.modelo
        n = max(max(self.cfg["analise"]["plano"]) + 1, 2)
        rot = self.projeto.rotulos()
        V = self.leitura.variaveis
        out = {
            "autovalores": tabelas.tabela_autovalores(m),
            "categorias": tabelas.tabela_categorias(m, n, rot),
            "acima_da_media": tabelas.tabela_acima_da_media(m, tuple(self.cfg["analise"]["plano"]), rot),
            "variaveis": tabelas.tabela_variaveis(m, n),
            "individuos": tabelas.tabela_individuos(m, n),
        }
        if self.sup_categoricas is not None:
            out["suplementares_categoricas"] = self.sup_categoricas.assign(
                rotulo=[rot.get(i, i) for i in self.sup_categoricas.index])
        if self.sup_ponderados is not None:
            out["suplementares_ponderados"] = self.sup_ponderados
        if self.individuos_sup is not None:
            out["individuos_suplementares"] = self.individuos_sup
        if self.classes is not None:
            nomes = self.nomes_classes()
            out["cah_classes"] = tabelas.tabela_classes(self.classes, nomes)
            out["cah_fusoes"] = tabelas.tabela_fusoes(self.cah)
            out["cah_resumo"] = self.cah.resumo().to_frame()
            nomeadas = self.classes.map(self.nome_classe)
            ativas = self.variaveis_por_papel("ativa")
            sup = self.variaveis_por_papel("suplementar")
            out["cah_caracterizacao"] = cah_mod.caracterizar_classes(
                nomeadas, V.loc[m.row_index_, ativas], V.loc[m.row_index_, sup] if sup else None, rot)
            F = pd.DataFrame(m.F_[:, : self.cah.n_eixos], index=m.row_index_)
            out["cah_tipicos"] = cah_mod.tipicos_e_desviantes(F, nomeadas, m.row_coordinates(2))
            out["cah_perfil"] = cah_mod.perfil_classes(nomeadas, V.loc[m.row_index_, ativas + sup])
        for nome in ("associacoes", "classe_x", "circularidade", "kruskal", "correlacoes", "robustez"):
            valor = getattr(self, nome)
            if valor is not None:
                out[nome] = valor
        return out

    # ------------------------------------------------------------------ figuras
    def idioma_figuras(self) -> str:
        return idioma_de(self.cfg["figuras"].get("idioma") or idioma_atual())

    def limites_comuns(self):
        f = self.cfg["figuras"].get("limites_comuns") or {}
        margens = list(f.get("margens", [0.09, 0.18, 0.09, 0.09]))
        plano = tuple(self.cfg["analise"]["plano"])
        coords = self.modelo.row_coordinates(max(plano) + 1)
        if f.get("relativas", True):
            ax, ay = np.ptp(coords.iloc[:, plano[0]]), np.ptp(coords.iloc[:, plano[1]])
            margens = [margens[0] * ax, margens[1] * ax, margens[2] * ay, margens[3] * ay]
        from .viz.individuos import limites_comuns

        return limites_comuns(coords, plano, margens)

    def especificacoes_figuras(self) -> list[dict]:
        lista = self.cfg["figuras"].get("lista")
        if lista:
            return [dict(e) for e in lista]
        tem_sup = self.sup_categoricas is not None or self.sup_ponderados is not None
        esp = [{"id": "nuvem_categorias", "tipo": "categorias", "suplementares": tem_sup}]
        if tem_sup:
            esp.append({"id": "nuvem_categorias_ativas", "tipo": "categorias", "suplementares": False})
        esp.append({"id": "nuvem_individuos", "tipo": "individuos", "contornos": True, "limites": "comuns"})
        if self.sup_ponderados is not None:
            esp.append({"id": "individuos_suplementares", "tipo": "individuos", "contornos": True,
                        "suplementares": True})
        if self.classes is not None:
            esp += [{"id": f"destaque_classe_{c}", "tipo": "individuos", "destacar": c, "limites": "comuns"}
                    for c in sorted(self.classes.unique())]
            esp += [{"id": "dendrograma", "tipo": "dendrograma"}, {"id": "saltos", "tipo": "saltos"}]
        esp.append({"id": "autovalores", "tipo": "autovalores"})
        if self.associacoes is not None and len(self.associacoes):
            esp.append({"id": "associacoes", "tipo": "associacoes"})
        return esp

    def _suplementares_categorias(self, pedido) -> pd.DataFrame | None:
        if not pedido:
            return None
        fontes = ["categoricas", "ponderados"] if pedido is True else list(pedido)
        partes = []
        rot = self.projeto.rotulos()
        if "categoricas" in fontes and self.sup_categoricas is not None:
            partes.append(self.sup_categoricas.assign(rotulo=[rot.get(i, i) for i in self.sup_categoricas.index]))
        if "ponderados" in fontes and self.sup_ponderados is not None:
            prefixo = (self.cfg["suplementares"]["ponderados"] or {}).get("prefixo_rotulo") or ""
            partes.append(self.sup_ponderados.assign(rotulo=prefixo + self.sup_ponderados["rotulo"].astype(str)))
        return pd.concat(partes) if partes else None

    def _legenda_suplementares(self) -> str | None:
        pond = self.cfg["suplementares"].get("ponderados") or {}
        return self.cfg["figuras"].get("legenda_suplementares") or pond.get("legenda")

    def figura(self, espec: dict, ajustar: bool | None = None):
        """Gera uma figura (`FiguraACM`) a partir da especificação."""
        from .viz import associacoes as viz_assoc
        from .viz import autovalores as viz_auto
        from .viz import cah as viz_cah
        from .viz.categorias import nuvem_categorias
        from .viz.individuos import nuvem_individuos

        f, a = self.cfg["figuras"], self.cfg["analise"]
        if ajustar is None:
            ajustar = espec.get("ajustar_rotulos", f.get("ajustar_rotulos", True))
        comum = dict(idioma=self.idioma_figuras(), fonte=f.get("fonte", "DejaVu Serif"),
                     tamanho_fonte=f.get("tamanho_fonte", 12))
        plano = tuple(espec.get("plano", a["plano"]))
        tipo = espec["tipo"]
        figsize = tuple(espec["figsize"]) if espec.get("figsize") else None
        desloc = self.projeto.deslocamentos(espec["id"])
        if tipo == "categorias":
            cats = self.cfg["categorias"]
            estilos = {c: {k: e.get(k) for k in ("marcador", "cor", "tamanho")} for c, e in cats.items()}
            forcar = {c: e["modo_rotulo"] for c, e in cats.items() if e.get("modo_rotulo") in ("mostrar", "esconder")}
            return nuvem_categorias(
                self.modelo, plano, rotulos=self.projeto.rotulos(), grupos=self.projeto.grupos(),
                preset=f.get("preset", "dissertacao"), estilos_categoria=estilos,
                criterio=espec.get("criterio", a["criterio_rotulos"]),
                valor_criterio=espec.get("valor_criterio", a.get("valor_criterio")),
                abaixo=espec.get("abaixo", a.get("abaixo_criterio", "esmaecer")), forcar=forcar,
                suplementares=self._suplementares_categorias(espec.get("suplementares")),
                rotulo_suplementares=self._legenda_suplementares(),
                mostrar_individuos=espec.get("mostrar_individuos", False), titulo=espec.get("titulo"),
                titulo_legenda=f.get("titulo_legenda"), figsize=figsize or (14, 12), deslocamentos=desloc,
                ajustar=ajustar, **comum)
        if tipo == "individuos":
            limites = espec.get("limites")
            if limites == "comuns":
                limites = self.limites_comuns()
            sup = self.sup_ponderados if espec.get("suplementares") else None
            usar_classes = espec.get("classes", True) and self.classes is not None
            return nuvem_individuos(
                self.modelo, plano, classes=self.classes if usar_classes else None,
                nomes_classes=self.nomes_classes(), contornos=espec.get("contornos", False) and usar_classes,
                destacar=espec.get("destacar"), limites=limites, suplementares=sup,
                rotulo_suplementares=self._legenda_suplementares(), rotulos=espec.get("rotulos", "auto"),
                figsize=figsize or (13, 11), deslocamentos=desloc, ajustar=ajustar, titulo=espec.get("titulo"),
                **comum)
        if tipo == "dendrograma":
            return viz_cah.dendrograma(self.cah, self.cah.n_classes, **comum)
        if tipo == "saltos":
            return viz_cah.grafico_saltos(self.cah, **comum)
        if tipo == "autovalores":
            return viz_auto.grafico_autovalores(self.modelo, **comum)
        if tipo == "associacoes":
            if self.associacoes is None or not len(self.associacoes):
                raise ErroACM("erro.sem_associacoes")
            nomes = {v: e.get("nome") for v, e in self.cfg["variaveis"].items() if e.get("nome")}
            return viz_assoc.mapa_associacoes(self.associacoes, nomes, **comum)
        raise ErroACM("erro.tipo_figura", tipo=tipo)

    def mapa_interativo(self):
        from .viz.interativo import mapa_interativo

        return mapa_interativo(self.modelo, tuple(self.cfg["analise"]["plano"]), rotulos=self.projeto.rotulos(),
                               grupos=self.projeto.grupos(), preset=self.cfg["figuras"].get("preset", "dissertacao"),
                               suplementares=self._suplementares_categorias(True), classes=self.classes,
                               nomes_classes=self.nomes_classes(), idioma=self.idioma_figuras())
