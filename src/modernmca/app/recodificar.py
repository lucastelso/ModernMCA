"""Preparação dos dados dentro do projeto: recodificar as categorias de uma variável (juntar, renomear, tratar como
faltante) e tratar as categorias raras. O arquivo de dados não muda: a recodificação fica no `.acm.json`."""
from __future__ import annotations

import pandas as pd
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QDialog, QDialogButtonBox, QHBoxLayout, QInputDialog, QLabel,
                               QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout)

from ..i18n import idioma_atual, tr
from .comum import com_ajuda


def _fixo(texto: str) -> QTableWidgetItem:
    item = QTableWidgetItem(texto)
    item.setFlags(item.flags() & ~Qt.ItemIsEditable)
    return item


def _pct(valor: float) -> str:
    texto = f"{valor:.1f}"
    return texto.replace(".", ",") if idioma_atual() == "pt_BR" else texto


class DialogoRecodificar(QDialog):
    """Valores originais de uma variável, com o efetivo e o valor novo de cada um (editável). Vários valores com o
    mesmo valor novo viram uma categoria só; um valor novo vazio vira faltante."""

    def __init__(self, variavel: str, coluna: pd.Series, trocas: dict, parent=None):
        super().__init__(parent)
        self.variavel = variavel
        self.setWindowTitle(tr("ui.recod.titulo", var=variavel))
        self.resize(560, 480)
        lay = QVBoxLayout(self)
        instrucao = QLabel(tr("ui.recod.instrucao"))
        instrucao.setWordWrap(True)
        lay.addWidget(com_ajuda(instrucao, "recodificacao"))
        contagem = coluna.dropna().astype(str).value_counts()
        valores = sorted(contagem.index, key=str)
        total = len(coluna)
        self.tabela = QTableWidget(len(valores), 4)
        self.tabela.setHorizontalHeaderLabels([tr("ui.recod.original"), tr("ui.col.n"), tr("ui.col.pct"),
                                               tr("ui.recod.novo")])
        self.tabela.setSelectionBehavior(QAbstractItemView.SelectRows)
        for i, valor in enumerate(valores):
            self.tabela.setItem(i, 0, _fixo(valor))
            n = int(contagem[valor])
            self.tabela.setItem(i, 1, _fixo(str(n)))
            self.tabela.setItem(i, 2, _fixo(_pct(100 * n / total if total else 0)))
            self.tabela.setItem(i, 3, QTableWidgetItem(str(trocas.get(valor, valor))))
        self.tabela.resizeColumnsToContents()
        lay.addWidget(self.tabela, 1)
        botoes_acao = QHBoxLayout()
        for chave, funcao in (("ui.recod.juntar", lambda: self.juntar_selecionadas()),
                              ("ui.recod.faltante", self.faltante_selecionadas),
                              ("ui.recod.originais", self.originais)):
            bt = QPushButton(tr(chave))
            bt.clicked.connect(lambda _=False, f=funcao: f())
            botoes_acao.addWidget(bt)
        lay.addLayout(botoes_acao)
        botoes = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        botoes.accepted.connect(self.accept)
        botoes.rejected.connect(self.reject)
        lay.addWidget(botoes)

    def _linhas(self) -> list[int]:
        return sorted({i.row() for i in self.tabela.selectedIndexes()})

    def juntar_selecionadas(self, nome: str | None = None):
        linhas = self._linhas()
        if not linhas:
            return
        if nome is None:
            sugestao = " / ".join(self.tabela.item(i, 3).text() for i in linhas)
            nome, ok = QInputDialog.getText(self, tr("ui.recod.juntar"), tr("ui.recod.juntar_pergunta"),
                                            text=sugestao)
            if not ok:
                return
        for i in linhas:
            self.tabela.item(i, 3).setText(nome.strip())

    def faltante_selecionadas(self):
        for i in self._linhas():
            self.tabela.item(i, 3).setText("")

    def originais(self):
        for i in range(self.tabela.rowCount()):
            self.tabela.item(i, 3).setText(self.tabela.item(i, 0).text())

    def trocas(self) -> dict:
        saida = {}
        for i in range(self.tabela.rowCount()):
            original, novo = self.tabela.item(i, 0).text(), self.tabela.item(i, 3).text().strip()
            if novo != original:
                saida[original] = novo
        return saida


class DialogoRaras(QDialog):
    """Categorias ativas com menos de 5% dos indivíduos, com as duas saídas usuais: torná-las passivas (ACM
    específica) ou juntá-las a outra categoria da mesma variável."""

    def __init__(self, janela, parent=None):
        super().__init__(parent or janela)
        self.janela = janela
        self.setWindowTitle(tr("ui.raras.titulo"))
        self.resize(620, 420)
        lay = QVBoxLayout(self)
        instrucao = QLabel(tr("ui.raras.instrucao"))
        instrucao.setWordWrap(True)
        lay.addWidget(com_ajuda(instrucao, "categorias_raras"))
        self.tabela = QTableWidget(0, 4)
        self.tabela.setHorizontalHeaderLabels([tr("ui.col.categoria"), tr("ui.col.variavel"), tr("ui.col.n"),
                                               tr("ui.col.pct")])
        self.tabela.setSelectionBehavior(QAbstractItemView.SelectRows)
        lay.addWidget(self.tabela, 1)
        self.vazio = QLabel()
        lay.addWidget(self.vazio)
        acoes = QHBoxLayout()
        self.bt_passivas = QPushButton(tr("ui.raras.passivas"))
        self.bt_passivas.clicked.connect(lambda: self.passivas())
        self.bt_recodificar = QPushButton(tr("ui.raras.recodificar"))
        self.bt_recodificar.clicked.connect(self.recodificar)
        acoes.addWidget(self.bt_passivas)
        acoes.addWidget(self.bt_recodificar)
        acoes.addStretch(1)
        lay.addLayout(acoes)
        botoes = QDialogButtonBox(QDialogButtonBox.Close)
        botoes.rejected.connect(self.reject)
        lay.addWidget(botoes)
        self.atualizar()

    def atualizar(self):
        a = self.janela.analise
        raras = a.categorias_raras() if a is not None and a.modelo is not None else []
        self.tabela.setRowCount(len(raras))
        if a is not None and a.modelo is not None:
            m = a.modelo
            n_total = m.n_individuals_
            cont = dict(zip(map(str, m.categories_), m.category_counts_))
            var_de = dict(zip(map(str, m.categories_), m.category_variable_))
            for i, cat in enumerate(raras):
                self.tabela.setItem(i, 0, _fixo(cat))
                self.tabela.setItem(i, 1, _fixo(str(var_de[cat])))
                self.tabela.setItem(i, 2, _fixo(str(int(cont[cat]))))
                self.tabela.setItem(i, 3, _fixo(_pct(100 * cont[cat] / n_total)))
        self.tabela.resizeColumnsToContents()
        self.vazio.setText(tr("ui.raras.nenhuma", pct="5") if not raras else "")
        for bt in (self.bt_passivas, self.bt_recodificar):
            bt.setEnabled(bool(raras))

    def _selecionadas(self) -> list[tuple[str, str]]:
        linhas = sorted({i.row() for i in self.tabela.selectedIndexes()}) or range(self.tabela.rowCount())
        return [(self.tabela.item(i, 0).text(), self.tabela.item(i, 1).text()) for i in linhas]

    def passivas(self, categorias: list[str] | None = None):
        """Marca como passivas as categorias selecionadas (sem seleção, todas as da lista)."""
        cats = categorias if categorias is not None else [c for c, _ in self._selecionadas()]
        for cat in cats:
            self.janela.projeto.dados["categorias"].setdefault(cat, {})["passiva"] = True
        self.janela.painel_categorias.carregar()
        self.janela.mudou()
        self.accept()

    def recodificar(self):
        selecionadas = self._selecionadas()
        if selecionadas:
            self.accept()
            self.janela.recodificar_variavel(selecionadas[0][1])
