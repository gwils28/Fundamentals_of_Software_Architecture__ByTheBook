# %% [markdown]
# # Chapter 26 - Lecture 1: when the technique contradicts the diagram
#
# [Version française](../../fr/26_architectural_intersections/26_lecture_1_technical_alignment.ipynb)
#
# An architecture can be excellent and fail all the same. The style is well chosen, the decisions are written down, the diagrams are clear... and production collapses, because the code, the machines, the database or the way of releasing tell another
# story. The book calls these points of contact **intersections**. This lecture studies four technical ones: for each, a concrete misalignment, then a way to **detect** it.
#
# Outline:
# 1. Nine points of contact
# 2. Implementation: a cache that fills the memory
# 3. Implementation: the structure of the code
# 4. Implementation: the constraints
# 5. Infrastructure: elasticity running late
# 6. Infrastructure: where to place the services
# 7. Data: topology and type of database
# 8. Engineering practices: can we release this?
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 26. The texts,
# figures, data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch26_intersections as c26
from archkit.metrics import cycles, imports_graph
from archkit.plotting import set_style, title, BLUE, GREEN, RED, INK2
from archkit.sim import downtime_minutes
set_style()

# %% [markdown]
# ## 1. Nine points of contact

# %%
c26.draw_hub()

# %% [markdown]
# The arrows go both ways: the architecture imposes things on its environment, which imposes things in return. When the two disagree, **either** can be moved. Asking "which one is cheaper to change?" is often the real decision.
#
# ## 2. Implementation: a cache that fills the memory
#
# "That is an implementation detail." Sometimes the sentence is true. Here is a case where it is costly.
#
# Backbeat chose its architecture to **withstand the crowd**. The Orders team, for its part, wants to **answer fast**: each instance keeps in memory a copy of all the open baskets. No more network calls, everybody is delighted. Each basket weighs 20 kB, each instance has
# 2 GB.

# %%
buyers = np.linspace(1_000, 120_000, 240)
limit = c26.max_buyers(2.0)
fig, ax = plt.subplots(figsize=(9.2, 4.2))
ax.plot(buyers / 1000, c26.replicated_memory(buyers), color=BLUE)
ax.plot(buyers / 1000, c26.partitioned_memory(buyers), color=GREEN)
ax.axhline(2, color=RED, ls="--", lw=1.4)
ax.plot(limit / 1000, 2, "o", color=RED, ms=9, zorder=5)
ax.text(limit / 1000 + 2, 1.62, t("c26_mem_crash", n=fmt(limit, 0)), color=RED, fontweight="bold")
ax.text(2, 2.07, t("c26_mem_limit"), color=RED, fontsize=9.5)
ax.text(33, 1.42, t("c26_mem_rep"), color=BLUE, ha="right")
ax.text(118, 0.66, t("c26_mem_part"), color=GREEN, ha="right")
ax.set(xlabel=t("c26_mem_x"), ylabel=t("c26_mem_y"), ylim=(0, 3))
title(ax, t("c26_mem_title"), t("c26_mem_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** At 75,000 buyers, *all* the instances overflow *at the same time*, since they all contain the same thing. Adding machines does not help: each new machine receives the full copy too. A **partitioned** cache (green) stays stable: the more instances there are, the smaller the share
# each one carries.
#
# Both teams had made a good decision, but serving **two different goals**. And the partitioned cache has its price: part of the reads go over the network again (chapter 16).
#
# **How to detect it?** By communicating the goal ("withstand 100,000 buyers") along with the decision, and with a load test that watches the *memory per instance*, not just the response time. A fitness function (chapter 6) can check it at every release.
#
# ## 3. Implementation: the structure of the code
#
# Logical components (chapter 8) should be found again in the directories and the imports. Without a check, everyone adds a reasonable shortcut: "Catalogue just needs one figure from Orders." Let us read the imports of two versions of the code.

# %%
now, governed = c26.service_sources(c26.SHORTCUTS), c26.service_sources()
yes_no = {True: t("c26_yes"), False: t("c26_no")}
fig, axes = plt.subplots(1, 2, figsize=(12.4, 5))
c26.draw_structure(now, axes[0], t("c26_str_before"), t("c26_str_before_sub", v=len(c26.forbidden(now)),
                                                      c=yes_no[bool(cycles(imports_graph(now)))]))
c26.draw_structure(governed, axes[1], t("c26_str_after"), t("c26_str_after_sub", c=yes_no[bool(cycles(imports_graph(governed)))]))
fig.tight_layout()
plt.show()
for s in ("catalogue", "settlement"):
    print(t("c26_reach", s=t("c26_s_" + s), a=len(c26.reachable(governed, s)), b=len(c26.reachable(now, s))))

# %% [markdown]
# Four shortcuts are enough for the five components to form **a single cycle**. A change in Settlement could bother nobody; it can now reach the other four. No component can be tested or released alone any more.
#
# The check that found the red arrows fits in one idea: *imports found* minus *imports allowed*. This is what ArchUnit (Java), NetArchTest (.NET), PyTestArch (Python) or TSArch (TypeScript) do, and better. Exercise B2 writes a version of it.
#
# | Governing the structure with a test | |
# |---|---|
# | Advantages | immediate, objective, at every commit; the rule is readable |
# | Drawbacks | the rule ages; blind to network calls and reflection |
# | Avoid | imposing it without explaining it: people will work around it (chapter 24) |
# | Alternatives | language modules, separate repositories, code review |
#
# ## 4. Implementation: the constraints
#
# A **constraint** is a restriction without which the architecture does not reach its goal. Take the first Backbeat: small budget, a database that changes every week. The layered architecture (chapter 10) is suitable... **provided** that all the SQL stays in the persistence layer and that the layers are crossed in order.
#
# Let us rename the column `held_until`. The program below really reads 18 small files and looks for the column in their SQL.

# %%
fig, axes = plt.subplots(1, 2, figsize=(13, 3.7))
c26.draw_layers(c26.layered_sources(True), "held_until", axes[0], t("c26_layers_ok"))
c26.draw_layers(c26.layered_sources(False), "held_until", axes[1], t("c26_layers_ko"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** The number of files goes from 6 to 13, and above all the **three** layers are affected. The style has not changed its name, nor has the diagram, but the advantage for which we had chosen it is gone.
#
# The most frequent mistake is not a lack of discipline: it is that **nobody had said** that this rule carried the architecture. A constraint is written down with its reason, in an ADR, and checked by a test.
#
# ## 5. Infrastructure: elasticity running late
#
# The chosen style has four or five stars for elasticity. But a star says what the architecture *allows*, not what the machines *do*. Let us simulate the festival opening. One instance serves 100 requests per second; the infrastructure looks at the load every 30 seconds and asks for instances, ready three
# minutes later.

# %%
times, traffic, capacity = c26.autoscale()
minutes = (times - 600) / 60
fig, ax = plt.subplots(figsize=(9.4, 4.2))
ax.fill_between(minutes, capacity, traffic, where=traffic > capacity, color=RED, alpha=0.3, lw=0)
ax.plot(minutes, traffic, color=BLUE)
ax.plot(minutes, capacity, color=GREEN)
ax.text(0.35, 6000, t("c26_as_traffic"), color=BLUE)
ax.text(6.2, 8650, t("c26_as_capacity"), color=GREEN)
ax.set(xlabel=t("c26_as_x"), ylabel=t("c26_as_y"), xlim=(-3, 15), ylim=(0, 10_000))
title(ax, t("c26_as_title"), t("c26_as_sub", x=fmt(c26.refused_share(traffic, capacity, times), 0, pct=True)))
fig.tight_layout()
plt.show()
cases = {"slow": {}, "fast": {"boot": 20.0}, "ready": {"ready_at": (540.0, 60)}, "half": {"ready_at": (540.0, 30), "boot": 20.0}}
for name, options in cases.items():
    x = c26.autoscale(**options)
    print(t("c26_as_row", name=t("c26_as_" + name), x=fmt(c26.refused_share(x[1], x[2], x[0]), 0, pct=True)))

# %% [markdown]
# **Reading.** The peak arrives in one second, the capacity three and a half minutes later. More than half of the requests of the first ten minutes are refused, although the architecture is beyond reproach. Fast starts help a lot; but the only complete solution is **down to earth: prepare the machines beforehand**. A sale
# opening has a known time.
#
# **What the model ignores**: refused customers try again (which worsens the peak), the database must keep up too, and prepared machines cost money. A waiting room at the entrance is an elegant alternative.
#
# ## 6. Infrastructure: where to place the services
#
# The cloud does not settle everything: it adds choices. A purchase makes six calls in a row. Should everything sit on the same machine, or be separated?

# %%
fig, ax = plt.subplots(figsize=(8.8, 4.3))
points = c26.placements()
xs = [v[0] for v in points.values()]
ys = [downtime_minutes(v[1]) / 60 for v in points.values()]
ax.plot(xs, ys, color=INK2, lw=1, ls=":")
ax.scatter(xs, ys, s=130, color=BLUE, zorder=4)
for (name, _), x, y in zip(points.items(), xs, ys):
    right = name != "regions"
    ax.text(x * (1.25 if right else 0.8), y * (1.12 if right else 0.95), f"{t('c26_pl_' + name)}\n{fmt(x, 1)} ms, {fmt(y, 1)} h",
            ha="left" if right else "right", va="bottom" if right else "top", fontsize=9.5)
ax.set(xscale="log", yscale="log", xlim=(0.18, 420), ylim=(0.1, 200), xlabel=t("c26_pl_x"), ylabel=t("c26_pl_y"))
title(ax, t("c26_pl_title"), t("c26_pl_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** Putting everything together gives an almost free network and 49 hours of downtime per year. Two regions bring the downtime under half an hour, but add 180 ms to each purchase. For Backbeat, **two zones** is the right middle: 6 ms, about one hour.
#
# A classic misalignment: an in-memory grid (chapter 16), chosen for its speed, deployed over two regions "to be safe". The network then takes back everything the memory had given. Only a discussion with the infrastructure team reveals it; that is the whole point of DevOps.
#
# ## 7. Data: topology and type of database
#
# Two separate questions. **How many databases, and who touches them?**

# %%
c26.draw_topologies()

# %% [markdown]
# | Topology | Aligns with | Misaligns with |
# |---|---|---|
# | One database | layered, modular monolith, small service-based systems | microservices: one changed table stops everybody |
# | Per domain | service-based, a modular monolith preparing a split | frequent transactions between domains |
# | Per service | microservices, events | reports that join everything, immediate consistency required |
#
# Backbeat keeps a shared database for its five domain services (chapter 14): this is an *aligned* choice. The same database behind forty microservices would be a trap.
#
# **Which type of database?** It must match the shape of the data, the reads and writes, and the characteristics we seek.
#
# | At Backbeat | Shape, access | Suitable type | Why |
# |---|---|---|---|
# | Orders, settlement | relations, strict consistency | relational | transactions, joins |
# | Seat holds | key (seat) → value, very fast, short-lived | key-value | direct reads and writes, scales out |
# | Show descriptions | varied documents, mostly read | document | each venue describes its show in its own way |
# | Visit log | a huge number of writes, batch reads | wide-column | designed to write fast and a lot |
# | "People who liked this liked..." | links between people and artists | graph | traversing relations |
#
# Beware of enthusiasm: each type of database adds a system to back up, to monitor and to learn. With four developers, a relational database does all five very well. Having several types (*polyglot*) must be earned.
#
# **How to detect it?** Two services writing to the same table; JSON documents read in full for a single field; joins redone by hand in the code.
#
# ## 8. Engineering practices: can we release this?
#
# An architecture assumes ways of working. Microservices assume that everything is automated: machines, tests, releases. Let us count the hours.

# %%
n = np.arange(1, 41)
manual, automated = c26.release_hours(n)
fig, ax = plt.subplots(figsize=(8.8, 4.1))
ax.plot(n, manual, color=RED)
ax.plot(n, automated, color=GREEN)
ax.axhline(140, color=INK2, ls="--", lw=1.2)
ax.text(39.5, 148, t("c26_pr_person"), ha="right", fontsize=9, color=INK2)
ax.text(23.5, 300, t("c26_pr_manual"), color=RED, ha="right")
ax.text(39.5, 68, t("c26_pr_auto"), color=GREEN, ha="right")
ax.set(xlabel=t("c26_pr_x"), ylabel=t("c26_pr_y"), ylim=(0, 490), xlim=(0, 40.5))
title(ax, t("c26_pr_title"), t("c26_pr_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** With three services, releasing by hand costs slightly *less* (36 hours against 41). From four on, automation wins; at twelve, one person would do nothing but release; at forty, more than three would be needed. The misalignment does not show in the first month. It arrives with the twelfth
# service.
#
# Two useful distinctions from the book. A **process** (Scrum, meetings, roles) is not an **engineering practice** (automated tests, continuous integration and delivery): it is mostly the latter that must match the architecture. And **agility** is composite: maintainability, testability, deployability. Each can be
# measured, so the misalignment can be detected:
#
# | We aim at | We measure | Warning sign |
# |---|---|---|
# | Deployability | time between integration and production | more than a day |
# | Testability | duration and stability of the tests | people rerun them "just to see" |
# | Maintainability | cycles, files touched per change | the curve goes up |
#
# > **Key takeaway.** A diagram protects nothing. Tell the team *which goal* the decision serves, write the constraints down with their reason, and check them with tests. Measure the memory, the delay of the machines, the distance between services. Choose the database according to the shape and use of the data. And do
# > not adopt a style that you cannot release.
#
# **Next:** [lecture 2, teams, enterprise, business and AI](26_lecture_2_organisation_and_business.ipynb).
