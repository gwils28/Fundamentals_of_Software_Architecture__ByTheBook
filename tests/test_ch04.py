"""Chapter 4: the figures quoted in the notebooks."""
import numpy as np
import pytest

from archkit import ch04_characteristics as c4
from archkit import sim


def test_four_candidates_meet_the_three_criteria():
    kept = [name for name, marks in c4.CANDIDATES.items() if c4.is_characteristic(marks)]
    assert kept == ["peak", "lost", "cards", "sameday"]


def test_only_divided_data_reaches_the_festival_peak():
    servers = np.arange(1, 17)
    assert c4.capacity(1, "single") == pytest.approx(400)
    assert c4.capacity(1, "tuned") == pytest.approx(640)
    assert servers[np.argmax(c4.capacity(servers, "copies") >= 4000)] == 7
    assert c4.capacity(servers, "copies").max() < 6000
    assert servers[np.argmax(c4.capacity(servers, "shards") >= 6000)] == 11


@pytest.mark.parametrize("system, expected", [("outage", 0.967), ("blips", 1 - 180 / 960), ("loses", 0.827)])
def test_same_failure_rate_different_journeys(system, expected):
    rng = np.random.default_rng(0)
    assert c4.failing(system, rng.uniform(0, c4.DAY_S, 400_000), rng).mean() == pytest.approx(0.031, abs=0.002)
    assert c4.journeys(system, rng) == pytest.approx(expected, abs=0.004)


def test_pairs():
    assert [c4.pairs(n) for n in (3, 4, 6, 10)] == [3, 6, 15, 45]


def test_password_cost():
    assert c4.attack_days(86.4) == pytest.approx(1)
    assert c4.login_load(192) == pytest.approx(0.6)
    slow, slower = (c4.login_p95(h, np.random.default_rng(1)) for h in (250, 310))
    assert slower > 2 * slow


@pytest.mark.parametrize("sales, expected", [(0.1, 0.05), (5, 0.80)])
def test_one_second_cache(sales, expected):
    reads, stale = c4.cache_tradeoff(1, sales, np.random.default_rng(1))
    assert reads == pytest.approx(1, abs=0.02)
    assert stale == pytest.approx(expected, abs=0.02)


def test_least_worst_has_the_highest_minimum():
    _, q, chosen = c4.picks()
    assert len(q) == 243
    assert q[chosen["least_worst"]].min() == q.min(axis=1).max() == 5.5
    assert q[chosen["least_worst"]].max() == 6.5
    assert q[chosen["mean"]].min() == 4.5
    assert (q[chosen["secure"], 1], q[chosen["secure"]].min()) == (10, 1)


def test_shortlist():
    rules = {"security": 6, "availability": 6, "scalability": 5, "performance": 5, "economy": 4}
    left, counts = c4.shortlist(rules)
    assert counts == [243, 148, 135, 107, 59, 23]
    assert not left[c4.picks()[2]["least_worst"]]
    assert c4.shortlist(rules | {"economy": 7})[1][-1] == 0


def test_easy_to_change_wins_from_the_third_quarter():
    hard, easy = c4.adaptation(0.08, 0), c4.adaptation(0.45, 3)
    assert np.argmax(easy < hard) == 3
    assert 5 < hard[-1] / easy[-1] < 6


def test_chain_of_modules():
    assert sim.downtime_minutes(sim.availability_series([0.999] * 6), 30) == pytest.approx(258.6, abs=0.1)
    assert sim.downtime_minutes(sim.availability_series([0.999] * 3), 30) == pytest.approx(129.5, abs=0.1)


@pytest.mark.parametrize("policy, fair, bots", [("first", 0, 0.468), ("lottery", 1, 0.09), ("verified", 1, 0.0005)])
def test_ticket_draw(policy, fair, bots):
    runs = [c4.ticket_draw(policy, np.random.default_rng(seed)) for seed in range(60)]
    assert np.mean([c4.fairness(d, w) for d, w, _ in runs]) == pytest.approx(fair, abs=0.05)
    assert np.mean([b for *_, b in runs]) == pytest.approx(bots, abs=0.01)
