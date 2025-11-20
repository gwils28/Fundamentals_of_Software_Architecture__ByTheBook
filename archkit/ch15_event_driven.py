"""Chapter 15: a small event bus, a durable queue, a mediator, and the experiments built on them.

Unless stated otherwise, durations come from ``backbeat.SERVICE_MS`` and rates are invented for
teaching. One purchase is counted for 20 requests, hence 2 purchases per second on a normal day of
the "network" stage and 30 at the opening of a big sale.
"""

import heapq
import json
from collections import Counter, defaultdict, deque
from dataclasses import dataclass, field
from functools import lru_cache
from itertools import count

import networkx as nx
import numpy as np

from .backbeat import SERVICE_MS
from .diagrams import Diagram
from .i18n import t
from .sim import Simulator, fifo_queue, lognormal_times, mmc_wait, poisson_arrivals

NORMAL_PURCHASES, PEAK_PURCHASES = 2, 30      #: purchases per second, "network" stage


# ------------------------------------------------------------------ the event bus
@dataclass(frozen=True)
class Event:
    """Something that has happened. ``cause`` is the id of the event that led to this one."""

    id: int
    type: str
    payload: dict = field(default_factory=dict, compare=False)
    cause: int | None = None
    hops: int = 0
    source: str = ""        #: processor that published the event


class EventBus:
    """In-memory publish-subscribe broker.

    A handler receives an event and returns the derived events to publish, as ``(type, payload)``
    pairs. The publisher never knows who listens. ``max_hops`` stops endless loops.
    """

    def __init__(self, max_hops=30):
        self.max_hops = max_hops
        self.published, self.deliveries, self.stopped = [], [], []
        self._handlers, self._channel, self._ids = defaultdict(list), deque(), count(1)

    def subscribe(self, event_type, name, handler):
        self._handlers[event_type].append((name, handler))

    def publish(self, event_type, payload=None, cause=None, source=""):
        event = Event(next(self._ids), event_type, payload or {}, cause.id if cause else None,
                      cause.hops + 1 if cause else 0, source)
        if event.hops > self.max_hops:
            self.stopped.append(event)
        else:
            self.published.append(event)
            self._channel.append(event)
        return event

    def run(self):
        """Deliver events, and the events they cause, until the channel is empty."""
        while self._channel:
            event = self._channel.popleft()
            for name, handler in self._handlers[event.type]:
                self.deliveries.append((event, name))
                for derived_type, payload in handler(event) or []:
                    self.publish(derived_type, payload, event, name)
        return self

    def ignored(self):
        """Published event types that nobody listens to: the extension points."""
        return sorted({e.type for e in self.published if not self._handlers[e.type]})


#: What follows a purchase: ``{processor: {event received: [events published]}}``.
PURCHASE_FLOW = {
    "orders": {"purchase_submitted": ["order_paid"]},
    "tickets": {"order_paid": ["ticket_issued"]},
    "settlement": {"order_paid": ["share_recorded"]},
    "reporting": {"order_paid": ["statistics_updated"]},
    "notifications": {"ticket_issued": ["email_sent"]},
}

#: A mistake: seating frees seats when stock changes, and says that the stock has changed.
POISON_FLOW = {
    "seating": {"order_cancelled": ["seats_released"], "quota_adjusted": ["seats_released"]},
    "catalogue": {"seats_released": ["quota_adjusted"]},
    "notifications": {"seats_released": ["email_sent"]},
}


def bus_from(flow, max_hops=30):
    """Event bus wired from a flow table; each handler forwards the payload it received."""
    bus = EventBus(max_hops)
    for name, table in flow.items():
        for received, sent in table.items():
            bus.subscribe(received, name, lambda e, sent=sent: [(s, e.payload) for s in sent])
    return bus


def flow_graph(flow):
    """Directed graph event -> processor -> event of a flow table."""
    g = nx.DiGraph()
    for name, table in flow.items():
        for received, sent in table.items():
            node = f"{name}:{received}"        # one node per handler: a cycle is then a real loop
            g.add_edge(received, node)
            g.add_edges_from((node, s) for s in sent)
    return g


def poison_loops(flow):
    """Events caught in a loop, one sorted list per loop. An empty list means no poison event."""
    loops = nx.strongly_connected_components(flow_graph(flow))
    return sorted(sorted(n for n in c if ":" not in n) for c in loops if len(c) > 1)


# ------------------------------------------------------------------ responsiveness
AFTER_PURCHASE = ("tickets", "notifications", "settlement", "reporting")


def purchase_timeline(mode):
    """``([(step, start, end)], customer wait)`` in milliseconds, without any queueing.

    ``chain``: every step within the request, one after the other. ``parallel``: independent steps in
    parallel, still within the request. ``events``: the answer leaves as soon as the order is paid.
    """
    if mode not in ("chain", "parallel", "events"):
        raise ValueError(f"unknown mode {mode!r}")
    rows, now = [], 0
    for step in ("orders", "payments"):
        rows.append((step, now, now + SERVICE_MS[step]))
        now += SERVICE_MS[step]
    paid = now
    for step in AFTER_PURCHASE:
        if mode == "chain":
            start = now
        else:                                  # only the e-mail needs the ticket
            start = paid + SERVICE_MS["tickets"] if step == "notifications" else paid
        rows.append((step, start, start + SERVICE_MS[step]))
        now = start + SERVICE_MS[step]
    end = max(r[2] for r in rows)
    return rows, paid if mode == "events" else end


def queue_with_outage(arrivals, services, servers, down=(np.inf, np.inf)):
    """Finish times of a FIFO queue whose workers cannot start anything during ``down``."""
    free, finish = [0.0] * servers, np.empty(len(arrivals))
    heapq.heapify(free)
    for i, (a, s) in enumerate(zip(arrivals, services)):
        start = max(a, heapq.heappop(free))
        if down[0] <= start < down[1]:
            start = down[1]
        finish[i] = start + s
        heapq.heappush(free, finish[i])
    return finish


def backlog(arrivals, finish, grid):
    """Number of events received and not finished yet, at each time of ``grid``."""
    return np.searchsorted(arrivals, grid, side="right") - np.searchsorted(np.sort(finish), grid, side="right")


def email_outage(rng, rate=8.0, duration=1800.0, down=(600.0, 900.0), workers=1):
    """The e-mail service stops for five minutes. Returns the purchase times, and the finish times
    of the e-mails when they are sent by an event processor."""
    arrivals = poisson_arrivals(rate, duration, rng)
    services = lognormal_times(SERVICE_MS["notifications"] / 1000, 0.5, len(arrivals), rng)
    return arrivals, queue_with_outage(arrivals, services, workers, down)


# ------------------------------------------------------------------ payloads
#: Order fields really read by each processor that listens to ``order_paid``.
FIELDS_READ = {
    "tickets": {"order_id", "concert_id", "concert_title", "concert_start", "venue_name", "seats", "buyer_name"},
    "settlement": {"order_id", "venue_id", "amount_net", "currency"},
    "reporting": {"order_id", "concert_id", "seats", "amount_total", "channel"},
}


def full_order():
    """The complete order, as stored by the Orders processor (invented data)."""
    return {
        "order_id": "BB-2048", "status": "paid", "channel": "web", "language": "fr", "currency": "EUR",
        "buyer_id": "C-0917", "buyer_name": "Nina Delorme", "buyer_email": "nina@example.org",
        "buyer_phone": "+33 1 00 00 00 00", "buyer_birth_date": "1988-02-21", "address_line_1": "12 rue du Port",
        "address_line_2": "", "postal_code": "69002", "city": "Lyon", "country": "FR",
        "newsletter": True, "loyalty_level": "silver", "loyalty_points": 340,
        "concert_id": "K-311", "concert_title": "Night at the Blue Hall", "concert_start": "2031-06-14T20:30",
        "concert_doors": "2031-06-14T19:30", "concert_genre": "hard bop", "venue_id": "V-042",
        "venue_name": "Blue Hall", "venue_city": "Lyon", "venue_capacity": 420,
        "seats": [{"row": "F", "number": n, "category": "A", "price": 32.0} for n in (11, 12)],
        "amount_seats": 64.0, "amount_fees": 3.2, "amount_tax": 3.7, "amount_net": 60.3, "amount_total": 67.2,
        "promo_code": None, "promo_discount": 0.0, "insurance": False, "payment_method": "card",
        "payment_reference": "PX-99812-A", "payment_time": "2031-03-02T10:00:07", "card_brand": "visa",
        "card_last_digits": "4242", "session_id": "9f2c1a77e0", "user_agent": "Mozilla/5.0",
        "referrer": "festival-page",
    }


def needed_fields():
    """Union of the fields read by at least one processor."""
    return set().union(*FIELDS_READ.values())


def payload(kind):
    """Payload of ``order_paid``: ``key`` (identifier only), ``needed`` or ``full``."""
    order = full_order()
    if kind == "key":
        return {"order_id": order["order_id"]}
    if kind == "needed":
        return {k: v for k, v in order.items() if k in needed_fields()}
    if kind == "full":
        return order
    raise ValueError(f"unknown payload kind {kind!r}")


def size(data):
    """Size in bytes of a payload once written as compact JSON."""
    return len(json.dumps(data, separators=(",", ":")).encode())


QUERY_S, DB_CONNECTIONS = 0.012, 4      #: duration of a query, queries served at the same time
QUERIES_PER_SALE = 4                    #: queries made by the sale itself, whatever the payload


def query_time(orders_per_s, listeners):
    """Mean duration of one database query (waiting included) when each order triggers the queries of
    the sale plus one per listener (``listeners=0`` when the event carries the data)."""
    return QUERY_S + mmc_wait(orders_per_s * (QUERIES_PER_SALE + listeners), QUERY_S, DB_CONNECTIONS)


def corrected_orders(strategy, mean_delay, rng, correction=10.0, n=40_000):
    """What a listener does when the customer corrects the order ``correction`` seconds after buying.

    Two events are sent, each delivered after an independent exponential delay. ``data``: apply the
    values carried by the event. ``version``: the same, but ignore a version older than the one already
    applied. ``key``: read the current values in the database. Returns ``(share of orders whose final
    state is wrong, share of orders for which the old values were used at least once)``.
    """
    first = rng.exponential(mean_delay, n)
    second = correction + rng.exponential(mean_delay, n)
    swapped = first > second                        # the old event is delivered last
    if strategy == "data":
        final_wrong, old_used = swapped, np.ones(n, bool)
    elif strategy == "version":
        final_wrong, old_used = np.zeros(n, bool), ~swapped
    elif strategy == "key":
        final_wrong, old_used = np.zeros(n, bool), first < correction
    else:
        raise ValueError(f"unknown strategy {strategy!r}")
    return float(final_wrong.mean()), float(old_used.mean())


# ------------------------------------------------------------------ granularity of the events
def scans(design, n=1000, refused=30):
    """Deliveries caused by ``n`` ticket scans at the door: ``(useful, useless)``.

    ``coarse``: one ``ticket_scanned`` event with the result in the payload; ``by_outcome``: one event
    type for each outcome. The attendance counter wants accepted scans, the stewards and the fraud
    analysis want refusals.
    """
    wants = {"attendance": True, "stewards": False, "fraud": False}
    useful = Counter()
    bus = EventBus()
    for name, wanted in wants.items():
        def handler(event, wanted=wanted):
            useful[event.payload["accepted"] == wanted] += 1
        topic = "ticket_scanned" if design == "coarse" else ("entry_granted" if wanted else "entry_refused")
        bus.subscribe(topic, name, handler)
    for i in range(n):
        ok = i >= refused
        topic = "ticket_scanned" if design == "coarse" else ("entry_granted" if ok else "entry_refused")
        bus.publish(topic, {"accepted": ok})
    bus.run()
    return useful[True], useful[False]


CONCERT_CHANGES = {"concert_start": ("20:30", "21:00"), "concert_doors": ("19:30", "20:00"),
                   "venue_room": ("Main", "Club"), "support_act": (None, "Trio Lune"), "poster": ("v1", "v2")}


def concert_edit(design, holders=400):
    """A venue edits five fields of a concert. Returns ``(events, deliveries, e-mails)``.

    ``swarm``: one event per field; ``bundle``: one event with the values before and after.
    """
    bus, emails = EventBus(), []
    topics = [f"{f}_changed" for f in CONCERT_CHANGES] if design == "swarm" else ["concert_updated"]
    for topic in topics:
        bus.subscribe(topic, "notifications", lambda e: emails.extend(range(holders)))
        for name in ("catalogue", "tickets", "reporting"):
            bus.subscribe(topic, name, lambda e: None)
    if design == "swarm":
        for f, (before, after) in CONCERT_CHANGES.items():
            bus.publish(f"{f}_changed", {"before": before, "after": after})
    else:
        bus.publish("concert_updated", {"changes": CONCERT_CHANGES})
    bus.run()
    return len(bus.published), len(bus.deliveries), len(emails)


# ------------------------------------------------------------------ errors
#: Orders sent by a reseller: account, action, number of seats. The third line is badly written.
RESELLER_BATCH = ["R-10,BUY,2", "R-11,BUY,4", "R-12,BUY,3 seats", "R-13,BUY,1", "R-12,CANCEL,1", "R-14,BUY,two",
                  "R-15,BUY,2"]


def parse_line(line):
    account, action, seats = line.split(",")
    return account, action, int(seats)


def repair(line):
    """Automatic repair: keep the leading number of the last field. ``None`` when it cannot be fixed."""
    head, last = line.rsplit(",", 1)
    word = last.split()[0]
    return f"{head},{word}" if word.isdigit() else None


def run_batch(lines, keep_order=False):
    """Workflow event pattern: the consumer delegates a faulty message and moves on.

    Returns ``(processed lines, lines for a human)``. The repairer works at the pace of one message
    every two consumed messages, and resubmits at the end of the queue. With ``keep_order``, messages
    of an account that has a message under repair are parked until it comes back.
    """
    queue, under_repair = deque(lines), deque()
    done, human, blocked, parked = [], [], set(), defaultdict(list)
    turn = 0
    while queue or under_repair:
        turn += 1
        if queue:
            line = queue.popleft()
            account = line.split(",")[0]
            fixed = line.startswith("*")            # resubmitted by the repairer
            account = account.lstrip("*")
            if keep_order and account in blocked and not fixed:
                parked[account].append(line)
            else:
                try:
                    parse_line(line)
                    done.append(line.lstrip("*"))
                    if fixed:
                        blocked.discard(account)
                        queue.extendleft(reversed(parked.pop(account, [])))
                except ValueError:
                    blocked.add(account)
                    under_repair.append(line)
        if under_repair and (turn % 2 == 0 or not queue):
            line = under_repair.popleft()
            better = repair(line)
            if better:
                queue.append("*" + better)
            else:
                human.append(line)
    return done, human


def error_strategy(mode, rng, rate=10.0, duration=1800.0, faulty=0.01, fix_s=3.0, delegate_s=0.02):
    """Delay of the healthy events, in seconds, when a few events are faulty.

    ``inline``: the consumer tries to repair by itself (``fix_s`` seconds). ``delegate``: it hands the
    event over in ``delegate_s`` seconds; the repaired event comes back in the queue later.
    Returns ``(arrival times, delays)`` of the healthy events.
    """
    arrivals = poisson_arrivals(rate, duration, rng)
    services = lognormal_times(SERVICE_MS["tickets"] / 1000, 0.5, len(arrivals), rng)
    bad = rng.random(len(arrivals)) < faulty
    if mode == "inline":
        res = fifo_queue(arrivals, services + np.where(bad, fix_s, 0))
        return arrivals[~bad], res.latency[~bad]
    if mode != "delegate":
        raise ValueError(f"unknown mode {mode!r}")
    fixed = fifo_queue(arrivals[bad], np.full(bad.sum(), fix_s)).finish
    times = np.concatenate([arrivals, fixed])
    work = np.concatenate([np.where(bad, delegate_s, services), services[bad]])
    healthy = np.concatenate([~bad, np.zeros(len(fixed), bool)])
    order = np.argsort(times)
    res = fifo_queue(times[order], work[order])
    return times[order][healthy[order]], res.latency[healthy[order]]


# ------------------------------------------------------------------ data loss
class DurableQueue:
    """One queue of a broker, with optional persistence and acknowledgements.

    ``waiting`` and ``unacked`` live in memory and vanish in a crash; ``disk`` survives.
    """

    def __init__(self, persistent):
        self.persistent = persistent
        self.waiting, self.unacked, self.disk = deque(), {}, {}
        self._tags = count()

    def publish(self, event):
        item = (next(self._tags), event)
        self.waiting.append(item)
        if self.persistent:
            self.disk[item] = True

    def receive(self, auto_ack):
        """Next item. With ``auto_ack`` it leaves the queue at once, otherwise it waits for ``ack``."""
        item = self.waiting.popleft()
        self.unacked[item] = True
        if auto_ack:
            self.ack(item)
        return item

    def ack(self, item):
        self.unacked.pop(item, None)
        self.disk.pop(item, None)

    def consumer_gone(self):
        """The consumer crashed: what it had not acknowledged goes back to the head of the queue."""
        self.waiting.extendleft(reversed(self.unacked))
        self.unacked.clear()

    def crash(self):
        """The broker restarts: only the disk is left."""
        self.waiting = deque(sorted(self.disk))
        self.unacked.clear()


#: Probability of each incident, for each event.
FAULTS = {"network": 0.002, "broker": 0.001, "consumer": 0.002, "database": 0.002, "late": 0.002}
#: Protections, in the order in which they are added.
PROTECTIONS = ("persistent", "sync_send", "client_ack", "last_participant", "idempotent")


def loss_campaign(protections, rng, n=20_000, faults=FAULTS):
    """Send ``n`` events through a queue while things break. Returns ``(lost, duplicated)``."""
    queue, stored = DurableQueue("persistent" in protections), Counter()
    client_ack = "client_ack" in protections
    last = "last_participant" in protections

    def happens(fault):
        return rng.random() < faults[fault]

    def consume():
        item = queue.receive(auto_ack=not client_ack)
        if happens("consumer"):                     # crash before doing anything
            return queue.consumer_gone()
        if client_ack and not last:
            queue.ack(item)                         # acknowledged before the database commit
        if happens("database"):                     # the commit fails
            return queue.consumer_gone()
        if "idempotent" not in protections or item[1] not in stored:
            stored[item[1]] += 1
        if happens("late"):                         # crash after the commit, before the acknowledgement
            return queue.consumer_gone()
        queue.ack(item)

    for event in range(n):
        acknowledged = False
        while not acknowledged:
            arrived = not happens("network")
            if arrived:
                queue.publish(event)
            acknowledged = "sync_send" not in protections or (arrived and not happens("network"))
        if happens("broker"):
            queue.crash()
        for _ in range(rng.poisson(1.02)):          # the consumer is barely faster than the producer
            if queue.waiting:
                consume()
    while queue.waiting:
        consume()
    return n - len(stored), sum(stored.values()) - len(stored)


# ------------------------------------------------------------------ request-reply
class ReplyQueue:
    """Reply queue read with an optional message selector on the correlation id."""

    def __init__(self):
        self.messages = []

    def put(self, correlation_id, body):
        self.messages.append((correlation_id, body))

    def take(self, correlation_id=None):
        """First message, or first message with this correlation id; ``None`` if there is none."""
        for i, (cid, body) in enumerate(self.messages):
            if correlation_id is None or cid == correlation_id:
                del self.messages[i]
                return body
        return None


def ask_prices(requests, use_correlation, rng):
    """Several sellers ask for a price at the same time; the replies come back in any order.

    ``requests``: ``{request id: price expected}``. Returns ``{request id: price received}``.
    """
    replies = ReplyQueue()
    for i in rng.permutation(len(requests)):
        rid = list(requests)[i]
        replies.put(rid, requests[rid])
    return {rid: replies.take(rid if use_correlation else None) for rid in requests}


# ------------------------------------------------------------------ mediated topology
class Mediator:
    """Runs a workflow step by step and remembers where each order stands.

    ``steps``: list of groups of processors; the members of a group may work in parallel, a group
    starts when the previous one is complete. ``workers``: ``{processor: fn(order) -> bool}``.
    """

    def __init__(self, steps, workers):
        self.steps, self.workers = steps, workers
        self.state = {}                             #: order -> set of processors done

    def handle(self, order):
        """Run, or resume, the workflow. Returns True when it is complete."""
        done = self.state.setdefault(order, set())
        for group in self.steps:
            for name in group:
                if name not in done and self.workers[name](order):
                    done.add(name)
            if not done.issuperset(group):
                return False                        # stop here, the state is kept
        return True

    def pending(self):
        everyone = {n for group in self.steps for n in group}
        return [o for o, done in self.state.items() if done != everyone]


MEDIATED_STEPS = [["tickets"], ["notifications", "settlement", "reporting"]]


def failure_matrix(mode, failing, n=30):
    """Who has done its work for each order when the Tickets processor fails for some orders?

    Returns ``(matrix orders x AFTER_PURCHASE of 0 or 1, mediator or None)``.
    """
    if mode == "mediator":
        broken = set(failing)
        workers = {p: (lambda o: True) for p in AFTER_PURCHASE}
        workers["tickets"] = lambda o: o not in broken
        mediator = Mediator(MEDIATED_STEPS, workers)
        for order in range(n):
            mediator.handle(order)
        m = np.array([[p in mediator.state[o] for p in AFTER_PURCHASE] for o in range(n)], int)
        return m, mediator
    done, bus = np.zeros((n, len(AFTER_PURCHASE)), int), EventBus()
    for name in AFTER_PURCHASE:
        def handler(event, name=name):
            order = event.payload["order"]
            if name == "tickets" and order in failing:
                return []                           # the error stays local, nobody is told
            done[order, AFTER_PURCHASE.index(name)] = 1
            return [("ticket_issued", event.payload)] if name == "tickets" else []
        bus.subscribe("ticket_issued" if name == "notifications" else "order_paid", name, handler)
    for order in range(n):
        bus.publish("order_paid", {"order": order})
    bus.run()
    return done, None


class Station:
    """Identical workers behind a queue, inside a discrete-event simulation."""

    def __init__(self, sim, mean, servers, rng, cv=0.5):
        self.sim, self.mean, self.free, self.rng, self.cv = sim, mean, servers, rng, cv
        self.waiting = deque()

    def submit(self, then):
        if self.free:
            self._start(then)
        else:
            self.waiting.append(then)

    def _start(self, then):
        self.free -= 1
        self.sim.at(float(lognormal_times(self.mean, self.cv, 1, self.rng)[0]), self._end, then)

    def _end(self, then):
        self.free += 1
        if self.waiting:
            self._start(self.waiting.popleft())
        then()


MEDIATOR_S = 0.010      #: work of the mediator each time it is called (read state, decide, save)


def workflow_delay(mode, rate, rng, duration=300.0, mediators=1, servers=4):
    """Time between the payment and the last step, in seconds, for each order.

    ``choreography``: processors react to events. ``mediator``: the mediator works when the order
    arrives, then after each reply (five times per order).
    """
    sim, delays = Simulator(), []
    stations = {p: Station(sim, SERVICE_MS[p] / 1000, servers, rng) for p in AFTER_PURCHASE}
    brain = Station(sim, MEDIATOR_S, mediators, rng)

    def choreographed():
        left, t0 = [len(AFTER_PURCHASE)], sim.now

        def end():
            left[0] -= 1
            if not left[0]:
                delays.append(sim.now - t0)

        def ticket_issued():
            end()
            stations["notifications"].submit(end)
        stations["tickets"].submit(ticket_issued)
        stations["settlement"].submit(end)
        stations["reporting"].submit(end)

    def mediated():
        t0 = sim.now

        def launch(k):
            if k == len(MEDIATED_STEPS):
                return delays.append(sim.now - t0)
            left = [len(MEDIATED_STEPS[k])]

            def reply_read():
                left[0] -= 1
                if not left[0]:
                    launch(k + 1)
            for p in MEDIATED_STEPS[k]:
                stations[p].submit(lambda: brain.submit(reply_read))
        brain.submit(lambda: launch(0))

    start = {"choreography": choreographed, "mediator": mediated}[mode]
    for a in poisson_arrivals(rate, duration, rng):
        sim.at(a, start)
    sim.run()
    return np.array(delays)


def message_count(mode):
    """Messages needed after one paid order (commands and replies for the mediator)."""
    if mode == "choreography":
        bus = bus_from(PURCHASE_FLOW)
        bus.publish("order_paid")
        return len(bus.run().published)
    return 1 + 2 * sum(len(group) for group in MEDIATED_STEPS)


# ------------------------------------------------------------------ data topologies
PROCESSORS = ("seating", "orders", "tickets", "notifications", "settlement", "reporting")
DATA_TOPOLOGIES = {
    "monolithic": dict.fromkeys(PROCESSORS, "backbeat"),
    "domain": {"seating": "sales", "orders": "sales", "tickets": "delivery", "notifications": "delivery",
               "settlement": "finance", "reporting": "finance"},
    "dedicated": {p: p for p in PROCESSORS},
}
#: Who needs data owned by whom. The first need is a question asked before the sale; the others
#: disappear when the events carry the data.
QUESTION = [("orders", "seating")]
LOOKUPS = [("tickets", "orders"), ("notifications", "tickets"), ("settlement", "orders"), ("reporting", "orders")]


def sync_calls(topology, payload_kind):
    """Synchronous calls left: a processor reads its own database, and must call for the rest."""
    db = DATA_TOPOLOGIES[topology]
    needs = QUESTION + (LOOKUPS if payload_kind == "key" else [])
    return [(a, b) for a, b in needs if db[a] != db[b]]


def quanta(topology, payload_kind):
    """Groups of processors tied by a shared database or by a synchronous call."""
    db = DATA_TOPOLOGIES[topology]
    g = nx.Graph()
    g.add_nodes_from(PROCESSORS)
    g.add_edges_from((a, b) for a in PROCESSORS for b in PROCESSORS if a < b and db[a] == db[b])
    g.add_edges_from(sync_calls(topology, payload_kind))
    return sorted(sorted(c) for c in nx.connected_components(g))


def stopped_by(topology, payload_kind, failed_db):
    """Processors that stop when a database is down: its users, and those who must query them."""
    db = DATA_TOPOLOGIES[topology]
    down = {p for p in PROCESSORS if db[p] == failed_db}
    return sorted(down | {a for a, b in sync_calls(topology, payload_kind) if db[b] == failed_db})


# ------------------------------------------------------------------ governance
def unused_fields(contract, reads):
    """Fields of an event that no listener reads: candidates for removal (stamp coupling)."""
    return sorted(set(contract) - set().union(*reads.values()))


#: Extract of a call log between processors: (caller, callee, kind).
CALL_LOG = ([("orders", "seating", "sync")] * 40 + [("orders", "tickets", "event")] * 40
            + [("tickets", "notifications", "event")] * 40 + [("orders", "settlement", "event")] * 40
            + [("orders", "reporting", "event")] * 40 + [("settlement", "orders", "sync")] * 25)


def undeclared_sync(log, allowed):
    """``{(caller, callee): calls}`` for the synchronous calls that nobody has approved."""
    found = Counter((a, b) for a, b, kind in log if kind == "sync")
    return {pair: n for pair, n in found.items() if pair not in allowed}


def orderings(graph):
    """Number of orders in which the nodes of an acyclic graph can be processed."""
    nodes = list(graph)
    before = {n: frozenset(nx.ancestors(graph, n)) for n in nodes}

    @lru_cache(None)
    def ways(done):
        if len(done) == len(nodes):
            return 1
        return sum(ways(done | {n}) for n in nodes if n not in done and before[n] <= done)
    return ways(frozenset())


def handler_graph(flow):
    """Processor -> processor graph: who can only work after whom."""
    g = nx.DiGraph()
    g.add_nodes_from(flow)
    for a, sends in flow.items():
        for b, receives in flow.items():
            if any(e in receives for out in sends.values() for e in out):
                g.add_edge(a, b)
    return g


# ------------------------------------------------------------------ larger figures
def draw_trace(bus, title=None, subtitle=None):
    """Event tree of a run: each event (amber) points to the events published because of it."""
    levels = defaultdict(list)
    for e in bus.published:
        levels[e.hops].append(e)
    rows = max(map(len, levels.values()))
    d = Diagram(3.6 * len(levels), 1.25 * rows + 0.2, title=title, subtitle=subtitle)
    boxes = {}
    for level, events in levels.items():
        for i, e in enumerate(events):
            y = d.height - 0.75 - 1.25 * i
            boxes[e.id] = d.box(1.3 + 3.75 * level, y, e.type, w=2.2, h=0.6, kind="accent", mono=True, fontsize=9)
            if e.cause:
                d.arrow(boxes[e.cause], boxes[e.id], src="right", dst="left", ls="--")
                d.text(boxes[e.id].x, y + 0.42, t("bb_" + e.source), fontsize=9, color="#2E6218", fontweight="bold")
    d.show()


def draw_topologies():
    """The three ways to share data between event processors, with the calls they force."""
    d = Diagram(15, 6.6, title=t("c15_topo_title"), subtitle=t("c15_topo_sub"), scale=0.8)
    palette = {"backbeat": "blue", "sales": "primary", "delivery": "accent", "finance": "plum"}
    for k, topology in enumerate(DATA_TOPOLOGIES):
        x0, db_of, boxes = 5 * k, DATA_TOPOLOGIES[topology], {}
        d.zone(x0 + 2.5, 3.35, 4.8, 6.4, t(f"c15_topo_{topology}"), fontsize=10.5)
        for i, p in enumerate(PROCESSORS):
            row, col = divmod(i, 2)
            kind = palette.get(db_of[p], "neutral")
            boxes[p] = d.box(x0 + 1.35 + 2.3 * col, 5.35 - 1.75 * row, t("bb_" + p), w=1.75, h=0.62, kind=kind,
                             fontsize=9)
        if topology == "monolithic":
            d.db(x0 + 2.5, 0.75, t("c15_one_db"), w=2.6)
            for p in PROCESSORS:
                side = -1 if boxes[p].x < x0 + 2.5 else 1
                rail = x0 + 2.5 + side * 2.2
                d.ax.plot([boxes[p].x, rail, rail, x0 + 2.5 + side * 1.3], [boxes[p].y, boxes[p].y, 0.7, 0.7],
                          color="#3A6EA5", lw=1.1, zorder=1.5)
        elif topology == "domain":
            for row, name in enumerate(("sales", "delivery", "finance")):
                y = 5.35 - 1.75 * row
                db = d.db(x0 + 2.5, y - 0.86, t(f"c15_db_{name}"), w=1.7, h=0.7, kind=palette[name], fontsize=8)
                for col in (0, 1):
                    b = boxes[PROCESSORS[2 * row + col]]
                    d.ax.plot([b.x, b.x, db.x + (0.85 if col else -0.85)], [b.y - 0.31, db.y, db.y],
                              color="#3A6EA5", lw=1.1, zorder=1.5)
        else:
            for b in boxes.values():
                d.db(b.x, b.y - 0.8, "", w=0.8, h=0.62, kind="blue")
                d.ax.plot([b.x, b.x], [b.y - 0.31, b.y - 0.5], color="#3A6EA5", lw=1.1, zorder=1.5)
        if topology == "dedicated":
            d.arrow(boxes["orders"], boxes["seating"], color="#B8413B", lw=1.8)
    d.show()


# ------------------------------------------------------------------ exercises
def catch_up_time(rate, outage_s, consumers, service_s):
    """Time to absorb the backlog left by an outage: ``rate * outage / (capacity - rate)``."""
    spare = consumers / service_s - rate
    return rate * outage_s / spare if spare > 0 else float("inf")


def bidding_duels(seats=40, rounds=5):
    """Bids of the last minutes: each new bid is answered at once by the automatic bid of a rival."""
    return [(seat, 50 + 5 * (2 * r + k)) for r in range(rounds) for seat in range(seats) for k in (0, 1)]


def auction(bids, consumers, by_seat, rng):
    """Highest bid finally displayed for each seat, when several consumers share the bids.

    ``bids``: list of ``(seat, amount)`` in increasing order for each seat. Without ``by_seat``, any
    consumer takes any bid and their speeds differ, so the display may end on an old bid. With
    ``by_seat``, all the bids on one seat go to the same consumer, in order.
    """
    finish = np.zeros(consumers)
    writes = []
    for i, (seat, amount) in enumerate(bids):
        c = seat % consumers if by_seat else int(np.argmin(finish))
        finish[c] = max(finish[c], 0.05 * i) + rng.exponential(0.08)
        writes.append((finish[c], seat, amount))
    shown = {}
    for _, seat, amount in sorted(writes):
        shown[seat] = amount
    return shown
