"""Command line: `modernmca generate project.acm.json --output folder/` and `modernmca --selftest`.

The Portuguese spellings of 0.3.x (`gerar`, `--saida`, `--formatos`, `--sem-testes`, `--sem-html`, `--correcao`,
`--idioma`, `bruta`) are still accepted as hidden aliases.
"""
from __future__ import annotations

import argparse
import sys
import tempfile
import warnings
from pathlib import Path

from . import __version__
from .i18n import set_language, tr

# 0.3.x spellings, translated before parsing (so they work without showing up in the help)
OLD_ARGUMENTS = {"gerar": "generate", "--saida": "--output", "--formatos": "--formats", "--sem-testes": "--no-tests",
                 "--sem-html": "--no-html", "--correcao": "--correction", "--idioma": "--language"}


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="modernmca", description=tr("cli.description"))
    p.add_argument("--version", action="version", version=f"modernmca {__version__}")
    p.add_argument("--selftest", action="store_true", help=tr("cli.selftest"))
    p.add_argument("--language", help=tr("cli.language"))
    sub = p.add_subparsers(dest="command")
    g = sub.add_parser("generate", help=tr("cli.generate"))
    g.add_argument("project", help=tr("cli.project"))
    g.add_argument("--output", required=True, help=tr("cli.output"))
    g.add_argument("--formats", default="png,svg,pdf", help=tr("cli.formats"))
    g.add_argument("--no-tests", action="store_true", help=tr("cli.no_tests"))
    g.add_argument("--no-html", action="store_true", help=tr("cli.no_html"))
    g.add_argument("--correction", choices=["raw", "benzecri", "greenacre"], help=tr("cli.correction"))
    return p


def generate(project_path, output, formats=("png", "svg", "pdf"), tests: bool = True, html: bool = True,
             language: str | None = None, quiet: bool = False, correction: str | None = None) -> list[Path]:
    from .analysis import Analysis
    from .export import export_everything
    from .project import Project

    project = Project.load(project_path)
    if language:
        project.data["figures"]["language"] = project.data["figures"].get("language") or language
    if correction:
        project.data["analysis"]["correction"] = "none" if correction == "raw" else correction

    def progress(stage, done, total):
        if not quiet and total and (done == total or done == 0):
            print(tr("cli.stage", stage=stage, done=done, total=total), file=sys.stderr)

    analysis = Analysis(project).run(statistical_tests=None if tests else False, progress=progress)
    files = export_everything(analysis, output, formats=formats, html=html, progress=progress)
    if not quiet:
        for warning in project.warnings + analysis.warnings:
            print(tr("cli.warning", warning=str(warning)), file=sys.stderr)
    return files


def selftest() -> str:
    """Runs the synthetic example end to end (MCA, clustering, tests, figures, export) and checks the result."""
    import numpy as np

    from .analysis import Analysis
    from .example import example_data
    from .export import export_everything
    from .project import Project

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        X = example_data()
        X.to_csv(tmp / "example.csv")
        project = Project({"tests": {"n_perm": 199}, "supplementary": {"n_perm": 199},
                           "figures": {"adjust_labels": False}})
        project.set_data(tmp / "example.csv")
        project.data["variables"]["Midia"] = {"role": "supplementary"}
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            analysis = Analysis(project).run()
            m = analysis.model
            J, Q = len(m.categories_), m.n_variables_
            assert abs(m.eigenvalues_raw_.sum() - (J - Q) / Q) < 1e-9, "sum of the eigenvalues"
            assert np.allclose(m.column_contributions(m.n_dims_).sum(axis=0), 100), "contributions"
            files = export_everything(analysis, tmp / "output", formats=("png",))
        missing = [a for a in files if not a.exists() or a.stat().st_size == 0]
        assert not missing, f"empty files: {missing}"
        return f"{len(files)} files, λ1 = {m.eigenvalues_raw_[0]:.4f}, k = {analysis.hac.n_clusters}"


def _safe_output():
    """Consoles that are not UTF-8 (cp1252 on Windows) do not abort on λ, χ² or accents: what does not fit becomes '?'."""
    for flow in (sys.stdout, sys.stderr):
        try:
            flow.reconfigure(errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


def main(argv=None) -> int:
    _safe_output()
    argv = [OLD_ARGUMENTS.get(a, a) for a in (sys.argv[1:] if argv is None else argv)]
    argv = ["raw" if a == "bruta" and i and argv[i - 1] == "--correction" else a for i, a in enumerate(argv)]
    if "--language" in argv and argv.index("--language") + 1 < len(argv):  # before the parser: its help is translated
        set_language(argv[argv.index("--language") + 1])
    args = _parser().parse_args(argv)
    if args.selftest:
        try:
            print(tr("cli.selftest_ok", details=selftest()))
            return 0
        except Exception as error:  # noqa: BLE001 - the selftest reports any failure
            print(tr("cli.selftest_failed", error=repr(error)), file=sys.stderr)
            return 1
    if args.command == "generate":
        try:
            files = generate(args.project, args.output, tuple(f.strip() for f in args.formats.split(",") if f.strip()),
                             tests=not args.no_tests, html=not args.no_html, language=args.language,
                             correction=args.correction)
        except ValueError as error:
            print(tr("cli.error", error=str(error)), file=sys.stderr)
            return 2
        print(tr("cli.generated", n=len(files), folder=args.output))
        return 0
    _parser().print_help()
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
