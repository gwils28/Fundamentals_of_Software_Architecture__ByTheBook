"""Chapter 19: from needs to an architecture style, step by step and in plain sight.

The method has three parts: group the parts of the system whose needs are alike (``group_parts``),
keep the styles that reach the required level on the driving characteristics and take the cheapest
(``choose``), then check how solid the answer is (``stability``, ``tipping_points``).
Needs are invented for Backbeat; the ratings of the styles are those of ``archkit.styles``.
"""

from collections import Counter
from dataclasses import dataclass

import numpy as np

from . import backbeat, styles
from .sim import fifo_queue

CHARS = ["responsiveness", "scalability", "elasticity", "fault_tolerance", "maintainability", "testability",
         "deployability", "evolvability"]

#: Level required (1 to 5) for each part of Backbeat at the festival stage, in the order of ``CHARS``.
_NEEDS = {
    "catalogue": (3, 3, 2, 3, 4, 4, 4, 3),
    "sales": (3, 2, 2, 3, 4, 4, 4, 3),
    "seating": (5, 5, 5, 3, 3, 2, 3, 2),
    "tickets": (2, 3, 3, 5, 3, 3, 3, 5),
    "reporting": (2, 2, 2, 4, 3, 3, 3, 5),
    "settlement": (2, 2, 2, 5, 4, 3, 3, 4),
}
PARTS = list(_NEEDS)
NEEDS = {p: dict(zip(CHARS, row)) for p, row in _NEEDS.items()}

#: The three groups found by ``group_parts`` and the characteristics that drive each of them.
QUANTA = {"core": ["catalogue", "sales"], "opening": ["seating"], "after": ["tickets", "reporting", "settlement"]}
DRIVERS = {
    "core": ["maintainability", "testability", "deployability", "fault_tolerance"],
    "opening": ["elasticity", "responsiveness", "scalability"],
    "after": ["fault_tolerance", "evolvability"],
}

#: Driving needs of Backbeat taken as a whole at its first two stages.
STAGE_NEEDS = {
    "club": {"simplicity": 4, "responsiveness": 3},
    "network": {"simplicity": 4, "maintainability": 2, "evolvability": 2},
}


# ------------------------------------------------------------------ grouping
def group_parts(needs=NEEDS, tol=1):
    """Group the parts whose needs never differ by more than ``tol`` on any characteristic."""
    groups = []
    for part, need in needs.items():
        for g in groups:
            if all(abs(need[c] - needs[other][c]) <= tol for other in g for c in need):
                g.append(part)
                break
        else:
            groups.append([part])
    return groups


def merged_needs(parts, needs=NEEDS):
    """A group must satisfy its most demanding member on each characteristic."""
    return {c: max(needs[p][c] for p in parts) for c in needs[parts[0]]}


# ------------------------------------------------------------------ choosing
@dataclass
class Choice:
    qualified: list       #: styles reaching every driving level, cheapest first
    shortfall: dict       #: style -> stars missing on the other characteristics

    @property
    def style(self):
        return self.qualified[0] if self.qualified else None


def missing(need, rating):
    """Stars missing to reach the required levels, summed over the characteristics."""
    return sum(max(0, level - rating[c]) for c, level in need.items())


def choose(need, drivers=None, ratings=None):
    """Styles that reach every driving level, ordered by cost, then by what they lack elsewhere."""
    ratings = ratings or {s: styles.ratings(s) for s in styles.STYLES}
    drivers = list(drivers or need)
    must = {c: need[c] for c in drivers}
    rest = {c: v for c, v in need.items() if c not in drivers}
    lack = {s: missing(rest, r) for s, r in ratings.items()}
    ok = [s for s, r in ratings.items() if missing(must, r) == 0]
    return Choice(sorted(ok, key=lambda s: (styles.cost(s), lack[s])), lack)


def choose_quantum(name):
    return choose(merged_needs(QUANTA[name]), DRIVERS[name])


def stability(name, doubt, draws=4000, seed=19):
    """Share of the draws won by each style when every rating may be wrong by one star.

    Each rating moves by one star, up or down, with probability ``doubt``.
    """
    rng = np.random.default_rng(seed)
    need, base = merged_needs(QUANTA[name]), styles.rating_matrix()
    wins = Counter()
    for _ in range(draws):
        noise = rng.choice([-1, 0, 1], base.shape, p=[doubt / 2, 1 - doubt, doubt / 2])
        m = np.clip(base + noise, 1, 5)
        ratings = {s: dict(zip(styles.CHARACTERISTICS, row)) for s, row in zip(styles.STYLES, m)}
        wins[choose(need, DRIVERS[name], ratings).style] += 1
    return {s: n / draws for s, n in wins.most_common()}


def tipping_points(name):
    """Every one-star change of a driving need that changes the answer: ``[(char, delta, new style)]``."""
    need = merged_needs(QUANTA[name])
    now, out = choose(need, DRIVERS[name]).style, []
    for c in DRIVERS[name]:
        for delta in (-1, 1):
            if 1 <= need[c] + delta <= 5:
                new = choose({**need, c: need[c] + delta}, DRIVERS[name]).style
                if new != now:
                    out.append((c, delta, new))
    return out


# ------------------------------------------------------------------ the average and its favourite
ALL_CRITERIA = [*styles.CHARACTERISTICS, "affordability"]


def criteria_matrix():
    """Ratings of the styles, plus affordability (6 minus the cost)."""
    cost = np.array([[6 - styles.cost(s)] for s in styles.STYLES])
    return np.hstack([styles.rating_matrix(), cost])


def average_winners(kept, draws=20_000, seed=3):
    """Winner of the weighted average for random weights on ``kept`` random criteria out of 11."""
    rng = np.random.default_rng(seed)
    m = criteria_matrix()
    weights = rng.exponential(1.0, (draws, m.shape[1]))
    drop = np.argsort(rng.random(weights.shape), axis=1)[:, kept:]
    np.put_along_axis(weights, drop, 0.0, axis=1)
    best = (weights @ m.T).argmax(axis=1)
    return {s: float((best == i).mean()) for i, s in enumerate(styles.STYLES)}


# ------------------------------------------------------------------ boundaries and remote calls
FIVE_SERVICES = [{"catalogue", "pricing"}, {"seating"}, {"orders", "payments"}, {"tickets", "notifications"},
                 {"settlement", "reporting"}]


def crossings(partition):
    """Number of dependencies between Backbeat modules that cross a service boundary."""
    home = {m: i for i, group in enumerate(partition) for m in group}
    return sum(home[a] != home[b] for a, b in backbeat.DEPENDENCIES)


def all_partitions(items):
    """Every way to split ``items`` into non-empty groups."""
    if not items:
        yield []
        return
    first, rest = items[0], items[1:]
    for partition in all_partitions(rest):
        yield [{first}, *partition]
        for i, group in enumerate(partition):
            yield [*partition[:i], group | {first}, *partition[i + 1:]]


def crossing_table():
    """``{number of services: array of crossings over all the partitions of that size}``."""
    out = {}
    for p in all_partitions(backbeat.MODULES):
        out.setdefault(len(p), []).append(crossings(p))
    return {k: np.array(v) for k, v in sorted(out.items())}


# ------------------------------------------------------------------ a burst of refunds
def refund_burst(mode, n=2000, window=60.0, bank_rate=10.0, timeout=10.0, seed=5):
    """A cancelled concert: ``n`` refunds asked within ``window`` seconds, a bank that takes ``bank_rate``/s.

    ``sync``: the caller waits for the bank and gives up after ``timeout`` (no retry); ``async``: requests wait in
    a durable queue. Returns arrivals and completion times (nan: refund failed).
    """
    rng = np.random.default_rng(seed)
    arrivals = np.sort(rng.uniform(0, window, n))
    service = np.full(n, 1 / bank_rate)
    capacity = int(timeout * bank_rate) if mode == "sync" else None
    res = fifo_queue(arrivals, service, servers=1, capacity=capacity)
    return arrivals, res.finish


# ------------------------------------------------------------------ drawings
def draw_final(d, t):
    """Backbeat's topology for the festival stage, on a 13 x 7.4 ``Diagram``. Returns the elements by name."""
    e = {}
    d.zone(5.75, 5.05, 5.3, 3.9, t("c19_q_core"), kind="primary")
    d.zone(5.75, 1.4, 5.3, 2.4, kind="accent")
    d.text(3.25, 0.5, t("c19_q_opening"), ha="left", fontweight="bold", color="#5C330A")
    d.zone(11.0, 3.6, 3.8, 6.8, t("c19_q_after"), kind="blue")
    e["fan"] = d.person(0.75, 1.6, t("customer"))
    e["staff"] = d.person(0.75, 5.9, t("staff"))
    e["catalogue"] = d.box(4.1, 5.9, t("bb_catalogue"), w=1.6, kind="primary")
    e["sales"] = d.box(7.4, 5.9, t("c19_sales"), w=1.6, kind="primary")
    e["db"] = d.db(4.1, 3.95, t("c19_shared_db"), w=1.75, kind="primary")
    for i, x in enumerate((4.1, 5.75, 7.4)):
        e[f"grid{i}"] = d.box(x, 1.6, t("c19_unit", n=i + 1), w=1.1, h=0.8, kind="accent", fontsize=9)
    e["topic"] = d.queue(9.95, 5.9, t("c19_topic"), w=1.3, kind="blue", slots=3)
    for i, key in enumerate(("bb_tickets", "bb_notifications", "bb_reporting", "bb_settlement")):
        e[key] = d.box(11.75, 4.35 - 1.1 * i, t(key), w=1.9, h=0.75, kind="blue")
    d.arrow(e["staff"], e["catalogue"])
    d.arrow(e["fan"], e["grid0"])
    d.arrow(e["fan"], e["catalogue"], src="top", dst="left", curve=0.0)
    d.arrow(e["catalogue"], e["db"])
    d.arrow(e["sales"], e["db"], src="bottom", dst="right")
    d.arrow(e["sales"], e["grid2"])
    d.arrow(e["grid0"], e["grid1"], style="<|-|>", ls="--")
    d.arrow(e["grid1"], e["grid2"], style="<|-|>", ls="--")
    d.arrow(e["grid0"], e["db"], ls="--")
    d.arrow(e["sales"], e["topic"], ls="--")
    for key in ("bb_tickets", "bb_notifications", "bb_reporting", "bb_settlement"):
        box = e[key]
        d.ax.plot([9.95, 9.95], [5.1, box.y], color="#687463", lw=1.4, ls="--", zorder=2.4)
        d.arrow((9.95, box.y), box, ls="--")
    return e
