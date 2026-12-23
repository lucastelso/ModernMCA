"""Interface que orienta o usuário: tela inicial, recentes, instruções, desfazer/refazer, avisos, tabelas (ordenar,
buscar, copiar, salvar), categorias em lote, dica e clique nos pontos e estado da janela."""
from __future__ import annotations

import os
import warnings

import pandas as pd
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")
pytest.importorskip("pytestqt")

from PySide6.QtCore import QSettings, Qt  # noqa: E402

from modernmca.i18n import tr  # noqa: E402

CONFIG = {"formato": "auto", "coluna_id": "auto", "separador": "auto", "posicao": "auto", "agrupamento": None}


@pytest.fixture(autouse=True)
def _ambiente(tmp_path, qapp):
    QSettings.setDefaultFormat(QSettings.IniFormat)
    QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, str(tmp_path / "config"))
    qapp.setOrganizationName("ModernMCA-testes-interface")
    QSettings().clear()
    warnings.simplefilter("ignore")
    yield


@pytest.fixture
def vazia(qtbot):
    from modernmca.app.janela import JanelaPrincipal

    j = JanelaPrincipal()
    j.confirmar_ao_fechar = False
    qtbot.addWidget(j)
    yield j
    j.modificado = False
    j.esperar()


@pytest.fixture
def janela(vazia, tmp_path, X_sint):
    X_sint.to_csv(tmp_path / "dados.csv")
    vazia.abrir_dados(tmp_path / "dados.csv", CONFIG)
    vazia.projeto.dados["figuras"]["ajustar_rotulos"] = False
    vazia.historico.junta = 0
    vazia.recalcular()
    vazia.esperar()
    vazia.esperar()
    return vazia


def test_tela_inicial_e_recentes(vazia, tmp_path, X_sint):
    assert vazia.pilha_direita.currentWidget() is vazia.tela_inicial
    X_sint.to_csv(tmp_path / "dados.csv")
    vazia.abrir_dados(tmp_path / "dados.csv", CONFIG)
    vazia.esperar()
    assert vazia.pilha_direita.currentWidget() is vazia.divisao_direita
    from modernmca.app.interface import recentes

    assert recentes()[0] == str((tmp_path / "dados.csv").resolve())
    vazia.tela_inicial.atualizar()
    assert vazia.tela_inicial.lista.item(0).data(Qt.UserRole) == recentes()[0]
    vazia._montar_recentes()
    assert any(a.text() == "dados.csv" for a in vazia.menu_recentes.actions())


def test_instrucoes_dispensaveis(vazia):
    from modernmca.app.interface import mostrar_instrucoes

    faixa = vazia.faixas[0]
    assert faixa.isVisibleTo(vazia.abas_paineis.widget(0).widget())
    faixa.dispensar()
    assert not faixa.isVisibleTo(vazia.abas_paineis.widget(0).widget())
    mostrar_instrucoes(True, vazia.faixas)
    assert faixa.isVisibleTo(vazia.abas_paineis.widget(0).widget())
    mostrar_instrucoes(False, vazia.faixas)
    assert not any(f.isVisibleTo(f.parentWidget()) for f in vazia.faixas)


def test_desfazer_e_refazer(janela):
    janela.projeto.dados["categorias"].setdefault("Renda_alta", {})["cor"] = "#ff0000"
    janela.mudou()
    janela.projeto.dados["classificacao"]["k"] = 2
    janela.mudou()
    assert janela.acao_desfazer.isEnabled()
    janela.desfazer()
    assert janela.projeto.dados["classificacao"]["k"] is None
    assert janela.projeto.categoria("Renda_alta").get("cor") == "#ff0000"
    janela.desfazer()
    assert not janela.projeto.categoria("Renda_alta").get("cor")
    assert not janela.acao_desfazer.isEnabled()
    janela.refazer()
    janela.refazer()
    assert janela.projeto.dados["classificacao"]["k"] == 2
    assert janela.painel_classificacao.k.value() == 2
    janela.esperar()
    janela.esperar()
    assert janela.analise.classes.nunique() == 2


def test_central_de_avisos():
    from modernmca.app.interface import acao_do_aviso, html_avisos
    from modernmca.core.avisos import AvisoACM

    aviso = AvisoACM("aviso.variavel_constante", variaveis=["X"])
    assert acao_do_aviso(aviso) == tr("acao.aviso.variavel_constante")
    texto = html_avisos([aviso])
    assert tr("ui.avisos.o_que_fazer") in texto and "X" in texto
    assert tr("ui.avisos.nenhum") in html_avisos([])


def test_todo_aviso_tem_o_que_fazer():
    from modernmca.i18n import CATALOGOS

    for cat in CATALOGOS.values():
        avisos = {k for k in cat if k.startswith("aviso.")}
        assert {f"acao.{k}" for k in avisos} <= set(cat)


def test_botao_de_avisos(janela):
    from modernmca.core.avisos import AvisoACM

    janela.mostrar_avisos([AvisoACM("aviso.pesos_faltantes", n=3)])
    assert janela.bt_avisos.isVisibleTo(janela) and "1" in janela.bt_avisos.text()
    janela.ver_avisos()
    assert "3" in janela._dialogo_avisos.texto.toPlainText()
    janela.mostrar_avisos([])
    assert not janela.bt_avisos.isVisibleTo(janela)


def _vista(janela, nome):
    return next(janela.abas_tabelas.widget(i) for i in range(janela.abas_tabelas.count())
                if janela.abas_tabelas.widget(i).objectName() == f"tabela_{nome}")


def test_tabelas_ordenam_buscam_copiam_e_salvam(janela, tmp_path):
    vista = _vista(janela, "categorias")
    modelo = vista.model()
    col = list(modelo.df.columns).index("Contr 1")
    vista.sortByColumn(col, Qt.DescendingOrder)
    valores = [modelo.index(r, col).data(Qt.UserRole) for r in range(modelo.rowCount())]
    numeros = [v for v in valores if isinstance(v, float)]
    assert numeros == sorted(numeros, reverse=True)
    janela.abas_tabelas.setCurrentWidget(vista)
    janela.barra_tabelas.busca.setText("renda")
    assert 0 < modelo.rowCount() < len(modelo.df)
    tsv = vista.texto_tsv(so_selecao=False)
    assert tsv.count("\n") == modelo.rowCount() and "Renda" in tsv
    caminho = janela.barra_tabelas.salvar(tmp_path / "cat.csv")
    assert len(pd.read_csv(caminho, index_col=0)) == modelo.rowCount()
    janela.barra_tabelas.salvar(tmp_path / "cat.xlsx")
    assert (tmp_path / "cat.xlsx").exists()
    janela.barra_tabelas.busca.clear()
    assert modelo.rowCount() == len(modelo.df)


def test_destaques_das_tabelas(janela):
    from modernmca.app.comum import ModeloPandas

    df = pd.DataFrame({"Contr 1": [50.0, 30.0, 20.0, None], "v.teste 1": [2.5, -3.0, 0.5, 1.0],
                       "p_permutacao": [0.01, 0.2, 0.04, None]})
    m = ModeloPandas(df)
    assert m.destaque(0, 0) == "acima" and m.destaque(1, 0) is None  # média = 100/3
    assert m.destaque(0, 1) == "positivo" and m.destaque(1, 1) == "negativo" and m.destaque(2, 1) is None
    assert m.destaque(0, 2) == "significativo" and m.destaque(1, 2) is None
    assert m.data(m.index(0, 0), Qt.FontRole).bold()


def test_categorias_frequencias_busca_e_lote(janela):
    pc = janela.painel_categorias
    i = pc.linha("Renda_alta")
    n = int((janela.leitura.variaveis["Renda"] == "alta").sum())
    assert pc.tabela.item(i, 7).text() == str(n)
    pc.busca.setText("regiao")
    visiveis = [r for r in range(pc.tabela.rowCount()) if not pc.tabela.isRowHidden(r)]
    assert visiveis and all("Regiao" in pc.tabela.item(r, 0).text() for r in visiveis)
    pc.busca.clear()
    pc.aplicar_lote(["Renda_alta", "Renda_baixa"], marcador="D", modo_rotulo="mostrar")
    assert janela.projeto.categoria("Renda_alta")["marcador"] == "D"
    assert janela.projeto.categoria("Renda_baixa")["modo_rotulo"] == "mostrar"
    menu = pc.montar_menu_lote(["Renda_alta"])
    next(a for a in menu.actions() if a.text() == tr("ui.cat.lote_padrao")).trigger()
    assert "marcador" not in janela.projeto.categoria("Renda_alta")


def test_dica_e_clique_no_ponto_selecionam_a_tabela(janela):
    from matplotlib.backend_bases import MouseEvent

    canvas = janela.abas_figuras.widget(0)
    fig = canvas.figura
    colecao, ids = fig.pontos[0]
    x, y = fig.ax.transData.transform(colecao.get_offsets()[0])
    evento = MouseEvent("motion_notify_event", canvas.canvas, x, y)
    assert canvas.dica(evento).startswith(fig.nomes[ids[0]])
    assert janela.selecionar_na_tabela(ids[0])
    vista = janela.abas_tabelas.currentWidget()
    linha = vista.selectionModel().selectedRows()[0].row()
    assert str(vista.model().headerData(linha, Qt.Vertical)) == str(ids[0])


def test_estado_da_janela_e_lembrado(qtbot, vazia):
    from modernmca.app.janela import JanelaPrincipal

    vazia.abas_paineis.setCurrentIndex(3)
    vazia.divisao.setSizes([300, 1100])
    vazia.close()
    nova = JanelaPrincipal()
    nova.confirmar_ao_fechar = False
    qtbot.addWidget(nova)
    assert nova.abas_paineis.currentIndex() == 3


@pytest.fixture
def tema_restaurado(qapp):
    """O tema vale para toda a aplicação: cada teste que o troca volta ao do sistema no fim."""
    from modernmca.app import tema

    yield tema
    tema.aplicar_tema("sistema", qapp, salvar=False)


def test_aparencia_pelo_menu_exibir(janela, tema_restaurado, qapp):
    from PySide6.QtGui import QColor, QPalette

    from modernmca.app.comum import ModeloPandas, html_ajuda
    from modernmca.app.paineis import icone_marcador

    tema = tema_restaurado
    claro = janela.palette().color(QPalette.Window).lightness()
    assert set(janela.acoes_tema) == {"sistema", "claro", "escuro"} and janela.acoes_tema["sistema"].isChecked()
    janela.acoes_tema["escuro"].trigger()
    qapp.processEvents()  # a paleta nova chega aos widgets por eventos
    assert tema.tema_atual() == "escuro" and tema.escuro() and QSettings().value("aparencia") == "escuro"
    assert janela.acoes_tema["escuro"].isChecked() and not janela.acoes_tema["sistema"].isChecked()
    assert janela.palette().color(QPalette.Window).lightness() < 80 < claro
    # destaques e textos auxiliares legíveis no fundo escuro
    m = ModeloPandas(pd.DataFrame({"v.teste 1": [2.5, -3.0]}))
    azul = m.data(m.index(0, 0), Qt.ForegroundRole).color()
    assert azul.lightness() > 140 and azul == tema.cor("azul")
    assert tema.cor("secundaria").lightness() > 128 and tema.cor("fundo") == janela.palette().color(QPalette.AlternateBase)
    assert tema.cor("fundo").name() in html_ajuda("V_Cramer", valor=0.5)
    assert icone_marcador("o", "#333333").pixmap(20, 20).toImage().pixelColor(1, 1) == QColor("white")
    assert janela.painel_categorias.tabela.rowCount() > 0  # recarregado com os ícones do fundo escuro
    janela.acoes_tema["claro"].trigger()
    assert not tema.escuro() and tema.cor("azul") == QColor("#1a5fb4")
    assert icone_marcador("o", "#333333").pixmap(20, 20).toImage().pixelColor(1, 1).alpha() == 0
    janela.acoes_tema["sistema"].trigger()
    qapp.processEvents()
    assert tema.tema_atual() == "sistema" and janela.palette().color(QPalette.Window).lightness() == claro


def test_preferencias_tema_sem_reabrir_a_janela(vazia, tema_restaurado):
    from modernmca.app.janela import DialogoPreferencias

    dialogo = DialogoPreferencias(vazia)
    assert [dialogo.tema.itemData(i) for i in range(dialogo.tema.count())] == ["sistema", "claro", "escuro"]
    assert dialogo.tema.currentData() == "sistema"
    dialogo.deleteLater()
    assert vazia.aplicar_preferencias("", "escuro") is vazia  # idioma igual: a mesma janela, já no escuro
    assert tema_restaurado.escuro() and vazia.acoes_tema["escuro"].isChecked()
    assert DialogoPreferencias(vazia).tema.currentData() == "escuro"


def test_tema_salvo_e_aplicado_ao_abrir(qapp, tema_restaurado):
    from PySide6.QtGui import QPalette

    tema = tema_restaurado
    assert tema.tema_salvo() == "sistema"
    claro = qapp.palette().color(QPalette.Window)
    assert tema.preparar(qapp) == "sistema" and qapp.palette().color(QPalette.Window) == claro
    assert isinstance(qapp.style(), tema.EstiloTema)  # o Fusion do sistema também pode estar no escuro
    QSettings().setValue("aparencia", "escuro")
    assert tema.tema_salvo() == "escuro"
    assert tema.preparar(qapp) == "escuro" and tema.tema_atual() == "escuro"
    assert qapp.palette().color(QPalette.Window).lightness() < 80
    assert isinstance(qapp.style(), tema.EstiloTema) and QSettings().value("aparencia") == "escuro"
    QSettings().setValue("aparencia", "invalido")
    assert tema.tema_salvo() == "sistema"


def test_faixa_de_instrucao_acompanha_o_tema(qtbot, qapp, tema_restaurado):
    from modernmca.app.interface import FaixaInstrucao

    faixa = FaixaInstrucao("variaveis")
    qtbot.addWidget(faixa)
    faixa.resize(400, 50)
    faixa.show()

    def fundo():
        imagem = faixa.grab().toImage()
        return imagem.pixelColor(5, imagem.height() // 2)

    assert fundo().lightness() > 200
    tema_restaurado.aplicar_tema("escuro", salvar=False)
    qapp.processEvents()
    assert fundo().lightness() < 80
