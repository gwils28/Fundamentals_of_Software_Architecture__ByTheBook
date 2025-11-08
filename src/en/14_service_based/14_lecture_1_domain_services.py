# %% [markdown]
# # Chapter 14 - Lecture 1: domain services
#
# [Version française](../../fr/14_service_based/14_lecture_1_domain_services.ipynb)
#
# Between the monolith, deployed as one block, and microservices, deployed as dozens of pieces, there is a much-used
# landing: a few large services, often around a single database. This is the **service-based architecture**. Richards and
# Ford see it as one of the most pragmatic styles. This lecture shows why, and at what price.
#
# Outline:
# 1. Why leave the monolith
# 2. The topology: five services around a database
# 3. Sharing data rather than calling each other
# 4. Inside a domain service
# 5. The great advantage: real transactions
# 6. Granularity, a trade-off
# 7. The interface and the gateway
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 14. The text, figures,
# data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import inspect
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch14_service_based as c14
from archkit.plotting import set_style, title, GREEN, AMBER
set_style()

# %% [markdown]
# ## 1. Why leave the monolith
#
# At the "network" stage, Backbeat has 18 developers, 150 venues, and sales openings at 600 requests per second. Its modular
# monolith is clean, but three annoyances keep coming back in meetings:
#
# - fixing a confirmation e-mail means **redeploying sales**, on an opening Friday;
# - a memory leak in the reports **stopped the whole site**, including ticket checks at the gates;
# - to survive the peak on the catalogue, the **whole** application is copied, settlements included.
#
# These three annoyances share one cause: everything shares the same deployment and the same process.
#
# ## 2. The topology: five services around a database
#
# The style is described in three levels:
#
# - a **user interface**, deployed separately;
# - coarse-grained **domain services**, deployed separately. Each one covers a whole part of the business. Hence their name:
#   they follow the **domains** (selling, seating, paying venues), not the technical layers;
# - a **database**, most often shared.

# %%
c14.fig_topology()

# %% [markdown]
# **How to read it.** The nine modules of the monolith are still there. They are arranged in five deployment units. The team
# that fixes an e-mail redeploys Tickets, and nothing else.
#
# The services are reached over the network, usually through HTTP. No containers are needed: a domain service is deployed like
# any other application. One instance is often enough; more are added where load or continuity requires it, with a load
# balancer in front.
#
# **How many services?** The authors advise against going beyond **a dozen** when the database is shared. Lecture 2 shows what
# gets strained beyond that.
#
# ## 3. Sharing data rather than calling each other
#
# Here is the most original trait of the style. Backbeat has twelve dependencies between modules. With strict microservices,
# each module would keep its data to itself, and each dependency would become a network call. Here, a service that needs a
# piece of data **reads it in the shared database**.

# %%
kinds = c14.dependency_kinds()
for kind, edges in kinds.items():
    names = ", ".join(f"{t('bb_' + a)} > {t('bb_' + b)}" for a, b in edges)
    print(t("c14_kind", kind=t(f"c14_kind_{kind}"), n=len(edges), list=names))
c14.fig_dependencies()

# %% [markdown]
# **How to read it.** Out of twelve dependencies, four stay inside a service, seven become database reads or writes, and **only
# one** remains a call: Sales asks Tickets to issue the tickets, because that is an *action*, not a piece of data. A useful
# test: *do I need information, or do I need something to happen?*
#
# Let us measure what this changes for a purchase, with 6 ms per network call on average (an invented value).

# %%
fig, ax = plt.subplots(figsize=(8.8, 4.2))
bins = np.arange(0, 141, 4)
for style, color, xy in (("domain", GREEN, (22, 0.33)), ("fine", AMBER, (68, 0.11))):
    times = c14.network_time(style, np.random.default_rng(1))
    ax.hist(times, bins=bins, weights=np.full(len(times), 1 / len(times)), color=color, alpha=0.85)
    ax.text(*xy, t(f"c14_net_{style}"), color=color, fontsize=9.5)
ax.yaxis.set_major_formatter(lambda y, _: fmt(y, 0, pct=True))
ax.set(xlabel=t("c14_net_x"), ylabel=t("c14_net_y"), xlim=(0, 140))
title(ax, t("c14_net_title"), t("c14_net_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **How to read it.** With one call, the purchase spends about 6 ms on the network; with eight successive calls, about 48 ms, and
# 79 ms or more for one purchase in twenty. This is not dramatic in itself. But each call is also an **opportunity for
# failure**, a timeout to set, a contract to evolve. (The model ignores the time of SQL queries, present on both sides, and the
# fact that some calls could be made in parallel.)
#
# **The price of this comfort.** The database becomes a shared contract: renaming a column may affect several services. That is
# the main subject of lecture 2.
#
# ## 4. Inside a domain service
#
# A domain service is large enough to have its own architecture. Two designs are common.

# %%
c14.fig_inside()

# %% [markdown]
# In both cases, a **facade** receives the requests and chains the steps: check the seat, create the order, take the payment.
# This **orchestration** is made of function calls, within a single process. With microservices, the same sequence would go
# through the network.
#
# The layered design is familiar and quick to set up. The subdomain design takes up the idea of the modular monolith (chapter
# 11); it prepares a possible future split. The Sales service, for its part, keeps the plug-ins of chapter 13 for the rules of
# each venue: styles can be combined.
#
# ## 5. The great advantage: real transactions
#
# An **ACID transaction** guarantees that several writes all succeed or all fail (atomicity), that others do not see the
# intermediate state (isolation), and that what has been committed survives a failure (durability). A domain service takes full
# advantage of it, since it does all the writes itself.

# %%
c14.fig_rollback()

# %% [markdown]
# The card is refused? `ROLLBACK`. The seat was never sold, the order never existed. Note that the Sales service itself writes
# "seat 12 sold", in the shared database, instead of asking Seating to do it: that is what makes the transaction possible.
#
# Compare with three fine-grained services, each with its own database. Each write is **final** as soon as it is done. Going back
# requires a **compensating update**: a new action that cancels the previous one.

# %%
c14.fig_compensation()

# %% [markdown]
# What happens if a process stops halfway? Let us run both versions with real SQLite databases, and cut the program at random
# between two steps. Here is the version with a single service.

# %%
print(inspect.getsource(c14.buy_in_one_service))

# %%
rates = np.array([0, 0.0025, 0.005, 0.01, 0.015, 0.02])
ghosts = {s: [c14.ghost_seats(s, q, np.random.default_rng(2)) for q in rates] for s in ("one", "many")}
fig, ax = plt.subplots(figsize=(8.8, 4.3))
ax.plot(rates, ghosts["many"], color=AMBER, marker="o")
ax.plot(rates, ghosts["one"], color=GREEN, marker="o")
ax.text(0.0125, 165, t("c14_ghost_many"), color=AMBER, ha="right", fontsize=9.5)
ax.text(0.0125, 9, t("c14_ghost_one"), color=GREEN, ha="right", fontsize=9.5)
ax.xaxis.set_major_formatter(lambda x, _: fmt(x, 1, pct=True))
for x, y in zip(rates[1:], ghosts["many"][1:]):
    ax.annotate(str(y), (x, y), xytext=(6, -10), textcoords="offset points", color=AMBER, fontsize=9)
ax.set(xlabel=t("c14_ghost_x"), ylabel=t("c14_ghost_y"), xticks=np.arange(0, 0.021, 0.005))
title(ax, t("c14_ghost_title"), t("c14_ghost_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **How to read it.** With one transaction, **zero** ghost seats, whatever the rate of sudden stops: the database cancels what
# has not been committed. With three databases, 106 seats out of 5,000 are lost when each step has a 1% risk of stopping. On the
# night of the concert, these seats will stay empty although people wanted them.
#
# Let us be fair: a serious distributed system does not stop there. It keeps a **log** of the steps in progress and resumes the
# work when it restarts (chapters 15 and 18). The result is **eventual consistency**: the data end up agreeing. It is feasible, but
# it must be written, tested and monitored. In a domain service, the database does it for free.
#
# **The limit.** The transaction stops at the edge of the service. Issuing the tickets, in another service, is not part of it: if it
# fails, it must be retried. So boundaries are placed where this delay is **acceptable**.
#
# ## 6. Granularity, a trade-off
#
# | | Domain service (coarse) | Microservice (fine) |
# |---|---|---|
# | Data integrity | ACID transaction within the service | compensation, eventual consistency |
# | A change in payments | **all** of sales is retested and redeployed | only payments are touched |
# | Risk of a deployment | more functions exposed to a mistake | smaller scope |
# | Scaling | you also copy what does not need it | you copy just what is needed |
# | Following a request | one log, one debugger | a trace spread over several services |
# | Team required | modest | more automation, more on-call duty |
#
# The same property, size, creates the advantage of the first row and the drawbacks of the next three. There is no universal
# "right size"; chapter 18 gives the forces that push towards splitting or merging.
#
# ## 7. The interface and the gateway
#
# ### One interface or several

# %%
c14.fig_interfaces()

# %% [markdown]
# **How to read it.** Backbeat has three audiences: customers, gate staff, offices. Three separate interfaces (centre) make it
# possible to cut public access to internal tools, and to update the gate application without touching the site. One interface per
# service (right) goes further, but the customer wants *one* site: the pieces must then be glued back together.
#
# ### A gateway in front of the services

# %%
c14.fig_gateway()

# %% [markdown]
# Without an intermediary, each client knows the address of each service, and each service checks the caller's identity itself. An
# **API gateway** takes charge of these shared concerns and balances the load between instances. It is particularly useful as soon
# as external partners connect.
#
# **Reservations.** It is one more piece to operate, one more network hop, and a single point of passage that must be duplicated.
# Above all, **no business rules** go there: a gateway that computes prices becomes a small enterprise bus, whose troubles are told
# in chapter 17.
#
# | Situation | Reasonable choice |
# |---|---|
# | one site, one team, a few services | direct access |
# | several kinds of clients, security to centralise | gateway |
# | external partners, quotas, billing of calls | gateway, almost always |
#
# > **Key takeaway.** A service-based architecture is an interface, a few large services that follow the domains of the business, and
# > often a shared database. By sharing data, services rarely call each other. By keeping linked steps in the same service, real
# > transactions remain possible. The price is paid on the database, which has become a shared contract.
#
# **Next:** [lecture 2, data, failures and evolution](14_lecture_2_data_failures_evolution.ipynb).
