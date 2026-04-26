# %% [markdown]
# # Chapter 27 - Exercises
#
# [Version française](../../fr/27_laws_revisited/27_exercises.ipynb)
#
# The last series of the journey. Part A answers the book's discussion questions, rephrased. Part B offers five original
# exercises and ends with a complete kata: take a sheet of paper, search, and only then read on.
#
# Most of these questions have no "right" answer. They have answers that are **well defended**.
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 27. The texts, figures,
# data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch27_laws as c27
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, DIV, INK, BG
set_style()

# %% [markdown]
# ## Part A - The book's questions
#
# ### A1. Three advantages of the library
#
# **Problem.** Give three generic advantages of a shared library over a shared service. Should you therefore always choose it?
#
# **Solution.**
#
# 1. **Speed.** The code runs in the same process: no network, no slow tail of the distribution.
# 2. **Availability.** No extra part can fail at run time.
# 3. **Chosen pace.** Each application adopts a new version when it is ready. (One may add operations: nothing to host,
#    nothing to size.)
#
# No, you should not always choose it, and it is the word "generic" that gives the trap away. These advantages are true
# everywhere, but their **importance** is not. Three different languages, or a rule that must change everywhere on the same
# day, and the service wins in spite of its flaws. Concluding from the list alone is the *Out of Context* antipattern.
#
# > **Key takeaway.** A list of advantages says what you gain. Only the context says what it is worth.

# %% [markdown]
# ### A2. The first corollary
#
# **Problem.** What is the first corollary of the First Law? What does it ask you to do in practice?
#
# **Solution.** If you believe you have found a decision without a trade-off, you most likely have **not yet** identified it.
# The corollary turns good news into a warning signal.
#
# In practice, before approving a "perfect" option:
#
# - ask who will be **bothered**: operations, security, the neighbouring team, the budget;
# - ask what becomes **harder to change** afterwards;
# - talk to someone who gave it up;
# - set a time limit. If nothing comes out after a real search, the trade-off may be minor, and you move on.
#
# The typical example is reuse: the effort saved is visible, the coordination added is not.
#
# > **Key takeaway.** "I see no drawback" describes the speaker, not the solution.

# %% [markdown]
# ### A3. Why redo the analysis?
#
# **Problem.** Why does the second corollary insist on redoing trade-off analyses regularly?
#
# **Solution.** For three reasons.
#
# 1. **The context moves.** Peak load, teams, law, tools: yesterday's weights are not today's.
# 2. **An old answer becomes a rule.** "Here, we always do it like this": the conclusion survives, the reasons vanish.
# 3. **Two situations that look alike often differ on one decisive detail.** The sales fees and the QR code are both "code to
#    share", with opposite verdicts.
#
# Redoing does not mean doubting all the time. You keep the table and the ADR, you review the assumptions, and you only reopen
# the case if one of them has fallen.
#
# > **Key takeaway.** You reuse the **method**, not the conclusion.

# %% [markdown]
# ### A4. A spectrum rather than two sides
#
# **Problem.** Why are architecture decisions better understood on a spectrum than as binary choices?
#
# **Solution.**
#
# - Real options are **in between**: a shared database split into schemas, domain services, a synchronous call with an
#   asynchronous fallback.
# - A spectrum calms the discussion. The question is no longer "for or against microservices?" but "how far should we split, and
#   why not one notch further?".
# - It lets you **move in steps**: shift by one notch, measure, then start again.
# - It reveals the real architecture decisions: those where every position has serious consequences.
#
# *The limit*: a few choices really are binary. A message is encrypted or it is not; a law applies or it does not. And even on a
# spectrum, you must eventually **set the slider**.
#
# > **Key takeaway.** Replace "which one?" with "where, between the two?".

# %% [markdown]
# ## Part B - Original exercises
#
# ### B1. The missing trade-off
#
# **Problem.** Three sentences heard at Backbeat. For each one, find the trade-off that was left out, and the question to ask.
#
# 1. "Let us put a cache in front of the catalogue: it is faster, full stop."
# 2. "With a single data model for the whole company, we will finally all speak the same language."
# 3. "Let us automate every check, so that nobody has to review any more."
#
# **Reminder.** First corollary: if the trade-off is not visible, it remains to be found.
#
# **Solution.**
#
# | Sentence | What is paid | The question to ask |
# |---|---|---|
# | The cache | stale information, and an empty start that hits the database all at once | "How long is a wrong price acceptable?" |
# | The single model | every change becomes a negotiation; a "ticket" does not mean the same thing for sales and for access | "Who will have to agree before we add a field?" |
# | Automating everything | rules to maintain, false alarms, and new problems that no rule describes | "What was the last problem found by a human review?" |
#
# **Check.** A good question has an answer that can **change someone's mind**. Reread yours with this filter.
#
# > **Key takeaway.** "Full stop", "finally" and "nobody any more" are the words that announce a forgotten trade-off.

# %% [markdown]
# ### B2. Share or copy: drawing the boundary
#
# **Problem.** Take the model of lecture 1: writing a piece of code costs 40 hours, 60 if it is shared; a change costs 4 hours,
# plus 3 hours of checking per team if the code is shared. (a) How many changes per year does it take for sharing to cost more,
# depending on the number of teams and on the share concerned by each change? (b) When does sharing always win?
#
# **Reminder.** For $n$ teams and a concerned share $p$, with $k$ changes:
#
# $$
# \text{shared} = 60 + k\,(4 + 3n) \qquad \text{copied} = 40n + 4\,k\,p\,n
# $$
#
# **Solution.** Setting the two costs equal gives $k^* = \dfrac{40n - 60}{4 + 3n - 4pn}$ when the denominator is positive. If it
# is negative or zero, sharing never loses.

# %%
teams, parts = [2, 3, 4, 6, 8, 12, 15], [0.1, 0.2, 0.4, 0.6, 0.8, 1.0]
limit = np.array([[c27.reuse_break_even(consumers=n, concerned=p) for p in parts] for n in teams])
fig, ax = plt.subplots(figsize=(9.4, 4.8))
ax.imshow(np.minimum(limit, 60), cmap=DIV, vmin=0, vmax=60, aspect="auto")
for (i, j), v in np.ndenumerate(limit):
    ax.text(j, i, "+" if v > 60 else fmt(v, 0), ha="center", va="center", fontsize=11, color=BG if v > 50 or v < 8 else INK)
ax.set_xticks(range(len(parts)), [f"{100 * p:.0f}" for p in parts])
ax.set_yticks(range(len(teams)), teams)
ax.set_xlabel(t("c27_x_even_x"))
ax.set_ylabel(t("c27_x_even_y"))
ax.grid(False)
ax.tick_params(length=0)
title(ax, t("c27_x_even_title"), t("c27_x_even_sub"))
fig.tight_layout()
plt.show()
for n, p in ((8, 0.2), (8, 1.0), (3, 0.2)):
    v = c27.reuse_break_even(consumers=n, concerned=p)
    case = t("c27_x_case", n=n, p=fmt(p, 0, pct=True))
    print(t("c27_x_even", case=case, n=t("c27_x_per_year", n=fmt(v, 0)) if np.isfinite(v) else t("c27_x_never")))

# %% [markdown]
# **Reading.** (a) Amber shades: sharing quickly becomes a bad deal. Green shades: it stays profitable for a long time. The
# bottom and the right of the map favour sharing: many teams, and changes that concern almost everybody. At the top left, two
# or three teams with different needs: copy without shame.
#
# (b) Sharing always wins if $4pn \ge 4 + 3n$. For eight teams, this means $p \ge 87.5\,\%$.
#
# **Check.** For $n = 8$ and $p = 0.2$: $k^* = 260 / (28 - 6.4) \approx 12$. This is indeed the value of the lecture and of the
# first printed line.
#
# > **Key takeaway.** The question is not "is this code identical?" but "**will it change for the same reasons?**".

# %% [markdown]
# ### B3. How far does the verdict hold?
#
# **Problem.** For the sales fees, the service beats the library. A colleague challenges your weights. For each factor, compute
# the weight that would flip the verdict, the others staying fixed. Is your decision solid?
#
# **Reminder.** Each factor is worth $+1$ (library) or $-1$ (service), multiplied by its weight. The verdict flips when the sum
# goes through zero.
#
# **Solution.** Just isolate the weight you are looking for: it must exactly offset the sum of the others.

# %%
for case in ("fees", "qr"):
    print("---", t("c27_c_" + case))
    for factor, weight in zip(c27.FACTORS, c27.CONTEXTS[case]):
        flip = c27.flip_weight(factor, c27.CONTEXTS[case])
        shown = t("c27_x_none") if flip is None else fmt(flip, 0)
        print(t("c27_x_flip", factor=t("c27_f_" + factor), w=weight, f=shown))

# %% [markdown]
# **Reading.** For the fees, urgency would have to fall from 5 to 1, or speed to rise from 1 to 5. None of these moves is a mere
# one-unit disagreement: **the decision is solid**. For the QR code, it would take a weight of 13 on a scale that stops at 5: no
# factor can overturn the verdict on its own.
#
# **Check.** With urgency at 1, the sum for the fees is $-4 - 1 + 1 + 1 + 2 + 1 = 0$. This is indeed the point of balance.
#
# *What the calculation does not see*: two weights moving together, and above all a factor that nobody wrote down.
#
# > **Key takeaway.** Do not defend your weights, defend the **gap** between them and the tipping point. The discussion gets
# > shorter.

# %% [markdown]
# ### B4. Setting the slider
#
# **Problem.** Backbeat wants to add a **concert recommendation**. For each decision, draw a scale between the two extremes, set
# a slider and give a reason. (a) Computed in real time or once a night. (b) A dedicated team or shared work. (c) Data copied, or
# read from the others.
#
# **Reminder.** Third law. A position without a reason is only an opinion.
#
# **Solution (one possibility).**
#
# | Decision | Left extreme | Right extreme | Suggested position | Why |
# |---|---|---|---|---|
# | (a) Freshness | once a night | at every click | **rather left**: nightly computation, then sold-out concerts are removed at display time | tastes change slowly, available seats very fast |
# | (b) Team | shared work | dedicated team | **in the middle**: two people on loan for three months | nobody knows yet whether the idea appeals; a permanent team would be premature |
# | (c) Data | read at the source | everything copied | **rather right**: a copy of the purchases, without names or addresses | do not load the sales database; do not spread personal data |
#
# **Check.** For each line, say what would make the slider move. For (a): customers who come for the first time, without any
# history. Their taste is only discovered during the visit, which pushes towards real time.
#
# > **Key takeaway.** Notice (a): splitting the decision in two (tastes, availability) avoided a mediocre compromise for both.

# %% [markdown]
# ### B5. Final kata: the tour without a network
#
# **Problem.** Backbeat signs a tour: 40 nights, in temporary places (fields, warehouses, beaches) where **the mobile network
# fails** when the crowd arrives. 15,000 entries must be checked in 90 minutes, with 25 scanners. A ticket may only be used
# once. A ticket cancelled one hour before must not get through. The budget: three developers, four months.
#
# Produce: (1) the three driving characteristics and their measure, (2) the components, (3) a style and a topology, (4) an ADR,
# (5) two risks and a fitness function.
#
# **Reminder.** The method of lecture 2: listen, split, choose, write, check.
#
# **Solution (one possible answer).**
#
# **(1) Listen.** A small calculation first: 15,000 entries in 90 minutes is about 2.8 per second, hence **9 seconds per person
# and per scanner**. The load is low! So this is not an elasticity problem.
#
# | Characteristic | Measure |
# |---|---|
# | Availability without a network | an isolated scanner keeps checking for 4 hours |
# | Integrity | a ticket used twice is refused, or at worst reported within a minute once the network is back |
# | Responsiveness | an answer in less than 0.5 seconds |
#
# **(2) Split.** *Check an entry*, *Keep the local list*, *Synchronise*, *Report duplicates*. The first two live on site, the
# others make the link.

# %%
d = Diagram(13, 6, title=t("c27_x_kata_title"), subtitle=t("c27_x_kata_sub"), scale=0.9)
d.zone(2.9, 2.75, 5.2, 4.3, t("c27_x_tour"), kind="accent")
d.zone(10.4, 2.75, 4.6, 4.3, t("c27_x_central"), kind="primary")
scanner = d.box(1.6, 3.5, t("c27_x_scan"), w=1.8, h=0.9, kind="accent")
local = d.db(4.2, 3.5, t("c27_x_local"), w=1.9, h=1.1)
sync = d.box(4.2, 1.45, t("c27_x_sync"), w=1.9, h=0.9, kind="accent")
access = d.box(10.4, 1.45, t("c27_x_tickets"), w=2.6, h=0.9, kind="primary", bold=True)
sales = d.box(10.4, 3.7, t("c27_m_sales"), w=2.6, h=0.9, kind="primary")
d.arrow(scanner, local)
d.arrow(sync, local, src="top", dst="bottom")
d.arrow((5.15, 1.62), (9.1, 1.62), ls="--")
d.arrow((9.1, 1.28), (5.15, 1.28), ls="--")
d.arrow(sales, access, ls="--")
d.text(11.6, 2.6, t("c27_x_events"), fontsize=9, fontstyle="italic")
d.show()

# %% [markdown]
# **(3) Choose.** On site, a small **autonomous** program; at the centre, almost nothing new: one more subscriber to the events
# of Sales. So we stay within the existing style. This is where the architecture of chapter 19 pays back what it cost: Sales
# already publishes its events, and does not have a single line to change.
#
# **(4) Write.**
#
# | ADR 40 | Check entries with a local list |
# |---|---|
# | **Context** | the mobile network fails right when the crowd arrives; a customer cannot wait outside |
# | **Decision** | each scanner carries the signed list of the night; entries and cancellations are synchronised with messages |
# | **Why** | between blocking everybody and letting a rare duplicate in, the organiser chooses the duplicate |
# | **We accept** | during an outage, the same ticket may pass at **two** scanners; a late cancellation may be missed |
# | **Ruled out** | online checking (stops with the network); a local network between scanners (better, but hardware to install 40 times) |
# | **Reopen if** | more than 0.5% of duplicates in one night, or if the places provide a reliable network |
#
# **(5) Check.** *Risks*: a stale list loaded in the morning (alert if it is more than two hours old); a stolen scanner (list
# without names, erased after midnight). *Fitness function*: in the delivery chain, cut the network of a simulated scanner and
# verify that 600 tickets are still checked, each in less than 0.5 seconds.
#
# **Check.** Three laws, three questions. Is the main trade-off **named** (availability against integrity)? Can the **why** be
# read without you? Were the **intermediate** positions explored? (The local network between scanners is one: it would probably
# win in a permanent venue.)
#
# > **Key takeaway.** Is your answer different? Good. Compare the trade-offs, not the drawings. Then talk with someone: a kata
# > alone is an exercise, a kata in a group is training.

# %% [markdown]
# ## To finish
#
# You have travelled through 27 chapters, three architectures of Backbeat and many trade-off tables. One exercise remains, the
# most important one, and it is not in this repository: pick **one decision of your own system**, and write in seven lines why it
# was made. If nobody knows any more, you have just found where to start.
#
# **Back to:** [lecture 1](27_lecture_1_three_laws_revisited.ipynb), [lecture 2](27_lecture_2_backbeat_journey.ipynb), or
# [the very first chapter](../01_introduction/README.md), which reads differently now.
