# %% [markdown]
# # Chapter 7 - Exercises
#
# [Version française](../../fr/07_scope_of_characteristics/07_exercises.ipynb)
#
# Part A answers the discussion questions the book asks for this chapter (rephrased here). Part B offers exercises that follow
# the plan **problem, reminders, solution, check, key takeaway**. Try on your own first, then read on.
#
# | Exercise | Topic | Notion |
# |---|---|---|
# | A1 to A4 | Questions from the book | quantum, counting quanta, couplings, synchronous |
# | B1 | Counting the subsidiary's quanta | by hand, then with a graph |
# | B2 | Going Green kata | from needs to quanta |
# | B3 | Sizing a queue | burst and permanent excess |
# | B4 | Where do we cut first? | static coupling |
# | B5 | Naming couplings | semantic, implementation, static, dynamic |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch07_scope as c7
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, RED, INK2
from archkit.sim import poisson_arrivals
set_style()

# %% [markdown]
# ## Part A - Questions from the book
#
# **A1. What is an architecture quantum, and why does it matter?**
#
# It is the smallest part of a system that runs independently: it is deployed on its own, serves a clear business purpose, shares almost nothing with the outside,
# and carries everything it needs, database included. It matters because it is the **perimeter** of characteristics: we no longer say "the system is elastic", but "the
# sales quantum is elastic". It also helps choose a style: a single quantum points to a monolith, several to a distributed architecture.
#
# **A2. A single interface, four services deployed separately, each with its own database: one quantum or four?**
#
# **One**, if the interface is a single application that needs the four services in order to work: it is their common point. The failure or change of a service reaches it,
# and it is shipped as a block.
#
# It would be **four** if each domain shipped its own part of the interface, able to display without the others. The answer thus depends on the *links*, not on the number
# of boxes. In a discussion, the most useful thing is to state the assumption being made.
#
# **A3. What is the difference between static and dynamic coupling? An example of each?**
#
# **Static** coupling is the wiring: what a part needs in order to exist. Example: Orders and Settlement read the same database. **Dynamic** coupling appears at run time, when
# one part calls another. Example: Orders calls Payments to charge a card. The first mostly passes on changes, the second failures and slowness.
#
# **A4. Why does synchronous communication weigh more than asynchronous on operational characteristics?**
#
# Because the caller **waits**. Meanwhile it is subject to the speed, capacity and availability of the callee. In lecture 2, a burst of 30 purchases per second towards a service
# that handles 8 makes almost all calls fail; with a queue, none is lost, since it acts as a buffer. The limit: a queue does not make up for a permanent excess.

# %% [markdown]
# ## Part B - Exercises
#
# ### Exercise B1 - Counting the subsidiary's quanta
#
# **Problem.** Backbeat buys a small company that sells posters and access control. Its system has five services:
#
# - **Shop** and **Stock** share a database;
# - **Shop** calls **Mailing** through a message;
# - **Access control** has its own database and talks to nobody during concerts;
# - **Statistics** reads the Access control database, and queries Stock through a synchronous call for each report.
#
# a) How many quanta if we only look at the wiring? b) And counting synchronous calls? c) The director wants access control to "never depend on the shop". Is that so?
#
# **Reminders.** Connect what shares a common point, then what waits for an answer. Count the groups.

# %%
services = ["shop", "stock", "mailing", "access", "stats"]
wiring = [("shop", "stock"), ("stats", "access")]        # shared databases
waits = [("stats", "stock")]                             # synchronous calls
for links in (wiring, wiring + waits):
    groups = c7.groups_of(services, links)
    print(t("c7_x_q_print", n=len(groups), g=" | ".join(" + ".join(c7.part(p) for p in g) for g in groups)))

# %% [markdown]
# **Solution.** a) Three quanta: {Shop, Stock}, {Access control, Statistics}, {Mailing}. The message to Mailing welds nothing.
#
# b) Two: the call from Statistics to Stock joins the first two groups.
#
# c) **No**, not quite. Access control calls nobody, but it shares its database with Statistics. If Stock becomes slow, Statistics keeps connections open on the access control
# database... on a concert night. The path is indirect, hence invisible on a diagram where we look at one service at a time.
#
# *Possible fix*: give Statistics its own copy of the data, updated through messages. We then get four quanta, at the price of figures that are a few minutes late, which is harmless
# for statistics.
#
# **Check.** Remove both links of Statistics in the code and run again: four groups.
#
# > **Key takeaway.** A quantum spreads step by step. The question is not "who calls me?" but "whom can I reach by following all the links?".
#
# ### Exercise B2 - The Going Green kata
#
# **Problem** (kata from the book, summed up in our own words). Going Green buys old phones to resell or recycle them. People describe their device at a kiosk or on the website and
# receive an offer. If they accept, they drop off the device or send it in a box provided. The company assesses it, pays the person, then resells or recycles. It keeps its accounts
# and produces reports.
#
# Is one set of characteristics enough? If not, draw the quanta and say how they communicate.
#
# **Reminders.** Rate the needs of each part, group them, check that each group has a business purpose.

# %%
fig, ax = plt.subplots(figsize=(9, 5.2))
c7.draw_needs(ax, c7.GREEN_NEEDS, c7.GREEN_CHARS, 3, t("c7_gg_need_title"), t("c7_gg_need_sub"))
fig.tight_layout()
plt.show()
c7.draw_going_green()

# %% [markdown]
# **Solution.** One set is not enough. Three families emerge, and each matches a reality of the company:
#
# | Quantum | Needs | Business reason |
# |---|---|---|
# | **Public side** | scalability, availability | a kiosk that is down is a lost customer |
# | **Assessment** | deployability, testability (and maintainability) | new models keep coming out; assessing quickly and accurately makes the margin |
# | **Back office** | integrity, security, auditability | money is paid out: everything must be exact and provable |
#
# The second row is the most interesting. A beginner would put assessment in the back office ("it is internal"). But its rules change every week, whereas accounting should move as little as
# possible.
#
# *Communication.* Messages between the three. Receiving a parcel triggers an assessment; the assessment triggers a payment; nobody is waiting on the line. The delicate point is the
# **immediate offer**: the customer is standing at the kiosk. A synchronous call to Assessment would weld the first two quanta. Our proposal: Assessment *publishes* its price rules, and the
# public side keeps a copy. The offer may be computed with rules that are a few minutes old; it is a trade-off to validate with the business.
#
# **Check.** The groups found by the calculation depend on our ratings. Change a row of `GREEN_NEEDS`: if the groups move for a one-point difference, the boundary is fragile and deserves a
# discussion.
#
# > **Key takeaway.** Characteristics act as a guide for splitting. And between two quanta, the decisive question is: "is anyone waiting for the answer?"
#
# ### Exercise B3 - Sizing a queue
#
# **Problem.** Payments handles 8 purchases per second. 3 per second arrive, and 30 for one minute at the opening. a) What maximum size does the queue reach? How long does it take to empty?
# b) A partnership brings 10 purchases per second permanently. Does the queue help?
#
# **Reminders.** The queue grows by (arrivals − processed) per second, and empties in the same way.

# %%
times = np.arange(0, 601)
burst = c7.opening_burst(np.random.default_rng(3), duration=600)
steady = poisson_arrivals(10, 600, np.random.default_rng(4))
fig, ax = plt.subplots(figsize=(9.5, 4.3))
for arrivals, color, key in ((burst, GREEN, "burst"), (steady, RED, "more")):
    size = c7.backlog(arrivals, c7.queue_payments(arrivals), times)
    ax.plot(times, size, color=color, label=t(f"c7_x_file_{key}"))
    print(t(f"c7_x_file_{key}"), "|", fmt(size.max(), 0), "|", fmt(size[-1], 0))
ax.legend()
ax.set_xlabel(t("c7_time_s"))
ax.set_ylabel(t("c7_bur_y1"))
title(ax, t("c7_x_file_title"), t("c7_x_file_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** a) It grows by $30 - 8 = 22$ per second for 60 s, about **1,320** messages. It then empties by $8 - 3 = 5$ per second: $1{,}320 / 5 = 264$ s, a little over four minutes. The least
# lucky person waits about $1{,}320 / 8 = 165$ s.
#
# b) No. 2 purchases per second are not handled: the queue gains 120 messages per minute, 7,200 per hour. It only **delays** the failure and makes it more expensive. We must add capacity to Payments,
# or refuse part of the requests.
#
# **Check.** The simulation finds about 1,270 messages at the highest point, a little less than the calculation: arrivals are drawn at random.
#
# In practice we watch the **age of the oldest message**, more telling than the size, and give the queue a limit: a queue without a ceiling is a memory that overflows later.
#
# > **Key takeaway.** A queue separates *rhythms*, not *averages*. Before adding one, check that the consumer is faster than the producer, on average.
#
# ### Exercise B4 - Where do we cut first?
#
# **Problem.** In lecture 1, five shared elements welded eight services into a single quantum. The budget allows us to remove **one**. Which one gives the most independence? And with a budget of three?
#
# **Reminders.** `c7.count_after_removal({...})` counts quanta when some kinds of sharing disappear. There are only 32 combinations: try them all.

# %%
single = {name: c7.count_after_removal((name,)) for name in c7.SHARED}
single = dict(sorted(single.items(), key=lambda kv: -kv[1]))
fig, ax = plt.subplots(figsize=(8.8, 3.6))
ax.barh([t(f"c7_x_{n}") for n in single], single.values(), height=0.6, color=[AMBER] + [BLUE] * (len(single) - 1))
ax.axvline(c7.count_after_removal(), color=INK2, ls="--", lw=1.2)
for i, v in enumerate(single.values()):
    ax.text(v + 0.05, i, v, va="center", fontweight="bold")
ax.invert_yaxis()
ax.set_xticks(range(4))
ax.grid(axis="y", visible=False)
ax.set_xlabel(t("c7_mer_y"))
title(ax, t("c7_x_cut_title"), t("c7_x_cut_sub"))
fig.tight_layout()
plt.show()
for k, (n, choices) in c7.cheapest_cuts().items():
    print(t("c7_x_cut_print", k=k, n=n, c=len(choices)), "|", ", ".join(t(f"c7_x_{x}") for x in choices[0]))

# %% [markdown]
# **Solution.** The **main database**: we go from 1 to 3 quanta. Cutting the common website, the rate file or the catalogue database changes **nothing**, because the services remain connected through another
# path. With three removals, a single combination reaches 6 quanta: common website, main database, "customer" library.
#
# This explains a frequent disappointment: a team spends six months removing one kind of sharing and finds that nothing has changed. The gain is not proportional to the effort; it comes when the **last** link
# gives way.
#
# **Check.** The model counts quanta, not costs. Splitting a main database is the most profitable removal *and* the most expensive. A reasonable path: start with the library (2 quanta, modest work), then the
# database.
#
# > **Key takeaway.** Before investing in a separation, compute what it unlocks. And first ask whether you **need** more quanta.
#
# ### Exercise B5 - Naming couplings
#
# **Problem.** For each sentence, say whether the coupling is semantic or due to the implementation, and in the latter case static or dynamic. Can it be removed?
#
# 1. "A refund always concerns an order."
# 2. "Pricing and Settlement read the same rate file."
# 3. "The concert page asks Seating for the free seats before it is displayed."
# 4. "When the VAT law changes, Pricing and Settlement must both be modified."
# 5. "Tickets tells Notifications through a message."
# 6. "All teams use the same version of the customer library."

# %% [markdown]
# **Solution.**
#
# | # | Coupling | What can we do? |
# |---|---|---|
# | 1 | Semantic | nothing: it is the business. Keep it in a single quantum if possible |
# | 2 | Implementation, static | each keeps its own copy, updated through messages |
# | 3 | Implementation, dynamic, synchronous | display the page first, load the seats afterwards, with a fallback |
# | 4 | Semantic | architecture does not prevent it; it can *locate* the rule in one module |
# | 5 | Implementation, dynamic, asynchronous | already loose; the message format remains, to be changed with care |
# | 6 | Implementation, static | independent versions, or one "customer" class per domain |
#
# **Check.** Sentences 2 and 4 look alike, on purpose. Removing the shared file (2) does not remove the law (4): both teams will still have to change something, but no longer at the same instant nor in the
# same file.
#
# > **Key takeaway.** We do not fight semantic coupling, we organise around it. The architect's effort goes into implementation coupling, which they created themselves.
#
# **Back to** [lecture 1](07_lecture_1_architecture_quantum.ipynb) **or** [lecture 2](07_lecture_2_from_quanta_to_style.ipynb).
