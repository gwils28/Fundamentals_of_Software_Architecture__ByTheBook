"""Chapter 14: Backbeat split into five domain services around one database, and what it changes.

Durations, failure rates, memory sizes and change frequencies are invented for teaching.
"""

import sqlite3
from dataclasses import dataclass

import matplotlib.pyplot as plt
import networkx as nx
import numpy as np

from .backbeat import SERVICE_MS, graph
from .diagrams import Diagram, Sequence
from .i18n import t
from .plotting import AMBER, BLUE, INK, INK2, NEUTRAL, RED, TITLE_FONT, set_style
from .sim import lognormal_times

#: Domain services of Backbeat, and the modules each of them contains.
SERVICES = {"catalogue": ("catalogue", "pricing"), "seats": ("seating",), "sales": ("orders", "payments"),
            "access": ("tickets", "notifications"), "finance": ("settlement", "reporting")}
HOME = {module: service for service, modules in SERVICES.items() for module in modules}
#: The only dependency between services that needs an action, not just data.
CALLS = {("orders", "tickets")}


# ------------------------------------------------------------------ calls or shared data?
def dependency_kinds():
    """Backbeat's twelve dependencies, sorted: inside a service, through the database, by a remote call."""
    out = {"inside": [], "data": [], "call": []}
    for a, b in graph().edges:
        out["inside" if HOME[a] == HOME[b] else "call" if (a, b) in CALLS else "data"].append((a, b))
    return out


def purchase_calls(style):
    """Remote calls made by one purchase: ``fine`` (one service per module, private data) or ``domain``."""
    g = graph()
    reached = nx.descendants(g, "orders") | {"orders"}
    edges = [(a, b) for a, b in g.edges if a in reached]
    return len(edges) if style == "fine" else sum(e in CALLS for e in edges)


def network_time(style, rng, n=20_000, hop_ms=6.0):
    """Time (ms) spent on the network by ``n`` purchases, calls being made one after the other."""
    return lognormal_times(hop_ms, 1.0, (n, purchase_calls(style)), rng).sum(axis=1)


def quanta(needs, asynchronous=()):
    """Groups of services tied by what they share: ``needs`` maps a service to the interfaces, databases and
    services it uses synchronously. Links listed in ``asynchronous`` do not count."""
    g = nx.Graph()
    g.add_nodes_from(needs)
    g.add_edges_from((s, x) for s, used in needs.items() for x in used if (s, x) not in asynchronous)
    return sorted(sorted(n for n in group if n in needs) for group in nx.connected_components(g))


# ------------------------------------------------------------------ transactions, with real databases
class Crash(RuntimeError):
    """The process stops, exactly here."""


SCHEMA = {
    "seats": "CREATE TABLE seats (id INTEGER PRIMARY KEY, sold INTEGER DEFAULT 0)",
    "orders": "CREATE TABLE orders (seat INTEGER)",
    "payments": "CREATE TABLE payments (seat INTEGER)",
}


def _open(tables, seats):
    db = sqlite3.connect(":memory:")
    for name in tables:
        db.execute(SCHEMA[name])
    if "seats" in tables:
        db.executemany("INSERT INTO seats (id) VALUES (?)", ((i,) for i in range(seats)))
    db.commit()
    return db


def buy_in_one_service(db, seat, card_ok, crash):
    """One service, one database: everything is written, or nothing is."""
    with db:                                                 # COMMIT at the end, ROLLBACK on any exception
        db.execute("UPDATE seats SET sold = 1 WHERE id = ?", (seat,))
        crash()
        db.execute("INSERT INTO orders VALUES (?)", (seat,))
        crash()
        if not card_ok:
            raise ValueError("card refused")
        db.execute("INSERT INTO payments VALUES (?)", (seat,))


def buy_across_services(seats, orders, payments, seat, card_ok, crash):
    """Three services, three databases: each step is final, undoing it takes another step."""
    with seats:
        seats.execute("UPDATE seats SET sold = 1 WHERE id = ?", (seat,))
    crash()
    with orders:
        orders.execute("INSERT INTO orders VALUES (?)", (seat,))
    crash()
    if card_ok:
        with payments:
            payments.execute("INSERT INTO payments VALUES (?)", (seat,))
        return
    with orders:                                             # compensating updates
        orders.execute("DELETE FROM orders WHERE seat = ?", (seat,))
    crash()
    with seats:
        seats.execute("UPDATE seats SET sold = 0 WHERE id = ?", (seat,))
    raise ValueError("card refused")


def ghost_seats(style, crash_rate, rng, purchases=5000, refused=0.05):
    """Run ``purchases`` and count the seats marked as sold that nobody paid for."""
    def crash():
        if rng.random() < crash_rate:
            raise Crash

    if style == "one":
        stores = [_open(SCHEMA, purchases)] * 3
    else:
        stores = [_open([name], purchases) for name in SCHEMA]
    for seat in range(purchases):
        try:
            if style == "one":
                buy_in_one_service(stores[0], seat, rng.random() >= refused, crash)
            else:
                buy_across_services(*stores, seat, rng.random() >= refused, crash)
        except (Crash, ValueError):
            pass
    sold = {row[0] for row in stores[0].execute("SELECT id FROM seats WHERE sold = 1")}
    paid = {row[0] for row in stores[2].execute("SELECT seat FROM payments")}
    for db in set(stores):
        db.close()
    return len(sold - paid)


# ------------------------------------------------------------------ shared libraries of the schema
#: Which logical part of the schema each service uses.
USES = {
    "catalogue": {"common", "catalogue"},
    "seats": {"common", "catalogue", "seats"},
    "sales": {"common", "catalogue", "seats", "orders"},
    "access": {"common", "orders", "tickets"},
    "finance": {"common", "orders", "finance"},
}
#: Share of the schema changes that fall in each part.
CHANGES = {"common": 0.05, "catalogue": 0.30, "seats": 0.10, "orders": 0.25, "tickets": 0.10, "finance": 0.20}


def redeployed(part, uses=USES, single_library=False):
    """Services to rebuild and redeploy when a table of ``part`` changes."""
    return [s for s, parts in uses.items() if single_library or part in parts]


def redeployment_history(rng, changes=100, uses=USES, frequency=CHANGES):
    """Cumulative redeployments over ``changes`` random schema changes: ``(single library, one per part)``."""
    drawn = rng.choice(list(frequency), size=changes, p=list(frequency.values()))
    return (np.cumsum([len(redeployed(p, uses, True)) for p in drawn]),
            np.cumsum([len(redeployed(p, uses)) for p in drawn]))


# ------------------------------------------------------------------ availability
#: What each activity needs. In the monolith, every activity needs the whole application.
FLOWS = {"browse": ("catalogue",), "buy": ("sales", "access"), "scan": ("access",), "settle": ("finance",)}
MODULE_MTBF_H, MODULE_REPAIR_H = 45 * 24, 1.0      #: a module brings its process down every 45 days, for 1 hour
DB_MTBF_H, DB_REPAIR_H = 365 * 24, 3.0             #: the database stops once a year, for 3 hours


def _down(mtbf, repair, hours, step, rng):
    """Boolean timeline: True when the component is down."""
    out = np.zeros(int(hours / step), bool)
    now = rng.exponential(mtbf)
    while now < hours:
        length = rng.exponential(repair)
        out[int(now / step):int((now + length) / step) + 1] = True
        now += length + rng.exponential(mtbf)
    return out


def downtime_hours(rng, years=25, step=0.02):
    """Hours of downtime per year: ``{variant: {flow: hours}}``. ``all`` counts the hours when every flow is down."""
    hours = years * 365 * 24
    modules = {m: _down(MODULE_MTBF_H, MODULE_REPAIR_H, hours, step, rng) for m in SERVICE_MS}
    db, second = (_down(DB_MTBF_H, DB_REPAIR_H, hours, step, rng) for _ in range(2))
    services = {s: np.logical_or.reduce([modules[m] for m in ms]) for s, ms in SERVICES.items()}
    everything = np.logical_or.reduce(list(modules.values()))
    down_by = {"monolith": {}, "shared": {}, "two": {}}
    for flow, needs in FLOWS.items():
        own = np.logical_or.reduce([services[s] for s in needs])
        store = second if flow == "settle" else db           # finance gets its own database in variant "two"
        for variant, down in (("monolith", everything | db), ("shared", own | db), ("two", own | store)):
            down_by[variant][flow] = down
    for flows in down_by.values():
        flows["all"] = np.logical_and.reduce(list(flows.values()))
    return {v: {f: float(d.sum() * step / years) for f, d in flows.items()} for v, flows in down_by.items()}


# ------------------------------------------------------------------ capacity
#: Share of the requests that reach each module when a sale opens.
TRAFFIC = {"catalogue": 0.85, "pricing": 0.85, "seating": 0.10, "orders": 0.05, "payments": 0.05, "tickets": 0.05,
           "notifications": 0.05, "settlement": 0.0, "reporting": 0.0}
WORKERS, TARGET_LOAD, BASE_MB, MODULE_MB = 4, 0.7, 200, 100


def units_of(style):
    """Deployment units of a style, as lists of modules."""
    if style == "monolith":
        return [list(SERVICE_MS)]
    return [list(ms) for ms in SERVICES.values()] if style == "domain" else [[m] for m in SERVICE_MS]


def capacity(style, rps):
    """``(instances, memory in GB)`` needed to serve ``rps`` requests per second."""
    instances = memory = 0
    for unit in units_of(style):
        busy = sum(rps * TRAFFIC[m] * SERVICE_MS[m] / 1000 for m in unit)
        n = max(1, int(np.ceil(busy / TARGET_LOAD / WORKERS)))
        instances += n
        memory += n * (BASE_MB + MODULE_MB * len(unit))
    return instances, memory / 1000


# ------------------------------------------------------------------ governance
def change_log(rng, changes=160):
    """Services touched by each delivered feature. The border between seats and sales is badly placed."""
    names, out = list(SERVICES), []
    for _ in range(changes):
        first = rng.choice(names, p=[0.25, 0.2, 0.25, 0.12, 0.18])
        touched = {str(first)}
        if first in ("seats", "sales") and rng.random() < 0.45:
            touched |= {"seats", "sales"}
        if rng.random() < 0.06:
            touched.add(str(rng.choice(names)))
        out.append(touched)
    return out


def cochange(log):
    """For each pair: features touching both services, divided by features touching at least one of them."""
    names = list(SERVICES)
    m = np.full((len(names), len(names)), np.nan)
    for i, a in enumerate(names):
        for j in range(i):
            b = names[j]
            both = sum(a in s and b in s for s in log)
            m[i, j] = both / max(1, sum(a in s or b in s for s in log))
    return m


@dataclass(frozen=True)
class Call:
    """One line of the access logs."""

    caller: str
    callee: str


ACCESS_LOG = ([Call("ui", s) for s in SERVICES for _ in range(40)] + [Call("sales", "access")] * 25
              + [Call("finance", "sales")] * 3)


def forbidden_calls(log, allowed=(("sales", "access"),)):
    """Calls between domain services that nobody has approved: ``{(caller, callee): count}``."""
    out = {}
    for c in log:
        if c.caller in SERVICES and (c.caller, c.callee) not in allowed:
            out[c.caller, c.callee] = out.get((c.caller, c.callee), 0) + 1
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


def _service_row(d, y, xs, w, h=0.7, fontsize=9, kinds=None):
    return {s: d.box(x, y, t(f"c14_s_{s}"), w=w, h=h, kind=(kinds or {}).get(s, "primary"), fontsize=fontsize)
            for s, x in zip(SERVICES, xs)}


def fig_topology():
    d = Diagram(12.6, 6.6, title=t("c14_topo_title"), subtitle=t("c14_topo_sub"))
    ui = d.box(6.3, 5.9, t("c14_ui"), w=11.4, h=0.7, kind="neutral", bold=True)
    db = d.db(6.3, 0.75, t("c14_shared_db"), w=11.4, h=1.1)
    for i, (service, modules) in enumerate(SERVICES.items()):
        x = 1.6 + 2.35 * i
        d.zone(x, 3.3, 2.15, 2.7, t(f"c14_s_{service}"), kind="primary", ls="-", fill=0.7, fontsize=10)
        for j, module in enumerate(modules):
            d.box(x, 3.55 - 0.9 * j, t(f"bb_{module}"), w=1.8, h=0.65, kind="ghost", fontsize=9)
        d.arrow((x, ui.bottom[1]), (x, 4.65))
        d.arrow((x, 1.95), (x, db.top[1]))
    d.show()


def fig_dependencies():
    ds = panels(2, 6.6, 6.0, t("c14_dep_title"), t("c14_dep_sub"), [t("c14_dep_fine"), t("c14_dep_domain")])
    d, kinds = ds[0], dependency_kinds()
    places = {"reporting": (1.5, 4.9), "settlement": (5.5, 4.9), "orders": (2.9, 3.5), "tickets": (0.72, 2.1),
              "seating": (2.1, 2.1), "pricing": (3.7, 2.1), "payments": (5.5, 2.1), "catalogue": (2.9, 0.7),
              "notifications": (0.72, 0.7)}
    boxes = {m: d.box(*p, t(f"bb_{m}"), w=1.25, h=0.62, kind="primary", fontsize=8.5) for m, p in places.items()}
    for a, b in graph().edges:
        d.arrow(boxes[a], boxes[b], color=AMBER)
    d = ds[1]
    row = _service_row(d, 3.9, [0.72 + 1.29 * i for i in range(5)], 1.17, h=0.8, fontsize=8.5)
    db = d.db(3.3, 1.2, t("c14_shared_db"), w=6.2, h=1.1)
    for a, b in {(HOME[a], HOME[b]) for a, b in kinds["call"]}:
        d.arrow(row[a].top, row[b].top, color=AMBER, lw=2, curve=-0.6)
    for box in row.values():
        d.arrow(box, (box.x, db.top[1]), color=BLUE)
    show_panels(ds)


def fig_inside():
    ds = panels(2, 6.4, 5.2, t("c14_in_title"), t("c14_in_sub"), [t("c14_in_layers"), t("c14_in_domains")])
    for d in ds:
        d.zone(3.2, 2.35, 5.9, 4.3, t("c14_in_service"), kind="primary", ls="-", fill=0.4)
        d.box(3.2, 3.55, t("c14_in_facade"), w=5.2, h=0.7, kind="dark")
    d = ds[0]
    a = d.box(3.2, 2.3, t("c14_in_business"), w=5.2, h=0.75, kind="primary")
    b = d.box(3.2, 1.0, t("c14_in_persistence"), w=5.2, h=0.75, kind="primary")
    d.arrow((3.2, 3.2), a)
    d.arrow(a, b)
    d = ds[1]
    for x, name in ((1.8, "orders"), (4.6, "payments")):
        d.zone(x, 1.6, 2.5, 2.1, t(f"bb_{name}"), kind="neutral", ls="-", fill=0.9)
        a = d.box(x, 1.75, t("c14_in_rules"), w=2.0, h=0.5, kind="ghost", fontsize=8.5)
        b = d.box(x, 0.95, t("c14_in_data"), w=2.0, h=0.5, kind="ghost", fontsize=8.5)
        d.arrow((x, 3.2), (x, 2.65))
        d.arrow(a, b)
    show_panels(ds)


def fig_rollback():
    s = Sequence([t("customer"), t("c14_s_sales"), t("database"), t("c14_bank")], title=t("c14_acid_title"),
                 subtitle=t("c14_acid_sub"), kinds=["neutral", "primary", "blue", "neutral"], step=0.56)
    s.call(0, 1, t("c14_buy")).call(1, 2, "BEGIN").call(1, 2, t("c14_sql_seat")).call(1, 2, t("c14_sql_order"))
    s.call(1, 3, t("c14_charge")).reply(3, 1, t("c14_refused"), color=RED).call(1, 2, "ROLLBACK")
    s.work(2, t("c14_nothing"), kind="blue").reply(1, 0, t("c14_say_refused"))
    s.show()


def fig_compensation():
    s = Sequence([t("customer"), t("bb_orders"), t("bb_seating"), t("bb_payments")], title=t("c14_saga_title"),
                 subtitle=t("c14_saga_sub"), kinds=["neutral", "primary", "primary", "primary"], step=0.56)
    s.call(0, 1, t("c14_buy")).call(1, 2, t("c14_take_seat")).work(2, "COMMIT", kind="blue")
    s.work(1, "INSERT, COMMIT", kind="blue").call(1, 3, t("c14_charge")).reply(3, 1, t("c14_refused"), color=RED)
    s.work(1, t("c14_undo_order")).call(1, 2, t("c14_undo_seat"), color=AMBER).work(2, "COMMIT", kind="blue")
    s.reply(1, 0, t("c14_say_refused"))
    s.show()


def fig_interfaces():
    ds = panels(3, 4.4, 4.8, t("c14_uiv_title"), t("c14_uiv_sub"), [t(f"c14_uiv_{i}") for i in range(3)])
    xs = [0.52 + 0.84 * i for i in range(5)]
    groups = [[(2.2, 4.1, "all")], [(1.36, 2.42, "public"), (3.04, 0.74, "gates"), (3.88, 0.74, "office")],
              [(x, 0.76, None) for x in xs]]
    for d, tops in zip(ds, groups):
        for x, w, key in tops:
            d.box(x, 3.7, t(f"c14_uiv_{key}") if key else t("c14_uiv_one"), w=w, h=0.8, kind="accent", fontsize=8.5)
        for x, service in zip(xs, SERVICES):
            b = d.box(x, 2.1, t(f"c14_short_{service}"), w=0.76, h=0.75, kind="primary", fontsize=8)
            d.arrow((x, 3.3), b)
            d.arrow(b, (x, 1.12))
        d.db(2.2, 0.62, t("database"), w=4.1, h=0.95)
    show_panels(ds)


def fig_gateway():
    ds = panels(2, 6.4, 5.4, t("c14_gw_title"), t("c14_gw_sub"), [t("c14_gw_without"), t("c14_gw_with")])
    for i, d in enumerate(ds):
        clients = [d.box(x, 4.3, t(f"c14_gw_c{j}"), w=1.8, h=0.65, kind="neutral", fontsize=9)
                   for j, x in enumerate((1.1, 3.2, 5.3))]
        if i:
            gw = d.box(3.2, 2.75, t("c14_gw_box"), w=5.9, h=0.95, kind="accent", fontsize=9.5)
        for x, service in zip([0.75 + 1.225 * k for k in range(5)], SERVICES):
            text = t(f"c14_short_{service}") + ("" if i else "\n" + t("c14_gw_auth"))
            b = d.box(x, 0.8, text, w=1.1, h=0.95, kind="primary", fontsize=8.5)
            if i:
                d.arrow((x, gw.bottom[1]), b)
            else:
                for c in clients:
                    d.arrow(c.bottom, b.top, lw=0.9)
        if i:
            for c in clients:
                d.arrow(c, (c.x, gw.top[1]))
    show_panels(ds)


def fig_databases():
    ds = panels(3, 4.4, 4.0, t("c14_db_title"), t("c14_db_sub"), [t(f"c14_db_{i}") for i in range(3)])
    xs = [0.52 + 0.84 * i for i in range(5)]
    stores = [[(2.2, 4.1, "shared")], [(1.36, 2.42, "sales"), (3.46, 1.58, "after")], [(x, 0.74, None) for x in xs]]
    for d, bases in zip(ds, stores):
        for x, service in zip(xs, SERVICES):
            d.arrow(d.box(x, 2.8, t(f"c14_short_{service}"), w=0.76, h=0.75, kind="primary", fontsize=8), (x, 1.42))
        for x, w, key in bases:
            d.db(x, 0.85, t(f"c14_db_{key}") if key else " ", w=w, h=1.05, fontsize=8.5)
    d = ds[2]
    for a, b in ((2, 0), (2, 1), (4, 2)):
        d.arrow((xs[a], 3.18), (xs[b], 3.18), color=AMBER, curve=0.35 if a > b else -0.35)
    show_panels(ds)


def fig_libraries():
    ds = panels(2, 6.6, 5.2, t("c14_lib_title"), t("c14_lib_sub"), [t("c14_lib_one"), t("c14_lib_many")])
    changed = "seats"
    for many, d in enumerate(ds):
        hit = redeployed(changed, single_library=not many)
        row = _service_row(d, 4.1, [0.72 + 1.29 * i for i in range(5)], 1.17, h=0.7, fontsize=8.5,
                           kinds={s: "danger" for s in hit})
        parts = list(CHANGES)
        xs = {p: 0.62 + 1.072 * i for i, p in enumerate(parts)}
        if many:
            libs = {p: d.box(xs[p], 2.05, t(f"c14_part_{p}"), w=0.98, h=0.6, fontsize=8,
                             kind="danger" if p == changed else "neutral") for p in parts}
            for s, used in USES.items():
                for p in used:
                    red = p == changed
                    d.arrow(row[s].bottom, libs[p].top, color=RED if red else NEUTRAL[300], lw=2 if red else 0.9)
        else:
            lib = d.box(3.3, 2.05, t("c14_lib_all"), w=6.3, h=0.6, kind="danger")
            for b in row.values():
                d.arrow(b, (b.x, lib.top[1]), color=RED, lw=2)
        for p in parts:
            d.box(xs[p], 0.62, t(f"c14_part_{p}"), w=0.98, h=0.6, fontsize=8, kind="danger" if p == changed else "blue")
            d.ax.plot([xs[p]] * 2, [0.92, 1.75], color=RED if p == changed else NEUTRAL[300], lw=1.2, zorder=1)
    show_panels(ds)


def fig_quanta():
    d = Diagram(12.6, 6.4, title=t("c14_q_title"), subtitle=t("c14_q_sub"))
    d.zone(3.9, 3.15, 7.3, 6.0, t("c14_q_public"), kind="primary", ls="--", fill=0.45, fontsize=10)
    d.zone(10.3, 3.15, 4.3, 6.0, t("c14_q_office"), kind="blue", ls="--", fill=0.45, fontsize=10)
    ui = d.box(3.9, 4.85, t("c14_q_ui_public"), w=6.6, h=0.7, kind="neutral")
    db = d.db(3.9, 0.95, t("c14_q_db_public"), w=6.6, h=1.1, kind="primary")
    for x, service in zip((1.35, 3.05, 4.75, 6.45), SERVICES):
        b = d.box(x, 2.95, t(f"c14_s_{service}"), w=1.5, h=0.85, kind="primary", fontsize=9)
        d.arrow((x, ui.bottom[1]), b)
        d.arrow(b, (x, db.top[1]))
    ui2 = d.box(10.3, 4.85, t("c14_q_ui_office"), w=3.4, h=0.7, kind="neutral")
    fin = d.box(10.3, 2.95, t("c14_s_finance"), w=2.2, h=0.85, kind="blue")
    db2 = d.db(10.3, 0.95, t("c14_q_db_office"), w=3.0, h=1.1)
    d.arrow(ui2, fin)
    d.arrow(fin, db2)
    d.arrow(db, db2, t("c14_q_copy"), ls="--", text_offset=(-0.15, 0.12))
    d.show()


def fig_path():
    ds = panels(3, 4.4, 4.6, t("c14_path_title"), t("c14_path_sub"), [t(f"c14_path_{i}") for i in range(3)])
    xs = [0.52 + 0.84 * i for i in range(5)]
    d = ds[0]
    d.zone(2.2, 2.55, 4.2, 2.6, t("c14_path_mono"), kind="neutral", ls="-", fill=0.9)
    for x, service in zip(xs, SERVICES):
        d.box(x, 2.3, t(f"c14_short_{service}"), w=0.72, h=1.3, kind="ghost", fontsize=7.5)
    d.arrow((2.2, 1.25), (2.2, 0.98))
    d = ds[1]
    for x, service in zip(xs, SERVICES):
        d.arrow(d.box(x, 2.3, t(f"c14_short_{service}"), w=0.72, h=1.3, kind="primary", fontsize=7.5), (x, 0.98))
    d = ds[2]
    for x, service in zip(xs, SERVICES):
        if service == "access":
            for y in (3.35, 2.3, 1.25):
                d.box(x, y, t("c14_path_micro"), w=0.74, h=0.85, kind="accent", fontsize=7.5)
            continue
        d.arrow(d.box(x, 2.3, t(f"c14_short_{service}"), w=0.72, h=1.3, kind="primary", fontsize=7.5),
                (x, 0.98))
    for i, d in enumerate(ds):
        if i < 2:
            d.db(2.2, 0.5, t("database"), w=4.1, h=0.9)
        else:
            d.db(1.36, 0.5, t("database"), w=2.4, h=0.9)
            d.db(3.88, 0.5, " ", w=0.72, h=0.9)
    show_panels(ds)


def fig_kata():
    """A solution of the kata: a shop that rents and repairs instruments."""
    d = Diagram(12.6, 6.4, title=t("c14_k_title"), subtitle=t("c14_k_sub"))
    d.zone(3.65, 3.15, 6.9, 6.0, t("c14_k_q1"), kind="primary", fill=0.45, fontsize=10)
    d.zone(10.0, 3.15, 4.9, 6.0, t("c14_k_q2"), kind="blue", fill=0.45, fontsize=10)
    for (x, w, key), kind in (((3.65, 6.2, "shop"), "neutral"), ((8.85, 2.1, "bench"), "neutral"),
                              ((11.15, 2.1, "office"), "neutral")):
        d.box(x, 4.85, t(f"c14_k_ui_{key}"), w=w, h=0.7, kind=kind, fontsize=9)
    for x, key, kind in ((1.55, "stock", "primary"), (3.65, "rental", "primary"), (5.75, "customers", "primary"),
                         (8.85, "repair", "blue"), (11.15, "billing", "blue")):
        b = d.box(x, 2.95, t(f"c14_k_{key}"), w=1.95, h=0.95, kind=kind, fontsize=9)
        d.arrow((x, 4.5), b)
        d.arrow(b, (x, 1.5))
    a = d.db(3.65, 0.95, t("c14_k_db1"), w=6.2, h=1.1, kind="primary")
    b = d.db(10.0, 0.95, t("c14_k_db2"), w=4.4, h=1.1)
    d.arrow(a, b, ls="--")
    d.show()
