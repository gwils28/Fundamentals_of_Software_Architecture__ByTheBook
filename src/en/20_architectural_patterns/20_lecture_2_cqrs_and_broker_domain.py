# %% [markdown]
# # Chapter 20 - Lecture 2: CQRS and brokers
#
# [Version française](../../fr/20_architectural_patterns/20_lecture_2_cqrs_and_broker_domain.ipynb)
#
# [Lecture 1](20_lecture_1_reuse_and_communication.ipynb) separated the business from operations, then compared two ways of directing a workflow. This lecture
# studies two other separations: that of **reads and writes**, then that of the **infrastructure** itself, through a very concrete question: a single broker, or
# several?
#
# Outline:
# 1. Reading and writing are two different jobs
# 2. CQRS written by hand
# 3. The price: eventual consistency
# 4. The gain: loads that no longer disturb each other
# 5. A single broker, or one per domain?
# 6. Where these patterns hide
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 20. The text, figures, data and
# simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from archkit import ch20_patterns as c20
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, suptitle, annotate_bars, GREEN, BLUE, AMBER, RED, BG, PRIMARY
set_style()

# %% [markdown]
# ## 1. Reading and writing are two different jobs
#
# At the opening of a festival, Backbeat may count 200 page views for one purchase. A **write** must be *right*: never sell the same seat twice. A **read** must be
# *fast* and shaped for a screen: "seats left", "my tickets". Why impose the same database, the same model and the same settings on both?
#
# The **CQRS** pattern (*Command-Query Responsibility Segregation*) separates them. A **command** changes the state; a **query** reads it. Each has its database, and the
# changes flow from one to the other, most often asynchronously.

# %%
fig, axes = plt.subplots(1, 2, figsize=(13.5, 4.3))
d = Diagram(8, 4.5, title=t("c20_one_db"), ax=axes[0])
app, db = d.box(1.6, 2.4, t("c20_app"), w=2.0, h=1.0, kind="primary"), d.db(6.4, 2.4, t("c20_db"), w=2.0, h=1.4)
d.arrow(app, db, t("c20_rw"), style="<|-|>")
d.check()
d = Diagram(8, 4.5, title=t("c20_two_db"), ax=axes[1])
commands, queries = d.box(1.4, 3.5, t("c20_commands"), w=2.0, h=1.0, kind="primary"), d.box(1.4, 1.1, t("c20_queries"), w=2.0, h=1.0, kind="accent")
write_db, read_db = d.db(6.4, 3.5, t("c20_wdb"), w=2.0, h=1.25, kind="primary"), d.db(6.4, 1.1, t("c20_rdb"), w=2.0, h=1.25, kind="accent")
d.arrow(commands, write_db)
d.arrow(read_db, queries)
d.arrow(write_db, read_db, ls="--")
d.text(5.35, 2.3, t("c20_feed"), fontstyle="italic")
d.check()
fig.tight_layout()
plt.show()

# %% [markdown]
# The word "command" is used here in its computing sense: an instruction to change something. It is not the same thing as an order placed by a customer.
#
# ## 2. CQRS written by hand
#
# Two small classes are enough. `WriteModel` checks the rule (a seat is sold only once) and records each change in a **log**. `ReadModel` reads this log and maintains two
# tables ready to display: the seats left per concert, the tickets per customer.

# %%
seats = {"K-311": 420, "K-312": 80}
write, read = c20.WriteModel(seats), c20.ReadModel(seats)
write.buy("Nina", "K-311", 12)
write.buy("Nina", "K-312", 7)
write.buy("Omar", "K-311", 13)
print(t("c20_before", left=read.left, tickets=read.tickets.get("Nina", [])))
read.sync(write.log)
print(t("c20_after", left=read.left, tickets=read.tickets["Nina"]))
rebuilt = c20.ReadModel(seats)
rebuilt.sync(write.log)
print(t("c20_rebuilt", same=t("c20_yes") if rebuilt.left == read.left and rebuilt.tickets == read.tickets else t("c20_no")))

# %% [markdown]
# Three observations:
#
# - **the first line is wrong**, and that is normal: the sales are done, the read model does not know it yet;
# - reading "my tickets" no longer needs any join: the table has the shape of the screen;
# - a read model is **disposable**: it can be rebuilt from the log. One can be added for a new screen without touching the sales.
#
# ## 3. The price: eventual consistency
#
# How much does this lag cost? Let us put 420 seats on sale, with 8 customers per second. Each one clicks on a seat that the map **shows** as free. The map itself is updated a
# few seconds late.

# %%
times, real, shown, _ = c20.sale_with_lag(3.0, np.random.default_rng(3))
lags = np.array([0, 0.5, 1, 2, 3, 5, 7, 10])
refused = [np.mean([c20.sale_with_lag(lag, np.random.default_rng(seed))[3] for seed in range(20)]) for lag in lags]
fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.3))
axes[0].plot(times, shown, color=AMBER, label=t("c20_shown"))
axes[0].plot(times, real, color=GREEN, label=t("c20_real"))
axes[0].fill_between(times, real, shown, color=RED, alpha=0.25, lw=0)
axes[0].set_xlabel(t("c20_seconds"))
axes[0].set_ylabel(t("c20_seats"))
axes[0].legend(loc="upper right")
axes[1].plot(lags, refused, color=RED, marker="o")
axes[1].set_ylim(0, None)
axes[1].set_xlabel(t("c20_lag"))
axes[1].set_ylabel(t("c20_refused"))
title(axes[0], t("c20_lag_a"), t("c20_lag_a_sub"))
title(axes[1], t("c20_lag_b"), t("c20_lag_b_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** On the left, the red gap between the two curves: these are "ghost seats", shown as free and already sold. On the right, the share of refused clicks. With one second of
# lag, about one click in ten fails; with ten seconds, four in ten.
#
# The essential point: **no seat is sold twice**. The write model always checks. The lag does not create errors, it creates *disappointment*. Is that acceptable? This is a
# question for the business, not for the technique:
#
# - for "seats left: about 80", ten seconds of lag bother nobody;
# - for a seating map where one chooses a seat, half a second matters.
#
# > **What the model ignores.** Customers rush to the best seats, which makes refusals worse. And many try again after a failure.
#
# ## 4. The gain: loads that no longer disturb each other
#
# A single database shares its connections between the curious and the buyers. Suppose 4 connections, 12 ms per read with joins, 3 ms on a table that is ready to display, and 10
# writes per second.

# %%
reads = np.linspace(1, 1300, 1300)
fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.5), sharey=True)
for ax, duration, name in zip(axes, (c20.write_time, c20.read_time), ("write", "read")):
    for split, key, color in ((False, "c20_shared", BLUE), (True, "c20_split", GREEN)):
        ms = np.array([1000 * duration(r, 10, split) for r in reads])
        ax.plot(reads, np.where(ms < 80, ms, np.nan), color=color, label=t(key))
    ax.set_ylim(0, 50)
    ax.set_xlabel(t("c20_reads_s"))
    title(ax, t(f"c20_{name}"))
axes[0].set_ylabel(t("c20_ms"))
axes[1].legend(loc="upper center")
suptitle(fig, t("c20_load_title"), t("c20_load_sub"))
fig.tight_layout(rect=(0, 0, 1, 0.88))
plt.show()

# %% [markdown]
# **Reading.** On the left, the duration of a sale. With a single database, it explodes at about 320 reads per second, although the number of purchases has not moved. With CQRS, it stays at
# 12 ms. On the right, the reads: four times shorter, they hold up to about 1,300 per second, and copies can be added.
#
# There are other gains: different data models, separate rights (the public screen has **no** access to the sales database), backups and machines suited to each use.
#
# | CQRS | |
# |---|---|
# | We gain | reads and writes tuned, protected and sized separately |
# | We pay | a lag, two models to evolve, a synchronisation to monitor |
# | Choose it if | many more reads than writes, screens very different from the business model, a need to isolate |
# | Avoid it if | the load is modest and the screens look like the tables |
# | Alternatives, from the simplest to the heaviest | an index, a cache, a read replica, a dedicated table in the same database, then full CQRS |
#
# The last row recalls the third law: CQRS is a **range**. A simple read replica is already a form of it. At the other end, CQRS is combined with *event sourcing*: the log becomes the
# source of truth. The two ideas go well together, but **CQRS does not require** event sourcing.
#
# ## 5. A single broker, or one per domain?
#
# Patterns also concern the infrastructure. In an event-driven architecture (chapter 15), each service publishes in channels hosted by a **broker**. In general, the sender owns the channel: to
# subscribe, one must know where it is. Should there be a single broker for the whole company, or one per domain?

# %%
fig, axes = plt.subplots(1, 2, figsize=(13.5, 5))
kinds = {"sales": "primary", "delivery": "accent", "finance": "plum"}
groups = {"sales": ("orders", "seating", "catalogue"), "delivery": ("tickets", "notifications"), "finance": ("settlement", "reporting")}
for ax, layout in zip(axes, ("single", "domain")):
    d = Diagram(8.4, 5.2, title=t("c20_single" if layout == "single" else "c20_per_domain"), ax=ax)
    if layout == "single":
        hub = d.box(4.3, 2.6, t("c20_broker"), w=1.5, h=3.2, kind="dark", bold=True)
    for row, (domain, members) in enumerate(groups.items()):
        y = 4.4 - 1.8 * row
        if layout == "domain":
            hub = d.box(4.3, y, t(f"c20_b_{domain}"), w=1.5, h=0.9, kind="dark", bold=True)
        for i, name in enumerate(members):
            x, yy = (1.1, y + (0.42 if len(members) == 3 else 0)) if i == 0 else (7.4, y) if i == 1 else (1.1, y - 0.42)
            box = d.box(x, yy, t("bb_" + name), w=1.75, h=0.62, kind=kinds[domain], fontsize=9)
            target = (hub.x + (-0.75 if x < 4 else 0.75), np.clip(yy, hub.y - hub.h / 2 + 0.2, hub.y + hub.h / 2 - 0.2))
            d.arrow(box, target, style="<|-|>", ls="--")
    if layout == "domain":
        d.arrow((3.6, 3.93), (1.6, 2.94), ls="--")
        d.arrow((3.85, 3.93), (1.75, 1.14), ls="--")
        d.arrow((4.8, 3.93), (6.8, 1.14), ls="--")
    d.check()
fig.tight_layout()
plt.show()

# %% [markdown]
# On the left, everyone knows a single address. On the right, each domain has its own; but Tickets, Settlement and Reporting react to `order_paid`, published by Sales: they must therefore
# **also** connect to the Sales broker (slanted arrows).
#
# What happens when a broker stops? Let us look at Backbeat's seven channels, one failure scenario per row.

# %%
scenarios = [(layout, broker) for layout in ("single", "domain") for broker in c20.brokers(layout)]
cut = np.array([[link in c20.links_stopped(layout, broker) for link in c20.LINKS] for layout, broker in scenarios], int)
fig, ax = plt.subplots(figsize=(12.5, 3.9))
ax.pcolormesh(cut, cmap=ListedColormap([PRIMARY[200], RED]), edgecolors=BG, lw=3)
ax.set_xticks(np.arange(7) + 0.5, [f"{t('bb_' + a)}\n> {t('bb_' + b)}" for a, b in c20.LINKS], fontsize=9)
ax.set_yticks(np.arange(4) + 0.5, [t("c20_down", name=t(f"c20_b_{broker}")) for _, broker in scenarios])
ax.invert_yaxis()
ax.tick_params(length=0)
ax.grid(False)
ax.spines[:].set_visible(False)
title(ax, t("c20_blast_title"), t("c20_blast_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** With a single broker, everything stops. With one broker per domain, a failure in Delivery or Finance cuts only one channel. But the last row calls for modesty: a failure of the
# **Sales** broker still cuts 5 channels out of 7, because almost everything starts from Orders. The split protects Sales from the others, not the others from Sales. That is in fact the most
# useful protection: we go on selling.
#
# And the throughput?

# %%
events = np.linspace(100, 8300, 400)
fig, ax = plt.subplots(figsize=(9, 4.1))
for layout, key, color, x in (("single", "c20_one", BLUE, 4300), ("domain", "c20_three", GREEN, 7650)):
    delay = np.array([c20.broker_delay_ms(e, layout) for e in events])
    ax.plot(events, np.where(delay < 6, delay, np.nan), color=color)
    ax.text(x, 3.4, t(key), color=color, ha="right")
ax.set_ylim(0, 5)
ax.set_xlabel(t("c20_events_s"))
ax.set_ylabel(t("c20_ms"))
title(ax, t("c20_sat_title"), t("c20_sat_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** Three brokers absorb about 8,300 events per second, against 5,000: a gain of 1.7, not 3. The reason: Sales produces 60% of the traffic (an assumption), and its broker saturates
# first. Splitting by domain follows the **business**, not the load.
#
# Finally, here is what isolation costs. Let us add the extreme case to the comparison, one broker per publishing service.

# %%
layouts = ("single", "domain", "service")
measures = {"brokers": lambda lay: len(c20.brokers(lay)), "conn": c20.connections,
            "worst": lambda lay: max(len(c20.links_stopped(lay, b)) for b in c20.brokers(lay))}
fig, ax = plt.subplots(figsize=(9.5, 4.3))
for j, ((name, measure), color) in enumerate(zip(measures.items(), (BLUE, AMBER, RED))):
    bars = ax.bar(np.arange(3) + 0.27 * (j - 1), [measure(lay) for lay in layouts], width=0.24, color=color, label=t(f"c20_d_{name}"))
    annotate_bars(ax, bars, "{:.0f}", fontsize=10)
ax.set_xticks(range(3), [t(f"c20_d_{lay}") for lay in layouts])
ax.set_ylim(0, 14.5)
ax.grid(axis="x", visible=False)
ax.legend(loc="upper left", ncol=3)
title(ax, t("c20_disc_title"), t("c20_disc_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# | | Single broker | One broker per domain |
# |---|---|---|
# | Finding a channel | **a single place** | one must know which domain owns it |
# | Infrastructure | **minimal** | more machines, versions, alerts |
# | Monitoring, governance | **centralised** | to be consolidated |
# | Failure | total | **contained** in a domain |
# | Throughput | capped | **better**, uneven across domains |
# | Business boundaries | ignored | **respected** |
#
# Neither is a "best practice". The book sums up the trade-off as ease of **discovery** against **isolation**. For Backbeat at the "network" stage, a single redundant broker is enough. At the
# "festival" stage, with 60 developers, the split by domain becomes interesting, provided that an **event catalogue** says who publishes what, and where.
#
# **Alternatives and perspectives.** A single broker can itself be a *cluster* of several machines: the failure of one machine no longer stops it, but a bad configuration or a failed upgrade still hits
# everyone. Some brokers can also be **federated**, that is, forward channels to each other: each service keeps a single address, at the price of a delay and of one more link to monitor.
#
# ## 6. Where these patterns hide
#
# You have already met most of these patterns without naming them. That is normal: a pattern is a *common* solution. Recognising it brings back the list of its trade-offs at once.
#
# | Pattern | The separation it makes | Already seen |
# |---|---|---|
# | Hexagon | business rules / techniques | layers (ch. 10), microkernel (ch. 13) |
# | Sidecar, mesh | business / operations | microservices (ch. 18) |
# | Orchestration, choreography | knowledge of the workflow / execution | events (ch. 15), SOA (ch. 17) |
# | CQRS | write / read | nightly reports (ch. 12), in-memory grid (ch. 16) |
# | Broker per domain | infrastructure of one domain / of another | databases per domain (ch. 14, 15) |
#
# Look at the second column: all these patterns answer the same question, **what must be separated, and where do we accept that it touches?** It is probably the central question of the trade.
#
# > **Key takeaway.** CQRS separates reads and writes: we gain speed and isolation, we accept a lag and two models. One broker per domain contains failures, at the price of harder discovery and more
# > infrastructure. In both cases, **measure** the problem before adding the pattern, and start with the simplest version.
#
# **Next:** [exercises](20_exercises.ipynb), then [chapter 21, architectural decisions](../21_architectural_decisions/README.md).
