"""Chapter 18: granularity, network hops, circuit breaker, sagas, quanta, coupling checks.

Every parameter is invented for teaching. Times are in seconds unless the name says otherwise.
"""

import heapq
from collections import deque
from dataclasses import dataclass, field
from itertools import permutations

import networkx as nx
import numpy as np

from .backbeat import MODULES
from .sim import availability_parallel, lognormal_times, poisson_arrivals

# ------------------------------------------------------------------ granularity
#: Calls between modules for one purchase (invented volumes on the dependencies of Backbeat).
CALLS = {
    ("orders", "seating"): 3, ("orders", "payments"): 2, ("orders", "pricing"): 2, ("orders", "catalogue"): 1,
    ("orders", "tickets"): 1, ("pricing", "catalogue"): 3, ("seating", "catalogue"): 2,
    ("tickets", "notifications"): 2, ("settlement", "orders"): 1, ("settlement", "payments"): 1,
    ("reporting", "orders"): 1, ("reporting", "settlement"): 2,
}
#: Pairs that must succeed or fail together.
TRANSACTIONS = [("orders", "seating"), ("orders", "payments")]
TRANSACTION_COST = 5     #: a transaction across services is as heavy as five calls
#: Changes per month of each module.
CHANGES = {"catalogue": 4, "seating": 6, "pricing": 8, "orders": 5, "payments": 2, "tickets": 3,
           "notifications": 3, "settlement": 2, "reporting": 6}

#: The five domain services that Backbeat runs since chapter 14.
FIVE_DOMAINS = [["catalogue", "pricing"], ["seating"], ["orders", "payments"], ["tickets", "notifications"],
                ["settlement", "reporting"]]


def partitions(items):
    """Every way to split ``items`` into groups."""
    if not items:
        yield []
        return
    first, rest = items[0], items[1:]
    for smaller in partitions(rest):
        yield [[first], *smaller]
        for i, group in enumerate(smaller):
            yield [*smaller[:i], [first, *group], *smaller[i + 1:]]


def coordination(split):
    """Cost of the network: calls and transactions that cross a service boundary, for one purchase."""
    home = {m: i for i, group in enumerate(split) for m in group}
    calls = sum(n for (a, b), n in CALLS.items() if home[a] != home[b])
    return calls + TRANSACTION_COST * sum(home[a] != home[b] for a, b in TRANSACTIONS)


def entanglement(split):
    """Mean number of modules to retest and redeploy when one module changes."""
    return sum(CHANGES[m] * len(group) for group in split for m in group) / sum(CHANGES.values())


def score_all_splits(modules=MODULES):
    """``(splits, coordination, entanglement, number of services)`` for all possible splits."""
    splits = list(partitions(list(modules)))
    return (splits, np.array([coordination(s) for s in splits]), np.array([entanglement(s) for s in splits]),
            np.array([len(s) for s in splits]))


def pareto_front(x, y):
    """Indices of the points that no other point beats on both axes, sorted by ``x``."""
    front, best = [], np.inf
    for i in np.lexsort((y, x)):
        if y[i] < best - 1e-12:
            front.append(int(i))
            best = y[i]
    return front


# ------------------------------------------------------------------ data isolation
#: Tables, their owner, and the services that would read them if the database were shared.
TABLES = {
    "concerts": ("catalogue", ["pricing", "seating", "orders", "tickets", "settlement", "reporting"]),
    "seats": ("seating", ["orders", "tickets", "reporting"]),
    "prices": ("pricing", ["orders", "settlement", "reporting"]),
    "purchases": ("orders", ["payments", "tickets", "settlement", "reporting", "notifications"]),
    "charges": ("payments", ["orders", "settlement", "reporting"]),
    "tickets": ("tickets", ["notifications", "reporting"]),
    "messages": ("notifications", []),
    "transfers": ("settlement", ["reporting"]),
}


def table_usage(shared=True):
    """Matrix services x tables: 2 = owner, 1 = direct reader, 0 = no access."""
    m = np.zeros((len(MODULES), len(TABLES)), int)
    for j, (owner, readers) in enumerate(TABLES.values()):
        m[MODULES.index(owner), j] = 2
        if shared:
            for r in readers:
                m[MODULES.index(r), j] = 1
    return m


# ------------------------------------------------------------------ the price of a hop
WORK_S = 0.06      #: useful work of one request, whatever the number of services
HOP_S = 0.006      #: network, serialisation and access check for one call


#: Exercise on availability: services that one purchase must reach synchronously, design after design.
#: A tuple counts as two independent copies of the same service.
PURCHASE_CHAINS = [
    ["orders", "seating", "payments", "pricing", "catalogue", "tickets", "notifications"],
    ["orders", "seating", "payments", "pricing", "catalogue"],
    ["orders", "seating", "payments"],
    ["orders", ("seating", "seating"), "payments"],
]


def chain_availability(chain, one=0.999):
    """Availability of a purchase that needs every element of ``chain``."""
    return float(np.prod([availability_parallel([one] * len(e)) if isinstance(e, tuple) else one for e in chain]))


def split_latency(services, size, rng):
    """Response times when the same work is spread over a chain of ``services``: only the hops are added."""
    work = lognormal_times(WORK_S, 0.5, size, rng)
    return work + lognormal_times(HOP_S, 1.5, (size, services - 1), rng).sum(axis=1)


def slow_answer_probability(services, one=0.01):
    """Chance that at least one of ``services`` called in parallel is in its slowest ``one`` share."""
    return 1 - (1 - one) ** np.asarray(services)


# ------------------------------------------------------------------ circuit breaker, bulkhead
class CircuitBreaker:
    """Stop calling a sick service.

    ``closed``: calls go through. After ``threshold`` failures among the last ``window`` answers, the
    breaker is ``open``: calls are refused at once. After ``cooldown`` seconds, one trial call decides.
    """

    def __init__(self, threshold=0.5, window=20, cooldown=10.0):
        self.threshold, self.cooldown = threshold, cooldown
        self.answers = deque(maxlen=window)
        self.state, self.opened_at = "closed", None
        self.history = [(0.0, "closed")]

    def _switch(self, state, now):
        self.state = state
        self.history.append((now, state))

    def allow(self, now):
        """May we call the service?"""
        if self.state == "open" and now - self.opened_at >= self.cooldown:
            self._switch("half_open", now)
            return True                          # the trial call
        return self.state == "closed"

    def record(self, now, ok):
        """Take an answer into account."""
        if self.state == "half_open":
            self.answers.clear()
            if ok:
                self._switch("closed", now)
            else:
                self.opened_at = now
                self._switch("open", now)
        elif self.state == "closed":
            self.answers.append(ok)
            full = len(self.answers) == self.answers.maxlen
            if full and self.answers.count(False) >= self.threshold * len(self.answers):
                self.opened_at = now
                self._switch("open", now)


OUTAGE = (60.0, 120.0)     #: the recommendation service is slow during this interval
THREADS = 40               #: requests handled at the same time by the Orders service
PROTECTIONS = ("none", "timeout", "bulkhead", "breaker")


@dataclass
class OutageRun:
    times: np.ndarray        #: arrival of each request
    purchase: np.ndarray     #: True for a purchase, False for a page with recommendations
    ok: np.ndarray           #: answered in time, with full content
    breaker: list            #: state changes of the circuit breaker

    def success(self, purchase=True, step=5.0, duration=180.0):
        """``(bin centres, share of successful requests)``."""
        edges = np.arange(0, duration + step, step)
        mask = self.purchase == purchase
        total = np.histogram(self.times[mask], edges)[0]
        good = np.histogram(self.times[mask & self.ok], edges)[0]
        return edges[:-1] + step / 2, good / total


def outage(protection, rng, duration=180.0, purchases=100, pages=60, timeout=1.0, patience=1.0, reserved=10):
    """Orders serves purchases and recommendation pages with the same threads; recommendations get slow.

    A purchase keeps a thread for 60 ms. A page waits for the recommendation service: 40 ms in normal
    times, about 4 s during the outage. A customer gives up after ``patience`` seconds in the queue.
    """
    if protection not in PROTECTIONS:
        raise ValueError(f"unknown protection {protection!r}")
    a, b = poisson_arrivals(purchases, duration, rng), poisson_arrivals(pages, duration, rng)
    times = np.concatenate([a, b])
    kind = np.concatenate([np.ones(len(a), bool), np.zeros(len(b), bool)])
    order = np.argsort(times)
    times, kind = times[order], kind[order]
    work = np.where(kind, lognormal_times(0.06, 0.4, len(times), rng), lognormal_times(0.04, 0.4, len(times), rng))
    slow = lognormal_times(4.0, 0.2, len(times), rng)
    shared = [0.0] * THREADS
    pools = {True: shared, False: shared}
    if protection == "bulkhead":
        pools = {True: [0.0] * (THREADS - reserved), False: [0.0] * reserved}
    breaker = CircuitBreaker() if protection == "breaker" else None
    ok, pending = np.zeros(len(times), bool), []
    for i, (now, is_purchase) in enumerate(zip(times, kind)):
        pool = pools[bool(is_purchase)]
        start = max(now, pool[0])
        if start - now > patience:
            continue                              # the customer leaves
        if is_purchase:
            heapq.heapreplace(pool, start + work[i])
            ok[i] = True
            continue
        if breaker:
            while pending and pending[0][0] <= start:
                breaker.record(*heapq.heappop(pending))
            if not breaker.allow(start):
                continue                          # the page is shown at once, without recommendations
        delay = slow[i] if OUTAGE[0] <= start < OUTAGE[1] else work[i]
        answered = delay <= timeout
        if protection != "none":
            delay = min(delay, timeout)
        heapq.heapreplace(pool, start + delay)
        ok[i] = answered
        if breaker:
            heapq.heappush(pending, (start + delay, bool(answered)))
    return OutageRun(times, kind, ok, breaker.history if breaker else [])


# ------------------------------------------------------------------ saga
class StepFailed(Exception):
    """A service refused or did not answer."""


@dataclass
class Step:
    """One local transaction and the action that undoes it."""

    name: str
    action: callable
    undo: callable


@dataclass
class Saga:
    """Run the steps in order; when one fails, undo the previous ones in reverse order.

    ``retries``: how many times a failed undo is tried again. The journal keeps what was done.
    """

    steps: list
    retries: int = 0
    journal: list = field(default_factory=list)

    def run(self):
        done = []
        for step in self.steps:
            try:
                step.action()
            except StepFailed:
                self.journal.append((step.name, "failed"))
                return self._compensate(done)
            self.journal.append((step.name, "done"))
            done.append(step)
        return "completed"

    def _compensate(self, done):
        status = "cancelled"
        for step in reversed(done):
            for _ in range(self.retries + 1):
                try:
                    step.undo()
                    self.journal.append((step.name, "undone"))
                    break
                except StepFailed:
                    self.journal.append((step.name, "undo_failed"))
            else:
                status = "stuck"
        return status


#: Steps of a purchase, with their chance of failure.
FAILURES = {"seat": 0.05, "payment": 0.04, "ticket": 0.01}
UNDO_FAILURE = 0.03     #: chance that a compensation fails
CRASH = 0.002           #: chance that the coordinator stops between two steps


class Crash(Exception):
    """The coordinator stopped."""


def purchase_outcomes(variant, n, rng):
    """Run ``n`` purchases and count ``(sold, cancelled cleanly, left inconsistent)``.

    ``none``: no compensation. ``saga``: compensation tried once. ``durable``: failed compensations are
    tried again, and the journal survives a crash of the coordinator, which resumes the work.
    """
    if variant not in ("none", "saga", "durable"):
        raise ValueError(f"unknown variant {variant!r}")
    counts = {"sold": 0, "cancelled": 0, "broken": 0}
    for _ in range(n):
        state = dict.fromkeys(FAILURES, False)

        def step(name):
            def action():
                if variant != "durable" and rng.random() < CRASH:
                    raise Crash
                if rng.random() < FAILURES[name]:
                    raise StepFailed
                state[name] = True

            def undo():
                if variant == "none" or rng.random() < UNDO_FAILURE:
                    raise StepFailed
                state[name] = False
            return Step(name, action, undo)

        try:
            Saga([step(name) for name in FAILURES], retries=10 if variant == "durable" else 0).run()
        except Crash:
            pass
        done = sum(state.values())
        counts["sold" if done == len(state) else "cancelled" if done == 0 else "broken"] += 1
    return counts


def demo_saga(failing=None):
    """A purchase on toy services. Returns ``(status, journal, state)``."""
    state = {"seat": "free", "payment": 0, "ticket": None}

    def change(name, value):
        def act():
            if name == failing:
                raise StepFailed
            state[name] = value
        return act

    def undo(name, value):
        return lambda: state.__setitem__(name, value)

    saga = Saga([Step("seat", change("seat", "held"), undo("seat", "free")),
                 Step("payment", change("payment", 45), undo("payment", 0)),
                 Step("ticket", change("ticket", "T-1"), undo("ticket", None))])
    return saga.run(), saga.journal, state


#: Exercise on the order of the steps: chance of failure, cost of the compensation (euros).
ORDER_STEPS = {"seat": (0.05, 0.1), "payment": (0.04, 1.5), "ticket": (0.01, 0.4), "points": (0.005, 0.2)}


def expected_undo_cost(order, steps=ORDER_STEPS):
    """Mean cost of the compensations for one purchase, when the steps run in this order."""
    reach, spent, total = 1.0, 0.0, 0.0
    for name in order:
        failure, cost = steps[name]
        total += reach * failure * spent
        reach *= 1 - failure
        spent += cost
    return total


def possible_orders(steps=ORDER_STEPS):
    """All the orders in which the customer pays before receiving a ticket, cheapest first."""
    orders = [o for o in permutations(steps) if o.index("payment") < o.index("ticket")]
    return sorted(orders, key=expected_undo_cost)


# ------------------------------------------------------------------ quanta and coupling
def quanta(services, sync=(), shared=()):
    """Architectural quanta: groups of services tied by synchronous calls or by a shared resource.

    ``shared``: list of groups of services that use the same database or the same front end.
    Asynchronous messages do not tie services together.
    """
    graph = nx.Graph()
    graph.add_nodes_from(services)
    graph.add_edges_from(sync)
    for group in shared:
        nx.add_path(graph, group)
    return sorted((sorted(c) for c in nx.connected_components(graph)), key=lambda c: (-len(c), c))


SHOP = ["catalogue", "seating", "orders", "payments", "tickets", "notifications"]
#: Four ways to connect the same six services.
TOPOLOGIES = {
    "events": {"sync": [], "shared": []},
    "one_db": {"sync": [], "shared": [SHOP]},
    "one_ui": {"sync": [], "shared": [SHOP]},
    "chain": {"sync": [("orders", "seating"), ("orders", "payments")], "shared": []},
}

#: Exercise: the synchronous links of a system with nine services, removed one after the other.
_LINKS = [("orders", "seating"), ("orders", "pricing"), ("settlement", "payments")]
REPAIRS = [
    {"sync": [*_LINKS, ("orders", "payments"), ("reporting", "orders")], "shared": [MODULES]},
    {"sync": [*_LINKS, ("orders", "payments"), ("reporting", "orders")], "shared": []},
    {"sync": [*_LINKS, ("orders", "payments")], "shared": []},
    {"sync": _LINKS, "shared": []},
]

#: Calls read in the logs of one day: (caller, callee, mode, number).
CALL_LOG = [
    ("orders", "seating", "sync", 41_000), ("orders", "pricing", "sync", 38_000),
    ("orders", "payments", "sync", 36_000), ("pricing", "catalogue", "sync", 38_000),
    ("seating", "catalogue", "sync", 41_000), ("orders", "tickets", "async", 35_000),
    ("tickets", "notifications", "async", 35_000), ("payments", "settlement", "async", 35_000),
    ("catalogue", "pricing", "sync", 900), ("reporting", "orders", "sync", 1_200),
]
COUPLING_LIMITS = {"depth": 2, "fan_out": 3}


def coupling_report(log, limits=COUPLING_LIMITS):
    """Fitness function on dynamic coupling: cycles, long synchronous chains, too many callees."""
    graph = nx.DiGraph([(a, b) for a, b, mode, _ in log if mode == "sync"])
    loops = sorted(sorted(c) for c in nx.strongly_connected_components(graph) if len(c) > 1)
    chain = nx.dag_longest_path(nx.condensation(graph))
    members = nx.condensation(graph).nodes(data="members")
    path = [sorted(members[i]) for i in chain]
    fan = {n: d for n, d in graph.out_degree() if d > limits["fan_out"]}
    problems = [("cycle", loop) for loop in loops]
    if len(path) - 1 > limits["depth"]:
        problems.append(("depth", ["/".join(p) for p in path]))
    problems += [("fan_out", [n]) for n in sorted(fan)]
    return problems


#: Services that are in fact always released together.
RELEASE_GROUPS = [["orders", "payments", "tickets"], ["catalogue"], ["seating"], ["pricing"],
                  ["notifications"], ["settlement", "reporting"]]


def release_log(days, rng, stray=0.08):
    """``days x services`` booleans: which services were released each day.

    Each group is released one day in five; inside a group, a service follows with probability 0.95.
    """
    log = rng.random((days, len(MODULES))) < stray
    for group in RELEASE_GROUPS:
        together = rng.random(days) < 0.2
        for service in group:
            log[:, MODULES.index(service)] |= together & (rng.random(days) < 0.95)
    return log


def released_together(log):
    """Matrix: share of the releases of the row service in which the column service is released too."""
    m = np.asarray(log, float)
    return (m.T @ m) / m.sum(axis=0)[:, None]


# ------------------------------------------------------------------ drawings used several times
QUANTUM_KINDS = ["primary", "blue", "accent", "plum", "teal", "neutral"]
_PLACES = {"catalogue": (1.3, 4.5), "seating": (3.9, 4.5), "orders": (6.5, 4.5),
           "notifications": (1.3, 1.0), "tickets": (3.9, 1.0), "payments": (6.5, 1.0)}
_EVENTS = [("orders", "seating"), ("orders", "payments"), ("payments", "tickets"), ("tickets", "notifications"),
           ("catalogue", "seating")]


def draw_topology(name, ax):
    """One of the ``TOPOLOGIES``, each quantum in its own colour."""
    from .diagrams import Diagram
    from .i18n import t

    topology = TOPOLOGIES[name]
    groups = quanta(SHOP, **topology)
    d = Diagram(7.8, 5.4, title=t(f"c18_q_{name}"), subtitle=t("c18_q_count", n=len(groups)), ax=ax)
    boxes = {}
    for group, kind in zip(groups, QUANTUM_KINDS):
        for service in group:
            boxes[service] = d.box(*_PLACES[service], t("bb_" + service), w=2.05, h=0.8, kind=kind, fontsize=9.5)
    if name in ("one_db", "one_ui"):
        hub = (d.db if name == "one_db" else d.box)(3.9, 2.75, t("c18_q_db" if name == "one_db" else "c18_q_ui"),
                                                    w=1.7, h=1.0, kind="primary")
        for service, box in boxes.items():
            side = "bottom" if box.y > hub.y else "top"
            pair = (box, hub) if name == "one_db" else (hub, box)
            d.arrow(*pair, **{"src" if name == "one_db" else "dst": side})
    else:
        for a, b in _EVENTS:
            solid = (a, b) in topology["sync"]
            d.arrow(boxes[a], boxes[b], ls="-" if solid else "--", lw=1.8 if solid else 1.3)
    d.check()


def draw_call_graph(log=None):
    """Synchronous and asynchronous calls observed in the logs, with the problems highlighted."""
    from .diagrams import Diagram
    from .i18n import t
    from .plotting import AMBER, NEUTRAL, RED

    log = log or CALL_LOG
    places = {"reporting": (1.3, 3.6), "orders": (4.3, 3.6), "seating": (7.7, 5.3), "pricing": (7.7, 3.2),
              "catalogue": (11.4, 4.4), "tickets": (4.3, 1.0), "notifications": (1.3, 1.0), "payments": (7.7, 1.0),
              "settlement": (11.4, 1.0)}
    slow_path = {("reporting", "orders"), ("orders", "seating"), ("seating", "catalogue")}
    d = Diagram(13, 6.2, title=t("c18_cp_title"), subtitle=t("c18_cp_sub"))
    kinds = {"catalogue": "danger", "pricing": "danger"}
    boxes = {n: d.box(x, y, t("bb_" + n), w=2.2, h=0.8, kind=kinds.get(n, "neutral")) for n, (x, y) in places.items()}
    for a, b, mode, n in log:
        loop = {a, b} == {"catalogue", "pricing"}
        color = RED if loop else AMBER if (a, b) in slow_path else NEUTRAL[500]
        d.arrow(boxes[a], boxes[b], color=color, ls="-" if mode == "sync" else "--",
                lw=1 + 0.6 * np.log10(n / 500), curve=0.22 if loop else 0)
    d.legend([("sync", t("sync_call")), ("async", t("async_message"))], x=0.2, y=5.9)
    d.show()
