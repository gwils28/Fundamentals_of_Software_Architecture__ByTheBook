"""Chapter 23: views computed from one model, review of a diagram, figures quoted in the prose."""
import numpy as np
import pytest

from archkit import ch23_diagramming as c23
from archkit.i18n import set_lang


@pytest.mark.parametrize("view, expected", [(c23.CONTEXT, "backbeat"), (c23.CONTAINERS, "orders"),
                                            (c23.COMPONENTS, "payment_client")])
def test_relation_is_lifted_to_the_visible_box(view, expected):
    assert [a for a, b, _ in c23.lift(view) if b == "bank"] == [expected]


def test_lifted_views_never_invent_a_link():
    for view in (c23.CONTEXT, c23.CONTAINERS, c23.COMPONENTS):
        for a, b, mode in c23.lift(view):
            assert any(a in c23.ancestors(x) and b in c23.ancestors(y) and mode == m for x, y, m in c23.RELATIONS)


def test_review():
    set_lang("en")
    assert len(c23.review(c23.POOR)) == 10
    assert c23.review(c23.spec_of_view(c23.CONTAINERS, "What runs?")) == []


def test_drift_of_the_wall_diagram():
    forgotten, stale = c23.drift(c23.WALL, c23.CODE)
    assert forgotten == [("settlement", "tickets"), ("web", "seating")]
    assert stale == [("orders", "tickets")]


def test_ignored_dashes_double_the_wait():
    assert sum(c23.purchase_ms("right").values()) == 225
    assert sum(c23.purchase_ms("wrong").values()) == 455


def test_deuteranopia_brings_red_and_green_closer():
    from matplotlib.colors import to_rgb
    gap = [np.linalg.norm(np.subtract(to_rgb(f("#3F9A3A")), to_rgb(f("#C8503A")))) for f in (str, c23.deuteranopia)]
    assert gap[1] < gap[0] / 3
    assert c23.deuteranopia("#ffffff") == "#ffffff"


def test_attachment_model():
    left = {s: c23.flaws_left(s, np.random.default_rng(5))[1][-1] for s in ("tool", "sketch", "both")}
    assert left["tool"] == pytest.approx(6.7, abs=0.1)
    assert left["both"] == pytest.approx(0.4, abs=0.1)
    assert left["sketch"] < 0.05
