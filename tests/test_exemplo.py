"""O exemplo fictício que acompanha o pacote (menu Ajuda → Abrir exemplo e capturas do README)."""
from __future__ import annotations

import warnings

import pandas as pd
import pytest

from modernmca.analise import Analise
from modernmca.exemplo import caminho_exemplo, pesquisa_cultural
from modernmca.projeto import Projeto


@pytest.mark.parametrize("idioma", ["pt_BR", "en"])
def test_arquivos_do_exemplo_batem_com_o_gerador(idioma):
    proj = caminho_exemplo(idioma)
    assert proj.exists()
    csv = pd.read_csv(proj.with_name(proj.name.replace(".acm.json", ".csv")), index_col=0, dtype=str)
    gerado = pesquisa_cultural(idioma=idioma).astype(str)
    pd.testing.assert_frame_equal(csv, gerado, check_names=False)


@pytest.mark.parametrize("idioma", ["pt_BR", "en"])
def test_exemplo_roda_e_tem_as_quatro_classes(idioma):
    p = Projeto.carregar(caminho_exemplo(idioma))
    assert p.avisos == []  # SHA-256 confere
    p.dados["figuras"]["ajustar_rotulos"] = False
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        a = Analise(p).executar(testes_estatisticos=False)
    assert a.modelo.n_variables_ == 8 and len(a.modelo.row_index_) == 240
    assert a.classes.nunique() == 4
    # orientação: pós-graduação à direita no eixo 1, renda alta em cima no eixo 2
    G = a.modelo.column_coordinates()
    pos = "Education_postgraduate" if idioma == "en" else "Escolaridade_pós-graduação"
    alta = "Income_high" if idioma == "en" else "Renda_alta"
    assert G.loc[pos, "Dim 1"] > 0 and G.loc[alta, "Dim 2"] > 0
