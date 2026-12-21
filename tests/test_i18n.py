"""Catálogos de tradução: mesmas chaves, mesmos campos, cobertura dos códigos usados no código."""
from __future__ import annotations

import re
import string
from pathlib import Path

import pytest

from modernmca import i18n
from modernmca.core.avisos import AvisoACM, ErroACM

SRC = Path(__file__).parents[1] / "src" / "modernmca"


def campos(texto: str) -> set[str]:
    return {nome for _, nome, _, _ in string.Formatter().parse(texto) if nome}


def test_mesmas_chaves_e_campos():
    pt, en = i18n.CATALOGOS["pt_BR"], i18n.CATALOGOS["en"]
    assert set(pt) == set(en)
    for chave in pt:
        assert campos(pt[chave]) == campos(en[chave]), chave


def test_codigos_usados_estao_no_catalogo():
    usados = set()
    for arquivo in SRC.rglob("*.py"):
        texto = arquivo.read_text(encoding="utf-8")
        usados |= set(re.findall(r"[\"']((?:aviso|erro)\.[a-z0-9_]+)[\"']", texto))
        usados |= set(re.findall(r"\btr\(\s*\"([a-z_]+\.[a-z0-9_.]+)\"", texto))
        usados |= set(re.findall(r"\btr_em\([^,()]+,\s*\"([a-z_]+\.[a-z0-9_.]+)\"", texto))
    assert usados, "nenhum código encontrado"
    assert usados <= set(i18n.CATALOGOS["pt_BR"]), usados - set(i18n.CATALOGOS["pt_BR"])
    assert {"fig.suplementares", "cli.selftest_ok"} <= usados  # as chamadas a tr/tr_em também são conferidas


@pytest.mark.parametrize("codigo,idioma", [("pt_BR.UTF-8", "pt_BR"), ("pt-PT", "pt_BR"), ("en_US", "en"),
                                           ("de_DE.UTF-8", "en"), (None, "en")])
def test_idioma_de(codigo, idioma):
    assert i18n.idioma_de(codigo) == idioma


def test_idioma_do_sistema(monkeypatch):
    for var in ("LANGUAGE", "LC_ALL", "LC_MESSAGES"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("LANG", "pt_BR.UTF-8")
    assert i18n.idioma_do_sistema() == "pt_BR"
    monkeypatch.setenv("LANG", "en_US.UTF-8")
    assert i18n.idioma_do_sistema() == "en"


def test_mensagem_segue_o_idioma_corrente():
    aviso = AvisoACM("aviso.variavel_constante", variaveis=["a", "b"])
    i18n.definir_idioma("pt_BR")
    assert "a, b" in str(aviso) and "excluída" in str(aviso)
    i18n.definir_idioma("en")
    assert "excluded" in str(aviso)
    assert "not been fitted" in str(ErroACM("erro.nao_ajustado"))
    assert i18n.tr("chave.inexistente") == "chave.inexistente"


def test_sobre_traz_a_licenca_e_o_codigo_fonte():
    from modernmca import __url__
    from modernmca.i18n import tr_em

    for idioma in ("pt_BR", "en"):
        texto = tr_em(idioma, "ui.sobre", versao="9.9", url=__url__)
        assert "AGPL" in texto and f'href="{__url__}"' in texto and "9.9" in texto
