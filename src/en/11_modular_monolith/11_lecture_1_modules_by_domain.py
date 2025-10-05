# %% [markdown]
# # Chapter 11 - Lecture 1: sorting the code by domain
#
# [Version française](../../fr/11_modular_monolith/11_lecture_1_modules_by_domain.ipynb)
#
# Backbeat has grown: 18 developers, 150 venues. The layered application of chapter 10 still works, but every business
# request crosses all the floors and three teams keep stepping on each other's toes. Should everything be split into
# services? There is a simpler step: keep **a single block** and sort it **by domain**. This is the **modular monolith**.
#
# Outline:
# 1. From sorting by layer to sorting by module
# 2. Which sorting for which changes?
# 3. Two structures: one repository or packages
# 4. Making modules talk: peer to peer or mediator
# 5. What about data?
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 11. The text, figures,
# data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch11_modular_monolith as c11
from archkit.diagrams import Sequence
from archkit.plotting import set_style, title, BLUE, GREEN, AMBER, INK2
set_style()

# %% [markdown]
# ## 1. From sorting by layer to sorting by module
#
# Take nine files of Backbeat and sort them in two ways. No file changes: only the folders move.

# %%
c11.draw_two_foldings()

# %% [markdown]
# **Reading the figure.** Colours show the technical nature, bold shows everything about orders. On the left, orders are
# scattered over three folders. On the right, they fit in a single one.
#
# The difference can be read in the names. With layers, we write `backbeat.pages.orders`: technique first. With modules, we
# write `backbeat.orders.pages`: **domain first**. The layers have not disappeared, they have moved inside each module.
#
# Three words to pin down:
#
# - **monolith**: everything ships together, as a single unit;
# - **module**: a domain or subdomain (Orders, Seating), holding one or more components;
# - **modular**: the modules have boundaries that are enforced. Without them, only folders remain.
#
# > **Intuition.** A shared house. With layers, we sort by type of object: all the books in the living room, all the clothes
# > in a common wardrobe. With modules, everyone has a room with their own books and clothes. It is still one house, with
# > one front door and one boiler.
#
# ## 2. Which sorting for which changes?
#
# Let us count the top-level folders to open for a change. Backbeat has 4 layers or 9 modules, depending on the sorting.
#
# - A **business** change ("add a cancellation reason") crosses the 4 layers. With modules, it touches a single one, or two
#   in one case out of five (an assumption).
# - A **technical** change ("switch display framework") touches 1 layer, but all 9 modules.
#
# So the result depends on the proportion of each.

# %%
share = np.linspace(0, 1, 201)
layered, modular = c11.folders_touched(share)
flip = share[np.argmax(modular < layered)]
fig, ax = plt.subplots(figsize=(8.4, 4.4))
ax.plot(share, layered, color=BLUE)
ax.plot(share, modular, color=GREEN)
ax.axvline(flip, color=INK2, lw=1, ls="--")
ax.text(0.25, 1.1, t("c11_fold_layer"), color=BLUE, fontsize=10)
ax.text(0.24, 7.6, t("c11_fold_module"), color=GREEN, fontsize=10)
ax.set_ylim(0, 9.5)
ax.set_xlabel(t("c11_fold_x"))
ax.set_ylabel(t("c11_fold_y"))
title(ax, t("c11_fold_title"), t("c11_fold_sub"))
fig.tight_layout()
plt.show()
print(t("c11_fold_print", w=fmt(flip, 0, pct=True)))

# %% [markdown]
# **Reading the figure.** Sorting by module does not always win. With these assumptions, it takes about three quarters of
# business changes for it to come out ahead. That is the case of most running businesses, not of a project that mostly
# consists in replacing the interface or the database over and over. In that case, the book recommends staying with layers.
#
# The model counts folders, not hours. It also forgets that one technical change can be prepared once and then applied nine
# times. Keep the shape in mind, not the number.
#
# ## 3. Two structures: one repository or packages
#
# This style can be built in two ways.

# %%
c11.draw_structures()

# %% [markdown]
# - **Monolithic structure**: one repository, one folder per module. Very simple to read, test and deliver.
# - **Modular structure**: each module is a self-contained **package** (a JAR in Java, a DLL in .NET, a Python package),
#   sometimes in its own repository. They are assembled at delivery time.
#
# In both cases, **a single unit is deployed**. What changes is how solid the walls are. Let us really check it: we write
# the files to disk, then a fresh Python interpreter imports a module. With the monolithic structure, all the code is
# visible. With the modular structure, only the **declared** dependencies are installed.

# %%
code = c11.clean_code()
cases = [("clean", "orders", code),
         ("undeclared", "seating", c11.with_import(code, "seating.rules", "orders.store")),
         ("private", "orders", c11.with_import(code, "orders.rules", "seating.store"))]
for case, module, sources in cases:
    for structure in ("monolithic", "modular"):
        out = c11.build(module, sources, structure)
        result = t("c11_build_ok") if out == "ok" else t("c11_build_ko", m=out)
        print(t("c11_build_row", what=t(f"c11_case_{case}"), structure=t(f"c11_{structure}"), result=result))

# %% [markdown]
# **Reading the output.** The second case shows the point of packages: Seating is not allowed to use Orders, and the code
# does not even run. With the monolithic structure, the same mistake goes unnoticed.
#
# The third case shows their limit, which is often forgotten. Orders is indeed allowed to use Seating, but it goes through a
# **private** file. A Python package does not hide its insides: the mistake passes in both structures. Some tools do lock
# this door (Java's module system, for example). Elsewhere, a check written by the team is needed: that is the subject of
# lecture 2.
#
# | | Monolithic structure | Modular structure |
# |---|---|---|
# | Setting up | immediate | one package, one version and one build per module |
# | Boundaries | rest on discipline or on a check | partly guaranteed by the build |
# | Temptation to reuse everything | strong | weaker |
# | Closely linked modules | comfortable | painful: shared packages, versions to reconcile ("DLL Hell", "JAR Hell") |
# | Choose if | few teams, modules that talk to each other | several teams, truly independent modules |
#
# ## 4. Making modules talk: peer to peer or mediator
#
# Ideally, modules would ignore each other. In practice, a purchase needs the seat map, the price, the payment and the
# tickets. There are two ways to do it.

# %%
c11.draw_communication()

# %% [markdown]
# - **Peer to peer**: a module calls the others directly. It is the simplest way, and a call within one program costs almost
#   nothing. This ease is also the danger: everyone ends up calling everyone.
# - **With a mediator**: a component receives the request and calls each module in turn. Modules no longer know one another.
#
# Here is a purchase run by the mediator (the price calculation and the confirmation e-mail are left out).

# %%
s = Sequence([t("customer"), t("c11_hub_line"), t("bb_seating"), t("bb_payments"), t("bb_tickets")],
             title=t("c11_seq_title"), subtitle=t("c11_seq_sub"), width=12,
             kinds=["neutral", "accent", "primary", "primary", "primary"])
s.call(0, 1, t("c11_seq_buy")).call(1, 2, t("c11_seq_hold")).reply(2, 1, t("c11_seq_ok"))
s.call(1, 3, t("c11_seq_pay")).reply(3, 1, t("c11_seq_paid"))
s.call(1, 4, t("c11_seq_issue")).reply(4, 1, t("c11_seq_done")).reply(1, 0, t("c11_seq_done"))
s.show()

# %% [markdown]
# Does the mediator remove coupling? Let us count, for each module, how many others it must know.

# %%
graph = c11.module_graph(code)
peer = {"mediator": 0, **{m: graph.out_degree(m) for m in graph}}
hub = {"mediator": len(graph), **{m: 0 for m in graph}}
fig, axes = plt.subplots(1, 2, figsize=(12, 4.6), sharex=True)
for ax, values, key in ((axes[0], peer, "peer"), (axes[1], hub, "mediator")):
    c11.bars(ax, values, color=[AMBER] + [GREEN] * len(graph))
    ax.set_xlabel(t("c11_coupling_x"))
    title(ax, t(f"c11_{key}"), t(f"c11_{key}_sub"))
fig.suptitle(t("c11_coupling_title"), x=0.01, ha="left", fontsize=13)
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** Peer to peer, there are 12 links, 5 of which start from Orders. With a mediator for everything,
# only 9 are left, and no module knows another. But all 9 start from the **same place**. The knowledge of "how a purchase
# unfolds" has not vanished: it has moved house.
#
# | | Peer to peer | Mediator |
# |---|---|---|
# | Reading a module's code | its neighbours must be known | it reads on its own |
# | Understanding a whole journey | follow the calls from module to module | **everything is in one place** |
# | Replacing a module | fix every caller | fix the mediator |
# | Main risk | the tangle of dependencies | a mediator that absorbs all the rules |
# | Choose if | few links, simple and stable | multi-step journeys, modules to keep independent |
#
# The two can be combined: a mediator for purchases, direct calls for a simple read of the catalogue. And one mediator per
# **journey** is better than a single mediator that knows everything. A third way exists, publishing events inside the
# program; modules react without being called. Chapter 15 develops this idea.
#
# ## 5. What about data?

# %%
c11.draw_data()

# %% [markdown]
# - **Shared schema**: the most common. Few calls between modules, since everyone reads what they want. That is precisely
#   the trap: two modules that read the same table are coupled, and no `import` shows it.
# - **One schema per module**: same server, but each module owns its tables and the others go through its door. There is
#   still a single database to back up. This is a very good compromise for this style.
# - **One database per module**: maximum independence. The transaction covering the whole purchase is lost, and so are
#   queries across domains. Justified if a module has very specific needs.
#
# > **Key takeaway.** A modular monolith is a single delivered block with folders sorted by domain, and boundaries that are
# > enforced. It wins when most changes come from the business. Separate packages prevent unplanned links, not private
# > accesses. A mediator does not remove coupling, it gathers it. And the boundary most often forgotten runs through the
# > middle of the tables.
#
# **Next:** [lecture 2, holding the boundaries and preparing what comes next](11_lecture_2_boundaries_and_evolution.ipynb).
