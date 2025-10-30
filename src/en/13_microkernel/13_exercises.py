# %% [markdown]
# # Chapter 13 - Exercises
#
# [Version française](../../fr/13_microkernel/13_exercises.ipynb)
#
# Part A answers the discussion questions of the book (rephrased). Part B offers original exercises on Backbeat: **problem,
# reminders, solution, check, key takeaway**. Try on your own first.
#
# | Exercise | Subject | Notion |
# |---|---|---|
# | A1 to A8 | Questions from the book | vocabulary, dependencies, quantum, isomorphism |
# | B1 | Connect a seventh venue | extension without modification |
# | B2 | Repair the negative price | where should a guarantee live? |
# | B3 | Place five systems on a map | degree of microkern-ality |
# | B4 | Local or remote plug-in? | time budget, availability |
# | B5 | Find the tipping point again | volatile core |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch13_microkernel as c13
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, PLUM, RED, INK, INK2, PRIMARY, SECONDARY
set_style()

# %% [markdown]
# ## Part A - Questions from the book
#
# **A1. What other name does this style go by?**
#
# The **plug-in architecture**. The term "microkernel" comes from operating systems, where it means a kernel reduced to the
# minimum, everything else living outside.
#
# **A2. When may a plug-in depend on another one?**
#
# As rarely as possible. It is acceptable when three conditions hold: the dependency is **declared** (the registry refuses to
# connect B without A), it goes through a **contract** published by A and not through its internals, and the core knows how
# to **resolve versions**. Large development environments do it, at the cost of a complex mechanism. If two plug-ins are
# always connected together, it is better to make them one.
#
# **A3. Which tools help to manage plug-ins?**
#
# OSGi and the Jigsaw module system in Java, Prism in .NET, *entry points* in Python. When plug-ins are remote services, a
# directory such as Consul or ZooKeeper plays the role of the registry. And for plug-ins compiled with the core, a naming
# convention and a plain dictionary are enough.
#
# **A4. What do you do with a third-party plug-in that does not follow the contract?**
#
# Write an **adapter**: an ordinary plug-in in the eyes of the core, which translates to the third party's interface. It
# converts names, units and errors. Above all, resist two temptations: bending the contract for this single third party, or
# adding a special case to the core.
#
# **A5. Two examples of this style?**
#
# A tool: a development environment whose core is only an editor, everything else coming from plug-ins. A business
# application: insurance claims, where each jurisdiction has its rules. Backbeat and its venue rules belong to the second
# family, probably the most frequent and the least recognised.
#
# **A6. What determines a system's degree of microkern-ality?**
#
# The amount of **useful functions without any plug-in**. The fewer the core has, the more the system is a microkernel. The
# **volatility** of the core matters too: a core that changes a lot does not cope well with being surrounded by a rigid
# contract, and an extensible application is then a more reasonable goal.
#
# **A7. Why is there never more than one quantum?**
#
# Because every request goes through the core. Even if plug-ins become remote services, the core limits their load (lecture 2,
# throughput curve) and its failure makes them unreachable. They cannot have truly independent operational qualities.
#
# **A8. What is the isomorphism between domain and architecture?**
#
# A resemblance in shape between the problem and the style. A business described as "the same procedure everywhere, with
# variants per country" already has the shape of a core and plug-ins. Conversely, forcing a problem into a style of another
# shape is paid for in contortions. Isomorphism is a **clue** for choosing, not a proof.

# %% [markdown]
# ## Part B - Exercises on Backbeat
#
# ### Exercise B1 - Connect a seventh venue
#
# **Problem.** The Lighthouse opens in a tower. A ticket costs 10% more on the second evening and the following ones (guests
# sleep there), young people pay at most €15 per evening, and the tower takes €2 per ticket. The access code is `PH`
# followed by the ticket number. Write the plug-in, connect it, sell a young person's ticket at €30 for two evenings.
#
# **Reminders.** The contract asks for `api`, `quote(request)` and `gate_code(ticket)`. Prices are integers, in cents. No line
# of the core may change.

# %%
class Lighthouse:
    api = "1.0"

    def quote(self, r):
        evening = min(r.price, 1500) if r.youth else r.price
        later = evening * 110 // 100 * (r.nights - 1)
        return c13.Quote((("ticket", evening + later), ("tower", 200)))

    def gate_code(self, ticket):
        return f"PH{ticket}"


kernel = c13.new_kernel()
kernel.registry.register("lighthouse", Lighthouse())
quote, code = kernel.sell(c13.Request("lighthouse", 3000, youth=True, nights=2))
print(t("c13_x_new", total=fmt(quote.total / 100), code=code))
print(c13.contract_report(Lighthouse()))

# %% [markdown]
# **Solution.** First evening: €15. Second: €15 × 1.1 = €16.50. Tower: €2. Total: **€33.50**.
#
# The problem contained an ambiguity: does the cap for young people apply before or after the 10% increase? Here, before.
# With a cap applied after, the total would be €32. It is up to the venue to answer, and its answer will stay in *its*
# plug-in.
#
# **Check.** The contract tests pass, and the core has not been opened.
#
# > **Key takeaway.** Add without modifying: that is the promise of the style, and it can be verified. If adding a venue
# > forces you to touch the core, write down why: you have just found a weakness in the contract.
#
# ### Exercise B2 - Repair the negative price
#
# **Problem.** The contract tests revealed that a guest ticket (zero price) in the balcony of Harbour Hall gives a negative
# total.
#
# a) Fix the plug-in.
# b) A colleague suggests writing `max(0, total)` in the core instead, "that way it is settled for everyone". What do you
#    think?
#
# **Reminders.** The core must know nothing about the rules of a venue, but it has the right to enforce the contract.

# %%
class FixedHarbourHall(c13.HarbourHall):
    def quote(self, r):
        price = max(0, r.price + {"front": 600, "balcony": -400}.get(r.zone, 0))
        return c13.Quote((("ticket", price), ("tax", price * 55 // 1000)))


guest = c13.Request("harbour_hall", 0, zone="balcony")
before, after = c13.HarbourHall().quote(guest), FixedHarbourHall().quote(guest)
print(t("c13_x_neg", a=fmt(before.total / 100), b=fmt(after.total / 100)))
print(c13.contract_report(FixedHarbourHall()))

# %% [markdown]
# **Solution.**
#
# a) The price is bounded at zero before the tax is computed.
#
# b) Fixing it silently in the core **hides** the defect: the lines ("ticket: -€4") and the total no longer agree, and the
# venue will never know that its rule is wrong. The core may, however, **reject** an answer that breaks the contract: a
# clear error, naming the faulty plug-in. A good division of labour: the plug-in computes correctly, the contract says what is
# acceptable, the contract tests check it before going live, the core rejects whatever still gets through.
#
# **Check.** The total goes from -€4.22 to €0. The contract report is entirely positive.
#
# > **Key takeaway.** A core that repairs the mistakes of plug-ins ends up knowing their rules. A core that rejects them stays
# > stable.
#
# ### Exercise B3 - Place five systems on a map
#
# **Problem.** Place on two axes (*what can the core do alone?* and *how often does the core change?*): a linter, a
# development environment, a browser, Backbeat's prices per venue, the prototype of a start-up still looking for its
# business. Which ones call for a microkernel?
#
# **Reminders.** A microkernel requires a core that is of little use alone **and** stable.

# %%
systems = {"linter": (0.07, 0.15, AMBER), "ide": (0.20, 0.32, AMBER), "backbeat": (0.33, 0.22, GREEN),
           "browser": (0.85, 0.45, BLUE), "startup": (0.45, 0.88, RED)}
fig, ax = plt.subplots(figsize=(8.8, 5))
for (x, y, w, h), color, key in (((0, 0, 0.5, 0.6), SECONDARY[100], "pure"), ((0.5, 0, 0.5, 0.6), "#DCE6F1", "ext"),
                                 ((0, 0.6, 1, 0.4), "#F2DAD8", "bad")):
    ax.add_patch(plt.Rectangle((x, y), w, h, fc=color, ec="white", lw=2, zorder=0))
    ax.text(x + 0.015, y + h - 0.02, t(f"c13_x_z_{key}"), va="top", fontsize=10.5, fontweight="bold", color=INK)
for name, (x, y, color) in systems.items():
    ax.scatter(x, y, s=90, color=color, zorder=3)
    ax.text(x + 0.02, y, t(f"c13_x_s_{name}"), va="center", fontsize=9.5, color=INK)
ax.set_xticks([0.03, 0.97], [t("c13_x_none"), t("c13_x_all")])
ax.set_yticks([0.05, 0.95], [t("c13_x_rare"), t("c13_x_often")])
ax.set(xlabel=t("c13_x_map_x"), ylabel=t("c13_x_map_y"), xlim=(0, 1), ylim=(0, 1))
ax.grid(False)
title(ax, t("c13_x_map_title"), t("c13_x_map_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** The linter, the development environment and Backbeat have a stable core that is not enough on its own:
# microkernel. The browser is complete without extensions: it is an extensible application. The prototype changes too fast,
# whatever it contains: a contract would freeze ideas that are not ripe.
#
# **Check.** Change the question: "in two years?". If the start-up finds its business and discovers that every customer wants
# a variant, it will slide towards the amber area. The map describes a moment, not a nature.
#
# > **Key takeaway.** The right question is not "do we have plug-ins?" but "**do we know what varies, and what does not?**".
#
# ### Exercise B4 - Local or remote plug-in?
#
# **Problem.** The Arena's seat map is computed by a large program. We hesitate: keep it in the process, or have it hosted by
# its publisher, 25 ms of network away. The core works for 40 ms. The budget of a sale is 100 ms on average. The core is
# available 99.9% of the time, the publisher 99.5%.
#
# a) How many calls to the remote plug-in fit in the budget?
# b) What becomes of the availability of sales at the Arena? And in the other venues?
# c) The current plug-in is called four times per sale. What do you suggest?
#
# **Reminders.** Mean durations add up. When two elements are needed, their availabilities multiply (if failures are
# independent).

# %%
for calls in (1, 2, 4):
    ms = c13.CORE_MS + calls * c13.LINKS["over_internet"]
    print(t("c13_x_remote", calls=calls, ms=fmt(ms, 0), a=fmt(0.999 * 0.995, 2, pct=True)))
calls = np.arange(1, 7)
fig, ax = plt.subplots(figsize=(8.6, 4.2))
ax.axhspan(100, 200, color=SECONDARY[100], zorder=0)
for link, color, dy in (("over_internet", PLUM, 0), ("same_cloud", BLUE, 7), ("local", GREEN, -6)):
    ms = [c13.sale_latency(k, link, np.random.default_rng(6)).mean() for k in calls]
    ax.plot(calls, ms, color=color, marker="o")
    ax.annotate(t(f"c13_link_{link}"), (6, ms[-1]), xytext=(8, dy), textcoords="offset points", color=color,
                va="center", fontsize=9.5)
ax.set(xlabel=t("c13_lat_x"), ylabel=t("c13_ms"), ylim=(0, 200), xlim=(0.7, 7.9), xticks=calls)
title(ax, t("c13_x_budget_title"), t("c13_x_budget_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.**
#
# a) $40 + 25k \le 100$ gives $k \le 2.4$: **two** calls at most.
#
# b) $0.999 \times 0.995 \approx 99.4\%$ for the Arena, that is more than four hours of downtime per month instead of
# forty-three minutes. The other venues stay at 99.9%: their plug-in is local. This is a real advantage of splitting by
# venue: fragility is contained.
#
# c) Group the four questions into **a single call** (65 ms on average). Then plan a fallback answer for when the publisher
# does not respond: last known map, or sale with free seating.
#
# **Check.** The simulated means follow the line $40 + 25k$. Remember the lecture, though: the 95th percentile is much higher
# than the mean. Meeting a mean budget still leaves some customers waiting much longer.
#
# > **Key takeaway.** Moving a plug-in away trades deployment comfort for time and availability. The first remedy is not a
# > faster network, it is a **less chatty contract**.
#
# ### Exercise B5 - Find the tipping point again
#
# **Problem.** The lecture claims that with 30 venues, the microkernel stops paying off when 49% of the changes touch the
# core. Find this figure by calculation. What does it become with 6 venues? With a huge number of venues? And if the contract
# never changed?
#
# **Reminders.** Writing: 1 day. Testing one venue: $T = 0.25$. Adapting one plug-in: $A = 0.5$. A share $c = 0.5$ of the core
# changes modifies the contract. $n$ venues, $p$ the share of the changes that touch the core.

# %%
venues = np.arange(2, 151)
fig, ax = plt.subplots(figsize=(8.4, 3.9))
ax.plot(venues, [c13.tipping_core_part(n) for n in venues], color=GREEN)
ax.axhline(0.5, color=INK2, ls="--", lw=1)
for n in (6, 30, 150):
    ax.scatter(n, c13.tipping_core_part(n), color=PRIMARY[700], zorder=3, s=45)
    ax.annotate(fmt(c13.tipping_core_part(n), 1, pct=True), (n, c13.tipping_core_part(n)), xytext=(6, -16),
                textcoords="offset points", ha="left" if n < 150 else "center", fontsize=9.5)
ax.yaxis.set_major_formatter(lambda x, _: fmt(x, 0, pct=True))
ax.set(xlabel=t("c13_cc_x"), ylabel=t("c13_vol_x"), ylim=(0.3, 0.54), xlim=(0, 156))
title(ax, t("c13_x_tip_title"), t("c13_x_tip_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** The single function costs $1 + Tn$. The microkernel costs on average
# $1 + (1-p)\,T + p\,(Tn + cAn)$. Setting them equal gives
#
# $$p^* = \frac{T(n-1)}{T(n-1) + cAn}.$$
#
# With $n = 30$: $7.25 / (7.25 + 7.5) \approx 49\%$. With $n = 6$: $1.25 / 2.75 \approx 45.5\%$. As $n$ grows, $p^*$ tends to
# $T / (T + cA) = 50\%$. And if $c = 0$, then $p^* = 100\%$: the microkernel **never** loses.
#
# **Check.** The curve finds these values, and the simulation of the lecture crosses at the same place.
#
# > **Key takeaway.** It is not the number of venues that weakens the style, it is the **instability of the contract**. The
# > effort therefore goes there: a small, well-thought-out contract, which evolves by additions rather than by breaks.
#
# **Back to the lectures:** [1](13_lecture_1_core_and_plugins.ipynb), [2](13_lecture_2_living_with_plugins.ipynb).
