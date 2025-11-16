# %% [markdown]
# # Chapter 14 - Exercises
#
# [Version française](../../fr/14_service_based/14_exercises.ipynb)
#
# Part A answers the discussion questions of the book (rephrased). Part B offers original exercises: **problem, reminders, solution,
# check, key takeaway**. Try on your own first.
#
# | Exercise | Subject | Notion |
# |---|---|---|
# | A1 to A8 | Questions from the book | domains, risks, topologies, quanta |
# | B1 | Count the quanta of four variants | synchronous coupling |
# | B2 | Refine the split of the schema | entity libraries |
# | B3 | Swap two seats without losing anything | ACID transaction |
# | B4 | Compare three availabilities by hand | shared database or not |
# | B5 | Kata: "Mouthpiece & Reed" | complete design |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import sqlite3
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch14_service_based as c14
from archkit.sim import availability_series, downtime_minutes
from archkit.plotting import set_style, title, GREEN, AMBER, INK2
set_style()

# %% [markdown]
# ## Part A - Questions from the book
#
# **A1. Why are they called "domain" services?**
#
# Because each service covers a domain of the business, or a large share of it (selling, seating, paying venues), and not a technical
# layer. It is therefore coarse-grained, and a business request usually falls within a single service.
#
# **A2. Name two common risks of this style.**
#
# Services that **call each other too much**, a sign of badly placed boundaries or of a badly chosen style. And **too many services** around the
# same database: beyond a dozen, connections, tests, deployments and schema changes become painful. A third can be added: the single entity
# library, which forces everything to be redeployed.
#
# **A3. Which database topologies can be used?**
#
# All three: a database **shared** by all (the most frequent), databases **by group of domains**, or a database **dedicated** to each service.
# Few distributed styles accept the first one so well.
#
# **A4. How can changes to the shared database be controlled?**
#
# Split the schema into logical parts, give each its entity library, lock the common part and entrust its changes to a specific team. Proceed by
# adding, then migrating, then deleting. And version the libraries, so that each service moves at its own pace.
#
# **A5. Does a domain service need a container?**
#
# No. It is deployed like any application: on a server, in a virtual machine or in a container. The container becomes comfortable when the number of
# instances varies, but it is not a condition of the style.
#
# **A6. Which characteristics does this style support well?**
#
# Maintainability, testability, deployability and evolvability, each rated 4: a domain is modified, tested and delivered alone. Add a good isolation
# of failures between services, a simplicity and a cost that are moderate **for a distributed style**, and a quality that is rare in this family: ACID
# transactions.
#
# **A7. Why is elasticity modest?**
#
# Because large pieces are copied. One more instance carries modules that did not need it, takes more memory and starts more slowly. Facing a sudden
# rise, help arrives late. The shared database adds a limit: multiplying it is much harder than multiplying the services.
#
# **A8. How can the number of quanta be increased?**
#
# Separate **both** the database and the interface for a group of services, and replace the synchronous calls between groups with messages or copies.
# Separating the services alone is not enough: they remain tied by what they share. Exercise B1 shows it.

# %% [markdown]
# ## Part B - Exercises
#
# ### Exercise B1 - Count the quanta of four variants
#
# **Problem.** How many quanta do these four variants of Backbeat have?
#
# 1. Five services, one database, one interface.
# 2. Five services, one database, three interfaces.
# 3. Finance gets its own database and its own interface.
# 4. Like 3, and Tickets too; but Sales calls Tickets synchronously.
#
# What must change in variant 4 to obtain one more?
#
# **Reminders.** Two services belong to the same quantum if they are tied by something they share (database, interface) or by a synchronous call. On
# a graph, count the **connected groups**.

# %%
base = {s: ["db", "ui"] for s in c14.SERVICES}
v2 = {**base, "access": ["db", "ui_gates"], "finance": ["db", "ui_office"]}
v3 = {**base, "finance": ["db_finance", "ui_office"]}
v4 = {**v3, "access": ["db_access", "ui_gates"], "sales": ["db", "ui", "access"]}
for name, (needs, soft) in {"1": (base, ()), "2": (v2, ()), "3": (v3, ()), "4": (v4, ()),
                            "5": (v4, (("sales", "access"),))}.items():
    groups = c14.quanta(needs, soft)
    text = "  |  ".join(" + ".join(t(f"c14_s_{s}") for s in g) for g in groups)
    print(t("c14_x_quanta", v=name, n=len(groups), groups=text))

# %% [markdown]
# **Solution.** One, one, two, two.
#
# - Variant 2: three interfaces, but a single database. It ties everyone together: still **one** quantum.
# - Variant 4: Tickets has everything it needs to be independent, except that Sales waits for it on every purchase. As long as the call is
#   synchronous, their fates are linked.
#
# To gain a quantum (variant 5), Sales drops a **message** instead of calling: Tickets can be slow or stopped without hindering the sale. This is the
# subject of chapter 15.
#
# **Check.** The program looks for the connected groups in the graph and finds the same numbers.
#
# > **Key takeaway.** You do not count services to count quanta. You look for what **ties** them: a database, an interface, a call where one waits for
# > the other.
#
# ### Exercise B2 - Refine the split of the schema
#
# **Problem.** Today, a schema change redeploys 2.4 services on average. The "orders" part receives 25% of the changes and is used by three services:
# Sales, Tickets and Finance. Looking closely, 15 points concern orders (useful to all three) and 10 points concern payments (useful to Sales and
# Finance only).
#
# a) What is the gain if these two parts are separated?
# b) And if, in addition, the "common" part were emptied by giving its tables back to their domain (its 5 points go to "catalogue")?
# c) Should we go on until there is one library per table?
#
# **Reminders.** The mean number of redeployments is the sum, over the parts, of the change frequency multiplied by the number of services that use the
# part.

# %%
def expected(uses, frequency):
    return {p: f * len(c14.redeployed(p, uses)) for p, f in frequency.items()}


finer = {p: f for p, f in c14.CHANGES.items() if p != "orders"} | {"orders": 0.15, "payments": 0.10}
uses = {s: parts | ({"payments"} if s in ("sales", "finance") else set()) for s, parts in c14.USES.items()}
emptied = {**finer, "common": 0.0, "catalogue": 0.35}
cases = {"now": expected(c14.USES, c14.CHANGES), "finer": expected(uses, finer),
         "nocommon": expected(uses, emptied)}
for name, parts in cases.items():
    print(t("c14_x_gain", name=t(f"c14_x_{name}"), n=fmt(sum(parts.values()), 2)))
order = ["common", "catalogue", "seats", "orders", "payments", "tickets", "finance"]
fig, ax = plt.subplots(figsize=(9, 4.1))
for k, (name, color) in enumerate((("now", AMBER), ("nocommon", GREEN))):
    values = [cases[name].get(p, 0) for p in order]
    bars = ax.bar(np.arange(7) + 0.4 * k - 0.2, values, width=0.37, color=color,
                  label=t("c14_x_after") if k else t("c14_x_before"))
    for b in bars:
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.015, fmt(b.get_height(), 2), ha="center",
                fontsize=8.5, color=INK2)
ax.set_xticks(range(7), [t(f"c14_part_{p}") for p in order])
ax.set(ylabel=t("c14_x_part_y"), ylim=(0, 1.2))
ax.legend()
ax.grid(axis="x", visible=False)
title(ax, t("c14_x_part_title"), t("c14_x_part_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.**
#
# a) Before: $0.25 \times 3 = 0.75$. After: $0.15 \times 3 + 0.10 \times 2 = 0.65$. The mean goes from 2.40 to **2.30**. A small gain.
#
# b) The common part cost $0.05 \times 5 = 0.25$; its 5 points now cost $0.05 \times 3 = 0.15$. The mean goes down to **2.20**.
#
# c) No. The real remaining cost is "catalogue": it changes often and is used by three services. Cutting it finer will change nothing if each of them needs
# all of it. It is better to ask **why** Sales and Seating read the catalogue so much. And dozens of libraries have a management cost of their own.
#
# **Check.** The program finds 2.40, then 2.30, then 2.20. In each pair of bars, the initial state is on the left, the final state on the right.
#
# > **Key takeaway.** Splitting the schema follows a curve of diminishing returns. Start with the parts that are both **often modified** and **widely
# > shared**.
#
# ### Exercise B3 - Swap two seats without losing anything
#
# **Problem.** Ana (seat 7) and Bo (seat 21) want to swap places. The swap is refused if either ticket has already been scanned at the gate. Write the
# operation so that, in every case, nobody ends up with two seats or without a seat.
#
# **Reminders.** In Python, `with db:` commits the transaction when leaving the block, or cancels it if an exception occurs.

# %%
db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE seats (id INTEGER PRIMARY KEY, holder TEXT, scanned INTEGER)")
db.executemany("INSERT INTO seats VALUES (?, ?, 0)", [(7, "Ana"), (21, "Bo")])
db.commit()


def give(seat, holder):
    done = db.execute("UPDATE seats SET holder = ? WHERE id = ? AND scanned = 0", (holder, seat)).rowcount
    if not done:
        raise ValueError(f"seat {seat} already scanned")


def swap(a, b):
    with db:
        who = dict(db.execute("SELECT id, holder FROM seats"))
        give(a, who[b])
        give(b, who[a])


for scanned in (None, 21):
    if scanned:
        db.execute("UPDATE seats SET scanned = 1 WHERE id = ?", (scanned,))
        db.commit()
    try:
        swap(7, 21)
        print(t("c14_x_swap_ok"))
    except ValueError as error:
        print(t("c14_x_swap_ko", why=error))
    for person in ("Ana", "Bo"):
        print("   ", t("c14_x_state", who=person,
                       seats=[r[0] for r in db.execute("SELECT id FROM seats WHERE holder = ?", (person,))]))

# %% [markdown]
# **Solution.** The first swap succeeds: Ana moves to 21, Bo to 7. Then seat 21 is scanned. On the second attempt, the first write (giving 7 to Ana) does
# take place, the second fails, and the transaction **cancels the first one**. Everyone keeps exactly one seat.
#
# Note that the condition "not scanned yet" is written *inside* the update. Checking it beforehand, with a separate read, would leave a window during which
# the ticket could be scanned.
#
# **Check.** Remove `with db:` and commit after each `give`: on the second attempt, Ana holds seats 7 and 21, and Bo none.
#
# > **Key takeaway.** A transaction protects a rule that spans **several rows** ("one seat per person"). If these rows lived in two services, this rule would
# > become a real project.
#
# ### Exercise B4 - Compare three availabilities by hand
#
# **Problem.** Each service is available 99.9% of the time, each database 99.95%. A purchase needs Sales and Tickets. Compute the availability of the purchase
# in three cases:
#
# 1. shared database, Sales calls Tickets;
# 2. one database per service: Sales calls Catalogue, Seating and Tickets, each with its database;
# 3. like 2, but Sales keeps local copies and informs the others through messages.
#
# **Reminders.** When everything is needed, availabilities multiply (failures assumed independent). A year has 8,760 hours.

# %%
service, database = 0.999, 0.9995
for name, elements in (("shared", [service] * 2 + [database]), ("own", [service] * 4 + [database] * 4),
                       ("fallback", [service, database])):
    a = availability_series(elements)
    print(t("c14_x_av", name=t(f"c14_x_v_{name}"), a=fmt(a, 2, pct=True), h=fmt(downtime_minutes(a) / 60, 0)))

# %% [markdown]
# **Solution.** $0.999^2 \times 0.9995 \approx 99.75\%$; $0.999^4 \times 0.9995^4 \approx 99.40\%$; $0.999 \times 0.9995 \approx 99.85\%$.
#
# Surprise: giving each service its own database **reduces** the availability of the purchase (case 2), because it now depends on eight elements. Isolation only
# pays off if the synchronous calls are removed too (case 3), at the price of copies that lag slightly behind.
#
# **Check.** As a first approximation, add up the unavailabilities: case 1, $0.1 + 0.1 + 0.05 = 0.25\%$. That is indeed the result.
#
# > **Key takeaway.** Separating the data without changing the communication makes things worse. One database per service and asynchronous exchanges go together.
#
# ### Exercise B5 - Kata: "Mouthpiece & Reed"
#
# **Problem.** *Mouthpiece & Reed* rents and repairs wind instruments, in six shops. Customers book online or at the counter. A rental reserves an instrument, takes
# a deposit and the first monthly payment. Repairs last several weeks; the workshop follows its own steps. Invoices are sent every month. In September, when music
# schools start again, the traffic of the site is multiplied by ten for two weeks. Six developers. Propose an architecture: services, interfaces, databases, quanta. What
# is the most debatable point?
#
# **Reminders.** First look for what must be **in the same transaction**, then for what has **different needs** (load, hours, audience).

# %%
c14.fig_kata()

# %% [markdown]
# **One solution.**
#
# - **Transaction.** Renting = reserving the instrument + creating the contract + taking the payment. Rentals therefore writes to the stock, within a database shared by the
#   shop.
# - **Different needs.** The site suffers the September peak; the workshop and invoicing do not. Hence two quanta, each with its database and interfaces. Only Stock and
#   Rentals are copied for two weeks.
# - **The link.** An instrument goes to the workshop or comes back: a message or a regular copy is enough, because nobody waits for the answer to the second.
# - **Size.** Five services for six developers is already a lot.
#
# **The debatable point.** With six people, a **modular monolith** might do the job: traffic multiplied by ten for two weeks a year can be handled with a few more copies. The
# decisive argument would be the freedom to deliver the workshop without touching the site. If nobody asks for it, start simpler.
#
# **Check.** Read your proposal again with three questions. Which action needs two services at once? Which service changes at the same time as another? What happens on a
# Saturday if the workshop's database stops?
#
# > **Key takeaway.** A kata has no single answer. A good answer gives its reasons, its weak point, and what would change its author's mind.
#
# **Back to the lectures:** [1](14_lecture_1_domain_services.ipynb), [2](14_lecture_2_data_failures_evolution.ipynb).
