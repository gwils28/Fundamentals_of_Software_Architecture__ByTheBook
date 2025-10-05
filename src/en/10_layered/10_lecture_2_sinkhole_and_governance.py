# %% [markdown]
# # Chapter 10 - Lecture 2: sinkholes, deployment and governance
#
# [Version française](../../fr/10_layered/10_lecture_2_sinkhole_and_governance.ipynb)
#
# Lecture 1 showed what layers protect. This one looks at what they cost: floors crossed for nothing, deployment as a
# single block, slow restarts. It also shows their great hidden strength: this is the easiest style to **check
# automatically**.
#
# Outline:
# 1. The sinkhole: requests that cross everything for nothing
# 2. Four logical layers, how many machines?
# 3. Data and cloud
# 4. The risks of a single block
# 5. Governing: an access rule checked by code
# 6. Teams
# 7. The style's scorecard, and when to choose it
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 10. The text, figures,
# data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch10_layered as c10
from archkit import styles
from archkit.diagrams import Sequence
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, PLUM, RED, INK2
set_style()

# %% [markdown]
# ## 1. The sinkhole: requests that cross everything for nothing
#
# A page shows a customer's name. What do the layers do?

# %%
s = Sequence([t("c10_l_presentation"), t("c10_l_business"), t("c10_l_persistence"), t("database")],
             title=t("c10_hole_title"), subtitle=t("c10_hole_sub"), width=11,
             kinds=["blue", "primary", "accent", "teal"])
s.call(0, 1, t("c10_hole_q")).work(1, t("c10_hole_nothing"), kind="ghost").call(1, 2, t("c10_hole_q"))
s.call(2, 3, "SELECT ...").reply(3, 2, t("c10_hole_r")).reply(2, 1, t("c10_hole_r"))
s.work(1, t("c10_hole_nothing"), kind="ghost").reply(1, 0, t("c10_hole_r"))
s.show()

# %% [markdown]
# The business layer receives a request and passes it on unchanged. This is the **architecture sinkhole** antipattern: the
# request falls through the floors without any of them calculating, checking or transforming anything. We write and test
# code that does nothing, and create objects in order to copy them.
#
# Every layered application has some. The right question is not "do we have any?" but "**what share of our requests?**".
# The book suggests a yardstick: 20% of hand-over requests is acceptable; 80% is a sign that this style does not suit the
# problem.
#
# Let us measure. A small program reads the code of the business layer and spots the functions whose whole body is "call
# another function with the same arguments". We then cross the result with the request log.

# %%
c10.draw_audit()
functions, requests = c10.sinkhole_share(c10.BUSINESS_SOURCE, c10.TRAFFIC)
print(t("c10_audit_print", f=fmt(functions, 0, pct=True), r=fmt(requests, 1, pct=True)))

# %% [markdown]
# **Reading the figure.** Reading the code, we count 5 empty functions out of 11, or 45%. Counting requests, we climb to
# 65.5%: the two most visited pages are hand-overs. **The two measurements do not say the same thing, and the one on
# requests is the one that counts.**
#
# Backbeat sits between the two marks, rather on the wrong side. What should be done? A closer look: all the hand-overs are
# **reads**. The purchase, for its part, is full of rules. Several answers are possible.
#
# | Answer | Gain | Price |
# |---|---|---|
# | Do nothing | no rule to change | some useless code |
# | Open the business layer for a few stable reads | shorter path | isolation lost for these reads (lecture 1) |
# | Cache these pages | most requests no longer go down | slightly old data |
# | Separate reads and writes into two paths | each path gets the shape it needs | two models to maintain |
# | Change style | fits the real problem | a rewrite |
#
# At five requests per second, the first answer is perfectly defensible. The sinkhole is a **signal**, not an offence.
#
# ## 2. Four logical layers, how many machines?
#
# A layer is a **logical** notion: a way of sorting code. Installing it on machines is a separate, **physical** decision.
# Three variants are common.

# %%
c10.draw_variants()

# %% [markdown]
# **Reading the figure.** Grey frames are deployed units; red arrows cross the network.
#
# - **Classic**: one application, a database beside it. This is Backbeat's choice, and the most frequent one.
# - **Separate presentation**: the pages live in their own unit. They can be released without touching the rules, or placed
#   in an exposed network zone. In return, each call to the business layer crosses the network.
# - **All in one**: the database is embedded. Perfect for a mobile application, a tool shipped to customers, or the
#   ticket-checking terminal at a venue's door, which must work without a connection.
#
# How much does a red arrow cost? Let us compare a page that makes more or fewer calls to the business layer. Travel times
# chosen for the example: 0.01 ms within a process, 0.5 ms within one data centre, 20 ms between a company site and the
# cloud.

# %%
calls = np.arange(1, 13)
styles_v = {"embedded": GREEN, "classic": BLUE, "split": PLUM, "cloud_front": AMBER, "cloud_app": RED}
fig, ax = plt.subplots(figsize=(9.6, 4.8))
for name, color in styles_v.items():
    y = [c10.page_ms(name, n) for n in calls]
    ax.plot(calls, y, color=color, marker="o", label=t(f"c10_v_{name}"))
ax.set_yscale("log")
ax.set_yticks([50, 100, 200, 500], [fmt(v, 0) for v in (50, 100, 200, 500)])
ax.minorticks_off()
ax.set_xlabel(t("c10_lat_x"))
ax.set_ylabel(t("c10_lat_y"))
ax.legend(loc="upper left", bbox_to_anchor=(1.0, 0.9))
title(ax, t("c10_lat_title"), t("c10_lat_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** The vertical scale is logarithmic: each tick multiplies the time. The three variants installed in
# one place stay together: for 10 calls, 40 ms for all in one, 55 ms for classic, 60 ms with separate presentation. Crossing
# a layer inside one process costs next to nothing.
#
# The two variants that straddle the cloud take off: 255 ms when only presentation has moved, 640 ms when the application
# has, because the many SQL queries then make the long journey. **The most expensive cut is the one that runs through the
# middle of the chattiest conversation.**
#
# ## 3. Data and cloud
#
# **Data.** This style almost always comes with a single database. The persistence layer translates between the objects of
# the code and the tables; it is the usual territory of object-relational mapping tools (ORM). The benefit is real: one
# transaction covers the whole sale, and one query can join orders and concerts. So is the drawback: the whole application
# depends on a single schema.
#
# **Cloud.** The split lends itself to installing layer by layer: a database managed by the provider, a hosting service for
# the application. But only part of the benefit is gained, because the application remains a block. And the previous figure
# gives the rule of caution: move chatty layers **together**.
#
# ## 4. The risks of a single block
#
# Backbeat is a single deployed unit. If the calculation of a report exhausts the memory, it is not only the report that
# goes down: sales do too. And the full restart has to be waited for. The book mentions startup times from two minutes to
# more than a quarter of an hour for large applications.

# %%
minutes = np.linspace(0.5, 15, 60)
fig, ax = plt.subplots(figsize=(8.8, 4.4))
for n, color in ((1, GREEN), (4, BLUE), (12, AMBER)):
    hours = n * 12 * minutes / 60
    ax.plot(minutes, hours, color=color)
    ax.text(15.2, hours[-1], t("c10_down_leg", n=n), color=color, va="center", fontsize=9.5)
ax.axhline(8.76, color=INK2, lw=1, ls="--")
ax.text(0.5, 9.3, fmt(0.999, 1, pct=True), color=INK2, fontsize=9.5)
ax.set_xlim(0, 19)
ax.set_xlabel(t("c10_down_x"))
ax.set_ylabel(t("c10_down_y"))
title(ax, t("c10_down_title"), t("c10_down_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** The calculation is a plain multiplication (crashes × duration), for a single instance. The dashed
# line marks 8.8 hours a year, or 99.9% availability. With four crashes a month, we fall below that standard if a restart
# takes more than 11 minutes; at 2 minutes, we are far from it. **Shortening the restart protects as much as reducing the
# number of incidents.**
#
# A second instance behind a load balancer helps against a failing machine. It helps less against a defect in the code: both
# instances contain the same one.
#
# The other risk is the **release**. Three edited lines force the whole block to be redeployed. As this is heavy, people
# wait and group. Suppose that 2% of changes are harmful, independently of one another.

# %%
n = np.arange(1, 81)
fig, ax = plt.subplots(figsize=(8.6, 4.4))
ax.plot(n, c10.release_risk(n), color=GREEN)
for x, key in ((4, "day"), (20, "week"), (80, "month")):
    y = c10.release_risk(x)
    ax.scatter([x], [y], s=60, color=AMBER, zorder=5)
    ax.annotate(t("c10_risk_" + key, p=fmt(y, 0, pct=True)), (x, y), xytext=(8, -14) if x < 80 else (0, 10),
                textcoords="offset points", ha="left" if x < 80 else "right", fontsize=9.5, color=INK2)
ax.set_ylim(0, 1)
ax.set_xlabel(t("c10_risk_x"))
ax.set_ylabel(t("c10_risk_y"))
title(ax, t("c10_risk_title"), t("c10_risk_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** For a team producing 4 changes per working day, releasing daily gives an 8% risk, weekly 33%,
# monthly 80%. The circle is vicious: releases are scary, so we wait, so they become riskier. Add testing: for three lines,
# nobody happily reruns hours of full verification. This is where the poor marks for deployability and testability come
# from.
#
# A nuance: nothing prevents a small monolith from being released every day. It is **size** that makes the operation heavy,
# not the presence of layers.
#
# ## 5. Governing: an access rule checked by code
#
# Chapter 6 introduced **fitness functions**: tests that check the architecture. For layers, the rule fits in one
# sentence: *go down, without skipping a closed layer*. In Python, ten lines are enough, starting from the `import`
# statements read in the code. Let us apply them to the version with shortcuts.

# %%
code = c10.club_code(shortcuts=True)
c10.draw_access_matrix(code)
violations = c10.check_layers(code)
print(t("c10_viol", n=len(violations)))
for a, b in violations:
    print(t("c10_viol_row", a=a, b=b))

# %% [markdown]
# **Reading the figure.** A row calls, a column is called. The green draws a staircase: each layer may call itself and the
# next one. The red cell holds the six shortcuts, and the list names the files. Placed in the integration pipeline, this
# test rejects a shortcut **on the day it is written**, when fixing it costs ten minutes.
#
# In other languages, libraries offer the same thing: ArchUnit for Java, NetArchTest and ArchUnitNET for .NET. The first
# ones were designed with layers in mind, so that the governance of this style is the best equipped of all.
#
# A limit: the check sees dependencies, not intentions. A price rule written in a page imports nothing forbidden. Exercise
# B3 adds a second check for a related case.
#
# ## 6. Teams
#
# Following the four team types of *Team Topologies* (chapter 9):
#
# | Team type | With layers |
# |---|---|
# | Stream-aligned | fine while the application is small: one team follows the request from top to bottom |
# | Enabling | can try a new display framework in one layer, without disturbing the others |
# | Complicated subsystem | gets a clean access point, for instance persistence for analytics |
# | Platform | many existing tools, but an ever heavier block to keep running |
#
# The book concludes that this style puts up with any organisation. One reservation though, which comes from the "one row,
# one column" figure: if we create one team **per layer**, every business request goes through every team. With four people,
# the question does not arise. With eighteen, it becomes painful.
#
# ## 7. The style's scorecard, and when to choose it

# %%
styles.scorecard("layered", compare="modular_monolith")

# %% [markdown]
# **How to read these ratings.** Filled dots are the layered style, blue circles the modular monolith of chapter 11.
#
# - **Simplicity 5/5, lowest cost**: everyone knows it, nothing to distribute. These ratings drop as the application grows.
# - **Modularity, maintainability, deployability, evolvability 1/5**: the business is smeared, everything ships as a block.
# - **Testability 2/5**: slightly better, because a whole layer can be replaced by a test double.
# - **Responsiveness 3/5**: decent with care (caching, parallel processing), slowed down by the floors to cross.
# - **Scalability, elasticity, fault tolerance 1/5**: a single **quantum** (one unit that deploys and fails as a whole),
#   which can only be enlarged entirely.
#
# | Choose layers if | Look elsewhere if |
# |---|---|
# | small or simple application, tight budget and deadline | large application, several teams |
# | the team is new and knows this model | requests mostly business-driven, and very frequent |
# | the expected changes are technical | very uneven load between functions |
# | you do not know yet which style to aim for, but must start | one part must stay up when another fails |
#
# **Examples.** Operating systems (hardware, kernel, system calls, applications) and network protocols (physical, data link,
# network, transport, application) are layers. A technique can be swapped, such as Wi-Fi in place of cable, without
# rewriting the browser: exactly the case where this style excels.
#
# **Alternatives and perspectives.**
#
# - The **modular monolith** (chapter 11) keeps a single block but sorts it by domain. It is often the next step, and layers
#   can be kept *inside* each module.
# - The **hexagonal architecture**, or "ports and adapters", by Alistair Cockburn, puts the business at the centre. The
#   database becomes a plug like any other, and the business no longer depends on persistence.
# - To keep a way out, the book advises limiting reuse between files and long inheritance chains: these are what make a
#   later split painful.
#
# > **Key takeaway.** Measure the sinkhole as a share of **requests**, not of functions. A layer costs almost nothing, a
# > network trip costs a lot: never cut through the middle of a chatty conversation. A single block fails and ships as a
# > whole. The layer rule can be checked with ten lines of code, and makes an excellent first architecture test. To start
# > small and fast, this style remains a very good choice.
#
# **Next:** [exercises](10_exercises.ipynb), then [chapter 11, the modular monolith](../11_modular_monolith/README.md).
