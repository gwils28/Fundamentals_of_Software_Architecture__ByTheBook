# %% [markdown]
# # Chapter 22 - Lecture 2: looking for risks together
#
# [Version française](../../fr/22_analyzing_risk/22_lecture_2_risk_storming.ipynb)
#
# [Lecture 1](22_lecture_1_measuring_risk.ipynb) provided an instrument. Who should hold it? Not the architect alone. This lecture presents
# **risk storming**, a workshop where people look for risks together, then applies it to Backbeat in three sessions.
#
# Outline:
# 1. Why several people
# 2. Three phases
# 3. Why start in silence
# 4. Reaching agreement
# 5. Mitigating: how much, and at what price?
# 6. Three sessions at Backbeat
# 7. Beyond architecture
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 22. The text, figures, data and
# simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch22_risk as c22
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, RED, INK2, NEUTRAL, SECONDARY
set_style()

# %% [markdown]
# ## 1. Why several people
#
# Two reasons: one always forgets something, and nobody knows every part of a system in detail.
#
# **A small model.** Twenty risks are spread over five areas (network, data, payment, security, business). Each person masters one area: there,
# they notice a risk seven times out of ten. Elsewhere, once out of ten. How many risks are noted by **at least one person**?

# %%
n = np.arange(1, 11)
fig, ax = plt.subplots(figsize=(9, 4.3))
for diverse, key, color in ((True, "div", GREEN), (False, "same", NEUTRAL[500])):
    y = np.array([100 * c22.coverage(k, diverse) for k in n])
    ax.plot(n, y, color=color, marker="o")
    ax.text(10.2, y[-1], t(f"c22_cov_{key}"), color=color, va="center")
    ax.annotate(fmt(y[4] / 100, 0, pct=True), (5, y[4]), xytext=(0, 9 if diverse else -16), textcoords="offset points", ha="center", color=color)
ax.set_xlim(0.7, 12.4)
ax.set_xticks(n)
ax.set_ylim(0, 102)
ax.set_xlabel(t("c22_cov_x"))
ax.set_ylabel(t("c22_cov_y"))
title(ax, t("c22_cov_title"), t("c22_cov_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **How to read it.** Alone, you see 22% of the risks. Five people with varied specialities see 81% of them; five people with the same job,
# 53%. It takes ten similar people to match four different ones. Beyond five, each extra participant adds little.
#
# **Whom to invite?** Architects, and above all senior developers and technical leads: they know what really breaks, and they will leave with a
# better understanding of the architecture.
#
# ## 2. Three phases

# %%
d = Diagram(13, 3.4, title=t("c22_ph_title"), subtitle=t("c22_ph_sub"))
previous = None
for i, kind in enumerate(("neutral", "blue", "primary", "primary")):
    box = d.box(1.7 + 3.2 * i, 1.6, t(f"c22_ph_{i}"), w=2.7, h=1.7, kind=kind)
    if previous:
        d.arrow(previous, box)
    previous = box
d.show()

# %% [markdown]
# A **facilitator** prepares the session. They send out in advance the up-to-date diagram, **a single criterion** ("where are our availability
# risks?") or a single domain, the date and the place. Why only one? Because two people may both write 6 on the same database, one for
# availability, the other for performance, and believe that they agree.
#
# ## 3. Why start in silence
#
# It is tempting to go round the table. But what we have just heard pulls our own estimate towards it: this is **anchoring**, a well-known bias
# in psychology. Let us measure the damage.
#
# **A small model.** Six people rate aloud, in turn. Each one announces a mix of their own opinion and the mean of what they have heard. The
# weight of what they have heard goes from 0 (they write in silence) to 0.8 on average; it varies a little from one person to the next. Two
# situations:
#
# - **on the left**, only one person knows about a serious danger (they think 9); the five others see a small risk (2);
# - **on the right**, an ordinary risk, which everybody estimates with a small error.

# %%
pull = np.arange(0, 0.81, 0.1)
error, heard = np.array([c22.round_table(a) for a in pull]).T
fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
axes[0].plot(pull, 100 * heard, color=RED, marker="o")
axes[1].plot(pull, error, color=BLUE, marker="o")
for ax, key, y in zip(axes, "ab", (100 * heard[0], error[0])):
    ax.annotate(t("c22_anc_silent"), (0, y), xytext=(12, -26 if key == "a" else 22), textcoords="offset points", color=INK2,
                arrowprops=dict(arrowstyle="-", color=INK2))
    ax.set_xlabel(t("c22_anc_x"))
    ax.set_ylabel(t(f"c22_anc_y_{key}"))
    title(ax, t(f"c22_anc_title_{key}"), t(f"c22_anc_sub_{key}"))
    ax.title.set_fontsize(11.5)
axes[0].set_ylim(0, 105)
axes[1].set_ylim(0, 1.25)
fig.tight_layout()
plt.show()

# %% [markdown]
# **How to read it.** On the left, the warning is always heard in silence. When people give an average weight of 0.5 to what they hear, it is
# heard in only 44% of the sessions: the informed person "moderates" their own 9 down to 5 or 6. At 0.7, only the cases where they speak first are
# left. On the right, the effect is milder: the group's error goes from 0.61 to 0.79, because the first speakers count more than the others.
#
# So silence mostly protects what is **rare and precious**: the opinion of the only person who knows. The model assumes that everybody is
# influenced to roughly the same degree; in real life hierarchy joins in, and the boss's opinion weighs even more.
#
# > **Rule of thumb.** Notes are written **before** the meeting, and all go on the wall at the same time.
#
# ## 4. Reaching agreement
#
# First session at Backbeat, about availability. Nadia, Karim, Inès and Tom have put their notes on the diagram.

# %%
d = Diagram(13.4, 7, title=t("c22_notes_title"), subtitle=t("c22_notes_sub"))
c22.draw_system(d)
spots = {"grid": (5.25, 6.74), "bank": (12.0, 4.6), "database": (10.45, 1.75), "topic": (8.35, 6.74)}
for component, notes in c22.NOTES.items():
    x, y = spots[component]
    for k, (name, value) in enumerate(notes.items()):
        c22.sticky(d, x + 0.65 * k, y, value, name)
d.show()
order = ["unknown", "alone", "debate", "agreed"]
for component, notes in sorted(c22.NOTES.items(), key=lambda kv: order.index(c22.triage(kv[1]))):
    print(f"{t(f'c22_comp_{component}'):<26} {t('c22_do_' + c22.triage(notes))}")

# %% [markdown]
# Four situations, four ways to act:
#
# - **The grid: "I don't know this".** Tom asks: "what is an in-memory grid?" This is not an embarrassing question, it is **the most important
#   piece of information of the session**. An unknown technology is worth 9 as long as it stays unknown. Possible answers: train, or choose
#   something simpler. Here, they decide on training and a load test, then the group settles on 6.
# - **The bank: only one person.** Karim wrote 9: he saw this provider fail on the night of a big concert, at his previous employer. Nobody
#   else knew. Without him, Backbeat would have learnt it in production.
# - **The database: a disagreement.** Nadia wrote 6, Karim and Inès 3. Let the extremes speak. Nadia is thinking of a failure of the whole data
#   centre; the other two only thought of a machine failure, covered by the standby. This time the minority is convincing: it will be 6. The
#   opposite happens just as often.
# - **The event topic: agreement on 2.** No time is wasted.
#
# > **Agreeing is not averaging.** The mean of 6, 3 and 3 is 4: a score that nobody defends, and that erases the reason for the disagreement. The
# > useful result is not the number, it is the sentence that explains it.
#
# ## 5. Mitigating: how much, and at what price?
#
# After the three sessions told below, Backbeat keeps six high risks, 42 points in all. Nine measures are possible, from €2k to €60k. Each one
# lowers the impact or the likelihood of a risk. Let us combine them in every possible way.

# %%
everything = c22.plans()
best = c22.frontier()
fig, ax = plt.subplots(figsize=(10, 4.8))
ax.scatter([p[0] for p in everything], [p[1] for p in everything], s=22, color=NEUTRAL[300], label=t("c22_front_all"))
ax.plot([p[0] for p in best], [p[1] for p in best], color=GREEN, marker="o", drawstyle="steps-post", label=t("c22_front_best"))
for budget, dx, dy in ((19, -14, -34), (34, -14, -34), (110, -20, -30)):
    cost, left, _ = c22.best_plan(budget)
    ax.scatter([cost], [left], s=110, color=AMBER, zorder=4)
    ax.annotate(t("c22_front_mark", b=cost, left=left), (cost, left), xytext=(dx, dy), textcoords="offset points", color=SECONDARY[800],
                ha="center", arrowprops=dict(arrowstyle="-", color=SECONDARY[600]))
ax.set_xlabel(t("c22_front_x"))
ax.set_ylabel(t("c22_front_y"))
ax.set_ylim(12, 44)
ax.legend(loc="upper right")
title(ax, t("c22_front_title"), t("c22_front_sub"))
fig.tight_layout()
plt.show()
for budget in (19, 34, 110):
    print(t("c22_plan", b=budget, names=", ".join(t(f"c22_a_{m.name}") for m in c22.best_plan(budget)[2])))

# %% [markdown]
# **How to read it.** The curve drops fast, then flattens. The first €19k remove 11 points; the last step, from €128k to €170k, removes only one
# (from 19 to 18 points). And the risk never falls to zero. Each green point is a **defensible** choice; the grey points cost more for an equal or
# worse result.
#
# Where should you stop on the curve? **The architect must not decide this alone.** It is a question of budget and appetite for risk: the room needs
# someone with the power to say "yes, we pay" or "no, we accept this risk".
#
# **The negotiation, at Backbeat.** The architect proposes a database cluster for €60k. The chief financial officer refuses. Instead of pleading,
# Nadia asks what matters to her: being able to sell, and to pay the venues. She comes back with a separate database for settlement, for €18k: a
# failure still stops sales, but no longer the payments to the venues. The impact goes down, since the likelihood cannot. Accepted. This is decision 10 of [chapter 21](../21_architectural_decisions/README.md): proposed for an
# audit, it finds a second reason here.
#
# There are always four answers to a risk:
#
# | Answer | Example | When |
# |---|---|---|
# | Reduce | copy the grid on two sites | it costs less than what it avoids |
# | Avoid | give up an unknown technology | a simpler solution is enough |
# | Transfer | written commitment from the provider, insurance | someone else controls the risk better |
# | Accept | the e-mail that is ten minutes late | reducing would cost more; **write it down** (chapter 21) |
#
# ## 6. Three sessions at Backbeat
#
# **Session 1, availability.** Karim rated the bank 9: impact 3, unknown likelihood, hence 3. First measure, almost free: **ask**. A supplier often
# publishes an availability commitment. If it is in the contract, with penalties, it is called an **SLA**; if it is only a stated target, an
# **SLO**. The bank commits to 99.9%, which is 8.8 hours of downtime per year. The likelihood goes from "unknown" to "medium". To go further
# down, a second provider is needed. The grid is copied on two sites, and Settlement gets its own database.
#
# **Session 2, elasticity.** The bank accepts 50 payments per second. But in the first minutes of an opening, up to 100 arrive. First reflex: add a
# queue, so that nothing is lost. Let us look at what two groups of people experience: online buyers, and the venues' box offices, where someone is
# standing and waiting.

# %%
fig, axes = plt.subplots(1, 2, figsize=(12, 4.1), sharey=True)
for ax, priority in zip(axes, (False, True)):
    times, waits, desk = c22.bank_queue(priority)
    ax.plot(times[~desk] / 60, waits[~desk], color=BLUE)
    ax.plot(times[desk] / 60, waits[desk], color=AMBER, lw=2.4, ls="--" if not priority else "-")
    ax.text(4.3, 26, t("c22_q_online"), color=BLUE)
    ax.text(5.6, 2.5 if priority else 12, t("c22_q_desk"), color=AMBER)
    ax.set_xlim(0, 10)
    ax.set_xlabel(t("c22_q_x"))
    title(ax, t(f"c22_q_title_{int(priority)}"), t("c22_q_sub") if not priority else None)
    ax.title.set_fontsize(11.5)
axes[0].set_ylabel(t("c22_q_y"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **How to read it.** With a single queue, the wait climbs to 46 seconds for everybody. With two queues and a priority, the box office no longer
# waits (less than a tenth of a second). The price for online buyers is low: 49 seconds instead of 46, because box offices are few. Another price:
# the payment becomes asynchronous, and the buyer's page must be able to say "payment in progress". The book calls this the **ambulance** pattern:
# a lane for those who cannot wait.
#
# But look at the blue curve: it has **not** disappeared. A queue does not create capacity. You still have to reduce what comes in (a virtual waiting
# room that lets people in by waves) or increase what goes out (the second provider, already planned in session 1). One measure calls for another.
#
# **Session 3, security.** Nadia is confident: every call is checked by the gateway. She wrote 2. All the others wrote 6. Their reason: customers, box
# offices and internal staff go through **the same** gateway. A single configuration mistake, and venue management is open to the public. She is
# convinced: three separate gateways, and the internal screen can no longer be reached from the Internet.

# %%
d = Diagram(13.4, 7, title=t("c22_final_title"), subtitle=t("c22_final_sub"))
c22.draw_system(d, stage=3)
d.show()

# %% [markdown]
# Compare with the diagram of part 4. The architect thought it was finished. Three sessions of an hour and a half have changed the grid, the
# database, the path of payments and the entrance of the system. This set is the €110k plan of part 5, which leaves 20 points of risk.
#
# **The other side of the coin.** This diagram is safer **and more complicated**. Three gateways to configure, two queues to watch, two providers to
# reconcile: each protection is a part that can fail in its turn. This is why a new session is held after important changes.
#
# ## 7. Beyond architecture
#
# The same matrix is useful elsewhere. When preparing an iteration, a team can rate each story: how bad is it **if it is not finished in time**, and
# how likely is that?

# %%
c22.draw_matrix([(i, p, t(f"c22_st_{name}")) for name, (i, p) in c22.STORIES.items()], t("c22_story_title"), t("c22_story_sub"))

# %% [markdown]
# The new seat map (9) starts on day one, with two people. The access control (6) is split into two stories. The loyalty points (3) will probably be
# late, and that is fine: better say so right away.
#
# **How often?** Risk storming is not a one-off event. Good moments: after an important feature, before an expected peak, at the end of an iteration.
# Each session covers one criterion, and they take turns.
#
# **When to do without it?** A small system, easy to repair, whose failure bothers only three colleagues does not need a workshop. And if nobody in the
# room can decide on spending, the session will mostly produce frustration.
#
# **Limits and perspectives.** You only find the risks that somebody **can imagine**. Two complements: cause real failures in a controlled environment to
# see what happens, and read past incidents again, yours and those of others. The continuous measurements of lecture 1 then tell whether the
# protections hold.
#
# > **Key takeaway.** Invite different points of view; one criterion at a time; rate **in silence**; discuss the gaps, without averaging; listen first to
# > the lone voice and to the person who "doesn't know this". Then price the answers, and let those who pay choose. A risk accepted in writing is a
# > decision; a risk that is ignored is a surprise.
#
# **Next:** [exercises](22_exercises.ipynb), then [chapter 23, diagramming architecture](../23_diagramming/README.md).
