"""Chapter 12: figures quoted in the notebooks."""
import numpy as np
import pytest

from archkit import ch12_pipeline as c12

TIMES = list(c12.STAGE_MS.values())


def test_settlement_counts_and_loses_no_cent():
    result = c12.settlement.run(c12.sales_lines(10_000))
    assert {k: len(v) for k, v in c12.settlement.rejected.items()} == {"is_valid": 208, "is_paid": 526}
    paid = sum(int(x.split(";")[2]) for x in c12.sales_lines(10_000)
               if x.split(";")[2].isdigit() and x.split(";")[1] in c12.TERMS)
    assert sum(sum(line.values()) for line in result.values()) == paid


def test_batch_and_stream_give_the_same_result():
    lines = list(c12.sales_lines(500))
    assert c12.settlement.run(lines) == c12.settlement.run(lines, batch=True)
    assert [x[0] for x in c12.trace(True)].index(2) + 1 == 9
    assert [x[0] for x in c12.trace(False)].index(2) + 1 == 3
    assert c12.peak_memory_kb(5000, True) > 20 * c12.peak_memory_kb(5000, False)


def test_fork_gives_the_same_results():
    lines = list(c12.sales_lines(1000))
    venues, channels, read = c12.forked_run(lines)
    assert (venues, channels, read) == (c12.settlement.run(lines), c12.report.run(lines), 1000)


def test_quoted_speeds():
    assert c12.schedule(5, TIMES)[1][-1].max() == 49
    speeds = [c12.throughput(TIMES, [1, 1, 1, w, 1, 1]) for w in (1, 2, 3, 6)]
    assert speeds == pytest.approx([125, 250, 333, 333], rel=0.01)
    assert c12.run_threads([1, 4], [1, 2], n=40) > c12.run_threads([1, 4], [1, 1], n=40)


def test_bounded_pipe_keeps_the_duration():
    free, capped = c12.bounded_run(TIMES), c12.bounded_run(TIMES, capacity=20)
    grid = np.linspace(0, free[1].max(), 2000)
    assert c12.pipe_content(*free, 3, grid).max() == pytest.approx(750, abs=2)
    assert c12.pipe_content(*capped, 3, grid).max() <= 21
    assert capped[1].max() == free[1].max() == 8009


def test_quoted_nights():
    assert c12.night_hours(0.5) == pytest.approx(7.0, abs=0.05)
    assert c12.night_hours(0.5, parts=12) == pytest.approx(3.4, abs=0.05)
    simulated = np.mean([c12.night_simulated(0.5, np.random.default_rng(i)) for i in range(3000)])
    assert simulated == pytest.approx(c12.night_hours(0.5), rel=0.05)
    assert [float(c12.minutes_for(100_000, *a)) for a in ((8,), (8, 5), (3, 5, 100))] == pytest.approx(
        [13.3, 21.7, 5.1], abs=0.05)


def test_governance():
    assert c12.check_contracts(c12.settlement) == c12.check_contracts(c12.report) == []
    assert c12.check_contracts(c12.read_sales | c12.is_paid) == [("is_paid", ["amount"])]
    assert c12.check_shape(c12.settlement) and not c12.check_shape(c12.parse | c12.read_sales)
    assert c12.check_roles(c12.settlement, c12.sales_lines(200)) == []
    bad = c12.read_sales | c12.parse | c12.Filter(lambda r: r.pop("sale") >= 0, "tester")
    assert [what for _, what in c12.check_roles(bad, c12.sales_lines(5))] == ["changes"]


def test_workers_and_duplicates():
    assert c12.workers_needed(400_000, 30)["add_terms"] == 2
    assert list(c12.workers_needed(1_200_000, 30).values()) == [2, 1, 1, 6, 2, 2]
    keys = np.random.default_rng(2).permutation(np.r_[np.arange(10_000), np.arange(400)])
    assert c12.missed_duplicates(keys, 8, "key", np.random.default_rng(1)) == 0
    assert c12.missed_duplicates(keys, 2, "random", np.random.default_rng(1)) == pytest.approx(200, abs=40)
