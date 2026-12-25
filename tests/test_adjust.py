"""Label adjustment engine (`viz.adjust`): the positions must be identical, bit for bit, to adjustText 1.4.0's."""
from __future__ import annotations

import warnings

import numpy as np
import pytest

from modernmca.viz import adjust, style
from modernmca.viz import labels as labels_mod
from modernmca.viz.labels import PARAMS_CATEGORIES, PARAMS_INDIVIDUALS

adjustText = pytest.importorskip("adjustText")


def adjust_text_original(texts, x, y, ax, arrowprops=None, **params):
    """The installed adjustText, with the signature of `adjust.adjust_texts`."""
    _, patches = adjustText.adjust_text(texts, x=x, y=y, ax=ax, **({"arrowprops": arrowprops} if arrowprops else {}),
                                        **params)
    return list(patches or [])


def _scene(seed: int, engine):
    rng = np.random.default_rng(seed)
    n_txt, n_pts = int(rng.integers(1, 30)), int(rng.integers(0, 60))
    fig, ax = style.new_figure((8, 6))
    px, py = rng.normal(size=n_pts), rng.normal(size=n_pts)
    tx, ty = rng.normal(size=n_txt), rng.normal(size=n_txt)
    if seed % 4 == 0 and n_txt > 3:  # labels at the same point: goes through adjustText's random push
        tx[1], ty[1] = tx[0], ty[0]
    ax.scatter(px, py)
    ax.set_xlim(-3, 3)
    ax.set_ylim(-3, 3)
    texts = [ax.text(a, b, f"rótulo {i}" * (1 + i % 3)) for i, (a, b) in enumerate(zip(tx, ty))]
    params = dict(PARAMS_CATEGORIES if seed % 2 else PARAMS_INDIVIDUALS)
    arrows = params.pop("arrowprops")
    params["iter_lim"] = int(rng.integers(5, 300))
    patches = engine(texts, list(px) + list(tx), list(py) + list(ty), ax, arrowprops=arrows, **params)
    return np.array([t.get_position() for t in texts], dtype=float), [p.get_path().vertices.tolist() for p in patches]


@pytest.mark.parametrize("seed", range(24))
def test_random_scenes_identical(seed):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        pos_o, arrows_o = _scene(seed, adjust_text_original)
        pos_n, arrows_n = _scene(seed, adjust.adjust_texts)
    np.testing.assert_array_equal(pos_n, pos_o)
    assert len(arrows_n) == len(arrows_o)


def test_overlaps_equal_bioframe():
    from adjustText.arrops import overlap_intervals

    rng = np.random.default_rng(0)
    for k in range(800):
        n1, n2 = rng.integers(0, 40), rng.integers(0, 80)
        if k % 2:  # integer values: many ties between starts and ends
            s1, s2 = rng.integers(0, 20, n1).astype(float), rng.integers(0, 20, n2).astype(float)
            e1, e2 = s1 + rng.integers(0, 6, n1), s2 + rng.integers(0, 4, n2)
        else:
            s1, s2 = rng.random(n1) * 100, rng.random(n2) * 100
            e1, e2 = s1 + rng.random(n1) * 20, s2 + rng.random(n2) * 5
        expected = overlap_intervals(s1, e1, s2, e2)
        obtained = adjust._overlaps(s1, e1, s2, e2)
        assert obtained.dtype == expected.dtype and obtained.shape == expected.shape
        np.testing.assert_array_equal(obtained, expected)
        matrix = adjust._crosses(s1, e1, s2, e2)
        assert set(map(tuple, np.argwhere(matrix))) == set(map(tuple, expected))


def test_category_figure_identical_and_cycle_shortens_loop(monkeypatch):
    """On the fictitious example the loop enters a cycle: the engine stops computing and reaches the same final state."""
    from modernmca.analysis import Analysis
    from modernmca.example import example_path
    from modernmca.project import Project

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        a = Analysis(Project.load(example_path("pt_BR"))).run(statistical_tests=False)
        spec = a.figure_specs()[0]
        steps = []
        iterate = adjust._iterate
        monkeypatch.setattr(adjust, "_iterate", lambda *x, **k: steps.append(1) or iterate(*x, **k))
        labels_mod.clear_cache()
        new = a.figure(spec)
        monkeypatch.setattr(labels_mod, "adjust_texts", adjust_text_original)
        labels_mod.clear_cache()
        original = a.figure(spec)
    assert 0 < len(steps) < 3000
    assert {k: r.text.get_position() for k, r in new.labels.items()} == \
        {k: r.text.get_position() for k, r in original.labels.items()}
    assert len(new.ax.patches) == len(original.ax.patches)


def test_the_adjustment_can_be_stopped():
    """A program that no longer needs the figure stops the adjustment from `watch`, and nothing half done is stored."""
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    def new_axes():
        return FigureCanvasAgg(Figure()).figure.add_subplot()

    def labels_of(ax):
        return [labels_mod.Label(str(i), 0.1 * i, 0.1 * (i % 3), ax.text(0.1 * i, 0.1 * (i % 3), f"label {i}"))
                for i in range(12)]

    class Stop(Exception):
        pass

    steps = []

    def watch():
        steps.append(1)
        if len(steps) == 3:
            raise Stop

    labels_mod.clear_cache()
    folder = labels_mod.folder_cache()
    labels_mod.set_cache_folder(None)
    try:
        ax = new_axes()
        x, y = np.arange(12) * 0.1, np.arange(12) % 3 * 0.1
        with pytest.raises(Stop):
            labels_mod.place(ax, labels_of(ax), x, y, watch=watch)
        assert len(steps) == 3 and not labels_mod._cache_layout
        watched, alone = new_axes(), new_axes()
        one = labels_mod.place(watched, labels_of(watched), x, y, watch=lambda: None)
        labels_mod.clear_cache()
        two = labels_mod.place(alone, labels_of(alone), x, y)
        assert [r.text.get_position() for r in one.values()] == [r.text.get_position() for r in two.values()]
    finally:
        labels_mod.set_cache_folder(folder)
