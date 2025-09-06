# %% [markdown]
# # Chapter 6 - Lecture 1: measuring an architecture
#
# [Version française](../../fr/06_measuring_and_governing/06_lecture_1_measuring.ipynb)
#
# [Chapter 5](../05_identifying_characteristics/README.md) ended with three priorities for Backbeat: availability,
# elasticity, data integrity. These words are worth nothing as long as two people can understand them differently. This
# lecture turns them into numbers, and shows that **choosing the number is already a decision**: the wrong measure is
# reassuring while the system is unwell.
#
# Outline:
# 1. Why words are not enough
# 2. Measuring operation: the average lies
# 3. Fixed threshold or model?
# 4. Measuring structure: cyclomatic complexity, by hand
# 5. Measuring the team's work: coverage and releases
# 6. When the measure becomes a goal
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 6. The text,
# figures, data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
from itertools import product
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch06_measuring as c6
from archkit.metrics import cyclomatic_complexity
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, RED, PLUM, GRAY, INK, INK2, BG, PRIMARY
set_style()

# %% [markdown]
# ## 1. Why words are not enough
#
# "The site must be fast." Everyone agrees. Now let us ask four people to time **the same** loading of the purchase
# page.

# %%
stops = [220, 450, 1100, 1900]
fig, ax = plt.subplots(figsize=(10, 3.8))
for i, (ms, color) in enumerate(zip(stops, (BLUE, GREEN, PLUM, AMBER))):
    ax.barh(i, ms, color=color, height=0.55)
    ax.text(ms + 25, i, f"{fmt(ms, 0)} ms", va="center", fontweight="bold")
ax.set_yticks(range(4), [t(f"c6_fast_{i}") for i in range(4)])
ax.invert_yaxis()
ax.set_xlim(0, 2200)
ax.grid(axis="y", visible=False)
ax.set_xlabel(t("c6_ms"))
title(ax, t("c6_fast_title"), t("c6_fast_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# Nobody is lying, and there is a factor of nine between them. Characteristics resist measurement for three reasons:
#
# | Obstacle | Example | Remedy |
# |---|---|---|
# | **The word is vague** | "agile", "modern" | demand a unit (seconds, days, percentage) |
# | **Everyone has their own definition** | the four clocks above | write *where* the measure starts and *where* it stops |
# | **The word is composite** | "reliable" | break it down into measurable pieces (chapter 5) |
#
# A shared definition is a common vocabulary between teams. Backbeat's: "*95% of purchase pages respond to a click in
# less than 2 seconds, on an average phone, during an opening*". Four clarifications: what, which share, on what, when.
#
# ## 2. Measuring operation: the average lies
#
# Take 100,000 requests from a normal day, then the same day with a defect: 2% of the requests reach an unwell machine
# and take ten times longer.

# %%
healthy = c6.response_times(100_000, np.random.default_rng(1))
sick = c6.response_times(100_000, np.random.default_rng(1), c6.SLOW_SHARE)
bins = np.geomspace(30, 3000, 70)
fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.4), sharey=True)
for i, (ax, x) in enumerate(zip(axes, (healthy, sick))):
    ax.hist(x, bins, weights=np.full(len(x), 100 / len(x)), color=PRIMARY[300], edgecolor=BG, lw=0.3)
    marks = [("c6_mean", None, x.mean(), BLUE, 7.6), ("c6_pct", 95, np.percentile(x, 95), GREEN, 6.4),
             ("c6_pct", 99, np.percentile(x, 99), AMBER, 5.2)]
    for key, p, v, color, y in marks:
        ax.axvline(v, color=color, lw=1.8)
        ax.text(v * 1.04, y, t(key, p=p, v=fmt(v, 0)), color=color, fontweight="bold", fontsize=9.5,
                bbox=dict(fc=BG, ec="none", pad=0.6, alpha=0.8))
    ax.set_xscale("log")
    ax.set_xticks([50, 100, 200, 500, 1000, 2000], ["50", "100", "200", "500", fmt(1000, 0), fmt(2000, 0)])
    ax.minorticks_off()
    ax.set_xlabel(t("c6_ms"))
    title(ax, t(f"c6_hist_t{i}"), t("c6_hist_sub"))
axes[0].set_ylabel(t("c6_share_req"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** The average goes from 100 to 118 ms: nobody is alarmed. The **95th percentile** (the time below which 95% of
# requests fall) goes from 155 to 166 ms: next to nothing. The **99th percentile** jumps from 189 to 952 ms. The defect was
# there from the start, but only one of the three measures sees it.
#
# Which measure should we choose?
#
# | Measure | What it says | Its blind spot |
# |---|---|---|
# | Average | the total cost, useful for sizing | rare and serious cases |
# | Median (50th percentile) | the experience of an ordinary person | the slower half |
# | 95th or 99th percentile | the experience of the least lucky | what is even rarer |
# | Maximum | the worst case | dominated by chance, unstable |
#
# "2% of requests is not much." True, but a page is not a request. Backbeat's makes about thirty calls: images, seat map,
# prices, availability.

# %%
calls = np.arange(1, 101)
hit = 100 * c6.page_hit(calls)
fig, ax = plt.subplots(figsize=(8.6, 4.2))
ax.plot(calls, hit, color=AMBER)
for n in (1, 30, 100):
    ax.scatter([n], [hit[n - 1]], color=AMBER, s=55, zorder=5)
    ax.annotate(fmt(hit[n - 1] / 100, 0, pct=True), (n, hit[n - 1]), xytext=(8, -14), textcoords="offset points",
                fontweight="bold", color=INK, annotation_clip=False)
ax.set_xlim(0, 108)
ax.set_ylim(0, 100)
ax.set_xlabel(t("c6_page_x"))
ax.set_ylabel(t("c6_page_y"))
title(ax, t("c6_page_title"), t("c6_page_sub", p=fmt(c6.SLOW_SHARE, 0, pct=True)))
fig.tight_layout()
plt.show()

# %% [markdown]
# With 30 calls, **45% of pages** meet at least one slow call ($1 - 0.98^{30}$). The more a system is split, the more
# opportunities it has to hit a rare case: this is one of the hidden prices of distributed architectures (chapters 9 and
# 18). The calculation assumes that slow calls are independent; if they all come from the same moment, fewer pages are
# affected, but more seriously.
#
# ## 3. Fixed threshold or model?
#
# A measure is only useful if someone reacts. When should the alarm ring? The reflex is to pick a number: "alert if fewer
# than 20 orders in ten minutes". Let us look at a day when, from 8 p.m. to 9:30 p.m., one order out of two disappears (an
# outage at one of the two payment providers).

# %%
history = c6.orders_history(np.random.default_rng(1))
low, middle, high = c6.model_band(history)
today, hour = history[-1], np.arange(c6.SLOTS) / 6
odd = (today < low) | (today > high)
fig, ax = plt.subplots(figsize=(11, 4.4))
ax.fill_between(hour, low, high, color=PRIMARY[200], lw=0, label=t("c6_band_model"))
ax.plot(hour, today, color=BLUE, lw=1.6, label=t("c6_band_seen"))
ax.scatter(hour[odd], today[odd], color=RED, s=42, zorder=5, label=t("c6_band_alarm"))
ax.axhline(20, color=INK2, lw=1, ls="--", label=t("c6_band_fixed"))
ax.set_xlim(0, 24)
ax.set_ylim(0)
ax.set_xticks(range(0, 25, 3))
ax.set_xlabel(t("c6_band_x"))
ax.set_ylabel(t("c6_band_y"))
ax.legend(loc="upper left")
title(ax, t("c6_band_title"), t("c6_band_sub"))
fig.tight_layout()
plt.show()
inside = odd[slice(*c6.INCIDENT)].sum()
print(t("c6_band_print", a=inside, n=c6.INCIDENT[1] - c6.INCIDENT[0], b=odd.sum() - inside))

# %% [markdown]
# **Reading.** During the incident, about sixty orders per slot remain: *more than at noon on an ordinary day*. A fixed
# threshold of 20 (dashes) does not react to the outage, and rings every night for nothing. No other number does better:
# the same level is normal at 10 p.m. and disastrous at 8:30 p.m. The green band knows what time it is. It is computed from
# the same weekday of the four previous weeks.
#
# When reality leaves the band, there are two explanations: the system is unwell, **or the model is wrong** (public
# holiday, exceptional concert). Both are good to know.
#
# | | Fixed threshold | Model |
# |---|---|---|
# | Advantage | understood in a second, nothing to maintain | follows hours and seasons, sees relative drops |
# | Drawback | blind to normal variations | needs a history, may learn an outage as normal |
# | Choose it for | absolute limits (disk full, 2 s budget) | volumes that follow people's lives |
#
# ## 4. Measuring structure: cyclomatic complexity
#
# Operation is measured from the outside. The structure of the code is measured from the inside, with blunter tools. The
# best known dates from 1976: Thomas McCabe's **cyclomatic complexity** (CC). The idea fits in one sentence: *how many
# independent paths go through this function?* Each path is a case to understand, and therefore to test.
#
# Here is a small function of Backbeat. The fee is €2, or €4 for an opening; a balcony seat costs non-members €1 more.

# %%
print(c6.FEE)
c6.draw_flow_graph()

# %% [markdown]
# **The calculation, by hand.** Draw one node per step or elementary condition, one edge per possible passage, then apply
# the formula $CC = E - N + 2$:
#
# $$CC = 10 - 7 + 2 = 5$$
#
# **The shortcut.** One plus the number of decision points: `if`, `for`, `if`, `and`, so $1 + 4 = 5$. Notice that the
# `and` counts: it hides a second question. (For a program made of $P$ separate pieces, the formula becomes
# $E - N + 2P$.)
#
# > **Intuition.** A maze with no junction has a complexity of 1: one cannot go wrong. Each junction adds one. The number
# > does not say whether the maze is *long*, only whether it is *tangled*.
#
# **Which threshold?** 10 is often quoted. Richards and Ford find that high and prefer to stay under 5. The better question
# is: is this complexity **essential** (the problem is complicated) or **accidental** (the solution is clumsy)? Here are two
# ways to write the same tax rule.

# %%
print(c6.TAX_IFS.split("    elif country")[0] + "    ...")
print(c6.TAX_TABLE)
ifs, table = (c6.load_function(src, "tax_rate") for src in (c6.TAX_IFS, c6.TAX_TABLE))
for key, src in (("c6_cc_ifs", c6.TAX_IFS), ("c6_cc_table", c6.TAX_TABLE)):
    print(t("c6_cc_line", name=t(key), c=cyclomatic_complexity(src)["tax_rate"]))
cases = list(product(["FR", "BE", "CA"], ["concert", "food", "other"]))
print(t("c6_cc_same", n=len(cases), k=sum(ifs(*c) == table(*c) for c in cases)))

# %% [markdown]
# Same behaviour, complexity 10 against 1. The complexity of the first version was accidental: it came from the way of
# writing, not from taxation. (The rates are simplified for the example.)
#
# But let us be honest about the **limit of the measure**: the second version did not make the nine cases disappear, it
# stored them in a table. The number no longer sees the data. A 400-line table that nobody proofread can be wrong with a
# complexity of 1.
#
# Complexity is less worrying when it is well tested. The Crap4J tool combines both: with a complexity $c$ and a share $p$
# of the code covered by tests,
#
# $$\mathrm{CRAP} = c^2 (1 - p)^3 + c$$

# %%
cover = np.linspace(0, 1, 101)
fig, ax = plt.subplots(figsize=(8.8, 4.5))
for cc, color, y in ((5, GREEN, 9), (15, BLUE, 68), (40, RED, 88)):
    ax.plot(100 * cover, c6.crap(cc, cover), color=color)
    x = {5: 12, 15: 18, 40: 72}[cc]
    ax.text(x, y, t("c6_crap_line", c=cc), color=color, fontweight="bold")
ax.axhline(30, color=INK2, ls="--", lw=1)
ax.text(99, 24.5, t("c6_crap_limit"), ha="right", color=INK2)
ax.set_ylim(0, 120)
ax.set_xlim(0, 100)
ax.set_xlabel(t("c6_crap_x"))
ax.set_ylabel(t("c6_crap_y"))
title(ax, t("c6_crap_title"), t("c6_crap_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** A function of complexity 5 stays acceptable even when barely tested. At 15, about 60% coverage is needed to
# get back under the threshold. At 40, **no** amount of testing is enough: the red curve ends at 40, above the line. The
# function must be split.
#
# ## 5. Measuring the team's work
#
# Some characteristics can be read in the way people work. **Testability** is approached through test coverage;
# **deployability** through the duration of a release, the share of failed releases and the number of defects they cause.
#
# Coverage is the most widely used, and the most misleading. It says which lines were *executed*, not whether anyone
# *checked* the result. To prove it, let us take a refund function and inject every possible small bug: `>=` becomes `>`, 30
# becomes 31, a condition is inverted... This is **mutation testing**. A good test suite must fail on each damaged version.

# %%
print(c6.REFUND)
names = list(c6.SUITES)
cov = [100 * c6.line_coverage(c6.REFUND, s) for s in c6.SUITES.values()]
kill = [100 * c6.killed_share(s) for s in c6.SUITES.values()]
fig, ax = plt.subplots(figsize=(9.2, 4))
x = np.arange(3)
for dx, values, color, key in ((-0.19, cov, GRAY, "c6_mut_cov"), (0.19, kill, GREEN, "c6_mut_kill")):
    ax.bar(x + dx, values, 0.36, color=color, label=t(key))
    for xi, v in zip(x + dx, values):
        ax.text(xi, v + 2, fmt(v / 100, 0, pct=True), ha="center", fontweight="bold")
ax.set_xticks(x, [t(f"c6_mut_{n}") for n in names])
ax.set_ylim(0, 135)
ax.set_yticks([0, 50, 100])
ax.grid(axis="x", visible=False)
ax.legend(loc="upper left", ncols=2)
title(ax, t("c6_mut_title"), t("c6_mut_sub", n=len(c6.mutants(c6.REFUND))))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** Three times 100% coverage; 0%, 50% and 100% of bugs detected. The first suite calls the function and does not
# look at the answer. The third checks exact values **at the boundaries** (30 days, 29 days).
#
# Mutation testing measures what we really care about, but it runs the whole suite again for each injected bug: on a large
# project, it is kept for critical modules such as payments.
#
# ## 6. When the measure becomes a goal
#
# The following idea is credited to the economist Charles Goodhart: *when a measure becomes a target, it ceases to be a good
# measure.* Demanding "80% coverage" produces tests that check nothing. Demanding "complexity below 5" produces functions
# that are split at random. Four safeguards:
#
# - **explain** what the measure protects before imposing it;
# - measure in **pairs** that watch each other: release speed *and* failed releases, coverage *and* mutants;
# - look at the **trend** rather than the value;
# - **remove** a measure that no longer triggers any decision.
#
# **Perspectives.** Measures are alive: web teams now track the first display or the weight of a page, because that is where
# mobile visitors are lost. Others track the cost or the energy per purchase. And code written by generative AI assistants
# makes structural measures even more useful: the authors note that these tools readily solve problems by brute force, at the
# price of accidental complexity.
#
# > **Key takeaway.** A characteristic without a shared number is an opinion. The average hides rare cases: look at
# > percentiles, and count in pages, not in requests. Cyclomatic complexity counts paths; it does not tell essential from
# > accidental. Coverage says what is executed, not what is checked. No measure replaces judgement; it gives it something to
# > stand on.
#
# **Next:** [lecture 2, governing with fitness functions](06_lecture_2_fitness_functions.ipynb).
