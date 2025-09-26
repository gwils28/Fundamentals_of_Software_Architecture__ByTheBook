"""Chapter 9: figures quoted in the notebooks."""
import numpy as np
import pytest

from archkit import ch09_foundations as c9


def test_mud_threshold():
    free = c9.impact_curve([60, 100, 150], disciplined=False)
    ruled = c9.impact_curve([60, 100, 150], disciplined=True)
    assert free[0] < 0.10 and free[1] == pytest.approx(0.49, abs=0.005) and free[2] == pytest.approx(0.84, abs=0.005)
    assert ruled[2] == pytest.approx(0.34, abs=0.005)


def test_mud_detector():
    mud, clean = (c9.code_graph(c9.grow_code(150, np.random.default_rng(3), d)) for d in (False, True))
    assert mud.number_of_edges() == clean.number_of_edges() == 150
    assert c9.structure_violations(mud) == (6, 112)
    assert c9.structure_violations(clean) == (0, 0)
    clean.add_edge(59, 0)
    assert c9.structure_violations(clean)[0] > 0


def test_partitioning_crossover():
    at_35, at_45 = (c9.partitions_touched(s, np.random.default_rng(0)) for s in (0.35, 0.45))
    assert at_35[0] < at_35[1] and at_45[0] > at_45[1]
    assert c9.partitions_touched(0, np.random.default_rng(0)) == pytest.approx((1, 2.4), abs=0.03)
    assert c9.partitions_touched(1, np.random.default_rng(0)) == pytest.approx((3.2, 1), abs=0.03)


def test_reliability_and_double_charge():
    assert c9.success_rate(10) == pytest.approx(0.99, abs=0.001)
    assert c9.success_rate(30) == pytest.approx(0.97, abs=0.001)
    never, _, twice = c9.pay_over_network(np.random.default_rng(1), retry=False)
    assert (never, twice) == (1020, 0)
    assert c9.pay_over_network(np.random.default_rng(1))[2] == 987
    assert c9.pay_over_network(np.random.default_rng(1), idempotent=True)[2] == 0


def test_latency_tail():
    p50, p95 = np.percentile(1000 * c9.chain_latency(10, np.random.default_rng(2)), [50, 95])
    assert p50 == pytest.approx(202, abs=1) and p95 == pytest.approx(576, abs=1)


def test_stamp_coupling_bytes():
    profile = c9.venue_profile()
    full, two = c9.payload_bytes(profile), c9.payload_bytes(c9.select(profile, ["name", "city"]))
    assert (full, two, len(profile)) == (62053, 39, 9)
    assert c9.payload_bytes({k: v for k, v in profile.items() if k != "seat_map"}) == 284


def test_topology_change_multiplies_timeouts():
    share = c9.timeouts_after_change(np.random.default_rng(3))
    assert share[:7].mean() == pytest.approx(0.01, abs=0.001) and share[7:].mean() == pytest.approx(0.09, abs=0.002)


def test_cost_and_versions():
    assert [sum(c9.monthly_cost(n).values()) for n in (1, 3, 5, 9)] == [800, 1420, 2120, 3520]
    free = c9.versions_alive(np.random.default_rng(6))[12:]
    ended = c9.versions_alive(np.random.default_rng(6), max_age=6)[12:]
    assert (free.min(), free.max(), ended.min(), ended.max()) == (4, 6, 2, 3)


def test_compensation_needs_spacing():
    def left(waits):
        return c9.stuck_orders(np.random.default_rng(8), waits)[1]
    assert (left([]), left([1] * 4), left([60, 240, 960, 3840])) == (916, 434, 9)


def test_purchase_budget():
    ends = [max(s + n + w for _, s, n, w in c9.purchase_plan(k)) for k in ("seq", "par", "def")]
    assert ends == [488, 450, 285]


def test_blame_finds_the_planted_step():
    events = c9.traces(np.random.default_rng(11), starts=[50 * i for i in range(20)], slow=(13, "seating", 380))
    table = c9.blame(events)
    assert np.unravel_index(table.argmax(), table.shape) == (13, 1)
    assert table.max() == pytest.approx(16, abs=0.1)
