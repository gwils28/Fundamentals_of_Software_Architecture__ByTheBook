# %% [markdown]
# # Chapter 17 - Lecture 2: what history teaches us
#
# [Version française](../../fr/17_orchestrated_soa/17_lecture_2_lessons_and_legacy.ipynb)
#
# Lecture 1 showed the mechanics: four rows of services and a bus. This lecture looks at what this shape does to changes,
# teams, failures and transactions. Then it asks the question that is useful today: what should we keep?
#
# Outline:
# 1. A change goes through the layers
# 2. The bus team
# 3. A single quantum, despite distribution
# 4. Data and declarative transactions
# 5. What survives: integration
# 6. The great risk today: accidental SOA
# 7. Governance
# 8. The scorecard of the style
# 9. Backbeat's answer, and the lessons
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 17. The text, figures,
# data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch17_orchestrated_soa as c17
from archkit import styles
from archkit.sim import mmc_wait
from archkit.plotting import set_style, title, BLUE, RED, INK, INK2, PRIMARY, SECONDARY
set_style()

# %% [markdown]
# ## 1. A change goes through the layers
#
# An ordinary request arrives: *a wheelchair space comes with a free seat for a companion*. What must be changed?

# %%
c17.fig_ripple()

# %% [markdown]
# **Reading.** Eight components are visible in red; the ninth is the database schema, underneath the services. We must add a
# field to the business service, a step to the process, a piece of data to the shared format, then touch three enterprise
# parts and two application services. Five teams are concerned: business, bus, enterprise, applications, database.
#
# In the architecture of chapter 14, the same request changes Sales, perhaps Seating, and one or two tables. **The request
# is the same; it is the shape of the system that makes it expensive.**
#
# The number of teams matters more than the number of lines, because each team has its own queue. Let us simulate: the same
# amount of work (7.5 days on average), five days of waiting on average in front of each team, a grouped release every
# twenty days for SOA, every five days for the domain team. The values are invented.

# %%
fig, ax = plt.subplots(figsize=(9.4, 4.4))
bins = np.arange(0, 106, 5)
for style, color, xy in (("domain", c17.DOMAIN_COLOR, (24, 0.265)), ("soa", c17.SOA_COLOR, (62, 0.13))):
    total, work = c17.lead_times(style, np.random.default_rng(3))
    ax.hist(total, bins=bins, weights=np.full(len(total), 1 / len(total)), color=color, alpha=0.8)
    ax.text(*xy, t(f"c17_lead_{style}", m=fmt(np.median(total), 0)), color=color, fontsize=9.5)
    print(fmt(np.median(total), 0), fmt(work.mean() / total.mean(), 0, pct=True))
ax.yaxis.set_major_formatter(lambda v, _: fmt(v, 0, pct=True))
ax.set(xlabel=t("c17_lead_x"), ylabel=t("c17_lead_y"), xlim=(0, 105))
title(ax, t("c17_lead_title"), t("c17_lead_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** The median lead time goes from 14 to 41 working days, without one more hour of work. In the SOA version, the
# actual work takes only **18%** of the lead time; the rest is waiting. Making developers faster would change almost
# nothing. Handoffs are what must be removed.
#
# ## 2. The bus team
#
# Every change to a process goes through the integrators, the only ones who know the tool. Suppose there are three of them,
# and four days of work per request. Their capacity is fifteen requests per month (twenty working days). How long does a
# request wait before someone takes care of it?

# %%
per_month = np.linspace(1, 14.6, 120)
wait = [mmc_wait(m / 20, 4, 3) for m in per_month]
fig, ax = plt.subplots(figsize=(8.8, 4.2))
ax.plot(per_month, wait, color=c17.SOA_COLOR)
ax.axvline(15, color=RED, ls="--", lw=1.2)
ax.scatter([12], [mmc_wait(0.6, 4, 3)], color=SECONDARY[700], zorder=3, s=50)
ax.annotate(t("c17_team_mark"), (12, mmc_wait(0.6, 4, 3)), xytext=(-12, 12), textcoords="offset points", ha="right",
            fontsize=9.5, color=INK2)
ax.set(xlabel=t("c17_team_x"), ylabel=t("c17_team_y"), ylim=(0, 40), xlim=(0, 16))
title(ax, t("c17_team_title"), t("c17_team_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** With two requests per company per month, the wait is about four days. With fourteen requests in total, it
# exceeds fifteen days. Two more requests are enough: a central team that is busy more than 80% of the time becomes a
# **bottleneck**, even if it is excellent.
#
# It is also a matter of power. **Conway's law** says that a system looks like the organisation that produces it. A bus at
# the centre of the system places its team at the centre of the company: it arbitrates priorities, imposes formats, and
# becomes, without wanting to, an administration.
#
# The taxonomy acts in the same way on the other teams. Those of the business services and those of the enterprise services
# only talk through contracts and tickets. Modern work on team organisation was partly born from this experience: it seeks
# to **reduce** handoffs.
#
# ## 3. A single quantum, despite distribution
#
# One could think that so many separate services give many independent quanta. Let us run an experiment: the magazine sends
# its autumn campaign, 3,600 messages per second for forty seconds, over the common bus. Backbeat, meanwhile, is quietly
# selling 30 tickets per second.

# %%
edges = np.arange(0, 125, 5)
fig, ax = plt.subplots(figsize=(9.4, 4.4))
for background, key, color in (((3600, 40, 80), "shared", c17.SOA_COLOR), (None, "own", c17.DOMAIN_COLOR)):
    start, took = c17.bus_latency(30, np.random.default_rng(2), duration=120, background=background)
    y = [np.median(took[(start >= a) & (start < a + 5)]) for a in edges[:-1]]
    ax.plot(edges[:-1] + 2.5, y, color=color, marker="o", ms=4)
    ax.text(108, y[-1] * (1.25 if key == "shared" else 0.72), t(f"c17_noise_{key}"), color=color, ha="center",
            fontsize=9.5)
ax.axvspan(40, 80, color=SECONDARY[100], zorder=0)
ax.text(60, 40, t("c17_noise_band"), ha="center", color=SECONDARY[800], fontsize=9.5)
ax.set_yscale("log")
ax.set_yticks([0.3, 1, 3, 10, 30], [fmt(v, 1 if v < 1 else 0) for v in (0.3, 1, 3, 10, 30)])
ax.set(xlabel=t("c17_noise_x"), ylabel=t("c17_seconds"), ylim=(0.2, 70), xlim=(0, 120))
ax.minorticks_off()
title(ax, t("c17_noise_title"), t("c17_noise_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** A sale goes from 0.4 seconds to about twenty seconds, because of a *magazine*. Yet the bus exceeds its
# capacity by only 8%: 4,320 messages per second for 4,000 possible. The excess piles up, and each sale waits several times,
# at each of its 24 crossings. No Backbeat service is at fault. No part of the system can have better qualities than the bus
# that connects them all: this is the definition of a **single** quantum.
#
# > **A discrepancy in the book.** Its text explains that this style has only one quantum; its rating table says "one or
# > more". The two can be reconciled: in the classic form, one bus and one database, there is only one; a group that
# > installed several separate buses and databases could have more.
#
# The same question, seen through failures: which activities stop when a component goes down?

# %%
fig, axes = plt.subplots(1, 2, figsize=(11.8, 4.4), gridspec_kw={"width_ratios": [1, 1]})
for ax, flows, key in ((axes[0], c17.SOA_FLOWS, "soa"), (axes[1], c17.DOMAIN_FLOWS, "domain")):
    lost = c17.lost_flows(flows)
    names, values = [t(f"c17_p_{p}") for p in lost], list(lost.values())
    bars = ax.barh(names, values, color=[RED if v == 1 else c17.QUIET for v in values], height=0.7)
    for b, v in zip(bars, values):
        ax.text(v + 0.02, b.get_y() + b.get_height() / 2, fmt(v, 0, pct=True), va="center", fontsize=9)
    ax.invert_yaxis()
    ax.set(xlim=(0, 1.15), xlabel=t("c17_lost_x"), xticks=[])
    ax.grid(False)
    title(ax, t(f"c17_lost_{key}"), t("c17_lost_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** In SOA, three components stop **everything**: the bus, the database and the central authentication. With domain
# services, only one is left, the shared database, which we know how to split (chapter 14). The style thus combines drawbacks
# of both families: coupled like a monolith, slow and complex like a distributed system.
#
# ## 4. Data and declarative transactions
#
# On the data side, nothing original: one relational database, or a few of them, shared. At the time, data was seen as an
# integration point, not as a part of the business.
#
# The originality lies elsewhere: **transactions** were entrusted to the bus and to the application servers. A configuration
# file declared that a given series of calls formed a whole, and the tool was supposed to take care of it. The idea is
# attractive. Here is where it breaks.

# %%
c17.fig_transaction()

# %% [markdown]
# **Reading.** `IssueTicket` no longer answers. Did it issue the ticket just before going silent? The bus cannot know. If it
# commits, the customer may have paid for a ticket that does not exist. If it cancels, a valid ticket may be in circulation.
# If it waits, the seat stays locked. **No configuration removes this doubt**: it comes from the network, not from the tool.
#
# Two concrete consequences, both described in the book:
#
# - the developer of a part does not know in which transaction it will be called. They end up writing several almost
#   identical variants, which ruins reuse;
# - edge cases are handled by hand, in the database, by exhausted people.
#
# The lesson: some complexities cannot be hidden behind an abstraction. Chapter 18 will show **sagas**, which face the
# problem instead of masking it.
#
# ## 5. What survives: integration
#
# Not everything should be thrown away. A company owns packages, old systems that cannot be changed, modern services, in the
# cloud or not. They must be connected, their formats translated, their answers combined. This is exactly what a bus can do,
# when it is used as an **integration hub**.

# %%
n = np.arange(2, 21)
fig, ax = plt.subplots(figsize=(8.8, 4.4))
for density, key, color in ((1.0, "all", RED), (0.3, "some", BLUE)):
    links = [c17.connectors(k, density)[0] for k in n]
    ax.plot(n, links, color=color)
    k = 13 if key == "all" else 20
    ax.annotate(t(f"c17_hub_{key}"), (k, c17.connectors(k, density)[0]), xytext=(-8, 10), textcoords="offset points",
                ha="right", color=color, fontsize=9.5)
ax.plot(n, n, color=c17.DOMAIN_COLOR)
ax.text(20, 8, t("c17_hub_hub"), color=c17.DOMAIN_COLOR, ha="right", fontsize=9.5)
cross = c17.hub_threshold(0.3)
ax.scatter([cross], [cross], color=INK, zorder=3, s=40)
ax.annotate(fmt(cross, 1), (cross, cross), xytext=(-4, 9), textcoords="offset points", ha="right", fontsize=9.5)
ax.set(xlabel=t("c17_hub_x"), ylabel=t("c17_hub_y"), ylim=(0, 100), xticks=range(2, 21, 2))
title(ax, t("c17_hub_title"), t("c17_hub_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** If all systems talk to each other, connecting them two by two requires $n(n-1)/2$ connectors: 190 for twenty
# systems, against twenty with a hub. But in practice, few pairs really talk. With three pairs out of ten, the hub only
# becomes advantageous from eight systems on. Below that, direct links are enough.
#
# The chart ignores two things: a hub costs a licence, a team and operations; and counting connectors says nothing about how
# difficult they are.
#
# **In the cloud**, the original style has no place: it was born long before. On the other hand, a hub that connects cloud
# services to systems that stayed on premises is a common use.
#
# ## 6. The great risk today: accidental SOA

# %%
c17.fig_accidental()

# %% [markdown]
# **Reading.** Nobody decides to build an orchestrated SOA. A bus is installed for transport. A conversion is added, it is
# convenient. Then a small sequence. Then "just one rule". One day, the business lives in the configuration of the bus,
# without tests, understood by two people. The authors call this antipattern **accidental SOA**.
#
# The safeguard fits in one sentence: **the bus may know *where* and *in which format*, never *whether* or *how much***. The
# same risk threatens today's API gateways, online integration platforms and streaming engines.
#
# ## 7. Governance
#
# At the time, governing meant holding meetings and reviewing documents. We can do better: read the log of the bus
# automatically. The rule agreed with Grand Tempo: Backbeat may **write** to accounting and to the CRM. Any other update is
# forbidden; reading is free.

# %%
log = c17.bus_log(np.random.default_rng(4))
bad = c17.write_violations(log)
for (a, b), k in bad.items():
    print(t("c17_viol", a=t(f"c17_s_{a}"), b=t(f"c17_s_{b}"), n=k))
names = [t(f"c17_s_{s}") for s in c17.SYSTEMS]
fig, ax = plt.subplots(figsize=(7.2, 4))
for i, a in enumerate(c17.SYSTEMS):
    for j, b in enumerate(c17.SYSTEMS):
        k = sum(e.operation == "update" and (e.source, e.target) == (a, b) for e in log)
        face = "#F2DAD8" if (a, b) in bad else PRIMARY[200] if k else "#ECEFEB"
        ax.add_patch(plt.Rectangle((j, i), 1, 1, fc=face, ec="white", lw=3))
        ax.text(j + 0.5, i + 0.5, k if k else "", ha="center", va="center", fontsize=11,
                color=RED if (a, b) in bad else PRIMARY[800], fontweight="bold")
ax.set(xlim=(0, 4), ylim=(4, 0))
ax.set_xticks(np.arange(4) + 0.5, names)
ax.set_yticks(np.arange(4) + 0.5, names)
ax.tick_params(length=0)
ax.grid(False)
ax.spines[:].set_visible(False)
title(ax, t("c17_gov_title"), t("c17_gov_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** Out of 763 messages, three break the rule: the radio updates the CRM, and the CRM writes to Backbeat. This is
# how one context **leaks** into another. This fitness function costs nothing, on one condition: that everything really goes
# through logged messages.
#
# ## 8. The scorecard of the style

# %%
styles.scorecard("soa", compare="microservices")

# %% [markdown]
# **Why these ratings?**
#
# - **Maintainability, testability, deployability, evolvability at 1**: the figure with the nine components to change
#   explains it on its own. These goals were not priorities at the time either.
# - **Simplicity 1, cost 4 out of 5**: the most complicated shape, for a price close to the maximum.
# - **Scalability 4, elasticity 3, fault tolerance 3**: vendors invested heavily in replication.
# - **Responsiveness 2**: too many crossings.
# - **Modularity 4**: surprising? The system is indeed cut into pieces. But cut **along technical lines**. Modularity only
#   helps change if the cuts follow the lines where changes happen.
#
# Compare with the blue circles of **microservices**: the same distributed family, opposite choices of partitioning. This is
# no accident, they were born as a reaction.
#
# | Use it (as integration) if | Avoid it if |
# |---|---|
# | there are many heterogeneous systems that cannot be modified | you are building a new application |
# | formats and protocols must be translated | the systems already speak the same language |
# | processes cross several packages | business changes are frequent |
#
# **Alternatives.** Direct APIs when there are few systems; events (chapter 15) when informing is enough; domain services
# (chapter 14) or microservices (chapter 18) to build something new.
#
# ## 9. Backbeat's answer, and the lessons
#
# To the group's chief information officer, Backbeat proposes: "We will talk to the bus, but we will not live in it."

# %%
c17.fig_decision()

# %% [markdown]
# **Reading.** At the border, an **anti-corruption layer** (a term from domain-driven design) translates the group's canonical
# customer into Backbeat's definition, and the other way round. Exchanges are asynchronous: if the bus stops, sales go on.
# The group gets what it needs, accounting entries and customers. Backbeat keeps its five services, its transactions and its
# delivery rhythm.
#
# The price: translation code to maintain, and group data that is slightly late.
#
# | Lesson | What we do today |
# |---|---|
# | Reuse creates coupling | duplicate when needs diverge; share what is stable |
# | A single model for all is a compromise for each | one model per bounded context, translated at the borders |
# | A scattered domain makes change expensive | partition by domain |
# | Intelligence at the centre creates a bottleneck | intelligence in the services, simple channels |
# | Distributed transactions cannot be hidden | choose the borders, or else accept eventual consistency |
# | Sharing operations remains a good idea | common platform, gateway, service mesh |
#
# The last row matters. SOA was right on one point: security, logs and monitoring are very easy to share. Microservices kept
# this **operational** reuse and gave up **business** reuse.
#
# **Perspectives.** The desire to centralise everything returns with each generation of tools: a single data platform, a
# single enterprise model, a single streaming engine. When you hear it, ask the questions of this chapter. Who will wait for
# whom? How many teams per change? What happens if the centre stops?
#
# > **Key takeaway.** Orchestrated SOA failed less because of its technology than because of its shape: technical layers, a
# > central team, general coupling. Its tools remain excellent to **integrate** existing systems, provided the business
# > stays out of the bus. And it leaves us the best illustration of the first law: a reuse with no apparent drawback is a
# > reuse whose cost has not been seen yet.
#
# **Next:** [exercises](17_exercises.ipynb), then [chapter 18, microservices](../18_microservices/README.md).
