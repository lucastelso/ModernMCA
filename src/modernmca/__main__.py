"""`python -m modernmca` e o executável dos pacotes: sem argumentos (ou com um arquivo) abre a interface; com um
comando (`gerar`) ou uma opção (`--selftest`, `--version`, `--help`), roda a linha de comando."""
from __future__ import annotations

import sys


def eh_linha_de_comando(args: list[str]) -> bool:
    return bool(args) and (args[0] == "gerar" or args[0].startswith("-"))


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if eh_linha_de_comando(args):
        from .cli import main as cli

        return cli(args)
    from .app.main import main as interface

    return interface([sys.argv[0], *args])


if __name__ == "__main__":
    import multiprocessing

    multiprocessing.freeze_support()
    sys.exit(main())
