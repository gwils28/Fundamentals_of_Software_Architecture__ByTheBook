# %% [markdown]
# # Chapter 4 - Exercises
#
# [Version française](../../fr/04_characteristics_defined/04_exercises.ipynb)
#
# Part A answers the book's discussion questions for this chapter (rephrased). Part B offers original exercises on Backbeat: **problem,
# reminders, solution, check, key takeaway**. Try each exercise on paper before reading the solution.
#
# | Exercise | Subject | Notion |
# |---|---|---|
# | A1 to A6 | Questions from the book | criteria, implicit, families, no standard |
# | B1 | The festival's requirements | three criteria |
# | B2 | A chain of six modules | availability computation |
# | B3 | Tuning the slowness of passwords | security against performance |
# | B4 | Six qualities, five thresholds, one choice | the least worst under constraints |
# | B5 | A fair waiting queue | inventing and measuring a characteristic |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch04_characteristics as c4
from archkit import sim
from archkit.plotting import set_style, title, GREEN, AMBER, BLUE, RED, INK2, PRIMARY
set_style()

# %% [markdown]
# ## Part A - Questions from the book
#
# **A1. What are the three criteria of an architectural characteristic?**
#
# It does **not belong to the domain** (it says how to succeed, not what to do), it **influences the structure** of the system, and it is
# **critical or important** for its success. All three are necessary. The third one acts as a filter: many qualities are desirable, few are
# vital.
#
# **A2. What is the difference between an implicit characteristic and an explicit one? Give an example of each.**
#
# An *explicit* characteristic appears in the requirements: "handle 600 requests per second at the opening" (elasticity). An *implicit* one
# does not, but its absence would make the project fail: nobody wrote to Backbeat that bank cards must not leak (security). Spotting it
# requires knowledge of the business.
#
# **A3. An example of an operational characteristic?** **Recoverability**: after a database failure, how long until Backbeat sells again, and
# how many sales has it lost? It calls for backups, a copy ready to take over and regular drills.
#
# **A4. An example of a structural characteristic?** **Extensibility**: adding ticket resale without touching payment collection. It requires
# clear boundaries between modules, hence work on the structure of the code (chapter 3).
#
# **A5. An example of a cross-cutting characteristic?** **Privacy**: even a Backbeat employee must not read a customer's data without a reason.
# It belongs to no module and yet concerns every module that deals with customers, from orders to reporting.
#
# **A6. Why is a standard list, valid for the whole industry, out of reach?**
#
# For at least four reasons:
#
# - **the words overlap**: availability and reliability, for instance, are often confused;
# - **the meaning depends on the context**: "performance" does not mean the same thing for a game and for a payroll;
# - **the trade evolves**: on-demand elasticity made little sense before cloud computing;
# - **every organisation invents some** for its own needs, like the fairness of exercise B5.
#
# The practical answer is not a worldwide list, but a **team** glossary, short and measurable.

# %% [markdown]
# ## Part B - Exercises on Backbeat
#
# ### Exercise B1 - The festival's requirements
#
# **Problem.** Backbeat signs a festival: 6 teams, a peak of 6,000 requests per second, 900 venues. Among these six requests, which ones are
# architectural characteristics? Name them.
#
# 1. Answer 6,000 buyers per second within 2 seconds.
# 2. Offer cancellation insurance.
# 3. Keep Belgian data in Belgium (contract clause).
# 4. Name the variables in English.
# 5. Let six teams release without waiting for each other.
# 6. Scan tickets at the entrance even without a network.
#
# **Reminders.** Outside the domain? Changes the structure? Critical for success? It takes three yeses.
#
# **Solution.** We mark each answer with 1 or 0, in the order of the criteria.

# %%
answers = {"0": (1, 1, 1), "1": (0, 0, 0), "2": (1, 1, 1), "3": (1, 0, 0), "4": (1, 1, 1), "5": (1, 1, 1)}
c4.criteria_figure(answers, prefix="c4_x_cand_", stage="festival")

# %% [markdown]
# **Check.** Test each "yes" in the middle with one question: *can we meet it without touching the component diagram?*
#
# - Keeping the data in Belgium requires storage per region: the diagram changes.
# - Scanning tickets without a network requires a local copy of the tickets sold and a synchronisation: it changes too.
# - Six autonomous teams need pieces that can be released separately. Here, the *organisation* dictates the structure.
# - Insurance adds a module, like any new function, but it does not impose any way of organising the whole.
#
# **A debatable case.** Offline scanning may pass for a domain function. We keep the quality that hides behind it, *availability at the venue
# entrance*. Two architects may differ on the classification. What matters is that the request is not forgotten.
#
# > **Key takeaway.** Four characteristics is already a lot: six pairs to settle. The next question for the client is "which one would you give
# > up first?"

# %% [markdown]
# ### Exercise B2 - A chain of six modules
#
# **Problem.** A purchase goes through six modules: Catalogue, Seating, Pricing, Orders, Payments, Tickets. Each one is available 99.9% of the
# time, and fails independently of the others.
#
# 1. What is the availability of a purchase? How many minutes of downtime per 30-day month?
# 2. The contract requires 99.9% *for the purchase*. What availability does each module need?
# 3. Suggest two other ways to get there.
#
# **Reminders.** If all the modules are required, availabilities multiply: $A = a^n$. A 30-day month has $30 \times 24 \times 60 = 43{,}200$
# minutes.
#
# **Solution.**
#
# 1. $A = 0.999^6 \approx 0.9940$. Downtime is $0.0060 \times 43{,}200 \approx 259$ minutes, more than four hours.
# 2. We invert the formula: $a = 0.999^{1/6} \approx 0.99983$. Each module is now allowed only 7 minutes per month.

# %%
n = np.arange(1, 10)
total = np.array([sim.availability_series([0.999] * k) for k in n])
minutes = np.array([sim.downtime_minutes(a, 30) for a in total])
print(t("c4_x_chain", n=6, a=fmt(total[5], 1, pct=True), m=fmt(minutes[5], 0)))
print(t("c4_x_need", a=fmt(0.999 ** (1 / 6), 3, pct=True)))
fig, ax = plt.subplots(figsize=(9.5, 4.4))
ax.bar(n, minutes, color=[GREEN if k == 6 else PRIMARY[200] for k in n], width=0.7)
for k, m in zip(n, minutes):
    ax.text(k, m + 6, fmt(m, 0), ha="center", fontsize=10)
ax.axhline(43.2, color=RED, ls="--", lw=1.6)
ax.text(9.5, 50, t("c4_x_ch_goal"), color=RED, ha="right", va="bottom", fontsize=10,
        bbox=dict(fc="white", ec="none", alpha=0.85, pad=2))
ax.set_xticks(n)
ax.set_ylim(0, 430)
ax.set_xlabel(t("c4_x_ch_x"))
ax.set_ylabel(t("c4_x_ch_y"))
title(ax, t("c4_x_ch_title"), t("c4_x_ch_sub"))
plt.show()

# %% [markdown]
# **3. Two other ways.**
#
# - **Shorten the chain.** Sending the ticket can wait a minute: we take it off the path of the purchase. Catalogue and Pricing can be read
#   from a cache. Three indispensable modules remain: 129 minutes. That is twice as good, not yet enough.
# - **Double the modules.** With two copies, both have to fail together.

# %%
doubled = sim.availability_parallel([0.999, 0.999])
print(t("c4_x_double", m=fmt(sim.downtime_minutes(sim.availability_series([doubled] * 6), 30), 2)))

# %% [markdown]
# **Check.** The computation for doubling gives less than a minute per month. **Beware**: it assumes independent failures. In practice, both
# copies share the same code, the same configuration, sometimes the same database: a bad release stops them both. The real gain is much more
# modest.
#
# | Way | Advantage | Drawback |
# |---|---|---|
# | Make each module more reliable | no structure to change | each extra "9" costs much more than the previous one |
# | Shorten the chain | often the cheapest | late tickets, prices sometimes outdated |
# | Double | large gain on machine failures | cost, failover to test, no effect on a common bug |
#
# > **Key takeaway.** A promise made to the customer cannot simply be copied onto each module. The longer the chain, the stronger each link has
# > to be.

# %% [markdown]
# ### Exercise B3 - Tuning the slowness of passwords
#
# **Problem.** We take the model of lecture 2 again: an attacker with 1,000 processors and a billion attempts, and 32 processors at Backbeat.
# Security demands **at least one day** of attack. Operations demand **at most 60%** load. Which cost $h$ should we choose for 100, 200, then
# 400 logins per second?
#
# **Reminders.** Duration of the attack: $10^9 \times h / 1000$ seconds. Load: $c \times h / 32$, with $c$ logins per second.
#
# **Solution.** Security gives a minimum. A day has 86,400 seconds, so $h \ge 86{,}400 / 10^6 = 0.0864$ s, that is **86.4 ms**. Operations
# give a maximum: $h \le 0.6 \times 32 / c$, that is 192 ms, 96 ms, then 48 ms.

# %%
h = np.linspace(1, 260, 200)
low = 86_400 * 1000 * c4.ATTACKER_CORES / c4.GUESSES
fig, ax = plt.subplots(figsize=(10.5, 4.8))
ax.fill_between([low, 260], 0, 0.6, color=PRIMARY[100], lw=0)
ax.axvline(low, color=INK2, ls=":", lw=1.5)
ax.axhline(0.6, color=INK2, ls=":", lw=1.5)
ax.text(low - 3, 1.12, t("c4_x_win_day"), ha="right", color=INK2)
ax.text(258, 0.62, t("c4_x_win_cpu"), ha="right", color=INK2)
for logins, color in ((100, BLUE), (200, AMBER), (400, RED)):
    ax.plot(h, c4.login_load(h, logins), color=color, lw=2.6, label=t("c4_x_win_logins", n=logins))
    high = 0.6 * 1000 * c4.CORES / logins
    window = t("c4_x_win_ok", a=fmt(low, 0), b=fmt(high, 0)) if high >= low else t("c4_x_win_none")
    print(t("c4_x_win_logins", n=logins) + ", " + window)
ax.set_xlim(0, 260)
ax.set_ylim(0, 1.2)
ax.set_yticks(np.arange(0, 1.1, 0.2), [fmt(v, 0, pct=True) for v in np.arange(0, 1.1, 0.2)])
ax.set_xlabel(t("c4_hash_x"))
ax.set_ylabel(t("c4_x_win_y"))
ax.legend(loc="lower right")
title(ax, t("c4_x_win_title"), t("c4_x_win_sub"))
plt.show()

# %% [markdown]
# **Check.** A line is acceptable where it crosses the green area.
#
# - At **100** logins, there is room: 150 ms, for instance, leaves a margin on both sides.
# - At **200**, only ten milliseconds of choice remain. The setting holds, but the slightest growth breaks it.
# - At **400**, the window is empty. **No setting works**: the problem has left design and become a structural problem. We need processors
#   dedicated to the login (64 instead of 32 are enough to open the window again), or have customers log in before the opening.
#
# > **Key takeaway.** Two opposite requirements draw a window. As long as it is open, we tune. When it closes, we change the structure or
# > renegotiate a requirement.

# %% [markdown]
# ### Exercise B4 - Six qualities, five thresholds, one choice
#
# **Problem.** Lecture 2 scored 243 architectures on six qualities. The business now sets its conditions, in order of importance: security of at
# least 6, availability 6, scalability 5, performance 5, economy 4. How many architectures survive each step? Among the survivors, which one is
# the simplest? Is the "least worst" of the lecture still there?
#
# **Reminders.** We filter with the thresholds first, and break the tie afterwards. We never add up scores that do not have the same importance.
#
# **Solution.**

# %%
rules = {"security": 6, "availability": 6, "scalability": 5, "performance": 5, "economy": 4}
left, counts = c4.shortlist(rules)
combos, scores = c4.configurations()
best = max(np.flatnonzero(left), key=lambda i: scores[i, c4.QUALITIES.index("simplicity")])
steps = [t("c4_x_fun_all")] + [t("c4_x_fun_add", name=t(f"c4_ql_{q}").lower(), v=v) for q, v in rules.items()]
fig, ax = plt.subplots(figsize=(10, 4.6))
ax.barh(steps + [t("c4_x_fun_best")], counts + [1], color=[PRIMARY[200]] * len(counts) + [GREEN], height=0.65)
for i, c in enumerate(counts + [1]):
    ax.text(c + 3, i, fmt(c, 0), va="center", fontweight="bold")
ax.invert_yaxis()
ax.set_xticks([])
ax.grid(False)
title(ax, t("c4_x_fun_title"), t("c4_x_fun_sub"))
plt.show()

# %%
levers = ", ".join(f"{t('c4_lv_' + k)} {v}" for k, v in zip(c4.LEVERS, combos[best]) if v)
marks = ", ".join(f"{t('c4_ql_' + k).lower()} {fmt(v, 1)}" for k, v in zip(c4.QUALITIES, scores[best]))
print(t("c4_x_left", levers=levers, scores=marks))

# %% [markdown]
# **Check.** 23 architectures out of 243 remain. The simplest one relies on a little cache, a lot of encryption and a lot of replicas, **without
# splitting** the system. All its scores meet the thresholds.
#
# The "least worst" of the lecture is **eliminated**: it only had 5.5 for availability. Nothing abnormal here. It was the best choice *in the
# absence of priorities*. As soon as the business expresses some, the answer changes.
#
# **Going further.** Raise the economy threshold from 4 to 7 and run again: what becomes of the list? A filter that lets nothing through is
# useful information: the business is asking for the impossible, and it is better to know before building.
#
# > **Key takeaway.** Thresholds first, a preference next. This method explains its result: we can say *which* requirement ruled out *which*
# > option.

# %% [markdown]
# ### Exercise B5 - A fair waiting queue
#
# **Problem.** A festival puts 1,000 tickets on sale. 6,000 people arrive, half of them within 8 seconds, the others later: slow connection, old
# phone, disability. 30 bots send 20 requests each. The organisers want a "**fair**" sale. This word is in no standard: define it, measure it,
# and compare three rules.
#
# 1. First come, first served.
# 2. A draw among all the requests.
# 3. A draw with a single entry per verified person (one bot in ten still gets through).
#
# **Reminders.** A good definition contains a population, a measure and a threshold.
#
# **Solution.** We propose a **fairness index**: the chance of getting a ticket for the slower half of the public, divided by the chance of the
# faster half. 1 means that speed does not matter, 0 that only fast people are served. Target: at least 0.9, with less than 1% of the tickets for
# bots.

# %%
edges = np.array([0, 2, 4, 6, 8, 12, 16, 24, 40])
fig, ax = plt.subplots(figsize=(10.5, 4.8))
for policy, color in (("first", RED), ("lottery", AMBER), ("verified", GREEN)):
    runs = [c4.ticket_draw(policy, np.random.default_rng(seed)) for seed in range(100)]
    delay, won = np.concatenate([r[0] for r in runs]), np.concatenate([r[1] for r in runs])
    chance = [won[(delay >= a) & (delay < b)].mean() for a, b in zip(edges, edges[1:])]
    ax.plot((edges[1:] + edges[:-1]) / 2, chance, color=color, lw=2.6, marker="o", label=t(f"c4_x_pol_{policy}"))
    print(t("c4_x_fair", name=t(f"c4_x_pol_{policy}"), b=fmt(np.mean([r[2] for r in runs]), 1, pct=True),
            f=fmt(np.mean([c4.fairness(*r[:2]) for r in runs]), 2)))
ax.set_ylim(0, 1.05)
ax.set_yticks(np.arange(0, 1.1, 0.2), [fmt(v, 0, pct=True) for v in np.arange(0, 1.1, 0.2)])
ax.set_xlabel(t("c4_x_fair_x"))
ax.set_ylabel(t("c4_x_fair_y"))
ax.legend()
title(ax, t("c4_x_fair_title"), t("c4_x_fair_sub"))
plt.show()

# %% [markdown]
# **Check.** At random and without bots, everyone would have a $1000 / 6000 \approx 16.7\%$ chance: that is the height of the green line.
#
# - **First come**: everything is decided in the first seconds, and the slower half gets nothing (index 0). The bots take almost half of the
#   tickets.
# - **Draw among requests**: speed no longer matters, the index is good. But the bots, with their 600 entries out of 6,600, take about 9% of the
#   tickets. A single index was therefore not enough: we needed the second threshold too.
# - **Verified draw**: both thresholds are met.
#
# **Is it an architectural characteristic?** Let us apply the three criteria. Outside the domain? This can be debated, but it does say *how* to
# sell. Structure? Yes: it takes a separate waiting room, an identity check, a draw before the purchase. Critical? For a festival, probably: a
# sale judged unfair makes the front page.
#
# | | First come | Verified draw |
# |---|---|---|
# | Advantages | simple, understood by all, immediate answer | fair, bots kept out, peak spread out |
# | Drawbacks | favours bots, creates the peak | waiting for the result, a check to build, more personal data |
# | When | small sale, seats to spare | demand far greater than supply |
#
# Note the happy side effect: with a draw, nobody has any reason to rush any more. The fairness rule **also reduces the peak**, hence the need for
# elasticity. And the unhappy one: verifying people weighs on privacy.
#
# > **Key takeaway.** You are allowed to invent a characteristic, provided you define it, measure it and set a threshold for it. Beware of a single
# > index: it often leaves a door open.
#
# **Next:** [chapter 5, identifying characteristics](../05_identifying_characteristics/README.md).
