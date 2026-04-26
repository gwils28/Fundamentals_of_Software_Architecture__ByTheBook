# %% [markdown]
# # Chapter 27 - Lecture 2: the journey of Backbeat
#
# [Version française](../../fr/27_laws_revisited/27_lecture_2_backbeat_journey.ipynb)
#
# You have followed Backbeat, our fictional ticketing company, from four developers and a few clubs to sixty people and
# festivals. This last lecture looks at the road from above. What changed? What did **not** change? And above all, what should
# you keep for your own systems?
#
# Outline:
# 1. Three stages in one picture
# 2. Before: the club and the network
# 3. After: the festival
# 4. Was it the right time?
# 5. The method on one page
# 6. Which decision should be reopened first?
# 7. Limits and perspectives
# 8. And now, practise
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 27. The texts, figures,
# data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import backbeat, ch27_laws as c27
from archkit.diagrams import Diagram, Sequence
from archkit.plotting import set_style, title, suptitle, PRIMARY, SECONDARY, NEUTRAL, INK, BG
set_style()

# %% [markdown]
# ## 1. Three stages in one picture

# %%
d = Diagram(14, 6.6, title=t("c27_trip_title"), subtitle=t("c27_trip_sub"), scale=0.88)
previous = None
for x, stage in zip((2.4, 7.0, 11.6), ("club", "network", "festival")):
    s = backbeat.STAGES[stage]
    d.text(x, 6.3, t("c27_st_" + stage), fontsize=13, fontweight="bold")
    context = d.box(x, 5.2, t("c27_trip_ctx", dev=s["developers"], venues=s["venues"], peak=fmt(s["peak_rps"], 0)), w=3.4,
                    h=1.4, kind="neutral")
    question = d.box(x, 3.2, t("c27_trip_q_" + stage), w=4.0, h=1.0, kind="accent")
    answer = d.box(x, 1.1, t("c27_trip_a_" + stage), w=3.4, h=1.4, kind="primary", bold=True)
    d.arrow(context, question)
    d.arrow(question, answer)
    if previous:
        d.arrow(previous, answer)
    previous = answer
d.show()

# %% [markdown]
# **How to read it.** From top to bottom: a context asks a question, an architecture answers it. From left to right: when the
# context changes, the question changes, and yesterday's answer becomes the starting point of the next one. None of the three
# architectures is "the right one". Each was the least bad, for a while.
#
# Also note what the bottom arrows do not say: nothing was thrown away. The layers of the beginning still live **inside** the
# modules, and the modules became domain services.
#
# ## 2. Before: the club and the network

# %%
fig, axes = plt.subplots(1, 2, figsize=(13, 5.2))
d = Diagram(6.8, 5.4, title=t("c27_t_club"), ax=axes[0])
layers = [d.box(3.4, y, t(k), w=5.0, h=0.8, kind="primary") for y, k in
          ((4.6, "c27_l_pres"), (3.35, "c27_l_biz"), (2.1, "c27_l_data"))]
base = d.db(3.4, 0.7, t("database"), w=2.4, h=0.9)
for a, b in zip([*layers], [*layers[1:], base]):
    d.arrow(a, b)
d.check()
d = Diagram(6.8, 5.4, title=t("c27_t_network"), ax=axes[1])
catalogue = d.box(1.7, 4.6, t("c27_catalogue"), w=2.6, h=0.8, kind="primary")
sales = d.box(5.1, 4.6, t("c27_m_sales"), w=2.6, h=0.8, kind="primary")
access = d.box(1.7, 3.1, t("c27_m_access"), w=2.6, h=0.8, kind="primary")
settle = d.box(5.1, 3.1, t("c27_m_settle"), w=2.6, h=0.9, kind="primary")
base = d.db(5.1, 0.95, t("c27_schema").replace(", ", ",\n"), w=3.0, h=1.2)
plug = d.box(1.7, 1.2, t("c27_m_plug"), w=1.9, h=0.9, kind="accent")
d.arrow(sales, catalogue)
d.arrow(settle, sales)
d.arrow(access, plug)
d.arrow(settle, base)
d.check()
suptitle(fig, t("c27_two_title"), y=1.04)
fig.tight_layout()
plt.show()

# %% [markdown]
# **The club** ([chapter 10](../10_layered/README.md)) sorts the code by technical role. For four people who talk every
# morning, it is readable, quick to deliver and cheap. The day a new tax forces eighteen people to touch all three layers,
# this way of sorting becomes a brake.
#
# **The network** ([chapter 11](../11_modular_monolith/README.md)) sorts the code by business domain, in a single deployed
# block. The nightly settlement follows a pipeline ([chapter 12](../12_pipeline/README.md)), and what differs from one venue to
# another becomes a plug-in ([chapter 13](../13_microkernel/README.md)). (To stay readable, the diagram shows only some of the
# modules and a single one of the links to the database.)
#
# The gain of this stage was not technical: **the teams stopped stepping on each other's toes**.
#
# ## 3. After: the festival
#
# At the "festival" stage, the system has three needs that do not look alike. [Chapter 19](../19_choosing_a_style/README.md)
# therefore kept three styles, each where it is useful.

# %%
d = Diagram(14, 7.0, title=t("c27_fest_title"), subtitle=t("c27_fest_sub"), scale=0.88)
d.zone(2.35, 3.3, 4.2, 5.4, t("c27_z_open"), kind="accent")
d.zone(7.05, 3.3, 4.2, 5.4, t("c27_z_core"), kind="primary")
d.zone(11.75, 3.3, 4.2, 5.4, t("c27_z_after"), kind="blue")
grid = d.box(2.35, 4.6, t("c27_grid"), w=2.4, h=1.4, kind="accent", bold=True)
catalogue = d.box(6.0, 3.0, t("c27_catalogue"), w=1.8, h=0.7, kind="primary")
sales = d.box(7.9, 4.6, t("c27_m_sales"), w=2.0, h=0.9, kind="primary", bold=True)
base = d.db(7.05, 1.4, t("database"), w=2.2, h=0.9)
d.arrow(sales, grid, t("c27_seq_confirm"), src="left", dst="right", text_offset=(0, 0.12))
d.arrow(catalogue, base)
d.arrow(sales, base)
d.arrow(grid, base, src="bottom", dst="left", ls="--")
topic = d.queue(10.75, 4.6, "", w=0.9, h=0.6)
d.arrow(sales, topic, t("c27_sold"), ls="--")
for y, k in ((5.1, "tickets"), (4.05, "notifications"), (2.95, "settlement"), (1.9, "reporting")):
    d.arrow(topic, d.box(12.85, y, t("bb_" + k), w=1.75, h=0.65, kind="blue"), src="right", dst="left", ls="--")
d.show()

# %% [markdown]
# **How to read it.** In the centre, the core: a few domain services around a mostly shared database
# ([chapter 14](../14_service_based/README.md)). On the left, the in-memory grid that absorbs festival openings
# ([chapter 16](../16_space_based/README.md)). On the right, everything that can wait a few seconds after the payment
# ([chapter 15](../15_event_driven/README.md)).
#
# Let us play a purchase to see **who waits for what**.

# %%
s = Sequence([t("customer"), t("bb_seating"), t("c27_m_sales"), t("c27_bank"),
              t("c27_after")], title=t("c27_seq_title"), subtitle=t("c27_seq_sub"), width=12,
             kinds=["neutral", "accent", "primary", "neutral", "blue"])
s.call(0, 1, t("c27_seq_choose"))
s.reply(1, 0, t("c27_seq_held"))
s.call(0, 2, t("c27_seq_pay"))
s.call(2, 1, t("c27_seq_confirm"))
s.call(2, 3, t("c27_seq_pay"))
s.reply(3, 2, "OK")
s.send(2, 4, t("c27_seq_event"))
s.reply(2, 0, t("c27_seq_ok"))
s.gap(t("c27_seq_gap"))
s.work(4, t("c27_seq_mail"))
s.show()

# %% [markdown]
# Three calls make the customer wait, because their answer is needed: hold, confirm, pay. The rest is no longer the
# customer's concern. This is the third law in action: not "all synchronous" or "all asynchronous", but a **boundary placed
# with care**.
#
# | Notion | Where it helped along the way |
# |---|---|
# | [Characteristics](../04_characteristics_defined/README.md) | business words turned into measures: "it must hold" → 6,000 requests/s |
# | [Connascence and coupling](../03_modularity/README.md) | deciding which modules could become services |
# | [Quantum](../07_scope_of_characteristics/README.md) | seeing that sale openings deserved their own regime |
# | [Fitness functions](../06_measuring_and_governing/README.md) | preventing a module from reading another one's tables, without a meeting |
# | [Risks](../22_analyzing_risk/README.md) and [decisions](../21_architectural_decisions/README.md) | accepting the grid while knowing its weaknesses |
#
# ## 4. Was it the right time?
#
# With hindsight, it is tempting to say: "we should have started with the final architecture". Let us check both halves of that
# sentence. First: what would have happened if Backbeat had **kept** the previous architecture? Let us put each generation
# through a festival opening: 6,000 requests per second, which then slowly fade.

# %%
s = backbeat.STAGES["festival"]
fig, ax = plt.subplots(figsize=(10.5, 4.6))
styles = {"club": (SECONDARY[600], (330, 700)), "network": (PRIMARY[500], (590, 50)), "festival": (PRIMARY[800], (150, 0.14))}
for stage, (color, spot) in styles.items():
    wait = c27.opening_wait(c27.CAPACITY[stage], s["normal_rps"], s["peak_rps"])
    ax.plot(np.maximum(wait, 0.1), color=color, lw=2.6)
    ax.text(*spot, t("c27_cap_" + stage, n=fmt(c27.CAPACITY[stage], 0)), color=color, fontsize=10.5)
ax.set_yscale("log")
ax.set_ylim(0.07, 4000)
ax.set_yticks([0.1, 1, 10, 100, 1000], ["0", "1", "10", "100", fmt(1000, 0)])
ax.set_xlabel(t("c27_wait_x"))
ax.set_ylabel(t("c27_wait_y"))
title(ax, t("c27_wait_title"), t("c27_wait_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** With the capacity of the network stage, the wait climbs above **3 minutes** (203 s). With that of the club, it
# exceeds **30 minutes**, and the queue has still not drained a quarter of an hour later. Staying was therefore not an option.
# Yet each of the two handled the peak of **its own** stage without any wait (40 and 600 requests per second).
# (Capacities are invented, with a plausible order of magnitude. The model assumes endlessly patient customers: in real life,
# they give up or, worse, reload the page and add to the load.)
#
# Should they have started with the end, then? Let us reuse the method of chapter 19: how many **stars are missing** in each
# architecture with respect to the driving needs of each stage, and at what cost?

# %%
fit = c27.stage_fit()
names, stages = ["layered", "modular_monolith", "hybrid", "microservices"], ["club", "network", "festival"]
gaps = np.array([[fit[n, s][0] for s in stages] for n in names])
fig, ax = plt.subplots(figsize=(9.6, 4.6))
ax.imshow(np.minimum(gaps, 10), cmap=plt.matplotlib.colors.LinearSegmentedColormap.from_list(
    "gap", [PRIMARY[200], SECONDARY[100], SECONDARY[600]]), aspect="auto")
for i, n in enumerate(names):
    for j, s in enumerate(stages):
        ax.text(j, i, t("c27_fit_cell", m=gaps[i, j], c=fit[n, s][1]), ha="center", va="center", fontsize=11,
                color=BG if gaps[i, j] >= 10 else INK)
ax.set_xticks(range(3), [t("c27_st_" + s) for s in stages])
ax.set_yticks(range(4), [t("c27_a_hybrid") if n == "hybrid" else t("style_" + n) for n in names])
ax.grid(False)
ax.tick_params(length=0)
title(ax, t("c27_fit_title"), t("c27_fit_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** Read it column by column.
#
# - **Club**: the two monoliths are sufficient, at a cost of 1. The hybrid and the microservices would be more expensive *and*
#   less suited, because they lack **simplicity**, the first need of a team of four.
# - **Network**: only the modular monolith lacks nothing.
# - **Festival**: the monoliths fall behind. The hybrid covers every driving need. Microservices everywhere come very close (4
#   missing stars, on sale openings), at a cost of 5 instead of 4.
#
# *To be honest.* At the "festival" stage, the needs of three groups add up, so the numbers cannot be compared from one column
# to another. The cost shown for the hybrid is that of its most expensive style; living with three styles also has a price,
# which is missing from the calculation. And the hybrid was **chosen with these very ratings**: its zero is not independent
# evidence. A team already at ease with microservices could decide otherwise without being wrong.
#
# > **The right time** is neither "as early as possible" nor "when everything is on fire". It is when a measured signal gets
# > close to the threshold you had written down. Hence the importance of writing it.
#
# ## 5. The method on one page
#
# The architecture changed at every stage. The way to find it never did.

# %%
d = Diagram(13, 6.4, title=t("c27_cyc_title"), subtitle=t("c27_cyc_sub"), scale=0.9)
spots = [(2.2, 5.3), (6.5, 5.3), (10.8, 5.3), (10.8, 1.1), (6.5, 1.1), (2.2, 1.1)]
kinds = ["accent", "primary", "primary", "blue", "blue", "teal"]
steps = [d.box(x, y, t(f"c27_cyc_{i}"), w=3.3, h=1.1, kind=k) for i, ((x, y), k) in enumerate(zip(spots, kinds))]
for i in range(6):
    d.arrow(steps[i], steps[(i + 1) % 6])
d.box(6.5, 3.2, t("c27_cyc_mid"), w=3.6, h=1.4, kind="dark", bold=True)
d.show()

# %% [markdown]
# If you were to keep only one page of the book, keep this one. A few points of attention, drawn from the journey:
#
# | Step | The common mistake | The good habit |
# |---|---|---|
# | Listen | marking everything as "critical" | three driving characteristics, not ten |
# | Components | one entity, one component | start from what users do |
# | Style | choosing for the whole system | choosing per group of needs |
# | Write | describing the solution | describing the options that were **ruled out** |
# | Convince | imposing | showing a number, or a trial |
# | Check | one audit a year | an automatic test at every delivery |
#
# ## 6. Which decision should be reopened first?
#
# Every decision rests on an assumption. The second corollary asks us to watch it. For five assumptions, Backbeat therefore
# wrote down the current value, the observed growth and the **threshold** beyond which people sit around the table again. With
# constant growth, a value $v$ that grows by a factor $g$ per year reaches the threshold $s$ after
#
# $$
# \text{months} = 12 \times \frac{\ln(s / v)}{\ln g}
# $$

# %%
months = {k: c27.months_before_review(*v) for k, v in c27.ASSUMPTIONS.items()}
order = sorted(months, key=months.get, reverse=True)
fig, ax = plt.subplots(figsize=(10.5, 4.6))
for i, k in enumerate(order):
    now, _, limit = c27.ASSUMPTIONS[k]
    share = 100 * now / limit
    ax.barh(i, 100, 0.5, color=NEUTRAL[200])
    ax.barh(i, share, 0.5, color=SECONDARY[600] if months[k] < 30 else PRIMARY[500])
    ax.text(share - 1.5, i, fmt(now / limit, 0, pct=True), ha="right", va="center", color=BG, fontsize=10.5, fontweight="bold")
    ax.text(102, i, t("c27_rev_left", n=fmt(months[k], 0)), va="center", fontsize=11)
ax.set_yticks(range(5), [t("c27_r_" + k) for k in order])
ax.set_xlim(0, 115)
ax.set_xticks([0, 25, 50, 75, 100])
ax.grid(axis="y", visible=False)
title(ax, t("c27_rev_title"), t("c27_rev_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** The assumption closest to its threshold is indeed the first to reopen: releases, in 25 months. But look at the
# second one. Changes to the shared schema are only at **40%** of their threshold, and yet they will reach it in 27 months,
# before the peak load, which is already at 75%. A reassuring level can hide a steep slope. *Watch the speed too.*
#
# A table of thresholds does not replace judgement. Growth is never constant, and the real surprises (a takeover, a law, a
# competitor) have no bar in the figure. So Backbeat reviews its assumptions twice a year, and at every important event.
#
# ## 7. Limits and perspectives
#
# **What our running example does not show.** Backbeat is a tidy fiction. In real life, numbers are missing, old code resists,
# key people leave, and some decisions are made in a hurry. Our simulations are magnifying glasses: they enlarge one mechanism
# and ignore the rest.
#
# **Directions to explore:**
#
# - **Evolutionary architecture.** Planning for change rather than for the final state: fitness functions everywhere,
#   reversible decisions first.
# - **Internal platforms.** Offering teams a paved road (deployment, monitoring, security) lowers the cost of distributed
#   styles. Their price: one more team, and a new point shared by everyone.
# - **Data and AI.** They bring new needs: answers that are not always identical, pay-per-use costs, data to govern. An
#   assistant can suggest options or review an ADR; it knows neither your full context nor your political constraints. The law
#   about the why applies to its suggestions too.
# - **Intersections.** [Chapter 26](../26_architectural_intersections/README.md) showed it: an architecture that is right but
#   misaligned with infrastructure, data or the organisation fails all the same.
#
# ## 8. And now, practise
#
# The book ends on simple advice: **practise**. You become an architect by designing architectures, yet you design few of them
# in a career. So you have to create the opportunities. A case study (a *kata*) has no answer key, only trade-offs that are
# explained more or less well.
#
# | Pace | Exercise | What it trains |
# |---|---|---|
# | 20 minutes a day | reading outside your field | breadth ([chapter 2](../02_architectural_thinking/README.md)) |
# | once a week | a past decision, rewritten as an ADR | the why |
# | once a month | a kata in a group of three or four, then cross-presentations | trade-offs, communication |
# | twice a year | your personal radar: adopt, try, assess, avoid | keeping up to date |
# | once a year | rereading your old ADRs: what has aged? | humility |
#
# **Reading to go further:**
#
# - *Software Architecture: The Hard Parts*, by Neal Ford, Mark Richards, Pramod Sadalage and Zhamak Dehghani: the trade-offs of
#   distributed systems, in depth;
# - *Building Evolutionary Architectures*, by Neal Ford, Rebecca Parsons, Patrick Kua (and Pramod Sadalage for the 2nd
#   edition): fitness functions;
# - *Domain-Driven Design*, by Eric Evans: finding the boundaries of the business;
# - *Designing Data-Intensive Applications*, by Martin Kleppmann: what really happens underneath databases;
# - *Release It!*, by Michael Nygard: surviving failures;
# - *Team Topologies*, by Matthew Skelton and Manuel Pais: teams as a material of architecture.
#
# > **Key takeaway.** Backbeat went through three architectures and a single method: listen, split, choose per need, write down
# > the why, check, start again. A good architecture is not one that lasts forever. It is one for which you can say **why it is
# > there, and what would make it go**.
#
# **Next:** the [exercises](27_exercises.ipynb), including one last complete kata. Then it is your turn.
