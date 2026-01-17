"""Chapter 17: a miniature enterprise service bus, and what happens when everything goes through it.

Grand Tempo is a fictional group of six companies, one of which is Backbeat. Durations, sizes, teams and
failure scenarios are invented for teaching.
"""

import ast
import math
from dataclasses import dataclass, field

import matplotlib.pyplot as plt
import networkx as nx
import numpy as np

from .diagrams import Diagram, Sequence
from .i18n import t
from .plotting import AMBER, INK, INK2, NEUTRAL, PRIMARY, RED, TITLE_FONT, set_style
from .sim import Simulator, lognormal_times, poisson_arrivals

#: The companies of the group.
DIVISIONS = ("tickets", "radio", "magazine", "records", "shop", "travel")


# ------------------------------------------------------------------ a small bus
#: Business services contain no code: a name, and the steps that the bus must chain.
WORKFLOWS = {
    "SellTicket": ("CreateCustomer", "HoldSeat", "CalculatePrice", "TakePayment", "IssueTicket"),
    "RefundTicket": ("FindCustomer", "ReleaseSeat", "TakePayment"),
}
#: Which services each service needs, always through the bus.
NEEDS = {
    "CreateCustomer": ("WriteAudit",), "FindCustomer": (), "HoldSeat": ("SeatMap",), "ReleaseSeat": ("SeatMap",),
    "CalculatePrice": ("VenueRules",), "TakePayment": ("BankGateway", "WriteAudit"), "IssueTicket": ("Barcode",),
    "SeatMap": (), "VenueRules": (), "BankGateway": (), "Barcode": (), "WriteAudit": (),
}
LAYER = {"SellTicket": "business", "RefundTicket": "business", "CreateCustomer": "enterprise",
         "FindCustomer": "enterprise", "HoldSeat": "enterprise", "ReleaseSeat": "enterprise",
         "CalculatePrice": "enterprise", "TakePayment": "enterprise", "IssueTicket": "enterprise",
         "SeatMap": "application", "VenueRules": "application", "BankGateway": "application", "Barcode": "application",
         "WriteAudit": "infrastructure"}


@dataclass
class Bus:
    """Orchestration engine and message bus in one: every call goes through ``call``."""

    trace: list = field(default_factory=list)

    def call(self, caller, name, depth=0):
        self.trace.append((depth, caller, name))
        for step in WORKFLOWS.get(name) or NEEDS[name]:
            self.call(name, step, depth + 1)

    @property
    def messages(self):
        """Messages carried: one request and one reply per call."""
        return 2 * len(self.trace)


def run_workflow(name):
    bus = Bus()
    bus.call("client", name)
    return bus


# ------------------------------------------------------------------ contention on the bus
BUS_WORKERS, BUS_S = 16, 0.004      #: messages handled at the same time, seconds of routing per message
WORK_S = 0.280                      #: business work of a sale, spread over the called services


def bus_latency(sales_rate, rng, duration=60.0, messages=24, background=None):
    """Durations of sales whose ``messages`` all cross the same bus. Returns ``(start times, durations)``.

    ``background``: optional ``(rate, start, end)`` of messages sent by the other companies of the group.
    The business work takes a constant time, so that the differences come from the bus alone.
    """
    sim, waiting, busy = Simulator(), [], [0]
    done = []
    pause = WORK_S / (messages - 1)

    def arrive(job):
        if busy[0] < BUS_WORKERS:
            busy[0] += 1
            sim.at(rng.exponential(BUS_S), leave, job)
        else:
            waiting.append(job)

    def leave(job):
        if waiting:
            sim.at(rng.exponential(BUS_S), leave, waiting.pop(0))
        else:
            busy[0] -= 1
        if job is None:
            return
        start, left = job
        if left == 1:
            done.append((start, sim.now - start))
        else:
            sim.at(pause, arrive, (start, left - 1))

    for a in poisson_arrivals(sales_rate, duration, rng):
        sim.at(a, arrive, (a, messages))
    if background:
        rate, begin, end = background
        for a in begin + poisson_arrivals(rate, end - begin, rng):
            sim.at(a, arrive, None)
    sim.run()
    return tuple(np.array(sorted(done)).T)


def bus_capacity(messages=24):
    """Sales per second above which the bus saturates."""
    return BUS_WORKERS / (messages * BUS_S)


# ------------------------------------------------------------------ the canonical customer
FIELDS = ("name", "email", "birth", "address", "phone", "seat", "station", "issue", "size", "format",
          "passport", "diet")
NEEDED = {
    "tickets": ("name", "email", "birth", "seat"), "radio": ("name", "email", "station"),
    "magazine": ("name", "email", "address", "issue"), "records": ("name", "email", "address", "format"),
    "shop": ("name", "email", "address", "phone", "size"),
    "travel": ("name", "email", "birth", "phone", "passport", "diet"),
}


def field_matrix():
    return np.array([[f in NEEDED[d] for f in FIELDS] for d in DIVISIONS], int)


# ------------------------------------------------------------------ reuse against coupling
#: Notions that several companies need: ``name: (companies, lines of code, other notions it relies on)``.
NOTIONS = {
    "customer": (DIVISIONS, 900, ()),
    "payment": (("tickets", "records", "shop", "travel"), 700, ("customer",)),
    "address": (("magazine", "records", "shop", "travel"), 300, ()),
    "invoice": (("tickets", "magazine", "shop", "travel"), 600, ("customer", "payment")),
    "order": (("tickets", "records", "shop"), 800, ("customer", "payment")),
    "artist": (("tickets", "radio", "records"), 400, ()),
    "stock": (("records", "shop"), 500, ()),
}


def reuse_graph(shared):
    """Dependency graph of the group when the notions in ``shared`` are extracted into common services."""
    g = nx.DiGraph()
    g.add_nodes_from(DIVISIONS)
    for notion, (users, _, relies) in NOTIONS.items():
        if notion in shared:
            g.add_edges_from((u, notion) for u in users)
            g.add_edges_from((notion, r) for r in relies if r in shared)
        else:                                       # each company has its own copy, inside its own code
            g.add_edges_from((u, r) for u in users for r in relies if r in shared)
    return g


def duplicated_lines(shared):
    return sum(size * (len(users) - 1) for n, (users, size, _) in NOTIONS.items() if n not in shared)


def blast_radius(shared):
    """Mean number of companies that must retest when one notion changes (all notions equally likely)."""
    g = reuse_graph(shared)
    reach = [len(set(nx.ancestors(g, n)) & set(DIVISIONS)) if n in shared else 1 for n in NOTIONS]
    return float(np.mean(reach))


#: How often each notion changes, and what it costs (exercise). Days of work.
CHANGES_PER_YEAR = {"customer": 12, "payment": 3, "address": 1, "invoice": 6, "order": 10, "artist": 1, "stock": 8}
DAYS_PER_COPIED_LINE, DAYS_PER_DEPENDENT = 0.004, 0.5


def sharing_balance(notion):
    """Days saved per year by sharing a notion: copies no longer maintained, minus the coordination of changes."""
    users, size, _ = NOTIONS[notion]
    saved = DAYS_PER_COPIED_LINE * size * (len(users) - 1)
    return saved - CHANGES_PER_YEAR[notion] * len(users) * DAYS_PER_DEPENDENT


# ------------------------------------------------------------------ the cost of a change
def lead_times(style, rng, n=20_000):
    """Working days between the request for a change and its delivery: ``(total, days of real work)``.

    ``soa``: five teams one after the other, then a shared monthly release. ``domain``: one team, weekly release.
    The total amount of work is the same on average.
    """
    teams, release = (5, 20.0) if style == "soa" else (1, 5.0)
    waits = lognormal_times(5.0, 1.0, (n, teams), rng).sum(axis=1)
    work = lognormal_times(7.5 / teams, 0.5, (n, teams), rng).sum(axis=1)
    ready = rng.uniform(0, release, n) + waits + work
    return np.ceil(ready / release) * release - (ready - waits - work), work


#: Components touched by "a wheelchair space comes with a free seat for a companion".
RIPPLE = {"SellTicket": "business", "workflow": "bus", "message": "bus", "HoldSeat": "enterprise",
          "CalculatePrice": "enterprise", "IssueTicket": "enterprise", "SeatMap": "application",
          "VenueRules": "application", "schema": "data"}


# ------------------------------------------------------------------ one component stops
SOA_FLOWS = {
    "browse": {"bus", "catalogue", "database", "auth"},
    "sell": {"bus", "customer", "seat", "price", "payment", "ticket", "database", "auth"},
    "scan": {"bus", "ticket", "database", "auth"},
    "refund": {"bus", "customer", "payment", "seat", "database", "auth"},
    "payout": {"bus", "payment", "accounting", "database", "auth"},
}
DOMAIN_FLOWS = {
    "browse": {"catalogue", "database"}, "sell": {"sales", "tickets", "database"}, "scan": {"tickets", "database"},
    "refund": {"sales", "database"}, "payout": {"finance", "database"},
}


def lost_flows(flows):
    """``{component: share of the activities that stop with it}``, worst first."""
    parts = sorted(set().union(*flows.values()))
    lost = {p: sum(p in needs for needs in flows.values()) / len(flows) for p in parts}
    return dict(sorted(lost.items(), key=lambda kv: -kv[1]))


# ------------------------------------------------------------------ integration and governance
def connectors(systems, density=1.0):
    """Links to build: ``(point to point, through a hub)``. ``density``: share of the pairs that really talk."""
    return density * systems * (systems - 1) / 2, systems


def hub_threshold(density):
    """Number of systems above which a hub needs fewer connectors."""
    return 1 + 2 / density


@dataclass(frozen=True)
class LogLine:
    """One message in the log of the bus."""

    source: str
    operation: str
    target: str


SYSTEMS = ("backbeat", "crm", "radio", "accounting")
#: The only writes agreed with the group.
ALLOWED_WRITES = {("backbeat", "accounting"), ("backbeat", "crm")}


def bus_log(rng, n=600):
    """A day of messages: mostly reads, the agreed writes, and three that nobody has approved."""
    out = []
    for _ in range(n):
        a, b = rng.choice(SYSTEMS, 2, replace=False)
        out.append(LogLine(str(a), "read", str(b)))
    out += [LogLine(a, "update", b) for a, b in sorted(ALLOWED_WRITES) for _ in range(80)]
    return out + [LogLine("radio", "update", "crm")] * 2 + [LogLine("crm", "update", "backbeat")]


def write_violations(log, allowed=ALLOWED_WRITES):
    """Fitness function: updates that are not on the list, ``{(source, target): count}``."""
    out = {}
    for line in log:
        pair = (line.source, line.target)
        if line.operation == "update" and pair not in allowed:
            out[pair] = out.get(pair, 0) + 1
    return out


#: Transformations found in the configuration of the bus (exercise).
BUS_RULES = {
    "route_sale": "send(message, 'accounting')",
    "xml_or_json": "if message['format'] == 'xml':\n    message = parse_xml(message)",
    "to_cents": "message['price'] = message['price'] * 100",
    "loyal_customer": "if message['visits'] > 10:\n    message['price'] = message['price'] * 0.9",
    "young_audience": "if message['age'] < 26:\n    send(message, 'youth_offers')",
}
TECHNICAL_FIELDS, AMOUNTS = {"format", "target", "retries"}, {"price", "amount"}


def business_rules(rules=BUS_RULES):
    """Rules that decide on a business field (``branch``) or compute an amount (``money``): ``{name: reasons}``."""
    def fields(node):
        return {n.slice.value for n in ast.walk(node) if isinstance(n, ast.Subscript)
                and isinstance(n.slice, ast.Constant)}

    out = {}
    for name, source in rules.items():
        nodes = list(ast.walk(ast.parse(source)))
        reasons = []
        if any(isinstance(n, ast.If) and fields(n.test) - TECHNICAL_FIELDS for n in nodes):
            reasons.append("branch")
        if any(isinstance(n, ast.BinOp) and fields(n) & AMOUNTS for n in nodes):
            reasons.append("money")
        if reasons:
            out[name] = reasons
    return out


# ------------------------------------------------------------------ figures
def panels(n, w, h, main, sub, names, scale=0.9):
    """Several small diagrams side by side under a common title."""
    set_style()
    total = h * scale + 0.75
    fig = plt.figure(figsize=(n * w * scale, total))
    fig.text(0.01, 1 - 0.08 / total, main, va="top", fontfamily=TITLE_FONT, fontweight=800, fontsize=13, color=INK)
    fig.text(0.01, 1 - 0.40 / total, sub, va="top", fontsize=9.5, color=INK2)
    out = []
    for i, name in enumerate(names):
        ax = fig.add_axes([(i + 0.01) / n, 0, 0.98 / n, h * scale / total])
        d = Diagram(w, h, ax=ax)
        d.text(w / 2, h - 0.25, name, fontsize=10.5, color=INK, fontweight="bold")
        out.append(d)
    return out


def show_panels(ds):
    for d in ds:
        d.check()
    plt.show()


def fig_forces():
    d = Diagram(12.6, 5.6, title=t("c17_force_title"), subtitle=t("c17_force_sub"))
    idea = d.box(6.3, 2.75, t("c17_force_idea"), w=2.9, h=1.5, kind="dark", bold=True)
    for i in range(3):
        y = 4.55 - 1.8 * i
        d.arrow(d.box(1.95, y, t(f"c17_force_in_{i}"), w=3.6, h=1.25, kind="blue", fontsize=9.5), idea,
                src="right", dst="left")
        d.arrow(idea, d.box(10.65, y, t(f"c17_force_out_{i}"), w=3.6, h=1.25, kind="accent", fontsize=9.5),
                src="right", dst="left")
    d.show()


_ROWS = (("business", 6.75, "accent"), ("enterprise", 3.55, "primary"), ("application", 2.05, "blue"),
         ("infrastructure", 0.6, "neutral"))


def _taxonomy(d, touched=None):
    """Draw the layers; ``touched``: names drawn in red."""
    def kind(name, normal):
        return normal if touched is None else ("danger" if name in touched else "ghost")

    d.box(7.4, 5.2, " ", w=9.6, h=1.1, kind="dark" if touched is None else "neutral")
    if touched is None:
        d.text(7.4, 5.2, t("c17_bus_long"), color="#FFFFFF", fontsize=11, fontweight="bold")
    else:
        for x, name in ((5.2, "workflow"), (9.6, "message")):
            d.box(x, 5.2, t(f"c17_r_{name}"), w=3.6, h=0.66, kind=kind(name, "neutral"), fontsize=9, overlap=True)
    names = {"business": ("SellTicket", "RefundTicket"),
             "enterprise": ("CreateCustomer", "HoldSeat", "CalculatePrice", "TakePayment", "IssueTicket"),
             "application": ("SeatMap", "VenueRules", "BankGateway", "Barcode"),
             "infrastructure": ("Authenticate", "WriteAudit", "Monitor")}
    for layer, y, color in _ROWS:
        d.text(0.1, y, t(f"c17_l_{layer}"), ha="left", fontsize=9.5, color=INK, fontweight="bold")
        n = len(names[layer])
        w = 9.6 / n - 0.2
        for i, name in enumerate(names[layer]):
            d.box(2.6 + (i + 0.5) * 9.6 / n, y, name, w=w, h=0.72, kind=kind(name, color), mono=True, fontsize=9)
    d.text(0.1, 5.2, t("c17_l_bus"), ha="left", fontsize=9.5, color=INK, fontweight="bold")
    for x in (5.0, 9.8):
        d.arrow((x, 6.37), (x, 5.77), style="<|-|>")
    for i in range(5):
        x = 2.6 + (i + 0.5) * 1.92
        d.arrow((x, 3.93), (x, 4.63), style="<|-|>")
    d.arrow((12.22, 5.2), (12.8, 5.2), style="-")               # the bus also serves the two lower layers
    d.arrow((12.8, 5.2), (12.8, 0.6), style="-")
    for y in (2.05, 0.6):
        d.arrow((12.8, y), (12.15, y))


def fig_taxonomy():
    d = Diagram(13.2, 7.3, title=t("c17_tax_title"), subtitle=t("c17_tax_sub"))
    _taxonomy(d)
    d.show()


def fig_ripple():
    d = Diagram(13.2, 7.3, title=t("c17_rip_title"), subtitle=t("c17_rip_sub"))
    _taxonomy(d, touched=set(RIPPLE))
    d.show()


def fig_flow():
    s = Sequence([t("c17_client"), t("c17_bus"), "CreateCustomer", "CalculatePrice", "VenueRules"],
                 title=t("c17_flow_title"), subtitle=t("c17_flow_sub"), width=12.4,
                 kinds=["neutral", "dark", "primary", "primary", "blue"], step=0.6)
    s.call(0, 1, "SellTicket").work(1, t("c17_flow_read"))
    s.call(1, 2, "CreateCustomer").reply(2, 1, t("c17_flow_ok")).gap(t("c17_flow_gap"))
    s.call(1, 3, "CalculatePrice").call(3, 1, "VenueRules").call(1, 4, "VenueRules")
    s.reply(4, 1, t("c17_flow_rule")).reply(1, 3, t("c17_flow_rule")).reply(3, 1, t("c17_flow_price"))
    s.reply(1, 0, t("c17_flow_sold"))
    s.show()


def _division_ring(n, cx, cy, rx, ry):
    return [(cx + rx * math.sin(2 * math.pi * i / n), cy + ry * math.cos(2 * math.pi * i / n)) for i in range(n)]


def fig_reuse():
    ds = panels(2, 6.4, 5.6, t("c17_reuse_title"), t("c17_reuse_sub"), [t("c17_reuse_before"), t("c17_reuse_after")])
    for after, d in enumerate(ds):
        spots = _division_ring(6, 3.2, 2.5, 2.35, 1.95)
        center = d.box(3.2, 2.5, t("c17_n_customer"), w=1.7, h=0.9, kind="danger", bold=True) if after else None
        for name, (x, y) in zip(DIVISIONS, spots):
            if after:
                b = d.box(x, y, t(f"c17_d_{name}"), w=1.55, h=0.62, kind="primary", fontsize=9)
                d.arrow(b, center)
            else:
                d.box(x, y, t(f"c17_d_{name}") + "\n+ " + t("c17_n_customer").lower(), w=1.6, h=0.85, kind="primary",
                      fontsize=9)
    show_panels(ds)


def fig_transaction():
    s = Sequence([t("c17_bus"), "HoldSeat", "TakePayment", "IssueTicket"], title=t("c17_tx_title"),
                 subtitle=t("c17_tx_sub"), kinds=["dark", "primary", "primary", "primary"], step=0.62)
    s.call(0, 1, t("c17_tx_hold")).work(1, t("c17_tx_locked"), kind="blue")
    s.call(0, 2, t("c17_tx_pay")).reply(2, 0, t("c17_tx_paid"))
    s.call(0, 3, t("c17_tx_issue")).fail(3, t("c17_tx_silence")).work(0, t("c17_tx_doubt"))
    s.gap(t("c17_tx_gap"))
    s.show()


def fig_accidental():
    ds = panels(3, 4.4, 4.6, t("c17_acc_title"), t("c17_acc_sub"), [t(f"c17_acc_{i}") for i in range(3)])
    contents = (("route",), ("route", "convert"), ("route", "convert", "steps", "rules"))
    for d, inside in zip(ds, contents):
        n = len(inside)
        d.zone(2.2, 2.35, 4.1, 1.5, t("c17_bus"), kind="danger" if n == 4 else "neutral", ls="-", fill=0.8)
        for i, key in enumerate(inside):
            bad = key in ("steps", "rules")
            d.box(2.2 + (i - (n - 1) / 2) * 1.0, 2.15, t(f"c17_acc_{key}"), w=0.92, h=0.62,
                  kind="danger" if bad else "ghost", fontsize=8)
        for x, y, name in ((2.2, 3.75, "backbeat"), (0.8, 0.6, "radio"), (2.2, 0.6, "crm"), (3.6, 0.6, "accounting")):
            b = d.box(x, y, t(f"c17_s_{name}"), w=1.25, h=0.6, kind="primary" if n < 4 else "ghost", fontsize=8.5)
            d.arrow((x, 3.1 if y > 2 else 1.6), b, style="<|-|>")
    show_panels(ds)


def fig_decision():
    d = Diagram(12.8, 6.2, title=t("c17_dec_title"), subtitle=t("c17_dec_sub"))
    d.zone(3.35, 3.1, 6.3, 5.9, t("c17_s_backbeat"), kind="primary", ls="-", fill=0.45, fontsize=10)
    d.zone(10.4, 3.1, 4.5, 5.9, t("c17_group"), kind="neutral", ls="-", fill=0.7, fontsize=10)
    db = d.db(2.2, 1.0, t("database"), w=3.4, h=1.1)
    d.zone(2.3, 3.7, 4.0, 2.6, "", kind="neutral")
    for i, name in enumerate(("catalogue", "seats", "sales", "access", "finance")):
        d.box(1.0 + i * 1.3 if i < 3 else 1.65 + (i - 3) * 1.3, 4.3 if i < 3 else 3.05, t(f"c17_b_{name}"), w=1.18,
              h=0.75, kind="primary", fontsize=8.5)
    d.arrow((2.2, 2.4), (2.2, db.top[1]))
    border = d.box(5.55, 2.95, t("c17_dec_layer"), w=1.5, h=2.0, kind="accent", fontsize=9)
    d.arrow((4.3, 2.95), border, ls="--", style="<|-|>")
    bus = d.box(9.0, 2.95, t("c17_bus"), w=0.95, h=4.0, kind="dark", fontsize=9)
    d.arrow(border, bus, t("c17_dec_messages"), ls="--", style="<|-|>")
    for y, name in ((4.5, "crm"), (2.95, "accounting"), (1.4, "radio")):
        d.arrow((9.5, y), d.box(11.4, y, t(f"c17_s_{name}"), w=2.1, h=0.8, kind="neutral", fontsize=9), style="<|-|>")
    d.show()


def fig_merger():
    """Solution of the kata: which links go through the hub."""
    d = Diagram(12.6, 5.6, title=t("c17_k_title"), subtitle=t("c17_k_sub"))
    hub = d.box(6.3, 2.7, t("c17_k_hub"), w=2.6, h=1.3, kind="dark", fontsize=9.5)
    for x, y, key, kind in ((1.7, 4.5, "crm", "neutral"), (1.7, 2.7, "erp", "neutral"), (1.7, 0.9, "print", "neutral"),
                            (10.9, 4.5, "shop", "primary"), (10.9, 0.9, "stream", "primary")):
        b = d.box(x, y, t(f"c17_k_{key}"), w=3.0, h=0.95, kind=kind, fontsize=9)
        d.arrow(b, hub, ls="--", style="<|-|>", src="right" if x < 6 else "left", dst="left" if x < 6 else "right")
        if key == "shop":
            shop = b
        elif key == "stream":
            d.arrow(shop, b, t("c17_k_direct"), color=PRIMARY[600], lw=2, text_offset=(0.0, 0.1))
    d.show()


#: Colours of the two compared styles, the same in every figure of the chapter.
SOA_COLOR, DOMAIN_COLOR, QUIET = AMBER, PRIMARY[600], NEUTRAL[300]
WARN = RED
