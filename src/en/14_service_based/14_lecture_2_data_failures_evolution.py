# %% [markdown]
# # Chapter 14 - Lecture 2: data, failures and evolution
#
# [Version française](../../fr/14_service_based/14_lecture_2_data_failures_evolution.ipynb)
#
# Lecture 1 presented the advantage: services that are deployed alone and share their data. This lecture looks at the other side,
# the shared database, then at what the style brings against failures and load, and finally at how to monitor it and make it
# evolve.
#
# Outline:
# 1. Three data topologies
# 2. Changing the schema without redeploying everything
# 3. Why a dozen services at most
# 4. How many quanta?
# 5. Failures
# 6. Load and the cloud
# 7. Governance: two checks
# 8. Teams
# 9. The scorecard, and the road ahead
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 14. The text, figures,
# data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from archkit import ch14_service_based as c14
from archkit import styles
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, RED, INK, INK2, NEUTRAL, PRIMARY, SEQ, BG
set_style()

# %% [markdown]
# ## 1. Three data topologies

# %%
c14.fig_databases()

# %% [markdown]
# **How to read it.** From left to right, autonomy increases and comfort decreases.
#
# | | Shared | By group of domains | One per service |
# |---|---|---|---|
# | Read someone else's data | a SQL join | a join within the group, a copy or a call elsewhere | a call, or a copy |
# | Transaction | over the whole schema | within the group | within the service |
# | Change a table | may affect everyone | affects the group | only affects the service |
# | Database failure | everything stops | one group stops | one service stops |
#
# **Rule of thumb.** Only separate a database if the other services do not need its data, or if a slightly old copy is enough for
# them. In this style, sharing a table is usually better than calling a service. Finance is a good candidate: it reads the sales of
# the day before, so a nightly copy suits it.
#
# ## 2. Changing the schema without redeploying everything
#
# Each service contains classes that represent the tables: the **entities**. They are often placed in a shared library. A trap awaits
# there. Compare two organisations when a column is added to the seats table.

# %%
c14.fig_libraries()

# %% [markdown]
# **How to read it.** On the left, the antipattern: a single library. Any change modifies it, hence **the five services** must be
# rebuilt and redeployed, including Finance, which never looks at a seat. On the right, the schema is split into **logical** parts (the
# database remains single), and each part has its library. Only Seating and Sales are affected.
#
# A discreet benefit: dependencies become **readable**. Looking at which libraries a service imports is enough to know, *before*
# changing a table, who must be warned.

# %%
parts, names = list(c14.CHANGES), list(c14.USES)
grid = np.array([[p in c14.USES[s] for p in parts] for s in names], int)
one, many = c14.redeployment_history(np.random.default_rng(3))
fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
axes[0].pcolormesh(grid, cmap=ListedColormap([NEUTRAL[100], PRIMARY[200]]), edgecolors="white", lw=3)
for i, j in np.argwhere(grid):
    axes[0].text(j + 0.5, i + 0.5, t("c14_use_yes"), ha="center", va="center", fontsize=9, color=PRIMARY[800])
axes[0].set_xticks(np.arange(len(parts)) + 0.5, [t(f"c14_part_{p}") for p in parts])
axes[0].set_yticks(np.arange(len(names)) + 0.5, [t(f"c14_s_{s}") for s in names])
axes[0].invert_yaxis()
axes[0].tick_params(length=0)
axes[0].grid(False)
axes[0].spines[:].set_visible(False)
n = np.arange(1, 101)
axes[1].plot(n, one, color=RED)
axes[1].plot(n, many, color=GREEN)
axes[1].text(60, 375, t("c14_hist_one", n=one[-1]), color=RED, ha="right", fontsize=9.5)
axes[1].text(98, 120, t("c14_hist_many", n=many[-1]), color=GREEN, ha="right", fontsize=9.5)
axes[1].set(xlabel=t("c14_hist_x"), ylabel=t("c14_hist_y"), ylim=(0, 520))
title(axes[0], t("c14_use_title"), t("c14_use_sub"))
title(axes[1], t("c14_hist_title"), t("c14_hist_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **How to read it.** Over a hundred changes, 500 redeployments on one side, 235 on the other. The gain is real, but not miraculous:
# the "catalogue" and "orders" parts change often *and* are used by three services. The matrix shows where to act next.
#
# The **"common"** column is full: any change there affects everyone. Three precautions:
#
# - put as little as possible in it;
# - entrust its changes to a specific team, with a lock in the version control system;
# - split the other parts as finely as the business allows, without breaking a coherent domain.
#
# And for the change itself: **add before removing**. Add the new column, let the services migrate one by one, then delete the old
# one. None of them has to be deployed on the same day as the others.
#
# ## 3. Why a dozen services at most
#
# Each instance of each service keeps a small batch of connections open to the database. A database accepts a limited number of them.

# %%
count = np.arange(1, 21)
fig, ax = plt.subplots(figsize=(8.8, 4.3))
for instances, color in ((1, GREEN), (2, BLUE), (3, AMBER)):
    y = count * instances * 10
    ax.plot(count, y, color=color, marker="o", ms=4)
    ax.text(20.3, y[-1], t("c14_con_inst", n=instances), color=color, va="center", fontsize=9.5,
            bbox=dict(fc=BG, ec="none", pad=1))
ax.hlines(200, 0.5, 20, color=RED, ls="--", lw=1.3)
ax.text(1, 210, t("c14_con_limit"), color=RED, fontsize=9.5)
ax.set(xlabel=t("c14_con_x"), ylabel=t("c14_con_y"), ylim=(0, 640), xlim=(0.5, 25.8), xticks=range(2, 21, 2))
title(ax, t("c14_con_title"), t("c14_con_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **How to read it.** With five services and three instances each, 150 connections are open: all is well. With seven services, the
# limit of this example is crossed. An intermediary that pools connections pushes the wall back, without removing it.
#
# The figure of **twelve** given by the authors comes from their experience, not from a calculation. It sums up several tensions that
# rise together: connections, coordination of schema changes, tests, deployments, monitoring. If your design needs twenty, ask the
# question differently: *is this still the right style?*
#
# The other common risk is the opposite of sharing: services that **keep calling each other**. Two possible explanations: the
# boundaries are badly placed, or the problem calls for another style.
#
# ## 4. How many quanta?
#
# Reminder (chapter 7): a **quantum** is a part of the system that can be deployed on its own, that is cohesive, and whose synchronously
# linked elements share the same operational qualities. Five services around a shared database therefore make only **a single quantum**:
# if the database slows down, everything slows down.
#
# To obtain two, you must separate **the database and the interface**, not only the services.

# %%
c14.fig_quanta()

# %% [markdown]
# **How to read it.** On the left, what must survive peaks and stay open in the evening. On the right, internal management, used by ten
# people during the day. A heavy report can no longer slow down an opening. Internal data can no longer be reached from the public
# site, which is also a gain in **security**. The price: a copy to feed every night, and figures from the day before.
#
# ## 5. Failures
#
# Let us simulate twenty-five years. Each module brings its process down every 45 days on average, for one hour; the database stops once a
# year, for three hours. These rates are invented and deliberately bad, to see clearly.

# %%
hours = c14.downtime_hours(np.random.default_rng(4))
flows = list(hours["monolith"])
fig, ax = plt.subplots(figsize=(10.4, 4.6))
for k, (variant, color) in enumerate((("monolith", BLUE), ("shared", GREEN), ("two", AMBER))):
    bars = ax.bar(np.arange(5) + 0.27 * (k - 1), [hours[variant][f] for f in flows], width=0.25, color=color,
                  label=t(f"c14_av_{variant}"))
    for b in bars:
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1, fmt(b.get_height(), 0), ha="center", fontsize=8.5,
                color=INK2)
ax.set_xticks(range(5), [t(f"c14_av_{f}") for f in flows])
ax.set(ylabel=t("c14_av_y"), ylim=(0, 100))
ax.legend(ncol=3, loc="upper center")
ax.grid(axis="x", visible=False)
title(ax, t("c14_av_title"), t("c14_av_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **How to read it.** In the monolith, each defect stops everything: 76 hours per year, for every activity. With services, an activity
# only suffers from its own failures and those of the database.
#
# - Buying remains the most fragile (36 hours): a purchase needs Sales **and** Tickets, that is four modules. This is the effect of the
#   synchronous call spotted in lecture 1. Chapter 15 will replace it with an event.
# - The last group speaks the most. With a shared database, there are still almost four hours per year when **everything** stops: the
#   database. With two databases, these total outages disappear in the simulation (0 hours in twenty-five years). They are not
#   impossible, only very rare.
#
# The small gaps between green and amber (20 and 17 hours for paying the venues) are only the luck of the draw: both databases have the
# same failure rate. The model is simplified: it ignores common failures (network, a configuration error everywhere at once) and assumes
# that all repairs are alike.
#
# ## 6. Load and the cloud
#
# When a sale opens, 85% of the requests browse the catalogue. The monolith must be copied whole; domain services make it possible to copy
# mostly Catalogue and Sales. Let us count the memory: 200 MB per instance, plus 100 MB per module (invented values).

# %%
loads = np.arange(50, 3001, 50)
memory = {s: [c14.capacity(s, r)[1] for r in loads] for s in ("monolith", "domain", "fine")}
fig, ax = plt.subplots(figsize=(8.8, 4.4))
for style, color, dy in (("monolith", BLUE, 0), ("domain", GREEN, 5), ("fine", AMBER, -5)):
    ax.plot(loads, memory[style], color=color)
    ax.annotate(t(f"c14_mem_{style}"), (3000, memory[style][-1]), xytext=(6, dy), textcoords="offset points",
                color=color, va="center", fontsize=9.5)
ax.axvline(600, color=INK2, ls=":", lw=1)
ax.set(xlabel=t("c14_mem_x"), ylabel=t("c14_mem_y"), xlim=(0, 3950), ylim=(0, 45), xticks=range(0, 3001, 600))
title(ax, t("c14_mem_title"), t("c14_mem_sub"))
fig.tight_layout()
plt.show()
for rps in (40, 600, 3000):
    print(t("c14_mem_line", rps=rps, **{k: fmt(c14.capacity(s, rps)[1], 1)
                                        for k, s in zip("abc", ("monolith", "domain", "fine"))}))

# %% [markdown]
# **How to read it.** At Backbeat's current peak (600 requests per second, dotted line), domain services need half as much memory as the
# monolith. One service per module would barely do better: 3.9 GB against 4.3. At low load, it is even the opposite: each service has a
# fixed cost, and **the monolith is the most frugal**.
#
# **Why only two stars for elasticity?** Elasticity is the ability to absorb a *sudden* rise. A large service takes longer to start, and
# copying Sales copies all its modules. It is feasible, but coarser and slower than with small services.
#
# **In the cloud**, the style is at ease: containerised services, with the database, files and messaging managed by the provider.
# Serverless functions fit poorly, because a domain service is too large and too slow to start for that.
#
# ## 7. Governance: two checks
#
# ### Do changes stay within one service?
#
# If the boundaries are right, a feature touches only one service. Let us look at a simulated log of 160 features, and compute for each
# pair the share of joint changes.

# %%
log = c14.change_log(np.random.default_rng(5))
pairs, labels = c14.cochange(log), [t(f"c14_s_{s}") for s in c14.SERVICES]
fig, ax = plt.subplots(figsize=(7.8, 4.4))
ax.imshow(pairs[1:, :-1], cmap=SEQ, vmin=0, vmax=0.7, aspect="auto")
for (i, j), v in np.ndenumerate(pairs[1:, :-1]):
    if not np.isnan(v):
        ax.text(j, i, fmt(v, 0, pct=True), ha="center", va="center", color=BG if v > 0.3 else INK,
                fontweight="bold" if v > 0.3 else "normal")
ax.set_xticks(range(4), labels[:-1])
ax.set_yticks(range(4), labels[1:])
ax.grid(False)
ax.tick_params(length=0)
ax.spines[:].set_visible(False)
title(ax, t("c14_co_title"), t("c14_co_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **How to read it.** Seating and Sales are modified together in **51%** of the cases where either of them moves. The other pairs stay
# below 5%. An alert threshold, for example 25%, would spot the pair at once. The answer is not automatic: merge the two services? move the
# shared rule to one side? accept it, because Seating will soon change technology (chapter 16)? The measure asks the question, the team
# answers it.
#
# ### Who calls whom?
#
# Only the call from Sales to Tickets has been approved. The check reads the access logs and reports the rest.

# %%
for (a, b), n in c14.forbidden_calls(c14.ACCESS_LOG).items():
    print(t("c14_call_bad", a=t(f"c14_s_{a}"), b=t(f"c14_s_{b}"), n=n))

# %% [markdown]
# Three calls in a day is nothing. But every tangled web of services began with three calls. Finance can read the sales in the database:
# why does it call the service? Perhaps to benefit from a calculation that only exists there. That is valuable information.
#
# ## 8. Teams
#
# Splitting by domain calls for **teams by domain**, able to go from the interface to the database. An organisation with an interface team,
# a server team and a database team would turn every feature into a three-way negotiation.
#
# | Type of team | With this style |
# |---|---|
# | Stream-aligned | fits very well if its stream matches one or two services |
# | Enabling | a little less at ease: a large service does not lend itself to small experiments; a good internal split helps |
# | Complicated subsystem | can be isolated in a service, like Seating and its algorithms |
# | Platform | common deployment, measurement and logging tools for all the services |
#
# With 18 developers and 5 services, Backbeat forms four teams. Nobody is alone on a service, and the "common" schema has a named owner.
#
# ## 9. The scorecard, and the road ahead

# %%
styles.scorecard("service_based", compare="microservices")

# %% [markdown]
# **Why these ratings?**
#
# - **No 5, but four 4s**: maintainability, testability, deployability, evolvability. A domain is tested and delivered alone.
#   Microservices do a little better, with smaller scopes.
# - **Simplicity 3, cost 2 out of 5**: this is where the gap is clear. Microservices have 1 for simplicity and the maximum cost.
# - **Fault tolerance 3**: services are isolated, but the shared database ties them together. The table in the book gives three stars, while
#   its text announces four. Our simulation sheds light on the hesitation: it all depends on the number of databases.
# - **Scalability 3, elasticity 2**: coarse grain forces you to copy more than necessary.
# - **Quanta: one or several**, depending on whether the database and the interface are separated.
#
# | Choose it if | Avoid it if |
# |---|---|
# | clear domains, a few teams | a single developer, or a single team at ease in its monolith |
# | important transactions within a domain | extreme and sudden loads on a small part |
# | independent deliveries, at moderate cost | dozens of teams getting in each other's way |
# | an existing system to split without rewriting everything | a business where every action crosses every domain |
#
# **Alternatives.** Below, the **modular monolith** offers almost the same clarity without a network. Above, **microservices** offer more
# independence and cost much more. Beside, the **event-driven** architecture (chapter 15) combines readily with domain services.
#
# **Perspectives: a landing.** The style often serves as a step. You first split into domains, you observe, then you only cut finer what
# deserves it.

# %%
c14.fig_path()

# %% [markdown]
# **How to read it.** Jumping straight from the monolith to nine microservices would force you to guess all the boundaries on the first day,
# including for Finance, which has no need of it. The landing lets you learn. And many companies settle there for good: as Mark Richards puts
# it, not every part of an application needs to be microservices.
#
# > **Key takeaway.** The shared database is both the strength and the weak point of the style. It is made liveable by splitting the schema
# > into parts, each with its library, and by keeping few services. Separating a database and an interface creates a second quantum. Two signs
# > of a bad boundary are monitored: joint changes and calls between services.
#
# **Next:** [exercises](14_exercises.ipynb), then
# [chapter 15, the event-driven architecture](../15_event_driven/README.md).
