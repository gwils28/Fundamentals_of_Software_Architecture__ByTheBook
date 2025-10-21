# %% [markdown]
# # Chapter 13 - Lecture 1: a core and plug-ins
#
# [Version française](../../fr/13_microkernel/13_lecture_1_core_and_plugins.ipynb)
#
# Some software does almost the same thing for everyone. The whole problem lies in the "almost". Backbeat sells tickets
# for 150 venues, and each one has its own rules. This lecture presents a style built for that situation: the
# **microkernel**, also called the **plug-in architecture**.
#
# Outline:
# 1. The problem: the function that knows every venue
# 2. The idea: separate what is stable from what varies
# 3. A working microkernel: contract, registry, core
# 4. Where did the complexity go?
# 5. The architecture of the core itself
# 6. Three ways to connect a plug-in
# 7. Other people's plug-ins: the adapter
# 8. A microkernel, or an application that accepts add-ons?
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 13. The text, figures,
# data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import dataclasses
import inspect
import matplotlib.pyplot as plt
from archkit import ch13_microkernel as c13
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, BG
set_style()

# %% [markdown]
# ## 1. The problem: the function that knows every venue
#
# Backbeat is a modular monolith (chapter 11). Its Pricing module computes the price of a ticket. At first it multiplied a
# price by a tax. Then every venue asked for its own rule: a discount for young people at the Blue Cellar, a price per
# zone at Harbour Hall, a reduction behind the pillars of The Abbey, a pass for several nights at the Riverside festival.
# Here is the result for six venues (the rules are invented).

# %%
print(inspect.getsource(c13.quote_in_core))

# %% [markdown]
# This code works. Still, three things are worrying:
#
# - **it never stops growing**: the 150th venue will add its branch after all the others;
# - **everything is next to everything**: fixing The Abbey means opening the file that also sells the Arena, hence
#   retesting both;
# - **nobody can contribute from the outside**: a maker of turnstiles would have to modify the core of Backbeat to
#   connect its equipment.
#
# ## 2. The idea: separate what is stable from what varies
#
# > **Intuition.** A power strip does not know whether you plug in a lamp or an amplifier. It settles one thing only: the
# > shape of the socket. The electrician does not have to come back when you buy a lamp.
#
# The microkernel has only two kinds of components:
#
# - the **core system**: the minimum needed for the system to run or, seen differently, the **ordinary course of
#   events**, without any special case;
# - the **plug-ins**: self-contained components that carry the special rules, the options, the code that moves often.
#   Ideally, a plug-in does not know that the others exist.

# %%
c13.fig_topology()

# %% [markdown]
# **How to read it.** Selling a ticket always goes the same way: find the show, ask for a price, take the payment, produce
# an access code. That is the core. *How much* and *which code* depend on the venue: those are the plug-ins. The
# **registry** makes the link: for this venue, here is the plug-in.
#
# ## 3. A working microkernel
#
# ### The contract
#
# The **contract** is the shape of the socket: what the core sends, what it receives, and the operations every plug-in must
# offer.

# %%
for item in (c13.Request, c13.Quote, c13.VenuePlugin):
    print(inspect.getsource(item))

# %% [markdown]
# Two details matter a lot:
#
# - the answer contains **labelled lines** ("ticket", "heritage", "tax"). The core adds them up and displays them, without
#   trying to understand them. If it tested "if the line is called *heritage*...", the rule of The Abbey would climb back
#   into the core through the window;
# - the contract carries a **version** (`api`). The day it changes, the core will know which plug-ins have followed.
#
# ### The registry, the core, one plug-in

# %%
for item in (c13.Registry, c13.Kernel, c13.Abbey):
    print(inspect.getsource(item))

# %% [markdown]
# The `sell` method contains **no venue name**. This is the simplest test of a microkernel: search the core for the name of
# a special case. If you find one, a rule has leaked.
#
# Let us sell a €30 ticket in each venue, then check that the plug-ins give exactly the same prices as the single
# function, over a wide range of cases.

# %%
kernel = c13.new_kernel()
for venue in c13.VENUES:
    quote, code = kernel.sell(c13.Request(venue, 3000))
    print(t("c13_quote_line", venue=t(f"c13_v_{venue}"), total=fmt(quote.total / 100), code=code))
cases = [dataclasses.replace(r, venue=v) for v in c13.VENUES for r in c13.PROBES]
same = all(kernel.registry.find(r.venue).quote(r).total
           == c13.quote_in_core(r.venue, r.price, r.zone, r.youth, r.nights) for r in cases)
print(t("c13_same", n=len(cases), ok=t("c13_ok") if same else t("c13_ko")))

# %% [markdown]
# The registry also acts as a **customs officer**. It refuses whatever breaks the contract *at connection time*, rather
# than letting the error show up during a sale.

# %%
class NoGate:
    api = "1.0"

    def quote(self, request):
        return c13.Quote((("ticket", request.price),))


class FromTheFuture(c13.Abbey):
    api = "2.0"


for key, plugin in (("no_gate", NoGate()), ("future", FromTheFuture())):
    try:
        kernel.registry.register(key, plugin)
    except c13.PluginError as error:
        print(t("c13_refused", why=error))

# %% [markdown]
# And here is the sale over time, for a €30 ticket behind a pillar of The Abbey.

# %%
c13.fig_sale()

# %% [markdown]
# **How to read it.** The core keeps control from start to finish: it asks, receives, records. The plug-in talks neither to
# the customer, nor to the database, nor to another plug-in. It answers two questions, and that is all.
#
# ## 4. Where did the complexity go?
#
# **Cyclomatic complexity** counts the independent paths through a piece of code: 1, plus one per decision point (`if`,
# `elif`, loop, `and`...). It gives an idea of the number of tests needed (chapter 6). Let us measure it on the real code
# of both versions.

# %%
n = list(range(1, 7))
units = c13.complexity_by_unit()
fig, axes = plt.subplots(1, 2, figsize=(11.8, 4.3), gridspec_kw={"width_ratios": [1, 1.25]})
axes[0].plot(n, [c13.complexity_with_first_branches(k) for k in n], color=BLUE, marker="o")
axes[0].plot(n, [units["core"]] * 6, color=GREEN, marker="o")
axes[0].text(4.3, 13.2, t("c13_one_function"), color=BLUE, ha="right", fontsize=9.5)
axes[0].text(6, 3.0, t("c13_core_only"), color=GREEN, ha="right", fontsize=9.5)
axes[0].set(xlabel=t("c13_cc_x"), ylabel=t("c13_cc_y"), ylim=(0, 20), yticks=range(0, 21, 5))
names = [t("c13_one_function")] + [t("c13_core")] + [t(f"c13_v_{v}") for v in c13.VENUES]
values = [c13.complexity_with_first_branches(6), *units.values()]
axes[1].barh(names, values, color=[BLUE, GREEN] + [AMBER] * 6)
for y, v in enumerate(values):
    axes[1].text(v + 0.2, y, v, va="center", fontsize=9)
axes[1].invert_yaxis()
axes[1].set(xlabel=t("c13_cc_y"), xlim=(0, 20), xticks=range(0, 21, 5))
axes[1].grid(axis="y", visible=False)
axes[1].text(19.5, 4.5, t("c13_total", a=values[0], b=sum(values[1:])), ha="right", va="center", fontsize=9.5,
             bbox=dict(fc=BG, ec="none"))
title(axes[0], t("c13_cc_title"), t("c13_cc_sub"))
title(axes[1], t("c13_unit_title"), t("c13_unit_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **How to read it.** On the left, the single function goes from 3 to 18 paths with six venues; with 150 venues it would be
# unreadable. The core stays at 2, whatever the number of venues. On the right, an honest nuance: the units add up to
# **19**, one more than the single function. The microkernel **does not remove complexity, it puts it away**. The gain is
# elsewhere: the largest unit to understand and test drops from 18 to 5, and fixing The Abbey only requires opening The
# Abbey.
#
# > **A fair objection.** A plain dictionary of functions would have given the same curve! True: at code level, a plug-in is
# > an application of the *Strategy* pattern. The microkernel becomes an **architecture** when this separation structures
# > the whole system: versioned contract, registry, distinct teams, separate delivery.
#
# ## 5. The architecture of the core itself
#
# The style says *where* the sockets are, not how the core is built. If it is small, layers are enough. If it grows, a
# modular monolith fits better. It can even be split into domain services, each with its own plug-ins: payment methods
# plug into Payments, venue rules into Orders.

# %%
c13.fig_core_variants()

# %% [markdown]
# The same freedom exists for the user interface: embedded in the core, separate in its own deployment, or built as a
# microkernel itself (a dashboard where each venue adds its panels). In that last case a venue plug-in has two pieces, one
# on the server side and one on the interface side, which must be delivered together.
#
# ## 6. Three ways to connect a plug-in

# %%
c13.fig_wiring()

# %% [markdown]
# | | At compile time | At run time | Remote |
# |---|---|---|---|
# | The plug-in is... | a module or package of the same repository | a library loaded by the core | a service, called over HTTP or by messages |
# | Adding a venue | rebuild and redeploy everything | drop the file in, without touching the core | deploy one more service |
# | A plug-in crashes | an exception to catch; an infinite loop blocks everything | same | the core survives, but the sale fails |
# | A call | immediate | immediate | network: slow, fallible |
# | Cost | almost none | versions, loading, security of the loaded code | operations, monitoring |
# | Choose it if | you write all the plug-ins | you sell a product that others extend | the plug-in is heavy, or written in another language |
#
# A few well-known tools: OSGi to load Java modules while running, Prism for .NET, the *entry points* of Python packages.
# For the first column, a naming convention is enough: `plugins.<domain>.<context>`, for example `plugins.venue.abbey`. The
# second word says *which socket*, the third *which case*.
#
# **Recommendation for Backbeat.** Start on the left. As long as our developers write all the plug-ins, loading them while
# running costs more than it brings. What matters from day one is the **contract**: with it, moving from one column to
# another remains possible.
#
# ## 7. Other people's plug-ins: the adapter
#
# A venue has just bought turnstiles. The maker supplies a library that speaks in euros as text, with other names and
# status codes. We cannot modify it. The wrong answer: add "if it is this maker..." to the core. The right answer: an
# **adapter**, which translates.

# %%
c13.fig_adapter()

# %%
print(inspect.getsource(c13.VendorAdapter))
kernel.registry.register("vendor_hall", c13.VendorAdapter(c13.VendorTurnstile()))
quote, code = kernel.sell(c13.Request("vendor_hall", 3000))
print(t("c13_quote_line", venue=t("c13_vendor_short"), total=fmt(quote.total / 100), code=code))

# %% [markdown]
# The core noticed nothing. If the maker publishes a new version, a single class changes. The price to pay: a translation
# to maintain, and sometimes a loss (the maker offers an option that the contract cannot express).
#
# ## 8. A microkernel, or an application that accepts add-ons?
#
# All microkernels accept plug-ins; the reverse is false. Richards and Ford speak of a **degree**: the less useful the core
# is on its own, the more the system is a microkernel. A range once again, as the third law announces.

# %%
c13.fig_spectrum()

# %% [markdown]
# **Why ask the question?** Because it changes the effort to invest. On the left, the contract **is** the product: it
# deserves documentation, versions, tests, great care. On the right, plug-ins are a convenience: a modest contract is
# enough. The volatility of the core helps to decide: if the core must keep changing, it is too early to freeze a contract
# around it (lecture 2).
#
# ## Provisional assessment
#
# | Advantages | Drawbacks |
# |---|---|
# | a new case is added without modifying the existing ones | you must guess early what will vary |
# | each rule is tested alone | a poorly designed contract is expensive to change |
# | third parties can contribute | indirect code: you no longer see at a glance what runs |
# | you unplug what is useless | everything goes through the core: it limits load and availability |
#
# > **Key takeaway.** A microkernel separates a stable **core**, which carries the ordinary course of events, from isolated
# > **plug-ins**, which carry the special cases. A **contract** and a **registry** connect them. Complexity does not
# > disappear: it is put where it bothers nobody. Quick test: the core contains the name of no special case.
#
# **Next:** [lecture 2, living with plug-ins](13_lecture_2_living_with_plugins.ipynb).
