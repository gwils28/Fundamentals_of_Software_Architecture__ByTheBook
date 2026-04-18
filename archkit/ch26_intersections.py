"""Chapter 26: is the architecture aligned with what surrounds it?

Each intersection gets a small model or a small check. All parameters are invented, except the star
ratings of the styles, which come from ``archkit.styles``. The docstrings say what is assumed.
"""

import ast
import re

import matplotlib.pyplot as plt
import networkx as nx
import numpy as np

from . import backbeat, styles
from .diagrams import Diagram
from .i18n import fmt, t
from .metrics import cycles, imports_graph
from .plotting import AMBER, BG, BLUE, GREEN, INK, INK2, NEUTRAL, PLUM, PRIMARY, RED, SEQ, TEAL, title

INTERSECTIONS = ["implementation", "infrastructure", "data", "practices", "teams", "integration", "enterprise",
                 "business", "ai"]


def draw_hub():
    """The architecture in the middle, its nine neighbours around it."""
    d = Diagram(13, 7.2, title=t("c26_hub_title"), subtitle=t("c26_hub_sub"))
    hub = d.box(6.5, 3.4, t("c26_hub"), w=2.7, h=1.2, kind="dark", bold=True, fontsize=11.5)
    spots = [(2.0, 6.0), (6.5, 6.0), (11.0, 6.0), (1.9, 4.27), (1.9, 2.53), (11.1, 3.4), (2.0, 0.8), (6.5, 0.8),
             (11.0, 0.8)]
    for i, (x, y) in enumerate(spots):
        kind = "blue" if i < 4 else "accent" if i < 8 else "plum"
        d.arrow(hub, d.box(x, y, t("c26_i_" + INTERSECTIONS[i]), w=3.5, h=1.1, kind=kind), style="<|-|>")
    d.show()


# ------------------------------------------------------------------ implementation
def replicated_memory(buyers, base=0.5, per_buyer=20e-6):
    """Memory (GB) of one instance when every instance keeps a copy of all the baskets (20 kB each)."""
    return base + per_buyer * np.asarray(buyers, float)


def partitioned_memory(buyers, per_instance=2000, copies=2, base=0.5, per_buyer=20e-6):
    """Memory (GB) of one instance when the baskets are shared out, each stored ``copies`` times."""
    buyers = np.asarray(buyers, float)
    instances = np.maximum(copies, np.ceil(buyers / per_instance))
    return base + copies * per_buyer * buyers / instances


def max_buyers(limit, base=0.5, per_buyer=20e-6):
    """Load at which the replicated cache fills an instance of ``limit`` GB."""
    return (limit - base) / per_buyer


SERVICES = ["catalogue", "seating", "orders", "tickets", "settlement"]

#: What the logical architecture allows.
ALLOWED = {("orders", "catalogue"), ("orders", "seating"), ("orders", "tickets"), ("seating", "catalogue"),
           ("settlement", "orders")}

#: What a few months without a check produced: shortcuts, each one reasonable on the day it was written.
SHORTCUTS = [("catalogue", "orders"), ("catalogue", "settlement"), ("tickets", "orders"), ("seating", "settlement")]


def service_sources(shortcuts=()):
    """Tiny source files, one per component, whose imports are the allowed ones plus ``shortcuts``."""
    pairs = sorted(ALLOWED) + list(shortcuts)
    return {s: "\n".join(f"import {b}" for a, b in pairs if a == s) + f"\n\nclass {s.title()}:\n    pass\n"
            for s in SERVICES}


def forbidden(sources, allowed=ALLOWED):
    """Imports found in the sources that the logical architecture does not allow."""
    return sorted(set(imports_graph(sources).edges) - set(allowed))


SPOTS = {"orders": (3.0, 3.95), "seating": (0.95, 2.7), "catalogue": (1.7, 0.7), "tickets": (5.05, 2.7),
         "settlement": (4.6, 0.7)}


def draw_structure(sources, ax, main, sub):
    """Components and imports: green when allowed, red when not (curved when the reverse import exists)."""
    d = Diagram(6, 4.6, title=main, subtitle=sub, ax=ax)
    boxes = {s: d.box(*SPOTS[s], t("c26_s_" + s), w=1.6, h=0.72, fontsize=9.5) for s in SERVICES}
    bad = set(forbidden(sources))
    edges = set(imports_graph(sources).edges)
    for a, b in sorted(edges):
        if (a, b) in bad:
            d.arrow(boxes[a], boxes[b], color=RED, curve=-0.35 if (b, a) in edges else 0.0, lw=1.8)
        else:
            d.arrow(boxes[a], boxes[b], color=PRIMARY[500])
    d.check()


FEATURES = ["programme", "seat_map", "basket", "payment", "ticket", "refund"]
LAYERS = ["presentation", "business", "persistence"]


def layered_sources(respected=True):
    """One file per feature and layer. Without the rule, SQL ends up wherever it was handy."""
    query = 'def {name}(db):\n    return db.execute("SELECT seat, held_until FROM holds WHERE part = ?", ["{name}"])\n'
    call = "def {name}(below):\n    return below.{name}()\n"
    leaks = {("presentation", "seat_map"), ("presentation", "basket"), ("presentation", "refund"),
             ("business", "programme"), ("business", "basket"), ("business", "payment"), ("business", "refund")}
    return {(layer, name): (query if layer == "persistence" or (not respected and (layer, name) in leaks) else call)
            .format(name=name) for layer in LAYERS for name in FEATURES}


def files_with_column(sources, column):
    """Files whose string constants (the SQL) mention ``column``."""
    word = re.compile(rf"\b{re.escape(column)}\b")
    return {key for key, src in sources.items() for node in ast.walk(ast.parse(src))
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and word.search(node.value)}


def draw_layers(sources, column, ax, main):
    """Files by layer; those to change when ``column`` is renamed are red."""
    hit = files_with_column(sources, column)
    ax.set(xlim=(-1.75, 6), ylim=(-0.75, 3.05))
    ax.axis("off")
    for row, layer in enumerate(reversed(LAYERS)):
        ax.text(-0.12, row + 0.38, t("c26_l_" + layer), ha="right", va="center", fontsize=9, color=INK2)
        for col, name in enumerate(FEATURES):
            touched = (layer, name) in hit
            ax.add_patch(plt.Rectangle((col + 0.05, row), 0.9, 0.76, fc=RED if touched else NEUTRAL[100],
                                       ec=BG))
            ax.text(col + 0.5, row + 0.38, t("c26_f_" + name), ha="center", va="center", fontsize=7.5,
                    color="white" if touched else INK2)
    title(ax, main, t("c26_layers_sub", n=len(hit), total=len(sources)))


# ------------------------------------------------------------------ infrastructure
def autoscale(stage="festival", per_instance=100.0, start=3, boot=180.0, check=30.0, target=0.6, ceiling=100,
              ready_at=None, step=1.0, until=1800.0):
    """Capacity of an autoscaled group around a sale opening (at 600 s), against the traffic.

    Every ``check`` seconds the group asks for enough instances to run at ``target`` load; they serve
    after ``boot`` seconds. ``ready_at = (time, count)`` prepares instances in advance. What exceeds the
    capacity in a given second is refused (no waiting, no retry). Returns (times, traffic, capacity).
    """
    s = backbeat.STAGES[stage]
    times = np.arange(0, until, step)
    traffic = backbeat.sale_opening(s["normal_rps"], s["peak_rps"])(times)
    orders, capacity, wanted = [], np.zeros_like(times), start
    if ready_at:
        orders.append(ready_at)
        wanted = max(wanted, ready_at[1])
    for i, now in enumerate(times):
        if i % int(check / step) == 0 and i:
            need = min(ceiling, int(np.ceil(traffic[i - 1] / (per_instance * target))))
            if need > wanted:
                orders.append((now + boot, need))
                wanted = need
        capacity[i] = per_instance * max([start] + [n for at, n in orders if at <= now])
    return times, traffic, capacity


def refused_share(traffic, capacity, times, start=600.0, minutes=10):
    """Share of the requests refused in the ``minutes`` that follow the opening."""
    window = (times >= start) & (times < start + 60 * minutes)
    return float(np.maximum(traffic - capacity, 0)[window].sum() / traffic[window].sum())


def placements(calls=6, machine=0.995, zone=0.9995, region=0.9999):
    """(network ms per purchase, availability) for four ways to place two copies of the services.

    Each purchase makes ``calls`` sequential calls. Orders of magnitude for one round trip: 0.05 ms on the
    same machine, 0.3 ms in a zone, 1 ms between zones, 30 ms between regions. Failures are independent
    at each level.
    """
    pair = 1 - (1 - machine) ** 2
    one_zone = zone * pair
    two_zones = region * (1 - (1 - zone * machine) ** 2)
    two_regions = 1 - (1 - region * zone * machine) ** 2
    return {"machine": (calls * 0.05, region * zone * machine), "zone": (calls * 0.3, region * one_zone),
            "zones": (calls * 1.0, two_zones), "regions": (calls * 30.0, two_regions)}


# ------------------------------------------------------------------ data
def draw_topologies():
    """One database, databases by domain, one database per service."""
    fig, axes = plt.subplots(1, 3, figsize=(13.4, 4.4))
    groups = {"single": [range(4)], "domain": [(0, 1), (2, 3)], "service": [(0,), (1,), (2,), (3,)]}
    names = ["catalogue", "seating", "orders", "settlement"]
    for ax, (name, parts) in zip(axes, groups.items()):
        d = Diagram(6, 4.2, title=t(f"c26_topo_{name}"), subtitle=t(f"c26_topo_{name}_sub"), ax=ax)
        boxes = [d.box(0.8 + 1.47 * i, 3.1, t("c26_s_" + s), w=1.38, h=0.8, kind="primary", fontsize=8)
                 for i, s in enumerate(names)]
        for part in parts:
            store = d.db(np.mean([boxes[i].x for i in part]), 1.1, "", w=1.1, h=1.1)
            for i in part:
                d.arrow(boxes[i], store)
        d.check()
    fig.tight_layout()
    plt.show()


# ------------------------------------------------------------------ engineering practices
def release_hours(services, releases=4, manual=3.0, automated=0.1, pipeline=40.0, share=0.0):
    """Hours per month spent releasing: by hand, and automated.

    Each service is released ``releases`` times a month. ``pipeline`` hours a month keep the automation
    itself running; ``share`` hours are added per service for its own configuration.
    """
    n = np.asarray(services, float)
    return n * releases * manual, pipeline + n * (releases * automated + share)


# ------------------------------------------------------------------ teams
def teams_involved(change, organisation):
    """Teams touched by a ``change`` ("feature" crosses the layers, "technical" crosses the domains)."""
    crossing = {("feature", "layers"): len(LAYERS), ("technical", "layers"): 1,
                ("feature", "domains"): 1, ("technical", "domains"): len(SERVICES)}
    return crossing[change, organisation]


def mean_teams(technical, organisation):
    """Mean number of teams per change when a share ``technical`` of the changes crosses the domains."""
    return ((1 - technical) * teams_involved("feature", organisation)
            + technical * teams_involved("technical", organisation))


def draw_org(organisation, ax, main):
    """Components as a grid (layer by domain), coloured by the team that owns them."""
    colors = [BLUE, AMBER, PLUM, GREEN, TEAL]
    ax.set(xlim=(-1.95, 5.05), ylim=(-0.72, 3.62))
    ax.axis("off")
    for row, layer in enumerate(reversed(LAYERS)):
        ax.text(-0.12, row + 0.42, t("c26_l_" + layer), ha="right", va="center", fontsize=9, color=INK2)
        for col in range(len(SERVICES)):
            ax.add_patch(plt.Rectangle((col + 0.04, row + 0.04), 0.92, 0.8, ec=BG, alpha=0.85,
                                       fc=colors[row if organisation == "layers" else col]))
    for col, s in enumerate(SERVICES):
        ax.text(col + 0.5, 3.1, t("c26_s_" + s), ha="center", fontsize=8.5, color=INK2)
    ax.add_patch(plt.Rectangle((2.1, -0.08), 0.8, 3.04, fc="none", ec=INK, lw=2.2))
    ax.text(2.5, -0.42, t("c26_org_n", n=teams_involved("feature", organisation)), ha="center", fontsize=10,
            fontweight="bold")
    title(ax, main, t("c26_org_sub"))


OWNERS = {"catalogue": "catalogue", "pricing": "catalogue", "seating": "seating", "orders": "orders",
          "payments": "orders", "tickets": "tickets", "notifications": "tickets", "settlement": "settlement",
          "reporting": "settlement"}
TALKS = {("catalogue", "orders"), ("orders", "tickets"), ("orders", "settlement"), ("catalogue", "tickets")}


def needed_talks(dependencies=backbeat.DEPENDENCIES, owners=OWNERS):
    """Pairs of teams whose modules depend on each other."""
    return {tuple(sorted((owners[a], owners[b]))) for a, b in dependencies if owners[a] != owners[b]}


def congruence(needed, talks):
    """Share of the needed conversations that do take place."""
    return len(needed & talks) / len(needed) if needed else 1.0


def draw_congruence(needed, talks, ax):
    """Team by team: needed and present, needed and missing, present without need."""
    n = len(SERVICES)
    ax.set(xlim=(-0.05, n - 1), ylim=(n - 0.95, -0.05), aspect="equal")
    ax.axis("off")
    for i in range(1, n):
        ax.text(-0.1, i - 0.5, t("c26_s_" + SERVICES[i]), ha="right", va="center", fontsize=10)
        for j in range(i):
            pair = tuple(sorted((SERVICES[i], SERVICES[j])))
            state = (pair in needed) + 2 * (pair in talks)
            face = [NEUTRAL[100], RED, NEUTRAL[300], GREEN][state]
            ax.add_patch(plt.Rectangle((j + 0.03, i - 0.97), 0.94, 0.94, fc=face, ec=BG))
            if state:
                ax.text(j + 0.5, i - 0.5, t(f"c26_talk_{state}"), ha="center", va="center", fontsize=9,
                        color=INK if state == 2 else "white")
    for j in range(n - 1):
        ax.text(j + 0.5, n - 0.85, t("c26_s_" + SERVICES[j]), ha="center", va="top", fontsize=10)


# ------------------------------------------------------------------ systems integration
def slow_partner(design, rng, threads=100, pages=40.0, purchases=20.0, until=480.0, slow=(120.0, 240.0), stuck=10.0):
    """Pages and purchases share a pool of ``threads``; a partner of the purchase slows down for a while.

    A page takes 50 ms, a purchase 150 ms plus the partner: 100 ms usually, ``stuck`` seconds while it is
    slow. ``design``: "wait" (no time limit), "timeout" (gives up after 1 s), "queue" (the message is left
    for later: 5 ms). When all threads are busy the request is refused. Returns (arrivals, refused, is_page).
    """
    from .sim import fifo_queue, poisson_arrivals
    total = pages + purchases
    arrivals = poisson_arrivals(total, until, rng)
    is_page = rng.uniform(size=len(arrivals)) < pages / total
    partner = np.where((arrivals >= slow[0]) & (arrivals < slow[1]), stuck, 0.1)
    partner = {"wait": partner, "timeout": np.minimum(partner, 1.0), "queue": np.full_like(partner, 0.005)}[design]
    result = fifo_queue(arrivals, np.where(is_page, 0.05, 0.15 + partner), servers=threads, capacity=threads)
    return arrivals, ~result.accepted, is_page


def refused_by_window(arrivals, refused, window=10.0):
    """(middle of each window, share of refused requests)."""
    index = (arrivals // window).astype(int)
    total = np.bincount(index)
    return (np.arange(len(total)) + 0.5) * window, np.bincount(index, weights=refused) / np.maximum(total, 1)


def draw_integration():
    """Three ways to talk to the same slow partner."""
    fig, axes = plt.subplots(1, 3, figsize=(13.4, 3.5))
    for ax, name in zip(axes, ("wait", "timeout", "queue")):
        d = Diagram(6, 3.3, title=t("c26_int_" + name), subtitle=t(f"c26_int_{name}_sub"), ax=ax)
        ours = d.box(1.05, 1.6, t("c26_s_orders"), w=1.6, h=0.95, kind="primary")
        theirs = d.box(4.95, 1.6, t("c26_int_partner"), w=1.7, h=0.95, kind="danger")
        if name == "queue":
            waiting = d.queue(3.0, 1.6, w=1.2, h=0.6)
            d.arrow(ours, waiting, ls="--")
            d.arrow(waiting, theirs, ls="--")
        else:
            d.arrow(ours, theirs, t("c26_int_10s" if name == "wait" else "c26_int_1s"),
                    color=RED if name == "wait" else None)
        d.check()
    fig.tight_layout()
    plt.show()


# ------------------------------------------------------------------ enterprise
STANDARDS = ["security", "bus", "cloud", "diagrams", "language", "data"]
#: +1 aligned, 0 exception agreed and dated, -1 gap that nobody has declared
POSITION = {"security": 1, "bus": 0, "cloud": 1, "diagrams": 1, "language": -1, "data": -1}


def draw_standards():
    """Group standards, what Backbeat does, and the status of each."""
    fig, ax = plt.subplots(figsize=(11.6, 4.6))
    n = len(STANDARDS)
    ax.set(xlim=(0, 11.6), ylim=(-0.1, n + 0.75))
    ax.axis("off")
    for x, key in ((0.15, "c26_std_rule"), (4.2, "c26_std_us"), (8.9, "c26_std_state")):
        ax.text(x, n + 0.28, t(key), fontweight="bold", fontsize=10, color=INK2)
    look = {1: (GREEN, "white"), 0: (AMBER, "white"), -1: (RED, "white")}
    for i, name in enumerate(STANDARDS):
        y = n - 1 - i
        ax.plot([0.1, 11.5], [y, y], color=NEUTRAL[200], lw=0.8)
        ax.text(0.15, y + 0.5, t("c26_std_" + name), va="center", fontsize=10)
        ax.text(4.2, y + 0.5, t(f"c26_std_{name}_us"), va="center", fontsize=9.5, color=INK2)
        face, ink = look[POSITION[name]]
        ax.add_patch(plt.Rectangle((8.9, y + 0.16), 2.5, 0.68, fc=face, ec="none"))
        ax.text(10.15, y + 0.5, t(f"c26_state_{POSITION[name] + 1}"), va="center", ha="center", fontsize=9.5,
                color=ink, fontweight="bold")
    title(ax, t("c26_std_title"), t("c26_std_sub"))
    fig.tight_layout()
    plt.show()


# ------------------------------------------------------------------ business
#: Weight (0 to 3) of what matters in each situation. "thrift" is 6 minus the cost of the style.
SITUATIONS = {
    "cuts": {"thrift": 3, "simplicity": 2, "maintainability": 1},
    "stable": {"thrift": 2, "simplicity": 1, "maintainability": 2, "testability": 1},
    "pivot": {"thrift": 1, "evolvability": 3, "deployability": 2, "testability": 1},
    "growth": {"scalability": 3, "elasticity": 2, "fault_tolerance": 2, "thrift": 1},
    "merger": {"evolvability": 3, "modularity": 3, "fault_tolerance": 1, "thrift": 1},
}


def fit(situation, style):
    """Weighted mean (1 to 5) of the ratings of ``style`` for a business ``situation``."""
    marks = {**styles.ratings(style), "thrift": 6 - styles.cost(style)}
    weights = SITUATIONS[situation]
    return sum(w * marks[c] for c, w in weights.items()) / sum(weights.values())


def draw_business():
    """Situations by styles, the best style of each row framed."""
    grid = np.array([[fit(s, a) for a in styles.STYLES] for s in SITUATIONS])
    fig, ax = plt.subplots(figsize=(12, 4.5))
    ax.imshow(grid, cmap=SEQ, vmin=1, vmax=5, aspect="auto")
    for i, row in enumerate(grid):
        for j, value in enumerate(row):
            ax.text(j, i, fmt(value, 1), ha="center", va="center", color="white" if value > 3.4 else INK, fontsize=10)
            if value > row.max() - 0.05:
                ax.add_patch(plt.Rectangle((j - 0.47, i - 0.46), 0.94, 0.92, fc="none", ec=AMBER, lw=3))
    ax.set_xticks(range(len(styles.STYLES)), [t("style_" + s) for s in styles.STYLES], rotation=22, ha="right",
                  fontsize=9)
    ax.set_yticks(range(len(SITUATIONS)), [t("c26_biz_" + s) for s in SITUATIONS])
    ax.grid(False)
    title(ax, t("c26_biz_title"), t("c26_biz_sub"))
    fig.tight_layout()
    plt.show()


def surprise_survival(studied, rng, concentration=1.0, weak=60, hits=3, surprises=400, trials=60):
    """Share of never-seen shocks survived after preparing for ``studied`` others.

    A system has ``weak`` weak points. Each shock presses on ``hits`` of them, the k-th with a weight
    ``1 / k ** concentration``. Preparing for a shock repairs the points it presses on; a surprise is
    survived when all the points it presses on are already repaired.
    """
    weights = 1 / np.arange(1, weak + 1) ** concentration
    # Gumbel trick: the largest keys are a weighted draw without replacement
    keys = np.log(weights) + rng.gumbel(size=(trials, studied + surprises, weak))
    shocks = np.argpartition(-keys, hits, axis=2)[:, :, :hits]
    survived = []
    for known in shocks:
        repaired = np.zeros(weak, bool)
        repaired[known[:studied].ravel()] = True
        survived.append(repaired[known[studied:]].all(axis=1).mean())
    return float(np.mean(survived))


# ------------------------------------------------------------------ generative AI
MESSAGES = 10
_SPAN = re.compile(r"\[(.+?)\]|<(.+?)>")
_MAIL = re.compile(r"\S+@\S+\w")
_NUMBER = re.compile(r"\+?\d[\d ]{6,}\d")


def messages():
    """``(plain text, private spans, useful spans)`` of the labelled test messages of the current language."""
    out = []
    for i in range(MESSAGES):
        marked = t(f"c26_msg_{i}")
        found = _SPAN.findall(marked)
        out.append((_SPAN.sub(lambda m: m[1] or m[2], marked), [a for a, _ in found if a], [b for _, b in found if b]))
    return out


def engine_timid(text):
    """Hides e-mail addresses and long numbers, nothing else."""
    return _NUMBER.sub("***", _MAIL.sub("***", text))


def engine_eager(text):
    """Hides every number and every capitalised word."""
    return re.sub(r"\b[A-ZÀ-Þ]\w*|\d[\d ]*", "***", _MAIL.sub("***", text))


def engine_names(text, known=("Awa", "Diallo", "Hugo", "Bernard", "Chen", "Sofia", "Lindqvist", "Omar")):
    """Like ``engine_timid``, plus a list of known names."""
    return re.sub("|".join(rf"\b{n}\b" for n in known), "***", engine_timid(text))


ENGINES = {"timid": engine_timid, "names": engine_names, "eager": engine_eager}


def evaluate(engine):
    """(share of private spans hidden, share of useful spans kept) on the labelled messages."""
    hidden, private, kept, useful = 0, 0, 0, 0
    for text, secrets, facts in messages():
        result = engine(text)
        hidden += sum(s not in result for s in secrets)
        kept += sum(f in result for f in facts)
        private, useful = private + len(secrets), useful + len(facts)
    return hidden / private, kept / useful


def guard(text):
    """Last check before a text leaves the service: no address and no long number may remain."""
    return not (_MAIL.search(text) or _NUMBER.search(text))


def draw_ai():
    """The engine behind an interface, with a guardrail and an evaluation loop."""
    d = Diagram(13, 5.4, title=t("c26_ai_title"), subtitle=t("c26_ai_sub"))
    support = d.box(1.25, 3.3, t("c26_ai_support"), w=2.0, h=1.0)
    port = d.box(4.5, 3.3, t("c26_ai_port"), w=2.3, h=1.0, kind="primary", bold=True)
    rail = d.box(8.0, 3.3, t("c26_ai_guard"), w=2.2, h=1.0, kind="danger")
    out = d.box(11.5, 3.3, t("c26_ai_out"), w=2.2, h=1.0)
    engines = [d.box(3.0 + 1.5 * i, 1.1, t("c26_ai_engine", x="ABC"[i]), w=1.3, h=0.8, kind="plum") for i in range(3)]
    for engine in engines:
        d.arrow(port, engine)
    check = d.box(8.5, 1.1, t("c26_ai_evals"), w=2.5, h=1.0, kind="accent")
    human = d.person(11.5, 1.1, t("c26_ai_human"), kind="neutral")
    d.arrow(support, port)
    d.arrow(port, rail)
    d.arrow(rail, out, t("c26_ai_ok"))
    d.arrow(rail, human, t("c26_ai_ko"), color=RED)
    d.arrow(check, engines[2], ls="--")
    d.show()


# ------------------------------------------------------------------ exercises
def chain_through_bus(own, bus, partner, buffered):
    """Availability of a purchase that informs the group: chained calls, or a message kept for later."""
    return own if buffered else own * bus * partner


def review(rng):
    """The alignment review of exercise B5: ``[(intersection, value, threshold, aligned)]``."""
    broken = service_sources(SHORTCUTS)
    times, traffic, capacity = autoscale()
    arrivals, refused, _ = slow_partner("timeout", rng)
    rows = [
        ("implementation", len(forbidden(broken)) + len(cycles(imports_graph(broken))), 0, "max"),
        ("data", len({layer for layer, _ in files_with_column(layered_sources(False), "held_until")}), 1, "max"),
        ("infrastructure", 100 * refused_share(traffic, capacity, times), 1, "max"),
        ("teams", 100 * congruence(needed_talks(), TALKS), 80, "min"),
        ("integration", 100 * refused.mean(), 1, "max"),
        ("enterprise", sum(v < 0 for v in POSITION.values()), 0, "max"),
    ]
    return [(n, v, limit, v <= limit if way == "max" else v >= limit) for n, v, limit, way in rows]


def draw_review(rows):
    """One line per check: measure, threshold, verdict."""
    fig, ax = plt.subplots(figsize=(11, 0.62 * len(rows) + 1.3))
    n = len(rows)
    ax.set(xlim=(0, 11), ylim=(0, n + 0.7))
    ax.axis("off")
    for x, key in ((0.1, "c26_rev_what"), (6.6, "c26_rev_value"), (7.9, "c26_rev_limit")):
        ax.text(x, n + 0.25, t(key), fontsize=9.5, fontweight="bold", color=INK2)
    for i, (name, value, limit, ok) in enumerate(rows):
        y = n - 1 - i
        ax.plot([0, 11], [y, y], color=NEUTRAL[200], lw=0.8)
        ax.text(0.1, y + 0.5, t("c26_rev_" + name), va="center", fontsize=10)
        ax.text(6.9, y + 0.5, fmt(value, 0 if float(value).is_integer() else 1), va="center", fontsize=10.5,
                fontweight="bold")
        ax.text(8.2, y + 0.5, fmt(limit, 0), va="center", fontsize=10, color=INK2)
        ax.add_patch(plt.Rectangle((9.3, y + 0.16), 1.6, 0.68, fc=GREEN if ok else RED, ec="none"))
        ax.text(10.1, y + 0.5, t("c26_rev_ok" if ok else "c26_rev_ko"), va="center", ha="center", color="white",
                fontweight="bold", fontsize=9.5)
    title(ax, t("c26_rev_title"), t("c26_rev_sub"))
    fig.tight_layout()
    plt.show()


def reachable(sources, start):
    """Components that a change of ``start`` can reach by following imports backwards."""
    graph = imports_graph(sources)
    return nx.ancestors(graph, start)
