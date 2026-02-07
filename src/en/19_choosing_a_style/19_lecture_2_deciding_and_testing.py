# %% [markdown]
# # Chapter 19 - Lecture 2: choose, then check that the choice holds
#
# [Version française](../../fr/19_choosing_a_style/19_lecture_2_deciding_and_testing.ipynb)
#
# [Lecture 1](19_lecture_1_from_needs_to_shape.ipynb) cut up the problem: three groups of needs, data to place,
# communications to choose. We still have to name a style, and above all to know **how solid that choice is**.
#
# Outline:
# 1. The scoring table trap
# 2. A plainer method: the cheapest that is enough
# 3. A monolithic case study
# 4. A distributed case study
# 5. Backbeat's choice
# 6. Putting the choice to the test
# 7. Getting there step by step
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 19. The style ratings are
# the authors'; the text, figures, data and simulations are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import styles
from archkit import ch19_choosing as c19
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, COLORS, AMBER, BG, INK, INK2, NEUTRAL, PRIMARY, SECONDARY, SEQ
set_style()
STYLE_COLOR = dict(zip(["service_based", "microservices", "event_driven", "space_based", "modular_monolith"],
                       [COLORS[0], COLORS[1], COLORS[4], COLORS[2], COLORS[3]]))

# %% [markdown]
# ## 1. The scoring table trap
#
# The most common method is to list criteria, give them weights, then compute an average for each style. It looks objective.
# Let us test it with no project in mind: draw 20,000 sets of weights **at random** and see who wins. The criteria are the ten
# characteristics rated by the authors, plus the price (6 minus the cost).

# %%
counts = [2, 4, 7, 11]
shown = ["microservices", "event_driven", "space_based", "service_based"]
fig, ax = plt.subplots(figsize=(10, 3.8))
for row, n in enumerate(counts):
    wins, left = c19.average_winners(n), 0.0
    parts = [(s, wins[s]) for s in shown] + [("others", 1 - sum(wins[s] for s in shown))]
    for s, share in parts:
        ax.barh(row, share, left=left, color=STYLE_COLOR.get(s, NEUTRAL[400]), height=0.68)
        if share > 0.045:
            ax.text(left + share / 2, row, fmt(100 * share, 0), color=BG, ha="center", va="center", fontweight="bold")
        left += share
for i, s in enumerate(shown + ["others"]):
    ax.scatter([], [], marker="s", s=70, color=STYLE_COLOR.get(s, NEUTRAL[400]), label=t(f"style_{s}") if s != "others" else t("c19_others"))
ax.legend(ncols=5, loc="upper center", bbox_to_anchor=(0.45, -0.16), columnspacing=1.2, handletextpad=0.2)
ax.set_yticks(range(len(counts)), [t("c19_avg_row", n=n) for n in counts])
ax.set_xticks([0, 0.25, 0.5, 0.75, 1], ["0", "25", "50", "75", "100"])
ax.set_xlabel(t("c19_avg_x"), loc="right")
ax.invert_yaxis()
ax.set_xlim(0, 1)
ax.grid(False)
title(ax, t("c19_avg_title"), t("c19_avg_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** With all eleven criteria, microservices win 70% of the draws, although we know nothing about the
# project. This does not prove that they are better. It is a flaw of the method, for three reasons:
#
# 1. **The criteria repeat themselves.** Maintainability, testability, deployability, evolvability and modularity often go
#    together: microservices score 5 on all of them. Price and simplicity, where they score 1, count only twice.
# 2. **An average compensates.** An excellent testability score does not make a system elastic if it is not.
# 3. **An average rewards excess.** It gives points for a quality nobody needs.
#
# > **Reflex.** Faced with a scoring table that reaches a conclusion, ask: *which style would win with random weights?* If it
# > is the same one, the table has taught nobody anything.
#
# ## 2. A plainer method: the cheapest that is enough
#
# Let us replace the question "which one is best?" with "**which ones are enough, and which of them is the cheapest?**".
#
# 1. Choose **two to four** driving needs, with a required level. The others become points to watch.
# 2. Remove the styles that miss any of the levels. No compensation.
# 3. Among those that remain, take the **cheapest**.
# 4. In case of a tie, look at what is missing on the secondary needs, then at the shape of the problem and at the team.
#
# Let us apply this rule to Backbeat's first two stages. "Club": simplicity 4, responsiveness 3. "Network": simplicity 4,
# maintainability 2, evolvability 2.

# %%
for stage, need in c19.STAGE_NEEDS.items():
    names = ", ".join(t(f"style_{s}") for s in c19.choose(need).qualified)
    print(t("c19_stage_line", stage=t(f"c19_stage_{stage}"), styles=names))

# %% [markdown]
# At the "club" stage, four styles are enough, all at the same price: the ratings **do not decide**, and this is good news,
# because they send us back to the context. Four developers, simple screens, tools that push towards layers: the choice of
# chapter 10 is reasonable. At the "network" stage, maintainability rules out layers; three styles remain, and the shape of
# the problem (clear domains) points to the modular monolith.
#
# And what happens when requirements go up? The next map applies the rule to every combination of two needs.

# %%
fig, ax = plt.subplots(figsize=(9.4, 5.2))
face = {1: NEUTRAL[100], 2: PRIMARY[100], 3: PRIMARY[200], 4: SECONDARY[200], 5: SECONDARY[400]}
for e in range(1, 6):
    for dep in range(1, 6):
        style = c19.choose({"elasticity": e, "deployability": dep}).style
        color = face[styles.cost(style)] if style else "#F2DAD8"
        ax.add_patch(plt.Rectangle((e - 0.48, dep - 0.46), 0.96, 0.92, fc=color, ec="none"))
        label = t(f"style_{style}").replace(" ", "\n", 1) if style else t("c19_none")
        ax.text(e, dep + 0.1, label, ha="center", va="center", fontsize=9, color=INK)
        if style:
            ax.text(e, dep - 0.31, "€" * styles.cost(style), ha="center", va="center", fontsize=9, color=INK2)
ax.set_xlim(0.45, 5.55)
ax.set_ylim(0.5, 5.5)
ax.set_xticks(range(1, 6))
ax.set_yticks(range(1, 6))
ax.set_xlabel(t("c19_map_x"))
ax.set_ylabel(t("c19_map_y"))
ax.grid(False)
ax.spines[:].set_visible(False)
ax.tick_params(length=0)
title(ax, t("c19_map_title"), t("c19_map_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** In the left column, elasticity does not matter: we move from layers to the modular monolith, to the
# microkernel, then to services. As soon as the required elasticity reaches 2, we have to distribute. At the top right, **no
# style is enough**: shipping very often *and* absorbing sudden crowds, everywhere at once, is not available off the shelf.
# You must then lower a requirement or **split** the system. This is Backbeat's situation.
#
# | | Weighted average | The cheapest that is enough |
# |---|---|---|
# | Advantage | ranks every option, familiar to committees | a missed criterion is visible; price keeps its place |
# | Drawback | compensates, double counts, favours whoever has most stars | threshold effect: 3 or 4, and the answer jumps |
# | When | similar options, independent criteria | structural choices, needs that are truly required |
# | Complete it with | a test with random weights | a sensitivity test (part 6) |
#
# ## 3. A monolithic case study
#
# The book returns to *Silicon Sandwiches*, a sandwich chain that takes orders online, with franchised shops that adapt
# recipes and promotions. The analysis gives a single set of needs and a small budget: **a monolith**. But which one? One need
# stands out, local **customisation**.

# %%
fig, axes = plt.subplots(1, 2, figsize=(12, 4.9))
d = Diagram(6.4, 5, title=t("c19_sand_a"), ax=axes[0])
d.zone(3.2, 2.85, 6.0, 2.5, ls="-")
web = d.box(3.2, 4.55, t("c19_sand_web"), w=2, h=0.6)
over = d.box(3.2, 2.1, t("c19_sand_over"), w=2.4, h=0.7, kind="accent")
for x, key in ((1.2, "order"), (3.2, "recipe"), (5.2, "promo")):
    part = d.box(x, 3.4, t(f"c19_sand_{key}"), w=1.75, h=0.7, kind="primary")
    d.arrow(web, part, src="bottom", dst="top")
    d.arrow(part, over, src="bottom", dst={"order": "left", "recipe": "top", "promo": "right"}[key])
db = d.db(1.3, 0.75, t("database"), w=1.9)
d.arrow((1.3, 1.6), db)
d.note(4.4, 0.75, t("c19_sand_note_a"))
d.check()
d = Diagram(6.4, 5, title=t("c19_sand_b"), ax=axes[1])
web = d.box(3.2, 4.55, t("c19_sand_web"), w=2, h=0.6)
core = d.box(3.2, 3.1, t("c19_sand_core"), w=2.8, h=1.0, kind="primary")
d.arrow(web, core)
plugs = [d.box(x, 1.45, t(f"c19_sand_p{i}"), w=1.5, h=0.8, kind="accent") for i, x in enumerate((1.2, 3.2, 5.2))]
for p in plugs:
    d.arrow(core, p, src="bottom", dst="top")
d.note(3.2, 0.4, t("c19_sand_note_b"))
d.check()
fig.tight_layout()
plt.show()

# %% [markdown]
# Both options meet the need, with opposite trade-offs:
#
# | | Modular monolith | Microkernel |
# |---|---|---|
# | Customisation | to be built: a rules module that every domain asks | offered by the shape |
# | Main risk | a domain forgets to ask the rules (to be checked by a fitness function) | a changing core forces plug-ins to be revised |
# | Simplicity (ratings) | 5 | 4 |
# | Migration to services | easy if the tables follow the domains | possible for the core, plug-in by plug-in |
# | Prefer it if | differences between shops are rare and small | differences are many and change often |
#
# Communication is quickly settled: nothing is long or massive, so everything stays synchronous. The book adds adapters to the
# microkernel for each type of device (phone, website), the *Backend for Frontend* pattern, which applies the same plug-in
# idea on the display side.
#
# ## 4. A distributed case study
#
# The book's second case, *Going, Going, Gone*, is an auction house that opens its sales to the public online, live.
# Everything in it conflicts: a crowd of bidders, **only one** auctioneer, an order of bids to respect, a video to stream, a
# payment provider slower than the closing of the sales.

# %%
d = Diagram(13, 6.6, title=t("c19_auc_title"), subtitle=t("c19_auc_sub"))
d.zone(3.9, 5.0, 2.7, 2.2, t("c19_auc_z0"), kind="accent", ls="-")
d.zone(3.9, 1.6, 2.7, 2.2, t("c19_auc_z1"), kind="primary", ls="-")
d.zone(7.6, 3.3, 2.7, 2.4, t("c19_auc_z2"), kind="blue", ls="-")
d.zone(11.3, 5.0, 2.7, 2.2, t("c19_auc_z3"), kind="teal", ls="-")
d.zone(11.3, 1.6, 2.7, 2.2, t("c19_auc_z4"), kind="plum", ls="-")
bidder, host = d.person(0.95, 4.95, t("c19_auc_bidder")), d.person(0.95, 1.6, t("c19_auc_host"))
cap = d.box(3.9, 4.85, t("c19_auc_cap"), w=2.1, h=1.0, kind="accent")
hall = d.box(3.9, 1.45, t("c19_auc_hall"), w=2.1, h=1.0, kind="primary")
track = d.box(7.6, 3.1, t("c19_auc_track"), w=2.1, h=1.1, kind="blue")
stream = d.box(11.3, 4.85, t("c19_auc_stream"), w=2.1, h=1.0, kind="teal")
pay = d.box(11.3, 1.45, t("c19_auc_pay"), w=2.1, h=1.0, kind="plum")
d.arrow(bidder, cap)
d.arrow(host, hall)
d.arrow(cap, track, src="right", dst="left", ls="--")
d.arrow(hall, track, src="right", dst="left", ls="--")
d.arrow(track, stream, src="right", dst="left", ls="--")
d.arrow(track, pay, src="right", dst="left", ls="--")
d.show()

# %% [markdown]
# This diagram is our simplified version; the book's details eight services. The reasoning matters more than the drawing:
#
# - online capture and room capture do "the same thing", but one must absorb a crowd and the other must **never** lose a bid:
#   separating them avoids paying twice for the maximum level;
# - queues link the zones, because the speeds differ. If the payment accepts one transaction every 500 ms and a hundred sales
#   end together, a synchronous call would time out; the queue absorbs them;
# - two styles reach the final: events and microservices. The authors choose microservices, because they allow **each** service
#   to have different qualities, then add messages. The weak point of microservices, performance, is not denied: it is
#   **dealt with** (few chained calls, a read-only stream).
#
# > **One sentence to remember.** The authors make it clear that this is neither the "right" solution nor the only one. We
# > are looking for the **least bad** set of trade-offs.
#
# ## 5. Backbeat's choice
#
# Let us apply the method of part 2. First by looking for one style for the whole of Backbeat, then for each group of lecture
# 1, with its own driving needs.

# %%
rows = list(c19.QUANTA)
all_drivers = sorted({c for v in c19.DRIVERS.values() for c in v}, key=c19.CHARS.index)
needs = [({c: c19.merged_needs(c19.PARTS)[c] for c in all_drivers}, t("c19_fit_all"))]
needs += [({c: c19.merged_needs(c19.QUANTA[q])[c] for c in c19.DRIVERS[q]}, t(f"c19_group_{q}")) for q in rows]
gaps = np.array([[c19.missing(need, styles.ratings(s)) for s in styles.STYLES] for need, _ in needs])
fig, ax = plt.subplots(figsize=(11.5, 4))
ax.imshow(-np.minimum(gaps, 9), cmap=SEQ, vmin=-10, vmax=4, aspect="auto")
for (i, j), v in np.ndenumerate(gaps):
    ax.text(j, i, v, ha="center", va="center", color=BG if v <= 2 else INK, fontweight="bold" if v == 0 else "normal")
for i, q in enumerate(rows, start=1):
    j = styles.STYLES.index(c19.choose_quantum(q).style)
    ax.add_patch(plt.Rectangle((j - 0.47, i - 0.46), 0.94, 0.92, fc="none", ec=AMBER, lw=3))
ax.axhline(0.5, color=BG, lw=6)
ax.set_xticks(range(len(styles.STYLES)), [t(f"style_{s}") + "\n" + "€" * styles.cost(s) for s in styles.STYLES], rotation=25, ha="right")
ax.set_yticks(range(len(needs)), [name for _, name in needs])
ax.tick_params(length=0)
ax.grid(False)
ax.spines[:].set_visible(False)
title(ax, t("c19_fit_title"), t("c19_fit_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** First row: no zero. Even microservices leave 4 stars missing if you want everything, everywhere. The
# next three rows contain zeros, and the cheapest of each row gives the answer:
#
# - **backbone**: service-based. Microservices would fit too, for a cost of 5 instead of 2;
# - **opening**: space-based, the only one to reach 5 on the three needs;
# - **after the purchase**: event-driven.

# %%
d = Diagram(13, 7.4, title=t("c19_final_title"), subtitle=t("c19_final_sub"))
c19.draw_final(d, t)
d.show()

# %% [markdown]
# **How to read this diagram.** During an opening, customers choose their seat in the grid: several seating units keep the
# seats in memory and copy their changes to one another. The shared database receives these changes later, without slowing
# anyone down. When the customer pays, Sales asks the grid to confirm the seat, then publishes "purchase confirmed". Tickets,
# Notifications, Reporting and Settlement each react at their own pace.
#
# What this choice **costs**, and must be written in plain words:
#
# | What remains insufficient | Where it comes from | What we plan |
# |---|---|---|
# | The grid is fragile when something fails (2 stars where we wanted 3) | space-based style | copies on several machines, risk analysis (chapter 22) |
# | It is hard to test (1 where we wanted 2) | same | load tests before every big opening |
# | Events are hard to test (2 where we wanted 3) | event-driven style | contract tests on "purchase confirmed" |
# | Three styles to know instead of one | the hybrid | one team per quantum, written decisions (chapter 21) |
#
# ## 6. Putting the choice to the test
#
# The ratings are expert judgements. What becomes of the choice if some of them are wrong? Give **each** rating one chance in
# five of being one star off, and make the choice again 4,000 times.

# %%
fig, ax = plt.subplots(figsize=(10, 3.2))
for row, q in enumerate(rows):
    left = 0.0
    for style, share in c19.stability(q, 0.2).items():
        ax.barh(row, share, left=left, color=STYLE_COLOR.get(style, NEUTRAL[400]), height=0.66)
        name = t(f"style_{style}") if style else t("c19_none")
        if share > 0.1:
            ax.text(left + share / 2, row, f"{name}  {fmt(share, 0, pct=True)}", color=BG, ha="center", va="center", fontsize=9.5)
        left += share
ax.set_yticks(range(3), [t(f"c19_group_{q}") for q in rows])
ax.set_xticks([])
ax.invert_yaxis()
ax.set_xlim(0, 1)
ax.grid(False)
ax.spines[:].set_visible(False)
title(ax, t("c19_stab_title"), t("c19_stab_sub"))
fig.tight_layout()
plt.show()
for q in rows:
    changes = c19.tipping_points(q)
    for char, delta, style in changes:
        print(t("c19_tip", group=t(f"c19_group_{q}"), char=t(f"char_{char}"), delta=f"{delta:+d}", style=t(f"style_{style}")))
    if not changes:
        print(t("c19_tip_none", group=t(f"c19_group_{q}")))

# %% [markdown]
# **Reading the figure.**
#
# - **Opening.** The grid wins, or *nothing* fits (27% of the draws). The doubt is not about the style, but about whether the
#   requirement can be reached. If it moves, it will be downwards: a virtual waiting room that lets customers in by waves, for
#   example.
# - **After the purchase.** Solid: 82% of the draws.
# - **Backbone.** This is the most fragile choice. One more star on **any one** of its four driving needs, and microservices win.
#   Their higher cost is the only argument holding them back today.
#
# A management team that only reads "we choose services" believes the matter is settled. The real answer is: "**services, as
# long as four releases a week are enough for us. The day each team has to release several times a day, the question must be
# reopened.**" That is what must be written in the decision. (The four releases are our translation of level 4, to be agreed
# with the company.)
#
# > **Limit of the test.** We shook the ratings, not the list of needs nor the method. One forgotten need (a law on where data
# > may be stored, for example) would do more damage than twenty wrong stars.
#
# ## 7. Getting there step by step
#
# A target diagram is not a plan. Backbeat starts from a modular monolith (chapter 11) and moves forward in steps, each of
# which brings a gain on its own.

# %%
d = Diagram(12.6, 3.4, title=t("c19_move_title"), subtitle=t("c19_move_sub"))
previous = None
for i, kind in enumerate(("neutral", "primary", "blue", "accent")):
    x = 1.6 + 3.13 * i
    box = d.box(x, 2.6, t(f"c19_move_{i}"), w=2.5, h=1.1, kind=kind, bold=True)
    d.text(x, 1.15, t(f"c19_move_g{i}"), fontsize=9.5)
    if previous:
        d.arrow(previous, box)
    previous = box
d.show()

# %% [markdown]
# The order goes from the most fundamental to the riskiest: clear boundaries first, because the other two steps build on them;
# the grid last, because it is the most expensive piece and the hardest to test. If the company runs out of money after step 1,
# it keeps a coherent system.
#
# **What is delivered in the end**: the topology (the diagram of part 5), **written decisions** for the difficult points
# (chapter 21) and **fitness functions** for those that must last (chapter 6). For Backbeat: "only Sales publishes *purchase
# confirmed*", "no service reads another service's tables", "holding a seat takes less than 200 ms at 6,000 requests per
# second".
#
# **Alternatives and perspectives.** You can choose with prototypes (trying two options on a real workflow) rather than with a
# table: more expensive, but the surprises come sooner. You can also aim for an **evolutionary** architecture, in which every
# boundary is prepared but not yet cut. The borders between styles are fading anyway: many systems are hybrids, and the names
# mostly help us reason about the pieces.
#
# > **Key takeaway.** A weighted average has favourites; a threshold followed by the price shows the trade-offs. Choose **for
# > each group of needs**, not for the whole system. A choice is only complete with its tipping point: what would make us change
# > our mind tomorrow.
#
# **Next:** [exercises](19_exercises.ipynb), then [chapter 20, architectural patterns](../20_architectural_patterns/README.md).
