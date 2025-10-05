"""Chapter 10: figures quoted in the notebooks."""
import numpy as np
import pytest

from archkit import ch10_layered as c10


def test_shortcuts_widen_the_impact_of_a_change():
    assert len(c10.files_touched(c10.club_code(), "persistence.seats")) == 2
    assert len(c10.files_touched(c10.club_code(shortcuts=True), "persistence.seats")) == 5


def test_layer_rule():
    assert c10.check_layers(c10.club_code()) == []
    assert len(c10.check_layers(c10.club_code(shortcuts=True))) == 6
    layers = ("presentation", "business", "services", "persistence", "database")
    count = [sum(c10.allowed(a, b, layers, o) for a in layers for b in layers) for o in ((), ("services",))]
    assert count == [9, 10]
    assert not c10.allowed("persistence", "business")


def test_isolation_is_a_trade_off():
    store, field = c10.isolation_curve([0.0, 1.0], np.random.default_rng(3))
    assert store == pytest.approx([3.4, 9.5], abs=0.15)
    assert field == pytest.approx([4, 3])
    assert 60 * (field[0] - field[1]) / (store[1] - store[0]) == pytest.approx(9.8, abs=0.05)


def test_sinkhole_shares():
    functions, requests = c10.sinkhole_share(c10.BUSINESS_SOURCE, c10.TRAFFIC)
    assert functions == pytest.approx(5 / 11)
    assert requests == pytest.approx(0.655)
    assert sum(c10.TRAFFIC.values()) == 1000


def test_stray_sql_is_found():
    code = {"presentation.a": 'Q = "SELECT 1"', "persistence.b": 'Q = "SELECT 1"', "business.c": 'M = "hello"'}
    assert c10.sql_outside(code) == ["presentation.a"]


def test_quoted_latencies_and_risks():
    assert [round(c10.page_ms(v, 10)) for v in c10.VARIANTS] == [40, 55, 60, 255, 640]
    assert c10.release_risk([4, 20, 80]) == pytest.approx([0.08, 0.33, 0.80], abs=0.005)
