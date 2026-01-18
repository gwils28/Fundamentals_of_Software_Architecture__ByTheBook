# %% [markdown]
# # Chapter 17 - Exercises
#
# [Version française](../../fr/17_orchestrated_soa/17_exercises.ipynb)
#
# Part A answers the discussion questions of the book (rephrased). Part B offers original exercises: **problem, reminders,
# solution, check, key takeaway**. Try on your own first.
#
# | Exercise | Subject | Notion |
# |---|---|---|
# | A1 to A6 | Questions from the book | origin, taxonomy, failure, current use |
# | B1 | Sort eight services into the taxonomy | vocabulary |
# | B2 | How many messages can the bus carry? | saturation |
# | B3 | What should be shared? | reuse versus coupling |
# | B4 | Hunting for business logic hidden in the bus | fitness function |
# | B5 | Kata: the "Swing & Co" merger | systems integration |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch17_orchestrated_soa as c17
from archkit.plotting import set_style, title, RED, INK2
set_style()

# %% [markdown]
# ## Part A - Questions from the book
#
# **A1. What was the main driving force behind SOA?**
#
# **Reuse** at the scale of the enterprise. Licences were expensive, mergers multiplied the versions of the same notion, and
# teams kept rewriting the same programs. The aim was therefore to write each function only once, and to share it with
# everyone.
#
# **A2. What are the four main types of services?**
#
# - **business** services: the entry point, a name and data, without code;
# - **enterprise** services: fine-grained parts, shared by the whole organisation;
# - **application** services: useful to a single application;
# - **infrastructure** services: security, logs, monitoring.
#
# The bus, with its orchestration engine, is not a type of service: it is what connects them all.
#
# **A3. What caused the decline of this style?**
#
# Several factors that reinforce each other:
#
# - reuse created general **coupling**, hence slow and risky changes;
# - the domains were **scattered** over all the layers;
# - distributed **transactions**, declared in the tool, did not keep their promises;
# - projects lasted for years, cost a great deal, and their results disappointed;
# - testability and deployability, which have become essential, are very weak here.
#
# **A4. Is this style partitioned by technology or by domain?**
#
# By **technology**, and more so than any other style. Services are sorted by their nature. A domain such as sales has no
# place of its own: it is spread over every row. It is the opposite of microservices, where each service contains all the
# layers of a small domain.
#
# **A5. What happens to business reuse and to operational reuse?**
#
# **Business** reuse is the role of the enterprise services: a single "customer" service for all. **Operational** reuse is
# the role of the infrastructure services: a single way to log or to authenticate. History has decided: the second has aged
# well (microservices kept it in the form of platforms and service meshes), the first has not.
#
# **A6. What is this style mostly used for today?**
#
# For **integration**: connecting packages, old systems and cloud services, routing their messages and translating their
# formats. New applications are no longer built with it. And we watch that no business rule slips into it.
#
# ---
#
# ## Part B - Original exercises
#
# ### B1. Sort eight services into the taxonomy
#
# **Problem.** In which category would the Grand Tempo group place: `OrganiseTour`, `ConvertCurrency` (used by five
# companies), `PrintWristband` (festivals only), `CollectLogs`, `CreateSupplier`, `SubscribeToMagazine`,
# `CheckAccessToken`, `SuggestSetlist` (radio only)?
#
# **Reminders.** Three questions, in this order. Is it something the business would say, "is our activity..."? If not, is it
# unrelated to the business? If not, do several applications use it?
#
# **Solution.**
#
# | Service | Category | Why |
# |---|---|---|
# | `OrganiseTour`, `SubscribeToMagazine` | business | a whole activity, which chains steps |
# | `ConvertCurrency`, `CreateSupplier` | enterprise | a fine-grained, shared part |
# | `PrintWristband`, `SuggestSetlist` | application | a single application needs it |
# | `CollectLogs`, `CheckAccessToken` | infrastructure | no business content |
#
# **Check.** Imagine that the travel agency also wants wristbands. `PrintWristband` would have to *move up* to the enterprise
# services, changing team and contract, although its code has not changed. The category does not describe the service itself,
# but **who uses it**.
#
# **Key takeaway.** A taxonomy that depends on usage keeps moving. Partitioning by domain is more stable: printing a
# wristband remains access control, whoever the client is.
#
# ### B2. How many messages can the bus carry?
#
# **Problem.** Grand Tempo aims at 300 sales per second. The bus handles 16 messages at a time, in 4 ms each. How many
# messages may a sale exchange at most? Compare three designs: the original orchestration (12 calls); parts that no longer
# need sub-calls (6 calls); a sale made in one block, then the issue of the ticket (2 calls).
#
# **Reminders.** One call is two messages. The capacity of the bus in messages is the number of places divided by the
# duration of a message: $16 / 0.004 = 4{,}000$ per second.
#
# **Solution.** With $m$ messages per sale, the bus carries $4{,}000 / m$ sales per second. We therefore need
# $m \leq 4{,}000 / 300 \approx 13.3$, that is six calls at most.

# %%
m = np.arange(2, 31)
fig, ax = plt.subplots(figsize=(8.8, 4.3))
ax.plot(m, [c17.bus_capacity(k) for k in m], color=INK2)
for calls, color in ((12, c17.SOA_COLOR), (6, c17.DOMAIN_COLOR), (2, c17.DOMAIN_COLOR)):
    top = c17.bus_capacity(2 * calls)
    ax.scatter([2 * calls], [top], color=color, s=70, zorder=3)
    ax.annotate(fmt(top, 0), (2 * calls, top), xytext=(7, 8), textcoords="offset points", color=color, fontsize=10)
ax.axhline(300, color=RED, ls="--", lw=1.2)
ax.text(30, 325, t("c17_x_need", n=300), color=RED, ha="right", fontsize=9.5)
ax.yaxis.set_major_formatter(lambda v, _: fmt(v, 0))
ax.set(xlabel=t("c17_x_lat_x"), ylabel=t("c17_lat_x"), ylim=(0, 1500), xlim=(0, 31))
title(ax, t("c17_x_lat_title"), t("c17_x_lat_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Check.** Let us simulate the second design at 300 sales per second, then at 320: the first case must hold, the second
# must come close to the limit.

# %%
for rate in (150, 300, 320):
    took = c17.bus_latency(rate, np.random.default_rng(6), messages=12)[1]
    print(rate, fmt(np.percentile(took, 95), 2))

# %% [markdown]
# **Key takeaway.** The original orchestration tops out at 167 sales per second, the second design at 333, the third at
# 1,000. The second is enough on paper, but with a margin of 10% only: one campaign from the magazine and everything slows
# down. **Before widening a mandatory crossing, count how many times you cross it.**
#
# ### B3. What should be shared?
#
# **Problem.** Take the seven notions of lecture 1. Suppose that a copied line costs 0.004 days of maintenance per year and
# per extra copy, and that a change to a shared notion costs half a day of coordination per dependent company. Which ones
# deserve to be shared?
#
# **Reminders.** The gain comes from the copies removed; the cost, from the frequency of change multiplied by the number of
# dependents. These figures are invented: only the reasoning matters.
#
# **Solution.** For each notion, balance = $0.004 \times \text{lines} \times (\text{companies} - 1) - 0.5 \times
# \text{changes} \times \text{companies}$.

# %%
fig, ax = plt.subplots(figsize=(8.8, 4.5))
for name, (users, size, _) in c17.NOTIONS.items():
    net, freq = c17.sharing_balance(name), c17.CHANGES_PER_YEAR[name]
    color = c17.DOMAIN_COLOR if net > 0 else c17.SOA_COLOR
    ax.scatter([freq], [len(users)], s=size / 2, color=color, alpha=0.85)
    ax.annotate(t(f"c17_n_{name}"), (freq, len(users)), xytext=(0, 17), textcoords="offset points", ha="center",
                fontsize=9.5)
    print(t("c17_x_share_line", name=t(f"c17_n_{name}"), net=fmt(net, 1)))
ax.text(1.2, 5.6, t("c17_x_gain"), color=c17.DOMAIN_COLOR, fontsize=11, fontweight="bold")
ax.text(11.4, 4.2, t("c17_x_loss"), color=c17.SOA_COLOR, fontsize=11, fontweight="bold", ha="center")
ax.set(xlabel=t("c17_x_share_x"), ylabel=t("c17_x_share_y"), xlim=(0, 13.5), ylim=(1.3, 7), yticks=range(2, 7))
title(ax, t("c17_x_share_title"), t("c17_x_share_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Check.** Three notions have a positive balance: Payment, Address and Artist. They change one to three times a year.
# Customer is the most requested of the seven, and yet the **worst** to share: twelve changes per year, six dependents,
# thirty-six days of coordination for eighteen days saved.
#
# Change the most fragile assumption, the half day of coordination. At a quarter of a day, the balance of Customer falls
# exactly to zero, and Invoice becomes profitable. The conclusion therefore depends on the cost of coordination, which good
# contracts and good tests reduce.
#
# **Key takeaway.** Popular does not mean worth sharing. Share what is **stable**, duplicate what **diverges**.
#
# ### B4. Hunting for business logic hidden in the bus
#
# **Problem.** The transformations configured in the bus are small scripts. Write a fitness function that spots those that
# contain business logic.
#
# **Reminders.** The bus may know where and in which format, never whether or how much. Let us translate: a condition on a
# field that is not technical is suspicious, and so is a computation on an amount. Python's `ast` module reads a script
# without running it.
#
# **Solution.** `business_rules` walks through the tree of each script.

# %%
for name, source in c17.BUS_RULES.items():
    print(f"[{name}]\n{source}\n")
found = c17.business_rules()
for name, reasons in found.items():
    print(t("c17_x_rules_ko", name=name, why=", ".join(t(f"c17_x_why_{r}") for r in reasons)))
clean = {k: v for k, v in c17.BUS_RULES.items() if k not in found}
assert not c17.business_rules(clean)
print(t("c17_x_rules_ok"))

# %% [markdown]
# **Check.** The two technical rules, routing and choosing the XML parser, pass. `loyal_customer` is the real culprit: a
# loyalty discount computed in the plumbing, which Backbeat knows nothing about. `young_audience` decides according to age:
# it is a marketing rule, also in the wrong place.
#
# That leaves `to_cents`, which converts euros into cents. It is a mere format conversion, hence a **false alarm**. We will
# add it to a list of exceptions, reviewed from time to time. Conversely, a script that called an external function would
# escape the check.
#
# **Key takeaway.** An imperfect fitness function is still useful: it starts a conversation when the rule appears, not five
# years later.
#
# ### B5. Kata: the "Swing & Co" merger
#
# **Problem.** A sheet music publisher (accounting package, customer package, old printing and mailing system) merges with a
# young company (online shop and streaming, modern, with APIs). Management wants common invoicing within six months. The old
# systems cannot be modified. What do you propose?
#
# **Reminders.** Separate two questions: *connecting what exists* and *building something new*. For each link, ask: must the
# format be translated? Can the other side wait?
#
# **Solution.**

# %%
c17.fig_merger()

# %% [markdown]
# The three old systems and the two modern ones are connected by a hub that routes and translates, asynchronously. Shop and
# Streaming, which already speak the same language, are connected **directly**: sending them through the hub would only add
# waiting. No price or discount rule in the hub.
#
# | Decision | Advantage | Drawback |
# |---|---|---|
# | A hub for the old systems | nothing to modify on their side, six months is feasible | one more component and one more skill |
# | Asynchronous | a slow old system does not block the shop | the invoice arrives with a delay |
# | Direct API between modern systems | simple and fast | a link that the hub does not see |
# | No canonical customer | each keeps its own model | translations to maintain |
#
# **Check.** The hub stops for an hour: the shop still sells, invoices wait in the queue. A discount changes: only one system
# is modified. Is a hub really needed? With five systems, ten pairs are possible, and five connectors are enough for the
# hub. If only three or four pairs talk, direct links would be enough in number. Here it is **translation**, and the
# impossibility of modifying the old systems, that justify the hub, not the number of links.
#
# **Key takeaway.** A hub is justified by what it translates. It must be possible to describe it without using a single word
# of the business.
#
# ---
#
# **Next chapter:** [microservices](../18_microservices/README.md), born largely as a reaction to this style.
