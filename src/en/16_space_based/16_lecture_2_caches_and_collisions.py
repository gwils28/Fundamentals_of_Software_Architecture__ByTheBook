# %% [markdown]
# # Chapter 16 - Lecture 2: caches, collisions and choosing the style
#
# [Version française](../../fr/16_space_based/16_lecture_2_caches_and_collisions.ipynb)
#
# [Lecture 1](16_lecture_1_removing_the_bottleneck.ipynb) took the database out of the request path. The data now lives in
# several copies. Twenty copies of the seat map mean twenty chances to sell the same seat twice. This lecture measures
# that risk, then shows how to reduce it and when to give up.
#
# Outline:
# 1. Three ways to organise the cache
# 2. The collision: two sales that erase each other
# 3. Estimating collisions, then checking
# 4. The real problem: everybody wants the same seats
# 5. The cure: one unit in charge of each seat
# 6. Data, cloud, governance, teams
# 7. Style scorecard and alternatives
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 16. The text, figures,
# data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from archkit import ch16_space_based as c16
from archkit import styles
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, RED, INK, INK2, PRIMARY, SECONDARY
set_style()

# %% [markdown]
# ## 1. Three ways to organise the cache
#
# - **Replicated**: each unit holds all the data. An update is sent to the others in the background.
# - **Distributed**: the data lives in a central cache, which the units query over the network.
# - **Near cache**: a central cache, plus a small local extract of the most requested data.

# %%
fig, axes = plt.subplots(1, 3, figsize=(13, 4.3))
for ax, model in zip(axes, ("replicated", "distributed", "near")):
    d = Diagram(5.6, 5.2, title=t(f"c16_model_{model}"), subtitle=t(f"c16_md_{model}"), ax=ax)
    units, stores = [], []
    for i, x in enumerate((1.25, 4.35)):
        units.append(d.box(x, 4.4, t("c16_u", n=i + 1), w=1.9, h=0.8, kind="primary"))
        if model != "distributed":
            text = t("c16_all_rows") if model == "replicated" else t("c16_some_rows", n=i + 1)
            stores.append(d.box(x, 2.9, text, w=1.9, h=0.8 if model == "replicated" else 0.6, kind="accent"))
            d.arrow(units[i], stores[i])
    if model == "replicated":
        d.arrow(*stores, t("c16_replication"), style="<|-|>", ls="--", color=AMBER, curve=0.55, text_offset=(0, -0.45),
                src="bottom", dst="bottom")
    else:
        central = d.db(2.8, 1.0, t("c16_central"), w=2.4, h=1.3, kind="accent")
        for part in (units if model == "distributed" else stores):
            d.arrow(part, central, src="bottom", dst="top")
    d.check()
fig.tight_layout()
plt.show()

# %% [markdown]
# Let us put all three under the same traffic: 8 units, 5,000 rows of which a few are in high demand, 2,000 operations per
# second including 5% of writes. A local read takes 0.05 ms, a read over the network 1.5 ms, replication 100 ms. The local
# extract holds 500 rows; when it is full, the least recently read row is removed. It is **not told** about the changes
# made by the other units.

# %%
models = ["replicated", "distributed", "near"]
runs = [c16.cache_model(m, np.random.default_rng(1)) for m in models]
fig, axes = plt.subplots(1, 3, figsize=(12.5, 3.7))
panels = [([r.latency_ms for r in runs], 2), ([100 * r.stale for r in runs], 0), ([r.rows_per_unit for r in runs], 0)]
for i, (ax, (values, digits)) in enumerate(zip(axes, panels), 1):
    ax.bar(range(3), values, color=[GREEN, BLUE, AMBER], width=0.6)
    for x, v in enumerate(values):
        ax.annotate(fmt(v, digits), (x, v), xytext=(0, 3), textcoords="offset points", ha="center", fontsize=10,
                    color=INK)
    ax.set_xticks(range(3), [t(f"c16_model_{m}") for m in models])
    ax.set_yticks([])
    ax.grid(False)
    ax.spines["left"].set_visible(False)
    ax.margins(y=0.15)
    title(ax, t(f"c16_cm_t{i}"), t(f"c16_cm_s{i}"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** No model wins all three panels.
#
# - The **replicated** cache is thirty times faster, but 7% of the reads return an already outdated value (the most read
#   rows are also the most modified), and each unit carries everything in memory.
# - The **distributed** cache always tells the latest value, at the price of a network round trip. And if it goes down,
#   nobody reads anything any more: it is a single point of failure, to be doubled.
# - The **near cache** looks like a good compromise, but here a third of the reads are stale: each unit has its own
#   extract, and they diverge. Speed also varies from one unit to the next. Richards and Ford advise against it in this
#   style. Invalidation messages would greatly reduce this figure, at the price of more traffic.
#
# | Criterion | Replicated | Distributed |
# |---|---|---|
# | Priority | speed, resistance to failures | consistency |
# | Data size | small (the book's landmark: under 100 MB) | large (over 500 MB) |
# | Update rate | slow | fast |
# | Examples at Backbeat | line-up, prices, hall layouts | customer profiles, tickets left |
#
# This choice is made **data set by data set**, not once for the whole system. The map below automates it, with the
# collision estimate that we are about to derive in section 3.

# %%
rows, rates = np.logspace(2, 7.5, 300), np.logspace(-2, 3.5, 300)
xx, yy = np.meshgrid(rows, rates)
region = np.where(xx > c16.ROWS_100_MB, 2, np.where(c16.collision_share(yy, 20, xx, 0.1) > c16.MAX_SHARE, 1, 0))
fig, ax = plt.subplots(figsize=(9.5, 5.2))
ax.pcolormesh(rows, rates, region, cmap=ListedColormap([PRIMARY[100], "#F2DAD8", "#DCE6F1"]), shading="nearest",
              rasterized=True)
ax.set_xscale("log")
ax.set_yscale("log")
for name, (size, rate) in c16.DATASETS.items():
    ax.scatter([size], [rate], s=70, color=INK, zorder=4)
    ax.annotate(t(f"c16_d_{name}"), (size, rate), xytext=(8, 7), textcoords="offset points", fontsize=10, color=INK)
for x, y, key, color in ((2500, 0.022, "repl", PRIMARY[800]), (700, 60, "coll", RED), (1.1e6, 0.4, "big", BLUE)):
    ax.text(x, y, t(f"c16_map_{key}"), ha="center", va="center", fontsize=10, fontweight="bold", color=color)
ax.set_xlabel(t("c16_map_x"))
ax.set_ylabel(t("c16_map_y"))
ax.grid(False)
title(ax, t("c16_map_title"), t("c16_map_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# The line-up and the prices can be replicated without worry. The profiles are too large. The two interesting data sets
# are at the top: the **counter** of tickets left (few rows, many writes) is the worst possible customer of a replicated
# cache, and the **seat states** are on the wrong side too.
#
# ## 2. The collision: two sales that erase each other
#
# There are 200 tickets left. Unit A sells 4 of them. Before the news arrives, unit B sells 6.

# %%
d = Diagram(13, 5.0, title=t("c16_col_title"), subtitle=t("c16_col_sub"))
states = c16.last_write_wins(200, 4, 6)
xs = [2.2, 5.0, 7.8, 11.4]
boxes = {0: [], 1: []}
for unit, y in ((0, 3.6), (1, 1.6)):
    d.text(0.7, y, t("c16_u", n="AB"[unit]), fontweight="bold", color=INK)
    for step, (x, pair) in enumerate(zip(xs, states)):
        changed = step > 0 and pair[unit] != states[step - 1][unit]
        kind = "danger" if step == 3 else ("primary" if changed else "neutral")
        boxes[unit].append(d.box(x, y, str(pair[unit]), w=1.3, h=0.9, kind=kind, fontsize=13, bold=True))
    for a, b in zip(boxes[unit], boxes[unit][1:]):
        d.arrow(a, b)
for step, x in enumerate(xs):
    d.text(x, 4.65, t(f"c16_col_{step}"), fontsize=9.5)
d.arrow(boxes[0][1], boxes[1][3], ls="--", color=AMBER, src="bottom", dst="left")
d.arrow(boxes[1][2], boxes[0][3], ls="--", color=AMBER, src="top", dst="left")
d.ax.annotate("", (8.45, 0.65), (4.35, 0.65), arrowprops=dict(arrowstyle="<->", color=AMBER, lw=1.4))
d.text(6.4, 0.3, t("c16_col_note"), color=SECONDARY[800])
d.show()

# %% [markdown]
# Each copy replaces the other's value: A shows 194, B shows 196, and the right answer is 190. Both sales took place, only
# one is counted on each side. Nobody made a mistake, no message was lost, no alarm rings: that is what makes
# **collisions** so unpleasant.
#
# With seats, the shape is different but the cause is the same: A holds C12 for Lea, B holds C12 for Omar, and one of
# them will end up standing.
#
# ## 3. Estimating collisions, then checking
#
# Four quantities are enough: the total number of updates per second $U$, the number of units $N$, the number of rows $S$,
# and the replication latency $RL$. Let us build the calculation.
#
# 1. Take one update, made by unit A on one row. For $RL$ seconds, the others do not know about it.
# 2. During that time, $U \times RL$ other updates arrive on average.
# 3. A share $\frac{N-1}{N}$ of them lands on a unit **other** than A (on A, there is no danger).
# 4. A share $\frac{1}{S}$ of them targets **the same** row, if all are equally requested.
# 5. This happens for each of the $U$ updates per second. Hence:
#
# $$\text{collisions per second} \approx \frac{U^2 \times RL}{S} \times \frac{N-1}{N}$$
#
# The book gives a similar formula, $N \times \frac{U^2}{S} \times RL$: same effects of $U$, $RL$ and $S$, but it grows
# with $N$ without limit. Which one should we believe? Let us simulate: random updates, counting the pairs that touch the
# same row from two units less than $RL$ apart.

# %%
U, S, seconds = 400, 5000, 600
units, latencies = [2, 5, 10, 20], [0.02, 0.05, 0.1, 0.2]
settings = [[(n, 0.1) for n in units], [(10, rl) for rl in latencies]]
fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.2))
for ax, cases, xs, key in zip(axes, settings, (units, [1000 * rl for rl in latencies]), ("1", "2")):
    counted = [c16.count_collisions(U, n, S, rl, seconds, np.random.default_rng(2)) for n, rl in cases]
    ax.plot(xs, [c16.book_estimate(U, n, S, rl) for n, rl in cases], color=RED, ls=":", label=t("c16_est_book"))
    ax.plot(xs, [c16.collision_estimate(U, n, S, rl) for n, rl in cases], color=GREEN, label=t("c16_est_mine"))
    ax.scatter(xs, counted, color=INK, s=45, zorder=4, label=t("c16_est_sim"))
    ax.set_yscale("log")
    ax.set_xticks(xs)
    ax.set_xlabel(t(f"c16_est_x{key}"))
    title(ax, t(f"c16_est_t{key}"), t("c16_est_s"))
axes[0].legend(loc="upper left")
axes[0].set_ylim(1, 200)
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** Beware, the vertical axis is logarithmic: each major tick multiplies by ten. The simulated
# points follow our calculation. The book's formula is **cautious**: if $U$ is the total rate, it overestimates by a factor
# $N^2/(N-1)$, about 11 with 10 units. Why the gap? Spreading the same traffic over more units does not create new pairs of
# updates; it only raises the chance that a given pair is split, and that chance is capped at 1.
#
# Should the book's formula be thrown away? No. It serves as an upper bound at the draft stage, and its lessons hold:
#
# | If one... | ...collisions | True in both formulas? |
# |---|---|---|
# | doubles the updates | are multiplied by 4 | yes |
# | divides the replication latency by 10 | are divided by 10 | yes |
# | divides the number of rows by 5 | are multiplied by 5 | yes |
# | goes from 5 to 20 units | grow a little (calculation) or by 4 (book) | no, to be measured |
#
# In real life, adding units also makes replication longer, which our model ignores. That is why $RL$ must be
# **measured** in production; 100 ms is a reasonable planning value.
#
# ## 4. The real problem: everybody wants the same seats
#
# Step 4 of the calculation assumed "equally requested" rows. In a hall, the front seats go first. $S$ is then replaced by
# an **effective** number of rows: if row $i$ receives a share $p_i$ of the requests, two requests target the same row with
# probability $\sum p_i^2$, so $S_\text{eff} = 1 / \sum p_i^2$. With a decreasing popularity (the first row is requested
# about twice as often as the second), 5,000 rows are only worth 104 equal rows: nearly fifty times more collisions than
# expected.

# %%
weights = c16.popularity(5000, 0.9)
print(t("c16_eff", rows=fmt(5000, 0), eff=fmt(c16.effective_rows(weights), 0)))
delays = [0.001, 0.01, 0.05, 0.1, 0.15, 0.2]
fig, ax = plt.subplots(figsize=(9, 4.6))
for choice, color in (("best", RED), ("random", AMBER), ("owner", GREEN)):
    y = [np.mean([c16.sell_seats(np.random.default_rng(s), rl, choice=choice) for s in range(8)]) for rl in delays]
    ax.plot([1000 * rl for rl in delays], y, color=color, marker="o", clip_on=False, zorder=3)
    ax.annotate(f"{t('c16_hot_' + choice)} ({fmt(y[3], 0)})", (100, y[3]), color=color, fontsize=9.5,
                xytext=(-8, 8) if choice != "owner" else (-8, -16), textcoords="offset points",
                ha="right" if choice == "best" else "center")
ax.set_xlabel(t("c16_est_x2"))
ax.set_ylim(-280, 2300)
title(ax, t("c16_hot_title"), t("c16_hot_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# Here we no longer count theoretical pairs: we simulate a sale. Ten units, 5,000 seats, 400 holds per second. Each
# customer picks a seat **that looks free** in the unit that serves them.
#
# **Reading the figure.** In brackets, the value for a replication of 100 ms. If customers take any seat, about thirty seats
# are promised twice out of 3,000: 1%, already embarrassing. If they rush to the 100 best seats of the moment, more than a
# **thousand** are. Nothing changed in the technology; only people's behaviour changed. **An average estimate does not
# protect against a hot spot.**
#
# ## 5. The cure: one unit in charge of each seat
#
# The green curve is zero, and it is no miracle: it is true by construction. The hall is cut into blocks, and each block has
# **a single unit in charge**. A request about a seat of block 2 is always sent to unit 2, which handles requests one after
# the other. Distributed caches know how to do this split; it is called a **partitioned** cache, a form of distributed cache
# in which the central memory is carried by the units themselves.

# %%
d = Diagram(12.5, 5.6, title=t("c16_own_title"), subtitle=t("c16_own_sub"))
who = d.person(0.8, 2.8, t("customer"))
router = d.box(3.6, 2.8, t("c16_own_router"), w=2.1, h=1.1, kind="plum")
d.arrow(who, router)
for i, y in enumerate((4.7, 2.8, 0.9), 1):
    blocks = [t("c16_block", n=k) for k in (i, i % 3 + 1)]
    unit = d.box(7.6, y, t("c16_own_unit", n=i, main=blocks[0]), w=2.9, h=1.0, kind="primary")
    copy = d.box(11.0, y, t("c16_own_copy", main=blocks[1]), w=2.6, h=0.7, kind="ghost", fontsize=9)
    d.arrow(router, unit, blocks[0], src="right", dst="left", text_offset=(0, 0.08))
    d.arrow(copy, unit, style="-", ls=":")
d.show()

# %% [markdown]
# What is lost?
#
# | | Replicated everywhere | One in charge per block |
# |---|---|---|
# | Seats promised twice | possible, and many of them on a hot spot | none, as long as only one is in charge |
# | Path of a request | any unit answers | sometimes one more hop |
# | Load balance | perfect | the front block overloads its unit |
# | Failure of a unit | invisible | short stop of the block, until the copy takes over |
# | Network cut between units | everything goes on, diverging | one must know who is in charge, or stop |
#
# Two other cures exist. **Accept then repair**: detect the collision afterwards and offer another seat (fine for free
# seating, disastrous for a birthday). **Check before writing**: a version number refuses the second write, as in exercise
# B5. Backbeat's decision: the seat states are partitioned by block, the line-up and the prices are replicated.
#
# > **Key takeaway.** "Which cache?" is first a business question: *what does a wrong answer cost?* A price that is 100 ms
# > late costs nothing. A seat sold twice costs a furious customer.
#
# ## 6. Data, cloud, governance, teams
#
# **Data topology.** Since the units never touch the database, it is chosen for its other uses. A single database makes
# reporting simple, but all the writers jostle there. One database per domain catches up faster. The type of database can
# change without touching the units: only readers and writers know about it.
#
# **Cloud.** The style likes machines rented by the hour. It also allows a rare mix: computing in the cloud, physical data
# at home.

# %%
d = Diagram(12.5, 4.6, title=t("c16_hyb_title"), subtitle=t("c16_hyb_sub"))
d.zone(4.35, 2.3, 4.9, 3.9, t("c16_hyb_cloud"), kind="primary")
d.zone(10.05, 2.3, 4.5, 3.9, t("c16_hyb_home"), kind="blue")
who = d.person(0.8, 2.3, t("customer"))
units = d.box(4.7, 2.3, t("c16_hyb_units"), w=2.7, h=1.2, kind="primary")
queue = d.queue(7.3, 2.3, t("c16_pump"), w=1.2, slots=3)
writer = d.box(9.0, 2.3, t("c16_writer"), w=1.3)
base = d.db(11.25, 2.3, t("c16_a_db"), w=1.4)
report = d.box(11.25, 0.8, t("c16_hyb_report"), w=1.5, h=0.6)
d.arrow(who, units)
d.arrow(units, queue, ls="--", color=AMBER)
d.arrow(queue, writer, ls="--", color=AMBER)
d.arrow(writer, base)
d.arrow(report, base)
d.show()

# %% [markdown]
# **Common risks.**
#
# - *Reading the database too often*: if the reader works all the time, one pays for the complexity of the style without its
#   gain.
# - *A pump that overflows or loses messages*: the customer has an answer, the database will never know.
# - *Too much data in memory*: 85 MB is nothing, but 85 MB × 30 units already makes 2.5 GB.
# - *Collisions*, studied above.
#
# **Governance.** Each of these risks can be measured, hence watched by a **fitness function** (chapter 6). For the database
# lag, the unit notes the time of the update with an identifier, the writer notes the time of the write with the same
# identifier, and we subtract. Let us apply it to the pump with 2 writers of lecture 1.

# %%
flow = c16.pump(2)
rng = np.random.default_rng(5)
when = np.sort(rng.choice(flow.times, size=1500, p=flow.demand / flow.demand.sum()))
cache_log = {i: now for i, now in enumerate(when)}
db_log = {i: now + np.interp(now, flow.times, flow.wait) + rng.exponential(0.5) for i, now in cache_log.items()}
del db_log[700]                                                # one message disappears
sync = np.array(list(c16.sync_times(cache_log, db_log).values()))
late = sync > c16.LIMITS["sync_s"]
fig, ax = plt.subplots(figsize=(9.5, 3.9))
x = (when - c16.OPENS_AT) / 60
ax.scatter(x[~late], sync[~late], s=12, color=GREEN)
ax.scatter(x[late], sync[late], s=12, color=RED)
ax.axhline(c16.LIMITS["sync_s"], color=INK2, ls="--", lw=1.2)
ax.text(-9.8, c16.LIMITS["sync_s"] + 4, t("c16_gov_limit"), fontsize=9.5, color=INK2)
ax.set_xlabel(t("c16_minutes"))
ax.set_ylabel(t("c16_gov_y"))
title(ax, t("c16_gov_title"), t("c16_gov_sub"))
fig.tight_layout()
plt.show()
print(t("c16_gov_bad", share=fmt(late.mean(), 0, pct=True), lost=int(np.isinf(sync).sum())))
for name, measure, value, limit in c16.grid_violations(c16.MEASURES):
    print(t("c16_v_row", name=t(f"c16_f_{name}"), measure=t(f"c16_v_{measure}"), value=fmt(value, 0),
            limit=fmt(limit, 0)))

# %% [markdown]
# The function says two things that the usual dashboard ("all green, 0 errors") does not: the database was more than 30
# seconds late for most updates, and one of them **never** arrived. The alerts that follow come from an invented one-minute
# reading: they point at the memory of Catalogue (reasonable per unit, too large in total), at the pump of Orders, and at a
# History module that reads the database all the time. That last one **does not belong in the grid**: its data is too large
# and rarely requested.
#
# **Teams.** A new feature of the Seating domain touches the unit, the pump contract, the writer, the reader and the
# database. A business-aligned team can drown in it. The grid, the pumps and the collisions are often entrusted to a
# **complicated-subsystem** or **platform** team, and the business code of the units to the domain teams.
#
# ## 7. Style scorecard and alternatives

# %%
styles.scorecard("space_based", compare="service_based")

# %% [markdown]
# **Reading the scorecard.** The blue circle shows Backbeat's starting point, the service-based style (chapter 14).
#
# - **Responsiveness, scalability, elasticity: 5.** This is why the style exists: no database to wait for, units that can be
#   added.
# - **Simplicity: 1.** Count the parts in the topology figure: about ten to hold one seat.
# - **Testability: 1.** The code is easy to test; the **load** is what cannot be reproduced. Collisions only appear with
#   volume, hence often in production.
# - **Fault tolerance: 2.** The rating is surprising, since the grid survives the loss of a unit. But there are many shared
#   parts, and data still in memory can vanish.
# - **Technical partitioning**: a single domain is scattered between unit, pump, writer, reader, database.
# - **Quanta: 1 or more.** The database, reached through messages, does not count. Units that call each other synchronously
#   form a single quantum.
#
# **When to use it?** Violent and unpredictable peaks, thousands of simultaneous users, little active data: concert
# ticketing, online auctions (one unit per sale), games, betting.
#
# **When to avoid it?** A steady load, large volumes of active data, a need for reports accurate to the second, a small team,
# or strict consistency requirements on data that everybody modifies.
#
# | Alternative | What it brings | Its limit |
# |---|---|---|
# | Read cache in front of the database | simple, relieves browsing | writes still go through the database |
# | **Virtual waiting room** | smooths the peak before it enters, almost no internal change | the customer waits, but knows for how long |
# | Database partitioned by event | strong consistency, a single truth | a concert in high demand remains a hot spot |
# | Queue then processing (chapter 15) | absorbs the peak, nothing is lost | the answer "you have the seat" comes later |
#
# Backbeat's decision is **mixed**: the grid only serves seat holds, only during big openings; the rest of the system keeps
# its services and its events. A style may occupy only part of a system.
#
# **Perspectives.** Some databases spread writes over several machines, others live in memory: they push back the limit of
# section 1. They do not abolish it: as soon as two machines have to agree on a seat, it takes time. Another path is to use
# **data structures that merge** without conflict (*CRDTs*): they handle a view counter very well, but not "a single winner
# for C12".
#
# > **Key takeaway.**
# > - Replicated for speed, distributed for consistency, and the choice is made data set by data set.
# > - Collisions: $U^2 \times RL / S$, corrected by $(N-1)/N$. The square and the hot spot do the damage.
# > - When a mistake is expensive, a single unit must be in charge of the data.
# > - This style is a specialist: excellent against extreme peaks, too complicated for everything else.
#
# **Next:** [exercises](16_exercises.ipynb), then [chapter 17, orchestrated SOA](../17_orchestrated_soa/README.md).
