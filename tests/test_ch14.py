"""Chapter 14: figures quoted in the notebooks."""
import numpy as np
import pytest

from archkit import ch14_service_based as c14


def rng(seed):
    return np.random.default_rng(seed)


def test_dependencies_become_data_except_one():
    kinds = c14.dependency_kinds()
    assert {k: len(v) for k, v in kinds.items()} == {"inside": 4, "data": 7, "call": 1}
    assert (c14.purchase_calls("fine"), c14.purchase_calls("domain")) == (8, 1)
    fine = c14.network_time("fine", rng(1))
    assert fine.mean() == pytest.approx(48, abs=0.5) and np.percentile(fine, 95) == pytest.approx(79, abs=1)


def test_one_transaction_leaves_no_ghost_seat():
    assert c14.ghost_seats("one", 0.05, rng(2), purchases=1000) == 0
    assert c14.ghost_seats("many", 0.0, rng(2), purchases=1000) == 0
    assert c14.ghost_seats("many", 0.01, rng(2)) == 106


def test_schema_partition_spares_redeployments():
    assert c14.redeployed("seats") == ["seats", "sales"]
    assert len(c14.redeployed("seats", single_library=True)) == 5
    assert sum(f * len(c14.redeployed(p)) for p, f in c14.CHANGES.items()) == pytest.approx(2.4)
    one, many = c14.redeployment_history(rng(3))
    assert (one[-1], many[-1]) == (500, 235)


def test_quanta_follow_what_is_shared():
    shared = {s: ["db", "ui"] for s in c14.SERVICES}
    assert len(c14.quanta(shared)) == 1
    split = {**shared, "finance": ["db2", "ui2"]}
    assert c14.quanta(split)[-1] == ["finance"]
    linked = {**split, "sales": ["db", "ui", "finance"]}
    assert len(c14.quanta(linked)) == 1 and len(c14.quanta(linked, [("sales", "finance")])) == 2


def test_downtime_quoted_in_the_lecture():
    hours = c14.downtime_hours(rng(4))
    assert hours["monolith"]["buy"] == pytest.approx(76, abs=1)
    assert hours["shared"]["buy"] == pytest.approx(36, abs=1)
    assert 3 < hours["shared"]["all"] < 4.5 and hours["two"]["all"] == 0


def test_memory_quoted_in_the_lecture():
    memory = [round(c14.capacity(s, 600)[1], 1) for s in ("monolith", "domain", "fine")]
    assert memory == [8.8, 4.3, 3.9]
    low = [c14.capacity(s, 40)[1] for s in ("monolith", "domain", "fine")]
    assert low == sorted(low)


def test_governance_finds_the_bad_border_and_the_unplanned_call():
    pairs = c14.cochange(c14.change_log(rng(5)))
    assert pairs[2, 1] == pytest.approx(0.51, abs=0.01)
    assert np.sort(pairs[~np.isnan(pairs)])[-2] < 0.05
    assert c14.forbidden_calls(c14.ACCESS_LOG) == {("finance", "sales"): 3}
