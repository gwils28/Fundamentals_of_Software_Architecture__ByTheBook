# %% [markdown]
# # Chapter 24 - Lecture 2: team size, warning signs, checklists
#
# [Version française](../../fr/24_effective_teams/24_lecture_2_team_size_and_checklists.ipynb)
#
# "We are late, let us add developers." The sentence sounds sensible. This lecture shows why it often fails, how to recognise a team
# that has grown too big, and how simple lists prevent mistakes that even experts make.
#
# Outline:
# 1. The number of links
# 2. First sign: process loss
# 3. Late reinforcement
# 4. Working in parallel
# 5. Second sign: pluralistic ignorance
# 6. Third sign: diffusion of responsibility
# 7. Checklists: which ones, and how long?
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 24. The texts,
# figures, data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch24_teams as c24
from archkit.plotting import set_style, title, BLUE, GREEN, AMBER, RED, INK2
set_style()

# %% [markdown]
# ## 1. The number of links
#
# In a team, each person may need to talk to every other one. With $n$ people, that makes $\frac{n(n-1)}{2}$ links.

# %%
c24.draw_channels()

# %% [markdown]
# From 4 to 18 people, the headcount is multiplied by 4.5 and the number of links by more than 25. Each link costs little: a question, a
# review, a misunderstanding to clear up. It is their number that exhausts.
#
# ## 2. First sign: process loss
#
# A team of ten never produces ten times what one person produces. The gap between the potential and the real output is called **process
# loss**. The book attributes it to Fred Brooks and his *Mythical Man-Month*; in social psychology, the term is associated with the work
# of Ivan Steiner.
#
# A minimal model: everyone has 30 useful hours per week and spends 1 hour with each colleague of the team. From when does one more person
# cost more than they bring?

# %%
n = np.arange(1, 31)
one = np.array([c24.weekly_output(k) for k in n])
split = np.array([c24.weekly_output(k, team=6) for k in n])
fig, ax = plt.subplots(figsize=(8.8, 4.6))
ax.plot(n, 30 * n, color=INK2, ls="--", lw=1.4)
ax.fill_between(n, one, 30 * n, color=RED, alpha=0.08, lw=0)
ax.plot(n, split, color=GREEN)
ax.plot(n, one, color=BLUE)
ax.scatter([n[one.argmax()]], [one.max()], s=90, color=BLUE, marker="D", zorder=4)
ax.text(14.2, 560, t("c24_loss_potential"), color=INK2, ha="right")
ax.text(24.6, 505, t("c24_loss_teams"), color=GREEN, ha="left")
ax.text(17, 262, t("c24_loss_one"), color=BLUE)
ax.text(28, 330, t("c24_loss_gap"), color=RED, ha="center")
ax.set(xlabel=t("c24_loss_x"), ylabel=t("c24_loss_y"), xlim=(1, 30.5), ylim=(0, 920))
title(ax, t("c24_loss_title"), t("c24_loss_sub"))
fig.tight_layout()
plt.show()
print({int(k): round(float(c24.weekly_output(k))) for k in (6, 10, 15, 20, 30)})

# %% [markdown]
# **Reading.** Going from 6 to 10 people adds 60 useful hours instead of 120. Around 15, the team levels off. Beyond that, each arrival
# **removes** hours. Split into teams of 6 at most, the same people keep most of their potential (green curve), on one condition: that
# these teams have little to say to each other. That is precisely what the architecture must allow (section 4).
#
# **What the model ignores.** At 30 people, it predicts an output close to zero: in reality, people stop talking to each other or form
# groups by themselves. The hour per link is invented. Remember the shape, a peak and then a fall, not the number 15.
#
# ## 3. Late reinforcement
#
# **Brooks's law** is more precise than "too many people is bad". It says: adding people to a *late* project makes it later. For a newcomer
# costs before bringing anything: they learn, and someone has to teach them.
#
# A team of 6 would finish alone in week 24. We add 4 people in week $s$. For 8 weeks, they produce nothing and each takes 40% of a veteran's
# time. Afterwards, they join the team (blue) or form a team on a separate stream of work (green).

# %%
weeks = np.arange(0, 25)
fig, ax = plt.subplots(figsize=(8.8, 4.4))
same = [c24.finish_week(s, 4) for s in weeks]
apart = [c24.finish_week(s, 4, separate=True) for s in weeks]
ax.axhline(24, color=INK2, ls="--", lw=1.4)
ax.plot(weeks, same, color=BLUE, marker="o")
ax.plot(weeks, apart, color=GREEN, marker="o")
ax.fill_between(weeks, 24, np.maximum(same, 24), color=RED, alpha=0.12, lw=0)
ax.text(24.4, 23.7, t("c24_brooks_none"), color=INK2, ha="right", va="top")
ax.text(4.0, 22.9, t("c24_brooks_same"), color=BLUE, ha="right")
ax.text(5.5, 20.1, t("c24_brooks_sep"), color=GREEN)
ax.set(xlabel=t("c24_brooks_x"), ylabel=t("c24_brooks_y"), xlim=(-0.5, 24.5), ylim=(18, 27))
title(ax, t("c24_brooks_title"), t("c24_brooks_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** Reinforcement is not always a mistake. In the first third of the project, it saves time. After the midpoint, it loses some (red
# area), and the worst moment is week 18, precisely when panic pushes people to hire. On a **separate** stream, the gain is clearly larger and
# reinforcement remains useful for longer.
#
# Hence the reflex to have when a project manager offers more people: "**which part can they take alone?**" If there is none, it must be said,
# with numbers.
#
# ## 4. Working in parallel
#
# How can we know whether people in a team get in each other's way, without waiting for the delay? The history of the code tells. Let us count
# who changed what during one month, in two teams of nine people who make the same number of changes.

# %%
c24.draw_streams(np.random.default_rng(1))

# %% [markdown]
# On the left, almost everyone touches everything: merge conflicts, crossed reviews, surprises. On the right, three streams appear; the isolated
# cells outside the blocks are the real coordination needs. Same headcount, same work, but an architecture split by domain makes the second picture
# possible (chapters 11 and 14).
#
# > **Intuition.** Ten musicians can play together if they have a score, or as three bands on three stages. Ten musicians improvising on the same
# > stage no longer make music.
#
# ## 5. Second sign: pluralistic ignorance
#
# In a meeting, the architect suggests a direct call to the bank from the website. Six people out of ten think it is a bad idea. Nobody says a word,
# because everyone thinks: "they seem to agree, I must be missing something." This is **pluralistic ignorance**: everybody rejects in private what
# everybody approves in public. Andersen made a tale of it, *The Emperor's New Clothes*.
#
# Let us simulate it. Each person speaks in turn. Someone who doubts dares to say so with a 60% chance if nobody has approved yet, and that boldness
# melts with each approval heard. As a comparison: everyone **writes** their opinion before anyone talks.

# %%
sizes = np.arange(2, 21)
turn = np.array([c24.silence(k, np.random.default_rng(k)) for k in sizes])
written = np.array([c24.silence(k, np.random.default_rng(k), written=True) for k in sizes])
fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
for k, (ax, key) in enumerate(zip(axes, ("pi", "pi2"))):
    ax.plot(sizes, 100 * turn[:, k], color=BLUE, marker="o")
    ax.plot(sizes, 100 * written[:, k], color=GREEN, marker="o")
    ax.set(xlabel=t("c24_pi_x"), ylabel="%", ylim=(0, 72), xticks=range(2, 21, 3))
    title(ax, t(f"c24_{key}_title"), t(f"c24_{key}_sub"))
axes[0].text(12, 23, t("c24_pi_turn"), color=BLUE)
axes[0].text(12, 63, t("c24_pi_written"), color=GREEN)
axes[1].text(12, 39, t("c24_pi_turn"), color=BLUE)
axes[1].text(10, 4, t("c24_pi_written"), color=GREEN)
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** On the left, the intuition of the book is confirmed: the bigger the group, the less each person dares. On the right, a nuance: the risk
# of *total* silence does not grow with size in this model, since there are also more sceptics. But it stays stuck around 36%, whereas it should
# collapse. **So size is not the only culprit: speaking order is one too.** And that can be changed tomorrow:
#
# - have opinions written before going round the table;
# - give the floor first to the quietest person, or the most junior one;
# - ask "what could make this idea fail?" rather than "does everyone agree?";
# - thank the person who objects, *even when they are wrong*.
#
# ## 6. Third sign: diffusion of responsibility
#
# A car broken down on a country road: the first passer-by stops. The same car on a motorway: thousands of cars go past, each convinced that another one
# has called. At Backbeat, the motorway is called "alert channel", and thirty people read *settlement queue blocked* there.
#
# Alone, a developer reacts with a 90% chance. Among $n$, that probability is divided by $n$ (strong dilution) or falls more slowly (mild dilution).

# %%
sizes = np.arange(1, 31)
fig, ax = plt.subplots(figsize=(8.8, 4))
for values, color, key, xy in ((c24.nobody_acts(sizes), RED, "strong", (13, 42.5)),
                               (c24.nobody_acts(sizes, dilution=0.6), AMBER, "mild", (3.4, 15.6)),
                               (np.full(30, 0.1), GREEN, "owner", (21, 11.5))):
    ax.plot(sizes, 100 * values, color=color, marker="o", ms=4)
    ax.text(*xy, t("c24_dr_" + key), color=color)
ax.set(xlabel=t("c24_dr_x"), ylabel="%", ylim=(0, 50), xlim=(0.5, 30.5))
title(ax, t("c24_dr_title"), t("c24_dr_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** With strong dilution, warning ten people instead of one raises the risk of an oversight from 10% to nearly 40%. With mild dilution, numbers
# win in the end: beyond ten recipients or so, there is almost always someone. **So everything depends on the strength of "someone else will handle it"**,
# which we do not know in advance. A named owner removes that unknown. To get below 10%, name a deputy: 1% if the two are independent.
#
# | Sign | What we observe | What the architect can do |
# |---|---|---|
# | Process loss | merge conflicts, reviews that drag on | split the work, hence the code |
# | Pluralistic ignorance | unanimous meetings, criticism in the corridor | written opinions, objections thanked |
# | Diffusion of responsibility | "I thought you were handling it" | one name per component, per alert, per task |
#
# ## 7. Checklists
#
# Pilots, even seasoned ones, follow a list before every take-off. Atul Gawande popularised the method in surgery with *The Checklist Manifesto*. The common
# point: experts who know perfectly well what to do, and who **forget** one time in a hundred.
#
# But it has to be a real checklist. Compare:

# %%
c24.draw_lists()

# %% [markdown]
# On the left, each step depends on the previous one: it is a **procedure**. Ticking boxes adds nothing to it; it is better to automate it. On the right, the
# items are independent, easy to forget, and serious in their consequences: it is a **checklist**.
#
# The book recommends three of them: **code completion** (what "done" means), **testing** (edge cases often forgotten), **software release** (configuration,
# libraries, migrations). Each incident adds an item.
#
# And that is how lists die: after enough additions, nobody reads them any more. Let us model this tension. Each additional item catches a possible omission, but
# **dilutes the attention** given to all the others.

# %%
lengths = np.arange(0, 36)
fig, ax = plt.subplots(figsize=(8.8, 4.2))
for automated, color, key, xy in ((0, BLUE, "manual", (17.5, 1.62)), (5, GREEN, "auto", (17.5, 0.95))):
    risk = np.array([c24.residual_risk(k, automated) for k in lengths])
    ax.plot(lengths, risk, color=color)
    ax.scatter([risk.argmin()], [risk.min()], marker="D", s=80, color=color, zorder=4)
    ax.text(*xy, t("c24_len_" + key), color=color, ha="right")
    print(t("c24_len_" + key), int(risk.argmin()), round(float(risk.min()), 2))
ax.set(xlabel=t("c24_len_x"), ylabel=t("c24_len_y"), ylim=(0, 2.7), xlim=(0, 35))
title(ax, t("c24_len_title"), t("c24_len_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** About ten items cut the omissions by more than half. At thirty, the list hardly protects any more. The green curve shows the best lever: **giving the
# machine everything it can check** lowers the risk at every length. (The figures are invented; an imperfect tool would bring a smaller gain.)
#
# A real example. Three items of a "code completion" list, checked with a few lines of code analysis:

# %%
print(c24.SAMPLE)
for line, rule in c24.code_problems(c24.SAMPLE):
    print(t("c24_cp", n=line, what=t("c24_cp_" + rule)))

# %% [markdown]
# These three items leave the list: they no longer need anyone's attention. What remains is what requires judgement: "is the error message understandable by a
# customer?"
#
# **What if the team ticks without reading?** Three levers, from the best to the last resort: write the list *with* the team; explain which incident motivated each
# item; run a random check from time to time, since people do better when they know they are observed (the **Hawthorne effect**). Handle this last lever with
# care: the real size of the effect is debated by researchers, and surveillance that is too visible destroys trust.
#
# **An important nuance.** Surgical checklists showed spectacular effects in hospitals that had made them their own, and much more modest ones where they were imposed
# from above. The list is only a support: commitment is what protects.
#
# > **Key takeaway.** Links grow like $n^2$: a team has a peak of output, then goes down. Reinforcement helps if it comes early and on a separate stream. Watch three
# > signs: process loss, pluralistic ignorance, diffusion of responsibility. A good checklist is short, has no imposed order, is written with the team, and loses its
# > items to the machine as soon as possible.
#
# **Next:** [exercises](24_exercises.ipynb), then [chapter 25, negotiation and leadership](../25_negotiation_and_leadership/README.md).
