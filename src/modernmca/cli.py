"""Linha de comando: `modernmca gerar projeto.acm.json --saida pasta/` e `modernmca --selftest`."""
from __future__ import annotations

import argparse
import sys
import tempfile
import warnings
from pathlib import Path

from . import __version__
from .i18n import definir_idioma, tr


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="modernmca", description=tr("cli.descricao"))
    p.add_argument("--version", action="version", version=f"modernmca {__version__}")
    p.add_argument("--selftest", action="store_true", help=tr("cli.selftest"))
    p.add_argument("--idioma", help=tr("cli.idioma"))
    sub = p.add_subparsers(dest="comando")
    g = sub.add_parser("gerar", help=tr("cli.gerar"))
    g.add_argument("projeto", help=tr("cli.projeto"))
    g.add_argument("--saida", required=True, help=tr("cli.saida"))
    g.add_argument("--formatos", default="png,svg,pdf", help=tr("cli.formatos"))
    g.add_argument("--sem-testes", action="store_true", help=tr("cli.sem_testes"))
    g.add_argument("--sem-html", action="store_true")
    g.add_argument("--correcao", choices=["bruta", "benzecri", "greenacre"], help=tr("cli.correcao"))
    return p


def gerar(caminho_projeto, saida, formatos=("png", "svg", "pdf"), testes: bool = True, html: bool = True,
          idioma: str | None = None, silencioso: bool = False, correcao: str | None = None) -> list[Path]:
    from .analise import Analise
    from .exportar import exportar_tudo
    from .projeto import Projeto

    projeto = Projeto.carregar(caminho_projeto)
    if idioma:
        projeto.dados["figuras"]["idioma"] = projeto.dados["figuras"].get("idioma") or idioma
    if correcao:
        projeto.dados["analise"]["correcao"] = "none" if correcao == "bruta" else correcao

    def progresso(etapa, feito, total):
        if not silencioso and total and (feito == total or feito == 0):
            print(tr("cli.etapa", etapa=etapa, feito=feito, total=total), file=sys.stderr)

    analise = Analise(projeto).executar(testes_estatisticos=None if testes else False, progresso=progresso)
    arquivos = exportar_tudo(analise, saida, formatos=formatos, html=html, progresso=progresso)
    if not silencioso:
        for aviso in projeto.avisos + analise.avisos:
            print(tr("cli.aviso", aviso=str(aviso)), file=sys.stderr)
    return arquivos


def selftest() -> str:
    """Roda o exemplo sintético de ponta a ponta (ACM, CAH, testes, figuras, exportação) e confere o resultado."""
    import numpy as np

    from .analise import Analise
    from .exemplo import dados_exemplo
    from .exportar import exportar_tudo
    from .projeto import Projeto

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        X = dados_exemplo()
        X.to_csv(tmp / "exemplo.csv")
        projeto = Projeto({"testes": {"n_perm": 199}, "suplementares": {"n_perm": 199},
                           "figuras": {"ajustar_rotulos": False}})
        projeto.definir_dados(tmp / "exemplo.csv")
        projeto.dados["variaveis"]["Midia"] = {"papel": "suplementar"}
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            analise = Analise(projeto).executar()
            m = analise.modelo
            J, Q = len(m.categories_), m.n_variables_
            assert abs(m.eigenvalues_raw_.sum() - (J - Q) / Q) < 1e-9, "soma dos autovalores"
            assert np.allclose(m.column_contributions(m.n_dims_).sum(axis=0), 100), "contribuições"
            arquivos = exportar_tudo(analise, tmp / "saida", formatos=("png",))
        faltam = [a for a in arquivos if not a.exists() or a.stat().st_size == 0]
        assert not faltam, f"arquivos vazios: {faltam}"
        return f"{len(arquivos)} arquivos, λ1 = {m.eigenvalues_raw_[0]:.4f}, k = {analise.cah.n_classes}"


def _saida_segura():
    """Consoles que não são UTF-8 (cp1252 no Windows) não abortam com λ, χ² ou acentos: o que não couber vira '?'."""
    for fluxo in (sys.stdout, sys.stderr):
        try:
            fluxo.reconfigure(errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


def main(argv=None) -> int:
    _saida_segura()
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--idioma" in argv:
        i = argv.index("--idioma")
        if i + 1 < len(argv):
            definir_idioma(argv[i + 1])
    args = _parser().parse_args(argv)
    if args.selftest:
        try:
            print(tr("cli.selftest_ok", detalhes=selftest()))
            return 0
        except Exception as erro:  # noqa: BLE001 - o selftest relata qualquer falha
            print(tr("cli.selftest_falhou", erro=repr(erro)), file=sys.stderr)
            return 1
    if args.comando == "gerar":
        try:
            arquivos = gerar(args.projeto, args.saida, tuple(f.strip() for f in args.formatos.split(",") if f.strip()),
                             testes=not args.sem_testes, html=not args.sem_html, idioma=args.idioma,
                             correcao=args.correcao)
        except ValueError as erro:
            print(tr("cli.erro", erro=str(erro)), file=sys.stderr)
            return 2
        print(tr("cli.gerado", n=len(arquivos), pasta=args.saida))
        return 0
    _parser().print_help()
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
