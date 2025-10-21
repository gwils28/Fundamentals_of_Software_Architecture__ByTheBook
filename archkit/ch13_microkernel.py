"""Chapter 13: a small plug-in core for Backbeat's venues, and the experiments built on it.

Venue rules, durations and costs are invented for teaching. Prices are integers, in cents.
"""

import ast
import inspect
from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable

import matplotlib.pyplot as plt
import numpy as np

from .diagrams import Diagram, Sequence
from .i18n import t
from .metrics import cyclomatic_complexity, imports_graph
from .plotting import INK, INK2, PRIMARY, RED, TITLE_FONT, set_style
from .sim import fifo_queue, lognormal_times, poisson_arrivals


# ------------------------------------------------------------------ version 1: every rule in the core
def quote_in_core(venue, price, zone="floor", youth=False, nights=1):
    """Price of a ticket, taxes included, with the rules of every venue in one function."""
    if venue == "blue_cellar":
        if youth:
            price = price * 80 // 100
        return price + price * 55 // 1000
    elif venue == "harbour_hall":
        if zone == "front":
            price += 600
        elif zone == "balcony":
            price -= 400
        return price + price * 55 // 1000
    elif venue == "abbey":
        if zone == "pillar":
            price = price * 70 // 100
        return price + 100
    elif venue == "riverside":
        price = price * nights
        if nights > 1:
            price = price * 90 // 100
        return price + 150 * nights
    elif venue == "old_tannery":
        if youth and price > 2000:
            price = 2000
        return price + price * 20 // 1000
    elif venue == "city_arena":
        if zone == "front":
            price += 1500
        elif zone == "balcony" and not youth:
            price -= 500
        if price > 5000:
            price += price * 10 // 1000
        return price + price * 55 // 1000
    raise LookupError(venue)


VENUES = ("blue_cellar", "harbour_hall", "abbey", "riverside", "old_tannery", "city_arena")


def complexity_with_first_branches(k):
    """Cyclomatic complexity of ``quote_in_core`` when it only knows its ``k`` first venues."""
    tree = ast.parse(inspect.getsource(quote_in_core))
    node = next(n for n in tree.body[0].body if isinstance(n, ast.If))
    for _ in range(k - 1):
        node = node.orelse[0]
    node.orelse = []
    return cyclomatic_complexity(ast.unparse(tree))["quote_in_core"]


# ------------------------------------------------------------------ version 2: a contract, a registry, a core
@dataclass(frozen=True)
class Request:
    """What the core sends to a plug-in: everything it needs, nothing about the database."""

    venue: str
    price: int
    zone: str = "floor"
    youth: bool = False
    nights: int = 1


@dataclass(frozen=True)
class Quote:
    """What a plug-in answers: labelled amounts. The core adds them up without interpreting them."""

    lines: tuple

    @property
    def total(self):
        return sum(amount for _, amount in self.lines)


@runtime_checkable
class VenuePlugin(Protocol):
    """Contract between the core and a venue."""

    api: str

    def quote(self, request: Request) -> Quote: ...

    def gate_code(self, ticket: int) -> str: ...


class PluginError(RuntimeError):
    """A plug-in is missing, does not respect the contract, or failed."""


class Registry:
    """Which plug-ins exist, and how to reach them."""

    def __init__(self, api="1"):
        self.api = api
        self._entries = {}

    def register(self, key, plugin):
        """Accept a plug-in if it has the methods of the contract and the right contract version."""
        if not isinstance(plugin, VenuePlugin):
            raise PluginError(f"{key}: the contract is not implemented")
        if plugin.api.split(".")[0] != self.api:
            raise PluginError(f"{key}: contract {plugin.api}, the core speaks {self.api}")
        self._entries[key] = plugin

    def unregister(self, key):
        self._entries.pop(key, None)

    def find(self, key):
        if key not in self._entries:
            raise PluginError(f"{key}: no plug-in registered")
        return self._entries[key]

    def __iter__(self):
        return iter(self._entries.items())


@dataclass
class Kernel:
    """The core: the ordinary course of a sale, and nothing that depends on the venue."""

    registry: Registry = field(default_factory=Registry)
    sales: list = field(default_factory=list)

    def sell(self, request):
        plugin = self.registry.find(request.venue)
        try:
            quote = plugin.quote(request)
            code = plugin.gate_code(len(self.sales) + 1)
        except Exception as error:
            raise PluginError(f"{request.venue}: {error!r}") from error
        self.sales.append((request.venue, quote.total, code))
        return quote, code


# ------------------------------------------------------------------ the plug-ins
class BlueCellar:
    api = "1.0"

    def quote(self, r):
        price = r.price * 80 // 100 if r.youth else r.price
        return Quote((("ticket", price), ("tax", price * 55 // 1000)))

    def gate_code(self, ticket):
        return f"BC-{ticket:06d}"


class HarbourHall:
    api = "1.0"

    def quote(self, r):
        price = r.price
        if r.zone == "front":
            price += 600
        elif r.zone == "balcony":
            price -= 400
        return Quote((("ticket", price), ("tax", price * 55 // 1000)))

    def gate_code(self, ticket):
        return f"HH{ticket:08d}"


class Abbey:
    api = "1.0"

    def quote(self, r):
        price = r.price * 70 // 100 if r.zone == "pillar" else r.price
        return Quote((("ticket", price), ("heritage", 100)))

    def gate_code(self, ticket):
        return f"ABBEY/{ticket}"


class Riverside:
    api = "1.1"

    def quote(self, r):
        price = r.price * r.nights
        if r.nights > 1:
            price = price * 90 // 100
        return Quote((("pass", price), ("river_levy", 150 * r.nights)))

    def gate_code(self, ticket):
        return f"RS:{ticket:05d}:{ticket % 97:02d}"


class OldTannery:
    api = "1.0"

    def quote(self, r):
        price = 2000 if r.youth and r.price > 2000 else r.price
        return Quote((("ticket", price), ("tax", price * 20 // 1000)))

    def gate_code(self, ticket):
        return f"T{ticket:07d}"


class CityArena:
    api = "1.0"

    def quote(self, r):
        price = r.price
        if r.zone == "front":
            price += 1500
        elif r.zone == "balcony" and not r.youth:
            price -= 500
        if price > 5000:
            price += price * 10 // 1000
        return Quote((("ticket", price), ("tax", price * 55 // 1000)))

    def gate_code(self, ticket):
        return f"ARENA-{ticket:09d}"


PLUGINS = dict(zip(VENUES, (BlueCellar, HarbourHall, Abbey, Riverside, OldTannery, CityArena)))


def new_kernel(venues=VENUES):
    kernel = Kernel()
    for venue in venues:
        kernel.registry.register(venue, PLUGINS[venue]())
    return kernel


def complexity_by_unit():
    """Complexity of the core (``Kernel.sell``) and of the ``quote`` method of each plug-in."""
    out = {"core": cyclomatic_complexity(inspect.getsource(Kernel))["sell"]}
    for venue, cls in PLUGINS.items():
        out[venue] = cyclomatic_complexity(inspect.getsource(cls))["quote"]
    return out


# ------------------------------------------------------------------ third party
class VendorTurnstile:
    """Library of an equipment maker: other names, euros as text, status codes. Backbeat cannot change it."""

    def computeFare(self, payload):
        net = float(payload["fare_eur"]) + 1.20
        return {"status": "OK", "fare": f"{net:.2f}"}

    def issueBadge(self, serial):
        return ["OK", serial[::-1]]


class VendorAdapter:
    """Makes the vendor library look like any other venue plug-in."""

    api = "1.0"

    def __init__(self, vendor):
        self._vendor = vendor

    def quote(self, r):
        answer = self._vendor.computeFare({"fare_eur": f"{r.price / 100:.2f}"})
        if answer["status"] != "OK":
            raise PluginError(f"vendor status {answer['status']}")
        total = round(float(answer["fare"]) * 100)
        return Quote((("ticket", r.price), ("equipment", total - r.price)))

    def gate_code(self, ticket):
        status, badge = self._vendor.issueBadge(f"{ticket:06d}")
        if status != "OK":
            raise PluginError(f"vendor status {status}")
        return badge


# ------------------------------------------------------------------ governance
PROBES = [Request("any", price, zone, youth, nights) for price in (0, 1500, 6000)
          for zone in ("floor", "front", "balcony", "pillar", "unknown") for youth in (False, True)
          for nights in (1, 3)]


class BetaVenue:
    """A plug-in in progress: it forgets that a discount can exceed the price, and draws random codes."""

    api = "1.0"

    def quote(self, r):
        return Quote((("ticket", r.price - 500), ("tax", 0)))

    def gate_code(self, ticket):
        return f"X{np.random.default_rng().integers(10**9)}"


def contract_report(plugin):
    """Contract tests, the same for every plug-in: ``{check: bool}``."""
    quotes = [plugin.quote(r) for r in PROBES]
    codes = [plugin.gate_code(i) for i in range(200)]
    return {
        "integer": all(isinstance(a, int) for q in quotes for _, a in q.lines),
        "positive": all(q.total >= 0 for q in quotes),
        "repeatable": quotes == [plugin.quote(r) for r in PROBES]
        and codes == [plugin.gate_code(i) for i in range(200)],
        "unique": len(set(codes)) == len(codes),
    }


#: A miniature code base, with two shortcuts that the rules forbid.
SOURCES = {
    "core.contract": "",
    "core.registry": "from core.contract import VenuePlugin",
    "core.sales": "from core.registry import Registry\nfrom plugins.city_arena import ARENA_FEES",
    "plugins.blue_cellar": "from core.contract import Quote",
    "plugins.abbey": "from core.contract import Quote",
    "plugins.riverside": "from core.contract import Quote\nfrom plugins.abbey import heritage_levy",
    "plugins.city_arena": "from core.contract import Quote",
}


def structure_violations(sources):
    """Fitness function: ``(rule, importer, imported)`` for each forbidden import."""
    out = []
    for a, b in sorted(imports_graph(sources).edges):
        if b.startswith("plugins."):
            out.append(("plugin_to_plugin" if a.startswith("plugins.") else "core_to_plugin", a, b))
        elif a.startswith("plugins.") and b != "core.contract":
            out.append(("beyond_contract", a, b))
    return out


def commit_history(rng, months=18, drift_at=9):
    """Commits per month touching the core and the plug-ins. From ``drift_at``, venue rules leak in the core."""
    month = np.arange(months)
    core = rng.poisson(np.where(month < drift_at, 2.0, 2.0 + 1.3 * (month - drift_at + 1)))
    return core, rng.poisson(16, months)


def core_share(core, plugins, window=3):
    """Share of the commits that touch the core, over a sliding window of months."""
    kernel = np.ones(window)
    c, p = np.convolve(core, kernel, "valid"), np.convolve(plugins, kernel, "valid")
    return np.concatenate([np.full(window - 1, np.nan), c / (c + p)])


# ------------------------------------------------------------------ experiments
CORE_MS = 40.0          #: work of the core for one sale
LINKS = {"local": 0.05, "same_cloud": 2.0, "over_internet": 25.0}   #: mean duration of one plug-in call, in ms


def sale_latency(calls, link, rng, n=20_000):
    """Durations (ms) of ``n`` sales that call a plug-in ``calls`` times, one after the other."""
    core = lognormal_times(CORE_MS, 0.3, n, rng)
    return core + lognormal_times(LINKS[link], 1.0, (n, calls), rng).sum(axis=1)


def remote_throughput(plugin_servers, rng, rps=300, duration=60.0, core_workers=4, core_s=0.025, plugin_s=0.040):
    """Sales finished per second when each sale goes through the core, then through a remote plug-in."""
    arrivals = poisson_arrivals(rps, duration, rng)
    core = fifo_queue(arrivals, rng.exponential(core_s, len(arrivals)), core_workers)
    order = np.sort(core.finish)
    plugin = fifo_queue(order, rng.exponential(plugin_s, len(order)), plugin_servers)
    return float((plugin.finish <= duration).sum() / duration)


#: Days of work: write a change, test one venue, adapt one plug-in when the contract changes.
WRITE, TEST, ADAPT = 1.0, 0.25, 0.5
CONTRACT_SHARE = 0.5    #: share of the core changes that also change the contract


def change_cost(core_part, venues, rng, changes=2000):
    """Mean cost in days of a change: ``(plug-ins, everything in one function)``."""
    in_core = rng.random(changes) < core_part
    contract = in_core & (rng.random(changes) < CONTRACT_SHARE)
    plug = WRITE + np.where(in_core, TEST * venues, TEST) + np.where(contract, ADAPT * venues, 0)
    return float(plug.mean()), WRITE + TEST * venues


def tipping_core_part(venues):
    """Share of core changes above which the plug-ins cost more than the single function."""
    return TEST * (venues - 1) / (TEST * (venues - 1) + CONTRACT_SHARE * ADAPT * venues)


def common_version_share(plugins, rng, versions=10, window=4, trials=4000):
    """Probability that ``plugins`` plug-ins, each compatible with ``window`` consecutive versions of the same
    library, have at least one version in common."""
    first = rng.integers(0, versions - window + 1, (trials, plugins))
    return float((first.max(axis=1) < first.min(axis=1) + window).mean())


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


def fig_topology():
    d = Diagram(12, 6.2, title=t("c13_topo_title"), subtitle=t("c13_topo_sub"))
    d.zone(6, 3.1, 6.4, 1.7, t("c13_core"), kind="primary", ls="-", fill=0.9, fontsize=10)
    d.box(4.35, 2.95, t("c13_happy_path"), w=2.7, h=0.95, kind="dark")
    d.box(7.5, 2.95, t("c13_registry"), w=3.0, h=0.95, kind="neutral")
    who = d.person(0.9, 3.1, t("customer"))
    d.arrow(who, (2.8, 3.1))
    for i, venue in enumerate(VENUES):
        x, up = 2.4 + 3.6 * (i % 3), i < 3
        y = 5.3 if up else 0.9
        b = d.box(x, y, t(f"c13_v_{venue}") + "\n" + t(f"c13_rule_{venue}"), w=3.2, h=1.05, kind="accent")
        cx = 6 + (x - 6) * 0.72
        d.arrow((cx, 3.95 if up else 2.25), b.bottom if up else b.top)
    d.show()


def fig_sale():
    s = Sequence([t("customer"), t("c13_core"), t("c13_registry_short"), t("c13_plugin_abbey")],
                 title=t("c13_seq_title"), subtitle=t("c13_seq_sub"), kinds=["neutral", "primary", "neutral", "accent"])
    s.call(0, 1, t("c13_seq_buy")).call(1, 2, t("c13_seq_find")).reply(2, 1, t("c13_seq_ref"))
    s.call(1, 3, "quote(request)").work(3, t("c13_seq_rules")).reply(3, 1, t("c13_seq_lines"))
    s.call(1, 3, "gate_code(42)").reply(3, 1, "ABBEY/42")
    s.work(1, t("c13_seq_save"), kind="primary").reply(1, 0, t("c13_seq_ticket"))
    s.show()


def fig_core_variants():
    ds = panels(3, 4.4, 4.7, t("c13_var_title"), t("c13_var_sub"), [t(f"c13_var_{i}") for i in range(3)])
    d = ds[0]
    d.zone(2.2, 2.75, 3.6, 2.8, kind="primary", ls="-")
    for y, name in ((3.65, "ui"), (2.75, "business"), (1.85, "data")):
        d.box(2.2, y, t(f"c13_layer_{name}"), w=3.0, h=0.62, kind="primary", fontsize=9.5)
    d = ds[1]
    d.zone(2.2, 2.75, 3.6, 2.8, kind="primary", ls="-")
    for x, name in ((1.05, "catalogue"), (2.2, "orders"), (3.35, "payments")):
        d.box(x, 2.75, t(f"bb_{name}"), w=1.05, h=2.2, kind="primary", fontsize=8.5)
    d = ds[2]
    for x, name in ((1.2, "orders"), (3.2, "payments")):
        d.zone(x, 2.75, 1.75, 2.8, kind="primary", ls="-")
        d.box(x, 2.75, t(f"bb_{name}"), w=1.45, h=1.6, kind="primary", fontsize=9)
    for d, xs in zip(ds, ((0.9, 2.2, 3.5), (0.9, 2.2, 3.5), (0.8, 1.6, 2.8, 3.6))):
        for x in xs:
            b = d.box(x, 0.45, t("c13_plug"), w=0.72 if len(xs) == 4 else 1.05, h=0.55, kind="accent", fontsize=8.5)
            d.arrow((x, 1.35), b)
    show_panels(ds)


def fig_wiring():
    ds = panels(3, 4.4, 4.4, t("c13_wire_title"), t("c13_wire_sub"), [t(f"c13_wire_{i}") for i in range(3)])
    d = ds[0]
    d.zone(2.2, 2.05, 4.0, 3.2, t("c13_one_package"), kind="ghost", ls="-", fill=1)
    d = ds[1]
    d.zone(2.2, 2.95, 4.0, 1.4, t("c13_one_process"), kind="ghost", ls="-", fill=1)
    d = ds[2]
    d.zone(2.2, 2.95, 4.0, 1.4, t("c13_one_server"), kind="ghost", ls="-", fill=1)
    d.ax.plot([0.1, 4.3], [1.72, 1.72], color=PRIMARY[400], lw=1, ls=":")
    d.text(0.1, 1.86, t("c13_network"), ha="left", fontsize=8.5)
    for i, d in enumerate(ds):
        core = d.box(2.2, 2.75, t("c13_core"), w=2.6, h=0.7, kind="primary")
        for x in (0.95, 2.2, 3.45):
            if i == 2:
                d.zone(x, 0.95, 1.15, 0.95, kind="ghost", ls="-", fill=1)
            b = d.box(x, 0.95, t("c13_plug"), w=0.98, h=0.55, kind="accent", fontsize=8.5,
                      ls="--" if i == 1 else "-")
            d.arrow((core.x + (x - 2.2) * 0.7, 2.4), b.top)
    show_panels(ds)


def fig_adapter():
    d = Diagram(12, 3.6, title=t("c13_adapt_title"), subtitle=t("c13_adapt_sub"))
    core = d.box(1.6, 2.0, t("c13_core"), w=2.4, h=1.1, kind="primary", bold=True)
    adapter = d.box(6.0, 2.0, t("c13_adapter"), w=2.9, h=1.3, kind="accent")
    vendor = d.box(10.3, 2.0, t("c13_vendor"), w=2.9, h=1.1, kind="neutral")
    d.arrow(core, adapter, t("c13_standard"))
    d.arrow(adapter, vendor, t("c13_foreign"))
    d.note(6.0, 0.6, t("c13_adapt_note"))
    d.show()


def fig_spectrum():
    d = Diagram(12.4, 4.4, title=t("c13_spec_title"), subtitle=t("c13_spec_sub"))
    d.arrow((0.3, 1.4), (12.1, 1.4), style="<|-|>", color=PRIMARY[600], lw=2)
    for i, kind in enumerate(["accent", "accent", "dark", "primary", "primary"]):
        b = d.box(1.4 + 2.4 * i, 2.9, t(f"c13_spec_{i}"), w=2.2, h=1.35, kind=kind, fontsize=9.5)
        d.ax.plot([b.x, b.x], [1.4, 2.2], color=PRIMARY[400], lw=1, ls=":")
        d.ax.scatter([b.x], [1.4], s=60, color=PRIMARY[700], zorder=5)
    d.text(0.3, 0.75, t("c13_spec_left"), ha="left")
    d.text(12.1, 0.75, t("c13_spec_right"), ha="right")
    d.show()


def fig_data():
    d = Diagram(12, 6.0, title=t("c13_data_title"), subtitle=t("c13_data_sub"))
    core = d.box(3.0, 4.6, t("c13_core"), w=2.8, h=1.1, kind="primary", bold=True)
    main_db = d.db(3.0, 1.1, t("c13_main_db"), w=2.6, h=1.3)
    d.arrow(core, main_db, t("c13_data_sql"), text_offset=(-0.95, -0.1))
    for i, (venue, y) in enumerate((("blue_cellar", 5.2), ("riverside", 3.4), ("city_arena", 1.1))):
        b = d.box(8.0, y, t(f"c13_v_{venue}"), w=2.3, h=0.8, kind="accent")
        d.arrow(core, b, t("c13_data_passed") if i == 0 else None, src="right", dst="left",
                text_offset=(-0.45, 0.42))
        if i:
            d.arrow(b, d.db(11.0, y, t(f"c13_store_{venue}"), w=1.8, h=1.1, kind="accent"))
    d.arrow(b, main_db, color=RED, ls=":", src="bottom", dst="right", curve=-0.12)
    d.cross(5.9, 0.62)
    d.show()


def fig_cloud():
    ds = panels(3, 4.4, 4.6, t("c13_cloud_title"), t("c13_cloud_sub"), [t(f"c13_cloud_{i}") for i in range(3)])
    # where each part lives: True = in the cloud
    for d, (core_up, data_up, plug_up) in zip(ds, ((True, True, True), (False, True, False), (False, False, True))):
        d.zone(2.2, 3.15, 4.2, 1.6, t("c13_cloud"), kind="blue", ls="-", fill=0.35)
        d.zone(2.2, 0.95, 4.2, 1.6, t("c13_site"), kind="neutral", ls="-", fill=0.6)
        def y(up):
            return 3.0 if up else 0.85
        core = d.box(2.2, y(core_up), t("c13_core"), w=1.15, h=0.75, kind="primary", fontsize=9)
        data = d.db(0.8, y(data_up), t("c13_data"), w=1.0, h=0.95, fontsize=8.5)
        plug = d.box(3.6, y(plug_up), t("c13_plugs"), w=1.05, h=0.75, kind="accent", fontsize=8.5)
        d.arrow(core, data, color=RED if core_up != data_up else None, lw=2.4 if core_up != data_up else 1.4)
        d.arrow(core, plug, color=RED if core_up != plug_up else None, lw=2.4 if core_up != plug_up else 1.4)
    show_panels(ds)


def fig_teams():
    d = Diagram(12, 5.6, title=t("c13_team_title"), subtitle=t("c13_team_sub"))
    d.zone(6, 0.75, 11.4, 1.0, kind="neutral", ls="-", fill=0.7)
    d.text(6, 0.75, t("c13_team_platform"), fontsize=9.5)
    core = d.box(6, 3.0, t("c13_team_core"), w=2.8, h=1.3, kind="primary")
    for x, y, key in ((1.85, 4.4, "venues"), (1.85, 2.2, "gates"), (10.15, 4.4, "partner"),
                      (10.15, 2.2, "enabling")):
        b = d.box(x, y, t(f"c13_team_{key}"), w=3.2, h=1.15, kind="accent" if key != "enabling" else "plum")
        d.arrow(b, core, style="-", ls="-", src="right" if x < 6 else "left", dst="left" if x < 6 else "right")
        d.note(4.0 if x < 6 else 8.0, (y + 3.0) / 2, t("c13_team_contract"), fontsize=8)
    d.show()
