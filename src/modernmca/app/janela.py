"""Janela principal: painéis à esquerda, figuras (abas) à direita e tabelas embaixo."""
from __future__ import annotations

import copy
from pathlib import Path

from PySide6.QtCore import QLocale, QSettings, Qt, QThreadPool, QTimer
from PySide6.QtGui import QAction, QActionGroup, QKeySequence
from PySide6.QtWidgets import (QApplication, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QLabel,
                               QMainWindow, QMenu, QMessageBox, QProgressBar, QPushButton, QScrollArea, QSplitter,
                               QStackedWidget, QStyle, QTabWidget, QToolBar, QToolButton, QVBoxLayout, QWidget)

from .. import __url__, __version__
from ..analise import Analise
from ..core import entradas
from ..core.avisos import ErroACM
from ..exportar import exportar_tudo
from ..i18n import definir_idioma, idioma_de, tr
from ..projeto import EXTENSAO, Projeto
from . import tema
from .assistente import AssistenteImportacao
from .canvas import CanvasFigura
from .comum import GuiaMedidas, Ponte, Tarefa, tabela_pandas
from .interface import (BarraTabelas, DialogoAvisos, Historico, TelaInicial, com_instrucao, lembrar, limpar_recentes,
                        mostrar_instrucoes, recentes)
from .paineis import PainelAnalise, PainelCategorias, PainelClassificacao, PainelSuplementares, PainelVariaveis
from .painel_testes import PainelTestes

ATRASO_MS = 300
CORRECOES_BARRA = (("none", "ui.barra.bruta"), ("benzecri", "ui.barra.benzecri"), ("greenacre", "ui.barra.greenacre"))
FIGURAS_CONHECIDAS = {"nuvem_categorias", "nuvem_categorias_ativas", "nuvem_individuos", "individuos_suplementares",
                      "dendrograma", "saltos", "autovalores", "associacoes"}


class DialogoPreferencias(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("ui.pref.titulo"))
        form = QFormLayout(self)
        self.idioma = QComboBox()
        self.idioma.addItem(tr("ui.pref.sistema"), "")
        self.idioma.addItem("Português", "pt_BR")
        self.idioma.addItem("English", "en")
        atual = QSettings().value("idioma", "")
        self.idioma.setCurrentIndex(max(self.idioma.findData(atual), 0))
        form.addRow(tr("ui.pref.idioma"), self.idioma)
        self.tema = QComboBox()
        for nome in tema.TEMAS:
            self.tema.addItem(tr(f"ui.tema.{nome}"), nome)
        self.tema.setCurrentIndex(max(self.tema.findData(tema.tema_atual()), 0))
        form.addRow(tr("ui.pref.aparencia"), self.tema)
        nota = QLabel(tr("ui.pref.aparencia_nota"))
        nota.setWordWrap(True)
        tema.texto_secundario(nota, escala=0.9)
        form.addRow(nota)
        botoes = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        botoes.accepted.connect(self.accept)
        botoes.rejected.connect(self.reject)
        form.addRow(botoes)


def instalar_traducoes_qt(app, idioma: str):
    """Traduções do próprio Qt (botões padrão como OK, Cancelar, Fechar e os diálogos de arquivo)."""
    from PySide6.QtCore import QLibraryInfo, QTranslator

    for antigo in getattr(app, "_tradutores_qt", []):
        app.removeTranslator(antigo)
    app._tradutores_qt = []
    if idioma == "en":
        return
    pasta = QLibraryInfo.path(QLibraryInfo.TranslationsPath)
    for nome in ("qtbase",):
        t = QTranslator(app)
        if t.load(f"{nome}_{idioma}", pasta) or t.load(f"{nome}_{idioma.split('_')[0]}", pasta):
            app.installTranslator(t)
            app._tradutores_qt.append(t)


def idioma_inicial() -> str:
    """Idioma salvo nas Preferências ou, se não houver, o do sistema (pt* → português; demais → inglês)."""
    salvo = QSettings().value("idioma", "")
    return idioma_de(salvo) if salvo else idioma_de(QLocale.system().name())


class JanelaPrincipal(QMainWindow):
    def __init__(self, projeto: Projeto | None = None, leitura=None):
        super().__init__()
        self.projeto = projeto or Projeto()
        self.leitura = leitura
        self.analise: Analise | None = None
        self.geracao = 0
        self.modificado = False
        self.confirmar_ao_fechar = True
        self.especs: list[dict] = []
        self._pontes: set = set()
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(1)  # figuras e cálculos em série: o matplotlib não é seguro entre threads
        self.pool_testes = QThreadPool(self)  # testes estatísticos (sem matplotlib): não seguram as figuras
        self.pool_testes.setMaxThreadCount(1)
        self._ativas: set = set()
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(ATRASO_MS)
        self.timer.timeout.connect(self.recalcular)
        self._timer_precalculo = QTimer(self)
        self._timer_precalculo.setSingleShot(True)
        self._timer_precalculo.setInterval(1200)
        self._timer_precalculo.timeout.connect(self._precalcular)
        self.setWindowTitle("ModernMCA")
        self.resize(1440, 900)
        self.setAcceptDrops(True)

        self.painel_variaveis = PainelVariaveis(self)
        self.painel_categorias = PainelCategorias(self)
        self.painel_analise = PainelAnalise(self)
        self.painel_classificacao = PainelClassificacao(self)
        self.painel_suplementares = PainelSuplementares(self)
        self.painel_testes = PainelTestes(self)
        self.abas_paineis = QTabWidget()
        self.faixas = []
        for painel, chave in ((self.painel_variaveis, "variaveis"), (self.painel_categorias, "categorias"),
                              (self.painel_analise, "analise"), (self.painel_classificacao, "classificacao"),
                              (self.painel_suplementares, "suplementares"), (self.painel_testes, "testes")):
            caixa, faixa = com_instrucao(painel, chave)
            self.faixas.append(faixa)
            area = QScrollArea()
            area.setWidgetResizable(True)
            area.setWidget(caixa)
            self.abas_paineis.addTab(area, tr(f"ui.painel.{chave}"))
        self.painel_variaveis.alterado.connect(lambda: self.mudou(recarregar=True))
        for p in (self.painel_categorias, self.painel_analise, self.painel_classificacao, self.painel_suplementares):
            p.alterado.connect(self.mudou)
        self.painel_testes.resultados_mudaram.connect(self._resultados_testes)

        self.abas_figuras = QTabWidget()
        self.abas_figuras.currentChanged.connect(lambda _: self.renderizar_atual())
        self.abas_tabelas = QTabWidget()
        self.barra_tabelas = BarraTabelas(self.abas_tabelas)
        self.barra_tabelas.mensagem.connect(self.situacao_texto)
        tabelas = QWidget()
        lay_tab = QVBoxLayout(tabelas)
        lay_tab.setContentsMargins(0, 0, 0, 0)
        lay_tab.addWidget(self.barra_tabelas)
        lay_tab.addWidget(self.abas_tabelas, 1)
        self.divisao_direita = QSplitter(Qt.Vertical)
        self.divisao_direita.addWidget(self.abas_figuras)
        self.divisao_direita.addWidget(tabelas)
        self.divisao_direita.setSizes([620, 280])
        self.tela_inicial = TelaInicial()
        self.tela_inicial.abrir_dados.connect(lambda: self.abrir_dados())
        self.tela_inicial.abrir_projeto.connect(lambda: self.abrir_projeto())
        self.tela_inicial.abrir_exemplo.connect(lambda: self.abrir_exemplo())
        self.tela_inicial.abrir_recente.connect(self.abrir_recente)
        self.pilha_direita = QStackedWidget()
        self.pilha_direita.addWidget(self.tela_inicial)
        self.pilha_direita.addWidget(self.divisao_direita)
        self.divisao = QSplitter(Qt.Horizontal)
        self.divisao.addWidget(self.abas_paineis)
        self.divisao.addWidget(self.pilha_direita)
        self.divisao.setSizes([520, 920])
        self.setCentralWidget(self.divisao)
        self.historico = Historico()
        self.avisos_atuais: list = []

        self.progresso = QProgressBar()
        self.progresso.setMaximumWidth(260)
        self.progresso.hide()
        self.bt_cancelar = QPushButton(tr("ui.cancelar"))
        self.bt_cancelar.setObjectName("cancelar")
        self.bt_cancelar.clicked.connect(self.cancelar_tarefas)
        self.bt_cancelar.hide()
        self.situacao = QLabel(tr("ui.situacao.inicio"))
        self.bt_avisos = QToolButton()
        self.bt_avisos.setObjectName("avisos")
        self.bt_avisos.setAutoRaise(True)
        self.bt_avisos.clicked.connect(self.ver_avisos)
        self.bt_avisos.hide()
        self.statusBar().addWidget(self.situacao, 1)
        self.statusBar().addPermanentWidget(self.bt_avisos)
        self.statusBar().addPermanentWidget(self.progresso)
        self.statusBar().addPermanentWidget(self.bt_cancelar)
        self._menus()
        self._barra()
        self._restaurar_estado()
        if self.projeto.dados["dados"].get("caminho"):
            self.carregar_projeto_atual()

    # ------------------------------------------------------------------ menus
    def _menus(self):
        arquivo = self.menuBar().addMenu(tr("ui.menu.arquivo"))
        for chave, atalho, funcao in (("ui.acao.abrir_dados", QKeySequence.Open, self.abrir_dados),
                                      ("ui.acao.abrir_projeto", "Ctrl+Shift+O", self.abrir_projeto),
                                      ("ui.acao.salvar", QKeySequence.Save, self.salvar_projeto),
                                      ("ui.acao.salvar_como", QKeySequence.SaveAs, self.salvar_como),
                                      ("ui.acao.exportar", "Ctrl+E", self.exportar),
                                      (None, None, None),
                                      ("ui.acao.preferencias", QKeySequence.Preferences, self.preferencias),
                                      ("ui.acao.sair", QKeySequence.Quit, self.close)):
            if chave is None:
                arquivo.addSeparator()
                continue
            acao = QAction(tr(chave), self)
            acao.setShortcut(atalho)
            acao.triggered.connect(lambda _=False, f=funcao: f())
            arquivo.addAction(acao)
            if chave == "ui.acao.abrir_projeto":
                self.menu_recentes = arquivo.addMenu(tr("ui.menu.recentes"))
                self.menu_recentes.aboutToShow.connect(self._montar_recentes)
        editar = self.menuBar().addMenu(tr("ui.menu.editar"))
        self.acao_desfazer = editar.addAction(tr("ui.acao.desfazer"), self.desfazer)
        self.acao_desfazer.setShortcut(QKeySequence.Undo)
        self.acao_refazer = editar.addAction(tr("ui.acao.refazer"), self.refazer)
        self.acao_refazer.setShortcut(QKeySequence.Redo)
        self._estado_desfazer()
        exibir = self.menuBar().addMenu(tr("ui.menu.exibir"))
        self.acao_instrucoes = exibir.addAction(tr("ui.acao.instrucoes"))
        self.acao_instrucoes.setCheckable(True)
        self.acao_instrucoes.setChecked(bool(QSettings().value("instrucoes/mostrar", True, type=bool)))
        self.acao_instrucoes.toggled.connect(lambda ligar: mostrar_instrucoes(ligar, self.faixas))
        aparencia = exibir.addMenu(tr("ui.menu.aparencia"))
        grupo = QActionGroup(self)
        self.acoes_tema = {}
        for nome in tema.TEMAS:
            acao = aparencia.addAction(tr(f"ui.tema.{nome}"))
            acao.setCheckable(True)
            acao.setChecked(nome == tema.tema_atual())
            acao.triggered.connect(lambda _=False, n=nome: self.aplicar_tema(n))
            grupo.addAction(acao)
            self.acoes_tema[nome] = acao
        exibir.addSeparator()
        for chave, atalho, passo in (("ui.acao.proxima_figura", "Ctrl+PgDown", 1),
                                     ("ui.acao.figura_anterior", "Ctrl+PgUp", -1)):
            acao = exibir.addAction(tr(chave), lambda p=passo: self._trocar_figura(p))
            acao.setShortcut(QKeySequence(atalho))
        for i in range(self.abas_paineis.count()):
            acao = QAction(self.abas_paineis.tabText(i), self)
            acao.setShortcut(QKeySequence(f"Alt+{i + 1}"))
            acao.triggered.connect(lambda _=False, k=i: self.abas_paineis.setCurrentIndex(k))
            self.addAction(acao)
        exibir.addSeparator()
        exibir.addAction(tr("ui.acao.avisos"), self.ver_avisos)
        recalcular = exibir.addAction(tr("ui.acao.recalcular"), self.recalcular)
        recalcular.setShortcut(QKeySequence.Refresh)
        relatorio = self.menuBar().addMenu(tr("ui.menu.relatorio"))
        relatorio.addAction(tr("ui.acao.texto_metodos"), self.texto_metodos)
        relatorio.addAction(tr("ui.acao.exportar_relatorio"), lambda: self.exportar_relatorio())
        figuras = self.menuBar().addMenu(tr("ui.menu.figuras"))
        figuras.addAction(tr("ui.figs.nova"), lambda: self.nova_figura())
        figuras.addAction(tr("ui.figs.gerenciar"), self.gerenciar_figuras)
        ajuda = self.menuBar().addMenu(tr("ui.menu.ajuda"))
        guia = QAction(tr("ui.acao.guia"), self)
        guia.setShortcut(QKeySequence.HelpContents)
        guia.triggered.connect(self.guia)
        ajuda.addAction(guia)
        exemplo = QAction(tr("ui.acao.exemplo"), self)
        exemplo.triggered.connect(lambda: self.abrir_exemplo())
        ajuda.addAction(exemplo)
        sobre = QAction(tr("ui.acao.sobre"), self)
        sobre.triggered.connect(lambda: QMessageBox.about(self, "ModernMCA", tr("ui.sobre", versao=__version__, url=__url__)))
        ajuda.addAction(sobre)

    def _barra(self):
        """Barra principal: abrir, salvar e exportar, mais o seletor da taxa de inércia (bruta, Benzécri ou
        Greenacre), sempre em sincronia com o painel Análise."""
        barra = QToolBar(tr("ui.barra.titulo"), self)
        barra.setObjectName("barra_principal")
        barra.setMovable(False)
        barra.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        estilo = self.style()
        for chave, icone, funcao in (("ui.acao.abrir_dados", QStyle.SP_DialogOpenButton, self.abrir_dados),
                                     ("ui.acao.abrir_projeto", QStyle.SP_DirOpenIcon, self.abrir_projeto),
                                     ("ui.acao.salvar", QStyle.SP_DialogSaveButton, self.salvar_projeto),
                                     ("ui.acao.exportar", QStyle.SP_DriveFDIcon, self.exportar)):
            acao = barra.addAction(estilo.standardIcon(icone), tr(chave).replace("…", ""))
            acao.triggered.connect(lambda _=False, f=funcao: f())
        barra.addSeparator()
        barra.addWidget(QLabel(" " + tr("ui.barra.inercia") + " "))
        self.grupo_inercia = QActionGroup(self)
        self.grupo_inercia.setExclusive(True)
        self.acoes_inercia = {}
        for valor, chave in CORRECOES_BARRA:
            acao = QAction(tr(chave), self)
            acao.setCheckable(True)
            acao.setData(valor)
            acao.setToolTip(tr(f"ui.correcao.{valor}"))
            self.grupo_inercia.addAction(acao)
            barra.addAction(acao)
            self.acoes_inercia[valor] = acao
        self.grupo_inercia.triggered.connect(self._escolher_inercia)
        self.painel_analise.correcao.currentIndexChanged.connect(self._sincronizar_inercia)
        self._sincronizar_inercia()
        self.addToolBar(Qt.TopToolBarArea, barra)
        self.barra = barra

    def _escolher_inercia(self, acao):
        combo, valor = self.painel_analise.correcao, acao.data()
        if self.leitura is None:  # sem dados, só guarda a escolha (o painel ainda não foi carregado)
            self.projeto.dados["analise"]["correcao"] = valor
            combo.blockSignals(True)
            combo.setCurrentIndex(max(combo.findData(valor), 0))
            combo.blockSignals(False)
            return
        combo.setCurrentIndex(max(combo.findData(valor), 0))  # o painel grava no projeto e recalcula

    def _sincronizar_inercia(self, *_):
        valor = self.projeto.dados["analise"].get("correcao") or "greenacre"
        acao = self.acoes_inercia.get(valor)
        if acao is not None and not acao.isChecked():
            acao.setChecked(True)

    # ------------------------------------------------------------------ tarefas
    def rodar(self, funcao, concluir, mensagem: str = "", falhar=None, pool=None):
        """Roda `funcao(progresso)` em segundo plano, com a barra de progresso e o botão Cancelar."""
        self.progresso.setRange(0, 0)
        self.progresso.show()
        self.bt_cancelar.show()
        if mensagem:
            self.situacao.setText(mensagem)
        tarefa = Tarefa(funcao)

        def encerrar():
            self._pontes.discard(ponte)
            self._ativas.discard(tarefa)
            if not self._ativas:
                self.progresso.hide()
                self.bt_cancelar.hide()

        def fim(resultado):
            encerrar()
            if mensagem and self.situacao.text() == mensagem:
                self.situacao.setText(tr("ui.situacao.concluido"))
            concluir(resultado)

        def erro(texto):
            encerrar()
            (falhar or self.mostrar_erro)(texto)

        def cancelada():
            encerrar()
            self.situacao.setText(tr("ui.situacao.cancelado"))

        def andamento(_etapa, feito, total):
            if total:
                self.progresso.setRange(0, total)
                self.progresso.setValue(feito)

        ponte = Ponte(fim, erro, andamento, cancelada)
        ponte.tarefa = tarefa  # mantém os sinais vivos até a tarefa terminar
        self._pontes.add(ponte)
        self._ativas.add(tarefa)
        tarefa.sinais.concluida.connect(ponte.concluida)
        tarefa.sinais.falhou.connect(ponte.falhou)
        tarefa.sinais.progresso.connect(ponte.progresso)
        tarefa.sinais.cancelada.connect(ponte.cancelada)
        (pool or self.pool).start(tarefa)
        return tarefa

    def cancelar_tarefas(self):
        """Pede às tarefas em andamento (e às da fila) que parem no próximo passo."""
        for tarefa in list(self._ativas):
            tarefa.cancelar = True

    def mostrar_erro(self, texto: str):
        self.situacao.setText(f"<span style='color:{tema.cor('erro').name()}'>{texto.splitlines()[0]}</span>")
        self.situacao.setToolTip(texto)

    def situacao_texto(self, texto: str):
        self.situacao.setText(texto)

    def mostrar_avisos(self, avisos):
        avisos = list(avisos)
        self.avisos_atuais = avisos
        self.bt_avisos.setVisible(bool(avisos))
        self.bt_avisos.setText(tr("ui.avisos.botao", n=len(avisos)))
        if avisos:
            self.situacao.setText(tr("ui.situacao.avisos", n=len(avisos), primeiro=str(avisos[0])))
            self.situacao.setToolTip("\n".join(str(a) for a in avisos))

    def ver_avisos(self):
        self._dialogo_avisos = DialogoAvisos(self.avisos_atuais, self)
        self._dialogo_avisos.show()

    def esperar(self, ms: int = 60_000) -> bool:
        """Espera as tarefas em andamento (usado nos testes e antes de fechar)."""
        ok = self.pool_testes.waitForDone(ms) and self.pool.waitForDone(ms)
        QApplication.processEvents()
        return ok

    # ------------------------------------------------------------------ dados e projeto
    def abrir_dados(self, caminho=None, configuracao: dict | None = None):
        if caminho is None:
            caminho, _ = QFileDialog.getOpenFileName(self, tr("ui.acao.abrir_dados"), "", tr("ui.filtro_dados"))
            if not caminho:
                return
        if configuracao is None:
            assistente = AssistenteImportacao(caminho, self)
            if assistente.exec() != QDialog.Accepted:
                return
            configuracao, leitura = assistente.configuracao(), assistente.leitura
        else:
            leitura = None
        projeto = Projeto()
        projeto.definir_dados(caminho)
        projeto.dados["dados"].update(configuracao)
        self.projeto = projeto
        self.leitura = leitura
        lembrar(caminho)
        self.carregar_projeto_atual(sugerir_papeis=True)

    def abrir_projeto(self, caminho=None):
        if caminho is None:
            caminho, _ = QFileDialog.getOpenFileName(self, tr("ui.acao.abrir_projeto"), "",
                                                     tr("ui.filtro_projeto"))
            if not caminho:
                return
        try:
            self.projeto = Projeto.carregar(caminho)
        except (ErroACM, OSError, ValueError) as e:
            QMessageBox.warning(self, "ModernMCA", str(e))
            return
        self.leitura = None
        lembrar(caminho)
        self.carregar_projeto_atual()
        self.mostrar_avisos(self.projeto.avisos)

    def carregar_projeto_atual(self, sugerir_papeis: bool = False):
        d = self.projeto.dados["dados"]
        if self.leitura is None:
            try:
                self.leitura = entradas.carregar(self.projeto.caminho_dados(), formato=d["formato"],
                                                 coluna_id=d["coluna_id"], separador=d["separador"],
                                                 posicao=d["posicao"], planilha=d["planilha"],
                                                 agrupamento=d["agrupamento"])
            except (ErroACM, OSError) as e:
                self.mostrar_erro(str(e))
                return
        if sugerir_papeis:
            for var in self.leitura.variaveis.columns:
                papel = entradas.papel_sugerido(self.leitura.variaveis[var])
                if papel != "ativa":
                    self.projeto.dados["variaveis"].setdefault(var, {}).setdefault("papel", papel)
        self.setWindowTitle(f"ModernMCA — {Path(self.projeto.caminho or self.projeto.caminho_dados()).name}")
        self.carregar_paineis()
        self.pilha_direita.setCurrentWidget(self.divisao_direita)
        self.historico.reiniciar(self.projeto.dados)
        self._estado_desfazer()
        self.modificado = False
        self.recalcular()

    def variaveis(self):
        """A tabela de variáveis com a recodificação do projeto (a mesma que a análise usa)."""
        if self.leitura is None:
            return None
        import json

        V = self.leitura.variaveis
        mapa = self.projeto.dados.get("recodificacao") or {}
        chave = (id(V), json.dumps(mapa, sort_keys=True, ensure_ascii=False))
        if getattr(self, "_recodificadas", None) is None or self._recodificadas[0] != chave:
            self._recodificadas = (chave, entradas.recodificar(V, mapa))
        return self._recodificadas[1]

    def recodificar_variavel(self, variavel: str, trocas: dict | None = None) -> bool:
        """Abre a recodificação de uma variável (ou aplica `trocas` direto) e recalcula."""
        if self.leitura is None or variavel not in self.leitura.variaveis.columns:
            return False
        if trocas is None:
            from .recodificar import DialogoRecodificar

            dialogo = DialogoRecodificar(variavel, self.leitura.variaveis[variavel],
                                         self.projeto.recodificacao(variavel), self)
            if dialogo.exec() != QDialog.Accepted:
                return False
            trocas = dialogo.trocas()
        self.projeto.definir_recodificacao(variavel, trocas)
        entrada = self.projeto.dados["variaveis"].setdefault(variavel, {})
        if any(not str(v).strip() for v in trocas.values()) and entrada.get("faltantes", "raise") == "raise":
            entrada["faltantes"] = "passive"  # pediu faltante: sem isto a análise pararia com erro
            self.situacao.setText(tr("ui.recod.faltante_passiva", var=variavel))
        self.painel_variaveis.carregar()
        self.mudou(recarregar=True)
        return True

    def juntar_categorias(self, categorias: list[str], novo: str | None = None) -> bool:
        """Junta categorias (já com o nome atual, `variavel_valor`) de uma mesma variável numa categoria `novo`."""
        cats = self.painel_categorias.categorias()
        var_de = {c: v for c, v, _ in cats}
        variaveis = {var_de.get(c) for c in categorias}
        if len(categorias) < 2 or len(variaveis) != 1 or None in variaveis:
            self.situacao.setText(tr("ui.cat.mesma_variavel"))
            return False
        var = variaveis.pop()
        atuais = [c[len(var) + 1:] for c in categorias]
        if novo is None:
            from PySide6.QtWidgets import QInputDialog

            novo, ok = QInputDialog.getText(self, tr("ui.cat.juntar"), tr("ui.recod.juntar_pergunta"),
                                            text=" / ".join(atuais))
            if not ok or not novo.strip():
                return False
        originais = self.leitura.variaveis[var].dropna().astype(str).unique()
        self.projeto.juntar_categorias(var, originais, atuais, novo.strip())
        self.painel_variaveis.carregar()
        self.mudou(recarregar=True)
        return True

    def categorias_raras(self):
        from .recodificar import DialogoRaras

        self._dialogo_raras = DialogoRaras(self)
        self._dialogo_raras.show()

    def carregar_paineis(self):
        for p in (self.painel_variaveis, self.painel_categorias, self.painel_analise, self.painel_classificacao,
                  self.painel_suplementares):
            p.carregar()

    def mudou(self, recarregar: bool = False):
        self.modificado = True
        if recarregar:
            self.painel_categorias.carregar()
            self.painel_analise.carregar()
            self.painel_suplementares.carregar()
        self._registrar_historico()
        self.timer.start()

    # ------------------------------------------------------------------ desfazer, recentes, estado da janela
    def _registrar_historico(self):
        self.historico.registrar(self.projeto.dados)
        self._estado_desfazer()

    def _estado_desfazer(self):
        if hasattr(self, "acao_desfazer"):
            self.acao_desfazer.setEnabled(self.historico.pode_desfazer)
            self.acao_refazer.setEnabled(self.historico.pode_refazer)

    def _aplicar_estado(self, estado, mensagem: str):
        if estado is None:
            return
        self.projeto.dados = estado
        self.carregar_paineis()
        self._sincronizar_inercia()
        self.modificado = True
        self._estado_desfazer()
        self.situacao.setText(tr(mensagem))
        self.recalcular()

    def desfazer(self):
        self._aplicar_estado(self.historico.desfazer(self.projeto.dados), "ui.situacao.desfeito")

    def refazer(self):
        self._aplicar_estado(self.historico.refazer(self.projeto.dados), "ui.situacao.refeito")

    def _montar_recentes(self):
        self.menu_recentes.clear()
        for caminho in recentes():
            self.menu_recentes.addAction(Path(caminho).name, lambda c=caminho: self.abrir_recente(c)).setToolTip(caminho)
        if not self.menu_recentes.isEmpty():
            self.menu_recentes.addSeparator()
        self.menu_recentes.addAction(tr("ui.menu.limpar_recentes"), self._limpar_recentes)

    def _limpar_recentes(self):
        limpar_recentes()
        self.tela_inicial.atualizar()

    def abrir_recente(self, caminho: str):
        if caminho.endswith(".json"):
            self.abrir_projeto(caminho)
        else:
            self.abrir_dados(caminho)

    def _trocar_figura(self, passo: int):
        n = self.abas_figuras.count()
        if n:
            self.abas_figuras.setCurrentIndex((self.abas_figuras.currentIndex() + passo) % n)

    def _restaurar_estado(self):
        cfg = QSettings()
        geometria = cfg.value("janela/geometria")
        if geometria is not None:
            self.restoreGeometry(geometria)
        for chave, divisao in (("janela/divisao", self.divisao), ("janela/divisao_direita", self.divisao_direita)):
            estado = cfg.value(chave)
            if estado is not None:
                divisao.restoreState(estado)
        self.abas_paineis.setCurrentIndex(int(cfg.value("janela/painel", 0) or 0))

    def _guardar_estado(self):
        cfg = QSettings()
        cfg.setValue("janela/geometria", self.saveGeometry())
        cfg.setValue("janela/divisao", self.divisao.saveState())
        cfg.setValue("janela/divisao_direita", self.divisao_direita.saveState())
        cfg.setValue("janela/painel", self.abas_paineis.currentIndex())

    def salvar_projeto(self) -> bool:
        if self.projeto.caminho is None:
            return self.salvar_como()
        self.projeto.salvar()
        self.modificado = False
        self.situacao.setText(tr("ui.situacao.salvo", arquivo=str(self.projeto.caminho)))
        return True

    def salvar_como(self, caminho=None) -> bool:
        if caminho is None:
            caminho, _ = QFileDialog.getSaveFileName(self, tr("ui.acao.salvar_como"), "", tr("ui.filtro_projeto"))
            if not caminho:
                return False
        caminho = str(caminho)
        if not caminho.endswith(EXTENSAO):
            caminho = caminho.removesuffix(".json") + EXTENSAO
        self.projeto.salvar(caminho)
        lembrar(caminho)
        return self.salvar_projeto()

    # ------------------------------------------------------------------ cálculo
    def recalcular(self):
        if self.leitura is None:
            return
        self.timer.stop()
        self.geracao += 1
        g = self.geracao
        dados, caminho, leitura = copy.deepcopy(self.projeto.dados), self.projeto.caminho, self.leitura
        anterior = self.analise

        def tarefa(progresso):
            a = Analise(Projeto(dados, caminho))
            a.leitura = leitura
            a.executar(testes_estatisticos=False, progresso=progresso, anterior=anterior)
            a.herdar_tabelas(anterior)
            return a, a.tabelas_base()

        def concluir(resultado):
            if g != self.geracao:
                return
            a, self._tabelas_base = resultado
            self.analise = a
            for p in (self.painel_analise, self.painel_classificacao):
                p.resultado(a)
            self.painel_testes.atualizar()
            self.atualizar_figuras()
            self.atualizar_tabelas()
            if a.avisos:
                self.mostrar_avisos(a.avisos)
            else:
                self.mostrar_avisos([])
                self.situacao.setText(tr("ui.situacao.pronto", n=len(a.modelo.row_index_), q=a.modelo.n_variables_,
                                         k=len(a.modelo.categories_)))
                self.situacao.setToolTip("")

        def falhar(texto):
            if g != self.geracao:
                return
            self.analise = None
            self.painel_testes.atualizar()
            self.mostrar_erro(texto)
            for i in range(self.abas_figuras.count()):
                self.abas_figuras.widget(i).mensagem(texto.splitlines()[0])

        self.rodar(tarefa, concluir, tr("ui.situacao.calculando"), falhar)

    def atualizar_tabelas(self):
        """Mostra as tabelas já calculadas (em 2º plano) mais as dos testes. As abas que continuam são atualizadas no
        lugar, sem perder a posição da rolagem nem a largura das colunas."""
        if self.analise is None:
            return
        tabs = {**(getattr(self, "_tabelas_base", None) or {}), **self.analise.tabelas_testes()}
        vistas = {self.abas_tabelas.widget(i).objectName(): self.abas_tabelas.widget(i)
                  for i in range(self.abas_tabelas.count())}
        nomes = [f"tabela_{n}" for n in tabs]
        if nomes == list(vistas):
            for nome, df in tabs.items():
                vista = vistas[f"tabela_{nome}"]
                rolagem = vista.verticalScrollBar().value()
                vista.model().definir(df)
                vista.verticalScrollBar().setValue(rolagem)
            return
        atual = self.abas_tabelas.currentWidget().objectName() if self.abas_tabelas.count() else None
        self.abas_tabelas.blockSignals(True)
        self.abas_tabelas.clear()
        for nome, df in tabs.items():
            vista = vistas.get(f"tabela_{nome}")
            if vista is None:
                vista = tabela_pandas(df)
                vista.setObjectName(f"tabela_{nome}")
            else:
                vista.model().definir(df)
            self.abas_tabelas.addTab(vista, tr(f"ui.tabela.{nome}"))
            if vista.objectName() == atual:
                self.abas_tabelas.setCurrentWidget(vista)
        self.abas_tabelas.blockSignals(False)

    def _resultados_testes(self):
        """Novos resultados do painel Testes: tabelas e, se surgiu o mapa de associações, a aba da figura."""
        self.atualizar_tabelas()
        if self.analise is not None and ([e["id"] for e in self.analise.especificacoes_figuras()]
                                         != [e["id"] for e in self.especs]):
            self.atualizar_figuras()

    def titulo_figura(self, espec: dict) -> str:
        if espec.get("nome"):
            return espec["nome"]
        if espec.get("titulo"):
            return espec["titulo"]
        fid = espec["id"]
        if fid.startswith("destaque_classe_") and self.analise is not None:
            c = int(fid.rsplit("_", 1)[1])
            nome = self.analise.nome_classe(c)
            return tr("ui.figura.destaque", nome=nome if nome != str(c) else tr("fig.classe", n=c))
        return tr(f"ui.figura.{fid}") if fid in FIGURAS_CONHECIDAS else fid

    def atualizar_figuras(self):
        especs = self.analise.especificacoes_figuras()
        if [e["id"] for e in especs] != [e["id"] for e in self.especs]:
            atual = self.abas_figuras.currentIndex()
            self.abas_figuras.blockSignals(True)
            self.abas_figuras.clear()
            for e in especs:
                canvas = CanvasFigura()
                canvas.rotulo_movido.connect(lambda el, dx, dy, fid=e["id"]: self.rotulo_movido(fid, el, dx, dy))
                canvas.restaurar.connect(lambda el, fid=e["id"]: self.restaurar_rotulos(fid, el))
                canvas.menu_pedido.connect(lambda tipo, chave, fid=e["id"]: self.menu_figura(fid, tipo, chave))
                canvas.ponto_clicado.connect(self.selecionar_na_tabela)
                canvas.pedido_salvar.connect(lambda fid=e["id"]: self.salvar_figura(fid))
                canvas.pedido_copiar.connect(lambda fid=e["id"]: self.copiar_figura(fid))
                self.abas_figuras.addTab(canvas, self.titulo_figura(e))
            self.abas_figuras.setCurrentIndex(max(0, min(atual, len(especs) - 1)))
            self.abas_figuras.blockSignals(False)
        else:
            for i, e in enumerate(especs):
                self.abas_figuras.setTabText(i, self.titulo_figura(e))
        self.especs = especs
        for i in range(self.abas_figuras.count()):
            self.abas_figuras.widget(i).desatualizada = True
        self.renderizar_atual()

    def renderizar_atual(self):
        """Desenha a figura da aba atual em 2º plano. Ela aparece logo, com o layout de rótulos guardado (memória ou
        disco); se ainda não houver layout, aparece com os rótulos nas posições de partida e o ajuste completo roda
        em seguida, trocando a figura quando termina."""
        i = self.abas_figuras.currentIndex()
        if self.analise is None or i < 0 or i >= len(self.especs):
            return
        canvas = self.abas_figuras.widget(i)
        if not canvas.desatualizada:
            return
        canvas.desatualizada = False
        canvas.pedido += 1
        a, espec, g, pedido = self.analise, self.especs[i], self.geracao, canvas.pedido

        def desenhar(progressivo):
            from .canvas import enquadrar

            fig = a.figura(espec, progressivo=progressivo)
            enquadrar(fig.fig)  # aqui, e não na thread da interface
            fig.enquadrada = True
            return fig

        def valido():
            return g == self.geracao and a is self.analise and canvas.pedido == pedido

        def concluir(fig):
            if not valido():
                return
            canvas.mostrar(fig)
            if fig.pendente:
                canvas.indicar_ajuste(True)
                self.rodar(lambda _p: desenhar(False), concluir_final, tr("ui.figura.ajustando"), falhar)
            else:
                self._timer_precalculo.start()

        def concluir_final(fig):
            if valido():
                canvas.mostrar(fig)
                self._timer_precalculo.start()

        def falhar(texto):
            canvas.indicar_ajuste(False)
            canvas.mensagem(texto.splitlines()[0])

        self.rodar(lambda _p: desenhar(True), concluir, tr("ui.situacao.desenhando"), falhar)

    def _precalcular(self):
        """Com a interface parada, calcula em 2º plano (prioridade baixa) o layout dos rótulos das outras figuras,
        para que trocar de aba seja imediato. Cada figura confere antes se nada mudou desde então."""
        if self.analise is None or not self.projeto.dados["figuras"].get("ajustar_rotulos", True):
            return
        a, g = self.analise, self.geracao
        for i, e in enumerate(self.especs):
            if (e["tipo"] not in ("categorias", "individuos", "subnuvens")
                    or not self.abas_figuras.widget(i).desatualizada):
                continue

            def tarefa(_p, e=e):
                if g == self.geracao and a is self.analise:
                    a.figura(e)  # só aquece o cache dos layouts (memória e disco)

            self._rodar_fundo(tarefa)

    def _rodar_fundo(self, funcao):
        """Tarefa silenciosa (sem barra de progresso), com prioridade abaixo das pedidas pelo usuário."""
        tarefa = Tarefa(funcao)
        ponte = Ponte(lambda _r: self._pontes.discard(ponte), lambda _t: self._pontes.discard(ponte))
        ponte.tarefa = tarefa
        self._pontes.add(ponte)
        tarefa.sinais.concluida.connect(ponte.concluida)
        tarefa.sinais.falhou.connect(ponte.falhou)
        self.pool.start(tarefa, -1)

    def rotulo_movido(self, figura: str, elemento: str, dx: float, dy: float):
        """O canvas já mostra o rótulo no lugar novo (com a seta manual): só grava o deslocamento no projeto."""
        for p in (self.projeto, self.analise.projeto if self.analise else None):
            if p is not None:
                p.guardar_deslocamento(figura, elemento, dx, dy)
        self.modificado = True
        self._registrar_historico()

    def restaurar_rotulos(self, figura: str, elemento=None):
        for p in (self.projeto, self.analise.projeto if self.analise else None):
            if p is not None:
                p.restaurar_rotulos(figura, elemento)
        self.modificado = True
        self._registrar_historico()
        self._redesenhar(figura)

    def _redesenhar(self, figura: str):
        for i, e in enumerate(self.especs):
            if e["id"] == figura:
                self.abas_figuras.widget(i).desatualizada = True
        self.renderizar_atual()

    def selecionar_na_tabela(self, chave) -> bool:
        """Mostra e seleciona a linha de uma categoria, de um indivíduo ou de um suplementar nas tabelas."""
        texto = str(chave)
        if texto.startswith("sup:"):
            alvos, texto = ("suplementares_categoricas", "suplementares_ponderados"), texto[4:]
        elif texto.startswith("ind:"):
            alvos, texto = ("individuos",), texto[4:]
        else:
            alvos = ("categorias", "individuos")
        for nome in alvos:
            for i in range(self.abas_tabelas.count()):
                vista = self.abas_tabelas.widget(i)
                if vista.objectName() != f"tabela_{nome}":
                    continue
                df = vista.model().df
                posicoes = [k for k, v in enumerate(df.index) if str(v) == texto]
                if not posicoes:
                    continue
                self.barra_tabelas.busca.clear()
                self.abas_tabelas.setCurrentIndex(i)
                modelo = vista.model()
                linha = modelo.mapFromSource(modelo.sourceModel().index(posicoes[0], 0)).row()
                vista.selectRow(linha)
                vista.scrollTo(modelo.index(linha, 0))
                return True
        return False

    # ------------------------------------------------------------------ relatório
    def texto_metodos(self):
        """Janela com o texto de métodos e a leitura assistida (copiar ou salvar em Markdown)."""
        if self.analise is None:
            return None
        from .comum import DialogoTexto
        from .. import relatorio

        self._dialogo_metodos = DialogoTexto(tr("ui.relatorio.titulo"), relatorio.texto_markdown(self.analise),
                                             self, ajuda="relatorio")
        self._dialogo_metodos.copiado.connect(lambda: self.situacao.setText(tr("ui.relatorio.copiado")))
        self._dialogo_metodos.show()
        return self._dialogo_metodos

    def exportar_relatorio(self, caminho=None):
        """Grava o relatório (HTML autônomo, com as figuras embutidas)."""
        if self.analise is None:
            return
        if caminho is None:
            caminho, _ = QFileDialog.getSaveFileName(self, tr("ui.acao.exportar_relatorio"), "relatorio.html",
                                                     tr("ui.filtro_relatorio"))
            if not caminho:
                return
        caminho = Path(caminho)
        if caminho.suffix.lower() != ".html":
            caminho = caminho.with_suffix(".html")
        a = self.analise

        def tarefa(_p):
            from .. import relatorio

            return relatorio.relatorio_html(a, caminho)

        self.rodar(tarefa, lambda arq: self.situacao.setText(tr("ui.situacao.relatorio", arquivo=str(arq))),
                   tr("ui.situacao.exportando"))

    # ------------------------------------------------------------------ salvar e copiar uma figura
    def salvar_figura(self, figura: str, caminho=None):
        """Grava uma figura como o "Exportar tudo" (300 dpi, recorte justo, fundo branco), no formato da extensão."""
        espec = next((e for e in self.especs if e["id"] == figura), None)
        if espec is None or self.analise is None:
            return
        if caminho is None:
            caminho, filtro = QFileDialog.getSaveFileName(self, tr("ui.figura.salvar"), f"{figura}.png",
                                                          tr("ui.filtro_figura"))
            if not caminho:
                return
            if not Path(caminho).suffix:
                caminho += "." + ("svg" if "svg" in filtro.lower() else "pdf" if "pdf" in filtro.lower() else "png")
        caminho = Path(caminho)
        a = self.analise

        def tarefa(_p):
            from ..exportar import salvar_figura

            fmt = caminho.suffix.lstrip(".").lower() or "png"
            return salvar_figura(a.figura(espec).fig, caminho.parent, caminho.stem, (fmt,))[0]

        self.rodar(tarefa, lambda arq: self.situacao.setText(tr("ui.figura.salva", arquivo=str(arq))),
                   tr("ui.situacao.desenhando"))

    def copiar_figura(self, figura: str):
        """Copia a figura (PNG a 300 dpi) para a área de transferência."""
        espec = next((e for e in self.especs if e["id"] == figura), None)
        if espec is None or self.analise is None:
            return
        a = self.analise

        def tarefa(_p):
            import io

            from ..viz.estilo import DPI

            buf = io.BytesIO()
            a.figura(espec).fig.savefig(buf, format="png", dpi=DPI, bbox_inches="tight", facecolor="white")
            return buf.getvalue()

        def concluir(dados):
            from PySide6.QtGui import QImage

            QApplication.clipboard().setImage(QImage.fromData(dados))
            self.situacao.setText(tr("ui.figura.copiada"))

        self.rodar(tarefa, concluir, tr("ui.situacao.desenhando"))

    # ------------------------------------------------------------------ menu da figura
    def montar_menu_figura(self, figura: str, tipo: str, chave=None) -> QMenu:
        """Menu do botão direito numa figura: restaurar rótulos, rótulo de um indivíduo e rótulos desta figura."""
        from .paineis import MODOS_ROTULOS

        menu = QMenu(self)
        espec = next((e for e in self.especs if e["id"] == figura), {})
        individuos = espec.get("tipo") == "individuos"
        if tipo == "rotulo":
            menu.addAction(tr("ui.figura.restaurar_um"), lambda: self.restaurar_rotulos(figura, chave))
            menu.addAction(tr("ui.figura.restaurar_todos"), lambda: self.restaurar_rotulos(figura, None))
        if individuos and tipo in ("rotulo", "ponto") and not str(chave).startswith("sup:"):
            if not menu.isEmpty():
                menu.addSeparator()
            textos = self.analise.textos_individuos() if self.analise is not None else {}
            nome = next((t for i, t in textos.items() if str(i) == str(chave)), str(chave))
            atual = (self.projeto.dados["figuras"]["individuos"].get("forcar") or {}).get(str(chave))
            for modo, rotulo in (("mostrar", "ui.figura.mostrar_ind"), ("esconder", "ui.figura.esconder_ind"),
                                 (None, "ui.figura.auto_ind")):
                acao = menu.addAction(tr(rotulo, nome=nome), lambda m=modo: self.forcar_rotulo(chave, m))
                acao.setCheckable(True)
                acao.setChecked(atual == modo)
        if not menu.isEmpty():
            menu.addSeparator()
        menu.addAction(tr("ui.figs.opcoes_desta"), lambda: self.opcoes_figura(figura))
        menu.addAction(tr("ui.figs.esconder_esta"), lambda: self.esconder_figura(figura))
        menu.addAction(tr("ui.figs.nova"), lambda: self.nova_figura())
        if individuos:
            menu.addSeparator()
            sub = menu.addMenu(tr("ui.figura.rotulos_figura"))
            atual = self.projeto.opcoes_figura(figura).get("rotulos")
            grupo = QActionGroup(sub)
            for modo in (None, *MODOS_ROTULOS):
                texto = tr("ui.figura.padrao_painel") if modo is None else tr(f"ui.rotulos_ind.{modo}")
                acao = sub.addAction(texto, lambda m=modo: self.rotulos_da_figura(figura, m))
                acao.setCheckable(True)
                acao.setChecked(atual == modo)
                grupo.addAction(acao)
                if modo is None:
                    sub.addSeparator()
        return menu

    def nova_figura(self, espec: dict | None = None):
        """Acrescenta uma figura (outro plano, indivíduos por categoria, categorias com trajetórias...)."""
        from .figuras import DialogoFigura, DialogoFiguras

        if self.analise is None:
            return None
        if espec is None:
            dialogo = DialogoFigura(self)
            if dialogo.exec() != QDialog.Accepted:
                return None
            espec = dialogo.resultado()
        gerente = DialogoFiguras(self)
        fid = gerente.acrescentar(espec)
        gerente.aplicar()
        self.mudou()
        return fid

    def gerenciar_figuras(self):
        from .figuras import DialogoFiguras

        if self.analise is None:
            return
        gerente = DialogoFiguras(self)
        if gerente.exec() == QDialog.Accepted:
            gerente.aplicar()
            self.mudou()

    def opcoes_figura(self, figura: str, novo: dict | None = None):
        from .figuras import DialogoFiguras

        gerente = DialogoFiguras(self)
        gerente.editar(figura, novo)
        gerente.aplicar()
        self.mudou()

    def esconder_figura(self, figura: str):
        ocultas = self.projeto.dados["figuras"].setdefault("ocultas", [])
        if figura not in ocultas:
            ocultas.append(figura)
        self.mudou()

    def menu_figura(self, figura: str, tipo: str, chave=None):
        from PySide6.QtGui import QCursor

        menu = self.montar_menu_figura(figura, tipo, chave)
        if not menu.isEmpty():
            menu.exec(QCursor.pos())

    def forcar_rotulo(self, individuo, modo):
        """Mostrar, esconder ou devolver ao modo escolhido o rótulo de um indivíduo (em todas as figuras)."""
        self.projeto.forcar_rotulo_individuo(individuo, modo)
        self.painel_classificacao._estado_individuos()
        self.mudou()

    def rotulos_da_figura(self, figura: str, modo):
        """Modo dos rótulos dos indivíduos só desta figura (None: o padrão do painel Classificação)."""
        self.projeto.definir_opcao_figura(figura, "rotulos", modo)
        self.mudou()

    # ------------------------------------------------------------------ exportar, preferências, ajuda
    def exportar(self, pasta=None):
        if self.analise is None:
            return
        if pasta is None:
            pasta = QFileDialog.getExistingDirectory(self, tr("ui.acao.exportar"))
            if not pasta:
                return
        a = self.analise

        def concluir(arquivos):
            self.situacao.setText(tr("ui.situacao.exportado", n=len(arquivos), pasta=str(pasta)))

        self.rodar(lambda p: exportar_tudo(a, pasta, progresso=p), concluir, tr("ui.situacao.exportando"))

    def preferencias(self):
        dialogo = DialogoPreferencias(self)
        if dialogo.exec() != QDialog.Accepted:
            return
        self.aplicar_preferencias(dialogo.idioma.currentData(), dialogo.tema.currentData())

    def aplicar_preferencias(self, idioma: str, aparencia: str):
        """Aplica o que mudou: o tema vale na hora; só uma troca de idioma reabre a janela."""
        if aparencia != tema.tema_atual():
            self.aplicar_tema(aparencia)
        if (idioma or "") != (QSettings().value("idioma", "") or ""):
            return self.aplicar_idioma(idioma)
        return self

    def aplicar_tema(self, aparencia: str):
        """Tema claro, escuro ou o do sistema, em todas as janelas abertas, sem recalcular nada."""
        tema.aplicar_tema(aparencia)
        abertas = [w for w in QApplication.topLevelWidgets() if isinstance(w, JanelaPrincipal)]
        for janela in [self] + [j for j in abertas if j is not self]:
            for nome, acao in getattr(janela, "acoes_tema", {}).items():
                acao.setChecked(nome == tema.tema_atual())
            if janela.leitura is not None:
                janela.painel_categorias.carregar()  # ícones dos marcadores no novo fundo

    def aplicar_idioma(self, idioma: str):
        QSettings().setValue("idioma", idioma or "")
        definir_idioma(idioma or idioma_de(QLocale.system().name()))
        instalar_traducoes_qt(QApplication.instance(), idioma_de(idioma or QLocale.system().name()))
        nova = JanelaPrincipal(self.projeto, self.leitura)
        nova.modificado = self.modificado
        nova.confirmar_ao_fechar = self.confirmar_ao_fechar
        nova.resize(self.size())
        app = QApplication.instance()
        app._janelas = [j for j in getattr(app, "_janelas", []) if j is not self] + [nova]
        nova.show()
        self.modificado = False
        self.close()
        return nova

    def abrir_exemplo(self, pasta=None):
        """Copia o exemplo fictício (pesquisa de práticas culturais) para uma pasta gravável e o abre."""
        import shutil

        from PySide6.QtCore import QStandardPaths

        from ..exemplo import caminho_exemplo
        from ..i18n import idioma_atual

        origem = caminho_exemplo(idioma_atual())
        if pasta is None:
            pasta = Path(QStandardPaths.writableLocation(QStandardPaths.AppDataLocation)) / "exemplos"
        pasta = Path(pasta)
        pasta.mkdir(parents=True, exist_ok=True)
        for arquivo in (origem, origem.with_name(origem.name.replace(EXTENSAO, ".csv"))):
            destino = pasta / arquivo.name
            if not destino.exists():
                shutil.copy2(arquivo, destino)
        self.abrir_projeto(pasta / origem.name)
        return pasta / origem.name

    def guia(self):
        self._guia = GuiaMedidas(self)
        self._guia.show()

    # ------------------------------------------------------------------ eventos
    def dragEnterEvent(self, evento):
        if evento.mimeData().hasUrls():
            evento.acceptProposedAction()

    def dropEvent(self, evento):
        urls = evento.mimeData().urls()
        if not urls:
            return
        caminho = urls[0].toLocalFile()
        if caminho.endswith(".json"):
            self.abrir_projeto(caminho)
        else:
            self.abrir_dados(caminho)

    def closeEvent(self, evento):
        if self.modificado and self.confirmar_ao_fechar:
            resp = QMessageBox.question(self, "ModernMCA", tr("ui.pergunta.salvar"),
                                        QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel)
            if resp == QMessageBox.Cancel or (resp == QMessageBox.Save and not self.salvar_projeto()):
                evento.ignore()
                return
        self._guardar_estado()
        self.esperar(10_000)
        evento.accept()
