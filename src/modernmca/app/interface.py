"""Peças da interface que orientam o usuário: tela inicial, faixas de instrução dos painéis, central de avisos,
barra das tabelas (busca, copiar, salvar), histórico de desfazer/refazer e lista de arquivos recentes."""
from __future__ import annotations

import copy
import time
from pathlib import Path

from PySide6.QtCore import QRectF, QSettings, Qt, Signal
from PySide6.QtGui import QPainter, QPalette
from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QFileDialog, QFrame, QHBoxLayout, QLabel, QLineEdit,
                               QListWidget, QListWidgetItem, QPushButton, QTextBrowser, QToolButton, QVBoxLayout,
                               QWidget)

from ..i18n import CATALOGOS, idioma_atual, tr
from . import tema
from .tema import texto_secundario

MAX_RECENTES = 10


# ------------------------------------------------------------------------------------------------- recentes
def recentes() -> list[str]:
    """Arquivos abertos por último (projetos e dados), do mais recente ao mais antigo, só os que ainda existem."""
    lista = QSettings().value("recentes", []) or []
    if isinstance(lista, str):
        lista = [lista]
    return [c for c in lista if Path(c).exists()]


def lembrar(caminho) -> None:
    caminho = str(Path(caminho).resolve())
    lista = [c for c in recentes() if c != caminho]
    QSettings().setValue("recentes", [caminho] + lista[: MAX_RECENTES - 1])


def limpar_recentes() -> None:
    QSettings().setValue("recentes", [])


# ------------------------------------------------------------------------------------------------- tela inicial
class TelaInicial(QWidget):
    """O que aparece no lugar das figuras enquanto nenhum dado foi aberto: os passos, os botões e os recentes."""

    abrir_dados = Signal()
    abrir_projeto = Signal()
    abrir_exemplo = Signal()
    abrir_recente = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("tela_inicial")
        externo = QHBoxLayout(self)
        externo.addStretch(1)
        coluna = QVBoxLayout()
        coluna.addStretch(1)
        titulo = QLabel(tr("ui.inicio.titulo"))
        fonte = titulo.font()
        fonte.setPointSizeF(fonte.pointSizeF() * 1.8)
        fonte.setBold(True)
        titulo.setFont(fonte)
        coluna.addWidget(titulo)
        sub = QLabel(tr("ui.inicio.subtitulo"))
        sub.setWordWrap(True)
        coluna.addWidget(sub)
        passos = QLabel(tr("ui.inicio.passos"))
        passos.setWordWrap(True)
        passos.setTextFormat(Qt.RichText)
        coluna.addWidget(passos)
        botoes = QHBoxLayout()
        for chave, sinal in (("ui.inicio.abrir_dados", self.abrir_dados), ("ui.inicio.abrir_projeto", self.abrir_projeto),
                             ("ui.inicio.exemplo", self.abrir_exemplo)):
            bt = QPushButton(tr(chave))
            bt.setMinimumHeight(34)
            bt.clicked.connect(lambda _=False, s=sinal: s.emit())
            if chave == "ui.inicio.exemplo":
                bt.setToolTip(tr("ui.inicio.exemplo_dica"))
            botoes.addWidget(bt)
        coluna.addLayout(botoes)
        dica = QLabel(tr("ui.inicio.arrastar"))
        texto_secundario(dica)
        coluna.addWidget(dica)
        coluna.addSpacing(12)
        rotulo = QLabel(f"<b>{tr('ui.inicio.recentes')}</b>")
        coluna.addWidget(rotulo)
        self.lista = QListWidget()
        self.lista.setMaximumHeight(170)
        self.lista.itemActivated.connect(lambda item: self.abrir_recente.emit(item.data(Qt.UserRole)))
        self.lista.itemDoubleClicked.connect(lambda item: self.abrir_recente.emit(item.data(Qt.UserRole)))
        coluna.addWidget(self.lista)
        coluna.addStretch(2)
        caixa = QWidget()
        caixa.setLayout(coluna)
        caixa.setMaximumWidth(760)
        externo.addWidget(caixa, 4)
        externo.addStretch(1)
        self.atualizar()

    def atualizar(self):
        self.lista.clear()
        caminhos = recentes()
        if not caminhos:
            item = QListWidgetItem(tr("ui.inicio.sem_recentes"))
            item.setFlags(Qt.NoItemFlags)
            self.lista.addItem(item)
        for c in caminhos:
            item = QListWidgetItem(f"{Path(c).name}    —    {Path(c).parent}")
            item.setData(Qt.UserRole, c)
            item.setToolTip(c)
            self.lista.addItem(item)


# ------------------------------------------------------------------------------------------- faixas de instrução
class FaixaInstrucao(QFrame):
    """Uma ou duas frases no topo de um painel: o que ele faz e o que fazer nele. Some com o "×" (lembrado entre as
    sessões) e volta pelo menu Exibir › Instruções nos painéis."""

    def __init__(self, chave: str, parent=None):
        super().__init__(parent)
        self.chave = chave
        self.setObjectName(f"instrucao_{chave}")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(8, 6, 4, 6)
        texto = QLabel(tr(f"ui.instr.{chave}"))
        texto.setWordWrap(True)
        texto.setTextFormat(Qt.RichText)
        lay.addWidget(texto, 1)
        fechar = QToolButton()
        fechar.setText("×")
        fechar.setAutoRaise(True)
        fechar.setToolTip(tr("ui.instr.fechar"))
        fechar.clicked.connect(self.dispensar)
        lay.addWidget(fechar, 0, Qt.AlignTop)
        self.atualizar()

    def paintEvent(self, evento):
        """Fundo arredondado com as cores da paleta (acompanha a troca de tema; uma folha de estilo com palette()
        ficaria com as cores do tema anterior)."""
        pintor = QPainter(self)
        pintor.setRenderHint(QPainter.Antialiasing)
        pintor.setPen(self.palette().color(QPalette.Mid))
        pintor.setBrush(self.palette().color(QPalette.AlternateBase))
        pintor.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 4, 4)
        pintor.end()

    def dispensar(self):
        QSettings().setValue(f"instrucoes/{self.chave}", False)
        self.hide()

    def atualizar(self):
        self.setVisible(bool(QSettings().value("instrucoes/mostrar", True, type=bool))
                        and bool(QSettings().value(f"instrucoes/{self.chave}", True, type=bool)))


def mostrar_instrucoes(ligar: bool, faixas) -> None:
    """Liga ou desliga todas as faixas (ligar também traz de volta as que foram dispensadas)."""
    QSettings().setValue("instrucoes/mostrar", bool(ligar))
    for faixa in faixas:
        if ligar:
            QSettings().setValue(f"instrucoes/{faixa.chave}", True)
        faixa.atualizar()


def com_instrucao(painel: QWidget, chave: str) -> tuple[QWidget, FaixaInstrucao]:
    caixa = QWidget()
    lay = QVBoxLayout(caixa)
    lay.setContentsMargins(0, 0, 0, 0)
    faixa = FaixaInstrucao(chave)
    lay.addWidget(faixa)
    lay.addWidget(painel, 1)
    return caixa, faixa


# ------------------------------------------------------------------------------------------- central de avisos
def acao_do_aviso(aviso) -> str | None:
    """O que fazer diante de um aviso do núcleo (texto do catálogo `acao.<código>`), se houver."""
    codigo = getattr(aviso, "codigo", None)
    if not codigo:
        return None
    chave = f"acao.{codigo}"
    return tr(chave) if chave in CATALOGOS.get(idioma_atual(), CATALOGOS["en"]) else None


def html_avisos(avisos) -> str:
    import html

    if not avisos:
        return f"<p>{html.escape(tr('ui.avisos.nenhum'))}</p>"
    partes = [f"<p style='color:{tema.cor('secundaria').name()}'>{html.escape(tr('ui.avisos.instrucao'))}</p>"]
    for aviso in avisos:
        partes.append(f"<p><b>⚠ {html.escape(str(aviso))}</b>")
        acao = acao_do_aviso(aviso)
        if acao:
            partes.append(f"<br>{html.escape(tr('ui.avisos.o_que_fazer'))} {html.escape(acao)}")
        partes.append("</p>")
    return "\n".join(partes)


class DialogoAvisos(QDialog):
    """Todos os avisos da análise, cada um com o que significa e o que fazer."""

    def __init__(self, avisos, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("ui.avisos.titulo"))
        self.resize(640, 460)
        lay = QVBoxLayout(self)
        self.texto = QTextBrowser()
        self.texto.setHtml(html_avisos(list(avisos)))
        lay.addWidget(self.texto)
        botoes = QDialogButtonBox(QDialogButtonBox.Close)
        botoes.rejected.connect(self.reject)
        lay.addWidget(botoes)


# ------------------------------------------------------------------------------------------- barra das tabelas
class BarraTabelas(QWidget):
    """Busca, copiar e salvar a tabela da aba atual, mais a legenda dos destaques."""

    mensagem = Signal(str)

    def __init__(self, abas, parent=None):
        super().__init__(parent)
        self.abas = abas
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        linha = QHBoxLayout()
        self.busca = QLineEdit()
        self.busca.setPlaceholderText(tr("ui.tabelas.buscar"))
        self.busca.setClearButtonEnabled(True)
        self.busca.textChanged.connect(self.buscar)
        linha.addWidget(self.busca, 1)
        copiar = QPushButton(tr("ui.tabelas.copiar"))
        copiar.clicked.connect(self.copiar)
        salvar = QPushButton(tr("ui.tabelas.salvar"))
        salvar.clicked.connect(lambda: self.salvar())
        linha.addWidget(copiar)
        linha.addWidget(salvar)
        lay.addLayout(linha)
        legenda = QLabel(tr("ui.tabelas.legenda"))
        legenda.setWordWrap(True)
        texto_secundario(legenda, escala=0.9)
        lay.addWidget(legenda)
        abas.currentChanged.connect(lambda _: self.buscar(self.busca.text()))

    def vista(self):
        return self.abas.currentWidget()

    def buscar(self, texto: str):
        vista = self.vista()
        if vista is not None and hasattr(vista.model(), "buscar"):
            vista.model().buscar(texto)

    def copiar(self):
        vista = self.vista()
        if vista is None:
            return
        vista.copiar(so_selecao=bool(vista.selectionModel().selectedIndexes()))
        self.mensagem.emit(tr("ui.tabelas.copiada", n=vista.model().rowCount()))

    def salvar(self, caminho=None):
        vista = self.vista()
        if vista is None:
            return None
        nome = vista.objectName().removeprefix("tabela_") or "tabela"
        if caminho is None:
            caminho, filtro = QFileDialog.getSaveFileName(self, tr("ui.tabelas.salvar"), f"{nome}.csv",
                                                          tr("ui.filtro_tabela"))
            if not caminho:
                return None
            if not Path(caminho).suffix:
                caminho += ".xlsx" if "xlsx" in filtro else ".csv"
        caminho = Path(caminho)
        df = vista.df_visivel()
        if caminho.suffix.lower() == ".xlsx":
            from ..exportar import gravar_xlsx

            gravar_xlsx({nome: df}, caminho)
        else:
            df.to_csv(caminho)
        self.mensagem.emit(tr("ui.tabelas.salva", arquivo=str(caminho)))
        return caminho


# ------------------------------------------------------------------------------------------- desfazer/refazer
class Historico:
    """Pilhas de estados do projeto para desfazer e refazer. Mudanças seguidas (menos de `junta` segundos entre elas,
    como cliques numa caixa de número) viram um passo só."""

    def __init__(self, limite: int = 100, junta: float = 0.8):
        self.limite, self.junta = limite, junta
        self.reiniciar(None)

    def reiniciar(self, estado: dict | None):
        self.desfazer_pilha: list[dict] = []
        self.refazer_pilha: list[dict] = []
        self.atual = copy.deepcopy(estado)
        self._ultimo = 0.0

    def registrar(self, estado: dict):
        """Chamado depois de cada mudança: o estado anterior vai para a pilha de desfazer."""
        if self.atual is None or estado == self.atual:
            return
        agora = time.monotonic()
        if not (self.desfazer_pilha and agora - self._ultimo < self.junta):
            self.desfazer_pilha.append(self.atual)
            del self.desfazer_pilha[: -self.limite]
        self._ultimo = agora
        self.atual = copy.deepcopy(estado)
        self.refazer_pilha.clear()

    def desfazer(self, estado: dict) -> dict | None:
        if not self.desfazer_pilha:
            return None
        self.registrar(estado)
        self.refazer_pilha.append(copy.deepcopy(estado))
        self.atual = self.desfazer_pilha.pop()
        self._ultimo = 0.0
        return copy.deepcopy(self.atual)

    def refazer(self, estado: dict) -> dict | None:
        if not self.refazer_pilha:
            return None
        self.desfazer_pilha.append(copy.deepcopy(estado))
        self.atual = self.refazer_pilha.pop()
        self._ultimo = 0.0
        return copy.deepcopy(self.atual)

    @property
    def pode_desfazer(self) -> bool:
        return bool(self.desfazer_pilha)

    @property
    def pode_refazer(self) -> bool:
        return bool(self.refazer_pilha)
