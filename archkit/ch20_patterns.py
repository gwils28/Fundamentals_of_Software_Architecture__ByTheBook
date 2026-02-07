"""Chapter 20: ports and adapters, sidecar, orchestration and choreography, CQRS, one or several brokers.

Rates, prices and durations are invented for teaching.
"""

import sqlite3
from collections import Counter, deque
from dataclasses import dataclass, field

import numpy as np
from matplotlib.patches import Polygon

from .diagrams import Diagram
from .i18n import t
from .sim import mmc_wait, poisson_arrivals


# ------------------------------------------------------------------ hexagonal architecture
class RefundDesk:
    """Domain logic: how much does the customer get back? It only knows two ports.

    ``orders`` must offer ``get(order_id)``, ``payments`` must offer ``refund(order_id, amount)``.
    """

    def __init__(self, orders, payments):
        self.orders, self.payments = orders, payments

    def refund(self, order_id, days_before):
        """Full refund two weeks ahead, half the price two days ahead, nothing later."""
        order = self.orders.get(order_id)
        share = 1.0 if days_before >= 14 else 0.5 if days_before >= 2 else 0.0
        amount = round(order["price"] * share, 2)
        if amount:
            self.payments.refund(order_id, amount)
        return amount


class MemoryOrders:
    """Adapter for the tests: a dictionary."""

    def __init__(self):
        self.rows = {}

    def add(self, order_id, **values):
        self.rows[order_id] = values

    def get(self, order_id):
        return self.rows[order_id]


class SqlOrders:
    """Adapter for production: a relational table (SQLite here)."""

    def __init__(self, columns=("price",)):
        self.db = sqlite3.connect(":memory:")
        self.db.execute(f"create table orders (id text primary key, {', '.join(columns)})")

    def add(self, order_id, **values):
        names = ["id", *values]
        marks = ", ".join("?" * len(names))
        self.db.execute(f"insert into orders ({', '.join(names)}) values ({marks})", [order_id, *values.values()])

    def get(self, order_id):
        cursor = self.db.execute("select * from orders where id = ?", [order_id])
        return dict(zip([c[0] for c in cursor.description], cursor.fetchone()))


class RecordingPayments:
    """Adapter for the tests: remembers the refunds instead of calling the bank."""

    def __init__(self):
        self.sent = []

    def refund(self, order_id, amount):
        self.sent.append((order_id, amount))


#: Source of a small project, used to check that dependencies point towards the domain.
PROJECT = {
    "domain": "class RefundDesk:\n    pass\n",
    "sql_orders": "import sqlite3\nfrom domain import RefundDesk\n",
    "bank_payments": "import urllib.request\nfrom domain import RefundDesk\n",
    "web": "from domain import RefundDesk\nimport sql_orders\nimport bank_payments\n",
}


def draw_hexagon():
    """The hexagon of Backbeat's refund desk, with its ports and adapters."""
    d = Diagram(13, 6.4, title=t("c20_hex_title"), subtitle=t("c20_hex_sub"), scale=0.85)
    angles = np.radians(np.arange(0, 360, 60))
    for radius, face, edge in ((2.75, "#FDF0D3", "#C57D11"), (1.75, "#E4F2DE", "#418523")):
        d.ax.add_patch(Polygon(np.c_[6.5 + radius * np.cos(angles), 3.2 + radius * np.sin(angles)], closed=True,
                               fc=face, ec=edge, lw=1.6, zorder=1.5))
    d.text(6.5, 3.2, t("c20_hex_domain"), fontsize=11, color="#1B390E", fontweight="bold")
    d.text(6.5, 5.25, t("c20_hex_ports"), fontsize=9.5, color="#5C330A", fontweight="bold")
    left = [d.box(1.6, 4.9, t("c20_hex_web"), w=2.5, kind="neutral"),
            d.box(1.6, 1.5, t("c20_hex_test"), w=2.5, kind="neutral")]
    right = [d.db(11.4, 4.9, t("c20_hex_sql"), w=2.5, h=1.0),
             d.box(11.4, 3.2, t("c20_hex_memory"), w=2.5, kind="neutral"),
             d.box(11.4, 1.5, t("c20_hex_bank"), w=2.5, kind="neutral")]
    ports = {"in": (4.55, 3.2), "store": (8.45, 3.9), "pay": (8.2, 2.1)}
    for x, y in ports.values():
        d.ax.scatter([x], [y], s=110, color="#C57D11", zorder=5)
    for b in left:
        d.arrow(b, ports["in"], src="right")
    d.arrow(ports["store"], right[0], dst="left")
    d.arrow(ports["store"], right[1], dst="left")
    d.arrow(ports["pay"], right[2], dst="left")
    d.text(1.6, 0.6, t("c20_hex_driving"), fontstyle="italic")
    d.text(11.4, 0.6, t("c20_hex_driven"), fontstyle="italic")
    d.show()


# ------------------------------------------------------------------ sidecar
class ServiceDown(Exception):
    """The called service did not answer."""


@dataclass
class Policy:
    """Operational rules, the same for every service because they live outside the services."""

    retries: int = 2
    failures_to_open: int = 5      #: consecutive failures before the circuit breaker opens
    open_s: float = 10.0           #: time without any call once it is open


@dataclass
class Sidecar:
    """Stands between a service and the one it calls: retries, circuit breaker, counters.

    ``target(now)`` is the remote call. The domain code only sees ``call``.
    """

    target: object
    policy: Policy = field(default_factory=Policy)
    breaker: bool = True
    metrics: Counter = field(default_factory=Counter)
    _failures: int = 0
    _open_until: float = -1.0

    def call(self, now):
        if self.breaker and now < self._open_until:
            self.metrics["short_circuit"] += 1
            raise ServiceDown("circuit open")
        for _ in range(1 + self.policy.retries):
            self.metrics["attempts"] += 1
            try:
                answer = self.target(now)
            except ServiceDown:
                self._failures += 1
                if self.breaker and self._failures >= self.policy.failures_to_open:
                    self._open_until = now + self.policy.open_s
                    break
            else:
                self._failures = 0
                self.metrics["ok"] += 1
                return answer
        self.metrics["failed"] += 1
        raise ServiceDown("gave up")


#: Three ways of calling the bank: (retries, circuit breaker).
CALL_MODES = {"bare": (0, False), "retry": (2, False), "sidecar": (2, True)}


def bank_outage(mode, rng, rate=20.0, duration=300.0, down=(100.0, 200.0), flaky=0.05):
    """Calls to a bank that fails 5% of the time, and always during ``down``.

    Returns ``(attempt times, share of purchases accepted outside the outage)``.
    """
    retries, breaker = CALL_MODES[mode]
    attempts = []

    def bank(now):
        attempts.append(now)
        if down[0] <= now < down[1] or rng.random() < flaky:
            raise ServiceDown
        return "ok"

    sidecar, good, total = Sidecar(bank, Policy(retries=retries), breaker), 0, 0
    for now in poisson_arrivals(rate, duration, rng):
        outside = not down[0] <= now < down[1] + 15      # leave the breaker the time to close
        total += outside
        try:
            sidecar.call(now)
            good += outside
        except ServiceDown:
            pass
    return np.array(attempts), good / total


def up_to_date_share(mode, days, rng, services=24, release_every=60, teams=8):
    """Share of the services that run the last version of the monitoring tool, for each day.

    ``library``: each team upgrades its services when it finds the time (30 days on average, team by
    team). ``mesh``: the platform team upgrades the sidecars in five daily waves.
    """
    current = np.zeros((len(days), services), bool)
    team_of = np.arange(services) % teams
    for release in range(0, int(days[-1]) + 1, release_every):
        if mode == "library":
            done = release + rng.exponential(30, teams)[team_of]
        else:
            done = release + 1 + np.arange(services) % 5
        in_force = (days >= release) & (days < release + release_every)
        current[in_force] = days[in_force][:, None] >= done
    return current.mean(axis=1)


def sidecar_cost(services=24, instances=4, memory_mb=60, hop_ms=1.0, calls=4):
    """``(memory in GB, extra milliseconds per request)``: each call crosses two sidecars."""
    return services * instances * memory_mb / 1024, 2 * hop_ms * calls


# ------------------------------------------------------------------ orchestration, choreography
def choreography_links(steps, undo):
    """Who must know which event, for a workflow of ``steps`` services in a row.

    With ``undo``, when step k fails, every earlier step must listen to that failure to cancel its work.
    """
    links = [(k + 1, f"done_{k}") for k in range(steps - 1)]
    if undo:
        links += [(k, f"failed_{later}") for later in range(steps) for k in range(later)]
    return links


def orchestration_links(steps, undo):
    """The orchestrator sends a command to each step and reads its reply, plus one command to undo it."""
    links = [(k, kind) for k in range(steps) for kind in ("command", "reply")]
    if undo:
        links += [(k, "undo") for k in range(steps - 1)]      # nothing to undo after the last step
    return links


# ------------------------------------------------------------------ CQRS
class WriteModel:
    """Command side: normalised rows, rules checked, and a log of what has changed."""

    def __init__(self, seats):
        self.free = {concert: set(range(n)) for concert, n in seats.items()}
        self.sales, self.log = [], []

    def buy(self, customer, concert, seat):
        """Command: sell a seat. Refused when the seat is already sold."""
        if seat not in self.free[concert]:
            raise ValueError("seat already sold")
        self.free[concert].discard(seat)
        self.sales.append((customer, concert, seat))
        self.log.append(("seat_sold", customer, concert, seat))


class ReadModel:
    """Query side: one table per screen, updated by replaying the log. ``position``: what was read."""

    def __init__(self, seats):
        self.left = dict(seats)              #: concert -> seats left (catalogue page)
        self.tickets = {}                    #: customer -> [(concert, seat)] (my tickets page)
        self.position = 0

    def sync(self, log, limit=None):
        """Apply the changes not seen yet, or only the first ``limit`` ones."""
        for _, customer, concert, seat in log[self.position:][:limit]:
            self.left[concert] -= 1
            self.tickets.setdefault(customer, []).append((concert, seat))
            self.position += 1


def sale_with_lag(lag, rng, seats=420, rate=8.0, duration=90.0, clicks=1):
    """Customers click on a seat that the read model shows as free; it is ``lag`` seconds late.

    Returns ``(times, seats really left, seats displayed, share of clicks refused)``.
    """
    free, pending = set(range(seats)), deque()
    shown = set(free)
    rows, refused, total = [], 0, 0
    for now in poisson_arrivals(rate, duration, rng):
        while pending and pending[0][0] <= now:
            shown.discard(pending.popleft()[1])
        if not shown:
            break
        total += clicks
        seat = int(rng.choice(sorted(shown)))
        if seat in free:
            free.discard(seat)
            pending.append((now + lag, seat))
        else:
            refused += 1
        rows.append((now, len(free), len(shown)))
    times, real, displayed = np.array(rows).T
    return times, real, displayed, refused / total


#: Durations of a query on the normalised tables and on a table made for the screen (seconds).
JOIN_S, READY_S, WRITE_S = 0.012, 0.003, 0.012
CONNECTIONS = 4


def write_time(reads, writes, split):
    """Mean duration of a write. Without CQRS, reads and writes share the same connections."""
    return WRITE_S + mmc_wait(writes if split else reads + writes, WRITE_S, CONNECTIONS)


def read_time(reads, writes, split):
    """Mean duration of a read. With CQRS, the read database also applies every write."""
    service = READY_S if split else JOIN_S
    return service + mmc_wait(reads + writes, service, CONNECTIONS)


def sees_own_write(delay, strategy, rng, mean_lag=0.8, n=20_000):
    """A customer buys, then opens "my tickets" after ``delay`` seconds.

    The read model catches up after an exponential lag. ``naive``: read what is there. ``wait``: the
    page waits until the read model has reached the position of the purchase. ``primary``: read the
    write database. Returns ``(share of customers who do not see the ticket, mean extra wait in s)``.
    """
    lag = rng.exponential(mean_lag, n)
    late = lag > delay
    if strategy == "naive":
        return float(late.mean()), 0.0
    if strategy == "wait":
        return 0.0, float(np.maximum(lag - delay, 0).mean())
    if strategy == "primary":
        return 0.0, JOIN_S - READY_S
    raise ValueError(f"unknown strategy {strategy!r}")


# ------------------------------------------------------------------ one broker or several
#: Event channels of Backbeat: (publisher, subscriber).
LINKS = [("orders", "seating"), ("seating", "catalogue"), ("orders", "tickets"), ("tickets", "notifications"),
         ("orders", "settlement"), ("settlement", "reporting"), ("orders", "reporting")]
DOMAIN_OF = {"orders": "sales", "seating": "sales", "catalogue": "sales", "tickets": "delivery",
             "notifications": "delivery", "settlement": "finance", "reporting": "finance"}
#: Share of the events published in each domain.
TRAFFIC = {"sales": 0.6, "delivery": 0.25, "finance": 0.15}


def broker_of(service, layout):
    """Broker that owns the channels of a publisher."""
    return {"single": "backbeat", "domain": DOMAIN_OF[service], "service": service}[layout]


def brokers(layout):
    return sorted({broker_of(a, layout) for a, _ in LINKS})


def links_stopped(layout, broker):
    """Channels that no longer work when a broker is down."""
    return [(a, b) for a, b in LINKS if broker_of(a, layout) == broker]


def connections(layout):
    """Number of (service, broker) connections to configure: this is the cost of discovery."""
    pairs = {(s, broker_of(a, layout)) for a, b in LINKS for s in (a, b)}
    return len(pairs)


BROKER_EVENTS_S = 5000.0      #: events per second that one broker can carry


def broker_delay_ms(events, layout):
    """Worst mean delay among the brokers, each seen as an M/M/1 queue, in milliseconds."""
    shares = [1.0] if layout == "single" else list(TRAFFIC.values())
    service = 1 / BROKER_EVENTS_S
    return 1000 * max(service + mmc_wait(events * share, service, 1) for share in shares)


# ------------------------------------------------------------------ exercises
def yearly_outages(n_brokers, rng, years=4000, per_year=3.0, mean_h=2.0):
    """Impact of the outages when the traffic is shared equally by ``n_brokers`` brokers.

    Each broker has ``per_year`` outages a year, of exponential duration. The impact of an outage is
    its duration times the share of the traffic it stops. Returns ``(yearly number of outages, yearly
    impact, worst outage of the year)``, one value per simulated year.
    """
    number = rng.poisson(per_year * n_brokers, years)
    impact, worst = np.zeros(years), np.zeros(years)
    for y, k in enumerate(number):
        hours = rng.exponential(mean_h, k) / n_brokers
        impact[y], worst[y] = hours.sum(), hours.max(initial=0)
    return number, impact, worst
