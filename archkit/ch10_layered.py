"""Chapter 10: the layered style, on a small code base for Backbeat's "club" stage.

The code base is a dictionary ``{module: source}`` that is really parsed: isolation, sinkholes and layer
rules are measured on it, not asserted. Timings and rates of the small models are invented for teaching.
"""

import ast

import matplotlib.pyplot as plt
import numpy as np

from .diagrams import Diagram
from .i18n import t
from .metrics import imports_graph
from .plotting import AMBER, BG, BLUE, GREEN, INK, INK2, NEUTRAL, PLUM, PRIMARY, RED, TEAL, title

LAYERS = ("presentation", "business", "persistence", "database")
#: Diagram style of each layer, the same in every figure of the chapter.
KIND = {"presentation": "blue", "business": "primary", "services": "plum", "persistence": "accent",
        "database": "teal"}
LAYER_COLOR = {"presentation": BLUE, "business": GREEN, "services": PLUM, "persistence": AMBER, "database": TEAL}

# ------------------------------------------------------------------ the code base
#: Clean version: each file only imports the layer just below.
IMPORTS = {
    "presentation.home": ["business.catalogue"],
    "presentation.concert": ["business.catalogue", "business.pricing"],
    "presentation.seat_map": ["business.seating"],
    "presentation.checkout": ["business.orders", "business.pricing"],
    "presentation.my_tickets": ["business.tickets"],
    "presentation.box_office": ["business.seating", "business.orders"],
    "presentation.dashboard": ["business.reports"],
    "business.catalogue": ["persistence.concerts"],
    "business.pricing": ["persistence.concerts"],
    "business.seating": ["persistence.seats"],
    "business.orders": ["persistence.orders"],
    "business.tickets": ["persistence.tickets"],
    "business.reports": ["persistence.orders"],
    "persistence.concerts": ["database.connection"],
    "persistence.seats": ["database.connection"],
    "persistence.orders": ["database.connection"],
    "persistence.tickets": ["database.connection"],
    "database.connection": [],
}
#: Reads that skip the business layer "because it is faster".
SHORTCUTS = {
    "presentation.home": ["persistence.concerts"],
    "presentation.concert": ["persistence.seats"],
    "presentation.seat_map": ["persistence.seats"],
    "presentation.my_tickets": ["persistence.tickets"],
    "presentation.box_office": ["persistence.seats"],
    "presentation.dashboard": ["persistence.orders"],
}


def club_code(shortcuts=False):
    """Source of each file of the application, with or without the shortcuts."""
    out = {}
    for name, targets in IMPORTS.items():
        targets = targets + (SHORTCUTS.get(name, []) if shortcuts else [])
        out[name] = "\n".join(f"from {x} import api as {x.replace('.', '_')}" for x in targets) + "\n"
    return out


def layer_of(module):
    """Layer of a file: the first part of its name."""
    return module.split(".")[0]


def files_touched(sources, changed):
    """Files to edit when the contract of ``changed`` moves: the file and those that import it."""
    return {changed, *imports_graph(sources).predecessors(changed)}


def isolation_curve(shares, rng, pages=20, services=8, stores=6, reads=2, draws=200):
    """Mean number of files touched by two kinds of change, for several shares of direct reads.

    Each page reads ``reads`` pieces of data; each read goes straight to a store with probability ``share``.
    Returns ``(store_change, new_field)``: the contract of a store changes, or a page shows one more field
    (page, business unless skipped, store, database schema).
    """
    store_change, new_field = [], []
    for share in shares:
        a, b = [], []
        for _ in range(draws):
            uses = rng.random((services, stores)) < 0.3              # business file -> store
            direct = rng.random((pages, reads)) < share
            target = rng.integers(0, stores, (pages, reads))
            for k in range(stores):
                a.append(1 + uses[:, k].sum() + ((target == k) & direct).any(axis=1).sum())
            b.append(4 - direct.mean())
        store_change.append(np.mean(a))
        new_field.append(np.mean(b))
    return np.array(store_change), np.array(new_field)


# ------------------------------------------------------------------ layer rule (fitness function)
def allowed(src, dst, layers=LAYERS, open_layers=()):
    """May ``src`` call ``dst``? Downwards only, without skipping a closed layer."""
    i, j = layers.index(src), layers.index(dst)
    return i == j or (j > i and all(x in open_layers for x in layers[i + 1:j]))


def check_layers(sources, layers=LAYERS, open_layers=()):
    """Fitness function: the imports that break the layer rule, as ``(importer, imported)``."""
    return sorted((a, b) for a, b in imports_graph(sources).edges
                  if not allowed(layer_of(a), layer_of(b), layers, open_layers))


def sql_outside(sources, home="persistence"):
    """Files holding an SQL statement although they do not belong to the ``home`` layer."""
    found = set()
    for name, src in sources.items():
        for node in ast.walk(ast.parse(src)):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                word = node.value.strip().split(" ")[0].upper()
                if word in {"SELECT", "INSERT", "UPDATE", "DELETE"} and layer_of(name) != home:
                    found.add(name)
    return sorted(found)


# ------------------------------------------------------------------ sinkhole audit
BUSINESS_SOURCE = '''
def list_concerts(city):
    return concerts.list_concerts(city)

def get_concert(concert_id):
    return concerts.get_concert(concert_id)

def get_venue(venue_id):
    return concerts.get_venue(venue_id)

def my_tickets(customer_id):
    return tickets.my_tickets(customer_id)

def get_customer(customer_id):
    return customers.get_customer(customer_id)

def seat_map(concert_id):
    held = seats.held(concert_id)
    return [s for s in seats.all_seats(concert_id) if s not in held]

def quote_price(concert_id, category, coupon):
    price = concerts.base_price(concert_id) * CATEGORY[category]
    return price * 0.9 if coupon else price

def hold_seat(seat_id, customer_id):
    if seats.is_held(seat_id):
        raise SeatTaken(seat_id)
    return seats.hold(seat_id, customer_id, minutes=10)

def place_order(customer_id, seat_ids, card):
    total = sum(price_of(s) for s in seat_ids)
    receipt = bank.charge(card, total)
    return orders.save(customer_id, seat_ids, receipt)

def cancel_order(order_id):
    order = orders.get(order_id)
    if order.concert_started:
        raise TooLate(order_id)
    return orders.cancel(order_id)

def daily_sales(day):
    return sum(o.total for o in orders.of_day(day))
'''
#: Requests received by each function, out of 1,000 (invented log).
TRAFFIC = {"list_concerts": 320, "get_concert": 260, "seat_map": 170, "quote_price": 90, "hold_seat": 50,
           "my_tickets": 40, "place_order": 30, "get_venue": 25, "get_customer": 10, "cancel_order": 3,
           "daily_sales": 2}


def sinkholes(source):
    """Functions that only hand their own arguments over to another function."""
    found = set()
    for fn in ast.parse(source).body:
        if not isinstance(fn, ast.FunctionDef) or len(fn.body) != 1:
            continue
        stmt = fn.body[0]
        if isinstance(stmt, ast.Return) and isinstance(stmt.value, ast.Call):
            params = [a.arg for a in fn.args.args]
            given = [a.id if isinstance(a, ast.Name) else None for a in stmt.value.args]
            if given == params and not stmt.value.keywords:
                found.add(fn.name)
    return found


def sinkhole_share(source, traffic):
    """``(share of functions, share of requests)`` that fall into the sinkhole."""
    names = {fn.name for fn in ast.parse(source).body if isinstance(fn, ast.FunctionDef)}
    holes = sinkholes(source)
    return len(holes) / len(names), sum(traffic[n] for n in holes) / sum(traffic.values())


# ------------------------------------------------------------------ physical variants
#: One round trip between two layers, in milliseconds (orders of magnitude, invented).
HOP_MS = {"process": 0.01, "datacentre": 0.5, "hybrid": 20.0}
#: variant: (presentation to business, persistence to database)
VARIANTS = {"embedded": ("process", "process"), "classic": ("process", "datacentre"),
            "split": ("datacentre", "datacentre"), "cloud_front": ("hybrid", "datacentre"),
            "cloud_app": ("process", "hybrid")}
PAGE_WORK_MS = 40.0


def page_ms(variant, calls, queries=3):
    """Time of a page that makes ``calls`` calls to the business layer, each making ``queries`` SQL queries."""
    front, data = VARIANTS[variant]
    return PAGE_WORK_MS + calls * (HOP_MS[front] + queries * HOP_MS[data])


def release_risk(changes, p_bad=0.02):
    """Probability that a release holding ``changes`` changes contains at least one harmful change."""
    return 1 - (1 - p_bad) ** np.asarray(changes)


# ------------------------------------------------------------------ figures
def _cells(d, x0, y0, marked, size=(1.3, 0.72)):
    """Grid layers x domains, with the ``marked`` cells highlighted."""
    for i, layer in enumerate(LAYERS):
        y = y0 - i * 0.95
        d.text(x0 - 0.85, y, t(f"c10_l_{layer}"), ha="right", fontsize=9, color=INK)
        for j, domain in enumerate(("concerts", "seats", "orders", "tickets")):
            on = (i, j) in marked
            d.box(x0 + j * 1.42, y, t(f"c10_f_{domain}"), w=size[0], h=size[1], fontsize=8,
                  kind="accent" if on else "ghost", bold=on)


def draw_stack():
    """The four layers of the club application, with their files and their knowledge."""
    d = Diagram(12.4, 6.1, title=t("c10_stack_title"), subtitle=t("c10_stack_sub"))
    boxes = []
    files = {"presentation": ("home", "seat_map", "checkout"), "business": ("pricing", "seating", "orders"),
             "persistence": ("concerts", "seats", "orders"), "database": ()}
    for i, layer in enumerate(LAYERS):
        y = 5.4 - 1.5 * i
        zone = d.zone(4.1, y, 7.8, 1.15, kind=KIND[layer], ls="-")
        d.text(0.4, y, t(f"c10_l_{layer}"), ha="left", fontsize=10.5, color=INK, fontweight="bold")
        for j, name in enumerate(files[layer]):
            d.box(3.35 + 1.85 * j, y, t(f"c10_f_{name}"), w=1.65, h=0.62, kind=KIND[layer], fontsize=9)
        if not files[layer]:
            d.db(5.2, y, t("c10_tables"), w=4.2, h=0.9, kind="teal")
        d.text(8.3, y, t(f"c10_knows_{layer}"), ha="left", fontsize=9)
        boxes.append(zone)
    for a, b in zip(boxes, boxes[1:]):
        d.arrow(a, b, lw=2)
    d.show()


def draw_two_changes():
    """A technical change fills a row, a business change fills a column."""
    fig, axes = plt.subplots(1, 2, figsize=(12.6, 4.1))
    for ax, key, marked in ((axes[0], "tech", {(0, j) for j in range(4)}),
                            (axes[1], "biz", {(i, 2) for i in range(4)})):
        d = Diagram(7.4, 4.1, title=t(f"c10_change_{key}"), subtitle=t(f"c10_change_{key}_sub"), ax=ax)
        _cells(d, 2.3, 3.6, marked)
        d.check()
    fig.tight_layout()
    plt.show()


def draw_open_closed():
    """Paths of a read request when the layers are closed, then open."""
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.4))
    for ax, mode in zip(axes, ("closed", "open")):
        d = Diagram(7.0, 5.9, title=t(f"c10_{mode}"), subtitle=t(f"c10_{mode}_sub"), ax=ax)
        ys, boxes = (5.3, 3.8, 2.3, 0.8), []
        for y, layer in zip(ys, LAYERS):
            text = t(f"c10_l_{layer}")
            boxes.append(d.box(2.6, y, text, w=3.2, h=0.85, kind=KIND[layer], fontsize=10.5))
            if layer in ("business", "persistence"):
                d.text(0.85, y, t(f"c10_tag_{mode}"), ha="right", fontsize=9, color=INK2, fontstyle="italic")
        for a, b in zip(boxes, boxes[1:]):
            d.arrow(a, b)
        if mode == "open":
            d.arrow(boxes[0], boxes[3], color=AMBER, src="right", dst="right", curve=-0.55, lw=2)
            d.text(5.75, 3.05, t("c10_direct"), ha="left", color=AMBER, fontsize=9)
        d.check()
    fig.tight_layout()
    plt.show()


#: Abscissa where each shortcut crosses the row of business files.
_GAPS = {"home": 3.19, "concert": 3.35, "seat_map": 5.03, "box_office": 6.8, "my_tickets": 8.57, "dashboard": 10.33}


def draw_isolation(changed="persistence.seats"):
    """Files touched by a change, in the clean code base then in the one with shortcuts."""
    fig, axes = plt.subplots(2, 1, figsize=(10.6, 9.2))
    for ax, shortcuts in zip(axes, (False, True)):
        code = club_code(shortcuts)
        touched = files_touched(code, changed)
        d = Diagram(12.4, 5.0, title=t("c10_iso_short" if shortcuts else "c10_iso_clean", n=len(touched)),
                    subtitle=t("c10_iso_sub") if not shortcuts else t("c10_iso_sub2"), ax=ax)
        nodes = {}
        for i, layer in enumerate(LAYERS[:3]):
            names = [m for m in code if layer_of(m) == layer]
            step = 10.6 / len(names)
            d.text(0.05, 4.3 - 1.8 * i + 0.55, t(f"c10_l_{layer}"), ha="left", fontsize=9, color=LAYER_COLOR[layer],
                   fontweight="bold")
            for j, m in enumerate(names):
                nodes[m] = d.box(1.5 + step * (j + 0.5), 4.3 - 1.8 * i, t("c10_f_" + m.split(".")[1]),
                                 w=min(1.4, step * 0.9), h=0.62, fontsize=9, kind="danger" if m in touched else
                                 KIND[layer], bold=m in touched)
        for a, b in imports_graph(code).edges:
            if b in nodes:
                hot = b == changed
                skip = layer_of(a) == "presentation" and layer_of(b) == "persistence"
                color, lw = RED if hot else (AMBER if skip else NEUTRAL[300]), 2 if hot else 1.1
                start = nodes[a]
                if skip:                              # go between two business files, never behind them
                    x, (x0, y0) = _GAPS[a.split(".")[1]], nodes[a].bottom
                    d.ax.plot([x0, x, x], [y0, 2.9, 2.1], color=color, lw=lw, zorder=2.5)
                    start = (x, 2.14)
                d.arrow(start, nodes[b], color=color, lw=lw, src="bottom", dst="top")
        d.check()
    fig.tight_layout()
    plt.show()


def draw_services_layer():
    """Shared objects inside the business layer, then moved into an open layer."""
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 5.2))
    d = Diagram(7, 5.8, title=t("c10_before"), subtitle=t("c10_before_sub"), ax=axes[0])
    ui = d.box(2.6, 5.1, t("c10_l_presentation"), w=3.6, kind="blue")
    d.zone(3.3, 3.0, 6.2, 1.5, t("c10_l_business"), kind="primary", ls="-")
    rules = d.box(1.9, 2.8, t("c10_rules"), w=2.4, kind="primary")
    shared = d.box(4.9, 2.8, t("c10_shared"), w=2.5, kind="plum")
    store = d.box(2.6, 0.7, t("c10_l_persistence"), w=3.6, kind="accent")
    d.arrow(ui, rules, src="bottom", dst="top")
    d.arrow(ui, shared, color=RED, ls=":", src="right", dst="top", curve=-0.2, lw=2)
    d.text(5.2, 4.55, t("c10_hard"), color=RED, ha="left", fontsize=9)
    d.arrow(rules, shared)
    d.arrow(rules, store, src="bottom", dst="top")
    d.check()
    d = Diagram(7, 5.8, title=t("c10_after"), subtitle=t("c10_after_sub"), ax=axes[1])
    ui = d.box(3.4, 5.1, t("c10_l_presentation"), w=3.6, kind="blue")
    biz = d.box(3.4, 3.65, t("c10_l_business") + t("c10_is_closed"), w=3.6, kind="primary")
    srv = d.box(3.4, 2.2, t("c10_l_services") + t("c10_is_open"), w=3.6, kind="plum")
    store = d.box(3.4, 0.7, t("c10_l_persistence"), w=3.6, kind="accent")
    d.arrow(ui, biz)
    d.arrow(biz, srv)
    d.arrow(srv, store)
    d.arrow(biz, store, src="right", dst="right", curve=-0.5, color=GREEN, lw=2)
    d.text(6.25, 2.2, t("c10_bypass_ok"), ha="left", color=GREEN, fontsize=9)
    d.arrow(ui, srv, src="left", dst="left", curve=0.5, color=RED, ls=":", lw=2)
    d.cross(0.88, 3.65, size=0.16)
    d.check()
    fig.tight_layout()
    plt.show()


def draw_variants():
    """Three ways to deploy the same four logical layers."""
    fig, axes = plt.subplots(1, 3, figsize=(12.4, 4.9))
    groups = {"classic": [(0, 1, 2), (3,)], "split": [(0,), (1, 2), (3,)], "embedded": [(0, 1, 2, 3)]}
    for ax, (name, units) in zip(axes, groups.items()):
        d = Diagram(5, 5.9, title=t(f"c10_v_{name}"), subtitle=t(f"c10_v_{name}_sub"), ax=ax)
        y, prev = 5.75, None
        for unit in units:
            h = 0.85 * len(unit) + 0.35
            zone = d.zone(2.5, y - h / 2, 4.2, h, kind="neutral", ls="-", fill=0.9)
            for k, i in enumerate(unit):
                d.box(2.5, y - 0.6 - 0.85 * k, t(f"c10_l_{LAYERS[i]}"), w=3.4, h=0.62, kind=KIND[LAYERS[i]])
            if prev:
                d.arrow(prev, zone, lw=2, color=RED)
                d.text(2.75, (prev.bottom[1] + zone.top[1]) / 2, t("c10_network"), ha="left", color=RED, fontsize=9)
            prev, y = zone, y - h - 0.62
        d.check()
    fig.tight_layout()
    plt.show()


def draw_access_matrix(sources=None, layers=LAYERS, open_layers=(), main=None, sub=None):
    """Who may call whom (background), and the number of imports found in the code (numbers)."""
    n = len(layers)
    count = np.zeros((n, n), int)
    if sources:
        for a, b in imports_graph(sources).edges:
            count[layers.index(layer_of(a)), layers.index(layer_of(b))] += 1
    fig, ax = plt.subplots(figsize=(7.6, 1.6 + 0.62 * n))
    for i, a in enumerate(layers):
        for j, b in enumerate(layers):
            ok = allowed(a, b, layers, open_layers)
            bad = count[i, j] and not ok
            face = RED if bad else (PRIMARY[200] if ok else NEUTRAL[100])
            ax.add_patch(plt.Rectangle((j - 0.47, i - 0.45), 0.94, 0.9, fc=face, ec="none"))
            text = (str(count[i, j]) if count[i, j] else "") if sources else t("c10_yes" if ok else "c10_no")
            ax.text(j, i, text, ha="center", va="center", fontsize=11, fontweight="bold" if ok or bad else "normal",
                    color=BG if bad else (PRIMARY[900] if ok else NEUTRAL[500]))
    ax.set_xlim(-0.55, n - 0.45)
    ax.set_ylim(n - 0.45, -0.55)
    ax.set_xticks(range(n), [t(f"c10_l_{x}") for x in layers])
    ax.set_yticks(range(n), [t(f"c10_l_{x}") for x in layers])
    ax.set_xlabel(t("c10_called"))
    ax.set_ylabel(t("c10_caller"))
    ax.grid(False)
    ax.tick_params(length=0)
    ax.spines[:].set_visible(False)
    title(ax, main or t("c10_matrix_title"), sub or t("c10_matrix_sub"))
    fig.tight_layout()
    plt.show()


def draw_audit(source=BUSINESS_SOURCE, traffic=None):
    """Requests received by each business function, coloured by what the function does."""
    traffic = traffic or TRAFFIC
    holes, names = sinkholes(source), sorted(traffic, key=traffic.get)
    fig, ax = plt.subplots(figsize=(9, 4.8))
    ax.barh(range(len(names)), [traffic[n] for n in names], color=[AMBER if n in holes else GREEN for n in names])
    for i, n in enumerate(names):
        ax.text(traffic[n] + 4, i, traffic[n], va="center", fontsize=9, color=INK2)
    ax.set_yticks(range(len(names)), names, fontfamily="monospace")
    ax.set_xlabel(t("c10_requests"))
    ax.grid(axis="y", visible=False)
    ax.text(0.97, 0.36, t("c10_hole_leg"), transform=ax.transAxes, ha="right", color=AMBER, fontweight="bold")
    ax.text(0.97, 0.27, t("c10_logic_leg"), transform=ax.transAxes, ha="right", color=GREEN, fontweight="bold")
    title(ax, t("c10_audit_title"), t("c10_audit_sub"))
    fig.tight_layout()
    plt.show()
