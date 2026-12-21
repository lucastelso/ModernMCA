"""Corpo do Release no GitHub, em inglês e em português, a partir dos dois changelogs.

    python packaging/notas_release.py 0.2.0 > notas.md

Para cada idioma: a seção da versão no changelog (`CHANGELOG.md`, `CHANGELOG.pt-BR.md`) e as instruções de download
(`notas_release.en.md`, `notas_release.pt-BR.md`). Sai com erro se a versão não tiver seção em algum dos changelogs:
todo release sai nos dois idiomas. Só biblioteca padrão (roda no job de publicação sem instalar nada).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
IDIOMAS = (("English", "CHANGELOG.md", "notas_release.en.md"),
           ("Português", "CHANGELOG.pt-BR.md", "notas_release.pt-BR.md"))


def versoes(texto: str) -> list[str]:
    """As versões com seção (`## [x.y.z] - data`), na ordem do arquivo."""
    return re.findall(r"^## \[?(\d[^\]\s]*)\]?", texto, re.M)


def secao(texto: str, versao: str) -> str:
    """O conteúdo da seção da versão, sem o título; vazio se ela não existir."""
    titulo = re.search(rf"^## \[?{re.escape(versao)}\]?(?:\s.*)?$", texto, re.M)
    if titulo is None:
        return ""
    resto = texto[titulo.end():]
    fim = re.search(r"^## ", resto, re.M)
    return (resto[:fim.start()] if fim else resto).strip()


def notas(versao: str) -> str:
    partes = []
    for idioma, changelog, download in IDIOMAS:
        corpo = secao((RAIZ / changelog).read_text(encoding="utf-8"), versao)
        if not corpo:
            raise SystemExit(f"{changelog}: falta a seção da versão {versao}")
        instrucoes = (RAIZ / "packaging" / download).read_text(encoding="utf-8").strip()
        partes.append(f"## {idioma}\n\n{corpo}\n\n{instrucoes}")
    return "\n\n---\n\n".join(partes) + "\n"


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("uso: python packaging/notas_release.py <versão>")
    sys.stdout.write(notas(sys.argv[1].removeprefix("v")))
