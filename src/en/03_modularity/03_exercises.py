# %% [markdown]
# # Chapter 3 - Exercises
#
# [Version française](../../fr/03_modularity/03_exercises.ipynb)
#
# Part A answers the book's discussion questions for this chapter (rephrased). Part B offers original exercises on Backbeat: **problem,
# reminders, solution, check, key takeaway**. Take a sheet of paper: three of them can be solved by hand before being checked by code.
#
# | Exercise | Subject | Notion |
# |---|---|---|
# | A1 to A7 | Questions from the book | granularity, coupling, cohesion, connascence |
# | B1 | Seven neighbourhoods to name | levels of cohesion |
# | B2 | The desk that does everything | LCOM by hand, then a split |
# | B3 | Four new modules | instability, abstractness, distance |
# | B4 | Tickets refused at the entrance | connascence of algorithm |
# | B5 | The snake that bites its tail | dependency cycle |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import matplotlib.pyplot as plt
from archkit import ch03_modularity as c3
from archkit import metrics
from archkit.plotting import set_style, title, BLUE
set_style()

# %% [markdown]
# ## Part A - Questions from the book
#
# **A1. What is the difference between modularity and granularity? Give an example of each.**
#
# Modularity is the fact of dividing a system into pieces. Granularity is the size of these pieces. *Modularity*: Backbeat separates Payments
# and Tickets, which changed for different reasons. *Granularity*: do we need a single Payments module, or one for charging and one for
# refunds? The first question is about the borders, the second about their number.
#
# **A2. What is the difference between coupling and cohesion?**
#
# Cohesion measures how much the parts *of one module* need each other. Coupling measures the links *between different modules*. We generally
# look for strong cohesion and weak coupling, and the two go hand in hand: cutting a cohesive module creates coupling.
#
# **A3. What does "connascence" mean?**
#
# Two pieces are connascent if changing one forces us to change the other for the system to remain correct. It is a vocabulary that describes the
# *kind* of coupling, not just its existence.
#
# **A4. What is the difference between static and dynamic connascence?**
#
# The static kind can be seen by reading the code (a name, a type, an order of arguments). The dynamic kind only reveals itself at run time (an
# order of calls, a delay, values that must change together, a shared object).
#
# **A5. Which form is the strongest?** Connascence **of identity**: several components must refer to exactly the same object, for example the same
# shared queue.
#
# **A6. Which form is the weakest?** Connascence **of name**: agreeing on the name of a method. It is also the most desirable, because tools rename
# everywhere in one go.
#
# **A7. Within a code base, which is preferable: static or dynamic?** The **static** kind. It is detected by simple code analysis, and improved
# with common tools. Dynamic connascence can stay hidden for months, like the race for a seat in lecture 2.

# %% [markdown]
# ## Part B - Exercises on Backbeat
#
# ### Exercise B1 - Seven neighbourhoods to name
#
# **Problem.** What is the level of cohesion of each of these groupings?
#
# 1. A module that checks that a seat is free, holds it for ten minutes and releases it.
# 2. A `utils.py` module: convert a date, resize an image, compute a VAT amount.
# 3. A "night" module: at 3 am, purge the baskets, back up the database, send the reports.
# 4. A module that reads a bank statement, then passes the lines it read on to the matching with the sales.
# 5. A "notifications" module: e-mail, text message, paper letter.
# 6. A module that, from the same concert record, updates the poster and the artist's contract.
# 7. A "venue opening" module: switch the alarm off, then the lights on, then open the doors.
#
# **Reminders.** Ask yourself *what the parts share*: a purpose, data that flows, common data, an order, a moment, a resemblance, or nothing.
#
# **Solution.**
#
# | # | Level | What is shared |
# |---|---|---|
# | 1 | Functional | a single purpose |
# | 2 | Coincidental | nothing |
# | 3 | Temporal | the time of day |
# | 4 | Sequential | the output of one feeds the other |
# | 5 | Logical | a resemblance |
# | 6 | Communicational | the same data |
# | 7 | Procedural | an order |
#
# **Check.** Case 5 is debatable, and this is deliberate. If these three ways of sending share one mechanism (choose the channel, retry, keep a
# trace), the module serves a single purpose: "tell someone". It becomes functional. Cohesion depends on what the module *does*, not on its title.
#
# > **Key takeaway.** A plural name ("exports", "tools", "notifications") is a hint of logical cohesion. It deserves the question: do these elements
# > change together?
#
# ### Exercise B2 - The desk that does everything
#
# **Problem.** Here is the `BoxOffice` class. a) By hand, compute LCOM 1, LCOM 96b and the number of groups. b) Suggest a split. c) Compute again for
# the main class you obtain.
#
# **Reminders.** $\mathrm{LCOM}_1 = \max(0, P - Q)$; $\mathrm{LCOM}_{96b}$ is the mean, over the fields, of the share of methods that do not use the
# field. We ignore the constructor.

# %%
print(c3.BOX_OFFICE)

# %% [markdown]
# **Solution.**
#
# a) Five methods, hence $5 \times 4 / 2 = 10$ pairs. Two pairs share a field: `is_free` with `sell` (the seats), `sell` with `refund` (the till). So
# $Q = 2$, $P = 8$, and $\mathrm{LCOM}_1 = 6$.
#
# The seats and the till are each ignored by 3 methods out of 5, the printer and the badge reader by 4 out of 5:
#
# $$\mathrm{LCOM}_{96b} = \frac{0.6 + 0.6 + 0.8 + 0.8}{4} = 0.70$$
#
# Three groups: sales (seats and till, linked by `sell`), printing, the staff door.
#
# b) Three classes, one per group.

# %%
parts = {"BoxOffice": c3.BOX_OFFICE, "SeatSales": c3.BOX_OFFICE_AFTER, "TicketPrinter": c3.BOX_OFFICE_AFTER,
         "StaffDoor": c3.BOX_OFFICE_AFTER}
fig, axes = plt.subplots(2, 2, figsize=(11.5, 6), height_ratios=(5, 2.4))
for ax, (name, source) in zip(axes.flat, parts.items()):
    c3.class_panel(ax, source, name)
    uses = c3.method_fields(source, name)
    print(t("c3_x_lcom", name=name, a=c3.lcom1(uses), b=fmt(c3.lcom96b(uses)), c=len(c3.groups(uses))))
fig.tight_layout()
plt.show()

# %% [markdown]
# c) `SeatSales` has 3 methods: two pairs out of three share a field, so $\mathrm{LCOM}_1 = 0$, and there is a single group.
#
# **Check.** The printed numbers must confirm 6, 0.70 and 3 for `BoxOffice`, then 0, 0.33 and 1 for `SeatSales`.
#
# Should we go further, and separate the seats from the till? The `sell` method touches both: separating them would force us to coordinate them. This
# is Constantine's test: here, the cut would hurt.
#
# > **Key takeaway.** The number of groups gives the split directly. LCOM 1 and 96b say *that* there is a problem, the groups say *where to cut*.
#
# ### Exercise B3 - Four new modules
#
# **Problem.** By hand, compute $I$, $A$ and $D$ for these modules, then give a diagnosis.
#
# | Module | Dependants $C_a$ | Dependencies $C_e$ | Abstract classes | Concrete classes | Changes per quarter |
# |---|---|---|---|---|---|
# | Access control | 1 | 3 | 1 | 3 | 5 |
# | Taxes | 8 | 0 | 0 | 6 | 9 |
# | Venue interfaces | 6 | 2 | 6 | 2 | 1 |
# | Web pages | 0 | 9 | 0 | 12 | 30 |
#
# **Reminders.** $I = C_e / (C_a + C_e)$, $A = m_a / (m_a + m_c)$, $D = |A + I - 1|$.

# %%
data = {"access": (1, 3, 1, 3, 5), "tax": (8, 0, 0, 6, 9), "ports": (6, 2, 6, 2, 1), "web": (0, 9, 0, 12, 30)}
fig, ax = plt.subplots(figsize=(8, 6.4))
c3.main_sequence_axes(ax)
beside = {"access": (-0.05, "right"), "tax": (0.05, "left"), "ports": (0.04, "left"), "web": (-0.06, "right")}
for name, (ca, ce, abstract, concrete, changes) in data.items():
    i, a = ce / (ca + ce), abstract / (abstract + concrete)
    ax.scatter(i, a, s=60 + 14 * changes, color=BLUE, zorder=4)
    ax.text(i + beside[name][0], a + 0.05, t(f"c3_x_{name}"), ha=beside[name][1], va="center", fontsize=10)
    distance = metrics.main_sequence_distance(a, i)
    print(t("c3_x_row", name=t(f"c3_x_{name}"), i=fmt(i), a=fmt(a), d=fmt(distance)))
title(ax, t("c3_x_seq_title"), t("c3_x_seq_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.**
#
# | Module | $I$ | $A$ | $D$ | Diagnosis |
# |---|---|---|---|---|
# | Access control | 0.75 | 0.25 | 0 | on the line: do nothing |
# | Taxes | 0 | 0 | 1 | zone of pain, *and* 9 changes a quarter: **deal with it first** |
# | Venue interfaces | 0.25 | 0.75 | 0 | on the line, but it depends on two modules: which ones? |
# | Web pages | 1 | 0 | 0 | changes thirty times, disturbs nobody: perfect |
#
# For Taxes, each country has its own rules and they change often. A contract ("which tax for this ticket?") and one implementation per country solve the
# problem. This is the idea of the microkernel, in chapter 13.
#
# **Check.** Three modules out of four have $D = 0$ with very different positions. The distance does not reward a place, but a *balance*.
#
# > **Key takeaway.** "Changes often" and "heavily used" are two qualities, taken separately. It is their combination, without abstraction, that hurts.
#
# ### Exercise B4 - Tickets refused at the entrance
#
# **Problem.** Each barcode ends with a check key: a digit computed from the others. The printer computes it, and the gate of the venue computes it again to
# detect fakes. One evening, a developer "fixes" the printer: the weights now alternate 3 and 1, instead of 1 and 3.
#
# a) What happens at the entrance? b) Which form of connascence is it? c) How can it be weakened, knowing that the gate is another program, in another
# building?
#
# **Reminders.** The key completes the weighted sum up to the next multiple of ten.

# %%
def key_printer(digits):
    return -sum(d * (3, 1)[i % 2] for i, d in enumerate(digits)) % 10


def key_gate(digits):
    return -sum(d * (1, 3)[i % 2] for i, d in enumerate(digits)) % 10


def digits_of(number):
    return [int(c) for c in f"{number:06d}"]


for number in (120457, 120458):
    print(t("c3_x_scan", code=number, a=key_printer(digits_of(number)), b=key_gate(digits_of(number))))
refused = sum(key_printer(digits_of(n)) != key_gate(digits_of(n)) for n in range(100_000)) / 100_000
print(t("c3_x_share", share=fmt(refused, 0, pct=True)))

# %% [markdown]
# **Solution.**
#
# a) Four valid tickets out of five are refused. One in five gets through *by chance*, which makes the failure puzzling: "it works for me".
#
# b) Connascence **of algorithm**, between two **services**. It is the strongest static form, at the greatest distance.
#
# c) Three options, with no absolute winner:
#
# | Option | What becomes of the link | Price |
# |---|---|---|
# | Shared library | of name (a function) | both programs have to be updated; two versions may coexist |
# | The gate asks the Tickets service | of name and type (a contract) | a network failure blocks the entrance |
# | Version number in the barcode | the algorithm is still duplicated, but the disagreement is detected | one more character, several algorithms to keep |
#
# For a venue that must work offline, the first and the third combine well.
#
# **Check.** Write a test that compares the two functions on a thousand numbers. It would have failed before the release, provided someone knows that *both*
# exist. That is the whole problem.
#
# > **Key takeaway.** Connascence of algorithm at a distance appears in no import graph. We find it by asking: "who else does this calculation?"
#
# ### Exercise B5 - The snake that bites its tail
#
# **Problem.** Orders tells Loyalty to add points; Loyalty uses Notifications; Notifications reads the order again to write its message. a) Find the cycle
# with code. b) Why is it a nuisance? c) Break it.
#
# **Reminders.** A cycle is a set of modules where we can go from any one to any other by following the arrows (a *strongly connected component*).

# %%
for when, sources in (("before", c3.CYCLE), ("after", c3.CYCLE_BROKEN)):
    found = [", ".join(cycle) for cycle in metrics.cycles(metrics.imports_graph(sources))]
    print(t("c3_x_cyc", when=t("c3_" + when), found="; ".join(found) or t("c3_x_cyc_none")))
spots = {"orders": (3.5, 3.9), "loyalty": (1.2, 2.0), "notifications": (3.5, 0.6), "reporting": (5.9, 3.0)}
spots_after = {"loyalty": (2.3, 3.9), "notifications": (6.0, 3.9), "orders": (3.9, 2.2), "reporting": (1.0, 2.2),
               "events": (3.9, 0.6)}
fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
c3.small_map(axes[0], c3.CYCLE, spots, t("c3_x_cyc_before"), t("c3_x_cyc_sub"))
c3.small_map(axes[1], c3.CYCLE_BROKEN, spots_after, t("c3_x_cyc_after"), t("c3_x_cyc_sub_after"),
             sides={("loyalty", "events"): ("bottom", "left"), ("notifications", "events"): ("bottom", "right")})
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.**
#
# a) The check finds a cycle of three modules: Orders, Loyalty and Notifications.
#
# b) None of the three can be understood, tested or released without the other two. In practice, **a cycle is a single module pretending to be several**.
# Worse, it grows: any module plugged into one inherits the others.
#
# c) The least justified arrow is the one from Orders to Loyalty: selling a ticket does not need points. Orders **publishes** an "order confirmed" event, in a
# small module without dependencies. Loyalty and Notifications subscribe to it.
#
# **Check.** The check no longer finds any cycle. Notice that we do not have fewer arrows: there were 5, there are now 7. They simply all go in the same
# direction.
#
# **The price.** When reading Orders, we no longer see what happens after the sale. This is the trade-off of events, which we will meet again in chapter 15.
#
# > **Key takeaway.** To break a cycle, look for the arrow that would surprise a business expert, and invert it with a contract or an event.
#
# **Back to** lectures [1](03_lecture_1_modules_and_cohesion.ipynb) **and** [2](03_lecture_2_coupling_and_connascence.ipynb).
