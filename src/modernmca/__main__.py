"""`python -m modernmca` and the executable of the packages: without arguments (or with a file) it opens the GUI; with
a command (`generate`) or an option (`--selftest`, `--version`, `--help`), it runs the command line."""
from __future__ import annotations

import sys


def is_command_line(args: list[str]) -> bool:
    return bool(args) and (args[0] == "generate" or args[0].startswith("-"))


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if is_command_line(args):
        from .cli import main as cli

        return cli(args)
    from .app.main import main as interface

    return interface([sys.argv[0], *args])


if __name__ == "__main__":
    import multiprocessing

    multiprocessing.freeze_support()
    sys.exit(main())
