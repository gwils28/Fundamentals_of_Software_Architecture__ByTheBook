# %% [markdown]
# # Chapter 16 - Lecture 1: taking the database out of the request path
#
# [Version française](../../fr/16_space_based/16_lecture_1_removing_the_bottleneck.ipynb)
#
# A big festival opens its sales at noon. At 11:59, Backbeat receives 150 requests per second; at 12:00, it receives
# 6,000. They all want the same thing: to hold a seat. The **space-based** style was born for this kind of moment. Its
# idea is radical: during the sale, **nobody waits for the database**.
#
# Outline:
# 1. Why the database is the last to saturate, and does so for good
# 2. The idea: a memory shared between processing units
# 3. Following a seat hold, step by step
# 4. Virtualized middleware and elasticity
# 5. The data pump and the data writers
# 6. The data reader and the cold start
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 16. The text, figures,
# data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch16_space_based as c16
from archkit.diagrams import Diagram, Sequence
from archkit.plotting import set_style, title, finish, GREEN, BLUE, AMBER, RED, INK, INK2, LIGHT
set_style()

# %% [markdown]
# ## 1. Why the database is the last to saturate, and does so for good
#
# A web request goes through three tiers: a web server, an application server, a database. When the load grows, servers
# are added wherever things block. Let us follow the team's successive reactions. The capacity of the whole is that of
# its weakest tier, just as the flow of a pipe is set by its narrowest section:
#
# $$C = \min(C_\text{web},\ C_\text{app},\ C_\text{db})$$

# %%
steps, tiers = list(c16.SCALING_STEPS), ["web", "app", "db"]
fig, axes = plt.subplots(1, 4, figsize=(12.5, 3.5), sharey=True, sharex=True)
for ax, step in zip(axes, steps):
    capacity = c16.tier_capacity(step)
    values = [capacity[tier] / 1000 for tier in tiers]
    limit = c16.bottleneck(step)
    ax.barh(range(3), values, color=[RED if tier == limit else LIGHT for tier in tiers], height=0.6)
    for i, v in enumerate(values):
        ax.text(v + 0.12, i, fmt(v, 1), va="center", fontsize=9.5, color=INK)
    ax.axvline(6, color=INK2, ls="--", lw=1.2)
    ax.set_yticks(range(3), [t(f"c16_tier_{tier}") for tier in tiers])
    ax.set_xlabel(t("c16_krps"))
    ax.set_xlim(0, 8.6)
    ax.grid(False)
    ax.set_title(t(f"c16_step_{step}"), fontsize=10.5)
axes[0].invert_yaxis()
finish(fig, t("c16_steps_title"), t("c16_steps_sub"))
plt.show()

# %% [markdown]
# **Reading the figure.** Each repair is useful, and each one reveals the next tier. Doubling the database (last panel)
# is still not enough, and it is by far the most expensive step.
#
# Why not add databases the way we add web servers? Because two web servers have **nothing to tell each other**: each
# one handles its own visitors. Two databases that accept writes must agree on a single answer to "is seat C12 free?".
# Neil Gunther proposed a simple formula for this effect:
#
# $$X(n) = \frac{n}{1 + \sigma\,(n-1) + \kappa\,n\,(n-1)}$$
#
# where $\sigma$ is the share of the work done **in turns** (a lock, a common queue) and $\kappa$ the cost of
# **agreeing**, pair by pair.

# %%
n = np.arange(1, 25)
fig, ax = plt.subplots(figsize=(8.4, 4.3))
curves = [("free", 0, 0, GREEN), ("cont", 0.05, 0, AMBER), ("coh", 0.05, 0.004, RED)]
for key, contention, coherence, color in curves:
    y = c16.scalability(n, contention, coherence)
    ax.plot(n, y, color=color)
    ax.text(24.4, y[-1], t(f"c16_usl_{key}"), color=color, va="center", fontsize=9.5)
best = n[np.argmax(c16.scalability(n, 0.05, 0.004))]
ax.scatter([best], [c16.scalability(best, 0.05, 0.004)], color=RED, zorder=4)
ax.set_xlim(1, 30)
ax.set_xticks([1, 5, 10, 15, 20, 24])
ax.set_xlabel(t("c16_usl_x"))
ax.set_ylabel(t("c16_usl_y"))
title(ax, t("c16_usl_title"), t("c16_usl_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# With these parameters, the maximum (red dot) is reached at around 15 machines: **beyond it, adding more slows
# everything down**. Read-only copies or splitting the data into pieces help a lot, but they do not remove the
# difficulty: during an opening, all writes target the same concert.
#
# Two attitudes are then possible. Either push the database further (read cache, copies, hardware). Or accept the idea
# that **the database should no longer be part of the answer**.
#
# ## 2. The idea: a memory shared between processing units
#
# The style is named after the **tuple space**: several processors work in parallel and communicate by dropping and
# reading data in a common memory, without knowing each other.
#
# > **Intuition.** Imagine twenty ticket clerks. In the classic model, they share a single ledger at the back of the
# > room, and a queue forms in front of it. In the space-based model, each has **a copy of the ledger on their desk**,
# > shouts out every seat sold so that the others cross it out, and drops a copy of the receipt in a box. The archivist
# > copies the box into the main ledger whenever possible.
#
# Everything is in this picture, including the danger: what happens if two clerks sell the same seat at the same moment,
# before hearing each other's shout? That is the subject of lecture 2.

# %%
d = Diagram(13.4, 8.1, title=t("c16_topo_title"), subtitle=t("c16_topo_sub"))
d.zone(7.45, 6.75, 11.4, 1.9, t("c16_middleware"), kind="plum")
who = d.person(0.75, 6.5, t("customer"))
grid = d.box(3.4, 6.5, t("c16_messaging"), w=2.7, h=1.0, kind="plum")
d.box(6.2, 6.5, t("c16_deployment"), w=2.3, h=1.0, kind="plum")
d.box(8.75, 6.5, t("c16_processing"), w=2.3, h=1.0, kind="ghost")
d.box(11.5, 6.5, t("c16_datagrid"), w=2.5, h=1.0, kind="plum")
d.arrow(who, grid)
caches = []
for i, x in enumerate([3.0, 6.9, 10.8]):
    d.zone(x, 3.85, 2.9, 2.35, t("c16_unit", n=i + 1), kind="primary", ls="-")
    unit = d.box(x, 4.15, t("c16_logic"), w=2.2, h=0.6, kind="primary")
    d.arrow(grid, (x, 5.05), src="bottom")
    caches.append(d.box(x, 3.15, t("c16_cache"), w=2.2, h=0.6, kind="accent", fontsize=9))
for a, b in zip(caches, caches[1:]):
    d.arrow(a, b, t("c16_replication"), ls="--", style="<|-|>", text_offset=(0, -0.42), color=AMBER)
queue = d.queue(3.0, 1.2, t("c16_pump"), w=2.0)
writer = d.box(6.1, 1.2, t("c16_writer"), w=1.9, kind="neutral")
base = d.db(8.9, 1.2, t("database"), w=1.9)
reader = d.box(11.9, 1.2, t("c16_reader"), w=1.9, kind="neutral")
d.arrow(caches[0], queue, ls="--", color=AMBER)
d.arrow(caches[1], queue, ls="--", color=AMBER)
d.arrow(queue, writer, ls="--", color=AMBER)
d.arrow(writer, base)
d.arrow(reader, base)
d.arrow(reader, caches[2], t("c16_cold_only"), ls="--", text_offset=(1.0, -0.35))
d.show()

# %% [markdown]
# | Part | Role | At Backbeat |
# |---|---|---|
# | **Processing unit** | business code and an in-memory cache, replicated as many times as needed | Seating: hold, release a seat |
# | **Messaging grid** | receives the requests, picks an available unit | a load balancer |
# | **Data grid** | keeps the caches synchronised | a distributed caching product |
# | **Processing grid** | chains several types of units, if needed | not needed here: a hold fits in one unit |
# | **Deployment manager** | starts and stops units according to the load | the container orchestrator |
# | **Data pump** | a queue that carries updates to the database | a durable queue |
# | **Data writer**, **data reader** | the only ones that know the database; the reader is almost never used | two small services |
#
# The grids and the manager at the top form the **virtualized middleware**. No product does everything: one assembles a
# load balancer, a distributed cache and an orchestrator. The book mentions Hazelcast, Apache Ignite and Oracle Coherence
# for the caches.
#
# ## 3. Following a seat hold, step by step

# %%
actors = [t("c16_a_customer"), t("c16_a_grid"), t("c16_a_unit", n="A"), t("c16_a_unit", n="B"),
          t("c16_a_pump"), t("c16_a_writer"), t("c16_a_db")]
s = Sequence(actors, title=t("c16_seq_title"), subtitle=t("c16_seq_sub"), width=13,
             kinds=["neutral", "plum", "primary", "primary", "accent", "neutral", "blue"])
s.call(0, 1, t("c16_s_hold")).call(1, 2, t("c16_s_hold")).work(2, t("c16_s_check"), kind="primary")
s.reply(2, 0, t("c16_s_ok")).gap(t("c16_s_gap"))
s.send(2, 3, t("c16_s_repl")).send(2, 4, t("c16_s_pump")).send(4, 5, t("c16_s_read"))
s.call(5, 6, t("c16_s_write")).reply(6, 5, t("c16_s_done")).send(5, 4, t("c16_s_ack"))
s.show()

# %% [markdown]
# **Reading the figure.** Above the middle line, the customer is waiting: two network hops and a read in memory. Below
# it, the customer no longer waits. Three consequences to remember:
#
# - **capacity** no longer depends on the database, only on the number of units;
# - the database is **eventually** consistent with the cache, never at the very same instant;
# - for a short while, unit B **does not know** that C12 is taken.
#
# ## 4. Virtualized middleware and elasticity
#
# The deployment manager watches the load and adapts the number of units. Let us compare three ways of living through the
# opening, with the traffic of the "Festival" stage: 150 requests per second, then a jump to 6,000, then a slow decay.
#
# - **Central database**: fixed capacity of 1,500 requests per second.
# - **Grid, units on demand**: 2 units at rest, 250 requests per second each. The manager looks at the traffic every
#   15 seconds and aims at 70% of use; a unit takes 60 seconds to start.
# - **Grid, units ready before**: 35 units requested five minutes before the opening.
#
# The model is a "fluid" one: it follows average flows, without randomness, and assumes that nobody gives up.

# %%
modes = {"database": BLUE, "reactive": AMBER, "planned": GREEN}
fig, axes = plt.subplots(1, 3, figsize=(13, 4.1))
for mode, color in modes.items():
    flow, units = c16.opening(mode)
    x = (flow.times - c16.OPENS_AT) / 60
    if mode == "database":
        axes[0].fill_between(x, flow.demand / 1000, color=LIGHT, zorder=1)
    axes[0].plot(x, flow.capacity / 1000, color=color)
    axes[1].plot(x, flow.wait, color=color, label=t(f"c16_m_{mode}"))
    if units is not None:
        axes[2].plot(x, units, color=color)
    hours = "-" if units is None else fmt(units.sum() / 3600, 1)
    print(t("c16_open_row", mode=t(f"c16_m_{mode}"), wait=fmt(flow.wait.max(), 0), hours=hours))
for ax, i in zip(axes, (1, 2, 3)):
    title(ax, t(f"c16_open_t{i}"), t(f"c16_open_s{i}"))
    ax.set_xlabel(t("c16_minutes"))
axes[1].legend(loc="upper right")
axes[1].set_ylim(0, 700)
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** The grid changes the order of magnitude: with the central database, the wait exceeds **eight
# minutes**; with units on demand, it never exceeds **55 seconds**, then disappears. But those 55 seconds hurt:
# elasticity is not instantaneous, it costs at least one start-up. For an **announced** peak, units are started
# beforehand, and there is no wait. The price: here 7.4 unit-hours instead of 4.8 over the half hour.
#
# > **Key takeaway.** Elasticity answers unexpected peaks. For a peak whose time is known, planning beats reacting.
#
# ### What about the processing grid?
#
# If a request has to go through several types of units (hold, then charge, then issue the ticket), someone must chain
# them. That is the optional role of the processing grid. Today a small "conductor" unit per major workflow is often
# preferred to one central engine. At Backbeat, the grid only serves seat holds: what follows the purchase remains
# event-driven (chapter 15).
#
# ## 5. The data pump and the data writers
#
# An update made in memory must end up in the database. The unit that received the request is responsible for it: it drops
# a message in a **data pump**, that is, an asynchronous queue. A **data writer** reads it and performs the write. The
# message only holds what is useful: the action (add, change, delete), the identifier and the new values.
#
# The pump absorbs the difference in speed between memory and disk. How many writers are needed? Suppose that 15% of the
# requests change a seat, and that one writer handles 200 updates per second.

# %%
fig, axes = plt.subplots(1, 2, figsize=(12, 4.1))
for writers, color in ((1, RED), (2, AMBER), (4, GREEN)):
    flow = c16.pump(writers)
    x = (flow.times - c16.OPENS_AT) / 60
    label = t("c16_writers_1") if writers == 1 else t("c16_writers_n", n=writers)
    axes[0].plot(x, flow.backlog / 1000, color=color, label=label)
    axes[1].plot(x, flow.wait, color=color, label=label)
for ax, i in zip(axes, (1, 2)):
    title(ax, t(f"c16_pump_t{i}"), t(f"c16_pump_s{i}"))
    ax.set_xlabel(t("c16_minutes"))
axes[0].legend(loc="upper left")
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** The customer sees nothing: the answer left long ago. But with a single writer, 125,000 updates
# are waiting and the database is up to **ten minutes** late. Everything that reads the database (reports, access control,
# customer service) sees the past. With four writers, the longest lag is about 2 seconds. The pump **moves** the
# bottleneck to the background, it does not remove it: the database still has to absorb everything, but it is allowed to
# take its time.
#
# What if a writer crashes in the middle of a message? Two precautions: a **durable** queue, and a message removed from
# the queue **only after** the acknowledgement sent once the write is done (the last arrow of the sequence diagram).
# Consequence: a message may be processed twice. The write must therefore be **idempotent**, meaning that repeating it
# gives the same result: "C12 is held by Lea" is, "remove one seat" is not.
#
# The size of the writers remains to be chosen.

# %%
fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.4))
names = ["holds", "prices", "orders"]
for ax, variant in zip(axes, ("domain", "dedicated")):
    d = Diagram(7.6, 4.7, title=t(f"c16_wr_{variant}"), subtitle=t(f"c16_wr_{variant}_sub"), ax=ax)
    base = d.db(6.7, 2.4, t("c16_a_db"), w=1.3)
    if variant == "domain":
        single = d.box(4.7, 2.4, t("c16_writer"), w=1.4, h=1.0, kind="neutral")
        d.arrow(single, base)
    for i, name in enumerate(names):
        y = 4.0 - 1.6 * i
        unit = d.box(1.0, y, t(f"c16_u_{name}"), w=1.6, h=0.75, kind="primary", fontsize=9)
        q = d.queue(2.9, y, w=1.1, slots=3)
        d.arrow(unit, q, ls="--", color=AMBER)
        writer = single if variant == "domain" else d.box(4.7, y, t("c16_writer"), w=1.4, h=0.75, fontsize=9)
        d.arrow(q, writer, ls="--", color=AMBER, src="right", dst="left")
        if variant == "dedicated":
            d.arrow(writer, base, src="right", dst="left" if i == 1 else ("top" if i == 0 else "bottom"))
    d.check()
fig.tight_layout()
plt.show()

# %% [markdown]
# | | One writer per domain | One writer per pump |
# |---|---|---|
# | Number of parts | low | high |
# | Scaling | the whole domain at once | each flow separately |
# | Changing a table | a single place, but shared | a small service, a small team |
# | Choose it if | few writes, common logic | one flow dominates the others, such as seat holds |
#
# ### Translate rather than copy
#
# Readers and writers may simply pass on the rows of the database. The units then depend on the table schema. A separate
# **contract** is better: the writer translates between the cache format and the database format. The day a column is
# renamed, the writer and the reader change; the 35 units do not move.
#
# ## 6. The data reader and the cold start
#
# A new unit that starts copies the cache **from a neighbouring unit**: the database is not involved. The reader only
# steps in in three cases: all units have crashed, all have been redeployed at the same time, or someone asks for archived
# data that is not in the cache.
#
# In the first two cases, there is no neighbour left. If 35 units queried the database together, they would crush it. So a
# single one obtains a **lock** and loads the data for all.

# %%
actors = [t("c16_a_unit", n="A"), t("c16_a_unit", n="B"), t("c16_a_reqq"), t("c16_reader"), t("c16_a_db"),
          t("c16_a_reverse")]
s = Sequence(actors, title=t("c16_cold_title"), subtitle=t("c16_cold_sub"), width=12.5,
             kinds=["primary", "primary", "accent", "neutral", "blue", "accent"])
s.work(0, t("c16_c_lock"), kind="primary").work(1, t("c16_c_wait"), kind="ghost")
s.send(0, 2, t("c16_c_ask")).send(2, 3, t("c16_c_ask")).call(3, 4, t("c16_c_query")).reply(4, 3, t("c16_c_rows"))
s.send(3, 5, t("c16_c_load")).send(5, 0, t("c16_c_load"))
s.work(0, t("c16_c_free"), kind="primary").send(0, 1, t("c16_c_copy"))
s.show()

# %% [markdown]
# The cold start is the weak point of the style: while it lasts, **nothing answers**. Hence two operating rules: never
# redeploy all units at once, and measure the reload time *before* the day of the festival. One more trap: if messages are
# still sleeping in the pump at reload time, the database is late, and so is the reloaded cache. Drain the pump first.
#
# > **Key takeaway.**
# > - A chain is as fast as its narrowest tier, and the database is the hardest tier to widen, because its machines have
# >   to agree with each other.
# > - The space-based style keeps the data in memory in replicated units and moves the database to the background, behind
# >   a pump.
# > - What is gained: a capacity almost proportional to the number of units. What is paid: many parts, a database that
# >   lags, a delicate cold start, and copies that can diverge.
#
# **Next:** [lecture 2, caches, collisions and choosing the style](16_lecture_2_caches_and_collisions.ipynb).
