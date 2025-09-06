# %% [markdown]
# # Chapter 6 - Exercises
#
# [Version française](../../fr/06_measuring_and_governing/06_exercises.ipynb)
#
# Part A answers the discussion questions the book asks for this chapter (rephrased here). Part B offers original
# exercises on Backbeat, following the plan **problem, reminders, solution, check, key takeaway**. Try on your own
# first, then read on.
#
# | Exercise | Topic | Notion |
# |---|---|---|
# | A1 to A4 | Questions from the book | complexity, fitness functions, scalability, objectivity |
# | B1 | Counting paths by hand | cyclomatic complexity |
# | B2 | The dashboard that is wrong | percentiles |
# | B3 | Writing a scalability check | fitness function |
# | B4 | Governing an old code base | ratchet |
# | B5 | Unmasking tests that test nothing | gamed measure |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch06_measuring as c6
from archkit.metrics import cyclomatic_complexity
from archkit.plotting import set_style, title, GREEN, RED, INK2, PRIMARY
set_style()

# %% [markdown]
# ## Part A - Questions from the book
#
# **A1. Why is cyclomatic complexity such an important measure for architecture?**
#
# Because tangled code damages almost every other quality: it is harder to test, hence riskier to release, hence slower to
# evolve. It is also an objective measure, cheap and available for every language, which makes it a good candidate for automatic
# checks. Its limit: it does not say whether the complexity comes from the problem or from a clumsy solution.
#
# **A2. What is an architecture fitness function? How does it help analyse an architecture?**
#
# It is **any mechanism that objectively judges** one or several architecture characteristics: a test, a metric, an alarm, a
# failure caused on purpose. A decision ("no cycles between modules") is translated into a check repeated at every change. We then
# know at all times whether the *actual* architecture follows the *intended* one, instead of finding out during an audit.
#
# **A3. Give an example of a fitness function that measures scalability.**
#
# "When the load **and** the servers are doubled, the 95th percentile of the response time must not grow by more than 25%."
# Exercise B3 programs it. Notice the three ingredients: a quantity, a condition, a limit.
#
# **A4. What is the most important criterion for a characteristic to lend itself to fitness functions?**
#
# It must be **objectively measurable**. "Agile" is not; "released in less than an hour, with under 5% failures" is. If the
# characteristic is composite, we break it down until measures appear. If no measure exists, we have not yet defined what we want.
#
# ## Part B - Exercises on Backbeat
#
# ### Exercise B1 - Counting paths by hand
#
# **Problem.** Compute the cyclomatic complexity of this function, which writes the name of a seat on the ticket. How many tests
# are needed at least to take each independent path? Is the code too complex?
#
# **Reminders.** One, plus the number of decision points. `or` and `and` hide a question. An expression
# `x if condition else y` is one too.

# %%
print(c6.SEAT_LABEL)

# %% [markdown]
# **Solution.** Four decisions: the first `if`, the second `if`, the `or` inside it, and the `if ... else` of the last lines. So
# $CC = 1 + 4 = 5$. A base of five tests is enough:
#
# | Test | Free seating | Row | Number | Result |
# |---|---|---|---|---|
# | 1 | yes | - | - | `free` |
# | 2 | no | missing | - | error |
# | 3 | no | C | missing | error |
# | 4 | no | C | 7 | `C7L` |
# | 5 | no | C | 8 | `C8R` |
#
# At 5, the function sits at the limit preferred by Richards and Ford. Here the complexity is essential: a seat can really be free,
# incomplete, on the left or on the right. We leave it alone.

# %%
for name, value in cyclomatic_complexity(c6.SEAT_LABEL).items():
    print(t("c6_cc_line", name=name, c=value))

# %% [markdown]
# **Check.** The tool finds the same value.
#
# > **Key takeaway.** Complexity also gives the number of tests in a base of paths: it is a test budget, not just a grade.
#
# ### Exercise B2 - The dashboard that is wrong
#
# **Problem.** Three servers sell tickets. A and B are fine and receive 47.5% of the traffic each. C is three times slower, and the
# load balancer only sends it 5% of the requests. The dashboard shows the "95th percentile of the site" as the **average of the three
# 95th percentiles**. What mistake does it make? In which direction?
#
# **Reminders.** A percentile is computed over all requests. It cannot be averaged.

# %%
rng = np.random.default_rng(1)
servers = {"A": c6.response_times(47_500, rng), "B": c6.response_times(47_500, rng), "C": 3 * c6.response_times(5_000, rng)}
p95 = [np.percentile(x, 95) for x in servers.values()]
values = [*p95, np.mean(p95), np.percentile(np.concatenate(list(servers.values())), 95)]
labels = [t("c6_x_srv", s=s) for s in servers] + [t("c6_x_avg"), t("c6_x_true")]
fig, ax = plt.subplots(figsize=(9, 4.1))
bars = ax.bar(labels, values, width=0.6, color=[PRIMARY[300]] * 3 + [RED, GREEN])
for bar, v in zip(bars, values):
    ax.text(bar.get_x() + 0.3, v + 7, fmt(v, 0), ha="center", fontweight="bold")
ax.grid(axis="x", visible=False)
ax.set_ylim(0, 530)
title(ax, t("c6_x_avg_title"), t("c6_x_avg_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** The dashboard shows about 260 ms, whereas the true value is close to 200 ms: it is wrong by roughly 30%, here on the
# high side, because it gives C a third of the weight although it receives 5% of the traffic. With a slow *and* very busy server,
# the error would go the other way.
#
# The right method: keep **histograms** per server (the number of requests per duration range), add them up, then compute the
# percentile. And show each server too: the global value hides the fact that C is unwell.
#
# **Check.** Give C a third of the traffic: the true value rises to about 390 ms, and the average does not move.
#
# > **Key takeaway.** Averages can be combined (with weights), percentiles cannot. Always ask how a figure was computed before making
# > a decision with it.
#
# ### Exercise B3 - Writing a scalability check
#
# **Problem.** Program the fitness function of question A3: multiply load and servers together by 1, 2, 3... and refuse if the 95th
# percentile exceeds 1.25 times the starting one. Compare two versions of the Seating module: in the first, each purchase holds a
# **shared lock** for 8 ms (one at a time, to avoid selling a seat twice); in the second, the lock is limited to the row and only
# blocks for 1 ms on average.
#
# **Reminders.** `c6.scaled_p95(factor, lock_ms, rng)` simulates 5 minutes, starting from 40 purchases per second and 6 servers.

# %%
def scales(lock_ms, factors=(1, 2, 3, 4, 5), tolerance=1.25):
    """Fitness function: does the response time hold when load and servers grow together?"""
    p95 = [c6.scaled_p95(f, lock_ms, np.random.default_rng(1)) for f in factors]
    return p95, all(x <= tolerance * p95[0] for x in p95)


fig, ax = plt.subplots(figsize=(8.8, 4.3))
for lock_ms, color in ((8, RED), (1, GREEN)):
    p95, ok = scales(lock_ms)
    ax.plot(range(1, 6), p95, color=color, marker="o", label=t("c6_x_sca_lock", v=lock_ms))
    print(t("c6_x_sca_lock", v=lock_ms), "|", " ".join(fmt(x, 0) for x in p95), "|", t("c6_x_pass" if ok else "c6_x_refused"))
ax.axhline(1.25 * scales(1)[0][0], color=INK2, ls="--", lw=1, label=t("c6_x_sca_limit"))
ax.set_ylim(0, 700)
ax.set_xticks(range(1, 6))
ax.legend(loc="lower right")
ax.set_xlabel(t("c6_x_sca_x"))
ax.set_ylabel(t("c6_ms"))
title(ax, t("c6_x_sca_title"), t("c6_x_sca_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** The 8 ms version passes at 2, fails at 3 and collapses at 4 (the curve leaves the frame: waiting exceeds a
# minute). The 1 ms version stays flat up to 5.
#
# The explanation is a division: a lock held for 8 ms only lets $1{,}000 / 8 = 125$ purchases through per second, **whatever the
# number of servers**. At 160 per second (factor 4), the battle is lost in advance. This is the idea of Amdahl's law: the part that
# cannot be shared ends up setting the limit.
#
# **Check.** Up to which factor can the 1 ms version go? $1{,}000 / 40 = 25$. It is not infinitely scalable either; it is scalable
# enough for the expected peak.
#
# > **Key takeaway.** A scalability check does not measure a speed but a **trend**. And it must go beyond today's load: at 2, both
# > versions looked equivalent.
#
# ### Exercise B4 - Governing an old code base
#
# **Problem.** Backbeat buys a small competitor. Its code breaks the layer rule in five places. Fixing everything would take a month;
# doing nothing would let the list grow. Write a check that accepts **known** violations, refuses **new** ones, and reports those that
# have disappeared.
#
# **Reminders.** Two sets and two differences.

# %%
known = ["ui.home -> data.sql", "ui.search -> data.sql", "ui.cart -> data.sql", "ui.stats -> data.sql", "data.sql -> biz.tax"]
today = ["ui.home -> data.sql", "ui.search -> data.sql", "ui.stats -> data.sql", "data.sql -> biz.tax", "ui.login -> data.sql"]
new, fixed = c6.ratchet(known, today)
print(len(known), "->", len(today))
print(t("c6_x_new", v=", ".join(new) or t("c6_x_none")))
print(t("c6_x_gone", v=", ".join(fixed) or t("c6_x_none")))

# %% [markdown]
# **Solution.** The total did not move (5 and 5). A check that merely **counted** would have let `ui.login -> data.sql` through. By
# comparing the lists, we refuse the new violation and take `ui.cart` off the list of exceptions: it can no longer come back. This is a
# **ratchet**: it only moves one way.
#
# **Check.** Pass the same list twice: nothing new, nothing gone, the check is green.
#
# | | Advantage | Risk |
# |---|---|---|
# | Fix everything first | clean code | a month without new features, project often abandoned |
# | Ratchet | immediate effect, effort spread over time | the list may stay there for years |
# | Simple counter | very easy to write | swaps an old violation for a new one |
#
# > **Key takeaway.** On an old code base we do not aim for perfection but for the **direction**. Add a date or an owner to each
# > exception, otherwise the temporary becomes permanent.
#
# ### Exercise B5 - Unmasking tests that test nothing
#
# **Problem.** Management demanded 80% coverage. Coverage goes up, and so do defects. Write a fitness function that finds tests without
# any check. Which of these four tests are concerned?
#
# **Reminders.** Python can read its own code: `ast.parse(source)` gives a tree in which each `assert` is a node. A test that expects an
# exception (`pytest.raises`) also checks something.

# %%
print(c6.SAMPLE_TESTS)
print(t("c6_x_empty", v=", ".join(c6.tests_without_check(c6.SAMPLE_TESTS))))

# %% [markdown]
# **Solution.** Two tests out of four: `test_refund_member` calls the function and forgets the answer; `test_refund_late` prints it, which
# nobody will read. The last one is valid even without an `assert`.
#
# **Check.** Can the check be fooled? Yes: `assert True` is enough. We stop carelessness, not bad faith. To go further, the mutation testing
# of lecture 1 is needed.
#
# > **Key takeaway.** When reality gets worse while the target is met, the target is badly chosen. A second measure that watches the first
# > one corrects accidents; for the rest, a conversation is needed.
#
# **Back to** [lecture 1](06_lecture_1_measuring.ipynb) **or** [lecture 2](06_lecture_2_fitness_functions.ipynb).
