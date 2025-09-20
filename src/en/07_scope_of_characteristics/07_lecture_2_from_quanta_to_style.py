# %% [markdown]
# # Chapter 7 - Lecture 2: from quanta to the choice of a style
#
# [Version française](../../fr/07_scope_of_characteristics/07_lecture_2_from_quanta_to_style.ipynb)
#
# [Lecture 1](07_lecture_1_architecture_quantum.ipynb) defined the quantum and showed, on a drawing, that a synchronous call welds
# two of them. Here we **measure** this weld by simulation, then use quanta to answer the big question: one block, or several?
#
# Outline:
# 1. Waiting for an answer, or leaving a message
# 2. The opening experiment
# 3. Slowness that travels
# 4. Four ways to protect yourself
# 5. Finding quanta from the needs
# 6. How many quanta? The cost has a low point
# 7. Towards the family of styles
# 8. And in the cloud?
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 7. The text,
# figures, data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch07_scope as c7
from archkit.diagrams import Sequence
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, RED, GRAY, INK
set_style()

# %% [markdown]
# ## 1. Waiting for an answer, or leaving a message
#
# Orders needs Payments to charge a card. There are two ways to ask.

# %%
s = Sequence([t("customer"), t("bb_orders"), t("bb_payments")], title=t("c7_seq_title"), subtitle=t("c7_seq_sub"),
             kinds=["neutral", "primary", "blue"], width=10.5)
s.call(0, 1, t("c7_seq_buy")).call(1, 2, t("c7_seq_charge")).fail(2, t("c7_seq_busy"))
s.reply(1, 0, t("c7_seq_error"))
s.gap(t("async_message"))
s.call(0, 1, t("c7_seq_buy")).send(1, 2, t("c7_seq_msg")).reply(1, 0, t("c7_seq_soon"))
s.gap(t("c7_seq_later")).work(2, t("c7_seq_when")).send(2, 1, t("c7_seq_ok")).send(1, 0, t("c7_seq_mail"))
s.show()

# %% [markdown]
# At the top, Orders cannot tell the customer anything until Payments has answered: **their speeds are tied**. At the bottom, Orders
# immediately gives an honest reply ("seat held, payment in progress"), and Payments works at its own pace.
#
# ## 2. The opening experiment
#
# Payments handles 8 purchases per second at most (four at a time, half a second each). Normally 3 arrive. When a sale opens, **30 per
# second arrive for one minute**. Orders has 40 slots and gives up on a call after 3 seconds.

# %%
arrivals = c7.opening_burst(np.random.default_rng(3))
paid, later = c7.call_payments(arrivals), c7.queue_payments(arrivals)
burst = (arrivals >= 60) & (arrivals < 120)
bins, times = np.arange(0, 421, 10), np.arange(0, 421)
fig, axes = plt.subplots(1, 2, figsize=(13, 4.4))
axes[0].stairs(np.histogram(arrivals, bins)[0] / 10, bins, color=GRAY, fill=True, alpha=0.45, label=t("c7_bur_asked"))
axes[0].stairs(np.histogram(arrivals[~np.isnan(paid)], bins)[0] / 10, bins, color=RED, lw=2.2, label=t("c7_bur_done"))
waiting = c7.backlog(arrivals, later, times)
axes[1].fill_between(times, waiting, color=GREEN, alpha=0.25, lw=0)
axes[1].plot(times, waiting, color=GREEN)
axes[0].legend()
axes[0].set_ylabel(t("c7_bur_y0"))
axes[1].set_ylabel(t("c7_bur_y1"))
title(axes[0], t("c7_bur_t0", p=fmt(np.isnan(paid[burst]).mean(), 0, pct=True)), t("c7_bur_s0"))
title(axes[1], t("c7_bur_t1"), t("c7_bur_s1"))
for ax in axes:
    ax.set_xlabel(t("c7_time_s"))
fig.tight_layout()
plt.show()
print(t("c7_bur_print", w=fmt((later - arrivals).max(), 0), q=fmt(waiting.max(), 0)))

# %% [markdown]
# **Reading, left.** We expected to lose the purchases beyond 8 per second, that is about three quarters. We lose **almost all of them**. Why?
# As soon as the line in front of Payments exceeds 3 seconds, Orders gives up, but Payments does not know: it charges customers who have already
# left, and everybody comes too late. Working for nothing makes the overload worse. (Our model has no cancellation; with it, we would keep
# roughly the 8 per second. And without a check, a "lost" customer may really have been charged!)
#
# **Reading, right.** No purchase lost. In exchange, the queue climbs above 1,200 messages and the least lucky person waits two and a half
# minutes. We need a durable queue, a way to warn people when a card is refused, and a seat held for longer than the wait.
#
# **A message is not magic.** The queue absorbs a *burst*. If 10 purchases per second arrived **all the time**, it would grow without end
# (exercise B3). And some questions demand an immediate answer: "is this seat free?"
#
# ## 3. Slowness that travels
#
# An outright failure is visible. Slowness is more treacherous. In the next experiment, Orders handles two kinds of requests: **purchases**,
# which call Payments, which calls the bank; and simple **lookups** ("where is my order?"), which need nobody else. Between minutes 2 and 5, the
# bank answers in 4 seconds instead of 0.2. It is not down. Nobody changed anything at Backbeat.

# %%
looks, buys, used = c7.slow_bank("none")
fig, ax = plt.subplots(figsize=(11, 3.9))
rows = [2, 1, 0]                                      # bank at the top, orders at the bottom
image = ax.imshow(100 * used[rows], aspect="auto", cmap=c7.LOAD_MAP, vmin=0, vmax=100, extent=(0, 10, 2.5, -0.5),
                  interpolation="nearest")
for x in (c7.SLOW_FROM / 60, c7.SLOW_TO / 60):
    ax.axvline(x, color=INK, lw=1.6, ls="--")
for y in (0.5, 1.5):
    ax.axhline(y, color="white", lw=5)
ax.set_yticks(range(3), [t("c7_slow_bank"), t("bb_payments"), t("bb_orders")])
ax.set_xlabel(t("c7_slow_min"))
ax.grid(False)
fig.colorbar(image, ax=ax, label=t("c7_slow_bar"), pad=0.02)
title(ax, t("c7_slow_title"), t("c7_slow_sub"))
fig.tight_layout()
plt.show()
print(fmt(looks[:, 1].max(), 0) + " s")

# %% [markdown]
# **Reading.** The bank itself (top) is only about 20% busy, Payments about half. It is **Orders**, the service furthest from the cause, that fills
# up completely and stays full. A lookup, which has nothing to do with the bank, waits for up to a minute.
#
# The explanation fits in one line, *Little's law*: slots in use = rate × duration. With 8 purchases per second at 0.3 seconds each, 2 to 3 slots are
# needed. With 4.1 seconds it would take 33, and Orders only has 20.
#
# > **Intuition.** A traffic jam at the toll also blocks those who wanted to leave earlier, because they share the same road.
#
# This is the weld of lecture 1, caught in the act: **through a synchronous call, the other quantum imports its own characteristics into yours**. An
# outside bank has just entered your perimeter.
#
# ## 4. Four ways to protect yourself

# %%
results = {mode: c7.slow_bank_summary(mode) for mode in c7.MODES}
fig, ax = plt.subplots(figsize=(10, 4.3))
x = np.arange(len(results))
for i, (key, color) in enumerate((("look", BLUE), ("buy", GREEN))):
    values = [r[i] for r in results.values()]
    ax.bar(x + (i - 0.5) * 0.38, np.array(values) * 100, 0.36, color=color, label=t(f"c7_pro_{key}"))
    for xi, v in zip(x, values):
        ax.text(xi + (i - 0.5) * 0.38, 100 * v + 2, fmt(v, 0, pct=True), ha="center", fontweight="bold")
ax.set_xticks(x, [t(f"c7_pro_{mode}") for mode in results])
ax.set_ylim(0, 132)
ax.set_yticks([0, 50, 100])
ax.grid(axis="x", visible=False)
ax.legend(loc="upper left", ncols=2)
title(ax, t("c7_pro_title"), t("c7_pro_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# | Protection | What it does | What it costs |
# |---|---|---|
# | **Time limit** | Orders gives up after 1 second and frees the slot | almost all purchases fail while the bank is slow |
# | **Bulkhead** | 10 slots at most for purchases, the rest is kept for the others | purchases refused outright, even when there is room |
# | **Message** | Orders no longer depends on Payments to answer | "accepted" does not mean "paid": the aftermath must be handled |
#
# The time limit and the bulkhead save the neighbourhood, not the purchase. Only the message really separates the two quanta, at the price of a more
# complicated journey. They are often combined, together with a **circuit breaker**, which stops calling a failing service for a while. Chapter 9
# returns to the illusions of the network, [chapter 15](../15_event_driven/README.md) to messages.
#
# **When should we keep the synchronous call?** When the answer is needed for the next step, when the neighbour is as solid as you are, or when
# simplicity comes first. An occasional purchase in a small club needs no queue.
#
# ## 5. Finding quanta from the needs
#
# We know how to count the quanta of an existing system. How do we **choose** them for a system to be built? The idea of the chapter: group what shares
# the same characteristics. Let us take the grid of lecture 1 and let an algorithm bring similar modules together.

# %%
fig, ax = plt.subplots(figsize=(9, 5.2))
c7.draw_needs(ax, c7.NEEDS, c7.NEED_CHARS, 3, t("c7_clu_title"), t("c7_clu_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** Three families appear without being imposed: money (exact, safe, traceable), the work that changes often (pricing, reports,
# notifications), and sales (elastic, fast, available). Asking all three to be everything at once is not only expensive, it is sometimes
# **contradictory**: a compulsory audit step slows down the releases that pricing asks for.
#
# But needs are only half the story. Two very different modules may talk to each other all the time.
#
# ## 6. How many quanta? The cost has a low point
#
# Let us try a small model that adds up three costs:
#
# - the **needs paid for nothing**: inside a quantum, everything is built at the level of the most demanding part;
# - the **fixed cost** of each quantum: deployment, monitoring, on-call duty (8 units);
# - the **calls that leave** a quantum: network, partial failures, data to copy (2 units per link).
#
# Nine modules can be split in 21,147 ways. That is little for a computer: we evaluate **all** of them.

# %%
best = c7.best_splits(fixed=8, call=2)
sizes = list(best)
bottom = np.zeros(len(sizes))
fig, ax = plt.subplots(figsize=(9.5, 4.6))
for i, (key, color) in enumerate((("extra", AMBER), ("fixed", GRAY), ("calls", BLUE))):
    part = np.array([best[k][1][i] for k in sizes])
    ax.bar(sizes, part, 0.68, bottom=bottom, color=color, label=t(f"c7_cost_{key}"))
    bottom += part
winner = min(sizes, key=lambda k: best[k][0])
for k, total in zip(sizes, bottom):
    ax.text(k, total + 1.5, fmt(total, 0), ha="center", fontweight="bold" if k == winner else "normal")
ax.set_xticks(sizes)
ax.set_ylim(0, 128)
ax.set_xlabel(t("c7_mer_y"))
ax.set_ylabel(t("c7_cost_y"))
ax.grid(axis="x", visible=False)
ax.legend(loc="upper left", ncols=3)
title(ax, t("c7_cost_title"), t("c7_cost_sub", n=fmt(21147, 0)))
fig.tight_layout()
plt.show()
for group in best[winner][2]:
    print(" + ".join(c7.part(m) for m in group))
for fixed in (0, 2, 4, 8, 16, 20):
    costs = c7.best_splits(fixed=fixed, call=2)
    print(fixed, "->", min(costs, key=lambda k: costs[k][0]))

# %% [markdown]
# **Reading.** With a single quantum, we mostly pay for needless demands (amber). With nine, mostly for operations (grey). The low point is at **three**, and it
# is fairly flat: two or four cost barely more. Being wrong by one quantum is not serious; being wrong by six is.
#
# The groups found are not exactly those of the needs alone: payments join orders and tickets, because they talk to each other all the time. **Needs
# propose, exchanges correct.** It is the same tension as in lecture 1 between static and dynamic couplings.
#
# The last lines printed vary the fixed cost: from 0 to 20 units, the best number goes from 9 to 1. This is why the same question gets opposite answers from
# one company to another: a team with an automatic deployment platform can afford more quanta than a team that installs everything by hand. Units are arbitrary:
# remember the shape of the curve, not the number 3.
#
# ## 7. Towards the family of styles
#
# The number of quanta gives the first fork in the choice of a style.

# %%
c7.draw_tree()

# %% [markdown]
# - **One set is enough**: a monolith is often the right choice, simpler and cheaper. It remains to choose which one (chapters 10 to 13).
# - **Several sets**: a distributed architecture is justified. First draw the boundaries, then store the data, then choose the way of communicating, and **go
#   back** if too many calls cross a boundary.
#
# | | One quantum | Several quanta |
# |---|---|---|
# | Advantages | simple, easy transactions, little to operate | each part gets what it needs, failures are contained |
# | Drawbacks | the most demanding part decides for all | network, duplicated data, delayed consistency |
# | Choose it if | small team, uniform needs | opposite needs, autonomous teams |
#
# Backbeat has a single quantum at the "Club" stage, and that is the right answer. Festival openings will bring out the second one
# ([chapter 19](../19_choosing_a_style/README.md)).
#
# ## 8. And in the cloud?
#
# Hosts now offer elasticity as a box to tick. The perimeter of characteristics is moving.

# %%
c7.draw_cloud()

# %% [markdown]
# - **Containers in the cloud**: you still manage servers, lighter ones. Characteristics depend on your containers *and* on the tool that orchestrates them
#   (Kubernetes, for instance), with its own limits.
# - **Managed blocks** (functions, databases, queues): the block enters **your quantum**. Its promises become yours, and so do its ceilings. An elastic function in
#   front of a managed database limited to 100 connections reproduces the ceiling of lecture 1.
#
# **The trade-off.** We gain characteristics that used to require a whole team. We lose some control: provider outages, prices, dependence on its interfaces. A
# managed queue or database *shared* by two domains is still a common point: the cloud does not excuse us from counting.
#
# **Perspectives.** Internal platforms lower the fixed cost of a quantum, which moves the low point of the curve to the right. Conversely, some teams merge services
# that were too fine-grained, whose calls cost more than their independence was worth. The right number is not a fashion, it is a calculation to redo when the context
# changes.
#
# > **Key takeaway.** A synchronous call shares speeds and failures; a message separates them, as long as the overload is temporary. To choose quanta, group what has
# > the same needs, then correct according to the exchanges. Too few quanta: we pay for needless demands. Too many: we pay for operations and calls. A single set of
# > characteristics leads to a monolith, several to a distributed architecture.
#
# **Next:** [exercises](07_exercises.ipynb), then [chapter 8, component-based thinking](../08_component_based_thinking/README.md).
