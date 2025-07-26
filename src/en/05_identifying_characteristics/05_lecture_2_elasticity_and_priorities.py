# %% [markdown]
# # Chapter 5 - Lecture 2: scalability, elasticity and priorities
#
# [Version française](../../fr/05_identifying_characteristics/05_lecture_2_elasticity_and_priorities.ipynb)
#
# [Lecture 1](05_lecture_1_from_business_words.ipynb) taught us to find candidates. It always finds too many. This
# lecture starts by separating two characteristics that people keep confusing, because Backbeat lives on one while
# believing it talks about the other. Then it tackles the awkward question: **which ones do we give up?**
#
# Outline:
# 1. Scalability and elasticity: quantity and speed
# 2. The experiment: same final load, two different rises
# 3. Five ways to absorb an opening
# 4. Why a long list is expensive
# 5. Choosing together: one page and three votes
# 6. Architecture or design?
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 5. The text,
# figures, data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch05_identifying as c5
from archkit.backbeat import sale_opening
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, suptitle, GREEN, BLUE, AMBER, RED, GRAY, INK, INK2, BG, DIV, PRIMARY, SECONDARY
set_style()

# %% [markdown]
# ## 1. Scalability and elasticity: quantity and speed
#
# - **Scalability**: the ability to serve *many* users without serious degradation. The question is "**how many?**".
# - **Elasticity**: the ability to absorb a *sudden* rise. The question is "**how quickly?**".
#
# > **Intuition.** A restaurant that goes from 20 to 200 covers in three years is scalable: it moved, hired,
# > reorganised its kitchen. A coach with 180 tourists parking at the door without warning tests its elasticity.

# %%
fig, axes = plt.subplots(1, 2, figsize=(12, 4), sharey=True)
months = np.arange(37)
axes[0].plot(months, 40 * 15 ** (months / 36), color=GREEN)
axes[0].set_xlabel(t("c5_months"))
axes[0].set_ylabel(t("c5_rps"))
minutes = np.linspace(-20, 40, 1200)
axes[1].plot(minutes, sale_opening(40, 600, opens_at=0)(minutes * 60), color=AMBER)
axes[1].set_xlabel(t("c5_minutes"))
for i, ax in enumerate(axes):
    ax.set_ylim(0, 660)
    title(ax, t(f"c5_two_t{i}"), t(f"c5_two_s{i}"))
fig.tight_layout()
plt.show()

# %% [markdown]
# Both curves go from 40 to 600 requests per second. On the left, we have three years to buy machines, rework a query,
# split a table. On the right, we have a few seconds. **The same figure in the specification ("600 requests per
# second") covers two different architecture problems.**
#
# The two are independent:
#
# | | Not very elastic | Elastic |
# |---|---|---|
# | **Not very scalable** | a venue's internal tool | small site that doubles quickly but hits its single database |
# | **Scalable** | hotel booking: many people, predictable seasons | concert ticketing |
#
# ## 2. The experiment: same final load, two different rises
#
# Take a group of identical machines, 50 requests per second each, and an autoscaler that adds some when the load goes
# up. It aims for machines that are 70% busy. A machine takes **2 minutes** to start once ordered. A visitor who would
# have to wait more than 10 seconds leaves: the request is lost. All these numbers are invented, but plausible.

# %%
slow, fast = c5.scale(c5.ramp(40, 600, 7200)), c5.scale(c5.ramp(40, 600, 60))
heads = [t("c5_auto_slow"), t("c5_auto_fast", p=fmt(c5.lost_after_ramp(60, 120), 0, pct=True))]
fig, axes = plt.subplots(1, 2, figsize=(12, 4.2), sharey=True)
for ax, run, head in zip(axes, (slow, fast), heads):
    x = (np.arange(len(run.load)) - 300) / 60
    ax.fill_between(x, run.capacity, run.load, where=run.load > run.capacity, color=RED, alpha=0.25, lw=0)
    ax.plot(x, run.capacity, color=BLUE, drawstyle="steps-post", label=t("c5_capacity"))
    ax.plot(x, run.load, color=AMBER, label=t("c5_load"))
    ax.set_xlabel(t("c5_minutes"))
    title(ax, head, t("c5_auto_sub"))
axes[0].set_ylabel(t("c5_rps"))
axes[0].legend(loc="upper left")
fig.tight_layout()
plt.show()
print(fmt(fast.lost.sum(), 0), "|", fmt(slow.lost.sum(), 0))

# %% [markdown]
# **Reading.** On the left, the blue steps stay above the load: the autoscaler has time. On the right, it reacts just as
# quickly, but the machines arrive after the crowd; the red area is what the system could not serve, about 56,000 lost
# requests. Notice too that the autoscaler goes beyond 600: it keeps a margin, which has a price.
#
# This system is therefore **scalable without being elastic**. Everything depends on two durations: that of the rise,
# and that of the reaction.

# %%
rises, boots = [10, 60, 120, 300, 600, 1800, 3600], [480, 240, 120, 60, 30, 0]
lost = np.array([[100 * c5.lost_after_ramp(r, b) for r in rises] for b in boots])


def duration(s):
    return t("c5_sec", n=s) if s < 60 else t("c5_min", n=s // 60)


fig, ax = plt.subplots(figsize=(9, 4.6))
ax.imshow(lost, cmap=c5.LOSS_MAP, vmin=0, vmax=36, aspect="auto")
for (i, j), v in np.ndenumerate(lost):
    ax.text(j, i, fmt(v, 0) if v >= 0.05 else "0", ha="center", va="center", color=BG if v > 25 else INK, fontsize=10)
ax.set_xticks(range(len(rises)), [duration(r) for r in rises])
ax.set_yticks(range(len(boots)), [duration(b) for b in boots])
ax.set_xlabel(t("c5_heat_x"))
ax.set_ylabel(t("c5_heat_y"))
ax.grid(False)
title(ax, t("c5_heat_title"), t("c5_heat_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** Bottom right, all is well: the rise is slower than the reaction. Top left, a third of the requests
# disappear. The border follows the diagonal: **it is not the height of the peak that makes a system fragile, it is the
# ratio between the speed of the crowd and the speed of the reaction.**
#
# This gives two levers: react faster (start in 30 seconds rather than 2 minutes), or spread the rise. The model ignores
# the database, which cannot be duplicated in two minutes: in reality it is often the true ceiling (we return to it in
# [chapter 7](../07_scope_of_characteristics/README.md)).
#
# ## 3. Five ways to absorb an opening
#
# Backbeat's opening has one huge advantage: **we know when it happens**. Let us compare five strategies over a full
# day, with an opening at noon. The *waiting room* keeps the extra visitors on a lightweight page instead of losing
# them. The *planned rise* starts the machines a quarter of an hour before.

# %%
runs = c5.strategies(c5.opening_day())
values = [[100 * r.lost_share for r in runs.values()], [r.worst_wait for r in runs.values()],
          [r.machine_hours for r in runs.values()]]
colors = [GRAY, BLUE, GREEN, AMBER, RED]
fig, axes = plt.subplots(1, 3, figsize=(12.5, 4.3), sharey=True)
for i, (ax, v) in enumerate(zip(axes, values)):
    ax.barh(range(5), v, color=colors, height=0.62)
    for y, x in enumerate(v):
        ax.text(x + max(v) * 0.02, y, fmt(x, 1 if i == 0 else 0), va="center", fontweight="bold")
    ax.set_xlim(0, max(v) * 1.18)
    ax.set_title(t(f"c5_str_t{i}"), fontsize=10.5)
    ax.grid(axis="y", visible=False)
axes[0].set_yticks(range(5), [t(f"c5_str_{k}") for k in runs])
axes[0].invert_yaxis()
suptitle(fig, t("c5_str_title"), t("c5_str_sub"))
fig.tight_layout(rect=(0, 0, 1, 0.9))
plt.show()

# %% [markdown]
# | Strategy | Advantage | Drawback | Choose it if |
# |---|---|---|---|
# | 2 fixed machines | nothing to tune | loses the most people | flat traffic |
# | Autoscaler alone | follows slow rises | arrives too late at the opening | variable traffic without bursts |
# | Autoscaler and planned rise | no loss, cost close to the minimum | assumes time and size are known | expected bursts |
# | Autoscaler and waiting room | no loss, even if we misjudged the size | up to 8 minutes of waiting, one more part | unexpected bursts, limited stock |
# | 12 fixed machines | simple, always ready | almost 6 times more expensive | constant bursts, or very cheap computing |
#
# **Beware of the first column.** A 1.3% loss looks modest; it is concentrated on the minutes that follow the opening,
# that is to say on the day's revenue. An average over 24 hours hides the only moment that matters (chapter 6).
#
# Backbeat will combine the planned rise (the normal case) and the waiting room (the safety net). Notice that the
# solution does not come from the autoscaler but from **business** knowledge: the time of the opening.
#
# ## 4. Why a long list is expensive
#
# Show a committee a list of twenty characteristics and ask which ones they want. The answer will always be "all of
# them". Yet a characteristic is not added like an item in a basket: it acts on the others. Encrypting exchanges
# strengthens security and slows down responses; requiring a double approval helps audits and holds back releases.

# %%
m = c5.tension_matrix()
n = len(m)
fig, ax = plt.subplots(figsize=(8.2, 6.4))
shown = np.ma.masked_where(np.triu(np.ones_like(m, bool)), m)
ax.imshow(shown, cmap=DIV, vmin=-1.9, vmax=1.9)
for i in range(n):
    for j in range(i):
        if m[i, j]:
            ax.text(j, i, "+" if m[i, j] > 0 else "−", ha="center", va="center", fontsize=14, color=INK)
names = [c5.cname(c) for c in c5.TENSION_CHARS]
ax.set_xticks(range(n - 1), names[:-1], rotation=40, ha="right")
ax.set_yticks(range(1, n), names[1:])
ax.set_ylim(n - 0.5, 0.5)
ax.set_xlim(-0.5, n - 1.5)
ax.grid(False)
ax.tick_params(length=0)
ax.spines[:].set_visible(False)
title(ax, t("c5_ten_title"), t("c5_ten_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# The last row says the most: **simplicity** suffers from almost everything, and is only helped by testability and
# deployability. Every quality we add is first paid for in simplicity.
#
# How many tensions must be settled as the list gets longer? With $k$ characteristics there are $k(k-1)/2$ pairs, so the
# number of tensions grows roughly like the **square** of $k$. Let us check by counting every possible list.

# %%
sizes = c5.tensions_by_size()
k = np.array(list(sizes))
low, mean, high = (np.array([f(v) for v in sizes.values()]) for f in (min, np.mean, max))
ours = c5.count_tensions(c5.DRIVING)
fig, ax = plt.subplots(figsize=(8.6, 4.5))
ax.fill_between(k, low, high, color=SECONDARY[200], alpha=0.6, lw=0)
ax.plot(k, mean, color=AMBER, marker="o")
ax.text(9.1, 9.6, t("c5_cnt_mean"), color=SECONDARY[700])
ax.scatter([7], [ours], s=110, color=GREEN, zorder=5)
ax.annotate(t("c5_cnt_us") + f" ({ours})", (7, ours), xytext=(7.6, 1.2), color=PRIMARY[700],
            arrowprops=dict(arrowstyle="-", color=GREEN))
ax.set_xticks(k)
ax.set_xlabel(t("c5_cnt_x"))
ax.set_ylabel(t("c5_cnt_y"))
title(ax, t("c5_cnt_title"), t("c5_cnt_sub"))
fig.tight_layout()
plt.show()
print(" ".join(f"{a}:{fmt(b, 1)}" for a, b in zip(k, mean)))

# %% [markdown]
# **Reading.** Three characteristics raise less than one trade-off on average; seven raise more than six; eleven,
# seventeen. The wide band says something else that is useful: for the same length, **the choice matters as much as the
# number**. A list of four well-matched characteristics may contain no tension at all.
#
# Trying to satisfy everything has a name in the book: the *generic* architecture, good at everything and therefore at
# nothing. The authors tell the story of the **Vasa**, a 17th-century Swedish warship to which the king wanted to add
# ever more guns and decks. Too heavy at the top, she capsized on her very first outing, in Stockholm harbour. Each
# addition, taken alone, seemed reasonable.
#
# **And too few?** Too short a list is dangerous too: for a ticket seller, forgetting data integrity ends in court. The
# goal is not the minimal list, it is the *defensible* list: for each row, someone can say what would happen without it.
#
# ## 5. Choosing together: one page and three votes
#
# The book suggests a one-page worksheet. Here is ours, filled in for Backbeat's "Network" stage. Seven rows at most for
# the driving ones; the implicit ones stay aside unless they require special effort; the candidates set aside are
# **kept**, so that the debate is not held again in six months.

# %%
c5.draw_worksheet()

# %% [markdown]
# Where do the three amber rows come from? Ranking seven characteristics means choosing among $7! = 5{,}040$ possible
# orders: the meeting will never end. Choosing **three priorities without ordering them** means choosing among 35
# possibilities, and everyone can do it in two minutes.

# %%
count = c5.tally()
grid = np.array([[c in v for c in count] for v in c5.VOTES.values()], float)
fig, ax = plt.subplots(figsize=(10, 4.1))
for (i, j), v in np.ndenumerate(grid):
    ax.scatter(j, i, s=330, color=AMBER if v and j < 3 else (BLUE if v else "#E6EAE4"))
for j, total in enumerate(count.values()):
    ax.text(j, len(grid) + 0.05, total, ha="center", va="center", fontsize=15, fontweight="bold",
            color=SECONDARY[700] if j < 3 else INK2)
ax.axhline(len(grid) - 0.45, color=GRAY, lw=1)
ax.set_yticks(range(len(grid) + 1), [t(f"c5_vote_{v}") for v in c5.VOTES] + [t("c5_vote_total")])
ax.set_xticks(range(len(count)), [c5.cname(c).replace(" ", "\n", 1) for c in count])
ax.set_ylim(len(grid) + 0.5, -0.6)
ax.set_xlim(-0.6, len(count) - 0.4)
ax.grid(False)
ax.tick_params(length=0)
ax.spines[:].set_visible(False)
title(ax, t("c5_vote_title"), t("c5_vote_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** Availability, elasticity and data integrity stand out. But look also at what the total does not say:
# deployability has a single vote, that of the product manager. It stays on the sheet, outside the trio, and this must
# be **said out loud** to her: new features will ship a little more slowly, and here is why.
#
# | | Advantages | Limits |
# |---|---|---|
# | Three votes each | quick, everyone speaks, disagreement becomes visible | the count depends on who is invited |
# | Full ranking | very precise | endless, false sense of accuracy |
# | The architect decides alone | immediate | nobody will defend the list |
#
# The architect is not a mere vote counter: if nobody votes for security although the law requires it, it is up to them
# to put it back on the table. A complementary exercise, taken from the book: ask **which one we would sacrifice**. The
# question awakens convictions better than a vote.
#
# ## 6. Architecture or design?
#
# One last filter. A real need does not always require an architectural structure. The rules specific to each venue
# (taxes, seat maps, access control) can live in the code, with a base class and variants, or in the structure, with a
# core and plug-ins.

# %%
d = Diagram(12.5, 5.2, title=t("c5_ad_title"), subtitle=t("c5_ad_sub"))
q0 = d.box(2.2, 4.0, t("c5_ad_q0"), w=2.9, h=1.1, kind="accent")
q1 = d.box(6.3, 4.0, t("c5_ad_q1"), w=2.9, h=1.1, kind="accent")
none = d.box(2.2, 1.1, t("c5_ad_none"), w=2.9, h=1.4)
design = d.box(6.3, 1.1, t("c5_ad_design"), w=3.3, h=1.4, kind="blue")
arch = d.box(10.6, 4.0, t("c5_ad_arch"), w=3.2, h=1.4, kind="primary")
d.arrow(q0, q1, t("c5_yes"))
d.arrow(q1, arch, t("c5_yes"))
d.arrow(q0, none, t("c5_no"), text_offset=(0.4, -0.1))
d.arrow(q1, design, t("c5_no"), text_offset=(0.4, -0.1))
d.show()

# %% [markdown]
# At the "Club" stage, twelve venues and two variants: design is enough. At the "Festival" stage, nine hundred venues
# and dozens of access control devices: the same need becomes structural. **A characteristic can therefore enter the
# architecture along the way**, and the question comes back at every change of scale. It is decided with the developers,
# who know what each option costs.
#
# **Alternatives and perspectives.** Other approaches structure the same search: *quality scenarios* (source, stimulus,
# response, measure) and the ATAM method of the Software Engineering Institute, more complete and heavier. They suit
# critical systems. For most teams, one page kept up to date beats a hundred-page file that nobody reopens.
#
# > **Key takeaway.** Scalability answers "how many?", elasticity "how quickly?"; an autoscaler provides the first, not
# > always the second, and knowing the time of the peak beats reacting fast. Every characteristic we add pulls on the
# > others: tensions grow like the square of the list. Keep seven rows at most, choose three priorities together,
# > without ordering them, and write down what was set aside.
#
# **Next:** [exercises](05_exercises.ipynb), then [chapter 6, measuring and governing](../06_measuring_and_governing/README.md).
