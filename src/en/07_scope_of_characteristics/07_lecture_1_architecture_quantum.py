# %% [markdown]
# # Chapter 7 - Lecture 1: the architecture quantum
#
# [Version française](../../fr/07_scope_of_characteristics/07_lecture_1_architecture_quantum.ipynb)
#
# So far we have talked about the characteristics "of the system", as if it were all of one piece. Yet payment and catalogue
# have almost nothing in common. This lecture introduces the notion that tells **over which perimeter** a characteristic
# applies, then turns it into a calculation that the computer can carry out for us.
#
# Outline:
# 1. One set of characteristics? Really?
# 2. The architecture quantum
# 3. What glues the pieces together: couplings
# 4. Computing quanta with a graph
# 5. When a call welds two quanta
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 7. The text,
# figures, data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch07_scope as c7
from archkit.plotting import set_style, title, suptitle, GREEN, AMBER, RED, INK, SEQ, BG
set_style()

# %% [markdown]
# ## 1. One set of characteristics? Really?
#
# Let us take Backbeat's nine modules and ask, for each, what it **really** needs.

# %%
m = c7.need_matrix()
fig, ax = plt.subplots(figsize=(9, 4.9))
ax.imshow(m, cmap=SEQ, vmin=0, vmax=4, aspect="auto")
for (i, j), v in np.ndenumerate(m):
    ax.text(j, i, v, ha="center", va="center", color=BG if v == 3 else INK)
ax.set_xticks(range(m.shape[1]), [c7.cname(c) for c in c7.NEED_CHARS], rotation=30, ha="right")
ax.set_yticks(range(len(m)), [c7.part(p) for p in c7.NEEDS])
ax.tick_params(length=0)
ax.grid(False)
ax.spines[:].set_visible(False)
title(ax, t("c7_need_title"), t("c7_need_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** The catalogue must be elastic and fast; a mistake on a poster is no tragedy. Settlements may take all night, but
# every cent must be right and traceable. Demanding "the maximum everywhere" would mean building reports like a trading floor.
# Demanding "the average everywhere" would disappoint everyone.
#
# Perhaps writing each module with care is enough? Let us try. The team makes the sales code perfectly extensible: just add
# machines. But all modules share the same database, which tops out at 400 requests per second.

# %%
machines = np.arange(1, 21)
fig, ax = plt.subplots(figsize=(9, 4.3))
for cap, color, key in ((400, RED, "c7_cap_one"), (900, GREEN, "c7_cap_two")):
    ax.plot(machines, np.minimum(50 * machines, cap), color=color, marker="o", ms=4, label=t(key, v=cap))
ax.axhline(600, color=INK, lw=1.2, ls="--", label=t("c7_cap_need"))
ax.set_xticks(range(0, 21, 4))
ax.set_ylim(0, 1000)
ax.set_xlabel(t("c7_cap_x"))
ax.set_ylabel(t("c7_cap_y"))
ax.legend(loc="upper left")
title(ax, t("c7_cap_title"), t("c7_cap_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# From 8 machines on, adding code no longer helps. **A characteristic is only worth what its weakest support is worth.** The
# measures of chapter 6 (complexity, layers, cycles) could not see this: they read the code and stop at the door of the
# database. (The model is ideal: in reality the curve bends before the ceiling.)
#
# So we need a unit larger than the component, which includes **everything a function needs in order to work**.
#
# ## 2. The architecture quantum
#
# In physics, a quantum is the smallest possible amount of something. Richards and Ford borrow the word (plural: *quanta*): an
# **architecture quantum** is the smallest part of the system that runs independently. It is the perimeter over which one set of
# characteristics makes sense.

# %%
c7.draw_quantum()

# %% [markdown]
# The four properties, with their practical test:
#
# | Property | Question to ask |
# |---|---|
# | 1. **Independent deployment** | can I release it on a Tuesday without warning the other teams? |
# | 2. **High functional cohesion** | does its purpose fit in one business sentence? |
# | 3. **Low static coupling with the outside** | if the neighbour changes its database or library, can I relax? |
# | 4. **No answer to wait for from another quantum** | if the neighbour is slow, do I stay fast? |
#
# The fourth needs a clarification. The book's definition mentions synchronous communication because that is *what* binds quanta
# together at run time: two quanta may call each other, but for as long as the call lasts, they share their fate. We draw a
# simple rule from it here: **a synchronous call that is necessary for the answer welds both sides**.
#
# > **Intuition.** A quantum is like a food truck: kitchen, till and stock are on board. A restaurant in a shopping centre has its
# > own menu and its own cooks, but if the building cuts off the water, all the restaurants close together. They form a single
# > quantum, even with ten signs.
#
# **Cohesion** has a well-known model: Eric Evans's *bounded context* (*Domain-Driven Design*). In a large company, the word
# "customer" does not mean the same at the ticket office and in accounting. Rather than one universal `Customer` class on which
# everyone depends, each domain keeps its own, and we translate at the borders. A bounded context is an excellent candidate to
# become a quantum.
#
# ## 3. What glues the pieces together: couplings
#
# "Two things are coupled if changing one may break the other." Four words help us see clearly.
#
# - **Semantic coupling**: it comes from the *business*. An order is bound to mention seats and money. No architecture removes it.
# - **Implementation coupling**: it comes from *our choices*. Same database, same library, direct call. This is the one we can work
#   on.
#
# The second one is itself divided in two:

# %%
c7.draw_couplings()

# %% [markdown]
# - **Static coupling**: the wiring. What a part needs *in order to exist and start*: a database, a library, a configuration file.
#   On the left, Catalogue and Orders never call each other, and yet a change of address in the library affects both.
# - **Dynamic coupling**: the conversation. It appears when one part calls another *at run time*, and disappears afterwards.
#
# | | Static | Dynamic |
# |---|---|---|
# | When does it exist? | always | for the duration of an exchange |
# | How can we see it? | by reading code and configuration | by observing traffic (traces) |
# | What it passes on | **changes** ("we are renaming a field") | **failures and slowness** |
# | How to reduce it? | separate, duplicate, translate at the border | use messages, keep a local copy |
#
# **Tight coupling is not a synonym for bad.** Inside a quantum it is normal, even desirable: the pieces work towards the same
# purpose. The book's rule: the wider the scope, the looser the coupling should be. Renaming a field shared by three functions of a
# file takes a minute; by three companies, a year.
#
# ## 4. Computing quanta with a graph
#
# The quantum then becomes a graph problem. Each part (page, service, database, library) is a point; each static coupling is a line.
# **A quantum is a group of points connected to one another**, step by step. The algorithm takes a few lines: at the start everyone
# is alone; for each line, we merge the two groups.

# %%
def quanta(parts, links):
    """Connected groups of parts (union-find)."""
    leader = {p: p for p in parts}

    def find(p):
        while leader[p] != p:
            p = leader[p]
        return p

    for a, b in links:
        leader[find(a)] = find(b)
    return len({find(p) for p in parts})


systems = c7.topologies()
fig, axes = plt.subplots(2, 2, figsize=(13.5, 10.2))
for ax, (name, system) in zip(axes.flat, systems.items()):
    assert quanta(system.parts, system.static) == len(system.quanta())
    c7.draw_system(system, ax, t(f"c7_top_{name}"))
suptitle(fig, t("c7_top_title"))
fig.tight_layout(rect=(0, 0, 1, 0.97), h_pad=3.5)
plt.show()

# %% [markdown]
# **Reading.** Three of the four drawings have **a single** quantum.
#
# - **Monolith**: obvious, everything ships together.
# - **5 services, one database**: splitting the code was not enough. The database is a common point: a schema change or a saturated
#   database affects all five. This style remains very useful ([chapter 14](../14_service_based/README.md)), as long as we do not
#   credit it with an independence it does not have.
# - **5 databases, one interface**: more surprising. If all the pages form a single application, shipped as a block and unable to live
#   without the services, it is what connects them.
# - **Everything is separate**: five quanta. Each domain owns its pages (people speak of *micro-frontends*), its code and its data.
#
# What should count as a "common point"? The same host? The same network? Taken literally, every system would then have one quantum.
# In practice we count what **can change or saturate because of a neighbour**: database, business library, interface, and we *write
# down* what we left out. The calculation is exact; the list of lines is a judgement.
#
# The number of quanta collapses quickly. Take eight independent services and add the kinds of sharing that every company ends up
# accepting.

# %%
steps = c7.merging_steps()
fig, ax = plt.subplots(figsize=(10, 4.2))
values = [n for _, n in steps]
ax.bar(range(len(steps)), values, width=0.62, color=[GREEN] + [AMBER] * (len(steps) - 1))
for i, v in enumerate(values):
    ax.text(i, v + 0.15, v, ha="center", fontweight="bold")
ax.set_xticks(range(len(steps)), [t(f"c7_mer_{name or 'none'}") for name, _ in steps])
ax.set_ylim(0, 9)
ax.set_ylabel(t("c7_mer_y"))
ax.grid(axis="x", visible=False)
title(ax, t("c7_mer_title"), t("c7_mer_sub"))
fig.tight_layout()
plt.show()
for name, users in c7.SHARED.items():
    print(f"{t('c7_x_' + name):<24}", ", ".join(c7.part(u) for u in users))

# %% [markdown]
# **Reading.** The common website and the main database bring the number of quanta down from 8 to 3. A mere **rate file**, shared by two
# services, is then enough to weld the last two groups. The last row changes nothing: everything was already connected. These kinds of
# sharing were often decided separately, each for a good reason ("avoid duplication"). Exercise B4 looks for the one to cut first.
#
# ## 5. When a call welds two quanta
#
# Back to the fully separate system. During a purchase, Orders asks the Catalogue for a page and Payments for a charge, and **waits** for
# the answers. Tickets and settlement are told by message.

# %%
system = c7.split_with_calls()
fig, axes = plt.subplots(2, 1, figsize=(11.5, 9))
c7.draw_system(system, axes[0], t("c7_call_t0"), count_calls=False)
c7.draw_system(system, axes[1], t("c7_call_t1"))
fig.tight_layout(h_pad=2.5)
plt.show()

# %% [markdown]
# **Reading.** *(Solid red arrow: synchronous call. Dashes: message.)* The wiring promised five quanta; during a purchase there are only
# **three**. The green group can be neither more available nor faster than its weakest link. If each of the three services answers 99.5% of
# the time, the whole falls to $0.995^3 \approx 98.5\%$: from fifty minutes of downtime in a 168-hour week, we go to two and a half hours.
#
# The two couplings therefore keep answering each other: we separate the databases (less static), and then have to call each other to get
# the data (more dynamic). **We do not remove coupling, we choose where it lives.**
#
# | | Advantages | Limits |
# |---|---|---|
# | Reasoning in quanta | includes data and interface, can be computed, links needs and structure | the list of links is a judgement |
# | Counting services | immediate | confuses splitting the code with independence |
# | Code measures (chapter 6) | precise, automatic | blind to the database and the network |
#
# **When to do without?** An internal application, one team, one set of needs: there is one quantum, and that is just fine.
#
# **Perspectives.** Tracing tools rebuild the graph of real calls, and infrastructure configuration describes the wiring: the number of
# quanta can become a fitness function, which fails the day someone connects two domains by accident.
#
# > **Key takeaway.** The quantum is the smallest part of the system that works on its own, with its pages, its code and its data. It is the
# > perimeter of characteristics. Any common point (database, library, interface) joins two parts into a single quantum, and a call whose
# > answer we wait for does the same for the time of an exchange. Counting services says nothing; following the links says everything.
#
# **Next:** [lecture 2, from quanta to the choice of a style](07_lecture_2_from_quanta_to_style.ipynb).
