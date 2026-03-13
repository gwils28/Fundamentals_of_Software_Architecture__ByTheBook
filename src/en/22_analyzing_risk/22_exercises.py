# %% [markdown]
# # Chapter 22 - Exercises
#
# [Version française](../../fr/22_analyzing_risk/22_exercises.ipynb)
#
# Part A answers the discussion questions that the book asks for this chapter (rephrased here). Part B offers original exercises, which follow
# the plan **problem, reminders, solution, check, key takeaway**.
#
# | Exercise | Subject | Notion |
# |---|---|---|
# | A1 to A6 | Questions from the book | matrix, risk storming, unknown |
# | B1 | Rate six situations | impact, likelihood |
# | B2 | Run a session | consensus |
# | B3 | The availability chain of a purchase | SLA, calculation |
# | B4 | Share out €100k | mitigation |
# | B5 | An iteration that is too risky | risk of stories |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch22_risk as c22
from archkit import sim
from archkit.plotting import set_style, title, GREEN, AMBER, RED, INK2, NEUTRAL
set_style()

# %% [markdown]
# ## Part A - Questions from the book
#
# **A1. What are the two dimensions of the risk matrix?**
#
# The **impact** if the risk comes true, and the **likelihood** that it does. Each goes from 1 to 3 and the two are multiplied: 1 and 2 are low, 3 and 4
# medium, 6 and 9 high.
#
# **A2. Describe the three activities of risk storming.**
#
# 1. **Identification**: each person, alone, rates the risks of the diagram with the matrix.
# 2. **Consensus**: all the notes are put on the diagram, and the gaps are discussed until people agree.
# 3. **Mitigation**: together, people look for architecture changes that lower the risks, put a price on them, and the business owners arbitrate.
#
# **A3. Why does it take several people?**
#
# Because one person alone forgets risks, and nobody knows every part of the system in detail. Developers bring the experience of what breaks. They also
# leave with a better understanding of the architecture.
#
# **A4. Why must identification be an individual activity?**
#
# So that opinions do not influence one another. A first score announced aloud pulls the next ones, and attention goes to a single place in the
# diagram. In the simulation of lecture 2, a lone warning is always heard in silence, and in fewer than one session out of two when people give an
# average weight of 0.5 to what they hear.
#
# **A5. Three participants rate a risk as high (6), a fourth one rates it as medium (3). What do you do?**
#
# Neither vote nor average: **ask each one to explain their score**, separating impact and likelihood. 6 may come from 3 × 2 and 3 from 3 × 1: then the
# disagreement is only about likelihood. Maybe the fourth person knows about a protection that the others ignore; maybe they lack a piece of
# information. Keep the score that everyone can defend, and write down why. If the doubt about likelihood remains, keep the higher one.
#
# **A6. What score should a technology get when it is unknown or unproven?**
#
# **9**, the highest. You can estimate neither what may break, nor how often. The score will go down with experience: a prototype, some training, a first
# use where little is at stake.

# %% [markdown]
# ## Part B - Exercises
#
# ### Exercise B1 - Rate six situations
#
# **Problem.** Give an impact and a likelihood to each of these situations, then rank them.
#
# 1. The e-mail provider is down for an hour. Messages wait in a durable queue.
# 2. An employee who has left the company keeps their access to venue management. No procedure removes it.
# 3. The settlement calculation rounds badly: a few cents of difference per venue, every night.
# 4. The team wants to use a database that nobody has ever operated.
# 5. A meteor destroys the main data centre; data are copied elsewhere every hour.
# 6. The bank's new contract mentions no rate limit.
#
# **Reminders.** Impact first. If the likelihood is unknown: 3. If the technology is unknown: 9.

# %%
answers = [(1, 2), (3, 3), (2, 3), (3, 3), (3, 1), (3, 3)]
for k, (impact, likelihood) in enumerate(answers, start=1):
    value = impact * likelihood
    print(t("c22_x_cell", n=k, score=value, level=t(f"c22_{c22.level(value)}")))

# %% [markdown]
# **Solution.** Let us discuss the delicate cases.
#
# - **2**: without a procedure, it is almost certain that an old account is lying around. Impact 3, because this account can cancel a concert.
# - **3**: each difference is tiny, but it happens **every time** and touches the venues' trust. Impact 2, likelihood 3.
# - **5**: the event is spectacular and very unlikely. 3 × 1 = 3. The spectacular attracts more attention than the everyday: this is the trap of the
#   exercise.
# - **6**: information is missing. Write 3, and send a message to the bank. The score may drop the next day.
#
# **Check.** Your 3 where we wrote 2 is not a mistake. Can you defend it in one sentence? Does a colleague who chose 2 understand why? That is all we ask
# of a score.
#
# > **Key takeaway.** Three of these six risks (2, 4, 6) are worth 9 because we **do not know** or because **nothing is planned**. They are also the
# > cheapest to bring down: a procedure, a trial, an e-mail.
#
# ### Exercise B2 - Run a session
#
# **Problem.** "Data integrity" session. Here are the notes on the wall. In which order should the components be handled, and what should you ask
# each person?

# %%
session = {
    "grid": {"Nadia": 3, "Karim": 9, "Inès": 3, "Tom": 6},
    "bank": {"Nadia": 2, "Karim": 2, "Inès": 2, "Tom": 2},
    "database": {"Inès": 6},
    "topic": {"Nadia": 6, "Karim": 6, "Tom": None},
}
order = ["unknown", "alone", "debate", "agreed"]
ranked = sorted(session, key=lambda c: order.index(c22.triage(session[c])))
print(t("c22_x_order", names=" > ".join(t(f"c22_comp_{c}") for c in ranked)))
for c in ranked:
    print("-", t("c22_line", a=t(f"c22_comp_{c}"), b=t("c22_do_" + c22.triage(session[c]))))

# %% [markdown]
# **Reminders.** Unknown: 9 by default. Alone: listen to them first. Disagreement: let the extremes speak. Agreement: move on.
#
# **Solution.**
#
# 1. **"Purchase confirmed" topic**: Tom does not know this technology. "What is unclear to you?" Maybe he ignores that an event can arrive twice, which
#    directly concerns data integrity.
# 2. **Database**: only Inès wrote something. "What have you seen?" The others did not say "no risk": they said nothing.
# 3. **Grid**: from 3 to 9, this is the widest gap of the session. Karim first, then Nadia. Impact or likelihood?
# 4. **Bank**: everybody wrote 2. One minute is enough... with a last question: "does anyone see a reason to go higher?"
#
# **Check.** The grid holds the highest score written on the wall, and yet it only comes third. The order follows what the discussion can **teach**, not the size of
# the numbers.
#
# > **Key takeaway.** A missing note is a piece of data. It means "I did not think of it" far more often than "all is well".
#
# ### Exercise B3 - The availability chain of a purchase
#
# **Problem.** A purchase needs four elements at once: Sales (99.95%), the database (99.95%), the grid (99.9%) and the bank (99.9%). What availability can
# you promise? How much do you gain with a second payment provider, also at 99.9%?
#
# **Reminders.** All required: **multiply** the availabilities. One is enough: multiply the **unavailabilities**. A year has 525,600 minutes.

# %%
parts = {"sales": 0.9995, "db": 0.9995, "grid": 0.999, "bank": 0.999}
chain = sim.availability_series(list(parts.values()))
better = sim.availability_series([0.9995, 0.9995, 0.999, sim.availability_parallel([0.999, 0.999])])
bars = [*parts.items(), ("all", chain), ("better", better)]
fig, ax = plt.subplots(figsize=(9.6, 4))
minutes = [sim.downtime_minutes(a) for _, a in bars]
ax.barh(range(6), minutes, color=[NEUTRAL[400]] * 4 + [RED, GREEN], height=0.62)
for i, v in enumerate(minutes):
    ax.text(v + 20, i, fmt(v, 0), va="center", color=INK2)
ax.set_yticks(range(6), [t(f"c22_x_c_{key}") for key, _ in bars])
ax.invert_yaxis()
ax.set_xlim(0, 1800)
ax.set_xlabel(t("c22_x_chain_x"))
ax.grid(axis="y", visible=False)
title(ax, t("c22_x_chain_title"), t("c22_x_chain_sub"))
fig.tight_layout()
plt.show()
print(t("c22_x_avail", a=fmt(chain, 2, pct=True), b=fmt(better, 2, pct=True)))

# %% [markdown]
# **Solution.** $0.9995 \times 0.9995 \times 0.999 \times 0.999 \approx 0.997$, which is about 26 hours of downtime per year, while the worst link has only 9. A
# second provider brings the bank close to zero downtime and the chain to 99.80% (17.5 hours).
#
# **Check.** For small failures, minutes almost **add up**: 263 + 263 + 526 + 526 = 1,578, for a calculated 1,575. This is a calculation that you can do in your
# head during a meeting.
#
# **Limits.** The calculation assumes independent failures. If both providers use the same banking network, they will fail together, and the second one
# will have been useless.
#
# > **Key takeaway.** Nobody can promise 99.9% while depending synchronously on two elements at 99.9%. Each element added to the chain is paid for in minutes.
#
# ### Exercise B4 - Share out €100k
#
# **Problem.** You have €100k. Your colleague suggests a simple method: take the measure that removes the most points per euro, then the next one, and so on.
# Compare with examining all the combinations.
#
# **Reminders.** `c22.one_at_a_time(budget)` and `c22.best_plan(budget)` return (cost, risk left, measures).

# %%
budgets = np.arange(0, 181, 1)
greedy = [c22.one_at_a_time(b)[1] for b in budgets]
curve = c22.frontier()
exact = [min(p[1] for p in curve if p[0] <= b) for b in budgets]
fig, ax = plt.subplots(figsize=(9.8, 4.2))
ax.plot(budgets, greedy, color=AMBER, ls="--", label=t("c22_x_greedy"))
ax.plot(budgets, exact, color=GREEN, label=t("c22_x_exact"))
ax.axvline(100, color=NEUTRAL[400], lw=1.2, ls=":")
ax.set_xlabel(t("c22_front_x"))
ax.set_ylabel(t("c22_front_y"))
ax.set_ylim(14, 44)
ax.legend(loc="upper right")
title(ax, t("c22_x_budget_title"), t("c22_x_budget_sub"))
fig.tight_layout()
plt.show()
g, e = c22.one_at_a_time(100), c22.best_plan(100)
print(t("c22_x_plan", b=100, g=t("c22_x_left", left=g[1], cost=g[0]), e=t("c22_x_left", left=e[1], cost=e[0])))

# %% [markdown]
# **Solution.** The simple method spends €77k and leaves 23 points. The full examination finds 22 points for €92k. The gap is small, and it comes from a
# single choice: the simple method buys the written commitment from the bank very early, unbeatable at €2k. It never goes back on it to take the second
# provider.
#
# **Check.** Up to €90k, the two curves are almost always the same (they differ between €14k and €18k). Beyond that, the simple method stays stuck at 23
# points, even with €180k.
#
# **So do we need an exact calculation?** The scores are estimates: one point of difference does not mean much. The value of the calculation lies elsewhere. It
# shows the question to ask: *are we ready to replace a small measure with a big one?*
#
# > **Key takeaway.** Starting with the best value is a good habit, provided you agree to **question** the first choices when the budget grows.
#
# ### Exercise B5 - An iteration that is too risky
#
# **Problem.** The team prepares a two-week iteration with the seven stories of lecture 2. The seat map is rated 9, the access control 6. What would you change
# in the programme? You do not have one more person.
#
# **Reminders.** You can act on the **impact** (what happens if it is late?) or on the **likelihood** (why would it be late?).
#
# **Solution.** Several answers can be defended. Here is one.
#
# | Story | Action | Effect |
# |---|---|---|
# | Seat map (3, 3) | start it on day one, with two people; first deliver a version without standing areas | likelihood 3 → 2: score 6 |
# | Seat map, continued | keep the old map available through a simple setting | impact 3 → 2: score 4 |
# | Access control (3, 2) | test the hardware from day two | likelihood 2 → 1: score 3 |
# | Loyalty points (1, 3) | take them out of the iteration and say so | frees two days for the rest |
#
# **Check.** The high risk has left the programme without more work: we changed the **order**, the **split** and the **fallback**. The total went down, but above
# all, surprises will come on day two and not on the last day.
#
# > **Key takeaway.** A risky story goes first. The opposite reflex (starting with the easy part to "make progress") keeps the danger for the moment when no time
# > is left.
#
# **Back to** [lecture 1](22_lecture_1_measuring_risk.ipynb) or [lecture 2](22_lecture_2_risk_storming.ipynb).
