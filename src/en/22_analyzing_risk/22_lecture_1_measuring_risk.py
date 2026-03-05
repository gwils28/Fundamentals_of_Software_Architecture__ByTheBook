# %% [markdown]
# # Chapter 22 - Lecture 1: measuring risk
#
# [Version française](../../fr/22_analyzing_risk/22_lecture_1_measuring_risk.ipynb)
#
# Every architecture contains risks. Some show up in production: a database that fails, a crowd that is too big. Others sit in the
# structure: a service that everybody depends on. Looking for them is not pessimism. It means choosing **where to spend** a budget
# that will never be enough to protect everything.
#
# This lecture builds a measuring instrument, then shows its flaws. [Lecture 2](22_lecture_2_risk_storming.ipynb) uses it as a group.
#
# Outline:
# 1. The risk matrix
# 2. What the matrix hides
# 3. Assessing a whole system
# 4. Showing less to be understood
# 5. Direction: what gets worse, what gets better
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 22. The text, figures, data and
# simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch22_risk as c22
from archkit.plotting import set_style, title, GREEN, BLUE, RED, INK2, NEUTRAL
set_style()

# %% [markdown]
# ## 1. The risk matrix
#
# "This is risky." "No, it isn't." Without a common rule, a discussion about risk is a clash of temperaments. The matrix replaces an
# adjective with two questions:
#
# 1. **Impact**: if it happens, how bad is it? 1, 2 or 3.
# 2. **Likelihood**: what are the chances that it happens? 1, 2 or 3.
#
# Then multiply the two.

# %%
c22.draw_matrix([(3, 1, t("c22_m_db")), (3, 3, t("c22_m_opening")), (1, 1, t("c22_m_typo")), (1, 2, t("c22_m_mail")),
                 (3, 2, t("c22_m_grid"))])

# %% [markdown]
# **An example.** What is the risk "the database fails" worth? Impact: no more sales, so 3. Likelihood: the database has a standby
# that takes over, so 1. Total: 3, a medium risk. Without a standby, the likelihood would go up to 2 and the risk to 6. The matrix
# shows **what an architecture decision has bought**.
#
# Two rules of use:
#
# - **impact first.** It is better known: it depends on the business. An impact of 1 closes the discussion;
# - **when in doubt about the likelihood, write 3**, until proven otherwise. "I don't know" does not mean "unlikely". And for a technology
#   that the team does not know at all, write **9 by default**: the matrix cannot help when you ignore both how the thing breaks and how
#   often.
#
# Notice that 5, 7 and 8 do not exist: these are not fine measurements, but three baskets.
#
# ## 2. What the matrix hides
#
# Multiplying ranks is handy, but it is not a true calculation. Between impact 2 and impact 3 there may be a factor of ten. Let us give
# an invented but plausible value to each level: impact 1, 2 or 3 costs €5k, €50k or €500k; likelihood 1, 2 or 3 means a 5, 30 or 80%
# chance per year. Now compare the score with the mean loss.

# %%
fig, ax = plt.subplots(figsize=(9.4, 4.8))
for i in (1, 2, 3):
    for p in (1, 2, 3):
        x, y = i * p, c22.expected_loss(i, p)
        ax.scatter([x], [y], s=110, color=c22.LEVEL_COLOR[c22.level(x)], edgecolors=INK2, zorder=3)
        dx, ha = (10, "left") if x < 9 else (-10, "right")
        ax.annotate(t("c22_eur_cell", i=i, p=p), (x, y), xytext=(dx, 0), textcoords="offset points", ha=ha, va="center", fontsize=8.8, color=INK2)
ax.set_yscale("log")
ax.set_yticks([0.1, 1, 10, 100, 1000], [fmt(0.1, 1), "1", "10", "100", fmt(1000, 0)])
ax.set_xticks([1, 2, 3, 4, 6, 9])
ax.set_xlim(0.5, 9.6)
ax.set_xlabel(t("c22_eur_x"))
ax.set_ylabel(t("c22_eur_y"))
title(ax, t("c22_eur_title"), t("c22_eur_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **How to read it.** Look at column 3. A rare disaster (impact 3, likelihood 1) costs €25k per year on average; a frequent nuisance (1
# and 3) costs 4. Same score, six times more expensive. Worse: the rare disaster, rated 3, weighs more than the "medium everywhere" risk,
# rated 4 (€15k).
#
# This is no reason to throw the matrix away. Its job is to help people **talk and sort quickly**, and it does it well: all the red risks are
# far above the green ones. But:
#
# | Use | Matrix from 1 to 9 | Estimate in euros |
# |---|---|---|
# | Sort twenty risks in an hour | excellent | too slow |
# | Compare two risks with the same score | blind: go back to the impact | useful |
# | Justify spending €100k | not enough | necessary |
# | Apparent precision | modest, and it shows | misleading if the figures are guesses |
#
# > **Advice.** With equal scores, deal with the higher **impact** first.
#
# ## 3. Assessing a whole system
#
# A lone score does not say where to start. The **risk assessment** crosses two axes:
#
# - in rows, the **criteria**: the architecture characteristics that matter for this system, and only those;
# - in columns, the **context**: the business domains.
#
# Why domains rather than services? Because many risks live **between** services: a sale cut in two, a lost message. Going service by
# service, you would not see them.

# %%
c22.draw_assessment(t("c22_ass_title"), t("c22_ass_sub"))

# %% [markdown]
# **How to read it.** The totals can be read both ways:
#
# - **by column**: the opening of sales concentrates the risk (31 points out of 93). Attention must go there, which is consistent with
#   [chapter 19](../19_choosing_a_style/README.md), where this domain called for an architecture of its own;
# - **by row**: data integrity comes first (22), ahead of availability (20). Nobody would have said so spontaneously: an outage makes
#   noise, a wrong payout does not.
#
# Yet the total has a blind spot.

# %%
m = c22.scores()
order = np.argsort(m.sum(axis=1))
fig, ax = plt.subplots(figsize=(9, 3.4))
ax.barh(range(5), m.sum(axis=1)[order], color=NEUTRAL[300], height=0.62)
for row, i in enumerate(order):
    ax.text(m[i].sum() + 0.3, row, m[i].sum(), va="center", color=INK2)
    ax.scatter([m[i].max()], [row], s=230, color=RED, zorder=3)
    ax.text(m[i].max(), row, m[i].max(), ha="center", va="center", color="white", fontweight="bold", zorder=4)
ax.scatter([], [], s=80, color=RED, label=t("c22_sum_max"))
ax.scatter([], [], s=80, marker="s", color=NEUTRAL[300], label=t("c22_sum_total"))
ax.legend(loc="lower right")
ax.set_yticks(range(5), [t(f"c22_k_{c22.CRITERIA[i]}") for i in order])
ax.set_xlim(0, 27)
ax.set_xlabel(t("c22_sum_x"))
ax.grid(axis="y", visible=False)
title(ax, t("c22_sum_title"), t("c22_sum_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# Elasticity has the second lowest total (17), and yet it holds **the only 9** in the table. A row can be quiet on average and hide a bomb.
# Always read the totals **and** the maximums.
#
# ## 4. Showing less to be understood
#
# You present this table to the management. Twenty-five cells, three colours, ten totals: everyone will look at their own. Let us keep only
# what calls for a decision.

# %%
c22.draw_assessment(t("c22_fil_title"), t("c22_fil_sub"), only_high=True)

# %% [markdown]
# Eight cells. The conversation can begin: "here are our eight high risks, four of them about the opening of sales".
#
# > **Keep the filter honest.** You remove details, not embarrassing information. Say that the other cells exist and where to read them.
# > A filter whose threshold changes from one meeting to the next becomes manipulation.
#
# ## 5. Direction: what gets worse, what gets better
#
# The assessment is a snapshot. A 4 that goes up is more worrying than a 6 that goes down. So a third piece of information is needed: the
# **direction**. Where can it be found? Not in impressions, but in repeated measurements, the fitness functions of chapter 6. Each cell of
# the table has an indicator: number of discrepancies per day, response time, margin before saturation...
#
# Here are three indicators simulated over twelve weeks. For each one, we fit a line and ask whether the slope is clear, or whether chance
# could explain it.

# %%
measured = c22.indicators()
cells = [("integrity", "opening"), ("elasticity", "opening"), ("availability", "purchase")]
fig, axes = plt.subplots(1, 3, figsize=(12, 3.7), sharey=True)
for k, (ax, cell, color) in enumerate(zip(axes, cells, (RED, GREEN, BLUE))):
    y = measured[cell]
    x = np.arange(len(y))
    ax.plot(x, y, "o", color=color)
    ax.plot(x, np.polyval(np.polyfit(x, y, 1), x), color=color, lw=1.6, ls="-" if c22.trend(y) else ":")
    ax.set_xlabel(t("c22_ser_x"))
    ax.set_ylim(25, 75)
    title(ax, t(f"c22_ser_t{k}"), t("c22_ser_sub") if k == 0 else None)
    ax.title.set_fontsize(11)
fig.tight_layout()
plt.show()

# %% [markdown]
# The third series seems to go up. Yet its data were drawn at random, without any trend: the eye sees slopes everywhere. Our rule: announce
# a trend only when the slope exceeds **three times** its uncertainty. A lower threshold would raise alarms for nothing. With two times, this
# series would have triggered one, and there would be on average 1.4 false trends among Backbeat's 19 stable cells; with three times, 0.2.
# In exchange, real trends are spotted a little later. Another trade-off.

# %%
c22.draw_assessment(t("c22_dir_title"), t("c22_dir_sub"), direction=c22.trends())

# %% [markdown]
# **How to read it.** The same table now tells another story.
#
# - **Data integrity** is getting worse in three domains at once. Three symptoms, probably a single cause: the delayed copy between the grid
#   and the database, or a subscriber that processes the same event twice.
# - **The 9 of elasticity is going down**: load tests are paying off. It is still the highest, but no longer the most pressing.
# - **The performance of concert search**, a 4 that nobody was looking at, is going up. If nothing changes, it will end up in the red.
#
# The book shows direction with triangles: pointing up when the risk **goes up**, down when it goes down, and a circle when it does not move.
# To some people, a green arrow pointing up would mean "good news": always add a key.
#
# | | Advantage | Limit |
# |---|---|---|
# | Simple assessment | done in one meeting | out of date within a month |
# | With direction | shows where to act before it is too late | needs regular measurements, hence an investment |
#
# **Alternatives.** For large financial risks, you can estimate ranges and simulate the possible losses. For dangerous systems (medical,
# transport), standardised methods examine each failure one by one. In every case the matrix remains a good first step: it tells where these
# more expensive methods are justified.
#
# > **Key takeaway.** Risk = impact × likelihood, in three baskets. Impact comes first, and the unknown is worth the maximum. Assess by
# > criterion and by **domain**, read totals and maximums, show the essentials, and follow the **direction** with measurements.
#
# **Next:** [lecture 2, looking for risks together](22_lecture_2_risk_storming.ipynb).
