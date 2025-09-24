"""Chapter 9: big ball of mud, partitioning, and small experiments on the fallacies of distributed computing."""

import json
import math

import networkx as nx
import numpy as np

from .plotting import NEUTRAL, PRIMARY
from .sim import lognormal_times

# ------------------------------------------------------------------ big ball of mud
N_MODULES, MODULE_SIZE = 6, 10


def grow_code(n_links, rng, disciplined):
    """Add ``n_links`` dependencies, one after the other, between 60 classes sorted in 6 modules.

    ``disciplined=False``: each link joins two classes at random, wherever they are. ``True``: 70% of the links stay
    inside a module; the others go from a module to one placed after it (no cycle) and only reach its front
    door, the first class of the module. Returns the list of links ``(from, to)``.
    """
    n = N_MODULES * MODULE_SIZE
    links, seen = [], set()
    while len(links) < n_links:
        if not disciplined:
            a, b = rng.choice(n, 2, replace=False)
        elif rng.uniform() < 0.7:
            m = rng.integers(N_MODULES)
            a, b = m * MODULE_SIZE + rng.choice(MODULE_SIZE, 2, replace=False)
        else:
            m, k = np.sort(rng.choice(N_MODULES, 2, replace=False))
            a, b = m * MODULE_SIZE + rng.integers(MODULE_SIZE), k * MODULE_SIZE
        if (a, b) not in seen:
            seen.add((a, b))
            links.append((int(a), int(b)))
    return links


def code_graph(links):
    g = nx.DiGraph()
    g.add_nodes_from(range(N_MODULES * MODULE_SIZE))
    g.add_edges_from(links)
    return g


def mean_impact(graph):
    """Mean share of the other classes that a change may reach: those that depend on it, directly or not."""
    n = len(graph)
    return float(np.mean([len(nx.ancestors(graph, node)) for node in graph]) / (n - 1))


def impact_curve(sizes, disciplined, seeds=range(8)):
    """Mean impact as dependencies accumulate, averaged over several random histories."""
    out = np.zeros((len(seeds), len(sizes)))
    for i, seed in enumerate(seeds):
        links = grow_code(max(sizes), np.random.default_rng(seed), disciplined)
        out[i] = [mean_impact(code_graph(links[:k])) for k in sizes]
    return out.mean(axis=0)


def draw_circle(ax, graph):
    """Classes on a circle, modules side by side; one curved line per dependency."""
    n = len(graph)
    angle = {k: 2 * math.pi * (k + 0.8 * (k // MODULE_SIZE)) / (n + 0.8 * N_MODULES) for k in graph}
    xy = {k: np.array([math.cos(a), math.sin(a)]) for k, a in angle.items()}
    u = np.linspace(0, 1, 30)[:, None]
    for a, b in graph.edges:
        curve = (1 - u) ** 2 * xy[a] + 2 * u * (1 - u) * 0.25 * (xy[a] + xy[b]) + u**2 * xy[b]
        ax.plot(curve[:, 0], curve[:, 1], color=PRIMARY[600], lw=0.8, alpha=0.5)
    shades = [PRIMARY[800], NEUTRAL[500]]
    ax.scatter(*np.array(list(xy.values())).T, s=30, color=[shades[(k // MODULE_SIZE) % 2] for k in xy], zorder=3)
    ax.set_aspect("equal")
    ax.axis("off")


# ------------------------------------------------------------------ partitioning
DOMAINS = ["catalogue", "orders", "payments", "tickets"]
LAYERS = ["presentation", "business", "persistence"]


def partitions_touched(technical_share, rng, n=20_000, p_cell=0.8):
    """Mean number of top-level partitions touched by a change, for the two ways to partition.

    A business change concerns one domain and touches each of its layers with probability ``p_cell``; a
    technical change concerns one layer and touches each domain with the same probability (at least one cell).
    Returns ``(domain partitioning, technical partitioning)``.
    """
    technical = rng.uniform(size=n) < technical_share
    layers_hit = np.maximum(rng.binomial(len(LAYERS), p_cell, n), 1)
    domains_hit = np.maximum(rng.binomial(len(DOMAINS), p_cell, n), 1)
    by_domain = np.where(technical, domains_hit, 1)
    by_layer = np.where(technical, 1, layers_hit)
    return by_domain.mean(), by_layer.mean()


# ------------------------------------------------------------------ fallacy 1: reliability
def success_rate(calls, p_ok=0.999, retries=0):
    """Probability that a request needing ``calls`` successive remote calls succeeds."""
    return (1 - (1 - p_ok) ** (retries + 1)) ** calls


def pay_over_network(rng, n=100_000, loss=0.01, retry=True, idempotent=False):
    """Payments through a network that loses 1 message in 100, in each direction.

    When no answer comes back, the caller cannot know which way the message was lost. Returns the number of
    customers charged zero, one, and several times.
    """
    charges = np.zeros(n, int)
    waiting = np.ones(n, bool)
    for _ in range(4 if retry else 1):
        arrived = waiting & (rng.uniform(size=n) > loss)
        charges += arrived & ((charges == 0) | (not idempotent))
        answered = arrived & (rng.uniform(size=n) > loss)
        waiting &= ~answered
    return int((charges == 0).sum()), int((charges == 1).sum()), int((charges > 1).sum())


# ------------------------------------------------------------------ fallacy 2: latency
def chain_latency(calls, rng, n=40_000, mean=0.020, cv=0.5, slow_share=0.01, slow=0.400):
    """Total latency (seconds) of ``calls`` successive remote calls; 1 call in 100 takes 400 ms."""
    t = lognormal_times(mean, cv, (n, calls), rng)
    t[rng.uniform(size=t.shape) < slow_share] = slow
    return t.sum(axis=1)


# ------------------------------------------------------------------ fallacy 3: bandwidth and stamp coupling
def venue_profile(rows=20, seats_per_row=40):
    """Complete profile of a venue, as the Catalogue would return it: 800 seats with their coordinates."""
    seats = [{"row": chr(65 + r), "number": s + 1, "x": 12.5 * s, "y": 18.0 * r, "category": "A" if r < 6 else "B",
              "accessible": r == 0 and s < 4} for r in range(rows) for s in range(seats_per_row)]
    return {"id": 4812, "name": "Le Petit Tempo", "city": "Lyon", "address": "12 rue des Cuivres",
            "phone": "+33 4 00 00 00 00", "capacity": len(seats), "iban": "FR00 0000 0000 0000 0000 0000 000",
            "opening_hours": {day: "18:00-02:00" for day in ("tue", "wed", "thu", "fri", "sat")}, "seat_map": seats}


def payload_bytes(data):
    """Size of a message once written as compact JSON."""
    return len(json.dumps(data, separators=(",", ":")).encode())


def select(data, fields):
    """Field selector: keep only what the caller asked for."""
    return {k: data[k] for k in fields}


# ------------------------------------------------------------------ fallacy 5: topology
def timeouts_after_change(rng, days=14, change_day=7, per_day=20_000, timeout=0.200, before=0.080, extra=0.070):
    """Daily share of calls that exceed a timeout; a network change adds a detour from ``change_day`` on."""
    out = []
    for day in range(days):
        latency = lognormal_times(before, 0.45, per_day, rng) + (extra if day >= change_day else 0.0)
        out.append((latency > timeout).mean())
    return np.array(out)


# ------------------------------------------------------------------ fallacy 7: cost
def monthly_cost(services):
    """Monthly infrastructure bill (euros) by item. Invented unit prices, realistic structure.

    Two instances per service; one database each, smaller when there are several; a gateway, a message broker
    and a tracing platform appear as soon as the system is distributed.
    """
    distributed = services > 1
    return {"servers": 2 * services * (90 if distributed else 240), "databases": services * 110 if distributed else 220,
            "network": 60 + (120 + 25 * services if distributed else 0),
            "tracing": 40 + (150 + 35 * services if distributed else 0)}


# ------------------------------------------------------------------ fallacies 6 and 8: owners and packet sizes
#: Segments crossed by a request: (key of the segment, key of its owner, largest packet in bytes).
PATH = [("home", "customer", 1500), ("internet", "carrier", 1500), ("cloud", "cloud_team", 1500),
        ("vpn", "group_it", 1400), ("bank", "bank_it", 1500)]
HEADERS = 40  #: bytes used by the IPv4 and TCP headers in each packet


# ------------------------------------------------------------------ fallacy 9: versions
def versions_alive(rng, months=48, every=4, consumers=12, mean_delay=6.0, max_age=None):
    """Number of contract versions in use each month.

    A new version is published every ``every`` months. Each consumer moves to the latest version after a random
    delay, then waits for the next occasion. ``max_age``: versions older than this many months are switched
    off, which forces the late consumers to migrate.
    """
    current = np.zeros(consumers, int)
    next_move = rng.exponential(mean_delay, consumers)
    alive = []
    for month in range(months):
        latest = month // every
        moving = next_move <= month
        current[moving] = latest
        next_move[moving] = month + rng.exponential(mean_delay, moving.sum())
        if max_age is not None:
            # version v was replaced at month (v + 1) * every
            oldest = max((month - max_age) // every, 0)
            current = np.maximum(current, min(oldest, latest))
        alive.append(len(set(current) | {latest}))
    return np.array(alive)


# ------------------------------------------------------------------ fallacy 10: compensation
def stuck_orders(rng, waits, orders=1_000_000, ticket_failure=0.01, transient=0.05, outage=0.05, outage_mean=600.0):
    """Orders paid without a ticket whose refund never succeeded.

    The ticket step fails for 1% of the orders, so a refund is attempted. 5% of the attempts fail by chance. For
    5% of the orders, the bank is also in an outage lasting 10 minutes on average. ``waits``: seconds between
    the attempts. Returns ``(refunds needed, refunds never done)``.
    """
    need = rng.binomial(orders, ticket_failure)
    back = np.where(rng.uniform(size=need) < outage, rng.exponential(outage_mean, need), 0.0)
    done, clock = np.zeros(need, bool), 0.0
    for wait in [0.0, *waits]:
        clock += wait
        done |= (clock >= back) & (rng.uniform(size=need) > transient)
    return need, int((~done).sum())


# ------------------------------------------------------------------ fallacy 11: observability
STEPS = [("orders", 20), ("seating", 25), ("pricing", 10), ("payments", 180), ("tickets", 45), ("notifications", 60)]


def traces(rng, starts=(0, 60, 110), slow=(1, "seating", 380)):
    """Work intervals of a few simultaneous purchases: list of ``(request, service, start, end)`` in ms.

    ``slow = (request, service, duration)`` plants one abnormally long step.
    """
    out = []
    for r, begin in enumerate(starts):
        clock = begin
        for service, mean in STEPS:
            length = slow[2] if (r, service) == slow[:2] else float(lognormal_times(mean, 0.25, 1, rng)[0])
            out.append((r, service, clock, clock + length))
            clock += length + 6
    return out


# ------------------------------------------------------------------ exercises
NETWORK_MS = 30           #: round trip added to each remote call
WORK_MS = {"orders": 20, "seating": 25, "pricing": 8, "payments": 180, "tickets": 45, "notifications": 60}


def purchase_plan(kind):
    """Steps of a purchase seen by the customer: list of ``(service, start, network ms, work ms)``.

    ``"seq"``: everything in sequence; ``"par"``: seating and pricing are asked at the same time; ``"def"``: also,
    tickets and notifications are done after the answer to the customer.
    """
    stages = {"seq": [["seating"], ["pricing"], ["payments"], ["tickets"], ["notifications"]],
              "par": [["seating", "pricing"], ["payments"], ["tickets"], ["notifications"]],
              "def": [["seating", "pricing"], ["payments"]]}[kind]
    steps, clock = [("orders", 0, 0, WORK_MS["orders"])], WORK_MS["orders"]
    for stage in stages:
        steps += [(s, clock, NETWORK_MS, WORK_MS[s]) for s in stage]
        clock += NETWORK_MS + max(WORK_MS[s] for s in stage)
    return steps


def module_of(node):
    return node // MODULE_SIZE


def structure_violations(graph):
    """Two checks on a code graph: modules in a cycle, and links that bypass the front door of a module."""
    modules = nx.DiGraph((module_of(a), module_of(b)) for a, b in graph.edges if module_of(a) != module_of(b))
    in_cycle = sum(len(c) for c in nx.strongly_connected_components(modules) if len(c) > 1)
    bypass = sum(module_of(a) != module_of(b) and b % MODULE_SIZE != 0 for a, b in graph.edges)
    return in_cycle, bypass


def blame(events):
    """Duration of each step divided by the median duration of the same step in all requests.

    Returns an array with one row per request and one column per service of ``STEPS``.
    """
    names = [s for s, _ in STEPS]
    table = np.zeros((1 + max(e[0] for e in events), len(names)))
    for request, service, start, end in events:
        table[request, names.index(service)] = end - start
    return table / np.median(table, axis=0)
