# %% [markdown]
# # Chapter 18 - Lecture 3: sagas, quanta and choosing the style
#
# [Version française](../../fr/18_microservices/18_lecture_3_sagas_quanta_and_choice.ipynb)
#
# A purchase touches three services and three databases. [Lecture 2](18_lecture_2_communication_and_resilience.ipynb) showed how
# they talk to each other. What happens when the second one says no, after the first one said yes? This lecture answers with code,
# then asks the awkward question: *are our microservices really independent?* It ends with the choice: who is this style for?
#
# Outline:
# 1. A transaction does not cross services
# 2. The saga: undoing instead of rolling back
# 3. Experiment: what remains when everything breaks
# 4. A single quantum: the distributed monolith
# 5. Governance: reading the real coupling
# 6. Teams, cloud and data
# 7. Style scorecard, choice and perspectives
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 18. The text, figures, data and
# simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch18_microservices as c18
from archkit import styles
from archkit.backbeat import MODULES
from archkit.diagrams import Diagram, Sequence
from archkit.plotting import set_style, title, GREEN, AMBER, RED, INK, BG, SEQ
set_style()

# %% [markdown]
# ## 1. A transaction does not cross services
#
# With a single database, a purchase is **atomic**: holding the seat, charging the card and creating the ticket succeed together or
# fail together. The database takes care of it, one does not even think about it.
#
# With one database per service, this safety net disappears. Protocols exist to commit in two phases across several databases, but
# they lock data while everybody waits for everybody: exactly the coupling we wanted to avoid. The book therefore gives blunt advice:
# if you need a transaction between two services, **do not do it, review the boundary**. A service that is too fine is almost always
# the real cause.
#
# Legitimate exceptions remain. Seating must withstand 6,000 requests per second in an in-memory grid (chapter 16); Payments lives in
# an isolated security zone. They cannot be joined. A **saga** is then needed.
#
# ## 2. The saga: undoing instead of rolling back
#
# A **saga** is a sequence of local transactions. Each step is committed at once in its own database. To each one corresponds a
# **compensation**, which undoes it. If a step fails, the compensations of the previous steps are run, **in reverse order**.
#
# > **Intuition.** You are organising a trip: hotel booked, train paid, then the concert is sold out. You cannot go back in time. You get
# > a refund for the train, then you cancel the hotel. The hotelier saw a booking, then a cancellation: it is not as if nothing had
# > happened.

# %%
actors = [t("c18_sg_saga"), t("bb_seating"), t("bb_payments"), t("bb_tickets")]
s = Sequence(actors, title=t("c18_sg_title"), subtitle=t("c18_sg_sub"), width=12,
             kinds=["accent", "primary", "primary", "primary"])
s.call(0, 1, t("c18_sg_hold")).reply(1, 0, t("c18_sg_ok"))
s.call(0, 2, t("c18_sg_pay")).reply(2, 0, t("c18_sg_ok"))
s.call(0, 3, t("c18_sg_issue")).fail(3, t("c18_sg_fail"))
s.gap(t("c18_sg_gap"))
s.call(0, 2, t("c18_sg_refund"), color=RED).reply(2, 0, t("c18_sg_ok"))
s.call(0, 1, t("c18_sg_release"), color=RED).reply(1, 0, t("c18_sg_ok"))
s.show()

# %% [markdown]
# The mechanism fits in a few lines. Here is the heart of the `Saga` class of the module:
#
# ```python
# def run(self):
#     done = []
#     for step in self.steps:
#         try:
#             step.action()
#         except StepFailed:
#             return self._compensate(done)     # undo the previous steps, last one first
#         done.append(step)
#     return "completed"
# ```
#
# Let us run it three times: without failure, with a refused payment, with a ticket that cannot be issued.

# %%
for failing in (None, "payment", "ticket"):
    status, journal, state = c18.demo_saga(failing)
    print(t(f"c18_st_{status}"))
    for step, what in journal:
        print(t("c18_j_row", step=t(f"c18_step_{step}"), what=t(f"c18_j_{what}")))

# %% [markdown]
# A saga is **not** a transaction. It regains atomicity (all or nothing, in the end), but it loses **isolation**: in the meantime,
# others see the intermediate states. For two seconds, C12 looks taken, and another customer may have given up. These states are made
# visible and honest: a seat is "pending", not "sold".
#
# And some actions cannot be undone: an e-mail that was sent, a ticket that was printed. They are placed **at the end**, when nothing
# can fail any more.
#
# ## 3. Experiment: what remains when everything breaks
#
# In production, compensations fail too, and the process that coordinates can stop in the middle. Let us simulate 20,000 purchases with
# invented failure rates, deliberately high: seat 5%, payment 4%, ticket 1%; a compensation fails in 3% of cases; the coordinator stops
# before a step 2 times in 1,000.

# %%
variants = ["none", "saga", "durable"]
results = {v: c18.purchase_outcomes(v, 20_000, np.random.default_rng(1)) for v in variants}
fig, ax = plt.subplots(figsize=(9.5, 3.3))
broken = [results[v]["broken"] for v in variants]
ax.barh(range(3), broken, color=[RED, AMBER, GREEN], height=0.55)
for i, n in enumerate(broken):
    ax.text(n + 12, i, fmt(n, 0), va="center", fontsize=11, color=INK)
ax.set_yticks(range(3), [t(f"c18_res_{v}") for v in variants], fontsize=10)
ax.invert_yaxis()
ax.set_xlim(0, 1200)
ax.grid(False)
ax.set_xticks([])
ax.spines["bottom"].set_visible(False)
title(ax, t("c18_res_title"), t("c18_res_sub"))
fig.tight_layout()
plt.show()
for v in variants:
    counts = {k: fmt(n, 0) for k, n in results[v].items()}
    print(t("c18_res_row", name=t(f"c18_res_{v}").replace("\n", " "), **counts))

# %% [markdown]
# **Reading the figure.** "Inconsistent" means: a held seat that nobody bought, or money taken without a ticket.
#
# - Without compensation, about one purchase in twenty leaves damage.
# - With a compensation tried only once, 117 remain: six per thousand. That is few and it is too many, since each of them is a customer
#   charged without a ticket or a seat lost for sale.
# - With repeated tries and a **durable journal** (the coordinator writes down each step before doing it, and resumes the work after a
#   restart), none remain.
#
# This zero is partly an assumption: the simulation considers that every restart after a stop succeeds. The last case therefore
# assumes that the journal survives and that each action is **idempotent**, since resuming may repeat it. Each request is
# therefore identified ("charge no. 812-C12") so that a duplicate is ignored.
#
# Look also at what did **not** change: the number of purchases sold. A saga does not make the system more reliable, it makes its failures
# **clean**.
#
# | | Local transaction | Orchestrated saga | Choreographed saga |
# |---|---|---|---|
# | All or nothing | guaranteed by the database | eventually, through compensation | eventually, through compensation |
# | Isolation | yes | no | no |
# | Code to write | none | one compensation per step, a journal | one compensation per step, failure events |
# | Understanding an incident | easy | read the journal | piece the puzzle together |
# | Choose it if | the data is in a single service | a few steps, frequent errors | few steps, heavy load |
#
# Richards, Ford and their co-authors describe eight variants of sagas in "Software Architecture: The Hard Parts". One piece of advice is
# enough here: a few sagas in a system is normal. If **most** workflows need one, microservices are not the right style.
#
# ## 4. A single quantum: the distributed monolith
#
# The **quantum** (chapter 7) is the smallest set that can be deployed on its own and that renders a complete service. Two services are in
# the same quantum if one cannot work without the other: they call each other synchronously, or share a database or a front end. The number
# of quanta measures **real** independence.

# %%
fig, axes = plt.subplots(2, 2, figsize=(13, 9.4))
for ax, name in zip(axes.flat, ("events", "chain", "one_ui", "one_db")):
    c18.draw_topology(name, ax)
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** Six services in all four cases, and yet 6, 4, 1 and 1 quanta.
#
# - **Front end that calls everything**: if the screen waits for each service synchronously, it shares their fate. The services can be
#   released separately, but one availability requirement weighs on all of them. This is the starting point of many systems, and it is
#   acceptable if one is aware of it.
# - **Shared database**: the worst case. One can neither release, nor change, nor scale separately.
#
# A system with twenty services and a single quantum is a **distributed monolith**: the slowness and failures of the network, without the
# autonomy. A real modular monolith (chapter 11) is better.
#
# ## 5. Governance: reading the real coupling
#
# The diagram on the wall says what was wanted. The logs say what is. Each service (or its sidecar) records whom it calls; a **fitness
# function** reads these logs every night and looks for three diseases: cycles, synchronous chains of more than two hops, services that call
# too many others.

# %%
c18.draw_call_graph()
for kind, names in c18.coupling_report(c18.CALL_LOG):
    places = [" + ".join(t("bb_" + n) for n in name.split("/")) for name in names]
    print(t(f"c18_p_{kind}", names=" -> ".join(places)))

# %% [markdown]
# The function found two problems:
#
# - a **cycle** between Pricing and Catalogue: 900 calls a day in the wrong direction, probably a shortcut added one evening. These two
#   services can no longer live without each other;
# - a **chain** of three hops that starts from Reporting. A report can wait: it has no reason to call Orders synchronously in the middle of
#   an opening.
#
# Static coupling is watched too: list of common libraries (*software bill of materials*), shared contracts. A last clue needs no particular
# tool, only the release calendar.

# %%
log = c18.release_log(250, np.random.default_rng(3))
together = 100 * c18.released_together(log)
order = [MODULES.index(m) for group in c18.RELEASE_GROUPS for m in group]
names = [t("bb_" + MODULES[i]) for i in order]
m = together[np.ix_(order, order)]
fig, ax = plt.subplots(figsize=(8.6, 5.6))
ax.imshow(m, cmap=SEQ, vmin=0, vmax=110, aspect="auto")
for i in range(9):
    for j in range(9):
        if i != j:
            ax.text(j, i, fmt(m[i, j], 0), ha="center", va="center", fontsize=9.5, color=BG if m[i, j] > 55 else INK)
for start, size in ((0, 3), (7, 2)):
    ax.add_patch(plt.Rectangle((start - 0.5, start - 0.5), size, size, fc="none", ec=RED, lw=2.5, clip_on=False))
ax.set_xticks(range(9), names, rotation=30, ha="right")
ax.set_yticks(range(9), names)
ax.tick_params(length=0)
ax.grid(False)
ax.spines[:].set_visible(False)
title(ax, t("c18_rel_title"), t("c18_rel_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** The figures from 14 to 38% are coincidences: with frequent releases, two services sometimes come out on the same
# day. The red frames are not coincidences. Orders, Payments and Tickets are released together in 68 to 80% of cases; Settlement and
# Reporting, in 7 cases out of 10. These are **two services disguised as five**. The right reaction is not to lecture the teams, it is to
# merge or to move the boundary.
#
# *(These releases are simulated, and the groups were hidden there on purpose. In real life, one discovers them.)*
#
# ## 6. Teams, cloud and data
#
# Conway's law says that a system resembles the organisation that builds it. Microservices are partitioned **by domain**; they need teams by
# domain. Take a real request: adding wheelchair-accessible seats.

# %%
fig, axes = plt.subplots(1, 2, figsize=(12.8, 5.0))
rows, cols = ["ui", "code", "db"], ["catalogue", "seating", "orders"]
for ax, variant in zip(axes, ("tech", "dom")):
    d = Diagram(7.6, 5.2, title=t(f"c18_tm_{variant}"), subtitle=t(f"c18_tm_{variant}_sub"), ax=ax)
    kinds = ("blue", "primary", "plum") if variant == "tech" else ("primary", "accent", "teal")
    for i in range(3):
        if variant == "tech":
            name = t(f"c18_tm_{('ui', 'back', 'db')[i]}")
            d.zone(3.8, 4.35 - 1.65 * i, 7.4, 1.5, name, kind=kinds[i], ls="-")
        else:
            d.zone(1.35 + 2.45 * i, 2.7, 2.3, 4.8, t("c18_tm_team", name=t("bb_" + cols[i])), kind=kinds[i], ls="-",
                   fontsize=8.5)
    for i, row in enumerate(rows):
        for j, col in enumerate(cols):
            hit = col == "seating"
            text = t(f"c18_l_{row}") if variant == "dom" else t(f"c18_l_{row}") + "\n" + t("bb_" + col)
            y = 4.12 - 1.65 * i if variant == "tech" else 3.95 - 1.5 * i
            d.box(1.35 + 2.45 * j, y, text, w=1.9, h=0.8, kind="danger" if hit else "ghost", fontsize=9.5, bold=hit)
    d.check()
fig.tight_layout()
plt.show()

# %% [markdown]
# In red, what the request modifies. On the left, three teams must coordinate for a single idea. On the right, one team decides, codes and
# releases. Let us go back to the four team types of chapter 9:
#
# - **stream-aligned**: the ideal case, one team owns a few services of a same domain;
# - **platform**: indispensable, it provides deployment, sidecars, monitoring;
# - **enabling**: it helps the others adopt contract tests or events;
# - **complicated-subsystem**: for instance, the seating algorithm.
#
# **Cloud.** Containers on demand, managed databases, pay per use: the style and the cloud grew up together. What about **serverless**? A
# function started for each request is also a small autonomous piece. For Richards and Ford, it is a **way of deploying** microservices, not a
# separate style. It suits rare and irregular work (generating a ticket as a PDF), less so constant traffic or an immediate answer, because
# of the wake-up time.
#
# **Data.** This is the only style that **forces** the database to be split. Neither a single database, nor one per large domain shared by
# dozens of services. A consequence that is often forgotten: the reports that cross everything no longer have a database to query. A dedicated
# copy must be built for them, fed by events.
#
# ## 7. Style scorecard, choice and perspectives

# %%
styles.scorecard("microservices", compare="service_based")

# %% [markdown]
# **Reading the scorecard.** The blue circle shows where Backbeat stands (domain services and a shared database).
#
# - **Maintainability, testability, deployability, evolvability: 5.** A single cause: each piece is small and isolated. Little code is tested
#   at a time, a service is released without telling the others.
# - **Fault tolerance: 5.** One service falls, the others live, *provided* they are not waiting for it (lecture 2).
# - **Scalability 5, elasticity 4.** Instances are added where they are needed, and only there.
# - **Responsiveness: 2.** Network, security, scattered data.
# - **Simplicity: 1, cost: 5.** The system is the sum of the services **and** of everything that links them.
# - **Quanta: 1 or more**, and in practice the largest possible number of all styles, if section 4 is avoided.
#
# These ratings hold for **well-made** microservices. A distributed monolith keeps the 1 in simplicity and loses the 5s.

# %%
styles.heatmap(["modular_monolith", "service_based", "event_driven", "microservices"], highlight="microservices",
               main=t("c18_heat_title"))

# %% [markdown]
# | Good sign | Bad sign |
# |---|---|
# | clear domains, which share little data | workflows full of transactions between domains |
# | several dozen developers getting in each other's way | one or two teams |
# | very different needs in different parts (peak, security) | the whole system has the same needs |
# | deployment and monitoring already automated | manual releases, once a month |
# | releasing several times a day matters to the company | responsiveness matters more than evolution |
#
# An example that fits perfectly, inspired by the book: monitoring a hospital patient. Pulse, blood pressure and oxygen are independent
# measures, with their own data; if one falls, the others **must** go on. Conversely, a purchase at Backbeat is a tight sequence: seat, price,
# payment, ticket.
#
# **Alternatives.** The **modular monolith** gives the boundaries without the network. The **service-based** style offers most of the autonomy
# with four to twelve large services and local transactions. **Events** decouple what follows the purchase. One can also extract just **one**
# microservice, the one that really needs it.
#
# **Perspectives.** The swing of the pendulum is real: after the enthusiasm, some teams join their over-fine services back together. The lesson
# is not "microservices are dead", but "size must be justified". The opposite path, gradually extracting services from a tidy monolith, is often
# the safest one (the *strangler fig* described by Martin Fowler). In all cases, the investment in boundaries is never lost.
#
# And Backbeat? Sixty developers and violent peaks argue for. A very transactional core business and releases that are still grouped argue
# against. [Chapter 19](../19_choosing_a_style/README.md) will decide, with all the styles on the table.
#
# > **Key takeaway.**
# > - A transaction that crosses services is first of all the sign of a bad boundary.
# > - When it is unavoidable, a saga undoes what was done. It needs repeatable compensations, a durable journal and idempotent actions.
# > - Count the quanta, not the services. A common database or a synchronous call is enough to glue two services back together.
# > - This style buys autonomy with complexity. It only pays off if autonomy is really lacking.
#
# **Next:** [exercises](18_exercises.ipynb), then [chapter 19, choosing a style](../19_choosing_a_style/README.md).
