# %% [markdown]
# # Chapter 5 - Lecture 1: translating business words
#
# [Version française](../../fr/05_identifying_characteristics/05_lecture_1_from_business_words.ipynb)
#
# [Chapter 4](../04_characteristics_defined/README.md) defined architecture characteristics. The hardest part
# remains: finding which ones matter **for this particular system**. Nobody will come to the architect and say "we
# need elasticity". They will say "on Saturday, we open the sale of Island Jazz". This lecture is about hearing the
# first sentence inside the second.
#
# Outline:
# 1. Two languages in the same meeting
# 2. Three places to look
# 3. One sentence, several characteristics
# 4. Composite characteristics, and the trap of the sugar without the flour
# 5. What nobody wrote down: implicit characteristics
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 5. The text,
# figures, data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch05_identifying as c5
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, GRAY, INK, SEQ
set_style()

# %% [markdown]
# ## 1. Two languages in the same meeting
#
# Backbeat's head of sales talks about openings, the trust of venues, competitors. The architect talks about
# scalability, fault tolerance, interoperability. Both are right, and they do not understand each other. If nobody
# translates, the architect will build what they **think** they heard.
#
# The translation takes three steps: a **question** that removes the ambiguity, the **name** of a characteristic, then
# a **measure** on which everyone can say yes or no.

# %%
d = Diagram(13, 6.6, title=t("c5_chain_title"), subtitle=t("c5_chain_sub"))
xs, kinds = [1.65, 5.0, 8.2, 11.35], ["neutral", "blue", "primary", "accent"]
for col, x in enumerate(xs):
    d.text(x, 6.25, t(f"c5_chain_h{col}"), fontsize=10.5, fontweight="bold")
for row in range(4):
    boxes = [d.box(x, 5.2 - 1.45 * row, t(f"c5_chain_{row}{col}"), w=(2.9, 2.8, 2.4, 2.8)[col], h=1.05,
                   kind=kinds[col], bold=col == 2) for col, x in enumerate(xs)]
    for a, b in zip(boxes, boxes[1:]):
        d.arrow(a, b)
d.show()

# %% [markdown]
# The third row shows why the question is essential. "Move faster than TicketSwing" could mean two unrelated things:
# fast pages (performance) or new features shipped sooner (deployability). An architect who skips the question has
# one chance in two of optimising the wrong system.
#
# > **Intuition.** A doctor does not write "my stomach hurts" in the diagnosis box. They ask, they name, then they
# > measure. The patient describes symptoms, not causes; the business describes wishes, not characteristics.
#
# ## 2. Three places to look
#
# - **Business concerns**: what keeps the managers awake at night. They give the priorities.
# - **Written requirements**: numbers of users, deadlines, legal constraints. They give the figures.
# - **Implicit domain knowledge**: what every regular knows and will not write down, because it seems obvious to them.

# %%
d = Diagram(13, 5.4, title=t("c5_src_title"), subtitle=t("c5_src_sub"))
sources = [d.box(1.95, 4.5 - 1.75 * i, t(f"c5_src_{i}"), w=3.6, h=1.3, kind=k)
           for i, k in enumerate(["primary", "blue", "plum"])]
found = d.box(5.7, 2.75, t("c5_src_list"), w=2.2, h=1.2)
sieve = d.box(8.55, 2.75, t("c5_src_filter"), w=2.5, h=1.6, kind="accent")
final = d.box(11.6, 2.75, t("c5_src_out"), w=2.3, h=1.2, kind="dark", bold=True)
for s in sources:
    d.arrow(s, found, src="right", dst="left")
d.arrow(found, sieve)
d.arrow(sieve, final)
d.show()

# %% [markdown]
# The filter in the middle uses the three criteria of chapter 4: is the quality something other than pure business
# behaviour? Does it influence the **structure**? Is it **critical** to success? A "no" does not remove the need. It
# only says that it will be handled somewhere other than in the architecture (in the code, in the interface).
#
# ## 3. One sentence, several characteristics
#
# The most common mistake is to match one word with one characteristic: "fast" gives "performance", "international"
# gives "translation". Here is, instead, our reading of Backbeat's six concerns. It is debatable, and that is the
# point: **a grid on the wall can be challenged row by row, an intuition cannot.**

# %%
m = c5.concern_matrix()
fig, ax = plt.subplots(figsize=(11.5, 4.6))
ax.imshow(m, cmap=SEQ, vmin=0, vmax=3.2, aspect="auto")
for (i, j), v in np.ndenumerate(m):
    if v:
        ax.scatter(j, i, s=110, facecolors=INK if v == 2 else "none", edgecolors=INK, lw=1.4)
ax.set_xticks(range(m.shape[1]), [c5.cname(c) for c in c5.CONCERN_CHARS], rotation=35, ha="right")
ax.set_yticks(range(m.shape[0]), [t(f"c5_con_{c}") for c in c5.CONCERNS])
ax.grid(False)
ax.tick_params(length=0)
ax.spines[:].set_visible(False)
title(ax, t("c5_con_title"), t("c5_con_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** By row: no concern boils down to a single characteristic. By column: security, scalability and
# modularity come back in three rows although nobody asked for them. When a column fills up by itself, it is often
# the sign of a **structural** need.
#
# | Approach | Advantage | Drawback |
# |---|---|---|
# | Ready-made mapping table | quick, reminds us of omissions | ignores your context, gives the illusion of having understood |
# | Workshop with the business | reveals the real priorities, builds support | takes time, depends on who attends |
# | Reading the specification alone | cheap | misses everything that is not written |
#
# In practice: the table to **prepare** the workshop, the workshop to **decide**.
#
# ## 4. Composite characteristics
#
# "We must be agile." Fine: how much agility do you have today? Nobody can answer, because agility has no unit. It is
# a **composite characteristic**: a handy word for a group of characteristics that can themselves be measured.

# %%
d = Diagram(12, 5.4, title=t("c5_agi_title"), subtitle=t("c5_agi_sub"))
root = d.box(6, 4.6, t("c5_agi_root"), w=2.6, h=0.95, kind="ghost", ls="--", bold=True)
for i, name in enumerate(["modularity", "testability", "deployability"]):
    part = d.box(2.2 + 3.8 * i, 2.75, c5.cname(name), w=2.8, h=0.8, kind="primary", bold=True)
    unit = d.box(2.2 + 3.8 * i, 0.95, t(f"c5_agi_m{i}"), w=2.8, h=1.0, kind="accent")
    d.arrow(root, part, src="bottom", dst="top")
    d.arrow(part, unit)
d.show()

# %% [markdown]
# The risk is to handle only one piece of it, the easiest. The book compares this to a cake whose flour has been
# forgotten. Let us measure the cost of forgetting.
#
# **The story.** The finance director says: "*Venues must be paid before 8 a.m., without fail.*" The settlement run
# works at night and has 6 hours. The architect in a hurry hears "performance" and makes the run four times faster.
# But the sentence also contained:
#
# - "before 8 a.m.": the machine and the database must be **available** on that night;
# - "without fail": after a crash, the run must **resume** instead of starting again;
# - "paid": with the **right** amounts, which can be checked afterwards;
# - and next year there will be six times more venues.
#
# Our model (invented parameters): the run handles 50 venues per hour; it crashes 0.15 times per hour on average, with
# half an hour to repair; on 6% of nights the database is unavailable for 1 to 8 hours; on 5% of nights wrong data
# come in. We simulate 4,000 nights for each point.

# %%
venues = np.arange(100, 901, 100)
fig, ax = plt.subplots(figsize=(9.5, 4.8))
for (name, system), color in zip(c5.SETTLEMENTS.items(), (GRAY, BLUE, AMBER, GREEN)):
    share = [100 * c5.on_time_share(system, v, np.random.default_rng(5)) for v in venues]
    ax.plot(venues, share, color=color, marker="o", label=t(f"c5_set_{name}"))
    print(t(f"c5_set_{name}"), "|", " ".join(fmt(s, 0) for s in share))
ax.set_ylim(0, 104)
ax.set_xlabel(t("c5_set_x"))
ax.set_ylabel(t("c5_set_y") + " (%)")
ax.legend(loc="lower left", bbox_to_anchor=(0.0, 0.05))
title(ax, t("c5_set_title"), t("c5_set_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** Going four times faster (blue) helps a lot: without it, the current version collapses from 300 venues
# on. But the blue curve never exceeds about 93%, **even with very few venues**: no speed makes up for a database that
# is down or an amount that is wrong. Resuming and the spare database (amber) raise the ceiling; only checking the
# amounts (green) removes it. At 900 venues everyone goes down: growth ends up eating the margin, and speed will need
# another look.
#
# The model also nuances the book: here, performance *was* the first problem to solve. The mistake is not to start
# with it, it is to stop there.
#
# > **Method.** Faced with a vague word (reliable, agile, robust, modern), ask: "*how will we know it has failed?*"
# > Each different answer points to an ingredient.
#
# ## 5. What nobody wrote down
#
# The specification of the next festival says: "30,000 tickets, sale open for 10 days". Let us do the division a
# beginner would do, then the one a regular concertgoer would do.

# %%
rates = c5.required_rates()
fig, ax = plt.subplots(figsize=(9.5, 3.6))
ax.barh(range(3), list(rates.values()), color=[GRAY, BLUE, AMBER], height=0.6)
ax.set_xscale("log")
ax.set_xlim(0.01, 200)
for i, v in enumerate(rates.values()):
    ax.text(v * 1.15, i, fmt(v, 2 if v < 1 else 0), va="center", fontweight="bold")
ax.set_xticks([0.01, 0.1, 1, 10, 100], [fmt(0.01, 2), fmt(0.1, 1), "1", "10", "100"])
ax.set_yticks(range(3), [t(f"c5_rate_{k}") for k in rates])
ax.invert_yaxis()
ax.grid(axis="y", visible=False)
ax.set_xlabel(t("c5_rate_x"))
title(ax, t("c5_rate_title"), t("c5_rate_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# Between the first bar and the third there is a factor of **864**, and the sentence in the specification is the same.
# Nothing written is wrong; what is missing is what everybody knows: fans log in at the very second of the opening.
# (The 60% in ten minutes is our assumption; a past sale would give the real value.)
#
# A characteristic is **explicit** when a document asks for it, **implicit** when it is necessary without being
# written. Most implicit ones sit below the waterline.

# %%
c5.draw_iceberg()

# %% [markdown]
# How do we bring the implicit ones to the surface?
#
# - **Attend an opening** with the operations team, or the ticket check at the door of a club;
# - ask "**tell me about the worst day**" rather than "what are your needs?";
# - reread past incidents: each one is an implicit characteristic that reminded us of its existence;
# - go through a short reminder list: availability, security, integrity, observability, simplicity.
#
# **Limit.** Not every implicit characteristic becomes a priority. Security is needed everywhere, but it only becomes
# *structural* if it changes the shape of the system. Backbeat leaves card numbers to a payment provider: good practice
# in the code is then enough. If it stored them, that module, its network and its access rights would have to be
# isolated, and security would enter the architecture.
#
# **Perspectives.** The analysis is not a document we finish. The business changes (a launch in Montreal, an
# acquisition), and measurements of real openings confirm or contradict the assumptions.
# [Chapter 6](../06_measuring_and_governing/README.md) turns these measures into permanent checks.
#
# > **Key takeaway.** The business talks about its worries, not about characteristics: it is up to the architect to
# > translate, going through a question and ending with a measure. A sentence almost always hides several
# > characteristics. A composite is broken down until numbers appear, and handling only one piece leaves a ceiling that
# > nothing will move. The most dangerous ones are those nobody wrote down.
#
# **Next:** [lecture 2, scalability, elasticity and priorities](05_lecture_2_elasticity_and_priorities.ipynb).
