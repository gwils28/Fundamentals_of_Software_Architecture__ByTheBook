# %% [markdown]
# # Chapter 11 - Lecture 2: holding the boundaries, preparing what comes next
#
# [Version française](../../fr/11_modular_monolith/11_lecture_2_boundaries_and_evolution.ipynb)
#
# Drawing modules takes a day. Keeping them apart takes years. Within one program, crossing a boundary takes a single
# `import` line, and nothing happens... straight away. This lecture shows how fast a modular monolith gets knotted, how to
# prevent it with a few checks, and what is gained: shorter tests and a way out towards services.
#
# Outline:
# 1. A door and private rooms
# 2. Four automated checks
# 3. What happens without checks?
# 4. First benefit: testing less
# 5. Second benefit: being able to extract a service
# 6. Risks, cloud, teams
# 7. The style's scorecard, and when to choose it
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 11. The text, figures,
# data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import backbeat, styles
from archkit import ch11_modular_monolith as c11
from archkit.plotting import set_style, title, GREEN, RED, BLUE
set_style()

# %% [markdown]
# ## 1. A door and private rooms
#
# Each Backbeat module holds pages, rules, a store, and one special file: `api`, its **public door**. It lists what others
# are allowed to ask for. Everything else is private.

# %%
c11.draw_boundary()

# %% [markdown]
# **Reading the figure.** Orders asks for a seat to be held through Seating's door. Reporting would like to read the store
# directly. It would get its figures, but it would depend on the internal format: the day Seating reorganises its tables,
# the reports break, and nobody understands why.
#
# The door is a **contract**: small, stable, described in business words (`hold(seat)`, not `update_row`).
#
# ## 2. Four automated checks
#
# The book suggests three families of checks, to be written with a tool (ArchUnit in Java, PyTestArch in Python...) or by
# hand. We add a fourth one.
#
# 1. **Every file belongs to a planned module.** Otherwise a `utils` folder appears, then swallows everything.
# 2. **Enter through the door only.** No import towards a private file of another module.
# 3. **Only planned links exist.** Orders may call Seating; the reverse has not been decided.
# 4. **No loops.** If A depends on B which depends on A, the two modules are really one.
#
# Let us add three breaches to the clean code, then run the checks.

# %%
code = c11.with_import(c11.clean_code(), "reporting.rules", "seating.store")
code = c11.with_import(code, "orders.rules", "pricing.store")
code["utils.dates"] = "TODAY = 0\n"
known = {f: s for f, s in code.items() if c11.module_of(f) in backbeat.MODULES}


def show(items):
    return ", ".join(f"{a} -> {b}" for a, b in items) or t("c11_none")


print(t("c11_check_unknown", x=", ".join(c11.unknown_modules(code, backbeat.MODULES))))
print(t("c11_check_private", x=show(c11.private_access(known))))
print(t("c11_check_undeclared", x=show(c11.undeclared(known))))
print(t("c11_check_knot", x=", ".join(c11.knot(c11.module_graph(known))) or t("c11_none")))
c11.draw_matrix(known)

# %% [markdown]
# **Reading the figure.** A row calls, a column is called. The 12 cells marked with a dot or a "?" are the planned links. The
# red cell is a link nobody decided on (Reporting to Seating). The amber cell is sneakier: the link is planned, but it goes
# through the window. Both accesses are private, only one is also unplanned.
#
# An alert is not a conviction. Perhaps Reporting really needs Seating: then we add the link to the plan, *by deciding it*.
# That is the whole difference between an architecture that evolves and one that drifts.
#
# ## 3. What happens without checks?
#
# Here is the initial plan. All calls go one way, none comes back.

# %%
plan = backbeat.graph()
c11.draw_graph(plan, [], t("c11_clean_title"), t("c11_clean_sub"))

# %% [markdown]
# Let us simulate the life of the team. Each month, about four times, a developer needs something from another module, drawn
# at random. In 30% of cases, they are in a hurry and import what they need directly. These rates are invented. Let us look
# at one run, after six months.

# %%
_, _, eroded, extra = c11.erosion("none", np.random.default_rng(5), months=6)
c11.draw_graph(eroded, extra, t("c11_dirty_title", n=len(extra), k=len(c11.knot(eroded))), t("c11_dirty_sub"))

# %% [markdown]
# **Reading the figure.** Four shortcuts were enough to knot five modules. Look at Pricing, which now calls Orders, which
# already called it: neither can be understood, tested or replaced without the other. What hurts is not the *number* of
# shortcuts, but their **direction**: a single backward link closes a loop.
#
# There is nothing exceptional about this run; here are 200 of them, over three years, with three policies: no control, a
# human review each quarter that finds half of the shortcuts, an automated check on every change that stops 95% of them.

# %%
runs = {c: [c11.erosion(c, np.random.default_rng(s))[:2] for s in range(200)] for c in c11.CONTROL}
fig, axes = plt.subplots(1, 2, figsize=(12, 4.4))
for control, color in c11.CONTROL_COLOR.items():
    bad, knot = np.mean(runs[control], axis=0)
    axes[0].plot(bad, color=color)
    axes[1].plot(knot, color=color, label=t(f"c11_ctl_{control}"))
axes[1].legend(loc="center right", bbox_to_anchor=(1, 0.62))
axes[0].set_ylabel(t("c11_shortcuts"))
axes[1].set_ylabel(t("c11_knot_y"))
axes[1].set_ylim(0, 9.4)
for ax in axes:
    ax.set_xlabel(t("c11_month"))
title(axes[0], t("c11_ero_title"), t("c11_ero_sub"))
title(axes[1], t("c11_knot_title"), t("c11_knot_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** On the left, no surprise: the number of shortcuts follows directly from our assumptions. The
# right-hand figure is the one that teaches something. Without control, the knot does not grow gently: it gathers 5 modules
# out of 9 on average by the sixth month, and nearly all of them after a year and a half. The system has become a **big
# ball of mud** before anyone complains.
#
# Two nuances:
#
# - the quarterly review does much better than nothing: it keeps the knot between 3 and 5 modules, but does not undo it;
# - the automated check is no magic: the few per cent that slip through also pile up (2 knotted modules on average after
#   three years). **Automation and human review complement each other.**
#
# The model ignores the team's learning, and assumes that needs are drawn at random. In reality they concentrate on badly
# split modules.
#
# ## 4. First benefit: testing less
#
# Monoliths are blamed for having to be fully retested at each change. With reliable boundaries, this is no longer true: if
# Reporting changes, no other module can notice. It is enough to retest the modified module **and those that depend on it**,
# directly or not.

# %%
fig, axes = plt.subplots(1, 2, figsize=(12, 4.4), sharex=True)
shares = {}
for ax, g, color, key in ((axes[0], plan, GREEN, "clean"), (axes[1], eroded, RED, "dirty")):
    shares[key] = c11.tests_to_rerun(g)
    c11.bars(ax, shares[key], color=color)
    ax.set_xlim(0, 1)
    ax.set_xlabel(t("c11_tests_x"))
title(axes[0], t("c11_tests_title"), t("c11_tests_sub"))
fig.tight_layout()
plt.show()
print(t("c11_tests_print", a=fmt(np.mean(list(shares["clean"].values())), 0, pct=True),
        b=fmt(np.mean(list(shares["dirty"].values())), 0, pct=True)))

# %% [markdown]
# **Reading the figure.** With the plan, a change requires retesting 41% of the modules on average, and only 11% for
# Reporting, on which nobody depends. After four shortcuts, we reach 65%. So a boundary is not a matter of tidiness: it
# converts into minutes of waiting.
#
# Notice too that Catalogue stays expensive even in the plan: many modules depend on it, directly or not. A heavily used
# module must change rarely, or keep a very stable door.
#
# ## 5. Second benefit: being able to extract a service
#
# One day, a module may have to live on its own: because it must absorb a load the others do not have, or ship at its own
# pace. The path goes through steps that are useful in themselves.

# %%
c11.draw_path()

# %% [markdown]
# Which module should come first? For each one, let us count the links to turn into network calls, and the shortcuts to
# remove before anything else, in the version after six months.

# %%
cost = c11.extraction_cost(eroded, extra)
bad = {m: b for m, (_, b) in cost.items()}
calls = {m: a - b for m, (a, b) in cost.items()}
fig, ax = plt.subplots(figsize=(8.8, 4.8))
c11.bars(ax, calls, color=BLUE, label=t("c11_ext_calls"))
c11.bars(ax, bad, color=RED, label=t("c11_ext_bad"), left=list(calls.values()))
ax.set_xlabel(t("c11_ext_x"))
ax.legend(loc="lower right")
title(ax, t("c11_ext_title"), t("c11_ext_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** Notifications has a single link and no shortcut: it is an excellent first service, low-risk, to
# learn with. Orders has eight links, one of them a shortcut: extracting it first would be the worst idea. But ease is only
# half of the question. The other half is the **benefit**: when a festival opens its sales, Seating is the one that suffers,
# and the one we will some day want to isolate (chapter 16).
#
# Many teams discover along the way that they can stop at the third step.
#
# ## 6. Risks, cloud, teams
#
# **When does the block become too big?** There is no threshold, but there are symptoms: changes take too long; editing one
# place breaks another; teams get in each other's way; startup gets long. The two other major risks are too much **reuse**
# (everyone depends on one common file) and too much **communication** between modules, which often reveals badly split
# domains.
#
# **Cloud.** This style can be installed there and use managed services (files, database, messaging). But a single block
# gains little from on-demand provisioning: to survive the peak on Seating, all nine modules must be duplicated.
#
# **Teams** (types from *Team Topologies*):
#
# | Team type | With a modular monolith |
# |---|---|
# | Stream-aligned | ideal: a cross-functional team owns one or more modules, from screen to table |
# | Enabling | can add a trial module without disturbing the others |
# | Complicated subsystem | a difficult module (seat map, pricing) naturally falls to it |
# | Platform | common tools for building, checking and delivering |
#
# Conversely, teams organised by technique (screens, server, data) fit poorly with this style: each request mobilises all of
# them.
#
# ## 7. The style's scorecard, and when to choose it

# %%
styles.scorecard("modular_monolith", compare="service_based")

# %% [markdown]
# **How to read these ratings.** The blue circles show the domain services of chapter 14, the possible next step.
#
# - **Simplicity 5/5, lowest cost**: a single program, no network between modules.
# - **Modularity, maintainability, testability, deployability, evolvability 2/5**: better than layers almost everywhere,
#   without changing scale, since a block is still delivered. The book lists modularity among the style's strengths while
#   rating it 2: it is a strength *for a monolith*, not compared with separate services.
# - **Scalability, elasticity, fault tolerance 1/5**: a single quantum. A memory leak in Reporting stops sales. The
#   boundaries between modules live in the code; at run time, they do not exist.
#
# Compare with the circles: most of the operational gain comes from moving to several deployed units, and it is paid for in
# simplicity and cost.
#
# | Choose the modular monolith if | Look elsewhere if |
# |---|---|
# | tight budget and deadline, but a system bound to grow | strong elasticity or fault tolerance is required |
# | teams organised by domain, or practising DDD | teams organised by technique |
# | most changes come from the business | mostly technical changes: layers fit better |
# | you hesitate between several distributed styles | modules must ship at very different paces |
#
# **Perspectives.** This style has gained popularity along with domain-driven design. It answers a common regret: having
# started with microservices, with boundaries that were poorly understood and are now frozen by the network. In a monolith,
# moving a boundary is a reorganisation of files; between services, it is a project. **Better learn your boundaries where
# mistakes cost the least.**
#
# > **Key takeaway.** Unchecked boundaries do not hold: a few shortcuts in the wrong direction are enough to knot the modules.
# > Four simple checks protect them, and a human review completes them. The gain can be measured: fewer tests to rerun, an
# > extraction that remains possible. But at run time, a modular monolith is still a single block, which scales and fails as
# > a whole.
#
# **Next:** [exercises](11_exercises.ipynb), then [chapter 12, the pipeline architecture](../12_pipeline/README.md).
