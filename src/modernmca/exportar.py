"""Exportar tudo: figuras (PNG 300 dpi, SVG, PDF), tabelas (CSV e um XLSX com uma aba por tabela), mapa
interativo (HTML), relatório (HTML com métodos, leitura assistida, figuras e tabelas formatadas), o texto de métodos
em Markdown e o projeto (.acm.json)."""
from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pandas as pd

from .viz.estilo import DPI


def salvar_figura(fig, pasta: Path, nome: str, formatos=("png", "svg", "pdf")) -> list[Path]:
    caminhos = []
    for fmt in formatos:
        caminho = pasta / f"{nome}.{fmt}"
        fig.savefig(caminho, dpi=DPI, bbox_inches="tight", facecolor="white")
        caminhos.append(caminho)
    return caminhos


def _nome_aba(nome: str, usados: set) -> str:
    base = nome[:31]
    aba, i = base, 2
    while aba in usados:
        aba = f"{base[:28]}_{i}"
        i += 1
    usados.add(aba)
    return aba


def gravar_xlsx(tabs: dict[str, pd.DataFrame], caminho: Path) -> Path:
    """Uma aba por tabela. Na tabela das categorias acima da média, as contribuições acima de 100/K vão em negrito,
    com a nota '100/K = x' embaixo."""
    from openpyxl.styles import Font

    usados: set = set()
    with pd.ExcelWriter(caminho, engine="openpyxl") as xl:
        for nome, tab in tabs.items():
            aba = _nome_aba(nome, usados)
            tab.to_excel(xl, sheet_name=aba)
            if nome == "acima_da_media" and "media_contribuicao" in tab.attrs:
                ws = xl.sheets[aba]
                media = tab.attrs["media_contribuicao"]
                deslocamento = tab.index.nlevels
                for j, col in enumerate(tab.columns):
                    if not str(col).startswith("Contr"):
                        continue
                    for i, valor in enumerate(tab[col]):
                        if pd.notna(valor) and valor > media:
                            ws.cell(row=i + 2, column=j + 1 + deslocamento).font = Font(bold=True)
                ws.cell(row=len(tab) + 3, column=1, value=f"100/K = {media:.2f}")
    return caminho


def exportar_tudo(analise, pasta, formatos=("png", "svg", "pdf"), html: bool = True,
                  progresso: Callable[[str, int, int], None] | None = None) -> list[Path]:
    """Grava tudo o que a análise produz em `pasta` e devolve a lista de arquivos."""
    pasta = Path(pasta)
    (pasta / "figuras").mkdir(parents=True, exist_ok=True)
    (pasta / "tabelas").mkdir(parents=True, exist_ok=True)
    arquivos: list[Path] = []
    especs = analise.especificacoes_figuras()
    imagens = {}
    for i, espec in enumerate(especs):
        if progresso:
            progresso("figuras", i, len(especs))
        fig = analise.figura(espec).fig
        salvos = salvar_figura(fig, pasta / "figuras", espec["id"], formatos)
        arquivos += salvos
        imagens.update({espec["id"]: f"figuras/{c.name}" for c in salvos if c.suffix in (".png", ".svg")})
    tabs = analise.tabelas()
    for nome, tab in tabs.items():
        caminho = pasta / "tabelas" / f"{nome}.csv"
        tab.to_csv(caminho)
        arquivos.append(caminho)
    arquivos.append(gravar_xlsx(tabs, pasta / "tabelas.xlsx"))
    from . import relatorio

    caminho_md = pasta / "metodos.md"
    caminho_md.write_text(relatorio.texto_markdown(analise), encoding="utf-8")
    arquivos.append(caminho_md)
    if html:
        from .viz.interativo import salvar_html

        arquivos.append(salvar_html(analise.mapa_interativo(), pasta / "mapa_interativo.html"))
        arquivos.append(relatorio.relatorio_html(analise, pasta / "relatorio.html",
                                                 imagens=imagens if imagens else None))
    arquivos.append(analise.projeto.__class__(analise.projeto.dados, analise.projeto.caminho)
                    .salvar(pasta / "projeto.acm.json"))
    if progresso:
        progresso("figuras", len(especs), len(especs))
    return arquivos
