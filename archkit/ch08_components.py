"""Chapter 8: logical components of Backbeat, their stories, their size and their coupling."""

from dataclasses import dataclass
from itertools import combinations
from pathlib import PurePosixPath

import networkx as nx
import numpy as np

from .backbeat import SERVICE_MS, sale_opening
from .i18n import t
from .plotting import BG, INK2, NEUTRAL, PRIMARY
from .sim import fifo_queue, lognormal_times, poisson_arrivals, varying_arrivals


# ------------------------------------------------------------------ user stories
@dataclass(frozen=True)
class Story:
    actor: str        #: who asks for it
    entity: str       #: noun it seems to be about (used by the entity trap)
    component: str    #: component named after an action
    data: frozenset   #: data read or written


def _story(actor, entity, component, data):
    return Story(actor, entity, component, frozenset(data.split()))


#: Twenty stories of Backbeat. The allocation is ours: another architect could argue for a few changes.
STORIES = {
    "browse": _story("customer", "event", "browse_events", "events"),
    "details": _story("customer", "event", "browse_events", "events venues"),
    "publish": _story("venue", "event", "publish_event", "events venues"),
    "plan": _story("venue", "venue", "publish_event", "venues seat_map"),
    "hold": _story("customer", "order", "hold_seats", "seat_map holds"),
    "release": _story("system", "order", "hold_seats", "seat_map holds"),
    "price": _story("customer", "order", "price_order", "events fees"),
    "place": _story("customer", "order", "place_order", "orders holds"),
    "validate": _story("customer", "order", "place_order", "orders customers"),
    "history": _story("customer", "order", "place_order", "orders customers"),
    "pay": _story("customer", "order", "take_payment", "payments orders"),
    "refund": _story("staff", "order", "take_payment", "payments orders"),
    "issue": _story("system", "ticket", "issue_tickets", "tickets orders"),
    "resend": _story("customer", "ticket", "issue_tickets", "tickets customers"),
    "scan": _story("venue", "ticket", "check_entry", "tickets entries"),
    "confirm": _story("system", "customer", "notify", "messages customers"),
    "remind": _story("system", "customer", "notify", "messages customers events"),
    "settle": _story("system", "order", "settle_venues", "payments settlements"),
    "statement": _story("venue", "venue", "settle_venues", "settlements venues"),
    "report": _story("staff", "order", "report_sales", "orders events"),
}
COMPONENTS = list(dict.fromkeys(s.component for s in STORIES.values()))
ENTITIES = ["event", "order", "ticket", "customer", "venue"]
ACTORS = ["customer", "venue", "staff", "system"]

#: Steps of the main journey, in order, and the component each one suggests.
WORKFLOW = [("browse", "browse_events"), ("hold", "hold_seats"), ("price", "price_order"), ("place", "place_order"),
            ("pay", "take_payment"), ("issue", "issue_tickets"), ("confirm", "notify"), ("scan", "check_entry")]


def allocate(attribute):
    """``{component: [stories]}``, grouping the stories by ``"component"``, ``"entity"`` or ``"actor"``."""
    out = {}
    for name, story in STORIES.items():
        out.setdefault(getattr(story, attribute), []).append(name)
    return out


def actors_served(names):
    """Number of different actors who can ask a component to change."""
    return len({STORIES[n].actor for n in names})


def collision_probability(allocation):
    """Probability that two stories picked at random (with replacement) live in the same component."""
    sizes = np.array([len(v) for v in allocation.values()], float)
    return float(((sizes / sizes.sum()) ** 2).sum())


VAGUE_SUFFIXES = ("manager", "handler", "controller", "supervisor", "engine", "processor", "service", "utils")


def vague_names(names):
    """Names that say what a component is about, but not what it does."""
    return [n for n in names if n.lower().endswith(VAGUE_SUFFIXES)]


# ------------------------------------------------------------------ components in the code
SOURCE_TREE = """
backbeat/catalogue/browse_events/search.py
backbeat/catalogue/browse_events/event_page.py
backbeat/catalogue/publish_event/form.py
backbeat/sales/hold_seats/holds.py
backbeat/sales/hold_seats/expiry.py
backbeat/sales/place_order/basket.py
backbeat/sales/place_order/validation.py
backbeat/sales/take_payment/bank.py
backbeat/sales/discounts.py
backbeat/access/issue_tickets/qr_code.py
backbeat/access/check_entry/scanner.py
""".split()


def components_from_paths(paths):
    """Split source files into components (leaf folders) and orphans.

    An orphan is a file placed in a folder that also contains other folders: it belongs to a domain but to
    no component. Returns ``({folder: [files]}, [orphans])``.
    """
    files = [PurePosixPath(p) for p in paths]
    folders = {f.parent for f in files}
    inner = {parent for folder in folders for parent in folder.parents}
    components, orphans = {}, []
    for f in files:
        if f.parent in inner:
            orphans.append(str(f))
        else:
            components.setdefault(str(f.parent), []).append(f.name)
    return components, orphans


# ------------------------------------------------------------------ responsibilities and cohesion
#: What an oversized "place order" component does, and the data each task needs.
RESPONSIBILITIES = {
    "basket": {"basket", "price"}, "validate": {"basket", "customer"}, "number": {"basket", "order"},
    "charge": {"payment", "order"}, "refund": {"payment"}, "receipt": {"payment", "customer"},
    "qr": {"ticket", "order"}, "pdf": {"ticket"},
    "mail": {"message", "customer"}, "remind": {"message"},
}


def shared_data_graph(tasks):
    """Tasks linked when they use common data; the weight is the number of common items."""
    g = nx.Graph()
    g.add_nodes_from(tasks)
    for a, b in combinations(tasks, 2):
        common = len(tasks[a] & tasks[b])
        if common:
            g.add_edge(a, b, weight=common)
    return g


def split(graph, n):
    """Split the tasks into ``n`` groups, keeping the strongly linked ones together (greedy modularity)."""
    groups = nx.community.greedy_modularity_communities(graph, weight="weight", cutoff=n, best_n=n)
    return [sorted(g) for g in groups]


def natural_split(graph):
    """Grouping with the best modularity, whatever the number of groups."""
    return [sorted(g) for g in nx.community.greedy_modularity_communities(graph, weight="weight")]


def cross_links(graph, groups):
    """Number of links between tasks of different groups."""
    where = {task: i for i, group in enumerate(groups) for task in group}
    return sum(where[a] != where[b] for a, b in graph.edges)


# ------------------------------------------------------------------ characteristics: one queue or two
HOLD_S = SERVICE_MS["seating"] / 1000


def counter_wait(split_pools, rng, workers=8, normal=40, peak=600, counter_rps=1.0, opens_at=120.0, decay=60.0,
                 duration=600.0):
    """Seat holds during a sale opening, asked by the public web site and by the venues' ticket counters.

    ``split_pools=False``: one pool of ``workers`` serves everybody. ``True``: one worker is reserved for the
    counters, the others serve the public. Returns ``{"web"|"counter": (arrival times, waiting times)}``.
    """
    web = varying_arrivals(sale_opening(normal, peak, opens_at, decay), peak, duration, rng)
    counter = poisson_arrivals(counter_rps, duration, rng)
    s_web = lognormal_times(HOLD_S, 0.5, len(web), rng)
    s_counter = lognormal_times(HOLD_S, 0.5, len(counter), rng)
    if split_pools:
        a, b = fifo_queue(web, s_web, workers - 1), fifo_queue(counter, s_counter, 1)
        return {"web": (web, a.latency), "counter": (counter, b.latency)}
    times = np.concatenate([web, counter])
    order = np.argsort(times)
    latency = np.empty(len(times))
    latency[order] = fifo_queue(times[order], np.concatenate([s_web, s_counter])[order], workers).latency
    return {"web": (web, latency[:len(web)]), "counter": (counter, latency[len(web):])}


# ------------------------------------------------------------------ temporal coupling
def hold_duration(minutes, rng, n=50_000, abandon=0.3, mean_pay=4.0, cv=0.8):
    """Effect of the length of a seat hold.

    Returns the share of paying customers whose hold ends before their payment, and the mean number of
    minutes during which an abandoned basket blocks a seat, per seat sold in time.
    """
    pays = rng.uniform(size=n) > abandon
    time_to_pay = lognormal_times(mean_pay, cv, n, rng)
    late = pays & (time_to_pay > minutes)
    sold = pays & ~late
    return late.sum() / pays.sum(), (~pays).sum() * minutes / max(sold.sum(), 1)


# ------------------------------------------------------------------ static coupling
#: After an accepted purchase: "place order" conducts everything...
CONDUCTOR = [("place_order", x) for x in ("hold_seats", "take_payment", "issue_tickets", "notify", "settle_venues")]
#: ... or each component knows only what follows its own work.
LEAST_KNOWLEDGE = [("place_order", "hold_seats"), ("place_order", "take_payment"), ("place_order", "issue_tickets"),
                   ("take_payment", "settle_venues"), ("issue_tickets", "notify")]


def impact_matrix(graph):
    """Boolean matrix: a change in column ``j`` may reach line ``i`` (directly or through others)."""
    nodes = list(graph)
    return np.array([[i == j or nx.has_path(graph, i, j) for j in nodes] for i in nodes])


def draw_graph(ax, graph, pos, colors=None, sizes=None, label=None, edge_color=None, fontsize=8.5, width=1.2,
               curve=0.0, label_dy=0.0):
    """Node-link drawing in the charter colours. ``label``: function giving the text of a node."""
    nodes = list(graph)
    sizes = sizes if sizes is not None else [900] * len(nodes)
    arrows = dict(arrowstyle="-|>", arrowsize=12) if graph.is_directed() else {}
    if graph.is_directed():
        arrows["connectionstyle"] = f"arc3,rad={curve}"
    nx.draw_networkx_edges(graph, pos, ax=ax, edge_color=edge_color or NEUTRAL[400], width=width, node_size=sizes,
                           **arrows)
    nx.draw_networkx_nodes(graph, pos, ax=ax, node_color=colors or PRIMARY[200], edgecolors=BG, node_size=sizes,
                           linewidths=1.5)
    for n in nodes:
        x, y = pos[n]
        ax.text(x, y + label_dy, label(n) if label else n, ha="center", va="center", fontsize=fontsize, color=INK2,
                fontweight="bold")
    ax.margins(0.16)
    ax.axis("off")


# ------------------------------------------------------------------ change history (exercise)
def commit_history(rng, n=400):
    """Synthetic commits: each one is the set of components it touches.

    Most commits touch one component, some also touch a component that depends on it. One hidden rule is
    planted: a change of the hold duration is made in "hold seats" *and* "take payment", which share no call.
    """
    depends = {"place_order": ["hold_seats", "price_order", "take_payment"], "issue_tickets": ["notify"],
               "settle_venues": ["take_payment"]}
    commits = []
    for _ in range(n):
        first = COMPONENTS[rng.integers(len(COMPONENTS))]
        touched = {first}
        if first in depends and rng.uniform() < 0.3:
            touched.add(depends[first][rng.integers(len(depends[first]))])
        if first == "hold_seats" and rng.uniform() < 0.5:
            touched.add("take_payment")
        commits.append(touched)
    static = {frozenset((a, b)) for a, targets in depends.items() for b in targets}
    return commits, static


def change_coupling(commits):
    """For each pair: commits touching both, divided by commits touching the less changed of the two."""
    single, pairs = {}, {}
    for touched in commits:
        for c in touched:
            single[c] = single.get(c, 0) + 1
        for pair in combinations(sorted(touched), 2):
            pairs[frozenset(pair)] = pairs.get(frozenset(pair), 0) + 1
    return {p: k / min(single[c] for c in p) for p, k in pairs.items()}


# ------------------------------------------------------------------ larger figures
def bars_of_stories(ax, allocation, prefix, color_of):
    """Horizontal bars: number of stories per component, longest at the top."""
    items = sorted(allocation.items(), key=lambda kv: len(kv[1]))
    colors = [color_of(actors_served(v)) for _, v in items]
    bars = ax.barh([t(prefix + k) for k, _ in items], [len(v) for _, v in items], color=colors, height=0.7)
    for b, (_, v) in zip(bars, items):
        ax.text(b.get_width() + 0.15, b.get_y() + b.get_height() / 2, str(len(v)), va="center", fontsize=9, color=INK2)
    ax.set_xlim(0, 11.5)
    ax.grid(axis="y", visible=False)
    return bars
