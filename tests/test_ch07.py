"""Chapter 7: figures quoted in the notebooks."""
import numpy as np
import pytest

from archkit import ch07_scope as c7


def test_quanta_of_the_four_topologies():
    assert [len(s.quanta()) for s in c7.topologies().values()] == [1, 1, 1, 5]


def test_synchronous_calls_weld_quanta():
    system = c7.split_with_calls()
    assert len(system.quanta(count_calls=False)) == 5
    assert len(system.quanta()) == 3


def test_shared_elements():
    assert [n for _, n in c7.merging_steps()] == [8, 6, 3, 2, 1, 1]
    cuts = c7.cheapest_cuts()
    assert cuts[1] == (3, [("main_db",)])
    assert cuts[3] == (6, [("web_ui", "main_db", "customer_lib")])


def test_burst():
    arrivals = c7.opening_burst(np.random.default_rng(3))
    burst = (arrivals >= 60) & (arrivals < 120)
    assert np.isnan(c7.call_payments(arrivals)[burst]).mean() > 0.95
    done = c7.queue_payments(arrivals)
    assert (done - arrivals).max() == pytest.approx(153, abs=2)
    assert c7.backlog(arrivals, done, np.arange(421)).max() == pytest.approx(1228, abs=5)


def test_slow_bank():
    share = {m: c7.slow_bank_summary(m) for m in c7.MODES}
    assert share["none"][0] < 0.05 and share["none"][1] < 0.1
    assert share["timeout"][0] == 1 and share["timeout"][1] < 0.01
    assert share["bulkhead"] == pytest.approx((1, 0.30), abs=0.01)
    assert share["async"] == (1, 1)


def test_number_of_quanta_depends_on_the_fixed_cost():
    assert sum(1 for _ in c7.partitions(list(range(6)))) == 203
    winners = []
    for fixed in (0, 2, 4, 8, 16, 20):
        costs = c7.best_splits(fixed=fixed, call=2)
        winners.append(min(costs, key=lambda k: costs[k][0]))
    assert winners == [9, 6, 4, 3, 2, 1]
    assert len(c7._TABLE) == 21147


def test_going_green_has_three_families():
    _, group = c7.cluster_order(c7.GREEN_NEEDS, 3)
    names = np.array(list(c7.GREEN_NEEDS))
    families = {frozenset(names[group == g]) for g in set(group)}
    assert frozenset({"assessment", "price_rules"}) in families and len(families) == 3
