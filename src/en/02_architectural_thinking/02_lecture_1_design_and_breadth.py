# %% [markdown]
# # Chapter 2 - Lecture 1: architecture, design and breadth of knowledge
#
# [Version française](../../fr/02_architectural_thinking/02_lecture_1_design_and_breadth.ipynb)
#
# Thinking like an architect does not mean drawing more diagrams. It means looking at a problem from another angle:
# *what will be hard to change? which solutions have we not considered? what do we lose by choosing this one?* This
# first lecture deals with the first two questions. The second one deals with the third.
#
# Outline:
# 1. Architecture or design? A range and three criteria
# 2. Measuring effort: who relies on what I change?
# 3. The knowledge pyramid
# 4. Why breadth matters more than depth, and up to where
# 5. The frozen caveman
# 6. Twenty minutes a day
# 7. The personal radar
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 2. The text, figures,
# data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import backbeat
from archkit import ch02_thinking as c2
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, INK2, NEUTRAL, RED
set_style()

# %% [markdown]
# ## 1. Architecture or design?
#
# **The problem.** At Backbeat, a developer wants to change the format of the barcode printed on tickets. Is this an
# architecture decision? The question is not academic: it tells *who* should be consulted, and *how much time* it is
# reasonable to spend on it.
#
# **The intuition.** In a house, the number of floors is architecture, the colour of the walls is decoration. In between
# there is the partition wall that you can knock down over a weekend, provided it holds nothing up. Software is full of
# such walls.
#
# **The three criteria.** Richards and Ford suggest three questions. The more the answer is "a lot", the more the
# decision belongs to architecture.
#
# | Criterion | Question to ask | Closer to design | Closer to architecture |
# |---|---|---|---|
# | Strategic scope | How much thought, how many people, how many years? | alone, in ten minutes | several teams, for a long time |
# | Effort | What does a change of mind cost? | an hour | several months |
# | Weight of the trade-offs | What do we lose with each option? | almost nothing | a lot, whatever we choose |
#
# Let us score eight Backbeat decisions from 0 to 10 on each criterion.

# %%
c2.spectrum_figure()

# %% [markdown]
# **Reading the figure.** The large dot is the mean of the three criteria, the grey line shows their spread.
#
# - At the bottom and at the top, the three criteria agree. Nobody will debate the colour of the button, and nobody will
#   move to microservices on a Friday evening.
# - The **barcode** is the instructive case. Its trade-offs are modest (4), so one would happily file it under "design".
#   But the ticket readers of every venue rely on this format: changing one's mind is expensive (9). *A detail becomes
#   an architecture question when others depend on it.*
# - The **framework of the sales pages** sits in the middle. The book does not say that we must settle the matter: it says
#   that the position on the range helps to choose who decides.
#
# > **What is the range for?** Near design, the team decides alone. Near architecture, the decision is written down and
# > people are consulted. In the middle, we decide *together*. An architect who pulls everything up becomes a bottleneck;
# > an architect who lets the barcode slip through regrets it for a long time.
#
# **Limits.** The scores are subjective. Their role is not to give an exact result but to make disagreements visible: if
# you score 3 where your colleague scores 9, you have just found the real topic of the meeting.
#
# ## 2. Measuring effort: who relies on what I change?
#
# Martin Fowler made a phrase popular: architecture is the things that are hard to change. Where does that difficulty come
# from? Largely from **dependencies**. In the graph of Backbeat's modules, let us count, for each module, those that call
# it (they will have to be adapted) and those that depend on it indirectly (they will have to be tested again).

# %%
ripple = c2.ripple(backbeat.graph())
names = sorted(ripple, key=lambda n: (sum(ripple[n]), ripple[n][0]))
direct, indirect = (np.array([ripple[n][k] for n in names]) for k in (0, 1))
fig, ax = plt.subplots(figsize=(9, 4.2))
ax.barh(range(len(names)), direct, color=GREEN, label=t("c2_ripple_direct"))
ax.barh(range(len(names)), indirect, left=direct, color=NEUTRAL[300], label=t("c2_ripple_indirect"))
ax.set_yticks(range(len(names)), [t("bb_" + n) for n in names])
ax.set_xlabel(t("c2_ripple_x"))
ax.set_xticks(range(0, 6))
ax.grid(axis="y", visible=False)
ax.legend(loc="lower right")
title(ax, t("c2_ripple_title"), t("c2_ripple_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** Changing the interface of Catalogue means adapting 3 modules and testing 2 more: over half of the
# application. Changing Reporting disturbs nobody. The same technical change (renaming a field, for example) is therefore
# design in Reporting, and almost architecture in Catalogue.
#
# **A practical consequence.** Effort is not a fatality. By placing a stable contract in front of Catalogue, we make its
# inside easy to change. We will dig into this idea in chapter 3: **dividing well means turning architecture decisions into
# design decisions.**
#
# ## 3. The knowledge pyramid
#
# Now the second question: which solutions have we not considered? We can only choose among what we know. The book arranges
# all technical knowledge in a pyramid with three levels:
#
# - **what I can do**: I use it, I can help a colleague out;
# - **what I know about but cannot do**: I know it exists, what it is for, when to think of it. For example, I know that an
#   in-memory data grid absorbs peaks, without ever having installed one;
# - **what I do not know exists**: by far the largest level, and the most awkward, since we cannot even search for
#   something whose name we do not know.

# %%
fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
c2.pyramid(axes[0], known=0.34, aware=0.16, main=t("c2_pyr_dev"))
c2.pyramid(axes[1], known=0.20, aware=0.52, main=t("c2_pyr_archi"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** The height of the tip is technical **depth**: how well I master my topics. The width, taken at the
# base of the middle level, is technical **breadth**: how many topics I can bring up at the right moment.
#
# Two things change when someone becomes an architect. The tip shrinks: every skill needs upkeep, and nobody can keep
# everything up. The middle level widens: that is where the options to suggest are found. Giving up depth is hard, because
# people are often promoted *thanks to* their depth.
#
# Two pitfalls await:
#
# - **trying to stay an expert in everything**: exhausting, and one ends up average everywhere;
# - **believing one is still an expert**: the knowledge has aged, the confidence has not.
#
# ## 4. Why breadth matters more, and up to where
#
# "Breadth matters more": is it true, or just a nice phrase? Let us build a small model to put it to the test.
#
# - There are 60 techniques. For each problem, each one fits more or less well (a random score between 0 and 1).
# - A person has a **fixed learning budget**, spread over $b$ techniques.
# - They can only choose among these $b$ techniques, and they judge them with an error that grows as their knowledge gets
#   thinner.
# - The **architect** chooses, then a team builds. The **developer** chooses and builds alone: the result then also depends
#   on their mastery.
#
# The judgement error follows $\sigma / \sqrt{h}$, where $h$ is the number of hours per technique, and mastery is
# $1 - e^{-h/10}$. These forms and their parameters are invented; only the shape of the curves matters here.

# %%
breadths = np.array([1, 2, 3, 4, 5, 6, 8, 10, 12, 16, 20, 30, 40, 60])
values = np.array([c2.breadth_value(b, np.random.default_rng(1)) for b in breadths])
fig, ax = plt.subplots(figsize=(9, 4.4))
for k, (key, color, label_at) in enumerate((("choose", GREEN, (45, 0.80)), ("build", BLUE, (26, 0.38)))):
    ax.plot(breadths, values[:, k], color=color, marker="o")
    best = values[:, k].argmax()
    ax.scatter(breadths[best], values[best, k], s=170, facecolors="none", edgecolors=AMBER, lw=2, zorder=5)
    ax.text(*label_at, t(f"c2_brd_{key}"), color=color, ha="center", va="center", fontsize=9.5)
ax.set_xscale("log")
ax.set_xticks([1, 2, 3, 5, 8, 12, 20, 30, 60], ["1", "2", "3", "5", "8", "12", "20", "30", "60"])
ax.minorticks_off()
ax.set_ylim(0, 0.9)
ax.set_xlabel(t("c2_brd_x"))
ax.set_ylabel(t("c2_brd_y"))
title(ax, t("c2_brd_title"), t("c2_brd_sub"))
fig.tight_layout()
plt.show()
print(t("c2_p_choose", a=fmt(values[0, 0]), b=fmt(values[6, 0]), c=fmt(values[-1, 0]), d=fmt(values[2, 1])))

# %% [markdown]
# **Reading the figure.** The amber circles mark the maxima.
#
# - For **choosing** (green), going from one technique to five or eight changes everything: the value climbs from 0.50 to
#   0.76. The expert in a single technique suggests it for every problem, whether it fits or not.
# - For **choosing and building alone** (blue), the optimum lies much further left, around 3 techniques. So the developer is
#   right to go deep: it is not the same job.
# - Beyond twenty techniques or so, the green curve **comes back down**. After skimming everything, one can no longer tell
#   what fits. *Breadth without any depth is not worth much.*
#
# So the model qualifies the book's phrase: the architect must be broad, but deep enough to judge. It also ignores an
# important point: we can **ask** an expert. Knowing that a solution exists, and knowing someone who masters it, is often
# enough.
#
# | | Depth | Breadth |
# |---|---|---|
# | Advantage | we build fast and well, we can troubleshoot | we see several solutions, we avoid the reflex solution |
# | Drawback | goes stale, pushes us to solve everything with the same tool | superficial: risk of judging on reputation |
# | Priority when | we build | we choose for others |
# | The right safeguard | look outside from time to time | keep one or two deep topics, build prototypes |
#
# ## 5. The frozen caveman
#
# The book describes a delightful failing: the architect who, on every project, comes back to *their* old fright. Its
# authors call it the **frozen caveman**: he froze on the day he got burnt.
#
# At Backbeat, a club lost its connection one evening, years ago. The audience got angry, the owner phoned. Ever since,
# every meeting stops at the same question: "**and what if a club loses its connection?**" Let us compare what frightens
# and what costs. The expected cost of a risk is its yearly frequency multiplied by the cost of one incident.

# %%
by_fear = sorted(c2.RISKS, key=lambda r: -c2.RISKS[r][2])
by_cost = sorted(c2.RISKS, key=lambda r: -c2.exposure(r))
fig, ax = plt.subplots(figsize=(10.5, 4.4))
for name in c2.RISKS:
    a, b = by_fear.index(name), by_cost.index(name)
    color = RED if b - a >= 3 else (GREEN if a - b >= 2 else NEUTRAL[400])
    ax.plot([0, 1], [a, b], color=color, lw=2.6, marker="o", ms=9)
    ax.text(-0.04, a, t(f"c2_risk_{name}"), ha="right", va="center", fontsize=9.5)
    cost = fmt(c2.exposure(name), 1 if c2.exposure(name) < 1 else 0)
    ax.text(1.04, b, t("c2_risk_cost", name=t(f"c2_risk_{name}"), v=cost), va="center", fontsize=9.5)
ax.text(0, -0.75, t("c2_fear_left"), ha="center", color=INK2, fontweight="bold")
ax.text(1, -0.75, t("c2_fear_right"), ha="center", color=INK2, fontweight="bold")
ax.set_xlim(-0.75, 1.95)
ax.set_ylim(5.5, -1.1)
ax.axis("off")
title(ax, t("c2_fear_title"), t("c2_fear_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** The club's connection comes first among fears and **last** among costs: 0.4 thousand euros a year
# (once every twenty years, 8,000 euros). The failed release, which is seldom discussed, costs 48,000 euros a year, because
# it happens every month.
#
# > **Beware of the hasty conclusion.** A low expected cost does not allow us to ignore a risk of which a single occurrence
# > would kill the company: an average says nothing about survival. And the experience of a real incident is precious. What
# > is frozen is not asking the question, it is never updating the answer.
#
# **An antidote.** Turn the sentence "what if...?" into two numbers, however rough: how many times a year, and how much it
# costs. Chapter 22 makes a method of it.
#
# ## 6. Twenty minutes a day
#
# How can we widen our knowledge while already working full time? The authors follow a simple rule: **at least twenty minutes
# a day** spent discovering something, preferably in the morning, *before* opening the mailbox. Once the first message has
# been read, the day belongs to others.
#
# Twenty minutes over 220 working days makes 73 hours a year, or about two weeks. Let us compare three rhythms, assuming
# that it takes 2 hours to discover a topic, and that half of them are forgotten after a year.

# %%
rhythms = {
    "daily": (GREEN, lambda day: 1 / 3),
    "block": (BLUE, lambda day: 220 / 3 / 5 if day < 5 else 0),
    "conf": (AMBER, lambda day: 8 if day < 3 else 0),
}
fig, ax = plt.subplots(figsize=(9.5, 4.4))
for name, (color, hours) in rhythms.items():
    years, topics = c2.topics_known(hours)
    ax.plot(years, topics, color=color, label=t(f"c2_min_{name}"))
    last = topics[years > 3]
    print(t("c2_p_topics", name=t(f"c2_min_{name}"), low=fmt(last.min(), 0), high=fmt(last.max(), 0),
            mean=fmt(last.mean(), 0)))
ax.set_xlabel(t("c2_min_x"))
ax.set_ylabel(t("c2_min_y"))
ax.set_ylim(0, 95)
ax.set_xticks(range(5))
ax.legend(loc="upper left", ncols=3, columnspacing=1.2, handlelength=1.4)
title(ax, t("c2_min_title"), t("c2_min_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** The green curve levels off: we learn as much as we forget. **Without upkeep, nothing is acquired for
# good**, there is only a cruising level.
#
# The model holds a surprise. For the same number of hours, one intensive week (blue) gives on average *as much* as the
# daily habit: it climbs higher, then falls back. So regularity is not magic in itself. Its real advantage lies elsewhere,
# and the model does not see it: **the intensive week never happens**. What really happens looks more like the amber curve:
# three days of conference, then nothing, and a level three times lower.
#
# **What to read for twenty minutes?** The book mentions InfoQ, the DZone reference cards and the Thoughtworks Technology
# Radar. A good reflex: during the day, write down every unknown word heard in a meeting, and clear up just one of them the
# next morning. It then moves from "I do not know this exists" to "I know this exists".
#
# ## 7. The personal radar
#
# Twenty minutes, yes, but **on what**? Without an explicit choice, we follow fashion or our employer. We also live in a
# bubble: everyone around us uses the same technology, so it feels eternal. Neal Ford tells how he saw a whole body of
# know-how (the Clipper tool) lose its value in a short time.
#
# Thoughtworks publishes a *Technology Radar* with four quadrants and four rings. The book suggests keeping a personal
# version of it, adapting the meaning of the rings:
#
# | Ring | Personal meaning | What I do with it |
# |---|---|---|
# | Adopt | what excites me and what I recommend | I use it, I teach it |
# | Trial | under active experimentation | a prototype, a small risk-free project |
# | Assess | promising, not looked at yet | a twenty-minute session |
# | Hold | not to be started any more, *bad habits included* | I move away from it |

# %%
c2.radar_figure()

# %% [markdown]
# **Reading the figure.** Three remarks about this imaginary radar:
#
# - each quadrant contains at least one dot to **assess**: this is the reserve for the next sessions;
# - the **in-memory data grid** (dot 4) is there because festival openings are a problem: a useful radar starts from the
#   problems ahead, not only from novelties;
# - the **hold** ring contains a habit (forum debates), not only technologies.
#
# The book advises managing this portfolio like a financial one: **diversify**. Skills in high demand, safe but ordinary, and
# a few bets. Exercise B3 offers an automatic check of this balance.
#
# **Limits and perspectives.** A radar is a dated opinion. Without a review (twice a year, for example), it becomes a frozen
# caveman in its turn. At the scale of a company, the same tool helps to limit sprawl; it can also be used to forbid. Its
# value lies above all in the **discussion** it triggers.
#
# > **Key takeaway.** Architecture and design form a range; strategic scope, effort and weight of the trade-offs tell where we
# > stand on it. Effort comes mostly from those who depend on us. The architect trades part of their depth for breadth,
# > without losing it altogether. This breadth needs upkeep: twenty minutes a day, and a radar to choose what to look at.
#
# **Next:** [lecture 2, trade-offs and the place of code](02_lecture_2_trade_offs_and_coding.ipynb).
