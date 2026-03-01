"""Chapter 22: rating risks, following them, and finding them together.

A risk is rated on two dimensions from 1 to 3, impact and likelihood; their product goes from 1 to 9.
The ratings, costs and rates below are invented for Backbeat.
"""

from dataclasses import dataclass
from itertools import product

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle

from .i18n import t
from .plotting import BG, INK, NEUTRAL, PRIMARY, RED, SECONDARY, TITLE_FONT, set_style, title

LEVEL_COLOR = {"low": PRIMARY[200], "medium": SECONDARY[300], "high": RED}


def level(score):
    """``low`` (1-2), ``medium`` (3-4) or ``high`` (6-9)."""
    return "low" if score <= 2 else "medium" if score <= 4 else "high"


# ------------------------------------------------------------------ what the matrix hides
IMPACT_EUR = {1: 5, 2: 50, 3: 500}             #: thousands of euros lost when the risk happens
YEARLY_CHANCE = {1: 0.05, 2: 0.30, 3: 0.80}    #: chance that it happens within a year


def expected_loss(impact, likelihood):
    """Mean yearly loss in thousands of euros, for one possible reading of the levels."""
    return IMPACT_EUR[impact] * YEARLY_CHANCE[likelihood]


# ------------------------------------------------------------------ the assessment of Backbeat
CRITERIA = ["availability", "elasticity", "integrity", "security", "performance"]
CONTEXTS = ["discovery", "opening", "purchase", "after", "settlement"]
#: (impact, likelihood) for each criterion (rows) and context (columns).
RATINGS = {
    "availability": [(2, 1), (3, 2), (3, 2), (2, 2), (1, 2)],
    "elasticity": [(2, 1), (3, 3), (3, 1), (1, 2), (1, 1)],
    "integrity": [(1, 1), (3, 2), (3, 1), (3, 2), (3, 2)],
    "security": [(1, 1), (2, 2), (3, 2), (2, 1), (3, 1)],
    "performance": [(2, 2), (3, 2), (2, 2), (1, 2), (1, 2)],
}


def scores():
    return np.array([[i * p for i, p in RATINGS[c]] for c in CRITERIA])


#: Weekly drift of the indicator behind some cells (percent of its limit per week); the others are flat.
DRIFT = {("integrity", "opening"): 2.0, ("integrity", "after"): 1.6, ("integrity", "settlement"): 1.8,
         ("elasticity", "opening"): -1.7, ("security", "purchase"): -1.5, ("performance", "discovery"): 1.4}


def indicators(weeks=12, noise=4.0, seed=1):
    """Simulated measurements: ``{(criterion, context): weekly series, in % of the limit}``."""
    rng = np.random.default_rng(seed)
    x = np.arange(weeks)
    return {(c, z): 50 + DRIFT.get((c, z), 0.0) * (x - x.mean()) + rng.normal(0, noise, weeks)
            for c in CRITERIA for z in CONTEXTS}


def trend(series, threshold=3.0):
    """-1, 0 or 1: the slope counts only when it exceeds ``threshold`` standard errors."""
    x = np.arange(len(series))
    slope, origin = np.polyfit(x, series, 1)
    residual = series - (slope * x + origin)
    error = np.sqrt((residual**2).sum() / (len(x) - 2) / ((x - x.mean())**2).sum())
    return int(np.sign(slope)) if abs(slope) > threshold * error else 0


def trends():
    measured = indicators()
    return np.array([[trend(measured[c, z]) for z in CONTEXTS] for c in CRITERIA])


def false_alarms(threshold, runs=300):
    """Mean number of trends announced among the 19 cells whose indicator does not really move."""
    found = 0
    for seed in range(runs):
        found += sum(trend(s, threshold) != 0 for cell, s in indicators(seed=seed).items() if cell not in DRIFT)
    return found / runs


# ------------------------------------------------------------------ who sees the risks
AREAS = 5


def coverage(size, diverse, risks=20, see_own=0.7, see_other=0.1, runs=4000, seed=12):
    """Mean share of the risks noted by at least one of ``size`` participants working alone.

    Each risk belongs to one of five areas. A participant masters one area, and notices a risk of this area with
    probability ``see_own``, another one with probability ``see_other``. ``diverse``: areas differ from one participant
    to the next; otherwise everybody masters the same one.
    """
    rng = np.random.default_rng(seed)
    area = rng.integers(0, AREAS, (runs, risks))
    seen = np.zeros((runs, risks), bool)
    for person in range(size):
        own = area == (person % AREAS if diverse else 0)
        seen |= rng.random(seen.shape) < np.where(own, see_own, see_other)
    return seen.mean()


def round_table(anchoring, people=6, runs=20_000, noise=1.5, seed=6):
    """Everybody rates aloud, in turn, and is drawn towards the mean of the ratings already heard.

    ``anchoring`` = 0 is the same as writing in silence. Returns the root mean square error of the group mean, and the
    share of sessions in which the alarm of the only person who knows about a serious danger is heard as high (6 or
    more), the others seeing a small risk. The informed person speaks at a random rank. People are not all equally
    influenced: each one's anchoring is drawn within 0.2 of ``anchoring``.
    """
    rng = np.random.default_rng(seed)

    def speak(private):
        said = private.copy()
        pull = np.clip(rng.uniform(anchoring - 0.2, anchoring + 0.2, private.shape), 0, 1) if anchoring else 0 * private
        for k in range(1, people):
            said[:, k] = (1 - pull[:, k]) * private[:, k] + pull[:, k] * said[:, :k].mean(axis=1)
        return said

    truth = rng.uniform(1, 9, (runs, 1))
    ordinary = speak(truth + rng.normal(0, noise, (runs, people)))
    error = np.sqrt(((ordinary.mean(axis=1) - truth[:, 0]) ** 2).mean())
    private = 2 + rng.normal(0, 0.5, (runs, people))
    rank = rng.integers(0, people, runs)
    private[np.arange(runs), rank] = 9
    heard = (speak(private)[np.arange(runs), rank] >= 6).mean()
    return error, heard


# ------------------------------------------------------------------ consensus
#: Notes of the availability session: component -> {participant: score}. None: "I do not know this technology".
NOTES = {
    "grid": {"Nadia": 6, "Karim": 6, "Tom": None},
    "bank": {"Karim": 9},
    "database": {"Nadia": 6, "Karim": 3, "Inès": 3},
    "topic": {"Nadia": 2, "Karim": 2, "Inès": 2},
}


def triage(notes):
    """What to do with the notes put on one component: ``unknown``, ``alone``, ``debate`` or ``agreed``."""
    values = list(notes.values())
    if None in values:
        return "unknown"
    if len(values) == 1:
        return "alone"
    return "agreed" if len(set(values)) == 1 else "debate"


# ------------------------------------------------------------------ mitigation
#: Risks retained by the three sessions: name -> (impact, likelihood).
RISKS = {"crowd": (3, 3), "bank": (3, 3), "grid": (3, 2), "database": (3, 2), "gateway": (3, 2), "payouts": (3, 2)}


@dataclass(frozen=True)
class Measure:
    name: str
    risk: str
    cost: int          #: thousands of euros
    after: tuple       #: (impact, likelihood) once the measure is in place


MEASURES = [
    Measure("rooms", "crowd", 12, (2, 2)), Measure("autoscale", "crowd", 30, (3, 1)),
    Measure("sla", "bank", 2, (3, 2)), Measure("second_bank", "bank", 35, (3, 1)),
    Measure("grid_copies", "grid", 25, (3, 1)), Measure("cluster", "database", 60, (3, 1)),
    Measure("split_db", "database", 18, (2, 2)), Measure("gateways", "gateway", 15, (3, 1)),
    Measure("reconcile", "payouts", 5, (3, 1)),
]


def score(rating):
    return rating[0] * rating[1]


def plans(value=score):
    """Every combination with at most one measure per risk: ``[(cost, remaining risk, measures)]``."""
    choices = [[None, *(m for m in MEASURES if m.risk == r)] for r in RISKS]
    out = []
    for combo in product(*choices):
        left = sum(value(m.after if m else RISKS[r]) for r, m in zip(RISKS, combo))
        kept = tuple(m for m in combo if m)
        out.append((sum(m.cost for m in kept), left, kept))
    return out


def best_plan(budget, value=score):
    """Lowest remaining risk within the budget (then the lowest cost)."""
    return min((p for p in plans(value) if p[0] <= budget), key=lambda p: (p[1], p[0]))


def frontier(value=score):
    """Plans that no other plan beats on both cost and remaining risk, by increasing cost."""
    out = []
    for plan in sorted(plans(value), key=lambda p: (p[0], p[1])):
        if not out or plan[1] < out[-1][1]:
            out.append(plan)
    return out


def one_at_a_time(budget):
    """Buy, again and again, the measure with the best gain per euro that still fits; never undo a choice."""
    open_risks, spent, kept = dict(RISKS), 0, []
    while True:
        fits = [m for m in MEASURES if m.risk in open_risks and spent + m.cost <= budget]
        if not fits:
            left = sum(map(score, open_risks.values())) + sum(score(m.after) for m in kept)
            return spent, left, tuple(kept)
        best = max(fits, key=lambda m: (score(RISKS[m.risk]) - score(m.after)) / m.cost)
        spent += best.cost
        kept.append(best)
        del open_risks[best.risk]


# ------------------------------------------------------------------ two queues before the bank
def bank_queue(priority, bank_rate=50.0, minutes=20, seed=3):
    """Payments in front of a bank that accepts ``bank_rate`` per second, after the opening of a sale.

    Online payments start at 100 per second and calm down (decay of 2 minutes, floor of 5 per second), about 17,000
    in all; box offices send 3 per second. ``priority``: two queues, box offices first; otherwise a single queue.
    Returns the arrival times, the waits (seconds) and a boolean array telling the box offices apart.
    """
    rng = np.random.default_rng(seed)
    end = 60.0 * minutes
    x = np.sort(rng.uniform(0, end, rng.poisson(100 * end)))
    online = x[rng.uniform(0, 100, len(x)) < 5 + 95 * np.exp(-x / 120)]
    desk = np.sort(rng.uniform(0, end, rng.poisson(3 * end)))
    times = np.concatenate([online, desk])
    is_desk = np.r_[np.zeros(len(online), bool), np.ones(len(desk), bool)]
    order = np.argsort(times)
    times, is_desk = times[order], is_desk[order]
    waits = np.zeros(len(times))
    lanes = [np.flatnonzero(is_desk), np.flatnonzero(~is_desk)] if priority else [np.arange(len(times))]
    heads, now = [0] * len(lanes), 0.0
    for _ in range(len(times)):
        ready = [i for i, lane in enumerate(lanes) if heads[i] < len(lane) and times[lane[heads[i]]] <= now]
        if not ready:
            now = min(times[lane[h]] for lane, h in zip(lanes, heads) if h < len(lane))
            ready = [i for i, lane in enumerate(lanes) if heads[i] < len(lane) and times[lane[heads[i]]] <= now]
        i = ready[0]
        who = lanes[i][heads[i]]
        heads[i] += 1
        waits[who] = now - times[who]
        now += 1 / bank_rate
    return times, waits, is_desk


# ------------------------------------------------------------------ user stories
#: Stories of one iteration: name -> (impact if it is late, likelihood of being late).
STORIES = {"seat_map": (3, 3), "refund": (3, 1), "loyalty": (1, 3), "translation": (1, 1), "export": (2, 1),
           "access": (3, 2), "search": (2, 2)}


# ------------------------------------------------------------------ drawings
def draw_matrix(marks=(), main=None, sub=None):
    """The 3 x 3 matrix; ``marks``: ``(impact, likelihood, text)`` printed in the cells."""
    set_style()
    fig, ax = plt.subplots(figsize=(8.8, 5.2))
    for i in (1, 2, 3):
        for p in (1, 2, 3):
            s = i * p
            high = level(s) == "high"
            ax.add_patch(Rectangle((p - 0.485, i - 0.48), 0.97, 0.96, fc=LEVEL_COLOR[level(s)], ec="none"))
            ax.text(p - 0.42, i + 0.4, s, ha="left", va="top", fontsize=17, fontweight="bold",
                    color=BG if high else INK)
            texts = [text for a, b, text in marks if (a, b) == (i, p)]
            if texts:
                ax.text(p + 0.03, i - 0.08, "\n".join(texts), ha="center", va="center", fontsize=9.2,
                        color=BG if high else INK)
    ax.set_xticks((1, 2, 3), [t(f"c22_lv_{k}") for k in (1, 2, 3)])
    ax.set_yticks((1, 2, 3), [t(f"c22_lv_{k}") for k in (1, 2, 3)])
    ax.set_xlabel(t("c22_likelihood"))
    ax.set_ylabel(t("c22_impact"))
    ax.set_xlim(0.5, 3.5)
    ax.set_ylim(0.5, 3.5)
    ax.tick_params(length=0)
    ax.grid(False)
    ax.spines[:].set_visible(False)
    title(ax, main or t("c22_matrix_title"), sub or t("c22_matrix_sub"))
    fig.tight_layout()
    plt.show()


def draw_assessment(main, sub, only_high=False, direction=None):
    """Criteria x contexts, with totals; ``direction``: matrix of -1, 0, 1 drawn as triangles and circles."""
    set_style()
    m = scores()
    rows, cols = m.shape
    fig, ax = plt.subplots(figsize=(10.4, 4.8))
    for (i, j), s in np.ndenumerate(m):
        shown = not only_high or level(s) == "high"
        color = LEVEL_COLOR[level(s)] if shown else NEUTRAL[100]
        ax.add_patch(Rectangle((j - 0.48, i - 0.46), 0.96, 0.92, fc=color, ec="none"))
        if not shown:
            continue
        ink = BG if level(s) == "high" else INK
        ax.text(j - (0.12 if direction is not None else 0), i, s, ha="center", va="center", fontsize=13, color=ink,
                fontweight="bold")
        if direction is not None:
            ax.scatter([j + 0.2], [i], marker={1: "^", 0: "o", -1: "v"}[int(direction[i, j])], s=62, color=ink)
    if not only_high:
        for i in range(rows):
            ax.text(cols + 0.05, i, m[i].sum(), ha="center", va="center", fontsize=12, fontweight="bold", color=INK)
        for j in range(cols):
            ax.text(j, rows + 0.0, m[:, j].sum(), ha="center", va="center", fontsize=12, fontweight="bold", color=INK)
        ax.text(cols + 0.05, -0.75, t("c22_total"), ha="center", va="center", color=INK)
        ax.text(-0.6, rows, t("c22_total"), ha="right", va="center", color=INK)
    ax.set_xticks(range(cols), [t(f"c22_z_{z}") for z in CONTEXTS])
    ax.set_yticks(range(rows), [t(f"c22_k_{c}") for c in CRITERIA])
    ax.xaxis.tick_top()
    ax.set_xlim(-0.5, cols + 0.4)
    ax.set_ylim(rows + (0.35 if not only_high else -0.5), -0.5)
    ax.tick_params(length=0)
    ax.grid(False)
    ax.spines[:].set_visible(False)
    ax.set_title(main, loc="left", pad=48, fontfamily=TITLE_FONT, fontweight=800, fontsize=12.5)
    ax.text(0, 1.0, sub + "\n\n", transform=ax.transAxes, fontsize=9, va="bottom", color=NEUTRAL[600], linespacing=1.3)
    fig.tight_layout()
    plt.show()


def draw_system(d, stage=0):
    """The parts of Backbeat discussed in the sessions, on a 13.4 x 7 ``Diagram``.

    ``stage`` 0: before; 1: after the availability session; 2: after elasticity; 3: after security. What a session
    adds is drawn in amber. Returns the boxes by name.
    """
    e = {}
    for y, key in ((5.75, "fan"), (3.75, "desk"), (1.3, "admin")):
        e[key] = d.person(0.75, y, t(f"c22_s_{key}"))
    if stage < 3:
        e["gateway"] = d.box(3.0, 3.6, t("c22_s_gateway"), w=1.7, h=5.2, kind="neutral")
        gates = {"fan": (2.15, 5.75), "desk": (2.15, 3.75), "admin": (2.15, 1.3)}
        out = {"grid": (3.85, 5.75), "sales": (3.85, 3.75), "manage": (3.85, 1.3)}
        for key, point in gates.items():
            d.arrow((1.1, point[1]), point)
    else:
        out = {}
        for key, target, y in (("fan", "grid", 5.75), ("desk", "sales", 3.75), ("admin", "manage", 1.3)):
            box = d.box(3.0, y, t(f"c22_s_gate_{key}"), w=1.7, h=1.0, kind="accent")
            d.arrow((1.1, y), box, dst="left")
            out[target] = box
        d.arrow(out["grid"], (4.95, 4.05), src="right")
    e["grid"] = d.box(5.9, 5.75, t("c22_s_grid2" if stage else "c22_s_grid"), w=1.9, h=1.0, 
                      kind="accent" if stage else "primary")
    e["sales"] = d.box(5.9, 3.75, t("c22_s_sales"), w=1.9, h=0.9, kind="primary")
    e["manage"] = d.box(5.9, 1.3, t("c22_s_manage"), w=1.9, h=0.9, kind="primary")
    for key, start in out.items():
        d.arrow(start, e[key], dst="left", src="right" if stage >= 3 else None)
    d.arrow(e["sales"], e["grid"])
    e["topic"] = d.queue(9.0, 5.75, t("c22_s_topic"), w=1.5, kind="blue", slots=3)
    d.arrow(e["sales"], e["topic"], src="right", dst="left", ls="--")
    e["after"] = d.box(12.0, 5.75, t("c22_s_after"), w=2.2, h=0.9, kind="blue")
    d.arrow(e["topic"], e["after"], ls="--")
    e["bank"] = d.box(12.0, 3.75, t("c22_s_bank"), w=2.2, h=0.8, kind="neutral", ls="--")
    if stage >= 2:
        e["lanes"] = [d.queue(9.0, y, t(f"c22_s_lane{i}"), w=1.5, h=0.45, kind="accent", slots=3, fontsize=8)
                      for i, y in enumerate((4.35, 3.35))]
        for lane in e["lanes"]:
            d.arrow(e["sales"], lane, src="right", dst="left", ls="--")
            d.arrow(lane, e["bank"], src="right", dst="left", ls="--")
    else:
        d.arrow(e["sales"], e["bank"])
    e["database"] = d.db(9.0, 1.6, t("c22_s_db"), w=1.9, kind="primary")
    d.arrow(e["sales"], e["database"], src="bottom", dst="left")
    d.arrow(e["manage"], e["database"], src="right", dst="left")
    if stage >= 1:
        e["bank2"] = d.box(12.0, 2.55, t("c22_s_bank2"), w=2.2, h=0.7, kind="accent", ls="--")
        d.arrow(e["bank"], e["bank2"], ls=":")
        e["db2"] = d.db(12.0, 1.0, t("c22_s_db2"), w=2.2, kind="accent")
        d.arrow((13.1, 5.75), (13.1, 1.0), curve=-0.12, ls="--", color=SECONDARY[600])
    return e


def sticky(d, x, y, value, name):
    """A sticky note: the score, and who wrote it."""
    text = "?" if value is None else str(value)
    kind = LEVEL_COLOR[level(9 if value is None else value)]
    d.ax.add_patch(Rectangle((x - 0.24, y - 0.24), 0.48, 0.48, fc=kind, ec=BG, lw=1.2, zorder=8))
    ink = BG if value is None or value >= 6 else INK
    d.ax.text(x, y + 0.03, text, ha="center", va="center", fontsize=11, fontweight="bold", color=ink, zorder=9)
    d.ax.text(x, y - 0.27, name, ha="center", va="top", fontsize=7, color=NEUTRAL[600], zorder=9)
