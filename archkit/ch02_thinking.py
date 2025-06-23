"""Chapter 2: architecture or design, breadth of knowledge, topics or queues, bottleneck trap."""

import networkx as nx
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Polygon, Wedge

from .diagrams import Diagram
from .i18n import t
from .plotting import (AMBER, BG, BLUE, GREEN, INK, INK2, NEUTRAL, PLUM, PRIMARY, RED, SECONDARY, SEQ, TEAL,
                       TITLE_FONT, title)

# ------------------------------------------------------------------ architecture or design
CRITERIA = ("strategy", "effort", "tradeoffs")
#: Scores from 0 (design) to 10 (architecture) of Backbeat decisions on the three criteria. Teaching values.
DECISIONS = {
    "button": (1, 1, 1),
    "index": (2, 1, 3),
    "split_class": (2, 2, 2),
    "ui_framework": (5, 6, 5),
    "barcode": (6, 9, 4),
    "events": (7, 6, 8),
    "database": (7, 8, 7),
    "microservices": (9, 9, 10),
}


def position(scores, weights=(1, 1, 1)):
    """Place of a decision between design (0) and architecture (10): weighted mean of the criteria."""
    return float(np.average(scores, weights=weights))


def spectrum_figure(decisions=None):
    """One line per decision: the three criteria, and their mean as a large dot."""
    decisions = decisions or DECISIONS
    names = sorted(decisions, key=lambda n: position(decisions[n]))
    fig, ax = plt.subplots(figsize=(10.5, 0.52 * len(names) + 1.5))
    shades = LinearSegmentedColormap.from_list("c2_spectrum", ["#C9D8E8", BG, PRIMARY[200]])
    ax.imshow(np.linspace(0, 1, 256)[None, :], cmap=shades, extent=(0, 10, -0.6, len(names) - 0.4), aspect="auto",
              alpha=0.8, zorder=0)
    marks = (("s", PLUM), ("^", TEAL), ("D", AMBER))
    for y, name in enumerate(names):
        s, mean = decisions[name], position(decisions[name])
        ax.plot([min(s), max(s)], [y, y], color=NEUTRAL[400], lw=1.5, zorder=2)
        ax.scatter([mean], [y], s=230, color=GREEN if mean > 5 else BLUE, zorder=3, alpha=0.9)
        for k, (marker, color) in enumerate(marks):
            ax.scatter([s[k]], [y + 0.24 * (k - 1)], s=38, marker=marker, color=color, zorder=4)
    for (marker, color), crit in zip(marks, CRITERIA):
        ax.scatter([], [], s=38, marker=marker, color=color, label=t(f"c2_crit_{crit}"))
    ax.scatter([], [], s=150, color=NEUTRAL[400], label=t("c2_crit_mean"))
    ax.set_yticks(range(len(names)), [t(f"c2_dec_{n}") for n in names], fontsize=9.5)
    ax.set_xlim(0, 10.15)
    ax.set_ylim(-0.6, len(names) - 0.4)
    ax.set_xticks([0, 5, 10], [t("c2_axis_design"), t("c2_axis_grey"), t("c2_axis_archi")], fontsize=10)
    for label, ha in zip(ax.get_xticklabels(), ("left", "center", "right")):
        label.set_ha(ha)
    ax.grid(False)
    ax.legend(loc="upper left", bbox_to_anchor=(0.0, 1.0))
    title(ax, t("c2_spec_title"), t("c2_spec_sub"))
    fig.tight_layout()
    plt.show()


def ripple(graph):
    """``{module: (direct, indirect)}``: modules to adapt, and to test again, when its interface changes."""
    out = {}
    for name in graph:
        direct = set(graph.predecessors(name))
        out[name] = (len(direct), len(nx.ancestors(graph, name) - direct))
    return out


# ------------------------------------------------------------------ knowledge
def pyramid(ax, known, aware, main):
    """Knowledge pyramid. ``known``, ``aware``: heights (0 to 1) of the two upper levels, from the top."""
    def half_width(depth):
        return 1.5 * depth

    cuts = [0, known, known + aware, 1]
    fills = [PRIMARY[700], PRIMARY[200], NEUTRAL[200]]
    for (a, b), fill in zip(zip(cuts, cuts[1:]), fills):
        ax.add_patch(Polygon([(-half_width(a), 1 - a), (half_width(a), 1 - a), (half_width(b), 1 - b),
                              (-half_width(b), 1 - b)], fc=fill, ec=BG, lw=2.5))
    edge = known + aware
    w = half_width(edge)
    ax.text(0, 1 - known - aware * 0.55, t("c2_pyr_aware"), ha="center", va="center", fontsize=9, color=PRIMARY[900])
    ax.text(0, (1 - edge) / 2, t("c2_pyr_unknown"), ha="center", va="center", fontsize=9, color=INK2)
    ax.annotate(t("c2_pyr_known"), (half_width(known) * 0.5, 1 - known * 0.7), (0.55, 0.96), fontsize=9, color=INK2,
                va="center", arrowprops=dict(arrowstyle="-", color=NEUTRAL[400]))
    style = dict(arrowstyle="<|-|>", color=SECONDARY[600], lw=1.8, shrinkA=0, shrinkB=0)
    ax.annotate("", (-w - 0.05, 1 - edge), (w + 0.05, 1 - edge), arrowprops=style)
    ax.text(-w - 0.12, 1 - edge, t("c2_pyr_breadth"), ha="right", va="center", fontsize=9.5, color=SECONDARY[700],
            fontweight="bold")
    ax.annotate("", (-half_width(known) - 0.12, 1.0), (-half_width(known) - 0.12, 1 - known), arrowprops=style)
    ax.text(-half_width(known) - 0.22, 1 - known / 2, t("c2_pyr_depth"), ha="right", va="center", fontsize=9.5,
            color=SECONDARY[700], fontweight="bold")
    ax.set_xlim(-2.05, 1.75)
    ax.set_ylim(-0.02, 1.08)
    ax.axis("off")
    title(ax, main)


def breadth_value(breadth, rng, catalogue=60, budget=100.0, noise=1.2, trials=20_000):
    """Quality of the technique chosen by someone who shares a learning budget between ``breadth`` topics.

    Each problem gives a suitability in [0, 1] to every technique. The person only considers the ones
    they know, and estimates them with an error that shrinks with the hours spent on each.
    Returns ``(suitability, suitability * mastery)``: the value of a chooser, and of someone who must
    also build with the chosen technique (mastery = 1 - exp(-hours / 10)).
    """
    if not 1 <= breadth <= catalogue:
        raise ValueError("breadth must be between 1 and the size of the catalogue")
    hours = budget / breadth
    fit = rng.uniform(0, 1, (trials, breadth))
    seen = fit + rng.normal(0, noise / np.sqrt(hours), fit.shape)
    chosen = fit[np.arange(trials), seen.argmax(axis=1)].mean()
    return float(chosen), float(chosen * (1 - np.exp(-hours / 10)))


#: Technical risks: how often per year, cost of one occurrence (thousands of euros), fear in meetings (0-10).
RISKS = {
    "venue_offline": (0.05, 8, 9),
    "opening_crash": (1.5, 60, 6),
    "double_sale": (6, 2, 5),
    "bank_down": (3, 15, 7),
    "bad_deploy": (12, 4, 3),
    "schema_change": (4, 5, 2),
}


def exposure(name):
    """Expected yearly cost of a risk, in thousands of euros."""
    frequency, cost, _ = RISKS[name]
    return frequency * cost


def topics_known(hours, years=4, per_topic=2.0, half_life=1.0, days=220):
    """Number of topics one can discuss, day after day.

    ``hours``: function of the working day (0 to ``days - 1``) giving the hours spent learning that day.
    A topic takes ``per_topic`` hours; half of them are forgotten after ``half_life`` years.
    """
    keep = 0.5 ** (1 / (half_life * days))
    level, out = 0.0, []
    for day in range(years * days):
        level = level * keep + hours(day % days) / per_topic
        out.append(level)
    return np.arange(1, years * days + 1) / days, np.array(out)


# ------------------------------------------------------------------ radar
QUADRANTS = ("techniques", "tools", "platforms", "languages")
RINGS = ("adopt", "trial", "assess", "hold")
#: Personal radar of Backbeat's architect: (quadrant, ring, label key).
RADAR = [
    ("techniques", "adopt", "adr"), ("techniques", "trial", "events"), ("techniques", "trial", "fitness"),
    ("techniques", "assess", "grid"), ("techniques", "hold", "forums"),
    ("tools", "adopt", "ci"), ("tools", "trial", "tracing"), ("tools", "assess", "chaos"), ("tools", "hold", "wiki"),
    ("platforms", "adopt", "postgres"), ("platforms", "trial", "broker"), ("platforms", "assess", "serverless"),
    ("platforms", "assess", "edge"),
    ("languages", "adopt", "python"), ("languages", "trial", "typescript"), ("languages", "assess", "rust"),
    ("languages", "hold", "jquery"),
]


def radar_figure(blips=None, main=None, sub=None):
    """Radar with four quadrants and four rings; the numbered dots are listed on each side."""
    blips = blips or RADAR
    fig, ax = plt.subplots(figsize=(11.5, 6.6))
    radii = (1.5, 2.5, 3.4, 4.2)
    fills = (PRIMARY[200], PRIMARY[100], NEUTRAL[100], NEUTRAL[200])
    colors = dict(zip(QUADRANTS, (GREEN, BLUE, AMBER, PLUM)))
    start = {"techniques": 90, "tools": 0, "platforms": 180, "languages": 270}
    for r, fill in list(zip(radii, fills))[::-1]:
        ax.add_patch(Wedge((0, 0), r, 0, 360, fc=fill, ec=BG, lw=1.5))
    ax.plot([-4.2, 4.2], [0, 0], color=BG, lw=5)
    ax.plot([0, 0], [-4.2, 4.2], color=BG, lw=5)
    inner = 0.0
    for r, ring in zip(radii, RINGS):
        ax.text((inner + r) / 2, 0, t(f"c2_ring_{ring}"), ha="center", va="center", fontsize=7.5, color=INK2,
                fontweight="bold", bbox=dict(fc=BG, ec="none", pad=1.2, alpha=0.9), zorder=5)
        inner = r
    number = 0
    for quadrant in QUADRANTS:
        mine = [b for b in blips if b[0] == quadrant]
        left = quadrant in ("techniques", "platforms")
        top = quadrant in ("techniques", "tools")
        x, y = (-9.4 if left else 5.0), (3.9 if top else -0.9)
        ax.text(x, y, t(f"c2_quad_{quadrant}"), fontfamily=TITLE_FONT, fontweight=800, fontsize=11,
                color=colors[quadrant])
        for ring in RINGS:
            here = [b for b in mine if b[1] == ring]
            k = RINGS.index(ring)
            r = (radii[k] + (radii[k - 1] if k else 0.35)) / 2
            for j, blip in enumerate(here):
                number += 1
                y -= 0.52
                angle = np.radians(start[quadrant] + 90 * (j + 1) / (len(here) + 1) + (12 if k % 2 else -12))
                ax.scatter([r * np.cos(angle)], [r * np.sin(angle)], s=230, color=colors[quadrant], zorder=6)
                ax.text(r * np.cos(angle), r * np.sin(angle), number, ha="center", va="center", fontsize=8,
                        color=BG, fontweight="bold", zorder=7)
                ax.text(x, y, f"{number}. {t('c2_blip_' + blip[2])}", fontsize=9, color=INK)
    ax.set_xlim(-9.5, 9.6)
    ax.set_ylim(-4.4, 4.5)
    ax.set_aspect("equal")
    ax.axis("off")
    title(ax, main or t("c2_radar_title"), sub or t("c2_radar_sub"))
    fig.tight_layout()
    plt.show()


# ------------------------------------------------------------------ topics or queues
#: Fields of the "ticket sold" message that each consumer really needs.
NEEDS = {
    "tickets": {"order_id", "seat", "customer_name", "customer_email"},
    "settlement": {"order_id", "venue_id", "amount", "bank_reference"},
    "reporting": {"venue_id", "amount", "sold_at"},
}
CONSUMER_S = {"tickets": 0.045, "settlement": 0.035, "reporting": 0.090}  #: seconds per message


def excess_fields(needs):
    """``{consumer: fields it receives without needing them}`` when all share one message."""
    union = set().union(*needs.values())
    return {name: union - mine for name, mine in needs.items()}


def scale_consumers(policy, rng, minutes=60, normal=5.0, peak=80.0, decay_min=10.0, max_workers=12):
    """Backlog of the three consumers while a sale opens at minute 10, in steps of one second.

    ``policy``: ``"fixed"`` (two workers each), ``"same"`` (the only signal is the publishing rate: every
    consumer gets the same number of workers, sized for the average consumer) or ``"own"`` (each queue is
    measured and scaled on its own). Workers are adjusted every 30 seconds.
    Returns ``(minutes, {consumer: backlog}, {consumer: workers})``.
    """
    if policy not in ("fixed", "same", "own"):
        raise ValueError(f"unknown policy {policy!r}")
    n = minutes * 60
    sec = np.arange(n)
    rate = np.where(sec < 600, normal, normal + (peak - normal) * np.exp(-(sec - 600) / (60 * decay_min)))
    published = rng.poisson(rate)
    mean_service = np.mean(list(CONSUMER_S.values()))
    backlog = {c: np.zeros(n) for c in CONSUMER_S}
    workers = {c: np.zeros(n) for c in CONSUMER_S}
    for c, service in CONSUMER_S.items():
        waiting, team = 0.0, 2
        for i in range(n):
            if i % 30 == 0 and i and policy != "fixed":
                inflow = published[max(0, i - 30):i].mean()
                if policy == "same":
                    need = inflow * mean_service
                else:
                    need = (inflow + waiting / 60) * service
                team = int(np.clip(np.ceil(need * 1.1), 1, max_workers))
            waiting = max(0.0, waiting + published[i] - team / service)
            backlog[c][i], workers[c][i] = waiting, team
    return sec / 60, backlog, workers


#: Judgement (0 to 5) of three ways to distribute "ticket sold". Teaching values, discussed in the lecture.
CHANNELS = {
    "topic": {"extensibility": 5, "decoupling": 5, "secrecy": 1, "contracts": 1, "scaling": 2, "simplicity": 4},
    "queues": {"extensibility": 2, "decoupling": 2, "secrecy": 5, "contracts": 5, "scaling": 5, "simplicity": 3},
    "exchange": {"extensibility": 4, "decoupling": 4, "secrecy": 3, "contracts": 2, "scaling": 5, "simplicity": 2},
}


# ------------------------------------------------------------------ bottleneck trap
TEAM_DAYS = 25.0     #: five developers, five days a week
STORY_DAYS = 5.0     #: ordinary work in one story
CRITICAL_DAYS = 2.0  #: extra work when the story touches the critical code


def deliveries(owner, rng, share=0.3, availability=1.25, weeks=26, learning_weeks=8, learning=1.5):
    """Weeks at which stories are delivered, when a ``share`` of them touches the critical code.

    ``owner="architect"``: only the architect, ``availability`` days a week, writes the critical part.
    ``owner="team"``: the team writes it (slower during ``learning_weeks``), and the architect spends
    their days on ordinary stories.
    Returns ``(ready, delivered)``: week when the ordinary work ends, week of delivery.
    """
    if owner not in ("architect", "team"):
        raise ValueError(f"unknown owner {owner!r}")
    critical = rng.random(int(3 * weeks * TEAM_DAYS / STORY_DAYS)) < share
    if owner == "team":
        now, done = 0.0, []
        for c in critical:
            extra = CRITICAL_DAYS * (learning if now < learning_weeks else 1.0) if c else 0.0
            now += (STORY_DAYS + extra) / (TEAM_DAYS + availability)
            done.append(now)
        done = np.array(done)
        return done[done <= weeks], done[done <= weeks]
    ready = np.arange(1, len(critical) + 1) * STORY_DAYS / TEAM_DAYS
    delivered, free = ready.copy(), 0.0
    for i in np.nonzero(critical)[0]:
        free = max(free, ready[i]) + CRITICAL_DAYS / availability
        delivered[i] = free
    keep = ready <= weeks
    return ready[keep], delivered[keep]


def architect_load(share, availability=1.25):
    """Critical work arriving each week divided by the days the architect can give it."""
    return share * TEAM_DAYS / STORY_DAYS * CRITICAL_DAYS / availability


# ------------------------------------------------------------------ figures of lecture 2
def channel_panel(ax, kind, main, loyalty=False):
    """Draw "ticket sold" sent through a topic or through queues, optionally with a new recipient.

    With ``loyalty=True`` the colours show what must change: green = added, red = modified, grey = same.
    """
    names = ["tickets", "settlement", "reporting"] + (["loyalty"] if loyalty else [])
    d = Diagram(7, 4.6, title=main, ax=ax)
    ys = np.linspace(4.0, 0.7, len(names)) if loyalty else np.linspace(3.8, 0.9, 3)
    mid = float(np.mean(ys))
    base = "neutral" if loyalty else "primary"
    source = d.box(0.95, mid, t("bb_orders"), w=1.6, kind="danger" if loyalty and kind == "queues" else base)
    if kind == "topic":
        hub = d.queue(3.5, mid, t("c2_topic_label"), w=2.0, kind="neutral" if loyalty else "accent")
        d.arrow(source, hub, ls="--")
    for y, name in zip(ys, names):
        new = name == "loyalty"
        label = t("c2_loyalty") if new else t("bb_" + name)
        look = "primary" if new else ("neutral" if loyalty else "blue")
        box = d.box(6.05, y, label, w=1.75, h=0.7, kind=look)
        if kind == "topic":
            d.arrow(hub, box, ls="--", src="right", dst="left")
        else:
            q = d.queue(3.6, y, "", w=1.5, h=0.5, kind=look if loyalty else "accent")
            d.arrow(source, q, ls="--", src="right", dst="left")
            d.arrow(q, box, ls="--")
    d.check()


def exchange_figure():
    """Third option: the sender publishes to an exchange, which copies messages to one queue per recipient."""
    d = Diagram(12, 5, title=t("c2_exch_title"), subtitle=t("c2_exch_sub"))
    source = d.box(1.1, 2.6, t("bb_orders"), w=1.8, kind="primary")
    hub = d.box(4.0, 2.6, t("c2_x_exchange"), w=1.7, h=1.1, kind="accent", bold=True)
    d.arrow(source, hub, ls="--")
    for y, name in zip((4.3, 2.6, 0.9), CONSUMER_S):
        q = d.queue(7.3, y, "", w=1.9, h=0.55)
        box = d.box(10.5, y, t("bb_" + name), w=2.1, h=0.75, kind="blue")
        d.arrow(hub, q, ls="--", src="right", dst="left")
        d.arrow(q, box, ls="--")
    d.note(2.6, 4.2, t("c2_exch_note"))
    d.note(2.6, 0.9, t("c2_exch_note2"))
    d.show()


def fields_figure(needs=None, main=None, sub=None):
    """Who receives which field: needed, received without need, not received (shared message)."""
    needs = needs or NEEDS
    fields = sorted(set().union(*needs.values()), key=lambda f: (-sum(f in n for n in needs.values()), f))
    fig, ax = plt.subplots(figsize=(10.5, 0.6 * len(needs) + 2.0))
    for i, mine in enumerate(needs.values()):
        for j, field in enumerate(fields):
            ok = field in mine
            ax.add_patch(plt.Rectangle((j + 0.04, i + 0.05), 0.92, 0.9, fc=PRIMARY[200] if ok else "#F2DAD8",
                                       ec=GREEN if ok else RED, lw=1.2))
            ax.text(j + 0.5, i + 0.5, t("c2_fields_need") if ok else t("c2_fields_excess").replace(" ", "\n", 1),
                    ha="center", va="center", fontsize=7.5, color=PRIMARY[900] if ok else "#5E1F1B")
    ax.set_xlim(0, len(fields))
    ax.set_ylim(len(needs), 0)
    ax.set_xticks(np.arange(len(fields)) + 0.5, [t(f"c2_field_{f}") for f in fields])
    ax.set_yticks(np.arange(len(needs)) + 0.5, [t("c2_partner" if n == "partner" else "bb_" + n) for n in needs],
                  fontsize=10)
    ax.tick_params(length=0)
    ax.grid(False)
    ax.spines[:].set_visible(False)
    title(ax, main or t("c2_fields_title"), sub or t("c2_fields_sub"))
    fig.tight_layout()
    plt.show()


def channels_figure():
    """Heatmap of the three set-ups on six criteria."""
    keys = list(next(iter(CHANNELS.values())))
    m = np.array([[row[k] for k in keys] for row in CHANNELS.values()])
    fig, ax = plt.subplots(figsize=(9.5, 3.4))
    ax.imshow(m, cmap=SEQ, vmin=0, vmax=6, aspect="auto")
    for (i, j), v in np.ndenumerate(m):
        ax.text(j, i, v, ha="center", va="center", fontsize=11, color=BG if v >= 4 else INK)
    ax.set_xticks(range(len(keys)), [t(f"c2_k_{k}") for k in keys])
    ax.set_yticks(range(len(m)), [t(f"c2_ch_{c}") for c in CHANNELS], fontsize=10)
    ax.tick_params(length=0)
    ax.grid(False)
    ax.spines[:].set_visible(False)
    title(ax, t("c2_cmp_title"), t("c2_cmp_sub"))
    fig.tight_layout()
    plt.show()


def ahead_figure():
    """Four iterations: the team on the critical path, the architect on work nobody waits for."""
    d = Diagram(13, 4.4, title=t("c2_ahead_title"), subtitle=t("c2_ahead_sub"))
    d.text(0.75, 2.85, t("c2_row_team"), fontsize=10.5, fontweight="bold")
    d.text(0.75, 1.05, t("c2_row_archi"), fontsize=10.5, fontweight="bold")
    previous = None
    for i in range(4):
        x = 2.95 + 2.85 * i
        d.zone(x, 2.0, 2.7, 3.9, t("c2_iter", n=i + 1))
        box = d.box(x, 2.85, t(f"c2_team_{i}"), w=2.4, h=0.85, kind="primary")
        if previous:
            d.arrow(previous, box, color=GREEN)
        previous = box
        d.box(x, 1.15, t(f"c2_archi_{i}"), w=2.4, h=0.95, kind="blue", fontsize=9)
        d.text(x, 0.4, t(f"c2_kind_{i}"), fontsize=8.5, fontstyle="italic")
    d.show()
