"""Chapter 23: one model of Backbeat, several diagrams, and a small reviewer of diagrams.

The model is a list of elements (each inside a parent) and of relations between the finest elements.
Every C4 view is computed from it: a relation is *lifted* to the closest visible ancestors, so two
views can never contradict each other. That is representational consistency obtained by construction.
"""

from dataclasses import dataclass

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import to_hex, to_rgb

from .backbeat import SERVICE_MS
from .diagrams import Diagram
from .i18n import t
from .plotting import BLUE, GREEN, NEUTRAL, RED

#: element: (type, parent). Types: person, system, external, container, store, topic, component.
ELEMENTS = {
    "customer": ("person", None), "venue": ("person", None),
    "backbeat": ("system", None), "bank": ("external", None), "mailer": ("external", None),
    "web": ("container", "backbeat"), "catalogue": ("container", "backbeat"),
    "seating": ("container", "backbeat"), "orders": ("container", "backbeat"),
    "tickets": ("container", "backbeat"), "settlement": ("container", "backbeat"),
    "grid": ("store", "backbeat"), "db": ("store", "backbeat"), "events": ("topic", "backbeat"),
    "order_api": ("component", "orders"), "checkout": ("component", "orders"),
    "payment_client": ("component", "orders"), "order_store": ("component", "orders"),
    "publisher": ("component", "orders"),
}
#: (from, to, "sync" or "async")
RELATIONS = [
    ("customer", "web", "sync"), ("venue", "web", "sync"), ("web", "catalogue", "sync"),
    ("web", "seating", "sync"), ("web", "order_api", "sync"), ("order_api", "checkout", "sync"),
    ("checkout", "seating", "sync"), ("checkout", "payment_client", "sync"), ("payment_client", "bank", "sync"),
    ("checkout", "order_store", "sync"), ("order_store", "db", "sync"), ("checkout", "publisher", "sync"),
    ("publisher", "events", "async"), ("events", "tickets", "async"), ("events", "settlement", "async"),
    ("tickets", "mailer", "sync"), ("tickets", "db", "sync"), ("settlement", "db", "sync"),
    ("catalogue", "db", "sync"), ("seating", "grid", "sync"),
]
SHAPES = {"person": "person", "system": "dark", "external": "neutral", "container": "primary",
          "store": "blue", "topic": "accent", "component": "teal"}


def ancestors(name, elements=ELEMENTS):
    """The element itself, then its parent, grandparent..."""
    while name is not None:
        yield name
        name = elements[name][1]


def lift(visible, relations=RELATIONS, elements=ELEMENTS):
    """Relations of a view: each end is replaced by its closest visible ancestor.

    Relations inside one visible element, or with an element that has no visible ancestor, vanish.
    """
    out = []
    for a, b, mode in relations:
        a, b = (next((n for n in ancestors(x, elements) if n in visible), None) for x in (a, b))
        if a and b and a != b and (a, b, mode) not in out:
            out.append((a, b, mode))
    return out


# ------------------------------------------------------------------ views
CONTEXT = {"customer": (1.2, 3.9), "venue": (1.2, 1.5), "backbeat": (5.4, 2.7), "bank": (10.2, 3.9),
           "mailer": (10.2, 1.5)}
CONTAINERS = {"customer": (1.0, 7.9), "venue": (3.2, 7.9), "web": (3.4, 6.1), "bank": (8.3, 7.9), "mailer": (11.1, 7.9),
              "catalogue": (1.9, 4.2), "seating": (5.0, 4.2), "orders": (8.3, 4.2), "tickets": (11.3, 4.2),
              "settlement": (14.0, 4.2), "events": (12.75, 5.75), "grid": (5.0, 2.55), "db": (8.0, 0.95)}
COMPONENTS = {"web": (1.2, 4.0), "seating": (6.9, 7.0), "bank": (13.0, 5.2), "events": (13.0, 2.8),
              "db": (6.9, 0.7), "order_api": (4.0, 4.0), "checkout": (6.9, 4.0), "payment_client": (9.9, 5.2),
              "order_store": (6.9, 2.3), "publisher": (9.9, 2.8)}


def _place(d, name, xy, w=2.3, h=0.95):
    kind = ELEMENTS[name][0]
    label = f"{t('c23_n_' + name)}\n[{t('c23_t_' + kind)}]"
    if kind == "person":
        return d.person(*xy, t("c23_n_" + name))
    if kind == "store":
        return d.db(*xy, label, w=w, h=1.05)
    if kind == "topic":
        return d.queue(*xy, t("c23_n_" + name), w=1.9)
    return d.box(*xy, label, w=w, h=h, kind=SHAPES[kind], fontsize=9.5)


def draw_context():
    d = Diagram(12, 5.4, title=t("c23_ctx_title"), subtitle=t("c23_ctx_sub"))
    boxes = {n: _place(d, n, xy, w=3.0 if n == "backbeat" else 2.6, h=1.2) for n, xy in CONTEXT.items()}
    texts = {("customer", "backbeat"): (0, 0.12), ("venue", "backbeat"): (0, -0.5),
             ("backbeat", "bank"): (0, 0.12), ("backbeat", "mailer"): (0, -0.5)}
    for a, b, mode in lift(CONTEXT):
        d.arrow(boxes[a], boxes[b], t(f"c23_r_{a}_{b}"), ls="--" if mode == "async" else "-",
                text_offset=texts[a, b])
    d.legend([("dark", t("c23_k_system")), ("neutral", t("c23_k_external")), ("sync", t("sync_call"))])
    d.show()


def draw_containers():
    d = Diagram(15.6, 8.8, title=t("c23_cont_title"), subtitle=t("c23_cont_sub"), scale=0.78)
    d.zone(7.9, 3.62, 15.2, 6.55, t("c23_n_backbeat"), kind="primary", fill=0.18)
    boxes = {n: _place(d, n, xy, w=14.2 if n == "db" else 2.3) for n, xy in CONTAINERS.items() if n != "events"}
    x, y = CONTAINERS["events"]
    boxes["events"] = d.queue(x, y, w=1.9)
    d.text(x, y + 0.5, t("c23_n_events"))
    for a, b, mode in lift(CONTAINERS):
        p, q = boxes[a], boxes[b]
        if b == "db":                                      # the wide cylinder is reached straight down
            d.arrow(p.bottom, (p.x, q.y + q.h / 2))
        elif a == "venue":                                 # start below the name of the actor
            d.arrow((p.x, p.y - 0.72), q.top)
        elif b == "events":
            d.arrow((p.right[0], p.y + 0.25), q.left, ls="--")
        else:
            d.arrow(p, q, ls="--" if mode == "async" else "-")
    d.legend([("primary", t("c23_k_container")), ("blue", t("c23_k_store")), ("neutral", t("c23_k_external")),
              ("sync", t("sync_call")), ("async", t("async_message"))], y=0.14)
    d.show()


def draw_components():
    d = Diagram(14.4, 7.8, title=t("c23_comp_title"), subtitle=t("c23_comp_sub"), scale=0.8)
    d.zone(6.95, 3.95, 8.6, 4.6, t("c23_n_orders"), kind="primary", fill=0.18)
    boxes = {n: _place(d, n, xy) for n, xy in COMPONENTS.items()}
    for a, b, mode in lift(COMPONENTS):
        if {a, b} & {"order_api", "checkout", "payment_client", "order_store", "publisher"}:
            d.arrow(boxes[a], boxes[b], ls="--" if mode == "async" else "-")
    d.legend([("teal", t("c23_k_component")), ("primary", t("c23_k_container"))], y=0.9)
    d.legend([("neutral", t("c23_k_external")), ("blue", t("c23_k_store"))], y=0.4)
    d.legend([("sync", t("sync_call"))], x=9.2, y=0.9)
    d.legend([("async", t("async_message"))], x=9.2, y=0.4)
    d.show()


def draw_poor():
    """The same system, drawn as it too often is: no title, no key, vague names, lines without meaning."""
    d = Diagram(12, 5.2)
    colors = ["plum", "danger", "accent", "teal", "blue", "danger", "plum", "neutral"]
    names = ["App", "Service 1", "Service 2", "Core", "Bus", "Mail", "DB", "API"]
    spots = [(1.4, 4.2), (4.6, 4.4), (4.4, 2.6), (7.6, 3.6), (10.4, 4.3), (10.6, 1.4), (7.4, 0.9), (1.6, 1.2)]
    boxes = {n: d.box(x, y, n, w=1.9, kind=k) for n, k, (x, y) in zip(names, colors, spots)}
    links = [("App", "Service 1"), ("App", "Service 2"), ("App", "Core"), ("Core", "Service 2"), ("Core", "DB"),
             ("Service 1", "DB"), ("Service 2", "DB"), ("Core", "Bus"), ("Bus", "Mail"), ("Bus", "DB"),
             ("API", "Core"), ("Service 1", "Bus"), ("Mail", "DB")]
    for i, (a, b) in enumerate(links):
        d.arrow(boxes[a], boxes[b], style="-", ls="--" if i in (2, 9) else "-", lw=0.8 if i % 3 else 2.4)
    d.show()


def draw_code():
    """Level 4: the few classes that matter, in the style of a UML class diagram."""
    d = Diagram(12, 4.3, title=t("c23_code_title"), subtitle=t("c23_code_sub"))
    d.box(2.3, 2.9, "Checkout\nplace(order) -> Receipt", w=3.6, h=1.1, kind="teal", mono=True, fontsize=9)
    d.box(7.4, 2.9, "«Protocol» PaymentGateway\ncharge(amount, token) -> Receipt", w=4.8, h=1.1, kind="ghost",
          mono=True, fontsize=9, ls="--")
    d.box(5.2, 0.7, "BankClient\ncharge(amount, token)", w=3.2, h=1.0, kind="teal", mono=True, fontsize=9)
    d.box(9.6, 0.7, "FakeBank\ncharge(amount, token)", w=3.2, h=1.0, kind="neutral", mono=True, fontsize=9)
    d.arrow((4.1, 2.9), (5.0, 2.9))
    d.text(4.55, 3.2, t("c23_uses"), fontstyle="italic", fontsize=8.5)
    for x, target in ((5.2, 6.6), (9.6, 8.2)):
        d.arrow((x, 1.2), (target, 2.35), style="-|>", ls=":")
    d.text(7.4, 1.6, t("c23_implements"), fontstyle="italic", fontsize=8.5)
    d.show()


def draw_zoom():
    """Representational consistency: the whole, the part highlighted in the whole, then the part."""
    fig, axes = plt.subplots(1, 3, figsize=(12.6, 4.4))
    names = ["catalogue", "seating", "orders", "tickets"]
    for k, ax in enumerate(axes):
        d = Diagram(6, 5.4, title=t(f"c23_zoom_{k}"), ax=ax)
        if k < 2:
            for i, n in enumerate(names):
                x, y = (1.6, 4.4) if i == 0 else (4.4, 4.4) if i == 1 else (1.6, 2.6) if i == 2 else (4.4, 2.6)
                hot = k == 1 and n == "orders"
                d.box(x, y, t("c23_n_" + n), w=2.3, h=1.0, fontsize=9,
                      kind="accent" if hot else "ghost" if k else "primary", bold=hot)
            d.arrow((1.6, 3.1), (4.0, 3.9))
            d.arrow((2.75, 2.6), (3.25, 2.6), ls="--")
            d.db(3.0, 0.7, t("c23_n_db"), w=4.6, h=0.9, kind="ghost" if k else "blue")
            d.arrow((1.6, 2.1), (1.6, 1.15))
        else:
            d.zone(3.0, 2.75, 5.6, 4.9, t("c23_n_orders"), kind="accent", ls="-", fontsize=10)
            a = d.box(3.0, 4.0, t("c23_n_checkout"), w=2.4, kind="teal", fontsize=9)
            for x, n in ((1.75, "payment_client"), (4.3, "publisher")):
                d.arrow(a, d.box(x, 2.3, t("c23_n_" + n), w=2.2, kind="teal", fontsize=9))
            d.arrow(a, d.box(3.0, 0.9, t("c23_n_order_store"), w=3.4, kind="teal", fontsize=9))
        d.check()
    fig.tight_layout()
    plt.show()


def draw_layers():
    """The same purchase with semantic layers switched on one after the other."""
    fig, axes = plt.subplots(1, 3, figsize=(12.6, 4.5))
    for k, ax in enumerate(axes):
        d = Diagram(6, 5.4, title=t(f"c23_layer_{k}"), ax=ax)
        if k == 2:
            d.zone(1.95, 2.65, 3.2, 5.1, t("c23_tx"), kind="accent", ls="-", fill=0.6)
        orders = d.box(2.0, 3.9, t("c23_n_orders"), w=2.2, kind="primary", fontsize=9)
        db = d.db(2.0, 1.1, t("c23_n_db"), w=2.4)
        events = d.queue(4.8, 3.9, t("c23_n_events"), w=1.6, slots=3)
        tickets = d.box(4.8, 1.3, t("c23_n_tickets"), w=1.9, kind="primary", fontsize=9)
        d.arrow(orders, db)
        d.arrow(orders, events, ls="--")
        d.arrow((4.8, 3.2), tickets, ls="--")
        if k == 1:
            for x, y, key in ((2.0, 2.5, "sql"), (3.6, 4.6, "amqp"), (4.8, 0.45, "retry")):
                d.note(x, y, t("c23_impl_" + key))
        d.check()
    fig.tight_layout()
    plt.show()


def draw_archimate():
    """Three layers in the spirit of ArchiMate: business, application, technology."""
    d = Diagram(12.6, 6.2, title=t("c23_arch_title"), subtitle=t("c23_arch_sub"))
    rows = [(5.1, "accent", "business", 3), (3.1, "blue", "application", 3), (1.1, "primary", "technology", 3)]
    grid = []
    for y, kind, row, n in rows:
        d.zone(6.3, y, 12.3, 1.75, t(f"c23_am_{row}"), kind=kind, ls="-", fontsize=9)
        grid.append([d.box(3.95 + 3.3 * i, y - 0.05, t(f"c23_am_{row}_{i}"), w=2.8, h=0.95, kind=kind, fontsize=9)
                     for i in range(n)])
    for up, low in zip(grid, grid[1:]):
        for a, b in zip(up, low):
            d.arrow(b, a, lw=1.2)
    d.show()


# ------------------------------------------------------------------ review of a diagram
@dataclass
class Spec:
    """What a reader sees: ``items`` are (name, shape, colour), ``links`` are (from, to, arrow?, line, text)."""

    title: str = ""
    key: tuple = ()
    items: tuple = ()
    links: tuple = ()


VAGUE = ("service", "core", "app", "api", "manager", "db", "bus", "module", "system")


def review(spec):
    """Problems of a diagram, as ``(rule, detail)``: the guidelines of the chapter turned into code."""
    issues = []
    if not spec.title.strip():
        issues.append(("title", ""))
    if not spec.key:
        issues.append(("key", ""))
    for name, _, _ in spec.items:
        if not name or name.lower().rstrip(" 0123456789") in VAGUE:
            issues.append(("vague", name))
    looks = {}
    for name, shape, color in spec.items:
        looks.setdefault(shape, set()).add(color)
    if any(len(c) > 1 for c in looks.values()) and "color" not in spec.key:
        issues.append(("color", ""))
    if any(not arrow for _, _, arrow, _, _ in spec.links):
        issues.append(("arrow", str(sum(not x[2] for x in spec.links))))
    if len({line for _, _, _, line, _ in spec.links}) > 1 and "line" not in spec.key:
        issues.append(("line", ""))
    linked = {n for a, b, *_ in spec.links for n in (a, b)}
    issues += [("orphan", name) for name, _, _ in spec.items if name not in linked]
    return issues


POOR = Spec(items=(("App", "box", "plum"), ("Service 1", "box", "red"), ("Core", "box", "teal"),
                   ("DB", "box", "plum"), ("Mail", "box", "red")),
            links=(("App", "Service 1", False, "-", ""), ("App", "Core", False, "--", ""),
                   ("Core", "DB", False, "-", ""), ("Service 1", "DB", False, "-", "")))


def spec_of_view(visible, heading):
    """Description of a view computed from the model, ready for ``review``."""
    items = tuple((t("c23_n_" + n), ELEMENTS[n][0], SHAPES[ELEMENTS[n][0]]) for n in visible)
    links = tuple((t("c23_n_" + a), t("c23_n_" + b), True, "-" if m == "sync" else "--", "")
                  for a, b, m in lift(visible))
    return Spec(heading, ("shape", "color", "line"), items, links)


def to_mermaid(visible):
    """Text version of a view, readable by the Mermaid renderer (diagram as code)."""
    rows = ["flowchart LR"]
    for n in visible:
        name = t("c23_n_" + n).replace("\n", " ")
        rows.append(f'    {n}[("{name}")]' if ELEMENTS[n][0] == "store" else f'    {n}["{name}"]')
    rows += [f"    {a} {'-->' if m == 'sync' else '-.->'} {b}" for a, b, m in lift(visible)]
    return "\n".join(rows)


def drift(diagram, code):
    """Links missing from the diagram, and links of the diagram that the code no longer has."""
    diagram, code = set(diagram), set(code)
    return sorted(code - diagram), sorted(diagram - code)


# ------------------------------------------------------------------ colour vision
#: Full deuteranopia, in linear RGB (Machado, Oliveira and Fernandes, 2009).
_DEUTERANOPIA = np.array([[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413],
                          [-0.011820, 0.042940, 0.968881]])


def deuteranopia(color):
    """Approximate appearance of a colour for a person without green-sensitive cones."""
    c = np.array(to_rgb(color))
    linear = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    seen = np.clip(_DEUTERANOPIA @ linear, 0, 1)
    return to_hex(np.clip(np.where(seen <= 0.0031308, 12.92 * seen, 1.055 * seen ** (1 / 2.4) - 0.055), 0, 1))


def draw_status(ax, symbols, seen=lambda c: c, heading=""):
    """Five services and their state. ``symbols``: add a sign to the colour."""
    d = Diagram(7, 2.2, title=heading, ax=ax)
    states = {"catalogue": 1, "seating": 0, "orders": 1, "tickets": 0, "settlement": 1}
    for i, (name, fine) in enumerate(states.items()):
        x = 0.75 + 1.38 * i
        color = seen("#3F9A3A" if fine else "#C8503A")
        ax.add_patch(plt.Circle((x, 1.35), 0.42, fc=color, ec="none", zorder=3))
        if symbols:
            d.text(x, 1.33, "OK" if fine else "!", color="white", fontsize=11 if fine else 15, fontweight="bold")
        d.text(x, 0.55, t("c23_n_" + name).split("\n")[0], fontsize=8)
    d.check()


# ------------------------------------------------------------------ attachment
def flaws_left(strategy, rng, flaws=12, budget=16.0, tau=4.0, find=0.35, runs=400):
    """Flaws remaining in a design, hour by hour, when changes are refused out of attachment.

    Each version is reviewed; the review spots each remaining flaw with probability ``find``; the author
    accepts a correction with probability exp(-hours invested in this artifact / tau).
    ``"tool"``: 4 h for a polished first version, then 1 h per revision of the same file.
    ``"sketch"``: 0.5 h per sketch, thrown away each time. ``"both"``: 8 sketches, then the polished version.
    Returns (hours, mean number of flaws). All parameters are invented.
    """
    hours, curves = np.arange(0, budget + 0.25, 0.5), np.zeros(int(budget * 2) + 1)
    for _ in range(runs):
        left, clock, invested, version = flaws, 0.0, 0.0, 0
        path = np.full(len(hours), float(flaws))
        while True:
            sketching = strategy == "sketch" or (strategy == "both" and version < 8)
            first_clean = version == (8 if strategy == "both" else 0)
            step = 0.5 if sketching else (4.0 if first_clean else 1.0)
            invested = step if sketching or first_clean else invested + step
            clock += step
            if clock > budget:
                break
            left -= rng.binomial(left, find * np.exp(-invested / tau))
            path[hours >= clock] = left
            version += 1
        curves += path
    return hours, curves / runs


STRATEGY_COLORS = {"tool": RED, "sketch": BLUE, "both": GREEN}


# ------------------------------------------------------------------ exercises
def draw_gate():
    """Context diagram of the access control of a venue."""
    d = Diagram(12.6, 6.0, title=t("c23_x_gate_title"), subtitle=t("c23_x_gate_sub"))
    gate = d.box(6.3, 3.2, t("c23_x_gate"), w=3.0, h=1.2, kind="dark")
    d.arrow(d.person(1.3, 4.7, t("c23_n_customer")), gate, t("c23_x_g1"), text_offset=(0.1, 0.12))
    d.arrow(d.person(1.3, 1.9, t("c23_x_steward")), gate, t("c23_x_g2"), text_offset=(0.1, -0.5))
    d.arrow(gate, d.box(11.0, 1.7, t("c23_x_gate_hw"), w=2.6, h=1.1), t("c23_x_g4"), text_offset=(0, 0.12))
    d.arrow(d.box(11.0, 4.7, t("c23_x_gate_ticketing"), w=2.6, h=1.1), gate, t("c23_x_g3"), ls="--",
            text_offset=(-0.1, 0.2))
    d.legend([("dark", t("c23_k_system")), ("neutral", t("c23_k_external")), ("sync", t("sync_call")),
              ("async", t("async_message"))], y=0.25)
    d.show()


#: Links of the diagram on the wall, and links found in the code (exercise B4).
WALL = [("web", "catalogue"), ("web", "orders"), ("orders", "seating"), ("orders", "tickets"),
        ("settlement", "orders")]
CODE = [("web", "catalogue"), ("web", "orders"), ("web", "seating"), ("orders", "seating"),
        ("settlement", "orders"), ("settlement", "tickets")]


def draw_drift(diagram=WALL, code=CODE):
    forgotten, stale = drift(diagram, code)
    d = Diagram(12, 5.2, title=t("c23_x_drift_title"), subtitle=t("c23_x_drift_sub"))
    spots = {"web": (1.6, 2.6), "catalogue": (4.8, 4.5), "seating": (4.8, 0.7), "orders": (6.4, 2.6),
             "tickets": (10.3, 4.2), "settlement": (10.3, 1.0)}
    boxes = {n: d.box(x, y, t("c23_n_" + n), w=2.2, kind="ghost") for n, (x, y) in spots.items()}
    for a, b in sorted(set(diagram) | set(code)):
        color, ls = (RED, "-") if (a, b) in forgotten else (NEUTRAL[400], ":") if (a, b) in stale else (GREEN, "-")
        d.arrow(boxes[a], boxes[b], color=color, ls=ls, lw=2)
    d.show()


#: What happens after the payment, in milliseconds (shared teaching values).
DURING = ("orders", "seating", "payments")
AFTER = ("tickets", "notifications", "settlement", "reporting")


def purchase_ms(reading):
    """Steps the customer waits for, when the dashed lines are read rightly or as plain calls."""
    names = DURING if reading == "right" else DURING + AFTER
    return {n: SERVICE_MS[n] for n in names}
