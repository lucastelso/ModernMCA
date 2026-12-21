"""Textos do botão "?": mesmos verbetes nos dois idiomas e cobertura de toda medida, parâmetro e coluna exibidos."""
from __future__ import annotations

import re
import warnings
from pathlib import Path

import pandas as pd
import pytest

from modernmca import ajuda
from modernmca.analise import Analise
from modernmca.projeto import Projeto

SRC = Path(__file__).parents[1] / "src" / "modernmca"


def test_mesmos_verbetes_nos_dois_idiomas():
    pt, en = ajuda.CATALOGOS["pt_BR"], ajuda.CATALOGOS["en"]
    assert set(pt) == set(en)
    for chave in pt:
        for cat in (pt, en):
            assert cat[chave]["titulo"] and cat[chave]["mede"], chave
            assert set(cat[chave]) == {"titulo", "mede", "leitura", "cuidados", "ref"}
        assert bool(pt[chave]["ref"]) == bool(en[chave]["ref"]), chave


@pytest.fixture(scope="module")
def tabelas_completas(tmp_path_factory):
    from modernmca.exemplo import dados_exemplo

    pasta = tmp_path_factory.mktemp("ajuda")
    X = dados_exemplo().assign(Nota=range(60))
    X.to_csv(pasta / "dados.csv")
    pd.DataFrame({"P1": range(60), "P2": 1}, index=X.index).to_csv(pasta / "pesos.csv")
    X.iloc[:5].drop(columns="Nota").to_csv(pasta / "novos.csv")
    p = Projeto({"variaveis": {"Midia": {"papel": "suplementar"}, "Nota": {"papel": "numerica"}},
                 "testes": {"n_perm": 49, "circularidade": ["Renda"]}, "suplementares": {"n_perm": 49}})
    p.definir_dados(pasta / "dados.csv")
    p.dados["suplementares"]["ponderados"] = {}
    p.definir_dados(pasta / "pesos.csv", p.dados["suplementares"]["ponderados"])
    p.dados["suplementares"]["individuos"] = {}
    p.definir_dados(pasta / "novos.csv", p.dados["suplementares"]["individuos"])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return Analise(p).executar().tabelas()


def test_toda_coluna_exibida_tem_ajuda(tabelas_completas):
    esperadas = {"autovalores", "categorias", "acima_da_media", "variaveis", "individuos", "suplementares_categoricas",
                 "suplementares_ponderados", "individuos_suplementares", "cah_classes", "cah_fusoes", "cah_resumo",
                 "cah_caracterizacao", "cah_tipicos", "cah_perfil", "associacoes", "classe_x", "circularidade",
                 "kruskal", "correlacoes", "robustez"}
    assert esperadas <= set(tabelas_completas)
    faltam = set()
    for nome, tab in tabelas_completas.items():
        nomes_indice = [n for n in tab.index.names if n and n != "id"]  # "id" é o índice dos dados do usuário
        for col in list(tab.columns) + nomes_indice:
            chave = ajuda.chave_coluna(col)
            for idioma in ("pt_BR", "en"):
                if ajuda.texto(chave, idioma) is None:
                    faltam.add((nome, str(col), chave, idioma))
    assert not faltam, sorted(faltam)


def test_chaves_usadas_na_interface_existem():
    usadas = set()
    for arquivo in (SRC / "app").glob("*.py"):
        texto = arquivo.read_text(encoding="utf-8")
        usadas |= set(re.findall(r'BotaoAjuda\(\s*"([a-zA-Z0-9_]+)"', texto))
        usadas |= set(re.findall(r'com_ajuda\([^()]*(?:\([^()]*\))?[^()]*,\s*"([a-zA-Z0-9_]+)"\)', texto))
        for lista in re.findall(r"COLUNAS = \[(.*?)\]\n", texto, flags=re.S):
            usadas |= set(re.findall(r'\("ui\.[a-z0-9_.]+",\s*"([a-zA-Z0-9_]+)"\)', lista))
        usadas |= set(re.findall(r'MEDIDAS = \(([^)]*)\)', texto) and
                      re.findall(r'"([a-zA-Z0-9_]+)"', re.findall(r'MEDIDAS = \(([^)]*)\)', texto)[0]))
    assert len(usadas) > 30
    for idioma in ("pt_BR", "en"):
        assert {u for u in usadas if ajuda.texto(u, idioma) is None} == set(), idioma


def test_conceitos_pedidos_no_plano():
    for chave in ("cos2", "eta2", "massa", "especifica", "benzecri_greenacre", "residuo", "pct_esperadas_menor_5",
                  "teste_permutacao", "V_Cramer", "teste_kruskal", "pearson_r", "spearman_rho", "RV", "cah"):
        assert ajuda.texto(chave, "pt_BR") and ajuda.texto(chave, "en"), chave


def test_leitura_do_resultado():
    assert "forte" in ajuda.leitura_resultado("V_Cramer", 0.52, "pt_BR")
    assert "Cohen (1988)" in ajuda.leitura_resultado("V_Cramer", 0.52, "pt_BR")
    assert "0,52" in ajuda.leitura_resultado("V_Cramer", 0.52, "pt_BR")
    assert "moderate" in ajuda.leitura_resultado("V_Cramer", 0.31, "en")
    assert "indício" in ajuda.leitura_resultado("p_permutacao", 0.07, "pt_BR")
    assert "significant" in ajuda.leitura_resultado("p_permutacao", 0.01, "en")
    assert "acima da média" in ajuda.leitura_resultado("contribuicao", 9.0, "pt_BR", media=4.17)
    assert ajuda.leitura_resultado("V_Cramer", float("nan")) is None
    assert ajuda.chave_coluna("Contr 2") == "contribuicao"
    assert ajuda.chave_coluna("p_permutacao_1") == "p_permutacao_eixo"
    assert ajuda.tooltip("V_Cramer", "pt_BR").startswith("V de Cramér:")


def test_toda_coluna_exibida_tem_cabecalho_traduzido(tabelas_completas):
    """Cada coluna das tabelas tem cabeçalho nos dois idiomas (exceto o índice dos dados e as colunas que são
    categorias do usuário, como as do perfil das classes)."""
    from modernmca.i18n import CATALOGOS

    faltam = set()
    for nome, tab in tabelas_completas.items():
        if nome == "cah_perfil":
            continue
        for col in tab.columns:
            if isinstance(col, tuple) or col == "tabela":
                continue
            m = re.fullmatch(r"(.*?)[ _](\d+)", str(col))
            for idioma, cat in CATALOGOS.items():
                if f"col.{col}" not in cat and not (m and f"col.{m.group(1)}#" in cat):
                    faltam.add((nome, str(col), idioma))
    assert not faltam, sorted(faltam)
