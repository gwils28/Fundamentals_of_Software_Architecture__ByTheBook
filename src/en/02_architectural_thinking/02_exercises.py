# %% [markdown]
# # Chapter 2 - Exercises
#
# [Version française](../../fr/02_architectural_thinking/02_exercises.ipynb)
#
# Part A answers the book's discussion questions for this chapter (rephrased). Part B offers original exercises on Backbeat:
# **problem, reminders, solution, check, key takeaway**. Try on your own first.
#
# | Exercise | Subject | Notion |
# |---|---|---|
# | A1 to A4 | Questions from the book | criteria, pyramid, breadth, staying close to the code |
# | B1 | Place four decisions on the range | architecture or design |
# | B2 | A fourth recipient that is too curious | topic or queues |
# | B3 | Check the balance of a radar | breadth of knowledge |
# | B4 | How many days of coding? | bottleneck |
# | B5 | Answer "what if a club loses its connection?" | frozen caveman |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch02_thinking as c2
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, INK, INK2, BG, NEUTRAL, SEQ
set_style()

# %% [markdown]
# ## Part A - Questions from the book
#
# **A1. Which three criteria help to tell whether a decision belongs more to architecture or more to design?**
#
# Its **strategic scope** (thought, number of people involved, lifetime), the **effort** needed to carry it out or to change
# it, and the **significance of the trade-offs**. The higher all three are, the closer we are to architecture. When they
# diverge, as for Backbeat's barcode format, the discussion is precisely about the criterion that sticks out.
#
# **A2. What are the three levels of the knowledge pyramid? Give an example of each.**
#
# - *What I can do*: write an SQL query with joins, test it, speed it up.
# - *What I know about but cannot do*: I know that distributed tracing follows a request across several services, but I have
#   never installed it.
# - *What I do not know exists*: by definition, I cannot give an example for myself! I can give one *in the past tense*: before
#   this chapter, you may never have heard of an AMQP exchange.
#
# **A3. Why does technical breadth matter more than depth for an architect?**
#
# Because the job is to **choose** by matching needs and constraints. Knowing five possible solutions is worth more than
# mastering a single one that we would suggest everywhere. Our simulation confirms this and qualifies it: the value of the
# choice climbs from 0.50 to 0.76 between one and eight techniques, then falls when we spread too thin. A minimum of depth is
# still needed to judge.
#
# **A4. How can an architect keep some depth and stay close to the code?**
#
# By building small features **off the critical path**, planned one to three iterations later. If they cannot develop with the
# team: write prototypes (cleanly), deal with technical debt, fix bugs, automate tasks and checks, review code.

# %% [markdown]
# ## Part B - Exercises on Backbeat
#
# ### Exercise B1 - Place four decisions on the range
#
# **Problem.** Score each of these decisions from 0 to 10 on the three criteria (strategic scope, effort, trade-offs), then say
# who should decide.
#
# a) Rename a variable. b) Represent amounts as whole cents rather than decimal numbers. c) Allow offline ticket scanning at the
# entrance of the venues. d) Install one database per country.
#
# Does your ranking depend on the importance you give to each criterion?
#
# **Reminders.** The position is the mean of the criteria, weighted if we wish. To test a ranking, draw random weightings and see
# whether it holds.

# %%
answers = {"rename": (0, 1, 0), "money": (4, 8, 3), "barcode_scan": (7, 8, 8), "tenant": (9, 9, 9)}
weightings = np.random.default_rng(5).dirichlet((1, 1, 1), 400)
fig, ax = plt.subplots(figsize=(9.5, 3.6))
for y, (name, scores) in enumerate(answers.items()):
    places = np.array([c2.position(scores, w) for w in weightings])
    jitter = np.random.default_rng(y).uniform(-0.22, 0.22, len(places))
    ax.scatter(places, y + jitter, s=10, color=np.where(places > 5, GREEN, BLUE), alpha=0.5, lw=0)
    ax.scatter(c2.position(scores), y, s=120, marker="D", color=AMBER, zorder=4)
    print(t("c2_x_share", name=t(f"c2_x_new_{name}"), share=fmt((places > 5).mean(), 0, pct=True)))
ax.axvline(5, color=INK2, lw=1, ls="--")
ax.set_yticks(range(4), [t(f"c2_x_new_{n}") for n in answers])
ax.set_xlim(-0.3, 10)
ax.set_xticks([0, 5, 10], [t("c2_axis_design"), t("c2_axis_grey"), t("c2_axis_archi")])
ax.grid(False)
title(ax, t("c2_x_wt_title"), t("c2_x_wt_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** The diamond is the plain mean, each small dot a different weighting.
#
# - **Rename a variable**: design, whatever the weighting. The developer decides alone.
# - **Amounts in cents**: (4, 8, 3), mean 5. Right in the grey area. The idea is simple and its drawbacks are light, but going
#   back once millions of rows are stored is expensive. Discuss it as a team, *early*, and write the choice down.
# - **Offline scanning**: architecture. Data has to be copied into each venue, so we must accept that it is out of date: the same
#   ticket can get through two doors.
# - **One database per country**: architecture, no debate possible. It may also be a legal question.
#
# **Check.** Your scores may differ by two or three points. Redo the calculation with yours: if a decision stays on the same side
# for almost all weightings, the disagreement does not matter.
#
# > **Key takeaway.** There is no point in debating the weights when the conclusion does not depend on them. Discussion time is
# > for the grey area.
#
# ### Exercise B2 - A fourth recipient that is too curious
#
# **Problem.** An outside partner, who sells concert posters, would like to be told about every sale. They only need the venue and
# the date. Backbeat uses a topic.
#
# a) Write the code that lists what they would receive in excess. b) A colleague answers: "never mind, they will ignore the
# useless fields". What do you say? c) Suggest two solutions, with their price.
#
# **Reminders.** A topic broadcasts a single message: the union of the needs of all subscribers.

# %%
needs = c2.NEEDS | {"partner": {"venue_id", "sold_at"}}
extra = c2.excess_fields(needs)["partner"]
print(t("c2_x_excess", who=t("c2_partner"), fields=", ".join(sorted(t(f"c2_field_{f}") for f in extra))))
c2.fields_figure(needs)

# %% [markdown]
# **Solution.**
#
# a) The partner would receive six useless fields, including the customers' names, e-mails and bank references.
#
# b) Ignoring a field does not mean it was not **transmitted**. Personal data would leave the company without necessity, which is
# precisely what European data protection law asks us to avoid (the minimisation principle). And nothing would tell Backbeat
# that the partner is keeping it.
#
# c) Two possibilities among others:
#
# - **a queue reserved for the partner**, fed by a small component that subscribes to the topic and copies only two fields. Price:
#   one more component to write and to monitor. Advantage: Orders does not change;
# - **a second, public topic**, with deliberately poor content. Price: two contracts to maintain. Advantage: the next partner will
#   plug in without any work.
#
# **Check.** In the figure, the partner's row must contain exactly two green cells.
#
# > **Key takeaway.** The advantage of the topic ("anyone can subscribe") and its drawback ("anyone can subscribe") are the same
# > sentence. A trade-off is not a list of pros and a list of cons: it is often a single property, seen from both sides.
#
# ### Exercise B3 - Check the balance of a radar
#
# **Problem.** Here is the radar of a Backbeat developer who has just been appointed architect. Write a check that reports the
# quadrants without any dot to *assess*. What is your advice?
#
# **Reminders.** Four quadrants (techniques, tools, platforms, languages), four rings (adopt, trial, assess, hold).

# %%
developer = [("languages", "adopt")] * 5 + [("languages", "trial")] * 3 + [("languages", "assess")] * 2 + \
            [("tools", "adopt")] * 4 + [("platforms", "adopt")]
fig, axes = plt.subplots(1, 2, figsize=(11.5, 3.8))
for ax, radar, name in ((axes[0], developer, "before"), (axes[1], [b[:2] for b in c2.RADAR], "after")):
    table = np.array([[radar.count((q, r)) for r in c2.RINGS] for q in c2.QUADRANTS])
    ax.imshow(table, cmap=SEQ, vmin=0, vmax=6, aspect="auto")
    for (i, j), v in np.ndenumerate(table):
        ax.text(j, i, v, ha="center", va="center", color=BG if v >= 4 else (INK if v else NEUTRAL[300]), fontsize=12)
    ax.set_xticks(range(4), [t(f"c2_ring_{r}") for r in c2.RINGS])
    ax.set_yticks(range(4), [t(f"c2_quad_{q}") for q in c2.QUADRANTS])
    ax.tick_params(length=0)
    ax.grid(False)
    title(ax, t(f"c2_x_radar_{name}"), t("c2_x_radar_sub"))
    empty = [t(f"c2_quad_{q}") for q, row in zip(c2.QUADRANTS, table) if row[c2.RINGS.index("assess")] == 0]
    print(t(f"c2_x_radar_{name}"), "-", t("c2_x_radar_empty", q=", ".join(empty) or t("c2_x_radar_ok")))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** The developer's radar has ten dots out of fifteen in languages, none in techniques, and nothing on hold. It is an
# excellent *developer's* radar. For an architect, it signals three things:
#
# - no **technique** (events, architecture tests, decision records): the middle level of the pyramid is narrow;
# - nothing on **hold**: they have not decided yet what to give up, although their time will not increase;
# - nothing to assess in three quadrants out of four: the twenty minutes of the morning will naturally go to languages.
#
# Advice: keep two languages, move the rest, and add one dot to assess per quadrant, picked from Backbeat's *current* problems.
#
# **Check.** The same check applied to the lecture's radar must not report any quadrant.
#
# > **Key takeaway.** A radar describes what we do not know as much as what we know. The empty cells are the most useful ones.
#
# ### Exercise B4 - How many days of coding?
#
# **Problem.** The team finishes 5 features a week, 30% of which need 2 days of critical code, which the architect insists on
# keeping.
#
# a) How many days a week must they code at the very least? b) Is this minimum enough? c) They only have 1.25 days. What share of
# critical features can they absorb?
#
# **Reminders.** The load is the work that arrives divided by the work that can be done. Above 1, the queue grows without end.

# %%
days = np.array([1, 1.25, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5])
waits = []
for a in days:
    pairs = [c2.deliveries("architect", np.random.default_rng(s), availability=a) for s in range(100)]
    waits.append(np.mean([(done - ready).mean() for ready, done in pairs]))
fig, ax = plt.subplots(figsize=(8.5, 4))
ax.plot(days, waits, color=BLUE, marker="o")
ax.axvline(3, color=INK2, lw=1, ls="--")
ax.text(3.08, 6, t("c2_x_days_limit", d=3), color=INK2, fontsize=9.5)
ax.set_xlabel(t("c2_x_days_x"))
ax.set_ylabel(t("c2_x_days_y"))
ax.set_ylim(0)
title(ax, t("c2_x_days_title"), t("c2_x_days_sub"))
fig.tight_layout()
plt.show()
for a, w in zip(days, waits):
    if a in (1.25, 3, 4):
        print(t("c2_p_wait", d=fmt(a, 2), w=fmt(w, 1)))
for share in (0.05, 0.125, 0.30):
    print(t("c2_x_load", share=fmt(share, 1, pct=True), load=fmt(c2.architect_load(share), 1)))

# %% [markdown]
# **Solution.**
#
# a) $5 \times 0.30 \times 2 = 3$ days of critical work arrive each week: at least **3 days** are needed.
#
# b) Barely. At exactly 3 days, a ready feature still waits 0.7 weeks on average, because the work arrives irregularly. It takes 4
# days to get down to about 0.3 weeks. With 4 days of coding a week, they are no longer an architect.
#
# c) $1.25 / (5 \times 2) = 12.5$%. Beyond that, the wait grows every week.
#
# **Check.** The load printed is 1.0 for 12.5% and 2.4 for 30%. With 1.25 days, the mean wait reaches 6 weeks over the simulated
# period, and it would be longer if we simulated for longer.
#
# > **Key takeaway.** The bottleneck trap is not a matter of skill or goodwill. It is a division.
#
# ### Exercise B5 - Answer "what if a club loses its connection?"
#
# **Problem.** The director wants to give the 12 clubs a second connection, for 6,000 euros a year. The team suggests three other
# expenses. For each one, we know the yearly cost and the share of the risk removed (invented data). What do you recommend, and how
# do you say it without offending anyone?
#
# | Countermeasure | Risk addressed | Cost per year | Share removed |
# |---|---|---|---|
# | Second connection | a club loses its connection | €6k | 90% |
# | Load rehearsal before each festival | crash at the opening | €20k | 60% |
# | Gradual release | failed release | €10k | 70% |
# | Single lock on seats | seat sold twice | €5k | 95% |
#
# **Reminders.** Net gain = (expected cost of the risk × share removed) minus the cost of the countermeasure.

# %%
fixes = {"venue_offline": (6, 0.90), "opening_crash": (20, 0.60), "bad_deploy": (10, 0.70), "double_sale": (5, 0.95)}
gain = {name: c2.exposure(name) * cut - price for name, (price, cut) in fixes.items()}
order = sorted(gain, key=gain.get)
fig, ax = plt.subplots(figsize=(9.5, 3.4))
bars = ax.barh(range(4), [gain[n] for n in order], color=[GREEN if gain[n] > 0 else AMBER for n in order])
for y, name in enumerate(order):
    v = gain[name]
    ax.text(v + (0.6 if v > 0 else -0.6), y, fmt(v, 1), va="center", ha="left" if v > 0 else "right", color=INK2)
ax.axvline(0, color=INK2, lw=1)
ax.set_yticks(range(4), [t(f"c2_x_fix_{n}") for n in order])
ax.set_xlim(-9, 39)
ax.grid(axis="y", visible=False)
ax.set_xlabel(t("c2_x_ratio_x"))
title(ax, t("c2_x_ratio_title"), t("c2_x_ratio_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** The second connection costs 6,000 euros to avoid 360 euros of expected losses: it loses 5,600 euros a year. The load
# rehearsal brings in 34,000, the gradual release 23,600, the lock 6,400.
#
# **How to say it.** Do not answer "this risk is ridiculous". Rather: "You are right, it has already happened. I estimated what it
# costs us, next to our other risks. Do you see a mistake in my figures? If not, I suggest starting with the load rehearsal, and
# keeping a printed list of tickets in each club: it costs next to nothing."
#
# We acknowledge the experience, we show the numbers, we suggest a cheap countermeasure.
#
# **Check.** From what frequency would the second connection pay off? We need $f \times 8 \times 0.9 > 6$, that is $f > 0.83$: almost
# one incident a year, instead of one every twenty years. This is the **tipping point** to watch.
#
# > **Key takeaway.** We do not cure a fear by denying it. We give it a number, a proportionate countermeasure, and a threshold
# > beyond which we will change our mind.
#
# **Back to** lectures [1](02_lecture_1_design_and_breadth.ipynb) **and** [2](02_lecture_2_trade_offs_and_coding.ipynb).
