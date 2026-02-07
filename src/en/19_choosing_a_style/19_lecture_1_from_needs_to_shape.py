# %% [markdown]
# # Chapter 19 - Lecture 1: from needs to shape
#
# [Version française](../../fr/19_choosing_a_style/19_lecture_1_from_needs_to_shape.ipynb)
#
# Nine styles have been studied, from layers (chapter 10) to microservices (chapter 18). Which one should you take? The
# honest answer is "it depends". It is true, but useless if you stop there. This chapter says **what** it depends on, and
# in which order to ask the questions.
#
# This first lecture prepares the choice: it cuts up the problem. The second one makes the choice, then attacks it to see
# whether it holds.
#
# Outline:
# 1. Why fashions change
# 2. The decision path
# 3. First question: one set of needs, or several?
# 4. The shape of the problem and the shape of the style
# 5. Second question: where does the data live?
# 6. Third question: synchronous or asynchronous?
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 19. The text, figures,
# data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import backbeat
from archkit import ch19_choosing as c19
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, RED, BG, INK, INK2, PRIMARY, SECONDARY, SEQ
set_style()

# %% [markdown]
# ## 1. Why fashions change
#
# Architecture has its fashions too. They are not absurd: a style spreads because it heals a very real pain, then its own
# pain is discovered, and the next one arrives.

# %%
d = Diagram(12, 4.8, title=t("c19_pain_title"), subtitle=t("c19_pain_sub"))
cures = []
for i in range(4):
    x = 1.5 + 3 * i
    pain = d.box(x, 3.7, t(f"c19_pain_{i}"), w=2.5, h=1.3, kind="danger")
    cure = d.box(x, 1.2, t(f"c19_cure_{i}"), w=2.5, h=1.1, kind="primary", bold=True)
    d.arrow(pain, cure)
    if cures:
        d.arrow(cures[-1], pain, src="right", dst="left", color=RED)
    cures.append(cure)
d.show()

# %% [markdown]
# The book lists several engines behind these changes. Here is what each could look like at Backbeat:
#
# | Engine of change | Example at Backbeat |
# |---|---|
# | Lessons from the past | the SOA of the group that bought Backbeat showed the price of reuse at all costs (chapter 17) |
# | A moving ecosystem | containers make ordinary what used to require specialists |
# | New capabilities | an in-memory grid rented by the hour, for the duration of an opening |
# | Acceleration | a tool adopted this year may be outdated before the project ends |
# | A changing domain | Backbeat adds festivals to its clubs |
# | Technology | a database is no longer maintained by its vendor |
# | External causes | the price of a licence doubles |
#
# > **Key takeaway.** Knowing the current fashion is useful: it tells you which tools and skills will be easy to find. It
# > does not tell you whether the pain it heals is **yours**.
#
# ## 2. The decision path
#
# Choosing a style is not the first step of the work. It is the outcome of two analyses: the **domain** (chapter 8) and the
# **characteristics** (chapters 4 to 7).

# %%
d = Diagram(12.4, 6.4, title=t("c19_path_title"), subtitle=t("c19_path_sub"))
for x, w, key in ((1.75, 3.2, "in"), (6.2, 3.6, "q"), (10.75, 3.0, "out")):
    d.zone(x, 3.75, w, 5.0, t(f"c19_path_{key}"), fontsize=11)
inputs = [d.box(1.75, y, t(f"c19_path_a{i}"), w=2.7, h=1.1, kind="primary") for i, y in enumerate((4.6, 2.7))]
steps = [d.box(6.2, y, t(f"c19_path_q{i}"), w=3.1, h=h, kind="accent")
         for i, (y, h) in enumerate(((4.9, 1.2), (3.3, 0.9), (1.9, 0.8)))]
for i, y in enumerate((4.8, 3.35, 1.95)):
    d.box(10.75, y, t(f"c19_path_o{i}"), w=2.5, h=0.9, kind="blue")
for box in inputs:
    d.arrow(box, steps[0], src="right", dst="left")
d.arrow(steps[0], steps[1])
d.arrow(steps[1], steps[2])
d.arrow(steps[2], steps[0], t("c19_path_back"), src="right", dst="right", curve=0.45, ls="--", text_offset=(0.0, 0.3))
d.arrow((8.0, 1.65), (9.25, 1.65))
d.box(6.2, 0.5, t("c19_path_ctx"), w=11.8, h=0.6, kind="ghost", ls="--")
d.show()

# %% [markdown]
# The band at the bottom acts on every step. Before choosing, you need to know enough about:
#
# | Criterion | The question to ask | What the answer can change |
# |---|---|---|
# | The domain | which workflows matter, and when do they peak? | the components, the needs |
# | The characteristics | which ones will decide between success and failure? | almost everything: this is the main criterion |
# | The data | do we start from nothing, or from a database others already use? | whether splitting is possible at all |
# | The cloud | do we pay for what we use? what does moving data cost? | elasticity, the bill |
# | The organisation | a budget, a merger, an imposed supplier? | options ruled out in advance |
# | The teams and how they work | are tests and releases automated? | microservices, impractical without it |
# | The shape of the problem | does it look like the shape of a style? | a shortcut or a warning (part 4) |
#
# Notice what is missing: the business *as such*. "This is ticketing, so we need microservices" is not reasoning. Almost any
# style can serve almost any business; what sets them apart is the **qualities** they favour.
#
# ## 3. First question: one set of needs, or several?
#
# A monolith is deployed as one block. All its parts therefore share the same qualities: you cannot make only half of the
# block elastic. Hence the rule:
#
# > **One set of needs** is enough: a monolith fits (other reasons may still decide otherwise).
# > **Several sets of needs** that conflict: head for a distributed architecture.
#
# This is the idea of the **quantum** from chapter 7: the smallest part that can be deployed alone, with its own qualities.
# Let us rate, for each part of Backbeat at the "festival" stage, the required level, then group the parts whose needs
# never differ by more than one star.

# %%
groups = c19.group_parts()
order = [p for g in groups for p in g]
m = np.array([[c19.NEEDS[p][c] for c in c19.CHARS] for p in order])
fig, ax = plt.subplots(figsize=(10.5, 4.6))
ax.imshow(m, cmap=SEQ, vmin=0, vmax=6, aspect="auto")
for (i, j), v in np.ndenumerate(m):
    ax.text(j, i, v, ha="center", va="center", color=BG if v >= 4 else INK, fontweight="bold" if v == 5 else "normal")
row = 0
for g, name, color in zip(groups, ("core", "opening", "after"), (GREEN, AMBER, BLUE)):
    ax.add_patch(plt.Rectangle((-0.47, row - 0.46), len(c19.CHARS) - 0.06, len(g) - 0.08, fc="none", ec=color, lw=3))
    ax.text(len(c19.CHARS) - 0.35, row + len(g) / 2 - 0.5, t(f"c19_group_{name}"), color=color, fontweight="bold", va="center")
    row += len(g)
ax.set_xticks(range(len(c19.CHARS)), [t(f"char_{c}") for c in c19.CHARS], rotation=25, ha="right")
ax.set_yticks(range(len(order)), [t(f"c19_part_{p}") for p in order])
ax.tick_params(length=0)
ax.grid(False)
ax.spines[:].set_visible(False)
title(ax, t("c19_needs_title"), t("c19_needs_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** The calculation finds three groups:
#
# - the **backbone** (Catalogue, Sales): it changes often and must be easy to maintain, test and ship;
# - the **opening** (Seating): everything depends on responsiveness, scalability and elasticity;
# - **after the purchase** (Tickets, Reports, Settlement): nothing may be lost, and new reactions to a purchase keep being
#   added.
#
# The row for Sales often surprises people: if 6,000 requests arrive every second, how can an elasticity level of 2 be
# enough? Because the crowd does not pay all at once. It looks at seats and holds them, and the number of seats is limited.
# If a 20,000-seat festival sells out in ten minutes, with one payment per seat, that makes about 33 payments per second. As
# for the Catalogue pages, they are the same for everyone: a cache serves most of them, and the service itself does not have
# to grow.

# %%
peak = backbeat.STAGES["festival"]["peak_rps"]
payments = 20_000 / 600
fig, ax = plt.subplots(figsize=(9, 2.6))
ax.barh([1, 0], [peak, payments], color=[AMBER, GREEN], height=0.6)
ax.set_xscale("log")
ax.set_xlim(1, 30_000)
ax.set_yticks([1, 0], [t("c19_funnel_0"), t("c19_funnel_1")])
ax.text(peak * 1.1, 1, fmt(peak, 0), va="center", color=INK, fontweight="bold")
ax.text(payments * 1.1, 0, fmt(payments, 0), va="center", color=INK, fontweight="bold")
ax.text(95, 0, t("c19_funnel_note", n=fmt(peak / payments, 0)), va="center", color=INK2, fontstyle="italic")
ax.grid(axis="y", visible=False)
title(ax, t("c19_funnel_title"), t("c19_funnel_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# > **Key takeaway.** A traffic peak is not a need of the whole system. Following **where the crowd goes** avoids paying for
# > elasticity everywhere.
#
# Three precautions before concluding "three quanta":
#
# 1. **The needs must be independent in practice.** If Sales calls Seating synchronously on every click, slowness in one
#    becomes slowness in the other. A quantum is earned through its coupling, not only through its needs.
# 2. **The threshold is a choice.** With a tolerance of two stars instead of one, only two groups remain (exercise B1).
#    Grouping guides the discussion, it does not replace it.
# 3. **Distribution has a price** (network, separate data, operations: chapter 9). Slightly different needs are not enough;
#    they must be **contradictory**.
#
# ## 4. The shape of the problem and the shape of the style
#
# The book speaks of **isomorphism** between domain and architecture: from the Greek *isos*, equal, and *morphê*, shape. The
# idea is simple. Each style has an outline. When the outline of the problem looks like it, the style helps; otherwise, you
# fight against it.

# %%
fig, axes = plt.subplots(2, 3, figsize=(12, 7.2))
names = ["layered", "modular", "micro", "service", "event", "space"]
panels = dict(zip(names, [Diagram(6, 4.3, title=t(f"c19_iso_{n}"), ax=ax) for n, ax in zip(names, axes.flat)]))
d = panels["layered"]
for y in (3.7, 2.9, 2.1):
    d.box(3, y, "", w=4, h=0.55, kind="blue")
d = panels["modular"]
for x in (1.6, 3, 4.4):
    d.box(x, 3.1, "", w=1.1, h=1.5, kind="primary")
d.zone(3, 3.0, 4.6, 2.2, ls="-")
d = panels["micro"]
hub = d.box(3, 3, t("c19_core"), w=1.6, h=1.0, kind="dark")
for x, y in ((0.9, 3.7), (0.9, 2.3), (5.1, 3.7), (5.1, 2.3)):
    d.arrow(hub, d.box(x, y, "", w=0.9, h=0.6, kind="accent"), style="-")
d = panels["service"]
store = d.db(3, 2.05, "", w=1.8, h=0.9)
for x in (1.2, 3, 4.8):
    d.arrow(d.box(x, 3.6, "", w=1.2, h=0.8, kind="primary"), store)
d = panels["event"]
bus = d.queue(2.7, 2.95, w=1.5, slots=3)
d.arrow(d.box(0.9, 2.95, "", w=1.0, h=0.7, kind="primary"), bus, ls="--")
for y in (3.85, 2.95, 2.05):
    d.arrow(bus, d.box(5.0, y, "", w=1.0, h=0.6, kind="blue"), src="right", dst="left", ls="--")
d = panels["space"]
for x in (1, 2, 3, 4, 5):
    for y in (3.7, 2.95, 2.2):
        d.box(x, y, "", w=0.7, h=0.5, kind="accent")
for name, d in panels.items():
    d.text(3, 0.85, t(f"c19_iso_{name}_fit"), fontsize=9.5, color=INK)
    d.check()
fig.tight_layout()
plt.show()

# %% [markdown]
# The resemblance also works **against** some choices:
#
# - a workflow in which every screen depends on all the previous ones (an insurance contract, an artist residency
#   application) is strongly tied together by meaning. Spreading it over small independent services forces the whole context
#   to travel. A style that accepts deliberate coupling, such as services on a shared database, suits it better;
# - a system that must absorb crowds suffers inside a big, tightly coupled block: to copy the part under pressure, you must
#   copy the rest with it.
#
# > **Limit of the idea.** The outline is a clue, not a proof. Backbeat contains rules for each venue (microkernel),
# > reactions to a purchase (events) and thousands of seats to hold (space). One outline is not enough for a real system:
# > this is what lecture 2 will show.
#
# ## 5. Second question: where does the data live?
#
# A monolith usually has one relational database, sometimes a few. As soon as you distribute, you must decide **which
# service owns which data**, and how the others obtain it. This choice sets the number of network calls.
#
# The effect can be measured. Backbeat's 9 modules have 12 dependencies. Let us try **every** way to spread them over
# services (there are 21,147) and count the dependencies that become network calls.

# %%
table = c19.crossing_table()
k = np.array(list(table))
best = np.array([v.min() for v in table.values()])
mean = np.array([v.mean() for v in table.values()])
ours = c19.crossings(c19.FIVE_SERVICES)
fig, ax = plt.subplots(figsize=(9, 4.6))
ax.fill_between(k, best, [v.max() for v in table.values()], color=PRIMARY[100], lw=0)
ax.plot(k, mean, color=INK2, ls="--", marker="o")
ax.plot(k, best, color=GREEN, marker="o")
ax.scatter([5], [ours], s=90, color=SECONDARY[500], zorder=5)
ax.annotate(t("c19_cross_ours"), (5, ours), xytext=(6.1, 6.0), color=SECONDARY[800], fontsize=9.5, ha="left", va="center",
            arrowprops=dict(arrowstyle="-", color=SECONDARY[600]))
ax.text(3.1, 1.15, t("c19_cross_best"), color=GREEN)
ax.text(3.3, 7.75, t("c19_cross_mean"), color=INK2, ha="left")
ax.set_xlabel(t("c19_cross_x"))
ax.set_ylabel(t("c19_cross_y"))
ax.set_ylim(-0.3, 12.8)
title(ax, t("c19_cross_title"), t("c19_cross_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** The green area goes from the best to the worst split of each size. For five services, the number
# of links that cross the network goes from 6 to 12, twice as many, **with the same number of services**. A split drawn at
# random cuts 10 out of 12 on average.
#
# Backbeat's five services cut 8 of them: this is not the minimum. The splits at 6 all keep one large service of four or
# five modules, surrounded by small ones; they are thrifty with calls, but do not necessarily separate what has different
# needs. **The number of calls is a criterion, not the goal.** The model also has limits: it counts links, not how often they
# are used nor the size of the messages.
#
# | Where to put the data | Advantage | Price to pay | When |
# |---|---|---|---|
# | One shared database | simple transactions, free queries | a schema change affects everyone | similar needs, few teams |
# | One database per large domain | domains independent of one another | data to copy or to ask for | domains with different rhythms |
# | One database per service | maximum isolation | no more shared transactions, delayed consistency | many teams, very clear boundaries |
#
# > **Advice.** Separating the tables by domain **inside** a monolith costs almost nothing and makes a later split possible.
# > It is one of the cheapest options in the whole of architecture.
#
# ## 6. Third question: synchronous or asynchronous?
#
# The book's advice fits in one line: **synchronous by default, asynchronous when necessary**. A synchronous call is easy
# to write, test and debug. When does it stop being enough? Take a concrete case: a concert is cancelled. Within a minute,
# 2,000 customers ask for a refund; the bank accepts 10 per second, and the caller gives up after waiting 10 seconds.

# %%
fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.2), sharey=True)
time = np.linspace(0, 230, 400)
for ax, mode in zip(axes, ("sync", "async")):
    asked, done = c19.refund_burst(mode)
    curves = [("asked", asked, INK2, "--"), ("done", done[~np.isnan(done)], GREEN, "-")]
    if mode == "sync":
        curves.append(("failed", asked[np.isnan(done)], RED, "-"))
    for key, events, color, ls in curves:
        y = np.searchsorted(np.sort(events), time)
        ax.plot(time, y, color=color, ls=ls)
        offset = 60 if key == "asked" else (-270 if mode == "async" else 50)
        where = 175 if key != "done" or mode == "sync" else 140
        ax.text(where, np.interp(where, time, y) + offset, t(f"c19_ref_{key}"), color=color, ha="center")
    ax.set_xlabel(t("c19_ref_x"))
    title(ax, t(f"c19_ref_title_{mode}"), t("c19_ref_sub") if mode == "sync" else None)
axes[0].set_ylabel(t("c19_ref_y"))
axes[0].set_ylim(0, 2250)
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** In synchronous mode, 1,301 requests out of 2,000 fail, almost two in three. With a durable queue,
# none is lost; the last one is processed 200 seconds after the cancellation. The customer, however, does not see "you have
# been refunded" but "your request has been recorded". **The queue does not make the bank faster: it turns a failure into a
# wait.**
#
# The model is simplified: it ignores customers trying again, which would make the synchronous version worse, and assumes
# that the queue never fails.
#
# | | Synchronous | Asynchronous |
# |---|---|---|
# | Result | immediate, known to the caller | later, must be looked up |
# | Writing and debugging | simple | harder: order, duplicates, scattered traces |
# | A slow or broken service | blocks the caller | messages wait |
# | Effect on quanta | in operation the two services become one quantum | each keeps its own qualities |
# | Choose it if | what follows depends on the answer | the action can wait, or the speeds are very different |
#
# The third question can therefore **send you back to the first**: three quanta linked by synchronous calls become, for the
# duration of the call, a single one.
#
# > **Key takeaway.** Choosing a style means answering three questions, in order and with steps back: one or several sets of
# > needs, where the data lives, how the parts talk. At Backbeat, the analysis gives three groups of needs, a database to be
# > shared with care, and synchronous calls everywhere except after the purchase and towards the database during an opening.
#
# **Next:** [lecture 2, choosing and checking that the choice holds](19_lecture_2_deciding_and_testing.ipynb).
