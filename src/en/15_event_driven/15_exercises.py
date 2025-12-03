# %% [markdown]
# # Chapter 15 - Exercises
#
# [Version française](../../fr/15_event_driven/15_exercises.ipynb)
#
# Part A answers the discussion questions that the book asks for this chapter (rephrased here). Part B offers original
# exercises on Backbeat, which follow the plan **problem, reminders, solution, check, key takeaway**. Try on your own first, then
# read on.
#
# | Exercise | Subject | Notion |
# |---|---|---|
# | A1 to A9 | Questions from the book | events, derived events, traps, losses |
# | B1 | Event or message? Eight sentences | intention, naming |
# | B2 | Finding and cutting a loop | poison event |
# | B3 | Choosing the content of `concert_rescheduled` | key, data, anaemia |
# | B4 | How long to catch up after an outage? | queue, consumers |
# | B5 | The auction of the last seats | order, parallelism |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch15_event_driven as c15
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, GREEN, BLUE, RED
set_style()

# %% [markdown]
# ## Part A - Questions from the book
#
# **A1. Name four differences between an event and a message.**
#
# 1. *Meaning*: an event states a past fact, a message asks for an action or a piece of information.
# 2. *Reply*: an event usually expects none, a message often does.
# 3. *Receivers*: an event is broadcast to all the subscribers, a message targets a single receiver.
# 4. *Channel*: a topic, a stream or a notification service for the event; a queue for the message.
#
# **A2. What is the difference between an initiating event and a derived event?**
#
# The initiating event comes from outside the flow and starts it: the customer submits the purchase. Derived events are published by the
# processors, as a consequence of what they did: order paid, ticket issued. A flow has one initiating event and as many derived ones as needed.
#
# **A3. What is a poison event?**
#
# A derived event that processors send back to each other for ever: A publishes, B reacts and publishes, which makes A react again. Mind the
# vocabulary: in the world of queues, a "poison message" also means a message that the consumer never manages to process. It is not the same
# problem.
#
# **A4. Can a processor publish several derived events? Why would you want that?**
#
# Yes. It is useful when the processing has several **outcomes** that interest different audiences: `entry_granted` or `entry_refused`. Each
# subscriber only receives what concerns it, without opening the event. It is also useful when one action produces two distinct facts.
#
# **A5. Why publish an event that nobody listens to?**
#
# To leave a hook. The day a need appears, a subscriber is added without changing or redeploying the sender. This is the mechanism behind the
# evolvability of the style. The cost is low, but not zero: it is one more contract to maintain.
#
# **A6. What are the drawbacks of asynchronous processing?**
#
# The customer receives a promise, not a result. Errors occur when nobody is waiting any more. Data is only eventually consistent. The order and
# the end of the processing are hard to know, and tests are more delicate. Finally, a broker must be operated, queues monitored, duplicates handled.
#
# **A7. What is the swarm of gnats, and why should it be avoided?**
#
# It is an antipattern: a processor publishes a crowd of tiny events for a single action. The system fills up with traffic, reactions multiply (five
# e-mails instead of one in lecture 2) and the flow becomes impossible to understand. Remedy: a single event per business outcome, with the values
# before and after.
#
# **A8. Give two main reasons for the responsiveness and good performance of the style.**
#
# **Asynchronous** communication frees the caller at once, and independent processors work in **parallel**. In addition, the consumers of a queue can be
# multiplied when the load rises. A reminder from lecture 1: asynchrony improves responsiveness, parallelism improves the total duration.
#
# **A9. Which techniques avoid losing a message, when sending and when receiving?**
#
# When sending: a **persistent** queue and a **send confirmed** by the broker. When receiving: **client acknowledge**, which keeps the message
# reserved until it is processed. When writing: a committed database transaction, and only then the acknowledgement (*last participant support*). For
# subscribers that are sometimes absent: **durable** subscriptions. To be completed with idempotent consumers, because these techniques produce
# duplicates.

# %% [markdown]
# ## Part B - Exercises on Backbeat
#
# ### Exercise B1 - Event or message?
#
# **Problem.** Classify these sentences, and correct those whose form betrays their substance.
#
# 1. "The concert of 14 June is cancelled."
# 2. "Refund order BB-2048."
# 3. "Which seats are left in row F?"
# 4. "The Blue Hall venue has opened its doors."
# 5. "To all venues: update your ticket scanners before Friday."
# 6. `email_must_be_sent`
# 7. `payment_refused`
# 8. `refund_order_requested`
#
# **Reminders.** The verb is the main clue; the means of transport is not one.

# %% [markdown]
# **Solution.**
#
# | # | Nature | Why |
# |---|---|---|
# | 1 | Event | an accomplished fact, which interests many people |
# | 2 | Message (command) | an order, a single receiver |
# | 3 | Message (query) | a question, which expects an answer |
# | 4 | Event | a fact |
# | 5 | Message | broadcast to all, but still an order |
# | 6 | Message in disguise | the sender has decided the action; prefer `ticket_issued`, and let Notifications judge |
# | 7 | Event | an outcome of the payment |
# | 8 | Ambiguous | a fact if the *customer* asked for a refund; an order in disguise if a service demands it |
#
# **Check.** For sentence 8, ask: "would the sender be surprised if nobody reacted?" If so, it is a message.
#
# > **Key takeaway.** A past participle is not enough to make an event. What matters is **who decides** on the reaction: the sender (message) or the
# > subscriber (event).
#
# ### Exercise B2 - Finding and cutting a loop
#
# **Problem.** Backbeat adds a waiting list. When seats are released, Orders creates a provisional order for the first customer on the list; if it is
# not paid in time, it is cancelled; the cancellation releases seats... The system is described below. Is there a loop? Is it necessarily a mistake? How can
# it be made safe?
#
# **Reminders.** A loop is a cycle of the graph event → processor → event. `poison_loops` looks for them.

# %%
waiting_list = {
    "seating": {"order_cancelled": ["seats_released"]},
    "orders": {"seats_released": ["order_held"], "payment_timed_out": ["order_cancelled"]},
    "payments": {"order_held": ["order_paid", "payment_timed_out"]},
    "tickets": {"order_paid": ["ticket_issued"]},
}
print(t("c15_x_loop", loops=c15.poison_loops(waiting_list)))
d = Diagram(13, 5.4, title=t("c15_x_loop_title"), subtitle=t("c15_x_loop_sub"))
event_xy = {"order_cancelled": (1.5, 4.4), "seats_released": (6.5, 4.4), "order_held": (11.5, 4.4), "payment_timed_out": (6.5, 2.6),
            "order_paid": (11.5, 0.7), "ticket_issued": (4.0, 0.7)}
boxes = {e: d.box(*xy, e, w=2.3, h=0.6, kind="accent", mono=True, fontsize=9) for e, xy in event_xy.items()}
loop = set(c15.poison_loops(waiting_list)[0])
for name, x, y, inputs, outputs in (("seating", 4.0, 4.4, ["order_cancelled"], ["seats_released"]), ("orders", 9.0, 4.4, ["seats_released"], ["order_held"]),
                                    ("payments", 11.5, 2.6, ["order_held"], ["payment_timed_out", "order_paid"]),
                                    ("orders", 1.5, 2.6, ["payment_timed_out"], ["order_cancelled"]), ("tickets", 7.7, 0.7, ["order_paid"], ["ticket_issued"])):
    box = d.box(x, y, t("bb_" + name), w=1.7, h=0.7, kind="primary")
    for e in inputs:
        d.arrow(boxes[e], box, ls="--", color=RED if e in loop else None, lw=2 if e in loop else 1.4)
    for e in outputs:
        d.arrow(box, boxes[e], ls="--", color=RED if e in loop else None, lw=2 if e in loop else 1.4)
d.show()

# %% [markdown]
# **Solution.** Yes, there is a loop of four events: cancellation, seats released, provisional order, payment timed out.
#
# It is **not necessarily wrong**: offering the seat to the next customer is precisely the goal. The difference with the case of the lecture is that it *can*
# stop, as soon as someone pays or the list is empty. But nothing guarantees it.
#
# To make it safe, an **explicit stopping condition** is needed: each turn consumes a customer from the list, a seat is offered only five times, or we stop on
# the eve of the concert. Add a counter to the event, and an alert when it is high.
#
# **Check.** If `payment_timed_out` is removed from the table, the tool finds nothing any more. An automatic check should therefore accept a list of
# **approved loops**, with their stopping condition written next to them.
#
# > **Key takeaway.** A cycle in the graph is a *question*, not a verdict. The question is: "what decreases at each turn?" If the answer is
# > "nothing", the loop is poisoned.
#
# ### Exercise B3 - Choosing the content of `concert_rescheduled`
#
# **Problem.** A concert with 400 seats changes its time. Three processors react: Notifications writes to the 400 customers (it needs the times before and
# after), Tickets regenerates the 400 tickets, Reporting records the change. Compare four contents: the key only, the key with before/after, the full
# concert record, and the record with the 400 customers. Assume one read for the record, and one for the list of customers.
#
# **Reminders.** A read avoided is a gain; a useless field is a coupling. And the database does not keep the old time.

# %%
key = {"concert_id": "K-311"}
change = {"concert_start": {"before": "2031-06-14T20:30", "after": "2031-06-14T21:00"}}
order = c15.full_order()
sheet = {k: v for k, v in order.items() if k.startswith(("concert_", "venue_"))}
people = [{"name": order["buyer_name"], "email": order["buyer_email"], "order": f"BB-{i}"} for i in range(400)]
options = {"key": (key, 5), "change": ({**key, **change}, 2), "sheet": ({**sheet, **change}, 2), "people": ({**sheet, **change, "holders": people}, 0)}
for name, (content, reads) in options.items():
    print(t("c15_x_pay", name=name, bytes=fmt(c15.size(content), 0), reads=reads))

# %% [markdown]
# **Solution.** Let us count the reads. With the key only: one record for each of the three processors (3), and a list of customers for Notifications and
# Tickets (2), hence 5. As soon as the change is in the event, only the two lists remain. With the customers included, none.
#
# - The **key only** must be ruled out: the event is **anaemic**. Even with 5 reads, Notifications will never know the old time.
# - The version with **the 400 customers** saves two reads, at a moment without urgency. It carries **personal data** to all the subscribers, present and
#   future, and it is out of date as soon as a ticket is resold.
# - The right choice is therefore **the key with before/after**. The full record avoids no further read and adds coupling.
#
# **Check.** The chosen event weighs about a hundred bytes and is enough to decide. Test: can each subscriber answer "am I concerned, and by what?" without
# asking anything? Yes.
#
# > **Key takeaway.** The trade-off is not only between size and reads: there is also what **can never be found again** (the old time) and what **should not be
# > broadcast** (the addresses).
#
# ### Exercise B4 - How long to catch up after an outage?
#
# **Problem.** In lecture 1, e-mail goes down for 5 minutes, at 8 purchases per second, with one consumer at 60 ms per e-mail.
#
# a) Compute the catch-up time observed (4.6 minutes).
# b) What happens with 2 consumers? With only 1 at 16 purchases per second?
# c) We want to catch up in less than a minute. How many consumers are needed?
#
# **Reminders.** The accumulated delay is $\lambda D$ (rate times duration of the outage). It is absorbed at speed $c/s - \lambda$, the unused capacity.

# %%
for n in (1, 2, 3, 4):
    print(t("c15_x_catch", n=n, m=fmt(c15.catch_up_time(8, 300, n, 0.06) / 60, 1)))
rates = np.linspace(1, 40, 400)
fig, ax = plt.subplots(figsize=(8.8, 4.2))
for n, color in ((1, RED), (2, BLUE), (3, GREEN)):
    minutes = np.array([c15.catch_up_time(r, 300, n, 0.06) for r in rates]) / 60
    ax.plot(rates, np.where(minutes < 30, minutes, np.nan), color=color)
    ax.plot(8, c15.catch_up_time(8, 300, n, 0.06) / 60, "o", color=color, ms=7)
    ax.text(rates[minutes < 14][-1] - 0.6, 14, f"c = {n}", color=color, ha="right", fontsize=10)
ax.set_ylim(0, 17)
ax.set_xlabel(t("c15_per_s"))
ax.set_ylabel(t("c15_x_minutes"))
title(ax, t("c15_x_catch_title"), t("c15_x_catch_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.**
#
# a) Delay: $8 \times 300 = 2{,}400$ e-mails. Free capacity: $16.7 - 8 = 8.7$ per second. Catch-up: $2{,}400 / 8.7 \approx 277$ s, that is 4.6
# minutes.
#
# b) With 2 consumers, the free capacity becomes $33.3 - 8 = 25.3$: it almost triples, and the catch-up time falls to 1.6 minutes. At 16 purchases per second
# and a single consumer, only 0.7 e-mail per second of margin is left: two hours.
#
# c) A margin of $8 \times 300 / 60 = 40$ per second is needed, hence a capacity of 48: $48 \times 0.06 = 2.9$, that is **3** consumers. The table confirms it: 1.0
# minute, right at the limit. Four give a real margin.
#
# **Check.** The simulation of the lecture, with its random durations, also gave 4.6 minutes.
#
# > **Key takeaway.** What counts after an outage is not the capacity, but the **capacity left over**. A system sized "just enough" for everyday use never catches up.
#
# ### Exercise B5 - The auction of the last seats
#
# **Problem.** Inspired by the auction case of the book. Backbeat auctions the last 40 seats of a festival. At each bid, `bid_placed` is published; a processor
# displays the last one received, since bids only go up. Many customers have an automatic bid, which answers a rival's bid at once. To bear the load, the consumers
# are multiplied. The next day, customers complain: the site displayed a price lower than their bid. Explain, measure, correct.
#
# **Reminders.** Competing consumers do not all go at the same speed. The order of reading is not the order of writing.

# %%
bids = c15.bidding_duels()
best = max(amount for _, amount in bids)
workers = np.arange(1, 9)
fig, ax = plt.subplots(figsize=(8.8, 4.2))
for by_seat, key, color in ((False, "c15_x_any", RED), (True, "c15_x_seat", GREEN)):
    wrong = [np.mean([sum(v != best for v in c15.auction(bids, n, by_seat, np.random.default_rng(seed)).values())
                      for seed in range(50)]) for n in workers]
    ax.plot(workers, wrong, color=color, marker="o", label=t(key))
ax.set_xticks(workers)
ax.set_xlabel(t("c15_x_ncons"))
ax.set_ylabel(t("c15_x_wrong"))
ax.legend(loc="center right")
title(ax, t("c15_x_auc_title"), t("c15_x_auc_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** Two bids on the same seat go to two consumers. The second one finishes before the first: the bid of €95 is displayed, then the bid of €90
# overwrites it. From three consumers on, more than one seat in four is wrongly displayed. With a single consumer, the order is respected, but the load cannot be
# borne.
#
# The correction (in green): **distribute by seat**. All the bids on one seat go to the same consumer, in order. Parallelism between seats is kept. This is the
# idea of *partitions* in log-type brokers.
#
# Other valid answers: accept a write only if it is **higher** than the displayed value (the operation becomes insensitive to order), or compare version
# numbers. The first is even better here: it does not depend on the broker.
#
# **And does the style fit?** Yes: a bid is a *fact*, many reactions follow from it (display, history, tracking of the bidders), and traffic explodes in the last
# minutes. Only one step deserves synchronous processing: telling the bidder whether the bid is accepted.
#
# **Check.** The green curve stays at zero whatever the number of consumers. Limit: if all the bids target **a single** star seat, only one consumer works, and
# parallelism no longer helps.
#
# > **Key takeaway.** Multiplying the consumers sacrifices the global order. Decide **on which key** order matters (the seat, the account, the order), and guarantee
# > only that one.
#
# **Back to lectures** [1](15_lecture_1_events_and_topology.ipynb), [2](15_lecture_2_payloads_errors_and_data_loss.ipynb) and
# [3](15_lecture_3_control_data_and_governance.ipynb).
