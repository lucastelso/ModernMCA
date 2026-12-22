"""Mede a resposta da interface com o exemplo fictício (pesquisa de práticas culturais, 240 indivíduos).

    uv run python scripts/medir_desempenho.py            # cache de layouts vazio (pior caso)
    uv run python scripts/medir_desempenho.py --quente   # roda duas vezes; mede a segunda (layouts em cache)

Mede: abrir o projeto até a primeira figura aparecer e até os rótulos ficarem ajustados; mudar uma cor, o rótulo de
uma categoria e o número de classes; trocar de aba depois do pré-cálculo. "Maior trava" é o maior intervalo em que a
thread da interface ficou sem responder (um relógio de 10 ms mede os atrasos). Só usa dados fictícios.
"""
from __future__ import annotations

import argparse
import os
import sys
import tempfile
import time
import warnings
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--quente", action="store_true", help="mede com os layouts já em cache")
    args = parser.parse_args()
    warnings.simplefilter("ignore")
    from PySide6.QtCore import QCoreApplication, QElapsedTimer, QSettings, QTimer
    from PySide6.QtWidgets import QApplication

    app = QApplication(sys.argv)
    app.setOrganizationName("ModernMCA-medicao")
    pasta = Path(tempfile.mkdtemp(prefix="modernmca-medicao-"))
    QSettings.setDefaultFormat(QSettings.IniFormat)
    QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, str(pasta / "config"))
    from modernmca.app.janela import JanelaPrincipal
    from modernmca.i18n import definir_idioma
    from modernmca.viz import rotulos

    definir_idioma("pt_BR")
    rotulos.definir_pasta_cache(pasta / "cache")

    observados: list = []
    relogio = QElapsedTimer()
    relogio.start()
    batidas = {"ultima": 0, "maior": 0}

    def bater():
        agora = relogio.elapsed()
        batidas["maior"] = max(batidas["maior"], agora - batidas["ultima"] - 10)
        batidas["ultima"] = agora

    pulso = QTimer()
    pulso.setInterval(10)
    pulso.timeout.connect(bater)
    pulso.start()

    def esperar_ate(condicao, limite=120.0):
        inicio = time.perf_counter()
        while not condicao():
            QCoreApplication.processEvents()
            time.sleep(0.002)
            if time.perf_counter() - inicio > limite:
                raise TimeoutError
        return time.perf_counter() - inicio

    def rodada(janela):
        resultados = {}
        canvas_mostrou = observados
        batidas["ultima"], batidas["maior"] = relogio.elapsed(), 0
        canvas_mostrou.clear()
        inicio = time.perf_counter()
        janela.abrir_exemplo(pasta / "exemplo")
        esperar_ate(lambda: len(canvas_mostrou) >= 1)
        resultados["1ª figura visível"] = canvas_mostrou[0][0] - inicio
        esperar_ate(lambda: any(not p for _, p in canvas_mostrou))
        resultados["1ª figura com rótulos ajustados"] = next(t for t, p in canvas_mostrou if not p) - inicio
        resultados["maior trava ao abrir (s)"] = batidas["maior"] / 1000

        def medir(rotulo, mudar):
            canvas_mostrou.clear()
            batidas["ultima"], batidas["maior"] = relogio.elapsed(), 0
            t0 = time.perf_counter()
            mudar()
            janela.recalcular()
            esperar_ate(lambda: any(not p for _, p in canvas_mostrou))
            resultados[rotulo] = time.perf_counter() - t0
            resultados[f"maior trava: {rotulo} (s)"] = batidas["maior"] / 1000

        cats = janela.projeto.dados["categorias"]
        medir("mudar uma cor", lambda: cats.setdefault("Renda_alta", {}).update(cor="#aa0000"))
        medir("mudar o rótulo de uma categoria", lambda: cats.setdefault("Renda_alta", {}).update(rotulo="Renda alta*"))
        medir("mudar o número de classes", lambda: janela.projeto.dados["classificacao"].update(k=3))
        # pré-cálculo das outras abas e troca de aba
        esperar_ate(lambda: False if janela._timer_precalculo.isActive() else True)
        janela.esperar(120_000)
        QCoreApplication.processEvents()
        canvas_mostrou.clear()
        t0 = time.perf_counter()
        janela.abas_figuras.setCurrentIndex(1)
        esperar_ate(lambda: any(not p for _, p in canvas_mostrou))
        resultados["trocar de aba (depois do pré-cálculo)"] = time.perf_counter() - t0
        return resultados

    from modernmca.app.canvas import CanvasFigura

    observados.clear()
    canvas_mostrou = observados
    mostrar = CanvasFigura.mostrar

    def observar(self, figura):
        canvas_mostrou.append((time.perf_counter(), figura.pendente))
        return mostrar(self, figura)

    CanvasFigura.mostrar = observar
    janela = JanelaPrincipal()
    janela.confirmar_ao_fechar = False
    janela.resize(1400, 900)
    janela.show()
    resultados = rodada(janela)
    if args.quente:
        rotulos.limpar_cache()  # memória vazia; o disco continua, como ao reabrir o programa
        janela.modificado = False
        janela.close()
        janela = JanelaPrincipal()
        janela.confirmar_ao_fechar = False
        janela.resize(1400, 900)
        janela.show()
        resultados = rodada(janela)
    print(f"Exemplo fictício, {'cache de layouts em disco' if args.quente else 'cache vazio'}:")
    for nome, valor in resultados.items():
        print(f"  {nome:<52s} {valor:6.2f} s")
    janela.modificado = False
    janela.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
