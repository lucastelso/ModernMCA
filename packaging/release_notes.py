"""Body of the GitHub Release, in every language, from the changelogs.

    python packaging/release_notes.py 0.2.0 > notes.md

For each language: the version's section of its changelog (`CHANGELOG.md`, `CHANGELOG.fr.md`, `CHANGELOG.pt-BR.md`)
and the download instructions (`release_notes.en.md`, `release_notes.fr.md`, `release_notes.pt-BR.md`). Exits with an error if the version has no section in
one of the changelogs: every release comes out in every language. Standard library only (it runs in the publishing
job without installing anything).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = (("English", "CHANGELOG.md", "release_notes.en.md"),
             ("Français", "CHANGELOG.fr.md", "release_notes.fr.md"),
             ("Português", "CHANGELOG.pt-BR.md", "release_notes.pt-BR.md"))


def versions(text: str) -> list[str]:
    """The versions with a section (`## [x.y.z] - date`), in file order."""
    return re.findall(r"^## \[?(\d[^\]\s]*)\]?", text, re.M)


def section(text: str, version: str) -> str:
    """The content of the version's section, without its title; empty if there is none."""
    title = re.search(rf"^## \[?{re.escape(version)}\]?(?:\s.*)?$", text, re.M)
    if title is None:
        return ""
    rest = text[title.end():]
    end = re.search(r"^## ", rest, re.M)
    return (rest[:end.start()] if end else rest).strip()


def notes(version: str) -> str:
    parts = []
    for language, changelog, download in LANGUAGES:
        body = section((ROOT / changelog).read_text(encoding="utf-8"), version)
        if not body:
            raise SystemExit(f"{changelog}: the section of version {version} is missing")
        instructions = (ROOT / "packaging" / download).read_text(encoding="utf-8").strip()
        parts.append(f"## {language}\n\n{body}\n\n{instructions}")
    return "\n\n---\n\n".join(parts) + "\n"


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python packaging/release_notes.py <version>")
    sys.stdout.write(notes(sys.argv[1].removeprefix("v")))
