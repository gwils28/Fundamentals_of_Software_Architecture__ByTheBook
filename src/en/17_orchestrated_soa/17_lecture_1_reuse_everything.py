# %% [markdown]
# # Chapter 17 - Lecture 1: reuse everything
#
# [Version française](../../fr/17_orchestrated_soa/17_lecture_1_reuse_everything.ipynb)
#
# Why study a style that almost nobody chooses any more? Because it started from an idea that each of us has already had:
# "we keep rewriting the same thing, let us share it once and for all". **Orchestration-driven service-oriented
# architecture** (SOA) pushed that idea to its limit. This lecture takes it seriously, builds it in miniature, then
# measures what it costs.
#
# Outline:
# 1. Backbeat changes owner
# 2. Where the idea comes from
# 3. The topology: four kinds of services and a bus
# 4. The journey of a sale
# 5. The cost of a mandatory crossing
# 6. The canonical customer
# 7. To reuse is to couple
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 17. The text, figures,
# data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import inspect
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from archkit import ch17_orchestrated_soa as c17
from archkit.plotting import set_style, title, RED, INK2, NEUTRAL, PRIMARY
set_style()

# %% [markdown]
# ## 1. Backbeat changes owner
#
# The **Grand Tempo** group (fictional) has just bought Backbeat. It also owns a radio station, a magazine, a record label,
# a shop and a music travel agency. Its systems communicate through an **enterprise service bus** (ESB) installed a long
# time ago. The group's chief information officer asks: "When will you put Backbeat on the bus, like everyone else?"
#
# Before answering, we must understand this bus, and what led intelligent people to build it.
#
# > **Beware of the word "service".** It means three very different things in this book: a domain service (chapter 14) is
# > a large piece of the business, a microservice (chapter 18) is a small autonomous piece, and an SOA service is a
# > reusable technical part that depends on others. Always ask: *service in which sense?*
#
# ## 2. Where the idea comes from

# %%
c17.fig_forces()

# %% [markdown]
# **Reading.** The style appears in the late 1990s. Operating systems, databases and application servers are then paid for
# per machine, and they are expensive. Companies grow through mergers, and each one arrives with its own definition of a
# customer. IT departments rewrite what their neighbours have already written. In that context, **reusing as much as
# possible** is a logical answer.
#
# An architect therefore judges an architecture by the constraints of *its* time. But they also ask: are these constraints
# still ours? Today a server is obtained in a minute, and open source software has removed a large part of the licences.
#
# ## 3. The topology: four kinds of services and a bus

# %%
c17.fig_taxonomy()

# %% [markdown]
# | Row | Content | Who defines it | Test |
# |---|---|---|---|
# | **Business services** | a name, inputs, outputs, **no code** | the business and its analysts | "is our activity... selling tickets?" yes |
# | **Bus and orchestration** | the sequence of steps, message conversion, transactions | the integration team | who calls whom, in which order |
# | **Enterprise services** | fine-grained parts shared by the whole group | common development teams | "is our activity... creating customers?" no, but it has to be done |
# | **Application services** | a need of a single application, not shared | the team of that application | nobody else wants it |
# | **Infrastructure services** | security, logs, monitoring | operations | nothing about the business |
#
# **Where is "selling a ticket"?** Everywhere and nowhere: a name at the top, a sequence in the bus, five parts, some
# utilities. This is **technical partitioning** (chapter 9) taken to the extreme. A domain is no longer a place in the
# system, it is a journey.
#
# ## 4. The journey of a sale
#
# Let us build the bus in miniature. The processes are plain data: the business service really contains no code.

# %%
print(inspect.getsource(c17.Bus))
bus = c17.run_workflow("SellTicket")
for i, (depth, caller, name) in enumerate(bus.trace, 1):
    print(t("c17_trace", n=i, indent="   " * depth, caller=caller, name=name, layer=t(f"c17_y_{c17.LAYER[name]}")))
print(t("c17_trace_total", name="SellTicket", calls=len(bus.trace), messages=bus.messages))

# %% [markdown]
# Twelve calls, each with a request and a reply: the bus handles **24 messages** to sell *one* ticket. Even `TakePayment`
# and `WriteAudit`, which could talk to each other, go through it.

# %%
c17.fig_flow()

# %% [markdown]
# **Reading.** No service knows the address of another: they all know the bus. There are real advantages:
#
# - `VenueRules` can be replaced without telling its clients;
# - format conversions are done in a single place;
# - all the traffic is visible, so everything can be logged;
# - an old package and a new service talk without knowing each other.
#
# Remember this list: it explains what **survives** today (lecture 2).
#
# ## 5. The cost of a mandatory crossing
#
# The bus handles 16 messages at a time, in 4 ms each. A sale represents 280 ms of business work. Let us compare the
# orchestrated sale (24 messages) with a sale that crosses the bus only once on the way in and once on the way out, all the
# work being done in one block, as in a domain service. The durations are invented.

# %%
rates = np.array([10, 40, 80, 110, 130, 140, 150, 158, 164])
p95 = {m: [np.percentile(c17.bus_latency(r, np.random.default_rng(1), messages=m)[1], 95) for r in rates]
       for m in (24, 2)}
fig, ax = plt.subplots(figsize=(8.8, 4.3))
ax.plot(rates, p95[24], color=c17.SOA_COLOR, marker="o")
ax.plot(rates, p95[2], color=c17.DOMAIN_COLOR, marker="o")
ax.axvline(c17.bus_capacity(), color=RED, ls="--", lw=1.2)
ax.text(c17.bus_capacity() + 2, 0.12, t("c17_lat_cap", n=fmt(c17.bus_capacity(), 0)), color=RED, fontsize=9.5)
ax.text(60, 0.44, t("c17_lat_soa"), color=c17.SOA_COLOR, ha="center", fontsize=9.5)
ax.text(60, 0.24, t("c17_lat_once"), color=c17.DOMAIN_COLOR, ha="center", fontsize=9.5)
ax.set(xlabel=t("c17_lat_x"), ylabel=t("c17_seconds"), ylim=(0, 0.95), xlim=(0, 200))
title(ax, t("c17_lat_title"), t("c17_lat_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** At low load, crossing again and again already costs a third more time (0.41 s against 0.30 s). Then the wait
# soars when we approach $16 / (24 \times 0.004) \approx 167$ sales per second. In the version with two messages, the same
# bus would hold twelve times more.
#
# Let us be honest: servers can be added to the bus, and vendors did it with talent. This is why the authors give the style
# **four stars for scalability**, but only two for responsiveness: we know how to widen the bus, not how to shorten the
# journey.
#
# ## 6. The canonical customer
#
# The six companies of the group all have a notion of "customer". The watchword is therefore to make it **a single**
# service, with a single format called **canonical**. Let us look at what it contains.

# %%
matrix = c17.field_matrix()
fig, ax = plt.subplots(figsize=(10.6, 4.4))
ax.pcolormesh(matrix, cmap=ListedColormap([NEUTRAL[200], PRIMARY[400]]), edgecolors="white", lw=3)
for i, row in enumerate(matrix):
    ax.text(12.15, i + 0.5, t("c17_can_used", p=fmt(row.mean(), 0, pct=True)), va="center", fontsize=9.5, color=INK2)
ax.set_xticks(np.arange(12) + 0.5, [t(f"c17_f_{f}") for f in c17.FIELDS], rotation=35, ha="right")
ax.set_yticks(np.arange(6) + 0.5, [t(f"c17_d_{d}") for d in c17.DIVISIONS])
ax.invert_yaxis()
ax.set_xlim(0, 13.6)
ax.tick_params(length=0)
ax.grid(False)
ax.spines[:].set_visible(False)
title(ax, t("c17_can_title"), t("c17_can_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** Only the name and the e-mail address are useful to everyone. On average, a company uses **36%** of the fields.
# Ticketing must nevertheless know about the passport number required by the travel agency, protect it, and follow the
# changes of its format.
#
# The problem goes deeper than a question of space. "Customer" does not have the same **meaning** everywhere: for the
# magazine it is a delivery address; for the radio, a listener who may never have bought anything. Domain-driven design
# (DDD) drew the opposite lesson: each **bounded context** has its own definition, with an explicit translation at the
# borders.
#
# ## 7. To reuse is to couple

# %%
c17.fig_reuse()

# %% [markdown]
# **Reading.** On the left, six copies: if the shop adds a clothing size, nobody else knows. On the right, a single copy, and
# six dependents: the same addition forces the five others to check that nothing is broken. The duplicated code has
# disappeared, **dependencies have replaced it**.
#
# Let us measure this exchange on seven notions of the group. We share them one by one, starting with the one that removes
# the most duplicated code. At each step, we count on the dependency graph how many companies must retest when a notion
# changes.

# %%
order = sorted(c17.NOTIONS, key=lambda n: -c17.NOTIONS[n][1] * (len(c17.NOTIONS[n][0]) - 1))
steps = [order[:k] for k in range(len(order) + 1)]
x, y = [c17.duplicated_lines(s) for s in steps], [c17.blast_radius(s) for s in steps]
fig, ax = plt.subplots(figsize=(9, 4.7))
ax.plot(x, y, color=c17.SOA_COLOR, marker="o")
for k, (a, b) in enumerate(zip(x, y)):
    name = "+ " + t(f"c17_n_{order[k - 1]}") if k else t("c17_trade_none")
    ax.annotate(name, (a, b), xytext=(8, -13), textcoords="offset points", fontsize=9.5, color=INK2)
ax.xaxis.set_major_formatter(lambda v, _: fmt(v, 0))
ax.invert_xaxis()
ax.set(xlabel=t("c17_trade_x"), ylabel=t("c17_trade_y"), ylim=(0.7, 4.4), xlim=(12900, -1300))
title(ax, t("c17_trade_title"), t("c17_trade_sub"))
fig.tight_layout()
plt.show()
for k in (0, 1, 7):
    print(fmt(x[k], 0), fmt(y[k], 2))

# %% [markdown]
# **Reading.** At the start, 12,200 duplicated lines, and a change affects a single company. At the end, no duplication left,
# but a change affects almost four companies out of six (3.86 on average). Notice that dependencies **spread**: the magazine
# never calls Payment, but it uses Invoice, which relies on Payment. A change to Payment therefore reaches it all the same.
#
# The curve does not say "share nothing". It says that each point is a **choice**. Sharing Artist, which rarely changes, is
# a good deal. Sharing Customer, which changes every month, is a bad one. SOA had removed the question by always answering
# "yes". Exercise B3 reopens it.
#
# > **Key takeaway.** Orchestrated SOA sorts services by technical nature (business, enterprise, application,
# > infrastructure) and sends everything through a bus. Its goal, reuse, answered real constraints. Its price: a scattered
# > domain, a mandatory crossing, and coupling that grows with everything that is shared. **Reuse is achieved through
# > coupling**: you cannot have one without the other.
#
# **Next:** [lecture 2, what history teaches us](17_lecture_2_lessons_and_legacy.ipynb).
