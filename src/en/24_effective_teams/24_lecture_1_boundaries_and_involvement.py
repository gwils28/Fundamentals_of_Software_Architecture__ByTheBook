# %% [markdown]
# # Chapter 24 - Lecture 1: the right freedom, the right presence
#
# [Version française](../../fr/24_effective_teams/24_lecture_1_boundaries_and_involvement.ipynb)
#
# An architecture only exists if a team builds it. The architect therefore influences the result as much through the way
# of working with the developers as through technical choices. Two dosages decide almost everything: **how much freedom**
# to leave to the team, and **how much presence** to offer it.
#
# Outline:
# 1. Pulling down the wall
# 2. Constraints form a room
# 3. What is the right size? A small calculation
# 4. Three ways of being an architect
# 5. Measuring the involvement needed
# 6. Involvement changes over time
# 7. Saying who decides what
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 24. The texts,
# figures, data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch24_teams as c24
from archkit.plotting import set_style, title, BLUE, GREEN, AMBER, INK2
set_style()

# %% [markdown]
# ## 1. Pulling down the wall
#
# In the traditional organisation, the architect analyses, draws, then hands over. The team codes. Between the two, a wall:
# another floor, another department, another meeting.

# %%
c24.draw_collaboration()

# %% [markdown]
# The wall on the left does not block the plans: they get through very well. It blocks **the way back**. The team discovers
# that the seat grid does not fit in memory, works around the problem, and the architect keeps reasoning about a system that
# no longer exists. On the right, the architect is part of the team, even remotely and even when following several teams: the
# architect explains, helps, and **learns** what does not work.
#
# ## 2. Constraints form a room
#
# The architect sets constraints: "modules talk through events", "a single relational database". The book offers a very
# telling image: these constraints are the **walls of a room** in which the team works. The amber dots below are the usable
# tools and solutions; the grey ones are out of reach.

# %%
c24.draw_rooms()

# %% [markdown]
# - **Too small**: the team can no longer pick the right library. It works around, loses heart, and the best people leave.
# - **Too large**: everything is possible, so everything is debated. The team piles up experiments and ends up doing the
#   architect's job, without the mandate.
# - **Just right**: enough choice to do well, enough walls to move forward.
#
# ## 3. What is the right size? A small calculation
#
# Let us translate the image. For each technical choice, the architect allows $k$ solutions. Each one suits the problem more or
# less (a random mark between 0 and 1). The team studies them all, which costs $a$ hours per solution, keeps the best, and pays
# workarounds in proportion to what it lacks. On average:
#
# $$\text{hours lost}(k) = a\,k + \frac{b}{k+1}$$
#
# The first term is the price of a room that is too large, the second that of a room that is too small. Let us take $b = 40$ h
# and three teams that study a solution more or less quickly.

# %%
fig, ax = plt.subplots(figsize=(8.8, 4.6))
ks = np.arange(1, 17)
line = np.linspace(1, 16, 200)
for key, browse, color, xy in (("junior", 4, AMBER, (2.6, 49)), ("mixed", 1.5, BLUE, (10.4, 25.5)),
                               ("senior", 0.6, GREEN, (10.0, 6.3))):
    ax.plot(line, browse * line + 40 / (line + 1), color=color, lw=1.6)
    ax.scatter(ks, [c24.choice_cost(k, browse, 40, np.random.default_rng(k)) for k in ks], color=color, s=26)
    k = c24.best_room(browse, 40)
    ax.scatter([k], [browse * k + 40 / (k + 1)], marker="D", s=95, color=color, zorder=4)
    ax.text(*xy, t("c24_u_" + key), color=color, fontsize=9.5)
    print(t("c24_u_" + key), "->", fmt(k, 1))
ax.set(xlabel=t("c24_u_x"), ylabel=t("c24_u_y"), ylim=(0, 60), xlim=(0.5, 16.5))
title(ax, t("c24_u_title"), t("c24_u_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** The three curves have a dip, and that dip **moves**. A junior team, which needs a long time to assess a
# solution, is better off receiving only two. An experienced team benefits from seven. The same set of constraints protects the
# first and suffocates the second.
#
# Notice the shape too: left of the dip, the curve rises sharply; right of it, gently. For the experienced team, erring towards
# "a little too much freedom" costs far less than the opposite. For the junior team, too much choice soon costs a lot.
#
# **What the model ignores**: developers who each choose their own solution (consistency is lost), motivation, learning, and the
# fact that the room can be enlarged over time.
#
# ## 4. Three ways of being an architect
#
# Constraints that are too tight or too loose often come from a posture. The book exaggerates on purpose and describes three of
# them. Here is what each hands over to the team for the same need: *hold a seat for ten minutes*.

# %%
c24.draw_personalities()

# %% [markdown]
# | | The control freak | The armchair architect | The effective architect |
# |---|---|---|---|
# | Decides | everything, down to the classes | almost nothing | the component, its operations, its limits |
# | The room is | too small | too large | just right |
# | The team | obeys, then gets bored | gropes, does the architect's job | designs and decides |
# | How one becomes it | promoted developer who misses the craft | spread over too many projects, far from the code | by working with the team |
# | Warning sign | "use this pattern" | "that is an implementation detail" | - |
#
# The first trap awaits new architects above all: designing classes is what they did best. The second arrives unannounced, one
# meeting after another. In both cases the remedy is the same: stay **close enough to the code to know**, and far enough to let
# people work.
#
# Note that the control freak is not always wrong. A junior team facing a hard problem needs precise instructions. So the question
# is not "which architect am I?" but "**which one is needed here?**"
#
# ## 5. Measuring the involvement needed
#
# The book adapts an idea of Roy Osherove, **elastic leadership**: the architect's presence stretches or shrinks depending on the
# team. Five factors, each marked from -20 (the team manages on its own) to +20 (it needs you):
#
# | Factor | Towards -20 | Towards +20 | Why |
# |---|---|---|---|
# | Familiarity | they have already worked together | they are getting to know each other | a close-knit team organises itself |
# | Size | 5 people or fewer | 12 or more | coordination explodes (lecture 2) |
# | Experience | mostly senior | mostly junior | need for mentoring |
# | Complexity | simple project | very complex project | more delicate decisions |
# | Duration | 2 months | 2 years | momentum fades, postponements pile up |
#
# The last one is surprising. On a short project, urgency is enough to hold the course; on a long one, the hard subjects slip from
# month to month, and someone has to bring them back.
#
# Our version is graduated: between the two bounds, the mark varies along a straight line. Let us apply it to three Backbeat teams:
# **Access control** (4 seniors who hardly know each other, simple 2-month project), **Seat grid** (5 close-knit people, very complex
# 5-month project) and **Settlement** (10 people, mostly juniors, 14 months).

# %%
c24.draw_scores()

# %% [markdown]
# **Reading.** Access control asks for a light presence: answer questions, check the course. Settlement asks for real day-to-day
# support.
#
# The **seat grid** deserves a pause. Its total advises stepping back, although it is the riskiest project of the company. The sum
# drowned the +20 of complexity under four negative marks. The score says: "this team needs no help to *organise itself*". It does
# not say that the architect may ignore its *decisions*. **A total does not replace reading the rows.**
#
# Is the total at least solid? The five factors have no reason to weigh the same. Let us draw their importance at random 5,000 times.

# %%
fig, ax = plt.subplots(figsize=(9, 4))
weights = c24.random_weights(5000, np.random.default_rng(2))
spots = {"gates": (-78, 480), "grid": (-10, 330), "settlement": (66, 900)}
for (name, team), color in zip(c24.TEAMS.items(), (BLUE, GREEN, AMBER)):
    scores = c24.involvement(team)
    totals = np.array([sum(scores[f] * w[f] for f in scores) for w in weights])
    ax.hist(totals, bins=np.arange(-100, 101, 4), color=color, alpha=0.65)
    ax.text(*spots[name], t("c24_team_" + name), color=color, ha="center", fontweight="bold")
    same = np.mean([c24.posture(x) == c24.posture(sum(scores.values())) for x in totals])
    print(t("c24_sens_share", name=t("c24_team_" + name), p=fmt(same, 0, pct=True)))
for x in (-33, 33):
    ax.axvline(x, color=INK2, lw=1, ls="--")
ax.set(xlabel=t("c24_sens_x"), yticks=[], xlim=(-100, 100), ylim=(0, 1450))
title(ax, t("c24_sens_title"), t("c24_sens_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# For access control, the conclusion survives almost every weighting. For the seat grid, nearly one draw in three changes the
# posture, and one in five for settlement, which sits very close to a boundary: the number is an invitation to discuss, not an
# answer. That is the right use of this kind of grid: **structure the conversation**, then decide with what we know of the team.
#
# ## 6. Involvement changes over time
#
# This score is often computed at the start and then forgotten. Let us redo the calculation every month for the Settlement team:
# people get to know each other, juniors improve, the end approaches. In the eighth month, three people leave and are replaced.

# %%
fig, ax = plt.subplots(figsize=(8.8, 4.2))
path = c24.settlement_path()
for lo, hi, key in ((-60, -33, "step_back"), (-33, 33, "facilitate"), (33, 60, "guide")):
    ax.axhspan(lo, hi, color=c24.POSTURE_COLORS[key], alpha=0.12, lw=0)
    ax.text(14.35, (max(lo, -52) + min(hi, 52)) / 2, t("c24_p_" + key), ha="right", va="center",
            color=c24.POSTURE_COLORS[key], fontweight="bold")
ax.plot(range(len(path)), path, color=INK2, marker="o")
ax.annotate(t("c24_path_leave"), (8, path[8]), xytext=(8.3, 38), fontsize=9.5, color=INK2, ha="center",
            arrowprops=dict(arrowstyle="->", color=INK2))
ax.set(xlabel=t("c24_path_x"), ylabel=t("c24_path_y"), xlim=(-0.4, 14.5), ylim=(-60, 60))
title(ax, t("c24_path_title"), t("c24_path_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# An architect who kept in June the posture of January would become a control freak without having changed. And a group departure
# raises the need again overnight. Redo the calculation **at each event**: arrival, departure, change of scope.
#
# ## 7. Saying who decides what
#
# The walls of the room must also be **visible**. The classic example is adding a library. Without a rule, one developer asks
# permission for everything, another for nothing. One drawing is enough.

# %%
c24.draw_rights()

# %% [markdown]
# The criterion is not the size of the library but **the cost of going back**. A PDF generator is replaced in a day. Database access
# runs through the whole code.
#
# Before proposing a library, the team answers two questions:
#
# 1. **Does it duplicate** something we already have?
# 2. **What justifies it**, technically *and for the company*?
#
# The second half of question 2 is a remarkably gentle and powerful tool. To a developer who wants to rewrite settlement in a favourite
# language, the answer is not "no" but "fine, if you show what Backbeat gains from it, training and rewriting included". Either the
# developer finds something, and we learn; or the developer reaches the conclusion alone.
#
# | Way of guiding | Advantage | Drawback | Choose it if |
# |---|---|---|---|
# | Approve everything yourself | consistency | bottleneck, team treated like children | juniors, critical stakes, short period |
# | Principles and decision rights | fast, makes people responsible | needs trust and an occasional review | most cases |
# | Let things happen | immediate speed | drift, duplicates | throwaway prototype |
# | Automatic checks (chapter 6) | impartial, permanent | only cover what can be measured | as a complement, whenever possible |
#
# **Perspective.** When teams become numerous, this map of rights becomes a company matter: each team decides within its own scope, and
# only what commits the others goes up (chapter 26). The opposite risk exists: a map with fifty boxes turns back into a room that is too
# small.
#
# > **Key takeaway.** Constraints form a room: too small, it suffocates; too large, it misleads; its right size depends on the team.
# > Five factors (familiarity, size, experience, complexity, duration) help to dose one's presence; the total opens the discussion, it
# > does not close it, and it must be recomputed. Finally, say clearly who decides what, according to the cost of going back.
#
# **Next:** [lecture 2, team size and checklists](24_lecture_2_team_size_and_checklists.ipynb).
