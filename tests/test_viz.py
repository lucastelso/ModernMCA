"""Figures: style, markers, label criteria, opaque legend, manual offsets and the interactive map."""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
import pytest

from modernmca import ModernMCA
from modernmca.viz import labels as labels_mod
from modernmca.viz import markers, style
from modernmca.viz.categories import cloud_categories, highlighted_categories
from modernmca.viz.contours import cluster_contour
from modernmca.viz.individuals import cloud_individuals
from modernmca.viz.labels import current_offset


@pytest.fixture(scope="module")
def m():
    from modernmca.example import example_data

    return ModernMCA(n_components=3).fit(example_data())


def test_marker_catalog():
    assert len(markers.CATALOG) >= 30
    assert markers.marker("D_hollow") == ("D", True)
    styles = markers.styles_by_group(["b", "a", "c"])
    assert styles["a"]["marker"] == "s" and styles["b"]["marker"] == "^"  # alphabetical order of the groups


def test_grey_preset_tells_many_groups_apart():
    """More groups than shapes: the same pairs come back hollow, and the labels are written in a dark grey."""
    styles = markers.styles_by_group([f"g{i:02d}" for i in range(12)], "gray")
    assert len({(s["marker"], s["color"]) for s in styles.values()}) == 12
    assert styles["g00"]["marker"] == "o" and styles["g06"]["marker"] == "o_hollow"
    assert {s["text"] for s in styles.values()} == {"#1F1F1F"}
    assert all(s["text"] == s["color"] for s in markers.styles_by_group("abc").values())


def test_labels_follow_the_text_size_and_the_chosen_colour(m):
    cat = sorted(highlighted_categories(m))[0]
    own = {cat: {"color": "#aa0000"}}
    fig = cloud_categories(m, preset="gray", category_styles=own, font_size=18, adjust=False)
    text = fig.labels[cat].text
    assert text.get_color() == "#aa0000" and text.get_fontsize() == 15
    assert cloud_categories(m, adjust=False).labels[cat].text.get_fontsize() == 10


def test_more_clusters_than_shapes(m):
    clusters = pd.Series(np.arange(m.n_individuals_) % 8 + 1, index=m.row_index_)
    fig = cloud_individuals(m, clusters=clusters, labels=False)
    first, seventh = fig.points[0][0], fig.points[6][0]
    assert len(fig.points) == 8 and len(first.get_facecolor()) and not len(seventh.get_facecolor())


def test_formatter_and_axis_label(m):
    assert style.formatter("pt_BR")(-0.5, None) == "-0,5"
    assert style.formatter("en")(1.25, None) == "1.25"
    assert style.formatter("pt_BR")(0, None) == "0"
    assert "inércia corrigida" in style.axis_label(m, 0, "pt_BR")
    assert "adjusted inertia" in style.axis_label(m, 0, "en")
    pct = style.decimal(100 * m.explained_variance_ratio_[0], 1, "pt_BR")
    assert f"({pct}%" in style.axis_label(m, 0, "pt_BR")
    from modernmca.example import example_data

    raw = ModernMCA(correction="none").fit(example_data())
    assert "da inércia)" in style.axis_label(raw, 0, "pt_BR")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        specific = ModernMCA(passive_categories=["Escola_pos"]).fit(example_data())
    assert "taxa modificada" in style.axis_label(specific, 0, "pt_BR")


@pytest.mark.parametrize("criterion,value", [("contrib_axes", None), ("contrib_plane", None), ("cos2", 0.3),
                                            ("vtest", 2), ("top_n", 5), ("all", None), ("none", None)])
def test_criteria(m, criterion, value):
    sel = highlighted_categories(m, (0, 1), criterion, value)
    if criterion == "all":
        assert sel == set(m.categories_)
    elif criterion == "none":
        assert sel == set()
    elif criterion == "top_n":
        assert len(sel) == 5
    elif criterion == "contrib_axes":
        mean = 100 / len(m.categories_)
        c = m.column_contributions(2)
        assert sel == set(c.index[(c["Ctr 1"] > mean) | (c["Ctr 2"] > mean)])


def test_opaque_legend_and_labels(m):
    fig = cloud_categories(m, (0, 1), labels={"Renda_alta": "Renda: alta"}, adjust=False)
    legend = fig.ax.get_legend()
    assert all(h.get_alpha() in (None, 1) for h in legend.legend_handles)
    highlighted = highlighted_categories(m)
    assert set(fig.labels) == highlighted
    if "Renda_alta" in fig.labels:
        assert fig.labels["Renda_alta"].text.get_text() == "Renda: alta"


def test_hide_and_force(m):
    below = sorted(set(m.categories_) - highlighted_categories(m))
    fig = cloud_categories(m, below="hide", force={below[0]: "show"}, adjust=False)
    assert below[0] in fig.labels
    n_points = sum(len(c.get_offsets()) for c in fig.ax.collections)
    assert n_points == len(highlighted_categories(m)) + 1


def test_manual_offset_is_not_readjusted(m):
    cat = sorted(highlighted_categories(m))[0]
    fig = cloud_categories(m, offsets={cat: (0.2, -0.1)}, adjust=True)
    assert current_offset(fig.labels[cat]) == pytest.approx((0.2, -0.1))


def _pixels(fig):
    fig.fig.canvas.draw()
    return np.asarray(fig.fig.canvas.buffer_rgba()).copy()


def test_cached_label_layout_gives_same_figure(m, monkeypatch):
    labels_mod.clear_cache()
    calls = []
    original = labels_mod.adjust_texts
    monkeypatch.setattr(labels_mod, "adjust_texts", lambda *a, **k: calls.append(1) or original(*a, **k))
    computed = cloud_categories(m, adjust=True)
    stored = cloud_categories(m, adjust=True)
    assert len(calls) == 1
    assert {k: r.text.get_position() for k, r in computed.labels.items()} == \
        {k: r.text.get_position() for k, r in stored.labels.items()}
    assert len(computed.ax.patches) == len(stored.ax.patches)
    np.testing.assert_array_equal(_pixels(computed), _pixels(stored))


def test_dragging_one_label_does_not_move_others(m):
    before = cloud_categories(m, adjust=True)
    cat = sorted(before.labels)[0]
    after = cloud_categories(m, offsets={cat: (0.3, 0.2)}, adjust=True)
    for k, r in before.labels.items():
        if k != cat:
            assert after.labels[k].text.get_position() == r.text.get_position()
    assert current_offset(after.labels[cat]) == pytest.approx((0.3, 0.2))
    assert after.labels[cat].text.get_horizontalalignment() == "center"  # where it was dropped, like the others


def test_supplementary_and_individuals_in_background(m):
    from modernmca.example import example_data

    sup = m.project_supplementary_categorical(example_data()[["Midia"]], n=2).assign(label="S")
    fig = cloud_categories(m, supplementary=sup, show_individuals=True, adjust=False, language="en")
    assert any(k.startswith("sup:") for k in fig.labels)
    assert any(k.startswith("ind:") for k in fig.labels)
    assert fig.ax.get_legend().get_title().get_text() == "Variables"


def test_cloud_of_individuals(m):
    clusters = m.hierarchical_clustering(3, n_axes=2, consolidate=True)
    fig = cloud_individuals(m, clusters=clusters, cluster_names={1: "Um"}, contours=True, adjust=False)
    texts = [t.get_text() for t in fig.ax.get_legend().get_texts()]
    assert texts[0] == "Um" and texts[1] == "Classe 2"
    focus = cloud_individuals(m, clusters=clusters, highlight=2, limits=((-2, 2), (-2, 2)), adjust=False)
    assert focus.ax.get_xlim() == (-2, 2)


def test_single_label_for_coincident_points():
    X = pd.DataFrame({"a": ["x", "x", "y", "y", "z"], "b": ["p", "p", "q", "p", "q"], "c": ["u", "u", "v", "v", "u"]},
                     index=list("ABCDE"))
    fig = cloud_individuals(ModernMCA().fit(X), adjust=False)
    texts = {r.text.get_text() for r in fig.labels.values()}
    assert "A / B" in texts


def test_labels_off_above_200():
    from modernmca.example import example_data

    large = ModernMCA().fit(example_data(n=210))
    assert cloud_individuals(large, adjust=False).labels == {}


def test_closed_contour():
    c = cluster_contour(np.array([[0, 0]]), 0.1)
    np.testing.assert_allclose(c[0], c[-1])
    assert np.allclose(np.hypot(c[:, 0], c[:, 1]), 0.1)


def test_hac_eigenvalue_and_association_figures(m, tmp_path):
    from modernmca.core import stattests
    from modernmca.example import example_data
    from modernmca.viz import associations, eigenvalues, hac

    m.hierarchical_clustering(3, n_axes=2, consolidate=True)
    for f in (hac.dendrogram(m.hac_), hac.jumps_plot(m.hac_), eigenvalues.eigenvalue_plot(m)):
        f.fig.savefig(tmp_path / f"{f.kind}.png", dpi=50)
    assert hac.cut_height(m.hac_, 3) == pytest.approx((m.hac_.heights[1] + m.hac_.heights[2]) / 2)
    tab = stattests.association_matrix(example_data()[["Renda", "Escola", "Lazer"]], n_perm=50)
    f = associations.association_map(tab)
    assert any("*" in t.get_text() or "," in t.get_text() for t in f.ax.texts)


def test_interactive_map_offline(m, tmp_path):
    from modernmca.viz.interactive import interactive_map, save_html

    path = save_html(interactive_map(m), tmp_path / "map.html")
    html = path.read_text(encoding="utf-8")
    import re

    assert not re.search(r"<script[^>]+src=", html)  # nothing loaded from the internet
    assert len(html) > 1_000_000  # plotly.js goes inside the file
    assert "cos²" in html or "cos\\u00b2" in html  # hover with the cos²


def test_interactive_map_without_plotly_python_code(m, tmp_path):
    import json
    import re
    import sys

    from modernmca.viz.interactive import interactive_map, save_html

    fig = interactive_map(m, title="Mapa </script> teste")
    html = save_html(fig, tmp_path / "map.html").read_text(encoding="utf-8")
    assert "plotly.graph_objects" not in sys.modules
    call = re.search(r'Plotly\.newPlot\("[^"]+", (.*), (\{.*\}), \{"responsive": true\}\);</script>', html)
    data, layout = json.loads(call.group(1)), json.loads(call.group(2))
    assert [t["type"] for t in data] == ["scatter"] * len(fig["data"])
    assert layout["title"]["text"] == "Mapa </script> teste"  # escaped in the HTML, intact in the JSON
    assert html.count("</script>") == 3
    assert layout["template"]["layout"]["colorway"][0] == "#636efa"  # the "plotly" theme, as in plotly.py


def test_layout_disk_cache(m, tmp_path, monkeypatch):
    labels_mod.set_cache_folder(tmp_path)
    try:
        labels_mod.clear_cache()
        computed = cloud_categories(m, adjust=True)
        files = list((tmp_path / "labels").glob("*.json"))
        assert len(files) == 1
        assert "Renda" not in files[0].read_text()  # only positions, no text
        labels_mod.clear_cache()
        monkeypatch.setattr(labels_mod, "adjust_texts", lambda *a, **k: pytest.fail("refez o ajuste"))
        stored = cloud_categories(m, adjust=True)
        assert {k: r.text.get_position() for k, r in computed.labels.items()} == \
            {k: r.text.get_position() for k, r in stored.labels.items()}
        np.testing.assert_array_equal(_pixels(computed), _pixels(stored))
    finally:
        labels_mod.set_cache_folder(None)
        labels_mod.clear_cache()


def test_cache_only_mode_marks_figure_pending(m):
    labels_mod.clear_cache()
    draft = cloud_categories(m, adjust="cache")
    assert draft.pending
    final = cloud_categories(m, adjust=True)
    assert not final.pending
    ready = cloud_categories(m, adjust="cache")
    assert not ready.pending
    assert {k: r.text.get_position() for k, r in ready.labels.items()} == \
        {k: r.text.get_position() for k, r in final.labels.items()}
