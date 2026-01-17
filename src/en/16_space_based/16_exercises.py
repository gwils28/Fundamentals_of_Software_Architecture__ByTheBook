# %% [markdown]
# # Chapter 16 - Exercises
#
# [Version française](../../fr/16_space_based/16_exercises.ipynb)
#
# Part A answers the discussion questions that the book asks for this chapter (rephrased here). Part B offers original
# exercises on Backbeat, following the plan **problem, reminders, solution, check, key takeaway**. Try on your own first,
# then read on.
#
# | Exercise | Topic | Notion |
# |---|---|---|
# | A1 to A9 | Questions from the book | topology, caches, collisions, scorecard |
# | B1 | Redo the collision calculation | two formulas, one order of magnitude |
# | B2 | Choose a cache for four data sets | deciding data set by data set |
# | B3 | Prepare the opening | elasticity and warm-up |
# | B4 | Size the pump | lag and data loss |
# | B5 | Prevent the double sale with code | optimistic lock |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch16_space_based as c16
from archkit.plotting import set_style, title, SEQ, BG, INK, RED, AMBER, GREEN
set_style()

# %% [markdown]
# ## Part A - Questions from the book
#
# **A1. Where does the name "space-based" come from?**
#
# From the **tuple space**: a shared memory in which several processors drop and read data, in parallel, without knowing
# each other. Nothing to do with astronomy, nor with disk space.
#
# **A2. What sets this style apart from all the others?**
#
# The **database takes no part** in processing a request. The useful data lives in memory, in replicated units; the database
# is updated later. All the other styles wait, at one point or another, for a central database or for a service's database.
#
# **A3. What are the four parts of the virtualized middleware?**
#
# The **messaging** grid (spreads the requests), the **data** grid (synchronises the caches), the **processing** grid (chains
# several units, optional) and the **deployment manager** (starts and stops the units). To remember them: *receive, share,
# chain, adapt*.
#
# **A4. What is a data writer for?**
#
# It reads the messages of the pump and performs the writes in the database. It also translates the grid's contract into the
# table schema, which protects the units from a database change. It acknowledges each message after the write, so that nothing
# is lost.
#
# **A5. When must one go through the data reader to obtain data from the database?**
#
# In three cases: all the units of a given cache have crashed; they have all been redeployed together; someone asks for
# archived data that is not in the cache. The rest of the time, a new unit copies the cache of a neighbour. A reader that is
# often called is a warning sign.
#
# **A6. Does a small cache increase or decrease the risk of collision?**
#
# It **increases** it. The fewer the rows, the more likely two random updates are to target the same one: the probability is
# $1/S$. Extreme case: a single counter of tickets left, where *all* simultaneous updates clash.
#
# **A7. What is the difference between a replicated and a distributed cache? Which one is usual here?**
#
# Replicated: each unit holds all the data and the others are told in the background. It is fast and robust, but the copies
# diverge for a short while. Distributed: the data is in an external cache, queried over the network. It is consistent, but
# slower and sensitive to the failure of that cache. The **replicated** model is the habit of the style; the distributed one
# takes over for large or frequently modified data.
#
# **A8. Which three characteristics are best served?**
#
# **Responsiveness**, **scalability** and **elasticity** (5 out of 5 each). All three have the same cause: nothing central left
# to wait for.
#
# **A9. Why is testability so low?**
#
# Because the interesting behaviour only shows under a huge load. Reproducing tens of thousands of users, with their shared
# taste for the same seats, is expensive. Many teams end up testing in production. Simulations like those of the lectures
# reduce the problem; they do not replace a real test.

# %% [markdown]
# ## Part B - Exercises on Backbeat
#
# ### Exercise B1 - Redo the collision calculation
#
# **Problem.** A system makes 20 updates per second in total.
#
# a) Compute the collisions per hour with 5 units, 50,000 rows and 100 ms of replication, with the book's formula and then
# with the one of the lecture.
# b) What does the result become with 1 ms of replication? With 2 units? With 10,000 rows?
# c) In which case do the two formulas tell different stories?
#
# **Reminders.** Book: $N \, U^2 \, RL / S$. Lecture: $U^2 \, RL / S \times (N-1)/N$. An hour has 3,600 seconds.

# %%
for n, rows, rl in [(5, 50_000, 0.1), (5, 50_000, 0.001), (2, 50_000, 0.1), (5, 10_000, 0.1)]:
    book, mine = (3600 * f(20, n, rows, rl) for f in (c16.book_estimate, c16.collision_estimate))
    print(t("c16_x_row", n=n, s=fmt(rows, 0), rl=fmt(1000 * rl, 0), book=fmt(book, 2), mine=fmt(mine, 2)))

# %% [markdown]
# **Solution.**
#
# a) Book: $5 \times 400 \times 0.1 / 50{,}000 = 0.004$ per second, or 14.4 per hour. Lecture:
# $400 \times 0.1 / 50{,}000 \times 0.8 = 0.00064$ per second, or 2.3 per hour. Out of 72,000 updates, both are tiny:
# replication is suitable.
#
# b) Replication a hundred times faster: a hundred times fewer collisions. Ten thousand rows: five times more. The two
# formulas agree.
#
# c) When going from 5 to 2 units. The book divides by 2.5; our calculation goes from 0.8 to 0.5, a division by 1.6. The gap
# widens with many units.
#
# **Check.** The simulation of lecture 2 follows the formula of the lecture, when the total rate is fixed and the rows equally
# requested. If the 20 updates per second are those **of each** unit, the total is $20N$ and collisions grow like $N(N-1)$: the
# book's formula becomes too optimistic. Before calculating, always ask "twenty per second, but *where*?".
#
# > **Key takeaway.** An architect's formula is there to find the order of magnitude and the lever. Here, the lever is the
# > replication latency, not the number of units.
#
# ### Exercise B2 - Choose a cache for four data sets
#
# **Problem.** For each data set, choose: replicated cache, distributed cache (or partitioned with one unit in charge), or no
# cache at all.
#
# 1. Artists' photos and biographies: 8,000 records, changed once a week.
# 2. The current basket of each customer: 40,000 baskets, each modified by a single person.
# 3. The number of standing places left: a single row per concert, 500 updates per second.
# 4. Ten years of purchase history: 90 million rows, consulted by customer service.
#
# **Reminders.** Three questions: is it big? is it often modified? how much does a wrong answer cost?

# %% [markdown]
# **Solution.**
#
# | # | Choice | Why |
# |---|---|---|
# | 1 | Replicated | small, almost still, a late record bothers nobody |
# | 2 | Distributed, or partitioned by customer | no competition between people, but the same customer may land on two units in a row: their basket must not vanish |
# | 3 | Partitioned, one unit in charge | worst case for collisions: one row, a huge number of writes, and selling too many standing places is a safety issue |
# | 4 | No cache | enormous and rarely read; to be kept out of the grid, in an ordinary service |
#
# **Check.** For data set 3, with 500 updates per second, a replication of 100 ms and 20 units, our formula gives
# $500^2 \times 0.1 \times 0.95 = 23{,}750$ pairs per second: more collisions than sales. This is no longer a risk, it is a
# certainty.
#
# > **Key takeaway.** A trick for data set 3: hand out **quotas**. Each unit receives 200 places to sell and only needs to talk
# > to the others at the end of its batch. A consistency problem is traded for a little bookkeeping.
#
# ### Exercise B3 - Prepare the opening
#
# **Problem.** The opening brings 6,000 requests per second. One unit handles 250. The budget manager asks: "Why 35 units? And
# what if we made start-up faster instead of switching everything on beforehand?"
#
# a) How many units are needed at the very least for 6,000 requests per second?
# b) Plot the longest wait against the number of units ready and the start-up time.
# c) What do you answer?
#
# **Reminders.** The deployment manager keeps reacting during the opening: the units that are ready only have to hold out until
# the reinforcements arrive.

# %%
ready, delays = [2, 6, 12, 18, 24, 35], [10, 30, 60, 120]
waits = np.array([[c16.opening("planned", d, n)[0].wait.max() for n in ready] for d in delays])
fig, ax = plt.subplots(figsize=(8.6, 4))
ax.imshow(np.sqrt(waits), cmap=SEQ, aspect="auto")
for i in range(len(delays)):
    for j in range(len(ready)):
        dark = np.sqrt(waits[i, j]) > 0.55 * np.sqrt(waits.max())
        ax.text(j, i, fmt(waits[i, j], 0), ha="center", va="center", fontsize=11, color=BG if dark else INK)
ax.set_xticks(range(len(ready)), ready)
ax.set_yticks(range(len(delays)), delays)
ax.set_xlabel(t("c16_x_warm_x"))
ax.set_ylabel(t("c16_x_warm_y"))
ax.grid(False)
title(ax, t("c16_x_warm_title"), t("c16_x_warm_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.**
#
# a) $6{,}000 / 250 = 24$ units, all 100% busy. At 70% of use, 35 are needed.
#
# b) See the figure. From 24 units ready, there is no wait in this model, whatever the start-up time. Conversely, a 10-second
# start-up greatly reduces the wait even with very few units.
#
# c) Both levers exist and combine: 12 units ready and a 10-second start-up give a wait of only a few seconds. But 24 units
# leave **no margin**: our model ignores randomness. As soon as arrivals are irregular, a queue forms well before 100% of use
# (chapter 1). The 11 extra units buy that margin.
#
# **Check.** With 2 units ready and a 60-second delay, we find again the 55 seconds or so of lecture 1.
#
# > **Key takeaway.** Faster start-up helps with all peaks, even unexpected ones. Warm-up only serves announced peaks, but gives
# > an immediate result. A ticketing company is lucky enough to know the time of its peaks.
#
# ### Exercise B4 - Size the pump
#
# **Problem.** The reports read the database and tolerate 30 seconds of lag.
#
# a) How many writers are needed, at 200 updates per second each?
# b) A colleague suggests a pump held in memory, "much faster". What is lost if it crashes during the opening?
#
# **Reminders.** During the peak, 15% of the 6,000 requests change a seat, that is 900 updates per second.

# %%
lags = {w: c16.pump(w).wait.max() for w in range(1, 7)}
enough = min(w for w, lag in lags.items() if lag <= c16.LIMITS["sync_s"])
print(t("c16_x_minwriters", n=enough, lag=fmt(lags[enough], 1)))
fig, ax = plt.subplots(figsize=(8.6, 4))
for writers, color in ((1, RED), (2, AMBER), (enough, GREEN)):
    flow = c16.pump(writers)
    x = (flow.times - c16.OPENS_AT) / 60
    label = t("c16_writers_1") if writers == 1 else t("c16_writers_n", n=writers)
    ax.plot(x, flow.backlog, color=color, label=t("c16_x_peak", name=label, n=fmt(flow.backlog.max(), 0)))
ax.legend(loc="upper left")
ax.set_xlabel(t("c16_minutes"))
ax.set_ylabel(t("c16_x_lost_y"))
title(ax, t("c16_x_lost_title"), t("c16_x_lost_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.**
#
# a) Three writers are just enough (longest lag 29.4 seconds). This is remarkable: three writers handle 600 updates per second
# while the peak brings 900. The queue **spreads** the peak over time. In practice one would take four.
#
# b) Everything waiting at that moment is lost: about 17,700 updates at the worst time with three writers, and more than 125,000
# with a single one. These are seats that the grid believes held and the database believes free. A durable queue writes to disk:
# it adds a little latency, **in the background**, where nobody is waiting.
#
# **Check.** When the capacity of the writers exceeds 900 per second (five writers), the queue should stay empty. It does:
# `lags[5]` is 0.
#
# > **Key takeaway.** Sizing a queue means choosing an acceptable lag, not following the peak. And a queue that holds the only
# > trace of a sale must be durable.
#
# ### Exercise B5 - Prevent the double sale with code
#
# **Problem.** There is one seat left. Units A and B read "1" in a central cache, then both write "0". The cache is single and
# consistent: why are two tickets sold anyway? Fix it with `VersionedCache.put_if`, which only accepts a write if nobody has
# written since the read.
#
# **Reminders.** A distributed cache removes the replication delay. It does not remove the time that passes between the read and
# the write of a given unit.

# %%
def sell(cache, checked):
    """Two units read, then both try to write. Returns the accepted purchases."""
    reads = [cache.get("seats") for _ in ("A", "B")]
    accepted = 0
    for value, version in reads:
        current = version if checked else cache.get("seats")[1]      # unchecked: ignore what happened in between
        accepted += cache.put_if("seats", value - 1, current)
    return accepted


print(t("c16_x_naive", sold=sell(c16.VersionedCache(seats=1), checked=False), stock=1))
cache = c16.VersionedCache(seats=1)
ok = sell(cache, checked=True)
print(t("c16_x_cas", ok=ok, ko=2 - ok, left=cache.get("seats")[0]))

# %% [markdown]
# **Solution.** The mistake comes from the *read, compute, write* pattern: between A's read and A's write, B was able to read the
# same value. The version number turns the write into a question: "write 0 **if** nothing has changed since my read". The first
# one wins, the second is refused, reads the value again (0) and announces "sold out".
#
# This is an **optimistic lock**: one bets that conflicts are rare and checks at the end. A *pessimistic* lock reserves the data
# before reading it: nobody is refused, but everybody waits.
#
# **Check.** With `checked=False`, two sales for one seat. With `checked=True`, one sale and one refusal.
#
# > **Key takeaway.** A consistent cache does not make a process consistent. And optimism has a cost on a hot spot: if a hundred
# > customers target the same seat, ninety-nine will have to start again. For them, one unit in charge (lecture 2, section 5) is
# > more efficient.
#
# **Back to lectures** [1](16_lecture_1_removing_the_bottleneck.ipynb) and [2](16_lecture_2_caches_and_collisions.ipynb).
