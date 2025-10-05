# %% [markdown]
# # Chapter 10 - Exercises
#
# [Version française](../../fr/10_layered/10_exercises.ipynb)
#
# Part A answers the book's discussion questions for this chapter (rephrased). Part B offers original exercises on
# Backbeat: **problem, reminders, solution, check, key takeaway**. Try on your own first.
#
# | Exercise | Subject | Notion |
# |---|---|---|
# | A1 to A6 | Questions from the book | layers, isolation, sinkhole, characteristics |
# | B1 | Write the access table for five layers | open layer |
# | B2 | Audit reads and purchases separately | sinkhole |
# | B3 | Hunt for stray SQL | fitness function |
# | B4 | When does a shortcut pay off? | isolation |
# | B5 | Choose an installation, then a release rhythm | physical variants, deployability |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch10_layered as c10
from archkit.plotting import set_style, title, GREEN, AMBER, INK2
set_style()

# %% [markdown]
# ## Part A - Questions from the book
#
# **A1. What distinguishes an open layer from a closed one?**
#
# A **closed** layer cannot be skipped: every request going down must pass through it. An **open** layer may be bypassed to
# reach the layer below. Beware of the vocabulary: "open" does not mean "accessible to everyone", but "optional on the way
# down".
#
# **A2. What are layers of isolation, and what are they for?**
#
# They are the principle by which a change in one layer does not reach the others as long as the contract stays put. Three
# benefits: a change stays local; a whole layer can be **replaced** (a new display framework); a layer can be tested by
# replacing its neighbour with a double. The condition: close the layers on the main path.
#
# **A3. What is the sinkhole antipattern?**
#
# Requests that cross the layers without any of them adding work: no calculation, no check, no transformation. There are
# always some. How worried to be depends on their **share** of the traffic: around 20%, nothing alarming; around 80%, the
# style is probably a poor choice.
#
# **A4. Which characteristics push towards this style?**
#
# Above all **cost** and **simplicity**, and behind them **feasibility**: delivering the planned scope with the team and time
# available. Decent responsiveness completes the picture. If the first requirement is elasticity or fault tolerance, this
# is not the right style.
#
# **A5. Why is testability weak?**
#
# Because the unit to verify is the whole application. A three-line change calls in principle for the entire test suite,
# which is long; so there is a temptation to cut it down. The rating is not the lowest (2 and not 1) because a whole layer
# can be simulated to test the one above.
#
# **A6. Why is agility weak?**
#
# Agility, here, is the ability to respond quickly to change. It combines maintainability, testability and deployability,
# all low. Two causes: a **domain smeared** over all the layers, hence several places and sometimes several people for a
# single idea; **deployment as a block**, hence heavy and rare.

# %% [markdown]
# ## Part B - Exercises on Backbeat
#
# ### Exercise B1 - The access table
#
# **Problem.** The application now has five layers: Presentation, Business, Services, Persistence, Database. Only Services is
# open. Fill in a 5 × 5 table in your head: who may call whom? How many permissions does opening Services add, compared with
# five closed layers?
#
# **Reminders.** We go down, never up. A layer may call itself. A layer may be skipped only if it is open.

# %%
layers = ("presentation", "business", "services", "persistence", "database")
c10.draw_access_matrix(layers=layers, open_layers=("services",), main=t("c10_x_matrix_title"),
                       sub=t("c10_x_matrix_sub"))

# %% [markdown]
# **Solution.** With five closed layers, there are 9 permissions: 5 within a layer and 4 to the next one. Opening Services
# adds **just one**: Business to Persistence.
#
# **Check.** Presentation still cannot reach Services: it would have to skip Business, which is closed. This is exactly the
# effect we wanted.
#
# > **Key takeaway.** Opening a layer does not create a self-service counter. It gives one precise permission, to the layer
# > just above. Opening **two** neighbouring layers creates more of them: try `("business", "services")`.
#
# ### Exercise B2 - Audit reads and purchases separately
#
# **Problem.** The lecture finds 65.5% of hand-over requests. A colleague concludes: "we must give up layers". Redo the
# measurement, separating reads (browsing) from the purchase journey (price, seat, order, cancellation). Does the
# conclusion hold?
#
# **Reminders.** `c10.sinkhole_share` returns the share of empty functions and the share of hand-over requests.

# %%
buying = {"quote_price", "hold_seat", "place_order", "cancel_order"}
holes = c10.sinkholes(c10.BUSINESS_SOURCE)
groups = {"all": set(c10.TRAFFIC), "read": set(c10.TRAFFIC) - buying, "write": buying}
for key, names in groups.items():
    total = sum(c10.TRAFFIC[n] for n in names)
    hollow = sum(c10.TRAFFIC[n] for n in names & holes)
    print(t("c10_x_audit", name=t(f"c10_x_{key}"), f=fmt(len(names & holes) / len(names), 0, pct=True),
            r=fmt(hollow / total, 1, pct=True)))

# %% [markdown]
# **Solution.** The purchase journey contains **no** hand-over at all: there, the business layer is indispensable. Reads
# contain 79.2% of them, right next to the 80% alarm mark. So there is not one problem, but two populations of requests. The
# reasonable conclusion: keep the layers for purchases, and treat reads separately (a cache, or a shorter read path that is
# an explicit decision).
#
# **Check.** 655 hand-overs out of 827 reads: $655 / 827 \approx 79.2$%. And $827 + 173 = 1000$.
#
# > **Key takeaway.** An average can mix two opposite situations. Before judging a style, break the measurement down by the
# > main user journeys.
#
# ### Exercise B3 - Hunt for stray SQL
#
# **Problem.** A developer writes an SQL query directly in the dashboard page. The import check sees nothing. Why? Write a
# check that finds this file.
#
# **Reminders.** Python's `ast` module turns source code into a tree. A string in it is an `ast.Constant` node.

# %%
code = c10.club_code()
print(t("c10_viol", n=len(c10.check_layers(code))))
code["presentation.dashboard"] += 'QUERY = "SELECT SUM(total) FROM orders"\n'
code["persistence.orders"] += 'QUERY = "SELECT total FROM orders WHERE id = ?"\n'
print(t("c10_viol", n=len(c10.check_layers(code))))
print(t("c10_x_sql", names=", ".join(c10.sql_outside(code)) or t("c10_x_none")))

# %% [markdown]
# **Solution.** The first check follows the `import` statements. But the page imports nothing forbidden: it holds SQL in a
# plain string. So `sql_outside` walks through all the strings and reports those that start with SELECT, INSERT, UPDATE or
# DELETE outside persistence.
#
# **Check.** The import check announces 0 violations before and after. The second one finds the page, and does not report
# `persistence.orders`, which is allowed to contain SQL.
#
# This check is imperfect: an interface text such as "Update your profile" would fool it, and a query built piece by piece
# would escape it. We accept a few false alarms, with a written list of exceptions.
#
# > **Key takeaway.** Every fitness function has a blind spot. Combine several simple ones rather than look for a perfect one.
#
# ### Exercise B4 - When does a shortcut pay off?
#
# **Problem.** Take the model of lecture 1 again. Backbeat adds a piece of data to a page 60 times a year. Counting the files
# edited over the year, up to how many changes of store contracts do direct reads remain preferable?
#
# **Reminders.** Yearly cost = 60 × (files per addition) + n × (files per contract change).

# %%
store, field = c10.isolation_curve([0.0, 1.0], np.random.default_rng(3))
n = np.arange(0, 31)
closed, opened = 60 * field[0] + n * store[0], 60 * field[1] + n * store[1]
even = 60 * (field[0] - field[1]) / (store[1] - store[0])
fig, ax = plt.subplots(figsize=(8.4, 4.4))
ax.plot(n, closed, color=GREEN)
ax.plot(n, opened, color=AMBER)
ax.axvline(even, color=INK2, lw=1, ls="--")
ax.text(29, closed[-1] - 45, t("c10_x_even_closed"), color=GREEN, ha="right", fontsize=10)
ax.text(21, opened[-1] - 40, t("c10_x_even_open"), color=AMBER, ha="right", fontsize=10)
ax.set_ylim(150, 500)
ax.set_xlabel(t("c10_x_even_x"))
ax.set_ylabel(t("c10_x_even_y"))
title(ax, t("c10_x_even_title"), t("c10_x_even_sub"))
fig.tight_layout()
plt.show()
print(t("c10_x_even", n=fmt(even, 1)))

# %% [markdown]
# **Solution.** Each addition costs 4 files with closed layers and 3 with direct reads: a difference of 60 files a year. Each
# contract change costs about 6.1 more files with direct reads. The balance is at $60 / 6.1 \approx 9.8$ changes a year.
#
# **Check.** The lines do cross just before 10. To the left the shortcut wins; to the right, isolation does.
#
# Be careful before concluding "we are at 5 a year, let us open everything": the model counts a forgotten file as an edited
# file, whereas an oversight becomes a bug in front of customers. And the day the database is replaced, **all** contracts
# move at once.
#
# > **Key takeaway.** "Always close" and "open to go faster" are both slogans. The useful question is: *how often does this
# > contract change?* A table of countries does not call for the same answer as the table of seats.
#
# ### Exercise B5 - An installation, then a rhythm
#
# **Problem.**
#
# a) Choose a physical variant (classic, separate presentation, all in one) for: a ticket-checking terminal in a cellar with
# no network; the sales website; a box office whose screen is redone every month while the rules hardly change.
#
# b) The team produces 240 changes a year, 2% of them harmful. Compare releases of 4, 20 and 80 changes: the risk of each,
# and the number of bad releases over the year.

# %%
for size in (4, 20, 80):
    risk = c10.release_risk(size)
    print(t("c10_x_release", n=size, p=fmt(risk, 0, pct=True), k=fmt(240 / size * risk, 1)))

# %% [markdown]
# **Solution.**
#
# a) Terminal: **all in one**, since it must work alone (synchronisation will have to be planned afterwards). Sales website:
# **classic**, the simplest. Box office: **separate presentation**, to release the screen without redeploying the rules,
# while watching the number of calls per page.
#
# b) The result is surprising: with large releases, bad ones are **fewer** (2.4 a year against 4.7). Should we therefore
# release rarely? No, because the number of harmful changes is the same in every case: $240 \times 2\% \approx 5$ a year.
# What differs is what happens next. With 4 changes, the culprit is found in minutes and little is rolled back. With 80, the
# search is long, and rolling back removes 79 healthy changes.
#
# **Check.** $60 \times 0.078 \approx 4.7$; $12 \times 0.33 \approx 4.0$; $3 \times 0.80 \approx 2.4$.
#
# > **Key takeaway.** Releasing small does not remove mistakes: it makes them **easy to find and to undo**. A single metric
# > ("number of failed releases") could have led to the wrong conclusion.
#
# **Back to** [lecture 1](10_lecture_1_layers_and_isolation.ipynb) or [lecture 2](10_lecture_2_sinkhole_and_governance.ipynb).
