"""Chapter 20: figures quoted in the notebooks."""
import sqlite3

import numpy as np
import pytest

from archkit import ch20_patterns as c20
from archkit import metrics


def rng(seed=0):
    return np.random.default_rng(seed)


# ------------------------------------------------------------------ lecture 1
@pytest.mark.parametrize("store", [c20.MemoryOrders, c20.SqlOrders])
def test_the_domain_ignores_the_adapter(store):
    orders, payments = store(), c20.RecordingPayments()
    orders.add("BB-1", price=64.0)
    desk = c20.RefundDesk(orders, payments)
    assert [desk.refund("BB-1", d) for d in (14, 5, 1)] == [64.0, 32.0, 0.0]
    assert payments.sent == [("BB-1", 64.0), ("BB-1", 32.0)]


def test_the_schema_is_not_a_detail():
    with pytest.raises(sqlite3.OperationalError):
        c20.SqlOrders().add("BB-1", price=64.0, insured=True)


def test_circuit_breaker_protects_the_bank():
    during, success = {}, {}
    for mode in c20.CALL_MODES:
        attempts, success[mode] = c20.bank_outage(mode, rng(1))
        during[mode] = int(((attempts >= 100) & (attempts < 200)).sum())
    assert during["retry"] == 3 * during["bare"] == 5961
    assert during["sidecar"] == 14
    assert success["bare"] == pytest.approx(0.95, abs=0.01) and min(success["retry"], success["sidecar"]) > 0.999


def test_drift_and_cost():
    days = np.arange(360)
    assert c20.up_to_date_share("library", days, rng(2)).mean() == pytest.approx(0.56, abs=0.02)
    assert c20.up_to_date_share("mesh", days, rng(2)).mean() > 0.9
    assert c20.sidecar_cost() == (5.625, 8.0)


def test_links_cross_at_five_steps():
    counts = {n: (len(c20.choreography_links(n, True)), len(c20.orchestration_links(n, True))) for n in (4, 5, 6)}
    assert counts == {4: (9, 11), 5: (14, 14), 6: (20, 17)}
    assert all(len(c20.choreography_links(n, False)) < len(c20.orchestration_links(n, False)) for n in range(2, 10))


# ------------------------------------------------------------------ lecture 2
def test_cqrs_is_eventually_consistent():
    seats = {"K": 5}
    write, read = c20.WriteModel(seats), c20.ReadModel(seats)
    write.buy("Nina", "K", 1)
    write.buy("Omar", "K", 2)
    assert read.left == {"K": 5}
    read.sync(write.log, limit=1)
    assert read.left == {"K": 4} and read.position == 1
    read.sync(write.log)
    read.sync(write.log)                       # nothing new: no effect
    assert read.left == {"K": 3} and read.tickets == {"Nina": [("K", 1)], "Omar": [("K", 2)]}
    with pytest.raises(ValueError):
        write.buy("Lena", "K", 1)


def test_lag_refuses_clicks_but_never_sells_twice():
    refused = {lag: np.mean([c20.sale_with_lag(lag, rng(s))[3] for s in range(20)]) for lag in (0, 1, 10)}
    assert refused[0] == 0
    assert refused[1] == pytest.approx(0.10, abs=0.01) and refused[10] == pytest.approx(0.42, abs=0.02)
    assert c20.sale_with_lag(3, rng())[1].min() >= 0


def test_load():
    assert np.isinf(c20.write_time(325, 10, False)) and np.isfinite(c20.write_time(320, 10, False))
    assert c20.write_time(1300, 10, True) == pytest.approx(0.012, abs=1e-6)
    assert np.isinf(c20.read_time(1330, 10, True)) and np.isfinite(c20.read_time(1300, 10, True))


def test_brokers():
    worst = {lay: max(len(c20.links_stopped(lay, b)) for b in c20.brokers(lay))
             for lay in ("single", "domain", "service")}
    assert worst == {"single": 7, "domain": 5, "service": 4}
    assert [c20.connections(lay) for lay in worst] == [7, 10, 11]
    assert np.isinf(c20.broker_delay_ms(5001, "single")) and np.isinf(c20.broker_delay_ms(8400, "domain"))
    assert np.isfinite(c20.broker_delay_ms(8300, "domain"))


# ------------------------------------------------------------------ exercises
def test_exercises():
    assert list(metrics.imports_graph(c20.PROJECT).successors("domain")) == []
    assert c20.sees_own_write(1, "naive", rng(6))[0] == pytest.approx(0.287, abs=0.01)
    assert c20.sees_own_write(1, "wait", rng(6)) == (0.0, pytest.approx(0.229, abs=0.01))
    with pytest.raises(ValueError):
        c20.sees_own_write(1, "pray", rng())


def test_splitting_brokers_keeps_the_mean_and_reduces_the_worst():
    one, three = (c20.yearly_outages(n, rng(4)) for n in (1, 3))
    assert one[1].mean() == pytest.approx(6, abs=0.2) and three[1].mean() == pytest.approx(6, abs=0.2)
    assert one[2].mean() == pytest.approx(3.4, abs=0.1) and three[2].mean() == pytest.approx(1.8, abs=0.1)
