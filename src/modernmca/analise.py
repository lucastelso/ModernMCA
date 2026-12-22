"""Execução de um projeto: dados → ACM → CAH → suplementares → testes → tabelas e figuras.

Usada pela linha de comando (`modernmca gerar`) e pela interface. Cada etapa guarda o resultado num atributo, e as
figuras são geradas sob demanda (`figura(espec)`), a partir da lista do projeto ou da lista padrão.

Recálculo por etapas: `executar(anterior=...)` compara a assinatura de cada etapa (as partes do projeto de que ela
depende) com a da análise anterior e reaproveita o resultado quando nada mudou. Mudar uma cor, um rótulo ou a fonte
não refaz a ACM, a CAH nem as permutações dos ponderados; os resultados dos testes que já rodaram também continuam
valendo enquanto os dados, os papéis e as classes forem os mesmos.
"""
from __future__ import annotations

import copy
import json
import os
import warnings
from collections.abc import Callable
from contextlib import contextmanager
from itertools import combinations

import numpy as np
import pandas as pd

from .core import cah as cah_mod
from .core import entradas, robustez, tabelas, testes
from .core.avisos import AvisoACM, ErroACM, avisar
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
        self._anterior: Analise | None = None
        self._assinaturas: dict[str, str] = {}
        self._avisos_etapas: dict[str, list] = {}
        self._ponderados_brutos = None
        self._tabelas_base = None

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

    def variaveis(self) -> pd.DataFrame:
        """A tabela de variáveis com a recodificação do projeto aplicada (o arquivo não muda)."""
        V = self.carregar_dados().variaveis
        mapa = self.cfg.get("recodificacao") or {}
        chave = (id(V), self._assinatura(mapa))
        guardada = getattr(self, "_recodificadas", None)
        if guardada is None or guardada[0] != chave:
            self._recodificadas = (chave, entradas.recodificar(V, mapa))
        return self._recodificadas[1]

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
    def executar(self, testes_estatisticos: bool | None = None, progresso: Progresso | None = None,
                 anterior: "Analise | None" = None) -> "Analise":
        """Roda todas as etapas. Os avisos de cada etapa ficam em `self.avisos`. Com `anterior` (uma análise já
        executada com os mesmos dados), as etapas cuja assinatura não mudou são reaproveitadas."""
        self._anterior = anterior if anterior is not None and anterior.leitura is self.leitura else None
        self._assinaturas, self._avisos_etapas = {}, {}
        try:
            with warnings.catch_warnings(record=True) as registro:
                warnings.simplefilter("always", AvisoACM)
                self._executar(testes_estatisticos, progresso)
        finally:
            self._anterior = None
        novos = [a for lista in self._avisos_etapas.values() for a in lista]
        novos += [w.message for w in registro if isinstance(w.message, AvisoACM)]
        vistos = {id(a) for a in self.avisos}
        for aviso in novos:
            if id(aviso) not in vistos:
                vistos.add(id(aviso))
                self.avisos.append(aviso)
        return self

    # ------------------------------------------------------------------ etapas
    @staticmethod
    def _assinatura(obj) -> str:
        return json.dumps(obj, sort_keys=True, default=str, ensure_ascii=False)

    def assinatura(self, etapa: str) -> str | None:
        """Assinatura de uma etapa já executada ('acm', 'cah', 'suplementares', 'ponderados', 'individuos', 'testes',
        'classes', 'tabelas'): muda quando muda alguma entrada da etapa."""
        return self._assinaturas.get(etapa)

    def _reaproveitar(self, etapa: str, assinatura: str) -> bool:
        """Guarda a assinatura da etapa; True se a análise anterior tem a mesma (os avisos dela são copiados)."""
        self._assinaturas[etapa] = assinatura
        ant = self._anterior
        if ant is None or ant._assinaturas.get(etapa) != assinatura:
            return False
        self._avisos_etapas[etapa] = list(ant._avisos_etapas.get(etapa, []))
        return True

    @contextmanager
    def _registrar(self, etapa: str):
        """Guarda os avisos emitidos dentro da etapa (para copiá-los quando ela for reaproveitada)."""
        with warnings.catch_warnings(record=True) as registro:
            warnings.simplefilter("always", AvisoACM)
            yield
        self._avisos_etapas[etapa] = [w.message for w in registro if isinstance(w.message, AvisoACM)]

    @staticmethod
    def _arquivo(projeto, secao: dict) -> dict:
        caminho = projeto.caminho_dados(secao)
        try:
            mtime = os.path.getmtime(caminho)
        except OSError:
            mtime = None
        return {"caminho": str(caminho), "sha256": secao.get("sha256"), "mtime": mtime}

    def _etapa(self, progresso, nome, i, n):
        if progresso is not None:
            progresso(nome, i, n)

    def _executar(self, testes_estatisticos, progresso):
        V = self.variaveis()
        a, c = self.cfg["analise"], self.cfg["classificacao"]
        ativas = self.variaveis_por_papel("ativa")
        if len(ativas) < 2:
            raise ErroACM("erro.poucas_variaveis", q=len(ativas))
        ant = self._anterior
        params = self.parametros_acm()
        sig_acm = self._assinatura({"leitura": id(self.leitura), "ativas": ativas, "params": params,
                                    "orientacao": a.get("orientacao") or {}, "inverter": a.get("inverter") or [],
                                    "recodificacao": self.cfg.get("recodificacao") or {}})
        if self._reaproveitar("acm", sig_acm):
            self.modelo = copy.copy(ant.modelo)  # os arrays não mudam; atributos novos (cah_) ficam só na cópia
            self.modelo.avisos_ = list(ant.modelo.avisos_)
        else:
            self._etapa(progresso, "acm", 0, 1)
            with self._registrar("acm"):
                self.modelo = ModernMCA(**params).fit(V[ativas])
                if a.get("orientacao"):
                    self.modelo.orientar({int(k): (v[0], int(v[1])) for k, v in a["orientacao"].items()})
                if a.get("inverter"):
                    self.modelo.inverter(a["inverter"])
                self._avisar_raras()
        plano = tuple(a["plano"])
        if max(plano) >= self.modelo.n_dims_:
            raise ErroACM("erro.eixo_inexistente", eixo=max(plano) + 1, n=self.modelo.n_dims_)

        if c.get("ativa", True):
            metodo = self.metodo_cah()
            sig_cah = self._assinatura({"acm": sig_acm, "n_eixos": c.get("n_eixos"), "k": c.get("k"),
                                        "consolidar": c.get("consolidar", True), "metodo": metodo})
            if self._reaproveitar("cah", sig_cah):
                self.classes_brutas, self.cah = ant.classes_brutas, ant.cah
                self.modelo.cah_, self.modelo.linkage_ = ant.cah, ant.cah.linkage
            else:
                self._etapa(progresso, "cah", 0, 1)
                with self._registrar("cah"):
                    n_eixos = c.get("n_eixos")
                    k = c.get("k")
                    opcoes = dict(metodo=metodo, seed=int(self.cfg["testes"].get("seed", 42)))
                    arvore = None
                    if not k:
                        self.modelo.hierarchical_clustering(2, n_eixos, False, **opcoes)
                        k = self.modelo.cah_.k_sugerido
                        arvore = self.modelo.cah_.linkage if metodo == "ward" else None  # a mesma árvore
                    self.classes_brutas = self.modelo.hierarchical_clustering(
                        int(k), n_eixos, c.get("consolidar", True), linkage=arvore, **opcoes)
                    self.cah = self.modelo.cah_
            renum = {str(k_): int(v) for k_, v in (c.get("renumerar") or {}).items()}
            self.classes = self.classes_brutas.map(lambda x: renum.get(str(x), int(x))).rename("classe")
            if self.classes.nunique() != self.classes_brutas.nunique():
                raise ErroACM("erro.renumerar_classes")
        self._assinaturas["classes"] = self._assinatura({"cah": self._assinaturas.get("cah"),
                                                         "renumerar": c.get("renumerar") or {},
                                                         "nomes": c.get("nomes") or {}})

        n_plano = max(plano) + 1
        sup = self.variaveis_por_papel("suplementar")
        if sup:
            if self._reaproveitar("suplementares", self._assinatura({"acm": sig_acm, "sup": sup, "n": n_plano})):
                self.sup_categoricas = ant.sup_categoricas
            else:
                self._etapa(progresso, "suplementares", 0, 1)
                with self._registrar("suplementares"):
                    self.sup_categoricas = self.modelo.project_supplementary_categorical(V[sup], n=n_plano)
        s = self.cfg["suplementares"]
        if s.get("ponderados"):
            pond = s["ponderados"]
            sig = self._assinatura({"acm": sig_acm, "arquivo": self._arquivo(self.projeto, pond), "n": n_plano,
                                    "n_perm": int(s["n_perm"]), "seed": int(s["seed"])})
            if self._reaproveitar("ponderados", sig):
                self._ponderados_brutos = ant._ponderados_brutos
            else:
                with self._registrar("ponderados"):
                    W = ler_pesos(self.projeto.caminho_dados(pond))
                    if pd.api.types.is_integer_dtype(V.index):
                        W.index = W.index.astype(int)

                    def passo(i, n):
                        self._etapa(progresso, "ponderados", i, n)
                    self._ponderados_brutos = self.modelo.project_supplementary_weighted(
                        W, n=n_plano, n_perm=int(s["n_perm"]), seed=int(s["seed"]), progresso=passo)
            rot = pond.get("rotulos") or {}
            self.sup_ponderados = self._ponderados_brutos.copy()
            self.sup_ponderados.insert(0, "rotulo", [rot.get(str(i), str(i)) for i in self.sup_ponderados.index])
        if s.get("individuos"):
            sig = self._assinatura({"acm": sig_acm, "arquivo": self._arquivo(self.projeto, s["individuos"])})
            if self._reaproveitar("individuos", sig):
                self.individuos_sup = ant.individuos_sup
            else:
                with self._registrar("individuos"):
                    ind = entradas.carregar(self.projeto.caminho_dados(s["individuos"]))
                    self.individuos_sup = self.modelo.transform(ind.variaveis)

        t = self.cfg["testes"]
        self._assinaturas["testes"] = self._assinatura({
            "acm": sig_acm, "sup": sup, "numericas": self.variaveis_por_papel("numerica"),
            "n_perm": t.get("n_perm"), "seed": t.get("seed"), "limiar": t.get("limiar_redundancia")})
        if (t.get("ativo", True) if testes_estatisticos is None else testes_estatisticos):
            self._testes(V, ativas, sup, progresso)
        elif ant is not None:
            self._herdar_testes(ant, plano)

    LIMIAR_RARA = 5.0
    #: acima deste número de indivíduos, o método 'auto' da CAH usa a CAH mista (a de Ward guarda N² distâncias)
    LIMIAR_MISTA = 8000

    def metodo_cah(self) -> str:
        """'ward' ou 'mista', pelo método escolhido no projeto ('auto': mista acima de LIMIAR_MISTA indivíduos)."""
        metodo = self.cfg["classificacao"].get("metodo", "auto")
        if metodo == "auto":
            return "mista" if self.modelo is not None and self.modelo.n_individuals_ > self.LIMIAR_MISTA else "ward"
        return "mista" if metodo == "mista" else "ward"

    def categorias_raras(self) -> list[str]:
        """Categorias ativas (não passivas) com menos de 5% dos indivíduos."""
        m = self.modelo
        n = m.n_individuals_
        return [str(c) for c, k, ativa in zip(m.categories_, m.category_counts_, m.active_mask_)
                if ativa and 100 * k / n < self.LIMIAR_RARA]

    def _avisar_raras(self):
        raras = self.categorias_raras()
        if raras:
            avisar("aviso.categorias_raras", None, categorias=raras, pct=f"{self.LIMIAR_RARA:g}")

    def _herdar_testes(self, ant: "Analise", plano):
        """Resultados dos testes que já rodaram na análise anterior e continuam válidos."""
        if ant._assinaturas.get("testes") != self._assinaturas.get("testes"):
            return
        self.associacoes = ant.associacoes
        if (ant._assinaturas.get("classes") == self._assinaturas.get("classes")
                and tuple(ant.cfg["analise"]["plano"]) == plano):
            for nome in ("classe_x", "circularidade", "kruskal", "correlacoes", "robustez"):
                setattr(self, nome, getattr(ant, nome))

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
                    parametros_acm=self.parametros_acm(), n_perm=n_perm, seed=seed, classes_com=self.classes_brutas,
                    metodo_cah=self.metodo_cah())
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
                consolidar=c.get("consolidar", True), referencia=self.modelo, progresso=passo("robustez"),
                metodo_cah=self.metodo_cah())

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
        return {**self.tabelas_base(), **self.tabelas_testes()}

    def tabelas_testes(self) -> dict[str, pd.DataFrame]:
        """As tabelas dos testes estatísticos que já rodaram (sem cálculo: os resultados ficam nos atributos)."""
        return {nome: getattr(self, nome) for nome in ("associacoes", "classe_x", "circularidade", "kruskal",
                                                       "correlacoes", "robustez") if getattr(self, nome) is not None}

    def tabelas_base(self) -> dict[str, pd.DataFrame]:
        """As tabelas da ACM, dos suplementares e da CAH (as que exigem cálculo; a interface as faz em 2º plano).
        Guardadas: só são refeitas quando muda alguma entrada (etapas, rótulos, nomes das classes ou plano)."""
        sig = self._assinatura({k: v for k, v in self._assinaturas.items() if k != "tabelas"}
                               | {"rotulos": self.projeto.rotulos(), "plano": self.cfg["analise"]["plano"],
                                  "pond": (self.cfg["suplementares"].get("ponderados") or {}).get("rotulos")})
        if self._tabelas_base is not None and self._tabelas_base[0] == sig:
            return self._tabelas_base[1]
        tabs = self._calcular_tabelas_base()
        self._tabelas_base = (sig, tabs)
        return tabs

    def herdar_tabelas(self, anterior: "Analise | None"):
        """Reaproveita as tabelas já calculadas de outra análise, se as entradas forem as mesmas."""
        if anterior is not None and anterior._tabelas_base is not None and self._tabelas_base is None:
            self._tabelas_base = anterior._tabelas_base

    def _calcular_tabelas_base(self) -> dict[str, pd.DataFrame]:
        m = self.modelo
        n = max(max(self.cfg["analise"]["plano"]) + 1, 2)
        rot = self.projeto.rotulos()
        V = self.variaveis()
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

    def especificacoes_figuras(self, com_ocultas: bool = False) -> list[dict]:
        """Figuras do projeto (`figuras.lista`) ou a lista padrão, mais as acrescentadas (`figuras.extras`), sem as
        escondidas (`figuras.ocultas`), com as opções de cada figura (`figuras.opcoes`)."""
        f = self.cfg["figuras"]
        opcoes = f.get("opcoes") or {}
        ocultas = set(f.get("ocultas") or [])
        base = self._especificacoes_base() + [dict(e) for e in (f.get("extras") or [])]
        return [{**e, **opcoes.get(e["id"], {})} for e in base if com_ocultas or e["id"] not in ocultas]

    def ordem_categorias(self, variavel: str) -> list[str]:
        """Ordem das categorias de uma variável para as trajetórias: a escolhida no projeto ou a ordem natural."""
        escolhida = (self.cfg["figuras"].get("ordens") or {}).get(variavel)
        presentes = [str(v) for v in (self.modelo.levels_.get(variavel) or [])] if self.modelo is not None else []
        if escolhida:
            return [str(v) for v in escolhida if str(v) in presentes] + [v for v in presentes
                                                                          if v not in map(str, escolhida)]
        return presentes

    def bootstrap(self, plano) -> dict:
        """Réplicas do bootstrap parcial das categorias no plano (guardadas enquanto a ACM e o plano não mudam)."""
        from .core.elipses import bootstrap_categorias

        b = self.cfg["figuras"].get("bootstrap") or {}
        n, seed = int(b.get("replicas", 500)), int(b.get("seed", 42))
        chave = (self._assinaturas.get("acm"), tuple(plano), n, seed)
        guardado = getattr(self, "_bootstrap", None)
        if guardado is None or guardado[0] != chave:
            self._bootstrap = (chave, bootstrap_categorias(self.modelo, tuple(plano), n, seed))
        return self._bootstrap[1]

    def _especificacoes_base(self) -> list[dict]:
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

    # ------------------------------------------------------------------ rótulos dos indivíduos
    def config_individuos(self) -> dict:
        from .projeto import padrao

        return {**padrao()["figuras"]["individuos"], **(self.cfg["figuras"].get("individuos") or {})}

    def colunas_rotulo(self) -> list[str]:
        """Colunas do arquivo que podem dar o texto do rótulo dos indivíduos (além do identificador)."""
        return [str(c) for c in self.leitura.variaveis.columns] if self.leitura is not None else []

    def textos_individuos(self) -> dict:
        """Texto do rótulo de cada indivíduo: o identificador ou o valor da coluna escolhida (vazio → identificador)."""
        coluna = self.config_individuos().get("coluna")
        indice = self.modelo.row_index_
        if not coluna or self.leitura is None or coluna not in self.leitura.variaveis.columns:
            return {i: str(i) for i in indice}
        valores = self.leitura.variaveis[coluna].reindex(indice)
        return {i: (str(v) if pd.notna(v) and str(v).strip() else str(i)) for i, v in zip(indice, valores)}

    def _rotulos_individuos(self, espec: dict) -> set:
        """Indivíduos rotulados numa figura de indivíduos, pelo modo da figura (`espec["rotulos"]`) ou do painel.

        Modos: 'auto' (todos até 200 indivíduos), 'todos', 'nenhum', 'foco' (só a classe destacada, nas figuras de
        foco; nas demais, como 'auto'), 'tipicos' e 'fronteira' (os N mais perto do centro da própria classe, ou com a
        maior razão própria/mais próxima), 'contribuicao' (os N de maior contribuição ou cos² no plano) e
        'escolhidos' (nenhum além dos forçados). Depois do modo, valem os rótulos forçados de cada indivíduo."""
        from .viz.individuos import LIMITE_ROTULOS

        cfg = self.config_individuos()
        modo = espec.get("rotulos", cfg["rotulos"])
        modo = {True: "todos", False: "nenhum", None: "auto"}.get(modo, modo) if not isinstance(modo, str) else modo
        n = max(1, int(espec.get("n_rotulos", cfg.get("n") or 5)))
        m = self.modelo
        indice = m.row_index_
        plano = tuple(espec.get("plano", self.cfg["analise"]["plano"]))
        destacar = espec.get("destacar")
        if modo == "foco" and destacar is None:
            modo = "auto"
        if modo == "auto":
            sel = set(indice) if len(indice) <= LIMITE_ROTULOS else set()
        elif modo == "todos":
            sel = set(indice)
        elif modo == "foco":
            sel = set(self.classes.index[self.classes == destacar]) if self.classes is not None else set()
        elif modo in ("tipicos", "fronteira"):
            sel = self._tipicos_ou_fronteira(modo, n)
        elif modo == "contribuicao":
            x, y = plano
            k = max(plano) + 1
            lam = m.eigenvalues_raw_
            if cfg.get("medida") == "cos2":
                cos2 = m.row_cos2(k)
                valor = cos2.iloc[:, x] + cos2.iloc[:, y]
            else:
                ctr = m.row_contributions(k)
                valor = (ctr.iloc[:, x] * lam[x] + ctr.iloc[:, y] * lam[y]) / (lam[x] + lam[y])
            sel = set(valor.fillna(-np.inf).sort_values(ascending=False, kind="stable").index[:n])
        else:  # 'nenhum', 'escolhidos'
            sel = set()
        por_texto = {str(i): i for i in indice}
        for chave, forca in (cfg.get("forcar") or {}).items():
            ind = por_texto.get(str(chave))
            if ind is None:
                continue
            if forca == "mostrar":
                sel.add(ind)
            elif forca == "esconder":
                sel.discard(ind)
        return sel

    def _tipicos_ou_fronteira(self, modo: str, n: int) -> set:
        m = self.modelo
        if self.classes is not None and self.cah is not None:
            F = pd.DataFrame(m.F_[:, : self.cah.n_eixos], index=m.row_index_)
            tab = cah_mod.tipicos_e_desviantes(F, self.classes)
            if self.classes.nunique() > 1:
                col, crescente = ("dist_centro_propria", True) if modo == "tipicos" else ("razao", False)
                ordenada = tab.sort_values(col, ascending=crescente, kind="stable")
                return set(ordenada.groupby("classe", sort=False).head(n).index)
        F = m.F_[:, : m.n_eixos_interpretaveis()]
        dist = pd.Series(np.sqrt(((F - F.mean(axis=0)) ** 2).sum(axis=1)), index=m.row_index_)
        return set(dist.sort_values(ascending=modo == "tipicos", kind="stable").index[:n])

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

    def figura(self, espec: dict, ajustar: bool | None = None, progressivo: bool = False):
        """Gera uma figura (`FiguraACM`) a partir da especificação. Com `progressivo`, o ajuste dos rótulos só usa
        o layout guardado; se não houver, a figura sai com `pendente` = True (a interface ajusta depois)."""
        from .viz import associacoes as viz_assoc
        from .viz import autovalores as viz_auto
        from .viz import cah as viz_cah
        from .viz.categorias import nuvem_categorias
        from .viz.individuos import nuvem_individuos

        f, a = self.cfg["figuras"], self.cfg["analise"]
        if ajustar is None:
            ajustar = espec.get("ajustar_rotulos", f.get("ajustar_rotulos", True))
        if ajustar and progressivo:
            ajustar = "cache"
        comum = dict(idioma=self.idioma_figuras(), fonte=f.get("fonte", "DejaVu Serif"),
                     tamanho_fonte=f.get("tamanho_fonte", 12))
        plano = tuple(espec.get("plano", a["plano"]))
        tipo = espec["tipo"]
        figsize = tuple(espec["figsize"]) if espec.get("figsize") else None
        desloc = self.projeto.deslocamentos(espec["id"])
        if tipo == "subnuvens":
            from .viz.subnuvens import nuvem_por_variavel

            var = espec.get("variavel")
            V = self.variaveis()
            if var not in V.columns:
                raise ErroACM("erro.variavel_figura", variavel=var)
            nome = (self.cfg["variaveis"].get(var) or {}).get("nome") or var
            return nuvem_por_variavel(
                self.modelo, V[var], plano, nome_variavel=nome, rotulos=self.projeto.rotulos(),
                elipses=espec.get("elipses", "concentracao"), preset=f.get("preset", "dissertacao"),
                figsize=figsize or (13, 11), deslocamentos=desloc, ajustar=ajustar, titulo=espec.get("titulo"),
                **comum)
        if tipo == "categorias":
            cats = self.cfg["categorias"]
            estilos = {c: {k: e.get(k) for k in ("marcador", "cor", "tamanho")} for c, e in cats.items()}
            forcar = {c: e["modo_rotulo"] for c, e in cats.items() if e.get("modo_rotulo") in ("mostrar", "esconder")}
            trajetorias = {v: self.ordem_categorias(v) for v in espec.get("trajetorias") or []}
            replicas = self.bootstrap(plano) if espec.get("bootstrap") else None
            return nuvem_categorias(
                self.modelo, plano, rotulos=self.projeto.rotulos(), grupos=self.projeto.grupos(),
                preset=f.get("preset", "dissertacao"), estilos_categoria=estilos,
                criterio=espec.get("criterio", a["criterio_rotulos"]),
                valor_criterio=espec.get("valor_criterio", a.get("valor_criterio")),
                abaixo=espec.get("abaixo", a.get("abaixo_criterio", "esmaecer")), forcar=forcar,
                suplementares=self._suplementares_categorias(espec.get("suplementares")),
                rotulo_suplementares=self._legenda_suplementares(),
                mostrar_individuos=espec.get("mostrar_individuos", False),
                mostrar_passivas=espec.get("mostrar_passivas", False), titulo=espec.get("titulo"),
                titulo_legenda=f.get("titulo_legenda"), figsize=figsize or (14, 12), deslocamentos=desloc,
                ajustar=ajustar, trajetorias=trajetorias, elipses_bootstrap=replicas, **comum)
        if tipo == "individuos":
            limites = espec.get("limites")
            if limites == "comuns":
                limites = self.limites_comuns()
            sup = self.sup_ponderados if espec.get("suplementares") else None
            usar_classes = espec.get("classes", True) and self.classes is not None
            ind = self.config_individuos()
            return nuvem_individuos(
                self.modelo, plano, classes=self.classes if usar_classes else None,
                nomes_classes=self.nomes_classes(), contornos=espec.get("contornos", False) and usar_classes,
                destacar=espec.get("destacar"), limites=limites, suplementares=sup,
                rotulo_suplementares=self._legenda_suplementares(), rotulos=self._rotulos_individuos(espec),
                textos=self.textos_individuos(), tamanho_rotulo=float(ind.get("tamanho") or 10),
                rotular_outras=bool(ind.get("outras_classes", True)),
                novos=self.individuos_sup if espec.get("novos", True) else None,
                figsize=figsize or (13, 11), deslocamentos=desloc, ajustar=ajustar, titulo=espec.get("titulo"),
                **comum)
        if tipo == "dendrograma":
            folhas = espec.get("folhas", self.config_individuos().get("folhas", 60))
            if self.cah.mista:  # as folhas são os grupos do k-means
                nomes = [f"G{g + 1} ({n})" for g, n in enumerate(self.cah.tamanhos_grupos)]
            else:
                textos = self.textos_individuos()
                nomes = [textos[i] for i in self.cah.classes.index]
            return viz_cah.dendrograma(self.cah, self.cah.n_classes, nomes=nomes, max_folhas=int(folhas or 0),
                                       **comum)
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
                               nomes_classes=self.nomes_classes(), idioma=self.idioma_figuras(),
                               estilos_categoria=self.cfg["categorias"])
