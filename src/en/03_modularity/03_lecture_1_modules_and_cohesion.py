# %% [markdown]
# # Chapter 3 - Lecture 1: modules, granularity and cohesion
#
# [Version française](../../fr/03_modularity/03_lecture_1_modules_and_cohesion.ipynb)
#
# Nobody ever asks for "modular" software. Backbeat's director wants tickets sold and new features delivered. Yet if the code
# is badly divided, each new feature costs a little more than the previous one. Modularity is an **implicit** quality: we only
# notice it when it is missing.
#
# It does not maintain itself. Like a cellar that nobody tidies, code without upkeep drifts towards disorder. We still need to
# know what "tidy" means, and if possible to **measure** it. That is the subject of this chapter.
#
# Outline:
# 1. What is a module?
# 2. Modularity and granularity: two ideas not to be confused
# 3. Cohesion: what deserves to be together
# 4. One module or two?
# 5. Measuring the lack of cohesion
# 6. What the measure does not see
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 3. The text, figures, code and
# data of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch03_modularity as c3
from archkit.plotting import set_style, title, SEQ, RED, BLUE, AMBER, INK, BG
set_style()

# %% [markdown]
# ## 1. What is a module?
#
# We will follow the book: a **module** is a *logical grouping of related code*. Depending on the language, it will be a
# package, a namespace, a class, a set of functions. Two remarks prevent many misunderstandings.
#
# - **Logical does not mean physical.** Two modules can live in the same program and be released together. Separating them
#   physically (two services, two servers) is *another* decision, and a far more expensive one. We can have a single, very
#   modular program, and twenty hopelessly tangled services.
# - **A module is also a namespace.** Backbeat has an "order" for tickets and an "order" for venue equipment. `orders.Order` and
#   `supplies.Order` can coexist, because the module removes the ambiguity.
#
# Why should an architect care about the way developers arrange their code? Because this arrangement settles what will be easy
# later. If Payments and Orders are tangled, we can neither reuse one without the other, nor give them to two teams, nor separate
# them the day the load demands it.
#
# ## 2. Modularity and granularity
#
# - **Modularity** answers the question: *do we divide, and along which lines?*
# - **Granularity** answers the question: *how big are the pieces?*
#
# Mark Richards advises us to embrace the first and beware of the second. Let us see why. Here are 18 small responsibilities of
# Backbeat (search for a concert, hold a seat, compute a discount, and so on), linked by the calls they exchange during a
# purchase. We spread them over 1, 6 or 18 modules, with an algorithm that tries to keep together those that talk to each other a
# lot.

# %%
c3.cuts_figure((1, 6, 18))

# %% [markdown]
# **Reading the figure.** One colour per module; a red line is a call that crosses a border; the thicker it is, the more frequent
# the call. The code to read is the mean size, as a share of the total, of the module hit by a change.
#
# - With **a single module**, no call crosses a border, but we always have to read everything: nothing tells us where the effect
#   of a change stops.
# - With **eighteen modules**, each one is tiny, but every call goes out. We have replaced complexity *inside* the pieces with
#   complexity *between* the pieces.
# - With **six modules**, 13% of the calls cross a border, and we read 17% of the code.
#
# The two quantities move in opposite directions. Let us plot them for every size.

# %%
graph = c3.task_graph()
sizes = np.arange(1, 19)
cross = np.array([c3.crossing_share(graph, c3.cut(graph, k)) for k in sizes])
read = np.array([c3.reading_share(c3.cut(graph, k)) for k in sizes])
fig, ax = plt.subplots(figsize=(9.5, 4.4))
ax.plot(sizes, read, color=BLUE, marker="o", label=t("c3_gran_read"))
ax.plot(sizes, cross, color=RED, marker="o", label=t("c3_gran_cross"))
ax.plot(sizes, read + cross, color=AMBER, lw=3, alpha=0.6, label=t("c3_gran_sum"))
best = int((read + cross).argmin())
ax.scatter(sizes[best], (read + cross)[best], s=180, facecolors="none", edgecolors=AMBER, lw=2.2, zorder=5)
ax.set_xticks([1, 3, 6, 9, 12, 15, 18])
ax.set_ylim(0, 1.12)
ax.set_xlabel(t("c3_gran_x"))
ax.set_ylabel(t("c3_gran_y"))
ax.legend(loc="upper center")
title(ax, t("c3_gran_title"), t("c3_gran_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** On the left, we suffer because the pieces are too big; on the right, because they are too fine. Between
# the two lies a comfortable area, here from 4 to 7 modules. The minimum (circle) falls at 6, and these are exactly the six
# business domains: catalogue, seating, orders, payments, tickets, settlement.
#
# **Do not conclude too much.** Adding the two curves with the same weight is arbitrary, and this call graph was built for the
# example. What does generalise is the **shape**: past a certain point, dividing further makes the cost go *up* again. And this
# cost changes scale when the pieces are services: a call between modules takes nanoseconds, a network call takes milliseconds,
# and it can fail. The book calls the result of an excessive division a *distributed monolith*: the drawbacks of both worlds.
#
# | | Bigger pieces | Finer pieces |
# |---|---|---|
# | Advantages | few exchanges, simple transactions, everything at hand | each one is quick to read, tested alone, given to one team |
# | Drawbacks | the effect of a change is hard to contain | many exchanges, contracts to maintain, overall view lost |
# | Prefer it if | the team is small, the domain still poorly understood | the pieces change at different rhythms |
#
# **When in doubt**, start bigger. It is easier to cut a coherent module than to glue back two services separated by mistake.
#
# ## 3. Cohesion
#
# The central question remains: *along which lines should we divide?* We look for **cohesive** pieces. Cohesion is the degree to
# which the parts of a module deserve to be together.
#
# Larry Constantine gives a negative test, which can be rephrased like this: if we cut a truly cohesive module, the halves spend
# their time calling each other, and the code becomes less readable. A good cut does not hurt.
#
# Traditionally, seven levels are distinguished, according to the *reason* why the code was put together.

# %%
c3.cohesion_ladder()

# %% [markdown]
# **Reading the figure.** At the top, green: the parts need one another. In the middle, amber: they only share an order or a
# moment. At the bottom, red: they only share a label, or nothing.
#
# Two levels deserve a remark:
#
# - **logical** cohesion is deceptive, because it looks tidy. An "exports" module contains functions that look alike but never
#   change together. The day the PDF format of the tickets changes, we look on the tickets side;
# - **temporal** cohesion is sometimes unavoidable (everything has to start somewhere). What matters is that this module contains
#   *nothing else*.
#
# > **One question is often enough:** "*if I change this, do I also change that?*" Yes, almost always: together. Almost never:
# > apart.
#
# ## 4. One module or two?
#
# Cohesion is open to debate. Take Backbeat's Customers module, with six functions. Are the last two (list and cancel a customer's
# tickets) in the right place?

# %%
c3.customer_figure()

# %% [markdown]
# **Reading the figure.** On the left, one module and seven internal calls. On the right, we take out the two functions about
# tickets: three calls (in red) now cross the border. Who is right? As often, it depends. Three questions help to decide:
#
# 1. **Will the piece we take out grow?** Two functions do not justify a module. But if ticket exchange, gifts and resale are
#    coming, there will soon be ten.
# 2. **Will the original module swell?** A 200-line Customers module can wait.
# 3. **How many exchanges does the separation create?** Three calls, all in the same direction (Tickets towards Customers): that is
#    acceptable. If calls were needed both ways, it would be a bad sign.
#
# For Backbeat at the "club" stage, we keep one module. At the "network" stage, when ticket resale is announced, we separate.
# **Same code, two right answers, at two moments.**
#
# ## 5. Measuring the lack of cohesion
#
# Can we spot the classes to split without reading them all? Chidamber and Kemerer proposed a family of measures called **LCOM**
# (*Lack of Cohesion in Methods*). The idea: *two methods that use no field in common may have no business being together.*
#
# Let us start by looking. For each class, we link each method (square) to the fields it uses (circle). The code below really reads
# the classes and their syntax tree. The constructor is left out, since it touches everything.

# %%
print(c3.CLASSES["VenueDesk"])
fig, axes = plt.subplots(1, 3, figsize=(13, 3.6))
for ax, name in zip(axes, ("SeatHold", "VenueDesk", "Purchase")):
    c3.class_panel(ax, c3.CLASSES[name], name)
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** One colour per independent group.
#
# - `SeatHold` forms one block: every method talks about the same seat and the same deadline.
# - `VenueDesk` is made of three classes that do not know each other. Nothing would break if we separated them.
# - `Purchase` is almost cohesive, but the printing of the ticket (in blue) lives a life of its own.
#
# There are several formulas to sum this drawing up in a number. Here are three.
#
# - **LCOM 1**: count the pairs of methods without a common field ($P$) and those that share one ($Q$).
#
# $$\mathrm{LCOM}_1 = \max(0,\; P - Q)$$
#
# - **LCOM 96b**: for each field, the share of the methods that *do not use it*; then the mean over the $a$ fields. Here $m$ is the
#   number of methods and $\mu(A_j)$ the number of those that use field $A_j$. Zero means that every method uses every field.
#
# $$\mathrm{LCOM}_{96b} = \frac{1}{a} \sum_{j=1}^{a} \frac{m - \mu(A_j)}{m}$$
#
# - **Number of groups** (often called LCOM 4): the number of colours in the figure. One group: cohesive. Three groups: three classes
#   in one.
#
# **By hand** for `VenueDesk`: 3 methods, hence 3 pairs, none with a common field. $P = 3$, $Q = 0$, so $\mathrm{LCOM}_1 = 3$. Each
# field is ignored by 2 methods out of 3, so $\mathrm{LCOM}_{96b} = 0.67$. And 3 groups.

# %%
names = list(c3.CLASSES)
uses = {n: c3.method_fields(c3.CLASSES[n], n) for n in names}
rows = [(c3.lcom1(u), c3.lcom96b(u), len(c3.groups(u))) for u in uses.values()]
fig, ax = plt.subplots(figsize=(9.5, 4))
for i, (name, row) in enumerate(zip(names, rows)):
    for j, (value, top) in enumerate(zip(row, (3, 1, 3))):
        level = 0.0 if value is None else (value - (j == 2)) / (top - (j == 2))
        ax.add_patch(plt.Rectangle((j, i), 0.96, 0.92, fc=SEQ(0.75 * level), ec="none"))
        text = "-" if value is None else fmt(value, 2 if j == 1 else 0)
        ax.text(j + 0.48, i + 0.46, text, ha="center", va="center", fontsize=12, color=BG if level > 0.6 else INK)
    ax.text(3.6, i + 0.46, t(f"c3_v_{name}"), ha="center", va="center", fontsize=9.5)
ax.set_xlim(0, 4.2)
ax.set_ylim(len(names), 0)
ax.set_xticks([0.48, 1.48, 2.48, 3.6], [t(f"c3_lcom_{k}") for k in ("1", "96b", "4", "verdict")], fontsize=9.5)
ax.set_yticks(np.arange(len(names)) + 0.46, names, family="monospace", fontsize=10)
ax.xaxis.tick_top()
ax.tick_params(length=0)
ax.grid(False)
ax.spines[:].set_visible(False)
ax.set_xlabel(t("c3_lcom_sub"))
title(ax, t("c3_lcom_title"))
fig.tight_layout()
plt.show()

# %% [markdown]
# ## 6. What the measure does not see
#
# **Reading the figure.** The first three rows more or less agree with our view. Let us look at the disagreements, they are more
# instructive.
#
# - `Purchase` gets **0** with LCOM 1, although printing does not belong there: three pairs share a field, three do not, and the
#   difference wipes the problem out. The number of groups does find it (2).
# - `TextTools` has no field: LCOM 96b can say nothing about it. The other formulas flag it, and rightly so: its functions have no
#   link. Should we split it, then? Such a mixed bag costs little while it is small. It costs a lot the day we want to separate two
#   services that both use it.
# - `Address` is a **false alarm**. Street, city and country obviously go together, but each method reads only one field. The formula
#   sees three classes where everyone sees one.
#
# The reason is simple: LCOM measures a structure, not an intention. This is the second law: *why matters more than how*. A high
# number is **an invitation to read**, never a verdict.
#
# | Using LCOM | |
# |---|---|
# | For | computed automatically; sorts 2,000 classes in seconds; spots the mixed bags before a migration |
# | Against | blind to meaning; sensitive to accessors; several formulas, hence tools that contradict each other |
# | Use it to | find where to look, follow a trend |
# | Do not | set a threshold that blocks releases: people would end up pleasing the formula |
# | Alternatives | look at the history: files changed *together* tell the true cohesion; or ask the team |
#
# Analysing the history is a promising path, because it measures directly what LCOM tries to guess: what changes together.
#
# > **Key takeaway.** A module is a *logical* grouping. Dividing too finely costs as much as not dividing. We keep together what
# > changes together, for the same reason. LCOM helps to find suspicious classes, but only reading tells whether they are guilty.
#
# **Next:** [lecture 2, coupling and connascence](03_lecture_2_coupling_and_connascence.ipynb).
