"""Chapter 2: figures quoted in the notebooks."""
import numpy as np
import pytest

from archkit import backbeat
from archkit import ch02_thinking as c2


def test_barcode_is_closer_to_architecture_despite_modest_trade_offs():
    assert c2.position(c2.DECISIONS["barcode"]) > 5
    assert c2.position(c2.DECISIONS["barcode"], (0, 0, 1)) < 5


def test_ripple_of_the_catalogue():
    ripple = c2.ripple(backbeat.graph())
    assert ripple["catalogue"] == (3, 2)
    assert ripple["reporting"] == (0, 0)


def test_breadth_rises_then_falls():
    one, eight, sixty = (c2.breadth_value(b, np.random.default_rng(1))[0] for b in (1, 8, 60))
    assert (one, eight, sixty) == pytest.approx((0.50, 0.76, 0.69), abs=0.005)
    built = [c2.breadth_value(b, np.random.default_rng(1))[1] for b in (1, 3, 8)]
    assert max(built) == built[1]
    with pytest.raises(ValueError):
        c2.breadth_value(0, np.random.default_rng(1))


def test_expected_costs():
    assert c2.exposure("venue_offline") == pytest.approx(0.4)
    assert c2.exposure("bad_deploy") == 48
    assert min(c2.RISKS, key=c2.exposure) == max(c2.RISKS, key=lambda r: c2.RISKS[r][2])


def test_topics_known_level_off():
    years, topics = c2.topics_known(lambda day: 1 / 3)
    assert topics[-1] == pytest.approx(50, abs=1)
    assert years[-1] == 4


def test_topic_sends_useless_fields():
    extra = c2.excess_fields(c2.NEEDS | {"partner": {"venue_id", "sold_at"}})
    assert len(extra["partner"]) == 6
    assert "customer_email" in extra["reporting"]


def test_scaling_each_queue():
    peak = {p: c2.scale_consumers(p, np.random.default_rng(4))[1]["reporting"].max() for p in ("fixed", "same", "own")}
    assert peak["own"] < 2200 < 7000 < peak["same"] < 8000 < 19000 < peak["fixed"]
    with pytest.raises(ValueError):
        c2.scale_consumers("never", np.random.default_rng(0))


def test_bottleneck_trap():
    ready, kept = c2.deliveries("architect", np.random.default_rng(3))
    _, given = c2.deliveries("team", np.random.default_rng(3))
    assert (len(ready), (kept <= 26).sum(), len(given)) == (130, 109, 120)
    assert c2.architect_load(0.125) == pytest.approx(1)
    assert c2.architect_load(0.30) == pytest.approx(2.4)
    with pytest.raises(ValueError):
        c2.deliveries("nobody", np.random.default_rng(0))
