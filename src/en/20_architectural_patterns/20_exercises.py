# %% [markdown]
# # Chapter 20 - Exercises
#
# [Version française](../../fr/20_architectural_patterns/20_exercises.ipynb)
#
# Part A answers the discussion questions that the book asks for this chapter (rephrased here). Part B offers original exercises on Backbeat, which
# follow the plan **problem, reminders, solution, check, key takeaway**. Try on your own first, then read on.
#
# | Exercise | Subject | Notion |
# |---|---|---|
# | A1 to A4 | Questions from the book | separation, orchestration, brokers, CQRS |
# | B1 | Style, pattern, solution or slogan? | vocabulary |
# | B2 | Checking that the business stays in the centre | hexagon, automated check |
# | B3 | "Where is my ticket?" | CQRS, reading one's own writes |
# | B4 | Does splitting the brokers reduce outages? | mean and worst case |
# | B5 | The refund workflow | orchestration, written decision |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch20_patterns as c20
from archkit import metrics
from archkit.diagrams import Sequence
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, RED
set_style()

# %% [markdown]
# ## Part A - Questions from the book
#
# **A1. Name two patterns that separate business concerns from operational concerns.**
#
# **Hexagonal architecture** (ports and adapters), which places the business in the centre of the code and connects the techniques through interfaces; and the
# **service mesh**, built on sidecars, which takes operations out of the service and puts them in a neighbouring program. The first is general purpose, the second targets
# distributed architectures.
#
# **A2. Which component does an orchestrated workflow have that a choreographed one does not?**
#
# An **orchestrator** (or mediator): a service that knows the steps, sends the commands, keeps the state and handles the errors. In a choreography, this knowledge is distributed
# among the services.
#
# **A3. Advantages and drawbacks of a single broker in an event-driven architecture?**
#
# *Advantages*: a single place to find the channels, the least possible infrastructure, centralised monitoring and governance. *Drawbacks*: its failure stops all the flows, its
# throughput caps the whole system, and it ignores the boundaries between domains.
#
# **A4. Which two operations does CQRS separate?**
#
# **Writes** (commands, which change the state) and **reads** (queries, which look at it). Each can have its own database, model, rights and sizing. A synchronisation, often
# asynchronous, connects the two.

# %% [markdown]
# ## Part B - Exercises on Backbeat
#
# ### Exercise B1 - Style, pattern, solution or slogan?
#
# **Problem.** Classify these sentences heard in meetings.
#
# 1. "We are moving to microservices."
# 2. "Let us use Kafka."
# 3. "The public screens read a copy, the sales write to the original."
# 4. "Always one database per service, it is a best practice."
# 5. "After five failures, we stop calling the bank for ten seconds."
# 6. "We deploy Envoy next to each service."
# 7. "A dedicated service drives the refund, step by step."
# 8. "The system is a set of processors that react to events."
#
# **Reminders.** Style: the overall shape. Pattern: an answer to a problem in a context. Solution: a product or some code.

# %% [markdown]
# **Solution.**
#
# | # | Nature | Comment |
# |---|---|---|
# | 1 | Style | announced without the problem to solve: ask "why?" |
# | 2 | Solution | which pattern does it implement: publish and subscribe, log, CQRS? |
# | 3 | Pattern | CQRS, in a simple form |
# | 4 | Slogan | "always" erases the context; the sentence becomes a pattern once we add when and at what price |
# | 5 | Pattern | the circuit breaker, with its settings |
# | 6 | Solution | Envoy is a proxy; deployed this way, it serves as a sidecar |
# | 7 | Pattern | orchestration |
# | 8 | Style | event-driven architecture |
#
# **Check.** For each solution (2 and 6), you should be able to name the pattern, then the problem. If one of the two is missing, the decision is not ripe.
#
# > **Key takeaway.** A sentence that contains "always" or "never" is not a pattern. A pattern contains a "when".
#
# ### Exercise B2 - Checking that the business stays in the centre
#
# **Problem.** The team has adopted the hexagon. The rule is: *the `domain` module imports no other module*. A month later, a developer in a hurry adds a direct call to the SQL table in
# `domain`. Write a check that detects it. Is it enough to check the modules of the project?
#
# **Reminders.** `metrics.imports_graph` gives the graph of dependencies between source files; `c20.PROJECT` contains a small project.

# %%
def violations(sources):
    graph = metrics.imports_graph(sources)
    return [("domain", target) for target in graph.successors("domain")]


hurried = {**c20.PROJECT, "domain": "import sql_orders\nimport sqlite3\nclass RefundDesk:\n    pass\n"}
for sources in (c20.PROJECT, hurried):
    found = violations(sources)
    print(t("c20_x_ok", n=len(sources)) if not found else "; ".join(t("c20_x_viol", a=a, b=b) for a, b in found))

# %% [markdown]
# **Solution.** The check detects `sql_orders`. But it **does not see** `sqlite3`, which is not a module of the project. Yet it is exactly a technique that the business should not know. A second
# rule is therefore needed: an **allow list** of the libraries permitted in `domain` (`datetime`, `decimal`, `dataclasses`...), and everything else is rejected.
#
# **Check.** Add `import urllib.request` to `domain`: the current check stays silent, the allow list would stop it.
#
# > **Key takeaway.** A hexagonal architecture without a check lasts until the first emergency. And a check that turns green only proves what it looks at.
#
# ### Exercise B3 - "Where is my ticket?"
#
# **Problem.** With CQRS, Nina buys a ticket, opens "my tickets"... and the page is empty. She buys again. The read model is 0.8 second late on average. Compare three answers: do nothing; make the page
# wait until the read model has reached the *position* of the purchase in the log; read the write database for this page only.
#
# **Reminders.** The lag follows an exponential distribution here (an assumption): the share of surprised customers after $d$ seconds is $e^{-d/0.8}$.

# %%
delays = np.linspace(0, 4, 41)
strategies = (("naive", "c20_x_naive", RED), ("wait", "c20_x_wait", GREEN), ("primary", "c20_x_primary", BLUE))
fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.2))
for strategy, key, color in strategies:
    outcome = np.array([c20.sees_own_write(d, strategy, np.random.default_rng(6)) for d in delays])
    axes[0].plot(delays, outcome[:, 0], color=color, label=t(key), ls="--" if strategy == "primary" else "-")
    axes[1].plot(delays, 1000 * outcome[:, 1], color=color)
axes[0].legend(loc="upper right")
axes[0].set_ylabel(t("c20_share_customers"))
axes[1].set_ylabel(t("c20_ms"))
for ax in axes:
    ax.set_xlabel(t("c20_x_delay"))
title(axes[0], t("c20_x_own_a"), t("c20_x_own_a_sub"))
title(axes[1], t("c20_x_own_b"), t("c20_x_own_b_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** A quick customer opens the page one second after the purchase: nearly 29% of them do not see their ticket.
#
# - **Wait for the position**: nobody is surprised, and the mean wait is barely above 200 ms at one second. The position of the purchase must be carried to the page. And a maximum wait must be planned: if
#   the synchronisation is down, the wait would be endless.
# - **Read the write database**: always right, only 9 ms more. But reads come back to the database that we wanted to protect. It is reasonable for *one* page, seen *once* per purchase, not for the
#   catalogue.
# - **Do nothing** may be fine if we **say so**: "Your ticket will arrive in a few moments". It is often the cheapest answer.
#
# **Check.** $e^{-1/0.8} \approx 0.287$: the red curve does go through 29% at one second.
#
# > **Key takeaway.** Eventual consistency mostly bothers the author of the change. Guaranteeing that people read **their own writes** is often enough, without requiring that everyone sees everything
# > immediately.
#
# ### Exercise B4 - Does splitting the brokers reduce outages?
#
# **Problem.** A broker has 3 outages a year, of 2 hours on average. The architect suggests one per domain "to have fewer outages". Assume that the traffic is shared equally. How many outages a year with 3
# brokers? What total impact? What do we really gain?
#
# **Reminders.** The impact of an outage is its duration multiplied by the share of the traffic affected. Work it out by hand first: $n$ brokers, $3n$ outages, each one hits $1/n$ of the traffic.

# %%
sizes = (1, 2, 3, 6)
runs = {n: c20.yearly_outages(n, np.random.default_rng(4)) for n in sizes}
fig, ax = plt.subplots(figsize=(9, 4.3))
for j, (key, color) in enumerate((("c20_x_total", BLUE), ("c20_x_worst", AMBER))):
    for i, n in enumerate(sizes):
        values = runs[n][1 + j]
        low, high = np.percentile(values, [5, 95])
        ax.plot([i + 0.24 * j - 0.12] * 2, [low, high], color=color, lw=7, alpha=0.45, solid_capstyle="butt")
        ax.plot(i + 0.24 * j - 0.12, values.mean(), "o", color=color, ms=8, label=t(key) if i == 0 else None)
ax.set_xticks(range(4), sizes)
ax.set_xlabel(t("c20_x_n"))
ax.set_ylabel(t("c20_x_hours"))
ax.legend(loc="upper right")
title(ax, t("c20_x_out_title"), t("c20_x_out_sub"))
fig.tight_layout()
plt.show()
for n in sizes:
    count, impact, worst = runs[n]
    print(t("c20_x_out_print", n=n, count=fmt(count.mean(), 1), mean=fmt(impact.mean(), 1), worst=fmt(worst.mean(), 1)))

# %% [markdown]
# **Solution.** With 3 brokers, there will be **more** outages: 9 a year instead of 3. The mean impact does not move: $3n \times 2 \times 1/n = 6$ equivalent hours a year, whatever $n$. The architect's
# argument is therefore wrong.
#
# What we gain is elsewhere: the **worst outage** goes from 3.4 to 1.8 equivalent hours, and the years look more alike. We trade a few big accidents for many small ones.
#
# Is it a good trade? Yes if a total outage costs much more than three partial ones: opening of a festival, contracts, reputation. No if the on-call team is already overwhelmed, because it will be called
# three times as often.
#
# **Check.** The blue dots are aligned at 6; the amber dots go down. Limit of the model: outages are assumed to be independent. The same failed upgrade on the three brokers would stop them together.
#
# > **Key takeaway.** Isolation does not remove outages, it changes their **shape**. Always ask whether we are talking about the mean or the worst case.
#
# ### Exercise B5 - The refund workflow
#
# **Problem.** To refund, we must void the ticket, give the money back, release the seat, correct the venue's share and tell the customer. The bank sometimes refuses (card expired), and we must then wait several
# days for the customer's answer. Orchestration or choreography? Write the decision in a few lines.
#
# **Reminders.** The criterion of the lecture: the complexity of the error cases, more than the number of steps.

# %%
s = Sequence([t("c20_x_refund"), t("bb_tickets"), t("bb_payments"), t("bb_notifications")], title=t("c20_x_seq_title"),
             subtitle=t("c20_x_seq_sub"), width=12.5, kinds=["plum", "primary", "primary", "primary"])
s.call(0, 1, t("c20_x_void"))
s.reply(1, 0, t("c20_x_voided"))
s.call(0, 2, t("c20_x_pay"))
s.fail(2, t("c20_x_denied"))
s.reply(2, 0, t("c20_x_denied"))
s.call(0, 1, t("c20_x_restore"), color=RED)
s.send(0, 3, t("c20_x_human"))
s.work(0, t("c20_x_state"), kind="plum")
s.show()

# %%
for links, key in ((c20.choreography_links, "c20_l_chor"), (c20.orchestration_links, "c20_l_orch")):
    print(t("c20_x_link_print", name=t(key), n=len(links(5, True))))

# %% [markdown]
# **Solution.** **Orchestration.** One possible decision, in the short format of chapter 21:
#
# > **Context.** Five steps, one of which fails regularly and needs the customer's answer for days. Support must be able to answer "where is my refund?".
# >
# > **Decision.** A Refunds service drives the workflow and keeps its state. It announces the final result with an event, `refund_completed`, to which Settlement and Reporting subscribe.
# >
# > **Consequences.** The state can be queried, the undo is written in a single place. In return, there is one more service to maintain, which knows all the others; it must be redundant.
#
# **Check.** The count of the links gives a *tie* (14 and 14): it is not enough to decide. What decides is the wait of several days and the question from support, two needs for **state**. Notice that the
# solution is **mixed**: orchestration for the core, an event for the consequences.
#
# > **Key takeaway.** A figure informs a decision, it does not make it. And the two patterns live together very well in the same workflow.
#
# **Back to lectures** [1](20_lecture_1_reuse_and_communication.ipynb) and [2](20_lecture_2_cqrs_and_broker_domain.ipynb).
