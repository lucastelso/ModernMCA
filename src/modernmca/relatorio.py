"""Relatório da análise: texto de métodos, leitura assistida dos eixos e das classes e tabelas formatadas.

* `texto_metodos`: um parágrafo de métodos montado a partir do projeto e dos resultados (dados, tipo de ACM, taxas de
  inércia, critério de interpretação, CAH, suplementares, testes, reprodutibilidade).
* `leitura_eixos` e `leitura_classes`: rascunhos da interpretação (as categorias que definem cada lado de cada eixo e
  as categorias sobrerrepresentadas em cada classe). São pontos de partida, para revisar com o conhecimento do campo.
* `tabela_publicacao`: uma tabela com os cabeçalhos traduzidos, número fixo de casas e o separador decimal do idioma.
* `relatorio_html`: tudo isso num único HTML, com as figuras embutidas (abre em qualquer navegador, sem internet).

Todos os textos vêm do catálogo de tradução (chaves `rel.*`), no idioma pedido.
"""
from __future__ import annotations

import base64
import datetime as dt
import html
import io
import re
from pathlib import Path

import numpy as np
import pandas as pd

from . import __url__, __version__
from .i18n import CATALOGOS, idioma_de, tr_em


# ------------------------------------------------------------------------------------------------- utilidades
def _num(valor: float, casas: int, idioma: str) -> str:
    texto = f"{valor:.{casas}f}"
    return texto.replace(".", ",") if idioma == "pt_BR" else texto


def _lista(itens: list[str], idioma: str) -> str:
    itens = [str(i) for i in itens]
    if not itens:
        return ""
    if len(itens) == 1:
        return itens[0]
    return ", ".join(itens[:-1]) + tr_em(idioma, "rel.e") + itens[-1]


def _cabecalho(coluna, idioma: str) -> str:
    """Cabeçalho traduzido de uma coluna de resultado (o mesmo da interface)."""
    if isinstance(coluna, tuple):
        return " / ".join(map(str, coluna))
    nome = str(coluna)
    cat = CATALOGOS[idioma]
    if f"col.{nome}" in cat:
        return tr_em(idioma, f"col.{nome}")
    m = re.fullmatch(r"(.*?)[ _](\d+)", nome)
    if m and f"col.{m.group(1)}#" in cat:
        return tr_em(idioma, f"col.{m.group(1)}#", n=m.group(2))
    return nome


def tabela_publicacao(df: pd.DataFrame, idioma: str = "pt_BR", casas: int = 2) -> pd.DataFrame:
    """Tabela pronta para o texto: cabeçalhos traduzidos, `casas` decimais (p-valores com 3) e o separador decimal do
    idioma. Os valores viram texto."""
    idioma = idioma_de(idioma)
    saida = pd.DataFrame(index=df.index)
    for col in df.columns:
        serie = df[col]
        nome = str(col)
        n_casas = 3 if nome.startswith("p_") or nome.startswith("p ") or "p_permutacao" in nome else casas
        if pd.api.types.is_bool_dtype(serie):
            valores = serie.map(lambda v: "✓" if v else "")
        elif pd.api.types.is_integer_dtype(serie):
            valores = serie.map(lambda v: str(int(v)))
        elif pd.api.types.is_numeric_dtype(serie):
            valores = serie.map(lambda v: "" if pd.isna(v) else _num(float(v), n_casas, idioma))
        else:
            valores = serie.map(lambda v: "" if v is None or (isinstance(v, float) and np.isnan(v)) else str(v))
        saida[_cabecalho(col, idioma)] = valores
    return saida


# ------------------------------------------------------------------------------------------------- métodos
def _nome_correcao(modelo, idioma: str) -> str:
    return tr_em(idioma, f"rel.correcao.{modelo.correction_effective_}")


def texto_metodos(analise, idioma: str | None = None) -> list[str]:
    """Parágrafos do texto de métodos (cada um, uma frase ou duas)."""
    idioma = idioma_de(idioma or analise.idioma_figuras())
    a, m = analise, analise.modelo
    cfg = a.cfg
    t = []
    ativas = a.variaveis_por_papel("ativa")
    k_ativas = int(m.active_mask_.sum())
    passivas = len(m.passive_categories_)
    texto = tr_em(idioma, "rel.metodos.dados", n=m.n_individuals_, q=m.n_variables_, k=k_ativas)
    if passivas:
        texto += " " + tr_em(idioma, "rel.metodos.passivas", p=passivas)
    t.append(texto)
    politicas = {}
    for v in ativas:
        pol = a.projeto.variavel(v).get("faltantes", "raise")
        if pol != "raise" and v in m.variables_:
            politicas.setdefault(pol, []).append((cfg["variaveis"].get(v) or {}).get("nome") or v)
    if politicas:
        partes = [tr_em(idioma, f"rel.faltantes.{pol}", variaveis=_lista(vs, idioma)) for pol, vs in politicas.items()]
        t.append(tr_em(idioma, "rel.metodos.faltantes", texto="; ".join(partes)))
    if cfg.get("recodificacao"):
        t.append(tr_em(idioma, "rel.metodos.recodificacao", variaveis=_lista(sorted(cfg["recodificacao"]), idioma)))
    t.append(tr_em(idioma, "rel.metodos.acm", tipo=tr_em(idioma, "rel.tipo.especifica" if m.specific_ else
                                                        "rel.tipo.padrao"), versao=__version__))
    x, y = cfg["analise"]["plano"]
    pct = 100 * (m.explained_variance_ratio_[x] + m.explained_variance_ratio_[y])
    t.append(tr_em(idioma, "rel.metodos.inercia", correcao=_nome_correcao(m, idioma), x=x + 1, y=y + 1,
                   pct=_num(pct, 1, idioma)))
    t.append(tr_em(idioma, "rel.metodos.interpretacao", media=_num(100 / k_ativas, 2, idioma)))
    if a.cah is not None:
        c = cfg["classificacao"]
        k = a.cah.n_classes
        if c.get("k") and int(c["k"]) != a.cah.k_sugerido:
            porque = tr_em(idioma, "rel.cah.escolhido", ks=a.cah.k_sugerido)
        else:
            porque = tr_em(idioma, "rel.cah.salto")
        consol = tr_em(idioma, "rel.cah.consolidacao") if c.get("consolidar", True) else ""
        t.append(tr_em(idioma, "rel.metodos.cah", e=a.cah.n_eixos, consol=consol, k=k, porque=porque,
                       pct=_num(a.cah.pct_inercia_entre, 1, idioma)))
        if a.cah.mista:
            t.append(tr_em(idioma, "rel.metodos.cah_mista", g=len(a.cah.tamanhos_grupos)))
    sup = a.variaveis_por_papel("suplementar")
    if sup:
        nomes = [(cfg["variaveis"].get(v) or {}).get("nome") or v for v in sup]
        t.append(tr_em(idioma, "rel.metodos.sup", lista=_lista(nomes, idioma)))
    s = cfg["suplementares"]
    if a.sup_ponderados is not None:
        t.append(tr_em(idioma, "rel.metodos.ponderados", n=a.sup_ponderados.shape[0], n_perm=int(s["n_perm"]),
                       seed=int(s["seed"])))
    if a.individuos_sup is not None:
        t.append(tr_em(idioma, "rel.metodos.individuos_sup", n=len(a.individuos_sup)))
    if any(getattr(a, nome) is not None for nome in ("associacoes", "classe_x", "circularidade", "kruskal",
                                                    "correlacoes", "robustez")):
        tst = cfg["testes"]
        t.append(tr_em(idioma, "rel.metodos.testes", n_perm=int(tst["n_perm"]), seed=int(tst["seed"])))
    if a.robustez is not None:
        t.append(tr_em(idioma, "rel.metodos.robustez"))
    sha = (cfg["dados"].get("sha256") or "")[:12]
    t.append(tr_em(idioma, "rel.metodos.reproducao", sha=sha or "—"))
    return t


# ------------------------------------------------------------------------------------------------- leitura assistida
def leitura_eixos(analise, idioma: str | None = None, n_max: int = 6) -> list[str]:
    """Uma frase por eixo do plano: as categorias de contribuição acima da média de cada lado, e as variáveis que
    mais contribuem."""
    idioma = idioma_de(idioma or analise.idioma_figuras())
    m = analise.modelo
    plano = analise.cfg["analise"]["plano"]
    n = max(plano) + 1
    ativas = m.categories_[m.active_mask_]
    media = 100 / len(ativas)
    contr = m.column_contributions(n).loc[ativas]
    coords = m.column_coordinates(n).loc[ativas]
    rot = analise.projeto.rotulos()
    variaveis = m.variable_contributions(n)
    nomes_var = {v: (analise.cfg["variaveis"].get(v) or {}).get("nome") or v for v in variaveis.index}
    frases = []
    for eixo in plano:
        c = contr.iloc[:, eixo]
        acima = c[c > media].sort_values(ascending=False)
        lados = {}
        for lado, sinal in (("neg", -1), ("pos", 1)):
            cats = [k for k in acima.index if np.sign(coords.loc[k].iloc[eixo]) == sinal][:n_max]
            lados[lado] = _lista([rot.get(k, k) for k in cats], idioma)
        pct = _num(100 * m.explained_variance_ratio_[eixo], 1, idioma)
        if lados["neg"] and lados["pos"]:
            frase = tr_em(idioma, "rel.eixo.opoe", n=eixo + 1, pct=pct, neg=lados["neg"], pos=lados["pos"])
        elif lados["neg"] or lados["pos"]:
            lado = "neg" if lados["neg"] else "pos"
            frase = tr_em(idioma, f"rel.eixo.um_lado.{lado}", n=eixo + 1, pct=pct, cats=lados[lado])
        else:
            frase = tr_em(idioma, "rel.eixo.nenhuma", n=eixo + 1, pct=pct)
        col = variaveis.iloc[:, eixo].sort_values(ascending=False).head(3)
        top = [f"{nomes_var[v]} ({_num(val, 1, idioma)}%)" for v, val in col.items()]
        frase += " " + tr_em(idioma, "rel.eixo.variaveis", lista=_lista(top, idioma))
        frases.append(frase)
    return frases


def leitura_classes(analise, idioma: str | None = None, n_max: int = 5, limite: float = 2.0) -> list[str]:
    """Uma frase por classe: tamanho e as categorias sobrerrepresentadas (valor-teste ≥ `limite`)."""
    idioma = idioma_de(idioma or analise.idioma_figuras())
    if analise.classes is None:
        return []
    tabs = analise.tabelas_base()
    car = tabs.get("cah_caracterizacao")
    n_total = len(analise.classes)
    frases = []
    for c in sorted(analise.classes.unique()):
        nome = analise.nome_classe(c)
        n = int((analise.classes == c).sum())
        sub = car[(car["classe"] == nome) & (car["v_teste"] >= limite)].sort_values("v_teste", ascending=False)
        cats = [tr_em(idioma, "rel.classe.cat", cat=r["rotulo"], pct=_num(r["pct_na_classe"], 0, idioma),
                      geral=_num(r["pct_geral"], 0, idioma)) for _, r in sub.head(n_max).iterrows()]
        rotulo = nome if nome != str(c) else tr_em(idioma, "fig.classe", n=c)
        if cats:
            frases.append(tr_em(idioma, "rel.classe", nome=rotulo, n=n, pct=_num(100 * n / n_total, 0, idioma),
                                cats="; ".join(cats)))
        else:
            frases.append(tr_em(idioma, "rel.classe.nenhuma", nome=rotulo, n=n,
                                pct=_num(100 * n / n_total, 0, idioma)))
    return frases


def citacao(idioma: str = "pt_BR") -> str:
    return tr_em(idioma_de(idioma), "rel.citar", versao=__version__, ano=dt.date.today().year, url=__url__)


def texto_markdown(analise, idioma: str | None = None) -> str:
    """Métodos, leitura assistida e citação em Markdown (para colar num editor de texto)."""
    idioma = idioma_de(idioma or analise.idioma_figuras())
    partes = [f"## {tr_em(idioma, 'rel.sec.metodos')}", "", " ".join(texto_metodos(analise, idioma)), "",
              f"## {tr_em(idioma, 'rel.sec.leitura')}", "", f"*{tr_em(idioma, 'rel.rascunho')}*", ""]
    partes += [f"- {f}" for f in leitura_eixos(analise, idioma)]
    classes = leitura_classes(analise, idioma)
    if classes:
        partes += [""] + [f"- {f}" for f in classes]
    partes += ["", f"## {tr_em(idioma, 'rel.sec.citar')}", "", citacao(idioma), ""]
    return "\n".join(partes)


# ------------------------------------------------------------------------------------------------- HTML
_ESTILO = """
body { font-family: Georgia, 'DejaVu Serif', serif; max-width: 980px; margin: 2em auto; padding: 0 1em; color: #222;
       line-height: 1.45; }
h1 { font-size: 1.7em; } h2 { margin-top: 1.8em; border-bottom: 1px solid #ccc; padding-bottom: .2em; }
.nota { color: #666; font-style: italic; } figure { margin: 1.5em 0; text-align: center; }
figure img { max-width: 100%; } figcaption { color: #555; font-size: .95em; }
table { border-collapse: collapse; margin: .8em 0 1.6em; font-size: .9em; }
th, td { border-bottom: 1px solid #ddd; padding: .25em .6em; text-align: right; }
th:first-child, td:first-child { text-align: left; } thead th { border-bottom: 2px solid #444; }
caption { text-align: left; font-weight: bold; margin-bottom: .3em; }
"""


def _tabela_html(df: pd.DataFrame, titulo: str) -> str:
    tabela = df.to_html(escape=True, border=0, index=True)
    return tabela.replace(">", f"><caption>{html.escape(titulo)}</caption>", 1)  # logo depois de <table ...>


def nome_figura(analise, espec: dict, idioma: str) -> str:
    """Nome de uma figura (o mesmo das abas da interface)."""
    if espec.get("nome") or espec.get("titulo"):
        return str(espec.get("nome") or espec.get("titulo"))
    fid = espec["id"]
    if fid.startswith("destaque_classe_"):
        c = int(fid.rsplit("_", 1)[1])
        nome = analise.nome_classe(c)
        return tr_em(idioma, "ui.figura.destaque", nome=nome if nome != str(c) else tr_em(idioma, "fig.classe", n=c))
    chave = f"ui.figura.{fid}"
    return tr_em(idioma, chave) if chave in CATALOGOS[idioma] else fid


def _figura_png(fig) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150, bbox_inches="tight", facecolor="white")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def tabelas_relatorio(analise, idioma: str) -> list[tuple[str, pd.DataFrame]]:
    """As tabelas do relatório, já formatadas para publicação."""
    tabs = analise.tabelas_base()
    m = analise.modelo
    saida = []
    auto = tabs["autovalores"]
    corr = {"benzecri": "pct_benzecri", "greenacre": "pct_greenacre"}.get(m.correction_effective_, "pct_bruto")
    cols = ["autovalor", "pct_bruto"] + ([corr, f"{corr}_acum"] if corr != "pct_bruto" else ["pct_bruto_acum"])
    saida.append((tr_em(idioma, "rel.tab.autovalores"),
                  tabela_publicacao(auto[[c for c in cols if c in auto]].head(10), idioma, 3)))
    acima = tabs["acima_da_media"]
    saida.append((tr_em(idioma, "rel.tab.acima", media=_num(acima.attrs.get("media_contribuicao", 0), 2, idioma)),
                  tabela_publicacao(acima.drop(columns=["variavel"], errors="ignore").set_index("rotulo"), idioma)))
    saida.append((tr_em(idioma, "rel.tab.variaveis"), tabela_publicacao(tabs["variaveis"], idioma)))
    if "suplementares_categoricas" in tabs:
        sup = tabs["suplementares_categoricas"]
        cols = ["rotulo", "n"] + [c for c in sup.columns if str(c).startswith(("Dim ", "v.teste "))]
        saida.append((tr_em(idioma, "rel.tab.suplementares"),
                      tabela_publicacao(sup[[c for c in cols if c in sup]].set_index("rotulo"), idioma)))
    if "cah_caracterizacao" in tabs:
        car = tabs["cah_caracterizacao"]
        car = car[car["v_teste"] >= 2]
        cols = ["classe", "rotulo", "pct_na_classe", "pct_geral", "v_teste", "p_valor"]
        saida.append((tr_em(idioma, "rel.tab.classes"),
                      tabela_publicacao(car[cols].set_index("classe"), idioma)))
    return saida


def relatorio_html(analise, caminho, idioma: str | None = None, figuras: bool = True,
                   imagens: dict | None = None) -> Path:
    """Grava o relatório completo (métodos, leitura assistida, figuras, tabelas, reprodutibilidade) num HTML.

    Sem `imagens`, as figuras vão embutidas (PNG a 150 dpi): o arquivo é autônomo. Com `imagens` ({id da figura:
    caminho relativo ao HTML}), o relatório aponta para os arquivos já gravados (o que faz o Exportar tudo)."""
    idioma = idioma_de(idioma or analise.idioma_figuras())
    caminho = Path(caminho)
    e = html.escape
    partes = [f"<!DOCTYPE html><html lang=\"{'pt-BR' if idioma == 'pt_BR' else 'en'}\"><head><meta charset=\"utf-8\">",
              f"<title>{e(tr_em(idioma, 'rel.titulo'))}</title><style>{_ESTILO}</style></head><body>",
              f"<h1>{e(tr_em(idioma, 'rel.titulo'))}</h1>",
              f"<p class=\"nota\">{e(tr_em(idioma, 'rel.gerado', data=dt.date.today().isoformat(), versao=__version__))}"
              "</p>",
              f"<h2>{e(tr_em(idioma, 'rel.sec.metodos'))}</h2>",
              "<p>" + e(" ".join(texto_metodos(analise, idioma))) + "</p>",
              f"<h2>{e(tr_em(idioma, 'rel.sec.leitura'))}</h2>",
              f"<p class=\"nota\">{e(tr_em(idioma, 'rel.rascunho'))}</p>",
              "<ul>" + "".join(f"<li>{e(f)}</li>" for f in leitura_eixos(analise, idioma)) + "</ul>"]
    classes = leitura_classes(analise, idioma)
    if classes:
        partes.append("<ul>" + "".join(f"<li>{e(f)}</li>" for f in classes) + "</ul>")
    if figuras:
        partes.append(f"<h2>{e(tr_em(idioma, 'rel.sec.figuras'))}</h2>")
        for espec in analise.especificacoes_figuras():
            legenda = nome_figura(analise, espec, idioma)
            if imagens is not None:
                if espec["id"] not in imagens:
                    continue
                fonte = e(str(imagens[espec["id"]]).replace("\\", "/"))
            else:
                try:
                    fig = analise.figura(espec)
                except Exception:  # noqa: BLE001 - uma figura que não se aplica (associações sem teste) fica de fora
                    continue
                fonte = f"data:image/png;base64,{_figura_png(fig.fig)}"
            partes.append(f"<figure><img alt=\"{e(str(legenda))}\" src=\"{fonte}\">"
                          f"<figcaption>{e(str(legenda))}</figcaption></figure>")
    partes.append(f"<h2>{e(tr_em(idioma, 'rel.sec.tabelas'))}</h2>")
    for titulo, tab in tabelas_relatorio(analise, idioma):
        partes.append(_tabela_html(tab, titulo))
    partes.append(f"<h2>{e(tr_em(idioma, 'rel.sec.citar'))}</h2><p>{e(citacao(idioma))}</p>")
    partes.append("</body></html>")
    caminho.write_text("\n".join(partes), encoding="utf-8")
    return caminho
