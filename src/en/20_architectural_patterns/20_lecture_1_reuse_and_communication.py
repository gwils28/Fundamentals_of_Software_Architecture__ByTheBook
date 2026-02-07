# %% [markdown]
# # Chapter 20 - Lecture 1: reuse and communication
#
# [Version française](../../fr/20_architectural_patterns/20_lecture_1_reuse_and_communication.ipynb)
#
# Chapters 10 to 18 described **styles**: the overall shape of a system. Chapter 19 showed how to choose. But once the style is
# chosen, more precise problems keep coming back. How can monitoring be shared without tying the services together? Who directs a
# workflow of several steps? Known answers exist, with their trade-offs: they are the **architectural patterns**.
#
# Outline:
# 1. Style, pattern, solution... and "best practice"
# 2. Separating the business from operations
# 3. Hexagonal architecture (ports and adapters)
# 4. The sidecar and the service mesh
# 5. Orchestration or choreography
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 20. The text, figures, data and
# simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import sqlite3
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch20_patterns as c20
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, GREEN, BLUE, RED, PLUM, LIGHT
set_style()

# %% [markdown]
# ## 1. Style, pattern, solution... and "best practice"
#
# Backbeat has a problem: during the opening of a festival, thousands of curious people browse the pages, and sales slow down. A developer
# suggests: "Let us install such and such a cache!" It may be a good tool. But it answers a question that nobody has stated yet.

# %%
d = Diagram(13.2, 4.6, title=t("c20_lad_title"), subtitle=t("c20_lad_sub"))
previous = None
for i, kind in enumerate(("danger", "plum", "primary", "accent")):
    x = 1.65 + 3.3 * i
    box = d.box(x, 3.7, t(f"c20_lad_{i}"), w=2.3, h=0.8, kind=kind, bold=True, fontsize=11.5)
    d.text(x, 2.6, t(f"c20_lad_q{i}"), fontsize=9.5)
    d.box(x, 1.1, t(f"c20_lad_e{i}"), w=2.75, h=0.95, kind="ghost", fontsize=9)
    if previous:
        d.arrow(previous, box)
    previous = box
d.show()

# %% [markdown]
# - A **style** names an overall shape: topology, deployment, communication, data.
# - A **pattern** is a solution to a problem *in a context*. The idea comes from the design patterns of code, extended to the scale of the
#   system.
# - A **solution** (product, library, service) implements one or more patterns, more or less faithfully.
#
# The order matters. Whoever starts with the tool inherits its trade-offs without having chosen them.
#
# > **What about "best practices"?** The phrase suggests that there is an answer to be applied with eyes closed. A pattern says exactly the
# > opposite: "in *this* context, here is what you gain and what you lose". It is the first law of chapter 1.
#
# ## 2. Separating the business from operations
#
# In a distributed architecture, we often hear: "better to duplicate than to couple". Seating and Settlement each have their own idea of what a
# "venue" is, and that is fine: each evolves freely.
#
# But let us apply this principle to monitoring. Each team writes its own, with its formats and its omissions. At three in the morning, nobody can
# follow an order from one service to the next. Some things **benefit** from being shared: logs, authentication, retries, circuit breakers.

# %%
d = Diagram(12.6, 5.4, title=t("c20_orth_title"), subtitle=t("c20_orth_sub"))
for i, name in enumerate(("orders", "seating", "tickets", "settlement")):
    x = 4.7 + 2.2 * i
    d.box(x, 2.6, "", w=1.7, h=4.8, kind="primary")
    d.text(x, 4.6, t("bb_" + name), fontsize=10.5, color="#1B390E", fontweight="bold")
for i in range(3):
    y = 3.4 - 1.15 * i
    d.box(6.3, y, "", w=12.3, h=0.7, kind="accent", overlap=True)
    d.text(1.75, y, t(f"c20_op_{i}"), fontsize=9.5, color="#5C330A", fontweight="bold")
d.show()

# %% [markdown]
# The two concerns are **orthogonal**: they have independent goals, but must cross to form a complete system. The book speaks of **orthogonal
# coupling**. The whole art lies in choosing *where* they cross, so that they tangle as little as possible. The next two patterns place this
# crossing in two different spots.
#
# ## 3. Hexagonal architecture (ports and adapters)
#
# Proposed by Alistair Cockburn, it places the business rules in the centre. The business declares what it needs in the form of **ports**: "I need
# someone who can find an order". **Adapters** implement them: an SQL table in production, a simple dictionary in the tests. The hexagon has no
# special meaning: it leaves room to draw. The other name of the pattern, *ports and adapters*, says better what it is.

# %%
c20.draw_hexagon()

# %% [markdown]
# Take refunds: everything is given back two weeks before the concert, half until two days before, nothing afterwards. The `RefundDesk` class
# contains only this rule. Let us plug it into two different adapters.

# %%
for name, store in (("MemoryOrders", c20.MemoryOrders()), ("SqlOrders", c20.SqlOrders())):
    store.add("BB-2048", price=64.0)
    payments = c20.RecordingPayments()
    desk = c20.RefundDesk(store, payments)
    print(t("c20_hex_run", name=name, amount=fmt(desk.refund("BB-2048", days_before=5), 2)), payments.sent)

# %% [markdown]
# Same rule, same result, and not one line of the business has changed. It can be tested in a few microseconds, without a database or a bank. This is
# the great contribution of the pattern.
#
# **Its limit, stressed by the book.** The hexagon treats the database as one adapter among others, to be unplugged at will. Is that true? The business
# evolves: we now sell cancellation insurance.

# %%
new_order = {"price": 64.0, "insured": True}
memory, table = c20.MemoryOrders(), c20.SqlOrders()
memory.add("BB-3000", **new_order)
try:
    table.add("BB-3000", **new_order)
except sqlite3.OperationalError as error:
    print(t("c20_hex_old", error=error))

# %% [markdown]
# The dictionary accepts anything; the table refuses. **The data schema is part of the business**: it changes with it, and the existing data must be
# migrated. Eric Evans, in *Domain-Driven Design*, put this idea back in the centre, and microservices made it a rule: each service owns its database
# (chapter 18).
#
# So when someone says "hexagonal", ask what they mean: "the business does not depend on the techniques" (excellent advice), or "the database is a
# detail" (dangerous).
#
# | | Ports and adapters |
# |---|---|
# | We gain | a business that can be tested alone, replaceable techniques |
# | We pay | extra interfaces and conversions |
# | Choose it if | the business rules are rich and lasting |
# | Avoid it if | the service only reads and writes records |
#
# ## 4. The sidecar and the service mesh
#
# The hexagon separates the concerns **in the code** of each service. The **sidecar** separates them **at deployment**: next to each service runs a small
# program, always the same, through which all the calls go. It carries the retries, the encryption, the metrics. When all the sidecars are connected
# to a shared **control plane**, we get a **service mesh**.

# %%
d = Diagram(12.6, 5.0, title=t("c20_mesh_title"), subtitle=t("c20_mesh_sub"))
control = d.box(6.3, 0.5, t("c20_control"), w=11.4, h=0.7, kind="plum", bold=True)
cars = []
for i, name in enumerate(("orders", "payments", "tickets")):
    x = 2.0 + 4.2 * i
    d.zone(x, 3.35, 3.2, 3.0)
    service = d.box(x, 4.2, t("bb_" + name), w=2.2, kind="primary")
    car = d.box(x, 2.65, t("c20_sidecar"), w=2.2, h=0.65, kind="accent")
    d.arrow(service, car, style="<|-|>")
    d.arrow((x, control.top[1]), car, style="<|-|>", ls="--", color=PLUM)
    cars.append(car)
d.arrow(cars[0], cars[1])
d.arrow(cars[1], cars[2])
d.show()

# %% [markdown]
# The business services no longer talk to each other directly: only the sidecars do. The platform team changes a rule in the control plane, and it applies
# everywhere.
#
# Let us see the benefit on a case. The bank fails now and then (5% of the calls), and goes down completely for 100 seconds. Our `Sidecar`, written by hand, adds
# two retries and a **circuit breaker**: after five failures in a row, it stops calling for ten seconds.

# %%
bins = np.arange(0, 301, 5)
fig, ax = plt.subplots(figsize=(9.5, 4.3))
for mode, key, color in (("retry", "c20_retry", RED), ("bare", "c20_bare", BLUE), ("sidecar", "c20_breaker", GREEN)):
    attempts, ok = c20.bank_outage(mode, np.random.default_rng(1))
    ax.stairs(np.histogram(attempts, bins)[0] / 5, bins, color=color, lw=2, label=t(key), baseline=None)
    print(t("c20_storm_print", name=t(key), ok=fmt(ok, 1, pct=True), n=((attempts >= 100) & (attempts < 200)).sum()))
ax.axvspan(100, 200, color=LIGHT, zorder=0)
ax.set_ylim(-2, 92)
ax.set_xlabel(t("c20_seconds"))
ax.set_ylabel(t("c20_calls_s"))
ax.legend(loc="upper left")
title(ax, t("c20_storm_title"), t("c20_storm_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** Outside the outage, retries raise the success rate from about 95% to almost 100%. But during the outage they triple the calls: we keep hitting a
# service that is already down, and prevent it from getting up again. The circuit breaker keeps the advantage and removes the drawback: about fifteen
# probing calls instead of six thousand.
#
# This rule is subtle, and it is easy to see what would happen if each team wrote it in its own way. Hence the interest of having it **only once**. One question
# remains: why not a simple shared library? Let us simulate the upgrades of 24 services owned by 8 teams.

# %%
days = np.arange(0, 360)
fig, ax = plt.subplots(figsize=(9.5, 4))
for mode, key, color in (("mesh", "c20_mesh", GREEN), ("library", "c20_library", BLUE)):
    ax.plot(days, c20.up_to_date_share(mode, days, np.random.default_rng(2)), color=color, label=t(key))
ax.set_ylim(-0.03, 1.32)
ax.set_yticks([0, 0.25, 0.5, 0.75, 1])
ax.set_xlabel(t("c20_days"))
ax.set_ylabel(t("c20_share"))
ax.legend(loc="upper left", ncol=2)
title(ax, t("c20_drift_title"), t("c20_drift_sub"))
fig.tight_layout()
plt.show()
gigabytes, extra = c20.sidecar_cost()
print(t("c20_cost_print", gb=fmt(gigabytes, 1), ms=fmt(extra, 0)))

# %% [markdown]
# **Reading.** With a library, each team upgrades when it finds the time (30 days on average, an assumption). On average, barely more than half of the services are up to
# date. With sidecars, the platform team replaces them in five days, without asking the teams to redeploy their code.
#
# The price is real, and the last line puts a figure on it with our assumptions (4 instances of each service, 60 MB per sidecar, 1 ms per crossing): several gigabytes of memory to sell nothing more, and
# 8 ms added to a request that goes through four calls.
#
# | Sidecar and mesh | |
# |---|---|
# | We gain | a shared but isolated coupling, consistent rules, clear ownership (team, platform, or both) |
# | We pay | one sidecar per technical platform, memory, latency, a component that may grow without end |
# | Risk | if each team adapts its sidecar, drift comes back through the window |
# | Too much for | a monolith, or a handful of services: a library is enough |
#
# **Hexagon or mesh?** The *problem* is the same: separating the business from operations. The hexagon fits everywhere, including inside a monolith. The mesh fits
# distributed architectures. Both can very well be used together: one for the business rules, the other for the network.
#
# **Perspectives.** The cost of the sidecar leads to variants where a single proxy serves a whole machine, or where part of the work moves down into the kernel of the
# system. The pattern stays the same, the implementation changes: this is why the two must be distinguished.
#
# ## 5. Orchestration or choreography
#
# Chapter 15 compared mediator and choreography in the world of events. Chapter 18 meets the same question between microservices. It is **the same pattern**,
# under two names. Here is the same workflow in both versions: the four services and the work done are identical.

# %%
fig, axes = plt.subplots(1, 2, figsize=(13.5, 4.4))
names = ("seating", "payments", "tickets", "notifications")
d = Diagram(8, 4.6, title=t("c20_orch"), ax=axes[0])
boss = d.box(4, 3.7, t("c20_orchestrator"), w=2.4, kind="plum", bold=True)
for i, name in enumerate(names):
    box = d.box(1.05 + 1.97 * i, 1.2, t("bb_" + name), w=1.75, kind="primary")
    d.arrow((3.1 + 0.6 * i, 3.3), box, style="<|-|>", dst="top")
d.check()
d = Diagram(8, 4.6, title=t("c20_chor"), ax=axes[1])
previous = None
for i, name in enumerate(names):
    box = d.box(1.05 + 1.97 * i, 3.9 - 0.95 * i, t("bb_" + name), w=1.75, h=0.7, kind="primary")
    if previous:
        d.arrow(previous, box, ls="--", src="bottom", dst="left")
    previous = box
d.check()
fig.tight_layout()
plt.show()

# %% [markdown]
# On the right, one component is missing: the orchestrator. Where did the knowledge of the workflow go? It has not disappeared. It is **distributed**: each
# service knows which event it reacts to.
#
# As long as all goes well, this is light. But if issuing the ticket fails, the customer must be refunded and the seat released. In a choreography, each service must then
# listen to the failures of **all** those that follow it. Let us count the links to know, with and without undo.

# %%
steps = np.arange(2, 10)
fig, ax = plt.subplots(figsize=(9, 4.6))
for links, name, color in ((c20.choreography_links, "c20_l_chor", GREEN), (c20.orchestration_links, "c20_l_orch", PLUM)):
    ax.plot(steps, [len(links(n, False)) for n in steps], color=color, ls="--", marker="o", label=t(name))
    ax.plot(steps, [len(links(n, True)) for n in steps], color=color, marker="o", label=t("c20_undo", name=t(name)))
ax.set_ylim(0, 46)
ax.set_xlabel(t("c20_steps"))
ax.set_ylabel(t("c20_links"))
ax.legend(loc="upper left", handlelength=3.6)
title(ax, t("c20_links_title"), t("c20_links_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** Without undo (dashed), choreography is always lighter. With undo (solid lines), the links grow like the *square* of the number of steps. At five steps, a tie
# (14 links); at six, orchestration wins (17 against 20), and the gap widens.
#
# This count assumes that each step must undo its work. If only one or two must, choreography keeps the advantage longer. **The criterion is therefore not the number of
# steps, but the complexity of the error cases.**
#
# | | Orchestration | Choreography |
# |---|---|---|
# | View of the workflow | **centralised** | distributed, to be reconstructed |
# | Errors and recovery | **one owner** | each service must know more |
# | State of the workflow | **can be queried** | nowhere |
# | Responsiveness, scalability | compulsory crossing point | **more parallelism** |
# | Fault tolerance | orchestrator to be made redundant | **no single point** |
# | Coupling | the orchestrator knows all the services | **loose** |
#
# No column wins everywhere, and the choice is made **workflow by workflow**. For a sale at Backbeat: orchestration for seat, payment and ticket; choreography for everything
# that follows.
#
# > **Key takeaway.** A pattern is a *situated* answer: a problem, a context, a trade-off. Separating business and operations is done in the code (hexagon) or at deployment
# > (sidecar). A workflow is directed from the centre (orchestration) or by reactions (choreography). Recognise the pattern first, choose the tool afterwards.
#
# **Next:** [lecture 2, CQRS and brokers](20_lecture_2_cqrs_and_broker_domain.ipynb).
