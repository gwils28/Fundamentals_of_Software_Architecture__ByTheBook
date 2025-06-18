# %% [markdown]
# # Chapter 1 - Lecture: what is software architecture?
#
# [Version française](../../fr/01_introduction/01_lecture_1_what_is_architecture.ipynb)
#
# Architecture is often pictured as a diagram with boxes and arrows. The diagram only shows part of it. This
# lecture gives a full definition, then introduces the three laws that come back throughout this repository. The
# first one, "everything is a trade-off", will not just be stated: we are going to **measure** it on a very
# ordinary decision.
#
# Outline:
# 1. Backbeat, our running example
# 2. The four dimensions of an architecture
# 3. First law: everything is a trade-off
# 4. Second law: why matters more than how
# 5. Third law: a range, not a switch
# 6. What is expected of an architect
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 1. The text,
# figures, data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from archkit import ch01_intro as c1
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, GREEN, BLUE, PRIMARY, SECONDARY, INK
set_style()

# %% [markdown]
# ## 1. Backbeat, our running example
#
# **Backbeat** is a fictional company that sells tickets for jazz clubs and festivals. It will stay with us from
# the first chapter to the last. Its problem fits in one sentence: traffic is quiet almost all the time, then it
# explodes the minute a big festival opens its sales.
#
# | Stage | Developers | Normal traffic | Opening peak | Venues |
# |---|---|---|---|---|
# | "Club" (early days) | 4 | 5 requests/s | 40 | 12 |
# | "Network" | 18 | 40 | 600 | 150 |
# | "Festival" | 60 | 150 | 6,000 | 900 |
#
# An architecture that suits the first row does not suit the third, and the reverse is just as true. Keep this
# idea in mind: **an architecture is only good within a context**.
#
# ## 2. The four dimensions of an architecture
#
# Describing an architecture by saying "it is microservices" is like describing a house by saying "it is made of
# wood". It is true, and very incomplete. Richards and Ford suggest four dimensions.

# %%
d = Diagram(12, 6, title=t("c1_dims_title"), subtitle=t("c1_dims_sub"))
center = d.box(6, 3, t("c1_system"), w=2.4, h=1.2, kind="dark", bold=True)
for x, y, key, kind in [(2.1, 4.8, "char", "primary"), (9.9, 4.8, "comp", "blue"),
                        (2.1, 1.2, "style", "accent"), (9.9, 1.2, "dec", "plum")]:
    d.arrow(d.box(x, y, t(f"c1_dim_{key}"), w=4.0, h=1.5, kind=kind), center)
d.show()

# %% [markdown]
# - The **characteristics** are the qualities the system must have: availability, scalability, security. They say
#   nothing about what the software does, only *how* it must behave (chapters 4 to 7).
# - The **logical components** carry the behaviour: hold a seat, take a payment, issue a ticket (chapter 8).
# - The **style** is the overall shape, chosen from the first two (chapters 9 to 19).
# - The **decisions** are the rules everyone follows during construction (chapter 21).
#
# > **Intuition.** For a house: the characteristics are "well insulated, earthquake-resistant"; the components
# > are the kitchen and the bedrooms; the style is "timber frame" or "concrete"; the decisions are "no holes in
# > this load-bearing wall".
#
# The fourth dimension is the one people forget. Here is a typical decision at Backbeat: *only the business layer
# accesses the database*.

# %%
d = Diagram(9, 5, title=t("c1_rule_title"), subtitle=t("c1_rule_sub"))
ui = d.box(3.6, 4.3, t("c1_layer_ui"), w=4.6, kind="blue")
biz = d.box(3.6, 2.6, t("c1_layer_biz"), w=4.6, kind="primary")
db = d.db(3.6, 0.8, t("database"), w=3.0)
d.arrow(ui, biz)
d.arrow(biz, db)
d.arrow(ui, db, color="#B8413B", curve=-0.75, src="right", dst="right", ls=":")
d.cross(6.75, 2.6)
d.text(7.0, 1.9, t("c1_shortcut"), ha="left", fontstyle="italic")
d.show()

# %% [markdown]
# A developer in a hurry may bypass the rule, and one page will really be faster. But the day the database schema
# changes, the sales pages will need fixing too. The rule was there to prevent that. **A decision is only worth
# something if we check that it is followed**: chapter 6 shows how to automate this check.
#
# ## 3. First law: everything is a trade-off
#
# > **First law.** In software architecture, everything comes down to trade-offs.
#
# Take a mundane question: after a purchase, should the confirmation e-mail be sent *during* the request, or
# placed in a queue and sent *afterwards*?

# %%
fig, axes = plt.subplots(1, 2, figsize=(11.5, 3.2))
d = Diagram(6.4, 3.2, title=t("c1_inside"), ax=axes[0])
who = d.person(0.7, 2.2, t("customer"))
buy = d.box(2.8, 2.2, t("c1_purchase"), w=1.6, kind="primary")
mail = d.box(5.3, 2.2, t("c1_email"), w=1.6, kind="primary")
d.arrow(who, buy)
d.arrow(buy, mail)
d.note(3.2, 0.6, t("c1_waits"))
d.check()
d = Diagram(6.4, 3.2, title=t("c1_after"), ax=axes[1])
who = d.person(0.7, 2.2, t("customer"))
buy = d.box(2.5, 2.2, t("c1_purchase"), w=1.4, kind="primary")
queue = d.queue(4.1, 2.2, t("c1_mail_queue"), w=1.2, slots=3)
mail = d.box(5.6, 2.2, t("c1_email"), w=1.2, kind="accent")
d.arrow(who, buy)
d.arrow(buy, queue, ls="--")
d.arrow(queue, mail, ls="--")
d.note(3.2, 0.6, t("c1_no_wait"))
d.check()
fig.tight_layout()
plt.show()

# %% [markdown]
# "Afterwards, obviously!" is the usual answer. Let us simulate both options. A purchase takes 200 ms on average
# (order and payment), an e-mail 60 ms, and 8 purchases can be processed at the same time. With the queue, 3
# background workers send the e-mails.

# %%
loads = np.arange(4, 39, 2)
runs = {m: [c1.checkout(m, r, np.random.default_rng(7)) for r in loads] for m in ("inside", "after")}
fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.2))
for mode, color in (("inside", BLUE), ("after", GREEN)):
    p95 = np.array([np.percentile(r.response, 95) for r in runs[mode]])
    axes[0].plot(loads, p95, color=color, marker="o")
    axes[1].plot(loads, [r.pending for r in runs[mode]], color=color, marker="o")
axes[0].set_ylim(0, 2)
axes[0].text(16, 0.62, t("c1_inside"), color=BLUE, ha="center", fontsize=9.5)
axes[0].text(31, 0.18, t("c1_after"), color=GREEN, ha="center", fontsize=9.5)
axes[1].text(12, 1.15, t("c1_after"), color=GREEN, ha="center", fontsize=9.5)
axes[1].text(20, 0.1, t("c1_inside"), color=BLUE, ha="center", fontsize=9.5)
for ax in axes:
    ax.set_xlabel(t("c1_rps"))
axes[0].set_ylabel(t("c1_seconds"))
axes[1].set_ylabel(t("c1_pending"))
title(axes[0], t("c1_wait_title"), t("c1_wait_sub"))
title(axes[1], t("c1_mail_title"), t("c1_mail_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** On the left, deferred sending clearly wins as soon as the load rises: freed from the e-mail, the 8
# workers absorb more purchases. On the right, the price of this gain: at any moment, some customers have paid and
# have **not yet** received their confirmation. If the queue is lost, so are those e-mails. We therefore need a
# durable queue, monitoring, retries, and an answer to "what if sending fails?".
#
# | | During the purchase | After the purchase |
# |---|---|---|
# | Customer waiting time | longer, sensitive to load | shorter |
# | Outage of the e-mail service | **blocks the sale** | the sale goes on |
# | If the e-mail fails | known at once, the customer can be told | known later, must be detected |
# | Parts to operate | nothing new | a queue, workers, alerts |
# | Choose it when | low load, small team | load peaks, e-mail not essential to the sale |
#
# Neither column wins everywhere. The book draws two consequences:
#
# - **if an option seems to have only advantages, we have not found its drawbacks yet**;
# - **a trade-off analysis is never done once and for all**: at 5 purchases per second, the reasonable answer for
#   Backbeat is not the same as at 35.
#
# ## 4. Second law: why matters more than how
#
# > **Second law.** Knowing why is more important than knowing how.
#
# A newcomer can read the code and understand *how* e-mails are sent. They cannot guess *why* a queue was added.
# If they think it was a fad, they will remove it "to simplify", and the next festival opening will block sales.
#
# The reason depends on the priorities of the moment. To see it, let us score three ways of building Backbeat on
# three criteria (simplicity, surviving peaks, team autonomy), then vary how much each criterion matters. The
# scores are invented; what interests us is the **mechanism**.

# %%
names = list(c1.OPTIONS)
grid = np.linspace(0, 2, 81)
best = np.array([[names.index(c1.best_option({"simplicity": 1, "peak": p, "autonomy": a})) for p in grid]
                 for a in grid])
fig, ax = plt.subplots(figsize=(7.6, 5))
ax.pcolormesh(grid, grid, best, cmap=ListedColormap(["#DCE6F1", SECONDARY[100], PRIMARY[200]]), shading="nearest")
for i, name in enumerate(names):
    yy, xx = np.nonzero(best == i)
    ax.text(grid[xx].mean(), grid[yy].mean(), t(f"c1_opt_{name}"), ha="center", va="center", color=INK,
            fontsize=10, fontweight="bold")
ax.set_xlabel(t("c1_w_peak"))
ax.set_ylabel(t("c1_w_auto"))
ax.grid(False)
title(ax, t("c1_map_title"), t("c1_map_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** The options have not changed, only the priorities have moved, and the best answer changes with them.
# The band of "a few services" is narrow, but it exists: when nothing dominates, the intermediate solution wins.
# Documenting an architecture without saying where we stood on this map loses the most useful information. Chapter
# 21 gives a short format to write it down.
#
# ## 5. Third law: a range, not a switch
#
# > **Third law.** Most decisions are not binary: they sit somewhere between two extremes.
#
# "A shared database or one database per service?" The question is badly put, because there are positions in
# between.

# %%
d = Diagram(12, 4.2, title=t("c1_spec_title"), subtitle=t("c1_spec_sub"))
d.arrow((0.4, 1.35), (11.6, 1.35), style="<|-|>", color=PRIMARY[600], lw=2)
for i, kind in enumerate(["blue", "blue", "accent", "primary"]):
    b = d.box(1.6 + 2.93 * i, 2.8, t(f"c1_spec_{i}"), w=2.6, h=1.1, kind=kind)
    d.ax.plot([b.x, b.x], [1.35, 2.25], color=PRIMARY[400], lw=1, ls=":")
    d.ax.scatter([b.x], [1.35], s=60, color=PRIMARY[700], zorder=5)
d.text(0.4, 0.75, t("c1_spec_left"), ha="left")
d.text(11.6, 0.75, t("c1_spec_right"), ha="right")
d.show()

# %% [markdown]
# The architect's job is rarely to pick an extreme. It is to find **the least bad position for this context**, and
# to know which change (a new peak, one more team) would move it.
#
# ## 6. What is expected of an architect
#
# The title varies from one company to another, but the book identifies eight constant expectations. We group them
# here into three families.

# %%
d = Diagram(12, 6.2, title=t("c1_exp_title"), subtitle=t("c1_exp_sub"))
families = [("primary", [0, 1, 2]), ("blue", [3, 4, 5]), ("accent", [6, 7])]
for col, (kind, items) in enumerate(families):
    x = 2.05 + 3.95 * col
    d.zone(x, 3.0, 3.7, 5.7, t(f"c1_exp_f{col}"), kind=kind, ls="-", fontsize=11)
    for row, i in enumerate(items):
        d.box(x, 4.45 - 1.6 * row, t(f"c1_exp_{i}"), w=3.3, h=1.15, kind=kind)
d.show()

# %% [markdown]
# Two of them often surprise developers:
#
# - **Guide rather than dictate.** "Use React" is a technical choice. "Use a reactive framework" is an architecture
#   decision: it gives a direction and lets the team pick the tool. A product is only named when a specific
#   characteristic (performance, availability) depends on it.
# - **Navigate politics.** A developer can change a class without asking anyone. An architect who forbids other
#   applications from reading the customer database will be challenged by almost everyone. They will have to
#   explain, negotiate, sometimes give way (chapters 24 and 25).
#
# > **Key takeaway.** An architecture is described by four dimensions: characteristics, logical components, style,
# > decisions. Three laws govern it: everything is a trade-off, why matters more than how, and choices are made on
# > a range. An architecture is not "good" in absolute terms: it suits a context, or it does not.
#
# **Next:** [exercises](01_exercises.ipynb), then [chapter 2, thinking like an architect](../02_architectural_thinking/README.md).
