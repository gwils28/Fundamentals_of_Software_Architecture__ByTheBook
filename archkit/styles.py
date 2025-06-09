"""Star ratings of the architecture styles, and the figures built on them.

The ratings (1 to 5) are those given by Richards and Ford at the end of each style chapter
(*Fundamentals of Software Architecture*, 2nd edition, chapters 10 to 18). They are expert
judgements, not measurements: the notebooks discuss them and confront them with simulations.
"""

import matplotlib.pyplot as plt
import numpy as np

from .i18n import t
from .plotting import AMBER, BG, BLUE, GREEN, INK, INK2, MONO_FONT, NEUTRAL, PRIMARY, SECONDARY, SEQ, set_style, title

#: Rated characteristics, grouped as structural, engineering, operational.
GROUPS = {
    "structural": ["simplicity", "modularity"],
    "engineering": ["maintainability", "testability", "deployability", "evolvability"],
    "operational": ["responsiveness", "scalability", "elasticity", "fault_tolerance"],
}
CHARACTERISTICS = [c for group in GROUPS.values() for c in group]

#: style: (cost 1-5, partitioning, quanta, ratings in the order of CHARACTERISTICS)
_TABLE = {
    "layered": (1, "technical", "1", (5, 1, 1, 2, 1, 1, 3, 1, 1, 1)),
    "modular_monolith": (1, "domain", "1", (5, 2, 2, 2, 2, 2, 3, 1, 1, 1)),
    "pipeline": (1, "technical", "1", (4, 2, 2, 3, 2, 3, 3, 1, 1, 1)),
    "microkernel": (1, "both", "1", (4, 3, 3, 3, 3, 3, 3, 1, 1, 1)),
    "service_based": (2, "domain", "1+", (3, 3, 4, 4, 4, 4, 3, 3, 2, 3)),
    "event_driven": (3, "technical", "1+", (2, 4, 4, 2, 3, 5, 5, 4, 3, 5)),
    "space_based": (4, "technical", "1+", (1, 3, 3, 1, 3, 3, 5, 5, 5, 2)),
    "soa": (4, "technical", "1+", (1, 4, 1, 1, 1, 1, 2, 4, 3, 3)),
    "microservices": (5, "domain", "1+", (1, 5, 5, 5, 5, 5, 2, 5, 4, 5)),
}
STYLES = list(_TABLE)
MONOLITHS = ("layered", "modular_monolith", "pipeline", "microkernel")


def cost(style):
    return _TABLE[style][0]


def partitioning(style):
    return _TABLE[style][1]


def quanta(style):
    return _TABLE[style][2]


def ratings(style):
    """``{characteristic: stars}`` for one style."""
    return dict(zip(CHARACTERISTICS, _TABLE[style][3]))


def rating_matrix(styles=None):
    """Styles in rows, characteristics in columns."""
    return np.array([_TABLE[s][3] for s in styles or STYLES])


def scorecard(style, compare=None):
    """Scorecard of a style: filled dots, and optionally hollow marks for a second style."""
    set_style()
    fig, ax = plt.subplots(figsize=(8.6, 4.9))
    y, ticks = 0.0, []
    marks = ratings(style)
    others = ratings(compare) if compare else {}
    for group, names in GROUPS.items():
        ax.text(-3.35, y - (len(names) - 1) / 2, t(f"group_{group}"), rotation=90, ha="center", va="center",
                fontsize=8.5, color=PRIMARY[700], fontweight="bold")
        ax.plot([-3.12, -3.12], [y + 0.35, y - len(names) + 0.65], color=PRIMARY[400], lw=2)
        for name in names:
            s = marks[name]
            color = GREEN if s >= 4 else (SECONDARY[500] if s == 3 else NEUTRAL[400])
            ax.scatter(range(1, 6), [y] * 5, s=170, color=NEUTRAL[200], zorder=2)
            ax.scatter(range(1, s + 1), [y] * s, s=170, color=color, zorder=3)
            if others:
                ax.scatter([others[name]], [y], s=330, facecolors="none", edgecolors=BLUE, lw=1.8, zorder=4)
            ax.text(5.55, y, f"{s}/5", va="center", fontsize=9, color=INK2, fontfamily=MONO_FONT)
            ticks.append((y, t(f"char_{name}")))
            y -= 1
        y -= 0.35
    for yy, name in ticks:
        ax.text(0.45, yy, name, ha="right", va="center", fontsize=9.5, color=INK)
    facts = [(t("cost"), "€" * cost(style) + "·" * (5 - cost(style))),
             (t("partitioning"), t(f"part_{partitioning(style)}")), (t("quanta"), quanta(style))]
    for i, (name, value) in enumerate(facts):
        ax.text(6.7, -1.0 - 2.6 * i, name, fontsize=9, color=INK2)
        ax.text(6.7, -1.95 - 2.6 * i, value, fontsize=13, color=SECONDARY[700], fontweight="bold")
    ax.set_xlim(-3.6, 9.2)
    ax.set_ylim(y + 0.6, 0.8)
    ax.axis("off")
    sub = t("score_sub_compare", other=t(f"style_{compare}")) if compare else t("score_sub")
    title(ax, t("score_title", style=t(f"style_{style}")), sub)
    fig.tight_layout()
    plt.show()


def heatmap(styles=None, characteristics=None, highlight=None, main=None, sub=None):
    """Compare several styles; ``highlight`` outlines the row of one style."""
    set_style()
    styles = list(styles or STYLES)
    chars = list(characteristics or CHARACTERISTICS)
    m = np.array([[ratings(s)[c] for c in chars] for s in styles])
    fig, ax = plt.subplots(figsize=(1.6 + 0.82 * len(chars) + 1.6, 1.5 + 0.46 * len(styles)))
    ax.imshow(m, cmap=SEQ, vmin=0, vmax=6, aspect="auto")
    for i in range(len(styles)):
        for j in range(len(chars)):
            ax.text(j, i, m[i, j], ha="center", va="center", fontsize=10,
                    color=BG if m[i, j] >= 4 else INK, fontweight="bold" if m[i, j] == 5 else "normal")
    if highlight in styles:
        i = styles.index(highlight)
        ax.add_patch(plt.Rectangle((-0.5, i - 0.5), len(chars), 1, fc="none", ec=AMBER, lw=2.5, clip_on=False))
    ax.set_xticks(range(len(chars)), [t(f"char_{c}") for c in chars], rotation=30, ha="right")
    ax.set_yticks(range(len(styles)), [t(f"style_{s}") for s in styles])
    ax.tick_params(length=0)
    ax.grid(False)
    ax.spines[:].set_visible(False)
    title(ax, main or t("heat_title"), sub or t("heat_sub"))
    fig.tight_layout()
    plt.show()
