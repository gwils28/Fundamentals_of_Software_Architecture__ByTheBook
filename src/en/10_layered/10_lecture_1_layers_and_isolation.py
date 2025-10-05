# %% [markdown]
# # Chapter 10 - Lecture 1: layers that isolate
#
# [Version française](../../fr/10_layered/10_lecture_1_layers_and_isolation.ipynb)
#
# The **layered** architecture is probably the most widespread style. It is also the one people build without having
# chosen it: you start coding, you put the screens on one side and the SQL on the other, and there it is. This lecture
# explains what layers really bring, and on what condition. That condition fits in one word, **isolation**, and we are
# going to measure it on code.
#
# Outline:
# 1. Backbeat in its early days: four layers
# 2. The journey of a request
# 3. A split by technique, its benefit and its price
# 4. Closed layers, open layers
# 5. Measuring isolation
# 6. Adding a layer
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 10. The text, figures,
# data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch10_layered as c10
from archkit.diagrams import Sequence
from archkit.plotting import set_style, title, GREEN, AMBER
set_style()

# %% [markdown]
# ## 1. Backbeat in its early days: four layers
#
# "Club" stage: four developers, twelve venues, five requests per second. The budget is tight and tickets must be on sale
# before the summer. The team sorts the code by its **technical nature**:
#
# - **presentation** displays the pages and receives the clicks;
# - the **business** layer applies the rules: work out a price, hold a seat for ten minutes;
# - **persistence** translates requests into SQL;
# - the **database** keeps the data.

# %%
c10.draw_stack()

# %% [markdown]
# The right-hand column is the one that matters most. A layer is defined as much by **what it ignores** as by what it
# does. The checkout page does not know that the price comes from a table; persistence does not know that a screen
# exists. This ignorance is deliberate: what we do not know about cannot break us.
#
# The number of layers is not fixed. A small application often merges business and persistence (three layers). A large one
# sometimes adds a fifth. The style is also called "*n-tier*"; some people keep the word "tier" for layers installed on
# separate machines, which we will meet in lecture 2.
#
# > **Intuition.** In a restaurant, the dining room takes the order, the kitchen cooks, the storeroom supplies. The waiter
# > does not walk into the storeroom, not even for a bottle of water. It looks slow, until the day the storeroom is
# > reorganised without telling the dining room, and nobody notices.
#
# ## 2. The journey of a request
#
# A customer asks for the price of a balcony seat. Let us follow the request.

# %%
s = Sequence([t("customer"), t("c10_l_presentation"), t("c10_l_business"), t("c10_l_persistence"), t("database")],
             title=t("c10_seq_title"), subtitle=t("c10_seq_sub"), width=12,
             kinds=["neutral", "blue", "primary", "accent", "teal"])
s.call(0, 1, t("c10_seq_click")).call(1, 2, t("c10_seq_quote")).call(2, 3, t("c10_seq_base"))
s.call(3, 4, t("c10_seq_sql")).reply(4, 3, t("c10_seq_row")).reply(3, 2, t("c10_seq_30"))
s.work(2, t("c10_seq_rule")).reply(2, 1, t("c10_seq_24")).reply(1, 0, t("c10_seq_page"))
s.show()

# %% [markdown]
# **Reading the figure.** Three calls go down, three answers come back up, and a single step holds a business rule: the
# balcony costs 80% of the base price. Each layer only speaks to its neighbour, in its own vocabulary. Presentation talks
# about quotes, persistence about rows.
#
# This journey has two consequences that run through the whole chapter:
#
# - **clarity**: faced with a calculation bug, we know which layer to open;
# - **repetition**: every layer adds a call, even when it has nothing to do.
#
# ## 3. A split by technique, its benefit and its price
#
# Chapter 9 distinguishes two ways of splitting: by **technique** (screens, rules, SQL) or by **domain** (concerts, seats,
# orders). Layers belong to the first. Let us compare two ordinary changes.

# %%
c10.draw_two_changes()

# %% [markdown]
# **Reading the figure.** Each cell is a file. Rows are the layers, columns are Backbeat's domains.
#
# - On the left, the display framework is replaced. All the work fits in one row: a person who specialises in interfaces
#   can handle it alone. **Splitting by technique is excellent for technical changes.**
# - On the right, customer support wants to know why orders are cancelled. It takes a field on the screen, a rule, a query,
#   a column. Four files, one per layer, for a single idea.
#
# The "orders" domain does not exist anywhere in one piece: it is **smeared** over the full height. This is why
# domain-driven design (DDD, chapter 7) sits uneasily with this style. It is also why agility (responding quickly to
# change) is weak here: most of what a company asks for comes as columns, not rows.
#
# | | Split by technique | Split by domain |
# |---|---|---|
# | Change the display framework or the database | **one layer** | every module |
# | Add a business rule or field | every layer | **one module** |
# | Natural teams | experts in screens, rules, data | mixed teams by subject |
# | Find "everything about orders" | search each layer | open one folder |
#
# Chapter 11 will make the opposite choice, with the same code.
#
# ## 4. Closed layers, open layers
#
# A layer is **closed** when a request is not allowed to skip it. It is **open** when it can be bypassed to reach the next
# one.

# %%
c10.draw_open_closed()

# %% [markdown]
# To show the list of concerts, the direct read is tempting: there is no rule to apply, so why go through the business
# layer? In the 2000s this shortcut even had a pattern name, *Fast-Lane Reader*. It is shorter to write and slightly
# faster.
#
# The price comes later. With closed layers, each layer only knows its neighbour. Persistence can be changed **provided a
# single layer is told**. This is what is called **layers of isolation**: a change in one layer does not reach the others
# as long as the **contract** between them (the functions offered, their parameters, their results) stays put. And if the
# contract does move, only the layer above is concerned.
#
# With a shortcut, presentation knows persistence too. It becomes a second neighbour to warn.
#
# ## 5. Measuring isolation
#
# Let us build Backbeat's code: 7 pages, 6 business files, 4 persistence files and one database connection. The
# dependencies are not drawn by hand: they are **read from the `import` statements** of the code.
#
# The change: seat persistence used to return "free" or "sold", it must now also return "held until such a time". Its
# contract changes. Which files have to be edited?

# %%
c10.draw_isolation()

# %% [markdown]
# **Reading the figure.** Without shortcuts, 2 files: persistence and its only caller, Seating, which translates the new
# information and keeps its own contract. With shortcuts, 5 files, three of them pages. Nothing in those pages hinted that
# they depended on the format of a table.
#
# Was this case picked to make the point? To find out, let us draw 200 applications at random (20 pages, 8 business files,
# 6 stores) for each share of shortcuts, and measure **two** changes: the contract of a store changes, or a page shows one
# more piece of data.

# %%
shares = np.linspace(0, 1, 11)
store_change, new_field = c10.isolation_curve(shares, np.random.default_rng(3))
fig, ax = plt.subplots(figsize=(8.6, 4.6))
ax.plot(shares, store_change, color=AMBER, marker="o")
ax.plot(shares, new_field, color=GREEN, marker="o")
ax.text(0.4, 7.6, t("c10_curve_store"), color=AMBER, ha="center", fontsize=10)
ax.text(0.5, 2.5, t("c10_curve_field"), color=GREEN, ha="center", fontsize=10)
ax.set_ylim(0, 10.5)
ax.set_xlabel(t("c10_curve_x"))
ax.set_ylabel(t("c10_curve_y"))
title(ax, t("c10_curve_title"), t("c10_curve_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** The amber curve confirms the book's idea: from 3.4 files on average to 9.5 when every read is
# direct. But the green curve tells the other half: to show one more piece of data, the shortcut **saves** a file (3
# instead of 4), since a layer is skipped.
#
# So isolation is not free. It is an **insurance**: a small premium on every addition, in exchange for a limited bill the
# day a contract changes. The shortcut does the reverse. The right choice depends on how often each event happens;
# exercise B4 computes the break-even point.
#
# What this model ignores: editing a file does not always cost the same, and a *forgotten* change (the page nobody thought
# of fixing) costs far more than a change that was made.
#
# | | Closed layers | Open layers |
# |---|---|---|
# | Effect of a contract change | contained in the layer above | spreads to everyone who skips |
# | Replacing a whole layer | possible | hard |
# | Simple read | a detour | direct |
# | Amount of code | more hand-over functions | less |
# | Choose for | the main path of requests | utility layers, very stable reads |
#
# ## 6. Adding a layer
#
# Here is a case where opening a layer is the right decision. The business layer contains shared objects (dates, audit,
# logging). The team decides that pages may not use them. But pages have access to the business layer, hence to everything
# inside it: the rule rests on goodwill.

# %%
c10.draw_services_layer()

# %% [markdown]
# **Reading the figure.** The shared objects move into a new layer, below the business layer. As Business stays **closed**,
# pages can no longer reach Services: the ban becomes a property of the structure. Services, on the other hand, must be
# **open**, otherwise every SQL read would have to cross a toolbox of date functions before reaching persistence.
#
# Two habits worth keeping:
#
# - **write down which layers are open, and why**. Otherwise everyone invents their own rule and the application ends up
#   looking like the version with shortcuts;
# - **do not add a layer without a reason**. Each layer adds a floor to the journey of *every* request.
#
# > **Key takeaway.** Layers sort the code by technique: simple, familiar, and ideal for technical changes. Their real value
# > is isolation, which only exists if the layers on the main path are **closed**. A shortcut saves a little on each
# > addition and costs a lot at the first contract change. An open layer is useful, provided it is a written decision.
#
# **Next:** [lecture 2, sinkholes, deployment and governance](10_lecture_2_sinkhole_and_governance.ipynb).
