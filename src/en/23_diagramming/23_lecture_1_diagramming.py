# %% [markdown]
# # Chapter 23 - Lecture: drawing an architecture
#
# [Version française](../../fr/23_diagramming/23_lecture_1_diagramming.ipynb)
#
# An architecture that nobody understands will be neither funded nor built correctly. The diagram is often the only
# document that everybody really looks at. It therefore deserves the same care as code: a message, conventions, a
# review.
#
# Outline:
# 1. The same system, badly drawn
# 2. Showing where we are: representational consistency
# 3. C4: four zoom levels on Backbeat
# 4. UML and ArchiMate: what are they still good for?
# 5. Six drawing rules
# 6. Layers that mean something
# 7. Do not fall in love with your diagram
# 8. Diagrams as code
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 23. The texts,
# figures, data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch23_diagramming as c23
from archkit.diagrams import Sequence
from archkit.plotting import set_style, title
set_style()

# %% [markdown]
# ## 1. The same system, badly drawn
#
# Backbeat has reached the "festival" stage: five domain services, a shared database, an in-memory grid for the seats,
# events after the purchase. Here is the diagram pinned on the wall. Look at it for ten seconds and try to answer:
# what happens when the bank is down?

# %%
c23.draw_poor()

# %% [markdown]
# Impossible to answer, and it is not your fault. Yet this drawing took some work. Its defects:
#
# - **no title**: we do not know which question it deals with;
# - **empty names**: "Core", "Service 1", "App" do not say what the box does;
# - **lines without arrowheads**: who calls whom?
# - **line widths and dashes for no reason**: the reader looks for a meaning that does not exist;
# - **decorative colours**: do two red boxes have something in common?
# - **no key**, and the bank is not even there.
#
# The danger is not that nobody understands anything. It is that **everybody understands something different** and
# leaves convinced that they agree. An ambiguous diagram is worse than no diagram.
#
# ## 2. Showing where we are: representational consistency
#
# One diagram cannot show everything. So we draw several, and a new problem appears: the reader gets lost when moving
# from one to the next. **Representational consistency** means showing the link between a part and the whole *before*
# changing views.

# %%
c23.draw_zoom()

# %% [markdown]
# > **Intuition.** On the metro map displayed in a station, the "you are here" dot is worth more than all the details.
# > The second image plays that role: it costs one slide and avoids half the questions.
#
# In practice, three habits are enough: keep **the same name** for the same thing, keep as far as possible **the same
# layout** from one view to the next, and keep **the same colour** for the highlighted part and the frame of its
# close-up (amber here).
#
# ## 3. C4: four zoom levels on Backbeat
#
# The **C4** model, created by Simon Brown, organises these views in four levels: *Context, Containers, Components,
# Code* (the book says *Class* for the last one). Each level is the close-up of one box of the level above, and each
# answers a different question.
#
# ### Level 1: context

# %%
c23.draw_context()

# %% [markdown]
# One box for us, and everything we talk to. This is the diagram for management, for a newcomer, for a lawyer. It
# already reveals an important point: **two companies that we do not control** (the bank and the e-mail provider) take
# part in the sale.
#
# ### Level 2: containers
#
# Mind the word: a C4 *container* is not a Docker container. It is **something that runs or stores data separately**:
# an application, a service, a database, a queue.

# %%
c23.draw_containers()

# %% [markdown]
# We can finally answer the opening question. If the bank is down, *Orders* can no longer charge: sales stop. On the
# other hand, if *Tickets* is down, the confirmed purchases wait in the queue (dashes) and sales go on. **The line
# style carries the answer.**
#
# This diagram shows the usual journey. The queue placed in front of the bank to absorb peaks (chapter 22) would be
# visible at once: the solid line between *Orders* and *Bank* would become a dashed one going through a queue.
#
# This is the level where developers and operations people meet. If you had to keep only two diagrams up to date,
# choose the first two.
#
# ### Level 3: components

# %%
c23.draw_components()

# %% [markdown]
# We open a single box, *Orders*. Its direct neighbours remain visible around the frame: that is representational
# consistency at work. The catalogue has disappeared, because no component of *Orders* talks to it in this model.
#
# These three views are not three independent drawings. They are **computed from a single model**: a list of nested
# elements, and a list of relations between the finest elements. To obtain a view, each relation is "lifted" to the
# closest visible box.

# %%
print([r for r in c23.RELATIONS if "bank" in r])
for name, view in (("context", c23.CONTEXT), ("containers", c23.CONTAINERS), ("components", c23.COMPONENTS)):
    print(f"{name:<11}", [r for r in c23.lift(view) if "bank" in r])

# %% [markdown]
# The same relation is called `payment_client -> bank`, then `orders -> bank`, then `backbeat -> bank` depending on the
# level. Two views therefore cannot contradict each other.
#
# ### Level 4: code

# %%
c23.draw_code()

# %% [markdown]
# This level reuses the UML class diagram. It goes out of date in a few days: we only draw it to explain **one idea**
# (here, a contract that makes it possible to test without the real bank), and let tools generate it the rest of the
# time.
#
# | Level | Question | Reader | Life span | Maintain it? |
# |---|---|---|---|---|
# | 1. Context | who do we talk to? | everybody | years | yes |
# | 2. Containers | what runs, where is the data? | developers, operations | months | yes |
# | 3. Components | what is in this box? | the team that changes it | weeks | for the delicate boxes |
# | 4. Code | how is this idea coded? | the person coding | days | no, generate it |
#
# **Limits of C4.** It describes a structure well, a course of events poorly: it must be completed with sequences. It
# assumes clean nesting; a component shared by several services is awkward to draw. Finally, its standard boxes soon
# look monotonous, hence the value of well-chosen colours.
#
# ## 4. UML and ArchiMate: what are they still good for?
#
# **UML** was born in the 1990s from the merger of several methods (Booch, Jacobson, Rumbaugh). It wanted to describe
# everything; what mostly remains is two very useful drawings. The class diagram, seen a moment ago. And the
# **sequence diagram**, unbeatable for showing *the order* of exchanges and *who waits for whom*.

# %%
s = Sequence([t("c23_n_" + n) for n in ("web", "orders", "seating", "bank", "tickets")],
             title=t("c23_seq_title"), subtitle=t("c23_seq_sub"),
             kinds=["primary", "primary", "primary", "neutral", "primary"])
s.call(0, 1, t("c23_s_buy")).call(1, 2, t("c23_s_confirm")).reply(2, 1, t("c23_s_ok"))
s.call(1, 3, t("c23_s_charge")).reply(3, 1, t("c23_s_paid"))
s.send(1, 4, t("c23_s_event")).reply(1, 0, t("c23_s_done")).work(4, t("c23_s_ticket"))
s.show()

# %% [markdown]
# The website answers "thank you" *before* the tickets are ready. The container diagram let us guess it; the sequence
# shows it.
#
# **ArchiMate**, from The Open Group, changes scale: it links the business, the applications and the technology of a
# whole company. It has mattered to Backbeat since the company was bought by a large group, which has to map dozens of
# systems. Here is the idea, drawn freely.

# %%
c23.draw_archimate()

# %% [markdown]
# Read from bottom to top, it answers the question of an IT department: "if we stop the nightly job, which business
# activity stops?" Answer: paying the venues.
#
# | | C4 | UML | ArchiMate |
# |---|---|---|---|
# | Scope | one system | one system, down to the code | a company |
# | Strength | simple, few rules | sequence and class diagrams known by all | links business and technology |
# | Weakness | courses of events, company-wide views | vast, many diagrams hardly used | a vocabulary to learn |
# | Choose it if | you start from scratch | you explain a precise exchange | you map a portfolio of applications |
# | Avoid it if | one sketch is enough | you want to "model everything" | the team is small, with a single system |
#
# **Another option: your own notation.** It is legitimate if it is constant and has a key. The authors of the book
# themselves borrow from everywhere. A company standard helps people understand each other, provided exceptions are
# accepted when it cannot express the idea.
#
# ## 5. Six drawing rules
#
# | Element | Rule | Common mistake |
# |---|---|---|
# | **Title** | state the question or the message, not "Architecture v3" | no title |
# | **Lines** | thick, with arrows; solid = synchronous, dashed = asynchronous | a plain line for everything |
# | **Shapes** | one shape per nature (cylinder = data) | varied shapes "to brighten things up" |
# | **Names** | every element has a business name | "Core", "Manager" |
# | **Colour** | one meaning per colour, doubled by another sign | a rainbow |
# | **Key** | as soon as a doubt is possible | "it is obvious" |
#
# The "solid or dashed" rule is one of the rare nearly universal conventions: never misuse it.
#
# The rule about colour deserves an experiment. A notable share of men (about 8% in populations of European descent)
# have trouble telling red from green. The dashboard below shows the state of five services, as most people see it, and
# then as a simulation of **deuteranopia** (absence of the green-sensitive cones) renders it.

# %%
fig, axes = plt.subplots(2, 2, figsize=(12, 4.6))
for i, symbols in enumerate((False, True)):
    for j, seen in enumerate((lambda c: c, c23.deuteranopia)):
        c23.draw_status(axes[i, j], symbols, seen, t(f"c23_cb_{i}{j}"))
fig.tight_layout()
plt.show()

# %% [markdown]
# At the top right, the two hues become two similar browns: one has to compare them to guess which services are down.
# At the bottom, the sign is enough, with or without colour. This is the principle of pedestrian lights: the colour
# **and** the figure. The same sign also saves a black and white print.
#
# ## 6. Layers that mean something
#
# Almost every tool offers layers. They are often used for decoration; it is better to give them a **meaning**. The base
# layer carries the topology, without product names. The next ones add, one at a time, what we want to compare with that
# topology.

# %%
c23.draw_layers()

# %% [markdown]
# The base of the drawing has not moved by a pixel. The second layer is for those who build. The third raises an
# architecture question: the transaction covers *Orders* and the database, but **not** the queue. What happens if the
# write succeeds and the sending fails? One big diagram would have drowned that question.
#
# The other features to expect from a tool: a **library of shapes** (the same box for the same type of service in the
# whole company), **anchor points** so that lines follow the boxes, and export to open formats.
#
# ## 7. Do not fall in love with your diagram
#
# The more time we have spent on an object, the harder it is to throw away, *even if it is wrong*. The authors of the
# book call this trap **irrational artifact attachment**. The remedy: start with drawings so quick that throwing them
# away costs nothing (whiteboard, paper, tablet).
#
# Let us turn the idea into a model. A first design contains 12 flaws. Each review spots each remaining flaw with a 35%
# chance. The author accepts to correct it with probability $e^{-h/4}$, where $h$ is the number of hours already spent
# **on this file**. Three ways to spend 16 hours:

# %%
fig, ax = plt.subplots(figsize=(8.4, 4.4))
left = {}
for strategy, (x, y) in {"tool": (9.0, 9.7), "sketch": (5.0, 1.0), "both": (10.6, 2.0)}.items():
    hours, flaws = c23.flaws_left(strategy, np.random.default_rng(5))
    left[strategy] = flaws[-1]
    ax.plot(hours, flaws, color=c23.STRATEGY_COLORS[strategy])
    ax.text(x, y, t("c23_att_" + strategy), color=c23.STRATEGY_COLORS[strategy], fontsize=9.5)
ax.set(xlabel=t("c23_att_x"), ylabel=t("c23_att_y"), ylim=(0, 12.8), xlim=(0, 16))
title(ax, t("c23_att_title"), t("c23_att_sub"))
fig.tight_layout()
plt.show()
print({t("c23_att_" + k): fmt(v, 1) for k, v in left.items()})

# %% [markdown]
# **Reading.** With the polished tool from the start, the first version arrives after 4 hours and the curve soon
# flattens, with more than half of the flaws still there: people defend the drawing instead of correcting it. Sketches
# remove almost everything. The middle way (green) gets almost the same result **and** delivers a beautiful diagram.
#
# **What the model ignores.** Its conclusion is contained in its assumption: we *assumed* that attachment grows with the
# hours. It does not prove the antipattern, it shows its consequence: the fancy tool is not what hurts, **the moment we
# take it out** is. It also forgets that an unreadable sketch hides flaws, and that a virtual whiteboard is often handier
# than a photo for remote teams.
#
# ## 8. Diagrams as code
#
# One last path, growing fast: describe the diagram with text, versioned with the code, and let a tool draw it
# (PlantUML, Mermaid, Structurizr for C4). Our model can already produce Mermaid:

# %%
print(c23.to_mermaid(c23.CONTEXT))

# %% [markdown]
# Text can be compared and reviewed, including by a program. Here are our drawing rules turned into an automatic
# reviewer, applied to the poor diagram and then to the container view:

# %%
for name, spec in ((t("c23_rv_poor"), c23.POOR), (t("c23_rv_good"), c23.spec_of_view(c23.CONTAINERS, t("c23_cont_title")))):
    issues = c23.review(spec)
    print(t("c23_rv_head", name=name, n=len(issues)))
    for rule, detail in issues:
        print("  -", t("c23_rv_" + rule, x=detail))

# %% [markdown]
# This check does not say whether the diagram is *good*. It says whether it is *readable*, which is the minimum.
#
# | | Sketch | Drawing tool | Diagram as code |
# |---|---|---|---|
# | Starting cost | none | high | medium |
# | Correction | throw away, redo | move everything by hand | one line |
# | Layout | free | perfect | decided by the tool, sometimes mediocre |
# | Review, history | no | difficult | like code |
# | Choose it to | explore | present, publish | keep a diagram true |
#
# **Perspective.** The real enemy of a diagram is not ugliness, it is neglect. Generating the views from a model, then
# comparing that model with the code, makes it possible to detect a stale diagram (exercise B4). One human part will
# always remain: deciding **what not to show**.
#
# > **Key takeaway.** A diagram answers one question, which is its title. Show the whole before the part. C4 provides four
# > zoom levels, of which the first two are often enough; the UML sequence shows order and waiting; ArchiMate speaks at
# > company scale. Solid line: synchronous; dashes: asynchronous. Colour never carries information alone. And start with
# > what you can throw away without regret.
#
# **Next:** [exercises](23_exercises.ipynb), then [chapter 24, effective teams](../24_effective_teams/README.md).
