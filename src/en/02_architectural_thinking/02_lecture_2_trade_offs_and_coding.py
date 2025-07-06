# %% [markdown]
# # Chapter 2 - Lecture 2: analysing trade-offs, understanding the business, still coding
#
# [Version française](../../fr/02_architectural_thinking/02_lecture_2_trade_offs_and_coding.ipynb)
#
# The documentation of every technology can be found online. The answer to "which one suits *Backbeat*, this year, with this
# team?" cannot. Mark Richards sums it up this way: architecture is the stuff you cannot look up on Google or ask a language
# model about. So we still have to learn how to **analyse a trade-off**. We are going to work through one from start to
# finish.
#
# Outline:
# 1. The question: a topic or queues?
# 2. The obvious advantage
# 3. The drawbacks we have to go looking for
# 4. The third way, and the final table
# 5. Business drivers
# 6. The bottleneck trap
# 7. Staying close to the code
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 2. The book discusses topics
# versus queues on an auction site; the text, figures, data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch02_thinking as c2
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, INK2, PRIMARY, RED
set_style()

# %% [markdown]
# ## 1. The question: a topic or queues?
#
# When a ticket is sold, three Backbeat modules want to know: **Tickets** (issue the ticket), **Settlement** (what we owe the
# venue) and **Reporting** (statistics). We decided to tell them with asynchronous messages: Orders drops a message and does
# not wait for an answer. Two set-ups are possible.
#
# - A **topic** works like a radio: the sender speaks once, every subscriber hears.
# - A **queue** works like a letterbox: each message is taken out by **one** reader only. To tell three recipients, we need
#   three letterboxes, and three letters.

# %%
fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.4))
c2.channel_panel(axes[0], "topic", t("c2_topic"))
c2.channel_panel(axes[1], "queues", t("c2_queues"))
fig.tight_layout()
plt.show()

# %% [markdown]
# The arrows are dashed: these are asynchronous messages. On the left, Orders only knows the topic. On the right, Orders knows
# all three recipients.
#
# ## 2. The obvious advantage
#
# Six months later, marketing asks for a **loyalty** programme: one point per ticket bought. What has to change?

# %%
fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.6))
c2.channel_panel(axes[0], "topic", t("c2_topic_add"), loyalty=True)
c2.channel_panel(axes[1], "queues", t("c2_queues_add"), loyalty=True)
handles = [plt.Rectangle((0, 0), 1, 1, fc=fc, ec=ec) for fc, ec in ((PRIMARY[100], GREEN), ("#F2DAD8", RED))]
fig.tight_layout(rect=(0, 0.06, 1, 1))
fig.legend(handles, [t("c2_add_legend_new"), t("c2_add_legend_mod")], loc="lower center", ncols=2)
plt.show()

# %% [markdown]
# **Reading the figure.** Green is what is added, red what must be modified and released again, grey what stays the same.
#
# With the topic, the Loyalty module subscribes, and that is all. With queues, we must create a queue **and** modify Orders,
# the most sensitive module of the company. So the topic wins on **extensibility** and **decoupling**: the sender does not
# know who is listening.
#
# At this point, most teams conclude. This is exactly the moment to apply the first law: if an option only has advantages, we
# must keep looking. The book quotes Rich Hickey, the creator of the Clojure language: programmers know the benefits of
# everything and the trade-offs of nothing.
#
# ## 3. The drawbacks we have to go looking for
#
# ### 3.1 Everyone gets everything
#
# A topic carries **a single message, the same for all**. It must therefore contain the union of all needs. Let us see who
# receives what.

# %%
c2.fields_figure()

# %% [markdown]
# **Reading the figure.** A red cell is a field received without being needed. The Reporting module, which only computes
# averages, receives the customers' names and e-mails as well as the bank reference. Two problems follow:
#
# - **secrecy**: every subscriber, present or *future*, sees all the data. Subscribing to a topic takes no message away from
#   anyone: eavesdropping goes unnoticed. On a queue, an extra reader **steals** messages, and their absence is noticed
#   sooner or later;
# - **single contract**: if Settlement needs a new field, the message changes for everyone. With three queues, only one
#   letter out of three changes.
#
# We can soften this (access rights on the topic, encryption of some fields, a minimal message with an order number and a call
# to read the details). Each remedy has its price: the last one, for example, brings back synchronous calls to Orders.
#
# ### 3.2 Who needs help?
#
# The three recipients do not work at the same speed: 35 ms per message for Settlement, 45 ms for Tickets, 90 ms for
# Reporting. Let us simulate the opening of a sale: 5 messages per second in normal times, 80 at the opening, then a gradual
# return to calm. Three policies:
#
# - **fixed**: 2 workers per recipient, whatever happens;
# - **same number for all**: the only signal available is the publishing rate; each gets the number of workers that would suit
#   the *average* recipient;
# - **each queue on its own**: we measure the length of each queue and adjust each recipient.

# %%
policies = {"fixed": BLUE, "same": AMBER, "own": GREEN}
runs = {p: c2.scale_consumers(p, np.random.default_rng(4)) for p in policies}
fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.4), width_ratios=(1.5, 1))
for policy, color in policies.items():
    minutes, backlog, workers = runs[policy]
    axes[0].plot(minutes, backlog["reporting"], color=color, label=t(f"c2_pol_{policy}"))
    print(t("c2_p_scale", name=t(f"c2_pol_{policy}"), peak=fmt(backlog["reporting"].max(), 0),
            end=fmt(backlog["reporting"][-1], 0), paid=fmt(sum(w.sum() for w in workers.values()) / 60, 0)))
axes[0].set_ylim(0, 23500)
axes[0].legend(loc="upper right")
axes[0].set_xlabel(t("c2_scale_x"))
axes[0].set_ylabel(t("c2_scale_y"))
title(axes[0], t("c2_scale_title"), t("c2_scale_sub"))
left = np.zeros(3)
for name, shade in zip(c2.CONSUMER_S, (PRIMARY[600], PRIMARY[400], PRIMARY[200])):
    paid = np.array([runs[p][2][name].sum() / 60 for p in policies])
    axes[1].barh(range(3), paid, left=left, color=shade, label=t("bb_" + name))
    left += paid
axes[1].set_yticks(range(3), [t(f"c2_pol_{p}_short") for p in policies])
axes[1].set_ylim(2.6, -1.0)
axes[1].grid(axis="y", visible=False)
axes[1].set_xlabel(t("c2_cost_x"))
axes[1].legend(loc="upper center", ncols=3, handlelength=1, columnspacing=1)
title(axes[1], t("c2_cost_title"), t("c2_cost_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** On the left, with a fixed number of workers, Reporting piles up 19,500 messages and needs three
# quarters of an hour to recover. With the same number for all, it still climbs to 7,600, and 1,700 are left after one hour:
# it gets as many workers as Settlement, which is two and a half times faster, and loses some as soon as the rate drops. With
# one setting per queue, it never exceeds 2,100 and empties within two minutes.
#
# On the right, the cost: 302 worker-minutes paid against 292 (and 360 for the fixed policy). **We hardly pay more, we share
# out better.**
#
# > **An important nuance.** The book points out that this depends on the technology. Some products measure how far behind each
# > subscriber of a topic is, which removes most of the problem. Hence a rule of caution: *a trade-off is checked on the tool
# > actually used, not on the diagram*.
# >
# > The model also ignores many things: the start-up time of a worker, the database that saturates behind it, the order of
# > messages.
#
# ## 4. The third way, and the final table
#
# The third law reminds us that most decisions are not binary. There is an intermediate set-up here, offered for example by the
# AMQP protocol: the sender publishes to an **exchange**, which copies the message into **one queue per recipient**.

# %%
c2.exchange_figure()

# %% [markdown]
# We get the decoupled sender of the topic and the measurable queues. But the content remains the same for everyone, unless we
# add a transformation step, and a badly written exchange rule can make messages disappear without a sound. Let us sum up the
# three set-ups.

# %%
c2.channels_figure()

# %% [markdown]
# These scores are a judgement, and you are allowed to disagree: discuss them cell by cell, that is what they are for. The table
# does not say what to choose. It shows **which question to ask the business**:
#
# | If what matters most to Backbeat is... | Then | What we accept to lose |
# |---|---|---|
# | often adding new services that listen | a topic | fine-grained secrecy, tailored contracts |
# | protecting sensitive data | direct queues | every addition touches Orders |
# | surviving uneven peaks while staying extensible | an exchange and queues | one more part to operate |
# | having as few parts as possible with 4 developers | perhaps *no* message at all: a direct call | autonomy, which is not missed yet |
#
# The last row matters: "add nothing" is always an option, and it deserves its row in the table.
#
# > **The method, reusable everywhere.** (1) Write down the obvious advantage. (2) Actively look for what becomes harder:
# > security, evolution, operations, cost. (3) Look for an intermediate option. (4) Ask the business what matters most.
# > (5) Write down the choice *and its why*.
#
# ## 5. Business drivers
#
# Step 4 assumes that we understand the business. Yet the business does not talk about elasticity or deployability. It talks
# about dates, competitors, customers. The architect **translates**.

# %%
d = Diagram(12, 5.6, title=t("c2_biz_title"), subtitle=t("c2_biz_sub"))
for i, (y, kind) in enumerate(zip((4.85, 3.5, 2.15, 0.8), ("primary", "blue", "accent", "plum"))):
    said = d.box(2.6, y, t(f"c2_biz_{i}"), w=4.4, h=1.0, kind="neutral", fontsize=10)
    d.arrow(said, d.box(9.3, y, t(f"c2_cha_{i}"), w=4.4, h=0.8, kind=kind, fontsize=10.5, bold=True), lw=1.8)
d.show()

# %% [markdown]
# One sentence can hide several characteristics, and an ordinary sentence can hide the most important one. The opening date of a
# festival, for example, implies a *sudden* rise in traffic: this is not the same thing as steady growth. This translation takes
# up the four coming chapters of the book devoted to characteristics (4 to 7).
#
# ## 6. The bottleneck trap
#
# One last part of the mindset: should the architect still code? The authors are adamant: yes, to keep some depth and to feel
# the team's difficulties. But there is a wrong way of doing it, which is also the most tempting: keeping **the hardest code**
# for oneself, the code everything else depends on.
#
# The problem is one of arithmetic. An architect spends most of the week in meetings and discussions. Suppose they have **1.25
# days** a week left to code. The team (5 people) finishes 5 features a week, 30% of which touch the critical code, at 2 days
# each. So $5 \times 0.3 \times 2 = 3$ days of work arrive every week in front of a person who offers 1.25.
#
# Let us compare with a team that takes charge of the critical code. To be honest, let us count its learning: it spends 50% more
# time on it during the first eight weeks.

# %%
weeks = np.arange(0, 27)
ready, kept = c2.deliveries("architect", np.random.default_rng(3))
_, given = c2.deliveries("team", np.random.default_rng(3))
count = {k: np.array([(v <= w).sum() for w in weeks]) for k, v in (("ready", ready), ("kept", kept), ("given", given))}
shares = np.arange(0, 0.51, 0.05)
mean = {o: [np.mean([(c2.deliveries(o, np.random.default_rng(s), share=p)[1] <= 26).sum() for s in range(100)])
            for p in shares] for o in ("architect", "team")}
fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.5))
axes[0].plot(weeks, count["given"], color=GREEN, label=t("c2_bot_team"))
axes[0].plot(weeks, count["kept"], color=BLUE, label=t("c2_bot_architect"))
axes[0].fill_between(weeks, count["kept"], count["ready"], color=AMBER, alpha=0.3, label=t("c2_bot_ready"))
axes[0].set_xlabel(t("c2_bot_x"))
axes[0].set_ylabel(t("c2_bot_y"))
axes[0].legend(loc="upper left")
title(axes[0], t("c2_bot_title"), t("c2_bot_sub"))
for owner, color in (("team", GREEN), ("architect", BLUE)):
    axes[1].plot(100 * shares, mean[owner], color=color, marker="o", label=t(f"c2_bot_{owner}"))
axes[1].axvline(12.5, color=INK2, ls="--", lw=1)
axes[1].text(13.5, 72, t("c2_load_limit"), color=INK2, fontsize=9)
axes[1].set_ylim(60, 145)
axes[1].set_xlabel(t("c2_load_x") + " (%)")
axes[1].set_ylabel(t("c2_load_y"))
axes[1].legend(loc="upper right")
title(axes[1], t("c2_load_title"), t("c2_load_sub"))
fig.tight_layout()
plt.show()
for w in (4, 8, 26):
    print(t("c2_p_deliver", w=w, **{k: v[w] for k, v in count.items()}))

# %% [markdown]
# **Reading the figure.** On the left, one simulation. After 26 weeks, the team has finished its part of 130 features, but only
# 109 are delivered: 21 are waiting for the architect (amber area), and this area widens every week. When the critical code is
# given to the team, 120 are delivered. Even during its learning weeks, the team stays ahead: 34 features against 30 in the
# eighth week.
#
# On the right, the nuance. Below 12.5% of critical features, the architect absorbs everything, and the gap between the two
# organisations stays small (2 or 3 features). The trap closes **beyond their available time**, and it closes at once. Since
# nobody knows this share in advance, it is better not to stand on that path.
#
# The model does not see other costs: a team that does not understand the heart of its own system, and a project that stops when
# a single person falls ill. It also ignores the opposite argument: sometimes the architect really is the only one who knows.
# In that case, the right answer is to program **in pairs**, to pass the knowledge on.
#
# ## 7. Staying close to the code
#
# The book suggests delegating the critical path and taking a small business feature **planned one to three iterations later**.
# If the architect gets swallowed by a week of meetings, nobody is waiting.

# %%
c2.ahead_figure()

# %% [markdown]
# And what if we cannot develop with the team at all? Five ways to keep a hand in:
#
# | Activity | What it brings | The pitfall |
# |---|---|---|
# | **Prototypes** to settle between two solutions | we compare facts, not brochures | a dirty prototype soon becomes the model everyone copies: write it cleanly |
# | **Technical debt** | frees the team, rarely urgent | starting a big job and leaving it half done |
# | **Bug fixing** | shows where the architecture hurts | learning nothing from it |
# | **Automation**: tools, architecture checks | helps every day (chapter 6) | a tool only the architect understands: a new bottleneck |
# | **Code reviews** | checks the decisions, helps to train | reading is not writing; and a mandatory review creates... a queue |
#
# > **Key takeaway.** Analysing a trade-off means looking for what the attractive option makes harder, then asking the business
# > what matters. There is often an intermediate option. The architect goes on coding, but never on the path the team depends
# > on.
#
# **Next:** [exercises](02_exercises.ipynb), then [chapter 3, modularity](../03_modularity/README.md).
