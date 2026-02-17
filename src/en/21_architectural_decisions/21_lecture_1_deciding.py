# %% [markdown]
# # Chapter 21 - Lecture 1: deciding, and keeping the decision alive
#
# [Version française](../../fr/21_architectural_decisions/21_lecture_1_deciding.ipynb)
#
# An architect is judged on decisions. Yet deciding well is not enough. A decision can come too late, be rediscussed forever,
# or get lost in a mailbox. This lecture studies these three failures, with small models to measure what they cost.
# [Lecture 2](21_lecture_2_decision_records.ipynb) builds the tool that prevents them: the decision register.
#
# Outline:
# 1. Three traps in a chain
# 2. Covering your assets, or the last responsible moment
# 3. Groundhog Day, or why the why matters
# 4. Email-driven architecture
# 5. Which decisions are really architectural?
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 21. The text, figures, data and
# simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch21_decisions as c21
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, label_line, GREEN, BLUE, AMBER, RED, BG, INK, INK2, NEUTRAL, SEQ
set_style()

# %% [markdown]
# ## 1. Three traps in a chain
#
# An **antipattern** is a way of doing things that looks good at first and ends badly, again and again. The book describes three
# around decisions. What is special about them: you fall into the second one *because* you got out of the first.

# %%
d = Diagram(12.4, 4.6, title=t("c21_anti_title"), subtitle=t("c21_anti_sub"))
previous = None
for i in range(3):
    x = 2.1 + 4.1 * i
    trap = d.box(x, 3.6, t(f"c21_anti_{i}"), w=3.5, h=1.1, kind="danger")
    cure = d.box(x, 1.2, t(f"c21_anti_c{i}"), w=2.9, h=1.3, kind="primary")
    d.arrow(trap, cure)
    if previous:
        d.arrow(previous, trap, src="right", dst="left")
    previous = cure
d.show()

# %% [markdown]
# As long as nobody decides, nobody objects. As soon as you decide, people ask "why?". And once the why is finally written,
# people still have to know where to read it.
#
# ## 2. Covering your assets, or the last responsible moment
#
# The first trap is called *Covering Your Assets*: for fear of being wrong, the decision is put off. At the other extreme,
# deciding on the first day means deciding without knowing anything. In between there is a **last responsible moment**: late
# enough to have learnt something, early enough not to block anyone.
#
# **A small model.** Backbeat hesitates between two options. One is better, but we do not know which; the gap between them is
# around €200k. Each week of study brings one measurement of this gap, a very imprecise one. We will choose the option that looks
# best. Two quantities pull in opposite directions:
#
# - the **risk**, that is, the average loss due to a wrong choice. It falls with time, quickly then slowly;
# - the **cost of waiting**, €4k per week: work that is blocked, or done twice.

# %%
weeks = np.linspace(0, 24, 241)
risk, wait, total = c21.expected_regret(weeks), 4 * weeks, c21.total_cost(weeks)
low, cross = c21.best_week(), c21.crossing_week()
fig, ax = plt.subplots(figsize=(9.6, 4.8))
for y, color, key, ls in ((risk, RED, "risk", "-"), (wait, BLUE, "wait", "-"), (total, INK2, "sum", "--")):
    ax.plot(weeks, y, color=color, ls=ls)
    label_line(ax, weeks[-1], y[-1], t(f"c21_lrm_{key}"), color=color)
for w, y, key, dy in ((low, c21.total_cost(low), "min", 24), (cross, 4 * cross, "cross", -44)):
    ax.scatter([w], [y], s=80, color=AMBER, zorder=5)
    ax.annotate(t(f"c21_lrm_{key}", w=fmt(w, 1)), (w, y), xytext=(6, dy), textcoords="offset points", color=AMBER, fontsize=9.5)
ax.set_xlim(0, 29)
ax.set_ylim(0, 115)
ax.set_xlabel(t("c21_lrm_x"))
ax.set_ylabel(t("c21_lrm_y"))
title(ax, t("c21_lrm_title"), t("c21_lrm_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** The book places the right moment at the **crossing** of the two curves, here around 6.8 weeks. Our model
# shows a nuance: the lowest total comes a little earlier, at 3.8 weeks. At that point, one more week brings exactly what it costs.
# The crossing is still a good landmark, easy to explain, and the error is small: €55k instead of 52. The main point is
# elsewhere: **deciding at once costs €80k, waiting for twenty weeks costs 94**. The two excesses are as bad as each other.
#
# The number of weeks is in no way universal. It depends on what is at stake and on the price of waiting.

# %%
stakes, delays = [25, 50, 100, 200, 400, 800], [1, 2, 4, 8, 16]
m = np.array([[c21.best_week(stakes=s, delay=c) for s in stakes] for c in delays])
fig, ax = plt.subplots(figsize=(8.6, 4.4))
ax.imshow(np.sqrt(m), cmap=SEQ, vmin=0, vmax=7, aspect="auto", origin="lower")
for (i, j), v in np.ndenumerate(m):
    ax.text(j, i, fmt(v, 1), ha="center", va="center", color=BG if v > 9 else INK)
ax.set_xticks(range(len(stakes)), stakes)
ax.set_yticks(range(len(delays)), delays)
ax.set_xlabel(t("c21_heat_x"))
ax.set_ylabel(t("c21_heat_y"))
ax.grid(False)
ax.spines[:].set_visible(False)
ax.tick_params(length=0)
title(ax, t("c21_heat_title"), t("c21_heat_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** At the bottom right, the stakes are high and waiting bothers nobody: you can study for months. At the top
# left, hesitating costs more than being wrong: decide within the day. From €25k to €800k at stake, for the same waiting cost of
# €4k, the delay goes from one day to three months.
#
# > **Two levers, not one.** You can wait, but you can also **lower the stakes** (make the decision reversible: an interface in front
# > of the database) or **learn faster** (a prototype, the opinion of the team that will write the code). These two levers move the
# > red curve instead of putting up with it. Exercise B4 puts a price on a prototype.
#
# Working with the teams is not a matter of politeness: they know things the architect does not. An example at Backbeat: "each
# service will keep a copy of the catalogue in memory". A fine idea, until the Tickets team points out that its twenty instances only
# have 256 MB each. Said on the second day, the remark changes a sentence; said after three months, it changes the code.
#
# ## 3. Groundhog Day, or why the why matters
#
# In the film *Groundhog Day* (1993), the hero lives the same day again and again. In architecture, it is the same **meeting** that
# comes back: nobody remembers why the decision was made, so it is discussed again.
#
# **A small model.** Backbeat makes one decision per month. Every month, each decision has a 5% chance of being questioned on
# technical grounds, and 3% on business grounds ("why are we paying for this?"). If the answer is written, reading it takes half an
# hour. If not, it takes a meeting of six people for an hour and a half. Writing a decision takes three hours.

# %%
months = np.arange(1, 37)
fig, ax = plt.subplots(figsize=(9.6, 4.4))
for written, key, color in (((), "none", RED), (("technical",), "tech", AMBER), (("technical", "business"), "both", GREEN)):
    hours = c21.groundhog(written)
    ax.plot(months, hours, color=color)
    label_line(ax, 36, hours[-1], f"{t(f'c21_ground_{key}')} ({fmt(hours[-1], 0)})", color=color)
ax.set_xlim(0, 50)
ax.set_xticks(range(0, 37, 6))
ax.set_xlabel(t("c21_ground_x"))
ax.set_ylabel(t("c21_ground_y"))
title(ax, t("c21_ground_title"), t("c21_ground_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** At first, writing costs *more*: the red curve is below the others for the first few months. This is why the
# practice is so often abandoned. Then the questions pile up with the number of decisions. After three years: 484 hours with nothing
# written, 307 with only the technical reason, 135 with both reasons.
#
# The model is cautious: it leaves out the most expensive case, when a decision is **undone** because nobody knew why it was there. It
# is also a little optimistic: it assumes that people find, and believe, what is written.
#
# ### Two reasons, not one
#
# A technical reason is not enough. "The services will be decoupled" does not say why the company should pay.

# %%
d = Diagram(11, 5.6, title=t("c21_why_title"), subtitle=t("c21_why_sub"))
previous = None
for i, kind in enumerate(("neutral", "blue", "blue", "primary", "dark")):
    box = d.box(4.6, 0.55 + 1.1 * i, t(f"c21_why_{i}"), w=6.6, h=0.7, kind=kind, bold=i == 4)
    if previous:
        d.arrow(previous, box)
    previous = box
for key, y in (("l0", 0.55), ("l1", 2.2), ("l2", 4.4)):
    d.text(8.3, y, t(f"c21_why_{key}"), ha="left", fontsize=10.5, fontweight="bold")
d.show()

# %% [markdown]
# We climb step by step to a value that the company recognises. Four of them keep coming back:
#
# | Business value | Example at Backbeat |
# |---|---|
# | Cost | the in-memory grid is only rented on opening days |
# | Time to market | a venue opened in two days instead of three weeks |
# | Customer satisfaction | the seating page no longer gets stuck |
# | Positioning | being the only one to guarantee a festival opening without an outage |
#
# **Choose the right value for the right audience.** An argument about savings leaves management cold when it is fighting to open
# before a competitor. And if no step leads to a business value, the conclusion is not "we must argue better" but: **should this
# decision really be made?**
#
# ## 4. Email-driven architecture
#
# Third trap: the decision is made, justified... and sent in an e-mail. E-mail is an excellent way to **notify** and a very poor way
# to **store**.

# %%
fig, axes = plt.subplots(1, 2, figsize=(12.4, 4.6))
for ax, register, key in zip(axes, (False, True), ("a", "b")):
    d = Diagram(6.6, 4.5, title=t(f"c21_mail_{key}"), ax=ax)
    d.ax.title.set_fontsize(11)
    c21.draw_mail(d, register)
    d.check()
fig.tight_layout()
plt.show()

# %% [markdown]
# On the left, the text is copied into every mailbox. When the decision changes, one person keeps the old version, another receives
# the new one, and the person who has just arrived has nothing. On the right, the e-mail only contains a **link**: everyone reads the
# same document, always up to date.
#
# Let us simulate 40 people for two years. Eight in ten read an announcement e-mail. Every month, 3% of the people are replaced and 10%
# look the decision up: in their mailbox (where they find one of the e-mails, at random) or in the register. In month 10, the decision
# is replaced.

# %%
fig, ax = plt.subplots(figsize=(9.6, 4.3))
x = np.arange(24)
for register, key, color in ((True, "reg", GREEN), (False, "mail", RED)):
    y = 100 * c21.spread(register)
    ax.plot(x, y, color=color, marker="o", ms=4)
    label_line(ax, x[-1], y[-1], f"{t(f'c21_spread_{key}')} ({fmt(y[-1], 0)})", color=color, dx=8)
ax.axvline(10, color=NEUTRAL[400], ls="--", lw=1.2)
ax.text(10.2, 97, t("c21_spread_change"), color=INK2, fontsize=9, va="top")
ax.set_xlim(-0.5, 31)
ax.set_ylim(40, 100)
ax.set_xticks(range(0, 25, 4))
ax.set_xlabel(t("c21_ground_x"))
ax.set_ylabel(t("c21_spread_y"))
title(ax, t("c21_spread_title"), t("c21_spread_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** For the first ten months, the two methods look alike: this is what makes the trap discreet. After the
# change, the red curve sinks to 52%, because people in good faith find **the old e-mail**. With a register, we stay around 79%. Not
# 100%: a register that nobody consults notifies nobody. Reading it must also become natural (a link from the code, an automatic
# check).
#
# **Writing the announcement.** Three elements are enough: the subject, why it concerns the recipient, and the link.
#
# > *Hello Tom, a decision has just changed the way the mobile application receives the catalogue, and it affects your team. Everything
# > is here: [link]. Tell me before Thursday if anything blocks you.*
#
# The content of the decision is **not** there, on purpose. And if you cannot manage to write "it affects your team because...", then
# that person does not need the message.
#
# ## 5. Which decisions are really architectural?
#
# People often say: "choosing a product is a technical decision, not an architecture decision". This is false as soon as the product
# carries an important characteristic. Michael Nygard offers a test: a decision is **architecturally significant** if it affects at
# least one of these five factors.
#
# | Factor | Question | Example |
# |---|---|---|
# | Structure | does it change the shape of the system? | sharing code between two services |
# | Characteristics | does it change a quality that matters? | a faster protocol, if speed matters |
# | Dependencies | does it create or remove a link? | calling Payments from a new service |
# | Interfaces | does it change the way parts talk? | a policy for removing an API field |
# | Construction techniques | does it change the way we build and release? | a mandatory load test |

# %%
names = list(c21.DECISIONS)
fig, ax = plt.subplots(figsize=(10.6, 5))
for i, name in enumerate(names):
    for j, factor in enumerate(c21.FACTORS):
        hit = factor in c21.DECISIONS[name]
        ax.scatter(j, i, s=190, color=GREEN if hit else BG, edgecolors=GREEN if hit else NEUTRAL[300], lw=1.4, zorder=3)
ax.axhline(6.5, color=NEUTRAL[400], ls="--", lw=1.2)
ax.set_yticks(range(len(names)), [t(f"c21_d_{n}") for n in names])
ax.set_xticks(range(5), [t(f"c21_f_{f}") for f in c21.FACTORS])
ax.set_xlim(-0.5, 4.5)
ax.set_ylim(len(names) - 0.4, -0.6)
ax.tick_params(length=0)
ax.spines[:].set_visible(False)
title(ax, t("c21_sig_title"), t("c21_sig_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **The context can overturn everything.** "Change the JSON library" has no dot here. But if Backbeat processed a million messages per
# minute, this library would affect performance, hence a characteristic that matters. Same choice, other context, other answer.
#
# **Advantage of the test**: it avoids two excesses, the architect who picks the colour of the buttons and the one who lets an API
# contract slip through. **Limit**: it says *whether* the decision deserves the architect's attention, not *how much*. For that, go
# back to the stakes and to reversibility (part 2).
#
# > **Key takeaway.** A good decision is made **at the right moment** (when waiting costs more than what it teaches), **justified
# > twice** (technical and business), **stored in one place** and announced with a link to those it affects. A decision is architectural
# > when it affects the structure, a characteristic, a dependency, an interface or the way we build.
#
# **Next:** [lecture 2, the decision register](21_lecture_2_decision_records.ipynb).
