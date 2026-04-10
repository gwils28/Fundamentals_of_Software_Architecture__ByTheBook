"""Chapter 25: figures quoted in the notebooks, and the real measurement on a small scale."""
import numpy as np
import pytest

from archkit import ch25_negotiation as c25
from archkit.i18n import set_lang
from archkit.sim import downtime_minutes


def test_nines_in_minutes():
    set_lang("en")
    assert c25.duration(downtime_minutes(c25.nines(5))) == "5 min 15 s"
    assert c25.duration(downtime_minutes(c25.nines(3))) == "8 h 46 min"
    assert 60 * downtime_minutes(c25.nines(3), days=1) == pytest.approx(86.4)


def test_the_bank_caps_the_purchase():
    assert downtime_minutes(c25.path_availability(0.99999)) / 60 == pytest.approx(9.1, abs=0.05)
    assert downtime_minutes(c25.path_availability()) / 60 == pytest.approx(26.2, abs=0.1)


def test_common_failures_cap_redundancy():
    assert c25.copies(2, common=0) == pytest.approx(0.9999)
    assert c25.copies(6) - c25.copies(3) < 1e-6


def test_cost_of_dividing():
    assert sum(c25.flow_cost(size, 5) for size, _ in c25.FLOWS.values()) == 945
    assert sum(c25.flow_cost(*flow) for flow in c25.FLOWS.values()) == 143


def test_measurement():
    wait, _ = c25.measure("call", purchases=6, outage=(2, 4))
    queued, sent = c25.measure("queue", purchases=6, outage=(2, 4))
    assert np.median(wait) > 10 * np.median(queued)
    assert not np.isnan(sent).any()


def test_bottleneck():
    assert c25.max_load("today") == (250, "db")
    assert c25.max_load("mesh")[0] == pytest.approx(275)
    assert c25.max_load("cache") == (700, "web")


def test_calendar():
    monday = [(10.0, 10.5), (11.5, 12.0), (14.5, 15.5), (16.5, 17.0)]
    assert c25.focus_hours(monday) == 0
    assert c25.focus_hours(c25.group(monday)) == 5
    assert c25.week_focus(c25.WEEK) == pytest.approx(9.75)
    assert c25.week_focus(c25.tidy_week()) == pytest.approx(31)


def test_group_keeps_the_meetings_apart():
    rng = np.random.default_rng(0)
    for n in range(9):
        day = c25.group(c25.random_day(n, rng))
        assert len(day) == n
        assert all(a[1] <= b[0] + 1e-9 for a, b in zip(day, day[1:]))


def test_price_of_the_opening():
    assert c25.lost_requests(0, 10) == pytest.approx(169_264, abs=5)
    assert c25.lost_requests(0, 10) / c25.lost_requests(None, 60) == pytest.approx(1.2, abs=0.05)
    assert c25.lost_requests(0, 10, "festival") / c25.lost_requests(None, 60, "festival") == pytest.approx(3, abs=0.05)
