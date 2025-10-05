"""Chapter 11: Backbeat's "network" stage as a modular monolith.

The code base is generated as real Python sources ``{"orders.rules": "from seating.api import ..."}``; the
boundaries, the test selection and the extraction cost are computed from its imports. Rates (how often a
developer takes a shortcut, how good a review is) are invented for teaching.
"""

import re
import subprocess
import sys
import tempfile
from pathlib import Path

import matplotlib.pyplot as plt
import networkx as nx
import numpy as np

from . import backbeat
from .diagrams import Diagram
from .i18n import t
from .metrics import imports_graph
from .plotting import AMBER, BG, GREEN, INK, NEUTRAL, PRIMARY, RED, SECONDARY, title

FILES = ("pages", "rules", "store", "api")
#: Technical nature of each file, with the box style used for it in every figure.
KIND = {"pages": "blue", "rules": "primary", "store": "accent", "api": "dark"}
#: Allowed dependencies: ``{module: modules it may call}``.
DECLARED = {m: [b for a, b in backbeat.DEPENDENCIES if a == m] for m in backbeat.MODULES}


# ------------------------------------------------------------------ the code base
def clean_code(declared=None):
    """Source files of the modular monolith: a module only calls the ``api`` file of the others."""
    declared = declared or DECLARED
    out = {}
    for m, targets in declared.items():
        out[f"{m}.pages"] = f"from {m}.rules import RULES\n"
        out[f"{m}.store"] = "STORE = True\n"
        out[f"{m}.rules"] = (f"from {m}.store import STORE\n" + "".join(f"from {x}.api import API as {x}\n"
                                                                       for x in targets) + "RULES = True\n")
        out[f"{m}.api"] = f"from {m}.rules import RULES\nAPI = RULES\n"
    return out


def with_import(sources, src, dst):
    """Copy of the code base where file ``src`` also imports file ``dst``."""
    name = {"store": "STORE", "rules": "RULES", "api": "API", "pages": "RULES"}[dst.split(".")[1]]
    return {**sources, src: f"from {dst} import {name} as extra_{dst.replace('.', '_')}\n" + sources[src]}


def module_of(name):
    return name.split(".")[0]


def module_graph(sources):
    """Dependencies between modules; the ``weight`` of a link is its number of file imports."""
    g = nx.DiGraph()
    g.add_nodes_from(dict.fromkeys(module_of(f) for f in sources))
    for a, b in imports_graph(sources).edges:
        a, b = module_of(a), module_of(b)
        if a != b:
            g.add_edge(a, b, weight=g.get_edge_data(a, b, {"weight": 0})["weight"] + 1)
    return g


# ------------------------------------------------------------------ fitness functions
def unknown_modules(sources, modules):
    """Files that do not belong to a planned module."""
    return sorted(f for f in sources if module_of(f) not in modules)


def private_access(sources):
    """Imports that enter another module through anything but its ``api`` file."""
    return sorted((a, b) for a, b in imports_graph(sources).edges
                  if module_of(a) != module_of(b) and not b.endswith(".api"))


def undeclared(sources, declared=None):
    """Links between modules that nobody has agreed on."""
    declared = declared or DECLARED
    return sorted((a, b) for a, b in module_graph(sources).edges if b not in declared.get(a, []))


def knot(graph):
    """Largest group of modules that depend on one another in circles (empty when there is none)."""
    group = max(nx.strongly_connected_components(graph), key=len)
    return sorted(group) if len(group) > 1 else []


def coupling_points(graph):
    """``{module: (incoming, outgoing)}`` numbers of linked modules."""
    return {m: (graph.in_degree(m), graph.out_degree(m)) for m in graph}


def tests_to_rerun(graph):
    """``{module: share of the modules to test again when it changes}``: itself and all those that rely on it."""
    return {m: (1 + len(nx.ancestors(graph, m))) / len(graph) for m in graph}


# ------------------------------------------------------------------ monolithic or modular structure
def build(module, sources, structure, declared=None):
    """Really import every file of ``module`` in a fresh interpreter; returns ``"ok"`` or the missing module.

    ``"monolithic"``: every module is on the path. ``"modular"``: each module is a separate package, and only
    the declared dependencies (with their own dependencies) are installed.
    """
    declared = declared or DECLARED
    graph = nx.DiGraph([(a, b) for a, bs in declared.items() for b in bs])
    visible = set(declared) if structure == "monolithic" else (
        {module} | (nx.descendants(graph, module) if module in graph else set()))
    with tempfile.TemporaryDirectory() as root:
        for name, src in sources.items():
            m, f = name.split(".")
            if m in visible:
                folder = Path(root) / m
                folder.mkdir(exist_ok=True)
                (folder / "__init__.py").touch()
                (folder / f"{f}.py").write_text(src, encoding="utf-8")
        code = f"import sys; sys.path.insert(0, {root!r})\n" + "".join(
            f"import {n}\n" for n in sources if module_of(n) == module)
        run = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, timeout=60)
    if run.returncode == 0:
        return "ok"
    return re.search(r"No module named '([\w.]+)'", run.stderr).group(1)


# ------------------------------------------------------------------ where changes land
def folders_touched(domain_share, layers=4, modules=9, two_modules=0.2):
    """Mean number of top-level folders touched by a change: ``(layered, modular)``.

    A domain change crosses every layer but stays in one module (two with probability ``two_modules``); a
    technical change stays in one layer but crosses every module.
    """
    w = np.asarray(domain_share, float)
    return w * layers + (1 - w), w * (1 + two_modules) + (1 - w) * modules


# ------------------------------------------------------------------ erosion
#: Share of the shortcuts that each kind of control removes: at once, and at each quarterly review.
CONTROL = {"none": (0.0, 0.0), "review": (0.0, 0.5), "ci": (0.95, 0.0)}


def erosion(control, rng, months=36, needs=4.0, shortcut=0.3):
    """Evolution of the module graph. Returns ``(violations, knot size)`` month by month, and the final graph.

    Each month, about ``needs`` new uses of another module appear, between modules drawn at random. With
    probability ``shortcut`` the developer imports what they need directly, whatever the plan says.
    """
    at_once, at_review = CONTROL[control]
    base = backbeat.graph()
    extra, bad, size = [], [], []
    for month in range(months + 1):
        if month:
            for _ in range(rng.poisson(needs)):
                a, b = rng.choice(backbeat.MODULES, 2, replace=False)
                if rng.random() < shortcut and rng.random() >= at_once:
                    extra.append((str(a), str(b)))
            if month % 3 == 0:
                extra = [e for e in extra if rng.random() >= at_review]
        g = base.copy()
        g.add_edges_from(extra)
        bad.append(len(extra))
        size.append(len(knot(g)))
    return np.array(bad), np.array(size), g, extra


def extraction_cost(graph, extra=()):
    """``{module: (calls to turn into network calls, shortcuts to rewrite first)}`` to extract each module."""
    return {m: (sum(m in e for e in graph.edges), sum(m in e for e in extra)) for m in graph}


# ------------------------------------------------------------------ data ownership
OWNER = {"concerts": "catalogue", "seats": "seating", "prices": "pricing", "orders": "orders",
         "receipts": "payments", "tickets": "tickets"}
#: Queries found in the code of each module (exercise).
QUERIES = {
    "catalogue": ["SELECT * FROM concerts WHERE city = ?"],
    "seating": ["SELECT * FROM seats WHERE concert_id = ?", "UPDATE seats SET held_until = ? WHERE id = ?"],
    "pricing": ["SELECT amount FROM prices WHERE concert_id = ?"],
    "orders": ["INSERT INTO orders VALUES (?, ?)", "SELECT o.id, s.row FROM orders o JOIN seats s ON s.id = o.seat_id",
               "UPDATE seats SET sold = 1 WHERE id = ?"],
    "payments": ["INSERT INTO receipts VALUES (?, ?)"],
    "tickets": ["INSERT INTO tickets VALUES (?, ?)", "SELECT title FROM concerts WHERE id = ?"],
    "reporting": ["SELECT SUM(r.amount) FROM receipts r JOIN orders o ON o.id = r.order_id"
                  " JOIN concerts c ON c.id = o.concert_id"],
}


def table_access(queries):
    """``{(module, table): "r" or "w"}`` read from the SQL text; a write wins over a read."""
    out = {}
    for module, texts in queries.items():
        for sql in texts:
            for word, table in re.findall(r"\b(FROM|JOIN|INTO|UPDATE)\s+(\w+)", sql):
                write = word in ("INTO", "UPDATE")
                if write or (module, table) not in out:
                    out[module, table] = "w" if write else "r"
    return out


#: Calls between modules on an ordinary day, in thousands (exercise, invented).
CALLS = {("orders", "catalogue"): 40, ("orders", "seating"): 310, ("orders", "pricing"): 60,
         ("orders", "payments"): 30, ("orders", "tickets"): 25, ("tickets", "notifications"): 25,
         ("pricing", "catalogue"): 35, ("seating", "catalogue"): 20, ("settlement", "orders"): 5,
         ("settlement", "payments"): 5, ("reporting", "orders"): 3, ("reporting", "settlement"): 2}


def crossing_after_merge(calls, pair):
    """Share of the calls that still cross a boundary once the two modules of ``pair`` are merged."""
    total = sum(calls.values())
    return sum(n for (a, b), n in calls.items() if {a, b} != set(pair)) / total


# ------------------------------------------------------------------ figures
#: Positions of the modules, chosen so that calls go down.
POS = {"reporting": (4.0, 5.2), "settlement": (1.4, 4.0), "orders": (6.4, 4.0), "tickets": (9.9, 3.2),
       "payments": (2.0, 1.6), "seating": (4.9, 2.2), "pricing": (7.4, 2.4), "catalogue": (6.1, 0.55),
       "notifications": (9.9, 0.55)}
#: Curvature of an unplanned link, when the default one would cross a box.
BEND = {("payments", "pricing"): 0.36}


def draw_two_foldings():
    """The same nine files, sorted by layer then by module."""
    fig, axes = plt.subplots(1, 2, figsize=(12.6, 4.9))
    domains, kinds = ("orders", "seating", "pricing"), ("pages", "rules", "store")
    d = Diagram(7.2, 5.4, title=t("c11_by_layer"), subtitle=t("c11_by_layer_sub"), ax=axes[0])
    for i, k in enumerate(kinds):
        y = 4.35 - 1.65 * i
        d.zone(3.6, y + 0.12, 7.0, 1.45, t(f"c11_k_{k}"), kind=KIND[k], ls="-")
        for j, m in enumerate(domains):
            d.box(1.35 + 2.25 * j, y - 0.12, t("bb_" + m), w=2.0, h=0.68, kind=KIND[k], bold=m == "orders")
    d.check()
    d = Diagram(7.2, 5.4, title=t("c11_by_module"), subtitle=t("c11_by_module_sub"), ax=axes[1])
    for j, m in enumerate(domains):
        x = 1.2 + 2.4 * j
        d.zone(x, 2.7, 2.2, 4.75, t("bb_" + m), kind="neutral", ls="-", fill=0.8)
        for i, k in enumerate(kinds):
            d.box(x, 3.85 - 1.3 * i, t(f"c11_k_{k}"), w=1.9, h=0.75, kind=KIND[k], bold=m == "orders")
    d.check()
    fig.tight_layout()
    plt.show()


def draw_structures():
    """One folder tree, or packages assembled at delivery: the delivered unit is the same."""
    fig, axes = plt.subplots(1, 2, figsize=(12.6, 4.6))
    names = ("orders", "seating", "payments")
    d = Diagram(7.2, 5.0, title=t("c11_mono"), subtitle=t("c11_mono_sub"), ax=axes[0])
    d.zone(1.9, 2.75, 3.4, 4.1, t("c11_one_repo"), kind="neutral", ls="-", fill=0.8)
    for i, m in enumerate(names):
        d.box(1.9, 3.75 - 1.1 * i, t("bb_" + m), w=2.6, h=0.75, kind="primary")
    unit = d.box(6.0, 2.75, t("c11_unit"), w=2.0, h=1.5, kind="dark", bold=True)
    d.arrow((3.6, 2.75), unit, t("c11_build"), lw=2)
    d.check()
    d = Diagram(7.2, 5.0, title=t("c11_modu"), subtitle=t("c11_modu_sub"), ax=axes[1])
    unit = d.box(6.1, 2.75, t("c11_unit"), w=1.9, h=1.5, kind="dark", bold=True)
    for i, m in enumerate(names):
        y = 4.15 - 1.4 * i
        d.zone(1.15, y, 2.2, 1.1, kind="neutral", ls="-", fill=0.8)
        src = d.box(1.15, y, t("bb_" + m), w=1.8, h=0.7, kind="primary")
        pack = d.box(3.75, y, t("c11_package"), w=1.3, h=0.7, kind="accent")
        d.arrow(src, pack)
        d.arrow(pack, unit, src="right", dst="left")
    d.check()
    fig.tight_layout()
    plt.show()


def draw_communication():
    """The same purchase: modules calling one another, or a mediator calling each of them."""
    fig, axes = plt.subplots(1, 2, figsize=(12.6, 4.9))
    steps = ("seating", "pricing", "payments", "tickets")
    d = Diagram(7.2, 5.4, title=t("c11_peer"), subtitle=t("c11_peer_sub"), ax=axes[0])
    orders = d.box(1.3, 2.7, t("bb_orders"), w=1.9, kind="primary", bold=True)
    for i, m in enumerate(steps):
        b = d.box(4.0, 4.7 - 1.33 * i, t("bb_" + m), w=1.8, kind="primary")
        d.arrow(orders, b, src="right", dst="left")
    mail = d.box(6.3, 0.71, t("bb_notifications"), w=1.7, kind="primary")
    d.arrow(b, mail)
    d.check()
    d = Diagram(7.2, 5.4, title=t("c11_mediator"), subtitle=t("c11_mediator_sub"), ax=axes[1])
    hub = d.box(3.6, 2.7, t("c11_hub"), w=2.0, h=1.0, kind="accent", bold=True)
    for (x, y), m in zip(((1.2, 4.7), (6.0, 4.7), (1.0, 2.7), (6.2, 2.7), (1.2, 0.7), (6.0, 0.7)),
                         ("orders", "seating", "pricing", "payments", "tickets", "notifications")):
        d.arrow(hub, d.box(x, y, t("bb_" + m), w=1.75, kind="primary"))
    d.check()
    fig.tight_layout()
    plt.show()


def draw_data():
    """Three ways to share the data of a modular monolith."""
    fig, axes = plt.subplots(1, 3, figsize=(12.8, 4.7))
    names = ("orders", "seating", "payments")
    for ax, mode in zip(axes, ("shared", "schemas", "split")):
        d = Diagram(5.2, 5.2, title=t(f"c11_d_{mode}"), subtitle=t(f"c11_d_{mode}_sub"), ax=ax)
        d.zone(2.6, 4.1, 5.0, 1.6, t("c11_unit_line"), kind="neutral", ls="-", fill=0.8)
        boxes = [d.box(0.95 + 1.65 * i, 3.85, t("bb_" + m), w=1.5, h=0.7, kind="primary", fontsize=9)
                 for i, m in enumerate(names)]
        if mode == "shared":
            base = d.db(2.6, 1.1, t("c11_one_schema"), w=3.6, h=1.4)
            for b in boxes:
                d.arrow(b, base, src="bottom", dst="top")
        else:
            if mode == "schemas":
                d.zone(2.6, 0.95, 5.0, 1.8, kind="blue", ls="-")
                d.text(2.6, 0.24, t("c11_one_server"), fontsize=9)
            for i, b in enumerate(boxes):
                y = 1.1 if mode == "schemas" else 1.2
                d.arrow(b, d.db(b.x, y, t("c11_schema" if mode == "schemas" else "c11_base"), w=1.4, h=1.1))
        d.check()
    fig.tight_layout()
    plt.show()


def draw_boundary():
    """Public door and private rooms of a module."""
    d = Diagram(12, 4.6, title=t("c11_door_title"), subtitle=t("c11_door_sub"))
    d.zone(8.0, 2.2, 7.4, 4.1, t("bb_seating"), kind="neutral", ls="-", fill=0.8, fontsize=11)
    api = d.box(5.7, 2.9, t("c11_k_api") + "\nhold(seat)\nfree_seats(concert)", w=2.5, h=1.5, kind="dark")
    rules = d.box(8.5, 2.9, t("c11_k_rules"), w=1.6, kind="primary")
    store = d.box(10.6, 2.9, t("c11_k_store"), w=1.6, kind="accent")
    orders = d.box(1.4, 2.9, t("bb_orders"), w=2.0, kind="primary", bold=True)
    report = d.box(1.4, 0.9, t("bb_reporting"), w=2.0, kind="primary", bold=True)
    d.arrow(orders, api, lw=2, color=GREEN)
    d.arrow(api, rules)
    d.arrow(rules, store)
    d.arrow(report, store, src="right", dst="bottom", curve=0.18, color=RED, ls=":", lw=2)
    d.cross(4.3, 0.64, size=0.17)
    d.text(8.6, 0.55, t("c11_private"), color=RED, fontsize=9.5)
    d.show()


def draw_graph(graph, extra, main, sub):
    """Module graph, with the unplanned links in red."""
    d = Diagram(11.2, 5.7, title=main, subtitle=sub)
    tangled = knot(graph)
    nodes = {m: d.box(x, y, t("bb_" + m), w=1.75, h=0.7, kind="danger" if m in tangled else "primary")
             for m, (x, y) in POS.items()}
    for a, b in graph.edges:
        bad = (a, b) in extra
        d.arrow(nodes[a], nodes[b], color=RED if bad else NEUTRAL[400], lw=1.5 if bad else 1.2,
                ls=":" if bad else "-", curve=BEND.get((a, b), -0.14) if bad else 0.0)
    d.show()


def draw_matrix(sources, declared=None):
    """Who calls whom: planned links, private accesses and unplanned links, read from the code."""
    declared = declared or DECLARED
    names = list(declared)
    g = module_graph(sources)
    private = {(module_of(a), module_of(b)) for a, b in private_access(sources)}
    fig, ax = plt.subplots(figsize=(8.8, 5.6))
    for i, a in enumerate(names):
        for j, b in enumerate(names):
            face, text, color = (NEUTRAL[300], "", INK) if i == j else (NEUTRAL[100], "", INK)
            if b in declared[a]:
                face, text, color = PRIMARY[200], "•", PRIMARY[900]
            if g.has_edge(a, b) and b not in declared[a]:
                face, text, color = RED, "!", BG
            elif (a, b) in private:
                face, text, color = SECONDARY[400], "?", INK
            ax.add_patch(plt.Rectangle((j - 0.47, i - 0.45), 0.94, 0.9, fc=face, ec="none"))
            ax.text(j, i, text, ha="center", va="center", fontsize=13, fontweight="bold", color=color)
    n = len(names)
    ax.set(xlim=(-0.55, n - 0.45), ylim=(n - 0.45, -0.55), xlabel=t("c11_called"), ylabel=t("c11_caller"))
    ax.set_xticks(range(n), [t("bb_" + m) for m in names], rotation=30, ha="right")
    ax.set_yticks(range(n), [t("bb_" + m) for m in names])
    ax.grid(False)
    ax.tick_params(length=0)
    ax.spines[:].set_visible(False)
    title(ax, t("c11_matrix_title"), t("c11_matrix_sub"))
    fig.tight_layout()
    plt.show()


def draw_path():
    """Four steps from a tangled monolith to a first extracted service."""
    d = Diagram(12.6, 3.5, title=t("c11_path_title"), subtitle=t("c11_path_sub"))
    prev = None
    for i, kind in enumerate(("danger", "primary", "primary", "accent")):
        x = 1.55 + 3.15 * i
        b = d.box(x, 2.6, t(f"c11_path_{i}"), w=2.55, h=1.3, kind=kind)
        d.text(x, 1.2, t(f"c11_path_why_{i}"), fontsize=9)
        if prev:
            d.arrow(prev, b, lw=2)
        prev = b
    d.show()


def draw_table_access(queries):
    """Tables read and written by each module; what belongs to someone else stands out."""
    access, mods, tables = table_access(queries), list(queries), list(OWNER)
    fig, ax = plt.subplots(figsize=(8.4, 4.6))
    for i, m in enumerate(mods):
        for j, tab in enumerate(tables):
            how = access.get((m, tab))
            mine = OWNER[tab] == m
            face = NEUTRAL[100] if not how else (PRIMARY[200] if mine else (RED if how == "w" else SECONDARY[400]))
            ax.add_patch(plt.Rectangle((j - 0.47, i - 0.45), 0.94, 0.9, fc=face, ec="none"))
            if how:
                ax.text(j, i, t(f"c11_{'write' if how == 'w' else 'read'}"), ha="center", va="center", fontsize=9.5,
                        color=BG if face == RED else INK)
    ax.set(xlim=(-0.55, len(tables) - 0.45), ylim=(len(mods) - 0.45, -0.55))
    ax.set_xticks(range(len(tables)), tables, fontfamily="monospace")
    ax.set_yticks(range(len(mods)), [t("bb_" + m) for m in mods])
    ax.set_xlabel(t("c11_table"))
    ax.grid(False)
    ax.tick_params(length=0)
    ax.spines[:].set_visible(False)
    title(ax, t("c11_x_tab_title"), t("c11_x_tab_sub"))
    fig.tight_layout()
    plt.show()


def bars(ax, values, color=GREEN, label=None, **kw):
    """Horizontal bars, one per module, first one at the top."""
    names = list(values)
    out = ax.barh(range(len(names)), list(values.values()), color=color, label=label, **kw)
    ax.set_yticks(range(len(names)), [t("bb_" + m) if m in backbeat.MODULES else t("c11_hub_line") for m in names])
    if not ax.yaxis_inverted():
        ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    return out


#: Colours of the three kinds of control, used in the erosion figure.
CONTROL_COLOR = {"none": RED, "review": AMBER, "ci": GREEN}
