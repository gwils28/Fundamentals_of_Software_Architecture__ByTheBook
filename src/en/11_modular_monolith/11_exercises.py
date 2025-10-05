# %% [markdown]
# # Chapter 11 - Exercises
#
# [Version française](../../fr/11_modular_monolith/11_exercises.ipynb)
#
# Part A answers the book's discussion questions for this chapter (rephrased). Part B offers original exercises:
# **problem, reminders, solution, check, key takeaway**. Try on your own first.
#
# | Exercise | Subject | Notion |
# |---|---|---|
# | A1 to A5 | Questions from the book | differences, communication, risks, strengths, limits |
# | B1 | Rename a layered application | namespaces |
# | B2 | Limit the number of links of a module | governance |
# | B3 | Find the borrowed tables | data |
# | B4 | Two modules that talk too much | splitting into domains |
# | B5 | The jazz school | choosing structure and communication |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import matplotlib.pyplot as plt
from archkit import ch11_modular_monolith as c11
from archkit.plotting import set_style, title, GREEN, BLUE, INK2
set_style()

# %% [markdown]
# ## Part A - Questions from the book
#
# **A1. How does the modular monolith differ from the layered architecture?**
#
# Both are delivered as a single block. The difference is the **first sorting criterion**: technique for layers (presentation,
# business, persistence), domain for modules (orders, seating). As a consequence, a business change stays in one module, a
# technical change in one layer. A module may contain its own small layers.
#
# **A2. Peer to peer or mediator: what is the difference?**
#
# **Peer to peer**, a module calls another one directly: simple, but the links multiply. With a **mediator**, a component
# receives the requests and calls the modules, which no longer know one another. All are tied to the mediator: the coupling
# is gathered, not removed.
#
# **A3. What are the three common risks?**
#
# A block that is **too big** (slow changes, side effects, teams in each other's way, long startup); too much **shared code**,
# which erases the boundaries; too much **communication** between modules, a sign of badly split domains.
#
# **A4. Three strengths, and when to choose this style?**
#
# A low **cost**, great **simplicity** and good **modularity** for a monolith. Choose it with a tight budget and deadline, at the
# start of a system whose direction is not clear yet, with teams organised by domain, and when most changes come from the
# business.
#
# **A5. Since it is modular, why does it scale poorly and withstand failures badly?**
#
# Because its boundaries exist in the **code**, not at **run time**. All modules share the same process, the same memory, the
# same startup. Copies of Seating alone cannot be added; a serious error in Reporting stops everything, and the whole has to
# be restarted. Modularity helps the people who write the code; scalability requires units deployed separately.

# %% [markdown]
# ## Part B - Exercises on Backbeat
#
# ### Exercise B1 - Rename a layered application
#
# **Problem.** Suggest a "domain first" name for these files. Which one is a problem?
#
# 1. `backbeat.presentation.seat_map`
# 2. `backbeat.business.price_rules`
# 3. `backbeat.persistence.seat_repository`
# 4. `backbeat.presentation.refund_form`
# 5. `backbeat.business.helpers`
#
# **Reminders.** In a modular monolith, the name starts with the module, then comes the technical nature.
#
# **Solution.**
#
# | Before | After | Remark |
# |---|---|---|
# | `presentation.seat_map` | `seating.pages.seat_map` | the domain is obvious |
# | `business.price_rules` | `pricing.rules` | |
# | `persistence.seat_repository` | `seating.store` | joins file 1 in the same folder |
# | `presentation.refund_form` | `orders.pages.refund` *or* `payments.pages.refund` | **a decision to make** |
# | `business.helpers` | no obvious name | **to be dismantled** |
#
# The fourth is a genuine business question: is a refund first about the order or about the money? The answer lies with the
# users, not in the code. The fifth is a catch-all: each function must join the module that uses it, even if two or three
# small ones get duplicated.
#
# **Check.** Each file name must answer "what is this about?" before "which technique is it?".
#
# > **Key takeaway.** A file that is hard to rename is a piece of information: it points at a boundary nobody has decided on
# > yet.
#
# ### Exercise B2 - Limit the number of links
#
# **Problem.** The team adopts the rule: *no module is linked to more than five others* (incoming and outgoing links). Does
# Backbeat's plan comply? What should be done if not?
#
# **Reminders.** `c11.coupling_points` gives, for each module, the incoming and outgoing links.

# %%
points = c11.coupling_points(c11.module_graph(c11.clean_code()))
incoming, outgoing = ({m: p[k] for m, p in points.items()} for k in (0, 1))
fig, ax = plt.subplots(figsize=(8.6, 4.6))
c11.bars(ax, incoming, color=BLUE, label=t("c11_x_cp_in"))
c11.bars(ax, outgoing, color=GREEN, label=t("c11_x_cp_out"), left=list(incoming.values()))
ax.axvline(5, color=INK2, lw=1.2, ls="--")
ax.set_xlabel(t("c11_x_cp_x"))
ax.legend(loc="lower right")
title(ax, t("c11_x_cp_title"), t("c11_x_cp_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** Orders has 7 links (2 incoming, 5 outgoing) and exceeds the limit. Three answers:
#
# - **raise the limit** to 7: honest if we believe Orders is central by nature, but the rule no longer protects much;
# - **grant a written exception** to Orders, and keep 5 for the others;
# - **introduce a purchase mediator**: the five outgoing links leave it, and Orders is left with its two incoming links and
#   the mediator.
#
# **Check.** Each link is counted twice, once at each end: the bars must add up to $2 \times 12 = 24$.
#
# > **Key takeaway.** There is nothing sacred about the number 5. A limit exists to trigger a conversation at the right time,
# > with a threshold chosen by the team and revised knowingly.
#
# ### Exercise B3 - Find the borrowed tables
#
# **Problem.** All the import checks are green. Yet every change to the `seats` table breaks sales. Here are the SQL queries
# of each module. Who uses someone else's tables? Which case is the most serious?
#
# **Reminders.** A table follows `FROM` or `JOIN` when it is read, `INTO` or `UPDATE` when it is written. `c11.OWNER` gives the
# owner of each table.

# %%
c11.draw_table_access(c11.QUERIES)

# %% [markdown]
# **Solution.** The most serious case is red: **Orders writes into Seating's table**. Two modules modify the same rows, and
# Seating's rules (a held seat cannot be sold) are bypassed. To be fixed first: Orders must call `seating.api`.
#
# The amber cells are reads. Tickets reads the concert's title: a call to Catalogue is enough. Reporting reads everywhere;
# that is the nature of a summary module, and making it call several modules for each figure would be slow. It can be given
# SQL **views** published by each module (the view becomes the contract), or a copy of the data for analysis.
#
# **Check.** The figure shows a single red cell and four amber ones: Tickets, and three for Reporting.
#
# > **Key takeaway.** A shared database is a back door: it links modules without leaving a trace in the imports. Check tables
# > the way you check code.
#
# ### Exercise B4 - Two modules that talk too much
#
# **Problem.** Calls between modules were measured over a day. Which pair produces the most traffic? If its two modules were
# merged, what share of the calls would still cross a boundary? Should they be merged?
#
# **Reminders.** Too many exchanges between two modules suggest that the boundary is in the wrong place.

# %%
total = sum(c11.CALLS.values())
print(t("c11_x_before", n=total))
ranked = sorted(c11.CALLS, key=c11.CALLS.get, reverse=True)
for pair in ranked[:3]:
    print(t("c11_x_merge", a=t("bb_" + pair[0]), b=t("bb_" + pair[1]),
            p=fmt(c11.crossing_after_merge(c11.CALLS, pair), 0, pct=True)))

# %% [markdown]
# **Solution.** Orders and Seating exchange 310,000 calls out of 560,000. Merging them would bring the traffic between modules
# down to 45% of the total. It is tempting, but the result would be a big module with two quite distinct roles, and Seating is
# precisely the one we will want to isolate for festival openings.
#
# Before merging, we must look at **what these calls contain**. If Orders asks for the state of each seat one by one, the door
# is badly designed: a single function `hold(seats)` for the whole basket would divide the traffic without touching the
# boundary.
#
# **Check.** $(560 - 310) / 560 \approx 45$%.
#
# > **Key takeaway.** Intense exchange has two possible causes: a boundary in the wrong place, or a door that is too narrow. Try
# > to fix the door first, because it is the cheapest.
#
# ### Exercise B5 - The jazz school
#
# **Problem.** A music school wants to manage enrolments, room schedules, invoicing and instrument loans. Three developers, 400
# students, a modest budget. The school hopes to open other sites in two years. Suggest: a style, a structure, a way of
# communicating, a data organisation, and the first check to automate.
#
# **Reminders.** Every answer is justified by the context; say what would make you change your mind.
#
# **Suggested solution.**
#
# | Decision | Choice | Reason | What would change our mind |
# |---|---|---|---|
# | Style | modular monolith | small budget, uncertain future, mostly business requests | a site with its own load or rules |
# | Structure | a single repository | three people, common deliveries | a second team |
# | Communication | peer to peer | few links: an enrolment creates an invoice and books a class | a journey of five steps or more |
# | Data | one database, one schema per module | a single backup, visible boundaries | heavy analyses that slow down daily work |
# | First check | "enter through the door only" | the best value, ten lines | nothing: always keep it |
#
# **Check.** Cross-examination: which characteristic does this choice sacrifice? Fault tolerance. A failure stops enrolments and
# schedules together. For a school open in the daytime, that is acceptable; it had to be said.
#
# > **Key takeaway.** A good answer is not the name of a style, it is a series of choices tied to a context, with their price and
# > their expiry date.
#
# **Back to** [lecture 1](11_lecture_1_modules_by_domain.ipynb) or [lecture 2](11_lecture_2_boundaries_and_evolution.ipynb).
