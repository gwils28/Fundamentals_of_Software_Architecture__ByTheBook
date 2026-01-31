"""Chapter 18: figures quoted in the notebooks."""
import numpy as np
import pytest

from archkit import ch18_microservices as c18
from archkit.backbeat import DEPENDENCIES, MODULES
from archkit.sim import downtime_minutes


def test_every_split_is_scored():
    splits, x, y, size = c18.score_all_splits()
    assert len(splits) == 21_147
    assert set(c18.CALLS) == set(DEPENDENCIES)
    assert (x[size == 1][0], y[size == 1][0]) == (0, 9)
    assert (x[size == 9][0], y[size == 9][0]) == (31, 1)
    assert x[size == 5].max() == 31
    front = c18.pareto_front(x, y)
    assert min(y[i] for i in front if size[i] == 4) == pytest.approx(2.33, abs=0.01)
    assert c18.coordination(c18.FIVE_DOMAINS) == 17
    assert c18.entanglement(c18.FIVE_DOMAINS) == pytest.approx(1.85, abs=0.01)


def test_shared_tables():
    assert (c18.table_usage(True) > 0).sum(axis=0).max() == 7
    assert (c18.table_usage(False) > 0).sum(axis=0).tolist() == [1] * len(c18.TABLES)


def test_price_of_hops():
    medians = [np.median(1000 * c18.split_latency(n, 50_000, np.random.default_rng(0))) for n in (1, 12)]
    assert medians == pytest.approx([54, 119], abs=1)
    assert downtime_minutes(0.999**10, days=30) == pytest.approx(430, abs=1)
    assert c18.slow_answer_probability(100) == pytest.approx(0.634, abs=0.001)


@pytest.mark.parametrize("protection, low, high", [
    ("none", 0.10, 0.20), ("timeout", 0.55, 0.70), ("bulkhead", 1, 1), ("breaker", 1, 1)])
def test_outage(protection, low, high):
    run = c18.outage(protection, np.random.default_rng(4))
    hit = run.purchase & (run.times >= 60) & (run.times < 120)
    assert low <= run.ok[hit].mean() <= high
    assert run.ok[run.times < 55].all()


def test_short_timeout_is_enough():
    run = c18.outage("timeout", np.random.default_rng(4), timeout=0.3)
    assert run.ok[run.purchase].all()


def test_circuit_breaker_states():
    breaker = c18.CircuitBreaker(threshold=0.5, window=4, cooldown=10)
    for now, ok in enumerate((True, True, False, False)):
        assert breaker.allow(now)
        breaker.record(now, ok)
    assert breaker.state == "open" and not breaker.allow(5)
    assert breaker.allow(13) and not breaker.allow(13)
    breaker.record(14, False)
    assert breaker.state == "open"
    assert breaker.allow(24)
    breaker.record(24, True)
    assert breaker.state == "closed"


def test_breaker_dates_quoted():
    history = c18.outage("breaker", np.random.default_rng(4)).breaker
    assert history[1] == (pytest.approx(61, abs=0.5), "open")
    assert history[-1] == (pytest.approx(126, abs=0.5), "closed")


def test_saga_undoes_in_reverse_order():
    assert c18.demo_saga() == ("completed", [(s, "done") for s in ("seat", "payment", "ticket")],
                               {"seat": "held", "payment": 45, "ticket": "T-1"})
    status, journal, state = c18.demo_saga("ticket")
    assert status == "cancelled" and state == {"seat": "free", "payment": 0, "ticket": None}
    assert journal[-2:] == [("payment", "undone"), ("seat", "undone")]


def test_stuck_saga_is_reported():
    def refuse():
        raise c18.StepFailed

    saga = c18.Saga([c18.Step("a", lambda: None, refuse), c18.Step("b", refuse, lambda: None)], retries=2)
    assert saga.run() == "stuck"
    assert saga.journal.count(("a", "undo_failed")) == 3


def test_purchase_outcomes():
    broken = [c18.purchase_outcomes(v, 20_000, np.random.default_rng(1))["broken"] for v in ("none", "saga", "durable")]
    assert broken == [1037, 117, 0]


def test_order_of_the_steps():
    orders = c18.possible_orders()
    assert orders[0] == ("seat", "payment", "ticket", "points")
    assert 1000 * c18.expected_undo_cost(orders[0]) == pytest.approx(27.4, abs=0.1)
    assert 1000 * c18.expected_undo_cost(orders[-1]) == pytest.approx(123.5, abs=0.1)


def test_quanta():
    names = ("events", "chain", "one_ui", "one_db")
    assert [len(c18.quanta(c18.SHOP, **c18.TOPOLOGIES[n])) for n in names] == [6, 4, 1, 1]
    assert [len(c18.quanta(MODULES, **links)) for links in c18.REPAIRS] == [1, 4, 5, 6]


def test_coupling_report():
    problems = dict(c18.coupling_report(c18.CALL_LOG))
    assert problems == {"cycle": ["catalogue", "pricing"],
                        "depth": ["reporting", "orders", "seating", "catalogue/pricing"]}
    assert c18.coupling_report([("a", x, "sync", 1) for x in "bcde"]) == [("fan_out", ["a"])]


def test_release_matrix():
    m = 100 * c18.released_together(c18.release_log(250, np.random.default_rng(3)))
    at = {name: MODULES.index(name) for name in MODULES}
    group = [at[n] for n in ("orders", "payments", "tickets")]
    inside = [m[i, j] for i in group for j in group if i != j]
    assert 67 < min(inside) and max(inside) < 81


def test_availability_of_the_purchase():
    minutes = [downtime_minutes(c18.chain_availability(c), days=30) for c in c18.PURCHASE_CHAINS]
    assert minutes == pytest.approx([301, 216, 129, 86], abs=1)
