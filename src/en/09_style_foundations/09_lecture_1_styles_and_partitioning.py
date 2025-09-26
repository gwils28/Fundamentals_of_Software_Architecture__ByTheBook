# %% [markdown]
# # Chapter 9 - Lecture 1: styles, mud and partitioning
#
# [Version française](../../fr/09_style_foundations/09_lecture_1_styles_and_partitioning.ipynb)
#
# Chapters 10 to 18 each present an architecture style. Before comparing them, we need common ground. What exactly does
# "style" mean? What happens when nobody chooses one? And which question comes first? This lecture answers, with two
# experiments.
#
# Outline:
# 1. Style or pattern?
# 2. The absence of style: the big ball of mud
# 3. Separating the machines: client, server, tiers
# 4. Sorting the code: technical or domain partitioning
# 5. Conway's law
# 6. Four types of teams
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 9. The text, figures,
# data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch09_foundations as c9
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, suptitle, GREEN, BLUE, RED, NEUTRAL
set_style()

# %% [markdown]
# ## 1. Style or pattern?
#
# **The problem.** "We do microservices with CQRS and a circuit breaker." Three learned words, but two different levels.
# Mixing them up leads people to believe that a good pattern replaces a good architecture.
#
# **The intuition.** In music, *bebop* is a style: it announces a tempo, a line-up, a way of improvising. The *chromatic
# run* is a device placed at a precise spot, and found in several styles.
#
# **The definition.** An **architecture style** describes the shape of the whole. Its name sums up five choices at once.

# %%
d = Diagram(12.6, 5.4, title=t("c9_facets_title"), subtitle=t("c9_facets_sub"))
d.box(6.0, 4.9, t("style_modular_monolith"), w=4.2, h=0.6, kind="primary", bold=True)
d.box(10.4, 4.9, t("style_microservices"), w=4.0, h=0.6, kind="blue", bold=True)
for i, facet in enumerate(["topology", "physical", "deploy", "talk", "data"]):
    y = 4.05 - 0.82 * i
    d.box(1.9, y, t("c9_f_" + facet), w=3.4, h=0.62, kind="neutral", bold=True)
    d.box(6.0, y, t("c9_m_" + facet), w=4.2, h=0.62, kind="primary")
    d.box(10.4, y, t("c9_s_" + facet), w=4.0, h=0.62, kind="blue")
d.show()

# %% [markdown]
# This is why style names are precious: two words are enough to evoke a whole set of choices, with their known strengths
# and weaknesses.
#
# A **pattern**, on the other hand, is a proven solution to **a precise problem in a precise context**. It is used inside
# a style, and the same pattern serves in several styles.

# %%
fig, axes = plt.subplots(1, 2, figsize=(12.6, 4.6))
d = Diagram(6.6, 4.4, title=t("c9_zoom_style"), ax=axes[0])
site = d.box(3.3, 3.85, t("user_interface"), w=2.0, h=0.6)
services = [d.box(1.1 + 2.2 * i, 2.3, t("c9_" + k), w=1.7, h=0.75, kind="primary") for i, k in enumerate(["venues", "sales", "access"])]
base = d.db(1.7, 0.65, t("database"), w=2.6)
bank = d.box(5.2, 0.65, t("c9_bank"), w=1.7, h=0.7, kind="neutral")
for s in services:
    d.arrow(site, s, src="bottom", dst="top")
for s in services[:2]:
    d.arrow(s, base, src="bottom", dst="top")
d.arrow(services[1], bank, src="bottom", dst="top", color=RED, lw=2.4)
d.check()
d = Diagram(6.6, 4.4, title=t("c9_zoom_pattern"), ax=axes[1])
sales = d.box(1.1, 2.3, t("c9_sales"), w=1.7, h=0.75, kind="primary")
breaker = d.box(3.4, 2.3, t("c9_breaker"), w=1.7, h=0.9, kind="accent", bold=True)
bank = d.box(5.6, 2.3, t("c9_bank"), w=1.5, h=0.75, kind="neutral")
back = d.box(3.4, 0.6, t("c9_fallback"), w=2.7, h=0.9, kind="ghost", fontsize=9)
d.arrow(sales, breaker, color=RED, lw=2.4)
d.arrow(breaker, bank, color=RED, lw=2.4)
d.arrow(breaker, back, ls=":")
d.check()
suptitle(fig, t("c9_zoom_title"), t("c9_zoom_sub"), y=1.06)
fig.tight_layout()
plt.show()

# %% [markdown]
# A circuit breaker cuts the calls to a bank that is down, so as not to wait every time. It improves **one arrow**. It
# says nothing about how Backbeat is divided.
#
# | | Style | Pattern |
# |---|---|---|
# | Scope | the whole system | a local problem |
# | Answers | "what does the whole look like?" | "how do we solve *this*?" |
# | How many to use? | one main style, sometimes a combination (chapter 19) | as many as there are problems |
# | Changing your mind costs | months | days |
# | Examples | layered, microservices | circuit breaker, saga, CQRS (chapter 20) |
#
# **The limit of this distinction.** It is not watertight. Layers are a style when they organise the whole system, and a
# pattern when they organise the inside of a service. Always ask: *at which scale?*
#
# **Where do styles come from?** Nobody decrees them. An architect combines new tools to fix a nagging problem, others
# imitate, and the usage ends up with a name. The name is therefore a **label**, not an order: "microservices" does not
# oblige you to make the smallest possible services.
#
# ## 2. The absence of style: the big ball of mud
#
# What if nobody chooses? You still get an architecture: the **big ball of mud**. The name comes from a paper by Brian
# Foote and Joseph Yoder, in 1997. Everything depends on everything, and nobody dares to change anything.
#
# Nobody builds it on purpose. Let us watch it grow. Sixty classes, in six modules. At each step, a developer adds a
# dependency between two classes. In the first world, they take the first useful class, wherever it is. In the second,
# the team follows **two rules**: modules may only be crossed in one direction, and only through the **front door** of
# the target module (its first class).

# %%
fig, axes = plt.subplots(1, 2, figsize=(11.5, 6.4))
for ax, disciplined, name in [(axes[0], False, "c9_mud_left"), (axes[1], True, "c9_mud_right")]:
    code = c9.code_graph(c9.grow_code(150, np.random.default_rng(3), disciplined))
    c9.draw_circle(ax, code)
    title(ax, t(name))
    print(t("c9_mud_print", case=t(name), n=code.number_of_edges(), x=fmt(c9.mean_impact(code), 0, pct=True)))
suptitle(fig, t("c9_mud_title"), t("c9_mud_sub"))
fig.tight_layout(rect=(0, 0, 1, 0.92))
plt.show()

# %% [markdown]
# **Reading.** Both drawings contain **the same number of lines**. On the left, they go everywhere. On the right, most
# stay within their module, and the others converge on a few front doors. The effect on daily work is huge: on the left,
# a change may reach almost every class.
#
# But how does one get there without noticing? Let us plot the same measure over time.

# %%
sizes = np.arange(0, 181, 10)
fig, ax = plt.subplots(figsize=(9.5, 4.6))
for disciplined, color, name, spot in [(False, RED, "c9_mud_left", (134, 86)), (True, GREEN, "c9_mud_right", (150, 25))]:
    ax.plot(sizes, 100 * c9.impact_curve(sizes, disciplined), color=color, marker="o", ms=4)
    ax.text(*spot, t(name), color=color, fontsize=10, ha="right" if not disciplined else "left")
ax.axvline(60, color=NEUTRAL[400], ls=":", lw=1.5)
ax.text(58, 70, t("c9_curve_one"), ha="right", fontsize=9)
ax.set_ylim(0, 100)
ax.set_xlabel(t("c9_curve_x"))
ax.set_ylabel("%")
title(ax, t("c9_curve_title"), t("c9_curve_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** For the first few dozen dependencies, the two curves overlap. Nothing raises an alarm. Then, a little
# after one dependency per class, the curve without a rule **takes off**: less than 10% at 60 dependencies, 49% at 100,
# 84% at 150. This is a **threshold** phenomenon, well known in random networks: small separate groups suddenly merge
# into a single one.
#
# With the rules, the effect is not zero: the green curve rises too, to 34% for 150 dependencies. Rules do not remove
# coupling, they **slow it down** and make it predictable.
#
# Two lessons:
# - when the mud becomes visible, it is already late. Automatic checks are needed **before** (chapter 6);
# - the number of dependencies matters less than their **organisation**.
#
# *What the model ignores*: a real developer does not add links at random, and reaching a class does not mean breaking
# it. The percentage is a risk, not a number of failures.
#
# **Is it always a mistake?** For a throwaway prototype or a one-week script, mud is rational: nobody tidies up a tent.
# The danger begins when the prototype survives.
#
# ## 3. Separating the machines: client, server, tiers
#
# In the very beginning, a program and its machine were one: this is the **unitary** architecture. It still exists in a
# watch or a sensor. Elsewhere, separation came quickly. The story boils down to one repeated question: **where should
# the cut be?**

# %%
d = Diagram(13, 5.4, title=t("c9_tiers_title"), subtitle=t("c9_tiers_sub"), scale=0.92)
parts = [("ui", "primary"), ("logic", "accent"), ("store", "blue")]
frames = [[(0, 1, 2)], [(0, 1), (2,)], [(0,), (1, 2)], [(0,), (1,), (2,)]]
ys = [4.05, 2.65, 1.2]
for col, groups in enumerate(frames):
    x = 1.75 + 3.17 * col
    d.text(x, 5.15, t(f"c9_tier_{col}"), fontsize=11, fontweight="bold")
    zones = []
    for g in groups:
        top, low = ys[g[0]] + 0.5, ys[g[-1]] - 0.5
        zones.append(d.zone(x, (top + low) / 2, 2.6, top - low, kind="ghost"))
        for k in g:
            d.box(x, ys[k], t("c9_" + parts[k][0]), w=1.9, h=0.65, kind=parts[k][1])
    for a, z in zip(zones, zones[1:]):
        d.arrow(a, z, src="bottom", dst="top", style="<|-|>")
d.show()

# %% [markdown]
# - **Desktop and database**: an application installed on the workstation, a database on a server. Rich screens, but
#   every workstation must be updated.
# - **Browser and server**: nothing to install any more. This is the case of Backbeat's site. Single-page JavaScript
#   applications later brought part of the business logic back into the browser, like a return towards the previous
#   column.
# - **Three tiers**: an application server between the screens and the data, very fashionable in the late 1990s.
#
# Each cut brings a freedom (evolving or strengthening one part without the other) and a cost (the network, whose traps
# are detailed in [lecture 2](09_lecture_2_distributed_fallacies.ipynb)). Richards and Ford tell of an unexpected
# consequence: Java built object *serialization* in very early, for those famous three tiers. The fashion has passed,
# the mechanism has stayed, and it still hampers the evolution of the language. **A fashionable architecture leaves
# traces long after it is gone.**
#
# ## 4. Sorting the code: technical or domain partitioning
#
# Here is the first true question of structure: **what do you read at the first level of the folders?**
#
# - **Technical partitioning**: the drawers bear the names of techniques. Presentation, business, persistence.
# - **Domain partitioning**: the drawers bear the names of activities. Catalogue, orders, payments, tickets.
#
# The code is the same. Only the sorting changes.

# %%
fig, axes = plt.subplots(1, 2, figsize=(13, 5))
d = Diagram(7, 4.9, title=t("c9_grid_tech"), ax=axes[0])
for i, layer in enumerate(c9.LAYERS):
    y = 4.0 - 1.55 * i
    d.zone(3.5, y, 6.8, 1.4, t("c9_l_" + layer), kind="blue", ls="-")
    for j, dom in enumerate(c9.DOMAINS):
        d.box(1.0 + 1.67 * j, y - 0.15, t("bb_" + dom), w=1.5, h=0.65, kind="accent" if dom == "orders" else "neutral", fontsize=9)
d.check()
d = Diagram(7, 4.9, title=t("c9_grid_dom"), ax=axes[1])
for j, dom in enumerate(c9.DOMAINS):
    x = 0.95 + 1.7 * j
    d.zone(x, 2.45, 1.58, 4.5, t("bb_" + dom), kind="primary", ls="-")
    for i, part in enumerate("pbd"):
        d.box(x, 3.55 - 1.2 * i, t("c9_l_" + part), w=1.3, h=0.7, kind="accent" if dom == "orders" else "neutral", fontsize=9)
d.check()
suptitle(fig, t("c9_grid_title"), t("c9_grid_sub"), y=1.05)
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** On the left, an ordinary business request crosses **three drawers**. If a team owns each drawer, a student
# price takes three teams. On the right, everything is in one place. But reverse the request: "replace the database". On
# the left, one drawer; on the right, all four.
#
# The right answer therefore depends on the **nature of the changes**. Let us measure. We simulate requests: some concern
# one domain and touch most of its layers, others are purely technical and touch most of the domains. How many drawers
# must be opened on average?

# %%
shares = np.linspace(0, 1, 21)
result = np.array([c9.partitions_touched(s, np.random.default_rng(0)) for s in shares])
flip = shares[np.argmax(result[:, 0] > result[:, 1])]
fig, ax = plt.subplots(figsize=(9, 4.4))
ax.plot(100 * shares, result[:, 0], color=GREEN)
ax.plot(100 * shares, result[:, 1], color=BLUE)
ax.text(78, 2.95, t("c9_part_dom"), color=GREEN, ha="right", fontsize=10)
ax.text(78, 1.12, t("c9_part_tech"), color=BLUE, ha="right", fontsize=10)
ax.axvline(100 * flip, color=NEUTRAL[400], ls=":", lw=1.5)
ax.set_ylim(0.8, 3.4)
ax.set_xlabel(t("c9_part_x"))
title(ax, t("c9_part_title"), t("c9_part_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** On the left of the chart, everything comes from the business: domain partitioning opens 1 drawer,
# technical partitioning 2.4 on average. On the right, everything is technical: 3.2 against 1. The curves cross at about
# **40% of technical changes**.
#
# Where does your project stand? Sort the last fifty requests to find out. In most business software, the business
# dominates. This explains why domain partitioning has gained ground, in monoliths as well as in microservices. *What
# the model ignores*: the size of the drawers, and the fact that a technical request is often longer, but easier to plan.
#
# | | Technical | Domain |
# |---|---|---|
# | Quick to find | all the code of one type | all the code of one activity |
# | A business request | crosses the layers | stays in one domain |
# | A technical request | stays in one layer | crosses the domains |
# | Teams | by speciality | cross-functional |
# | Moving to services | hard: the data is entangled | easier: the boundaries exist |
# | Own risk | domains smeared everywhere | duplicated technical code |
# | Styles | layered, pipeline, event-driven | modular monolith, service-based, microservices |
#
# **Both can be nested.** On the right of the figure, each domain contains its own layers. The question is only about the
# **first level**, the one that shapes all the rest.
#
# ## 5. Conway's law
#
# In 1968, Melvin Conway published an observation that became famous: an organisation that designs a system produces a
# copy of its own communication structure. In other words: **show me your teams, and I will draw your software.**

# %%
fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
for ax, name, teams, parts, note, kind in [
        (axes[0], "c9_conway_l", ["web", "back", "dba"], ["l_presentation", "l_business", "l_persistence"], "c9_conway_note_l", "blue"),
        (axes[1], "c9_conway_r", ["venues", "sales", "access"], ["venues", "sales", "access"], "c9_conway_note_r", "primary")]:
    d = Diagram(7, 4.6, title=t(name), ax=ax)
    boxes = []
    for i, (team, part) in enumerate(zip(teams, parts)):
        x = 1.2 + 2.3 * i
        who = d.person(x, 3.75, t("c9_team_" + team), kind=kind)
        box = d.box(x, 1.75, t("c9_" + part), w=1.75, h=0.9, kind=kind, bold=True)
        d.arrow((x, 2.95), box)
        boxes.append(box)
    for a, z in zip(boxes, boxes[1:]):
        d.arrow(a, z, color=RED if kind == "blue" else None, lw=2.6 if kind == "blue" else 1.0, style="<|-|>" if kind == "blue" else "-|>")
    d.note(3.5, 0.55, t(note), fontsize=9.5)
    d.check()
suptitle(fig, t("c9_conway_title"), t("c9_conway_sub"), y=1.05)
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** On the left, three specialised teams naturally build three layers, and each request becomes a negotiation
# between them. On the right, three teams by activity build three domains. Exchanges remain, but an ordinary request
# stays within one team.
#
# The consequence is practical: **an architecture drawn against the organisation is lost in advance**. Some companies
# therefore use the law the other way round: they first form the teams that will naturally produce the desired
# architecture. This is the **inverse Conway maneuver**. Its cost is human: people are not moved around like boxes, and
# a failed reorganisation does more damage than a bad diagram.
#
# ## 6. Four types of teams
#
# Matthew Skelton and Manuel Pais extended this idea in "Team Topologies". They propose four types of teams. Each style
# chapter will say how these teams fit in.

# %%
d = Diagram(13, 6.3, title=t("c9_topo_title"), subtitle=t("c9_topo_sub"), scale=0.92)
d.zone(4.75, 3.95, 9.1, 4.2, t("c9_topo_stream"), kind="primary", fontsize=10)
streams = [d.box(4.75, 5.15 - 1.2 * i, t(f"c9_topo_s{i}"), w=8.3, h=0.8, kind="primary", fontsize=11) for i in range(3)]
enabling = d.box(11.4, 5.05, t("c9_topo_enab"), w=2.9, h=1.5, kind="accent")
expert = d.box(11.4, 2.75, t("c9_topo_comp"), w=2.9, h=1.5, kind="plum")
platform = d.box(6.4, 0.6, t("c9_topo_plat"), w=12.4, h=0.9, kind="blue", fontsize=11)
d.arrow(enabling, streams[0], ls="--", src="left", dst="right")
d.arrow(expert, streams[2], src="left", dst="right")
for x in (2.5, 4.75, 7.0):
    d.arrow((x, 1.05), (x, 1.85), color=BLUE)
d.show()

# %% [markdown]
# | Type of team | Its mission | At Backbeat | The trap |
# |---|---|---|---|
# | Stream-aligned | deliver one activity end to end | Sales, Access, Venues | giving it too many subjects at once |
# | Enabling | pass on a skill, then leave | load testing before the summer | becoming indispensable |
# | Complicated subsystem | master a part that requires experts | drawing and computing seat maps | creating one for every hard topic |
# | Platform | offer self-service internal services | deployment, monitoring, databases | imposing instead of serving |
#
# The common idea is **cognitive load**: a team can only master a limited number of things. The last three types exist
# to take some of it off the shoulders of the first.
#
# **The limits.** The model assumes enough people. At the "Club" stage, Backbeat has four developers: they form a single
# team aligned on everything. Talking about a platform at that point would be a distraction.
#
# > **Key takeaway.** A style describes the shape of the whole system in five facets; a pattern solves a local problem.
# > Without a style or checks, mud sets in all at once, long after the first easy wins. The first structural choice is
# > partitioning: technical if the changes are mostly technical, by domain otherwise. And the organisation of the teams
# > weighs as much as the code.
#
# **Next:** [lecture 2, the illusions of distributed computing](09_lecture_2_distributed_fallacies.ipynb).
