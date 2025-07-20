"""Chapter 4: what an architectural characteristic is, and why characteristics fight each other."""

from itertools import product

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon

from .backbeat import STAGES
from .diagrams import Diagram
from .i18n import fmt, t
from .plotting import AMBER, BG, BLUE, DIV, GREEN, INK, INK2, NEUTRAL, PLUM, PRIMARY, RED, SECONDARY, title
from .sim import fifo_queue, lognormal_times, poisson_arrivals

# ------------------------------------------------------------------ three criteria
CRITERIA = ("nondomain", "structure", "critical")
#: Sentences heard at Backbeat ("network" stage) and the criteria they meet, in the order of CRITERIA.
CANDIDATES = {
    "peak": (1, 1, 1),
    "lost": (1, 1, 1),
    "cards": (1, 1, 1),
    "sameday": (1, 1, 1),
    "https": (1, 0, 1),
    "twoclouds": (1, 1, 0),
    "dutch": (1, 0, 0),
    "hold": (0, 1, 1),
    "monday": (0, 0, 1),
    "button": (0, 0, 0),
}


def is_characteristic(marks):
    """A requirement is an architectural characteristic when it meets the three criteria."""
    return all(marks)


def criteria_figure(candidates=None, prefix="c4_cand_", stage="network"):
    """One row per sentence, one column per criterion, and the verdict."""
    candidates = candidates or CANDIDATES
    n = len(candidates)
    fig, ax = plt.subplots(figsize=(12, 0.5 * n + 1.5))
    for i, (name, marks) in enumerate(candidates.items()):
        good = is_characteristic(marks)
        if good:
            ax.axhspan(i - 0.5, i + 0.5, color=PRIMARY[100], lw=0)
        ax.text(-0.1, i, t(prefix + name), ha="right", va="center", fontsize=10, color=INK)
        for j, ok in enumerate(marks):
            ax.scatter(j + 0.6, i, s=190, color=GREEN if ok else BG, ec=GREEN if ok else NEUTRAL[400], lw=1.4,
                       zorder=3)
        ax.text(3.35, i, t(f"c4_out_{name}"), va="center", fontsize=10, color=PRIMARY[800] if good else INK2,
                fontweight="bold" if good else "normal")
    for j, criterion in enumerate(CRITERIA):
        ax.text(j + 0.6, -0.95, t(f"c4_crit_{criterion}"), ha="center", va="center", fontsize=9.5, color=INK2,
                fontweight="bold")
    ax.set_xlim(-4.6, 6.6)
    ax.set_ylim(n - 0.5, -1.5)
    ax.axis("off")
    title(ax, t("c4_crit_title"), t("c4_crit_sub", stage=t(f"c4_stage_{stage}")))
    fig.tight_layout()
    plt.show()


# ------------------------------------------------------------------ design or structure
WORKERS = 16          #: requests processed at the same time by one server
REQUEST_S = 0.040     #: time of a request before any optimisation
TUNED_S = 0.025       #: the same request after careful design work (index, cache, fewer queries)
SHARED_DB_RPS = 4000  #: requests per second that one shared database can serve
SHARD_LOSS = 0.10     #: capacity lost when the data is divided by festival (uneven shards, extra routing)


def capacity(servers, variant):
    """Requests per second served by ``servers`` machines, for four ways to build Backbeat."""
    if variant == "single":
        return WORKERS / REQUEST_S + 0 * np.asarray(servers, float)
    if variant == "tuned":
        return WORKERS / TUNED_S + 0 * np.asarray(servers, float)
    grown = np.asarray(servers, float) * WORKERS / TUNED_S
    if variant == "copies":
        return np.minimum(grown, SHARED_DB_RPS)
    if variant == "shards":
        return grown * np.where(np.asarray(servers) > 1, 1 - SHARD_LOSS, 1)
    raise ValueError(f"unknown variant {variant!r}")


def capacity_figure():
    """The four ways to build Backbeat against the three peaks."""
    servers = np.arange(1, 17)
    fig, ax = plt.subplots(figsize=(10.5, 5.6))
    for variant, color in (("single", NEUTRAL[500]), ("tuned", BLUE), ("copies", AMBER), ("shards", GREEN)):
        values = capacity(servers, variant)
        ax.plot(servers, values, color=color, lw=2.6, marker="o", ms=4)
        dy = {"shards": 1.06, "copies": 0.94}.get(variant, 1.0)
        ax.text(16.3, values[-1] * dy, t(f"c4_cap_{variant}"), color=color, va="center", fontweight="bold")
    for name, stage in STAGES.items():
        ax.plot([0.5, 16], [stage["peak_rps"]] * 2, color=PLUM, ls=":", lw=1.6)
        below = name == "network"
        ax.text(1.2, stage["peak_rps"] * (0.95 if below else 1.06), color=PLUM, fontsize=9.5,
                va="top" if below else "bottom",
                s=t("c4_cap_peak", stage=t(f"c4_stage_{name}"), rps=fmt(stage["peak_rps"], 0)))
    ax.set_yscale("log")
    ax.set_yticks([100, 1000, 10000], [fmt(v, 0) for v in (100, 1000, 10000)])
    ax.set_xlim(0.5, 21.5)
    ax.set_xticks([1, 4, 8, 12, 16])
    ax.set_ylim(30, 14000)
    ax.set_xlabel(t("c4_cap_x"))
    ax.set_ylabel(t("c4_cap_y"))
    title(ax, t("c4_cap_title"), t("c4_cap_sub"))
    fig.tight_layout()
    plt.show()


# ------------------------------------------------------------------ iceberg, families
def iceberg():
    """Explicit characteristics above the water, implicit ones below."""
    fig, ax = plt.subplots(figsize=(11, 6.6))
    ax.axhspan(-6.2, 0, color="#DCE6F1", lw=0, zorder=0)
    ax.plot([0, 12], [0, 0], color="#3A6EA5", lw=2, zorder=1)
    ax.add_patch(Polygon([(3.4, 0), (4.6, 1.7), (5.5, 2.2), (6.3, 3.0), (7.4, 1.9), (8.0, 1.3), (8.7, 0)],
                         fc=BG, ec=NEUTRAL[400], lw=1.5, zorder=2))
    ax.add_patch(Polygon([(3.4, 0), (8.7, 0), (10.2, -1.5), (9.8, -3.2), (8.3, -4.9), (6.2, -5.8), (3.9, -5.0),
                          (2.1, -3.3), (1.9, -1.5)], fc=PRIMARY[100], ec=PRIMARY[600], lw=1.5, zorder=2))
    ax.text(6.1, 1.75, t("c4_ice_peak"), ha="center", va="center", fontsize=10, zorder=3, color=INK)
    ax.text(6.1, 0.6, t("c4_ice_sameday"), ha="center", va="center", fontsize=10, zorder=3, color=INK)
    for x, y, key in ((4.1, -1.2, "available"), (8.0, -1.2, "secure"), (4.1, -2.75, "integrity"),
                      (8.0, -2.75, "maintain"), (6.1, -4.4, "legal")):
        ax.text(x, y, t(f"c4_ice_{key}"), ha="center", va="center", fontsize=10, zorder=3, color=PRIMARY[900])
    ax.text(0.2, 0.35, t("c4_ice_above"), fontsize=10, color=INK2, fontweight="bold", va="bottom")
    ax.text(0.2, -0.35, t("c4_ice_below"), fontsize=10, color="#1E3A5A", fontweight="bold", va="top")
    ax.set_xlim(0, 12)
    ax.set_ylim(-6.2, 3.3)
    ax.axis("off")
    title(ax, t("c4_ice_title"), t("c4_ice_sub"))
    fig.tight_layout()
    plt.show()


FAMILIES = {
    "operational": ("primary", ("availability", "performance", "scalability", "recoverability")),
    "structural": ("blue", ("maintainability", "extensibility", "portability", "configurability")),
    "cloud": ("teal", ("ondemand", "elastic", "zones", "regions")),
    "crosscutting": ("accent", ("security", "privacy", "accessibility", "legal")),
}


def families_figure():
    """Four families; for each member, the question it asks at Backbeat."""
    d = Diagram(14, 8.4, title=t("c4_fam_title"), subtitle=t("c4_fam_sub"))
    for k, (family, (kind, members)) in enumerate(FAMILIES.items()):
        x, y = 3.55 + 6.95 * (k % 2), 6.3 - 4.2 * (k // 2)
        d.zone(x, y, 6.7, 3.95, t(f"c4_fam_{family}"), kind=kind, ls="-", fontsize=11)
        for i, member in enumerate(members):
            yy = y + 0.98 - 0.79 * i
            d.box(x - 2.05, yy, t(f"c4_m_{member}"), w=2.25, h=0.6, kind=kind, bold=True, fontsize=9.5)
            d.text(x - 0.78, yy, t(f"c4_q_{member}"), ha="left", fontsize=9.2, color=INK)
    d.show()


# ------------------------------------------------------------------ available or reliable
DAY_S = 24 * 3600
OUTAGE_S = 45 * 60    #: total daily outage of the two first systems


def failing(system, times, rng):
    """Which requests fail, for three systems that all fail 3.1% of the time.

    ``"outage"``: one outage of 45 minutes; ``"blips"``: 90 outages of 30 seconds; ``"loses"``: always
    answers, but loses some requests at random.
    """
    if system == "outage":
        return (times % DAY_S >= 14 * 3600) & (times % DAY_S < 14 * 3600 + OUTAGE_S)
    if system == "blips":
        return times % (DAY_S / 90) < 30
    if system == "loses":
        return rng.random(times.shape) < OUTAGE_S / DAY_S
    raise ValueError(f"unknown system {system!r}")


def journeys(system, rng, n=400_000, steps=6, spacing=30.0):
    """Share of the purchases (``steps`` requests, one every ``spacing`` seconds) without any failure."""
    start = rng.uniform(0, DAY_S, n)[:, None]
    return float((~failing(system, start + spacing * np.arange(steps), rng).any(axis=1)).mean())


def journeys_figure(rng):
    """When the three systems fail, and how many purchases go through without a hitch."""
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(13, 4.2), width_ratios=[2, 1])
    clock = np.arange(0, DAY_S, 10.0)
    ok = []
    for y, system in enumerate(("outage", "blips", "loses")):
        ax.barh(y, 24, height=0.5, color=PRIMARY[200])
        shown = clock if system != "loses" else rng.uniform(0, DAY_S, 3000)
        bad = shown[failing(system, shown, rng)] / 3600
        ax.vlines(bad, y - 0.25, y + 0.25, color=RED, lw=0.8)
        ok.append(journeys(system, rng))
    names = [t(f"c4_av_{s}") for s in ("outage", "blips", "loses")]
    ax.set_yticks(range(3), names)
    ax.set_xticks([0, 6, 12, 18, 24])
    ax.set_xlabel(t("c4_av_x"))
    bx.barh(range(3), ok, height=0.5, color=GREEN)
    for y, v in enumerate(ok):
        bx.text(v - 0.02, y, fmt(v, 0, pct=True), ha="right", va="center", color="white", fontweight="bold")
    bx.set_yticks([])
    bx.set_xlim(0, 1)
    bx.set_xticks([0, 0.5, 1], [fmt(v, 0, pct=True) for v in (0, 0.5, 1)])
    for a in (ax, bx):
        a.set_ylim(2.6, -0.6)
        a.grid(False)
    title(ax, t("c4_av_title"), t("c4_av_sub"))
    title(bx, t("c4_jr_title"), t("c4_jr_sub"))
    fig.tight_layout()
    plt.show()


def word_figure():
    """One word, three readings, one shared definition."""
    d = Diagram(13, 6, title=t("c4_word_title"), subtitle=t("c4_word_sub"))
    goal = d.box(6.5, 1.1, t("c4_word_def"), w=7.2, h=1.5, kind="dark", fontsize=11)
    for i, kind in enumerate(("accent", "blue", "plum")):
        d.arrow(d.box(2.4 + 4.1 * i, 4, t(f"c4_word_{i}"), w=3.5, h=1.7, kind=kind), goal, dst="top", src="bottom")
    d.show()


# ------------------------------------------------------------------ conflicts
#: Usual effect of improving the row characteristic on the column one: -2 hurts ... +2 helps. A judgement.
SYNERGY_NAMES = ("performance", "security", "availability", "scalability", "maintainability", "deployability",
                 "simplicity", "cost")
SYNERGY = np.array([
    # perf sec  av  sca  mai  dep  sim cost
    [0, -1, 0, 1, -1, 0, -1, 0],
    [-2, 0, -1, -1, 0, -1, -1, -1],
    [0, 0, 0, 1, 0, 0, -2, -2],
    [-1, -1, 1, 0, 0, 0, -2, -1],
    [0, 1, 1, 0, 0, 2, 1, 1],
    [-1, 0, 1, 1, 1, 0, -1, -1],
    [1, 1, 1, -1, 2, 1, 0, 2],
    [-1, -1, -2, -1, -1, -1, 1, 0],
])


def synergy_figure():
    """Heatmap of the usual effects of one characteristic on the others."""
    n = len(SYNERGY_NAMES)
    fig, ax = plt.subplots(figsize=(9.8, 5.6))
    ax.imshow(SYNERGY, cmap=DIV, vmin=-3, vmax=3, aspect="auto")
    marks = {-2: "- -", -1: "-", 1: "+", 2: "+ +"}
    for (i, j), v in np.ndenumerate(SYNERGY):
        if i == j:
            ax.add_patch(plt.Rectangle((j - 0.5, i - 0.5), 1, 1, fc=NEUTRAL[300], ec="none"))
        elif v:
            ax.text(j, i, marks[v], ha="center", va="center", fontsize=13, color=INK, fontweight="bold")
    names = [t(f"c4_s_{x}") for x in SYNERGY_NAMES]
    ax.set_xticks(range(n), names, rotation=25, ha="right")
    ax.set_yticks(range(n), names)
    ax.tick_params(length=0)
    ax.grid(False)
    ax.spines[:].set_visible(False)
    ax.set_ylabel(t("c4_syn_y"))
    ax.set_xlabel(t("c4_syn_x"))
    title(ax, t("c4_syn_title"), t("c4_syn_sub"))
    fig.tight_layout()
    plt.show()


CORES = 32               #: cores available for the logins
LOGINS_PER_S = 100       #: at the opening of a festival, "network" stage
GUESSES = 1e9            #: passwords an attacker is ready to try for one account
ATTACKER_CORES = 1000    #: rented by the attacker after stealing the password table


def attack_days(hash_ms):
    """Days needed to try the whole list of guesses, when one hash takes ``hash_ms`` milliseconds."""
    return GUESSES * np.asarray(hash_ms, float) / 1000 / ATTACKER_CORES / 86_400


def login_load(hash_ms, logins=LOGINS_PER_S, cores=CORES):
    """Share of the cores kept busy by password checks."""
    return logins * np.asarray(hash_ms, float) / 1000 / cores


def login_p95(hash_ms, rng, duration=300.0):
    """95th percentile of the login time, in seconds, queueing included."""
    arrivals = poisson_arrivals(LOGINS_PER_S, duration, rng)
    work = lognormal_times(hash_ms / 1000, 0.1, len(arrivals), rng)
    return float(np.percentile(fifo_queue(arrivals, work, CORES).latency, 95))


def hash_figure(rng):
    """The same knob, seen by the security officer and by the customer who waits."""
    costs = np.linspace(5, 315, 32)
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(13, 4.6))
    ax.plot(costs, attack_days(costs), color=GREEN, lw=2.8)
    ax.set_ylabel(t("c4_hash_y"))
    bx.plot(costs, [login_p95(h, rng) for h in costs], color=RED, lw=2.8)
    limit = 1000 * CORES / LOGINS_PER_S
    bx.axvline(limit, color=INK2, ls=":", lw=1.4)
    bx.text(limit - 5, 0.08, t("c4_wait_limit"), ha="right", color=INK2, fontsize=9.5)
    bx.set_ylabel(t("c4_wait_y"))
    for a in (ax, bx):
        a.set_xlim(0, 340)
        a.set_ylim(0)
        a.set_xlabel(t("c4_hash_x"))
    title(ax, t("c4_hash_title"), t("c4_hash_sub"))
    title(bx, t("c4_wait_title"), t("c4_wait_sub"))
    fig.tight_layout()
    plt.show()


def cache_tradeoff(ttl, sales_per_s, rng, views_per_s=200, duration=600.0):
    """Seat map cached for ``ttl`` seconds: ``(database reads per second, share of outdated views)``."""
    views = poisson_arrivals(views_per_s, duration, rng)
    sales = poisson_arrivals(sales_per_s, duration, rng)
    if ttl == 0:
        return len(views) / duration, 0.0
    reads, loaded, stale = 0, -np.inf, 0
    for v in views:
        if v >= loaded + ttl:
            loaded, reads = v, reads + 1
        stale += np.searchsorted(sales, v) > np.searchsorted(sales, loaded)
    return reads / duration, stale / len(views)


# ------------------------------------------------------------------ least worst
QUALITIES = ("performance", "security", "availability", "scalability", "simplicity", "economy")
BASE = np.array([6.0, 4.0, 4.0, 3.0, 9.0, 8.0])      #: Backbeat, "club" stage, before any effort
#: Effect of one level of each lever on the qualities. Teaching values.
LEVERS = {
    "cache": (2.0, -0.5, 0.5, 1.0, -1.0, 0.0),
    "encryption": (-1.5, 2.5, 0.0, -0.5, -0.5, -0.5),
    "replicas": (0.5, -0.5, 2.0, 1.0, -0.5, -1.5),
    "split": (-1.0, 0.5, 1.0, 2.0, -2.0, -1.0),
    "automation": (0.0, 0.5, 1.0, 0.0, -0.5, -1.0),
}


def configurations(levels=3):
    """Every combination of the levers: ``(levels array, qualities array)``, qualities between 0 and 10."""
    combos = np.array(list(product(range(levels), repeat=len(LEVERS))))
    return combos, np.clip(BASE + combos @ np.array(list(LEVERS.values())), 0, 10)


def picks():
    """Three ways to choose a configuration: highest security, best mean, highest minimum."""
    combos, q = configurations()
    mean, worst = q.mean(axis=1), q.min(axis=1)
    chosen = {
        "secure": max(range(len(q)), key=lambda i: (q[i, 1], mean[i])),
        "mean": max(range(len(q)), key=lambda i: (mean[i], worst[i])),
        "least_worst": max(range(len(q)), key=lambda i: (worst[i], mean[i])),
    }
    return combos, q, chosen


def least_worst_figure():
    """All the configurations, then the profile of the three chosen ones."""
    _, q, chosen = picks()
    colors = {"secure": RED, "mean": BLUE, "least_worst": GREEN}
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(13.5, 5.2), width_ratios=[1, 1.15])
    ax.scatter(q.mean(axis=1), q.min(axis=1), marker="x", s=26, color=NEUTRAL[400], lw=1.2)
    for name, i in chosen.items():
        x, y = q[i].mean(), q[i].min()
        ax.scatter(x, y, s=130, color=colors[name], zorder=3)
        ax.text(6.75 if name != "least_worst" else x + 0.1, y, t(f"c4_lw_{name}"), color=colors[name], va="center",
                fontweight="bold")
        if name == "secure":
            ax.plot([x, 6.72], [y, y], color=colors[name], lw=1)
        bx.plot(range(len(QUALITIES)), q[i], color=colors[name], lw=2.6, marker="o", ms=7, label=t(f"c4_lw_{name}"))
    ax.set_xlim(4.9, 8.0)
    ax.set_xticks([5, 5.5, 6, 6.5, 7])
    ax.set_ylim(-0.3, 6.4)
    ax.set_xlabel(t("c4_lw_x"))
    ax.set_ylabel(t("c4_lw_y"))
    bx.set_xticks(range(len(QUALITIES)), [t(f"c4_ql_{x}") for x in QUALITIES], rotation=20, ha="right")
    bx.set_ylim(0, 12.6)
    bx.set_yticks(range(0, 11, 2))
    bx.legend(loc="upper center", ncols=3, fontsize=9.5)
    title(ax, t("c4_lw_title"), t("c4_lw_sub"))
    title(bx, t("c4_pf_title"), t("c4_pf_sub"))
    fig.tight_layout()
    plt.show()


def shortlist(requirements):
    """Apply minimum scores one after the other; return the survivors and how many are left at each step."""
    _, q = configurations()
    left = np.ones(len(q), bool)
    counts = [len(q)]
    for quality, minimum in requirements.items():
        left &= q[:, QUALITIES.index(quality)] >= minimum
        counts.append(int(left.sum()))
    return left, counts


def adaptation(rate, first_error, quarters=16, runs=4000, seed=0):
    """Mean gap between what the business needs and what the architecture offers, quarter after quarter.

    The need drifts at random and the first guess is wrong by ``first_error``, in either direction. Each
    quarter the architecture closes a share ``rate`` of the gap.
    """
    rng = np.random.default_rng(seed)
    need = np.zeros(runs)
    built = need + first_error * rng.choice([-1, 1], runs)
    gaps = [np.abs(need - built).mean()]
    for _ in range(quarters):
        need = need + rng.normal(0.25, 0.6, runs)
        built = built + rate * (need - built)
        gaps.append(np.abs(need - built).mean())
    return np.array(gaps)


# ------------------------------------------------------------------ exercise: a characteristic of one's own
def ticket_draw(policy, rng, seats=1000, fans=6000, bots=30, entries=20):
    """Who gets a ticket at the opening of a sale? Returns ``(delays, won, share of seats for bots)``.

    Fans arrive after a lognormal delay (median 8 s); each bot sends ``entries`` requests at once.
    ``policy``: ``"first"`` (first come), ``"lottery"`` (draw among all the requests), ``"verified"``
    (draw with one entry per person; one bot in ten still gets through).
    """
    delay = rng.lognormal(np.log(8), 0.9, fans)
    n_bots = {"first": bots * entries, "lottery": bots * entries, "verified": bots // 10}.get(policy)
    if n_bots is None:
        raise ValueError(f"unknown policy {policy!r}")
    bot_delay = rng.uniform(0.2, 3.0, n_bots)
    everyone = np.concatenate([delay, bot_delay])
    order = np.argsort(everyone) if policy == "first" else rng.permutation(len(everyone))
    winners = order[:seats]
    won = np.zeros(fans, bool)
    won[winners[winners < fans]] = True
    return delay, won, float((winners >= fans).mean())


def fairness(delay, won):
    """Chance of the slower half of the fans divided by the chance of the faster half: 1 is fair, 0 is not."""
    slow = delay > np.median(delay)
    return float(won[slow].mean() / won[~slow].mean())


def pairs(n):
    """Number of pairs among ``n`` characteristics: as many possible conflicts to arbitrate."""
    return n * (n - 1) // 2


def pairs_figure(sizes=(3, 6, 10)):
    """Complete graphs: every characteristic added has to get on with all the others."""
    fig, axes = plt.subplots(1, len(sizes), figsize=(12.5, 4.4))
    for ax, n in zip(axes, sizes):
        angle = np.pi / 2 + 2 * np.pi * np.arange(n) / n
        x, y = np.cos(angle), np.sin(angle)
        for i in range(n):
            for j in range(i):
                ax.plot([x[i], x[j]], [y[i], y[j]], color=SECONDARY[600], lw=1.2, alpha=0.7, zorder=1)
        ax.scatter(x, y, s=260, color=GREEN if n == sizes[0] else (NEUTRAL[500] if n == sizes[1] else RED), zorder=2)
        ax.set_xlim(-1.25, 1.25)
        ax.set_ylim(-1.2, 1.2)
        ax.set_aspect("equal")
        ax.axis("off")
        title(ax, t("c4_pairs_n", n=n), t("c4_pairs_p", p=pairs(n)))
    fig.tight_layout()
    plt.show()
