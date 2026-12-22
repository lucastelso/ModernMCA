"""Interface (pytest-qt, offscreen): abrir as duas formas da matriz, editar categoria, arrastar rótulo, salvar e
reabrir o projeto, testes, exportar tudo e idiomas."""
from __future__ import annotations

import os
import warnings

import pandas as pd
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")
pytest.importorskip("pytestqt")

from PySide6.QtCore import QSettings  # noqa: E402

from modernmca.i18n import definir_idioma  # noqa: E402

CONFIG = {"formato": "auto", "coluna_id": "auto", "separador": "auto", "posicao": "auto", "agrupamento": None}


@pytest.fixture(autouse=True)
def _ambiente(tmp_path, qapp):
    QSettings.setDefaultFormat(QSettings.IniFormat)
    QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, str(tmp_path / "config"))
    qapp.setOrganizationName("ModernMCA-testes")
    warnings.simplefilter("ignore")
    yield


@pytest.fixture
def arquivos(tmp_path, X_sint):
    X_sint.assign(Nota=range(len(X_sint))).to_csv(tmp_path / "dados.csv")
    pd.get_dummies(X_sint, prefix_sep="=").astype(int).to_csv(tmp_path / "disjuntiva.csv")
    return tmp_path


@pytest.fixture
def janela(qtbot, arquivos):
    from modernmca.app.janela import JanelaPrincipal

    j = JanelaPrincipal()
    j.confirmar_ao_fechar = False
    qtbot.addWidget(j)
    j.projeto.dados["figuras"]["ajustar_rotulos"] = False
    j.abrir_dados(arquivos / "dados.csv", CONFIG)
    j.projeto.dados["figuras"]["ajustar_rotulos"] = False
    j.projeto.dados["testes"]["n_perm"] = 99
    j.recalcular()
    j.esperar()
    j.esperar()
    yield j
    j.modificado = False
    j.esperar()


def test_abrir_tabela_de_variaveis(janela):
    a = janela.analise
    assert a is not None
    assert janela.projeto.papel("Nota") == "numerica"  # papel sugerido: número com muitos valores
    assert a.modelo.n_variables_ == 6
    figuras = [janela.abas_figuras.tabText(i) for i in range(janela.abas_figuras.count())]
    assert figuras[0] == "Categorias" and "Dendrograma" in figuras
    assert janela.abas_figuras.widget(0).figura is not None
    assert janela.abas_tabelas.count() >= 10


def test_abrir_disjuntiva_da_o_mesmo_resultado(qtbot, arquivos, janela):
    from modernmca.app.assistente import AssistenteImportacao
    from modernmca.app.janela import JanelaPrincipal

    assistente = AssistenteImportacao(arquivos / "disjuntiva.csv")
    qtbot.addWidget(assistente)
    assert assistente.leitura.formato == "disjuntiva"
    assert assistente.grupos.rowCount() == 17
    assistente.grupos.item(0, 1).setText("RendaX")  # editar o agrupamento
    assert assistente.configuracao()["agrupamento"] is not None
    assistente.grupos.item(0, 1).setText("Escola")
    j2 = JanelaPrincipal()
    j2.confirmar_ao_fechar = False
    qtbot.addWidget(j2)
    j2.abrir_dados(arquivos / "disjuntiva.csv", CONFIG)
    j2.esperar()
    j2.esperar()
    import numpy as np

    np.testing.assert_allclose(j2.analise.modelo.eigenvalues_raw_, janela.analise.modelo.eigenvalues_raw_)
    j2.modificado = False


def test_editar_forma_e_rotulo_de_categoria(janela):
    pc = janela.painel_categorias
    i = pc.linha("Renda_alta")
    assert i >= 0
    pc.tabela.item(i, 1).setText("Renda: alta")
    forma = pc.tabela.cellWidget(i, 3)
    forma.setCurrentIndex(forma.findData("h_vazado"))
    modo = pc.tabela.cellWidget(i, 6)
    modo.setCurrentIndex(modo.findData("mostrar"))
    assert janela.projeto.categoria("Renda_alta") == {"rotulo": "Renda: alta", "marcador": "h_vazado",
                                                       "modo_rotulo": "mostrar"}
    janela.recalcular()
    janela.esperar()
    janela.esperar()
    fig = janela.abas_figuras.widget(0).figura
    assert fig.rotulos["Renda_alta"].texto.get_text() == "Renda: alta"
    assert "Renda: alta" in janela.analise.tabelas()["categorias"]["rotulo"].values


def test_arrastar_rotulo_salvar_e_reabrir(qtbot, janela, tmp_path):
    from modernmca.app.janela import JanelaPrincipal

    canvas = janela.abas_figuras.widget(0)
    chave = next(k for k in canvas.figura.rotulos if not k.startswith("sup:"))
    canvas.arrastar(chave, 0.25, -0.1)
    janela.esperar()
    assert janela.projeto.deslocamentos("nuvem_categorias")[chave] == pytest.approx((0.25, -0.1))
    from modernmca.viz.rotulos import deslocamento_atual

    assert deslocamento_atual(janela.abas_figuras.widget(0).figura.rotulos[chave]) == pytest.approx((0.25, -0.1))
    janela.salvar_como(tmp_path / "projeto")
    assert (tmp_path / "projeto.acm.json").exists() and not janela.modificado
    j2 = JanelaPrincipal()
    j2.confirmar_ao_fechar = False
    qtbot.addWidget(j2)
    j2.abrir_projeto(tmp_path / "projeto.acm.json")
    j2.esperar()
    j2.esperar()
    assert j2.projeto.deslocamentos("nuvem_categorias")[chave] == pytest.approx((0.25, -0.1))
    assert deslocamento_atual(j2.abas_figuras.widget(0).figura.rotulos[chave]) == pytest.approx((0.25, -0.1))
    janela.restaurar_rotulos("nuvem_categorias", chave)
    assert chave not in janela.projeto.deslocamentos("nuvem_categorias")
    j2.modificado = False


def test_painel_testes_e_exportar_tudo(janela, tmp_path):
    pt = janela.painel_testes
    pt.var_a.setCurrentText("Renda")
    pt.var_b.setCurrentText("Escola")
    pt.testar_par()
    janela.esperar()
    assert pt.valores["V_Cramer"].text() not in ("", "—")
    assert "V = " in pt.leitura.text()
    pt.todos_pares()
    janela.esperar()
    assert pt.tab_pares.model().rowCount() == 21  # 6 ativas + a classe: 7 variáveis, 21 pares
    pt.robustez()
    janela.esperar()
    abas = [janela.abas_tabelas.tabText(i) for i in range(janela.abas_tabelas.count())]
    assert "Associações" in abas and "Robustez" in abas
    janela.exportar(tmp_path / "saida")
    janela.esperar(120_000)
    assert (tmp_path / "saida" / "tabelas.xlsx").exists()
    assert "associacoes" in pd.ExcelFile(tmp_path / "saida" / "tabelas.xlsx").sheet_names
    assert (tmp_path / "saida" / "figuras" / "nuvem_categorias.pdf").exists()


def test_trocar_idioma(janela):
    nova = janela.aplicar_idioma("en")
    nova.esperar()
    nova.esperar()
    try:
        assert nova.menuBar().actions()[0].text() == "File"
        assert nova.abas_paineis.tabText(0) == "Variables"
        assert QSettings().value("idioma") == "en"
        assert "Axis 1" in nova.abas_figuras.widget(0).figura.ax.get_xlabel()
    finally:
        nova.modificado = False
        nova.close()
        definir_idioma("pt_BR")


def test_idioma_inicial(monkeypatch):
    from PySide6.QtCore import QLocale

    from modernmca.app import janela as mod

    monkeypatch.setattr(mod.QLocale, "system", staticmethod(lambda: QLocale("pt_BR")))
    assert mod.idioma_inicial() == "pt_BR"
    monkeypatch.setattr(mod.QLocale, "system", staticmethod(lambda: QLocale("de_DE")))
    assert mod.idioma_inicial() == "en"
    QSettings().setValue("idioma", "pt_BR")
    assert mod.idioma_inicial() == "pt_BR"


def test_ajuda_e_guia(qtbot):
    from modernmca.app.comum import BotaoAjuda, GuiaMedidas, html_ajuda

    botao = BotaoAjuda("V_Cramer", valor=lambda: 0.52)
    qtbot.addWidget(botao)
    botao.click()
    assert "No seu resultado" in botao.janela.texto.toHtml()
    assert "forte" in botao.janela.texto.toHtml()
    guia = GuiaMedidas()
    qtbot.addWidget(guia)
    guia.busca.setText("Cramér")
    visiveis = [guia.lista.item(i).text() for i in range(guia.lista.count()) if not guia.lista.item(i).isHidden()]
    assert visiveis and all(isinstance(v, str) for v in visiveis)
    assert "Referência" in html_ajuda("chi2")


def test_seletor_de_inercia_na_barra(janela):
    """Barra principal: Bruta | Benzécri | Greenacre, em sincronia com o painel Análise e com o rótulo dos eixos."""
    acoes = janela.acoes_inercia
    assert set(acoes) == {"none", "benzecri", "greenacre"}
    assert acoes["greenacre"].isChecked()
    for valor in ("none", "benzecri", "greenacre"):
        acoes[valor].trigger()
        assert janela.projeto.dados["analise"]["correcao"] == valor
        assert janela.painel_analise.correcao.currentData() == valor
        assert janela.timer.isActive()  # o recálculo foi agendado
        janela.recalcular()
        janela.esperar()
        janela.esperar()
        assert janela.analise.modelo.correction_effective_ == valor
    janela.painel_analise.correcao.setCurrentIndex(janela.painel_analise.correcao.findData("benzecri"))
    assert acoes["benzecri"].isChecked()


def test_cabecalhos_traduzidos():
    from modernmca.app.comum import cabecalho

    definir_idioma("en")
    assert cabecalho("massa") == "Mass"
    assert cabecalho("Contr 2") == "Ctr 2"
    assert cabecalho("v.teste 1") == "Test value 1"
    assert cabecalho("pct_esperadas_menor_5") == "% expected < 5"
    assert cabecalho("Renda_alta") == "Renda_alta"  # dados do usuário ficam como estão
    definir_idioma("pt_BR")
    assert cabecalho("massa") == "Massa"
    assert cabecalho("p_permutacao_3") == "p perm. eixo 3"


def test_abrir_exemplo(qtbot, tmp_path):
    from modernmca.app.janela import JanelaPrincipal

    definir_idioma("en")
    j = JanelaPrincipal()
    j.confirmar_ao_fechar = False
    qtbot.addWidget(j)
    j.projeto.dados["figuras"]["ajustar_rotulos"] = False
    caminho = j.abrir_exemplo(tmp_path)
    assert caminho.name == "cultural_survey.acm.json" and (tmp_path / "cultural_survey.csv").exists()
    j.projeto.dados["figuras"]["ajustar_rotulos"] = False
    j.recalcular()
    j.esperar()
    j.esperar()
    assert j.analise.modelo.n_variables_ == 8
    assert j.analise.classes.nunique() == 4
    assert j.analise.nome_classe(3) == "Cultural pole"
    j.esperar()


def _mostrar_figura(janela, fid):
    janela.recalcular()
    janela.esperar()
    janela.esperar()
    i = [e["id"] for e in janela.especs].index(fid)
    janela.abas_figuras.setCurrentIndex(i)
    janela.esperar()
    janela.esperar()
    return janela.abas_figuras.widget(i).figura


def test_rotulos_dos_individuos_no_painel_e_no_menu_da_figura(janela):
    from modernmca.i18n import tr

    p = janela.painel_classificacao
    p.modo_rotulos.setCurrentIndex(p.modo_rotulos.findData("nenhum"))
    assert janela.projeto.dados["figuras"]["individuos"]["rotulos"] == "nenhum"
    assert not p.n_rotulos.isEnabled()
    assert _mostrar_figura(janela, "nuvem_individuos").rotulos == {}

    menu = janela.montar_menu_figura("nuvem_individuos", "fundo")
    sub = menu.actions()[-1].menu()
    next(a for a in sub.actions() if a.text() == tr("ui.rotulos_ind.todos")).trigger()
    assert janela.projeto.opcoes_figura("nuvem_individuos") == {"rotulos": "todos"}
    fig = _mostrar_figura(janela, "nuvem_individuos")
    assert len(fig.rotulos) > 0

    ind = str(janela.analise.modelo.row_index_[0])
    menu = janela.montar_menu_figura("nuvem_individuos", "ponto", ind)
    next(a for a in menu.actions() if a.text() == tr("ui.figura.esconder_ind", nome=ind)).trigger()
    assert janela.projeto.dados["figuras"]["individuos"]["forcar"] == {ind: "esconder"}
    assert ind not in _mostrar_figura(janela, "nuvem_individuos").rotulos

    from modernmca.app.paineis import DialogoIndividuos

    dialogo = DialogoIndividuos(janela.analise, janela.projeto.dados["figuras"]["individuos"]["forcar"])
    dialogo.busca.setText(ind)
    visiveis = [i for i in range(dialogo.tabela.rowCount()) if not dialogo.tabela.isRowHidden(i)]
    assert visiveis and all(ind in dialogo.tabela.item(i, 0).text() for i in visiveis)
    dialogo.todos_automatico()
    dialogo.busca.setText("")
    dialogo.tabela.selectRow(1)
    dialogo.definir_selecionados("mostrar")
    p.definir_forcados(dialogo.forcados())
    assert janela.projeto.dados["figuras"]["individuos"]["forcar"] == {str(janela.analise.modelo.row_index_[1]): "mostrar"}


def test_clique_direito_acha_rotulo_ponto_e_fundo(janela):
    from matplotlib.backend_bases import MouseEvent

    janela.projeto.dados["figuras"]["individuos"]["rotulos"] = "nenhum"
    fig = _mostrar_figura(janela, "nuvem_individuos")
    canvas = janela.abas_figuras.widget(janela.abas_figuras.currentIndex())
    colecao, ids = fig.pontos[0]
    x, y = fig.ax.transData.transform(colecao.get_offsets()[0])
    evento = MouseEvent("button_press_event", canvas.canvas, x, y, button=3)
    assert canvas.alvo(evento) == ("ponto", ids[0])
    x0, y0 = fig.ax.transAxes.transform((0.999, 0.999))
    assert canvas.alvo(MouseEvent("button_press_event", canvas.canvas, x0, y0, button=3))[0] == "fundo"


def test_tabelas_calculadas_em_segundo_plano_e_atualizadas_no_lugar(janela):
    assert "categorias" in janela._tabelas_base
    vistas = [janela.abas_tabelas.widget(i) for i in range(janela.abas_tabelas.count())]
    janela.projeto.dados["categorias"].setdefault("Renda_alta", {})["rotulo"] = "Renda alta!"
    janela.recalcular()
    janela.esperar()
    janela.esperar()
    assert [janela.abas_tabelas.widget(i) for i in range(janela.abas_tabelas.count())] == vistas
    cat = next(v for v in vistas if v.objectName() == "tabela_categorias").model().df
    assert cat.loc["Renda_alta", "rotulo"] == "Renda alta!"


def test_icones_de_marcador_rapidos():
    import time

    from modernmca.app import paineis
    from modernmca.viz.marcadores import CATALOGO

    paineis._ICONES.clear()
    inicio = time.perf_counter()
    icones = [paineis.icone_marcador(c, "#123456") for c in CATALOGO]
    assert time.perf_counter() - inicio < 0.5
    assert all(not i.isNull() for i in icones)


def test_resultados_dos_testes_continuam_depois_de_mudar_uma_cor(janela):
    pt = janela.painel_testes
    pt.todos_pares()
    janela.esperar()
    janela.esperar()
    assert len(pt.tab_pares.model().df)
    modelo = janela.analise.modelo
    janela.projeto.dados["categorias"].setdefault("Renda_alta", {})["cor"] = "#ff0000"
    janela.recalcular()
    janela.esperar()
    janela.esperar()
    assert janela.analise.associacoes is not None and len(pt.tab_pares.model().df)
    assert janela.analise.modelo.F_ is modelo.F_  # a ACM não foi refeita
    janela.projeto.dados["variaveis"].setdefault("Midia", {})["papel"] = "ignorada"
    janela.recalcular()
    janela.esperar()
    janela.esperar()
    assert janela.analise.associacoes is None and not len(pt.tab_pares.model().df)


def test_figura_aparece_antes_do_ajuste_dos_rotulos(janela, monkeypatch):
    from modernmca.viz import rotulos

    rotulos.limpar_cache()
    janela.projeto.dados["figuras"]["ajustar_rotulos"] = True
    canvas = janela.abas_figuras.widget(0)
    mostradas = []
    original = canvas.mostrar
    monkeypatch.setattr(canvas, "mostrar", lambda f: mostradas.append(f.pendente) or original(f))
    janela.recalcular()
    for _ in range(4):
        janela.esperar()
    assert mostradas[:2] == [True, False]
    assert not canvas.ajustando.isVisibleTo(canvas)


def test_salvar_figura_grava_a_300_dpi(janela, tmp_path):
    from PIL import Image

    janela.salvar_figura("nuvem_categorias", tmp_path / "figura.png")
    janela.esperar()
    janela.esperar()
    with Image.open(tmp_path / "figura.png") as img:
        assert round(img.info["dpi"][0]) == 300
    janela.salvar_figura("nuvem_categorias", tmp_path / "figura.svg")
    janela.esperar()
    assert (tmp_path / "figura.svg").read_text(encoding="utf-8").lstrip().startswith("<?xml")


def test_cancelar_tarefa_longa(janela):
    import time

    from modernmca.i18n import tr

    def longa(p):
        for i in range(500):
            p("x", i, 500)
            time.sleep(0.01)
        return "fim"

    concluidas = []
    janela.rodar(longa, concluidas.append, pool=janela.pool_testes)
    assert not janela.bt_cancelar.isHidden()
    janela.cancelar_tarefas()
    janela.esperar()
    assert concluidas == []
    assert janela.situacao.text() == tr("ui.situacao.cancelado")
    assert janela.bt_cancelar.isHidden()


def test_soltar_rotulo_nao_refaz_a_figura(janela):
    canvas = janela.abas_figuras.widget(0)
    fig = canvas.figura
    chave = next(k for k in fig.rotulos if not k.startswith("sup:"))
    canvas.arrastar(chave, 0.2, 0.1)
    janela.esperar()
    assert canvas.figura is fig and not canvas.desatualizada
    assert fig.rotulos[chave].seta is not None and fig.rotulos[chave].seta.xyann == pytest.approx(
        fig.rotulos[chave].texto.get_position())


def test_arrasto_com_o_mouse_redesenha_so_o_rotulo(janela):
    from matplotlib.backend_bases import MouseEvent, PickEvent

    canvas = janela.abas_figuras.widget(0)
    fig = canvas.figura
    chave = next(k for k in fig.rotulos if not k.startswith("sup:"))
    r = fig.rotulos[chave]
    x, y = fig.ax.transData.transform(r.texto.get_position())
    apertar = MouseEvent("button_press_event", canvas.canvas, x, y, button=1)
    canvas._pegar(PickEvent("pick_event", canvas.canvas, apertar, r.texto))
    assert r.texto.get_animated()
    canvas._mover(MouseEvent("motion_notify_event", canvas.canvas, x + 30, y + 20, button=1))
    canvas._soltar(MouseEvent("button_release_event", canvas.canvas, x + 30, y + 20, button=1))
    assert not r.texto.get_animated()
    dx, dy = janela.projeto.deslocamentos("nuvem_categorias")[chave]
    assert abs(dx) + abs(dy) > 0
