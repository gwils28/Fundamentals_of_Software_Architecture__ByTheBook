# %% [markdown]
# # Chapter 18 - Lecture 2: communicating without falling together
#
# [Version française](../../fr/18_microservices/18_lecture_2_communication_and_resilience.ipynb)
#
# [Lecture 1](18_lecture_1_boundaries_and_data.ipynb) cut the system. The pieces must now work together. Every function
# call turned into a network call is slower, and can fail. This lecture measures that price, then shows the tools that
# prevent a small failure from taking everything down.
#
# Outline:
# 1. The API layer: a switchboard, not a brain
# 2. Sidecar and service mesh: sharing the plumbing, not the business
# 3. The front ends
# 4. The price of a hop
# 5. Experiment: the secondary service that stops sales
# 6. Synchronous or asynchronous, choreography or orchestration
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 18. The text, figures,
# data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch18_microservices as c18
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, finish, GREEN, BLUE, AMBER, RED, INK2, BG, SECONDARY
from archkit.sim import downtime_minutes
set_style()

# %% [markdown]
# ## 1. The API layer: a switchboard, not a brain
#
# Between the user interfaces and the services there is almost always an **API layer** (*API gateway*). It offers a single
# address, checks identity, counts requests, and sends each one to the right service.
#
# It is tempting to add "just one little rule": if the customer is a subscriber, call Pricing before Orders. A year later,
# everybody has to modify the API layer to release anything. It has become an enterprise bus (chapter 17). The rule is
# therefore simple: **routing and security, yes; business, no**.
#
# ## 2. Sidecar and service mesh: sharing the plumbing, not the business
#
# "Duplicate rather than share" has an obvious limit. Twenty teams are not going to write twenty ways to record logs,
# encrypt exchanges or retry a call. The style therefore separates two kinds of reuse:
#
# - **business** reuse (a common `Concert` class): to be avoided;
# - **operational** reuse (logs, metrics, security): welcome.
#
# The **sidecar** carries this operational part. It is a small process deployed next to each service, like the sidecar of a
# motorbike. It sees every exchange go by.

# %%
fig, axes = plt.subplots(1, 2, figsize=(13.4, 4.9), gridspec_kw={"width_ratios": [5.6, 7.6]})
d = Diagram(5.8, 5.2, title=t("c18_side_title"), subtitle=t("c18_side_sub"), ax=axes[0])
d.zone(2.7, 2.6, 5.2, 3.9, t("bb_orders"), kind="primary", ls="-")
logic = d.box(1.4, 2.5, t("c18_side_logic"), w=2.1, h=1.5, kind="primary")
car = d.box(4.0, 2.5, t("c18_side_car"), w=2.0, h=2.3, kind="plum", fontsize=9.5)
d.arrow(logic, car, style="<|-|>")
d.arrow(car, (4.0, 0.15), t("c18_side_net"), style="<|-|>", src="bottom", text_offset=(0.62, -0.3))
d.check()
d = Diagram(8, 5.2, title=t("c18_mesh_title"), subtitle=t("c18_mesh_sub"), ax=axes[1])
plane = d.box(4, 4.5, t("c18_mesh_plane"), w=7.2, h=0.6, kind="plum", fontsize=9.5)
cars = []
for i, name in enumerate(("catalogue", "orders", "payments")):
    x = 1.4 + 2.6 * i
    d.zone(x, 1.8, 2.1, 2.3, kind="primary", ls="-")
    d.box(x, 1.2, t("bb_" + name), w=1.7, h=0.7, kind="primary")
    cars.append(d.box(x, 2.4, t("c18_side_short"), w=1.7, h=0.6, kind="plum", fontsize=9))
    d.arrow((x, 4.2), cars[-1], ls="--")
for a, b in zip(cars, cars[1:]):
    d.arrow(a, b, style="<|-|>")
d.check()
fig.tight_layout()
plt.show()

# %% [markdown]
# Connected to a **control plane** (Istio is a well-known product), the sidecars form a **service mesh**. The platform team
# changes one setting at the centre, for instance "encrypt all exchanges", and the twenty services apply it without modifying a
# line of business code. The mesh also helps with **service discovery**: finding where the instances of Payments are running
# right now.
#
# | Sharing the plumbing through... | Advantage | Drawback |
# |---|---|---|
# | nothing, everyone does their own | full autonomy | twenty levels of quality, endless upgrades |
# | a common library | simple, fast at run time | to be recompiled everywhere, tied to a language |
# | a sidecar and a mesh | central upgrade, any language | one more process per instance, a local hop, a complex tool to master |
#
# For five services, a library is enough. The mesh is justified by the number of services and the diversity of languages.
#
# ## 3. The front ends
#
# If the bounded context goes from the screen to the database, the user interface should be cut as well. In practice, two shapes
# exist.

# %%
fig, axes = plt.subplots(1, 2, figsize=(12.8, 4.9))
names = ["catalogue", "seating", "orders"]
for ax, variant in zip(axes, ("mono", "micro")):
    d = Diagram(7.6, 5.4, title=t(f"c18_front_{variant}"), subtitle=t(f"c18_front_{variant}_sub"), ax=ax)
    api = d.box(3.8, 2.6, t("c18_api_short"), w=7.0, h=0.5, kind="plum", fontsize=9.5)
    if variant == "mono":
        page = d.box(3.8, 4.4, t("c18_front_one"), w=7.0, h=0.9, kind="blue")
        d.arrow(page, api)
    else:
        d.zone(3.8, 4.4, 7.4, 1.7, t("c18_front_shell"), kind="ghost")
    for i, name in enumerate(names):
        x = 1.35 + 2.45 * i
        kind = ("primary", "accent", "teal")[i]
        service = d.box(x, 0.9, t("bb_" + name), w=2.0, h=0.8, kind=kind)
        d.arrow((x, 2.35), service)
        if variant == "micro":
            part = d.box(x, 4.2, t("c18_front_part") + "\n" + t("bb_" + name), w=2.0, h=0.9, kind=kind, fontsize=9.5)
            d.arrow(part, (x, 2.85))
    d.check()
fig.tight_layout()
plt.show()

# %% [markdown]
# One colour per team on the right. The **monolithic front end** gives a homogeneous screen and remains the common choice; but
# every new feature waits for the UI team. **Micro-frontends** make each team the master of its domain from end to end, at the
# price of a delicate assembly: diverging styles, heavier pages, versions to match. Keep them for organisations where the user
# interface really is the bottleneck.
#
# ## 4. The price of a hop
#
# A function call takes a few nanoseconds. A network call takes milliseconds: the network must be crossed, the data translated,
# the access rights checked. On top of that, each service queries **its** database. These three latencies (network, security,
# data) explain the responsiveness rating of the style: 2 out of 5.
#
# Take a request whose useful work lasts 60 ms on average, and spread this **same** work over $n$ services called in a row. Each
# hop adds 6 ms on average, with a much slower hop from time to time. And each service is available 99.9% of the time,
# independently of the others.

# %%
hops = np.arange(1, 13)
runs = [1000 * c18.split_latency(n, 100_000, np.random.default_rng(0)) for n in hops]
fig, axes = plt.subplots(1, 3, figsize=(13, 4))
for q, color, key in ((50, GREEN, "p50"), (99, BLUE, "p99")):
    y = [np.percentile(r, q) for r in runs]
    axes[0].plot(hops, y, color=color, marker="o")
    axes[0].text(7, y[6] + (28 if q == 99 else 14), t(f"c18_hop_{key}"), color=color, ha="center", fontsize=9.5)
axes[0].set_ylim(0, 300)
down = [downtime_minutes(0.999**n, days=30) for n in hops]
bars = axes[1].bar(hops, down, color=AMBER)
fan = np.array([1, 5, 10, 20, 50, 100])
axes[2].plot(fan, 100 * c18.slow_answer_probability(fan), color=RED, marker="o")
axes[2].set_ylim(0, 100)
for i, ax in enumerate(axes, 1):
    ax.set_xlabel(t("c18_hop_x3" if i == 3 else "c18_hop_x"))
    title(ax, t(f"c18_hop_t{i}"), t(f"c18_hop_s{i}"))
for n in (1, 5, 10):
    axes[1].text(n, down[n - 1] + 8, fmt(down[n - 1], 0), ha="center", fontsize=9.5, color=INK2)
    axes[2].annotate(fmt(100 * c18.slow_answer_probability(n * 10), 0), (n * 10, 100 * c18.slow_answer_probability(n * 10)),
                     xytext=(0, 8), textcoords="offset points", ha="center", fontsize=9.5, color=INK2)
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.**
#
# - **On the left**, going from 1 to 12 services doubles the median time (from 54 to 119 ms), without one more line of useful
#   work. The 99th percentile, that of unlucky customers, gains about a hundred milliseconds.
# - **In the centre**, a chain is available only if **all** its links are: $A = 0.999^n$. A single service is down 43 minutes a
#   month; ten in a row, 430 minutes, more than seven hours.
# - **On the right**, services could be called in parallel to save time. But the answer then waits for the slowest one. If each
#   service is slow once in a hundred times, a page that queries a hundred of them is slow in 63% of cases. Jeffrey Dean and Luiz
#   Barroso described this phenomenon in "The Tail at Scale".
#
# Our model assumes independent failures and hops without queues. Reality is often worse (an overload spreads) and sometimes
# better (parallel calls shorten the path).
#
# > **Key takeaway.** It is not the number of services that costs, it is the number of services **crossed synchronously by one
# > request**. With two hops at most, the style remains fast.
#
# ## 5. Experiment: the secondary service that stops sales
#
# The Orders service answers with 40 threads, that is, 40 requests at the same time. It receives two kinds of requests:
#
# - 100 **purchases** per second, which occupy a thread for 60 ms;
# - 60 **pages** per second, which also show recommendations ("you will like...") requested from another service: 40 ms as a rule.
#
# In total, 8 or 9 busy threads out of 40. All is well. At second 60, the recommendation service does not crash: it **slows down**,
# and answers in 4 seconds. Nobody dies of a missing recommendation. Let us look at the purchases, which have **no need at all**
# for that service. A customer gives up after waiting one second.

# %%
runs = {p: c18.outage(p, np.random.default_rng(4)) for p in c18.PROTECTIONS}
fig, axes = plt.subplots(1, 4, figsize=(13.4, 3.7), sharey=True)
for ax, (protection, run), color in zip(axes, runs.items(), (RED, AMBER, GREEN, GREEN)):
    x, y = run.success()
    ax.axvspan(*c18.OUTAGE, color=SECONDARY[100], zorder=0)
    ax.plot(x, 100 * y, color=color)
    ax.set_ylim(0, 105)
    ax.set_xlabel(t("c18_out_x"))
    ax.set_title(t(f"c18_out_{protection}"), fontsize=10.5)
    hit = run.purchase & (run.times >= c18.OUTAGE[0]) & (run.times < c18.OUTAGE[1])
    print(t("c18_out_row", name=t(f"c18_out_{protection}"), p=fmt(run.ok[hit].mean(), 0, pct=True)))
axes[0].set_ylabel(t("c18_out_y"))
finish(fig, t("c18_out_title"), t("c18_out_sub"))
plt.show()

# %% [markdown]
# **Reading the figure.** Without protection, more than four sales out of five fail because of a decorative service. The mechanism
# is arithmetic: $60 \times 4 = 240$ pages in progress at any time, for 40 threads. The pages occupy all the threads and the
# purchases queue behind them. This is a **cascading failure**; a slow service is more dangerous than a dead one, because it holds
# back those who wait for it.
#
# Three protections, from the simplest to the finest:
#
# - **Timeout**: never wait more than one second. It helps, without being enough here: $60 \times 1 = 60$ threads needed, there are
#   only 40. A timeout must be **calculated**. At 0.3 seconds, 18 threads are enough and all the purchases go through (try it with
#   `timeout=0.3`).
# - **Bulkhead**: 10 threads reserved for pages, 30 for purchases. As with the watertight bulkheads of a ship, one compartment
#   floods, the others float.
# - **Circuit breaker**: after too many failures, stop calling the sick service.

# %%
d = Diagram(12.8, 3.9, title=t("c18_cb_title"), subtitle=t("c18_cb_sub"))
closed = d.box(1.8, 1.3, t("c18_cb_closed"), w=2.8, h=1.2, kind="primary")
opened = d.box(7.0, 1.3, t("c18_cb_open"), w=2.6, h=1.2, kind="danger")
half = d.box(11.3, 1.3, t("c18_cb_half"), w=2.5, h=1.2, kind="accent")
d.arrow(closed, opened, t("c18_cb_fail"), text_offset=(0, 0.1))
d.arrow((8.3, 1.6), (10.05, 1.6), t("c18_cb_wait"))
d.arrow((10.05, 1.0), (8.3, 1.0), t("c18_cb_ko"), text_offset=(0, -0.45))
d.arrow(half, closed, t("c18_cb_ok"), src="top", dst="top", curve=0.22)
d.show()

# %% [markdown]
# While the breaker is open, Orders shows the page **without** recommendations. It is a degraded answer, but an immediate one. The
# sick service, for its part, stops taking blows and can recover. Every ten seconds, a trial call checks whether it is feeling
# better. In our simulation, the breaker opens about one second after the start of the incident, and closes six seconds after its
# end.
#
# | Protection | What it prevents | Its cost |
# |---|---|---|
# | Timeout | waiting forever | too short, it cuts valid answers; too long, it does not protect |
# | Bulkhead | one function starving the others | reserved threads that often sleep |
# | Circuit breaker | insisting with a sick service | one more state, thresholds to tune, a fallback answer to design |
# | Retry | passing errors | **worsens** an overload if it is not limited and spaced out |
#
# These protections have nothing to do with selling tickets: their natural place is the sidecar. Only the fallback answer is a
# business decision.
#
# ## 6. Synchronous or asynchronous, choreography or orchestration
#
# The book sums up communication between microservices with a rather heavy phrase, *protocol-aware heterogeneous
# interoperability*. Let us take it apart: each service knows **which protocol** to use to talk to the others, since there is no
# central bus (*protocol-aware*); each may be written in a **different technology** (*heterogeneous*); they **cooperate over the
# network** (*interoperability*).
#
# The question of the leader remains. A purchase requires holding a seat, charging, then issuing a ticket. Who plays the score?

# %%
fig, axes = plt.subplots(1, 3, figsize=(13.6, 3.6))
for ax, variant in zip(axes, ("choreo", "front", "orch")):
    d = Diagram(6.4, 3.8, title=t(f"c18_co_{variant}"), subtitle=t(f"c18_co_{variant}_sub"), ax=ax)
    top = d.box(3.2, 3.2, t("c18_co_purchase") if variant == "orch" else t("bb_orders"), w=2.6, h=0.9,
                kind="accent" if variant == "orch" else "primary", fontsize=9.5)
    steps = ["orders"] * (variant == "orch") + ["seating", "payments", "tickets"]
    gap = 6.4 / len(steps)
    boxes = [d.box(gap * (i + 0.5), 0.8, t("bb_" + name), w=1.45, h=0.8, kind="primary", fontsize=9)
             for i, name in enumerate(steps)]
    if variant == "choreo":
        d.arrow(top, boxes[0], ls="--", color=AMBER, src="left", dst="top", curve=0.25)
        for a, b in zip(boxes, boxes[1:]):
            d.arrow(a, b, ls="--", color=AMBER)
    else:
        for i, box in enumerate(boxes, 1):
            d.arrow(top, box, src="bottom", dst="top")
            d.text((3.2 + box.x) / 2, 1.97, str(i), fontweight="bold", color=INK2, bbox=dict(fc=BG, ec="none", pad=1.5))
    d.check()
fig.tight_layout()
plt.show()

# %% [markdown]
# - **Choreography**: like dancers who know their part, each service reacts to what the previous one does. Nobody leads, and nobody
#   sees the whole.
# - **Front controller**: the first service called directs the others. Handy, but Orders now has two jobs, and grows.
# - **Orchestration**: a small dedicated service runs the steps. Unlike the bus of chapter 17, it knows only **one** workflow.
#
# | | Choreography | Orchestration |
# |---|---|---|
# | Coupling | low | all tied to the orchestrator |
# | Adding a step at the end | no existing service changes | modify the orchestrator |
# | Knowing where purchase no. 5 stands | to be pieced together from the logs | ask the orchestrator |
# | Handling an error in the middle | hard: who tells whom? | natural: a single piece of logic |
# | Throughput | high | the orchestrator can become a bottleneck |
# | Good example at Backbeat | after the purchase: e-mail, statistics, settlement | the purchase itself: seat, payment, ticket |
#
# The practical criterion: **are there errors to handle between the steps?** Few steps and few errors, let them dance. Many branches
# and cancellations, appoint a conductor. A complex workflow is coupled by nature; the architect only chooses **where** to put that
# coupling.
#
# > **Key takeaway.**
# > - The plumbing is shared (sidecar, mesh), the business never is.
# > - Each synchronous hop adds waiting and failures. Count hops the way you count money.
# > - A slow service can kill a healthy one: timeout, bulkhead, circuit breaker.
# > - Choreography for independent reactions, orchestration for a workflow with errors.
#
# **Next:** [lecture 3, sagas, quanta and choosing the style](18_lecture_3_sagas_quanta_and_choice.ipynb).
