"""Chapter 5: from business words to a short list of architecture characteristics.

Three small models: the nightly settlement (a composite need), a group of machines that grows
with the load (scalability against elasticity), and the count of tensions inside a list of
characteristics (the price of a long list). All parameters are invented for teaching.
"""

from dataclasses import dataclass
from itertools import combinations
from math import ceil

import numpy as np
from matplotlib.colors import LinearSegmentedColormap

from .i18n import labels, t
from .plotting import BLUE, NEUTRAL, SECONDARY

# ------------------------------------------------------------------ names


def cname(key):
    """Name of a characteristic: shared label if there is one, else the label of this chapter."""
    return t(f"char_{key}") if f"char_{key}" in labels() else t(f"c5_ch_{key}")


#: Business concern -> {characteristic: 2 (driving) or 1 (helps)}. Our reading of Backbeat, not a standard.
CONCERNS = {
    "festival": {"elasticity": 2, "scalability": 2, "availability": 2, "performance": 1},
    "trust": {"integrity": 2, "auditability": 2, "security": 2, "availability": 1},
    "faster": {"deployability": 2, "testability": 2, "modularity": 2, "simplicity": 1},
    "abroad": {"customizability": 2, "scalability": 1, "modularity": 1, "security": 1},
    "merger": {"interoperability": 2, "scalability": 1, "modularity": 1, "security": 1},
    "budget": {"simplicity": 2, "testability": 1},
}
CONCERN_CHARS = ["elasticity", "scalability", "availability", "performance", "integrity", "auditability", "security",
                 "deployability", "testability", "modularity", "customizability", "interoperability", "simplicity"]


def concern_matrix():
    """Concerns in rows, characteristics in columns, values 0 to 2."""
    return np.array([[CONCERNS[c].get(k, 0) for k in CONCERN_CHARS] for c in CONCERNS])


# ------------------------------------------------------------------ same total, different peaks
TICKETS = 30_000      #: tickets of one festival
SALE_DAYS = 10


def required_rates(tickets=TICKETS, days=SALE_DAYS, rush_share=0.6, rush_minutes=10):
    """Purchases per second to absorb, under three readings of the same total."""
    return {
        "even": tickets / (days * 24 * 3600),
        "evenings": tickets / (days * 4 * 3600),
        "rush": rush_share * tickets / (rush_minutes * 60),
    }


# ------------------------------------------------------------------ the settlement that must be on time
@dataclass
class Settlement:
    """Night run that pays the venues; it must end within ``window`` hours."""

    speed: float = 50.0            #: venues processed per hour
    resume: bool = False           #: restart where the run stopped, instead of from the beginning
    redundant: bool = False        #: a second database takes over during a maintenance
    controlled: bool = False       #: amounts are checked during the run and corrected before the payment


CRASH_PER_HOUR = 0.15
REPAIR_H = 0.5
DB_DOWN_NIGHTS = 0.06      #: share of nights with a long database unavailability
WRONG_NIGHTS = 0.05        #: share of nights with wrong input data


def on_time_share(system, venues, rng, nights=4000, window=6.0):
    """Share of nights when the venues are paid on time *and* the amounts are right."""
    work = venues / system.speed
    good = 0
    for _ in range(nights):
        clock, left = 0.0, work
        if rng.random() < DB_DOWN_NIGHTS and not system.redundant:
            clock += rng.uniform(1, 8)
        while left > 0 and clock < window:
            crash = rng.exponential(1 / CRASH_PER_HOUR)
            if crash >= left:
                clock, left = clock + left, 0.0
            else:
                clock += crash + rng.exponential(REPAIR_H)
                left = left - crash if system.resume else work
        wrong = rng.random() < WRONG_NIGHTS and not system.controlled
        good += left <= 0 and clock <= window and not wrong
    return good / nights


#: The narrow answer (go faster) and the complete one, built step by step.
SETTLEMENTS = {
    "base": Settlement(),
    "fast": Settlement(speed=200),
    "resume": Settlement(speed=200, resume=True, redundant=True),
    "all": Settlement(speed=200, resume=True, redundant=True, controlled=True),
}


# ------------------------------------------------------------------ scalability and elasticity
CAP_RPS = 50           #: requests per second handled by one machine
PATIENCE_S = 10        #: beyond this wait, the visitor leaves
TARGET = 0.7           #: the autoscaler aims at machines 70% busy


@dataclass
class ScalingRun:
    load: np.ndarray
    capacity: np.ndarray
    lost: np.ndarray       #: requests lost each second
    wait: np.ndarray       #: waiting time of a request arriving at that second

    @property
    def lost_share(self):
        return float(self.lost.sum() / self.load.sum())

    @property
    def machine_hours(self):
        return float(self.capacity.sum() / CAP_RPS / 3600)

    @property
    def worst_wait(self):
        return float(self.wait.max())


def scale(load, boot=120, start=2, ceiling=40, floor=None, autoscale=True, patience=PATIENCE_S, cool=300):
    """Second-by-second fluid model of a group of machines.

    ``boot``: seconds between ordering a machine and using it. ``floor``: minimum number of machines at
    each second (planned scaling). The autoscaler looks at the mean load of the last 30 seconds.
    """
    load = np.asarray(load, float)
    floor = np.zeros(len(load), int) if floor is None else np.asarray(floor, int)
    seen = np.concatenate([[0.0], np.cumsum(load)])
    n, queue, low_since, ordered = start, 0.0, 0, []
    capacity, lost, wait = np.zeros_like(load), np.zeros_like(load), np.zeros_like(load)
    for i, x in enumerate(load):
        while ordered and ordered[0][0] <= i:
            n += ordered.pop(0)[1]
        n = max(n, floor[i])
        if autoscale:
            a = max(0, i - 30)
            mean = (seen[i + 1] - seen[a]) / (i + 1 - a)
            wanted = min(ceiling, max(start, floor[i], ceil(mean / (CAP_RPS * TARGET))))
            coming = sum(k for _, k in ordered)
            if wanted > n + coming:
                ordered.append((i + boot, wanted - n - coming))
            low_since = low_since + 1 if wanted < n else 0
            if low_since >= cool:
                n, low_since = wanted, 0
        cap = n * CAP_RPS
        queue += x
        queue -= min(queue, cap)
        lost[i] = max(0.0, queue - cap * patience)
        queue -= lost[i]
        capacity[i], wait[i] = cap, queue / cap
    return ScalingRun(load, capacity, lost, wait)


def ramp(low, high, rise, before=300, after=900):
    """Load that goes from ``low`` to ``high`` in ``rise`` seconds, then stays there."""
    up = np.linspace(low, high, max(int(rise), 1))
    return np.concatenate([np.full(before, low, float), up, np.full(after, high, float)])


def lost_after_ramp(rise, boot):
    """Share of the requests lost in the 20 minutes that follow the start of the rise (40 to 600 rps)."""
    run = scale(ramp(40, 600, rise, after=max(900, 1200 - int(rise))), boot=boot)
    window = slice(300, 1500)
    return float(run.lost[window].sum() / run.load[window].sum())


def opening_day(opens_at=12 * 3600):
    """One day of the "network" stage, with one sale opening at noon."""
    from .backbeat import STAGES, sale_opening

    stage = STAGES["network"]
    return sale_opening(stage["normal_rps"], stage["peak_rps"], opens_at)(np.arange(24 * 3600))


def strategies(load, opens_at=12 * 3600, boot=120):
    """Five ways to face the same day."""
    peak = ceil(load.max() / CAP_RPS)
    planned = np.zeros(len(load), int)
    planned[opens_at - 900:opens_at + 1200] = peak
    return {
        "small": scale(load, autoscale=False),
        "auto": scale(load, boot=boot),
        "planned": scale(load, boot=boot, floor=planned),
        "room": scale(load, boot=boot, patience=np.inf),
        "big": scale(load, start=peak, autoscale=False),
    }


def lost_with_lead(lead_min, boot_min):
    """Requests lost around an opening when the machines of the peak are ordered ``lead_min`` before it."""
    opens_at = 1800
    load = opening_day(opens_at)[:3600]
    ready = opens_at + int(60 * (boot_min - lead_min))
    planned = np.zeros(len(load), int)
    planned[ready:] = ceil(load.max() / CAP_RPS)
    return float(scale(load, boot=60 * boot_min, floor=planned).lost.sum())


# ------------------------------------------------------------------ tensions between characteristics
TENSION_CHARS = ["performance", "scalability", "elasticity", "availability", "integrity", "security", "auditability",
                 "testability", "deployability", "customizability", "simplicity"]
#: Pairs that pull against each other, and pairs that help each other. Our judgement, open to debate.
TENSIONS = [
    ("performance", "security"), ("performance", "integrity"), ("performance", "auditability"),
    ("performance", "customizability"), ("performance", "simplicity"), ("scalability", "integrity"),
    ("scalability", "simplicity"), ("elasticity", "integrity"), ("elasticity", "simplicity"),
    ("availability", "integrity"), ("availability", "simplicity"), ("security", "deployability"),
    ("security", "simplicity"), ("auditability", "deployability"), ("auditability", "simplicity"),
    ("testability", "customizability"), ("customizability", "simplicity"),
]
SYNERGIES = [
    ("scalability", "elasticity"), ("scalability", "availability"), ("integrity", "auditability"),
    ("security", "auditability"), ("testability", "deployability"), ("testability", "simplicity"),
    ("deployability", "simplicity"), ("availability", "deployability"),
]


def tension_matrix():
    """Symmetric matrix: -1 tension, +1 synergy, 0 neutral."""
    m = np.zeros((len(TENSION_CHARS),) * 2, int)
    for pairs, value in ((TENSIONS, -1), (SYNERGIES, 1)):
        for a, b in pairs:
            i, j = TENSION_CHARS.index(a), TENSION_CHARS.index(b)
            m[i, j] = m[j, i] = value
    return m


def count_tensions(chosen):
    """Number of pairs in tension inside a list of characteristics."""
    chosen = set(chosen)
    return sum(a in chosen and b in chosen for a, b in TENSIONS)


def tensions_by_size():
    """``{k: [number of tensions of every list of k characteristics]}``, by full enumeration."""
    n = len(TENSION_CHARS)
    return {k: [count_tensions(c) for c in combinations(TENSION_CHARS, k)] for k in range(1, n + 1)}


# ------------------------------------------------------------------ choosing the top three
#: Seven driving characteristics kept for Backbeat, and the three chosen by each stakeholder.
DRIVING = ["elasticity", "availability", "integrity", "deployability", "security", "performance", "customizability"]
VOTES = {
    "sales": ["elasticity", "availability", "performance"],
    "finance": ["integrity", "security", "availability"],
    "venues": ["integrity", "customizability", "availability"],
    "product": ["deployability", "elasticity", "performance"],
    "ops": ["availability", "elasticity", "integrity"],
}


def tally(votes=None):
    """Number of votes of each driving characteristic, highest first (ties: order of the worksheet)."""
    votes = votes or VOTES
    count = {c: sum(c in v for v in votes.values()) for c in DRIVING}
    return dict(sorted(count.items(), key=lambda kv: -kv[1]))


# ------------------------------------------------------------------ figures
#: Losses, from pale to dark amber (green is kept for what goes well).
LOSS_MAP = LinearSegmentedColormap.from_list("c5_loss", [NEUTRAL[50], SECONDARY[200], SECONDARY[400], SECONDARY[700]])


def draw_iceberg():
    """Explicit characteristics above the water, implicit ones below."""
    from matplotlib.patches import Polygon, Rectangle

    from .diagrams import Diagram

    d = Diagram(12, 6.6, title=t("c5_ice_title"), subtitle=t("c5_ice_sub"))
    d.ax.add_patch(Rectangle((0, 0), 12, 4.35, fc="#DCE6F1", alpha=0.55, zorder=0.5))
    d.ax.add_patch(Polygon([(3.3, 4.35), (4.0, 5.9), (6.1, 6.55), (7.9, 6.05), (8.7, 4.35), (9.75, 3.0), (9.3, 1.1),
                            (6.3, 0.1), (2.9, 0.95), (2.35, 2.9)], closed=True, fc="white", ec=NEUTRAL[300], lw=1.4,
                           zorder=0.8))
    d.ax.plot([0, 12], [4.35, 4.35], color=BLUE, lw=1.6, zorder=1)
    for x, y, key in [(6.0, 5.75, "0"), (6.0, 4.9, "1")]:
        d.box(x, y, t(f"c5_ice_ex{key}"), w=3.3, h=0.62, kind="primary", fontsize=9)
    for x, y, key in [(4.45, 3.5, "0"), (7.55, 3.5, "1"), (4.35, 2.45, "2"), (7.65, 2.45, "3"), (4.5, 1.4, "4"),
                      (7.5, 1.4, "5")]:
        d.box(x, y, t(f"c5_ice_im{key}"), w=2.9, h=0.75, kind="blue", fontsize=9)
    d.text(0.2, 5.4, t("c5_ice_top"), ha="left", fontsize=10, fontweight="bold")
    d.text(0.2, 2.45, t("c5_ice_bottom"), ha="left", fontsize=10, fontweight="bold")
    d.text(11.8, 5.4, t("c5_ice_top2"), ha="right")
    d.text(11.8, 2.45, t("c5_ice_bottom2"), ha="right")
    d.show()


def draw_worksheet():
    """Worksheet of one page: seven slots, the implicit ones, the discarded ones, three ticks."""
    from .diagrams import Diagram

    d = Diagram(12, 6.4, title=t("c5_ws_title"), subtitle=t("c5_ws_sub"))
    d.zone(2.6, 3.2, 4.9, 6.2, t("c5_ws_driving"), kind="primary", ls="-", fontsize=10.5)
    d.zone(7.05, 3.2, 3.5, 6.2, t("c5_ws_implicit"), kind="blue", ls="-", fontsize=10.5)
    d.zone(10.45, 3.2, 2.9, 6.2, t("c5_ws_others"), kind="neutral", ls="-", fontsize=10.5)
    top = list(tally())[:3]
    for i, key in enumerate(DRIVING):
        y = 5.25 - 0.76 * i
        d.box(2.35, y, cname(key), w=3.6, h=0.56, kind="accent" if key in top else "primary", bold=key in top)
        d.box(4.55, y, "×" if key in top else " ", w=0.45, h=0.45, kind="accent" if key in top else "ghost", bold=True)
    for i, key in enumerate(["simplicity", "maintainability", "observability"]):
        d.box(7.05, 5.25 - 0.76 * i, cname(key), w=3.0, h=0.56, kind="blue")
    d.box(7.05, 1.9, t("c5_ws_pulled"), w=3.0, h=1.1, kind="ghost", ls="--", fontsize=9)
    d.arrow((5.5, 1.9), (4.95, 2.1), color="#3A6EA5")
    for i, key in enumerate(["interoperability", "auditability", "evolvability"]):
        d.box(10.45, 5.25 - 0.76 * i, cname(key), w=2.5, h=0.56, kind="neutral", fontsize=9.5)
    d.show()
