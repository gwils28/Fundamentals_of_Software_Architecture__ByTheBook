"""Chapter 16: figures quoted in the notebooks."""
import numpy as np
import pytest

from archkit import ch16_space_based as c16


def test_bottleneck_ends_up_at_the_database():
    assert [c16.bottleneck(s) for s in c16.SCALING_STEPS] == ["web", "app", "db", "db"]
    n = np.arange(1, 25)
    assert n[np.argmax(c16.scalability(n, 0.05, 0.004))] == 15


def test_waiting_times_of_the_opening():
    waits = {m: c16.opening(m)[0].wait.max() for m in ("database", "reactive", "planned")}
    assert waits["database"] == pytest.approx(506, abs=1)
    assert waits["reactive"] == pytest.approx(55, abs=1)
    assert waits["planned"] == 0
    hours = [c16.opening(m)[1].sum() / 3600 for m in ("reactive", "planned")]
    assert hours == pytest.approx([4.8, 7.4], abs=0.05)
    with pytest.raises(ValueError):
        c16.opening("never")


def test_fluid_queue_matches_a_hand_calculation():
    times = np.arange(0, 20.0)
    demand = np.where(times < 10, 2.0, 0.0)
    flow = c16.fluid_queue(times, demand, np.ones(20))
    assert flow.backlog.max() == pytest.approx(10)
    assert flow.wait[9] == pytest.approx(10)


def test_pump_sizes():
    assert c16.pump(1).backlog.max() == pytest.approx(125_000, rel=0.01)
    assert c16.pump(3).wait.max() == pytest.approx(29.4, abs=0.1)
    assert c16.pump(4).wait.max() == pytest.approx(2.3, abs=0.1)
    assert c16.pump(5).wait.max() == 0


def test_cache_models():
    runs = {m: c16.cache_model(m, np.random.default_rng(1)) for m in ("replicated", "distributed", "near")}
    assert runs["distributed"].stale == 0
    assert runs["replicated"].stale == pytest.approx(0.07, abs=0.01)
    assert runs["near"].stale == pytest.approx(0.34, abs=0.01)
    assert runs["replicated"].latency_ms < runs["near"].latency_ms < runs["distributed"].latency_ms


def test_collision_formulas():
    assert 3600 * c16.book_estimate(20, 5, 50_000, 0.1) == pytest.approx(14.4)
    assert 3600 * c16.collision_estimate(20, 5, 50_000, 0.1) == pytest.approx(2.304)
    counted = c16.count_collisions(400, 10, 5000, 0.1, 600, np.random.default_rng(2))
    assert counted == pytest.approx(c16.collision_estimate(400, 10, 5000, 0.1), rel=0.05)


def test_estimate_holds_with_uneven_popularity():
    w = c16.popularity(5000, 0.9)
    assert c16.effective_rows(w) == pytest.approx(104, abs=1)
    counted = c16.count_collisions(400, 10, 5000, 0.1, 100, np.random.default_rng(2), w)
    assert counted == pytest.approx(c16.collision_estimate(400, 10, c16.effective_rows(w), 0.1), rel=0.05)


def test_double_bookings():
    def mean(choice):
        return np.mean([c16.sell_seats(np.random.default_rng(s), 0.1, choice=choice) for s in range(8)])
    assert mean("best") > 1000
    assert 25 < mean("random") < 45
    assert mean("owner") == 0


def test_last_write_wins_loses_a_sale():
    assert c16.last_write_wins(200, 4, 6)[-1] == (194, 196)


def test_versioned_cache_refuses_a_late_write():
    cache = c16.VersionedCache(seats=1)
    value, version = cache.get("seats")
    assert cache.put_if("seats", value - 1, version)
    assert not cache.put_if("seats", value - 1, version)


def test_governance():
    assert c16.sync_times({1: 0.0, 2: 1.0}, {1: 3.0}) == {1: 3.0, 2: float("inf")}
    found = {(name, key) for name, key, _, _ in c16.grid_violations(c16.MEASURES)}
    assert found == {("catalogue", "total_memory_mb"), ("orders", "sync_s"), ("orders", "queue_depth"),
                     ("history", "memory_mb"), ("history", "db_reads_per_min")}
