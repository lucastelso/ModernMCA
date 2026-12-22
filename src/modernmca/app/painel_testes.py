"""Painel Testes: associação entre duas variáveis (ou todos os pares), mapa de calor, classe × variáveis,
circularidade, variáveis numéricas suplementares e robustez. Tudo roda em segundo plano, com barra de progresso, e os
resultados entram no "Exportar tudo"."""
from __future__ import annotations

import html
from itertools import combinations

import pandas as pd
from PySide6.QtCore import Signal
from PySide6.QtWidgets import (QComboBox, QGridLayout, QHBoxLayout, QLabel, QPushButton, QTabWidget, QVBoxLayout,
                               QWidget)

from .. import ajuda
from ..core import robustez, testes
from ..i18n import tr
from .canvas import CanvasFigura
from .comum import BotaoAjuda, Tarefa, com_ajuda, formatar, tabela_pandas

MEDIDAS = ("n", "chi2", "gl", "p_assintotico", "p_permutacao", "V_Cramer", "pct_esperadas_menor_5")


class PainelTestes(QWidget):
    resultados_mudaram = Signal()

    def __init__(self, janela):
        super().__init__()
        self.janela = janela
        self.ultimo = None
        lay = QVBoxLayout(self)
        topo = QHBoxLayout()
        self.var_a, self.var_b = QComboBox(), QComboBox()
        self.bt_par = QPushButton(tr("ui.testes.testar_par"))
        self.bt_todos = QPushButton(tr("ui.testes.todos_pares"))
        topo.addWidget(self.var_a, 1)
        topo.addWidget(QLabel("×"))
        topo.addWidget(self.var_b, 1)
        lay.addLayout(topo)
        botoes_topo = QHBoxLayout()
        botoes_topo.addWidget(self.bt_par)
        botoes_topo.addWidget(com_ajuda(self.bt_todos, "matriz_associacoes"))
        botoes_topo.addStretch(1)
        lay.addLayout(botoes_topo)
        grade = QGridLayout()
        self.valores: dict[str, QLabel] = {}
        for i, chave in enumerate(MEDIDAS):
            t = ajuda.texto(chave)
            grade.addWidget(QLabel(t["titulo"] if t else chave), i, 0)
            rotulo = QLabel("—")
            self.valores[chave] = rotulo
            grade.addWidget(rotulo, i, 1)
            grade.addWidget(BotaoAjuda(chave, valor=lambda c=chave: getattr(self.ultimo, c, None)), i, 2)
        self.leitura = QLabel()
        self.leitura.setWordWrap(True)
        grade.addWidget(self.leitura, len(MEDIDAS), 0, 1, 3)
        lay.addLayout(grade)

        self.abas = QTabWidget()
        self.tab_cruzada = tabela_pandas()
        self.tab_residuos = tabela_pandas()
        self.tab_pares = tabela_pandas()
        self.mapa = CanvasFigura()
        self.tab_classe = tabela_pandas()
        self.tab_circ = tabela_pandas()
        self.tab_kw = tabela_pandas()
        self.tab_corr = tabela_pandas()
        self.tab_rob = tabela_pandas()
        for w, chave in ((self.tab_cruzada, "ui.testes.cruzada"), (self.tab_residuos, "ui.testes.residuos"),
                         (self.tab_pares, "ui.testes.pares"), (self.mapa, "ui.testes.mapa"),
                         (self.tab_classe, "ui.testes.classe"), (self.tab_circ, "ui.testes.circularidade"),
                         (self.tab_kw, "ui.testes.kruskal"), (self.tab_corr, "ui.testes.correlacoes"),
                         (self.tab_rob, "ui.testes.robustez")):
            self.abas.addTab(w, tr(chave))
        lay.addWidget(self.abas, 1)

        baixo = QGridLayout()  # duas linhas, para caber num painel estreito
        self.bt_classe = QPushButton(tr("ui.testes.rodar_classe"))
        self.var_circ = QComboBox()
        self.bt_circ = QPushButton(tr("ui.testes.rodar_circularidade"))
        self.bt_num = QPushButton(tr("ui.testes.rodar_numericas"))
        self.bt_rob = QPushButton(tr("ui.testes.rodar_robustez"))
        circ = QHBoxLayout()
        circ.setContentsMargins(0, 0, 0, 0)
        circ.addWidget(self.var_circ, 1)
        circ.addWidget(com_ajuda(self.bt_circ, "teste_circularidade"))
        caixa_circ = QWidget()
        caixa_circ.setLayout(circ)
        baixo.addWidget(com_ajuda(self.bt_classe, "teste_associacao"), 0, 0)
        baixo.addWidget(caixa_circ, 0, 1)
        baixo.addWidget(com_ajuda(self.bt_num, "teste_kruskal"), 1, 0)
        baixo.addWidget(com_ajuda(self.bt_rob, "teste_robustez"), 1, 1)
        lay.addLayout(baixo)
        self.bt_par.clicked.connect(self.testar_par)
        self.bt_todos.clicked.connect(self.todos_pares)
        self.bt_classe.clicked.connect(self.classe_x)
        self.bt_circ.clicked.connect(self.circularidade)
        self.bt_num.clicked.connect(self.numericas)
        self.bt_rob.clicked.connect(self.robustez)

    # ------------------------------------------------------------------ estado
    @property
    def analise(self):
        return self.janela.analise

    def _params(self):
        t = self.janela.projeto.dados["testes"]
        return int(t["n_perm"]), int(t["seed"])

    def _dados(self) -> pd.DataFrame:
        a = self.analise
        V = a.variaveis().loc[a.modelo.row_index_]
        cols = a.variaveis_por_papel("ativa") + a.variaveis_por_papel("suplementar")
        dados = V[cols].copy()
        if a.classes is not None:
            dados[tr("ui.testes.classe_col")] = a.classes.map(a.nome_classe)
        return dados

    def atualizar(self):
        """Chamado depois de cada recálculo. Os resultados continuam na tela enquanto valem (mesmos dados, papéis e
        classes: a análise os herda da anterior); senão, são limpos."""
        habil = self.analise is not None
        for b in (self.bt_par, self.bt_todos, self.bt_classe, self.bt_circ, self.bt_num, self.bt_rob):
            b.setEnabled(habil)
        sig = self.analise.assinatura("testes") if habil else None
        if sig is None or sig != getattr(self, "_sig_par", None):
            self.ultimo = None
            for r in self.valores.values():
                r.setText("—")
            self.leitura.setText("")
            for t in (self.tab_cruzada, self.tab_residuos):
                t.model().definir(pd.DataFrame())
        a = self.analise
        for t, nome, sem in ((self.tab_pares, "associacoes", "tabela"), (self.tab_classe, "classe_x", None),
                             (self.tab_circ, "circularidade", None), (self.tab_kw, "kruskal", None),
                             (self.tab_corr, "correlacoes", None), (self.tab_rob, "robustez", None)):
            valor = getattr(a, nome, None) if habil else None
            if valor is None:
                t.model().definir(pd.DataFrame())
            else:
                t.model().definir(valor.drop(columns=sem) if sem and sem in valor else valor)
        if not habil or a.associacoes is None:
            self.mapa.mensagem("")
            if self.mapa.canvas is not None:
                self.mapa.moldura.hide()
                self.mapa.barra.hide()
        if not habil:
            return
        dados = self._dados()
        for combo in (self.var_a, self.var_b):
            atual = combo.currentText()
            combo.clear()
            combo.addItems(list(map(str, dados.columns)))
            if atual in map(str, dados.columns):
                combo.setCurrentText(atual)
        if self.var_b.count() > 1 and self.var_b.currentIndex() == self.var_a.currentIndex():
            self.var_b.setCurrentIndex(1)
        self.var_circ.clear()
        self.var_circ.addItems(list(map(str, self.analise.variaveis_por_papel("ativa"))))
        self.bt_classe.setEnabled(self.analise.classes is not None)
        self.bt_circ.setEnabled(self.analise.classes is not None)
        self.bt_num.setEnabled(bool(self.analise.variaveis_por_papel("numerica")))

    def _rodar(self, funcao, concluir):
        """Os testes rodam na fila própria (sem matplotlib), para não segurar o desenho das figuras."""
        self.janela.rodar(funcao, concluir, tr("ui.testes.rodando"), pool=self.janela.pool_testes)

    # ------------------------------------------------------------------ testes
    def testar_par(self):
        dados = self._dados()
        a, b = self.var_a.currentText(), self.var_b.currentText()
        if a == b:
            return
        n_perm, seed = self._params()
        self._rodar(lambda p: testes.associacao(dados[a], dados[b], n_perm=n_perm, seed=seed,
                                                progresso=lambda i, n: p("permutacoes", i, n)), self._mostrar_par)

    def _mostrar_par(self, r):
        self.ultimo = r
        self._sig_par = self.analise.assinatura("testes") if self.analise is not None else None
        for chave, rotulo in self.valores.items():
            rotulo.setText(formatar(getattr(r, chave)))
        linhas = [ajuda.leitura_resultado(k, getattr(r, k)) for k in ("p_permutacao", "V_Cramer",
                                                                    "pct_esperadas_menor_5")]
        self.leitura.setText("<br>".join(html.escape(x) for x in linhas if x))
        self.tab_cruzada.model().definir(r.tabela)
        self.tab_residuos.model().definir(r.residuos.round(2))
        self.abas.setCurrentWidget(self.tab_cruzada)

    def todos_pares(self):
        dados = self._dados()
        ativas = self.analise.variaveis_por_papel("ativa")
        pares = list(combinations(dados.columns, 2))
        n_perm, seed = self._params()
        limiar = float(self.janela.projeto.dados["testes"].get("limiar_redundancia", 0.7))

        a = self.analise
        nomes = {v: e.get("nome") for v, e in self.janela.projeto.dados["variaveis"].items() if e.get("nome")}

        def tarefa(p):
            avisos: list = []
            tab = testes.matriz_associacoes(dados, pares, n_perm=n_perm, seed=seed, ativas=ativas, limiar=limiar,
                                            progresso=lambda i, n: p("pares", i, n), avisos=avisos)
            return tab, avisos

        def concluir(res):
            tab, avisos = res
            a.associacoes = tab
            if a is not self.analise:
                return
            self.tab_pares.model().definir(tab.drop(columns="tabela"))
            self.abas.setCurrentWidget(self.tab_pares)
            self.janela.mostrar_avisos(avisos)
            self.resultados_mudaram.emit()

            def mapa(_p):  # a figura vai para a fila das figuras (o matplotlib não é seguro entre threads)
                from ..viz.associacoes import mapa_associacoes

                return mapa_associacoes(tab, nomes, idioma=a.idioma_figuras())

            self.janela.rodar(mapa, self._mostrar_mapa, tr("ui.situacao.desenhando"))

        self._rodar(tarefa, concluir)

    def _mostrar_mapa(self, fig):
        self.mapa.mostrar(fig)
        self.mapa.moldura.show()
        self.mapa.barra.show()

    def classe_x(self):
        a = self.analise
        dados = self._dados()
        col = tr("ui.testes.classe_col")
        n_perm, seed = self._params()

        def concluir(tab):
            a.classe_x = tab
            self.tab_classe.model().definir(tab)
            self.abas.setCurrentWidget(self.tab_classe)
            self.resultados_mudaram.emit()

        self._rodar(lambda p: testes.classe_x_variaveis(dados[col], dados.drop(columns=col), n_perm=n_perm, seed=seed),
                    concluir)

    def circularidade(self):
        a = self.analise
        var = self.var_circ.currentText()
        c = self.janela.projeto.dados["classificacao"]
        n_perm, seed = self._params()
        X = a.variaveis().loc[a.modelo.row_index_, a.variaveis_por_papel("ativa")]

        def tarefa(p):
            return testes.teste_circularidade(X, var, n_classes=a.cah.n_classes, n_eixos=c.get("n_eixos"),
                                              consolidar=c.get("consolidar", True), parametros_acm=a.parametros_acm(),
                                              n_perm=n_perm, seed=seed, classes_com=a.classes_brutas,
                                              metodo_cah=a.metodo_cah())

        def concluir(tab):
            tab = tab.assign(variavel=var).set_index("variavel", append=True)
            a.circularidade = tab if a.circularidade is None else pd.concat(
                [a.circularidade.drop(index=var, level="variavel", errors="ignore"), tab])
            self.tab_circ.model().definir(a.circularidade)
            self.abas.setCurrentWidget(self.tab_circ)
            self.resultados_mudaram.emit()

        self._rodar(tarefa, concluir)

    def numericas(self):
        a = self.analise
        n_perm, seed = self._params()
        plano = a.cfg["analise"]["plano"]

        def tarefa(p):
            V = a.variaveis().loc[a.modelo.row_index_]
            coords = a.modelo.row_coordinates(max(plano) + 1)
            kw, corr = {}, []
            for var in a.variaveis_por_papel("numerica"):
                if a.classes is not None:
                    kw[var] = testes.kruskal_wallis(a.classes, V[var], n_perm=n_perm, seed=seed)
                corr.append(testes.correlacoes_eixos(coords, V[var], n_perm=n_perm, seed=seed)
                            .assign(variavel=var).rename_axis("eixo").set_index("variavel", append=True))
            return (pd.DataFrame(kw).T.rename_axis("variavel") if kw else None,
                    pd.concat(corr).swaplevel() if corr else None)

        def concluir(res):
            a.kruskal, a.correlacoes = res
            self.tab_kw.model().definir(a.kruskal if a.kruskal is not None else pd.DataFrame())
            self.tab_corr.model().definir(a.correlacoes if a.correlacoes is not None else pd.DataFrame())
            self.abas.setCurrentWidget(self.tab_corr)
            self.resultados_mudaram.emit()

        self._rodar(tarefa, concluir)

    def robustez(self):
        a = self.analise
        c = a.cfg["classificacao"]
        X = a.variaveis().loc[a.modelo.row_index_, a.variaveis_por_papel("ativa")]

        def tarefa(p):
            return robustez.retirar_cada_variavel(
                X, a.parametros_acm(), classes_ref=a.classes, n_classes=a.cah.n_classes if a.cah else None,
                n_eixos=c.get("n_eixos"), consolidar=c.get("consolidar", True), referencia=a.modelo,
                progresso=lambda i, n: p("robustez", i, n), metodo_cah=a.metodo_cah())

        def concluir(tab):
            a.robustez = tab
            self.tab_rob.model().definir(tab)
            self.abas.setCurrentWidget(self.tab_rob)
            self.resultados_mudaram.emit()

        self._rodar(tarefa, concluir)
