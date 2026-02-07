"""Chapter 19: figures quoted in the notebooks."""
import numpy as np
import pytest

from archkit import ch19_choosing as c19
from archkit import styles


def test_grouping_and_tolerance():
    assert c19.group_parts() == list(c19.QUANTA.values())
    assert [len(c19.group_parts(tol=k)) for k in range(4)] == [6, 3, 2, 1]


def test_choice_of_each_quantum():
    chosen = {q: c19.choose_quantum(q).style for q in c19.QUANTA}
    assert chosen == {"core": "service_based", "opening": "space_based", "after": "event_driven"}


def test_no_single_style_for_everything():
    drivers = {c for v in c19.DRIVERS.values() for c in v}
    need = c19.merged_needs(c19.PARTS)
    assert c19.choose(need, drivers).style is None
    assert c19.missing({c: need[c] for c in drivers}, styles.ratings("microservices")) == 4


def test_first_stages():
    assert len(c19.choose(c19.STAGE_NEEDS["club"]).qualified) == 4
    assert set(c19.choose(c19.STAGE_NEEDS["network"]).qualified) == {"modular_monolith", "pipeline", "microkernel"}


def test_average_favours_microservices():
    assert c19.average_winners(11)["microservices"] == pytest.approx(0.70, abs=0.01)


def test_stability_and_tipping_points():
    assert c19.stability("core", 0.2)["service_based"] == pytest.approx(0.66, abs=0.01)
    assert c19.stability("opening", 0.2)[None] == pytest.approx(0.27, abs=0.01)
    assert c19.stability("after", 0.2)["event_driven"] == pytest.approx(0.82, abs=0.01)
    assert {(c, d) for c, d, _ in c19.tipping_points("core")} == {(c, 1) for c in c19.DRIVERS["core"]}
    assert c19.tipping_points("opening") == c19.tipping_points("after") == []


def test_every_split_of_the_modules():
    table = c19.crossing_table()
    assert sum(map(len, table.values())) == 21_147
    assert (table[5].min(), table[5].max(), c19.crossings(c19.FIVE_SERVICES)) == (6, 12, 8)
    assert table[5].mean() == pytest.approx(10.2, abs=0.05)


def test_refund_burst():
    failed = [np.isnan(c19.refund_burst(m)[1]).sum() for m in ("sync", "async")]
    assert failed == [1301, 0]
    assert np.nanmax(c19.refund_burst("async")[1]) == pytest.approx(200, abs=1)
