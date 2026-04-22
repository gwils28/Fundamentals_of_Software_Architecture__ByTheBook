"""Chapter 27: figures quoted in the lectures and exercises."""

import numpy as np
import pytest

from archkit import backbeat
from archkit import ch27_laws as c27


def test_library_is_faster_and_never_fails():
    library, service = c27.fee_latency(10, np.random.default_rng(0))
    assert library == pytest.approx(0.55, abs=0.05)
    assert service == pytest.approx(173, abs=2)
    assert c27.AVAILABILITY ** 10 == pytest.approx(0.99, abs=0.001)


def test_rollout_takes_45_days_with_the_library():
    library, service = c27.rollout([0, 1, 6, 14, 44, 45])
    assert library.tolist() == [0, 0.25, 0.25, 0.75, 0.875, 1]
    assert service.tolist() == [0, 1, 1, 1, 1, 1]


def test_context_flips_the_verdict():
    scores = {k: c27.library_score(w) for k, w in c27.CONTEXTS.items()}
    assert scores["equal"] == pytest.approx(1 / 3)
    assert scores["fees"] == pytest.approx(-0.29, abs=0.01)
    assert scores["qr"] == pytest.approx(0.75)
    assert c27.library_share(np.random.default_rng(0)) == pytest.approx(0.92, abs=0.01)


def test_flip_weight():
    fees = c27.CONTEXTS["fees"]
    assert c27.flip_weight("urgency", fees) == 1
    assert c27.flip_weight("speed", fees) == 5
    assert c27.flip_weight("speed", c27.CONTEXTS["qr"]) is None


def test_outage_loses_sales_or_delays_messages():
    sync, _ = c27.outage("sync")
    accepted, waiting = c27.outage("async")
    assert accepted.sum() - sync.sum() == 600
    assert waiting.max() == 600
    assert (waiting > 0).sum() == 99  # 60 s of outage and about 40 s to catch up


def test_reuse_break_even():
    assert c27.reuse_break_even(concerned=1.0) == float("inf")
    assert c27.reuse_break_even(concerned=0.2) == pytest.approx(260 / 21.6)
    assert np.isfinite(c27.reuse_break_even(concerned=0.87))
    assert c27.reuse_break_even(concerned=0.88) == float("inf")


def test_each_generation_holds_its_own_opening_only():
    def worst(capacity, stage):
        s = backbeat.STAGES[stage]
        return c27.opening_wait(c27.CAPACITY[capacity], s["normal_rps"], s["peak_rps"]).max()

    assert [worst(s, s) for s in c27.CAPACITY] == [0, 0, 0]
    assert worst("network", "festival") == pytest.approx(203, abs=1)
    assert worst("club", "festival") > 1800


def test_stage_fit_and_review_order():
    fit = c27.stage_fit()
    assert fit["modular_monolith", "network"] == (0, 1)
    assert fit["hybrid", "festival"] == (0, 4)
    assert fit["microservices", "festival"] == (4, 5)
    months = {k: round(c27.months_before_review(*v)) for k, v in c27.ASSUMPTIONS.items()}
    assert months == {"releases": 25, "peak": 36, "services": 110, "teams": 35, "schema": 27}
