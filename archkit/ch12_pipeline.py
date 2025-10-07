"""Chapter 12: a working pipes and filters pipeline, for Backbeat's nightly settlement to the venues.

Filters are plain functions wrapped by their role (producer, transformer, tester, consumer) and chained with
``|``, as in a shell. Records flow one at a time. The second part models speed: bottleneck, bounded pipes,
restarts, network hops. Durations and failure rates are invented for teaching.
"""

import queue
import random
import threading
import time
import tracemalloc
from math import ceil

import matplotlib.pyplot as plt
import numpy as np

from .diagrams import Diagram
from .i18n import t
from .plotting import AMBER, BG, BLUE, GREEN, INK, NEUTRAL, PRIMARY, RED, title
from .sim import fifo_queue

ROLES = ("producer", "transformer", "tester", "consumer")
#: Diagram style and colour of each role, the same in every figure of the chapter.
KIND = {"producer": "blue", "transformer": "primary", "tester": "accent", "consumer": "plum"}
ROLE_COLOR = {"producer": BLUE, "transformer": GREEN, "tester": AMBER, "consumer": "#8E4585"}


# ------------------------------------------------------------------ filters and pipelines
class Filter:
    """One step: a function, its role, the fields it needs and those it adds."""

    def __init__(self, fn, role, needs=(), gives=()):
        self.fn, self.role, self.name = fn, role, fn.__name__
        self.needs, self.gives = set(needs), set(gives)

    def __or__(self, other):
        return Pipeline([self]) | other


class Pipeline:
    """Filters chained by one-way pipes. After ``run``, ``counts`` and ``rejected`` tell what went through."""

    def __init__(self, filters):
        self.filters = list(filters)
        self.counts, self.rejected = {}, {}

    def __or__(self, other):
        return Pipeline(self.filters + (other.filters if isinstance(other, Pipeline) else [other]))

    def _step(self, f, records):
        """Apply one filter to a stream, record by record."""
        for record in records:
            if f.role == "transformer":
                record = f.fn(record)
            elif f.role == "tester" and not f.fn(record):
                self.rejected[f.name].append(record)
                continue
            self.counts[f.name] += 1
            yield record

    def run(self, source, batch=False):
        """Push ``source`` through the filters. ``batch=True`` finishes each step before starting the next."""
        self.counts = {f.name: 0 for f in self.filters}
        self.rejected = {f.name: [] for f in self.filters if f.role == "tester"}
        stream = source
        for f in self.filters:
            if f.role == "consumer":
                return f.fn(stream)
            stream = self._step(f, f.fn(stream) if f.role == "producer" else stream)
            if batch:
                stream = list(stream)
        return list(stream)


def _role(name):
    def with_fields(needs=(), gives=()):
        return lambda fn: Filter(fn, name, needs, gives)
    return with_fields


producer, transformer, tester, consumer = (_role(r) for r in ROLES)

# ------------------------------------------------------------------ Backbeat's settlement
#: Contract of each venue: share of the price kept by Backbeat.
TERMS = {"Blue Cellar": 0.10, "Le Duc": 0.08, "Minor Swing": 0.12, "Night Train": 0.10, "Round Midnight": 0.09}
TAX = 0.055
CHANNELS = ("web", "mobile", "box office")


def sales_lines(n, seed=1, invalid=0.02, free=0.05):
    """``n`` lines ``id;venue;cents;channel``, produced one by one. A few are damaged, a few are invitations."""
    rng = random.Random(seed)
    venues = list(TERMS)
    for i in range(n):
        venue, cents = rng.choices(venues, (5, 3, 2, 3, 4))[0], str(100 * rng.randint(12, 60))
        x = rng.random()
        if x < invalid / 2:
            cents = "??"
        elif x < invalid:
            venue = "(closed)"
        elif x < invalid + free:
            cents = "0"
        yield f"{i};{venue};{cents};{rng.choices(CHANNELS, (6, 3, 1))[0]}"


@producer(gives=["line"])
def read_sales(lines):
    """Entry of the pipeline: turn a source into records, without judging them."""
    for line in lines:
        yield {"line": line}


@transformer(needs=["line"], gives=["sale", "venue", "amount", "channel"])
def parse(r):
    sale, venue, cents, channel = r["line"].split(";")
    return {"sale": int(sale), "venue": venue, "amount": int(cents) if cents.isdigit() else None, "channel": channel}


@tester(needs=["venue", "amount"])
def is_valid(r):
    return r["amount"] is not None and r["venue"] in TERMS


@tester(needs=["amount"])
def is_paid(r):
    return r["amount"] > 0


@transformer(needs=["venue"], gives=["rate"])
def add_terms(r):
    return {**r, "rate": TERMS[r["venue"]]}


@transformer(needs=["amount", "rate"], gives=["fee", "tax", "due"])
def compute_share(r):
    fee, tax = round(r["amount"] * r["rate"]), round(r["amount"] * TAX)
    return {**r, "fee": fee, "tax": tax, "due": r["amount"] - fee - tax}


@consumer(needs=["venue", "fee", "tax", "due"])
def total_by_venue(records):
    """Exit of the settlement: one line per venue, in cents."""
    out = {}
    for r in records:
        line = out.setdefault(r["venue"], {"due": 0, "fee": 0, "tax": 0})
        for k in line:
            line[k] += r[k]
    return dict(sorted(out.items()))


@consumer(needs=["channel"])
def count_by_channel(records):
    """Exit of the sales report."""
    out = {}
    for r in records:
        out[r["channel"]] = out.get(r["channel"], 0) + 1
    return dict(sorted(out.items(), key=lambda kv: -kv[1]))


settlement = read_sales | parse | is_valid | is_paid | add_terms | compute_share | total_by_venue
report = read_sales | parse | is_valid | is_paid | count_by_channel


# ------------------------------------------------------------------ observing a run
def trace(batch, n=4):
    """Order in which three filters handle ``n`` records: list of ``(filter index, record number)``."""
    log = []

    def spy(i):
        def fn(r):
            log.append((i, r))
            return r
        fn.__name__ = f"step{i}"
        return Filter(fn, "transformer")

    Pipeline([spy(0), spy(1), spy(2)]).run(range(n), batch=batch)
    return log


def peak_memory_kb(n, batch):
    """Peak memory allocated while settling ``n`` sales, in kilobytes (measured)."""
    tracemalloc.start()
    (read_sales | parse | add_terms_safe | total_amount).run(sales_lines(n), batch=batch)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return peak / 1024


@transformer(needs=["venue"], gives=["rate"])
def add_terms_safe(r):
    return {**r, "rate": TERMS.get(r["venue"], 0)}


@consumer(needs=["amount"])
def total_amount(records):
    return sum(r["amount"] or 0 for r in records)


# ------------------------------------------------------------------ governance
def check_contracts(pipeline):
    """Fitness function: ``(filter, missing fields)`` for every filter whose needs are not met upstream."""
    known, problems = set(), []
    for f in pipeline.filters:
        if f.needs - known:
            problems.append((f.name, sorted(f.needs - known)))
        known |= f.gives
    return problems


def check_shape(pipeline):
    """Fitness function: one producer first, one consumer last, only transformers and testers between."""
    roles = [f.role for f in pipeline.filters]
    return (len(roles) >= 2 and roles[0] == "producer" and roles[-1] == "consumer"
            and not {"producer", "consumer"} & set(roles[1:-1]))


def check_roles(pipeline, source):
    """Fitness function run on a sample: ``(filter, misdeed)`` when a filter steps out of its role.

    A tester must not change the record; a transformer must return exactly one record.
    """
    found, records = [], []
    for f in pipeline.filters:
        if f.role == "producer":
            records = list(f.fn(source))
        elif f.role == "tester":
            kept = []
            for r in records:
                before = dict(r)
                if f.fn(r):
                    kept.append(r)
                if r != before:
                    found.append((f.name, "changes"))
            records = kept
        elif f.role == "transformer":
            out = [f.fn(r) for r in records]
            if any(not isinstance(r, dict) for r in out):
                found.append((f.name, "drops"))
            records = [r for r in out if isinstance(r, dict)]
    return list(dict.fromkeys(found))


# ------------------------------------------------------------------ speed
#: Time spent by each filter on one record, in milliseconds. ``add_terms`` asks a contract service.
STAGE_MS = {"read_sales": 2, "parse": 1, "is_valid": 1, "add_terms": 8, "compute_share": 2, "total_by_venue": 3}


def schedule(n, times, workers=None):
    """Start and finish of ``n`` records at each stage, records entering at time 0. Shape (stages, n)."""
    workers = workers or [1] * len(times)
    arrivals, start, finish = np.zeros(n), [], []
    for ms, w in zip(times, workers):
        res = fifo_queue(arrivals, np.full(n, ms, float), servers=w)
        start.append(res.start)
        finish.append(res.finish)
        arrivals = np.sort(res.finish)
    return np.array(start), np.array(finish)


def throughput(times, workers=None, n=2000):
    """Records per second of the pipeline, simulated on ``n`` records."""
    return 1000 * n / schedule(n, times, workers)[1][-1].max()


def run_threads(times, workers, n=150):
    """Records per second really measured with threads and queues; the work is a pause of the given duration."""
    pipes = [queue.Queue() for _ in range(len(times) + 1)]

    def work(i):
        while (item := pipes[i].get()) is not None:
            time.sleep(times[i] / 1000)
            pipes[i + 1].put(item)

    crews = [[threading.Thread(target=work, args=(i,)) for _ in range(w)] for i, w in enumerate(workers)]
    begin = time.perf_counter()
    for crew in crews:
        for th in crew:
            th.start()
    for i in range(n):
        pipes[0].put(i)
    for i, crew in enumerate(crews):              # close the pipes one after the other
        for _ in crew:
            pipes[i].put(None)
        for th in crew:
            th.join()
    return n / (time.perf_counter() - begin)


def bounded_run(times, capacity=None, n=1000):
    """One worker per stage and pipes of limited ``capacity``. Returns ``(enter, leave)``, shape (stages, n).

    A stage that has finished a record keeps it, and stays blocked, while the next pipe is full.
    """
    m = len(times)
    enter, leave = np.zeros((m, n)), np.zeros((m, n))
    for i in range(n):
        for j in range(m):
            ready = leave[j - 1, i] if j else 0.0
            enter[j, i] = max(ready, leave[j, i - 1] if i else 0.0)
            leave[j, i] = enter[j, i] + times[j]
            if capacity is not None and j + 1 < m and i >= capacity:
                leave[j, i] = max(leave[j, i], enter[j + 1, i - capacity])
    return enter, leave


def pipe_content(enter, leave, stage, grid):
    """Records waiting before ``stage`` at each instant of ``grid``."""
    return np.searchsorted(np.sort(leave[stage - 1]), grid, "right") - np.searchsorted(enter[stage], grid, "right")


def night_hours(rate, work=3.0, parts=1, save=1 / 60):
    """Expected duration of the night's work with ``rate`` interruptions per hour.

    An interruption restarts the current part from its beginning; each part but the last ends with a save.
    """
    part = work / parts
    spent = part if rate == 0 else (np.exp(rate * part) - 1) / rate
    return parts * spent + (parts - 1) * save


def night_simulated(rate, rng, work=3.0, parts=1):
    """One simulated night (saves are free), to check the formula."""
    clock = 0.0
    for _ in range(parts):
        while (failure := rng.exponential(1 / rate)) < work / parts:
            clock += failure
        clock += work / parts
    return clock


def minutes_for(n, slowest_ms, hop_ms=0.0, batch=1):
    """Minutes to push ``n`` records when the slowest stage also pays a network hop per batch."""
    return n * (slowest_ms + hop_ms / np.asarray(batch, float)) / 60_000


def workers_needed(n, minutes, times=None):
    """Workers of each stage so that ``n`` records pass within ``minutes``."""
    times = times or STAGE_MS
    return {k: max(1, ceil(n * ms / (minutes * 60_000))) for k, ms in times.items()}


def missed_duplicates(keys, workers, routing, rng):
    """Duplicates that slip through when each worker only remembers the keys it has seen itself."""
    seen, missed, known = [set() for _ in range(workers)], 0, set()
    for k in keys:
        w = k % workers if routing == "key" else int(rng.integers(workers))
        if k in known and k not in seen[w]:
            missed += 1
        seen[w].add(k)
        known.add(k)
    return missed


# ------------------------------------------------------------------ figures
def draw_chain(d, names, y, x0=1.1, dx=None, w=1.5, h=0.95, fontsize=9, labels=None):
    """Draw filters in a row, linked by one-way pipes; returns the boxes."""
    by_name = {f.name: f for p in (settlement, report) for f in p.filters}
    dx = dx or w + 0.45
    boxes = []
    for i, n in enumerate(names):
        boxes.append(d.box(x0 + i * dx, y, t(f"c12_f_{n}"), w=w, h=h, kind=KIND[by_name[n].role], fontsize=fontsize))
        if i:
            d.arrow(boxes[-2], boxes[-1], lw=2)
    return boxes


def role_legend(d, x=0.2, y=0.25):
    d.legend([(KIND[r], t(f"c12_r_{r}")) for r in ROLES], x=x, y=y)


def draw_settlement():
    """The settlement pipeline with its rejects."""
    d = Diagram(14, 4.6, title=t("c12_pipe_title"), subtitle=t("c12_pipe_sub"), scale=0.8)
    names = [f.name for f in settlement.filters]
    boxes = draw_chain(d, names, 3.2, x0=1.0, w=1.55, dx=2.0)
    for i, key in ((2, "invalid"), (3, "free")):
        out = d.box(boxes[i].x, 1.3, t(f"c12_out_{key}"), w=1.65, h=0.75, kind="ghost", fontsize=9)
        d.arrow(boxes[i], out, color=AMBER)
    role_legend(d)
    d.show()


def draw_reuse():
    """Two pipelines that share their first four filters."""
    d = Diagram(13.6, 5.0, title=t("c12_reuse_title"), subtitle=t("c12_reuse_sub"), scale=0.8)
    d.zone(4.0, 2.7, 7.7, 1.75, t("c12_shared"), kind="neutral", ls="-", fill=0.7)
    first = draw_chain(d, ["read_sales", "parse", "is_valid", "is_paid"], 2.55, x0=1.15, w=1.5, dx=1.9)
    up = draw_chain(d, ["add_terms", "compute_share", "total_by_venue"], 3.95, x0=9.05, w=1.5, dx=1.85)
    down = d.box(9.05, 1.2, t("c12_f_count_by_channel"), w=1.5, h=0.95, kind="plum", fontsize=9)
    d.arrow(first[-1], up[0], lw=2, src="right", dst="left")
    d.arrow(first[-1], down, lw=2, src="right", dst="left")
    role_legend(d)
    d.show()


def draw_trace(n=4):
    """Real order of the operations: step by step, or record by record."""
    fig, axes = plt.subplots(1, 2, figsize=(12, 3.7), sharey=True)
    colors = [PRIMARY[200], PRIMARY[400], PRIMARY[600], PRIMARY[800]]
    for ax, batch in zip(axes, (True, False)):
        log = trace(batch, n)
        for k, (i, r) in enumerate(log):
            ax.add_patch(plt.Rectangle((k + 0.55, i - 0.35), 0.9, 0.7, fc=colors[r % 4], ec="none"))
            ax.text(k + 1, i, r + 1, ha="center", va="center", fontsize=10, color=BG if r > 1 else INK)
        first = next(k for k, (i, _) in enumerate(log) if i == 2) + 1
        ax.axvline(first + 0.45, color=AMBER, lw=1.5, ls="--")
        ax.text(first + 0.6 if first < 8 else first + 0.3, -0.62, t("c12_first", n=first), color=AMBER, fontsize=9.5,
                va="center", ha="left" if first < 8 else "right")
        ax.set(xlim=(0.3, len(log) + 0.7), ylim=(2.6, -0.95), xlabel=t("c12_op"))
        ax.set_xticks(range(1, len(log) + 1))
        ax.set_yticks(range(3), [t("c12_step", n=i + 1) for i in range(3)])
        ax.grid(False)
        title(ax, t("c12_batch" if batch else "c12_stream"), t("c12_batch_sub" if batch else "c12_stream_sub"))
    fig.tight_layout()
    plt.show()


def draw_gantt(n=5):
    """The same records handled one at a time, then with every stage busy."""
    names, times = list(STAGE_MS), list(STAGE_MS.values())
    start, finish = schedule(n, times)
    total = sum(times)
    fig, axes = plt.subplots(1, 2, figsize=(12.4, 4.0), sharey=True)
    for k in range(n):
        shade = [PRIMARY[200], PRIMARY[300], PRIMARY[400], PRIMARY[600], PRIMARY[800]][k % 5]
        clock = k * total
        for i, ms in enumerate(times):
            for ax, x in ((axes[0], clock), (axes[1], start[i, k])):
                ax.barh(i, ms, left=x, height=0.7, color=shade, edgecolor=BG, lw=0.8)
                if ms > 2:
                    ax.text(x + ms / 2, i, k + 1, ha="center", va="center", fontsize=8.5, color=BG if k > 2 else INK)
            clock += ms
    for ax, end, key in ((axes[0], n * total, "seq"), (axes[1], finish[-1].max(), "par")):
        ax.axvline(end, color=AMBER, lw=1.5, ls="--")
        ax.text(end + 1, 0, f"{end:.0f} ms", color=AMBER, fontsize=10, va="center", fontweight="bold")
        ax.set_xlim(0, n * total + 12)
        ax.set_xlabel(t("c12_ms"))
        ax.grid(axis="y", visible=False)
        title(ax, t(f"c12_gantt_{key}"), t(f"c12_gantt_{key}_sub"))
    axes[0].set_yticks(range(len(names)), [t(f"c12_f_{x}").replace("\n", " ") for x in names])
    axes[0].invert_yaxis()
    fig.tight_layout()
    plt.show()


def draw_contracts(pipeline, main, sub):
    """Fields given and needed by each filter, after the wish of ``check_contracts``."""
    fields = list(dict.fromkeys(x for f in pipeline.filters for x in sorted(f.gives) + sorted(f.needs)))
    known = set()
    fig, ax = plt.subplots(figsize=(9.6, 4.4))
    for i, f in enumerate(pipeline.filters):
        for j, x in enumerate(fields):
            face, text = NEUTRAL[100], ""
            if x in f.needs:
                face, text = (PRIMARY[200], t("c12_needs")) if x in known else (RED, t("c12_missing"))
            if x in f.gives:
                face, text = PRIMARY[600], t("c12_gives")
            ax.add_patch(plt.Rectangle((j - 0.47, i - 0.45), 0.94, 0.9, fc=face, ec="none"))
            ax.text(j, i, text, ha="center", va="center", fontsize=9, color=INK if face == PRIMARY[200] else BG)
        known |= f.gives
    ax.set(xlim=(-0.55, len(fields) - 0.45), ylim=(len(pipeline.filters) - 0.45, -0.55), xlabel=t("c12_field"))
    ax.set_xticks(range(len(fields)), fields, fontfamily="monospace")
    ax.set_yticks(range(len(pipeline.filters)), [f.name for f in pipeline.filters], fontfamily="monospace")
    ax.grid(False)
    ax.tick_params(length=0)
    ax.spines[:].set_visible(False)
    title(ax, main, sub)
    fig.tight_layout()
    plt.show()


def draw_deployments():
    """The same filters in one unit, or deployed one by one, with their data stores."""
    fig, axes = plt.subplots(2, 1, figsize=(10.8, 7.4))
    names = ["read_sales", "parse", "add_terms", "total_by_venue"]
    for ax, mode in zip(axes, ("one", "many")):
        d = Diagram(12.4, 4.0, title=t(f"c12_dep_{mode}"), subtitle=t(f"c12_dep_{mode}_sub"), ax=ax)
        xs = [1.7, 4.7, 7.7, 10.7]
        if mode == "one":
            d.zone(6.2, 2.85, 12.0, 1.7, kind="neutral", ls="-", fill=0.8)
        boxes = []
        for x, n in zip(xs, names):
            if mode == "many":
                d.zone(x, 2.85, 2.35, 1.7, kind="neutral", ls="-", fill=0.8)
            boxes.append(d.box(x, 2.85, t(f"c12_f_{n}"), w=1.8, h=0.95,
                               kind={"read_sales": "blue", "total_by_venue": "plum"}.get(n, "primary")))
        for a, b in zip(boxes, boxes[1:]):
            d.arrow(a, b, lw=2, color=None if mode == "one" else RED, ls="-" if mode == "one" else "--")
        for i, key in ((0, "sales"), (2, "terms"), (3, "settled")):
            store = d.db(xs[i], 0.75, t(f"c12_db_{key}"), w=1.9, h=1.1, kind="teal")
            if i == 3:
                d.arrow(boxes[i], store)
            else:
                d.arrow(store, boxes[i])
        d.check()
    fig.tight_layout()
    plt.show()


def forked_run(source):
    """Read and check the sales once, then feed both consumers. Returns ``(settlement, report, lines read)``."""
    shared = read_sales | parse | is_valid | is_paid
    checked = shared.run(source)
    priced = [compute_share.fn(add_terms.fn(r)) for r in checked]
    return total_by_venue.fn(priced), count_by_channel.fn(checked), shared.counts["read_sales"]
