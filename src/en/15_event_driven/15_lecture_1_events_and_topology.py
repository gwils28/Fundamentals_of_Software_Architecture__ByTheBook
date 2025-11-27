# %% [markdown]
# # Chapter 15 - Lecture 1: events and topology
#
# [Version française](../../fr/15_event_driven/15_lecture_1_events_and_topology.ipynb)
#
# So far, a Backbeat module *asked* another one for something and waited for the answer. **Event-driven architecture**
# (EDA) turns this logic around: a module *announces* what has just happened, and those who care react, each at its own
# pace.
#
# To understand it properly, we will write a small event bus by hand, plug Backbeat into it, then measure what is gained
# and what is lost.
#
# Outline:
# 1. The problem: everything that follows a purchase
# 2. Event or message?
# 3. The topology in four parts
# 4. An event bus in forty lines
# 5. Responsiveness and performance: two different things
# 6. When a processor goes down, when the load rises
# 7. Broadcasting, and preparing the future
# 8. The poison event trap
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 15. The text, figures,
# data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import backbeat, sim
from archkit import ch15_event_driven as c15
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, RED, LIGHT, INK2
set_style()

# %% [markdown]
# ## 1. The problem: everything that follows a purchase
#
# At the "network" stage, Backbeat runs on five domain services (chapter 14). A purchase triggers a series of tasks:
# charge the card, issue the tickets, send the e-mail, record the share owed to the venue, update the statistics. The
# Orders service calls them **one after the other**, and the customer waits in front of the screen until the last one.
#
# But what does the customer really need to be there for? The seats and the payment. The rest can happen within the next
# second, without them.

# %%
fig, axes = plt.subplots(1, 2, figsize=(13.5, 4.3))
d = Diagram(8, 4.6, title=t("c15_chain"), ax=axes[0])
who, buy = d.person(0.6, 3.5, t("customer")), d.box(2.4, 3.5, t("bb_orders"), w=1.7, kind="primary")
d.arrow(who, buy)
previous = buy
for name, x, y in (("tickets", 4.7, 3.5), ("notifications", 6.95, 3.5), ("settlement", 6.95, 1.9), ("reporting", 4.7, 1.9)):
    box = d.box(x, y, t("bb_" + name), w=1.75, kind="blue")
    d.arrow(previous, box)
    previous = box
d.note(4, 0.5, t("c15_waits_all"))
d.check()
d = Diagram(8, 4.6, title=t("c15_events"), ax=axes[1])
who, buy = d.person(0.6, 2.4, t("customer")), d.box(2.2, 2.4, t("bb_orders"), w=1.7, kind="primary")
topic = d.queue(4.25, 2.4, "order_paid", w=1.4)
d.arrow(who, buy)
d.arrow(buy, topic, ls="--")
for name, y in (("tickets", 3.8), ("settlement", 2.4), ("reporting", 1.0)):
    d.arrow(topic, d.box(6.8, y, t("bb_" + name), w=1.75, kind="primary"), ls="--", src="right", dst="left")
d.note(3.0, 0.5, t("c15_waits_sale"))
d.check()
fig.tight_layout()
plt.show()

# %% [markdown]
# On the left, the **request-based model**: someone knows all the steps and chains them. On the right, the **event-based
# model**: Orders announces "this order is paid" (`order_paid`) and stops there. Three processors have chosen to listen to
# that announcement, and they work at the same time.
#
# The two models answer different needs. "Show me my tickets for the last six months" is a **request**: we want a precise
# answer, right now. "A ticket has just been sold" is an **event**: the question is who should react.
#
# ## 2. Event or message?
#
# Both travel through similar pipes, and they are often confused. The difference lies in the **intention**.

# %%
fig, axes = plt.subplots(1, 2, figsize=(13.5, 3.9))
d = Diagram(8, 4.0, title=t("c15_evt_panel"), ax=axes[0])
topic = d.queue(4.0, 2.2, t("c15_topic"), w=1.7)
d.arrow(d.box(1.2, 2.2, t("bb_orders"), w=1.7, kind="primary"), topic, "order_paid", ls="--")
for name, y in (("tickets", 3.5), ("settlement", 2.2), ("reporting", 0.9)):
    d.arrow(topic, d.box(6.9, y, t("bb_" + name), w=1.75, kind="primary"), ls="--", src="right", dst="left")
d.check()
d = Diagram(8, 4.0, title=t("c15_msg_panel"), ax=axes[1])
queue = d.queue(4.0, 2.2, t("c15_queue"), w=1.7)
sender, receiver = d.box(1.2, 2.2, t("bb_tickets"), w=1.7, kind="primary"), d.box(6.9, 2.2, t("bb_notifications"), w=1.75, kind="primary")
d.arrow(sender, queue, "send_email", ls="--")
d.arrow(queue, receiver, ls="--")
d.arrow(receiver, sender, t("c15_reply"), ls="--", curve=-0.35, src="bottom", dst="bottom", text_offset=(0, -0.42))
d.check()
fig.tight_layout()
plt.show()

# %% [markdown]
# | | Event | Message |
# |---|---|---|
# | What it says | something **has happened** (`order_paid`) | something **must be done** (`send_email`) |
# | Reply expected | usually none | often yes |
# | Receivers | everyone interested, possibly nobody | only one |
# | Channel | topic, stream: publish and subscribe | queue: point to point |
# | Who knows whom | the sender does not know the subscribers | the sender knows whom it is talking to |
#
# A simple test: look at the verb. A past participle ("paid", "issued") signals an event; an imperative ("send", "refund")
# signals a message. The pipe changes nothing: the announcement "the concert is starting, switch off your phones" is
# broadcast to the whole room and yet it is an **order**, hence a message.
#
# > **Why it matters.** A `send_email` published on a topic is only a call in disguise: the sender has already decided what
# > the other one must do. Decoupling only exists when you publish *facts*.
#
# ## 3. The topology in four parts
#
# - The **initiating event** starts everything: here, the customer submits the purchase (`purchase_submitted`).
# - The **broker** carries events in **channels**, one per type of fact.
# - An **event processor** reacts to one type of event and performs a specific task.
# - **Derived events** are those that the processors publish in turn, to say what they have done.

# %%
d = Diagram(14.4, 5.6, title=t("c15_anat_title"), subtitle=t("c15_anat_sub"), scale=0.8)
d.zone(7.9, 1.25, 12.2, 2.1, t("c15_broker"), kind="accent", fontsize=10)
who = d.person(0.8, 1.25, t("customer"))
q = {name: d.queue(x, 1.35, name, w=1.7, slots=3) for name, x in
     (("purchase_submitted", 3.2), ("order_paid", 6.3), ("ticket_issued", 9.4), ("email_sent", 12.5))}
p = {name: d.box(x, 4.3, t("bb_" + name), w=1.9, kind="primary") for name, x in
     (("orders", 3.2), ("settlement", 5.3), ("reporting", 7.4), ("tickets", 9.5), ("notifications", 12.5))}
d.arrow(who, q["purchase_submitted"], ls="--")
for a, b in (("purchase_submitted", "orders"), ("order_paid", "settlement"), ("order_paid", "reporting"),
             ("order_paid", "tickets"), ("ticket_issued", "notifications")):
    d.arrow(q[a], p[b], ls="--", src="top", dst="bottom")
for a, b in (("orders", "order_paid"), ("tickets", "ticket_issued"), ("notifications", "email_sent")):
    d.arrow((p[a].x + 0.35, p[a].y - 0.4), (q[b].x + (0.3 if a == "notifications" else -0.45), q[b].y + 0.3), ls="--", color="#C57D11")
d.text(0.95, 2.45, t("c15_initiating"), fontstyle="italic", color="#79460C")
d.text(10.95, 1.35, t("c15_derived"), fontstyle="italic", color="#79460C")
d.show()

# %% [markdown]
# **Reading.** Follow the amber arrows: they are the publications. The grey arrows are the reads. Nobody calls anybody.
# Orders does not know that Settlement exists, and vice versa: each one only knows the **name of an event**.
#
# This organisation without a leader is called **choreography**: each dancer knows the part and reacts to the others. A
# relay race is a good image: once the baton is passed, the runner is free for another race. Lecture 3 presents the other
# possible organisation, with a **mediator**.
#
# A real architecture often has several brokers, one per large domain, so that a failure does not hit everyone
# (chapter 20).
#
# ## 4. An event bus in forty lines
#
# The module `archkit/ch15_event_driven.py` contains a minimal bus, `EventBus`. It remembers the subscriptions, puts events
# in a channel, and delivers them. Here is how it is used, reduced to the essentials.

# %%
bus = c15.EventBus()
bus.subscribe("order_paid", "tickets", lambda event: [("ticket_issued", event.payload)])
bus.subscribe("ticket_issued", "notifications", lambda event: [("email_sent", event.payload)])
bus.publish("order_paid", {"order_id": "BB-2048"})
bus.run()
for event in bus.published:
    print(event.id, event.type, event.payload, "<-", event.cause)

# %% [markdown]
# A processor is a function: it receives an event and returns the list of derived events. Notice the `cause` field, shown on
# the right: each event keeps the number of the one that led to it. Without this thread, it would be impossible to
# reconstruct what happened. **It is the first thing to plan for in a real system.**
#
# Let us now plug in the whole of Backbeat, described by the `PURCHASE_FLOW` table, and draw the resulting tree.

# %%
bus = c15.bus_from(c15.PURCHASE_FLOW)
bus.publish("purchase_submitted", {"order_id": "BB-2048"})
bus.run()
c15.draw_trace(bus, t("c15_trace_title"), t("c15_trace_sub"))
print(t("c15_ignored", names=", ".join(bus.ignored())))

# %% [markdown]
# The customer clicked once; the system produced six events. Three of them interest nobody for now. Is that waste? Section 7
# will show that it is an investment.
#
# ## 5. Responsiveness and performance: two different things
#
# One often reads that "asynchronous is faster". That is imprecise. Let us compare three ways of doing the same work, with
# Backbeat's durations and without any queueing.

# %%
modes = ("chain", "parallel", "events")
fig, axes = plt.subplots(3, 1, figsize=(10.5, 6.6), sharex=True)
for ax, mode in zip(axes, modes):
    rows, wait = c15.purchase_timeline(mode)
    for i, (step, start, end) in enumerate(rows):
        ax.barh(i, end - start, left=start, height=0.62, color=BLUE if end <= wait else GREEN)
        late = start >= 200
        ax.text(start - 5 if late else end + 5, i, t("bb_" + step), ha="right" if late else "left", va="center",
                fontsize=8.5, color=INK2)
    ax.axvline(wait, color=AMBER, lw=2.2)
    ax.text(wait + 5, -1.1, t("c15_wait_ms", ms=wait), color=AMBER, fontsize=9.5, fontweight="bold", va="center")
    ax.set_ylim(5.6, -1.7)
    ax.set_xlim(0, 540)
    ax.set_yticks([])
    ax.set_ylabel(t(f"c15_m_{mode}"), fontsize=9.5)
    ax.grid(axis="y", visible=False)
axes[-1].set_xlabel(t("c15_ms"))
title(axes[0], t("c15_gantt_title"), t("c15_gantt_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** In blue, the work that the customer waits for; in green, the work done without them.
#
# - Moving from the chain to the **parallel** version improves **performance**: everything ends at 305 ms instead of 430.
# - Moving from the parallel version to **events** improves **responsiveness**: the customer has an answer at 200 ms instead
#   of 305. But the whole work still ends at 305 ms!
#
# The event speeds up no processing at all. It **answers earlier**, and the price is clear: the answer says "your order is
# paid", no longer "your ticket is issued". It is a promise. If issuing the ticket fails later, the customer is no longer there
# to be told: another way must be found.
#
# > **Keep in mind.** Always ask: *what does the user need before closing the page?* That part stays synchronous. The rest can
# > become an event.
#
# ## 6. When a processor goes down, when the load rises
#
# The real gain shows on bad days. Suppose 8 purchases per second, and the e-mail service down for five minutes. In the
# synchronous chain, the purchase fails (we assume that no fallback was programmed). With events, the e-mails wait in the queue.

# %%
arrivals, finish = c15.email_outage(np.random.default_rng(1))
down = (arrivals >= 600) & (arrivals < 900)
grid = np.arange(0, 1801, 5.0)
waiting = c15.backlog(arrivals, finish, grid)
fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.3))
accepted = {"c15_m_events": (arrivals, GREEN), "c15_m_chain": (arrivals[~down], BLUE)}
for key, (times, color) in accepted.items():
    axes[0].plot(grid / 60, np.searchsorted(times, grid), color=color)
axes[0].text(20.5, 11600, t("c15_m_events"), color=GREEN, ha="right")
axes[0].text(21.5, 6700, t("c15_m_chain"), color=BLUE)
axes[0].annotate(t("c15_lost_sales", n=fmt(down.sum(), 0)), (15, 4750), (15.6, 3000), color=RED, fontsize=9.5)
axes[1].plot(grid / 60, waiting, color=GREEN)
for ax in axes:
    ax.axvspan(10, 15, color=LIGHT, zorder=0)
    ax.set_xlabel(t("c15_minutes"))
axes[0].set_ylabel(t("c15_accepted"))
axes[1].set_ylabel(t("c15_waiting"))
title(axes[0], t("c15_out_a_title"), t("c15_out_a_sub"))
title(axes[1], t("c15_out_b_title"), t("c15_out_b_sub"))
fig.tight_layout()
plt.show()
normal = grid[(grid > 900) & (waiting < 5)][0]
print(t("c15_out_print", n=fmt(down.sum(), 0), peak=fmt(waiting.max(), 0), m=fmt((normal - 900) / 60, 1)))

# %% [markdown]
# **Reading.** On the left, the synchronous chain loses nearly 2,400 sales because a *secondary* service is down. The two
# services were in fact a single block: in the vocabulary of chapter 7, a synchronous call joins them into **one quantum**,
# with the availability of the weaker one. The event separates them.
#
# On the right, the bill: at worst, nearly 2,400 customers have paid without receiving their e-mail, and another 4.6 minutes
# are needed after the repair to get back to normal. The queue acted as a **shock absorber**.
#
# The other bad day is a good day: the opening of a big sale. A processor that is too slow can be multiplied: several
# **competing consumers** read the same queue.

# %%
rng = np.random.default_rng(5)
rate = backbeat.sale_opening(c15.NORMAL_PURCHASES, c15.PEAK_PURCHASES, opens_at=300, decay=300)
arrivals = sim.varying_arrivals(rate, c15.PEAK_PURCHASES, 1800, rng)
services = sim.lognormal_times(backbeat.SERVICE_MS["notifications"] / 1000, 0.5, len(arrivals), rng)
fig, ax = plt.subplots(figsize=(9, 4.3))
for n, key, color, x in ((1, "c15_one_consumer", BLUE, 9), (2, "c15_two_consumers", GREEN, 14)):
    waiting = c15.backlog(arrivals, sim.fifo_queue(arrivals, services, servers=n).finish, grid)
    ax.plot(grid / 60, waiting, color=color)
    ax.text(x, waiting.max() + 25, t(key, n=fmt(waiting.max(), 0)), color=color, fontsize=9.5)
ax.set_ylim(-60, 1450)
ax.set_xlabel(t("c15_minutes"))
ax.set_ylabel(t("c15_waiting"))
title(ax, t("c15_scale_title"), t("c15_scale_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** One consumer handles about $1/0.06 \approx 16.7$ e-mails per second. The peak brings 30: more than a thousand
# pile up, and some customers wait more than a minute. With two consumers, the capacity (33) exceeds the peak and the queue
# stays almost empty.
#
# Two important remarks:
#
# - we multiplied **one** processor only, without touching the others or Orders;
# - the length of the queue is an excellent signal for adding or removing consumers automatically. It says *how late we are*,
#   which processor usage does not say.
#
# The limit lies elsewhere: if all these consumers write to the same database, the database will saturate (lecture 3).
#
# ## 7. Broadcasting, and preparing the future
#
# The sender does not know who is listening. This ignorance has a name: **semantic decoupling**. Its most useful consequence:
# a behaviour can be added **without changing what exists**.
#
# Marketing asks which e-mails are really sent. Notifications already published `email_sent`, which nobody listened to.

# %%
d = Diagram(12.5, 3.6, title=t("c15_ext_title"), subtitle=t("c15_ext_sub"))
d.zone(4.35, 1.85, 8.5, 2.5, t("c15_unchanged"))
first = d.queue(1.3, 1.8, "ticket_issued", w=1.6)
mail = d.box(4.2, 1.8, t("bb_notifications"), w=2.1, kind="primary")
sent = d.queue(7.2, 1.8, "email_sent", w=1.6)
new = d.box(11.0, 1.8, t("c15_new"), w=2.3, h=1.0, kind="accent", ls="--")
d.arrow(first, mail, ls="--")
d.arrow(mail, sent, ls="--")
d.arrow(sent, new, ls="--")
d.show()

# %%
bus.subscribe("email_sent", "email_tracking", lambda event: [])
print(t("c15_ignored", names=", ".join(bus.ignored())))

# %% [markdown]
# One line, and no other processor was redeployed. The book calls these announcements without an audience **extensible derived
# events**. They are the reason for the five stars of this style in evolvability (lecture 3).
#
# Still, do not publish *just anything* in the hope that it will be useful: each published event is a **contract**, and a
# contract needs maintenance. A good rule: publish the outcome of a business task ("e-mail sent"), not its technical details
# ("connection to the server opened").
#
# ## 8. The poison event trap
#
# Since nobody sees the whole picture, nobody sees the loops either. Here is a plausible mistake:
#
# - a cancellation (`order_cancelled`) makes Seating release seats (`seats_released`);
# - Catalogue, informed, adjusts the quota on sale (`quota_adjusted`);
# - Seating also listens to `quota_adjusted`... and announces released seats again.
#
# Each rule is reasonable. Together, they turn for ever. The book calls it a **poison event**.

# %%
fixed = {**c15.POISON_FLOW, "seating": {"order_cancelled": ["seats_released"], "quota_adjusted": []}}
fig, ax = plt.subplots(figsize=(8.5, 4.1))
for flow, key, color in ((c15.POISON_FLOW, "c15_p_bad", RED), (fixed, "c15_p_good", GREEN)):
    bus = c15.bus_from(flow)
    bus.publish("order_cancelled")
    bus.run()
    hops = np.array([e.hops for e in bus.published])
    steps = np.arange(31)
    total = [(hops <= h).sum() for h in steps]
    ax.step(steps, total, where="post", color=color)
    ax.text(29.5, total[-1] + 1.5, t(key), color=color, ha="right" if flow is fixed else "center", va="bottom")
ax.set_ylim(0, 54)
ax.set_xlabel(t("c15_hops"))
ax.set_ylabel(t("c15_cum_events"))
title(ax, t("c15_poison_title"), t("c15_poison_sub"))
fig.tight_layout()
plt.show()
for loop in c15.poison_loops(c15.POISON_FLOW):
    print(t("c15_loop_found", loop=" -> ".join(loop)))

# %% [markdown]
# The red curve only stops at 30 because our bus refuses longer chains (`max_hops`). In a real system it would go on, with an
# e-mail to the customer at each turn.
#
# Three complementary protections:
#
# 1. **At design time**: a processor that reacts to a consequence of its own work does not publish it again.
# 2. **In the integration pipeline**: describe who listens and who publishes what, then look for cycles in that graph. This is
#    what `poison_loops` does; it found the loop without running anything.
# 3. **At run time**: carry a hop counter in the event and raise an alert beyond a threshold.
#
# ## Interim balance
#
# | What we gain | What we pay |
# |---|---|
# | A quick answer to the user | A promise to keep later, **eventual** consistency |
# | A secondary failure no longer blocks the sale | A delay to monitor and to catch up |
# | Each processor scales alone | One more broker to operate |
# | Reactions are added without touching what exists | Nobody sees the full flow, loops hide |
#
# > **Key takeaway.** An event announces a fact; a message gives an order. Event-driven architecture assembles an initiating
# > event, a broker, processors and derived events. Asynchrony improves responsiveness, not the duration of the work. It isolates
# > failures and absorbs peaks, in exchange for a promise that someone must make sure is kept.
#
# **Next:** [lecture 2, what to put in an event, and how not to lose it](15_lecture_2_payloads_errors_and_data_loss.ipynb).
