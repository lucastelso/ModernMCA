"""Painéis de configuração: Variáveis, Categorias, Análise, Classificação e Suplementares.

Cada painel edita `janela.projeto.dados` e emite `alterado` (a janela recalcula com atraso de ~300 ms).
"""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QIcon, QImage, QPixmap
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QColorDialog, QComboBox, QDialog, QDialogButtonBox,
                               QDoubleSpinBox, QFileDialog, QFormLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit,
                               QMenu, QPushButton, QSpinBox, QStyledItemDelegate, QTableWidget, QTableWidgetItem,
                               QVBoxLayout, QWidget)

from ..i18n import idioma_atual, tr
from ..viz.categorias import CRITERIOS
from ..viz.estilo import FONTES
from ..viz.marcadores import CATALOGO, PRESETS, estilos_por_grupo, marcador
from . import tema
from .comum import CabecalhoAjuda, com_ajuda

_ICONES: dict = {}
_CAMINHOS: dict = {}


def _caminho_marcador(forma: str):
    """O contorno do marcador do matplotlib como QPainterPath (coordenadas em unidades do marcador, y para cima)."""
    if forma not in _CAMINHOS:
        from matplotlib.markers import MarkerStyle
        from matplotlib.path import Path as CaminhoMpl
        from PySide6.QtGui import QPainterPath

        estilo = MarkerStyle(forma)
        caminho = estilo.get_path().transformed(estilo.get_transform())
        qp = QPainterPath()
        for v, codigo in caminho.iter_segments(simplify=False):
            if codigo == CaminhoMpl.MOVETO:
                qp.moveTo(v[0], -v[1])
            elif codigo == CaminhoMpl.LINETO:
                qp.lineTo(v[0], -v[1])
            elif codigo == CaminhoMpl.CURVE3:
                qp.quadTo(v[0], -v[1], v[2], -v[3])
            elif codigo == CaminhoMpl.CURVE4:
                qp.cubicTo(v[0], -v[1], v[2], -v[3], v[4], -v[5])
            elif codigo == CaminhoMpl.CLOSEPOLY:
                qp.closeSubpath()
        _CAMINHOS[forma] = qp
    return _CAMINHOS[forma]


def icone_marcador(codigo: str, cor: str = "#333333") -> QIcon:
    """Ícone de um marcador do catálogo (a mesma forma do matplotlib, desenhada direto com o QPainter). No tema
    escuro, a forma vai sobre um quadrado branco, o fundo das figuras, para uma cor escura continuar visível."""
    escuro = tema.escuro()
    chave = (codigo, cor, escuro)
    if chave not in _ICONES:
        from PySide6.QtGui import QPainter, QPen

        forma, vazado = marcador(codigo)
        lado = 20
        imagem = QImage(lado, lado, QImage.Format_ARGB32_Premultiplied)
        imagem.fill(Qt.transparent)
        pintor = QPainter(imagem)
        pintor.setRenderHint(QPainter.Antialiasing)
        if escuro:
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(QColor("white"))
            pintor.drawRoundedRect(0, 0, lado, lado, 3, 3)
        pintor.translate(lado / 2, lado / 2)
        pintor.scale(12, 12)
        caneta = QPen(QColor(cor))
        caneta.setWidthF((1.8 if vazado else 1.0) / 12)
        pintor.setPen(caneta)
        pintor.setBrush(Qt.NoBrush if vazado else QColor(cor))
        pintor.drawPath(_caminho_marcador(forma))
        pintor.end()
        _ICONES[chave] = QIcon(QPixmap.fromImage(imagem))
    return _ICONES[chave]


class Painel(QWidget):
    alterado = Signal()

    def __init__(self, janela):
        super().__init__()
        self.janela = janela
        self._bloq = False

    @property
    def projeto(self):
        return self.janela.projeto

    @property
    def cfg(self) -> dict:
        return self.janela.projeto.dados

    def _emitir(self):
        if not self._bloq:
            self.alterado.emit()

    def carregar(self):
        pass

    def resultado(self, analise):
        pass


def _formulario(pai=None) -> QFormLayout:
    """Formulário que cabe num painel estreito: rótulos longos vão para cima do campo."""
    form = QFormLayout(pai) if pai is not None else QFormLayout()
    form.setRowWrapPolicy(QFormLayout.WrapLongRows)
    form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
    return form


def _combo(itens, atual=None) -> QComboBox:
    c = QComboBox()
    c.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
    c.setMinimumContentsLength(8)
    for valor, texto in itens:
        c.addItem(texto, valor)
    i = c.findData(atual)
    c.setCurrentIndex(max(i, 0))
    return c


def _item_fixo(texto: str) -> QTableWidgetItem:
    item = QTableWidgetItem(texto)
    item.setFlags(item.flags() & ~Qt.ItemIsEditable)
    return item


# ------------------------------------------------------------------------------------------------ variáveis
class PainelVariaveis(Painel):
    COLUNAS = [("ui.col.variavel", "variavel"), ("ui.col.faltantes_n", "faltantes"), ("ui.col.papel", "papel"),
               ("ui.col.nome", "variavel"), ("ui.col.grupo", "grupo"), ("ui.col.faltantes", "faltantes")]

    def __init__(self, janela):
        super().__init__(janela)
        lay = QVBoxLayout(self)
        self.tabela = QTableWidget(0, len(self.COLUNAS))
        self.tabela.setHorizontalHeader(CabecalhoAjuda(lambda s: self.COLUNAS[s][1]))
        self.tabela.setHorizontalHeaderLabels([tr(c) for c, _ in self.COLUNAS])
        self.tabela.itemChanged.connect(self._texto_editado)
        self.tabela.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tabela.customContextMenuRequested.connect(self._menu)
        lay.addWidget(self.tabela)

    def _menu(self, posicao):
        linha = self.tabela.rowAt(posicao.y())
        if linha < 0:
            return
        var = self.tabela.item(linha, 0).text()
        menu = QMenu(self)
        menu.addAction(tr("ui.var.recodificar", var=var), lambda: self.janela.recodificar_variavel(var))
        menu.exec(self.tabela.viewport().mapToGlobal(posicao))

    def carregar(self):
        self._bloq = True
        leitura = self.janela.leitura
        V = self.janela.variaveis() if leitura is not None else None
        self.tabela.setRowCount(0)
        if V is not None:
            for var in V.columns:
                e = self.projeto.variavel(var)
                i = self.tabela.rowCount()
                self.tabela.insertRow(i)
                self.tabela.setItem(i, 0, _item_fixo(str(var)))
                self.tabela.setItem(i, 1, _item_fixo(str(int(V[var].isna().sum()))))
                papel = _combo([(p, tr(f"ui.papel.{p}")) for p in ("ativa", "suplementar", "numerica", "ignorada")],
                               e.get("papel", "ativa"))
                papel.currentIndexChanged.connect(lambda _, v=var, c=papel: self._definir(v, "papel", c.currentData()))
                self.tabela.setCellWidget(i, 2, papel)
                self.tabela.setItem(i, 3, QTableWidgetItem(e.get("nome") or ""))
                self.tabela.setItem(i, 4, QTableWidgetItem(e.get("grupo") or ""))
                falt = _combo([(p, tr(f"ui.faltantes.{p}")) for p in ("raise", "passive", "category", "drop")],
                              e.get("faltantes", "raise"))
                falt.currentIndexChanged.connect(lambda _, v=var, c=falt: self._definir(v, "faltantes", c.currentData()))
                self.tabela.setCellWidget(i, 5, falt)
        self.tabela.resizeColumnsToContents()
        self._bloq = False

    def _definir(self, var, campo, valor):
        self.cfg["variaveis"].setdefault(var, {})[campo] = valor
        self._emitir()

    def _texto_editado(self, item):
        if self._bloq or item.column() not in (3, 4):
            return
        var = self.tabela.item(item.row(), 0).text()
        campo = "nome" if item.column() == 3 else "grupo"
        self.cfg["variaveis"].setdefault(var, {})[campo] = item.text().strip() or None
        self._emitir()


# ----------------------------------------------------------------------------------------------- categorias
class PainelCategorias(Painel):
    COLUNAS = [("ui.col.categoria", "categoria"), ("ui.col.rotulo", "rotulo"), ("ui.col.passiva", "passiva"),
               ("ui.col.forma", "estilo_categoria"), ("ui.col.cor", "estilo_categoria"),
               ("ui.col.tamanho", "estilo_categoria"), ("ui.col.modo_rotulo", "modo_rotulo"),
               ("ui.col.n", "n"), ("ui.col.pct", "pct_geral")]
    RARA = 5.0  # % abaixo da qual a categoria é destacada como rara

    def __init__(self, janela):
        super().__init__(janela)
        lay = QVBoxLayout(self)
        topo = QHBoxLayout()
        self.busca = QLineEdit()
        self.busca.setPlaceholderText(tr("ui.cat.buscar"))
        self.busca.setClearButtonEnabled(True)
        self.busca.textChanged.connect(self.filtrar)
        topo.addWidget(self.busca, 1)
        self.bt_raras = QPushButton(tr("ui.cat.raras"))
        self.bt_raras.clicked.connect(lambda: self.janela.categorias_raras())
        topo.addWidget(com_ajuda(self.bt_raras, "categorias_raras"))
        lay.addLayout(topo)
        self.tabela = QTableWidget(0, len(self.COLUNAS))
        self.tabela.setHorizontalHeader(CabecalhoAjuda(lambda s: self.COLUNAS[s][1]))
        self.tabela.setHorizontalHeaderLabels([tr(c) for c, _ in self.COLUNAS])
        self.tabela.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tabela.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.tabela.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tabela.customContextMenuRequested.connect(self._menu_lote)
        self.tabela.itemChanged.connect(self._item_editado)
        lay.addWidget(self.tabela)

    def filtrar(self, termo: str = None):
        termo = (self.busca.text() if termo is None else termo).strip().lower()
        for i in range(self.tabela.rowCount()):
            textos = [self.tabela.item(i, c).text() for c in (0, 1) if self.tabela.item(i, c) is not None]
            self.tabela.setRowHidden(i, bool(termo) and not any(termo in t.lower() for t in textos))

    def frequencias(self) -> dict[str, int]:
        """Efetivo de cada categoria nos dados (os faltantes contam em '<variável>_ND')."""
        V = self.janela.variaveis()
        saida = {}
        for var in V.columns:
            contagem = V[var].dropna().astype(str).value_counts()
            for valor, n in contagem.items():
                saida[f"{var}_{valor}"] = int(n)
            saida[f"{var}_ND"] = saida.get(f"{var}_ND", 0) + int(V[var].isna().sum())
        return saida

    def selecionadas(self) -> list[str]:
        linhas = sorted({i.row() for i in self.tabela.selectedIndexes()})
        return [self.tabela.item(i, 0).text() for i in linhas if not self.tabela.isRowHidden(i)]

    def _menu_lote(self, posicao):
        """Botão direito: aplica forma, cor, modo do rótulo, passiva ou o padrão a todas as linhas selecionadas."""
        linha = self.tabela.rowAt(posicao.y())
        if linha >= 0 and not self.tabela.item(linha, 0).isSelected():
            self.tabela.selectRow(linha)
        cats = self.selecionadas()
        if not cats:
            return
        menu = self.montar_menu_lote(cats)
        menu.exec(self.tabela.viewport().mapToGlobal(posicao))

    def montar_menu_lote(self, cats: list[str]) -> QMenu:
        menu = QMenu(self)
        formas = menu.addMenu(tr("ui.cat.lote_forma"))
        for codigo in CATALOGO:
            formas.addAction(icone_marcador(codigo, "#333333"), codigo,
                             lambda c=codigo: self.aplicar_lote(cats, marcador=c))
        menu.addAction(tr("ui.cat.lote_cor"), lambda: self._cor_lote(cats))
        modos = menu.addMenu(tr("ui.cat.lote_modo"))
        for m in ("auto", "mostrar", "esconder"):
            modos.addAction(tr(f"ui.modo.{m}"), lambda m=m: self.aplicar_lote(cats, modo_rotulo=m))
        menu.addSeparator()
        menu.addAction(tr("ui.cat.lote_passiva"), lambda: self.aplicar_lote(cats, passiva=True))
        menu.addAction(tr("ui.cat.lote_ativa"), lambda: self.aplicar_lote(cats, passiva=False))
        menu.addSeparator()
        menu.addAction(tr("ui.cat.lote_padrao"), lambda: self.aplicar_lote(cats, marcador=None, cor=None,
                                                                            tamanho=None))
        var_de = {c: v for c, v, _ in self.categorias()}
        variaveis = {var_de.get(c) for c in cats} - {None}
        menu.addSeparator()
        juntar = menu.addAction(tr("ui.cat.juntar"), lambda: self.janela.juntar_categorias(cats))
        juntar.setEnabled(len(cats) > 1 and len(variaveis) == 1)
        for var in sorted(variaveis, key=str):
            menu.addAction(tr("ui.cat.recodificar", var=var), lambda v=var: self.janela.recodificar_variavel(v))
        return menu

    def _cor_lote(self, cats):
        cor = QColorDialog.getColor(QColor("#333333"), self)
        if cor.isValid():
            self.aplicar_lote(cats, cor=cor.name())

    def aplicar_lote(self, cats: list[str], **campos):
        ativas = {c for c, _, ativa in self.categorias() if ativa}
        for cat in cats:
            if cat not in ativas and set(campos) & {"marcador", "cor", "tamanho", "modo_rotulo", "passiva"}:
                continue
            entrada = self.cfg["categorias"].setdefault(cat, {})
            for campo, valor in campos.items():
                if valor is None:
                    entrada.pop(campo, None)
                else:
                    entrada[campo] = valor
        self.carregar()
        self._emitir()

    def categorias(self) -> list[tuple[str, str, bool]]:
        """(categoria, variável, ativa?) das variáveis ativas e suplementares."""
        leitura = self.janela.leitura
        if leitura is None:
            return []
        V = self.janela.variaveis()
        saida = []
        for var in V.columns:
            papel = self.projeto.papel(var)
            if papel not in ("ativa", "suplementar"):
                continue
            valores = sorted(map(str, V[var].dropna().unique()))
            pol = self.projeto.variavel(var).get("faltantes", "raise")
            if papel == "ativa" and V[var].isna().any() and pol in ("passive", "category") and "ND" not in valores:
                valores.append("ND")
            saida += [(f"{var}_{v}", var, papel == "ativa") for v in valores]
        return saida

    def _estilos_padrao(self):
        grupos = self.projeto.grupos()
        V = self.janela.variaveis()
        ativas = [v for v in V.columns if self.projeto.papel(v) == "ativa"]
        ordem = list(dict.fromkeys(grupos.get(v, v) for v in ativas))
        return estilos_por_grupo(ordem, self.cfg["figuras"].get("preset", "dissertacao")), grupos

    def carregar(self):
        self._bloq = True
        self.tabela.setRowCount(0)
        cats = self.categorias()
        if cats:
            estilos, grupos = self._estilos_padrao()
            freq = self.frequencias()
            total = len(self.janela.leitura.variaveis)
        for cat, var, ativa in cats:
            e = self.projeto.categoria(cat)
            padrao = estilos.get(grupos.get(var, var), {}) if ativa else {}
            i = self.tabela.rowCount()
            self.tabela.insertRow(i)
            self.tabela.setItem(i, 0, _item_fixo(cat))
            n = freq.get(cat, 0)
            pct = 100 * n / total if total else 0.0
            item_n = _item_fixo(str(n))
            item_pct = _item_fixo(f"{pct:.1f}".replace(".", ",") if idioma_atual() == "pt_BR" else f"{pct:.1f}")
            for item in (item_n, item_pct):
                item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            if pct < self.RARA:
                fonte = item_pct.font()
                fonte.setBold(True)
                item_pct.setFont(fonte)
                item_pct.setForeground(tema.cor("vermelho"))
                item_pct.setToolTip(tr("ui.cat.rara", pct=f"{self.RARA:g}"))
            self.tabela.setItem(i, 7, item_n)
            self.tabela.setItem(i, 8, item_pct)
            self.tabela.setItem(i, 1, QTableWidgetItem(e.get("rotulo") or ""))
            passiva = QTableWidgetItem()
            passiva.setFlags((passiva.flags() | Qt.ItemIsUserCheckable) & ~Qt.ItemIsEditable)
            passiva.setCheckState(Qt.Checked if e.get("passiva") else Qt.Unchecked)
            if not ativa:
                passiva.setFlags(Qt.NoItemFlags)
            self.tabela.setItem(i, 2, passiva)
            if not ativa:
                continue
            cor = e.get("cor") or padrao.get("cor", "#333333")
            forma = QComboBox()
            forma.addItem(icone_marcador(padrao.get("marcador", "o"), cor), tr("ui.padrao"), None)
            for codigo in CATALOGO:
                forma.addItem(icone_marcador(codigo, cor), codigo, codigo)
            forma.setCurrentIndex(max(forma.findData(e.get("marcador")), 0))
            forma.currentIndexChanged.connect(lambda _, c=cat, w=forma: self._definir(c, "marcador", w.currentData()))
            self.tabela.setCellWidget(i, 3, forma)
            botao = QPushButton(cor)
            botao.setStyleSheet(f"background:{cor}; color:{'white' if QColor(cor).lightness() < 128 else 'black'}")
            botao.clicked.connect(lambda _, c=cat, b=botao: self._escolher_cor(c, b))
            botao.setContextMenuPolicy(Qt.CustomContextMenu)
            botao.customContextMenuRequested.connect(lambda _, c=cat: self._cor_padrao(c))
            self.tabela.setCellWidget(i, 4, botao)
            tamanho = QSpinBox()
            tamanho.setRange(0, 1000)
            tamanho.setSpecialValueText(tr("ui.padrao"))
            tamanho.setValue(int(e.get("tamanho") or 0))
            tamanho.valueChanged.connect(lambda v, c=cat: self._definir(c, "tamanho", v or None))
            self.tabela.setCellWidget(i, 5, tamanho)
            modo = _combo([(m, tr(f"ui.modo.{m}")) for m in ("auto", "mostrar", "esconder")], e.get("modo_rotulo", "auto"))
            modo.currentIndexChanged.connect(lambda _, c=cat, w=modo: self._definir(c, "modo_rotulo", w.currentData()))
            self.tabela.setCellWidget(i, 6, modo)
        self.tabela.resizeColumnsToContents()
        self.filtrar()
        self._bloq = False

    def _definir(self, cat, campo, valor):
        self.cfg["categorias"].setdefault(cat, {})[campo] = valor
        self._emitir()

    def _escolher_cor(self, cat, botao):
        cor = QColorDialog.getColor(QColor(botao.text()), self)
        if cor.isValid():
            self._definir(cat, "cor", cor.name())
            botao.setText(cor.name())
            botao.setStyleSheet(f"background:{cor.name()}; color:{'white' if cor.lightness() < 128 else 'black'}")

    def _cor_padrao(self, cat):
        menu = QMenu(self)
        acao = menu.addAction(tr("ui.restaurar_padrao"))
        if menu.exec(self.cursor().pos()) is acao:
            self._definir(cat, "cor", None)
            self.carregar()

    def _item_editado(self, item):
        if self._bloq:
            return
        cat = self.tabela.item(item.row(), 0).text()
        if item.column() == 1:
            self._definir(cat, "rotulo", item.text().strip() or None)
        elif item.column() == 2:
            self._definir(cat, "passiva", item.checkState() == Qt.Checked)

    def linha(self, categoria: str) -> int:
        for i in range(self.tabela.rowCount()):
            if self.tabela.item(i, 0).text() == categoria:
                return i
        return -1


# ------------------------------------------------------------------------------------------------- análise
class PainelAnalise(Painel):
    def __init__(self, janela):
        super().__init__(janela)
        form = _formulario(self)
        self.correcao = _combo([(c, tr(f"ui.correcao.{c}")) for c in ("none", "benzecri", "greenacre")])
        self.n_eixos = QSpinBox()
        self.n_eixos.setRange(1, 50)
        self.eixo_x, self.eixo_y = QSpinBox(), QSpinBox()
        for s in (self.eixo_x, self.eixo_y):
            s.setRange(1, 50)
        plano = QWidget()
        hl = QHBoxLayout(plano)
        hl.setContentsMargins(0, 0, 0, 0)
        self.inv_x, self.inv_y = QCheckBox(tr("ui.analise.inverter")), QCheckBox(tr("ui.analise.inverter"))
        hl.addWidget(self.eixo_x)
        hl.addWidget(self.inv_x)
        hl.addWidget(QLabel("×"))
        hl.addWidget(self.eixo_y)
        hl.addWidget(self.inv_y)
        self.ori_cat = [_combo([]), _combo([])]
        self.ori_sinal = [_combo([(1, "+"), (-1, "−")]), _combo([(1, "+"), (-1, "−")])]
        oris = []
        for k in range(2):
            w = QWidget()
            hl2 = QHBoxLayout(w)
            hl2.setContentsMargins(0, 0, 0, 0)
            hl2.addWidget(self.ori_cat[k], 1)
            hl2.addWidget(self.ori_sinal[k])
            oris.append(w)
        self.criterio = _combo([(c, tr(f"ui.criterio.{c}")) for c in CRITERIOS])
        self.valor_criterio = QDoubleSpinBox()
        self.valor_criterio.setRange(0, 1000)
        self.valor_criterio.setDecimals(2)
        self.valor_criterio.setSpecialValueText(tr("ui.padrao"))
        self.abaixo = _combo([(c, tr(f"ui.abaixo.{c}")) for c in ("esmaecer", "ocultar")])
        self.preset = _combo([(p, tr(f"ui.preset.{p}")) for p in PRESETS])
        self.fonte = _combo([(f, f) for f in FONTES])
        self.tamanho_fonte = QSpinBox()
        self.tamanho_fonte.setRange(6, 30)
        self.idioma = _combo([(None, tr("ui.idioma.interface")), ("pt_BR", "Português"), ("en", "English")])
        self.ajustar = QCheckBox()
        form.addRow(tr("ui.analise.correcao"), com_ajuda(self.correcao, "correcao"))
        form.addRow(tr("ui.analise.n_eixos"), com_ajuda(self.n_eixos, "n_eixos"))
        form.addRow(tr("ui.analise.plano"), com_ajuda(plano, "plano"))
        form.addRow(tr("ui.analise.orientacao_x"), com_ajuda(oris[0], "orientacao"))
        form.addRow(tr("ui.analise.orientacao_y"), com_ajuda(oris[1], "orientacao"))
        form.addRow(tr("ui.analise.criterio"), com_ajuda(self.criterio, "criterio_rotulos"))
        form.addRow(tr("ui.analise.valor_criterio"), self.valor_criterio)
        form.addRow(tr("ui.analise.abaixo"), com_ajuda(self.abaixo, "abaixo_criterio"))
        form.addRow(tr("ui.analise.preset"), com_ajuda(self.preset, "preset"))
        form.addRow(tr("ui.analise.fonte"), com_ajuda(self.fonte, "fonte"))
        form.addRow(tr("ui.analise.tamanho_fonte"), self.tamanho_fonte)
        form.addRow(tr("ui.analise.idioma"), com_ajuda(self.idioma, "idioma_figuras"))
        form.addRow(tr("ui.analise.ajustar"), com_ajuda(self.ajustar, "ajustar_rotulos"))
        for c in (self.correcao, self.criterio, self.abaixo, self.preset, self.fonte, self.idioma, *self.ori_cat,
                  *self.ori_sinal):
            c.currentIndexChanged.connect(self._ler)
        for s in (self.n_eixos, self.eixo_x, self.eixo_y, self.tamanho_fonte):
            s.valueChanged.connect(self._ler)
        self.valor_criterio.valueChanged.connect(self._ler)
        for ch in (self.inv_x, self.inv_y, self.ajustar):
            ch.toggled.connect(self._ler)

    def carregar(self):
        self._bloq = True
        a, f = self.cfg["analise"], self.cfg["figuras"]
        self.correcao.setCurrentIndex(max(self.correcao.findData(a["correcao"]), 0))
        self.n_eixos.setValue(int(a["n_eixos"]))
        self.eixo_x.setValue(int(a["plano"][0]) + 1)
        self.eixo_y.setValue(int(a["plano"][1]) + 1)
        self.inv_x.setChecked(a["plano"][0] in a.get("inverter", []))
        self.inv_y.setChecked(a["plano"][1] in a.get("inverter", []))
        cats = [c for c, _, ativa in self.janela.painel_categorias.categorias() if ativa]
        for k, eixo in enumerate(a["plano"]):
            combo = self.ori_cat[k]
            combo.clear()
            combo.addItem("—", None)
            for c in cats:
                combo.addItem(c, c)
            ori = (a.get("orientacao") or {}).get(str(eixo))
            combo.setCurrentIndex(max(combo.findData(ori[0]) if ori else 0, 0))
            self.ori_sinal[k].setCurrentIndex(max(self.ori_sinal[k].findData(int(ori[1])) if ori else 0, 0))
        self.criterio.setCurrentIndex(max(self.criterio.findData(a["criterio_rotulos"]), 0))
        self.valor_criterio.setValue(float(a.get("valor_criterio") or 0))
        self.abaixo.setCurrentIndex(max(self.abaixo.findData(a.get("abaixo_criterio", "esmaecer")), 0))
        self.preset.setCurrentIndex(max(self.preset.findData(f.get("preset", "dissertacao")), 0))
        self.fonte.setCurrentIndex(max(self.fonte.findData(f.get("fonte", "DejaVu Serif")), 0))
        self.tamanho_fonte.setValue(int(f.get("tamanho_fonte", 12)))
        self.idioma.setCurrentIndex(max(self.idioma.findData(f.get("idioma")), 0))
        self.ajustar.setChecked(bool(f.get("ajustar_rotulos", True)))
        self._bloq = False

    def _ler(self, *_):
        if self._bloq:
            return
        a, f = self.cfg["analise"], self.cfg["figuras"]
        a["correcao"] = self.correcao.currentData()
        a["n_eixos"] = self.n_eixos.value()
        a["plano"] = [self.eixo_x.value() - 1, self.eixo_y.value() - 1]
        a["inverter"] = [e for e, ch in zip(a["plano"], (self.inv_x, self.inv_y)) if ch.isChecked()]
        a["orientacao"] = {str(e): [self.ori_cat[k].currentData(), self.ori_sinal[k].currentData()]
                           for k, e in enumerate(a["plano"]) if self.ori_cat[k].currentData()}
        a["criterio_rotulos"] = self.criterio.currentData()
        a["valor_criterio"] = self.valor_criterio.value() or None
        a["abaixo_criterio"] = self.abaixo.currentData()
        f["preset"] = self.preset.currentData()
        f["fonte"] = self.fonte.currentData()
        f["tamanho_fonte"] = self.tamanho_fonte.value()
        f["idioma"] = self.idioma.currentData()
        f["ajustar_rotulos"] = self.ajustar.isChecked()
        self._emitir()

    def resultado(self, analise):
        self.eixo_x.setMaximum(analise.modelo.n_dims_)
        self.eixo_y.setMaximum(analise.modelo.n_dims_)


# -------------------------------------------------------------------------------------------- classificação
MODOS_ROTULOS = ("auto", "todos", "nenhum", "foco", "tipicos", "fronteira", "contribuicao", "escolhidos")
MODOS_COM_N = ("tipicos", "fronteira", "contribuicao")


class PainelClassificacao(Painel):
    def __init__(self, janela):
        super().__init__(janela)
        lay = QVBoxLayout(self)
        form = _formulario()
        self.ativa = QCheckBox()
        self.metodo = _combo([(m, tr(f"ui.metodo_cah.{m}")) for m in ("auto", "ward", "mista")])
        self.n_eixos = QSpinBox()
        self.n_eixos.setRange(0, 50)
        self.n_eixos.setSpecialValueText(tr("ui.classif.auto_eixos"))
        self.consolidar = QCheckBox()
        self.k = QSpinBox()
        self.k.setRange(0, 30)
        self.k.setSpecialValueText(tr("ui.classif.auto_k"))
        self.sugerido = QLabel()
        self.sugerido.setWordWrap(True)
        self.contornos = QCheckBox()
        form.addRow(tr("ui.classif.ativa"), com_ajuda(self.ativa, "cah"))
        form.addRow(tr("ui.classif.metodo"), com_ajuda(self.metodo, "metodo_cah"))
        form.addRow(tr("ui.classif.n_eixos"), com_ajuda(self.n_eixos, "n_eixos_cah"))
        form.addRow(tr("ui.classif.consolidar"), com_ajuda(self.consolidar, "consolidar"))
        form.addRow(tr("ui.classif.k"), com_ajuda(self.k, "k"))
        form.addRow("", self.sugerido)
        lay.addLayout(form)

        # rótulos dos indivíduos e demais opções das figuras de indivíduos
        self.grupo_individuos = QGroupBox(tr("ui.classif.grupo_individuos"))
        fi = _formulario(self.grupo_individuos)
        self.modo_rotulos = _combo([(m, tr(f"ui.rotulos_ind.{m}")) for m in MODOS_ROTULOS])
        self.n_rotulos = QSpinBox()
        self.n_rotulos.setRange(1, 1000)
        self.medida = _combo([(m, tr(f"ui.medida.{m}")) for m in ("contribuicao", "cos2")])
        self.coluna_rotulo = _combo([])
        self.tamanho_rotulo = QSpinBox()
        self.tamanho_rotulo.setRange(5, 30)
        self.outras_classes = QCheckBox(tr("ui.classif.outras_classes"))
        self.folhas = _combo([(60, tr("ui.folhas.60")), (0, tr("ui.folhas.0"))])
        self.bt_escolher = QPushButton(tr("ui.classif.escolher"))
        self.bt_escolher.clicked.connect(self.escolher_individuos)
        self.escolhidos = QLabel()
        caixa = QWidget()
        hl = QHBoxLayout(caixa)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.addWidget(self.bt_escolher)
        hl.addWidget(self.escolhidos, 1)
        fi.addRow(tr("ui.classif.rotulos"), com_ajuda(self.modo_rotulos, "rotulos_individuos"))
        fi.addRow(tr("ui.classif.n_rotulos"), com_ajuda(self.n_rotulos, "n_rotulos"))
        fi.addRow(tr("ui.classif.medida"), com_ajuda(self.medida, "medida_rotulos"))
        fi.addRow("", com_ajuda(caixa, "escolher_individuos"))
        fi.addRow(tr("ui.classif.coluna_rotulo"), com_ajuda(self.coluna_rotulo, "coluna_rotulo"))
        fi.addRow(tr("ui.classif.tamanho_rotulo"), com_ajuda(self.tamanho_rotulo, "tamanho_rotulo"))
        fi.addRow(com_ajuda(self.outras_classes, "outras_classes"))
        fi.addRow(tr("ui.classif.folhas"), com_ajuda(self.folhas, "folhas_dendrograma"))
        fi.addRow(tr("ui.classif.contornos"), com_ajuda(self.contornos, "contornos"))
        lay.addWidget(self.grupo_individuos)

        lay.addWidget(QLabel(tr("ui.classif.classes")))
        self.tabela = QTableWidget(0, 4)
        self.tabela.setHorizontalHeader(CabecalhoAjuda(lambda s: ["classe", "nomes_classes", "nomes_classes", "n"][s]))
        self.tabela.setHorizontalHeaderLabels([tr("ui.classif.bruta"), tr("ui.classif.numero"), tr("ui.col.nome"),
                                               tr("ui.col.n")])
        self.tabela.itemChanged.connect(self._nome_editado)
        lay.addWidget(self.tabela)
        for ch in (self.ativa, self.consolidar, self.contornos):
            ch.toggled.connect(self._ler)
        for sp in (self.n_eixos, self.k):
            sp.valueChanged.connect(self._ler)
        self.metodo.currentIndexChanged.connect(self._ler)
        for c in (self.modo_rotulos, self.medida, self.coluna_rotulo, self.folhas):
            c.currentIndexChanged.connect(self._ler_individuos)
        for sp in (self.n_rotulos, self.tamanho_rotulo):
            sp.valueChanged.connect(self._ler_individuos)
        self.outras_classes.toggled.connect(self._ler_individuos)

    def carregar(self):
        self._bloq = True
        c = self.cfg["classificacao"]
        self.ativa.setChecked(bool(c.get("ativa", True)))
        self.metodo.setCurrentIndex(max(self.metodo.findData(c.get("metodo", "auto")), 0))
        self.n_eixos.setValue(int(c.get("n_eixos") or 0))
        self.consolidar.setChecked(bool(c.get("consolidar", True)))
        self.k.setValue(int(c.get("k") or 0))
        self.contornos.setChecked(bool(c.get("contornos", True)))
        ind = self.cfg["figuras"]["individuos"]
        self.modo_rotulos.setCurrentIndex(max(self.modo_rotulos.findData(ind.get("rotulos", "auto")), 0))
        self.n_rotulos.setValue(int(ind.get("n") or 5))
        self.medida.setCurrentIndex(max(self.medida.findData(ind.get("medida", "contribuicao")), 0))
        self.coluna_rotulo.clear()
        self.coluna_rotulo.addItem(tr("ui.classif.identificador"), None)
        leitura = self.janela.leitura
        for col in (leitura.variaveis.columns if leitura is not None else []):
            self.coluna_rotulo.addItem(str(col), str(col))
        self.coluna_rotulo.setCurrentIndex(max(self.coluna_rotulo.findData(ind.get("coluna")), 0))
        self.tamanho_rotulo.setValue(int(ind.get("tamanho") or 10))
        self.outras_classes.setChecked(bool(ind.get("outras_classes", True)))
        self.folhas.setCurrentIndex(max(self.folhas.findData(int(ind.get("folhas") or 0) and 60), 0))
        self._estado_individuos()
        self._bloq = False

    def _estado_individuos(self):
        modo = self.modo_rotulos.currentData()
        self.n_rotulos.setEnabled(modo in MODOS_COM_N)
        self.medida.setEnabled(modo == "contribuicao")
        n = len(self.cfg["figuras"]["individuos"].get("forcar") or {})
        self.escolhidos.setText(tr("ui.classif.escolhidos", n=n) if n else "")

    def _ler(self, *_):
        if self._bloq:
            return
        c = self.cfg["classificacao"]
        c["ativa"] = self.ativa.isChecked()
        c["metodo"] = self.metodo.currentData()
        c["n_eixos"] = self.n_eixos.value() or None
        c["consolidar"] = self.consolidar.isChecked()
        c["k"] = self.k.value() or None
        c["contornos"] = self.contornos.isChecked()
        self._emitir()

    def _ler_individuos(self, *_):
        if self._bloq:
            return
        ind = self.cfg["figuras"]["individuos"]
        ind["rotulos"] = self.modo_rotulos.currentData()
        ind["n"] = self.n_rotulos.value()
        ind["medida"] = self.medida.currentData()
        ind["coluna"] = self.coluna_rotulo.currentData()
        ind["tamanho"] = self.tamanho_rotulo.value()
        ind["outras_classes"] = self.outras_classes.isChecked()
        ind["folhas"] = self.folhas.currentData()
        self._estado_individuos()
        self._emitir()

    def escolher_individuos(self):
        analise = self.janela.analise
        if analise is None:
            return
        dialogo = DialogoIndividuos(analise, self.cfg["figuras"]["individuos"].get("forcar") or {}, self)
        if dialogo.exec() == QDialog.Accepted:
            self.definir_forcados(dialogo.forcados())

    def definir_forcados(self, forcar: dict):
        self.cfg["figuras"]["individuos"]["forcar"] = dict(forcar)
        self._estado_individuos()
        self._emitir()

    def resultado(self, analise):
        self._bloq = True
        self.tabela.setRowCount(0)
        if analise.cah is None:
            self.sugerido.setText("")
            self._bloq = False
            return
        self.sugerido.setText(tr("ui.classif.sugerido", k=analise.cah.k_sugerido, n=analise.cah.n_eixos,
                                 pct=f"{analise.cah.pct_inercia_entre:.1f}"))
        brutas = analise.classes_brutas
        for bruta in sorted(brutas.unique()):
            exibida = int(analise.classes[brutas == bruta].iloc[0])
            i = self.tabela.rowCount()
            self.tabela.insertRow(i)
            self.tabela.setItem(i, 0, _item_fixo(str(bruta)))
            numero = QSpinBox()
            numero.setRange(1, 99)
            numero.setValue(exibida)
            numero.valueChanged.connect(lambda v, b=bruta, w=numero: self._renumerar(b, v))
            self.tabela.setCellWidget(i, 1, numero)
            self.tabela.setItem(i, 2, QTableWidgetItem(analise.nome_classe(exibida) if
                                                       analise.nome_classe(exibida) != str(exibida) else ""))
            self.tabela.setItem(i, 3, _item_fixo(str(int((brutas == bruta).sum()))))
        self._bloq = False

    def _renumerar(self, bruta, novo):
        c = self.cfg["classificacao"]
        ren = c.setdefault("renumerar", {})
        antigo = int(ren.get(str(bruta), bruta))
        nomes = c.setdefault("nomes", {})
        if str(antigo) in nomes:
            nomes[str(novo)] = nomes.pop(str(antigo))
        ren[str(bruta)] = int(novo)
        if len(set(ren.values())) == len(ren):
            self._emitir()

    def _nome_editado(self, item):
        if self._bloq or item.column() != 2:
            return
        numero = self.tabela.cellWidget(item.row(), 1).value()
        self.cfg["classificacao"].setdefault("nomes", {})[str(numero)] = item.text().strip() or None
        self._emitir()


class _DelegadoModo(QStyledItemDelegate):
    """Editor (lista) do rótulo forçado de um indivíduo: automático, sempre mostrar ou sempre esconder."""

    def createEditor(self, parent, option, index):
        combo = QComboBox(parent)
        for m in ("auto", "mostrar", "esconder"):
            combo.addItem(tr(f"ui.modo.{m}"), m)
        return combo

    def setEditorData(self, editor, index):
        editor.setCurrentIndex(max(editor.findData(index.data(Qt.UserRole) or "auto"), 0))

    def setModelData(self, editor, model, index):
        modo = editor.currentData()
        model.setData(index, modo, Qt.UserRole)
        model.setData(index, tr(f"ui.modo.{modo}"), Qt.DisplayRole)


class DialogoIndividuos(QDialog):
    """Lista dos indivíduos, com busca, para forçar o rótulo de cada um (mostrar/esconder) em todas as figuras."""

    def __init__(self, analise, forcar: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("ui.escolher.titulo"))
        self.resize(640, 560)
        lay = QVBoxLayout(self)
        instrucao = QLabel(tr("ui.escolher.instrucao"))
        instrucao.setWordWrap(True)
        lay.addWidget(instrucao)
        self.busca = QLineEdit()
        self.busca.setPlaceholderText(tr("ui.escolher.busca"))
        self.busca.textChanged.connect(self.filtrar)
        lay.addWidget(self.busca)
        textos = analise.textos_individuos()
        classes = analise.classes.map(analise.nome_classe) if analise.classes is not None else None
        self.tabela = QTableWidget(0, 4)
        self.tabela.setHorizontalHeaderLabels([tr("ui.escolher.individuo"), tr("ui.escolher.texto"),
                                               tr("ui.escolher.classe"), tr("ui.escolher.rotulo")])
        self.tabela.setItemDelegateForColumn(3, _DelegadoModo(self.tabela))
        self.tabela.setEditTriggers(QAbstractItemView.AllEditTriggers)
        self.tabela.setSelectionBehavior(QAbstractItemView.SelectRows)
        indice = list(analise.modelo.row_index_)
        self.tabela.setRowCount(len(indice))
        for i, ind in enumerate(indice):
            self.tabela.setItem(i, 0, _item_fixo(str(ind)))
            self.tabela.setItem(i, 1, _item_fixo(textos.get(ind, str(ind))))
            self.tabela.setItem(i, 2, _item_fixo(str(classes.get(ind, "")) if classes is not None else ""))
            modo = forcar.get(str(ind), "auto")
            item = QTableWidgetItem(tr(f"ui.modo.{modo}"))
            item.setData(Qt.UserRole, modo)
            self.tabela.setItem(i, 3, item)
        self.tabela.resizeColumnsToContents()
        lay.addWidget(self.tabela, 1)
        botoes_lote = QHBoxLayout()
        for modo in ("mostrar", "esconder", "auto"):
            bt = QPushButton(tr(f"ui.modo.{modo}"))
            bt.clicked.connect(lambda _=False, m=modo: self.definir_selecionados(m))
            botoes_lote.addWidget(bt)
        todos = QPushButton(tr("ui.escolher.todos_auto"))
        todos.clicked.connect(self.todos_automatico)
        botoes_lote.addStretch(1)
        botoes_lote.addWidget(todos)
        lay.addLayout(botoes_lote)
        botoes = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        botoes.accepted.connect(self.accept)
        botoes.rejected.connect(self.reject)
        lay.addWidget(botoes)

    def _definir(self, linha: int, modo: str):
        item = self.tabela.item(linha, 3)
        item.setData(Qt.UserRole, modo)
        item.setText(tr(f"ui.modo.{modo}"))

    def definir_selecionados(self, modo: str):
        for linha in {i.row() for i in self.tabela.selectedIndexes()}:
            self._definir(linha, modo)

    def todos_automatico(self):
        for linha in range(self.tabela.rowCount()):
            self._definir(linha, "auto")

    def filtrar(self, termo: str):
        termo = termo.strip().lower()
        for linha in range(self.tabela.rowCount()):
            texto = (self.tabela.item(linha, 0).text() + " " + self.tabela.item(linha, 1).text()).lower()
            self.tabela.setRowHidden(linha, bool(termo) and termo not in texto)

    def forcados(self) -> dict:
        saida = {}
        for linha in range(self.tabela.rowCount()):
            modo = self.tabela.item(linha, 3).data(Qt.UserRole)
            if modo in ("mostrar", "esconder"):
                saida[self.tabela.item(linha, 0).text()] = modo
        return saida


# --------------------------------------------------------------------------------------------- suplementares
class PainelSuplementares(Painel):
    def __init__(self, janela):
        super().__init__(janela)
        lay = QVBoxLayout(self)
        self.info = QLabel()
        self.info.setWordWrap(True)
        lay.addWidget(com_ajuda(self.info, "suplementares"))
        form = _formulario()
        self.arquivo_pond = QLabel()
        bt = QPushButton(tr("ui.escolher"))
        bt.clicked.connect(self.escolher_ponderados)
        rm = QPushButton(tr("ui.remover"))
        rm.clicked.connect(lambda: self._definir_ponderados(None))
        w = QWidget()
        hl = QHBoxLayout(w)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.addWidget(self.arquivo_pond, 1)
        hl.addWidget(bt)
        hl.addWidget(rm)
        form.addRow(tr("ui.sup.ponderados"), com_ajuda(w, "ponderados"))
        self.prefixo = QLineEdit()
        self.legenda = QLineEdit()
        self.n_perm = QSpinBox()
        self.n_perm.setRange(0, 1_000_000)
        self.n_perm.setSingleStep(1000)
        self.seed = QSpinBox()
        self.seed.setRange(0, 2_147_483_647)
        form.addRow(tr("ui.sup.prefixo"), self.prefixo)
        form.addRow(tr("ui.sup.legenda"), self.legenda)
        form.addRow(tr("ui.sup.n_perm"), com_ajuda(self.n_perm, "n_perm"))
        form.addRow(tr("ui.sup.seed"), com_ajuda(self.seed, "seed"))
        self.arquivo_ind = QLabel()
        bt2 = QPushButton(tr("ui.escolher"))
        bt2.clicked.connect(self.escolher_individuos)
        rm2 = QPushButton(tr("ui.remover"))
        rm2.clicked.connect(lambda: self._definir_secao("individuos", None))
        w2 = QWidget()
        hl2 = QHBoxLayout(w2)
        hl2.setContentsMargins(0, 0, 0, 0)
        hl2.addWidget(self.arquivo_ind, 1)
        hl2.addWidget(bt2)
        hl2.addWidget(rm2)
        form.addRow(tr("ui.sup.individuos"), com_ajuda(w2, "individuos_sup"))
        lay.addLayout(form)
        lay.addWidget(QLabel(tr("ui.sup.rotulos")))
        self.rotulos = QTableWidget(0, 2)
        self.rotulos.setHorizontalHeaderLabels([tr("ui.importar.coluna"), tr("ui.col.rotulo")])
        self.rotulos.itemChanged.connect(self._rotulo_editado)
        lay.addWidget(self.rotulos)
        for e in (self.prefixo, self.legenda):
            e.editingFinished.connect(self._ler)
        for s in (self.n_perm, self.seed):
            s.valueChanged.connect(self._ler)

    def carregar(self):
        self._bloq = True
        s = self.cfg["suplementares"]
        sup = [v for v in (self.janela.leitura.variaveis.columns if self.janela.leitura is not None else [])
               if self.projeto.papel(v) == "suplementar"]
        self.info.setText(tr("ui.sup.variaveis", lista=", ".join(map(str, sup)) or "—"))
        pond = s.get("ponderados") or {}
        self.arquivo_pond.setText(str(pond.get("caminho") or "—"))
        self.prefixo.setText(pond.get("prefixo_rotulo") or "")
        self.legenda.setText(pond.get("legenda") or "")
        self.n_perm.setValue(int(s.get("n_perm", 10_000)))
        self.seed.setValue(int(s.get("seed", 42)))
        ind = s.get("individuos") or {}
        self.arquivo_ind.setText(str(ind.get("caminho") or "—"))
        self.rotulos.setRowCount(0)
        if pond.get("caminho"):
            from ..analise import ler_pesos

            try:
                colunas = list(ler_pesos(self.projeto.caminho_dados(pond)).columns)
            except Exception:  # noqa: BLE001 - arquivo ausente: a janela mostra o aviso
                colunas = []
            for col in colunas:
                i = self.rotulos.rowCount()
                self.rotulos.insertRow(i)
                self.rotulos.setItem(i, 0, _item_fixo(str(col)))
                self.rotulos.setItem(i, 1, QTableWidgetItem((pond.get("rotulos") or {}).get(str(col), "")))
        self._bloq = False

    def escolher_ponderados(self):
        caminho, _ = QFileDialog.getOpenFileName(self, tr("ui.sup.ponderados"), "", tr("ui.filtro_dados"))
        if caminho:
            self._definir_ponderados(caminho)

    def _definir_ponderados(self, caminho):
        s = self.cfg["suplementares"]
        if caminho is None:
            s["ponderados"] = None
        else:
            atual = s.get("ponderados") or {"rotulos": {}, "prefixo_rotulo": "", "legenda": None}
            s["ponderados"] = atual
            self.projeto.definir_dados(caminho, atual)
        self.carregar()
        self._emitir()

    def escolher_individuos(self):
        caminho, _ = QFileDialog.getOpenFileName(self, tr("ui.sup.individuos"), "", tr("ui.filtro_dados"))
        if caminho:
            self._definir_secao("individuos", caminho)

    def _definir_secao(self, secao, caminho):
        s = self.cfg["suplementares"]
        if caminho is None:
            s[secao] = None
        else:
            s[secao] = {}
            self.projeto.definir_dados(caminho, s[secao])
        self.carregar()
        self._emitir()

    def _ler(self, *_):
        if self._bloq:
            return
        s = self.cfg["suplementares"]
        if s.get("ponderados"):
            s["ponderados"]["prefixo_rotulo"] = self.prefixo.text()
            s["ponderados"]["legenda"] = self.legenda.text().strip() or None
        s["n_perm"] = self.n_perm.value()
        s["seed"] = self.seed.value()
        self._emitir()

    def _rotulo_editado(self, item):
        if self._bloq or item.column() != 1 or not self.cfg["suplementares"].get("ponderados"):
            return
        col = self.rotulos.item(item.row(), 0).text()
        rot = self.cfg["suplementares"]["ponderados"].setdefault("rotulos", {})
        if item.text().strip():
            rot[col] = item.text().strip()
        else:
            rot.pop(col, None)
        self._emitir()


__all__ = ["PainelVariaveis", "PainelCategorias", "PainelAnalise", "PainelClassificacao", "PainelSuplementares",
           "DialogoIndividuos", "MODOS_ROTULOS", "icone_marcador"]
