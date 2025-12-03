# %% [markdown]
# # Chapter 15 - Lecture 3: controlling the flow, data and governance
#
# [Version française](../../fr/15_event_driven/15_lecture_3_control_data_and_governance.ipynb)
#
# In a choreography, nobody is in charge. That is its strength, and it becomes awkward as soon as simple questions are asked:
# *where does order BB-2048 stand? who resumes the work after a failure? what becomes of this system if a database stops?* This last
# lecture answers these questions, then draws up the balance sheet of the style.
#
# Outline:
# 1. Asking a question through messages
# 2. The mediator: a conductor for the delicate cases
# 3. Where should the data live?
# 4. The cloud and the common risks
# 5. Governing: three checks that really run
# 6. Which teams?
# 7. Balance: the scorecard, when to adopt the style, where it is heading
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 15. The text, figures,
# data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import networkx as nx
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from archkit import styles
from archkit import ch15_event_driven as c15
from archkit.diagrams import Diagram, Sequence
from archkit.plotting import set_style, title, suptitle, annotate_bars, GREEN, BLUE, PLUM, RED, INK2, BG, NEUTRAL, PRIMARY
set_style()

# %% [markdown]
# ## 1. Asking a question through messages
#
# Publish and forget is not always enough. Before charging the card, Orders must know whether the seats are still free. It needs an
# answer **now**. It can get one without leaving the world of messages, with the **request-reply** pattern: one queue for the questions, one
# queue for the answers.
#
# A difficulty appears at once: a hundred buyers ask questions at the same time, and the answers come back in any order. Each reply
# therefore carries a **correlation id**, a copy of the id of the question.

# %%
s = Sequence([t("bb_orders"), t("c15_req_queue"), t("bb_seating"), t("c15_rep_queue")], title=t("c15_seq_title"),
             subtitle=t("c15_seq_sub"), width=13, kinds=["primary", "accent", "primary", "accent"], step=0.68)
s.send(0, 1, t("c15_seq_ask"))
s.work(0, t("c15_seq_other"), kind="neutral")
s.send(1, 2, t("c15_seq_read"))
s.work(2, t("c15_seq_work"), kind="primary")
s.send(2, 3, t("c15_seq_answer"))
s.send(3, 0, t("c15_seq_got"))
s.show()

# %% [markdown]
# What happens if the correlation is forgotten? Three sellers each ask for a price; the replies arrive in an arbitrary order.

# %%
wanted = {"A-1": 32, "B-7": 58, "C-3": 21}
for with_cid, key in ((False, "c15_no_cid"), (True, "c15_cid")):
    received = c15.ask_prices(wanted, with_cid, np.random.default_rng(0))
    print(t("c15_ask_print", mode=t(key), want=list(wanted.values()), got=list(received.values())))

# %% [markdown]
# Without correlation, each customer gets someone else's price, without any visible error. That is the worst kind of bug.
#
# | | Correlation id | Temporary queue per question |
# |---|---|---|
# | Principle | a shared reply queue, filtered by id | a queue created for the question, then destroyed |
# | Simplicity | must filter | nothing to filter |
# | Broker load | 2 messages | 2 messages, **plus** a creation and a deletion |
# | Prefer it | by default, and always at high volume | for a few rare questions |
#
# > **Careful.** The messages are asynchronous, but Orders **waits**. If Seating stops, Orders stops too: the two form a single quantum. The
# > technique is asynchronous, the **coupling** remains synchronous. At the very least, plan a timeout and what to answer when it expires.
#
# ## 2. The mediator: a conductor for the delicate cases
#
# Suppose that issuing a ticket fails, because the venue's access control rejects a barcode. In the choreography, Settlement and Reporting have
# already done their work: the venue is credited for a ticket that does not exist. And nobody knows.
#
# The **mediator** topology hands the flow over to a component that knows the steps. It sends **messages** ("issue the ticket"), not
# events; it waits for the replies; it keeps the state of each order.

# %%
d = Diagram(13.4, 6.2, title=t("c15_med_title"), subtitle=t("c15_med_sub"), scale=0.85)
start = d.queue(1.2, 3.1, "order_paid", w=1.5, slots=3)
boss = d.box(4.6, 3.1, t("c15_mediator"), w=2.2, h=1.2, kind="plum", bold=True)
state = d.db(4.6, 0.8, t("c15_state_db"), w=2.0, h=1.2)
d.arrow(start, boss, ls="--")
d.arrow(boss, state, style="<|-|>")
d.zone(10.1, 5.1, 6.1, 1.5, t("c15_step1"), kind="plum", fontsize=9.5)
d.zone(10.1, 2.15, 6.1, 3.9, t("c15_step2"), kind="plum", fontsize=9.5)
for name, command, y in (("tickets", "issue_ticket", 4.95), ("notifications", "send_email", 3.2),
                         ("settlement", "record_share", 2.05), ("reporting", "update_stats", 0.9)):
    box = d.box(11.9, y, t("bb_" + name), w=2.0, h=0.7, kind="primary")
    queue = d.queue(8.5, y, command, w=1.6, h=0.45, slots=3, fontsize=8.5)
    d.arrow((5.7, 3.1 + 0.11 * (y - 3.1)), queue, ls="--", dst="left")
    d.arrow(queue, box, style="<|-|>", ls="--")
d.show()

# %% [markdown]
# The mediator is also written by hand (`c15.Mediator`, about twenty lines). Let us compare the two topologies on 30 orders, three of which are
# rejected by the Tickets processor.

# %%
failing = {6, 17, 23}
fig, axes = plt.subplots(1, 2, figsize=(11.5, 5.2), sharey=True)
matrices = {}
for ax, mode, key in zip(axes, ("choreography", "mediator"), ("c15_mat_a", "c15_mat_b")):
    matrices[mode], boss = c15.failure_matrix(mode, failing)
    ax.pcolormesh(np.arange(5), np.arange(31), matrices[mode], cmap=ListedColormap([RED, PRIMARY[200]]), edgecolors=BG, lw=1.5, vmin=0, vmax=1)
    ax.set_xticks(np.arange(4) + 0.5, [t("bb_" + p) for p in c15.AFTER_PURCHASE], fontsize=9)
    ax.set_ylim(30, 0)
    ax.grid(False)
    title(ax, t(key), t("c15_mat_sub"))
axes[0].set_ylabel(t("c15_order_no"))
fig.tight_layout()
plt.show()
paid_without_ticket = [int(((m[:, 0] == 0) & (m[:, 2] == 1)).sum()) for m in matrices.values()]
print(t("c15_mat_print", a=paid_without_ticket[0], b=paid_without_ticket[1]))
stuck = boss.pending()
boss.workers["tickets"] = lambda order: True
for order in stuck:
    boss.handle(order)
print(t("c15_resume", n=len(stuck), left=len(boss.pending())))

# %% [markdown]
# **Reading.** On the left, three orders have a "hole": no ticket, no e-mail, but a credited venue and a wrong statistic. Nothing sets them apart
# from the others, except the customer's complaint. On the right, the mediator stopped at step 1. It knows which orders are pending, and it
# **resumes where it stopped** after the repair.
#
# This control has a price. The mediator works at the start, then after each reply. Let us measure the complete delay as the load grows, with
# 10 ms of work per visit (read the state, decide, save).

# %%
rates = np.array([2, 5, 8, 11, 14, 16, 18, 19, 20, 22, 24, 27, 30])
cases = (("choreography", 1, "c15_choreo", GREEN), ("mediator", 1, "c15_med1", PLUM), ("mediator", 2, "c15_med2", BLUE))
fig, ax = plt.subplots(figsize=(9, 4.4))
for mode, n, key, color in cases:
    p95 = [np.percentile(c15.workflow_delay(mode, r, np.random.default_rng(1), mediators=n), 95) for r in rates]
    ax.plot(rates, p95, color=color, marker="o", label=t(key))
ax.set_ylim(0, 2)
ax.legend(loc="upper left")
ax.set_xlabel(t("c15_per_s"))
ax.set_ylabel(t("c15_seconds"))
title(ax, t("c15_del_title"), t("c15_del_sub"))
fig.tight_layout()
plt.show()
print(t("c15_msg_count", a=c15.message_count("choreography"), b=c15.message_count("mediator")))

# %% [markdown]
# **Reading.** At low load, the mediator adds less than a tenth of a second: that is acceptable. But it is called five times per order:
# $1 / (5 \times 0.010) = 20$ orders per second at most. Beyond that, the delay explodes. A second mediator doubles this limit. In practice,
# there are **several of them, one per domain**, which also avoids the single point of failure.
#
# The last line gives the number of messages per paid order: 5 with choreography, 9 with the mediator.
#
# | | Choreography | Mediator |
# |---|---|---|
# | Who knows the flow | nobody | the mediator |
# | Errors, recovery | hard | **natural** |
# | State of an order | must be reconstructed | **can be queried** |
# | Throughput, responsiveness | **better** | good, the mediator may be a bottleneck |
# | Coupling | **loose** | tighter: the mediator knows everyone |
# | Adding a reaction | **subscribe** | change the mediator |
#
# The book advises matching the tool to the need: a light mediator, written in code, for simple flows; a process engine (BPM) when a human
# decision must be awaited for days. And most systems **mix** the two. At Backbeat: a mediator to issue the ticket and send it, because a customer who
# has paid must get it; a choreography for the statistics, which can wait.
#
# ## 3. Where should the data live?
#
# Processors can be perfectly decoupled... and all write to the same database.

# %%
c15.draw_topologies()

# %% [markdown]
# - **One database for all.** Everyone reads what they want, without asking anyone. But a database failure stops everything, it must absorb the
#   whole load, and a table change concerns six processors.
# - **One database per domain.** Sales, Delivery and Finance live separately. If the Finance database stops, we go on selling; the events
#   wait.
# - **One database per processor.** Maximum isolation, and the highest bill. Orders and Seating no longer share anything: a synchronous
#   question reappears (red arrow).
#
# The book insists on this point: if processors must call each other to read each other's data, the whole benefit is lost. Now, the
# **content of the events**, seen in lecture 2, changes the picture. With the key only, a processor that does not have the right database must
# call its owner. With the data, it no longer calls. Let us count, for the six combinations, the quanta (groups tied by a shared database or a
# synchronous call).

# %%
topologies = list(c15.DATA_TOPOLOGIES)
fig, axes = plt.subplots(1, 3, figsize=(13, 4.3))
for j, (kind, key, color) in enumerate((("key", "c15_q_key", BLUE), ("full", "c15_q_data", GREEN))):
    values = [[len(c15.quanta(tp, kind)) for tp in topologies], [len(c15.sync_calls(tp, kind)) for tp in topologies],
              [max(len(c15.stopped_by(tp, kind, db)) for db in set(c15.DATA_TOPOLOGIES[tp].values())) for tp in topologies]]
    for ax, v in zip(axes, values):
        annotate_bars(ax, ax.bar(np.arange(3) + 0.38 * j - 0.19, v, width=0.34, color=color, label=t(key)), "{:.0f}", fontsize=10)
for ax, name in zip(axes, ("quanta", "sync", "worst")):
    ax.set_xticks(range(3), [t(f"c15_t_{tp}") for tp in topologies])
    ax.set_ylim(0, 7.2)
    ax.grid(axis="x", visible=False)
    title(ax, t(f"c15_q_{name}"))
handles, labels = axes[0].get_legend_handles_labels()
fig.legend(handles, labels, loc="lower center", ncol=2)
suptitle(fig, t("c15_q_title"), t("c15_q_sub"))
fig.tight_layout(rect=(0, 0.06, 1, 0.9))
plt.show()

# %% [markdown]
# **Reading.** Compare the blue bars: with "key only" events, splitting the databases brings **nothing** in independence. We stay with a single
# quantum, with three or five synchronous links. With events that carry the data (green bars), the same split gives three, then five quanta.
#
# Two decisions that are often made in two different meetings are therefore **linked**: the data topology and the content of the events. Notice
# also that one database per domain does as well as one per processor on the worst failure (2 stopped), with three databases instead of six. This is
# Backbeat's choice.
#
# > **Assumptions.** A processor counts as stopped if its database is down, or if it must query a processor whose database is down. A local
# > cache would soften the effect, at the price of less fresh data.
#
# ## 4. The cloud and the common risks
#
# The style fits the **cloud** well: queues and topics exist as managed services, and the length of a queue easily triggers the addition or removal of
# consumers, down to zero at night. Events billed per unit, on the other hand, call for watching out for swarms of gnats.
#
# The risks to watch:
#
# - **unpredictable behaviour**: nobody knows any more what an event will trigger;
# - **coupling hidden in the contracts**: nobody knows who breaks when a field changes;
# - too many **synchronous questions** between processors: a sign that the style does not fit;
# - an **overall state that cannot be found**: how do we know that everything is finished?
#
# The first one can be measured. When several branches react to the same event at the same time, how many execution orders are possible? Let us
# count them.

# %%
def fan_out(n):
    return nx.DiGraph([(f"a{i}", f"b{i}") for i in range(n)])


branches = np.arange(1, 7)
counts = [c15.orderings(fan_out(n)) for n in branches]
fig, ax = plt.subplots(figsize=(8, 3.9))
ax.bar(branches, counts, width=0.55, color=GREEN)
for n, value in zip(branches, counts):
    ax.text(n, value * 1.25, fmt(value, 0), ha="center", fontsize=9.5, color=INK2)
ax.set_yscale("log")
ax.set_ylim(0.7, 5e7)
ax.set_xlabel(t("c15_ord_x"))
ax.set_ylabel(t("c15_ord_y"))
ax.grid(axis="x", visible=False)
title(ax, t("c15_ord_title"), t("c15_ord_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# Three branches already give 90 possible orders, six give more than seven million. We will never test them all. This is where the low rating in
# **testability** comes from. The answer is not to test everything, but to make each processor **insensitive to order** (version, idempotence) and to
# test it alone, contract in hand.
#
# ## 5. Governing: three checks that really run
#
# Chapter 6 introduced **fitness functions**: automatic checks of the architecture. Here are three, specific to this style. The first compares the
# fields *sent* with the fields *read*. In a real system, the reads are collected from the logs; here, they are given.

# %%
contract = sorted(c15.full_order(), key=lambda f: (-sum(f in r for r in c15.FIELDS_READ.values()), f))
usage = np.array([[f in reads for f in contract] for reads in c15.FIELDS_READ.values()], int)
fig, ax = plt.subplots(figsize=(13, 3.5))
ax.pcolormesh(usage, cmap=ListedColormap([NEUTRAL[100], GREEN]), edgecolors=BG, lw=2)
ax.set_xticks(np.arange(len(contract)) + 0.5, contract, rotation=90, fontsize=7.5)
ax.set_yticks(np.arange(3) + 0.5, [t("bb_" + p) for p in c15.FIELDS_READ])
ax.tick_params(length=0)
ax.grid(False)
ax.spines[:].set_visible(False)
title(ax, t("c15_use_title"), t("c15_use_sub"))
fig.tight_layout()
plt.show()

# %%
def verdict(ok):
    return t("c15_pass") if ok else t("c15_fail")


unused = c15.unused_fields(c15.full_order(), c15.FIELDS_READ)
print(t("c15_fit_unused", n=len(unused), total=len(contract), budget=5, verdict=verdict(len(unused) <= 5)))
surprises = c15.undeclared_sync(c15.CALL_LOG, allowed={("orders", "seating")})
pairs = ", ".join(f"{t('bb_' + a)} > {t('bb_' + b)} ({n})" for (a, b), n in surprises.items())
print(t("c15_fit_sync", pairs=pairs, verdict=verdict(not surprises)))
loops = c15.poison_loops(c15.PURCHASE_FLOW)
print(t("c15_fit_loop", n=len(loops), verdict=verdict(not loops)))

# %% [markdown]
# Two alerts out of three, and each opens a **discussion**, not a sanction:
#
# - 32 useless fields: publish a lighter version of the contract, then remove the old one after an announced delay;
# - Settlement queries Orders directly: a field was probably missing from the event. Add it, and the call disappears.
#
# These checks assume that something can be *seen*. **Observability** is not optional in this style: an identifier shared by the whole chain (the
# `cause` field of lecture 1), the length and age of the queues, the number of messages that cannot be repaired.
#
# ## 6. Which teams?
#
# The book classifies this style among the **technically** partitioned architectures: a single domain is scattered over processors, channels,
# contracts, sometimes several databases. Consequences, with the team types of chapter 9:
#
# | Type of team | Fit | Why |
# |---|---|---|
# | Stream-aligned | fair, worse as the system grows | adding a step may touch several processors |
# | Enabling | delicate | experimenting in another team's flow disturbs its understanding |
# | Complicated subsystem | **good** | complex processing is isolated in its processor, a contract is enough |
# | Platform | **good** | broker, schemas and observability become a shared service |
#
# Splitting channels and databases **by domain** reduces the first difficulty.
#
# ## 7. Balance
#
# Let us compare the scorecard of this style with that of the service-based style, where Backbeat comes from.

# %%
styles.scorecard("event_driven", compare="service_based")

# %% [markdown]
# **Why these ratings?**
#
# - **Evolvability 5**: subscribing is enough to add a reaction (lecture 1).
# - **Responsiveness 5 and fault tolerance 5**: the answer leaves early, the queue absorbs the failure. These are the two effects measured in
#   lecture 1.
# - **Scalability 4, not 5**: processors multiply, the database much less so (lecture 2). Chapter 16 tackles this limit.
# - **Simplicity 2 and testability 2**: invisible flows, countless orders, errors with nobody to receive them.
# - **Deployability 3**, one point below the service-based style: shared contracts tie together processors that are thought to be independent.
# - **Quanta 1+**: everything depends on the databases and the synchronous questions, as we have just counted.
#
# ### When should this style be chosen?
#
# | Rather requests | Rather events |
# |---|---|
# | We ask for a specific piece of data | We react to what happens |
# | Immediate certainty is needed | Eventual consistency is enough |
# | The flow is fixed and controlled | Reactions are often added |
# | The load is steady | The load comes in waves |
#
# Good candidates: orders, auctions, connected devices, fraud detection, parcel tracking. Poor candidates: a management application where records are
# viewed and edited, or a small team without the means to operate it. If most of the work consists in answering questions, the style does not help.
#
# **The alternatives.** Keep synchronous services and only take the e-mail out (chapter 1); a pipeline if the flow is linear and not urgent (chapter
# 12); microservices that exchange events if domain partitioning comes first (chapter 18).
#
# **The perspectives.** Two developments extend this style:
#
# - the **event log** (*event streaming*, made popular by Apache Kafka): events are no longer deleted after reading, but kept in order. A new
#   subscriber can read the past again;
# - **event sourcing**: events become the source of truth, and the current state is only a summary of them. The gain in traceability is real, and so is
#   the cost: a fact already written is not easily corrected.
#
# As for contracts, they are described better and better, with schema registries and formats such as AsyncAPI or CloudEvents. This is a direct answer to the
# risk of hidden coupling.
#
# > **Key takeaway.** Choreography offers speed and freedom; the mediator offers control and recovery; a good system uses both, each in its place. The
# > real independence of the processors depends on the databases *and* on the content of the events, together. This style is powerful and demanding: adopt it
# > where the problem consists in **reacting**, and keep simple requests everywhere else.
#
# **Next:** [exercises](15_exercises.ipynb), then [chapter 16, space-based architecture](../16_space_based/README.md).
