# %% [markdown]
# # Chapter 9 - Exercises
#
# [Version française](../../fr/09_style_foundations/09_exercises.ipynb)
#
# Part A answers the discussion questions the book asks for this chapter (rephrased here). Part B offers original
# exercises, which follow the plan **problem, reminders, solution, check, key takeaway**. Try on your own first, then
# read on.
#
# | Exercise | Topic | Notion |
# |---|---|---|
# | A1 to A5 | Questions from the book | fallacies, styles and patterns, partitioning |
# | B1 | Partitioning a sandwich chain | partitioning |
# | B2 | Keeping within a time and availability budget | fallacies 1 and 2 |
# | B3 | Putting a message on a diet | stamp coupling |
# | B4 | Writing a mud detector | governance |
# | B5 | Finding the culprit in twenty traces | observability |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch09_foundations as c9
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, suptitle, GREEN, PRIMARY, SEQ, BG, INK
set_style()

# %% [markdown]
# ## Part A - Questions from the book
#
# **A1. What are the eight fallacies of distributed computing?**
#
# Believing that: (1) the network is **reliable**; (2) **latency** is zero; (3) **bandwidth** is infinite; (4) the
# network is **secure**; (5) the **topology** never changes; (6) there is **only one administrator**; (7) **transport**
# costs nothing; (8) the network is **homogeneous**. To remember them, group them: three about *quality* (1, 2, 3), two
# about *trust* (4, 6), three about *infrastructure* (5, 7, 8). The book adds three more: versioning, compensation,
# observability.
#
# **A2. Name three difficulties specific to distributed architectures.**
#
# - *Partial failures*: one service goes down, the others carry on without knowing whether their request succeeded. In a
#   monolith, everything works or everything stops.
# - *Data consistency*: no more single transaction that cancels everything; compensations are needed, and they may fail.
# - *Investigation*: the story of a request is scattered over several logs.
#
# We could add latency, securing every call, contract versions and the bill.
#
# **A3. What is stamp coupling? How can it be reduced?**
#
# It is receiving a whole structure while only using part of it. It wastes bandwidth, and makes the caller sensitive to
# changes that do not concern it. Remedies: a dedicated endpoint, field selection, GraphQL, contracts defined by the
# consumers, or internal messages reduced to the necessary. In every case the rule is the same: **only transmit what is
# used**.
#
# **A4. What is the difference between technical and domain partitioning?**
#
# The first sorts the top level of the code by technical capability (presentation, business, persistence). The second
# sorts it by activity (catalogue, orders, tickets). The simulation of the lecture gives the criterion: below roughly
# 40% of purely technical changes, domain partitioning means opening fewer drawers. The threshold depends on the number
# of layers and domains.
#
# **A5. Name three traits that distinguish a style from a pattern.**
#
# 1. **Scope**: a style organises the whole system, a pattern solves a local problem.
# 2. **Content**: a style sets a bundle of choices (components, deployment, communication, data); a pattern gives one
#    solution to one situation.
# 3. **Expected consequences**: naming a style announces known strengths and weaknesses for the whole system; a pattern
#    only influences the part where it applies.
#
# In practice, one chooses few styles and combines many patterns.

# %% [markdown]
# ## Part B - Original exercises
#
# ### Exercise B1 - Partitioning a sandwich chain
#
# **Problem.** The *Silicon Sandwiches* case study of the book describes a chain of sandwich shops that takes orders
# online. Each franchise has its own recipes and promotions. Two divisions are proposed: (a) by domain, each domain
# containing its common part and its local part; (b) by kind, with a *Common* block and a *Local* block. The Brittany
# franchise adds its own recipe. What must be touched in each case? Which one should be chosen?
#
# **Reminders.** Look for the change that will be most frequent, then count the partitions touched.

# %%
fig, axes = plt.subplots(1, 2, figsize=(13, 4.6))
domains = ["order", "recipe", "promo", "deliv"]
d = Diagram(7, 4.6, title=t("c9_x_dom"), ax=axes[0])
for j, dom in enumerate(domains):
    x = 0.95 + 1.7 * j
    d.zone(x, 2.3, 1.58, 4.2, t("c9_x_" + dom), kind="primary", ls="-")
    d.box(x, 2.95, t("c9_x_common"), w=1.3, h=0.9, kind="neutral")
    d.box(x, 1.35, t("c9_x_local"), w=1.3, h=0.9, kind="accent" if dom == "recipe" else "neutral")
d.check()
d = Diagram(7, 4.6, title=t("c9_x_tech"), ax=axes[1])
for i, part in enumerate(["common", "local"]):
    y = 3.35 - 2.15 * i
    d.zone(3.5, y, 6.8, 1.95, t("c9_x_" + part), kind="blue", ls="-")
    for j, dom in enumerate(domains):
        d.box(1.0 + 1.67 * j, y - 0.2, t("c9_x_" + dom), w=1.5, h=0.9, kind="accent" if dom == "recipe" and part == "local" else "neutral")
d.check()
suptitle(fig, t("c9_x_sand_title"), t("c9_x_sand_sub"), y=1.05)
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** For the new recipe, **a single partition** is touched in both cases. So this change does not separate the
# two divisions! We must try others:
#
# | Request | (a) by domain | (b) common / local |
# |---|---|---|
# | Add a regional recipe | 1 (Recipes) | 1 (Local) |
# | Change how promotions work everywhere | 1 (Promotions) | 2 (Common and Local) |
# | Open a country: everything local changes | 4 | 1 (Local) |
# | Check that nothing local has leaked into the common part | hard: 4 places | easy: 1 boundary |
#
# Choice (b) is defensible if the company lives from opening franchises. Choice (a) is defensible if the business
# evolves everywhere at once, and it prepares a separation into services better.
#
# **Check.** Did you test **several** requests? With the request of the problem alone, you would conclude "it makes no
# difference".
#
# > **Key takeaway.** A division is judged on a sample of likely changes, never on a single example.
#
# ### Exercise B2 - Keeping within a budget
#
# **Problem.** A purchase calls, one after the other, *Seating* (25 ms), *Pricing* (8 ms), *Payments* (180 ms), *Tickets*
# (45 ms) and *Notifications* (60 ms), after 20 ms of work in *Orders*. Each remote call adds 30 ms of network. Each
# service is available 99.9% of the time. Target: answer in less than 300 ms, with at least 99.5% availability.
#
# a) Is the target met? b) What do we gain by asking *Seating* and *Pricing* at the same time? c) And by postponing what
# can be postponed?
#
# **Reminders.** In sequence, times add up and availabilities multiply. In parallel, we wait for the slowest, but still
# depend on both.

# %%
fig, axes = plt.subplots(3, 1, figsize=(10.5, 6.4), sharex=True)
for ax, kind in zip(axes, ("seq", "par", "def")):
    steps = c9.purchase_plan(kind)
    for i, (service, start, network, work) in enumerate(steps[::-1]):
        ax.barh(i, network, 0.62, left=start, color=PRIMARY[200])
        ax.barh(i, work, 0.62, left=start + network, color=GREEN)
    end = max(s + n + w for _, s, n, w in steps)
    ax.axvline(300, color=INK, ls="--", lw=1.2)
    ax.set_yticks(range(len(steps)), [t("bb_" + s[0]) for s in steps[::-1]], fontsize=8)
    ax.set_title(t("c9_x_" + kind), loc="right", fontsize=10)
    ax.grid(axis="y", visible=False)
    print(t("c9_x_budget", case=t("c9_x_" + kind), a=end, b=fmt(0.999 ** len(steps), 2, pct=True)))
axes[-1].set_xlabel("ms")
title(axes[0], t("c9_x_budget_title"), t("c9_x_budget_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.**
#
# a) No: $20 + (25 + 8 + 180 + 45 + 60) + 5 \times 30 = 488$ ms, and $0.999^6 \approx 99.40\,\%$. Both targets are
# missed.
#
# b) We only wait for the slower of the two: 450 ms. Availability does not move, because all six services remain
# necessary.
#
# c) The customer only needs a seat, a price and a payment. Tickets and e-mail can follow. We get 285 ms and
# $0.999^4 \approx 99.60\,\%$: targets met.
#
# **Check.** The dashed line marks 300 ms: only the last plan stays on its left. Beware, these times are **means**. The
# lecture showed that the 95th percentile can be three times higher.
#
# > **Key takeaway.** Parallelism improves latency, not availability. To improve both at once, we need **fewer
# > dependencies** while the customer is waiting.
#
# ### Exercise B3 - Putting a message on a diet
#
# **Problem.** The access control application asks *Catalogue* for the profile of a venue in order to display its name and
# capacity, 600 times per second. Compare: the full profile, the profile without the map, the two useful fields. Then
# propose a solution that removes the call.
#
# **Reminders.** Bandwidth in Mbit/s = bytes × 8 × requests per second / 1,000,000.

# %%
profile = c9.venue_profile()
no_map = [k for k in profile if k != "seat_map"]
for fields in (list(profile), no_map, ["name", "capacity"]):
    size = c9.payload_bytes(c9.select(profile, fields))
    label = ", ".join(fields) if len(fields) < 4 else ", ".join(fields[:3]) + f"... ({len(fields)})"
    print(t("c9_x_stamp", fields=label, n=fmt(size, 0), m=fmt(8 * size * 600 / 1e6, 2)))

# %% [markdown]
# **Solution.** Removing a single field, the map, already divides the bandwidth by more than 200. Keeping only the two
# useful fields divides it again by about 7. **Starting with the largest field** gives almost all the gain: no need to
# design a perfect interface on day one.
#
# To remove the call: the name and capacity of a venue change once a year. The application can keep them in a **cache**,
# or receive them in the morning with the list of tickets. Price to pay: data that may be a few hours old. For the name
# of a venue, nobody will complain. For the number of seats left, they will.
#
# **Check.** Look also at what the full profile contains: the bank account of the venue! Transmitting too much data is
# not just waste, it is also a possible leak.
#
# > **Key takeaway.** Measure first, then cut the largest part, and finally ask whether the call is needed at all.
#
# ### Exercise B4 - Writing a mud detector
#
# **Problem.** Take the two code bases of the lecture (60 classes, 150 dependencies). Write a check that counts (1) the
# modules caught in a cycle and (2) the accesses to a module that bypass its front door. Which threshold should block a
# release?
#
# **Reminders.** Two modules are in the same cycle if they can reach each other. Here, the front door of a module is its
# first class.

# %%
for name, disciplined in (("c9_mud_left", False), ("c9_mud_right", True)):
    code = c9.code_graph(c9.grow_code(150, np.random.default_rng(3), disciplined))
    in_cycle, bypass = c9.structure_violations(code)
    print(t(name))
    print("  " + t("c9_x_cycles", n=in_cycle, m=bypass))

# %% [markdown]
# **Solution.** Without a rule, all six modules are caught in the same cycle, and 112 accesses bypass a front door. With
# the rules, zero and zero, by construction.
#
# Which threshold? On healthy code: **zero**, from day one. On code that is already muddy, requiring zero would block
# everybody, and the check would be disabled within a week. The threshold is then set to the **current value**, which
# must not be exceeded. Each improvement lowers the threshold: it is a ratchet.
#
# **Check.** A check must be able to fail. Add to the clean code a dependency from the last module to the first one: the
# number of modules in a cycle must become positive.
#
# > **Key takeaway.** Mud arrives suddenly, but its causes arrive one by one. This is where an automatic check is
# > unbeatable: it does not get tired at the hundredth one.
#
# ### Exercise B5 - Finding the culprit
#
# **Problem.** Twenty purchases were traced. One of them was abnormally slow. Comparing raw durations does not work:
# *Payments* is always the longest step. Propose a measure that brings out the anomaly.
#
# **Reminders.** A duration is only surprising relative to the **usual** duration of the same step.

# %%
events = c9.traces(np.random.default_rng(11), starts=[50 * i for i in range(20)], slow=(13, "seating", 380))
table = c9.blame(events)
fig, ax = plt.subplots(figsize=(12, 3.8))
ax.imshow(table.T, cmap=SEQ, vmin=0, vmax=8, aspect="auto")
for r in range(table.shape[0]):
    for s in range(table.shape[1]):
        ax.text(r, s, fmt(table[r, s], 1), ha="center", va="center", fontsize=8, color=BG if table[r, s] > 5 else INK)
ax.set_yticks(range(len(c9.STEPS)), [t("bb_" + s) for s, _ in c9.STEPS])
ax.set_xticks(range(20), range(1, 21))
ax.set_xlabel(t("c9_obs_req", n="n"))
ax.grid(False)
ax.tick_params(length=0)
title(ax, t("c9_x_blame_title"), t("c9_x_blame_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** Divide each duration by the **median** of the same step over all the requests. Most cells are around 1.
# Only one stands out: *Seating*, for purchase 14, 16 times its usual duration.
#
# The median is preferable to the mean: the anomaly itself would raise the mean, and partly hide.
#
# **Check.** The anomaly was planted on purpose: 380 ms in *Seating*, for the fourteenth request. The method finds it. It
# does not say *why*: you still have to read the logs of that request, thanks to its identifier.
#
# > **Key takeaway.** A single trace shows one request. Many traces show what is normal, and therefore what is not.
#
# **Back to the lectures:** [styles and partitioning](09_lecture_1_styles_and_partitioning.ipynb), [fallacies](09_lecture_2_distributed_fallacies.ipynb).
