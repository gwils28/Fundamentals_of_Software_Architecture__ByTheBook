"""Chapter 6: figures quoted in the notebooks."""
from itertools import product

import numpy as np
import pytest

from archkit import ch06_measuring as c6
from archkit.metrics import cyclomatic_complexity


def test_only_the_99th_percentile_sees_the_defect():
    ok = c6.response_times(100_000, np.random.default_rng(1))
    sick = c6.response_times(100_000, np.random.default_rng(1), c6.SLOW_SHARE)
    assert sick.mean() / ok.mean() == pytest.approx(1.18, abs=0.02)
    assert np.percentile(sick, 95) / np.percentile(ok, 95) < 1.1
    assert np.percentile(sick, 99) / np.percentile(ok, 99) > 4
    assert c6.page_hit(30) == pytest.approx(0.45, abs=0.01)


def test_model_band_sees_the_incident():
    history = c6.orders_history(np.random.default_rng(1))
    low, _, high = c6.model_band(history)
    odd = (history[-1] < low) | (history[-1] > high)
    assert odd[slice(*c6.INCIDENT)].sum() == 8 and odd.sum() == 8


def test_complexity_by_hand_agrees_with_the_tool():
    assert c6.euler_complexity(c6.FEE_NODES, c6.FEE_EDGES) == cyclomatic_complexity(c6.FEE)["booking_fee"] == 5
    assert cyclomatic_complexity(c6.TAX_IFS)["tax_rate"] == 10
    assert cyclomatic_complexity(c6.TAX_TABLE)["tax_rate"] == 1
    assert cyclomatic_complexity(c6.SEAT_LABEL)["seat_label"] == 5
    ifs, table = (c6.load_function(s, "tax_rate") for s in (c6.TAX_IFS, c6.TAX_TABLE))
    assert all(ifs(*c) == table(*c) for c in product(["FR", "BE", "CA"], ["concert", "food", "other"]))


def test_coverage_is_not_protection():
    assert all(c6.line_coverage(c6.REFUND, s) == 1 for s in c6.SUITES.values())
    assert [c6.killed_share(s) for s in c6.SUITES.values()] == [0, 0.5, 1]


def test_fitness_functions_fail_then_pass():
    failing = [[c(v).name for c in c6.CHECKS if not c(v).ok] for v in c6.HISTORY]
    assert failing == [[], ["cycles"], [], ["layers"], ["complexity"], [], ["distance"], ["distance"], []]


def test_erosion():
    rng = np.random.default_rng
    assert c6.erosion("check", rng(0)).max() == 0
    assert c6.erosion("none", rng(0))[-1] > c6.erosion("review", rng(0))[8]


def test_latency_budget():
    _, total, bad = c6.within_budget(c6.purchase_steps(20_000, np.random.default_rng(2), grouped=False))
    assert bad.violations == ["pricing", "total"] and total == pytest.approx(523, abs=8)
    seen, total, good = c6.within_budget(c6.purchase_steps(20_000, np.random.default_rng(2)))
    assert good.ok and total == pytest.approx(419, abs=8) and sum(seen.values()) > total


def test_chaos():
    assert (c6.chaos_matrix() == 0).sum() == 12
    assert (c6.chaos_matrix(fallbacks=True) == 0).sum() == 6


def test_exercises():
    assert c6.scaled_p95(4, 8, np.random.default_rng(1)) > 10_000
    assert c6.scaled_p95(4, 1, np.random.default_rng(1)) < 200
    assert c6.ratchet(["a", "b"], ["b", "c"]) == (["c"], ["a"])
    assert c6.tests_without_check(c6.SAMPLE_TESTS) == ["test_refund_member", "test_refund_late"]
