# %% [markdown]
# # Chapter 25 - Lecture 2: leading a team
#
# [Version française](../../fr/25_negotiation_and_leadership/25_lecture_2_leadership.ipynb)
#
# An architect rarely leads people in the hierarchical sense. People follow because the ideas are clear, because the architect helps, because the architect is there. This
# lecture reviews what builds that trust: speaking simply, aiming far while moving in small steps, choosing one's words, protecting the team's time.
#
# Outline:
# 1. The 4 Cs
# 2. Accidental complexity
# 3. Pragmatic and visionary
# 4. Example rather than title
# 5. Meetings: filter
# 6. Meetings: group
# 7. Being present
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 25. The texts,
# dialogues, figures, data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch25_negotiation as c25
from archkit.plotting import set_style, title, BLUE, GREEN, RED, INK2, NEUTRAL
set_style()

# %% [markdown]
# ## 1. The 4 Cs
#
# The book sums up the expected behaviour in four words: *communication, collaboration, clear, concise*. (Nothing to do with the four levels of the C4 model, chapter 23.)

# %%
c25.draw_four_cs()

# %% [markdown]
# The symptoms at the bottom are useful: a sentence overheard in a corridor is easier to spot than a missing quality. If people speak of "**their** architecture", what is
# missing is collaboration, not the diagram.
#
# ## 2. Accidental complexity
#
# There are two kinds of complexity. **Essential** complexity comes from the problem: absorbing 6,000 requests per second without selling a seat twice is hard, whatever we do.
# **Accidental** complexity comes from us: we made hard a problem that was not. (The distinction is due to Fred Brooks.)
#
# Here are two architectures that provide exactly the same service. Suppose 8 ms per step and 99.9% availability for each.

# %%
c25.draw_complexity()

# %% [markdown]
# **Reading.** The six red boxes bring nothing to the customer. They cost 48 ms per purchase and some fifty hours of downtime per year, not to mention the time spent
# understanding them. Why do they exist? Rarely out of incompetence: to "be ready just in case", to try a tool, sometimes to prove one's worth or to remain indispensable.
#
# **Three questions to avoid it**: which need of today does this box serve? What happens if we remove it? Can I explain it to a newcomer in two sentences? There is a
# counterpart: removing a useful insulation layer (an adapter in front of the bank, if we really intend to change banks) would be simplifying too hastily.
#
# ## 3. Pragmatic and visionary
#
# Traffic rises for no clear reason, and the pages are slow. An architect who is only **visionary** proposes a *data mesh*: data distributed by domain, with dedicated teams. An
# architect who is only **pragmatic** adds a server and moves on. The effective architect starts with a question: **where is the bottleneck?**
#
# A model of the "network" stage: the web servers withstand 700 requests per second; the database handles 1,000 SQL queries per second; each page makes 3 reads (the programme) and 1
# write (a seat). The smallest limit wins.

# %%
names = list(c25.OPTIONS)
fig, ax = plt.subplots(figsize=(9.4, 4))
for y, name in enumerate(names):
    load, limit = c25.max_load(name)
    ax.barh(y, load, color=GREEN if load >= 600 else NEUTRAL[400], height=0.6)
    ax.text(load + 8, y, t("c25_opt_row", w=c25.OPTIONS[name][-1], b=t("c25_opt_" + limit)), va="center", fontsize=9,
            color=INK2, bbox=dict(fc="#F7F8F6", ec="none", pad=1), zorder=4)
ax.axvline(600, color=RED, ls="--", lw=1.6)
ax.text(596, -0.62, t("c25_opt_peak"), color=RED, ha="right", va="center", fontsize=9.5)
ax.set_yticks(range(len(names)), [t("c25_opt_" + n) for n in names])
ax.set(xlabel=t("c25_opt_x"), xlim=(0, 880), ylim=(4.6, -0.95))
title(ax, t("c25_opt_title"), t("c25_opt_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** Today, the database saturates at 250 requests per second. The *data mesh* moves the analytics away, which only weigh 10% of the database: forty weeks for 25 more requests.
# One database per service doubles the capacity without reaching the peak. A simple **cache for the programme**, two weeks of work, meets the need and moves the bottleneck to the web
# servers, which are easy to multiply.
#
# The *data mesh* is not a bad idea: it is a good idea **for another problem**. Being pragmatic means looking at the budget, the deadline, the skills of the team, the trade-offs and the
# technical limits before getting enthusiastic. (The model is crude: it ignores database locks, slow answers and the freshness of the cache.)
#
# And the vision? We keep it, in the form of a road with **triggers**.

# %%
c25.draw_roadmap()

# %% [markdown]
# Each step solves a present problem *and* goes in the right direction. Writing the trigger in advance avoids two mistakes: building too early, and finding out too late. Management sees a
# controlled budget, the team sees feasible work, and everyone knows where we are going.
#
# ## 4. Example rather than title
#
# "Do it, I am the architect." It works once. Respect comes from elsewhere: work done together, listening, and **words**. Compare.

# %%
who = (t("c25_lea"), t("c25_you"))
fig, axes = plt.subplots(2, 1, figsize=(10.8, 7.6), height_ratios=[1, 1.08])
c25.dialogue([(0, "c25_a1", None, None), (1, "c25_a2", "c25_a2n", "-"), (0, "c25_a3", "c25_a3n", "-")], who,
             t("c25_ask_bad"), ax=axes[0])
c25.dialogue([(0, "c25_a1", None, None), (1, "c25_b2", "c25_b2n", "+"), (0, "c25_b3", "c25_b3n", "+")], who,
             t("c25_ask_good"), ax=axes[1])
fig.tight_layout()
plt.show()

# %% [markdown]
# The technical advice is the same. But the question brought out what only Léa knew: seats must not be cached. **"Have you considered..." is not politeness, it is a way of obtaining
# information.**
#
# Other simple gestures, and their limits:
#
# | Gesture | Why it works | Watch out |
# |---|---|---|
# | Call people by their name, well pronounced | acknowledges the person | be sincere, otherwise it rings false |
# | Ask for a favour rather than demand: "I waited too long, can you help me?" | people like to help and hate to obey | only if it is true, and rarely: credit runs out; accept a "no" |
# | Correct in private, praise in public | saves face | do not let hurtful behaviour pass |
# | Help with a problem before being asked | makes you the go-to person | helping is not doing it for them |
# | Host a technical lunch | sharing, visibility | voluntary, and not always you |
#
# A line such as "that is a dumb idea" costs far more than the idea it dismisses: nobody will suggest anything any more, and we are back to the pluralistic ignorance of chapter 24. Gerald
# Weinberg said it in one phrase: whatever the problem, it is always a people problem. It is an exaggeration, and an excellent reflex.
#
# The book also insists on respecting personal distance: a handshake is enough, taking cultures and people into account, and one knows when to back off if someone does not feel like talking.
#
# ## 5. Meetings: filter
#
# An architect's calendar fills up by itself. Yet an hour in a meeting is an hour away from the team. There are two kinds of meetings: those **imposed on you** and those **you impose**. For
# the former, filter.

# %%
c25.draw_filter()

# %% [markdown]
# Two useful consequences: if both the architect *and* a developer are invited, the architect can go alone and protect the work of the team. And asking for the agenda is not rude: it is what
# makes it possible to come prepared.
#
# For the meetings you impose, the question is reversed: is what I have to say worth the added-up time of everyone present? One hour for eight people is a day of work. A message is often enough.
#
# ## 6. Meetings: group
#
# Writing code requires long concentration, which Csikszentmihalyi named **flow**. Paul Graham contrasts the *manager's* schedule, cut into hours, with the *maker's*, which needs half-days. A
# meeting in the middle of the afternoon does not cost half an hour: it cuts the afternoon in two.
#
# Here is the week of the Seating team. On the right, the meetings where the architect can represent the team (amber) have been removed, and the others grouped right after lunch.

# %%
fig, axes = plt.subplots(1, 2, figsize=(13, 5))
c25.draw_week(c25.WEEK, axes[0], t("c25_week_before"))
c25.draw_week(c25.tidy_week(), axes[1], t("c25_week_after"))
fig.tight_layout()
plt.show()

# %% [markdown]
# No day was "full", and only two and a half hours of meetings out of nine have been removed. Yet deep work goes from less than 10 hours to more than 30.
#
# Is this an example chosen to convince? Let us generalise: 30-minute meetings placed **at random** in the day, compared with the same meetings grouped, and with the naive calculation "8 hours
# minus the meetings".

# %%
counts = np.arange(0, 9)
rng = np.random.default_rng(3)
at_random = [np.mean([c25.focus_hours(c25.random_day(n, rng)) for _ in range(1500)]) for n in counts]
grouped = [c25.focus_hours(c25.group(c25.random_day(n, rng))) for n in counts]
fig, ax = plt.subplots(figsize=(8.8, 4.2))
ax.plot(counts, 8 - 0.5 * counts, color=INK2, ls="--", lw=1.4)
ax.plot(counts, grouped, color=GREEN, marker="o")
ax.plot(counts, at_random, color=BLUE, marker="o")
ax.text(5.5, 5.6, t("c25_focus_naive"), color=INK2)
ax.text(3.0, 5.15, t("c25_focus_group"), color=GREEN, ha="left")
ax.text(1.2, 2.9, t("c25_focus_random"), color=BLUE, ha="left")
ax.set(xlabel=t("c25_focus_x"), ylabel=t("c25_focus_y"), ylim=(0, 8.6))
title(ax, t("c25_focus_title"), t("c25_focus_sub"))
fig.tight_layout()
plt.show()
print({int(n): (round(float(a), 1), float(g)) for n, a, g in zip(counts, at_random, grouped)})

# %% [markdown]
# **Reading.** Four half-hour meetings remove 2 hours on paper. Placed at random, they leave about 3 hours of deep work; grouped, 5.5. From six meetings on, even grouping no longer saves the day:
# some must be removed.
#
# **What the model ignores**: the 2-hour threshold and the 15 minutes to get going again are assumptions, some tasks fit in an hour, and some people cope well with interruptions. Grouping has a
# cost too: after two hours of back-to-back meetings, nobody listens any more. The right time is decided **with** the team, often first thing in the morning, after lunch or at the end of the day.
#
# ## 7. Being present
#
# | Situation | What helps | What pushes away |
# |---|---|---|
# | Same office | sitting with the team | a closed office on another floor |
# | Same site | walking around, keeping a fixed slot for questions | showing up only at reviews |
# | Remote | an open channel, posted hours of availability, careful writing | piling up video calls to "stay in touch" |
#
# Remotely, clear writing becomes the architect's first quality: a well-written decision (chapter 21) works while everybody sleeps.
#
# **Advantages and limits of leadership without authority.** It creates commitment, brings problems to the surface and survives the leader's absence. But it is slow to build, easy to lose, and does not
# replace a firm decision in the middle of an outage. A good architect knows how to say "here, I am the one who decides, and here is why", and says it rarely.
#
# > **Key takeaway.** Communicate, collaborate, clear, concise. Hunt down the complexity you created yourself. Look for the bottleneck before the solution, and keep the vision as steps with triggers.
# > Prefer the question to the order. Filter meetings, then group them: the team's time is counted in blocks, not in minutes.
#
# **Next:** [exercises](25_exercises.ipynb), then [chapter 26, the intersections](../26_architectural_intersections/README.md).
