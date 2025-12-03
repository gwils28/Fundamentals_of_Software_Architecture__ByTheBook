# %% [markdown]
# # Chapter 15 - Lecture 2: content of events, errors and losses
#
# [Version française](../../fr/15_event_driven/15_lecture_2_payloads_errors_and_data_loss.ipynb)
#
# In [lecture 1](15_lecture_1_events_and_topology.ipynb), an event was just a name on an arrow. We must now decide what it
# **contains**, how many are **published**, what to do when processing **fails**, and how to guarantee that none
# **disappears**. These four questions separate a nice demonstration from a system in production.
#
# Outline:
# 1. Key only or full data?
# 2. What each choice costs: volume, database, freshness
# 3. The anaemic event
# 4. Neither too coarse nor too fine: the swarm of gnats
# 5. Handling errors without blocking the queue
# 6. Losing no event
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 15. The text, figures,
# data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch15_event_driven as c15
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, annotate_bars, GREEN, BLUE, AMBER, RED, INK2, NEUTRAL
set_style()

# %% [markdown]
# ## 1. Key only or full data?
#
# The content of an event is called its **payload**. For `order_paid`, two extremes are possible:
#
# - the **key only**: `{"order_id": "BB-2048"}`. Each subscriber reads the database to learn the rest;
# - the **full data**: the whole order travels in the event.

# %%
fig, axes = plt.subplots(1, 2, figsize=(13.5, 4.4))
for ax, panel, label, reads in ((axes[0], "c15_key_panel", "c15_small", True), (axes[1], "c15_data_panel", "c15_big", False)):
    d = Diagram(8, 4.6, title=t(panel), ax=ax)
    orders = d.box(1.1, 3.4, t("bb_orders"), w=1.7, kind="primary")
    topic = d.queue(3.4, 3.4, "order_paid", w=1.4)
    db = d.db(1.1, 1.2, t("c15_orders_db"), w=1.6)
    d.arrow(orders, db)
    d.arrow(orders, topic, ls="--")
    d.text(3.4, 4.05, t(label), fontsize=9.5, color="#79460C", fontweight="bold")
    for name, y in (("tickets", 4.0), ("settlement", 2.7), ("reporting", 1.4)):
        box = d.box(6.9, y, t("bb_" + name), w=1.75, h=0.7, kind="primary")
        d.arrow(topic, box, ls="--", src="right", dst="left")
        if reads:
            d.arrow((box.left[0], y - 0.22), (1.95, 0.9 + 0.12 * y), color=BLUE, lw=1.2)
    d.check()
fig.tight_layout()
plt.show()

# %% [markdown]
# On the left, the event is tiny, but three blue arrows go back to the database. On the right, everyone already has what they
# need. We can even imagine that Reporting has no access to the orders database: with the key only, it would be stuck.
#
# ## 2. What each choice costs
#
# ### Volume
#
# Let us measure real events, written in JSON. Backbeat's full order has 44 fields. Looking at what the three subscribers read,
# only 12 are useful: that is an intermediate option. Let us add a fourth case, the team that attached the PDF ticket "to be
# helpful".

# %%
kinds = ("key", "needed", "full", "pdf")
sizes = np.array([c15.size(c15.payload(k)) for k in kinds[:3]] + [c15.size(c15.payload("full")) + 180_000])
fig, ax = plt.subplots(figsize=(9, 4.4))
ax.bar(range(4), sizes, width=0.55, color=[BLUE, GREEN, AMBER, RED])
for i, s in enumerate(sizes):
    ax.text(i, s * 1.2, t("c15_traffic", size=fmt(s, 0), rate=fmt(s * c15.PEAK_PURCHASES * 3 / 1000, 0)), ha="center", fontsize=9.5, color=INK2)
ax.set_yscale("log")
ax.set_ylim(8, 3e6)
ax.set_xticks(range(4), [t(f"c15_k_{k}") for k in kinds])
ax.set_ylabel(t("c15_bytes"))
ax.grid(axis="x", visible=False)
title(ax, t("c15_size_title"), t("c15_size_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** The scale is logarithmic: each step multiplies by ten. The full event weighs about 50 times as much as the key.
# Should we worry? **Let us be honest: not at our scale.** At the peak of the "network" stage, it amounts to about a hundred KB per
# second, almost nothing. The PDF is what blows up the bill, with more than 16 MB per second. The book gives an example of 500 KB
# per event, where bandwidth becomes the deciding argument. **Compute before you conclude.**
#
# The real problem of the 44 fields lies elsewhere: it is **stamp coupling**. All the subscribers depend on a structure of which they
# use only a part. Rename `address_line_2`, and Settlement must be checked, although it never read it. Lecture 3 shows how
# to measure this coupling.
#
# ### The database
#
# The key-only event moves the load: each event causes one read per subscriber. The database already serves the sales (4 queries per
# order, an assumption). Queueing theory gives the mean duration of a query.

# %%
rates = np.arange(1, 83)
fig, ax = plt.subplots(figsize=(9, 4.3))
for listeners, key, color, xy in ((3, "c15_db_key", BLUE, (16, 32)), (0, "c15_db_data", AMBER, (56, 22))):
    ms = np.array([1000 * c15.query_time(r, listeners) for r in rates])
    ax.plot(rates, np.where(ms < 200, ms, np.nan), color=color)
    ax.text(*xy, t(key), color=color, ha="center", fontsize=9.5)
ax.axvline(c15.PEAK_PURCHASES, color=NEUTRAL[400], lw=1, ls="--")
ax.text(c15.PEAK_PURCHASES + 0.8, 52, t("c15_festival"), color=INK2, fontsize=9)
ax.set_ylim(0, 60)
ax.set_xlabel(t("c15_per_s"))
ax.set_ylabel(t("c15_ms"))
title(ax, t("c15_db_title"), t("c15_db_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** Up to 30 orders per second, the two choices are nearly equal. Then the blue curve climbs sharply: with 7 queries per
# order, the database saturates at about 48 orders per second. With the data in the event, it holds up to 83. Above all, **the
# sales themselves slow down**, because of subscribers that nobody needs at that moment.
#
# ### Freshness
#
# Ten seconds after the purchase, a customer corrects the order: two events are on their way. Nothing guarantees that they arrive in
# order. Let us compare three subscribers: one applies the data received, another also checks a **version number** and ignores
# anything older, the last one reads the database again thanks to the key.

# %%
delays = np.geomspace(1, 120, 16)
strategies = (("data", AMBER), ("version", GREEN), ("key", BLUE))
results = {s: np.array([c15.corrected_orders(s, m, np.random.default_rng(4)) for m in delays]) for s, _ in strategies}
fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.3), sharey=True)
for s, color in strategies:
    for k, ax in enumerate(axes):
        ax.plot(delays, results[s][:, k], color=color, ls="--" if (s, k) == ("key", 0) else "-", marker="o", ms=4, label=t(f"c15_s_{s}"))
for ax in axes:
    ax.set_xscale("log")
    ax.set_xticks([1, 3, 10, 30, 100], ["1", "3", "10", "30", "100"])
    ax.set_xlabel(t("c15_delay"))
    ax.set_ylim(-0.04, 1.08)
axes[0].set_ylabel(t("c15_share"))
axes[0].legend(loc="upper left")
title(axes[0], t("c15_stale_a"), t("c15_stale_a_sub"))
title(axes[1], t("c15_stale_b"), t("c15_stale_b_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** On the left, the final state. With data alone, the slower the delivery, the more likely the old version arrives last and
# overwrites the right one: 18% of the corrections are lost for a mean delay of 10 seconds. With a version number, or with the key,
# the final state is always right: this is true *by construction*.
#
# On the right, a nuance that is often forgotten: **the key does not protect from everything**. If the event is processed *before* the
# correction, the subscriber reads the old value, and the e-mail leaves with it. Fast delivery even increases this risk! No payload
# can change that: either accept the correction ("your order has been changed") or wait a little before acting.
#
# | | Key only | Full data |
# |---|---|---|
# | Database load, responsiveness | each subscriber reads again | **no extra read** |
# | Freshness | **a single source** | copies to order (version) |
# | Evolution of the contract | **almost nothing changes** | versions, gradual removal, governance |
# | Stamp coupling, volume | **none** | high if everything is sent |
# | Subscriber without database access | impossible, or a synchronous call | **possible** |
# | Prefer it when | data changes often, low load | high load, separate databases |
#
# The choice is made **event by event**, and nothing forbids the middle position: 12 useful fields and a version number. One must still
# know who is listening, which the broker does not always help to discover.
#
# ## 3. The anaemic event
#
# A venue changes the time of a concert. The event published is `concert_updated`, with the identifier only. Notifications receives it:
# should the customers be warned? Impossible to say. Was the time changed, or a typo fixed in the description? Reading the database only
# gives the *new* value, not what has changed. This is an **anaemic event**: it lacks the context needed to decide.

# %%
d = Diagram(12.6, 4.1, title=t("c15_spec_title"), subtitle=t("c15_spec_sub"))
d.arrow((0.4, 1.75), (12.2, 1.75), style="<|-|>", color="#418523", lw=2)
for i, kind in enumerate(["danger", "blue", "primary", "accent"]):
    b = d.box(1.65 + 3.1 * i, 3.25, t(f"c15_spec_{i}"), w=2.8, h=1.0, kind=kind)
    d.ax.plot([b.x, b.x], [1.75, 2.75], color="#73C251", lw=1, ls=":")
    d.ax.scatter([b.x], [1.75], s=60, color="#2E6218", zorder=5)
    d.text(b.x, 0.9, t(f"c15_spec_n{i}"), fontsize=9)
d.show()

# %% [markdown]
# The key alone suits a **creation** or a **deletion**: the name of the event says it all. For a **modification**, we need at least the
# nature of the change, and most often the values *before* and *after*. The "before" value is precious, because the database usually does
# not keep it.
#
# ## 4. Neither too coarse nor too fine: the swarm of gnats
#
# After the content, the **granularity**. At the door of the venues, each scanned ticket is accepted or refused. The attendance counter
# wants the acceptances; the stewards and the fraud analysis want the refusals. Two designs:
#
# - a single `ticket_scanned` event, with the result inside;
# - two events, `entry_granted` and `entry_refused`.
#
# And at the other extreme, a venue that edits five fields of a concert: should we publish five events, or one?

# %%
fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.4))
useful, useless = zip(*(c15.scans(design) for design in ("coarse", "by_outcome")))
axes[0].bar([0, 1], useful, width=0.5, color=GREEN, label=t("c15_useful"))
axes[0].bar([0, 1], useless, width=0.5, bottom=useful, color=RED, label=t("c15_useless"))
for i in (0, 1):
    axes[0].text(i, useful[i] / 2, fmt(useful[i], 0), ha="center", color="white", fontweight="bold")
axes[0].text(0, useful[0] + useless[0] / 2, fmt(useless[0], 0), ha="center", color="white", fontweight="bold")
axes[0].set_xticks([0, 1], [t("c15_coarse"), t("c15_by_outcome")])
axes[0].set_ylabel(t("c15_deliveries"))
axes[0].legend(loc="upper right")
bars = axes[1].bar([0, 1], [c15.concert_edit(design)[2] for design in ("swarm", "bundle")], width=0.5, color=[RED, GREEN])
annotate_bars(axes[1], bars, "{:,.0f}")
axes[1].set_xticks([0, 1], [t("c15_swarm"), t("c15_bundle")])
axes[1].set_ylabel(t("c15_emails"))
for ax in axes:
    ax.grid(axis="x", visible=False)
title(axes[0], t("c15_gran_a"), t("c15_gran_a_sub"))
title(axes[1], t("c15_gran_b"), t("c15_gran_b_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **On the left**, the event that is too coarse: out of 3,000 deliveries, 1,970 serve no purpose. Each subscriber opens the event, looks
# at the result, and throws it away. Giving a name to each outcome removes this work: **the name of the event already carries the
# decision**.
#
# **On the right**, the opposite excess. Five small events, and each customer receives five e-mails for a single edit. The book calls this
# antipattern the **Swarm of Gnats**: each insect is tiny, the whole is unbearable. Flows become unreadable, and each gnat breeds others.
#
# > **Rule of thumb.** One event per **business outcome**, not per modified field or per validated screen. A check question: "who, in the
# > company, would say this sentence?" People say "the concert has been changed"; they do not say "the poster field has changed".
#
# ## 5. Handling errors without blocking the queue
#
# A partner reseller sends orders in batches. One line contains `3 seats` instead of `3`. In a synchronous call, the caller would receive an
# error. Here, **nobody is waiting**: who should be told?
#
# The **Workflow Event** pattern answers in three steps: *delegate* the error to a specialised service, *contain* the problem so that the
# queue moves on, *repair* and send the message back.

# %%
d = Diagram(13.2, 5.4, title=t("c15_wf_title"), subtitle=t("c15_wf_sub"))
seller = d.person(0.8, 4.2, t("c15_reseller"))
incoming = d.queue(3.6, 4.2, "", w=1.7)
d.text(3.6, 4.72, t("c15_in_queue"))
orders = d.box(6.9, 4.2, t("bb_orders"), w=1.9, kind="primary")
errors = d.queue(9.9, 4.2, "", w=1.5, kind="danger")
d.text(9.9, 4.72, t("c15_err_queue"))
fixer = d.box(9.9, 1.8, t("c15_repairer"), w=2.8, h=1.0, kind="blue")
manual = d.queue(12.3, 3.3, "", w=1.3, kind="danger", slots=3)
d.text(12.3, 3.82, t("c15_dash_queue"))
human = d.person(12.3, 1.0, t("c15_human"))
d.arrow(seller, incoming, ls="--")
d.arrow(incoming, orders, ls="--")
d.arrow(orders, errors, t("c15_faulty"), ls="--", color=RED, text_offset=(0, -0.5))
d.arrow(errors, fixer, ls="--", src="bottom", dst="top")
d.arrow(fixer, incoming, t("c15_resubmit"), ls="--", color=GREEN, src="left", dst="bottom", text_offset=(-1.1, -0.9))
d.arrow(fixer, manual, ls="--", src="right", dst="bottom")
d.arrow(manual, human, ls="--", src="bottom", dst="top")
d.show()

# %% [markdown]
# Let us run this pattern on seven lines. Two are faulty: `3 seats` (repairable by keeping the number) and `two` (a person is needed).

# %%
for keep_order, key in ((False, "c15_order_a"), (True, "c15_order_b")):
    done, human = c15.run_batch(c15.RESELLER_BATCH, keep_order)
    print(t(key, seq=" | ".join(done)))
print(t("c15_order_h", seq=" | ".join(human)))

# %% [markdown]
# Look at account `R-12` in the first version: the **cancellation** (`CANCEL`) goes before the **purchase** (`BUY`), which was under repair.
# The order is lost, and the cancellation refers to a purchase that is not known yet.
#
# The second version sets aside all the messages of an account that has a message under repair, then replays them in order. The other
# accounts are not slowed down. It is more code, and one more state to keep: use it only when order really matters.
#
# What if the consumer did the repair itself, without delegating? Let us simulate 10 messages per second, 1% of them faulty, each needing
# 3 seconds of analysis.

# %%
fig, ax = plt.subplots(figsize=(9.5, 4.3))
bins = np.arange(0, 1801, 20)
for mode, color in (("inline", RED), ("delegate", GREEN)):
    times, delay = c15.error_strategy(mode, np.random.default_rng(3))
    slot = np.digitize(times, bins)
    means = [delay[slot == i].mean() if (slot == i).any() else np.nan for i in range(1, len(bins))]
    ax.plot(bins[:-1] / 60, means, color=color, label=t(f"c15_{mode}"))
    print(t("c15_err_print", name=t(f"c15_{mode}"), mean=fmt(delay.mean(), 2), p95=fmt(np.percentile(delay, 95), 2)))
ax.legend(loc="upper left")
ax.set_ylim(-0.3, 10)
ax.set_xlabel(t("c15_minutes"))
ax.set_ylabel(t("c15_seconds"))
title(ax, t("c15_err_title"), t("c15_err_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** A healthy message waits more than a second and a half on average when the consumer repairs by itself, and less than a tenth
# of a second when it delegates. The total work has not decreased: it has been moved **out of the way** of the healthy messages.
#
# A close relative exists in almost every broker: the **dead letter queue**, where messages that failed several times end up. It contains, but
# does not repair. With nobody watching it, it is organised forgetting.
#
# ## 6. Losing no event
#
# "A message has disappeared" is the most dreaded sentence. Where can it happen? Let us follow an event from Orders to the settlement
# database.

# %%
d = Diagram(13.6, 5.6, title=t("c15_loss_title"), subtitle=t("c15_loss_sub"))
producer = d.box(1.3, 3.7, t("c15_producer"), w=2.0, kind="primary")
d.zone(6.0, 2.9, 3.3, 4.2, t("c15_broker"), kind="accent", fontsize=10)
memory = d.queue(6.0, 3.7, t("c15_broker_mem"), w=2.2)
disk = d.db(6.0, 1.7, t("c15_disk"), w=1.8)
consumer = d.box(10.2, 3.7, t("c15_consumer"), w=2.0, kind="primary")
base = d.db(12.6, 1.4, t("database"), w=1.8)
d.arrow(producer, memory, ls="--")
d.arrow((6.0, 2.95), disk.top)
d.arrow(memory, consumer, ls="--")
d.arrow(consumer, base, src="right", dst="top", curve=-0.3)
d.arrow((9.2, 3.45), (7.15, 3.45), color=NEUTRAL[400], lw=1)
d.text(8.45, 3.12, t("c15_ack"), fontsize=8, fontstyle="italic")
for x, y in ((3.3, 3.7), (6.0, 4.35), (10.2, 4.3), (12.55, 3.0)):
    d.cross(x, y, size=0.17)
d.ax.scatter([8.5], [3.45], marker="*", s=230, color="#EC9C13", zorder=7)
for x, y, key in ((3.2, 4.25, "c15_l1"), (6.0, 5.25, "c15_l2"), (10.2, 5.0, "c15_l3"), (11.55, 2.65, "c15_l4"), (8.75, 2.75, "c15_l5")):
    d.text(x, y, t(key), color=RED if key != "c15_l5" else "#79460C", fontweight="bold")
d.show()

# %% [markdown]
# Each weak point has its protection, and they add up:
#
# 1. **Persistent queue.** The broker writes the event to disk, and finds it again after a restart.
# 2. **Confirmed send** (*synchronous send*). The sender waits for the broker's acknowledgement and sends again if it does not come.
# 3. **Client acknowledge.** By default, an event that is read leaves the queue at once. Here it stays there, reserved, until the consumer
#    confirms.
# 4. **Acknowledge after commit** (*last participant support*). The consumer confirms only once the database transaction is committed.
#
# The theory is appealing. Let us check it: `DurableQueue` is a small hand-written queue, and `loss_campaign` sends 20,000 events
# through it while incidents strike at random (1 to 2 per thousand at each step, deliberately high rates).

# %%
steps = [c15.PROTECTIONS[:k] for k in range(6)]
outcome = np.array([np.mean([c15.loss_campaign(p, np.random.default_rng(seed)) for seed in range(10)], axis=0) for p in steps])
fig, ax = plt.subplots(figsize=(10.5, 4.9))
y = np.arange(6)
for j, (key, color) in enumerate((("c15_lost", RED), ("c15_dup", AMBER))):
    ax.barh(y + 0.4 * j - 0.2, outcome[:, j], height=0.36, color=color, label=t(key))
    for i in range(6):
        ax.text(outcome[i, j] + 4, i + 0.4 * j - 0.2, fmt(outcome[i, j], 0), va="center", fontsize=9, color=color)
ax.set_yticks(y, [t(f"c15_step_{k}") for k in range(6)])
ax.invert_yaxis()
ax.grid(axis="y", visible=False)
ax.legend(loc="lower right")
title(ax, t("c15_ladder_title"), t("c15_ladder_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** Each protection reduces the losses (red), down to zero with the fourth. But look at the amber bars: **duplicates** appear with
# the confirmed send. This is unavoidable. If the acknowledgement is lost, the sender cannot know whether the event arrived; to lose nothing,
# it must send again, hence sometimes send twice. This is called **at least once** delivery.
#
# For Backbeat, a duplicate means paying a venue's share twice. The last row shows the solution, which the book does not discuss in this
# chapter: an **idempotent** consumer, which records the numbers already processed, *in the same transaction* as the write, and ignores
# repetitions. The effect is then that of a single processing.
#
# > **The model ignores** the destruction of the broker's disk, an event that the code always rejects (section 5 is then needed), and the
# > cost: each confirmation adds a round trip. For page-view statistics, one may very well choose to accept losses.
#
# One gap remains, even before the first send: Orders writes to its database, then publishes. If it stops in between, the order exists
# and the event never left. The usual answer is the **transactional outbox**: write the event to a table of the *same* database, in the *same*
# transaction, and let a separate process publish it.
#
# > **Key takeaway.** The content of an event is chosen case by case: the key protects freshness and the contract, the data protects the
# > database and autonomy. A useful event matches a business outcome. An error is delegated so that the queue moves on. And "no loss" can only be
# > guaranteed by accepting duplicates, hence by writing idempotent consumers.
#
# **Next:** [lecture 3, controlling the flow, storing the data, governing](15_lecture_3_control_data_and_governance.ipynb).
