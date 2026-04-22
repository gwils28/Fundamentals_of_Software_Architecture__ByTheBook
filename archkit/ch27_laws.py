"""Chapter 27: the three laws put to the test once more, and the journey of Backbeat seen as a whole."""

import numpy as np

from .sim import lognormal_times

# ------------------------------------------------------------------ shared library or shared service
FEE_LIBRARY_MS = 0.05     #: fee computation inside the process
FEE_SERVICE_MS = 6.0      #: same computation behind a network call
AVAILABILITY = 0.999      #: of the fee service


def fee_latency(calls, rng, n=20_000, slow_share=0.01, slow_ms=120.0):
    """95th percentile (ms) of ``calls`` successive fee computations: ``(library, service)``.

    One network call in 100 is slow; the library has no such tail.
    """
    service = lognormal_times(FEE_SERVICE_MS, 0.5, (n, calls), rng)
    service[rng.uniform(size=service.shape) < slow_share] = slow_ms
    library = lognormal_times(FEE_LIBRARY_MS, 0.2, (n, calls), rng)
    return tuple(float(np.percentile(x.sum(axis=1), 95)) for x in (library, service))


#: Days between two releases of the eight applications that apply the fee rule.
RELEASE_EVERY = {"sales": 1, "web": 1, "mobile": 14, "counter": 30, "settlement": 7, "reporting": 7, "refunds": 7,
                 "partners": 45}


def rollout(days, first=1):
    """Share of the applications that use a new rule, day by day: ``(library, service)``.

    The service is deployed on day ``first`` for everybody. The library is published the same day, and each
    application picks it up at its next release (the calendars start together on day 0).
    """
    days = np.asarray(days)
    periods = np.array(list(RELEASE_EVERY.values()))
    pickup = np.ceil(first / periods) * periods
    return (days[:, None] >= pickup).mean(axis=1), (days >= first).astype(float)


#: +1 when the library does better, -1 when the service does better (our judgement, factor by factor).
LIBRARY_EDGE = {"languages": -1, "urgency": -1, "versions": 1, "speed": 1, "failures": 1, "operations": 1}
FACTORS = list(LIBRARY_EDGE)

#: Importance (0 to 5) of each factor in three contexts of Backbeat, in the order of ``FACTORS``.
CONTEXTS = {
    "equal": (1, 1, 1, 1, 1, 1),
    "fees": (4, 5, 1, 1, 2, 1),
    "qr": (1, 1, 3, 4, 5, 2),
}


def library_score(weights):
    """Weighted balance: positive when the library wins, between -1 and 1."""
    w = np.asarray(weights, float)
    return float(w @ np.array(list(LIBRARY_EDGE.values())) / w.sum())


def library_share(rng, draws=20_000):
    """Share of random sets of weights for which the library wins."""
    w = rng.uniform(size=(draws, len(FACTORS)))
    return float((w @ np.array(list(LIBRARY_EDGE.values())) > 0).mean())


# ------------------------------------------------------------------ synchronous or asynchronous
def outage(mode, rate=10, duration=400, down=(100, 160), drain=25):
    """Sales during an outage of the e-mail service, second by second.

    ``"sync"``: a purchase needs the e-mail service, so it fails during the outage. ``"async"``: the message
    waits in a queue emptied at ``drain`` messages per second. Returns ``(purchases accepted per second,
    messages waiting)``.
    """
    seconds = np.arange(duration)
    is_down = (seconds >= down[0]) & (seconds < down[1])
    if mode == "sync":
        return np.where(is_down, 0, rate), np.zeros(duration)
    waiting, history = 0.0, np.zeros(duration)
    for s in seconds:
        waiting = max(waiting + rate - (0 if is_down[s] else drain), 0)
        history[s] = waiting
    return np.full(duration, rate), history


# ------------------------------------------------------------------ first corollary: reuse
def reuse_cost(changes, consumers=8, concerned=1.0, write=40.0, change=4.0, check=3.0, abstraction=1.5):
    """Hours spent in one year on a piece of code used by several teams: ``(shared, copied)``.

    Shared: written once (more carefully, hence ``abstraction``), but every consumer checks every change.
    Copied: written by each consumer, and changed only by those that the change concerns.
    """
    changes = np.asarray(changes, float)
    shared = write * abstraction + changes * (change + consumers * check)
    copied = consumers * write + changes * concerned * consumers * change
    return shared, copied


def reuse_break_even(**kw):
    """Number of changes per year beyond which sharing costs more (``inf`` if it never does)."""
    s0, c0 = reuse_cost(0, **kw)
    s1, c1 = reuse_cost(1, **kw)
    extra = (s1 - s0) - (c1 - c0)
    return (c0 - s0) / extra if extra > 0 else float("inf")


# ------------------------------------------------------------------ third law: positions on a spectrum
#: Position (0 to 1) of four decisions of Backbeat at the three stages. A way to summarise, not a measure.
SPECTRUM = {
    "data": (0.05, 0.30, 0.55),
    "deploy": (0.03, 0.10, 0.50),
    "talk": (0.05, 0.10, 0.55),
    "govern": (0.10, 0.45, 0.70),
}

# ------------------------------------------------------------------ the journey
#: Seat holds per second that each generation of the seating component can sustain (invented orders of magnitude).
CAPACITY = {"club": 320, "network": 1_500, "festival": 8_000}


def opening_wait(capacity, normal, peak, opens_at=60, decay=120.0, duration=900):
    """Waiting time (seconds) at each second of a sale opening, for a given capacity (fluid queue)."""
    seconds = np.arange(duration)
    rate = np.where(seconds < opens_at, normal, normal + (peak - normal) * np.exp(-(seconds - opens_at) / decay))
    waiting, out = 0.0, np.zeros(duration)
    for s in seconds:
        waiting = max(waiting + rate[s] - capacity, 0.0)
        out[s] = waiting / capacity
    return out


#: Assumptions behind the festival architecture: (value today, growth per year, value that reopens the decision).
ASSUMPTIONS = {
    "releases": (3.0, 1.15, 4.0),
    "peak": (6000, 1.10, 8000),
    "services": (5, 1.10, 12),
    "teams": (7, 1.20, 12),
    "schema": (2, 1.50, 5),
}


def months_before_review(value, growth, limit):
    """Months before a quantity growing by a constant factor per year reaches its limit."""
    return 12 * np.log(limit / value) / np.log(growth)


def stage_fit():
    """Gap between four architectures and the needs of Backbeat at each stage.

    Returns ``{(architecture, stage): (missing stars, cost)}``. Needs and method come from chapter 19: at the
    festival stage, each group of needs is judged separately, and the hybrid answers each with its own style.
    """
    from . import ch19_choosing as c19
    from . import styles

    hybrid = {"core": "service_based", "opening": "space_based", "after": "event_driven"}
    out = {}
    for name in ("layered", "modular_monolith", "hybrid", "microservices"):
        for stage in ("club", "network", "festival"):
            if stage == "festival":
                groups = {g: {c: c19.merged_needs(c19.QUANTA[g])[c] for c in c19.DRIVERS[g]} for g in c19.QUANTA}
            else:
                groups = {g: c19.STAGE_NEEDS[stage] for g in (hybrid if name == "hybrid" else ["core"])}
            used = {g: hybrid[g] if name == "hybrid" else name for g in groups}
            gap = [c19.missing(groups[g], styles.ratings(used[g])) for g in groups]
            # at the first two stages the needs are those of a single group: do not count them three times
            total = sum(gap) if stage == "festival" else max(gap)
            out[name, stage] = (total, max(styles.cost(s) for s in used.values()))
    return out


# ------------------------------------------------------------------ exercises
def flip_weight(factor, weights):
    """Weight of ``factor`` at which the balance between library and service reaches zero (``None`` if never)."""
    others = sum(w * LIBRARY_EDGE[f] for f, w in zip(FACTORS, weights) if f != factor)
    needed = -others / LIBRARY_EDGE[factor]
    return abs(needed) if needed >= 0 else None  # abs: no "-0"
