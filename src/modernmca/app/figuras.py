"""Construtor de figuras: acrescentar figuras (outros planos, indivíduos por categoria com elipses, categorias com
trajetórias ou bootstrap), editar as opções de cada figura e escolher quais aparecem.

As figuras acrescentadas ficam em `figuras.extras`; as escondidas, em `figuras.ocultas`; as opções de uma figura da
lista padrão, em `figuras.opcoes[id]`. Assim a lista padrão continua acompanhando a análise (uma figura de foco por
classe, por exemplo)."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox,
                               QFormLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QPushButton,
                               QSpinBox, QVBoxLayout, QWidget)

from ..i18n import tr
from .comum import com_ajuda

TIPOS = ("subnuvens", "categorias", "individuos")
ELIPSES = ("concentracao", "confianca", "ambas", "nenhuma")
OPCOES_EDITAVEIS = ("titulo", "plano", "figsize", "elipses", "trajetorias", "bootstrap", "mostrar_individuos",
                    "mostrar_passivas", "suplementares", "variavel")


class DialogoOrdem(QDialog):
    """Ordem das categorias de uma variável (arraste ou use os botões), para a trajetória."""

    def __init__(self, variavel: str, valores: list[str], parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("ui.figs.ordem_titulo", var=variavel))
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(tr("ui.figs.ordem_instrucao")))
        self.lista = QListWidget()
        self.lista.setDragDropMode(QAbstractItemView.InternalMove)
        self.lista.addItems(list(valores))
        lay.addWidget(self.lista)
        botoes = QHBoxLayout()
        for chave, passo in (("ui.figs.subir", -1), ("ui.figs.descer", 1)):
            bt = QPushButton(tr(chave))
            bt.clicked.connect(lambda _=False, p=passo: self.mover(p))
            botoes.addWidget(bt)
        lay.addLayout(botoes)
        ok = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        ok.accepted.connect(self.accept)
        ok.rejected.connect(self.reject)
        lay.addWidget(ok)

    def mover(self, passo: int):
        i = self.lista.currentRow()
        j = i + passo
        if i < 0 or not 0 <= j < self.lista.count():
            return
        item = self.lista.takeItem(i)
        self.lista.insertItem(j, item)
        self.lista.setCurrentRow(j)

    def ordem(self) -> list[str]:
        return [self.lista.item(i).text() for i in range(self.lista.count())]


class DialogoFigura(QDialog):
    """Nova figura (ou as opções de uma figura existente)."""

    def __init__(self, janela, espec: dict | None = None, parent=None):
        super().__init__(parent or janela)
        self.janela = janela
        self.espec = dict(espec or {})
        a = janela.analise
        self.setWindowTitle(tr("ui.figs.editar_titulo") if espec else tr("ui.figs.nova_titulo"))
        lay = QVBoxLayout(self)
        form = QFormLayout()
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        self.tipo = QComboBox()
        for t in TIPOS:
            self.tipo.addItem(tr(f"ui.figs.tipo.{t}"), t)
        self.tipo.setCurrentIndex(max(self.tipo.findData(self.espec.get("tipo", "subnuvens")), 0))
        self.tipo.setEnabled(not espec)
        n_dims = a.modelo.n_dims_ if a is not None and a.modelo is not None else 10
        plano = self.espec.get("plano") or (a.cfg["analise"]["plano"] if a is not None else [0, 1])
        self.eixo_x, self.eixo_y = QSpinBox(), QSpinBox()
        for sp, v in ((self.eixo_x, plano[0]), (self.eixo_y, plano[1])):
            sp.setRange(1, max(2, n_dims))
            sp.setValue(int(v) + 1)
        caixa_plano = QWidget()
        hl = QHBoxLayout(caixa_plano)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.addWidget(self.eixo_x)
        hl.addWidget(QLabel("×"))
        hl.addWidget(self.eixo_y)
        self.variavel = QComboBox()
        for col in (janela.leitura.variaveis.columns if janela.leitura is not None else []):
            self.variavel.addItem(str(col), str(col))
        self.variavel.setCurrentIndex(max(self.variavel.findData(self.espec.get("variavel")), 0))
        self.elipses = QComboBox()
        for e in ELIPSES:
            self.elipses.addItem(tr(f"ui.figs.elipses.{e}"), e)
        self.elipses.setCurrentIndex(max(self.elipses.findData(self.espec.get("elipses", "concentracao")), 0))
        self.trajetorias = QListWidget()
        self.trajetorias.setMaximumHeight(120)
        escolhidas = set(self.espec.get("trajetorias") or [])
        ativas = a.variaveis_por_papel("ativa") if a is not None else []
        for var in ativas:
            item = QListWidgetItem(str(var))
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Checked if var in escolhidas else Qt.Unchecked)
            self.trajetorias.addItem(item)
        self.bt_ordem = QPushButton(tr("ui.figs.ordem"))
        self.bt_ordem.clicked.connect(self.ordenar)
        self.bootstrap = QCheckBox(tr("ui.figs.bootstrap"))
        self.bootstrap.setChecked(bool(self.espec.get("bootstrap")))
        self.individuos = QCheckBox(tr("ui.figs.mostrar_individuos"))
        self.individuos.setChecked(bool(self.espec.get("mostrar_individuos")))
        self.passivas = QCheckBox(tr("ui.figs.mostrar_passivas"))
        self.passivas.setChecked(bool(self.espec.get("mostrar_passivas")))
        self.suplementares = QCheckBox(tr("ui.figs.suplementares"))
        self.suplementares.setChecked(bool(self.espec.get("suplementares", True)))
        self.titulo = QLineEdit(self.espec.get("titulo") or "")
        self.largura, self.altura = QDoubleSpinBox(), QDoubleSpinBox()
        figsize = self.espec.get("figsize") or (0, 0)
        for sp, v in ((self.largura, figsize[0]), (self.altura, figsize[1])):
            sp.setRange(0, 80)
            sp.setDecimals(1)
            sp.setSuffix(" cm")
            sp.setSpecialValueText(tr("ui.padrao"))
            sp.setValue(round(float(v) * 2.54, 1))
        caixa_tam = QWidget()
        ht = QHBoxLayout(caixa_tam)
        ht.setContentsMargins(0, 0, 0, 0)
        ht.addWidget(self.largura)
        ht.addWidget(QLabel("×"))
        ht.addWidget(self.altura)
        form.addRow(tr("ui.figs.tipo"), com_ajuda(self.tipo, "construtor_figuras"))
        form.addRow(tr("ui.figs.plano"), caixa_plano)
        self.linha_variavel = (tr("ui.figs.variavel"), com_ajuda(self.variavel, "subnuvens"))
        form.addRow(*self.linha_variavel)
        form.addRow(tr("ui.figs.elipses"), com_ajuda(self.elipses, "elipses"))
        form.addRow(tr("ui.figs.trajetorias"), com_ajuda(self.trajetorias, "trajetorias"))
        form.addRow("", self.bt_ordem)
        form.addRow("", com_ajuda(self.bootstrap, "bootstrap_categorias"))
        form.addRow("", self.individuos)
        form.addRow("", self.passivas)
        form.addRow("", self.suplementares)
        form.addRow(tr("ui.figs.titulo"), self.titulo)
        form.addRow(tr("ui.figs.tamanho"), caixa_tam)
        self.form = form
        lay.addLayout(form)
        botoes = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        botoes.accepted.connect(self.accept)
        botoes.rejected.connect(self.reject)
        lay.addWidget(botoes)
        self.tipo.currentIndexChanged.connect(self._estado)
        self._estado()

    def _estado(self):
        t = self.tipo.currentData()
        for w, tipos in ((self.variavel, ("subnuvens",)), (self.elipses, ("subnuvens",)),
                         (self.trajetorias, ("categorias",)), (self.bt_ordem, ("categorias",)),
                         (self.bootstrap, ("categorias",)), (self.individuos, ("categorias",)),
                         (self.passivas, ("categorias",)), (self.suplementares, ("categorias",))):
            w.setEnabled(t in tipos)

    def ordenar(self):
        item = self.trajetorias.currentItem() or next(
            (self.trajetorias.item(i) for i in range(self.trajetorias.count())
             if self.trajetorias.item(i).checkState() == Qt.Checked), None)
        if item is None or self.janela.analise is None:
            return
        var = item.text()
        dialogo = DialogoOrdem(var, self.janela.analise.ordem_categorias(var), self)
        if dialogo.exec() == QDialog.Accepted:
            self.janela.projeto.dados["figuras"].setdefault("ordens", {})[var] = dialogo.ordem()

    def resultado(self) -> dict:
        """A especificação da figura com o que foi escolhido (só as opções do tipo)."""
        t = self.tipo.currentData()
        espec = {"tipo": t, "plano": [self.eixo_x.value() - 1, self.eixo_y.value() - 1]}
        if self.titulo.text().strip():
            espec["titulo"] = self.titulo.text().strip()
        if self.largura.value() > 0 and self.altura.value() > 0:
            espec["figsize"] = [round(self.largura.value() / 2.54, 3), round(self.altura.value() / 2.54, 3)]
        if t == "subnuvens":
            espec["variavel"] = self.variavel.currentData()
            espec["elipses"] = self.elipses.currentData()
        elif t == "categorias":
            espec["trajetorias"] = [self.trajetorias.item(i).text() for i in range(self.trajetorias.count())
                                    if self.trajetorias.item(i).checkState() == Qt.Checked]
            espec["bootstrap"] = self.bootstrap.isChecked()
            espec["mostrar_individuos"] = self.individuos.isChecked()
            espec["mostrar_passivas"] = self.passivas.isChecked()
            espec["suplementares"] = self.suplementares.isChecked()
        elif t == "individuos":
            espec.setdefault("contornos", True)
        return espec


def nome_nova(espec: dict, analise) -> str:
    """Nome da aba de uma figura acrescentada."""
    plano = espec.get("plano", [0, 1])
    sufixo = f" ({plano[0] + 1}×{plano[1] + 1})"
    if espec["tipo"] == "subnuvens":
        var = espec.get("variavel")
        nome = ((analise.cfg["variaveis"].get(var) or {}).get("nome") if analise is not None else None) or var
        return tr("ui.figs.nome.subnuvens", var=nome) + sufixo
    return tr(f"ui.figs.nome.{espec['tipo']}") + sufixo


class DialogoFiguras(QDialog):
    """Lista das figuras: marque as que aparecem; acrescente, edite ou remova."""

    def __init__(self, janela, parent=None):
        super().__init__(parent or janela)
        self.janela = janela
        self.setWindowTitle(tr("ui.figs.gerenciar_titulo"))
        self.resize(520, 460)
        lay = QVBoxLayout(self)
        instrucao = QLabel(tr("ui.figs.instrucao"))
        instrucao.setWordWrap(True)
        lay.addWidget(com_ajuda(instrucao, "construtor_figuras"))
        self.lista = QListWidget()
        lay.addWidget(self.lista, 1)
        botoes = QHBoxLayout()
        for chave, funcao in (("ui.figs.nova", self.nova), ("ui.figs.editar", self.editar),
                              ("ui.figs.remover", self.remover)):
            bt = QPushButton(tr(chave))
            bt.clicked.connect(lambda _=False, f=funcao: f())
            botoes.addWidget(bt)
        lay.addLayout(botoes)
        ok = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        ok.accepted.connect(self.accept)
        ok.rejected.connect(self.reject)
        lay.addWidget(ok)
        self.f = janela.projeto.dados["figuras"]
        self.extras = [dict(e) for e in self.f.get("extras") or []]
        self.opcoes = {k: dict(v) for k, v in (self.f.get("opcoes") or {}).items()}
        self.preencher(set(self.f.get("ocultas") or []))

    def especs(self) -> list[dict]:
        a = self.janela.analise
        base = a._especificacoes_base() if a is not None else []
        return base + self.extras

    def preencher(self, ocultas: set):
        self.lista.clear()
        for e in self.especs():
            espec = {**e, **self.opcoes.get(e["id"], {})}
            item = QListWidgetItem(self.janela.titulo_figura(espec))
            item.setData(Qt.UserRole, e["id"])
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Unchecked if e["id"] in ocultas else Qt.Checked)
            self.lista.addItem(item)

    def _ocultas(self) -> set:
        return {self.lista.item(i).data(Qt.UserRole) for i in range(self.lista.count())
                if self.lista.item(i).checkState() != Qt.Checked}

    def acrescentar(self, espec: dict) -> str:
        n = 1 + max([int(e["id"].rsplit("_", 1)[1]) for e in self.extras if e["id"].startswith("extra_")] or [0])
        espec = {**espec, "id": f"extra_{n}"}
        espec["nome"] = nome_nova(espec, self.janela.analise)
        self.extras.append(espec)
        self.preencher(self._ocultas())
        return espec["id"]

    def nova(self):
        dialogo = DialogoFigura(self.janela, parent=self)
        if dialogo.exec() == QDialog.Accepted:
            self.acrescentar(dialogo.resultado())

    def editar(self, fid: str | None = None, novo: dict | None = None):
        item = self.lista.currentItem()
        fid = fid or (item.data(Qt.UserRole) if item is not None else None)
        if fid is None:
            return
        extra = next((e for e in self.extras if e["id"] == fid), None)
        base = next(e for e in self.especs() if e["id"] == fid)
        if novo is None:
            dialogo = DialogoFigura(self.janela, {**base, **self.opcoes.get(fid, {})}, parent=self)
            if dialogo.exec() != QDialog.Accepted:
                return
            novo = dialogo.resultado()
        if extra is not None:
            extra.update(novo)
            extra["nome"] = nome_nova(extra, self.janela.analise)
        else:
            self.opcoes[fid] = {**self.opcoes.get(fid, {}),
                                **{k: v for k, v in novo.items() if k in OPCOES_EDITAVEIS}}
        self.preencher(self._ocultas())

    def remover(self, fid: str | None = None):
        item = self.lista.currentItem()
        fid = fid or (item.data(Qt.UserRole) if item is not None else None)
        if fid is None:
            return
        if any(e["id"] == fid for e in self.extras):
            self.extras = [e for e in self.extras if e["id"] != fid]
            self.opcoes.pop(fid, None)
            self.preencher(self._ocultas() - {fid})
        else:
            for i in range(self.lista.count()):
                if self.lista.item(i).data(Qt.UserRole) == fid:
                    self.lista.item(i).setCheckState(Qt.Unchecked)

    def aplicar(self):
        """Grava no projeto as figuras acrescentadas, as escondidas e as opções."""
        self.f["extras"] = self.extras
        self.f["ocultas"] = sorted(self._ocultas())
        self.f["opcoes"] = {k: v for k, v in self.opcoes.items() if v}
