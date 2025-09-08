"""Chapter 7: architecture quanta, computed on a graph, and the effect of synchronous calls.

A system is described by its parts, the static links between them (what a part needs in order to run) and
the calls made at run time (synchronous or not). All parameters are invented for teaching.
"""

from collections import deque
from dataclasses import dataclass, field
from itertools import combinations

import numpy as np
from matplotlib.colors import LinearSegmentedColormap

from .backbeat import DEPENDENCIES, MODULES
from .i18n import labels, t
from .plotting import NEUTRAL, SECONDARY
from .sim import Simulator, poisson_arrivals

#: Occupancy of a service, from pale (free) to dark amber (full).
LOAD_MAP = LinearSegmentedColormap.from_list("c7_load", [NEUTRAL[100], SECONDARY[200], SECONDARY[500], SECONDARY[800]])


def cname(key):
    """Name of a characteristic: shared label if there is one, else the label of this chapter."""
    return t(f"char_{key}") if f"char_{key}" in labels() else t(f"c7_ch_{key}")


def part(name):
    """Name of a part: shared Backbeat label if there is one, else the label of this chapter."""
    return t(f"bb_{name}") if f"bb_{name}" in labels() else t(f"c7_p_{name}")


# ------------------------------------------------------------------ needs of each part
NEED_CHARS = ["elasticity", "performance", "availability", "integrity", "security", "auditability", "deployability"]
#: Level needed by each module, from 1 (usual) to 3 (driving). Our judgement.
NEEDS = {
    "catalogue": (3, 3, 3, 1, 1, 1, 2), "seating": (3, 3, 3, 3, 1, 1, 1), "pricing": (2, 2, 2, 2, 1, 1, 3),
    "orders": (3, 2, 3, 3, 2, 2, 1), "payments": (2, 1, 3, 3, 3, 3, 1), "tickets": (2, 2, 3, 2, 1, 1, 1),
    "notifications": (1, 1, 1, 1, 1, 1, 2), "settlement": (1, 1, 1, 3, 3, 3, 1), "reporting": (1, 1, 1, 2, 1, 2, 3),
}


def need_matrix(needs=None):
    """Parts in rows, characteristics in columns."""
    return np.array(list((needs or NEEDS).values()))


def cluster_order(needs, groups):
    """Hierarchical clustering of the parts: ``(order of the rows, group number of each part)``."""
    from scipy.cluster.hierarchy import fcluster, leaves_list, linkage

    tree = linkage(need_matrix(needs).astype(float), method="average")
    order = leaves_list(tree)
    return order, fcluster(tree, groups, criterion="maxclust")


# ------------------------------------------------------------------ the quantum as a graph problem
def groups_of(parts, links):
    """Connected groups, by union-find: start with one group per part, merge the two ends of each link."""
    leader = {p: p for p in parts}

    def find(p):
        while leader[p] != p:
            p = leader[p]
        return p

    for a, b in links:
        leader[find(a)] = find(b)
    groups = {}
    for p in parts:
        groups.setdefault(find(p), []).append(p)
    return sorted(groups.values(), key=len, reverse=True)


@dataclass
class System:
    """Parts by kind, static links, and calls at run time."""

    services: list
    screens: list = field(default_factory=list)
    stores: list = field(default_factory=list)
    static: list = field(default_factory=list)
    sync: list = field(default_factory=list)
    send: list = field(default_factory=list)

    @property
    def parts(self):
        return self.screens + self.services + self.stores

    def quanta(self, count_calls=True):
        """Architecture quanta. ``count_calls=False`` ignores the synchronous calls."""
        return groups_of(self.parts, self.static + (self.sync if count_calls else []))


SERVICES = ["catalogue", "orders", "payments", "tickets", "settlement"]


def topologies():
    """Four ways to build Backbeat with the same business parts."""
    own_db = [f"{s}_db" for s in SERVICES]
    own_ui = [f"{s}_ui" for s in SERVICES]
    to_db = [(s, f"{s}_db") for s in SERVICES]
    return {
        "monolith": System(["app"], ["ui"], ["db"], [("ui", "app"), ("app", "db")]),
        "shared_db": System(SERVICES, ["ui"], ["db"], [("ui", s) for s in SERVICES] + [(s, "db") for s in SERVICES]),
        "one_ui": System(SERVICES, ["ui"], own_db, [("ui", s) for s in SERVICES] + to_db),
        "split": System(SERVICES, own_ui, own_db, [(f"{s}_ui", s) for s in SERVICES] + to_db),
    }


def split_with_calls():
    """The split version, with the calls of a real purchase."""
    s = topologies()["split"]
    s.sync = [("orders", "catalogue"), ("orders", "payments")]
    s.send = [("payments", "tickets"), ("tickets", "settlement")]
    return s


#: State of the information system after two years: each shared element and the services that need it.
SHARED = {
    "web_ui": ["catalogue", "orders", "tickets"],
    "main_db": ["orders", "payments", "settlement", "reporting"],
    "customer_lib": ["orders", "tickets", "notifications"],
    "rate_file": ["pricing", "settlement"],
    "catalogue_db": ["catalogue", "pricing"],
}
SHARED_SERVICES = ["catalogue", "orders", "payments", "tickets", "settlement", "reporting", "notifications", "pricing"]


def count_after_removal(removed=()):
    """Number of quanta once some shared elements are gone (each service keeps its own copy)."""
    links = [(s, users[0]) for name, users in SHARED.items() if name not in removed for s in users[1:]]
    return len(groups_of(SHARED_SERVICES, links))


def merging_steps():
    """``[(shared element, number of groups)]`` when the shared elements are added one by one."""
    out, names = [(None, len(SHARED_SERVICES))], list(SHARED)
    for i in range(1, len(names) + 1):
        out.append((names[i - 1], count_after_removal(names[i:])))
    return out


def cheapest_cuts():
    """For each number of removals, the sets of shared elements that give the most quanta."""
    out = {}
    for k in range(len(SHARED) + 1):
        scores = {c: count_after_removal(c) for c in combinations(SHARED, k)}
        best = max(scores.values())
        out[k] = (best, [c for c, v in scores.items() if v == best])
    return out


# ------------------------------------------------------------------ how many quanta?
def partitions(items):
    """Every way to split a list into groups."""
    if not items:
        yield []
        return
    first, rest = items[0], items[1:]
    for p in partitions(rest):
        yield [[first]] + p
        for i in range(len(p)):
            yield p[:i] + [[first] + p[i]] + p[i + 1:]


def split_cost(groups, fixed=8.0, call=2.0):
    """``(level paid for nothing, fixed cost, calls between quanta)`` of one split.

    Inside a quantum, every module is built and operated at the highest level needed by any of them.
    ``fixed``: cost of one more thing to deploy and watch; ``call``: cost of a call that leaves a quantum.
    """
    home = {m: i for i, g in enumerate(groups) for m in g}
    extra = 0
    for g in groups:
        levels = np.array([NEEDS[m] for m in g])
        extra += int((levels.max(axis=0) - levels).sum())
    crossing = sum(home[a] != home[b] for a, b in DEPENDENCIES)
    return extra, fixed * len(groups), call * crossing


def _split_table():
    """Every split of the nine modules, with its raw costs (computed once)."""
    rows = []
    for p in partitions(MODULES):
        extra, n, crossing = split_cost(p, fixed=1.0, call=1.0)
        rows.append((p, extra, n, crossing))
    return rows


_TABLE = []


def best_splits(fixed=8.0, call=2.0):
    """``{number of quanta: (total cost, its three parts, split)}``: the best split of each size."""
    if not _TABLE:
        _TABLE.extend(_split_table())
    out = {}
    for p, extra, n, crossing in _TABLE:
        total = extra + fixed * n + call * crossing
        k = len(p)
        if k not in out or total < out[k][0]:
            out[k] = (total, (extra, fixed * n, call * crossing), p)
    return dict(sorted(out.items()))


# ------------------------------------------------------------------ burst: call or message
PAY_WORKERS, PAY_S = 4, 0.5       #: payments: four at a time, half a second each, that is 8 per second


def opening_burst(rng, normal=3.0, peak=30.0, start=60, length=60, duration=420):
    """Arrival times of purchases: quiet, a one-minute burst, quiet again."""
    a = poisson_arrivals(peak, duration, rng)
    rate = np.where((a >= start) & (a < start + length), peak, normal)
    return a[rng.uniform(0, peak, len(a)) < rate]


def call_payments(arrivals, slots=40, timeout=3.0):
    """Orders waits for Payments. Returns, for each purchase, the time of success (nan when it failed)."""
    free = [0.0] * PAY_WORKERS
    waiting, done = [], np.full(len(arrivals), np.nan)
    for i, a in enumerate(arrivals):
        waiting = [x for x in waiting if x > a]
        if len(waiting) >= slots:
            continue                                   # no slot left in Orders: refused at once
        w = int(np.argmin(free))
        end = max(a, free[w]) + PAY_S
        free[w] = end                                  # Payments works even if the caller has given up
        if end - a <= timeout:
            done[i] = end
            waiting.append(end)
        else:
            waiting.append(a + timeout)
    return done


def queue_payments(arrivals):
    """Orders leaves a message. Returns the time at which each payment is done (none is lost)."""
    free, done = [0.0] * PAY_WORKERS, np.empty(len(arrivals))
    for i, a in enumerate(arrivals):
        w = int(np.argmin(free))
        free[w] = done[i] = max(a, free[w]) + PAY_S
    return done


def backlog(arrivals, done, at):
    """Messages waiting or being processed at the given times."""
    return np.searchsorted(arrivals, at, side="right") - np.searchsorted(np.sort(done), at, side="right")


# ------------------------------------------------------------------ slowness that travels
class Pool:
    """A service with a limited number of slots; requests wait in line for one of them."""

    def __init__(self, sim, slots):
        self.sim, self.slots, self.used, self.line = sim, slots, 0, deque()

    def take(self, then):
        if self.used < self.slots:
            self.used += 1
            then()
        else:
            self.line.append(then)

    def give(self):
        if self.line:
            self.sim.at(0, self.line.popleft())
        else:
            self.used -= 1


SLOW_FROM, SLOW_TO, SLOW_END = 120, 300, 600
POOLS = {"orders": 20, "payments": 40, "bank": 100}
MODES = ["none", "timeout", "bulkhead", "async"]


def slow_bank(mode, seed=0, buy_rps=8.0, look_rps=20.0, bank_ok=0.2, bank_slow=4.0):
    """Ten minutes of traffic; the bank becomes slow between minutes 2 and 5.

    Orders answers two kinds of requests: *looking* at an order (nobody else is needed) and *buying* (calls
    Payments, which calls the bank). ``mode``: ``"none"``, ``"timeout"`` (give up after one second),
    ``"bulkhead"`` (at most 10 slots of Orders for purchases) or ``"async"`` (leave a message to Payments).
    """
    rng = np.random.default_rng(seed)
    sim = Simulator()
    pools = {k: Pool(sim, n) for k, n in POOLS.items()}
    looks, buys, used = [], [], []
    buying = [0]

    def bank_time():
        base = bank_slow if SLOW_FROM <= sim.now < SLOW_TO else bank_ok
        return base * rng.uniform(0.8, 1.2)

    def pay(finished):
        """Payments takes a slot, calls the bank, then releases both."""
        def at_bank():
            def end():
                pools["bank"].give()
                pools["payments"].give()
                finished()
            sim.at(bank_time(), end)
        pools["payments"].take(lambda: sim.at(0.05, lambda: pools["bank"].take(at_bank)))

    def look():
        start = sim.now

        def end():
            pools["orders"].give()
            looks.append((start, sim.now - start))
        pools["orders"].take(lambda: sim.at(0.05, end))

    def buy():
        start = sim.now
        if mode == "bulkhead":
            if buying[0] >= 10:
                buys.append((start, False, 0.0))
                return
            buying[0] += 1
        state = {"open": True}

        def close(ok):
            if state["open"]:
                state["open"] = False
                pools["orders"].give()
                buying[0] -= mode == "bulkhead"
                buys.append((start, ok, sim.now - start))

        def in_orders():
            if mode == "async":
                def leave():
                    pay(lambda: None)
                    close(True)
                sim.at(0.05, leave)
                return
            sim.at(0.05, lambda: pay(lambda: close(True)))
            if mode == "timeout":
                sim.at(1.05, lambda: close(False))
        pools["orders"].take(in_orders)

    def watch():
        used.append([pools[k].used / POOLS[k] for k in POOLS])
        if sim.now < SLOW_END - 1:
            sim.at(1.0, watch)

    for rate, fn in ((look_rps, look), (buy_rps, buy)):
        for a in poisson_arrivals(rate, SLOW_END, rng):
            sim.at(a, fn)
    sim.at(0, watch)
    sim.run()
    return np.array(looks), np.array(buys, float), np.array(used).T


def slow_bank_summary(mode, seed=0):
    """During the slow period: share of looks answered within a second, share of purchases accepted."""
    looks, buys, _ = slow_bank(mode, seed)
    a = (looks[:, 0] >= SLOW_FROM) & (looks[:, 0] < SLOW_TO)
    b = (buys[:, 0] >= SLOW_FROM) & (buys[:, 0] < SLOW_TO)
    ok = (buys[b, 1] == 1) & (buys[b, 2] <= 10)
    return float((looks[a, 1] <= 1).mean()), float(ok.mean())


# ------------------------------------------------------------------ Going Green kata
GREEN_CHARS = ["scalability", "availability", "deployability", "testability", "integrity", "security", "auditability"]
GREEN_NEEDS = {
    "kiosk": (3, 3, 2, 2, 1, 2, 1), "website": (3, 3, 2, 2, 1, 2, 1), "quote": (3, 3, 2, 2, 1, 1, 1),
    "assessment": (1, 1, 3, 3, 2, 1, 1), "price_rules": (1, 1, 3, 3, 2, 1, 1),
    "receiving": (1, 2, 1, 1, 3, 2, 3), "payment": (1, 2, 1, 1, 3, 3, 3), "accounting": (1, 1, 1, 1, 3, 3, 3),
    "reports": (1, 1, 1, 1, 3, 2, 3),
}


# ------------------------------------------------------------------ figures
#: One box style per quantum, the largest quantum first.
QUANTUM_KINDS = ["primary", "blue", "accent", "plum", "teal", "danger", "neutral"]


def _short(name):
    """Label of a part inside a topology diagram."""
    for end, key in (("_ui", "c7_ui"), ("_db", "c7_db")):
        if name.endswith(end):
            return t(key)
    return {"ui": t("c7_one_ui"), "db": t("c7_one_db"), "app": t("c7_app")}.get(name) or part(name)


def draw_system(system, ax, head, count_calls=True):
    """Screens on top, services in the middle, data at the bottom; one colour per quantum."""
    from .diagrams import Diagram
    from .plotting import RED

    groups = system.quanta(count_calls)
    kind = {p: QUANTUM_KINDS[i] for i, g in enumerate(groups) for p in g}
    calls = bool(system.sync or system.send)            # wider gaps, so that dashes stay visible
    width, step, w = (12.5, 2.55, 1.6) if calls else (8, 1.575, 1.42)
    d = Diagram(width, 4.3, title=head, subtitle=t("c7_top_sub", n=len(groups)), ax=ax)
    boxes = {}
    for y, names in ((3.65, system.screens), (2.1, system.services), (0.6, system.stores)):
        wide = len(names) == 1
        for i, name in enumerate(names):
            x = width / 2 if wide else 0.85 + step * i + 0.3 * calls
            if name in system.stores:
                boxes[name] = d.db(x, y, _short(name), w=7.4 if wide else 1.2, h=1.0, kind=kind[name], fontsize=9)
            else:
                boxes[name] = d.box(x, y, _short(name), w=7.4 if wide else w, h=0.7, kind=kind[name], fontsize=9)
    for a, b in system.static:
        x = boxes[a].x if boxes[a].w < 5 else boxes[b].x
        d.arrow((x, boxes[a].bottom[1]), (x, boxes[b].top[1]), style="-", lw=1.8)
    for a, b in system.sync:
        d.arrow(boxes[a], boxes[b], color=RED, lw=2.4)
    for a, b in system.send:
        d.arrow(boxes[a], boxes[b], ls="--", lw=1.8)
    d.check()


def draw_quantum():
    """Anatomy of one quantum, with its four properties."""
    from .diagrams import Diagram

    d = Diagram(12.5, 5.6, title=t("c7_ana_title"), subtitle=t("c7_ana_sub"))
    d.zone(4.3, 2.75, 4.4, 5.2, t("c7_ana_zone"), kind="primary", ls="-", fontsize=11)
    page = d.box(4.3, 4.25, t("c7_ana_page"), w=3.0, kind="primary")
    code = d.box(4.3, 2.75, t("c7_ana_code"), w=3.0, kind="primary", bold=True)
    data = d.db(4.3, 1.05, t("c7_ana_data"), w=3.0, kind="primary")
    d.arrow(page, code)
    d.arrow(code, data)
    other = d.box(11.2, 2.75, t("c7_ana_other"), w=2.3, h=1.3, kind="blue")
    d.arrow(code, other, ls="--")
    for x, y, i in ((1.05, 4.25, 0), (1.05, 1.05, 1), (8.35, 4.25, 2), (8.35, 1.75, 3)):
        d.text(x, y, t(f"c7_ana_{i}"), fontsize=9.5)
    d.show()


def draw_couplings():
    """Static coupling (needed to run) against dynamic coupling (created by a call)."""
    import matplotlib.pyplot as plt

    from .diagrams import Diagram

    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.4))
    d = Diagram(7, 4.2, title=t("c7_cpl_t0"), subtitle=t("c7_cpl_s0"), ax=axes[0])
    a, b = d.box(1.6, 3.3, part("catalogue"), w=2.0, kind="blue"), d.box(5.4, 3.3, part("orders"), w=2.0, kind="blue")
    lib = d.box(3.5, 1.1, t("c7_cpl_lib"), w=3.0, h=1.0, kind="accent")
    d.arrow(a, lib, src="bottom", style="-", lw=1.8)
    d.arrow(b, lib, src="bottom", style="-", lw=1.8)
    d.check()
    d = Diagram(7, 4.2, title=t("c7_cpl_t1"), subtitle=t("c7_cpl_s1"), ax=axes[1])
    a, b = d.box(1.6, 3.3, part("orders"), w=2.0, kind="blue"), d.box(5.4, 3.3, part("payments"), w=2.0, kind="blue")
    d.arrow(a, b, t("c7_cpl_call"), lw=2)
    d.db(1.6, 1.1, t("c7_db"), w=1.5)
    d.db(5.4, 1.1, t("c7_db"), w=1.5)
    d.arrow((1.6, 2.9), (1.6, 1.65), style="-", lw=1.8)
    d.arrow((5.4, 2.9), (5.4, 1.65), style="-", lw=1.8)
    d.check()
    fig.tight_layout()
    plt.show()


def draw_tree():
    """From the characteristics to the family of styles."""
    from .diagrams import Diagram

    d = Diagram(13.5, 7, title=t("c7_tree_title"), subtitle=t("c7_tree_sub"))
    q0 = d.box(2.3, 5.9, t("c7_tree_q0"), w=3.7, h=1.2, kind="accent", bold=True)
    q1 = d.box(2.3, 3.5, t("c7_tree_q1"), w=3.7, h=1.2, kind="accent")
    q2 = d.box(7.2, 3.5, t("c7_tree_q2"), w=3.4, h=1.2, kind="accent")
    q3 = d.box(11.6, 3.5, t("c7_tree_q3"), w=3.0, h=1.2, kind="accent")
    mono = d.box(7.2, 5.9, t("c7_tree_mono"), w=3.4, h=1.2, kind="primary")
    mono2 = d.box(11.6, 5.9, t("c7_tree_mono2"), w=3.0, h=1.2, kind="primary")
    shared = d.box(5.85, 1.1, t("c7_tree_shared"), w=2.75, h=1.4, kind="blue")
    apart = d.box(8.8, 1.1, t("c7_tree_apart"), w=2.6, h=1.4, kind="blue")
    warn = d.box(11.95, 1.1, t("c7_tree_warn"), w=2.7, h=1.4, kind="danger")
    d.arrow(q0, mono, t("c7_yes"))
    d.arrow(mono, mono2)
    d.arrow(q0, q1, t("c7_no"), text_offset=(0.45, -0.1))
    d.arrow(q1, q2)
    d.arrow(q2, q3)
    d.arrow(q2, shared, src="bottom", dst="top")
    d.arrow(q2, apart, src="bottom", dst="top")
    d.arrow(q3, warn, src="bottom", dst="top")
    d.show()


CLOUD_ROWS = ["code", "data", "scaling", "failover", "limits"]
#: Who takes care of each concern: 0 the team, 1 shared, 2 the provider.
CLOUD = {"machines": (0, 0, 0, 0, 0), "containers": (0, 0, 1, 1, 1), "blocks": (0, 1, 2, 2, 2)}


def draw_cloud():
    """Who carries the operational characteristics, by deployment model."""
    import matplotlib.pyplot as plt

    from .plotting import INK, PRIMARY, title

    colors = [SECONDARY[200], "#DCE6F1", PRIMARY[200]]
    fig, ax = plt.subplots(figsize=(10, 4.4))
    for j, column in enumerate(CLOUD.values()):
        for i, who in enumerate(column):
            ax.add_patch(plt.Rectangle((j - 0.47, i - 0.43), 0.94, 0.86, fc=colors[who], ec="none"))
            ax.text(j, i, t(f"c7_cloud_w{who}"), ha="center", va="center", color=INK, fontsize=10)
    ax.set_xlim(-0.55, 2.55)
    ax.set_ylim(4.55, -0.55)
    ax.xaxis.tick_top()
    ax.set_xticks(range(3), [t(f"c7_cloud_{c}") for c in CLOUD])
    ax.set_yticks(range(5), [t(f"c7_cloud_r_{r}") for r in CLOUD_ROWS])
    ax.tick_params(length=0, labelsize=10)
    ax.grid(False)
    ax.spines[:].set_visible(False)
    title(ax, t("c7_cloud_title"), None)
    ax.set_title(ax.get_title(loc="left"), loc="left", pad=16, fontweight=800)
    fig.tight_layout()
    plt.show()


def draw_needs(ax, needs, chars, groups, head, sub):
    """Needs of each part, rows sorted by similarity, one frame per group."""
    from .plotting import AMBER, BG, INK, SEQ, title

    order, group = cluster_order(needs, groups)
    m, names = need_matrix(needs)[order], np.array(list(needs))[order]
    ax.imshow(m, cmap=SEQ, vmin=0, vmax=4, aspect="auto")
    for (i, j), v in np.ndenumerate(m):
        ax.text(j, i, v, ha="center", va="center", color=BG if v == 3 else INK)
    edges = [0] + [i for i in range(1, len(order)) if group[order[i]] != group[order[i - 1]]] + [len(order)]
    for a, b in zip(edges, edges[1:]):
        ax.add_patch(_frame(a, b, m.shape[1], AMBER))
    ax.set_xticks(range(len(chars)), [cname(c) for c in chars], rotation=30, ha="right")
    ax.set_yticks(range(len(names)), [part(n) for n in names])
    ax.tick_params(length=0)
    ax.grid(False)
    ax.spines[:].set_visible(False)
    title(ax, head, sub)


def _frame(a, b, width, color):
    from matplotlib.patches import Rectangle

    return Rectangle((-0.5, a - 0.47), width, b - a - 0.06, fc="none", ec=color, lw=3, clip_on=False)


def draw_going_green():
    """Our proposal for the Going Green kata: three quanta linked by messages."""
    from .diagrams import Diagram

    d = Diagram(13, 6.2, title=t("c7_gg_title"), subtitle=t("c7_gg_sub"))
    d.zone(2.55, 3.3, 4.5, 5.6, t("c7_gg_z0"), kind="blue", ls="-", fontsize=10.5)
    d.zone(7.2, 3.3, 3.3, 5.6, t("c7_gg_z1"), kind="primary", ls="-", fontsize=10.5)
    d.zone(11.1, 3.3, 3.6, 5.6, t("c7_gg_z2"), kind="accent", ls="-", fontsize=10.5)
    kiosk = d.box(1.45, 4.6, part("kiosk"), w=1.8, kind="blue")
    web = d.box(3.65, 4.6, part("website"), w=1.8, kind="blue")
    quote = d.box(2.55, 3.0, part("quote"), w=2.4, kind="blue")
    d.db(2.55, 1.35, t("c7_db"), w=2.0, h=0.95, kind="blue")
    rules = d.box(7.2, 4.6, part("price_rules"), w=2.7, kind="primary")
    assess = d.box(7.2, 3.0, part("assessment"), w=2.7, kind="primary")
    d.db(7.2, 1.35, t("c7_db"), w=2.0, h=0.95, kind="primary")
    receive = d.box(11.1, 4.6, part("receiving"), w=2.9, kind="accent")
    pay = d.box(11.1, 3.0, t("c7_gg_pay"), w=2.9, kind="accent")
    d.db(11.1, 1.35, t("c7_db"), w=2.0, h=0.95, kind="accent")
    d.arrow(kiosk, quote, dst="top")
    d.arrow(web, quote, dst="top")
    d.arrow(rules, quote, ls="--", src="left", dst="right")
    d.arrow(rules, assess)
    d.arrow(receive, assess, ls="--", src="left", dst="right")
    d.arrow(assess, pay, ls="--")
    for x in (2.55, 7.2, 11.1):
        d.arrow((x, 2.6), (x, 1.85))
    d.show()
