"""Chapter 5: figures quoted in the notebooks."""
import numpy as np
import pytest

from archkit import ch05_identifying as c5


def test_same_total_three_rates():
    r = c5.required_rates()
    assert r["rush"] == pytest.approx(30)
    assert r["rush"] / r["even"] == pytest.approx(864)


def test_speed_alone_leaves_a_ceiling():
    def share(name, venues):
        return c5.on_time_share(c5.SETTLEMENTS[name], venues, np.random.default_rng(5))
    assert share("base", 300) < 0.5
    assert 0.88 < share("fast", 100) < 0.94
    assert share("all", 450) > 0.99


def test_scalable_but_not_elastic():
    slow, fast = c5.scale(c5.ramp(40, 600, 7200)), c5.scale(c5.ramp(40, 600, 60))
    assert slow.lost_share == 0
    assert c5.lost_after_ramp(60, 120) == pytest.approx(0.08, abs=0.003)
    assert fast.lost.sum() == pytest.approx(56_000, rel=0.02)


def test_strategies():
    runs = c5.strategies(c5.opening_day())
    assert runs["auto"].lost_share == pytest.approx(0.013, abs=0.001)
    assert all(runs[k].lost.sum() == 0 for k in ("planned", "room", "big"))
    assert 450 < runs["room"].worst_wait < 500
    assert runs["big"].machine_hours / runs["auto"].machine_hours == pytest.approx(5.8, abs=0.1)


def test_order_machines_early_enough():
    assert c5.lost_with_lead(2, 2) == c5.lost_with_lead(4, 4) == 0
    assert c5.lost_with_lead(0, 2) == pytest.approx(47_000, rel=0.02)
    assert c5.lost_with_lead(0, 4) == pytest.approx(77_000, rel=0.02)


def test_tensions():
    sizes = c5.tensions_by_size()
    assert np.mean(sizes[3]) < 1 and np.mean(sizes[7]) > 6 and sizes[11] == [17]
    assert min(sizes[4]) == 0
    assert c5.count_tensions(c5.DRIVING) == 6
    assert not set(c5.TENSIONS) & set(c5.SYNERGIES)


def test_votes():
    assert list(c5.tally())[:3] == ["availability", "elasticity", "integrity"]
