# %% [markdown]
# # Chapter 18 - Lecture 1: boundaries, size and data
#
# [Version française](../../fr/18_microservices/18_lecture_1_boundaries_and_data.ipynb)
#
# Backbeat has changed scale: 60 developers, 900 venues, openings at 6,000 requests per second. The five services of
# chapter 14 have become crossroads where everybody steps on everybody's toes. Someone suggests "moving to
# microservices". A good idea? Three lectures to judge: **where to cut** (this one), **how to communicate** (lecture 2),
# **how to stay consistent and how to choose** (lecture 3).
#
# Outline:
# 1. The idea: the bounded context
# 2. The topology
# 3. Granularity: split or join?
# 4. Experiment: every possible split
# 5. Data isolation
# 6. Getting someone else's data
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 18. The text, figures,
# data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from archkit import ch18_microservices as c18
from archkit.backbeat import MODULES
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, GREEN, AMBER, RED, INK, INK2, BG, LIGHT, PRIMARY
set_style()

# %% [markdown]
# ## 1. The idea: the bounded context
#
# What is a "concert"? Ask four teams and you will get four answers, all of them right.

# %%
d = Diagram(12.5, 5.6, title=t("c18_bc_title"), subtitle=t("c18_bc_sub"))
core = d.box(6.25, 2.6, t("c18_bc_core"), w=2.3, h=0.9, kind="dark", bold=True)
corners = [(2.5, 4.15, "catalogue", "blue"), (10.0, 4.15, "seating", "primary"),
           (2.5, 1.1, "pricing", "accent"), (10.0, 1.1, "tickets", "plum")]
for x, y, name, kind in corners:
    d.zone(x, y, 4.5, 2.1, t("bb_" + name), kind=kind, ls="-", fontsize=10.5)
    d.box(x, y - 0.2, t(f"c18_bc_{name}"), w=3.8, h=1.05, kind=kind)
    side = -1 if x > 6 else 1
    d.arrow((x + side * 2.25, y), core, style="-", ls=":", dst="left" if side == 1 else "right")
d.show()

# %% [markdown]
# In one big block of code, people try to build **the** `Concert` class that suits everyone. It ends up with forty fields,
# and each team is afraid to touch it. The opposite approach comes from Eric Evans' *domain-driven design*: a **bounded
# context** is a boundary within which words have a single meaning, and where code and data may be tightly bound together.
# Nothing leaks outside: no class, no table.
#
# A **microservice** is the physical version of this idea: *a bounded context, its code, its data, deployed on their own*.
# People speak of a *share nothing* architecture.
#
# The consequence often shocks developers: here one prefers to **duplicate rather than share**. Each service has its own
# small `Concert` class. Reusing a common class would save a few lines, and would force four teams to coordinate on every
# change. It is a trade-off again: reuse is paid for in coupling.
#
# > **A label, not a size.** Martin Fowler, who popularised the term with James Lewis in 2014, reminds us that
# > "microservice" is a label, not a description. "Micro" is about what the service does (a single thing), not about its
# > number of lines.
#
# ## 2. The topology

# %%
d = Diagram(13, 6.7, title=t("c18_topo_title"), subtitle=t("c18_topo_sub"))
who = d.person(0.7, 5.8, t("customer"))
ui = d.box(3.0, 5.8, t("c18_ui"), w=1.9, h=0.9, kind="plum")
api = d.box(6.6, 4.4, t("c18_api"), w=12.4, h=0.6, kind="plum")
d.arrow(who, ui)
d.arrow(ui, (3.0, 4.7))
names = ["catalogue", "seating", "orders", "payments", "tickets"]
services = []
for i, name in enumerate(names):
    x = 1.5 + 2.55 * i
    d.zone(x, 1.75, 2.05, 3.1, kind="primary")
    services.append(d.box(x, 2.6, t("bb_" + name), w=1.65, h=0.8, kind="primary"))
    store = d.db(x, 0.95, t("c18_data"), w=1.3)
    d.arrow(services[-1], store)
    if i < 3:
        d.arrow((x, 4.1), services[-1])
for a, b in zip(services[2:], services[3:]):
    d.arrow(a, b, ls="--", color=AMBER)
d.text(11.7, 3.55, t("c18_context"), fontweight="bold", color=PRIMARY[700])
d.show()

# %% [markdown]
# Three things set this figure apart from that of the service-based style (chapter 14):
#
# - **each service has its data**: nobody reads another service's database;
# - **each service lives in its own process** (container or virtual machine): if it uses too much memory, it only hurts
#   itself;
# - **services are finer**: one per subdomain, not one per large domain.
#
# This style was born when containers and automation made one more machine almost free. Without automated deployment,
# twenty services are twenty chores. It is an entry requirement, not a detail.
#
# ## 3. Granularity: split or join?
#
# The book is firm: finding the right size is **the** key to the style, and the most frequent mistake is to cut too fine.
# Mark Richards calls this **grains of sand**. Tiny services must keep calling each other to achieve anything, and the
# result is a big ball of mud, distributed this time.
#
# Two sets of forces oppose each other. Richards, Ford, Sadalage and Dehghani call them **disintegrators** and
# **integrators** in "Software Architecture: The Hard Parts".

# %%
d = Diagram(13, 5.9, title=t("c18_gr_title"), subtitle=t("c18_gr_sub"))
for x, side, kind, count in ((3.3, "split", "primary", 5), (9.7, "join", "blue", 4)):
    d.zone(x, 2.95, 6.1, 5.7, t(f"c18_gr_{side}"), kind=kind, ls="-", fontsize=11.5)
    step = 4.6 / count
    for i in range(count):
        d.box(x, 4.95 - step * (i + 0.5) + 0.1, t(f"c18_gr_{side[0]}{i}"), w=5.7, h=0.66, kind=kind, fontsize=9.5)
d.show()

# %% [markdown]
# No force is enough on its own. Payments illustrates the conflict: security pushes to isolate it (it handles bank cards),
# the transaction pushes to keep it with Orders. One must **choose which pain to accept**, and write it down (chapter 21).
#
# The most decisive force is the **transaction**. If two pieces of data must always change together, the best place for them
# is the same service. Lecture 3 will show what it costs otherwise.
#
# ## 4. Experiment: every possible split
#
# Backbeat has nine modules. There are exactly 21,147 ways to distribute them into services, from a single block to nine
# services. A computer can score them all in an instant. Two scores, to be minimised:
#
# - **coordination**: for one purchase, the number of calls that cross a boundary, plus 5 points per transaction cut in two;
# - **entanglement**: when one module changes, how many modules must be retested and redeployed with it?
#
# The call volumes and the change frequencies are invented, but plausible.

# %%
splits, x, y, size = c18.score_all_splits()
front = c18.pareto_front(x, y)
bad = max((i for i in range(len(splits)) if size[i] == 5), key=lambda i: (x[i], y[i]))
marks = {"one": (x[size == 1][0], y[size == 1][0]), "nine": (x[size == 9][0], y[size == 9][0]),
         "five": (c18.coordination(c18.FIVE_DOMAINS), c18.entanglement(c18.FIVE_DOMAINS)), "bad": (x[bad], y[bad])}
fig, ax = plt.subplots(figsize=(10, 5.2))
jitter = np.random.default_rng(0).uniform(-0.35, 0.35, len(x))
ax.scatter(x + jitter, y, s=5, color="#B5BEB1", lw=0, rasterized=True)
ax.plot(x[front], y[front], color=GREEN, lw=1.8, marker="o", ms=4)
ax.text(9.4, 1.5, t("c18_sp_front"), color=GREEN, ha="right", fontsize=9.5)
places = {"one": (12, 0), "nine": (22, -17), "five": (4, 60), "bad": (-10, 75)}
for name, point in marks.items():
    ax.scatter(*point, s=90, color=RED if name == "bad" else AMBER, zorder=4)
    ax.annotate(t(f"c18_sp_{name}"), point, xytext=places[name], textcoords="offset points", fontsize=10, color=INK,
                ha="left" if name == "one" else "right" if name == "nine" else "center", va="center", zorder=5,
                bbox=dict(fc=BG, ec="none", alpha=0.85, pad=1.5),
                arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8) if name in ("five", "bad") else None)
    print(t("c18_sp_row", name=t(f"c18_sp_{name}"), x=fmt(point[0], 0), y=fmt(point[1], 1)))
ax.set_xlabel(t("c18_sp_x"))
ax.set_ylabel(t("c18_sp_y"))
ax.set_ylim(-0.4, 9.5)
ax.set_yticks([1, 3, 5, 7, 9])
ax.set_xlim(-1.5, 34)
title(ax, t("c18_sp_title"), t("c18_sp_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** The grey cloud holds all the splits. Three lessons:
#
# 1. **The trade-off is real.** The single block has no coordination and maximum entanglement; nine services, the opposite.
#    The green line links the best compromises: one score cannot be improved without damaging the other.
# 2. **Where one cuts matters more than how many times.** The two "5 services" dots have the same number of services. One
#    needs 17 points of coordination, the other 31, as many as nine services, while remaining more entangled. It is the worst
#    situation: the price of distribution without independence.
# 3. **The first cuts are the most profitable.** From 1 to 4 well-chosen services, entanglement falls from 9 to 2.3. After
#    that each extra service brings little: between our 5 services and the 9, it only goes from 1.8 down to 1, and
#    coordination nearly doubles.
#
# **What the model does not see.** The calculation prefers to keep Seating with Orders and Payments, because of the
# transaction. But it ignores that Seating takes the whole opening peak, and that Payments has security requirements. Such a
# calculation serves to **discard the bad options**, not to designate the right one. And nobody gets there at the first try:
# one cuts, observes, merges, and cuts again.
#
# > **Key takeaway.** Start big, cut when a precise reason appears. Splitting a service that is too big is easier than gluing
# > back services that are too small, each with its own database and its own team.
#
# ## 5. Data isolation
#
# Suppose perfect services... plugged into a common database. Let us rename a column in the table of concerts. How many
# services must be modified, tested and released **on the same day**?

# %%
fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.2), sharey=True)
colors = ListedColormap([BG, PRIMARY[200], PRIMARY[700]])
for ax, shared in zip(axes, (True, False)):
    usage = c18.table_usage(shared)
    ax.pcolormesh(usage, cmap=colors, vmin=0, vmax=2, edgecolors=LIGHT, lw=0.8)
    for j, count in enumerate((usage > 0).sum(axis=0)):
        ax.text(j + 0.5, 9.45, count, ha="center", va="center", fontsize=12, fontweight="bold",
                color=RED if count > 2 else GREEN)
    ax.set_xticks(np.arange(len(c18.TABLES)) + 0.5, [t(f"c18_t_{name}") for name in c18.TABLES], rotation=35, ha="right")
    ax.set_yticks([*(np.arange(9) + 0.5), 9.45], [*(t("bb_" + m) for m in MODULES), t("c18_tab_count")])
    ax.set_ylim(10, 0)
    ax.tick_params(length=0)
    ax.grid(False)
    ax.spines[:].set_visible(False)
    title(ax, t("c18_tab_shared" if shared else "c18_tab_owned"), t("c18_tab_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** On the left, touching the table of concerts concerns **seven services out of nine**. They are
# separate on paper, tied in fact. On the right, each table has a single user: the owner changes whatever it wants, as long as
# its contract (what it answers to the others) does not move.
#
# Three more reasons condemn the single database:
#
# - **The peak.** Service instances can be added, but the database does not grow (chapter 16).
# - **The connections.** Each instance opens a small batch of connections. With 60 services, 4 instances each and
#   10 connections per instance, that makes 2,400 connections: many databases choke before that.
# - **The failure.** When the database stops, everything stops. Independence was an illusion.
#
# Isolation also brings a freedom: each team chooses the database that suits it (relational for payments, full-text search for
# the catalogue) and can change it without asking anyone.
#
# > **Beware of the entity trap.** Isolating data does not mean "one service per table". A `Seats` service, a `Prices` service
# > and a `Concerts` service that only read and write their table contain no business: any useful action has to call them all.
#
# ## 6. Getting someone else's data
#
# Orders needs the price. The price belongs to Pricing. Three possibilities.

# %%
fig, axes = plt.subplots(1, 3, figsize=(13.4, 4.5))
for ax, name in zip(axes, ("call", "copy", "share")):
    d = Diagram(6, 4.9, title=t(f"c18_get_{name}"), subtitle=t(f"c18_get_{name}_sub"), ax=ax)
    if name == "share":
        d.zone(3, 2.4, 5.8, 4.5, t("c18_context"), kind="primary")
        store = d.db(3, 1.0, t("bb_payments"), w=1.9)
        for px, kind in ((1.15, "card"), (3.0, "gift"), (4.85, "points")):
            d.arrow(d.box(px, 3.3, t(f"c18_pay_{kind}"), w=1.65, h=0.8, kind="primary", fontsize=9), store,
                    src="bottom", dst="top")
    else:
        orders = d.box(1.2, 3.6, t("bb_orders"), w=1.9, h=0.8, kind="primary")
        pricing = d.box(4.8, 3.6, t("bb_pricing"), w=1.6, h=0.8, kind="primary")
        d.arrow(pricing, d.db(4.8, 1.4, t("c18_t_prices"), w=1.3))
        if name == "call":
            d.arrow(orders, pricing, t("c18_ask_price"))
        else:
            d.arrow(pricing, orders, t("c18_ev_changed"), ls="--", color=AMBER)
            d.arrow(orders, d.db(1.2, 1.4, t("c18_copy_prices"), w=1.3, kind="accent"))
    d.check()
fig.tight_layout()
plt.show()

# %% [markdown]
# | | Ask | Keep a copy | Share the database |
# |---|---|---|---|
# | Freshness | immediate | slight delay | immediate |
# | If the owner goes down | blocked | carry on with the copy | all blocked with the database |
# | Coupling | to the contract **and** to the availability | to the event contract | to the table schema |
# | Choose it if | critical data, few requests | data read often, that changes little | two or three services of a same domain |
#
# In all cases, **a single service is the source of truth** and it alone modifies the data. A copy is meant to be read.
#
# The third picture deserves a word. Three small services handle the payment methods and share a database. This is not
# cheating: it is a **broader** bounded context, chosen on purpose. The book advises no more than five or six services per
# database; beyond that, the troubles of the single database come back.
#
# > **Key takeaway.**
# > - A microservice is a bounded context made physical: its code, its process, its data.
# > - One duplicates to remain independent; only contracts are shared.
# > - Size results from a balance between reasons to split and reasons to join. The number of services says nothing; the
# >   position of the boundaries says everything.
# > - Without data isolation, there are no microservices.
#
# **Next:** [lecture 2, communicating without falling together](18_lecture_2_communication_and_resilience.ipynb).
