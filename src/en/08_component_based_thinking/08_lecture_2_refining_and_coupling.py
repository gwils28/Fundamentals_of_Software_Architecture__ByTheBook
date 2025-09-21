# %% [markdown]
# # Chapter 8 - Lecture 2: refining components and controlling their coupling
#
# [Version française](../../fr/08_component_based_thinking/08_lecture_2_refining_and_coupling.ipynb)
#
# [Lecture 1](08_lecture_1_finding_components.ipynb) gave Backbeat a first map of components. It is full of guesses.
# This lecture puts it to the test: we fill the components, review their responsibilities, take the characteristics
# into account, then measure the coupling. Each step has its experiment.
#
# Outline:
# 1. Assigning stories to components
# 2. Reviewing responsibilities: cohesion
# 3. Too big or too fine?
# 4. Checking against the characteristics
# 5. Static coupling
# 6. Temporal coupling
# 7. The Law of Demeter
# 8. Restructuring, again and again
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 8. The text, figures,
# data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import networkx as nx
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from archkit import backbeat, metrics
from archkit import ch08_components as c8
from archkit.diagrams import Diagram, Sequence
from archkit.plotting import set_style, title, suptitle, label_line, GREEN, AMBER, PRIMARY, SECONDARY, NEUTRAL, BG
set_style()

# %% [markdown]
# ## 1. Assigning stories to components
#
# A component without a story is only a label. Take each story and ask: **which folder will this code go to?** Most
# of the time the answer is obvious. "Check that the basket is complete" goes to *Place order*. "Report a ticket that
# has already been scanned" goes to *Check entry*.
#
# What about this one? "As a customer, I want to be told about every step of my order." It concerns the order, the
# payment and the tickets. Should we write the e-mail sending three times?

# %%
fig, axes = plt.subplots(1, 2, figsize=(12, 4.3))
trio = ["place_order", "take_payment", "issue_tickets"]
d = Diagram(6.6, 4.2, title=t("c8_new_before"), ax=axes[0])
for i, k in enumerate(trio):
    box = d.box(1.8, 3.5 - 1.35 * i, t("c8_" + k), w=2.7, kind="primary")
    d.arrow(box, d.box(5.1, 3.5 - 1.35 * i, t("c8_mail_copy"), w=1.7, h=0.6, kind="danger"))
d.check()
d = Diagram(6.6, 4.2, title=t("c8_new_after"), ax=axes[1])
notify = d.box(5.1, 2.15, t("c8_notify").replace(" ", "\n", 1), w=2.1, h=1.1, kind="accent", bold=True)
for i, k in enumerate(trio):
    d.arrow(d.box(1.8, 3.5 - 1.35 * i, t("c8_" + k), w=2.7, kind="primary"), notify, src="right", dst="left")
d.check()
suptitle(fig, t("c8_new_title"), t("c8_new_sub"), y=1.06)
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** On the left, three copies: the day the text of the e-mail changes, somebody must remember all three. On
# the right, the story **created a component**, *Notify customer*. The price is visible too: three new arrows. We
# traded duplication for **coupling**. It is a trade-off, not a gift.
#
# A homeless story is therefore good news: it reveals a missing component. Conversely, a component that receives no
# story after a few weeks is probably useless.
#
# ## 2. Reviewing responsibilities: cohesion
#
# Stories pile up. Here is what *Place order* does at Backbeat after six months. Let us write it in one sentence:
#
# > This component displays the basket and validates it, numbers the order, **but also** charges the card **and**
# > refunds, **as well as** producing the receipt, **in addition** it creates the QR code and the PDF of the ticket,
# > **then** it sends the confirmation **and** the reminders.
#
# The sentence overflows with "and", "as well as", "in addition". This is a simple and effective test: **if you cannot
# state the job of a component in one short sentence, it has several jobs.**
#
# The notion behind this test is **cohesion** (chapter 3): are the tasks of a component related to each other? One way
# to estimate it is to look at the data they share. Link two tasks when they use the same data, and ask an algorithm
# to find the tightest groups.

# %%
graph = c8.shared_data_graph(c8.RESPONSIBILITIES)
groups = c8.natural_split(graph)
palette = [PRIMARY[200], "#C4D5E8", SECONDARY[200], "#E0C3DC"]
colors = [palette[next(i for i, g in enumerate(groups) if n in g)] for n in graph]
fig, ax = plt.subplots(figsize=(10, 6.2))
pos = {"basket": (-2.3, 1.05), "number": (-0.9, 1.6), "validate": (-0.9, 0.5), "charge": (0.9, 1.6),
       "refund": (2.3, 1.05), "receipt": (0.9, 0.5), "qr": (0, 2.6), "pdf": (1.6, 2.6), "mail": (0, -0.5),
       "remind": (1.6, -0.5)}
inner = [(a, b) for a, b in graph.edges if any(a in g and b in g for g in groups)]
c8.draw_graph(ax, graph, pos, colors=colors, sizes=[3600] * len(graph), label=lambda n: t("c8_r_" + n))
nx.draw_networkx_edges(graph, pos, edgelist=inner, ax=ax, edge_color=NEUTRAL[600], width=3, node_size=3600)
title(ax, t("c8_coh_title"), t("c8_coh_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** Four groups appear without being asked for: the **basket** (display, validate, number), the
# **payment** (charge, refund, receipt), the **ticket** (QR code, PDF) and the **message** (confirmation, reminder).
# Thick line: a link inside a group. Thin line: a link between two groups.
#
# These groups match *Place order*, *Take payment*, *Issue tickets* and *Notify customer*. The algorithm knows nothing
# about the business: here it confirms what the overlong sentence suggested. Had it proposed something else, the right
# reaction would have been to discuss it, not to obey.
#
# *What the model ignores*: not all data matters equally, and two tasks can be tied by a business rule without sharing
# any data.
#
# ## 3. Too big or too fine?
#
# If splitting is good, why not make ten components of one task each? For each number of components, let us count the
# size of the largest one **and** the number of links going from one component to another.

# %%
sizes = range(1, len(graph) + 1)
splits = [c8.split(graph, k) for k in sizes]
fig, ax = plt.subplots(figsize=(9, 4.4))
largest = [max(map(len, s)) for s in splits]
cross = [c8.cross_links(graph, s) for s in splits]
ax.plot(sizes, largest, color=GREEN, marker="o")
ax.plot(sizes, cross, color=AMBER, marker="o")
ax.axvline(len(groups), color=NEUTRAL[400], ls=":", lw=1.5)
ax.text(len(groups) + 0.12, 13.6, t("c8_gran_best"), fontsize=9, va="top")
ax.text(9.95, 2.3, t("c8_gran_size"), color=GREEN, ha="right", fontsize=9.5)
ax.text(8.6, 13.4, t("c8_gran_cross"), color=AMBER, ha="right", fontsize=9.5)
ax.set_xticks(list(sizes))
ax.set_ylim(0, 15)
ax.set_xlabel(t("c8_gran_x"))
title(ax, t("c8_gran_title"), t("c8_gran_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** As we split, the largest component slims down, but the links **between** components increase. With a
# single block, it carries 10 tasks and no link leaves it. With ten, each is tiny, but 14 links cross the boundaries:
# to understand a purchase, you must open ten folders. With four, the largest carries 3 tasks and 6 links cross.
#
# Complexity never disappears: we choose **where** it lives. Here is what to weigh.
#
# | Reasons to split | Reasons to keep together |
# |---|---|
# | tasks unrelated to each other | tasks that always change at the same time |
# | one part changes much more often | data modified in a single transaction |
# | different needs in load or availability | constant exchanges between the pieces |
# | two different teams | a single small team |
#
# ## 4. Checking against the characteristics
#
# So far the division followed the **function**. But two uses of the same function may have opposite needs. *Hold seats*
# serves the public site, which explodes when a festival opens. It also serves the **counter of each venue**, where an
# employee sells a seat now and then, with a customer standing in front of her.
#
# Functionally, it is the same work. Yet let us simulate the opening of a sale: 40 then 600 requests per second on the
# web, falling back within a few minutes, and only one per second at the counters. Eight workers share the job, or
# seven for the web and one reserved for the counters.

# %%
fig, axes = plt.subplots(1, 2, figsize=(12, 4.6), sharey=True)
for ax, separate, name in [(axes[0], False, "c8_pool_one"), (axes[1], True, "c8_pool_two")]:
    runs = c8.counter_wait(separate, np.random.default_rng(5))
    for who, color in (("web", GREEN), ("counter", AMBER)):
        when, wait = runs[who]
        slices = np.arange(0, 600, 10)
        p95 = [np.percentile(wait[(when >= s) & (when < s + 10)], 95) for s in slices]
        ax.plot(slices + 5, p95, color=color, label=t("c8_pool_" + who), lw=2.2)
    print(t("c8_pool_print", case=t(name), a=fmt(runs["counter"][1].max(), 2), b=fmt(runs["web"][1].max(), 1)))
    ax.set_yscale("log")
    ax.set_yticks([0.01, 0.1, 1, 10], [fmt(0.01, 2), fmt(0.1, 1), "1", "10"])
    ax.set_xlabel(t("c8_pool_x"))
    title(ax, t(name), t("c8_pool_sub"))
axes[0].set_ylabel(t("c8_pool_y"))
axes[1].legend(loc="center right", bbox_to_anchor=(1.0, 0.45))
suptitle(fig, t("c8_pool_title"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** With a single component, the counter suffers from the queue of the web: up to 16.8 seconds to hold a
# seat, with a customer waiting. With two components, it never exceeds 0.09 second. But look at the other curve too:
# the web, deprived of one worker, sees its worst case go from 16.9 to 25.5 seconds. **What we reserve on one side is
# taken from the other.**
#
# Hence a practical rule: divide by function first, then ask whether part of the component has **needs of its own**
# (load, availability, security). If so, separate it, and accept two folders that look alike. This is also why the
# characteristics (chapters 4 to 7) must be known **before** this step.
#
# *What the model ignores*: we could also give priority to the counters within a single queue, a simpler alternative
# if the two parts can stay together.
#
# ## 5. Static coupling
#
# Two components are **coupled** when changing one may force a change in the other. **Static** coupling is the kind you
# can read in the code: A calls B. We count it in both directions.
#
# - **Afferent coupling** ($C_A$): how many components depend on me. When high, my changes are risky.
# - **Efferent coupling** ($C_E$): how many components I depend on. When high, I am fragile.
#
# > **How to remember.** **A**fferent: arrows that **a**rrive. **E**fferent: arrows that **e**xit.

# %%
modules = backbeat.graph()
coupling = metrics.coupling(modules)
pos = {"orders": (0, 1.1), "reporting": (-2.6, 2.3), "settlement": (0, 2.4), "tickets": (2.6, 1.8), "notifications": (2.6, 0.4),
       "payments": (-2.6, 1.0), "pricing": (1.1, 0.0), "seating": (-1.3, 0.0), "catalogue": (0, -1.1)}
shades = {0: PRIMARY[100], 1: PRIMARY[200], 2: PRIMARY[300], 5: PRIMARY[400]}
fig, ax = plt.subplots(figsize=(10.5, 6))
c8.draw_graph(ax, modules, pos, colors=[shades[coupling[n][1]] for n in modules], sizes=[4300] * len(modules),
              label=lambda n: t("bb_" + n), label_dy=0.1, width=1.5)
for n, (ca, ce) in coupling.items():
    ax.text(pos[n][0], pos[n][1] - 0.14, f"CA {ca}  CE {ce}", ha="center", va="center", fontsize=8)
title(ax, t("c8_caco_title"), t("c8_caco_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** *Orders* calls five modules: it is the conductor, and the first victim if one of them changes.
# *Catalogue* depends on nobody, but three modules depend on it.
#
# Counting neighbours is not enough, because a change also spreads **indirectly**. Read this matrix by column: if we
# change the module at the bottom, which rows may break?

# %%
order = ["reporting", "settlement", "orders", "tickets", "seating", "pricing", "notifications", "payments", "catalogue"]
ordered = nx.DiGraph()
ordered.add_nodes_from(order)
ordered.add_edges_from(modules.edges)
reach = c8.impact_matrix(ordered).astype(int)
for i, a in enumerate(order):
    for j, b in enumerate(order):
        if ordered.has_edge(a, b):
            reach[i, j] = 2
np.fill_diagonal(reach, 3)
fig, ax = plt.subplots(figsize=(8.6, 6))
ax.imshow(reach, cmap=ListedColormap([BG, PRIMARY[200], GREEN, NEUTRAL[300]]))
names = [t("bb_" + n) for n in order]
ax.set_xticks(range(9), names, rotation=35, ha="right")
ax.set_yticks(range(9), names)
ax.set_xticks(np.arange(-0.5, 9), minor=True)
ax.set_yticks(np.arange(-0.5, 9), minor=True)
ax.grid(False)
ax.grid(which="minor", color=NEUTRAL[200])
ax.tick_params(which="both", length=0)
ax.set_xlabel(t("c8_dsm_x"))
ax.set_ylabel(t("c8_dsm_y"))
title(ax, t("c8_dsm_title"), t("c8_dsm_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** The *Catalogue* column has three direct calls and two indirect dependencies: counting itself, **six
# modules out of nine** are concerned. The *Reporting* column is empty: it can be changed without fear.
#
# This matrix, called a *dependency structure matrix* (DSM), has a useful property: if you can find an order in which
# all the cells are on the same side of the diagonal, there is **no cycle**. That is the case here.
#
# **Note.** High coupling is not always a fault. A very stable module, such as a date library, may have a huge $C_A$
# without bothering anybody. The danger comes from the combination: many dependents *and* frequent changes.
#
# ## 6. Temporal coupling
#
# Some couplings appear in no call at all. Two components are **temporally** coupled when they must act in a given
# order, within a given delay or in the same transaction. Example: paying only makes sense if the seat is **still**
# held.

# %%
s = Sequence([t("customer"), t("c8_hold_seats"), t("c8_take_payment")], title=t("c8_temp_title"),
             subtitle=t("c8_temp_sub"), kinds=["neutral", "primary", "blue"], width=11)
s.call(0, 1, t("c8_temp_ask")).reply(1, 0, t("c8_temp_ok")).fail(1, t("c8_temp_exp"))
s.call(0, 2, t("c8_temp_pay")).reply(2, 0, t("c8_temp_paid")).gap(t("c8_temp_gap"))
s.show()

# %% [markdown]
# No arrow links *Hold seats* to *Take payment*. A code analysis tool would see nothing. Yet both components share an
# assumption: the length of the hold. Which length should we choose? Let us simulate 50,000 baskets. 70% of the
# customers end up paying, in 4 minutes on average with a wide spread; the others leave without a word. These figures
# are invented.

# %%
minutes = np.arange(2, 21)
late, idle = np.array([c8.hold_duration(m, np.random.default_rng(1)) for m in minutes]).T
fig, axes = plt.subplots(1, 2, figsize=(12, 4))
axes[0].plot(minutes, 100 * late, color=GREEN, marker="o")
axes[0].set_ylabel("%")
axes[1].plot(minutes, idle, color=AMBER, marker="o")
axes[1].set_ylabel("min")
for ax, side in zip(axes, "lr"):
    ax.axvline(10, color=NEUTRAL[400], ls=":", lw=1.5)
    ax.set_ylim(0)
    ax.set_xticks(range(2, 21, 2))
    ax.set_xlabel(t("c8_hold_x"))
    title(ax, t("c8_hold_" + side), t(f"c8_hold_{side}s"))
label_line(axes[0], 10, 100 * late[8], fmt(late[8], 1, pct=True), dy=12)
label_line(axes[1], 10, idle[8], fmt(idle[8], 1) + " min", dx=8, dy=-10)
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** A short hold punishes slow customers: at 5 minutes, one payer in four arrives too late. A long hold
# punishes everybody: at 20 minutes, each seat sold "costs" 8.6 minutes of seats frozen by abandoned baskets. At 10
# minutes, 4.8% of the payers arrive too late. This is not rare at all: **we need a written scenario for this case**,
# for example extending the hold as soon as the payment page opens.
#
# At the far left of the second curve, the cost rises slightly: the hold is so short that few seats are sold in time.
# Both effects combine.
#
# **How do you spot temporal coupling?** No tool finds it alone. You look for it by reading the workflows, by examining
# incidents, and by asking: "what happens if these two steps are an hour apart?"
#
# ## 7. The Law of Demeter
#
# The **Law of Demeter**, or principle of least knowledge, says that a component should know as little as possible about
# the others. It is well known in programming: `order.customer.address.city` requires knowing three objects, whereas
# `order.delivery_city()` requires only one. It applies to components too.

# %%
fig, axes = plt.subplots(1, 2, figsize=(12.6, 5))
targets = ["hold_seats", "take_payment", "issue_tickets"]
for ax, links, name in [(axes[0], c8.CONDUCTOR, "c8_dem_a"), (axes[1], c8.LEAST_KNOWLEDGE, "c8_dem_b")]:
    d = Diagram(7.4, 5, title=t(name), ax=ax)
    before = links is c8.CONDUCTOR
    b = {"place_order": d.box(1.3, 2.5, t("c8_place_order"), w=2.1, h=1.0, kind="danger" if before else "primary", bold=True)}
    rows = c8.CONDUCTOR if before else [(0, k) for k in targets]
    for i, (_, k) in enumerate(rows):
        y = 4.5 - 1.0 * i if before else 4.1 - 1.6 * i
        b[k] = d.box(4.6, y, t("c8_" + k).replace(" ", "\n", 1), w=1.8, h=0.8, kind="primary", fontsize=9)
    if not before:
        b["settle_venues"] = d.box(6.6, 3.3, t("c8_settle_venues").replace(" ", "\n", 1), w=1.45, h=0.8, kind="accent", fontsize=9)
        b["notify"] = d.box(6.6, 1.7, t("c8_notify").replace(" ", "\n", 1), w=1.45, h=0.8, kind="accent", fontsize=9)
    for a, z in links:
        d.arrow(b[a], b[z], src="right", dst="left")
    d.check()
    g = nx.DiGraph(links)
    print(t("c8_dem_print", case=t(name), ce=g.out_degree("place_order"), total=g.number_of_edges(),
            path=nx.dag_longest_path_length(g)))
suptitle(fig, t("c8_dem_title"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** On the left, *Place order* **knows** that after a payment the venue must be credited, and that after a
# ticket is issued a message must be sent. This is not its job. On the right, each component only knows what follows its
# own work. The efferent coupling of *Place order* falls from 5 to 3.
#
# But the printed total does not move: **5 links before, 5 links after**. And the longest chain goes from 1 to 2 steps.
# The Law of Demeter does not remove coupling, it **redistributes** it.
#
# | | A conductor | Least knowledge |
# |---|---|---|
# | Understanding the whole workflow | easy: everything is in one place | you must follow the chain |
# | Changing what follows a payment | touch *Place order* | touch *Take payment* |
# | Handling an error | a single place decides | the decision is spread out |
# | Prefer it if | the workflow and its errors are complex | the follow-ups are independent and change often |
#
# **Perspective.** We can go further: *Place order* publishes an "order accepted" event, and those who are interested
# react. Visible coupling drops again, but nobody sees the whole workflow any more. This debate (orchestration versus
# choreography) will keep us busy in chapters 15 and 20.
#
# ## 8. Restructuring, again and again
#
# The component map is never finished. Here are the signals to watch, and the move that answers each of them.
#
# | Signal | Likely move |
# |---|---|
# | the sentence describing the component contains three "and" | split by group of data |
# | two components always change together | merge them, or move the shared rule |
# | one component depends on all the others | spread what it knows (Demeter) |
# | a name ending in *Manager* | find the verb, then rename or split |
# | a file without a component | find it a home, or create the missing one |
# | one part suffers from the load of another | separate by characteristics |
#
# **When is the right time?** Moving a folder within a single application takes a few hours. Moving a responsibility
# between two deployed services takes weeks. This is a strong argument for stabilising the map **before** distributing
# (chapters 11 and 18).
#
# **And the limits?** Permanent restructuring tires the team and destroys its landmarks. Justify it by an observed
# problem, not by a taste for tidiness.
#
# > **Key takeaway.** A homeless story creates a component; an overlong sentence splits one. Too big or too fine,
# > complexity moves without disappearing. Coupling can be counted ($C_A$, $C_E$), it spreads, and it sometimes hides in
# > time. The Law of Demeter redistributes it. There is no perfect division, only the least bad trade-off of the moment.
#
# **Next:** [exercises](08_exercises.ipynb), then [chapter 9, the foundations of styles](../09_style_foundations/README.md).
