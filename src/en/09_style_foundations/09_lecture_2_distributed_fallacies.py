# %% [markdown]
# # Chapter 9 - Lecture 2: the illusions of distributed computing
#
# [Version française](../../fr/09_style_foundations/09_lecture_2_distributed_fallacies.ipynb)
#
# Styles fall into two families: those deployed as one block, and those spread over several machines. The second family
# promises a lot. It also relies on a network, and the network betrays. As early as 1994, L. Peter Deutsch and his
# colleagues at Sun Microsystems listed the false beliefs about it. We are going to put them to the test **one by one**,
# with a small experiment or a diagram for each.
#
# Outline:
# 1. Monolithic or distributed
# 2. The eight classic fallacies
# 3. Three more fallacies
# 4. When to distribute anyway
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 9. The text, figures,
# data and simulations of this notebook are original. All figures are invented, unless stated otherwise.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import networkx as nx
import matplotlib.pyplot as plt
from archkit import backbeat
from archkit import ch09_foundations as c9
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, suptitle, annotate_bars, GREEN, BLUE, AMBER, PLUM, RED, PRIMARY, SECONDARY, NEUTRAL
set_style()

# %% [markdown]
# ## 1. Monolithic or distributed
#
# An architecture is **monolithic** when all the code is deployed as a single unit, **distributed** when several units
# talk to each other over the network. The book sorts its styles this way:
#
# | Monolithic | Distributed |
# |---|---|
# | layered (ch. 10), modular monolith (11), pipeline (12), microkernel (13) | service-based (14), event-driven (15), space-based (16), SOA (17), microservices (18) |

# %%
fig, axes = plt.subplots(1, 2, figsize=(12.6, 4))
names = ["orders", "seating", "payments", "tickets"]
spots = [(1.8, 2.9), (4.9, 2.9), (1.8, 1.2), (4.9, 1.2)]
for ax, distributed in zip(axes, (False, True)):
    d = Diagram(6.7, 4, title=t("c9_dist" if distributed else "c9_mono"), ax=ax)
    if not distributed:
        d.zone(3.35, 2.05, 6.2, 3.2, kind="primary")
    boxes = {}
    for k, (x, y) in zip(names, spots):
        if distributed:
            d.zone(x, y, 2.5, 1.35, kind="blue")
        boxes[k] = d.box(x, y, t("bb_" + k), w=1.9, h=0.75, kind="blue" if distributed else "primary")
    for k in names[1:]:
        d.arrow(boxes["orders"], boxes[k], color=RED if distributed else None, lw=2.4 if distributed else 1.4)
    d.text(3.35, 0.18, t("c9_two_dist" if distributed else "c9_two_mono"), fontsize=9.5)
    d.check()
suptitle(fig, t("c9_two_title"))
fig.tight_layout()
plt.show()

# %% [markdown]
# Each red arrow used to be a function call. It is now a journey. Everything that follows is about these arrows.
#
# ## 2. The eight classic fallacies
#
# ### Fallacy 1: the network is reliable
#
# **Experiment.** Each remote call succeeds 99.9% of the time. That is excellent. But a request chains several of them,
# and **all** must succeed. Does a retry fix everything?

# %%
calls = np.arange(1, 41)
cases = [c9.pay_over_network(np.random.default_rng(1), retry=r, idempotent=i) for r, i in ((False, False), (True, False), (True, True))]
fig, axes = plt.subplots(1, 2, figsize=(12.4, 4.4))
axes[0].plot(calls, 100 * c9.success_rate(calls), color=RED)
axes[0].plot(calls, 100 * c9.success_rate(calls, retries=1), color=GREEN)
axes[0].text(29, 96.4, t("c9_rel_no"), color=RED, ha="right", fontsize=10)
axes[0].text(29, 99.6, t("c9_rel_yes"), color=GREEN, ha="right", fontsize=10)
axes[0].set_xlabel(t("c9_rel_x"))
axes[0].set_ylim(95.5, 100.2)
title(axes[0], t("c9_rel_l"), t("c9_rel_ls"))
x = np.arange(3)
never = axes[1].bar(x - 0.2, [c[0] for c in cases], 0.38, color=AMBER, label=t("c9_rel_never"))
twice = axes[1].bar(x + 0.2, [c[2] for c in cases], 0.38, color=RED, label=t("c9_rel_twice"))
for bars in (never, twice):
    annotate_bars(axes[1], bars, "{:,.0f}")
axes[1].set_xticks(x, [t(f"c9_rel_b{i}") for i in range(3)])
axes[1].set_ylim(0, 1350)
axes[1].grid(axis="x", visible=False)
axes[1].legend(loc="upper right", ncols=2)
title(axes[1], t("c9_rel_r"), t("c9_rel_rs"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** On the left: with 10 calls, 99% of the requests succeed; with 30, 97%. That is 3 customers out of 100 who
# fail although every part is "excellent". A single retry fixes almost everything.
#
# On the right, the trap. When no answer comes back, the caller does not know whether the request was lost **on the way
# out** (nothing was done) or **on the way back** (everything was done). If it retries, 987 customers out of 100,000 are
# charged twice. If it does not, 1,020 are not charged, and about as many were charged without Backbeat knowing. The
# solution is to attach a **unique number** to each payment: the bank recognises a request already processed and does not
# replay it. The operation is said to be **idempotent**.
#
# > **Reflex.** For each remote call: which timeout? how many retries? what happens if it arrives twice?
#
# ### Fallacy 2: latency is zero
#
# A function call is measured in nanoseconds, a network call in milliseconds. But the mean does not tell the whole
# story.
#
# **Experiment.** A call takes 20 ms on average. One in a hundred hits a difficult moment and takes 400 ms.

# %%
lengths = np.arange(1, 13)
runs = {n: 1000 * c9.chain_latency(n, np.random.default_rng(2)) for n in lengths}
fig, axes = plt.subplots(1, 2, figsize=(12.4, 4.4))
for q, color, x, y in ((50, GREEN, 9, 210), (95, AMBER, 12, 480), (99, RED, 9, 690)):
    axes[0].plot(lengths, [np.percentile(runs[n], q) for n in lengths], color=color, marker="o")
    axes[0].text(x, y, t("c9_lat_med") if q == 50 else t("c9_lat_p", p=q), color=color, ha="right", va="bottom", fontsize=10)
axes[0].set_ylim(0, 1000)
axes[0].set_xlabel(t("c9_lat_x"))
title(axes[0], t("c9_lat_l"), t("c9_lat_ls"))
weights = np.full(len(runs[10]), 100 / len(runs[10]))
axes[1].hist(runs[10], bins=np.arange(0, 1101, 20), weights=weights, color=PRIMARY[400])
axes[1].set_xlabel(t("c9_lat_rx"))
axes[1].set_ylabel(t("c9_lat_ry"))
title(axes[1], t("c9_lat_r"), t("c9_lat_rs"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** For ten calls, the median is 202 ms: the dashboard is green. But the 95th percentile reaches 576 ms. One
# call in a hundred is slow, but a **chain** of ten has almost one chance in ten of containing one:
# $1 - 0.99^{10} \approx 9.6\,\%$. The finer we split, the more ordinary the exception becomes.
#
# > **Reflex.** Before choosing a distributed style, know the latency of *your own* network, and look at the 95th and
# > 99th percentiles, not at the mean.
#
# ### Fallacy 3: bandwidth is infinite
#
# *Notifications* needs the name of the venue and the city to write an e-mail. It calls *Catalogue*, which returns... the
# whole profile of the venue, including the map of its 800 seats. This waste has a name: **stamp coupling**. You receive
# an entire structure and use two of its fields.
#
# **Experiment.** Let us build the profile and actually measure it, in bytes of JSON.

# %%
profile = c9.venue_profile()
views = {"c9_band_full": profile, "c9_band_nomap": {k: v for k, v in profile.items() if k != "seat_map"},
         "c9_band_two": c9.select(profile, ["name", "city"])}
sizes = [c9.payload_bytes(v) for v in views.values()]
mbit = [8 * s * 600 / 1e6 for s in sizes]
fig, ax = plt.subplots(figsize=(9, 4.4))
bars = ax.bar([t(k, n=fmt(s, 0)) for k, s in zip(views, sizes)], mbit, color=[RED, AMBER, GREEN], width=0.55)
for bar, v in zip(bars, mbit):
    ax.text(bar.get_x() + bar.get_width() / 2, v * 1.15, fmt(v, 1), ha="center", fontsize=10)
ax.axhline(100, color=NEUTRAL[500], ls="--", lw=1.3)
ax.text(2.35, 112, t("c9_band_link"), ha="right", fontsize=9)
ax.set_yscale("log")
ax.set_ylim(0.05, 1200)
ax.set_yticks([0.1, 1, 10, 100, 1000], [fmt(0.1, 1), "1", "10", "100", fmt(1000, 0)])
ax.set_ylabel(t("c9_band_y"))
ax.grid(axis="x", visible=False)
title(ax, t("c9_band_title"), t("c9_band_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** The profile weighs about 62,000 bytes, the two useful fields 39. At 600 requests per second, the opening
# of a festival requires almost 300 Mbit/s, three times what the link can carry, to transport a name and a city. Ratio:
# about 1,600.
#
# The waste is not only about bandwidth. *Notifications* now depends on 9 fields: if the format of the seat map changes,
# it may break because of data it does not use.
#
# | Remedy | Idea | Price to pay |
# |---|---|---|
# | Dedicated endpoint | `/venues/4812/name` | one endpoint per need |
# | Field selection | `?fields=name,city` | the server must know how to filter |
# | GraphQL | the caller writes the exact query | one more tool, queries that are hard to predict |
# | Consumer-driven contracts | each caller declares and tests its fields | a shared discipline |
# | Data in the message | the event already contains name and city | a copy that may age |
#
# ### Fallacy 4: the network is secure
#
# In a monolith, a call from *Orders* to *Payments* never leaves the process: nobody can listen to it or imitate it. Let
# us turn each module into a service.

# %%
modules = backbeat.graph()
pos = {"orders": (0, 1.7), "reporting": (-2.8, 1.9), "settlement": (-2.8, 0.1), "payments": (-1.9, -1.7),
       "tickets": (2.8, 1.5), "notifications": (2.8, -0.4), "pricing": (1.6, -0.5), "seating": (-0.5, -0.5),
       "catalogue": (0.6, -2.1)}
fig, axes = plt.subplots(1, 2, figsize=(13, 5.6))
for ax, distributed in zip(axes, (False, True)):
    links = list(modules.edges)
    nx.draw_networkx_edges(modules, pos, ax=ax, node_size=2700, edge_color=NEUTRAL[400], width=1.4)
    nx.draw_networkx_nodes(modules, pos, ax=ax, node_size=2700, node_color="#C4D5E8" if distributed else PRIMARY[200])
    doors = [((pos[a][0] + pos[b][0]) / 2, (pos[a][1] + pos[b][1]) / 2) for a, b in links] if distributed else []
    doors.append((0, 2.6 if not distributed else 2.8))
    ax.annotate("", (0, 2.22), (0, 3.4), arrowprops=dict(arrowstyle="-|>", color=NEUTRAL[600]))
    ax.scatter(*zip(*doors), s=150, marker="s", color=SECONDARY[500], edgecolors=SECONDARY[800], zorder=5)
    if not distributed:
        ax.add_patch(plt.Rectangle((-3.6, -2.9), 7.2, 5.5, fc="none", ec=PRIMARY[600], lw=2))
    for n in modules:
        ax.text(*pos[n], t("bb_" + n), ha="center", va="center", fontsize=8, fontweight="bold")
    ax.set_xlim(-3.8, 3.8)
    ax.set_ylim(-3.1, 3.6)
    ax.axis("off")
    title(ax, t("c9_sec_dist" if distributed else "c9_sec_mono", n=len(doors)))
suptitle(fig, t("c9_sec_title"), t("c9_sec_sub"))
fig.tight_layout(rect=(0, 0, 1, 0.95))
plt.show()

# %% [markdown]
# **Reading.** One door becomes thirteen: the public entrance and the twelve internal calls. Each requires three answers:
# *who* is calling, are they *allowed* to, and can what travels be *read*? The outer firewall is not enough: an intruder
# who takes control of *Notifications* is already inside.
#
# The so-called **"zero trust"** approach draws the consequence: no call is trusted just because it comes from the
# internal network. It costs computation (encrypting, verifying) and operations (renewing certificates). A *service
# mesh* can take care of it in place of the developers, at the price of one more part.
#
# ### Fallacy 5: the topology never changes
#
# **Experiment.** A call between two services takes 80 ms on average. The team set a comfortable timeout of 200 ms.
# During the night of the seventh day, a network team that nobody knows reroutes a link: 70 ms more.

# %%
share = 100 * c9.timeouts_after_change(np.random.default_rng(3))
fig, ax = plt.subplots(figsize=(9.5, 4))
ax.bar(np.arange(1, 15), share, color=[GREEN] * 7 + [RED] * 7, width=0.7)
ax.set_xticks(range(1, 15))
ax.set_ylim(0, 11)
ax.grid(axis="x", visible=False)
ax.set_xlabel(t("c9_top_x"))
ax.set_ylabel(t("c9_top_y"))
ax.annotate(t("c9_top_note"), (7.5, 6.5), xytext=(4.0, 8), ha="center", fontsize=9.5,
            arrowprops=dict(arrowstyle="-|>", color=NEUTRAL[600]))
title(ax, t("c9_top_title"), t("c9_top_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** Abandoned calls go from about 1% to 9%. No code has changed, and yet the investigation will start with
# "who released something?". The 200 ms timeout contained a hidden assumption about the network.
#
# > **Reflex.** Write this assumption next to the setting, monitor the latency *between* services, and be told about
# > infrastructure changes. But by whom, exactly?
#
# ### Fallacies 6 and 8: a single administrator, a homogeneous network
#
# Let us follow a payment, from the customer's phone to the bank.

# %%
d = Diagram(13, 4.6, title=t("c9_path_title"), subtitle=t("c9_path_sub"), scale=0.92)
kinds = {"primary": PRIMARY, "accent": SECONDARY}
for i, (segment, owner, mtu) in enumerate(c9.PATH):
    x, h = 1.4 + 2.55 * i, 1.5 if mtu == 1500 else 1.05
    kind = "primary" if mtu == 1500 else "accent"
    d.box(x, 2.9, fmt(mtu, 0), w=2.5, h=h, kind=kind, fontsize=13, bold=True)
    d.text(x, 4.1, t("c9_p_" + segment), fontsize=10, fontweight="bold")
    d.person(x, 1.3, t("c9_o_" + owner), kind="blue", fontsize=9.5)
d.show()
wide, narrow = (min(m, 1500) - c9.HEADERS for m in (1500, min(p[2] for p in c9.PATH)))
size = c9.payload_bytes(profile)
print(t("c9_path_print", a=fmt(wide, 0), b=fmt(narrow, 0), c=-(-size // wide), d=-(-size // narrow)))

# %% [markdown]
# **Reading, the owners.** Five segments, five different people. One of them is the customer, another only answers
# tickets. "Ask the network administrator" makes no sense: **there are several of them, and none sees the whole**. In a
# monolith, the same conversation takes place between two colleagues.
#
# **Reading, heterogeneity.** Networks accept packets up to a maximum size. The encrypted tunnel adds its own envelope:
# less room is left. A small message gets through, a large one may be blocked if some equipment forgets to report the
# limit. The symptom is puzzling: *small orders work, large ones freeze*. Standards have greatly reduced these
# surprises, but not every combination of equipment has been tested together.
#
# > **Reflex.** Keep a list of the segments crossed, with a contact for each, and test with messages of realistic size.
#
# ### Fallacy 7: transport cost is zero
#
# This is not about time, but about **money**.

# %%
counts = [1, 3, 5, 9]
bills = [c9.monthly_cost(n) for n in counts]
fig, ax = plt.subplots(figsize=(9.5, 4.6))
bottom = np.zeros(len(counts))
for item, color in zip(["servers", "databases", "network", "tracing"], [GREEN, BLUE, AMBER, PLUM]):
    values = np.array([b[item] for b in bills], float)
    ax.bar(range(len(counts)), values, 0.55, bottom=bottom, color=color, label=t("c9_cost_" + item))
    bottom += values
for i, total in enumerate(bottom):
    ax.text(i, total + 60, fmt(total, 0) + " €", ha="center", fontsize=10.5, fontweight="bold")
ax.set_xticks(range(len(counts)), [t("c9_cost_1")] + [t("c9_cost_n", n=n) for n in counts[1:]])
ax.set_ylim(0, 4000)
ax.grid(axis="x", visible=False)
ax.legend(loc="upper left")
title(ax, t("c9_cost_title"), t("c9_cost_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** The prices are invented, the structure is not. Moving to three services costs 620 euros more per month.
# The computing itself has almost nothing to do with it: the extra cost comes from the separate databases, the gateway,
# the messaging and the monitoring. After that, each service adds its share, roughly constant. And the main part is not
# in the figure: the time of the people who operate all this.
#
# **A nuance.** If only a small part of the system faces the peaks, distributing it lets you strengthen that part alone.
# The saving may then exceed the extra cost (chapters 14 and 16).
#
# ## 3. Three more fallacies
#
# Richards and Ford add to the list three beliefs unlearned in the field.
#
# ### Fallacy 9: versioning is easy
#
# *Orders* changes the format of its messages. Twelve consumers read them. So we publish version 2 and keep version 1
# "until everybody has migrated".
#
# **Experiment.** A new version every 4 months. Each consumer migrates when they find the time, in 6 months on average.

# %%
free, bounded = (c9.versions_alive(np.random.default_rng(6), max_age=age) for age in (None, 6))
fig, ax = plt.subplots(figsize=(9.5, 4))
ax.step(range(48), free, color=RED, where="post")
ax.step(range(48), bounded, color=GREEN, where="post")
ax.text(23, 6.3, t("c9_ver_free"), color=RED, ha="right", fontsize=10)
ax.text(47, 1.35, t("c9_ver_end"), color=GREEN, ha="right", fontsize=10)
ax.set_ylim(0, 7)
ax.set_xlabel(t("c9_ver_x"))
ax.set_ylabel(t("c9_ver_y"))
title(ax, t("c9_ver_title"), t("c9_ver_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** Without a deadline, Backbeat permanently maintains **4 to 6 versions** of the same message, with their
# tests and their bugs. Ending support after 6 months brings this number down to 2 or 3. Its price is political: one day
# a late consumer will have to be cut off, and the incident owned.
#
# The real questions are therefore organisational: one version per service or for the whole system? how many at once? who
# decides to stop one? *Alternative*: only add optional fields, never remove or rename any, and ask readers to ignore
# what they do not know. This avoids most new versions.
#
# ### Fallacy 10: compensating updates always work
#
# In a monolith, if issuing the ticket fails, the database cancels everything. Between services this is not possible: the
# card has already been charged. So we run a reverse operation, a **compensation**: refund. And what if the refund fails
# too?
#
# **Experiment.** Out of one million orders, 1% fail when the ticket is issued and must be refunded. A refund fails by
# chance 5 times out of 100. Moreover, in 5% of the cases, the bank is down, for 10 minutes on average.

# %%
fast, slow = [1] * 4, [60, 240, 960, 3840]
series = {name: [c9.stuck_orders(np.random.default_rng(8), waits[:n])[1] for n in range(5)]
          for name, waits in (("c9_comp_fast", fast), ("c9_comp_slow", slow))}
fig, ax = plt.subplots(figsize=(9.5, 4.4))
for (name, values), color, spot in zip(series.items(), (RED, GREEN), ((3.95, 500), (1.9, 170))):
    ax.plot(range(5), values, color=color, marker="o")
    ax.text(*spot, t(name), color=color, ha="right", fontsize=10)
for n, v in enumerate(series["c9_comp_slow"]):
    ax.annotate(fmt(v, 0), (n, v), xytext=(12, 4) if n == 4 else (-6, -15), textcoords="offset points", ha="center", fontsize=9.5)
ax.set_xticks(range(5))
ax.set_ylim(-60, 1000)
ax.set_xlabel(t("c9_comp_x"))
title(ax, t("c9_comp_title"), t("c9_comp_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** Without any retry, 916 customers have paid, have no ticket and are not refunded. Retrying every second
# fixes the random failures, then **levels off at 434**: the bank is still down. By spacing the attempts more and more,
# we get down to 9. Not to zero.
#
# So one question always remains: **who takes care of the last 9?** A waiting list reviewed by a person, an alert, a
# written procedure. An architecture diagram that shows the compensation without showing its failure is incomplete.
#
# ### Fallacy 11: observability is optional
#
# In a monolith, a single log tells the story in order. In a distributed system, each service keeps its own. Three
# customers buy at almost the same time, and one of them complains about slowness.

# %%
events = c9.traces(np.random.default_rng(1))
rows = [s for s, _ in c9.STEPS]
colors = [GREEN, RED, BLUE]
fig, axes = plt.subplots(1, 2, figsize=(13, 4.6), sharey=True)
for r, service, start, end in events:
    y = len(rows) - 1 - rows.index(service)
    axes[0].scatter([start, end], [y, y], s=32, color=NEUTRAL[500], zorder=3)
    axes[1].barh(y + 0.25 - 0.25 * r, end - start, 0.22, left=start, color=colors[r], zorder=3)
handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in colors]
axes[1].legend(handles, [t("c9_obs_req", n=n) for n in (1, 2, 3)], loc="upper right")
axes[0].set_yticks(range(len(rows)), [t("bb_" + s) for s in rows[::-1]])
for ax, name in zip(axes, ("c9_obs_l", "c9_obs_r")):
    ax.set_xlabel(t("c9_obs_x"))
    title(ax, t(name))
suptitle(fig, t("c9_obs_title"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** On the left, each dot is a log line, the start or end of some work. Where is the problem? Impossible to
# say: nothing connects the dots. On the right, the same information, plus **a single field**: an identifier created at
# the entrance and passed along with each call. Purchase 2 lost 380 ms in *Seating*, and everything else was delayed.
#
# This identifier is called a *correlation identifier*, and the right-hand figure a **distributed trace**. The open
# standard OpenTelemetry can produce it without depending on one vendor. Adding it with the first service costs little;
# adding it with the twentieth, on the night of an outage, costs a great deal.
#
# ## 4. When to distribute anyway
#
# After eleven pieces of bad news, should we give up? No. A monolith has its limits too: it is strengthened as a block,
# fails as a block, is deployed as a block. The following table helps to decide.
#
# | Good reasons to distribute | Bad reasons |
# |---|---|
# | one part must absorb 100 times more load than the others | "everybody does it" |
# | a failure in one domain must not stop the others | the code is messy (it will be messy remotely too) |
# | several teams block each other at every release | hoping to go faster with 4 developers |
# | security or country constraints impose a separation | wanting to try a tool |
#
# | Fallacy | What to plan for |
# |---|---|
# | 1. reliable | timeouts, retries, idempotence, circuit breakers |
# | 2. no latency | time budget, percentiles, fewer round trips |
# | 3. infinite bandwidth | contracts reduced to the useful fields |
# | 4. secure | identity and encryption for every call |
# | 5. frozen | written assumptions, latency monitoring |
# | 6. one administrator | a map of the owners |
# | 7. free | a budget for infrastructure and people |
# | 8. homogeneous | tests along the real path |
# | 9. easy versions | an end-of-support policy |
# | 10. safe compensation | a procedure for the failure of the failure |
# | 11. optional observability | an identifier passed along from day one |
#
# **Perspective.** Cloud platforms take care of part of this list: retries, encryption, traces. They hide the
# fallacies, they do not remove them. And there are intermediate positions: a few large services (chapter 14) pay much
# less than dozens of small ones. Once again a range, not a switch.
#
# > **Key takeaway.** To distribute is to replace calls that are safe, fast and free with calls that are none of the
# > three. The eleven fallacies do not say "do not do it". They say: *here is the bill, check that the gain justifies
# > it*.
#
# **Next:** [exercises](09_exercises.ipynb), then [chapter 10, the layered architecture](../10_layered/README.md).
