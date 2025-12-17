"""Chapter 16: bottlenecks, elastic processing units, data pumps, cache models, seat collisions.

Every parameter is invented for teaching. Times are in seconds unless the name says otherwise.
"""

from bisect import insort
from collections import OrderedDict, deque
from dataclasses import dataclass
from math import ceil

import numpy as np

from .backbeat import STAGES, sale_opening
from .sim import poisson_arrivals

# ------------------------------------------------------------------ the bottleneck moves
#: Requests per second that one server of each tier can absorb.
TIER_RPS = {"web": 300, "app": 300, "db": 1500}
#: Successive reactions of the team: number of servers per tier.
SCALING_STEPS = {
    "start": {"web": 2, "app": 3, "db": 1},
    "web": {"web": 24, "app": 3, "db": 1},
    "app": {"web": 24, "app": 24, "db": 1},
    "db": {"web": 24, "app": 24, "db": 2},
}


def tier_capacity(step):
    """``{tier: requests per second}`` after a scaling step."""
    return {tier: n * TIER_RPS[tier] for tier, n in SCALING_STEPS[step].items()}


def bottleneck(step):
    """Tier that limits the whole chain."""
    capacity = tier_capacity(step)
    return min(capacity, key=capacity.get)


def scalability(n, contention=0.0, coherence=0.0):
    """Speed-up of ``n`` nodes (Gunther's universal scalability law).

    ``contention``: share of the work done one at a time; ``coherence``: cost of keeping each pair
    of nodes in agreement. With both at zero, the speed-up is ``n``.
    """
    n = np.asarray(n, float)
    return n / (1 + contention * (n - 1) + coherence * n * (n - 1))


# ------------------------------------------------------------------ fluid queues
@dataclass
class Flow:
    times: np.ndarray
    demand: np.ndarray     #: arrivals per second
    capacity: np.ndarray   #: maximum work per second
    backlog: np.ndarray    #: items waiting
    wait: np.ndarray       #: waiting time of an item arriving at that moment


def fluid_queue(times, demand, capacity):
    """First come, first served queue seen as a fluid: only the averages, no random noise."""
    dt = times[1] - times[0]
    backlog, served, level = np.zeros(len(times)), np.zeros(len(times)), 0.0
    for i, (d, c) in enumerate(zip(demand, capacity)):
        done = min(level + d * dt, c * dt)
        level += d * dt - done
        backlog[i], served[i] = level, done
    arrived, done = np.cumsum(demand) * dt, np.cumsum(served)
    # an item leaves when the cumulated work reaches its rank; the tail continues at the last pace
    ranks = np.minimum(arrived, done[-1])
    leaves = np.interp(ranks, done, times) + (arrived - ranks) / capacity[-1]
    return Flow(times, demand, capacity, backlog, np.maximum(leaves - times, 0))


UNIT_RPS = 250        #: requests per second of one processing unit
TARGET_LOAD = 0.7     #: the deployment manager aims at 70 % of use
OPENS_AT = 600.0      #: opening of the sale, in the simulated window


def opening_times(duration=1800.0, dt=1.0):
    return np.arange(0, duration, dt)


def units_needed(rps):
    """Units required to serve ``rps`` at the target load."""
    return max(2, ceil(rps / (UNIT_RPS * TARGET_LOAD)))


def deployment_manager(times, demand, start_delay=60.0, period=15.0, cooldown=300.0, floor_from=None, floor_units=0):
    """Number of running units, second by second.

    Every ``period`` the manager looks at the traffic and asks for the units it needs; a new unit
    answers after ``start_delay``. Units are stopped only when they have been too many for ``cooldown``
    seconds. ``floor_from`` / ``floor_units``: units kept ready from a given time (planned warm-up).
    """
    running, orders = 2, deque()
    units, next_check, last_useful = np.zeros(len(times)), 0.0, 0.0
    for i, now in enumerate(times):
        while orders and orders[0][0] <= now:
            running += orders.popleft()[1]
        if now >= next_check:
            next_check += period
            wanted = units_needed(demand[i])
            if floor_from is not None and floor_from <= now <= OPENS_AT:
                wanted = max(wanted, floor_units)
            coming = sum(n for _, n in orders)
            if wanted > running + coming:
                orders.append((now + start_delay, wanted - running - coming))
            if wanted >= running or orders:
                last_useful = now
            elif now - last_useful >= cooldown:
                running, last_useful = wanted, now
        units[i] = running
    return units


def opening(mode, start_delay=60.0, ready=None):
    """Opening of a festival sale. ``mode``: ``database`` (fixed capacity), ``reactive`` or ``planned``.

    ``ready``: units requested in advance in planned mode (by default, enough for the whole peak).
    """
    stage = STAGES["festival"]
    times = opening_times()
    demand = sale_opening(stage["normal_rps"], stage["peak_rps"], OPENS_AT)(times)
    if mode == "database":
        return fluid_queue(times, demand, np.full(len(times), float(TIER_RPS["db"]))), None
    if mode == "reactive":
        units = deployment_manager(times, demand, start_delay)
    elif mode == "planned":
        units = deployment_manager(times, demand, start_delay, floor_from=OPENS_AT - 300,
                                   floor_units=ready or units_needed(stage["peak_rps"]))
    else:
        raise ValueError(f"unknown mode {mode!r}")
    return fluid_queue(times, demand, units * UNIT_RPS), units


# ------------------------------------------------------------------ data pump
WRITE_SHARE = 0.15    #: share of the requests that change a seat, hence feed the pump
WRITER_RPS = 200      #: database updates per second of one data writer


def pump(writers):
    """Queue between the grid and the database during the opening."""
    stage = STAGES["festival"]
    times = opening_times()
    updates = WRITE_SHARE * sale_opening(stage["normal_rps"], stage["peak_rps"], OPENS_AT)(times)
    return fluid_queue(times, updates, np.full(len(times), float(writers * WRITER_RPS)))


# ------------------------------------------------------------------ cache models
LOCAL_MS, REMOTE_MS = 0.05, 1.5     #: read in local memory, read over the network


def popularity(rows, exponent):
    """Zipf popularity: row number k is asked in proportion to 1 / k ** exponent."""
    w = np.arange(1, rows + 1) ** -float(exponent)
    return w / w.sum()


@dataclass
class CacheResult:
    latency_ms: float    #: mean read latency
    stale: float         #: share of the reads that return an outdated value
    rows_per_unit: int   #: rows held in the memory of one unit


def cache_model(model, rng, units=8, rows=5000, front=500, rps=2000, writes=0.05, rl=0.1, duration=40.0):
    """Reads and writes on a cache shared by ``units`` processing units.

    ``replicated``: every unit holds everything, an update reaches the others after ``rl``.
    ``distributed``: one central cache. ``near``: a small local cache (least recently used rows
    evicted) in front of the central one, without any invalidation message between units.
    """
    if model not in ("replicated", "distributed", "near"):
        raise ValueError(f"unknown model {model!r}")
    times = poisson_arrivals(rps, duration, rng)
    unit = rng.integers(units, size=len(times))
    row = rng.choice(rows, size=len(times), p=popularity(rows, 0.9))
    is_write = rng.random(len(times)) < writes
    version = np.zeros(rows, int)
    recent = {}                                           # row -> (time, unit) of the latest updates
    fronts = [OrderedDict() for _ in range(units)]
    cost, stale, reads = 0.0, 0, 0
    for now, u, r, w in zip(times, unit, row, is_write):
        local = fronts[u]
        if w:
            version[r] += 1
            recent.setdefault(r, deque(maxlen=20)).append((now, u))
        else:
            reads += 1
            if model == "replicated":
                cost += LOCAL_MS
                stale += any(now - when < rl and who != u for when, who in recent.get(r, ()))
                continue
            if model == "distributed":
                cost += REMOTE_MS
                continue
            if r in local:
                cost += LOCAL_MS
                stale += local[r] < version[r]
                local.move_to_end(r)
                continue
            cost += REMOTE_MS
        local[r] = version[r]
        local.move_to_end(r)
        if len(local) > front:
            local.popitem(last=False)
    held = {"replicated": rows, "distributed": 0, "near": front}[model]
    return CacheResult(cost / reads, stale / reads, held)


# ------------------------------------------------------------------ data collisions
def book_estimate(rate, units, rows, rl):
    """Collisions per second with the formula of Richards and Ford: N * UR^2 / S * RL."""
    return units * rate**2 / rows * rl


def collision_estimate(rate, units, rows, rl):
    """Collisions per second derived in the lecture; ``rate`` is the total of all units."""
    return rate**2 * rl * (units - 1) / units / rows


def collision_share(rate, units, rows, rl):
    """Share of the updates that collide."""
    return collision_estimate(rate, units, rows, rl) / rate


#: Data of Backbeat during an opening: rows, updates per second (invented), about 1 kB per row.
DATASETS = {
    "catalogue": (3_000, 0.1),
    "prices": (6_000, 0.6),
    "seats": (20_000, 900),
    "counters": (300, 900),
    "profiles": (2_000_000, 25),
}
ROWS_100_MB = 100_000       #: 100 MB with rows of 1 kB
MAX_SHARE = 0.001           #: collisions accepted by Backbeat, as a share of the updates


def effective_rows(weights):
    """Number of equally popular rows that would collide as often as these ones."""
    return 1 / np.sum(np.asarray(weights) ** 2)


def count_collisions(rate, units, rows, rl, duration, rng, weights=None):
    """Simulated collisions per second: pairs of updates of one row, on two units, less than ``rl`` apart."""
    times = poisson_arrivals(rate, duration, rng)
    row = rng.choice(rows, size=len(times), p=weights)
    unit = rng.integers(units, size=len(times))
    order = np.lexsort((times, row))
    times, row, unit = times[order], row[order], unit[order]
    total, shift = 0, 1
    while shift < len(times):
        close = (row[shift:] == row[:-shift]) & (times[shift:] - times[:-shift] < rl)
        if not close.any():
            break
        total += int((close & (unit[shift:] != unit[:-shift])).sum())
        shift += 1
    return total / duration


def last_write_wins(start, a, b):
    """Two units update the same counter before replication. Returns the states shown in the lecture."""
    return [(start, start), (start - a, start), (start - a, start - b), (start - b, start - a)]


class VersionedCache:
    """Central cache where a write is accepted only if nobody wrote since the read (optimistic lock)."""

    def __init__(self, **values):
        self._data = {k: (v, 0) for k, v in values.items()}

    def get(self, key):
        """``(value, version)``"""
        return self._data[key]

    def put_if(self, key, value, version):
        """Write if ``version`` is still the current one. Returns ``True`` when accepted."""
        if self._data[key][1] != version:
            return False
        self._data[key] = (value, version + 1)
        return True


def sell_seats(rng, rl, seats=5000, holds=3000, rate=400.0, units=10, choice="random", top=100):
    """Hold ``holds`` seats of a hall and return the number of seats promised twice.

    Each unit only sees the holds of the others after ``rl``. ``choice``: customers take any seat that
    looks free (``random``) or one of the ``top`` best ones (``best``). With ``owner``, each seat belongs
    to one unit, which receives every request about it: its view is never late.
    """
    if choice not in ("random", "best", "owner"):
        raise ValueError(f"unknown choice {choice!r}")
    times = np.cumsum(rng.exponential(1 / rate, holds))
    unit = rng.integers(units, size=holds)
    free, recent, doubles = list(range(seats)), deque(), 0
    delay = 0.0 if choice == "owner" else rl
    for now, u in zip(times, unit):
        while recent and now - recent[0][0] >= delay:
            recent.popleft()
        looks_free = [s for _, who, s in recent if who != u]
        if choice == "random":
            pick = int(rng.integers(len(free) + len(looks_free)))
            seat = free[pick] if pick < len(free) else looks_free[pick - len(free)]
        else:
            visible = free[:top]
            for s in looks_free:
                insort(visible, s)
            seat = visible[int(rng.integers(min(top, len(visible))))]
        if seat in looks_free:
            doubles += 1
        else:
            free.remove(seat)
        recent.append((now, u, seat))
    return doubles


# ------------------------------------------------------------------ governance
#: Limits written by the architects of Backbeat.
LIMITS = {"memory_mb": 100, "total_memory_mb": 2000, "sync_s": 30, "queue_depth": 20_000, "db_reads_per_min": 10}


def sync_times(cache_log, db_log):
    """``{request id: seconds between the cache update and the database commit}``.

    An update that never reached the database gets infinity: it is the case that matters most.
    """
    return {rid: db_log.get(rid, float("inf")) - when for rid, when in cache_log.items()}


def grid_violations(measures, limits=LIMITS):
    """Fitness function: ``[(name, measure, value, limit)]`` for every limit exceeded."""
    out = []
    for name, m in measures.items():
        values = dict(m, total_memory_mb=m["memory_mb"] * m["instances"])
        out += [(name, key, values[key], limit) for key, limit in limits.items() if values.get(key, 0) > limit]
    return out


#: One minute of telemetry for each family of processing units (invented).
MEASURES = {
    "seating": {"memory_mb": 38, "instances": 35, "sync_s": 12, "queue_depth": 3_100, "db_reads_per_min": 0},
    "catalogue": {"memory_mb": 85, "instances": 30, "sync_s": 4, "queue_depth": 40, "db_reads_per_min": 2},
    "orders": {"memory_mb": 60, "instances": 12, "sync_s": 95, "queue_depth": 41_000, "db_reads_per_min": 1},
    "history": {"memory_mb": 140, "instances": 4, "sync_s": 3, "queue_depth": 10, "db_reads_per_min": 55},
}
