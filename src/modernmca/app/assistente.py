"""Assistente de importação: formato detectado, coluna de identificação e agrupamento das colunas 0/1."""
from __future__ import annotations

from PySide6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QFormLayout, QLabel, QTableWidget,
                               QTableWidgetItem, QVBoxLayout)

from ..core import entradas
from ..core.avisos import ErroACM
from ..i18n import tr
from . import tema
from .comum import com_ajuda, tabela_pandas


class AssistenteImportacao(QDialog):
    def __init__(self, caminho, parent=None, config: dict | None = None):
        super().__init__(parent)
        self.caminho = caminho
        self.leitura = None
        self._editado = False
        self.setWindowTitle(tr("ui.importar.titulo"))
        self.resize(820, 620)
        config = config or {}
        self.bruta = entradas.ler_tabela(caminho)
        self.bruta.columns = [str(c) for c in self.bruta.columns]

        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(str(caminho)))
        form = QFormLayout()
        self.formato = QComboBox()
        for valor, chave in (("auto", "ui.importar.auto"), ("variaveis", "ui.importar.variaveis"),
                             ("disjuntiva", "ui.importar.disjuntiva")):
            self.formato.addItem(tr(chave), valor)
        self.coluna_id = QComboBox()
        self.coluna_id.addItem(tr("ui.importar.sem_id"), None)
        for c in self.bruta.columns:
            self.coluna_id.addItem(c, c)
        detectada = entradas.detectar_coluna_id(self.bruta)
        self.coluna_id.setCurrentIndex(self.coluna_id.findData(config.get("coluna_id", detectada)) if
                                       config.get("coluna_id", detectada) is not None else 0)
        self.separador = QComboBox()
        for s in ("auto", "=", ":", "_"):
            self.separador.addItem(tr("ui.importar.auto") if s == "auto" else s, s)
        self.posicao = QComboBox()
        for p, chave in (("auto", "ui.importar.auto"), ("validar", "ui.importar.validar"),
                         ("primeiro", "ui.importar.primeiro"), ("ultimo", "ui.importar.ultimo")):
            self.posicao.addItem(tr(chave), p)
        form.addRow(tr("ui.importar.formato"), com_ajuda(self.formato, "formato"))
        form.addRow(tr("ui.importar.coluna_id"), com_ajuda(self.coluna_id, "coluna_id"))
        form.addRow(tr("ui.importar.separador"), com_ajuda(self.separador, "separador"))
        form.addRow(tr("ui.importar.posicao"), self.posicao)
        lay.addLayout(form)
        self.situacao = QLabel()
        self.situacao.setWordWrap(True)
        lay.addWidget(self.situacao)
        lay.addWidget(QLabel(tr("ui.importar.agrupamento")))
        self.grupos = QTableWidget(0, 3)
        self.grupos.setHorizontalHeaderLabels([tr("ui.importar.coluna"), tr("ui.col.variavel"),
                                               tr("ui.col.categoria")])
        self.grupos.itemChanged.connect(self._grupo_editado)
        lay.addWidget(self.grupos, 1)
        lay.addWidget(QLabel(tr("ui.importar.previa")))
        self.previa = tabela_pandas()
        lay.addWidget(self.previa, 2)
        self.botoes = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.botoes.accepted.connect(self.accept)
        self.botoes.rejected.connect(self.reject)
        lay.addWidget(self.botoes)
        for combo in (self.formato, self.coluna_id, self.separador, self.posicao):
            combo.currentIndexChanged.connect(self._mudou)
        self.atualizar()

    def _mudou(self):
        self._editado = False
        self.atualizar()

    def agrupamento_editado(self) -> dict | None:
        if not self._editado:
            return None
        grupos: dict = {}
        for i in range(self.grupos.rowCount()):
            col = self.grupos.item(i, 0).text()
            var = self.grupos.item(i, 1).text().strip() or col
            cat = self.grupos.item(i, 2).text().strip() or col
            grupos.setdefault(var, {})[col] = cat
        return grupos

    def _grupo_editado(self, _item):
        if not getattr(self, "_preenchendo", False):
            self._editado = True
            self.atualizar()

    def configuracao(self) -> dict:
        return {"formato": self.formato.currentData(), "coluna_id": self.coluna_id.currentData(),
                "separador": self.separador.currentData(), "posicao": self.posicao.currentData(),
                "agrupamento": self.agrupamento_editado()}

    def atualizar(self):
        c = self.configuracao()
        try:
            self.leitura = entradas.carregar(self.caminho, formato=c["formato"], coluna_id=c["coluna_id"],
                                             separador=c["separador"], posicao=c["posicao"],
                                             agrupamento=c["agrupamento"])
        except ErroACM as erro:
            self.leitura = None
            self.situacao.setText(f"<span style='color:{tema.cor('erro').name()}'>{erro}</span>")
            self.botoes.button(QDialogButtonBox.Ok).setEnabled(False)
            return
        self.botoes.button(QDialogButtonBox.Ok).setEnabled(True)
        L = self.leitura
        texto = tr("ui.importar.detectado", formato=tr(f"ui.importar.{L.formato}"), n=len(L.variaveis),
                   q=L.variaveis.shape[1])
        if L.avisos:
            texto += "<br>" + "<br>".join(str(a) for a in L.avisos)
        self.situacao.setText(texto)
        self.previa.model().definir(L.variaveis.head(30))
        self._preenchendo = True
        self.grupos.setRowCount(0)
        if L.agrupamento:
            for var, mapa in L.agrupamento.items():
                for col, cat in mapa.items():
                    i = self.grupos.rowCount()
                    self.grupos.insertRow(i)
                    item = QTableWidgetItem(col)
                    item.setFlags(item.flags() & ~item.flags().ItemIsEditable)
                    self.grupos.setItem(i, 0, item)
                    self.grupos.setItem(i, 1, QTableWidgetItem(var))
                    self.grupos.setItem(i, 2, QTableWidgetItem(cat))
        self.grupos.setVisible(bool(L.agrupamento))
        self._preenchendo = False
