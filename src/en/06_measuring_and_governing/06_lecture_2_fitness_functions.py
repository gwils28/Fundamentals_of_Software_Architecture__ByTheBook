# %% [markdown]
# # Chapter 6 - Lecture 2: governing with fitness functions
#
# [Version française](../../fr/06_measuring_and_governing/06_lecture_2_fitness_functions.ipynb)
#
# [Lecture 1](06_lecture_1_measuring.ipynb) gave us measures. But a measure on a dashboard protects nothing: it has to **say
# no** at the right moment. This lecture writes real checks, runs them on a miniature Backbeat code base, watches them fail,
# then fixes the code.
#
# Outline:
# 1. Governing means steering
# 2. The fitness function
# 3. First check: no cycles
# 4. Second check: respect the layers
# 5. Third check: the distance from the main sequence
# 6. Fourth check: a response time budget
# 7. Fifth check: break things on purpose
# 8. Putting it all together, without becoming the police
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 6. The text,
# figures, data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch06_measuring as c6
from archkit.metrics import cycles, imports_graph
from archkit.plotting import set_style, title, GREEN, AMBER, RED, INK
set_style()


def show_report(report):
    """Print the verdict of a fitness function."""
    key = "c6_ok" if report.ok else "c6_fail"
    print(t(key, name=report.name, why="; ".join(report.violations)))

# %% [markdown]
# ## 1. Governing means steering
#
# "Governance" comes from a Greek word meaning *to steer a ship*. The image is right: one does not correct the course once a
# year, one keeps a hand on the helm.
#
# The trouble is that structure is **important but never urgent**. The broken button is urgent; the cycle between two modules
# can wait. It waits so well that we discover it two years later. Let us simulate: 30 components, 4 new dependencies per
# week, 15% of which go the wrong way because someone was in a hurry. Three policies:
#
# - no control;
# - a **review** every 8 weeks, which removes the 5 oldest wrong dependencies;
# - an **automatic check**, which immediately refuses a dependency that creates a cycle.

# %%
weeks = np.arange(1, 53)
fig, ax = plt.subplots(figsize=(9.5, 4.4))
for mode, color, x, y in (("none", RED, 8, 22), ("review", AMBER, 29.5, 4), ("check", GREEN, 26, 1.1)):
    runs = np.mean([c6.erosion(mode, np.random.default_rng(s)) for s in range(200)], axis=0)
    ax.plot(weeks, runs, color=color)
    ax.text(x, y, t(f"c6_ero_{mode}"), color=color, fontweight="bold")
    print(t(f"c6_ero_{mode}"), "|", fmt(runs[25], 0), "|", fmt(runs[51], 0))
ax.set_ylim(-0.6, 31)
ax.set_xlim(1, 52)
ax.set_xlabel(t("c6_ero_x"))
ax.set_ylabel(t("c6_ero_y"))
title(ax, t("c6_ero_title"), t("c6_ero_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** Without control, almost all components end up in a single knot within a year: changing one means thinking about
# the others. The review cleans up, then everything starts again (the sawtooth), and each clean-up is harder because other
# dependencies have settled in the meantime. The immediate check keeps zero by construction.
#
# That last result is no magic: the model assumes the developer always finds another solution. In reality a refusal **costs**
# time, at a moment when there is none. This is the real trade-off: pay a little every week, or a lot one day.
#
# ## 2. The fitness function
#
# The name comes from genetic algorithms. To evolve a population of solutions, we need a function that says "this one is better
# than that one". Neal Ford, Rebecca Parsons and Patrick Kua borrowed the idea in *Building Evolutionary Architectures*: an
# **architecture fitness function** is **any mechanism** that objectively assesses one or several architecture
# characteristics.
#
# *Any mechanism*: it is not a tool to install, but a way of looking at those we already have.

# %%
c6.draw_check_map()

# %% [markdown]
# These two questions come from the same book: does the check cover a single aspect or several at once (security *and*
# performance get in each other's way, they must be tested together)? Is it triggered at a given moment, or does it watch all
# the time?
#
# A good fitness function has three qualities: it is **objective** (two people read the same verdict), **automatic** (nobody has
# to think about it) and **explained** (the message says *why* the rule exists).
#
# ## 3. First check: no cycles
#
# Our miniature code base contains real Python files, in three layers: `ui` (presentation), `biz` (business), `data` (data).
# Here is version 2. Someone added a loyalty price: the pricing module needs past purchases, so it imports orders. But orders
# already imported pricing.

# %%
v2, v3 = c6.HISTORY[1], c6.HISTORY[2]
print(v2["biz.pricing"])
print(cycles(imports_graph(v2)))      # the check itself: groups of modules that depend on each other
show_report(c6.no_cycles(v2))
show_report(c6.no_cycles(v3))
c6.draw_cycle()

# %% [markdown]
# **Why is a cycle serious?** One can no longer be tested, understood or reused without the other. The two modules have become
# one, but nobody decided so.
#
# **The fix**: what both of them share (past purchases) moves to a third module, `biz.loyalty`, on which each can depend
# without depending on the other. The check turns green again.
#
# The mechanism is short: read the `import` lines of each file, build a graph, look for groups in which each module can reach
# all the others (*strongly connected components*). JDepend in Java already did this long ago.
#
# ## 4. Second check: respect the layers
#
# Backbeat's rule: presentation talks to business, business talks to data. In version 4, a sales page opens the database
# directly, "because it is faster".

# %%
for layer, used in c6.ALLOWED_LAYERS.items():
    print(layer, "->", ", ".join(sorted(used)))
v4 = c6.HISTORY[3]
show_report(c6.respects_layers(v4))
c6.draw_modules(v4, head=t("c6_lay_title"), sub=t("c6_lay_sub"), highlight=[("ui.sales", "data.sql")])

# %% [markdown]
# *(To keep the drawing light, a single arrow stands for the access of all business modules to `data.store`.)*
#
# The whole rule fits in a dictionary: for each layer, those it may use. This is the principle of **ArchUnit** (Java) and
# **NetArchTest** (.NET): write the rule in the developers' language, next to their tests. It becomes documentation that cannot
# lie.
#
# **What if the shortcut were justified?** A statistics screen may have a good reason to read the database. The exception is then
# written *in the rule*, with a reason, and is visible in code review. A check without an exception procedure ends up disabled.
#
# ## 5. Third check: the distance from the main sequence
#
# [Chapter 3](../03_modularity/README.md) introduced two measures of a module: its **instability** $I$ (does it mostly depend on
# others, or do others depend on it?) and its **abstractness** $A$. A module on which everyone depends should be abstract; a
# module on which nobody depends can be concrete. The gap from this balance is the distance $D = |A + I - 1|$. In version 7,
# someone puts technical classes (cache, retry, clock) in `data.store`, the most widely used module.

# %%
fig, axes = plt.subplots(1, 2, figsize=(12.5, 5), sharey=True)
c6.draw_main_sequence(axes[0], c6.HISTORY[6], t("c6_ms_title", v=7), t("c6_ms_sub7"))
c6.draw_main_sequence(axes[1], c6.HISTORY[8], t("c6_ms_title", v=9), t("c6_ms_sub9"))
axes[1].set_ylabel("")
fig.tight_layout()
plt.show()
for v in (7, 8, 9):
    print(f"v{v}", end=" ")
    show_report(c6.near_main_sequence(c6.HISTORY[v - 1]))

# %% [markdown]
# **Reading.** On the left, `data.store` falls into the bottom left corner, the "zone of pain": widely used and very concrete,
# hence hard to change. **Version 8** is instructive: the first idea for a fix was to create a `data.tools` module to hold the
# classes. The check still fails! The problem merely changed address. Version 9 puts these classes inside the only module that
# uses them, and everything fits in the band.
#
# Some caution, though: this measure is the most debatable of the four. On small modules a single extra class tips everything
# over, and many languages hardly use abstract classes. Backbeat chose a wide tolerance (0.7), to spot clear-cut cases and leave
# the others alone.
#
# ## 6. Fourth check: a response time budget
#
# The first three checks read the code. This one **runs** the system. Backbeat allows 500 ms for a purchase at the 95th
# percentile, and shares that amount between the steps, like a family budget. A new version computes the price seat by seat,
# with one query each time.

# %%
before = c6.within_budget(c6.purchase_steps(20_000, np.random.default_rng(2), grouped=False))
after = c6.within_budget(c6.purchase_steps(20_000, np.random.default_rng(2)))
names, limits = list(c6.BUDGET_MS) + ["total"], list(c6.BUDGET_MS.values()) + [c6.TOTAL_BUDGET_MS]
fig, axes = plt.subplots(1, 2, figsize=(13, 4.5), gridspec_kw={"width_ratios": [1.2, 1]})
for dy, (seen, total, report), color, key in ((-0.2, before, AMBER, "before"), (0.2, after, GREEN, "after")):
    axes[0].barh(np.arange(6) + dy, [*seen.values(), total], 0.36, color=color, label=t(f"c6_lat_{key}"))
    show_report(report)
for y, limit in enumerate(limits):
    axes[0].plot([limit, limit], [y - 0.45, y + 0.45], color=INK, lw=2.4)
axes[0].set_yticks(range(6), [t(f"bb_{n}") for n in names[:-1]] + [t("c6_lat_total")])
axes[0].invert_yaxis()
axes[0].legend(loc="upper right")
axes[0].set_xlabel(t("c6_ms"))
title(axes[0], t("c6_lat_title"), t("c6_lat_sub"))
samples = [20, 50, 100, 200, 500, 1000, 2000]
for limit, color in ((430, RED), (500, GREEN)):
    rate = [100 * c6.false_alarm_rate(n, limit, np.random.default_rng(3), 500) for n in samples]
    axes[1].plot(samples, rate, color=color, marker="o", label=t("c6_fal_limit", v=limit))
    print(limit, "|", " ".join(fmt(r, 1) for r in rate))
axes[1].set_xscale("log")
axes[1].set_xticks(samples, [fmt(n, 0) for n in samples])
axes[1].minorticks_off()
axes[1].legend()
axes[1].set_xlabel(t("c6_fal_x"))
axes[1].set_ylabel(t("c6_fal_y"))
title(axes[1], t("c6_fal_title"), t("c6_fal_sub"))
fig.tight_layout()
plt.show()
print(fmt(sum(after[0].values()), 0), "|", fmt(after[1], 0))

# %% [markdown]
# **Reading, left.** The total is over budget (523 ms), and the detail immediately points to the culprit: pricing, 176 ms for a
# budget of 40. With a single grouped query, everything goes back under the marks. Without a budget per step, we would only have
# known that "it is slow".
#
# A calculation trap: 95th percentiles **do not add up**. The sum of the steps gives 486 ms, the measured total 419 ms, because
# it is rare for all steps to be slow at the same time. We can therefore hand out a little more than the total.
#
# **Reading, right.** A healthy version may fail out of bad luck. With a threshold of 430 ms, very close to the true value, one
# check in five fails for no reason; even with 1,000 measurements about 5% of false alarms remain. With a threshold of 500 ms,
# they are already rare with 50 measurements. A team that gets too many false alarms reruns the check "until it passes", and the
# rule is dead.
#
# ## 7. Fifth check: break things on purpose
#
# When Netflix moved to Amazon's cloud, its architects lost control over the machines. Their answer was **Chaos Monkey**: a
# program that stops machines at random, *in production*, so that failures become a routine rather than a surprise. Other
# "monkeys" followed, to slow down responses, simulate the loss of a region, look for security flaws, switch off forgotten
# services. The discipline is now called **chaos engineering**.
#
# Let us do it on paper: stop each Backbeat module, one after the other, and test four journeys.

# %%
plain, soft = c6.chaos_matrix(), c6.chaos_matrix(fallbacks=True)
fig, axes = plt.subplots(1, 2, figsize=(12.5, 5), sharey=True)
c6.draw_chaos(axes[0], plain, t("c6_cha_t0"))
c6.draw_chaos(axes[1], soft, t("c6_cha_t1"))
fig.tight_layout()
plt.show()
print((plain == 0).sum(), (soft == 0).sum())

# %% [markdown]
# **Reading.** On the left, an outage of the **e-mail** service prevents people from buying a ticket. Nobody wanted that; the
# experiment reveals it. On the right, a few fallbacks: catalogue and prices kept in memory for some minutes, tickets and e-mails
# sent later, entry checks possible without network. Red cells go from 12 to 6. The six that remain are the heart of the business:
# without payment or seating, selling makes no sense.
#
# **Precautions.** A chaos experiment starts outside production, with a written hypothesis ("purchases continue without e-mails"),
# a small scope and a stop button. Causing a failure without being able to observe it teaches nothing. And a fallback has its own
# risk: selling at an outdated price, hence a decision to take **with the business**.
#
# ## 8. Putting it all together, without becoming the police
#
# Let us replay the whole history of the code base. At each version, the four static checks run.

# %%
c6.draw_history()

# %% [markdown]
# **Reading.** Four different mistakes, four different checks: none replaces the others. Each red was fixed **within the hour**,
# while the author still had the code in mind. And version 8 shows that a check can refuse a cosmetic fix.
#
# | | Advantages | Drawbacks |
# |---|---|---|
# | **Fitness functions** | immediate, impartial, document the rule | cost to write, only see the measurable, can be gamed |
# | **Code review** | understands intent, passes on knowledge | late, tiring, depends on the reviewer |
# | **Architecture board** | overall view | slow, cut off from the code, soon seen as a police force |
#
# **When to do without?** A throwaway prototype, a team of two, a rule that has never been broken: the check would cost more than
# the problem. Start with **one** rule, the one whose violation has already hurt you.
#
# **On an old code base**, switching on a rule brings up 300 violations, and everyone loses heart. We then freeze the list and only
# refuse **new** ones: this is the *ratchet* (exercise B4).
#
# **The right image** is the pilots' checklist, made popular by the surgeon Atul Gawande: it does not exist because pilots are
# incompetent, but because an expert in a hurry forgets the obvious.
#
# **Perspectives.** The same idea is spreading to infrastructure (rules that refuse a badly configured server), costs and security.
# The limit remains: *the most important rule is often the one we do not know how to write*. "Does this module make sense for the
# business?" is still a question for humans.
#
# > **Key takeaway.** Governing means upholding what is important without waiting for it to become urgent. A fitness function is any
# > mechanism that judges a characteristic objectively: reading the code, a measure, an alarm, a failure caused on purpose. It must
# > fail at least once before your eyes, leave room for chance, explain its reason and allow for exceptions.
#
# **Next:** [exercises](06_exercises.ipynb), then [chapter 7, the scope of characteristics](../07_scope_of_characteristics/README.md).
