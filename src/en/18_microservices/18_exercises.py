# %% [markdown]
# # Chapter 18 - Exercises
#
# [Version française](../../fr/18_microservices/18_exercises.ipynb)
#
# Part A answers the discussion questions that the book asks for this chapter (rephrased here). Part B offers original exercises on
# Backbeat, following the plan **problem, reminders, solution, check, key takeaway**. Try on your own first, then read on.
#
# | Exercise | Topic | Notion |
# |---|---|---|
# | A1 to A9 | Questions from the book | bounded context, data, communication, quanta |
# | B1 | Judge three splits | granularity |
# | B2 | Meet an availability target | synchronous hops |
# | B3 | Order the steps of a saga | cost of compensations |
# | B4 | Take a distributed monolith apart | quanta |
# | B5 | Choreography or orchestration? | coordination |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch18_microservices as c18
from archkit.backbeat import MODULES
from archkit.plotting import set_style, title, COLORS, GREEN, AMBER, INK, INK2, GRAY, BG
from archkit.sim import downtime_minutes
set_style()

# %% [markdown]
# ## Part A - Questions from the book
#
# **A1. What is a bounded context, and why does it matter so much here?**
#
# It is a boundary within which words, code and data form a coherent whole, and from which nothing internal comes out. It is vital because
# it **defines** the microservice: a service is a bounded context made physical. If the boundary is wrong, the services keep calling each
# other or always change together, and all the benefits of the style vanish.
#
# **A2. Why isolate the data?**
#
# Because a common database glues back what was separated. Changing a table forces all its readers to change, a failure of the database stops
# everything, and it does not grow as fast as the services. Isolation also lets each team choose its storage technology.
#
# **A3. What does "protocol-aware heterogeneous interoperability" mean?**
#
# Three ideas. *Interoperability*: services cooperate over the network. *Heterogeneous*: each may use its own technology stack.
# *Protocol-aware*: with no central bus to translate, each service must know how to talk to the others (REST, messages...). Microservices
# make it possible by sharing nothing but contracts, and by standardising a few protocols instead of a platform.
#
# **A4. Orchestration or choreography: what is the difference, and when should each be chosen?**
#
# In **orchestration**, a dedicated service directs the steps. Good example: the purchase, which has errors to handle and compensations to
# launch. In **choreography**, each service reacts to the events of the others, without a leader. Good example: after the purchase, the e-mail,
# the statistics and the loyalty points, which do not depend on each other.
#
# **A5. Why one database per service? Is a single database, or one per domain, possible?**
#
# To preserve the bounded context: only the owner knows the structure of its data. A **single** database is not an option: dozens of services
# tied to the same schema are no longer independent. One database per **large domain** suffers from the same ills, on a smaller scale. A
# reasonable exception: a few services (five or six at most) of one broader context, such as the payment methods.
#
# **A6. Name two of the biggest risks.**
#
# Services that are **too fine** (the "grains of sand") and **too much communication** between them. They go together: the first causes the
# second. Two other risks matter as well: sharing too much data, and reusing too much business code.
#
# **A7. Why are agility, testability and deployability so good?**
#
# Because each change has a small scope. Little code to understand, few tests to run, a single piece to release, a single team to convince.
# Deployment automation, without which the style is impracticable, does the rest.
#
# **A8. What are three reasons for poor responsiveness?**
#
# **Network** latency on each call, **security** latency (each service checks identity and rights), and **data** latency (several databases
# queried for a single answer). They are reduced with caches, local copies and fewer synchronous hops.
#
# **A9. Describe a set of microservices that forms a single quantum.**
#
# Ten tidy services, but a single front end that calls them all synchronously. Or ten services plugged into the same database. Or a chain of
# synchronous calls that goes through all of them. In each case, none can be of use without the others.

# %% [markdown]
# ## Part B - Exercises on Backbeat
#
# ### Exercise B1 - Judge three splits
#
# **Problem.** Three colleagues each suggest a split of the nine modules.
#
# - **A**: Catalogue and Pricing; Seating, Orders and Payments; Tickets and Notifications; Settlement and Reporting.
# - **B**: like A, but Seating has its own service.
# - **C**: "one service per nature of work": consultation (Catalogue, Reporting), entry (Orders, Tickets), control (Seating, Payments),
#   calculation (Pricing, Settlement), sending (Notifications).
#
# Score them with the two measures of lecture 1. Which one do you discard? How would you choose between the other two?
#
# **Reminders.** `coordination` counts the calls and transactions that cross a boundary during a purchase; `entanglement`, the modules to
# redeploy when one of them changes.

# %%
big = [["catalogue", "pricing"], ["seating", "orders", "payments"], ["tickets", "notifications"],
       ["settlement", "reporting"]]
nature = [["catalogue", "reporting"], ["orders", "tickets"], ["seating", "payments"], ["pricing", "settlement"],
          ["notifications"]]
for key, split in zip("abc", (big, c18.FIVE_DOMAINS, nature)):
    print(t("c18_sp_row", name=t(f"c18_x_split_{key}"), x=fmt(c18.coordination(split), 0),
            y=fmt(c18.entanglement(split), 1)))

# %% [markdown]
# **Solution.** **C should be discarded**: it is worse than B on coordination (30 against 17) and hardly different on entanglement. It is an
# old technical habit disguised as services. Its flaw can be seen without a calculation: no purchase can be made without crossing almost all
# the services.
#
# Between A and B, the numbers hesitate: A coordinates less (9 against 17), B is a little less entangled (1.8 against 2.3). The difference comes
# from the transaction between Seating and Orders. What settles it is **not in the model**: at the opening, Seating receives almost all the
# traffic. In A, Orders and Payments must be multiplied as well to keep up. Backbeat chooses B, and pays for this choice with a saga.
#
# **Check.** The coordination of B equals that of A, plus 5 (transaction) and 3 (calls between Orders and Seating): $9 + 5 + 3 = 17$.
#
# > **Key takeaway.** A simple model quickly eliminates bad ideas. To decide between the good ones, look for what it does not measure.
#
# ### Exercise B2 - Meet an availability target
#
# **Problem.** The purchase must be available 99.9% of the time, that is 43 minutes of downtime a month. Each service reaches exactly 99.9%. Today,
# a purchase calls seven services synchronously.
#
# a) What is the availability of the purchase?
# b) What is gained by moving tickets and e-mails to events? Then by keeping a local copy of the catalogue and the prices? Then by duplicating
# Seating?
# c) Is the target met? What do you suggest?
#
# **Reminders.** In series, multiply the availabilities. Two independent copies: multiply the *unavailabilities*.

# %%
values = [c18.chain_availability(chain) for chain in c18.PURCHASE_CHAINS]
minutes = [downtime_minutes(a, days=30) for a in values]
fig, ax = plt.subplots(figsize=(9, 4))
ax.bar(range(4), minutes, color=[GRAY, AMBER, AMBER, GREEN], width=0.6)
for i, (a, m) in enumerate(zip(values, minutes)):
    ax.text(i, m + 6, fmt(m, 0), ha="center", fontsize=11, color=INK)
    print(t("c18_x_avail_row", name=t(f"c18_x_avail_{i}").replace("\n", " "), a=fmt(a, 2, pct=True), m=fmt(m, 0)))
ax.axhline(downtime_minutes(0.999, days=30), color=INK2, ls="--", lw=1.3)
ax.set_xticks(range(4), [t(f"c18_x_avail_{i}") for i in range(4)])
ax.set_ylim(0, 340)
title(ax, t("c18_x_avail_title"), t("c18_x_avail_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.**
#
# a) $0.999^7 \approx 99.30\%$, about 300 minutes of downtime a month: five hours.
#
# b) 216 minutes, then 129, then 86. The first two steps do not cost a single server: we merely stopped **waiting** for what the purchase does not
# need right away.
#
# c) No, and that is the main lesson. Even the minimal chain, Orders and Payments, is stuck at twice 43 minutes. **One cannot be more available
# than what one waits for.** Three paths remain: duplicate Orders and Payments as well; accept a "payment in progress" order and charge a little
# later; or explain that a 99.9% target requires services better than 99.9%.
#
# **Check.** Two independent copies at 99.9% give $1 - 0.001^2 = 99.9999\%$: Seating hardly weighs any more, and the 86 minutes of the other two
# remain. Beware, copies that share the same database or the same bug are **not** independent.
#
# > **Key takeaway.** Before buying servers, remove links.
#
# ### Exercise B3 - Order the steps of a saga
#
# **Problem.** A purchase has four steps. In which order should they be placed so that failures cost as little as possible?
#
# | Step | Risk of failure | Cost of undoing it |
# |---|---|---|
# | Hold the seat | 5% | €0.10 |
# | Charge the card | 4% | €1.50 (bank fees) |
# | Issue the ticket | 1% | €0.40 |
# | Credit the loyalty points | 0.5% | €0.20 |
#
# One business constraint: a ticket is never given before being paid for.
#
# **Reminders.** If step $k$ fails, all the previous ones are undone. Mean cost: the sum, over each step, of (the probability of getting there and
# failing) × (the cost of what is already done).

# %%
orders = c18.possible_orders()
costs = [1000 * c18.expected_undo_cost(o) for o in orders]
fig, ax = plt.subplots(figsize=(10, 5))
ax.barh(range(len(orders)), costs, color=[GREEN if c < 30 else GRAY for c in costs], height=0.65)
for i, c in enumerate(costs):
    ax.text(c + 1.5, i, fmt(c, 0), va="center", fontsize=10, color=INK)
names = [" > ".join(t(f"c18_step_{s}") for s in o) for o in orders]
ax.set_yticks(range(len(orders)), names)
ax.invert_yaxis()
ax.set_xticks([])
ax.grid(False)
ax.spines["bottom"].set_visible(False)
title(ax, t("c18_x_order_title"), t("c18_x_order_sub"))
fig.tight_layout()
plt.show()
rng = np.random.default_rng(6)
paid = []
for _ in range(100_000):
    spent = 0.0
    for name in orders[0]:
        failure, cost = c18.ORDER_STEPS[name]
        if rng.random() < failure:
            paid.append(spent)
            break
        spent += cost
print(t("c18_x_sim", a=fmt(costs[0], 1), b=fmt(sum(paid) / 100, 1)))

# %% [markdown]
# **Solution.** The best order is seat, payment, ticket, points: €27 per 1,000 purchases. The worst one costs 123, more than four times as much,
# **with exactly the same services**.
#
# The rule: first what fails **often** and is undone **for free** (the seat); as late as possible, what is expensive to undo. The payment only comes
# second, because it is expensive to refund, but it has to precede the ticket.
#
# **Check.** A simulation of 100,000 purchases finds roughly the same result as the calculation. The remaining gap comes from chance: only a few per cent
# of the purchases fail.
#
# > **Key takeaway.** An action that is **impossible** to undo has an infinite cost: it goes last. That is why the confirmation e-mail always leaves at the
# > end.
#
# ### Exercise B4 - Take a distributed monolith apart
#
# **Problem.** Backbeat has nine services and a common database. Orders calls Seating, Pricing and Payments; Reporting calls Orders; Settlement calls
# Payments. All of this synchronously. How many quanta? How many after each of these repairs, made one after the other?
#
# 1. Give each service its own database.
# 2. Feed Reporting through events.
# 3. Trigger Payments through an event rather than a call.
#
# **Reminders.** Two services are in the same quantum if they share a database or call each other synchronously, directly or step by step. Messages do not
# tie.

# %%
fig, ax = plt.subplots(figsize=(12, 4.2))
order = ["orders", "seating", "pricing", "payments", "settlement", "reporting", "catalogue", "tickets", "notifications"]
for row, links in enumerate(c18.REPAIRS):
    groups = sorted(c18.quanta(MODULES, **links), key=lambda g: min(order.index(m) for m in g))
    for k, group in enumerate(groups):
        for name in group:
            x = order.index(name)
            ax.add_patch(plt.Rectangle((x - 0.47, row - 0.36), 0.94, 0.72, fc=COLORS[k % 6], ec=BG))
            ax.text(x, row, t("bb_" + name), ha="center", va="center", color="white", fontsize=9)
    ax.text(8.75, row, len(groups), fontsize=17, fontweight="bold", va="center", color=INK)
ax.set_xlim(-0.6, 9.2)
ax.set_ylim(3.5, -0.5)
ax.set_yticks(range(4), [t(f"c18_x_q{i}") for i in range(4)], fontsize=10)
ax.set_xticks([])
ax.grid(False)
ax.spines[:].set_visible(False)
ax.tick_params(length=0)
title(ax, t("c18_x_q_title"), t("c18_x_q_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** 1, then 4, then 5, then 6 quanta.
#
# - At the start, the common database ties everything: **one** quantum. No other repair would have any effect as long as it is there.
# - Without it, a big piece of six services tied by calls remains, and three free services.
# - Reporting comes loose: it now reads its own copy, a little late, which suits a report.
# - Payments leaves with Settlement, which still calls it. Together they form a "money" quantum.
#
# Should we go on up to nine? No. Orders needs an **immediate** answer from Seating (is the seat free?) and from Pricing (how much?). That coupling comes from
# the business. If it hurts too much, the right question is whether to merge.
#
# **Check.** Make repairs 2 and 3 without the first one: there is still a single quantum.
#
# > **Key takeaway.** The order of the repairs matters. Start with the database, even if it is the hardest, because it cancels all the others.
#
# ### Exercise B5 - Choreography or orchestration?
#
# **Problem.** Choose a coordination mode for each workflow, and say what would make you change your mind.
#
# 1. After a purchase: e-mail, statistics, loyalty points.
# 2. The cancellation of a festival: refund 20,000 people, release the seats, tell the venue, correct the settlements.
# 3. Displaying the page of a concert: title, price, seats left.
# 4. Adding a new partner club: contract signed, hall layout, bank account checked, sales opened, over several days.
#
# **Reminders.** Three questions: do the steps depend on each other? what should be done in case of error? who needs to know where things stand?

# %% [markdown]
# **Solution.**
#
# | # | Choice | Why | What would change our mind |
# |---|---|---|---|
# | 1 | Choreography | independent reactions, an error stops nothing else | if the points had to appear in the e-mail, there would be a dependency |
# | 2 | Orchestration | many steps, certain errors, a daily question: "how many refunds are left?" | nothing realistic |
# | 3 | Neither | it is a read: calling three services slows the page down, a local copy is enough | if the seats left had to be accurate to the second |
# | 4 | Orchestration, with a durable state | long workflow, human steps, follow-up requested by the sales team | a workflow reduced to a single step |
#
# **Check.** For each workflow, imagine the call to customer service: "where does my case stand?". If someone often asks this question, there must be a place that
# knows the answer, hence an orchestrator.
#
# > **Key takeaway.** One system mixes both modes. The choice is made workflow by workflow, never once and for all.
#
# **Back to lectures** [1](18_lecture_1_boundaries_and_data.ipynb), [2](18_lecture_2_communication_and_resilience.ipynb) and
# [3](18_lecture_3_sagas_quanta_and_choice.ipynb).
