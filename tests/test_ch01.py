"""Chapter 1: figures quoted in the notebooks."""
import numpy as np
import pytest

from archkit import ch01_intro as c1


def test_deferred_email_shortens_the_wait_under_load():
    inside = c1.checkout("inside", 28, np.random.default_rng(1))
    after = c1.checkout("after", 28, np.random.default_rng(1))
    assert np.percentile(after.response, 95) < np.percentile(inside.response, 95)
    assert after.pending > inside.pending == 0


def test_capacity_quoted_in_the_exercises():
    assert c1.WEB_WORKERS / (c1.PURCHASE_S + c1.EMAIL_S) == pytest.approx(30.8, abs=0.05)
    assert c1.WEB_WORKERS / c1.PURCHASE_S == pytest.approx(40)


def test_best_option_depends_on_the_weights():
    assert c1.best_option({"simplicity": 5, "peak": 1, "autonomy": 1}) == "monolith"
    assert c1.best_option({"simplicity": 1, "peak": 5, "autonomy": 1}) == "micro"


def test_unknown_mode():
    with pytest.raises(ValueError):
        c1.checkout("never", 1, np.random.default_rng(0))
