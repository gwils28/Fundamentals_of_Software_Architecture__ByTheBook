# %% [markdown]
# # Chapter 23 - Exercises
#
# [Version française](../../fr/23_diagramming/23_exercises.ipynb)
#
# Part A answers the discussion questions of the book (rephrased). Part B offers original exercises on Backbeat:
# **problem, reminders, solution, check, key takeaway**. Take a sheet of paper: here, we draw.
#
# | Exercise | Subject | Notion |
# |---|---|---|
# | A1 to A4 | Questions from the book | attachment, C4, dashes, title and key |
# | B1 | To each their own view | choosing the right diagram |
# | B2 | Misread dashes | consequence of an ignored convention |
# | B3 | Repairing a diagram with an automatic reviewer | drawing rules |
# | B4 | Detecting a stale diagram | diagrams as code |
# | B5 | Drawing a context | C4, level 1 |

# %%
from archkit.i18n import set_lang, t
set_lang("en")
import matplotlib.pyplot as plt
from archkit import ch23_diagramming as c23
from archkit.plotting import set_style, title, COLORS, INK2
set_style()

# %% [markdown]
# ## Part A - Questions from the book
#
# **A1. What is irrational artifact attachment, and why does it matter when documenting an architecture?**
#
# It is the tendency to defend an object in proportion to the time spent making it, not to its value. For a diagram, the
# effect is vicious: the more beautiful it is, the less its author accepts to correct it, *and the less others dare to
# criticise it*. Yet it is at the beginning, when we are wrong most often, that everything must be open to change. Hence
# the rule: throwaway drawings first, and a polished tool later, once the ideas have stopped moving.
#
# **A2. What are the four Cs of C4?**
#
# **Context** (the system seen from outside, with its users and neighbours), **Containers** (what runs or stores data:
# applications, databases, queues), **Components** (the blocks inside a container), and **Code**, which the book calls
# *Class*. Not to be confused with the "4 Cs" of chapter 25, which are about communication.
#
# **A3. What does a dashed line between two components mean?**
#
# **Asynchronous** communication: the sender drops a message and carries on without waiting. A solid line indicates a
# **synchronous** call: the caller waits for the answer. The difference is not graphical: it says whether a failure on
# the right stops what is on the left.
#
# **A4. Why are a title and a key always needed?**
#
# The **title** says which question the diagram deals with; without it, readers judge the drawing on what it does not
# show. The **key** fixes the meaning of shapes, colours and lines; without it, everyone invents one. And a diagram
# travels: in six months it will be pasted into a presentation, far from its author. Whatever is not written on it is
# lost.

# %% [markdown]
# ## Part B - Exercises on Backbeat
#
# ### Exercise B1 - To each their own view
#
# **Problem.** Which diagram would you show to each of these people? Only one per person.
#
# 1. The sales director, who asks: "with which partners do we share data?"
# 2. The operations engineer, who prepares the monitoring of the festival opening.
# 3. A developer who joins the Orders team on Monday.
# 4. A developer who is looking for the reason why some customers are charged without receiving a ticket.
# 5. The group that bought Backbeat, which wants to know which activities stop if a data centre is closed.
#
# **Reminders.** C4 zooms from the system to the code; the sequence shows order and waiting; ArchiMate links business and
# technology.

# %% [markdown]
# **Solution.**
#
# | # | View | Why |
# |---|---|---|
# | 1 | Context (C4, level 1) | the partners are its neighbours; no technical detail |
# | 2 | Containers (level 2) | each box is a thing to monitor, each line a possible failure |
# | 3 | Components of Orders (level 3), after a reminder of level 2 | she will change the inside of that box |
# | 4 | Sequence | the bug is in **the order**: charge accepted, then event not sent |
# | 5 | ArchiMate-like view | the only one that links a machine to an activity |
#
# **Check.** For each row, try to answer the question with the view of the row above. If the answer comes just as easily,
# your choice is debatable; if information is missing, it is justified.
#
# > **Key takeaway.** We do not choose a diagram according to what we know, but according to **the reader's question**.
#
# ### Exercise B2 - Misread dashes
#
# **Problem.** On the container diagram, the steps that follow the purchase (tickets, e-mails, settlement, reports) are
# dashed. The key was cut off when printing, and a new team codes everything as synchronous calls. What response time
# does it get, instead of what time?
#
# **Reminders.** Mean durations in milliseconds: order 20, seating 25, payment 180, tickets 45, notifications 60,
# settlement 35, reports 90. Successive synchronous calls add up.

# %%
fig, ax = plt.subplots(figsize=(9.6, 3.4))
names = c23.DURING + c23.AFTER
colors = dict(zip(names, COLORS + [INK2]))
for y, reading in enumerate(("right", "wrong")):
    x = 0
    for name, ms in c23.purchase_ms(reading).items():
        ax.barh(y, ms, left=x, color=colors[name], height=0.55)
        if reading == "wrong":
            ax.text(x + ms / 2, y + 0.33, t("bb_" + name), ha="left", fontsize=8, rotation=35, color=INK2)
        x += ms
    ax.text(x + 6, y, f"{x} ms", va="center", fontsize=11, fontweight="bold")
ax.set_yticks([0, 1], [t("c23_x_read_right"), t("c23_x_read_wrong")])
ax.set(xlabel=t("c23_x_wait_x"), xlim=(0, 520), ylim=(-0.4, 2.0))
title(ax, t("c23_x_wait_title"), t("c23_x_wait_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** Right reading: $20 + 25 + 180 = 225$ ms. Wrong reading: $225 + 45 + 60 + 35 + 90 = 455$ ms, twice as
# much. And that is not the worst part: the sale now depends on seven services instead of three. If reporting goes down,
# nobody can buy any more.
#
# **Check.** With services available 99.9% of the time, seven in series give $0.999^7 \approx 99.3$%, against
# $0.999^3 \approx 99.7$% for three.
#
# > **Key takeaway.** A missing key is not a presentation defect: it is an architecture defect waiting to happen.
#
# ### Exercise B3 - Repairing a diagram with an automatic reviewer
#
# **Problem.** Here is a diagram, described with text. The reviewer of the lecture finds its defects. Correct the
# description until there are zero problems, then say what the reviewer does not see.
#
# **Reminders.** `Spec(title, key, items, links)`; an item is `(name, shape, colour)`, a link is
# `(from, to, arrowhead?, line, text)`; `key` lists what the key explains.

# %%
draft = c23.Spec(
    title="Backbeat",
    items=(("Web", "box", "green"), ("Core", "box", "red"), ("Orders DB", "cylinder", "blue"), ("Stats", "box", "green")),
    links=(("Web", "Core", True, "-", ""), ("Core", "Orders DB", False, "-", "")))
web, orders, db, stats = t("c23_n_web"), t("c23_n_orders"), t("c23_x_orders_db"), t("c23_x_stats")
fixed = c23.Spec(
    title=t("c23_x_b3_title"),
    key=("shape", "line", "color"),
    items=((web, "box", "green"), (orders, "box", "green"), (db, "cylinder", "blue"), (stats, "box", "green")),
    links=((web, orders, True, "-", t("c23_x_pays")), (orders, db, True, "-", t("c23_x_stores")),
           (orders, stats, True, "--", t("c23_s_event"))))
for spec in (draft, fixed):
    issues = c23.review(spec)
    print(t("c23_rv_head", name=spec.title, n=len(issues)))
    for rule, detail in issues:
        print("  -", t("c23_rv_" + rule, x=detail))

# %% [markdown]
# **Solution.** Five problems: no key, "Core" too vague, an unexplained red colour, a link without a direction, "Stats"
# linked to nothing. The corrected version names the elements after their business role, keeps one colour per nature,
# gives every link a direction and explains its conventions.
#
# **What the reviewer does not see.** The title "Backbeat" passes the check although it says nothing. Nor does the program
# know whether the diagram is *true*, whether it shows too much, or whether it answers the reader's question. A human is
# still needed for that.
#
# **Check.** The first call prints five problems, the second one zero.
#
# > **Key takeaway.** Automate the check of the form to keep the reviewers' attention for the substance.
#
# ### Exercise B4 - Detecting a stale diagram
#
# **Problem.** The diagram on the wall dates from last year. The actual calls between services are extracted from the
# code. Which links are missing, which links no longer exist? Which of these gaps is the most dangerous?
#
# **Reminders.** Two sets of links are compared with two differences: *code minus diagram* and *diagram minus code*.

# %%
forgotten, stale = c23.drift(c23.WALL, c23.CODE)
for a, b in forgotten:
    print(t("c23_x_missing", a=t("c23_n_" + a), b=t("c23_n_" + b)))
for a, b in stale:
    print(t("c23_x_stale", a=t("c23_n_" + a), b=t("c23_n_" + b)))
c23.draw_drift()

# %% [markdown]
# **Solution.** Two real links are missing from the diagram, one drawn link has disappeared (it has become an event).
#
# The most dangerous is *Settlement → Tickets*: a coupling that nobody decided and nobody sees. The day *Tickets* changes,
# the payments to the venues will stop by surprise. The stale link only wastes time: people expect a dependency that is
# gone.
#
# **Check.** Add the two forgotten links to the list of the diagram and remove the stale one: `drift` must return two empty
# lists. Placed in continuous integration, this check fails the build as soon as the diagram lies.
#
# > **Key takeaway.** A diagram without a check is a photo; a diagram compared with the code is an up-to-date map. After
# > each gap, ask yourself which of the two is wrong: the drawing, or the code.
#
# ### Exercise B5 - Drawing a context
#
# **Problem.** Backbeat builds an **access control** system for venues. The customer shows a ticket, a steward handles
# refusals, the turnstiles open, and the list of sold tickets arrives from the ticketing system *before* the doors open,
# because the network of the venues is unreliable. Draw level 1.
#
# **Reminders.** A single system in the centre, the actors, the neighbouring systems, named and directed links. No product,
# no database.

# %%
c23.draw_gate()

# %% [markdown]
# **Solution.** Three points deserve attention:
#
# - **the centre has changed**: Backbeat ticketing, the hero of the lecture, becomes an external neighbour;
# - **the link with ticketing is dashed**: the list arrives in advance, and a network outage at 8 pm keeps nobody out. This
#   is the most important architecture decision of the diagram;
# - **the turnstiles are external**: each venue has its own hardware.
#
# **Check.** Show your drawing to someone without a word and ask them to tell the story of an evening. If they hesitate,
# note where: a name, an arrow or a key is missing there.
#
# > **Key takeaway.** Level 1 fits in five elements and already makes people talk about a failure. A good diagram is judged by
# > the questions it raises.
#
# **Back to the** [lecture](23_lecture_1_diagramming.ipynb).
