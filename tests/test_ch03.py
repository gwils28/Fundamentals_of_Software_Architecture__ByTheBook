"""Chapter 3: the small code base really runs, and the metrics quoted in the notebooks hold."""
import subprocess
import sys

import numpy as np
import pytest

from archkit import ch03_modularity as c3
from archkit import metrics

PROGRAM = """
from catalogue import Catalogue, Event
from notifications import Mailer
from orders import Orders
from payments import BankPayments
from pricing import Pricing
from reporting import Report
from seating import SeatMap
from settlement import Settlement
from tickets import TicketOffice
shop = Catalogue()
shop.add(Event("Blue Night", 24.5))
bank = BankPayments()
orders = Orders(SeatMap(shop), Pricing(shop), bank, TicketOffice(Mailer()))
print(orders.buy("ella", "blue-night", "B12"), Report(orders, Settlement(orders, bank)).summary())
"""


@pytest.mark.parametrize("sources", [c3.SOURCES, c3.SOURCES | c3.AFTER], ids=["before", "after"])
def test_the_code_base_sells_a_ticket(sources, tmp_path):
    for name, src in (sources | {"program": PROGRAM}).items():
        (tmp_path / f"{name}.py").write_text(src, encoding="utf-8")
    run = subprocess.run([sys.executable, "program.py"], cwd=tmp_path, capture_output=True, text=True, check=True)
    assert run.stdout.strip() == "blue-night-b12 (1, 2450)"
    assert metrics.cycles(metrics.imports_graph(sources)) == []


def test_granularity_has_a_comfortable_middle():
    g = c3.task_graph()
    total = {k: c3.crossing_share(g, c3.cut(g, k)) + c3.reading_share(c3.cut(g, k)) for k in range(1, 19)}
    assert min(total, key=total.get) == 6
    assert {frozenset(p) for p in c3.cut(g, 6)} == {frozenset(v) for v in c3.TASKS.values()}
    assert c3.crossing_share(g, c3.cut(g, 6)) == pytest.approx(0.13, abs=0.005)
    assert c3.reading_share(c3.cut(g, 6)) == pytest.approx(0.17, abs=0.005)


def test_splitting_customers_crosses_three_calls():
    assert sum((a in c3.CUSTOMER_SPLIT) != (b in c3.CUSTOMER_SPLIT) for a, b in c3.CUSTOMER_CALLS) == 3


@pytest.mark.parametrize("name, expected", [
    ("SeatHold", (0, 0.17, 1)), ("VenueDesk", (3, 0.67, 3)), ("Purchase", (0, 0.58, 2)), ("Address", (3, 0.67, 3))])
def test_cohesion_metrics(name, expected):
    uses = c3.method_fields(c3.CLASSES[name], name)
    assert (c3.lcom1(uses), round(c3.lcom96b(uses), 2), len(c3.groups(uses))) == expected
    assert metrics.lcom(c3.CLASSES[name], name) == expected[2]


def test_no_field_means_no_lcom96b():
    assert c3.lcom96b(c3.method_fields(c3.CLASSES["TextTools"], "TextTools")) is None


def test_box_office_exercise():
    before = c3.method_fields(c3.BOX_OFFICE, "BoxOffice")
    after = c3.method_fields(c3.BOX_OFFICE_AFTER, "SeatSales")
    assert (c3.lcom1(before), round(c3.lcom96b(before), 2), len(c3.groups(before))) == (6, 0.70, 3)
    assert (c3.lcom1(after), round(c3.lcom96b(after), 2), len(c3.groups(after))) == (0, 0.33, 1)


def test_contract_moves_payments_to_the_main_sequence():
    before, after = c3.module_table(c3.SOURCES), c3.module_table(c3.SOURCES | c3.AFTER)
    assert (before["helpers"]["ca"], before["orders"]["ca"], before["orders"]["ce"]) == (5, 3, 5)
    assert before["payments"]["d"] == pytest.approx(0.67, abs=0.01)
    assert after["payments"]["d"] == after["contracts"]["d"] == 0
    worst = max(before, key=lambda n: before[n]["d"] * c3.CHANGES[n])
    assert worst == "payments"


def test_shared_literals():
    assert list(c3.shared_literals(c3.STATUS_BEFORE)) == [3]
    assert len(c3.shared_literals(c3.STATUS_BEFORE)[3]) == 5
    assert c3.shared_literals(c3.STATUS_AFTER) == {}


def test_double_sales_need_a_gap_and_a_crowd():
    def mean(gap, rate, **kw):
        return np.mean([c3.double_sales(gap, rate, np.random.default_rng(s), **kw) for s in range(40)])
    assert mean(0.2, 20) == pytest.approx(4.0, abs=0.1)
    assert mean(0.2, 1) < 0.2
    assert mean(1.0, 20, atomic=True) == 0


def test_the_event_breaks_the_cycle():
    assert metrics.cycles(metrics.imports_graph(c3.CYCLE)) == [["loyalty", "notifications", "orders"]]
    broken = metrics.imports_graph(c3.CYCLE_BROKEN)
    assert metrics.cycles(broken) == []
    assert (metrics.imports_graph(c3.CYCLE).number_of_edges(), broken.number_of_edges()) == (5, 7)
