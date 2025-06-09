"""Chapter 1: one decision (send the e-mail during or after the purchase) seen as a trade-off."""

from dataclasses import dataclass

import numpy as np

from .backbeat import SERVICE_MS
from .sim import fifo_queue, lognormal_times, poisson_arrivals

WEB_WORKERS = 8      #: purchases processed at the same time
MAIL_WORKERS = 3     #: background workers of the asynchronous variant
PURCHASE_S = (SERVICE_MS["orders"] + SERVICE_MS["payments"]) / 1000
EMAIL_S = SERVICE_MS["notifications"] / 1000


@dataclass
class CheckoutResult:
    response: np.ndarray      #: time the customer waits, in seconds
    email_delay: np.ndarray   #: time between the click and the e-mail, in seconds
    pending: float            #: mean number of e-mails accepted but not sent yet


def checkout(mode, rps, rng, duration=600.0):
    """Simulate purchases at ``rps`` requests per second.

    ``mode="inside"``: the e-mail is sent within the request; ``mode="after"``: the request puts
    the e-mail in a queue read by background workers.
    """
    if mode not in ("inside", "after"):
        raise ValueError(f"unknown mode {mode!r}")
    arrivals = poisson_arrivals(rps, duration, rng)
    purchase = lognormal_times(PURCHASE_S, 0.5, len(arrivals), rng)
    email = lognormal_times(EMAIL_S, 0.5, len(arrivals), rng)
    if mode == "inside":
        web = fifo_queue(arrivals, purchase + email, WEB_WORKERS)
        return CheckoutResult(web.latency, web.latency, 0.0)
    web = fifo_queue(arrivals, purchase, WEB_WORKERS)
    order = np.argsort(web.finish)
    mail = fifo_queue(web.finish[order], email[order], MAIL_WORKERS)
    delay = mail.finish - arrivals[order]
    pending = float((mail.finish - mail.arrivals).sum() / duration)
    return CheckoutResult(web.latency, delay, pending)


#: Scores (0 to 10) of three ways to build Backbeat, on three criteria. Teaching values.
OPTIONS = {
    "monolith": {"simplicity": 9, "peak": 3, "autonomy": 2},
    "services": {"simplicity": 6, "peak": 6, "autonomy": 6},
    "micro": {"simplicity": 2, "peak": 9, "autonomy": 9},
}


def best_option(weights):
    """Option with the highest weighted score. ``weights``: ``{criterion: weight}``."""
    def score(option):
        return sum(weights[c] * v for c, v in OPTIONS[option].items())
    return max(OPTIONS, key=score)
