"""Arquivo de projeto, execução completa (Analise), exportação e linha de comando."""
from __future__ import annotations

import json
import warnings

import pandas as pd
import pytest

from modernmca import cli
from modernmca.analise import Analise
from modernmca.core.avisos import AvisoACM, ErroACM
from modernmca.exportar import exportar_tudo
from modernmca.projeto import ESQUEMA, Projeto


@pytest.fixture
def projeto(tmp_path, X_sint):
    dados = X_sint.assign(Nota=range(len(X_sint)))
    dados.loc[dados.index[:3], "Renda"] = None
    dados.to_csv(tmp_path / "dados.csv")
    pesos = pd.DataFrame({"P1": range(len(X_sint)), "P2": 1}, index=X_sint.index)
    pesos.to_csv(tmp_path / "pesos.csv")
    p = Projeto({
        "variaveis": {"Midia": {"papel": "suplementar"}, "Nota": {"papel": "numerica"},
                      "Renda": {"faltantes": "passive", "nome": "Renda familiar"},
                      "Lazer": {"grupo": "Estilo de vida"}, "Idade": {"grupo": "Estilo de vida"}},
        "categorias": {"Renda_alta": {"rotulo": "Renda: alta", "marcador": "o_vazado"}},
        "analise": {"orientacao": {"0": ["Renda_alta", 1]}},
        "classificacao": {"k": 3, "n_eixos": 2, "nomes": {"1": "Primeira"}},
        "suplementares": {"ponderados": {"caminho": None, "rotulos": {"P1": "Peso 1"}}, "n_perm": 99},
        "testes": {"n_perm": 99, "circularidade": ["Escola"]},
        "figuras": {"ajustar_rotulos": False},
    })
    p.definir_dados(tmp_path / "dados.csv")
    p.definir_dados(tmp_path / "pesos.csv", p.dados["suplementares"]["ponderados"])
    return p


def test_salvar_e_carregar_com_caminhos_relativos(projeto, tmp_path):
    destino = projeto.salvar(tmp_path / "sub" / "p.acm.json")
    bruto = json.loads(destino.read_text(encoding="utf-8"))
    assert bruto["esquema"] == ESQUEMA
    assert bruto["dados"]["caminho"] == "../dados.csv"
    p2 = Projeto.carregar(destino)
    assert p2.caminho_dados() == (tmp_path / "dados.csv").resolve()
    assert p2.avisos == []
    assert p2.dados["variaveis"]["Midia"]["papel"] == "suplementar"
    assert p2.dados["analise"]["correcao"] == "greenacre"  # padrão preenchido


def test_aviso_quando_os_dados_mudam(projeto, tmp_path):
    destino = projeto.salvar(tmp_path / "p.acm.json")
    with open(tmp_path / "dados.csv", "a", encoding="utf-8") as f:
        f.write("\n")
    with pytest.warns(AvisoACM) as reg:
        Projeto.carregar(destino)
    assert any(w.message.codigo == "aviso.projeto_arquivo_mudou" for w in reg)


def test_esquema_mais_novo(tmp_path):
    (tmp_path / "p.acm.json").write_text(json.dumps({"esquema": ESQUEMA + 1}), encoding="utf-8")
    with pytest.raises(ErroACM):
        Projeto.carregar(tmp_path / "p.acm.json")


def test_deslocamentos(projeto):
    projeto.guardar_deslocamento("nuvem", "Renda_alta", 0.1, 0.2)
    assert projeto.deslocamentos("nuvem") == {"Renda_alta": (0.1, 0.2)}
    projeto.restaurar_rotulos("nuvem", "Renda_alta")
    assert projeto.deslocamentos("nuvem") == {}


@pytest.fixture
def analise(projeto):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return Analise(projeto).executar()


def test_analise_completa(analise):
    m = analise.modelo
    assert m.specific_ and m.passive_categories_ == ["Renda_ND"]
    assert m.G_[list(m.categories_).index("Renda_alta"), 0] > 0  # orientação aplicada
    assert set(analise.classes.unique()) == {1, 2, 3}
    assert analise.nome_classe(1) == "Primeira"
    assert analise.sup_categoricas.index[0].startswith("Midia_")
    assert analise.sup_ponderados.loc["P1", "rotulo"] == "Peso 1"
    assert analise.kruskal is not None and analise.correlacoes is not None
    assert list(analise.circularidade.index.get_level_values(0)) == ["com", "sem"]
    assert len(analise.robustez) == m.n_variables_
    assert any(a.codigo == "aviso.faltantes_passiva" for a in analise.avisos)
    tabs = analise.tabelas()
    for nome in ("autovalores", "categorias", "acima_da_media", "variaveis", "individuos", "cah_classes",
                 "cah_fusoes", "cah_caracterizacao", "cah_tipicos", "associacoes", "classe_x", "robustez"):
        assert nome in tabs, nome
    assert tabs["categorias"].loc["Renda_alta", "rotulo"] == "Renda: alta"


def test_figuras_padrao(analise):
    ids = [e["id"] for e in analise.especificacoes_figuras()]
    assert ids[:2] == ["nuvem_categorias", "nuvem_categorias_ativas"]
    assert {"nuvem_individuos", "individuos_suplementares", "destaque_classe_1", "dendrograma", "saltos",
            "autovalores", "associacoes"} <= set(ids)
    fig = analise.figura({"id": "nuvem_categorias", "tipo": "categorias", "suplementares": True})
    legendas = [t.get_text() for t in fig.ax.get_legend().get_texts()]
    assert "Estilo de vida" in legendas and "Renda familiar" in legendas


def test_exportar_tudo(analise, tmp_path):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        arquivos = exportar_tudo(analise, tmp_path / "saida", formatos=("png", "svg"))
    nomes = {a.name for a in arquivos}
    assert {"nuvem_categorias.png", "nuvem_categorias.svg", "tabelas.xlsx", "mapa_interativo.html",
            "projeto.acm.json", "acima_da_media.csv"} <= nomes
    abas = pd.ExcelFile(tmp_path / "saida" / "tabelas.xlsx").sheet_names
    assert "acima_da_media" in abas and "autovalores" in abas
    from openpyxl import load_workbook

    ws = load_workbook(tmp_path / "saida" / "tabelas.xlsx")["acima_da_media"]
    assert any(c.font.bold for linha in ws.iter_rows(min_row=2) for c in linha if c.value is not None)
    reaberto = Projeto.carregar(tmp_path / "saida" / "projeto.acm.json")
    assert reaberto.caminho_dados().exists()


def test_cli_gerar_e_selftest(projeto, tmp_path, capsys):
    destino = projeto.salvar(tmp_path / "p.acm.json")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        assert cli.main(["gerar", str(destino), "--saida", str(tmp_path / "out"), "--formatos", "png",
                         "--sem-testes", "--sem-html"]) == 0
    assert (tmp_path / "out" / "figuras" / "nuvem_categorias.png").exists()
    assert cli.main(["--selftest"]) == 0
    assert "selftest ok" in capsys.readouterr().out


def test_mapa_de_associacoes_sem_testes_avisa_o_que_fazer(tmp_path):
    import warnings

    from modernmca.analise import Analise
    from modernmca.core.avisos import ErroACM
    from modernmca.exemplo import dados_exemplo
    from modernmca.i18n import definir_idioma

    dados_exemplo().to_csv(tmp_path / "d.csv")
    p = Projeto({"figuras": {"ajustar_rotulos": False}})
    p.definir_dados(tmp_path / "d.csv")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        a = Analise(p).executar(testes_estatisticos=False)
    definir_idioma("en")
    with pytest.raises(ErroACM, match="All pairs"):
        a.figura({"id": "associacoes", "tipo": "associacoes"})
    definir_idioma("pt_BR")


def test_linha_de_comando_nao_aborta_em_console_cp1252(monkeypatch):
    import io

    bruto = io.BytesIO()
    saida = io.TextIOWrapper(bruto, encoding="cp1252")
    monkeypatch.setattr("sys.stdout", saida)
    cli._saida_segura()
    print("λ1 = 0,41; χ² = 3,2; Música")
    saida.flush()
    assert "?1 = 0,41; ?² = 3,2".encode("cp1252") in bruto.getvalue() and "Música".encode("cp1252") in bruto.getvalue()
