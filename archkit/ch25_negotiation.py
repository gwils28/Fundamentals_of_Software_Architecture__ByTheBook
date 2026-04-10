"""Chapter 25: annotated dialogues, the price of availability, a small real measurement, calendars."""

import http.client
import sqlite3
import tempfile
import textwrap
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch

from .backbeat import STAGES, sale_opening
from .diagrams import KINDS, Diagram
from .i18n import fmt, t
from .plotting import AMBER, BG, BLUE, GREEN, INK, INK2, NEUTRAL, PRIMARY, RED, SECONDARY, title
from .sim import availability_series, downtime_minutes


# ------------------------------------------------------------------ dialogues
def _wrap(text, width):
    """Wrap a text without leaving a French punctuation mark alone at the start of a line."""
    for a, b in (("« ", "«\u00a0"), (" »", "\u00a0»"), (" ?", "\u00a0?"), (" !", "\u00a0!"), (" :", "\u00a0:")):
        text = text.replace(a, b)
    return textwrap.wrap(text, width)


def dialogue(turns, speakers, main=None, sub=None, ax=None, width=13.0, chars=62):
    """Draw an annotated conversation.

    ``turns``: list of (speaker index, label key, note key or None, "+" or "-" or None). The first
    speaker is on the left. Notes appear in the right margin, green with "+" or red with "-".
    """
    rows = []
    for who, key, note, sign in turns:
        said = _wrap(t(key), chars)
        remark = _wrap(t(note), 34) if note else []
        rows.append((who, said, remark, sign, max(0.42 + 0.27 * len(said), 0.27 * len(remark)) + 0.42))
    height = sum(r[-1] for r in rows) + 0.35
    d = Diagram(width, height, title=main, subtitle=sub, ax=ax, scale=0.82)
    y = height - 0.1
    for who, said, remark, sign, h in rows:
        face, edge, color = KINDS["neutral" if who == 0 else "plum"]
        w = 0.45 + 0.101 * max(len(s) for s in said)
        x0 = 0.1 if who == 0 else 8.6 - w
        bh = 0.24 + 0.27 * len(said)
        top = y - 0.24
        d.text(x0 + 0.08 if who == 0 else x0 + w - 0.08, y - 0.1, speakers[who], fontsize=8.5,
               color=edge if who else INK2, ha="left" if who == 0 else "right", fontweight="bold")
        d.ax.add_patch(FancyBboxPatch((x0, top - bh), w, bh, boxstyle="round,pad=0,rounding_size=0.14", fc=face,
                                      ec=edge, lw=1.1, zorder=3))
        d.text(x0 + 0.16, top - bh / 2, "\n".join(said), ha="left", fontsize=9.5, color=color, linespacing=1.25)
        if remark:
            tone = GREEN if sign == "+" else RED
            d.ax.plot([8.75, 9.0], [top - bh / 2] * 2, color=tone, lw=1.4)
            d.ax.add_patch(plt.Circle((9.17, top - bh / 2), 0.15, fc=tone, ec="none", zorder=3))
            d.text(9.17, top - bh / 2, "+" if sign == "+" else "–", color="white", fontsize=10, fontweight="bold")
            d.text(9.45, top - bh / 2, "\n".join(remark), ha="left", fontsize=8.8, color=tone, linespacing=1.2)
        y -= h
    if ax is None:
        d.show()
    else:
        d.check()


# ------------------------------------------------------------------ availability
#: Availability of each part needed by a purchase (invented); the bank belongs to someone else.
PURCHASE_PATH = {"catalogue": 0.9995, "seating": 0.9995, "orders": 0.9995, "payments": 0.9995, "bank": 0.999}


def nines(k):
    """Availability with ``k`` nines: 1 -> 0.9, 3 -> 0.999."""
    return 1 - 10.0**-k


def duration(minutes):
    """Readable duration in the current language: days, hours, minutes or seconds."""
    if minutes >= 2 * 1440:
        return t("c25_days", x=fmt(minutes / 1440, 1))
    if minutes >= 60:
        h, m = divmod(round(minutes), 60)
        return t("c25_hm", h=h, m=f"{m:02d}")
    if minutes >= 1:
        m, s = divmod(round(minutes * 60), 60)
        return t("c25_ms", m=m, s=f"{s:02d}")
    return t("c25_s", s=fmt(minutes * 60, 1))


def path_availability(own=None):
    """Availability of the whole purchase; ``own`` replaces the availability of our own parts."""
    return availability_series([a if own is None or n == "bank" else own for n, a in PURCHASE_PATH.items()])


def copies(k, single=0.99, common=0.02):
    """Availability of ``k`` redundant copies, when a share ``common`` of the failures hits them all.

    Beta-factor model of reliability engineering: a bad release, a shared network or a wrong
    configuration take every copy down together.
    """
    down = 1 - single
    return 1 - (common * down + ((1 - common) * down) ** k)


#: flow: (size of the flow, nines really needed). The cost triples with each nine beyond the second.
FLOWS = {"purchase": (10, 4), "catalogue": (8, 3), "venue_pages": (6, 3), "settlement": (6, 2), "reporting": (5, 2)}


def flow_cost(size, needed):
    return size * 3.0 ** (needed - 2)


def draw_nines():
    levels = np.arange(1, 7)
    minutes = [downtime_minutes(nines(int(k))) for k in levels]
    fig, ax = plt.subplots(figsize=(9.4, 4.2))
    colors = [GREEN if k <= 3 else AMBER if k == 4 else RED for k in levels]
    ax.barh(levels, minutes, color=colors, height=0.62, left=0.05)
    for k, m in zip(levels, minutes):
        ax.text(m * 1.25, k, duration(m), va="center", fontsize=11, fontweight="bold", color=INK,
                bbox=dict(fc=BG, ec="none", pad=1.5))
    for m, key in ((60, "hour"), (1440, "day"), (1, "minute")):
        ax.axvline(m, color=NEUTRAL[400], lw=1, ls=":")
        ax.text(m, 0.42, t("c25_mark_" + key), ha="center", va="bottom", fontsize=8.5, color=INK2,
                bbox=dict(fc=BG, ec="none", pad=1))
    ax.set_xscale("log")
    ax.set(xlim=(0.05, 1e6), ylim=(6.6, 0.1), xticks=[])
    ax.minorticks_off()
    ax.set_yticks(levels, [t("c25_nines_row", p=fmt(100 * nines(int(k)), max(0, int(k) - 2)), k=k) for k in levels])
    ax.grid(False)
    ax.spines["bottom"].set_visible(False)
    title(ax, t("c25_nines_title"), t("c25_nines_sub"))
    fig.tight_layout()
    plt.show()


def draw_flows():
    """Everything at five nines, against the level that each flow needs."""
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.4), width_ratios=[1.2, 1])
    d = Diagram(7.4, 5.0, title=t("c25_div_title"), ax=axes[0])
    kinds = {4: "danger", 3: "accent", 2: "primary"}
    for i, (name, (_, need)) in enumerate(FLOWS.items()):
        y = 4.45 - 0.93 * i
        d.box(1.75, y, t("c25_flow_" + name), w=3.1, h=0.68, kind=kinds[need], fontsize=9.5)
        d.text(3.55, y + 0.02, t("c25_flow_why_" + name), ha="left", fontsize=8.8)
    d.check()
    ax = axes[1]
    bottom, colors = np.zeros(2), {4: RED, 3: AMBER, 2: GREEN}
    for name, (size, need) in FLOWS.items():
        cost = np.array([flow_cost(size, 5), flow_cost(size, need)])
        ax.bar([0, 1], cost, bottom=bottom, color=[NEUTRAL[400], colors[need]], width=0.55, edgecolor=BG, lw=1.2)
        if cost[0] > 60:
            ax.text(0, bottom[0] + cost[0] / 2, t("c25_flow_" + name), ha="center", va="center", fontsize=8.5,
                    color="white")
        bottom += cost
    for x, total in enumerate(bottom):
        ax.text(x, total + 18, fmt(total, 0), ha="center", fontsize=12, fontweight="bold")
    ax.set_xticks([0, 1], [t("c25_div_all"), t("c25_div_each")])
    ax.set(ylabel=t("c25_div_y"), ylim=(0, 1080))
    ax.grid(axis="x", visible=False)
    title(ax, t("c25_div2_title"), t("c25_div2_sub"))
    fig.tight_layout()
    plt.show()


# ------------------------------------------------------------------ demonstration defeats discussion
MAIL_S = 0.03   #: time taken by our stand-in for the mail service


class _MailHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.server.down.is_set():
            self.send_response(503)
        else:
            time.sleep(MAIL_S)
            self.send_response(200)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, *args):
        pass


def _send(port):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    conn.request("POST", "/mail", body=b"ticket")
    status = conn.getresponse().status
    conn.close()
    return status == 200


def measure(mode, purchases=40, pause=0.0, outage=None):
    """Really send ``purchases`` e-mails to a local HTTP service, directly or through a durable queue.

    ``mode="call"``: the purchase calls the service and waits. ``mode="queue"``: it writes a row in an
    SQLite file (committed, so it survives a crash of the program) and one background worker calls the service,
    trying again after a failure. ``outage=(first, last)``: the service refuses the calls made while
    these purchases take place. Returns (wait of each caller, delay until sent), in ms; nan = never sent.
    """
    server = ThreadingHTTPServer(("127.0.0.1", 0), _MailHandler)
    server.down = threading.Event()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    port = server.server_address[1]
    wait, sent, started = np.zeros(purchases), np.full(purchases, np.nan), np.zeros(purchases)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "queue.db"
        db = sqlite3.connect(path)
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("CREATE TABLE queue (id INTEGER PRIMARY KEY, payload TEXT)")
        db.commit()

        def worker():
            own = sqlite3.connect(path)
            done = 0
            while done < purchases:
                row = own.execute("SELECT id FROM queue ORDER BY id LIMIT 1").fetchone()
                if row is None or not _send(port):
                    time.sleep(0.002)
                    continue
                own.execute("DELETE FROM queue WHERE id = ?", row)
                own.commit()
                sent[row[0]] = time.perf_counter()
                done += 1
            own.close()

        thread = threading.Thread(target=worker, daemon=True)
        if mode == "queue":
            thread.start()
        for i in range(purchases):
            if outage and i == outage[0]:
                server.down.set()
            if outage and i == outage[1]:
                server.down.clear()
            started[i] = time.perf_counter()
            if mode == "queue":
                db.execute("INSERT INTO queue VALUES (?, 'ticket')", (i,))
                db.commit()
            elif _send(port):
                sent[i] = time.perf_counter()
            wait[i] = time.perf_counter() - started[i]
            time.sleep(pause)
        if mode == "queue":
            thread.join(timeout=60)
        db.close()
    server.shutdown()
    server.server_close()
    return 1000 * wait, 1000 * (sent - started)


# ------------------------------------------------------------------ leadership
def draw_four_cs():
    d = Diagram(12.6, 5.4, title=t("c25_4c_title"), subtitle=t("c25_4c_sub"))
    for i, (key, kind) in enumerate((("communication", "primary"), ("collaboration", "blue"), ("clear", "accent"),
                                     ("concise", "plum"))):
        x = 1.65 + 3.1 * i
        d.box(x, 4.45, t(f"c25_4c_{key}"), w=2.85, h=0.8, kind=kind, fontsize=11, bold=True)
        d.box(x, 3.05, t(f"c25_4c_{key}_do"), w=2.85, h=1.25, kind="ghost", fontsize=9)
        d.box(x, 1.15, t(f"c25_4c_{key}_without"), w=2.85, h=1.25, kind="danger", fontsize=9)
        d.arrow((x, 2.4), (x, 1.8), color=RED, ls=":")
    d.text(6.3, 0.2, t("c25_4c_note"), fontsize=9.5, fontstyle="italic")
    d.show()


#: Synchronous steps between the click and the answer, in two designs of the same feature.
TANGLED = ["gateway", "router", "facade", "engine", "orders", "adapter", "bus", "payments", "bank"]
SIMPLE = ["orders", "payments", "bank"]


def path_figures(steps, step_ms=8, each=0.999):
    """(steps, added latency in ms, hours of downtime per year) of a synchronous path."""
    return len(steps), step_ms * len(steps), downtime_minutes(each ** len(steps)) / 60


def draw_complexity():
    fig, axes = plt.subplots(2, 1, figsize=(12.4, 5.9), height_ratios=[1.75, 1])
    d = Diagram(14, 3.5, title=t("c25_tangled"), ax=axes[0])
    boxes = [d.box(1.25 + 2.3 * (i if i < 5 else 9 - i), 2.6 if i < 5 else 1.0, t("c25_n_" + n), w=1.95, h=0.75,
                   kind="danger" if n not in SIMPLE else "neutral" if n == "bank" else "primary", fontsize=9)
             for i, n in enumerate(TANGLED)]
    for i, (a, b) in enumerate(zip(boxes, boxes[1:])):
        d.arrow(a, b)
    d.check()
    d = Diagram(14, 2.0, title=t("c25_simple"), ax=axes[1])
    boxes = [d.box(1.25 + 2.3 * i, 1.0, t("c25_n_" + n), w=1.95, h=0.75, fontsize=9,
                   kind="neutral" if n == "bank" else "primary") for i, n in enumerate(SIMPLE)]
    for a, b in zip(boxes, boxes[1:]):
        d.arrow(a, b)
    d.check()
    for ax, steps, y in ((axes[0], TANGLED, 1.8), (axes[1], SIMPLE, 1.0)):
        n, ms, hours = path_figures(steps)
        ax.text(11.8 if n > 5 else 7.4, y, t("c25_path", n=n, ms=ms, h=fmt(hours, 0)), fontsize=10, va="center",
                color=SECONDARY[800], bbox=dict(boxstyle="round,pad=0.5", fc=SECONDARY[50], ec=SECONDARY[400]))
    fig.tight_layout()
    plt.show()


#: option: (web requests/s, database queries/s, reads and writes per request, weeks of work)
OPTIONS = {
    "today": (700, 1000, 3.0, 1.0, 0),
    "mesh": (700, 1100, 3.0, 1.0, 40),
    "split": (700, 2000, 3.0, 1.0, 30),
    "grid": (700, 1000, 3.0, 0.0, 8),
    "cache": (700, 1000, 0.3, 1.0, 2),
}


def max_load(name):
    """(requests per second that the option withstands, name of the bottleneck)."""
    web, db, reads, writes, _ = OPTIONS[name]
    limits = {"web": web, "db": db / (reads + writes)}
    slowest = min(limits, key=limits.get)
    return limits[slowest], slowest


def draw_roadmap():
    """Pragmatic steps towards a vision: each one waits for its trigger."""
    d = Diagram(13, 3.9, title=t("c25_road_title"), subtitle=t("c25_road_sub"))
    d.arrow((0.3, 1.45), (12.8, 1.45), color=PRIMARY[600], lw=2.5)
    kinds = ["dark", "primary", "primary", "ghost"]
    for i, kind in enumerate(kinds):
        x = 1.75 + 3.15 * i
        d.box(x, 2.7, t(f"c25_road_{i}"), w=2.85, h=1.25, kind=kind, fontsize=9.5, bold=i == 0,
              ls="--" if i == 3 else "-")
        d.ax.plot([x, x], [1.45, 2.08], color=PRIMARY[600], lw=1.2)
        d.ax.scatter([x], [1.45], s=90, color=PRIMARY[700] if i < 3 else BG, edgecolors=PRIMARY[700], zorder=5)
        d.text(x, 0.75, t(f"c25_road_when_{i}"), fontsize=9.2, color=SECONDARY[800])
    d.show()


# ------------------------------------------------------------------ calendars (hours from 9 to 18)
DAY = (9.0, 18.0)
LUNCH = (12.5, 13.5)


def free_blocks(meetings):
    """Free intervals of a day, meetings given as (start, end), lunch excluded."""
    out, start = [], DAY[0]
    for a, b in sorted([*meetings, LUNCH, (DAY[1], DAY[1])]):
        if a > start:
            out.append((start, a))
        start = max(start, b)
    return out


def focus_hours(meetings, block=2.0, restart=0.25):
    """Hours of deep work: only blocks of at least ``block`` hours count, minus the time to get back into it."""
    return sum(b - a - restart for a, b in free_blocks(meetings) if b - a >= block - 1e-9)


def group(meetings):
    """Same meetings, packed right after lunch, then in the late afternoon, then in the early morning."""
    slots = [[LUNCH[1], 15.0, 1], [DAY[1], 16.5, -1], [DAY[0], LUNCH[0], 1]]
    out = []
    for length in sorted((b - a for a, b in meetings), reverse=True):
        for slot in slots:
            pos, limit, way = slot
            if abs(limit - pos) >= length - 1e-9:
                out.append((pos, pos + length) if way == 1 else (pos - length, pos))
                slot[0] = pos + way * length
                break
        else:
            raise ValueError("the day is full")
    return sorted(out)


def random_day(n, rng, length=0.5):
    """``n`` meetings of ``length`` hours, at random half-hours of the day, without overlap."""
    starts = [s for s in np.arange(DAY[0], DAY[1], length) if not LUNCH[0] <= s < LUNCH[1]]
    return sorted((float(s), float(s) + length) for s in rng.choice(starts, n, replace=False))


#: An ordinary week of the Seating team: (day, start, end, label).
WEEK = [(0, 10.0, 11.0, "plan"), (0, 15.0, 15.5, "sync"), (0, 16.5, 17.0, "budget"),
        (1, 11.0, 11.5, "sync"), (1, 14.5, 15.5, "demo"),
        (2, 10.0, 10.5, "vendor"), (2, 11.5, 12.0, "sync"), (2, 15.5, 16.5, "design"),
        (3, 10.5, 11.5, "budget"), (3, 14.5, 15.0, "sync"), (3, 16.0, 16.5, "vendor"),
        (4, 11.0, 12.0, "review"), (4, 15.0, 15.5, "sync")]
#: Meetings that an e-mail or the architect alone can replace.
OPTIONAL = ("budget", "vendor")


def tidy_week(week=tuple(WEEK)):
    """Drop the optional meetings for the team, group the others."""
    out = []
    for day in range(5):
        kept = [(a, b, n) for d, a, b, n in week if d == day and n not in OPTIONAL]
        names = [n for a, b, n in sorted(kept, key=lambda m: m[0] - m[1])]
        lengths = sorted(((a, b) for a, b, _ in kept), key=lambda m: m[0] - m[1])
        for (a, b), name in zip(sorted(group(lengths), key=lambda m: m[0] - m[1]), names):
            out.append((day, a, b, name))
    return out


def week_focus(week):
    return sum(focus_hours([(a, b) for d, a, b, _ in week if d == day]) for day in range(5))


def draw_week(week, ax, main):
    for day in range(5):
        mine = [(a, b) for d, a, b, _ in week if d == day]
        for a, b in free_blocks(mine):
            deep = b - a >= 2 - 1e-9
            ax.add_patch(plt.Rectangle((day + 0.04, a), 0.92, b - a, fc=PRIMARY[200] if deep else NEUTRAL[100],
                                       ec="none"))
        ax.add_patch(plt.Rectangle((day + 0.04, LUNCH[0]), 0.92, LUNCH[1] - LUNCH[0], fc=BG, ec=NEUTRAL[200]))
    for d, a, b, name in week:
        color = AMBER if name in OPTIONAL else BLUE
        ax.add_patch(plt.Rectangle((d + 0.04, a), 0.92, b - a, fc=color, ec=BG, lw=1))
        ax.text(d + 0.5, (a + b) / 2, t("c25_m_" + name), ha="center", va="center", fontsize=7.8, color="white")
    ax.set(xlim=(0, 5), ylim=(DAY[1], DAY[0]), yticks=range(9, 19))
    ax.set_yticks(range(9, 19), [t("c25_hour", h=h) for h in range(9, 19)])
    ax.set_xticks(np.arange(5) + 0.5, [t(f"c25_day_{d}") for d in range(5)])
    ax.tick_params(length=0)
    ax.grid(False)
    ax.spines[:].set_visible(False)
    title(ax, main, t("c25_week_sub", h=fmt(week_focus(week), 1)))


def draw_filter():
    """Should I attend this meeting?"""
    d = Diagram(12.8, 6.0, title=t("c25_filter_title"), subtitle=t("c25_filter_sub"))
    questions = [d.box(2.3 + 3.35 * i, 4.4, t(f"c25_filter_q{i}"), w=2.75, h=1.25, kind="accent", fontsize=9.5)
                 for i in range(3)]
    answers = [d.box(2.3 + 3.35 * i, 1.7, t(f"c25_filter_a{i}"), w=2.75, h=1.25, kind="ghost", fontsize=9)
               for i in range(3)]
    go = d.box(11.75, 2.2, t("c25_filter_go"), w=1.9, h=1.6, kind="primary", fontsize=9.5, bold=True)
    for a, b in zip(questions, questions[1:]):
        d.arrow(a, b, t("c25_yes"))
    for q, a in zip(questions, answers):
        d.arrow(q, a)
        d.text(q.x + 0.35, 3.05, t("c25_no"), fontsize=9, fontstyle="italic")
    d.arrow(questions[2].right, go.top, curve=-0.25)
    d.text(11.75, 4.35, t("c25_yes"), fontsize=9, fontstyle="italic")
    d.show()


# ------------------------------------------------------------------ exercises
def lost_requests(start, minutes, stage="network"):
    """Requests lost by an outage of ``minutes`` that begins ``start`` seconds after a sale opens
    (``start=None``: on an ordinary day)."""
    s = STAGES[stage]
    if start is None:
        return s["normal_rps"] * minutes * 60
    rate = sale_opening(s["normal_rps"], s["peak_rps"], opens_at=0)
    x = np.linspace(start, start + minutes * 60, 2001)
    return float(np.trapezoid(rate(x), x))


def lookup_ms(rows, indexed, tries=30):
    """Median time to find the tickets of one customer in an SQLite table, in ms (real measurement)."""
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE tickets (id INTEGER PRIMARY KEY, customer INTEGER, seat TEXT)")
    db.executemany("INSERT INTO tickets (customer, seat) VALUES (?, 'A1')", ((i // 4,) for i in range(rows)))
    if indexed:
        db.execute("CREATE INDEX by_customer ON tickets (customer)")
    db.commit()
    times = []
    for i in range(tries):
        t0 = time.perf_counter()
        found = db.execute("SELECT id, seat FROM tickets WHERE customer = ?", (rows // 4 - 1 - i,)).fetchall()
        times.append(time.perf_counter() - t0)
        assert len(found) == 4
    db.close()
    return 1000 * float(np.median(times))


