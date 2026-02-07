# %% [markdown]
# # Chapter 19 - Exercises
#
# [Version française](../../fr/19_choosing_a_style/19_exercises.ipynb)
#
# Part A answers the discussion questions that the book asks for this chapter (rephrased here). Part B offers original
# exercises, which follow the plan **problem, reminders, solution, check, key takeaway**.
#
# | Exercise | Subject | Notion |
# |---|---|---|
# | A1 to A4 | Questions from the book | data, approach, distribution, analyses |
# | B1 | Changing the tolerance of the grouping | quantum |
# | B2 | Kata: Radio Backbeat | the cheapest that is enough, shape of the problem |
# | B3 | Kata: payment wristbands without a network | distributed architecture |
# | B4 | The bill of a hybrid | cost, break-even point |
# | B5 | Rigging a scoring table | correlated criteria |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import styles
from archkit import ch19_choosing as c19
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, label_line, GREEN, BLUE, AMBER, INK, NEUTRAL
set_style()

# %% [markdown]
# ## Part A - Questions from the book
#
# **A1. How does the data architecture influence the choice of a style?**
#
# In three ways.
#
# - **It limits the possible splits.** Services that write to the same tables are not really deployed separately: a schema
#   change affects them all. If the data cannot be separated, it is better to take a style that accepts sharing (modular
#   monolith, services on a common database).
# - **It sets the volume of exchanges.** The more the data is separated, the more it must be copied or requested over the
#   network, and the harder immediate consistency becomes.
# - **It often comes from the past.** A database already used by other applications is a constraint to respect or a project to
#   fund. Finding out after the style has been chosen is expensive.
#
# The influence also goes the other way: choosing microservices forces the data to be separated.
#
# **A2. Which steps lead to the style, the placement of data and the communication?**
#
# 1. Analyse the domain: workflows and logical components.
# 2. Analyse the characteristics, and keep the few that matter.
# 3. Check whether one set of characteristics suits all the components (the **quanta**). Yes: a monolith is possible. No:
#    distribute.
# 4. Choose the style (or styles) that reaches the required levels, in view of the cost, the team and the shape of the problem.
# 5. Decide which service owns which data, and how the data flows.
# 6. Choose the communication: synchronous by default, asynchronous if necessary.
# 7. Go back if an answer contradicts an earlier one, then produce the topology, the written decisions and the fitness
#    functions.
#
# **A3. What pushes towards a distributed architecture?**
#
# The fact that **different parts of the system need different characteristics**. A monolith offers only one set of qualities.
# Size alone is not a sufficient reason: a large system with uniform needs can remain a well-divided monolith.
#
# **A4. Which two analyses must be done before choosing?**
#
# The **domain** analysis (what the system must do: logical components and workflows) and the **architecture characteristics**
# analysis (how it must behave). The first gives the pieces, the second tells which ones can stay together.

# %% [markdown]
# ## Part B - Exercises
#
# ### Exercise B1 - Changing the tolerance of the grouping
#
# **Problem.** In lecture 1, two parts of Backbeat are in the same group if their needs never differ by more than **one** star.
# What happens with a tolerance of 0, 2 and 3? Which tolerance should you choose?
#
# **Reminders.** `c19.group_parts(tol=...)` returns the list of groups.

# %%
for tol in range(4):
    groups = c19.group_parts(tol=tol)
    print(tol, "|", len(groups), "|", " / ".join(" + ".join(t(f"c19_part_{p}") for p in g) for g in groups))

# %% [markdown]
# **Solution.** With 0, every part is alone: six groups, the natural slope towards "one service per component". With 2, only
# Seating stays apart. With 3, everything fits in one block.
#
# There is no universal "right" tolerance: it expresses **how much gap you accept to pay for** in order to keep the system
# simple. At 2, you accept for example that the Catalogue (fault tolerance: 3) lives with Tickets (5); the whole group must then
# be raised to 5. Backbeat chooses 1 because its sixty developers already form distinct teams: the organisational split has been
# paid for.
#
# **Check.** The number of groups never goes up here: 6, 3, 2, 1. Seating is the last to join the others, which confirms that it
# is **the** piece to extract first if you can only extract one.
#
# > **Key takeaway.** When a result depends on a setting, show several settings. What stays true everywhere is what you can
# > claim.
#
# ### Exercise B2 - Kata: Radio Backbeat
#
# **Problem.** Backbeat launches an online radio. Every night, about thirty concert recordings must be cleaned, brought to the
# same volume, cut into pieces, transcribed, then published. A team of three takes care of it. It wants to add a step easily and
# test each step alone. Nobody is waiting in front of a screen. Which style?
#
# **Reminders.** Choose two to four driving needs, keep the styles that are enough, take the cheapest, then look at the shape of
# the problem.

# %%
need = {"simplicity": 4, "testability": 3, "evolvability": 3}
gap = {s: c19.missing(need, styles.ratings(s)) for s in styles.STYLES}
order = sorted(styles.STYLES, key=lambda s: (gap[s], styles.cost(s)))
fig, ax = plt.subplots(figsize=(9, 4.4))
ax.barh(range(9), [gap[s] for s in order], color=[GREEN if gap[s] == 0 else NEUTRAL[400] for s in order], height=0.62)
for i, s in enumerate(order):
    ax.text(gap[s] + 0.1, i, t("c19_x_ok") if gap[s] == 0 else gap[s], va="center", color=GREEN if gap[s] == 0 else INK)
    ax.text(8.2, i, "€" * styles.cost(s), va="center", color=AMBER)
ax.set_yticks(range(9), [t(f"style_{s}") for s in order])
ax.invert_yaxis()
ax.set_xlim(0, 9)
ax.set_xlabel(t("c19_x_missing"))
ax.grid(axis="y", visible=False)
title(ax, t("c19_x_ord_title"), t("c19_x_ord_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** The pipeline and the microkernel are enough, at the same price. The **shape** decides: a series of steps that
# every recording goes through in the same order is the outline of the pipeline (chapter 12). The microkernel would fit if every
# concert needed its own treatment. One set of needs: it is a monolith. The data: audio files move from one filter to the next,
# and a small database is enough for tracking. Communication: synchronous, within the same process.
#
# **Check.** Thirty recordings at ten minutes of computing each make 300 minutes, that is five hours: a single machine manages it
# in one night. With 300 recordings, the transcription step would have to run in parallel, and the question of distribution would
# really arise.
#
# > **Key takeaway.** The words "audio processing" and "transcription" quickly suggest the cloud and events. The needs, however,
# > describe a night job for three people.
#
# ### Exercise B3 - Kata: payment wristbands without a network
#
# **Problem.** At a three-day festival, 25,000 people pay at the bar with a rechargeable wristband. The mobile network on site
# **goes down regularly**. A bar cannot refuse to serve for that reason. At the end, everyone can have their balance refunded. The
# organisers would also like sales statistics. Suggest the quanta, the data and the communications.
#
# **Reminders.** One set of needs or several? Who owns the balance? What happens when a call fails?

# %%
d = Diagram(12.6, 5.6, title=t("c19_x_wrist_title"), subtitle=t("c19_x_wrist_sub"))
d.zone(3.0, 2.8, 5.4, 4.6, t("c19_x_q0"), kind="accent", ls="-")
d.zone(7.75, 2.8, 3.2, 4.6, t("c19_x_q1"), kind="primary", ls="-")
d.zone(11.05, 2.8, 2.7, 4.6, t("c19_x_q2"), kind="blue", ls="-")
bar = d.person(1.1, 2.8, t("c19_x_bar"))
term = d.box(4.1, 2.7, t("c19_x_term"), w=2.5, h=1.1, kind="accent")
top = d.box(7.75, 4.2, t("c19_x_topup"), w=2.2, h=0.7, kind="primary")
ledger = d.db(7.75, 2.7, t("c19_x_ledger"), w=1.9, kind="primary")
refund = d.box(7.75, 1.05, t("c19_x_refund"), w=2.2, h=0.8, kind="primary")
stats = d.box(11.05, 2.7, t("c19_x_statb"), w=2.0, h=1.0, kind="blue")
d.arrow(bar, term)
d.arrow(term, ledger, t("c19_x_debits"), ls="--")
d.arrow(top, ledger)
d.arrow(refund, ledger)
d.arrow(ledger, stats, ls="--")
d.show()

# %% [markdown]
# **Solution.**
#
# - **Quanta.** Three sets of needs conflict. At the bar: answer within a second, even without a network. For the money: lose
#   nothing, invent nothing. For the statistics: change often. The system is distributed by **physics**: the terminals are in the
#   field.
# - **Data.** The wristband carries the balance, the terminal debits it and writes each operation in a local log. The central
#   ledger gathers everything: it is the reference for refunds.
# - **Communication.** Asynchronous between the terminal and the centre: debits leave when the network is back. Each debit has a
#   unique number, so that it is not counted twice if it is sent again.
# - **Style.** Events between terminals, ledger and statistics; a small conventional service for the money. Microservices would
#   bring nothing to an events team.
#
# **The trade-off to announce.** Until the logs have come back, the central balance is late. A copied wristband could spend twice:
# the risk is limited by an offline ceiling, for example 30 euros. And refunds only open once every terminal has been collected.
#
# **Check.** Cut each arrow in your mind. Terminal to ledger: the bar goes on. Ledger to statistics: nobody is blocked. Top-up to
# ledger: top-ups stop, which is intended, because money is not credited without proof.
#
# > **Key takeaway.** "Asynchronous when necessary": here, the necessity is not the load, it is the network.
#
# ### Exercise B4 - The bill of a hybrid
#
# **Problem.** A colleague objects: "Your hybrid has three styles. Microservices everywhere, with a grid for the opening, would be
# cheaper in the long run." Suppose that the backbone is 60% of the system, after-purchase 30% and the opening 10%, that the cost
# of a style (1 to 5) applies in proportion, and that **each style beyond the first** adds an overhead $s$ (training, tools,
# hiring). From which overhead is the colleague right?
#
# **Reminders.** Costs: services 2, events 3, space 4, microservices 5.

# %%
share = {"core": 0.6, "after": 0.3, "opening": 0.1}
hybrid = sum(share[q] * styles.cost(c19.choose_quantum(q).style) for q in share)
micro = 0.9 * styles.cost("microservices") + 0.1 * styles.cost("space_based")
print(t("c19_x_cost_line", h=fmt(hybrid, 1), m=fmt(micro, 1), o=fmt(micro - hybrid, 1)))

# %% [markdown]
# **Solution.** Hybrid: $0.6 \times 2 + 0.3 \times 3 + 0.1 \times 4 = 2.5$, plus two overheads. Microservices and grid:
# $0.9 \times 5 + 0.1 \times 4 = 4.9$, plus one overhead. They are equal when $2.5 + 2s = 4.9 + s$, so $s = 2.4$.
#
# The overhead of one more style would therefore have to exceed the cost of a whole system in services (2) for the colleague to be
# right. That is unlikely with sixty developers. For a team of six, in which everyone must know everything, the argument deserves to
# be taken seriously.
#
# **Check.** With $s = 0$, the hybrid clearly wins (2.5 against 4.9); with $s = 3$, it loses (8.5 against 7.9). The 1 to 5 scale is
# coarse: remember the order of magnitude, not the decimal.
#
# > **Key takeaway.** The objection was a good one. Answering it with a simple calculation, with its assumptions on display, is
# > better than "we have already decided".
#
# ### Exercise B5 - Rigging a scoring table
#
# **Problem.** Someone absolutely wants microservices. Their table contains four honest criteria: simplicity, price,
# responsiveness, maintainability. They then add "release frequency", "time to market", "agility"... which all have the
# deployability rating. How many synonyms do they need to win?
#
# **Reminders.** `c19.criteria_matrix()` gives the ratings, with columns in the order of `c19.ALL_CRITERIA`.

# %%
m = c19.criteria_matrix()
column = {c: m[:, i] for i, c in enumerate(c19.ALL_CRITERIA)}
honest = sum(column[c] for c in ("simplicity", "affordability", "responsiveness", "maintainability"))
extra = np.arange(0, 10)
score = np.array([(honest + n * column["deployability"]) / (4 + n) for n in extra])
fig, ax = plt.subplots(figsize=(9.4, 4.4))
for s, color in (("microkernel", AMBER), ("service_based", GREEN), ("microservices", BLUE)):
    line = score[:, styles.STYLES.index(s)]
    ax.plot(extra, line, color=color, marker="o")
    label_line(ax, extra[-1], line[-1], t(f"style_{s}"), color=color, dx=8)
ax.set_xlim(-0.2, 11.6)
ax.set_xticks(extra)
ax.set_xlabel(t("c19_x_cheat_x"))
ax.set_ylabel(t("c19_x_cheat_y"))
title(ax, t("c19_x_cheat_title"), t("c19_x_cheat_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** With the four honest criteria, microservices are far behind (2.25 against 3.75 for the microkernel). They catch up
# with services at the fifth synonym, and win alone from the **sixth**. No rating has been falsified.
#
# **Check.** Services: $14 + 4n$; microservices: $9 + 5n$. They are indeed equal at $n = 5$.
#
# **How can you protect yourself?** Group the criteria that go up and down together; limit their number; fix the list **before**
# looking at the styles; ask everyone which criterion they would remove.
#
# > **Key takeaway.** A scoring table can lie with figures that are all correct. It is not always deliberate: we naturally add
# > criteria where our enthusiasm lies.
#
# **Back to** [lecture 1](19_lecture_1_from_needs_to_shape.ipynb) or [lecture 2](19_lecture_2_deciding_and_testing.ipynb).
