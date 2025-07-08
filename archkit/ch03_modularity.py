"""Chapter 3: cohesion, coupling, main sequence and connascence, computed by hand on real source code."""

import ast
from itertools import combinations

import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

from . import metrics
from .ch03_sources import (AFTER, BOX_OFFICE, BOX_OFFICE_AFTER, CHANGES, CLASSES, CYCLE, CYCLE_BROKEN, SOURCES,
                           STATUS_AFTER, STATUS_BEFORE)
from .diagrams import Diagram
from .i18n import fmt, t
from .plotting import (BG, BLUE, COLORS, GREEN, INK, INK2, NEUTRAL, PLUM, PRIMARY, RED, SECONDARY, title)

# ------------------------------------------------------------------ granularity
#: Small responsibilities of Backbeat, grouped by business module.
TASKS = {
    "catalogue": ["search", "event_page", "calendar"],
    "seating": ["seat_map", "hold_seat", "release_seat"],
    "orders": ["basket", "total", "discount", "confirm"],
    "payments": ["charge", "refund"],
    "tickets": ["barcode", "pdf", "send_email"],
    "settlement": ["fees", "transfer", "statement"],
}
#: Calls between them during one purchase and its aftermath: (caller, callee, number of calls).
TASK_CALLS = [
    ("search", "calendar", 4), ("search", "event_page", 3), ("event_page", "calendar", 2),
    ("event_page", "seat_map", 1), ("seat_map", "hold_seat", 3),
    ("hold_seat", "release_seat", 2), ("seat_map", "release_seat", 1),
    ("basket", "total", 4), ("total", "discount", 3), ("basket", "confirm", 2), ("confirm", "total", 2),
    ("basket", "hold_seat", 1), ("confirm", "charge", 1), ("charge", "refund", 1), ("confirm", "barcode", 1),
    ("barcode", "pdf", 3), ("pdf", "send_email", 2), ("barcode", "send_email", 1), ("transfer", "fees", 3),
    ("transfer", "statement", 2), ("fees", "statement", 2), ("fees", "charge", 1), ("discount", "event_page", 1),
]


def task_graph():
    """Undirected graph of the responsibilities, weighted by the number of calls."""
    g = nx.Graph()
    g.add_nodes_from(task for tasks in TASKS.values() for task in tasks)
    g.add_weighted_edges_from(TASK_CALLS)
    return g


def cut(graph, pieces):
    """Best split found (greedy modularity) into ``pieces`` modules, as a list of sets."""
    return [set(c) for c in nx.community.greedy_modularity_communities(graph, weight="weight", cutoff=pieces,
                                                                       best_n=pieces)]


def crossing_share(graph, parts):
    """Share of the calls that go from one module to another."""
    home = {node: i for i, part in enumerate(parts) for node in part}
    total = graph.size(weight="weight")
    return sum(w for a, b, w in graph.edges(data="weight") if home[a] != home[b]) / total


def reading_share(parts):
    """Share of the code to read for a change: mean relative size of the module that holds a task."""
    n = sum(map(len, parts))
    return sum(len(p) ** 2 for p in parts) / n**2


def cuts_figure(pieces=(1, 5, 18)):
    """The same responsibilities cut into few or many modules; crossing calls in red."""
    g = task_graph()
    pos = nx.kamada_kawai_layout(g, weight=None)
    fig, axes = plt.subplots(1, len(pieces), figsize=(13, 5.6))
    for ax, k in zip(axes, pieces):
        parts = cut(g, k)
        home = {node: i for i, part in enumerate(parts) for node in part}
        for a, b, w in g.edges(data="weight"):
            cross = home[a] != home[b]
            ax.plot(*zip(pos[a], pos[b]), color=RED if cross else NEUTRAL[400], lw=0.8 + 0.8 * w, zorder=1,
                    alpha=0.85 if cross else 0.6)
        for i, part in enumerate(parts):
            xy = np.array([pos[n] for n in part])
            color = COLORS[i] if k <= len(COLORS) else NEUTRAL[500]
            ax.scatter(xy[:, 0], xy[:, 1], s=170, color=color, zorder=3)
        for node, (x, y) in pos.items():
            ax.text(x, y - 0.105, t(f"c3_task_{node}"), ha="center", va="center", fontsize=8.5, color=INK2, zorder=4,
                    bbox=dict(fc=BG, ec="none", pad=0.3, alpha=0.8))
        ax.margins(0.12)
        ax.axis("off")
        title(ax, t("c3_cut_title", k=k) if k > 1 else t("c3_cut_one"),
              t("c3_cut_sub", cross=fmt(crossing_share(g, parts), 0, pct=True),
                read=fmt(reading_share(parts), 0, pct=True)))
    fig.tight_layout()
    plt.show()


# ------------------------------------------------------------------ cohesion
COHESION = ("functional", "sequential", "communicational", "procedural", "temporal", "logical", "coincidental")


def cohesion_ladder():
    """The seven levels of cohesion, from best to worst, with a Backbeat example for each."""
    d = Diagram(13, 6.7, title=t("c3_coh_title"), subtitle=t("c3_coh_sub"))
    kinds = ("dark", "primary", "primary", "accent", "accent", "danger", "danger")
    d.arrow((0.35, 6.3), (0.35, 0.4), color=NEUTRAL[500], lw=2)
    d.text(0.6, 6.55, t("c3_coh_best"), ha="left", fontweight="bold")
    d.text(0.6, 0.12, t("c3_coh_worst"), ha="left", fontweight="bold")
    for i, (level, kind) in enumerate(zip(COHESION, kinds)):
        y = 5.9 - 0.88 * i
        d.box(2.2, y, t(f"c3_coh_{level}"), w=3.0, h=0.68, kind=kind, bold=True)
        d.text(3.95, y + 0.16, t(f"c3_why_{level}"), ha="left", fontsize=9.5, color=INK)
        d.text(3.95, y - 0.17, t(f"c3_ex_{level}"), ha="left", fontsize=9, fontstyle="italic")
    d.show()


#: Calls between the six functions of a "customers" module.
CUSTOMER_CALLS = [("update", "find"), ("add", "notify"), ("update", "notify"), ("list_tickets", "find"),
                  ("cancel_tickets", "list_tickets"), ("cancel_tickets", "find"), ("cancel_tickets", "notify")]
CUSTOMER_SPLIT = {"list_tickets", "cancel_tickets"}


def customer_figure():
    """One module or two? The calls that would cross the new boundary are drawn in red."""
    spots = {"add": (1.35, 3.5), "update": (1.35, 1.0), "notify": (3.75, 3.5), "find": (3.75, 1.0),
             "cancel_tickets": (6.4, 3.5), "list_tickets": (6.4, 1.0)}
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.6))
    for ax, split in zip(axes, (False, True)):
        d = Diagram(8, 5, title=t("c3_cust_two" if split else "c3_cust_one"), ax=ax)
        if split:
            d.zone(2.55, 2.35, 4.9, 4.4, t("c3_mod_customers"), kind="primary")
            d.zone(6.45, 2.35, 2.5, 4.4, t("c3_mod_tickets"), kind="blue")
        else:
            d.zone(4.0, 2.35, 7.8, 4.4, t("c3_mod_customers"), kind="primary")
        box = {n: d.box(x, y, t(f"c3_fn_{n}"), w=1.95, h=0.75, fontsize=9.5,
                        kind="blue" if split and n in CUSTOMER_SPLIT else "primary") for n, (x, y) in spots.items()}
        for a, b in CUSTOMER_CALLS:
            cross = split and (a in CUSTOMER_SPLIT) != (b in CUSTOMER_SPLIT)
            d.arrow(box[a], box[b], color=RED if cross else None, lw=2.2 if cross else 1.4)
        d.check()
    fig.tight_layout()
    plt.show()


def method_fields(source, class_name):
    """``{method: fields it uses}``; a call to another method of the class brings that method's fields."""
    cls = next(n for n in ast.walk(ast.parse(source)) if isinstance(n, ast.ClassDef) and n.name == class_name)
    methods = {f.name: f for f in cls.body if isinstance(f, ast.FunctionDef) and f.name != "__init__"}
    direct = {name: {n.attr for n in ast.walk(fn) if isinstance(n, ast.Attribute)
                     and isinstance(n.value, ast.Name) and n.value.id == "self"} for name, fn in methods.items()}
    out = {}
    for name, used in direct.items():
        seen, todo = set(), [name]
        while todo:
            m = todo.pop()
            if m not in seen:
                seen.add(m)
                todo += [x for x in direct[m] if x in methods]
        out[name] = {f for m in seen for f in direct[m] if f not in methods}
    return out


def lcom1(uses):
    """Chidamber and Kemerer: pairs of methods sharing no field, minus pairs sharing one, never below 0."""
    pairs = list(combinations(uses.values(), 2))
    disjoint = sum(not (a & b) for a, b in pairs)
    return max(0, disjoint - (len(pairs) - disjoint))


def lcom96b(uses):
    """Mean, over the fields, of the share of methods that do not use the field (0 = cohesive); None without field."""
    fields = set().union(*uses.values())
    if not fields:
        return None
    return float(np.mean([1 - sum(f in used for used in uses.values()) / len(uses) for f in fields]))


def groups(uses):
    """Independent groups of methods and fields: connected components of the usage graph."""
    g = nx.Graph()
    g.add_nodes_from(("m", m) for m in uses)
    g.add_edges_from((("m", m), ("f", f)) for m, used in uses.items() for f in used)
    return list(nx.connected_components(g))


def class_panel(ax, source, class_name):
    """Methods (squares, left) and fields (circles, right) of a class, one colour per independent group."""
    uses = method_fields(source, class_name)
    fields = sorted(set().union(*uses.values()), key=lambda f: [f in u for u in uses.values()], reverse=True)
    parts = sorted(groups(uses), key=len, reverse=True)
    colour = {node: COLORS[i % len(COLORS)] for i, part in enumerate(parts) for node in part}
    ym = {m: -i for i, m in enumerate(uses)}
    gap = (len(uses) - 1) / max(1, len(fields) - 1) if len(fields) > 1 else 0
    yf = {f: -i * gap if len(fields) > 1 else -(len(uses) - 1) / 2 for i, f in enumerate(fields)}
    for m, used in uses.items():
        for f in used:
            ax.plot([0, 1], [ym[m], yf[f]], color=colour["m", m], lw=2, alpha=0.6, zorder=1)
    for m, y in ym.items():
        ax.scatter(0, y, s=330, marker="s", color=colour["m", m], zorder=3)
        ax.text(-0.13, y, m, ha="right", va="center", fontsize=9, color=INK, family="monospace")
    for f, y in yf.items():
        ax.scatter(1, y, s=330, color=colour["f", f], zorder=3)
        ax.text(1.13, y, f, ha="left", va="center", fontsize=9, color=INK, family="monospace")
    ax.set_xlim(-1.05, 2.0)
    ax.set_ylim(-len(uses) + 0.4, 0.6)
    ax.axis("off")
    title(ax, class_name, t("c3_lcom_groups", n=len(parts)))


# ------------------------------------------------------------------ coupling
def module_table(sources):
    """``{module: dict(ca, ce, i, a, d)}`` for a code base given as ``{name: source}``."""
    g = metrics.imports_graph(sources)
    unstable = metrics.instability(g)
    out = {}
    for name, (ca, ce) in metrics.coupling(g).items():
        a = metrics.abstractness(sources[name])
        out[name] = dict(ca=ca, ce=ce, i=unstable[name], a=a, d=metrics.main_sequence_distance(a, unstable[name]))
    return out


LAYOUT = {"reporting": (1.5, 5.6), "loyalty": (9.0, 5.6), "settlement": (3.4, 4.4), "orders": (6.6, 4.4),
          "payments": (1.5, 2.6), "seating": (5.6, 2.6), "pricing": (7.6, 2.6), "tickets": (10.4, 2.6),
          "catalogue": (6.3, 1.0), "helpers": (2.4, 0.7), "notifications": (10.4, 1.0), "contracts": (3.4, 2.75)}
STABILITY = LinearSegmentedColormap.from_list("c3_stability", [PRIMARY[600], NEUTRAL[200], SECONDARY[500]])


def import_map(ax, sources, main, sub, layout=None, highlight=()):
    """Import graph: size = afferent coupling, colour = instability (green stable, amber unstable)."""
    layout = layout or LAYOUT
    g, table = metrics.imports_graph(sources), module_table(sources)
    size = {n: 500 + 420 * row["ca"] for n, row in table.items()}
    for a, b in g.edges:
        hot = (a, b) in highlight
        ax.annotate("", layout[b], layout[a], zorder=1,
                    arrowprops=dict(arrowstyle="-|>", color=RED if hot else NEUTRAL[400], lw=2.2 if hot else 1.2,
                                    shrinkA=np.sqrt(size[a]) / 2, shrinkB=np.sqrt(size[b]) / 2 + 1))
    for n, row in table.items():
        ax.scatter(*layout[n], s=size[n], color=STABILITY(row["i"]), ec=INK2, lw=0.8, zorder=3)
        ax.text(*layout[n], module_name(n), ha="center", va="center", fontsize=8.5, color=INK, zorder=4,
                bbox=dict(fc=BG, ec="none", pad=0.8, alpha=0.75))
    ax.set_xlim(0.3, 11.6)
    ax.set_ylim(-0.1, 6.3)
    ax.axis("off")
    title(ax, main, sub)


def module_name(name):
    """Displayed name of a module of the small code base."""
    return t(f"c3_mod_{name}") if name in ("helpers", "loyalty", "contracts") else t(f"bb_{name}")


#: Where to write the names next to a dot of the lecture: (I, A) -> (x, y, horizontal alignment).
SPOTS = {(0.0, 0.0): (-0.02, 0.10, "left"), (0.333, 0.0): (0.333, 0.10, "center"), (0.5, 0.0): (0.47, 0.25, "center"),
         (0.625, 0.0): (0.56, 0.31, "center"), (0.667, 0.0): (0.69, 0.10, "left"), (1.0, 0.0): (1.03, 0.25, "right"),
         (1.0, 1.0): (0.96, 0.92, "right"), (0.0, 1.0): (0.05, 1.0, "left")}


def main_sequence_points(ax, table, changes, only=None, color=INK2, spots_at=None):
    """Place modules on the chart. Those with the same position share one dot, sized by their changes."""
    spots_at = spots_at or SPOTS
    spots = {}
    for name, row in table.items():
        if only is None or name in only:
            spots.setdefault((round(row["i"], 3), row["a"]), []).append(name)
    for (x, y), names in spots.items():
        ax.scatter(x, y, s=50 + 14 * sum(changes[n] for n in names), color=color, alpha=0.85, zorder=4)
        text = "\n".join(f"{module_name(n)} ({changes[n]})" for n in names)
        tx, ty, ha = spots_at[x, y]
        if ty - y > 0.12:
            ax.plot([x, tx if ha == "center" else x], [y, ty - 0.03], color=NEUTRAL[400], lw=0.9, zorder=3)
        ax.text(tx, ty, text, ha=ha, va="center", fontsize=8.5, color=INK, zorder=5,
                bbox=dict(fc=BG, ec="none", alpha=0.7, pad=0.5))


def main_sequence_axes(ax, zones=True):
    """Empty main sequence chart: the ideal line and the two zones."""
    if zones:
        for (x, y), color, key in (((0, 0), RED, "pain"), ((1, 1), PLUM, "useless")):
            for r, alpha in ((0.55, 0.06), (0.40, 0.09), (0.25, 0.12)):
                ax.add_patch(plt.Circle((x, y), r, color=color, alpha=alpha, lw=0, zorder=0))
            ax.text(abs(x - 0.03), 0.33 if y == 0 else 0.70, t(f"c3_zone_{key}"), color=color, fontsize=9.5,
                    ha="left" if x == 0 else "right", va="center", fontweight="bold")
    ax.plot([0, 1], [1, 0], color=GREEN, lw=2, zorder=1)
    ax.text(0.53, 0.52, t("c3_seq_line"), color=GREEN, rotation=-45, ha="center", va="center", fontsize=9,
            rotation_mode="anchor", transform_rotates_text=True)
    ax.set_xlim(-0.06, 1.06)
    ax.set_ylim(-0.08, 1.08)
    ax.set_aspect("equal")
    ax.set_xlabel(t("c3_axis_i"))
    ax.set_ylabel(t("c3_axis_a"))


# ------------------------------------------------------------------ connascence
STATIC = ("name", "type", "meaning", "position", "algorithm")
DYNAMIC = ("execution", "timing", "values", "identity")


def connascence_ladder():
    """The nine forms, weakest at the bottom left, strongest at the top right."""
    d = Diagram(13.4, 7.2, title=t("c3_con_title"), subtitle=t("c3_con_sub"))
    for i, form in enumerate(STATIC + DYNAMIC):
        x, y = 1.75 + 0.62 * i, 0.55 + 0.76 * i
        kind = "primary" if form in STATIC else "accent"
        d.box(x, y, t(f"c3_con_{form}"), w=2.3, h=0.62, kind=kind, bold=True)
        d.text(x + 1.35, y, t(f"c3_cex_{form}"), ha="left", fontsize=9.5)
    d.arrow((0.3, 1.2), (4.85, 6.85), color=NEUTRAL[400], lw=2)
    d.text(1.2, 4.6, t("c3_con_arrow"), ha="center", fontstyle="italic")
    d.legend([("primary", t("c3_con_static")), ("accent", t("c3_con_dynamic"))], x=7.4, y=0.55, dx=2.9)
    d.show()


def shared_literals(sources, minimum=2):
    """Connascence of meaning: literals that several modules compare with, ``{value: [modules]}``."""
    found = {}
    for name, src in sources.items():
        for node in ast.walk(ast.parse(src)):
            if isinstance(node, ast.Compare):
                for side in [node.left, *node.comparators]:
                    if isinstance(side, ast.Constant) and side.value not in (None, True, False):
                        found.setdefault(side.value, set()).add(name)
    return {v: sorted(m) for v, m in found.items() if len(m) >= minimum}


def double_sales(gap, buyers_per_s, rng, atomic=False, seats=300, duration=120.0):
    """Seats sold twice when the check ("is it free?") and the booking are ``gap`` seconds apart.

    Each buyer aims at a random seat, front rows more often. ``atomic=True``: check and booking are one step.
    """
    n = rng.poisson(buyers_per_s * duration)
    times = np.sort(rng.uniform(0, duration, n))
    weights = 1 / np.arange(5, seats + 5)
    wanted = rng.choice(seats, n, p=weights / weights.sum())
    booked_at, sold = {}, np.zeros(seats, int)
    for now, seat in zip(times, wanted):
        if now >= booked_at.get(seat, np.inf):
            continue                                  # seen as taken
        booked_at.setdefault(seat, now if atomic else now + gap)
        sold[seat] += 1
    return int((sold > 1).sum())


DISTANCES = ("function", "class", "module", "modules", "services")
#: Backbeat examples: (form, distance) before and after refactoring.
MOVES = {
    "status": (("meaning", "modules"), ("name", "modules")),
    "check_digit": (("algorithm", "services"), ("name", "services")),
    "hold_args": (("position", "modules"), ("name", "modules")),
    "seat_race": (("timing", "services"), ("execution", "function")),
    "local_code": (("meaning", "function"), None),
    "total": (("values", "class"), None),
}


def distance_map():
    """Strength against distance: the same form is harmless nearby and dangerous far away."""
    forms = STATIC + DYNAMIC
    risk = np.array([[(i + 1) * (j + 1) for j in range(5)] for i in range(9)])
    warm = LinearSegmentedColormap.from_list("c3_risk", [PRIMARY[100], NEUTRAL[50], SECONDARY[200], "#E3A39F"])
    fig, ax = plt.subplots(figsize=(11, 6))
    ax.imshow(risk, cmap=warm, origin="lower", aspect="auto", vmin=0, vmax=45)
    shift = {"status": -0.22, "hold_args": 0.05, "check_digit": -0.1, "seat_race": -0.1}
    left = ("status",)
    for name, (before, after) in MOVES.items():
        dx = shift.get(name, 0)
        x, y = DISTANCES.index(before[1]) + dx, forms.index(before[0])
        ax.scatter(x, y, s=130, color=RED if after else BLUE, zorder=4)
        ax.text(x + (-0.1 if name in left else 0.1), y, t(f"c3_mv_{name}"), fontsize=9, color=INK, va="center",
                ha="right" if name in left else "left", zorder=5)
        if after:
            x2, y2 = DISTANCES.index(after[1]) + (dx if name != "seat_race" else 0), forms.index(after[0])
            ax.annotate("", (x2, y2), (x, y), arrowprops=dict(arrowstyle="-|>", color=GREEN, lw=1.8, shrinkA=7,
                                                               shrinkB=6), zorder=3)
            ax.scatter(x2, y2, s=110, color=GREEN, zorder=4)
    ax.axhline(4.5, color=INK2, lw=1, ls="--")
    ax.set_xlim(-0.5, 4.5)
    ax.set_xticks(range(5), [t(f"c3_dist_{x}") for x in DISTANCES])
    ax.set_yticks(range(9), [t(f"c3_con_{f}") for f in forms])
    ax.tick_params(length=0)
    ax.grid(False)
    title(ax, t("c3_map_title"), t("c3_map_sub"))
    fig.tight_layout()
    plt.show()


def agreement_figure():
    """A value that everyone must know, against a name defined once: what a change of code touches."""
    names = list(STATUS_BEFORE)
    angle = np.pi / 2 + 2 * np.pi * np.arange(len(names)) / len(names)
    spots = {n: (3.3 + 2.4 * np.cos(a), 2.6 + 1.95 * np.sin(a)) for n, a in zip(names, angle)}
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.0))
    for ax, after in zip(axes, (False, True)):
        d = Diagram(6.6, 5.1, title=t("c3_agree_after" if after else "c3_agree_before"), ax=ax)
        if after:
            hub = d.box(3.3, 2.6, "Status", w=1.5, h=0.8, kind="dark", mono=True)
        for a, b in combinations(names, 2):
            if not after:
                ax.plot(*zip(spots[a], spots[b]), color=RED, lw=1.8, alpha=0.6, zorder=1)
        for n in names:
            box = d.box(*spots[n], t(f"bb_{n}"), w=1.6, h=0.62, kind="neutral")
            if after:
                d.arrow(box, hub, color=GREEN)
        d.check()
    fig.tight_layout()
    plt.show()


def small_map(ax, sources, spots, main, sub, sides=None):
    """Import graph of a very small code base; the links that belong to a cycle are red.

    ``sides``: ``{(importer, imported): (start side, end side)}`` to route an arrow around a box.
    """
    g = metrics.imports_graph(sources)
    loops = metrics.cycles(g)
    d = Diagram(7, 4.6, title=main, subtitle=sub, ax=ax)
    label = {"events": t("c3_mod_events"), "loyalty": t("c3_mod_points")}
    kind = {n: "danger" if any(n in c for c in loops) else "primary" for n in g} | {"events": "dark"}
    box = {n: d.box(*spots[n], label.get(n) or t(f"bb_{n}"), w=1.9, h=0.7, kind=kind[n]) for n in g}
    for a, b in g.edges:
        bad = any(a in c and b in c for c in loops)
        both = g.has_edge(b, a)
        src, dst = (sides or {}).get((a, b), (None, None))
        d.arrow(box[a], box[b], color=RED if bad else None, lw=2 if bad else 1.4, curve=0.22 if both else 0,
                src=src, dst=dst)
    d.check()


__all__ = ["AFTER", "BOX_OFFICE", "BOX_OFFICE_AFTER", "CHANGES", "CLASSES", "CYCLE", "CYCLE_BROKEN", "SOURCES",
           "STATUS_AFTER", "STATUS_BEFORE"]
