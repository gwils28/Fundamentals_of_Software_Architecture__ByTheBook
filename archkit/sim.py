"""Small simulation toolbox: arrivals, queues, latency, failures.

Everything takes a ``numpy.random.Generator`` so that each figure is reproducible. Times are in
seconds unless stated otherwise.
"""

import heapq
from dataclasses import dataclass, field
from math import factorial

import numpy as np


# ------------------------------------------------------------------ load
def poisson_arrivals(rate, duration, rng):
    """Arrival times of a Poisson process (``rate`` per second) on [0, duration)."""
    n = rng.poisson(rate * duration)
    return np.sort(rng.uniform(0, duration, n))


def varying_arrivals(rate_fn, peak, duration, rng):
    """Arrivals with a time-varying rate, by thinning. ``peak`` must bound ``rate_fn``."""
    times = poisson_arrivals(peak, duration, rng)
    rates = np.asarray(rate_fn(times), float)
    if np.any(rates > peak * (1 + 1e-9)):
        raise ValueError("rate_fn exceeds peak")
    return times[rng.uniform(0, peak, len(times)) < rates]


def lognormal_times(mean, cv, size, rng):
    """Positive, right-skewed durations with a given mean and coefficient of variation."""
    s2 = np.log(1 + cv**2)
    return rng.lognormal(np.log(mean) - s2 / 2, np.sqrt(s2), size)


# ------------------------------------------------------------------ queues
@dataclass
class QueueResult:
    arrivals: np.ndarray
    start: np.ndarray     #: nan when the request was rejected
    finish: np.ndarray

    @property
    def accepted(self):
        return ~np.isnan(self.start)

    @property
    def latency(self):
        """Waiting plus service time of the accepted requests."""
        return (self.finish - self.arrivals)[self.accepted]

    @property
    def rejected_share(self):
        return float(1 - self.accepted.mean()) if len(self.arrivals) else 0.0


def fifo_queue(arrivals, services, servers=1, capacity=None):
    """First come, first served queue with ``servers`` workers.

    ``capacity``: maximum number of requests in the system; beyond it, a request is rejected.
    """
    arrivals, services = np.asarray(arrivals, float), np.asarray(services, float)
    free = [0.0] * servers
    heapq.heapify(free)
    inside = []                                   # finish times of the requests still present
    start, finish = np.full(len(arrivals), np.nan), np.full(len(arrivals), np.nan)
    for i, (a, s) in enumerate(zip(arrivals, services)):
        while inside and inside[0] <= a:
            heapq.heappop(inside)
        if capacity is not None and len(inside) >= capacity:
            continue
        begin = max(a, heapq.heappop(free))
        start[i], finish[i] = begin, begin + s
        heapq.heappush(free, finish[i])
        heapq.heappush(inside, finish[i])
    return QueueResult(arrivals, start, finish)


def mmc_wait(rate, mean_service, servers):
    """Mean waiting time of an M/M/c queue (Erlang C); infinite when overloaded."""
    load = rate * mean_service
    rho = load / servers
    if rho >= 1:
        return float("inf")
    last = load**servers / factorial(servers) / (1 - rho)
    p_wait = last / (sum(load**k / factorial(k) for k in range(servers)) + last)
    return p_wait * mean_service / (servers - load)


# ------------------------------------------------------------------ availability
def availability_series(parts):
    """All parts are needed: multiply the availabilities."""
    return float(np.prod(parts))


def availability_parallel(parts):
    """One part is enough: multiply the unavailabilities (independent failures)."""
    return float(1 - np.prod(1 - np.asarray(parts, float)))


def downtime_minutes(availability, days=365):
    """Expected downtime over a period, in minutes."""
    return (1 - availability) * days * 24 * 60


# ------------------------------------------------------------------ discrete events
@dataclass
class Simulator:
    """Minimal discrete-event engine: ``at(delay, fn, *args)`` then ``run()``."""

    now: float = 0.0
    log: list = field(default_factory=list)
    _events: list = field(default_factory=list)
    _n: int = 0

    def at(self, delay, fn, *args):
        """Call ``fn(*args)`` after ``delay`` seconds of simulated time."""
        if delay < 0:
            raise ValueError("cannot schedule in the past")
        heapq.heappush(self._events, (self.now + delay, self._n, fn, args))
        self._n += 1

    def note(self, *row):
        """Append ``(now, *row)`` to the log."""
        self.log.append((self.now, *row))

    def run(self, until=float("inf")):
        while self._events and self._events[0][0] <= until:
            self.now, _, fn, args = heapq.heappop(self._events)
            fn(*args)
        return self
