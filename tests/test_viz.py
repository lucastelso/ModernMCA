"""Figuras: estilo, marcadores, critérios de rótulo, legenda opaca, deslocamentos manuais e mapa interativo."""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
import pytest

from modernmca import ModernMCA
from modernmca.viz import estilo, marcadores
from modernmca.viz.categorias import categorias_destacadas, nuvem_categorias
from modernmca.viz.contornos import contorno_classe
from modernmca.viz.individuos import nuvem_individuos
from modernmca.viz import rotulos as mod_rotulos
from modernmca.viz.rotulos import deslocamento_atual


@pytest.fixture(scope="module")
def m():
    from modernmca.exemplo import dados_exemplo

    return ModernMCA(n_components=3).fit(dados_exemplo())


def test_catalogo_de_marcadores():
    assert len(marcadores.CATALOGO) >= 30
    assert marcadores.marcador("D_vazado") == ("D", True)
    estilos = marcadores.estilos_por_grupo(["b", "a", "c"])
    assert estilos["a"]["marcador"] == "s" and estilos["b"]["marcador"] == "^"  # ordem alfabética dos grupos


def test_formatador_e_rotulo_do_eixo(m):
    assert estilo.formatador("pt_BR")(-0.5, None) == "-0,5"
    assert estilo.formatador("en")(1.25, None) == "1.25"
    assert estilo.formatador("pt_BR")(0, None) == "0"
    assert "inércia corrigida" in estilo.rotulo_eixo(m, 0, "pt_BR")
    assert "adjusted inertia" in estilo.rotulo_eixo(m, 0, "en")
    pct = estilo.decimal(100 * m.explained_variance_ratio_[0], 1, "pt_BR")
    assert f"({pct}%" in estilo.rotulo_eixo(m, 0, "pt_BR")
    from modernmca.exemplo import dados_exemplo

    bruta = ModernMCA(correction="none").fit(dados_exemplo())
    assert "da inércia)" in estilo.rotulo_eixo(bruta, 0, "pt_BR")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        especifica = ModernMCA(passive_categories=["Escola_pos"]).fit(dados_exemplo())
    assert "taxa modificada" in estilo.rotulo_eixo(especifica, 0, "pt_BR")


@pytest.mark.parametrize("criterio,valor", [("contrib_eixos", None), ("contrib_plano", None), ("cos2", 0.3),
                                            ("vteste", 2), ("top_n", 5), ("todas", None), ("nenhuma", None)])
def test_criterios(m, criterio, valor):
    sel = categorias_destacadas(m, (0, 1), criterio, valor)
    if criterio == "todas":
        assert sel == set(m.categories_)
    elif criterio == "nenhuma":
        assert sel == set()
    elif criterio == "top_n":
        assert len(sel) == 5
    elif criterio == "contrib_eixos":
        media = 100 / len(m.categories_)
        c = m.column_contributions(2)
        assert sel == set(c.index[(c["Contr 1"] > media) | (c["Contr 2"] > media)])


def test_legenda_opaca_e_rotulos(m):
    fig = nuvem_categorias(m, (0, 1), rotulos={"Renda_alta": "Renda: alta"}, ajustar=False)
    legenda = fig.ax.get_legend()
    assert all(h.get_alpha() in (None, 1) for h in legenda.legend_handles)
    destacadas = categorias_destacadas(m)
    assert set(fig.rotulos) == destacadas
    if "Renda_alta" in fig.rotulos:
        assert fig.rotulos["Renda_alta"].texto.get_text() == "Renda: alta"


def test_ocultar_e_forcar(m):
    abaixo = sorted(set(m.categories_) - categorias_destacadas(m))
    fig = nuvem_categorias(m, abaixo="ocultar", forcar={abaixo[0]: "mostrar"}, ajustar=False)
    assert abaixo[0] in fig.rotulos
    n_pontos = sum(len(c.get_offsets()) for c in fig.ax.collections)
    assert n_pontos == len(categorias_destacadas(m)) + 1


def test_deslocamento_manual_nao_e_reajustado(m):
    cat = sorted(categorias_destacadas(m))[0]
    fig = nuvem_categorias(m, deslocamentos={cat: (0.2, -0.1)}, ajustar=True)
    assert deslocamento_atual(fig.rotulos[cat]) == pytest.approx((0.2, -0.1))


def _pixels(fig):
    fig.fig.canvas.draw()
    return np.asarray(fig.fig.canvas.buffer_rgba()).copy()


def test_layout_dos_rotulos_em_cache_da_a_mesma_figura(m, monkeypatch):
    mod_rotulos.limpar_cache()
    chamadas = []
    original = mod_rotulos.ajustar_textos
    monkeypatch.setattr(mod_rotulos, "ajustar_textos", lambda *a, **k: chamadas.append(1) or original(*a, **k))
    calculada = nuvem_categorias(m, ajustar=True)
    guardada = nuvem_categorias(m, ajustar=True)
    assert len(chamadas) == 1
    assert {k: r.texto.get_position() for k, r in calculada.rotulos.items()} == \
        {k: r.texto.get_position() for k, r in guardada.rotulos.items()}
    assert len(calculada.ax.patches) == len(guardada.ax.patches)
    np.testing.assert_array_equal(_pixels(calculada), _pixels(guardada))


def test_arrastar_um_rotulo_nao_move_os_outros(m):
    antes = nuvem_categorias(m, ajustar=True)
    cat = sorted(antes.rotulos)[0]
    depois = nuvem_categorias(m, deslocamentos={cat: (0.3, 0.2)}, ajustar=True)
    for k, r in antes.rotulos.items():
        if k != cat:
            assert depois.rotulos[k].texto.get_position() == r.texto.get_position()
    assert deslocamento_atual(depois.rotulos[cat]) == pytest.approx((0.3, 0.2))
    assert depois.rotulos[cat].texto.get_horizontalalignment() == "center"  # onde foi solto, como os demais


def test_suplementares_e_individuos_ao_fundo(m):
    from modernmca.exemplo import dados_exemplo

    sup = m.project_supplementary_categorical(dados_exemplo()[["Midia"]], n=2).assign(rotulo="S")
    fig = nuvem_categorias(m, suplementares=sup, mostrar_individuos=True, ajustar=False, idioma="en")
    assert any(k.startswith("sup:") for k in fig.rotulos)
    assert any(k.startswith("ind:") for k in fig.rotulos)
    assert fig.ax.get_legend().get_title().get_text() == "Variables"


def test_nuvem_individuos(m):
    classes = m.hierarchical_clustering(3, n_eixos=2, consolidar=True)
    fig = nuvem_individuos(m, classes=classes, nomes_classes={1: "Um"}, contornos=True, ajustar=False)
    textos = [t.get_text() for t in fig.ax.get_legend().get_texts()]
    assert textos[0] == "Um" and textos[1] == "Classe 2"
    foco = nuvem_individuos(m, classes=classes, destacar=2, limites=((-2, 2), (-2, 2)), ajustar=False)
    assert foco.ax.get_xlim() == (-2, 2)


def test_rotulo_unico_para_pontos_coincidentes():
    X = pd.DataFrame({"a": ["x", "x", "y", "y", "z"], "b": ["p", "p", "q", "p", "q"], "c": ["u", "u", "v", "v", "u"]},
                     index=list("ABCDE"))
    fig = nuvem_individuos(ModernMCA().fit(X), ajustar=False)
    textos = {r.texto.get_text() for r in fig.rotulos.values()}
    assert "A / B" in textos


def test_rotulos_desligados_acima_de_200():
    from modernmca.exemplo import dados_exemplo

    grande = ModernMCA().fit(dados_exemplo(n=210))
    assert nuvem_individuos(grande, ajustar=False).rotulos == {}


def test_contorno_fechado():
    c = contorno_classe(np.array([[0, 0]]), 0.1)
    np.testing.assert_allclose(c[0], c[-1])
    assert np.allclose(np.hypot(c[:, 0], c[:, 1]), 0.1)


def test_figuras_da_cah_autovalores_e_associacoes(m, tmp_path):
    from modernmca.core import testes
    from modernmca.exemplo import dados_exemplo
    from modernmca.viz import associacoes, autovalores, cah

    m.hierarchical_clustering(3, n_eixos=2, consolidar=True)
    for f in (cah.dendrograma(m.cah_), cah.grafico_saltos(m.cah_), autovalores.grafico_autovalores(m)):
        f.fig.savefig(tmp_path / f"{f.tipo}.png", dpi=50)
    assert cah.altura_corte(m.cah_, 3) == pytest.approx((m.cah_.alturas[1] + m.cah_.alturas[2]) / 2)
    tab = testes.matriz_associacoes(dados_exemplo()[["Renda", "Escola", "Lazer"]], n_perm=50)
    f = associacoes.mapa_associacoes(tab)
    assert any("*" in t.get_text() or "," in t.get_text() for t in f.ax.texts)


def test_mapa_interativo_offline(m, tmp_path):
    from modernmca.viz.interativo import mapa_interativo, salvar_html

    caminho = salvar_html(mapa_interativo(m), tmp_path / "mapa.html")
    html = caminho.read_text(encoding="utf-8")
    import re

    assert not re.search(r"<script[^>]+src=", html)  # nada carregado da internet
    assert len(html) > 1_000_000  # o plotly.js vai dentro do arquivo
    assert "cos²" in html or "cos\\u00b2" in html  # hover com o cos²


def test_mapa_interativo_sem_o_codigo_python_do_plotly(m, tmp_path):
    import json
    import re
    import sys

    from modernmca.viz.interativo import mapa_interativo, salvar_html

    fig = mapa_interativo(m, titulo="Mapa </script> teste")
    html = salvar_html(fig, tmp_path / "mapa.html").read_text(encoding="utf-8")
    assert "plotly.graph_objects" not in sys.modules
    chamada = re.search(r'Plotly\.newPlot\("[^"]+", (.*), (\{.*\}), \{"responsive": true\}\);</script>', html)
    dados, layout = json.loads(chamada.group(1)), json.loads(chamada.group(2))
    assert [t["type"] for t in dados] == ["scatter"] * len(fig["data"])
    assert layout["title"]["text"] == "Mapa </script> teste"  # escapado no HTML, intacto no JSON
    assert html.count("</script>") == 3
    assert layout["template"]["layout"]["colorway"][0] == "#636efa"  # o tema "plotly", como no plotly.py


def test_cache_em_disco_dos_layouts(m, tmp_path, monkeypatch):
    mod_rotulos.definir_pasta_cache(tmp_path)
    try:
        mod_rotulos.limpar_cache()
        calculada = nuvem_categorias(m, ajustar=True)
        arquivos = list((tmp_path / "rotulos").glob("*.json"))
        assert len(arquivos) == 1
        assert "Renda" not in arquivos[0].read_text()  # só posições, nenhum texto
        mod_rotulos.limpar_cache()
        monkeypatch.setattr(mod_rotulos, "ajustar_textos", lambda *a, **k: pytest.fail("refez o ajuste"))
        guardada = nuvem_categorias(m, ajustar=True)
        assert {k: r.texto.get_position() for k, r in calculada.rotulos.items()} == \
            {k: r.texto.get_position() for k, r in guardada.rotulos.items()}
        np.testing.assert_array_equal(_pixels(calculada), _pixels(guardada))
    finally:
        mod_rotulos.definir_pasta_cache(None)
        mod_rotulos.limpar_cache()


def test_modo_so_cache_marca_a_figura_pendente(m):
    mod_rotulos.limpar_cache()
    rascunho = nuvem_categorias(m, ajustar="cache")
    assert rascunho.pendente
    final = nuvem_categorias(m, ajustar=True)
    assert not final.pendente
    pronta = nuvem_categorias(m, ajustar="cache")
    assert not pronta.pendente
    assert {k: r.texto.get_position() for k, r in pronta.rotulos.items()} == \
        {k: r.texto.get_position() for k, r in final.rotulos.items()}
