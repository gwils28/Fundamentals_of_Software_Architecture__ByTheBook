# %% [markdown]
# # Chapter 4 - Lecture 2: conflicts, and the least worst architecture
#
# [Version française](../../fr/04_characteristics_defined/04_lecture_2_conflicts_and_least_worst.ipynb)
#
# Kick-off meeting at Backbeat. The director is asked which qualities he wants. His answer: "All of them." Fast, secure, always available,
# easy to change, and cheap. Who would want a slow and fragile site?
#
# This lecture shows why that answer is impossible, not for lack of talent or budget, but because qualities **hold on to one another**. Then
# it offers a way to choose.
#
# Plan:
# 1. The number of conflicts grows fast
# 2. A quality never moves alone
# 3. One knob, two interests: security against waiting
# 4. Choosing a point on the curve: the cache
# 5. Aiming for the least worst
# 6. Keeping the right to be wrong
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 4. The texts, figures, code and data in this
# notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch04_characteristics as c4
from archkit.plotting import set_style, title, GREEN, AMBER, RED, INK2
set_style()

# %% [markdown]
# ## 1. The number of conflicts grows fast
#
# Every characteristic we keep costs twice. First **for itself**: it has to be designed, built, measured, maintained. Then **because of the
# others**: we have to check that it gets along with each of them. With $n$ characteristics, the number of pairs is $n(n-1)/2$.

# %%
c4.pairs_figure()

# %% [markdown]
# **Reading the figure.** Each line is a possible discussion. With 3 characteristics, a team keeps the 3 conflicts in mind. With 10, there
# are 45, and nobody can say any more why a decision was made. Not every pair is in conflict, but we have to look at them to know.
#
# A system that wants to do everything well also ends up **generic**: options, layers and settings for needs that nobody has. Hence the rule
# of the book: keep *as few* characteristics as possible, not as many.
#
# ## 2. A quality never moves alone
#
# Flying a helicopter takes both hands and both feet, and acting on one control forces us to correct the others. Richards and Ford compare
# architecture to this exercise. Here is a map of these linked controls.

# %%
c4.synergy_figure()

# %% [markdown]
# **Reading the figure.** Pick a row, and read what it brings about. These signs are **our judgement**, on common cases: to be discussed, not
# applied.
#
# - The **Security** row is almost entirely amber. Encrypting, checking, logging, isolating: every protection adds work, steps and possible
#   failures.
# - The **Availability** row is paid for mostly in simplicity and cost: we need duplicate machines, and must know how to switch from one to
#   the other.
# - The **Maintainability** and **Simplicity** rows are almost entirely green. They are good allies, and yet hardly any requirements document
#   mentions them.
# - The map is **not symmetrical**. More security slows things down a lot; more performance only harms security a little (it is tempting to
#   skip a check).
#
# The signs also depend on *how* we go about it. A cache improves performance by adding complexity; removing a useless query improves it by
# taking some away. So let us look closely at two conflicts, with figures.
#
# ## 3. One knob, two interests: security against waiting
#
# Backbeat stores passwords as hashes, computed by a **deliberately slow** function. If the table is stolen, an attacker has to redo that
# computation for every password they try. The slower the function, the more time they lose. But Backbeat computes it too, at every login.
#
# Invented assumptions: the attacker rents 1,000 processors and tries a billion passwords on one account. Backbeat has 32 processors, and an
# opening brings 100 logins per second. Let $h$ be the cost of one hash:
#
# $$\text{attack} = \frac{10^9 \times h}{1000} \qquad\qquad \text{load} = \frac{100 \times h}{32}$$

# %%
c4.hash_figure(np.random.default_rng(1))

# %%
rng = np.random.default_rng(1)
for h in (10, 100, 250, 310):
    print(t("c4_p_hash", h=h, d=fmt(c4.attack_days(h), 1), u=fmt(c4.login_load(h), 0, pct=True),
            w=fmt(c4.login_p95(h, rng), 2)))

# %% [markdown]
# **Reading the figure.** On the left, protection grows **in a straight line**: ten times slower, ten times safer. On the right, waiting also
# grows gently, then **soars** when it comes close to 320 ms, where the 32 processors are no longer enough.
#
# The conflict is therefore not the same everywhere. Between 10 and 100 ms, we multiply the protection by ten for a tenth of a second of
# waiting: a very good trade. From 250 to 310 ms, we gain a quarter more protection and the wait more than doubles. Beyond that, nobody gets
# in any more, and perfect security has nothing left to protect.
#
# **Can we get out of the conflict?** Partly, by changing the structure: isolate the login in a service with its own processors, or have
# people log in *before* the opening. We do not remove the trade-off, we move it: towards cost in the first case, towards customer comfort
# in the second.
#
# *What the model ignores:* a real attacker starts with the most common passwords, and may have specialised hardware. Exercise B3 uses this
# computation again to choose a value.
#
# ## 4. Choosing a point on the curve: the cache
#
# Second conflict, between **performance** and **accuracy**. The seat map is viewed 200 times per second. Reading it from the database each time
# wears the database out; keeping it in memory for a few seconds relieves it, but some customers see as free a seat that has already been
# sold.

# %%
fig, ax = plt.subplots(figsize=(10.5, 5.2))
for sales, key, color in ((0.1, "quiet", GREEN), (5, "open", RED)):
    rng = np.random.default_rng(1)
    durations = (0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10)
    points = np.array([c4.cache_tradeoff(ttl, sales, rng) for ttl in durations])
    ax.plot(*points.T, color=color, lw=2.4, marker="o", ms=7, label=t(f"c4_ttl_{key}"))
    for ttl, (x, y) in zip(durations, points):
        ax.annotate(fmt(ttl, 0 if ttl >= 1 else 2 if ttl < 0.1 else 1), (x, y), xytext=(6, 7),
                    textcoords="offset points", fontsize=9, color=INK2)
ax.set_xscale("log")
ax.set_xticks([0.1, 1, 10], [fmt(v, 1) for v in (0.1, 1, 10)])
ax.set_yticks(np.arange(0, 1.1, 0.25), [fmt(v, 0, pct=True) for v in np.arange(0, 1.1, 0.25)])
ax.set_ylim(-0.02, 1.1)
ax.set_xlabel(t("c4_ttl_x"))
ax.set_ylabel(t("c4_ttl_y"))
ax.legend(loc="center right")
title(ax, t("c4_ttl_title"), t("c4_ttl_sub"))
plt.show()

# %% [markdown]
# **Reading the figure.** Moving left relieves the database, moving down makes the pages more accurate. We would like the bottom left corner,
# and **no setting leads there**.
#
# - **Quiet day** (green): a one-second cache brings the database down from 200 reads to a single one per second, for about 5% of outdated
#   pages. An excellent deal.
# - **Opening** (red): the same setting gives about 80% of outdated pages. Same code, same knob, opposite verdict. At that pace, a page is old
#   anyway before the customer has chosen.
#
# "Outdated" means here that at least one sale is missing from the page, not that the seat the customer wants is already taken. The customer
# loses a click, not their money, as long as the booking itself checks the seat in the database.
#
# A curve like this one is called a **Pareto front**: each point is the best possible *for a certain compromise*. The architect does not look
# for the right point alone. They draw the curve, then ask the business where to stand.
#
# ## 5. Aiming for the least worst
#
# Let us step back, with six qualities and five levers at once: cache, encryption, replicas, splitting, automation. Each lever has three
# levels (none, a little, a lot), and improves some qualities while harming others. That makes $3^5 = 243$ possible architectures. The effects
# are **invented for the example**, in the spirit of the map in section 2.

# %%
c4.least_worst_figure()

# %%
combos, scores, chosen = c4.picks()
for name, i in chosen.items():
    levers = ", ".join(f"{t('c4_lv_' + lever)} {level}" for lever, level in zip(c4.LEVERS, combos[i]) if level)
    print(t("c4_p_pick", name=t(f"c4_lw_{name}"), m=fmt(scores[i].mean(), 1), w=fmt(scores[i].min(), 1), levers=levers))

# %% [markdown]
# **Reading the figure.** On the left, each cross is an architecture. The top right corner is empty: **none** of the 243 scores at least 6
# everywhere.
#
# - **The most secure** (red) has 10 for security, and 1 for simplicity. Nobody will manage to make it evolve.
# - **The best mean** (blue) shines for performance and availability. But it falls to 4.5 for security and economy. A high mean can hide a
#   hole, and the hole is where we fall.
# - **The least worst** (green) never exceeds 6.5. But its lowest score is 5.5: the highest of all the lowest scores.
#
# This is the best-known advice of this chapter: do not aim for the *best* architecture, aim for the **least worst**. This is not
# resignation. A system falls through its weakest point, rarely for lack of excellence elsewhere.
#
# | Choice rule | Advantage | Drawback | When |
# |---|---|---|---|
# | Maximise one quality | clear, easy to defend | digs holes | one quality decides on survival |
# | Maximise the mean | simple to compute | hides holes, assumes scores can be compared | first sorting |
# | Avoid the worst | robust | may restrain a real strength | balanced or poorly known needs |
# | Thresholds, then preference | close to human reasoning | requires honest thresholds | general case (exercise B4) |
#
# **A nuance.** "Least worst" does not mean "average everywhere". If Backbeat signs a festival, elasticity becomes vital: we set a high
# threshold for it, and look for the least worst *among those that meet it*. The choice always starts from the company's priorities, the
# subject of chapter 5.
#
# ## 6. Keeping the right to be wrong
#
# Tomorrow's need is not today's. Let us compare two teams, over 16 quarters and 4,000 futures drawn at random.
#
# - The first one guesses the initial need **perfectly**, but its architecture is rigid: it catches up 8% of the gap per quarter.
# - The second one is clearly wrong at first (a gap of 3), but its architecture is easy to modify: it catches up 45% of the gap.

# %%
hard, easy = c4.adaptation(0.08, 0), c4.adaptation(0.45, 3)
fig, ax = plt.subplots(figsize=(10.5, 4.6))
ax.plot(hard, color=AMBER, lw=2.8, label=t("c4_ad_hard"))
ax.plot(easy, color=GREEN, lw=2.8, label=t("c4_ad_easy"))
ax.set_xlabel(t("c4_ad_x"))
ax.set_ylabel(t("c4_ad_y"))
ax.set_xlim(0, 16)
ax.set_ylim(0, 3.2)
ax.legend(loc="upper right")
title(ax, t("c4_ad_title"), t("c4_ad_sub"))
plt.show()

# %% [markdown]
# **Reading the figure.** The second team takes the lead from the third quarter. After four years, its gap is about five times smaller (0.4
# against 2.2). The first line rises because the need moves away faster than the architecture follows it.
#
# **The limits of the model.** It assumes a need that always drifts, and it does not charge anything for ease of change. Yet that has a price:
# tests, clear boundaries, automation. For a tool that will live six months, the first team is right.
#
# The conclusion remains precious: **if we can change our mind cheaply, we no longer need to be right the first time.** An architecture is
# built by iterations, like the rest of the software. The alternative, planning everything before starting, makes sense when the mistake
# cannot be undone: embedded hardware, a safety standard, a fixed contract.
#
# | What to remember when choosing | Question to ask |
# |---|---|
# | Few characteristics | "If we could keep only three?" |
# | Visible conflicts | "What do we lose if we push this one?" |
# | No hole | "What is our lowest score?" |
# | The right to change | "How much would going back cost?" |
#
# **Outlook.** Chapter 5 draws the characteristics out of a real need, chapter 6 measures and monitors them, chapter 7 shows that they can
# differ from one part of the system to another. That last idea loosens the grip: we do not always have to find *one* compromise for
# everything. Chapter 19 will use it to choose a style.
#
# > **Key takeaway.** Every characteristic costs for itself and for its effects on the others. We do not maximise them all: we choose a
# > compromise with the business, we watch the lowest score, and we keep an architecture that is easy to modify. *Aim for the least worst*,
# > then improve it.
#
# **Next:** [exercises](04_exercises.ipynb), then [chapter 5, identifying characteristics](../05_identifying_characteristics/README.md).
