"""Motor do ajuste dos rótulos (`viz.ajuste`): as posições têm de ser idênticas, bit a bit, às do adjustText 1.4.0."""
from __future__ import annotations

import warnings

import numpy as np
import pytest

from modernmca.viz import ajuste, estilo
from modernmca.viz import rotulos as mod_rotulos
from modernmca.viz.rotulos import PARAMS_CATEGORIAS, PARAMS_INDIVIDUOS

adjustText = pytest.importorskip("adjustText")


def adjust_text_original(textos, x, y, ax, arrowprops=None, **params):
    """O adjustText instalado, com a assinatura de `ajuste.ajustar_textos`."""
    _, patches = adjustText.adjust_text(textos, x=x, y=y, ax=ax, **({"arrowprops": arrowprops} if arrowprops else {}),
                                        **params)
    return list(patches or [])


def _cena(seed: int, motor):
    rng = np.random.default_rng(seed)
    n_txt, n_pts = int(rng.integers(1, 30)), int(rng.integers(0, 60))
    fig, ax = estilo.nova_figura((8, 6))
    px, py = rng.normal(size=n_pts), rng.normal(size=n_pts)
    tx, ty = rng.normal(size=n_txt), rng.normal(size=n_txt)
    if seed % 4 == 0 and n_txt > 3:  # rótulos no mesmo ponto: passa pelo empurrão aleatório do adjustText
        tx[1], ty[1] = tx[0], ty[0]
    ax.scatter(px, py)
    ax.set_xlim(-3, 3)
    ax.set_ylim(-3, 3)
    textos = [ax.text(a, b, f"rótulo {i}" * (1 + i % 3)) for i, (a, b) in enumerate(zip(tx, ty))]
    params = dict(PARAMS_CATEGORIAS if seed % 2 else PARAMS_INDIVIDUOS)
    setas = params.pop("arrowprops")
    params["iter_lim"] = int(rng.integers(5, 300))
    patches = motor(textos, list(px) + list(tx), list(py) + list(ty), ax, arrowprops=setas, **params)
    return np.array([t.get_position() for t in textos], dtype=float), [p.get_path().vertices.tolist() for p in patches]


@pytest.mark.parametrize("seed", range(24))
def test_cenas_aleatorias_identicas(seed):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        pos_o, setas_o = _cena(seed, adjust_text_original)
        pos_n, setas_n = _cena(seed, ajuste.ajustar_textos)
    np.testing.assert_array_equal(pos_n, pos_o)
    assert len(setas_n) == len(setas_o)


def test_sobreposicoes_iguais_as_do_bioframe():
    from adjustText.arrops import overlap_intervals

    rng = np.random.default_rng(0)
    for k in range(800):
        n1, n2 = rng.integers(0, 40), rng.integers(0, 80)
        if k % 2:  # valores inteiros: muitos empates de início e fim
            s1, s2 = rng.integers(0, 20, n1).astype(float), rng.integers(0, 20, n2).astype(float)
            e1, e2 = s1 + rng.integers(0, 6, n1), s2 + rng.integers(0, 4, n2)
        else:
            s1, s2 = rng.random(n1) * 100, rng.random(n2) * 100
            e1, e2 = s1 + rng.random(n1) * 20, s2 + rng.random(n2) * 5
        esperado = overlap_intervals(s1, e1, s2, e2)
        obtido = ajuste._sobreposicoes(s1, e1, s2, e2)
        assert obtido.dtype == esperado.dtype and obtido.shape == esperado.shape
        np.testing.assert_array_equal(obtido, esperado)
        matriz = ajuste._cruza(s1, e1, s2, e2)
        assert set(map(tuple, np.argwhere(matriz))) == set(map(tuple, esperado))


def test_figura_de_categorias_identica_e_ciclo_encurta_o_laco(monkeypatch):
    """No exemplo fictício o laço entra num ciclo: o motor para de calcular e chega ao mesmo estado final."""
    from modernmca.analise import Analise
    from modernmca.exemplo import caminho_exemplo
    from modernmca.projeto import Projeto

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        a = Analise(Projeto.carregar(caminho_exemplo("pt_BR"))).executar(testes_estatisticos=False)
        espec = a.especificacoes_figuras()[0]
        passos = []
        iterar = ajuste._iterar
        monkeypatch.setattr(ajuste, "_iterar", lambda *x, **k: passos.append(1) or iterar(*x, **k))
        mod_rotulos.limpar_cache()
        nova = a.figura(espec)
        monkeypatch.setattr(mod_rotulos, "ajustar_textos", adjust_text_original)
        mod_rotulos.limpar_cache()
        original = a.figura(espec)
    assert 0 < len(passos) < 3000
    assert {k: r.texto.get_position() for k, r in nova.rotulos.items()} == \
        {k: r.texto.get_position() for k, r in original.rotulos.items()}
    assert len(nova.ax.patches) == len(original.ax.patches)
