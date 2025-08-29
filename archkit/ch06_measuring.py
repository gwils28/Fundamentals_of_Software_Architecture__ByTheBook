"""Chapter 6: measures (latency, complexity, tests) and fitness functions that really run.

The second half governs a miniature Backbeat code base: ``HISTORY`` holds the successive versions of
real Python sources, and each fitness function takes one version and returns its violations.
"""

import ast
import sys
from dataclasses import dataclass, field

import networkx as nx
import numpy as np

from .backbeat import SERVICE_MS
from .i18n import t
from .metrics import abstractness, cycles, cyclomatic_complexity, imports_graph, instability, main_sequence_distance
from .sim import fifo_queue, lognormal_times, poisson_arrivals

# ------------------------------------------------------------------ latency
SLOW_SHARE = 0.02      #: share of the requests hit by the incident
SLOW_FACTOR = 10


def response_times(n, rng, slow_share=0.0):
    """Response times in milliseconds; a share of them is ten times slower."""
    x = lognormal_times(100, 0.3, n, rng)
    return np.where(rng.random(n) < slow_share, SLOW_FACTOR * x, x)


def page_hit(calls, slow_share=SLOW_SHARE):
    """Probability that a page made of several calls meets at least one slow call."""
    return 1 - (1 - slow_share) ** np.asarray(calls, float)


# ------------------------------------------------------------------ alarm: fixed threshold or model
SLOTS = 144                  #: ten-minute slots in a day
INCIDENT = (20 * 6, 21 * 6 + 3)   #: from 20:00 to 21:30 on the last day


def orders_history(rng, days=29):
    """Orders per ten minutes, one row per day; on the last evening one order out of two disappears."""
    hour = np.arange(SLOTS) / 6
    shape = 4 + 45 * np.exp(-((hour - 13) / 2.2) ** 2) + 150 * np.exp(-((hour - 20.5) / 1.8) ** 2)
    weekday = np.array([0.8, 0.8, 0.9, 1.0, 1.3, 1.4, 1.0])
    rate = shape[None, :] * weekday[np.arange(days) % 7][:, None]
    rate[-1, INCIDENT[0]:INCIDENT[1]] *= 0.5
    return rng.poisson(rate)


def model_band(history, width=4.0):
    """Expected range for the last day, from the same weekday of the previous weeks."""
    past = history[-8::-7]                         # same weekday, previous weeks
    kernel = np.ones(7) / 7
    center = np.convolve(np.pad(past.mean(axis=0), 3, mode="edge"), kernel, mode="valid")
    spread = np.sqrt(np.maximum(center, 1.0) * (1 + 1 / len(past)))
    return np.maximum(center - width * spread, 0), center, center + width * spread


# ------------------------------------------------------------------ complexity
FEE = '''
def booking_fee(seats, member, opening):
    fee = 2
    if opening:
        fee = 4
    for seat in seats:
        if seat.balcony and not member:
            fee += 1
    return fee
'''

#: Control flow graph of ``booking_fee``: one node per step or elementary condition.
FEE_NODES = ["start", "opening", "loop", "balcony", "member", "add", "end"]
FEE_EDGES = [("start", "opening"), ("start", "loop"), ("opening", "loop"), ("loop", "balcony"), ("loop", "end"),
             ("balcony", "member"), ("balcony", "loop"), ("member", "add"), ("member", "loop"), ("add", "loop")]

TAX_IFS = '''
def tax_rate(country, kind):
    if country == "FR":
        if kind == "concert":
            return 0.055
        elif kind == "food":
            return 0.10
        else:
            return 0.20
    elif country == "BE":
        if kind == "concert":
            return 0.06
        elif kind == "food":
            return 0.12
        else:
            return 0.21
    elif country == "CA":
        if kind == "concert":
            return 0.05
        elif kind == "food":
            return 0.05
        else:
            return 0.05
    raise KeyError(country)
'''

TAX_TABLE = '''
RATES = {
    "FR": {"concert": 0.055, "food": 0.10, "other": 0.20},
    "BE": {"concert": 0.06, "food": 0.12, "other": 0.21},
    "CA": {"concert": 0.05, "food": 0.05, "other": 0.05},
}

def tax_rate(country, kind):
    rates = RATES[country]
    return rates.get(kind, rates["other"])
'''


def euler_complexity(nodes, edges, parts=1):
    """McCabe's formula on a control flow graph: E - N + 2P."""
    return len(edges) - len(nodes) + 2 * parts


def crap(complexity, coverage):
    """Crap4J score: complexity weighted by the share of code that no test covers."""
    return complexity**2 * (1 - np.asarray(coverage, float)) ** 3 + complexity


# ------------------------------------------------------------------ coverage and mutants
REFUND = '''
def refund(amount, days, member):
    if days >= 30:
        return amount
    if days >= 7:
        rate = 0.5
        if member:
            rate = 0.75
        return amount * rate
    return 0
'''

#: Three test suites: each entry is (arguments, check on the result).
SUITES = {
    "touch": [((100, 40, False), lambda r: True), ((100, 10, True), lambda r: True), ((100, 1, False), lambda r: True)],
    "vague": [((100, 40, False), lambda r: r > 0), ((100, 10, True), lambda r: 0 < r <= 100),
              ((100, 1, False), lambda r: r == 0)],
    "exact": [((100, 40, False), lambda r: r == 100), ((100, 30, False), lambda r: r == 100),
              ((100, 29, False), lambda r: r == 50), ((100, 7, False), lambda r: r == 50),
              ((100, 7, True), lambda r: r == 75), ((100, 6, True), lambda r: r == 0)],
}


class _Mutate(ast.NodeTransformer):
    """Apply one small change at the position ``target``; count the positions met."""

    def __init__(self, target):
        self.target, self.met = target, 0

    def _hit(self):
        self.met += 1
        return self.met - 1 == self.target

    def visit_Compare(self, node):
        self.generic_visit(node)
        for other in (ast.Gt, ast.Lt):
            if self._hit():
                node.ops = [other()]
        return node

    def visit_Constant(self, node):
        if isinstance(node.value, (int, float)):
            for change in (1, -1):
                if self._hit():
                    return ast.Constant(node.value + change)
        return node

    def visit_BinOp(self, node):
        self.generic_visit(node)
        if self._hit():
            node.op = ast.Div()
        return node

    def visit_If(self, node):
        self.generic_visit(node)
        if self._hit():
            node.test = ast.UnaryOp(ast.Not(), node.test)
        return node


def mutants(source):
    """Every version of ``source`` that contains exactly one small bug."""
    counter = _Mutate(-1)
    counter.visit(ast.parse(source))
    out = []
    for i in range(counter.met):
        tree = _Mutate(i).visit(ast.parse(source))
        out.append(ast.unparse(ast.fix_missing_locations(tree)))
    return out


def load_function(source, name):
    space = {}
    exec(compile(source, "<sample>", "exec"), space)
    return space[name]


def passes(source, suite, name="refund"):
    """Does the function pass every check of the suite?"""
    fn = load_function(source, name)
    try:
        return all(check(fn(*args)) for args, check in suite)
    except Exception:
        return False


def line_coverage(source, suite, name="refund"):
    """Share of the lines of the function that the suite executes."""
    fn, seen = load_function(source, name), set()

    def tracer(frame, event, arg):
        if frame.f_code is fn.__code__:
            if event == "line":
                seen.add(frame.f_lineno)
            return tracer
        return None

    previous = sys.gettrace()
    sys.settrace(tracer)
    try:
        for args, _ in suite:
            fn(*args)
    finally:
        sys.settrace(previous)
    body = next(n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == name)
    lines = {n.lineno for n in ast.walk(body) if isinstance(n, ast.stmt) and n is not body}
    return len(seen & lines) / len(lines)


def killed_share(suite, source=REFUND):
    """Share of the mutants detected by the suite (it must accept the original)."""
    if not passes(source, suite):
        raise ValueError("the suite rejects the correct version")
    all_mutants = mutants(source)
    return sum(not passes(m, suite) for m in all_mutants) / len(all_mutants)


# ------------------------------------------------------------------ erosion of a structure
def erosion(mode, rng, components=30, weeks=52, per_week=4, against=0.15):
    """Number of components caught in a cycle, week after week.

    Developers add ``per_week`` dependencies; ``against`` is the share of them that go against the intended
    direction. ``mode``: ``"none"``, ``"review"`` (every 8 weeks, a review removes the 5 oldest wrong
    dependencies) or ``"check"`` (a dependency that closes a cycle is refused at once).
    """
    g = nx.DiGraph()
    g.add_nodes_from(range(components))
    for i in range(1, components):
        g.add_edge(int(rng.integers(0, i)), i)          # intended direction: small to large
    wrong, out = [], []
    for week in range(1, weeks + 1):
        for _ in range(per_week):
            a, b = sorted(rng.choice(components, 2, replace=False).tolist())
            if rng.random() < against:
                a, b = b, a
            if g.has_edge(a, b) or (mode == "check" and nx.has_path(g, b, a)):
                continue
            g.add_edge(a, b)
            if a > b:
                wrong.append((a, b))
        if mode == "review" and week % 8 == 0:
            g.remove_edges_from(wrong[:5])
            wrong = wrong[5:]
        out.append(sum(len(c) for c in cycles(g)))
    return np.array(out)


# ------------------------------------------------------------------ the governed code base
_V1 = {
    "ui.sales": "from biz.orders import place_order\n\ndef buy(cart):\n    return place_order(cart)\n",
    "ui.admin": "from biz.settlement import pay_venues\n\ndef monday():\n    return pay_venues()\n",
    "biz.orders": "from biz.pricing import price\nfrom biz.seating import hold\nfrom data.store import Store\n\n"
                  "class Orders:\n    def place_order(self, cart):\n        hold(cart)\n        return price(cart)\n",
    "biz.pricing": "from data.store import Store\n\ndef price(cart):\n    return sum(cart)\n",
    "biz.seating": "from data.store import Store\n\ndef hold(cart):\n    return True\n",
    "biz.settlement": "from biz.orders import Orders\nfrom data.store import Store\n\n"
                      "def pay_venues():\n    return 0\n",
    "data.store": "from typing import Protocol\n\nclass Store(Protocol):\n    def get(self, key): ...\n",
    "data.sql": "from data.store import Store\n\nclass SqlStore(Store):\n    def get(self, key):\n        return key\n",
}


def _patch(version, **changes):
    out = dict(version)
    for name, src in changes.items():
        out[name.replace("__", ".")] = src
    return out


_V2 = _patch(_V1, biz__pricing="from data.store import Store\nfrom biz.orders import Orders\n\n"
                               "def price(cart):\n    return sum(cart)\n")
_V3 = _patch(_V1, biz__loyalty="from data.store import Store\n\ndef past_purchases(customer):\n    return 0\n",
             biz__pricing="from data.store import Store\nfrom biz.loyalty import past_purchases\n\n"
                          "def price(cart):\n    return sum(cart)\n")
_V4 = _patch(_V3, ui__sales="from biz.orders import place_order\nfrom data.sql import SqlStore\n\n"
                            "def buy(cart):\n    return place_order(cart)\n")
_V5 = _patch(_V3, biz__pricing=_V3["biz.pricing"] + TAX_IFS)
_V6 = _patch(_V3, biz__pricing=_V3["biz.pricing"] + TAX_TABLE)
_V7 = _patch(_V6, data__store=_V6["data.store"] + "\nclass Cache:\n    pass\n\nclass Retry:\n    pass\n"
                                                  "\nclass Clock:\n    pass\n")
_V8 = _patch(_V6, data__tools="class Cache:\n    pass\n\nclass Retry:\n    pass\n\nclass Clock:\n    pass\n",
             data__sql="from data.tools import Cache\n" + _V6["data.sql"])
_V9 = _patch(_V6, data__sql=_V6["data.sql"] + "\nclass Cache:\n    pass\n\nclass Retry:\n    pass\n"
                                              "\nclass Clock:\n    pass\n")
#: Successive versions: start, cycle, fix, forbidden shortcut, long function, fixes, misplaced classes (three tries).
HISTORY = [_V1, _V2, _V3, _V4, _V5, _V6, _V7, _V8, _V9]

ALLOWED_LAYERS = {"ui": {"ui", "biz"}, "biz": {"biz", "data"}, "data": {"data"}}


@dataclass
class Report:
    """Result of a fitness function: passes when the list of violations is empty."""

    name: str
    violations: list = field(default_factory=list)

    @property
    def ok(self):
        return not self.violations


def no_cycles(sources):
    return Report("cycles", [" -> ".join(c) for c in cycles(imports_graph(sources))])


def respects_layers(sources, allowed=None):
    """Each layer (prefix of the module name) only depends on the layers it is allowed to use."""
    allowed = allowed or ALLOWED_LAYERS
    return Report("layers", [f"{a} -> {b}" for a, b in imports_graph(sources).edges
                             if b.split(".")[0] not in allowed[a.split(".")[0]]])


def simple_functions(sources, limit=8):
    return Report("complexity", [f"{m}.{f}: {cc}" for m, src in sources.items()
                                 for f, cc in cyclomatic_complexity(src).items() if cc > limit])


def abstraction_and_instability(sources):
    inst = instability(imports_graph(sources))
    return {m: (abstractness(src), inst[m]) for m, src in sources.items()}


def near_main_sequence(sources, tolerance=0.7):
    points = abstraction_and_instability(sources)
    return Report("distance", [f"{m}: {main_sequence_distance(a, i):.2f}" for m, (a, i) in points.items()
                               if main_sequence_distance(a, i) > tolerance])


CHECKS = [no_cycles, respects_layers, simple_functions, near_main_sequence]


# ------------------------------------------------------------------ latency budget
BUDGET_MS = {"seating": 60, "pricing": 40, "orders": 50, "payments": 350, "tickets": 110}
TOTAL_BUDGET_MS = 500


def purchase_steps(n, rng, grouped=True):
    """Durations of the steps of ``n`` purchases. Without grouping, one price query is made per seat."""
    seats = rng.integers(1, 7, n)
    steps = {m: lognormal_times(SERVICE_MS[m], 0.4, n, rng) for m in BUDGET_MS}
    if not grouped:
        steps["pricing"] = SERVICE_MS["pricing"] + 25.0 * seats * rng.uniform(0.7, 1.3, n)
    return steps


def within_budget(steps):
    """95th percentile of each step against its budget, then of the whole purchase."""
    seen = {m: float(np.percentile(x, 95)) for m, x in steps.items()}
    total = float(np.percentile(sum(steps.values()), 95))
    late = [m for m in seen if seen[m] > BUDGET_MS[m]] + (["total"] if total > TOTAL_BUDGET_MS else [])
    return seen, total, Report("latency", late)


def false_alarm_rate(sample, limit, rng, runs=1500):
    """How often a healthy version fails a p95 check measured on ``sample`` purchases."""
    fails = 0
    for _ in range(runs):
        x = sum(purchase_steps(sample, rng).values())
        fails += np.percentile(x, 95) > limit
    return fails / runs


# ------------------------------------------------------------------ chaos
#: What each customer journey needs, directly or not.
JOURNEYS = {
    "browse": ["catalogue"],
    "buy": ["orders", "catalogue", "seating", "pricing", "payments", "tickets", "notifications"],
    "enter": ["tickets"],
    "pay_venues": ["settlement", "orders", "payments"],
}
#: Needs that a fallback can replace: cached pages and prices, tickets and e-mails sent later.
FALLBACKS = {"browse": {"catalogue"}, "buy": {"catalogue", "pricing", "tickets", "notifications"}, "enter": {"tickets"}}
CHAOS_TARGETS = ["catalogue", "seating", "pricing", "orders", "payments", "tickets", "notifications", "settlement"]


def survives(journey, broken, fallbacks=False):
    """0: the journey stops; 1: it works in degraded mode; 2: it is not affected."""
    if broken not in JOURNEYS[journey]:
        return 2
    return 1 if fallbacks and broken in FALLBACKS.get(journey, ()) else 0


def chaos_matrix(fallbacks=False):
    """Broken module in rows, journeys in columns."""
    return np.array([[survives(j, m, fallbacks) for j in JOURNEYS] for m in CHAOS_TARGETS])


# ------------------------------------------------------------------ exercises
SEAT_LABEL = '''
def seat_label(seat, venue):
    if venue.free_seating:
        return "free"
    if seat.row is None or seat.number is None:
        raise ValueError("incomplete seat")
    side = "L" if seat.number % 2 else "R"
    return f"{seat.row}{seat.number}{side}"
'''


def scaled_p95(factor, serial_ms, rng, base_rps=40, base_servers=6, duration=300.0):
    """p95 (ms) when load and servers are both multiplied by ``factor``.

    Every request also holds a shared lock for ``serial_ms`` milliseconds, one at a time.
    """
    arrivals = poisson_arrivals(base_rps * factor, duration, rng)
    work = lognormal_times(0.1, 0.4, len(arrivals), rng)
    app = fifo_queue(arrivals, work, base_servers * factor)
    order = np.argsort(app.finish)
    lock = fifo_queue(app.finish[order], np.full(len(order), serial_ms / 1000), 1)
    return float(1000 * np.percentile(lock.finish - arrivals[order], 95))


def ratchet(before, after):
    """Compare two lists of violations: (new ones, fixed ones). Only new ones fail the build."""
    return sorted(set(after) - set(before)), sorted(set(before) - set(after))


SAMPLE_TESTS = '''
def test_refund_full():
    assert refund(100, 40, False) == 100

def test_refund_member():
    refund(100, 10, True)

def test_refund_late():
    result = refund(100, 1, False)
    print(result)

def test_unknown_amount():
    with pytest.raises(TypeError):
        refund(None, 10, False)
'''


def tests_without_check(source):
    """Names of the test functions that contain neither ``assert`` nor ``pytest.raises``."""
    out = []
    for fn in ast.parse(source).body:
        if isinstance(fn, ast.FunctionDef) and fn.name.startswith("test_"):
            nodes = list(ast.walk(fn))
            checks = any(isinstance(n, ast.Assert) for n in nodes)
            raises = any(isinstance(n, ast.Attribute) and n.attr == "raises" for n in nodes)
            if not checks and not raises:
                out.append(fn.name)
    return out


# ------------------------------------------------------------------ figures
def draw_flow_graph():
    """Control flow graph of ``booking_fee`` with its edges numbered."""
    from .diagrams import Diagram
    from .plotting import AMBER

    d = Diagram(12, 6.6, title=t("c6_cfg_title"), subtitle=t("c6_cfg_sub"))
    pos = {"start": (1.7, 5.4), "opening": (5.2, 5.4), "loop": (5.2, 3.4), "end": (1.7, 3.4), "balcony": (8.7, 3.4),
           "member": (8.7, 1.2), "add": (5.2, 1.2)}
    boxes = {}
    for name, (x, y) in pos.items():
        kind = "accent" if name in ("start", "loop", "balcony", "member") else "primary"
        boxes[name] = d.box(x, y, t(f"c6_cfg_{name}"), w=2.5, h=0.85, kind=kind, mono=True, fontsize=9)
    route = {("start", "loop"): dict(src="bottom", dst="left"),
             ("balcony", "loop"): dict(src="top", dst="top", curve=0.5),
             ("member", "loop"): dict(src="left", dst="right")}
    marks = {("start", "opening"): (3.45, 5.4), ("start", "loop"): (2.75, 4.35), ("opening", "loop"): (5.2, 4.45),
             ("loop", "balcony"): (6.95, 3.4), ("loop", "end"): (3.45, 3.4), ("balcony", "member"): (8.7, 2.3),
             ("balcony", "loop"): (6.95, 4.68), ("member", "add"): (6.95, 1.2), ("member", "loop"): (6.95, 2.3),
             ("add", "loop"): (5.2, 2.3)}
    for i, (a, b) in enumerate(FEE_EDGES, start=1):
        d.arrow(boxes[a], boxes[b], **route.get((a, b), {}))
        d.text(*marks[(a, b)], str(i), fontsize=9, color="white", fontweight="bold", zorder=8,
               bbox=dict(boxstyle="circle,pad=0.22", fc=AMBER, ec="none"))
    d.text(11.05, 5.4, t("c6_cfg_count", n=len(FEE_NODES), e=len(FEE_EDGES)), fontsize=10)
    d.text(11.05, 4.3, t("c6_cfg_cc", c=euler_complexity(FEE_NODES, FEE_EDGES)), fontsize=12, fontweight="bold")
    d.show()


def draw_cycle():
    """The cycle of version 2, and the way version 3 breaks it."""
    import matplotlib.pyplot as plt

    from .diagrams import Diagram
    from .plotting import RED

    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4))
    d = Diagram(7, 4, title=t("c6_cyc_t0"), subtitle=t("c6_cyc_sub0"), ax=axes[0])
    orders = d.box(1.5, 2.9, "biz.orders", w=2.1, kind="primary", mono=True)
    pricing = d.box(5.5, 2.9, "biz.pricing", w=2.1, kind="primary", mono=True)
    d.arrow(orders, pricing, t("c6_cyc_price"), color=RED, lw=2.2, curve=-0.25)
    d.arrow(pricing, orders, t("c6_cyc_past"), color=RED, lw=2.2, curve=-0.25, text_offset=(0, -0.42))
    d.check()
    d = Diagram(7, 4, title=t("c6_cyc_t1"), subtitle=t("c6_cyc_sub1"), ax=axes[1])
    orders = d.box(1.5, 2.9, "biz.orders", w=2.1, kind="primary", mono=True)
    pricing = d.box(5.5, 2.9, "biz.pricing", w=2.1, kind="primary", mono=True)
    loyalty = d.box(5.5, 0.8, "biz.loyalty", w=2.1, kind="accent", mono=True)
    d.arrow(orders, pricing, t("c6_cyc_price"))
    d.arrow(pricing, loyalty, t("c6_cyc_past"), text_offset=(-0.95, -0.1))
    d.check()
    fig.tight_layout()
    plt.show()


def draw_modules(sources, head, sub, highlight=()):
    """Module graph of the code base, one band per layer; ``highlight``: edges drawn in red."""
    from .diagrams import Diagram
    from .plotting import RED

    kinds = {"ui": "blue", "biz": "primary", "data": "accent"}
    d = Diagram(13, 6.6, title=head, subtitle=sub, scale=0.8)
    for layer, (y, h) in {"ui": (5.85, 1.3), "biz": (3.5, 2.9), "data": (1.0, 1.3)}.items():
        d.zone(6.5, y, 12.8, h, t(f"c6_layer_{layer}"), kind=kinds[layer])
    slots = {"ui.sales": (1.7, 5.7), "ui.admin": (11.3, 5.7), "biz.pricing": (4.6, 4.2), "biz.orders": (8.1, 4.2),
             "biz.settlement": (11.3, 4.2), "biz.loyalty": (4.6, 2.6), "biz.seating": (8.1, 2.6),
             "data.sql": (1.7, 0.9), "data.store": (6.0, 0.9), "data.tools": (11.3, 0.9)}
    boxes = {m: d.box(*slots[m], m, w=2.3, h=0.62, kind=kinds[m.split(".")[0]], mono=True, fontsize=9) for m in sources}
    for a, b in imports_graph(sources).edges:
        if b == "data.store" and a != "data.sql":        # every business module uses the store: one arrow is enough
            continue
        bad = (a, b) in highlight
        route = dict(src="right", dst="top") if (a, b) == ("ui.sales", "biz.orders") else {}
        d.arrow(boxes[a], boxes[b], color=RED if bad else None, lw=2.6 if bad else 1.4, **route)
    d.arrow((6.35, 2.02), boxes["data.store"], dst="top")
    d.show()


def draw_check_map():
    """Four families of fitness functions: one or several aspects, triggered or continuous."""
    from .diagrams import Diagram

    d = Diagram(12, 5.6, title=t("c6_map_title"), subtitle=t("c6_map_sub"))
    kinds = [["primary", "blue"], ["accent", "plum"]]
    for col, x in enumerate((4.2, 9.2)):
        d.text(x, 5.15, t(f"c6_map_c{col}"), fontsize=10.5, fontweight="bold")
        for row, y in enumerate((3.7, 1.3)):
            d.box(x, y, t(f"c6_map_{row}{col}"), w=4.6, h=1.95, kind=kinds[row][col], fontsize=10.5)
    for row, y in enumerate((3.7, 1.3)):
        d.text(0.85, y, t(f"c6_map_r{row}"), fontsize=10.5, fontweight="bold")
    d.show()


def draw_history():
    """One column per version of the code base, one row per fitness function."""
    import matplotlib.pyplot as plt

    from .plotting import BG, INK2, PRIMARY, RED, title

    fig, ax = plt.subplots(figsize=(11, 3.9))
    for j, sources in enumerate(HISTORY):
        for i, check in enumerate(CHECKS):
            ok = check(sources).ok
            ax.add_patch(plt.Rectangle((j - 0.46, i - 0.42), 0.92, 0.84, fc=PRIMARY[200] if ok else RED, ec="none"))
            if not ok:
                ax.plot([j - 0.13, j + 0.13], [i - 0.17, i + 0.17], color=BG, lw=3)
                ax.plot([j - 0.13, j + 0.13], [i + 0.17, i - 0.17], color=BG, lw=3)
    ax.set_xlim(-0.6, len(HISTORY) - 0.4)
    ax.set_ylim(len(CHECKS) - 0.4, -0.6)
    names = [check(HISTORY[0]).name for check in CHECKS]
    ax.set_yticks(range(len(CHECKS)), [t(f"c6_chk_{n}") for n in names])
    ax.set_xticks(range(len(HISTORY)), [f"v{j + 1}\n" + t(f"c6_grid_v{j}") for j in range(len(HISTORY))])
    ax.tick_params(length=0, labelcolor=INK2)
    ax.grid(False)
    ax.spines[:].set_visible(False)
    title(ax, t("c6_grid_title"), t("c6_grid_sub"))
    fig.tight_layout()
    plt.show()


def draw_main_sequence(ax, sources, head, sub, tolerance=0.7):
    """Abstractness against instability, with the accepted band around the main sequence."""
    from .plotting import GREEN, INK2, PRIMARY, RED, title

    x = np.linspace(0, 1, 101)
    ax.fill_between(x, np.clip(1 - x - tolerance, 0, 1), np.clip(1 - x + tolerance, 0, 1), color=PRIMARY[100], lw=0,
                    label=t("c6_ms_band"))
    ax.plot(x, 1 - x, color=PRIMARY[400], lw=1.5, ls="--")
    places = {}
    for name, (a, i) in abstraction_and_instability(sources).items():
        places.setdefault((round(a, 2), round(i, 2)), []).append(name)
    for k, ((a, i), names) in enumerate(sorted(places.items())):
        bad = main_sequence_distance(a, i) > tolerance
        ax.scatter(i, a, s=70, color=RED if bad else GREEN, zorder=5)
        right = i > 0.75
        ax.annotate("\n".join(names), (i, a), xytext=(-7 if right else 7, 7 + 30 * (k % 2) * (a == 0)),
                    textcoords="offset points", ha="right" if right else "left", va="bottom", fontsize=8,
                    color=RED if bad else INK2)
    ax.set_xlim(-0.04, 1.04)
    ax.set_ylim(-0.04, 1.12)
    ax.set_xlabel(t("c6_ms_x"))
    ax.set_ylabel(t("c6_ms_y"))
    ax.legend(loc="upper right")
    title(ax, head, sub)


def draw_chaos(ax, matrix, head):
    """Which journeys survive when a module stops."""
    from .plotting import BG, INK, PRIMARY, RED, SECONDARY, title

    colors = {0: RED, 1: SECONDARY[300], 2: PRIMARY[100]}
    for (i, j), v in np.ndenumerate(matrix):
        ax.add_patch(_cell(j, i, colors[int(v)]))
        if v < 2:
            ax.text(j, i, t(f"c6_cha_{int(v)}"), ha="center", va="center", fontsize=8.5, color=BG if v == 0 else INK)
    ax.set_xlim(-0.55, matrix.shape[1] - 0.45)
    ax.set_ylim(matrix.shape[0] - 0.45, -0.55)
    ax.set_xticks(range(matrix.shape[1]), [t(f"c6_cha_{j}") for j in JOURNEYS])
    ax.set_yticks(range(matrix.shape[0]), [t(f"bb_{m}") for m in CHAOS_TARGETS])
    ax.tick_params(length=0)
    ax.grid(False)
    ax.spines[:].set_visible(False)
    title(ax, head, t("c6_cha_sub"))


def _cell(x, y, color):
    from matplotlib.patches import Rectangle

    return Rectangle((x - 0.47, y - 0.45), 0.94, 0.9, fc=color, ec="none")
