"""Chapter 24: freedom of a team, involvement of the architect, size effects, checklists.

The models are deliberately small. Their parameters are invented; only the shape of the curves is of
interest, and each docstring says what is assumed.
"""

import ast
from dataclasses import dataclass, replace

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

from .diagrams import Diagram
from .i18n import fmt, t
from .plotting import (AMBER, BG, BLUE, GREEN, INK, INK2, NEUTRAL, PRIMARY, RED, SECONDARY, SEQ, title)


# ------------------------------------------------------------------ the size of the room
def choice_cost(options, browse, misfit, rng, tasks=4000):
    """Mean hours lost per technical choice when ``options`` solutions are allowed.

    Each option fits the task at a random level (uniform between 0 and 1). The team studies them all
    (``browse`` hours each), keeps the best, and pays ``misfit * (1 - fit)`` hours of workarounds.
    """
    fits = rng.uniform(size=(tasks, options)).max(axis=1)
    return browse * options + misfit * float((1 - fits).mean())


def best_room(browse, misfit):
    """Number of options that minimises browse * k + misfit / (k + 1), the mean of ``choice_cost``."""
    return (misfit / browse) ** 0.5 - 1


# ------------------------------------------------------------------ elastic leadership
FACTORS = ["familiarity", "size", "experience", "complexity", "duration"]


@dataclass
class Team:
    known: float        #: share of the members who have already worked together (0 to 1)
    size: int           #: developers
    senior: float       #: share of experienced developers (0 to 1)
    complexity: float   #: 0 simple, 1 very complex
    months: float       #: duration of the project


TEAMS = {
    "gates": Team(0.1, 4, 1.0, 0.1, 2),
    "grid": Team(0.9, 5, 0.8, 1.0, 5),
    "settlement": Team(0.2, 10, 0.2, 0.6, 14),
}


def _ramp(x, low, high):
    """-20 at ``low``, +20 at ``high``, straight line in between."""
    return float(np.clip(-20 + 40 * (x - low) / (high - low), -20, 20))


def involvement(team, weights=None):
    """Score of each factor, from -20 (stay away) to +20 (get involved), times its weight."""
    scores = {"familiarity": -_ramp(team.known, 0, 1), "size": _ramp(team.size, 5, 12),
              "experience": -_ramp(team.senior, 0, 1), "complexity": _ramp(team.complexity, 0, 1),
              "duration": _ramp(team.months, 2, 24)}
    return {f: s * (weights or {}).get(f, 1) + 0.0 for f, s in scores.items()}


def posture(total):
    """``"step_back"``, ``"facilitate"`` or ``"guide"``, for a total between -100 and +100."""
    return "step_back" if total < -33 else "guide" if total > 33 else "facilitate"


def settlement_path(months=14, departure=8):
    """Total score month by month: people get to know each other, juniors learn, then three members leave."""
    out = []
    for m in range(months + 1):
        since = m if m < departure else m - departure
        gone = m >= departure
        team = replace(TEAMS["settlement"], known=min(1, (0.3 if gone else 0.2) + 0.09 * since),
                       senior=min(1, 0.2 + 0.05 * m - 0.25 * gone),
                       months=max(0, months - m))
        out.append(sum(involvement(team).values()))
    return np.array(out)


def random_weights(n, rng):
    """``n`` sets of weights, positive, with a mean of 1."""
    draws = rng.dirichlet(np.ones(len(FACTORS)) * 2, n) * len(FACTORS)
    return [dict(zip(FACTORS, row)) for row in draws]


#: Blue: the team manages on its own; amber: it needs the architect.
NEED = LinearSegmentedColormap.from_list("need", ["#9DB9D6", NEUTRAL[100], SECONDARY[300]])
POSTURE_COLORS = {"step_back": BLUE, "facilitate": GREEN, "guide": AMBER}


def draw_scores(teams=None):
    """Scores by factor (left) and total on the involvement scale (right)."""
    teams = teams or TEAMS
    m = np.array([[involvement(tm)[f] for f in FACTORS] for tm in teams.values()])
    fig, axes = plt.subplots(1, 2, figsize=(12.4, 1.8 + 0.72 * len(teams)), width_ratios=[1.25, 1])
    ax = axes[0]
    ax.imshow(m, cmap=NEED, vmin=-20, vmax=20, aspect="auto")
    for i, row in enumerate(m):
        for j, v in enumerate(row):
            ax.text(j, i, f"{v:+.0f}", ha="center", va="center", fontsize=11, color=INK)
    ax.set_xticks(range(len(FACTORS)), [t("c24_f_" + f) for f in FACTORS])
    ax.set_yticks(range(len(teams)), [t("c24_team_" + n) for n in teams])
    ax.tick_params(length=0)
    ax.grid(False)
    ax.spines[:].set_visible(False)
    title(ax, t("c24_score_title"), t("c24_score_sub"))
    ax = axes[1]
    for lo, hi, key in ((-100, -33, "step_back"), (-33, 33, "facilitate"), (33, 100, "guide")):
        ax.axvspan(lo, hi, color=POSTURE_COLORS[key], alpha=0.12, lw=0)
        ax.text((lo + hi) / 2, len(teams) - 0.42, t("c24_p_" + key), ha="center", va="bottom", fontsize=9,
                color=POSTURE_COLORS[key], fontweight="bold", bbox=dict(fc=BG, ec="none", pad=1.5), zorder=4)
    for i, total in enumerate(m.sum(axis=1)):
        ax.plot([0, total], [i, i], color=NEUTRAL[400], lw=2)
        ax.scatter([total], [i], s=170, color=POSTURE_COLORS[posture(total)], zorder=3)
        ax.text(total, i - 0.2, f"{total:+.0f}", ha="center", va="bottom", fontsize=10, fontweight="bold")
    ax.axvline(0, color=INK2, lw=1)
    ax.set(xlim=(-100, 100), ylim=(len(teams) - 0.1, -0.6), yticks=[])
    title(ax, t("c24_scale_title"), t("c24_scale_sub"))
    fig.tight_layout()
    plt.show()


# ------------------------------------------------------------------ size of the team
TALK = 1.0   #: hours per week that two people of the same team spend coordinating


def channels(n):
    """Number of pairs of people who may have to talk to each other."""
    return n * (n - 1) // 2


def weekly_output(n, hours=30.0, talk=TALK, team=None):
    """Useful hours per week of ``n`` people.

    Everyone spends ``talk`` hours per week with each person of their team. With ``team`` set, the
    people are split into teams of that size at most, and each pair of teams costs one channel.
    """
    groups = np.array_split(np.arange(n), -(-n // team)) if team else [np.arange(n)]
    sizes = [len(g) for g in groups]
    inside = sum(s * max(0.0, hours - talk * (s - 1)) for s in sizes)
    return max(0.0, inside - 2 * talk * channels(len(sizes)))


def finish_week(join, extra, veterans=6, weeks_alone=24, ramp=8, mentoring=0.4, separate=False):
    """Week in which the work ends when ``extra`` people join at week ``join``.

    The work is what the veterans alone finish in ``weeks_alone`` weeks. During ``ramp`` weeks a
    newcomer produces nothing and takes ``mentoring`` of a veteran's time. ``separate``: afterwards
    the newcomers form their own team on an independent stream of work.
    """
    alone = weekly_output(veterans)
    left, week = weeks_alone * alone, 0
    while left > 1e-9:
        if week < join:
            rate = alone
        elif week < join + ramp:
            rate = alone * (1 - min(1, mentoring * extra / veterans))
        elif separate:
            rate = alone + weekly_output(extra) - 2 * TALK
        else:
            rate = weekly_output(veterans + extra)
        if left < rate:
            return week + left / rate
        left -= rate
        week += 1
    return float(week)


def touched(style, rng, people=9, modules=9, changes=24):
    """Changes per person and module over a month, ``"mixed"`` (anyone anywhere) or ``"streams"``."""
    m = np.zeros((people, modules), int)
    for p in range(people):
        if style == "mixed":
            weights = np.ones(modules)
        else:
            weights = np.where(np.arange(modules) // 3 == p // 3, 1.0, 0.02)
        m[p] = rng.multinomial(changes, weights / weights.sum())
    return m


def crowding(m):
    """Mean number of people who changed a module during the period."""
    return float((m > 0).sum(axis=0).mean())


def silence(n, rng, written=False, doubt=0.6, speak=0.6, tau=2.0, meetings=20_000):
    """A meeting where most people privately doubt.

    People talk in turn. A doubter dares to say so with probability speak * exp(-approvals heard / tau);
    otherwise they approve. ``written``: opinions are written down before anyone talks.
    Returns (share of the doubts that are voiced, share of meetings with doubts where nobody voices any).
    """
    doubts = rng.uniform(size=(meetings, n)) < doubt
    luck = rng.uniform(size=(meetings, n))
    approvals = np.zeros(meetings)
    voiced = np.zeros((meetings, n), bool)
    for k in range(n):
        p = speak if written else speak * np.exp(-approvals / tau)
        voiced[:, k] = doubts[:, k] & (luck[:, k] < p)
        approvals += ~voiced[:, k]
    some = doubts.any(axis=1)
    return float(voiced.sum() / doubts.sum()), float((~voiced.any(axis=1))[some].mean())


def nobody_acts(n, alone=0.9, dilution=1.0):
    """Probability that an alert seen by ``n`` people is handled by nobody.

    One person alone reacts with probability ``alone``; among n, each reacts with alone / n**dilution.
    """
    n = np.asarray(n, float)
    return (1 - alone / n**dilution) ** n


# ------------------------------------------------------------------ checklists
def kind_of_list(tasks, depends, automatable=()):
    """``"procedure"`` when a task needs another one, ``"automate"`` when a machine can do it all,
    otherwise ``"checklist"``."""
    if set(tasks) <= set(automatable):
        return "automate"
    return "procedure" if depends else "checklist"


def residual_risk(length, automated=0, items=40, patience=22.0):
    """Expected number of problems that slip through a release, with a checklist of ``length`` items.

    Items are sorted from the most to the least useful: the i-th is forgotten with probability
    0.3 * exp(-i / 8). The longer the list, the less it is really read: a listed item is caught with
    probability 0.95 * exp(-(length / patience)**2). ``automated``: first items checked by a machine.
    """
    risk = 0.3 * np.exp(-np.arange(items) / 8)
    risk = risk[automated:]
    caught = 0.95 * np.exp(-((length / patience) ** 2))
    return float(risk[:length].sum() * (1 - caught) + risk[length:].sum())


def code_problems(source):
    """Items of a code-completion checklist that a machine checks better: ``[(line, rule), ...]``."""
    out = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.ExceptHandler) and all(isinstance(s, ast.Pass) for s in node.body):
            out.append((node.lineno, "swallowed"))
        elif isinstance(node, ast.Call):
            name = ast.unparse(node.func)
            if name == "print":
                out.append((node.lineno, "print"))
            if name.startswith("requests.") and all(k.arg != "timeout" for k in node.keywords):
                out.append((node.lineno, "timeout"))
    return sorted(out)


SAMPLE = '''def charge(order):
    try:
        reply = requests.post(BANK_URL, json=order.payload())
    except ConnectionError:
        pass
    print("charged", order.id)
    return reply
'''


# ------------------------------------------------------------------ drawings
def draw_collaboration():
    fig, axes = plt.subplots(1, 2, figsize=(12.4, 4.2))
    d = Diagram(7, 4.6, title=t("c24_wall_title"), ax=axes[0])
    a = d.person(1.1, 2.7, t("c24_architect"), kind="plum", size=1.3)
    d.zone(3.5, 2.5, 0.45, 4.0, kind="neutral", ls="-", fill=1)
    for i in range(3):
        d.person(5.9, 3.7 - 1.45 * i, "", kind="primary")
    d.text(5.9, 0.12, t("c24_developers"))
    d.arrow(a, (5.4, 2.7), t("c24_plan"), text_offset=(-0.95, 0.1))
    d.arrow((5.4, 1.5), (3.8, 1.5), color=RED, ls=":")
    d.cross(3.5, 1.5)
    d.text(4.6, 1.15, t("c24_feedback_lost"), color=RED, fontstyle="italic")
    d.check()
    d = Diagram(7, 4.6, title=t("c24_circle_title"), ax=axes[1])
    d.zone(3.5, 2.5, 6.7, 4.0, t("c24_one_team"), kind="primary", ls="-", fill=0.3)
    a = d.person(1.2, 2.7, t("c24_architect"), kind="plum", size=1.3)
    for i in range(3):
        d.person(5.9, 3.7 - 1.3 * i, "", kind="primary")
    d.arrow((1.8, 3.0), (5.3, 3.0), t("c24_two_way_a"))
    d.arrow((5.3, 2.0), (1.8, 2.0), t("c24_two_way_b"), text_offset=(0, -0.45))
    d.check()
    fig.tight_layout()
    plt.show()


def draw_rooms():
    fig, axes = plt.subplots(1, 3, figsize=(12.6, 4.2))
    rng = np.random.default_rng(4)
    for ax, key, half, inside, color in zip(axes, ("tight", "loose", "right"), (0.95, 2.45, 1.7), (1, 26, 7),
                                            (RED, AMBER, GREEN)):
        d = Diagram(6, 5.6, title=t("c24_room_" + key), ax=ax)
        ax.add_patch(plt.Rectangle((3 - half, 2.9 - half), 2 * half, 2 * half, fc=color, alpha=0.08, zorder=1))
        ax.add_patch(plt.Rectangle((3 - half, 2.9 - half), 2 * half, 2 * half, fc="none", ec=color, lw=2.5, zorder=2))
        spots = [(2.7, 2.6), (3.35, 2.6), (3.0, 3.35)] if half < 1 else \
            [(3 - 0.55 * half, 2.6), (3 + 0.55 * half, 2.4), (3.0, 2.9 + 0.5 * half)]
        for x, y in spots:
            d.person(x, y, "", kind="primary", size=0.6)
        pts = []
        while len(pts) < 30:
            p = rng.uniform((0.4, 0.45), (5.6, 5.3))
            is_in = max(abs(p[0] - 3), abs(p[1] - 2.9)) < half - 0.12
            on_wall = abs(max(abs(p[0] - 3), abs(p[1] - 2.9)) - half) < 0.14
            near = any(np.hypot(p[0] - x, (p[1] - y) * 0.8) < 0.5 for x, y in spots)
            crowded = any(np.hypot(*(p - q)) < 0.36 for q, _ in pts)
            if on_wall or near or crowded or (is_in and sum(i for _, i in pts) >= inside):
                continue
            if not is_in and len(pts) - sum(i for _, i in pts) >= 30 - inside:
                continue
            pts.append((p, is_in))
            if len(pts) > 12 and half > 2:
                if len(pts) == 24:
                    break
        for p, is_in in pts:
            ax.scatter(*p, s=26, color=SECONDARY[500] if is_in else NEUTRAL[300], zorder=3)
        d.text(3, 0.08, t(f"c24_room_{key}_sub"), fontsize=9.5)
        d.check()
    fig.tight_layout()
    plt.show()


def draw_personalities():
    """The same component, "hold a seat for ten minutes", handed over by three architects."""
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.8))
    d = Diagram(6.2, 5.6, title=t("c24_control"), ax=axes[0])
    for i, name in enumerate(("SeatHoldFactory", "HoldCacheLoader", "HoldTimerThread")):
        d.box(3.1, 4.7 - 1.15 * i, name + "\n" + ("+ create()", "+ load_parallel(8)", "+ run(sleep=5)")[i], w=3.4,
              h=0.85, kind="danger", mono=True, fontsize=8.5)
        if i:
            d.arrow((3.1, 4.7 - 1.15 * (i - 1) - 0.43), (3.1, 4.7 - 1.15 * i + 0.43))
    d.note(3.1, 0.85, t("c24_control_note"))
    d.check()
    d = Diagram(6.2, 5.6, title=t("c24_armchair"), ax=axes[1])
    d.arrow(d.box(1.6, 3.6, t("c24_site"), w=2.2, h=1.2, kind="accent"), d.box(4.7, 3.6, t("c24_the_system"), w=2.2,
                                                                              h=1.2, kind="accent"))
    d.note(3.1, 0.85, t("c24_armchair_note"))
    d.check()
    d = Diagram(6.2, 5.6, title=t("c24_effective"), ax=axes[2])
    core = d.box(3.1, 3.55, t("c24_hold"), w=5.6, h=1.45, kind="primary", fontsize=9)
    d.arrow(d.box(1.4, 5.15, t("c24_site"), w=1.9, h=0.6, kind="neutral", fontsize=9), core)
    d.arrow(d.box(4.8, 5.15, t("bb_orders"), w=1.9, h=0.6, kind="neutral", fontsize=9), core)
    d.box(3.1, 1.95, t("c24_limits"), w=5.6, h=0.75, kind="ghost", fontsize=9)
    d.note(3.1, 0.85, t("c24_effective_note"))
    d.check()
    fig.tight_layout()
    plt.show()


def draw_rights():
    """Who decides about a library: the three categories, with Backbeat examples."""
    d = Diagram(12.6, 5.4, title=t("c24_rights_title"), subtitle=t("c24_rights_sub"))
    for i, (key, kind) in enumerate((("special", "primary"), ("general", "accent"), ("framework", "plum"))):
        x = 2.2 + 4.1 * i
        d.zone(x, 2.95, 3.85, 4.4, t("c24_lib_" + key), kind=kind, ls="-", fontsize=11)
        d.box(x, 3.75, t(f"c24_lib_{key}_ex"), w=3.4, h=0.95, kind="neutral", fontsize=9)
        d.box(x, 2.45, t(f"c24_lib_{key}_who"), w=3.4, h=0.95, kind=kind, fontsize=9.5, bold=True)
        d.text(x, 1.35, t(f"c24_lib_{key}_why"), fontsize=9)
    d.arrow((0.4, 0.4), (12.2, 0.4), color=PRIMARY[600], lw=2)
    d.text(6.3, 0.13, t("c24_rights_axis"), fontsize=9)
    d.show()


def draw_channels(sizes=(4, 9, 18)):
    fig, axes = plt.subplots(1, len(sizes), figsize=(12, 4.4))
    for ax, n in zip(axes, sizes):
        a = np.pi / 2 + 2 * np.pi * np.arange(n) / n
        x, y = np.cos(a), np.sin(a)
        for i in range(n):
            for j in range(i):
                ax.plot([x[i], x[j]], [y[i], y[j]], color=PRIMARY[400], lw=0.8, zorder=1)
        ax.scatter(x, y, s=150, color=GREEN, zorder=2)
        ax.set_aspect("equal")
        ax.axis("off")
        ax.set(xlim=(-1.2, 1.2), ylim=(-1.2, 1.2))
        title(ax, t("c24_people", n=n), t("c24_channels", n=channels(n)))
    fig.tight_layout()
    plt.show()


def draw_streams(rng):
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.3))
    names = ["catalogue", "pricing", "seating", "orders", "payments", "tickets", "notifications", "settlement",
             "reporting"]
    for ax, style in zip(axes, ("mixed", "streams")):
        m = touched(style, rng)
        ax.imshow(m, cmap=SEQ, vmin=0, vmax=14, aspect="auto")
        for i, j in zip(*np.nonzero(m)):
            ax.text(j, i, m[i, j], ha="center", va="center", fontsize=8.5, color=BG if m[i, j] >= 8 else INK)
        ax.set_xticks(range(9), [t("bb_" + n) for n in names], rotation=35, ha="right")
        ax.set_yticks(range(9), [t("c24_dev", n=i + 1) for i in range(9)])
        ax.tick_params(length=0)
        ax.grid(False)
        ax.spines[:].set_visible(False)
        title(ax, t("c24_st_" + style), t("c24_st_sub", x=fmt(crowding(m), 1)))
    fig.tight_layout()
    plt.show()


def draw_lists():
    """A procedure (tasks depend on each other) next to a checklist (independent tasks)."""
    fig, axes = plt.subplots(1, 2, figsize=(12.6, 4.6))
    d = Diagram(7, 5.2, title=t("c24_procedure"), ax=axes[0])
    boxes = [d.box(1.95 if i % 2 == 0 else 5.05, 4.5 - 1.25 * (i // 2), t(f"c24_proc_{i}"), w=2.7, h=0.85,
                   kind="accent", fontsize=9) for i in range(6)]
    for i, (a, b) in enumerate(zip(boxes, boxes[1:])):
        d.arrow(a.right if i % 2 == 0 else a.bottom, b.left if i % 2 == 0 else b.top)
    d.text(3.5, 0.55, t("c24_procedure_note"), fontsize=9.5, fontstyle="italic")
    d.check()
    d = Diagram(7, 5.2, title=t("c24_checklist"), ax=axes[1])
    for i in range(6):
        y = 4.6 - 0.66 * i
        d.ax.add_patch(plt.Rectangle((0.5, y - 0.17), 0.34, 0.34, fc=BG, ec=GREEN, lw=1.8))
        d.text(1.1, y, t(f"c24_check_{i}"), ha="left", fontsize=9.5, color=INK)
    d.text(3.5, 0.55, t("c24_checklist_note"), fontsize=9.5, fontstyle="italic")
    d.check()
    fig.tight_layout()
    plt.show()
