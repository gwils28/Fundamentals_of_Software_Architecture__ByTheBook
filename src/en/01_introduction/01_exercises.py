# %% [markdown]
# # Chapter 1 - Exercises
#
# [Version française](../../fr/01_introduction/01_exercises.ipynb)
#
# Part A answers the discussion questions the book asks for this chapter (rephrased here). Part B offers original
# exercises on Backbeat, following the plan **problem, reminders, solution, check, key takeaway**. Try on your own
# first, then read on.
#
# | Exercise | Topic | Notion |
# |---|---|---|
# | A1 to A4 | Questions from the book | definition, decisions, expectations, laws |
# | B1 | Sort ten sentences from a specification | four dimensions |
# | B2 | Predict saturation before simulating | first trade-off |
# | B3 | Check a rule with code | compliance |
# | B4 | Find the tipping point of a decision | second law |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import backbeat
from archkit import ch01_intro as c1
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, INK2
set_style()

# %% [markdown]
# ## Part A - Questions from the book
#
# **A1. Which dimensions must be described to define an architecture?**
#
# Four: the **characteristics** (the qualities expected), the **logical components** (the behaviour), the **style**
# (the overall shape) and the **decisions** (the construction rules). A description that lacks one of them leaves a
# question open. For instance, a diagram of services without the characteristics does not say why the services are
# separate.
#
# **A2. How does an architecture decision differ from a design principle?**
#
# A **decision** is a rule: it is followed or broken, and an exception has to be requested. "Only the Payments module
# calls the bank." A **principle** is a preference that guides the cases the rule does not cover. "Prefer
# asynchronous messages between modules when possible." Practical test: if we can write an automatic check that
# answers yes or no, it is a decision.
#
# **A3. What are the eight expectations placed on an architect?**
#
# Make decisions that guide, keep re-examining the architecture, keep up with the industry, check that decisions are
# followed, know a variety of technologies, understand the business, lead a team with good people skills, navigate
# company politics. To remember them: **decide** (3), **know** (3), **convince** (2).
#
# **A4. What does the first law say?**
#
# That everything in architecture is a matter of trade-offs. Its most useful application is a reflex: when an option
# has no apparent flaw, the right question is not "shall we go?" but "**what have we missed?**".

# %% [markdown]
# ## Part B - Exercises on Backbeat
#
# ### Exercise B1 - Sort ten sentences
#
# **Problem.** Here are sentences heard in a meeting. Which dimension does each belong to (characteristic,
# component, style, decision), or none?
#
# 1. "When a festival opens, we go from 40 to 600 requests per second."
# 2. "We must be able to hold a seat for ten minutes."
# 3. "Modules never read another module's tables."
# 4. "We are going for a modular monolith."
# 5. "A purchase must never be lost, even during an outage."
# 6. "Any new dependency between modules must be approved."
# 7. "Venues are paid every Monday."
# 8. "The buy button must be green."
# 9. "Modules will communicate through events."
# 10. "We must be able to fix a bug and ship it the same day."
#
# **Reminders.** Characteristic: a quality of the system. Component: a behaviour. Style: the overall shape.
# Decision: a construction rule.

# %% [markdown]
# **Solution.**
#
# | # | Dimension | Why |
# |---|---|---|
# | 1 | Characteristic | elasticity: absorb a sudden rise |
# | 2 | Component | behaviour of the Seating module |
# | 3 | Decision | a rule that can be checked |
# | 4 | Style | overall shape |
# | 5 | Characteristic | reliability and data integrity |
# | 6 | Decision | governance rule |
# | 7 | Component | behaviour of the Settlement module |
# | 8 | None | interface choice, no effect on the structure |
# | 9 | Style *and* decision | describes the shape; becomes a rule if direct calls are forbidden |
# | 10 | Characteristic | deployability and testability |
#
# **Check.** Sentence 9 is ambiguous on purpose. The question that settles it: *can it be broken?* As long as direct
# calls remain allowed, it is an orientation; once they are forbidden, it is a decision.
#
# > **Key takeaway.** Sentences 1, 5 and 10 are characteristics, yet none of them uses the words "elasticity" or
# > "deployability". Translating business language is part of the job (chapter 5).
#
# ### Exercise B2 - Predict saturation before simulating
#
# **Problem.** In the lecture, 8 purchases can be processed at the same time. A purchase lasts 200 ms, an e-mail
# 60 ms.
#
# a) How many purchases per second can the system absorb if the e-mail is sent during the request? Afterwards?
# b) The summer festival will bring 34 purchases per second. What happens in each case?
# c) A colleague suggests keeping the e-mail in the request and adding 2 workers. Is this reasonable?
#
# **Reminders.** A worker busy for $s$ seconds per purchase handles $1/s$ of them per second. With $c$ workers, the
# capacity is $c/s$. Beyond it, the queue grows without end.

# %%
inside, after = c1.WEB_WORKERS / (c1.PURCHASE_S + c1.EMAIL_S), c1.WEB_WORKERS / c1.PURCHASE_S
print(t("c1_x_cap", a=fmt(inside, 1), b=fmt(after, 1)))
for rps in (10, 25, 34):
    p95 = [np.percentile(c1.checkout(m, rps, np.random.default_rng(3)).response, 95) for m in ("inside", "after")]
    print(t("c1_x_table", rps=rps, a=fmt(p95[0], 2), b=fmt(p95[1], 2)))

# %% [markdown]
# **Solution.**
#
# a) During: $8 / 0.26 \approx 30.8$ purchases per second. Afterwards: $8 / 0.20 = 40$.
#
# b) At 34 purchases per second, the first version is **beyond** its capacity: the queue grows for as long as the
# peak lasts, and waiting times reach tens of seconds. The second one holds, at 85% load.
#
# c) Yes, if the peak is rare: $10 / 0.26 \approx 38.5$ purchases per second is enough, with no queue to operate. But
# an outage of the e-mail service would still block sales. The choice depends on what we fear most: the load (two
# workers are enough) or the outage (we must decouple).
#
# **Check.** The simulation agrees with the calculation: at 10 and 25 purchases per second, both versions stay
# close; at 34, only the second stays under one second.
#
# > **Key takeaway.** A two-line calculation often gives the order of magnitude. The simulation then shows what the
# > average hides: waiting times explode *before* the theoretical limit.
#
# ### Exercise B3 - Check a rule with code
#
# **Problem.** Backbeat decides: *only Orders may call Payments*. Write a check that lists the violations in the
# dependency graph. Does the current graph comply?
#
# **Reminders.** `backbeat.DEPENDENCIES` is a list of (caller, callee) pairs.

# %%
allowed = {"orders"}
violations = [(a, b) for a, b in backbeat.DEPENDENCIES if b == "payments" and a not in allowed]
for a, b in violations:
    print(t("c1_x_viol", a=t("bb_" + a), b=t("bb_" + b)))

# %% [markdown]
# **Solution.** The Settlement module calls Payments directly. Three answers are possible:
#
# - **fix the code**: Settlement goes through Orders;
# - **grant a written exception**: Settlement has a good reason (reconciling the money received);
# - **change the rule**: it was too strict, for instance "nobody *triggers* a payment except Orders", and reading
#   stays allowed.
#
# **Check.** Add a pair `("reporting", "payments")`: the check must report it. A check we have never seen fail is not
# a check yet.
#
# > **Key takeaway.** A violation is not necessarily the developer's fault: sometimes the rule is badly written.
# > Without a check, we would not even know there is a question to ask.
#
# ### Exercise B4 - Find the tipping point
#
# **Problem.** With the scores of the lecture, and the weights of surviving peaks and autonomy set to 1, from which
# weight of simplicity should we prefer one block? What do you answer to someone who claims that small services are
# "better"?
#
# **Reminders.** The score of an option is the sum of (weight × score).

# %%
weights = np.linspace(0, 4, 401)
fig, ax = plt.subplots(figsize=(8, 4.2))
curves = {}
for (name, s), color in zip(c1.OPTIONS.items(), (BLUE, AMBER, GREEN)):
    curves[name] = (weights * s["simplicity"] + s["peak"] + s["autonomy"]) / (weights + 2)
    ax.plot(weights, curves[name], color=color, label=t(f"c1_opt_{name}"))
winner = [c1.best_option({"simplicity": w, "peak": 1, "autonomy": 1}) for w in weights]
flip = next(w for w, best in zip(weights, winner) if best == "monolith")
ax.axvline(flip, color=INK2, lw=1, ls="--")
ax.set_xlabel(t("c1_x_w_simple"))
ax.set_ylabel(t("c1_x_score"))
ax.legend()
title(ax, t("c1_x_flip_title"), t("c1_x_flip_sub"))
fig.tight_layout()
plt.show()
print(t("c1_x_flip", w=fmt(flip, 1)))

# %% [markdown]
# **Solution.** By calculation: one block scores $9w + 5$, a few services $6w + 12$, many small services $2w + 18$.
# Small services win as long as $w < 1.5$; then a few services take over until $9w + 5 = 6w + 12$, that is
# $w \approx 2.3$; beyond that, one block wins.
#
# To the person who claims that small services are better, we can answer: "**better as long as simplicity does not
# weigh one and a half times as much as surviving peaks. Is that our case?**" The discussion moves from an opinion to
# a priority.
#
# **Check.** The curves do cross at 1.5 and 2.3 on the figure.
#
# > **Key takeaway.** The scores themselves are debatable. The point of the exercise is not the number 2.3, but the
# > question it raises: *what would make us change our minds?* A decision whose tipping point nobody knows is not
# > really understood.
#
# **Back to the** [lecture](01_lecture_1_what_is_architecture.ipynb).
