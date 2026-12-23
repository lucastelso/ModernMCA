"""Componentes comuns da interface: ajuda ("?"), guia das medidas, tabelas pandas e tarefas em segundo plano."""
from __future__ import annotations

import html
import math
import re
import traceback

import numpy as np
import pandas as pd
from PySide6.QtCore import (QAbstractTableModel, QModelIndex, QObject, QRect, QRunnable, QSortFilterProxyModel, Qt,
                            Signal, Slot)
from PySide6.QtGui import QBrush, QFont, QKeySequence
from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
                               QListWidget, QListWidgetItem, QTableView, QTextBrowser, QToolButton, QVBoxLayout,
                               QWidget)

from .. import ajuda
from . import tema
from ..i18n import CATALOGOS, idioma_atual, tr


# ------------------------------------------------------------------------------------------------ ajuda
def html_ajuda(chave: str, valor=None, **contexto) -> str:
    t = ajuda.texto(chave)
    if not t:
        return html.escape(chave)
    partes = [f"<h3>{html.escape(t['titulo'])}</h3>"]
    for campo, rotulo in (("mede", "ui.ajuda.mede"), ("leitura", "ui.ajuda.leitura"), ("cuidados", "ui.ajuda.cuidados")):
        if t.get(campo):
            partes.append(f"<p><b>{tr(rotulo)}</b> {html.escape(t[campo])}</p>")
    if valor is not None:
        linha = ajuda.leitura_resultado(chave, valor, **contexto)
        if linha:
            partes.append(f"<p style='background:{tema.cor('fundo').name()};padding:4px'>"
                          f"<b>{tr('ui.ajuda.resultado')}</b> "
                          f"{html.escape(linha)}</p>")
    if t.get("ref"):
        partes.append(f"<p style='color:{tema.cor('secundaria').name()}'><b>{tr('ui.ajuda.ref')}</b> "
                      f"{html.escape(t['ref'])}</p>")
    return "\n".join(partes)


class JanelaAjuda(QDialog):
    def __init__(self, chave: str, valor=None, parent=None, **contexto):
        super().__init__(parent)
        t = ajuda.texto(chave) or {"titulo": chave}
        self.setWindowTitle(t["titulo"])
        self.resize(520, 380)
        lay = QVBoxLayout(self)
        self.texto = QTextBrowser()
        self.texto.setOpenExternalLinks(True)
        self.texto.setHtml(html_ajuda(chave, valor, **contexto))
        lay.addWidget(self.texto)
        botoes = QDialogButtonBox(QDialogButtonBox.Close)
        botoes.rejected.connect(self.reject)
        lay.addWidget(botoes)


class BotaoAjuda(QToolButton):
    """Botão "?" que abre a explicação de `chave`; `valor` (função) acrescenta a linha "No seu resultado"."""

    def __init__(self, chave: str, valor=None, parent=None, **contexto):
        super().__init__(parent)
        self.chave, self.valor, self.contexto = chave, valor, contexto
        self.setText("?")
        self.setFixedSize(22, 22)
        self.setToolTip(ajuda.tooltip(chave))
        self.setObjectName(f"ajuda_{chave}")
        self.clicked.connect(self.abrir)

    def abrir(self):
        valor = self.valor() if callable(self.valor) else self.valor
        self.janela = JanelaAjuda(self.chave, valor, self, **self.contexto)
        self.janela.show()


def com_ajuda(widget: QWidget, chave: str, valor=None) -> QWidget:
    """O widget com um botão "?" à direita."""
    caixa = QWidget()
    lay = QHBoxLayout(caixa)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.addWidget(widget, 1)
    lay.addWidget(BotaoAjuda(chave, valor))
    return caixa


class GuiaMedidas(QDialog):
    """Todas as entradas de ajuda, com busca."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("ui.guia.titulo"))
        self.resize(820, 520)
        lay = QVBoxLayout(self)
        self.busca = QLineEdit()
        self.busca.setPlaceholderText(tr("ui.guia.buscar"))
        self.busca.textChanged.connect(self.filtrar)
        lay.addWidget(self.busca)
        meio = QHBoxLayout()
        self.lista = QListWidget()
        self.texto = QTextBrowser()
        meio.addWidget(self.lista, 1)
        meio.addWidget(self.texto, 2)
        lay.addLayout(meio)
        self.entradas = ajuda.entradas()
        for chave, t in sorted(self.entradas.items(), key=lambda kv: kv[1]["titulo"].lower()):
            item = QListWidgetItem(t["titulo"])
            item.setData(Qt.UserRole, chave)
            self.lista.addItem(item)
        self.lista.currentItemChanged.connect(lambda item, _: item and self.texto.setHtml(html_ajuda(item.data(Qt.UserRole))))
        self.lista.setCurrentRow(0)

    def filtrar(self, termo: str):
        termo = termo.lower().strip()
        for i in range(self.lista.count()):
            item = self.lista.item(i)
            t = self.entradas[item.data(Qt.UserRole)]
            item.setHidden(bool(termo) and termo not in (t["titulo"] + " " + t["mede"]).lower())


# ------------------------------------------------------------------------------------------------ tabelas
def formatar(valor, idioma: str | None = None) -> str:
    if valor is None or (isinstance(valor, float) and math.isnan(valor)):
        return ""
    if isinstance(valor, (bool, np.bool_)):
        return "✓" if valor else ""
    if isinstance(valor, (int, np.integer)):
        return str(int(valor))
    if isinstance(valor, (float, np.floating)):
        if float(valor).is_integer() and abs(valor) < 1e9:
            texto = str(int(valor))
        else:
            texto = f"{valor:.4f}"
        return texto.replace(".", ",") if (idioma or idioma_atual()) == "pt_BR" else texto
    return str(valor)


def cabecalho(coluna) -> str:
    """Cabeçalho exibido de uma coluna de tabela, no idioma da interface ('Contr 2' → 'Ctr 2' em inglês). Os nomes
    das colunas nos dados e nos arquivos exportados não mudam; colunas sem tradução (dados do usuário) ficam como estão."""
    if isinstance(coluna, tuple):
        return " / ".join(map(str, coluna))
    nome = str(coluna)
    cat = CATALOGOS.get(idioma_atual(), CATALOGOS["en"])
    if f"col.{nome}" in cat:
        return tr(f"col.{nome}")
    m = re.fullmatch(r"(.*?)[ _](\d+)", nome)
    if m and f"col.{m.group(1)}#" in cat:
        return tr(f"col.{m.group(1)}#", n=m.group(2))
    return nome


_P_VALORES = ("p_valor", "p_assintotico", "p_permutacao", "pearson_p", "spearman_p")


def _numero(valor) -> float | None:
    if isinstance(valor, (bool, np.bool_)) or valor is None:
        return None
    if isinstance(valor, (int, float, np.integer, np.floating)):
        v = float(valor)
        return None if math.isnan(v) else v
    return None


class ModeloPandas(QAbstractTableModel):
    """DataFrame (somente leitura) para QTableView, com a dica de cada coluna vinda da ajuda e destaques:
    contribuição acima da média em negrito, |valor-teste| ≥ 2 em negrito e cor (azul > 0, vermelho < 0) e p < 0,05
    em negrito. `Qt.UserRole` devolve o valor bruto (para ordenar números como números)."""

    def __init__(self, df: pd.DataFrame | None = None, parent=None):
        super().__init__(parent)
        self.df = df if df is not None else pd.DataFrame()
        self._preparar()

    def definir(self, df: pd.DataFrame):
        self.beginResetModel()
        self.df = df
        self._preparar()
        self.endResetModel()

    def _preparar(self):
        """Tipo de destaque de cada coluna e, para as contribuições, a média (100/K)."""
        self._destaque: dict[int, tuple] = {}
        media_attrs = self.df.attrs.get("media_contribuicao") if hasattr(self.df, "attrs") else None
        for j, col in enumerate(self.df.columns):
            nome = str(col)
            if nome.startswith("Contr "):
                validos = pd.to_numeric(self.df.iloc[:, j], errors="coerce").notna().sum()
                media = media_attrs if media_attrs is not None else (100 / validos if validos else None)
                if media:
                    self._destaque[j] = ("contribuicao", media)
            elif nome.startswith("v.teste") or nome == "v_teste":
                self._destaque[j] = ("vteste", 2.0)
            elif nome.startswith(_P_VALORES):
                self._destaque[j] = ("p", 0.05)

    def destaque(self, linha: int, coluna: int) -> str | None:
        """'acima', 'positivo', 'negativo' ou 'significativo' (ou None) para a casela."""
        regra = self._destaque.get(coluna)
        if regra is None:
            return None
        v = _numero(self.df.iat[linha, coluna])
        if v is None:
            return None
        tipo, limite = regra
        if tipo == "contribuicao":
            return "acima" if v > limite else None
        if tipo == "vteste":
            return ("positivo" if v > 0 else "negativo") if abs(v) >= limite else None
        return "significativo" if v < limite else None

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.df)

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else self.df.shape[1]

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        valor = self.df.iat[index.row(), index.column()]
        if role == Qt.DisplayRole:
            return formatar(valor)
        if role == Qt.UserRole:
            v = _numero(valor)
            return v if v is not None else ("" if valor is None or (isinstance(valor, float) and math.isnan(valor))
                                            else str(valor))
        if role == Qt.TextAlignmentRole and isinstance(valor, (int, float, np.number)) and not isinstance(valor, bool):
            return int(Qt.AlignRight | Qt.AlignVCenter)
        if role in (Qt.FontRole, Qt.ForegroundRole) and self._destaque:
            d = self.destaque(index.row(), index.column())
            if d is None:
                return None
            if role == Qt.FontRole:
                fonte = QFont()
                fonte.setBold(True)
                return fonte
            if d in ("positivo", "negativo"):
                return QBrush(tema.cor("azul" if d == "positivo" else "vermelho"))
        return None

    def headerData(self, secao, orientacao, role=Qt.DisplayRole):
        if orientacao == Qt.Horizontal:
            col = self.df.columns[secao]
            if role == Qt.DisplayRole:
                return cabecalho(col)
            if role == Qt.ToolTipRole:
                return ajuda.tooltip(ajuda.chave_coluna(col))
        elif role == Qt.DisplayRole:
            rot = self.df.index[secao]
            return " / ".join(map(str, rot)) if isinstance(rot, tuple) else str(rot)
        return None

    def chave_ajuda(self, secao: int) -> str:
        return ajuda.chave_coluna(self.df.columns[secao])


class CabecalhoAjuda(QHeaderView):
    """Cabeçalho horizontal com um "?" em cada coluna que tem ajuda; clicar no "?" abre a explicação."""

    pedido_ajuda = Signal(int)

    def __init__(self, chave_de=None, parent=None):
        super().__init__(Qt.Horizontal, parent)
        self.chave_de = chave_de
        self.setSectionsClickable(True)

    def _chave(self, secao: int) -> str | None:
        if self.chave_de is not None:
            return self.chave_de(secao)
        modelo = self.model()
        return modelo.chave_ajuda(secao) if hasattr(modelo, "chave_ajuda") else None

    def _retangulo(self, rect: QRect) -> QRect:
        return QRect(rect.right() - 15, rect.top() + (rect.height() - 13) // 2, 13, 13)

    def paintSection(self, painter, rect, secao):
        painter.save()
        super().paintSection(painter, rect, secao)
        painter.restore()
        chave = self._chave(secao)
        if chave and ajuda.texto(chave):
            painter.save()
            r = self._retangulo(rect)
            painter.setPen(tema.cor("secundaria"))
            painter.drawEllipse(r)
            fonte = QFont(painter.font())
            fonte.setPointSizeF(max(6.0, fonte.pointSizeF() * 0.8))
            painter.setFont(fonte)
            painter.drawText(r, Qt.AlignCenter, "?")
            painter.restore()

    def sectionSizeFromContents(self, secao):
        tam = super().sectionSizeFromContents(secao)
        tam.setWidth(tam.width() + 18)
        return tam

    def mousePressEvent(self, evento):
        secao = self.logicalIndexAt(evento.position().toPoint())
        if secao >= 0:
            x = self.sectionViewportPosition(secao)
            rect = QRect(x, 0, self.sectionSize(secao), self.height())
            if self._retangulo(rect).adjusted(-2, -2, 2, 2).contains(evento.position().toPoint()):
                chave = self._chave(secao)
                if chave and ajuda.texto(chave):
                    self.pedido_ajuda.emit(secao)
                    JanelaAjuda(chave, parent=self).show()
                    return
        super().mousePressEvent(evento)


class FiltroPandas(QSortFilterProxyModel):
    """Ordena pelos valores brutos (números como números, vazios no fim) e filtra pelo texto de qualquer coluna.
    Repassa `definir`, `df` e `chave_ajuda` ao modelo de origem (o código chama `vista.model().definir(df)`)."""

    def __init__(self, origem: ModeloPandas, parent=None):
        super().__init__(parent)
        self.setSourceModel(origem)
        self.setSortRole(Qt.UserRole)
        self.setFilterKeyColumn(-1)
        self.setFilterCaseSensitivity(Qt.CaseInsensitive)
        self.setDynamicSortFilter(False)

    @property
    def df(self) -> pd.DataFrame:
        return self.sourceModel().df

    def definir(self, df: pd.DataFrame):
        self.sourceModel().definir(df)

    def chave_ajuda(self, secao: int) -> str:
        return self.sourceModel().chave_ajuda(secao)

    def buscar(self, texto: str):
        """Mostra só as linhas em que algum texto (rótulo da linha ou casela) contém `texto` (sem diferenciar
        maiúsculas)."""
        self._termo = texto.strip().lower()
        self.invalidateFilter()

    def lessThan(self, esquerda, direita):
        a, b = esquerda.data(Qt.UserRole), direita.data(Qt.UserRole)
        if isinstance(a, str) and isinstance(b, str):
            return a.lower() < b.lower()
        if isinstance(a, float) and isinstance(b, float):
            return a < b
        return isinstance(a, float)  # números antes do texto e dos vazios

    def filterAcceptsRow(self, linha, pai):
        termo = getattr(self, "_termo", "")
        if not termo:
            return True
        origem = self.sourceModel()
        if termo in str(origem.headerData(linha, Qt.Vertical)).lower():
            return True
        return any(termo in formatar(origem.df.iat[linha, j]).lower() for j in range(origem.df.shape[1]))


class TabelaPandas(QTableView):
    """Tabela de um DataFrame: ordenável pelo cabeçalho, com busca (`buscar`) e Ctrl+C (TSV, com o cabeçalho)."""

    def keyPressEvent(self, evento):
        if evento.matches(QKeySequence.Copy):
            self.copiar()
            return
        super().keyPressEvent(evento)

    def texto_tsv(self, so_selecao: bool = True) -> str:
        """As caselas selecionadas (ou a tabela visível inteira) como texto separado por tabulações."""
        modelo = self.model()
        indices = self.selectionModel().selectedIndexes() if so_selecao else []
        if indices:
            linhas = sorted({i.row() for i in indices})
            colunas = sorted({i.column() for i in indices})
        else:
            linhas, colunas = list(range(modelo.rowCount())), list(range(modelo.columnCount()))
        saida = ["\t".join([""] + [str(modelo.headerData(c, Qt.Horizontal)) for c in colunas])]
        for r in linhas:
            celulas = [str(modelo.headerData(r, Qt.Vertical))]
            celulas += [str(modelo.index(r, c).data(Qt.DisplayRole) or "") for c in colunas]
            saida.append("\t".join(celulas))
        return "\n".join(saida)

    def copiar(self, so_selecao: bool = True):
        from PySide6.QtWidgets import QApplication

        QApplication.clipboard().setText(self.texto_tsv(so_selecao))

    def df_visivel(self) -> pd.DataFrame:
        """O DataFrame na ordem e com o filtro da tela."""
        modelo = self.model()
        origem = modelo.sourceModel()
        linhas = [modelo.mapToSource(modelo.index(r, 0)).row() for r in range(modelo.rowCount())]
        return origem.df.iloc[linhas] if origem.df.shape[1] else origem.df


def tabela_pandas(df: pd.DataFrame | None = None) -> TabelaPandas:
    vista = TabelaPandas()
    vista.setModel(FiltroPandas(ModeloPandas(df), vista))
    vista.setHorizontalHeader(CabecalhoAjuda())
    vista.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
    vista.setSortingEnabled(True)
    vista.horizontalHeader().setSortIndicator(-1, Qt.AscendingOrder)
    vista.setAlternatingRowColors(True)
    return vista


# ------------------------------------------------------------------------------------------- 2º plano
class Cancelado(Exception):
    """Levantada pelo callback de progresso quando o usuário cancela a tarefa."""


class SinaisTarefa(QObject):
    concluida = Signal(object)
    falhou = Signal(str)
    progresso = Signal(str, int, int)
    cancelada = Signal()


class Ponte(QObject):
    """Recebe os sinais de uma `Tarefa` na thread da interface (o objeto vive nela, e a conexão fica enfileirada)."""

    def __init__(self, concluir, falhar, progresso=None, cancelar=None):
        super().__init__()
        self._concluir, self._falhar, self._progresso, self._cancelar = concluir, falhar, progresso, cancelar

    @Slot()
    def cancelada(self):
        if self._cancelar is not None:
            self._cancelar()

    @Slot(object)
    def concluida(self, resultado):
        self._concluir(resultado)

    @Slot(str)
    def falhou(self, mensagem):
        self._falhar(mensagem)

    @Slot(str, int, int)
    def progresso(self, etapa, feito, total):
        if self._progresso is not None:
            self._progresso(etapa, feito, total)


class Tarefa(QRunnable):
    """Roda `funcao(progresso)` num QThreadPool e devolve o resultado pelo sinal `concluida`.

    `cancelar = True` interrompe a tarefa na próxima chamada do callback de progresso (ou antes de começar, se ela
    ainda estiver na fila): o sinal `cancelada` é emitido no lugar de `concluida`."""

    def __init__(self, funcao):
        super().__init__()
        self.funcao = funcao
        self.sinais = SinaisTarefa()
        self.cancelar = False
        self.setAutoDelete(True)

    def _progresso(self, etapa, i, n):
        if self.cancelar:
            raise Cancelado
        self._emitir(self.sinais.progresso, etapa, int(i), int(n))

    def _emitir(self, sinal, *args):
        try:
            sinal.emit(*args)
        except RuntimeError:  # a janela foi fechada enquanto a tarefa rodava: não há mais quem receba o resultado
            pass

    def run(self):
        try:
            if self.cancelar:
                raise Cancelado
            resultado = self.funcao(self._progresso)
        except Cancelado:
            self._emitir(self.sinais.cancelada)
            return
        except Exception as erro:  # noqa: BLE001 - qualquer falha vai para a interface
            mensagem = str(erro) if isinstance(erro, ValueError) else f"{erro!r}\n{traceback.format_exc()}"
            self._emitir(self.sinais.falhou, mensagem)
            return
        self._emitir(self.sinais.concluida, resultado)


class DialogoTexto(QDialog):
    """Texto em Markdown para ler, copiar e salvar (texto de métodos, leitura assistida)."""

    copiado = Signal()

    def __init__(self, titulo: str, markdown: str, parent=None, ajuda: str | None = None):
        super().__init__(parent)
        self.markdown = markdown
        self.setWindowTitle(titulo)
        self.resize(760, 620)
        lay = QVBoxLayout(self)
        self.texto = QTextBrowser()
        self.texto.setMarkdown(markdown)
        lay.addWidget(self.texto)
        botoes = QDialogButtonBox(QDialogButtonBox.Close)
        copiar = botoes.addButton(tr("ui.relatorio.copiar"), QDialogButtonBox.ActionRole)
        copiar.clicked.connect(self.copiar)
        salvar = botoes.addButton(tr("ui.relatorio.salvar_md"), QDialogButtonBox.ActionRole)
        salvar.clicked.connect(lambda: self.salvar())
        botoes.rejected.connect(self.reject)
        linha = QHBoxLayout()
        if ajuda:
            linha.addWidget(BotaoAjuda(ajuda))
        linha.addWidget(botoes, 1)
        lay.addLayout(linha)

    def copiar(self):
        from PySide6.QtWidgets import QApplication

        QApplication.clipboard().setText(self.markdown)
        self.copiado.emit()

    def salvar(self, caminho=None):
        from pathlib import Path

        from PySide6.QtWidgets import QFileDialog

        if caminho is None:
            caminho, _ = QFileDialog.getSaveFileName(self, tr("ui.relatorio.salvar_md"), "metodos.md",
                                                     tr("ui.filtro_md"))
            if not caminho:
                return None
        Path(caminho).write_text(self.markdown, encoding="utf-8")
        return Path(caminho)


def rotulo_negrito(texto: str) -> QLabel:
    r = QLabel(texto)
    f = r.font()
    f.setBold(True)
    r.setFont(f)
    return r
