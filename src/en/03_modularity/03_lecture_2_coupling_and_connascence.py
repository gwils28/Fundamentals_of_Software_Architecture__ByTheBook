# %% [markdown]
# # Chapter 3 - Lecture 2: coupling, main sequence and connascence
#
# [Version française](../../fr/03_modularity/03_lecture_2_coupling_and_connascence.ipynb)
#
# Cohesion looks *inside* a module. **Coupling** looks *between* modules. We are not trying to remove it: a system without coupling
# is a set of programs that ignore each other. We want to know where it is, whether it is of the right kind, and whether it points
# in the right direction.
#
# Outline:
# 1. Reading dependencies from the code
# 2. Afferent and efferent coupling
# 3. Abstractness, instability and the main sequence
# 4. Fixing it: placing a contract
# 5. Connascence: a finer vocabulary
# 6. The most treacherous form: timing
# 7. Strength, distance, degree: when to worry
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 3. The text, figures, code and data
# of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch03_modularity as c3
from archkit.diagrams import Sequence
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, PLUM, INK2, NEUTRAL, RED
set_style()

# %% [markdown]
# ## 1. Reading dependencies from the code
#
# Here is a real little program: a tiny version of Backbeat, in eleven Python modules. It works (the tests of the repository run it
# and buy a ticket). Let us look at the Orders module.

# %%
print(c3.SOURCES["orders"])

# %% [markdown]
# Five `import` lines: five dependencies. A few lines of code can read them in every module and draw a map. It is a good habit when
# joining a project: **the code does not lie, the diagram on the wiki sometimes does**.

# %%
fig, ax = plt.subplots(figsize=(11.5, 6.4))
c3.import_map(ax, c3.SOURCES, t("c3_imp_title"), t("c3_imp_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** The largest disc is *Shared helpers*: five of the ten other modules use it. *Orders* is at the centre of the
# graph: it depends on five modules, and three depend on it. *Reporting* is at the very top: it uses the others, and nobody uses it.
#
# ## 2. Afferent and efferent coupling
#
# These two numbers have a name, inherited from the work of Yourdon and Constantine:
#
# - **afferent coupling** ($C_a$, incoming): how many modules depend on me. *How many people will I disturb if I change?*
# - **efferent coupling** ($C_e$, outgoing): how many modules I depend on. *How many people can disturb me by changing?*
#
# > **To remember it.** *Efferent* starts like *exit*.
#
# From them we derive **instability**:
#
# $$I = \frac{C_e}{C_a + C_e}$$
#
# It is 0 when everyone depends on me and I depend on nobody, and 1 in the opposite case. The word is misleading: unstable does not
# mean "buggy", but **easy to move**. An unstable module can change without bothering anyone, and it suffers the changes of others.

# %%
table = c3.module_table(c3.SOURCES)
names = sorted(table, key=lambda n: (table[n]["i"], -table[n]["ca"]), reverse=True)
fig, ax = plt.subplots(figsize=(10, 5))
ax.barh(range(len(names)), [-table[n]["ca"] for n in names], color=GREEN, label=t("c3_but_in"))
ax.barh(range(len(names)), [table[n]["ce"] for n in names], color=AMBER, label=t("c3_but_out"))
for y, n in enumerate(names):
    ax.text(6.0, y, "I = " + fmt(table[n]["i"], 2), va="center", fontsize=9.5, color=INK2, family="monospace")
ax.plot([0, 0], [-0.5, len(names) - 0.5], color=INK2, lw=1)
ax.set_yticks(range(len(names)), [c3.module_name(n) for n in names])
ax.set_xticks(range(-5, 6), [abs(v) for v in range(-5, 6)])
ax.set_xlim(-5.6, 7.4)
ax.set_ylim(-0.6, len(names) + 0.5)
ax.grid(axis="y", visible=False)
ax.legend(loc="upper center", ncols=2)
title(ax, t("c3_but_title"), t("c3_but_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** From top to bottom, we go from modules that can hardly be moved any more (on the left, in green: many
# dependants) to those that can move freely.
#
# No value of $I$ is good or bad in itself: we *need* stable modules, to lean on, and unstable modules, where we innovate. What should
# alert us is an **arrow in the wrong direction**: a stable module that depends on an unstable one gets pushed around all the time.
#
# ## 3. Abstractness, instability and the main sequence
#
# A heavily used module is hard to change. How can it evolve all the same? By making it **abstract**: the others depend on a promise
# ("an amount can be charged"), not on its implementation ("by this bank"). Robert C. Martin measures **abstractness** by the share of
# abstract classes among all classes:
#
# $$A = \frac{m_a}{m_a + m_c}$$
#
# where $m_a$ counts abstract classes and interfaces, and $m_c$ concrete classes. Hence the ideal: **the more stable a module is, the
# more abstract it should be**, that is $A + I = 1$. This line is the **main sequence**, and we measure how far a module is from it:
#
# $$D = |A + I - 1|$$
#
# Two corners are to be avoided:
#
# - the **zone of pain** ($A = 0$, $I = 0$): concrete code everyone depends on. Every change hurts;
# - the **zone of uselessness** ($A = 1$, $I = 1$): abstractions nobody uses.

# %%
fig, axes = plt.subplots(1, 2, figsize=(13, 6.2), width_ratios=(1.25, 1))
c3.main_sequence_axes(axes[0])
c3.main_sequence_points(axes[0], table, c3.CHANGES)
title(axes[0], t("c3_seq_title"), t("c3_seq_sub"))
urgency = {n: table[n]["d"] * c3.CHANGES[n] for n in table}
order = sorted(urgency, key=urgency.get)
axes[1].barh(range(len(order)), [urgency[n] for n in order], color=[RED if n == order[-1] else NEUTRAL[400] for n in order])
for y, n in enumerate(order):
    axes[1].text(urgency[n] + 0.15, y, fmt(urgency[n], 1), va="center", fontsize=9, color=INK2)
axes[1].set_yticks(range(len(order)), [c3.module_name(n) for n in order])
axes[1].set_xlim(0, 10.5)
axes[1].set_xlabel(t("c3_prio_x"))
axes[1].grid(axis="y", visible=False)
title(axes[1], t("c3_prio_title"), t("c3_prio_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the left panel.** A disc gathers the modules with the same position; its size shows how often they change.
#
# - *Shared helpers* and *Notifications* are right in the zone of pain ($D = 1$).
# - *Loyalty* is in the zone of uselessness: three abstract classes, written "just in case", and no implementation.
# - *Reporting* is perfectly placed: concrete, and nobody depends on it.
#
# **Reading the right panel.** Should we rewrite Shared helpers, whose distance is the highest? They change only once a quarter: the pain
# is theoretical. When we cross distance with how often a module changes, another culprit appears: **Payments**, with 14 changes a quarter
# and two modules that depend on it directly.
#
# > **The main limit.** Distance only knows about structure. The mathematical functions of a language are concrete, used everywhere, and
# > make nobody suffer. *A dependency only costs if it moves.* Crossing it with the history of changes is not in the original formula; it
# > is a simple way of making it useful. Another limit: in a module of two classes, $A$ jumps from 0 to 0.5. The measure only makes sense
# > with some volume.
#
# ## 4. Fixing it: placing a contract
#
# Backbeat often changes banking provider. Yet Orders and Settlement import `BankPayments` directly. The fix is to extract a
# **contract**: an abstract class that says *what*, without saying *how*.

# %%
print(c3.AFTER["contracts"])
after = c3.SOURCES | c3.AFTER
fig, axes = plt.subplots(1, 2, figsize=(14, 5.2))
c3.import_map(axes[0], c3.SOURCES, t("c3_ref_before"), t("c3_ref_sub"),
              highlight={("orders", "payments"), ("settlement", "payments")})
c3.import_map(axes[1], after, t("c3_ref_after"), t("c3_ref_sub"),
              highlight={("orders", "contracts"), ("settlement", "contracts"), ("payments", "contracts")})
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** On the left, two red arrows *arrive* at Payments. On the right, none: Payments has become a mere performer of the
# contract, and the arrow has been **inverted**. This is the dependency inversion principle. Let us see the move on the main sequence.

# %%
table_after = c3.module_table(after)
fig, ax = plt.subplots(figsize=(8, 6.4))
c3.main_sequence_axes(ax)
c3.main_sequence_points(ax, table, c3.CHANGES, only={"payments"}, color=RED)
c3.main_sequence_points(ax, table_after, c3.CHANGES, only={"payments", "contracts"}, color=BLUE)
ax.annotate("", (0.95, 0), (0.38, 0), arrowprops=dict(arrowstyle="-|>", color=BLUE, lw=2, connectionstyle="arc3,rad=0.12"))
title(ax, t("c3_ref_move_title"), t("c3_ref_move_sub"))
fig.tight_layout()
plt.show()
for name in ("payments", "contracts"):
    old = fmt(table[name]["d"], 2) if name in table else "-"
    print(t("c3_ref_print", name=c3.module_name(name), old=old, new=fmt(table_after[name]["d"], 2)))

# %% [markdown]
# **Reading the figure.** Payments goes from $D = 0.67$ to 0: nobody imports it any more, it can change fourteen times a quarter without
# disturbing anyone. The contract is stable *and* abstract: it is on the line too.
#
# **The price.** One more file, one more indirection for whoever reads the code, and one more place (the start-up of the program) where the
# real bank is chosen. For Notifications, which rarely change and have a single user, this price is not justified. *We place a contract
# where things move, not everywhere.* Otherwise, we end up building the Loyalty module.
#
# ## 5. Connascence: a finer vocabulary
#
# Arrows say *that* two modules are linked, not *how*. Yet not all links are equal. Meilir Page-Jones proposed a word: two pieces of code
# are **connascent** ("born together") if changing one forces us to change the other for the system to remain correct. He distinguishes nine
# forms:
#
# - five **static** ones: we see them by reading the code;
# - four **dynamic** ones: we only discover them at run time.

# %%
c3.connascence_ladder()

# %% [markdown]
# **Reading the figure.** The higher we go, the harder it is to see the link and to get rid of it. At the bottom, the code editor renames a
# method everywhere in a second. At the top, we must understand the whole system.
#
# Let us look at three cases, with code.
#
# **From position to name.** Both arguments are texts: nothing prevents us from swapping them.

# %%
def hold(seat, customer):
    return t("c3_hold_ok", seat=seat, customer=customer)


def hold_named(*, seat, customer):          # after: the names are mandatory
    return t("c3_hold_ok", seat=seat, customer=customer)


print(hold("Ella", "B12"))                  # wrong order, no error at all
print(hold_named(customer="Ella", seat="B12"))
try:
    hold_named("Ella", "B12")
except TypeError as error:
    print(t("c3_hold_error", error=error))

# %% [markdown]
# The first line is wrong **and silent**: seat "Ella" is held for "B12". After the fix, the mistake is impossible, or immediate.
#
# **From meaning to name.** Five Backbeat modules know that status 3 means "refunded". Nobody wrote it down. A small check reads the code and
# looks for values compared in several modules.

# %%
for when, sources in (("before", c3.STATUS_BEFORE), ("after", c3.STATUS_AFTER)):
    found = "; ".join(f"{v} -> {', '.join(m)}" for v, m in c3.shared_literals(sources).items())
    print(t("c3_literals", when=t("c3_" + when), found=found or t("c3_none")))
print("\n" + c3.STATUS_BEFORE["payments"] + "\n" + c3.STATUS_AFTER["payments"])
c3.agreement_figure()

# %% [markdown]
# **Reading the figure.** Before, every pair of modules must stay in agreement on the meaning of 3: ten invisible links, which no `import`
# reports. After, each one depends on a name only. We have not removed the coupling: we have made it **visible and unique**.
#
# **Of execution.** We must charge *before* printing. As long as the order is only an instruction, it will be forgotten one day.

# %%
class LoosePurchase:                        # before: the order of the calls is only a convention
    paid = 0

    def charge(self, amount):
        self.paid = amount

    def print_ticket(self):
        return t("c3_free_ticket", ticket="B12", paid=self.paid)


def print_ticket(receipt):                  # after: no receipt, no ticket
    return t("c3_free_ticket", ticket=receipt["seat"], paid=receipt["amount"])


def charge(seat, amount):
    return {"seat": seat, "amount": amount}


print(LoosePurchase().print_ticket())       # charge() was forgotten: a free ticket
print(print_ticket(charge("B12", 25)))

# %% [markdown]
# Now `print_ticket` **demands the receipt** that only `charge` produces. The order is no longer an instruction: it follows from the data.
# Connascence of execution has become connascence of type, which tools know how to check.
#
# ## 6. The most treacherous form: timing
#
# Two people buy the same seat in the same second. The code of each is correct: check that the seat is free, then book it.

# %%
s = Sequence([t("c3_race_ella"), t("c3_race_seat"), t("c3_race_max")], title=t("c3_race_title"),
             subtitle=t("c3_race_sub"), kinds=["primary", "neutral", "blue"], width=10.5)
s.call(0, 1, t("c3_race_ask")).reply(1, 0, t("c3_race_yes"))
s.call(2, 1, t("c3_race_ask")).reply(1, 2, t("c3_race_yes"))
s.gap(t("c3_race_gap"))
s.call(0, 1, t("c3_race_book")).call(2, 1, t("c3_race_book"))
s.fail(1, t("c3_race_twice"))
s.show()

# %% [markdown]
# This is connascence **of timing**: the result depends on *when* each one runs. No code review shows it, and no simple test triggers it.
# Let us measure it: 300 seats, buyers who prefer the front rows, and a delay between the check and the booking.

# %%
gaps = np.array([0, 0.05, 0.1, 0.2, 0.35, 0.5, 0.75, 1.0])
fig, ax = plt.subplots(figsize=(9.5, 4.4))
for rate, color in ((20, RED), (5, PLUM), (1, BLUE)):
    mean = [np.mean([c3.double_sales(g, rate, np.random.default_rng(s)) for s in range(40)]) for g in gaps]
    ax.plot(gaps, mean, color=color, marker="o", label=t("c3_dbl_rate", r=rate))
    print(t("c3_dbl_print", r=rate, n=fmt(mean[3], 1)))
atomic = [np.mean([c3.double_sales(g, 20, np.random.default_rng(s), atomic=True) for s in range(40)]) for g in gaps]
ax.plot(gaps, atomic, color=GREEN, lw=3, label=t("c3_dbl_atomic"))
ax.set_xlabel(t("c3_dbl_x"))
ax.set_ylabel(t("c3_dbl_y"))
ax.legend(loc="upper left")
title(ax, t("c3_dbl_title"), t("c3_dbl_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** At one buyer per second, the defect hardly ever shows. The team declares that "everything works". At the opening of a
# festival, with 20 buyers per second and a delay of 0.2 s, about four seats are sold twice **within two minutes**.
#
# The green line is the fix: check and book **in a single indivisible operation** (a uniqueness constraint in the database, for example). The
# result is zero by construction, it is not the simulation that proves it. We have not removed the race: we have moved the arbitration to a
# single place. The price: this single point will become a bottleneck when the load grows. We will come back to it in chapter 16.
#
# ## 7. Strength, distance, degree
#
# Not all connascence has to be fought. Three properties tell us when to worry:
#
# - **strength**: how hard it is to refactor (the scale above);
# - **locality**: how far apart the linked pieces are;
# - **degree**: how many pieces are affected. Status 3 would have bothered nobody with two modules; with five, it becomes a trap.

# %%
c3.distance_map()

# %% [markdown]
# **Reading the figure.** The background is green when the link is weak or close, red when it is strong *and* distant. The dashed line
# separates the static forms (below) from the dynamic ones.
#
# - The **blue** dots can stay: a total computed next to its lines, in the same class, is in its place.
# - **Status 3** and the **order of the arguments** move down to a name.
# - The **key computed twice**, in two services, is replaced by a shared library or a call (exercise B4).
# - The **race for a seat** moves down *and* closer: from two processes to a single operation.
#
# Page-Jones draws three pieces of advice from this: reduce connascence by dividing into encapsulated elements, reduce the part that crosses
# the borders, and **gather inside** what remains. Jim Weirich condensed them into two rules: replace strong forms with weak ones, and demand
# weaker forms as the distance grows.
#
# We find the cohesion of the first lecture again: *strong connascence nearby is cohesion; at a distance, it is bad coupling.* The two notions
# are two sides of the same idea.
#
# | | Coupling ($C_a$, $C_e$, $D$) | Connascence |
# |---|---|---|
# | Nature | numbers | a vocabulary |
# | Advantage | automatic, comparable over time | explains *why* a link hurts, and where to go |
# | Drawback | an import is worth an import, harmless or terrible | needs a human eye, especially for the dynamic forms |
# | Does not see | status 3, the race | the overall extent |
# | When to use it | discover a code base, watch a trend | review code, prepare a split into services |
#
# **Perspectives.** These measures date from before distributed services, but they apply well to them: between two services, a JSON contract
# creates connascence of name, type and meaning; a distributed transaction, connascence of values. Chapter 7 extends this idea to the
# architecture *quantum*, and chapter 6 shows how to monitor these measures continuously.
#
# > **Key takeaway.** Afferent coupling says whom I disturb, efferent coupling who disturbs me. A stable module gains from being abstract. A bad
# > distance is only urgent if the module changes. Connascence names the links: we want them weak when they are distant, and close when they are
# > strong.
#
# **Next:** [exercises](03_exercises.ipynb), then [chapter 4, architectural characteristics](../04_characteristics_defined/README.md).
