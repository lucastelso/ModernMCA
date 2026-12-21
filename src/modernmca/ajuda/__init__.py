"""Textos do botão "?": o que cada medida, parâmetro, teste ou coluna mede, como ler, cuidados e referência.

Cada entrada de `pt_BR.AJUDA` e `en.AJUDA` é {"titulo", "mede", "leitura", "cuidados", "ref"}; as duas têm as
mesmas chaves (um teste confere isso e a cobertura de todas as colunas exibidas). `leitura_resultado` redige a linha
"No seu resultado" com a leitura convencional de um valor.
"""
from __future__ import annotations

import math
import re

from ..i18n import idioma_atual, idioma_de, tr_em
from . import en, pt_BR

CATALOGOS = {"pt_BR": pt_BR.AJUDA, "en": en.AJUDA}

# colunas cujo nome não é a chave da ajuda
_APELIDOS = {
    "Dim": "coordenada", "Ponto médio": "ponto_medio", "Contr": "contribuicao", "cos2": "cos2", "v.teste": "v_teste",
    "eta2": "eta2", "dist_centro_propria": "razao", "dist_centro_mais_proxima_outra": "razao",
    "pearson_p_assintotico": "p_assintotico", "spearman_p_assintotico": "p_assintotico",
    "pearson_p_permutacao": "p_permutacao", "spearman_p_permutacao": "p_permutacao",
    "variavel_a": "variavel", "variavel_b": "variavel", "variavel_retirada": "variavel", "nome": "classe",
    "n_classe": "n", "n_na_classe": "n", "n_categorias": "n", "peso_total": "n",
    "pct_benzecri_acum": "pct_benzecri", "pct_greenacre_acum": "pct_greenacre", "pct_bruto_acum": "pct_bruto",
    "valor": "cah_resumo", "modelo": "teste_circularidade", "eixo": "coordenada", "fusao": "altura",
    "n_classes_depois": "k", "ganho_inercia": "altura", "pct_ganho_inercia": "altura",
}


def chave_coluna(coluna) -> str:
    """Chave da ajuda para o nome de uma coluna de tabela ('Contr 2' → 'contribuicao', 'p_permutacao_1' →
    'p_permutacao_eixo')."""
    if isinstance(coluna, tuple):
        return "contagem"
    nome = str(coluna)
    if re.fullmatch(r"p_permutacao_\d+", nome):
        return "p_permutacao_eixo"
    base = re.sub(r"\s\d+$", "", nome)
    return _APELIDOS.get(base, base)


def texto(chave: str, idioma: str | None = None) -> dict | None:
    return CATALOGOS[idioma_de(idioma or idioma_atual())].get(chave)


def tooltip(chave: str, idioma: str | None = None) -> str:
    """Dica curta: o título e a primeira frase de "o que mede"."""
    t = texto(chave, idioma)
    if not t:
        return ""
    primeira = t["mede"].split(". ")[0].rstrip(".") + "."
    return f"{t['titulo']}: {primeira}"


def entradas(idioma: str | None = None) -> dict[str, dict]:
    return dict(CATALOGOS[idioma_de(idioma or idioma_atual())])


def _num(valor: float, casas: int, idioma: str) -> str:
    s = f"{valor:.{casas}f}"
    return s.replace(".", ",") if idioma == "pt_BR" else s


def leitura_resultado(chave: str, valor, idioma: str | None = None, **contexto) -> str | None:
    """Linha "No seu resultado" (ex.: 'V = 0,52: associação forte pela convenção de Cohen (1988)'), ou None."""
    idioma = idioma_de(idioma or idioma_atual())
    try:
        v = float(valor)
    except (TypeError, ValueError):
        return None
    if math.isnan(v):
        return None
    if chave == "V_Cramer":
        nivel = "forte" if v >= 0.5 else "moderada" if v >= 0.3 else "fraca" if v >= 0.1 else "desprezivel"
        return tr_em(idioma, f"ajuda.res.v.{nivel}", v=_num(v, 2, idioma))
    if chave in ("p_permutacao", "p_assintotico", "p_permutacao_plano", "p_permutacao_eixo", "p_valor"):
        nivel = "sig" if v < 0.05 else "indicio" if v < 0.10 else "nao"
        return tr_em(idioma, f"ajuda.res.p.{nivel}", p=_num(v, 4, idioma))
    if chave == "v_teste":
        return tr_em(idioma, "ajuda.res.vt.alto" if abs(v) > 2 else "ajuda.res.vt.baixo", v=_num(v, 2, idioma))
    if chave == "contribuicao" and "media" in contexto:
        m = contexto["media"]
        return tr_em(idioma, "ajuda.res.ctr.acima" if v > m else "ajuda.res.ctr.abaixo", v=_num(v, 2, idioma),
                     media=_num(m, 2, idioma))
    if chave == "cos2":
        return tr_em(idioma, "ajuda.res.cos2.bom" if v >= 0.5 else "ajuda.res.cos2.fraco", v=_num(v, 2, idioma))
    if chave == "pct_esperadas_menor_5":
        return tr_em(idioma, "ajuda.res.esp.alto" if v > 20 else "ajuda.res.esp.baixo", v=_num(v, 0, idioma))
    if chave in ("pearson_r", "spearman_rho"):
        a = abs(v)
        nivel = "forte" if a >= 0.5 else "moderada" if a >= 0.3 else "fraca" if a >= 0.1 else "desprezivel"
        return tr_em(idioma, f"ajuda.res.r.{nivel}", r=_num(v, 2, idioma))
    if chave == "RV":
        return tr_em(idioma, "ajuda.res.rv.alto" if v >= 0.9 else "ajuda.res.rv.baixo", v=_num(v, 3, idioma))
    if chave == "razao":
        return tr_em(idioma, "ajuda.res.razao.tipico" if v < 0.5 else "ajuda.res.razao.fronteira", v=_num(v, 2, idioma))
    if chave == "residuo":
        return tr_em(idioma, "ajuda.res.residuo.alto" if abs(v) > 2 else "ajuda.res.residuo.baixo", v=_num(v, 2, idioma))
    return None
