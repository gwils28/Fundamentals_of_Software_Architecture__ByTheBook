# %% [markdown]
# # Chapter 8 - Lecture 1: finding the logical components
#
# [Version française](../../fr/08_component_based_thinking/08_lecture_1_finding_components.ipynb)
#
# A developer sees classes. An architect sees **components**: larger blocks, each doing a job for the business.
# Before talking about microservices or databases, we need to know *what the system does* and *how that work is
# divided*. This lecture shows how to get a first map of the components, and which trap to avoid on the way.
#
# Outline:
# 1. What is a logical component?
# 2. Logical architecture and physical architecture
# 3. A process that loops
# 4. First approach: follow a workflow
# 5. Second approach: start from the actors
# 6. The entity trap
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 8. The text, figures,
# data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import matplotlib.pyplot as plt
from archkit import ch08_components as c8
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, suptitle, GREEN, BLUE, AMBER, RED, LIGHT
set_style()

# %% [markdown]
# ## 1. What is a logical component?
#
# **The problem.** Backbeat has hundreds of classes. Nobody can reason about hundreds of objects at once. We need a
# level between "the class" and "the whole system".
#
# **The intuition.** To describe a jazz club, you do not talk about its walls. You name its rooms and roles: the
# window, the box office, the usher, the back office. Each has a recognisable job.

# %%
d = Diagram(12, 4.9, title=t("c8_club_title"), subtitle=t("c8_club_sub"))
d.zone(2.7, 2.45, 4.4, 4.7, t("venue"), kind="accent")
d.zone(9.3, 2.45, 4.4, 4.7, "Backbeat", kind="primary")
for i, comp in enumerate(["browse_events", "take_payment", "hold_seats", "settle_venues"]):
    y = 3.85 - 1.02 * i
    a = d.box(2.7, y, t(f"c8_club_{i}"), w=3.7, h=0.7, kind="accent")
    b = d.box(9.3, y, t("c8_" + comp), w=3.7, h=0.7, kind="primary")
    d.arrow(a, b, style="<|-|>", ls=":")
d.show()

# %% [markdown]
# **The definition.** A **logical component** is a block of the system that performs a function for the business. In
# practice it is a set of classes or files kept in the same folder (or namespace). The path of the folder gives the
# domain, then the component: `sales/hold_seats` reads "in the Sales domain, the component that holds seats".
#
# This convention has a very useful consequence: **the components of a system can be read in its source tree**.

# %%
components, orphans = c8.components_from_paths(c8.SOURCE_TREE)
d = Diagram(12, 6.4, title=t("c8_tree_title"), subtitle=t("c8_tree_sub"))
root = d.box(1.2, 3.2, "backbeat/", w=1.8, mono=True, kind="neutral")
domains = {"catalogue": 5.3, "sales": 3.2, "access": 0.95}
boxes = {k: d.box(4.2, y, k + "/", w=2.2, mono=True, kind="blue") for k, y in domains.items()}
for box in boxes.values():
    d.arrow(root, box, src="right", dst="left")
for i, folder in enumerate(components):
    domain, leaf = folder.split("/")[1:]
    leaf_box = d.box(8.3, 5.75 - 0.86 * i, leaf + "/", w=3.0, h=0.62, mono=True, kind="primary")
    d.arrow(boxes[domain], leaf_box, src="right", dst="left")
bad = d.box(4.2, 2.1, orphans[0].split("/")[-1], w=2.2, h=0.6, mono=True, kind="danger")
d.arrow(boxes["sales"], bad, color=RED)
d.text(1.45, 2.1, t("c8_orphan"), color=RED, fontsize=8.5)
d.show()
for folder, files in components.items():
    print(t("c8_comp_line", folder=folder, n=len(files)))
print(t("c8_orphan_line", file=orphans[0]))

# %% [markdown]
# **Reading.** A function of a few lines (`components_from_paths`) finds the seven components. It also reports an
# **orphan**: `discounts.py`, dropped in the Sales domain, outside any component. Files like this grow silently,
# because nobody is responsible for them. Chapter 6 turns this kind of check into an automated test.
#
# > **Key takeaway.** A component is neither a class nor a server. It is a folder of code that has a job, and a name
# > that states the job.
#
# ## 2. Logical architecture and physical architecture
#
# Two questions are often mixed up:
#
# - **what does the system do, and how do its parts talk to each other?** That is the **logical** architecture;
# - **where does it run?** Services, databases, interfaces, protocols: that is the **physical** architecture.

# %%
d = Diagram(12, 4.6, title=t("c8_logical_title"), subtitle=t("c8_logical_sub"))
who, hall = d.person(0.7, 3.7, t("customer")), d.person(0.7, 1.2, t("venue"))
pos = {"browse_events": (3.0, 3.8), "place_order": (6.0, 3.8), "issue_tickets": (9.9, 3.8), "hold_seats": (6.0, 2.4),
       "take_payment": (9.9, 2.4), "publish_event": (3.0, 1.0), "settle_venues": (9.9, 1.0)}
b = {k: d.box(*xy, t("c8_" + k), w=2.4, kind="primary") for k, xy in pos.items()}
d.arrow(who, b["browse_events"])
d.arrow(hall, b["publish_event"])
for a, z in [("browse_events", "place_order"), ("place_order", "take_payment"), ("place_order", "hold_seats"),
             ("place_order", "issue_tickets"), ("publish_event", "browse_events"), ("settle_venues", "take_payment")]:
    d.arrow(b[a], b[z])
d.show()

# %% [markdown]
# Nothing here says whether Backbeat is one application or twenty services. This is on purpose: the same map can be
# built in several ways.

# %%
fig, axes = plt.subplots(1, 2, figsize=(13, 5.9))
d = Diagram(7, 5.6, title=t("c8_phys_mono"), ax=axes[0])
site = d.box(3.5, 5.1, t("c8_web"), w=2.0, h=0.6, kind="neutral")
zone = d.zone(3.5, 2.95, 6.6, 2.9, t("c8_deploy"), kind="primary")
names = ["browse_events", "publish_event", "hold_seats", "place_order", "take_payment", "issue_tickets"]
for i, k in enumerate(names):
    d.box(1.4 + 2.1 * (i % 3), 3.35 - 1.1 * (i // 3), t("c8_" + k).replace(" ", "\n", 1), w=1.9, h=0.8, kind="primary", fontsize=9)
base = d.db(3.5, 0.6, t("database"), w=2.4)
d.arrow(site, zone)
d.arrow(zone, base)
d.check()
d = Diagram(7, 5.6, title=t("c8_phys_serv"), ax=axes[1])
site = d.box(3.5, 5.1, t("c8_web"), w=2.0, h=0.6, kind="neutral")
groups = [("c8_svc_venues", names[:2]), ("c8_svc_sales", names[2:5]), ("c8_svc_access", names[5:])]
for i, (svc, comps) in enumerate(groups):
    x = 1.2 + 2.3 * i
    zone = d.zone(x, 2.8, 2.1, 3.3, t(svc), kind=("accent", "primary", "blue")[i])
    for j, k in enumerate(comps):
        d.box(x, 3.62 - 0.95 * j, t("c8_" + k).replace(" ", "\n", 1), w=1.8, h=0.68, kind=("accent", "primary", "blue")[i], fontsize=9)
    d.arrow(site, zone, src="bottom", dst="top")
    d.arrow(zone, d.db(x, 0.48, "", w=1.2, h=0.9))
d.check()
suptitle(fig, t("c8_physical_title"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** The six components are the same. On the left, a call between two components is a function call; on the
# right, it sometimes crosses the network. This choice has huge consequences (chapter 9), but it does not change the
# work to be done.
#
# | | Logical architecture | Physical architecture |
# |---|---|---|
# | Question | what, and who talks to whom | where, and with which technique |
# | Shows | components, actors, exchanges | services, databases, interfaces, protocols |
# | Can be checked in | the folders of the code | the deployments |
# | Changes when | the business changes | the load, the teams or the costs change |
# | If you skip it | you deploy services without knowing what they contain | the system stays on paper |
#
# Going straight to the physical diagram is tempting: it looks concrete. But it hides information. If payment is
# scattered over three services, no box shows it. The logical map does.
#
# **Advantage** of starting with the logical view: you compare several divisions in minutes, before any commitment.
# **Drawback**: the map says nothing about performance or cost, and it goes stale if nobody compares it with the code.
# **Alternative** for a very small tool: a single page of code needs no map.
#
# ## 3. A process that loops
#
# Nobody finds the right components at the first attempt. The start of a project is when you know the least: the
# worst moment to look for perfection. It is better to begin with a guess and correct it.

# %%
d = Diagram(12, 4.6, title=t("c8_loop_title"), subtitle=t("c8_loop_sub"))
places = [(1.5, 3.8), (6.0, 3.8), (10.4, 3.8), (8.6, 0.8), (3.4, 0.8)]
steps = [d.box(x, y, t(f"c8_loop_{i}"), w=2.7, h=1.0, kind="accent" if i == 4 else "primary")
         for i, (x, y) in enumerate(places)]
for a, z in zip(steps, steps[1:]):
    d.arrow(a, z)
d.arrow(steps[4], steps[1], src="top", dst="bottom")
d.text(6.6, 2.25, t("c8_loop_mid"), fontstyle="italic")
d.show()

# %% [markdown]
# Steps 1 and 2 are the subject of this lecture and of the start of the next one. Steps 3 to 5 are in
# [lecture 2](08_lecture_2_refining_and_coupling.ipynb). The loop does not stop at the first release: when Backbeat
# adds ticket resale, we will go through it again.
#
# At the beginning, a component is an **empty bucket**: a label, no content. We still have to find the labels. Two
# approaches work well.
#
# ## 4. First approach: follow a workflow
#
# Walk through the main journey of a user, without the errors, and attach a component to each step.

# %%
d = Diagram(13, 3.6, title=t("c8_wf_title"), subtitle=t("c8_wf_sub"), scale=0.92)
previous = None
for i, (story, comp) in enumerate(c8.WORKFLOW):
    x = 0.85 + 1.61 * i
    step = d.box(x, 2.75, t("c8_s_" + story), w=1.35, h=0.9, kind="neutral", fontsize=9)
    comp_box = d.box(x, 0.8, t("c8_" + comp).replace(" ", "\n", 1), w=1.45, h=0.95, kind="primary", fontsize=9)
    d.arrow(step, comp_box, ls=":")
    if previous:
        d.arrow(previous, step)
    previous = step
d.show()

# %% [markdown]
# Eight steps, eight components. This is not a rule: if two steps send an e-mail, they share the same component.
#
# **Strength**: the approach is natural when the business is a sequence (buying, processing a file, delivering a
# parcel). **Weakness**: it only sees what lies on the path.
#
# ## 5. Second approach: start from the actors
#
# List those who act on the system, then their main actions. The **system itself** is an actor: nobody asks for an
# unpaid seat to be released after ten minutes, and yet it has to be done.

# %%
d = Diagram(14.4, 6.6, title=t("c8_aa_title"), subtitle=t("c8_aa_sub"), scale=0.85)
kinds = {"customer": "primary", "venue": "accent", "staff": "blue", "system": "plum"}
for i, actor in enumerate(c8.ACTORS):
    comps = dict.fromkeys(c8.STORIES[s].component for s in c8.allocate("actor")[actor])
    y = 5.8 - 1.65 * i
    who = d.person(0.8, y, t("c8_a_" + actor), kind=kinds[actor])
    act = d.box(3.75, y, t("c8_act_" + actor), w=4.0, h=0.95, kind="neutral", fontsize=9)
    d.arrow(who, act)
    for j, comp in enumerate(comps):
        box = d.box(6.95 + 1.36 * j, y, t("c8_" + comp).replace(" ", "\n", 1), w=1.26, h=0.85, kind=kinds[actor], fontsize=8.5)
        if j == 0:
            d.arrow(act, box, ls=":")
d.show()

# %% [markdown]
# The components of a line follow from the actions of the actor. Some of them appear twice. "Take payment" serves the customer who pays *and* the staff who refund. This is
# valuable information: the component will have **two reasons to change**. We come back to it in lecture 2.
#
# Let us compare the two approaches on the twenty user stories of Backbeat (a **user story** is a short request,
# written from the point of view of the person who needs it).

# %%
by_workflow = {comp for _, comp in c8.WORKFLOW}
fig, ax = plt.subplots(figsize=(11, 2.9))
for row, (key, known) in enumerate([("c8_cov_aa", set(c8.COMPONENTS)), ("c8_cov_wf", by_workflow)]):
    for col, comp in enumerate(c8.COMPONENTS):
        ok = comp in known
        ax.scatter(col, row, s=330, color=(BLUE if row == 0 else GREEN) if ok else LIGHT, zorder=3)
ax.set_xticks(range(len(c8.COMPONENTS)), [t("c8_" + c).replace(" ", "\n", 1) for c in c8.COMPONENTS], fontsize=8)
ax.set_yticks([0, 1], [t("c8_cov_aa"), t("c8_cov_wf")], fontsize=10)
ax.set_ylim(-0.6, 1.6)
ax.grid(False)
ax.spines[:].set_visible(False)
ax.tick_params(length=0)
title(ax, t("c8_cov_title"), t("c8_cov_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** The customer journey finds 8 components out of 11. Publishing concerts, settling venues and reporting
# sales are missing: nobody meets them while buying a ticket. Do not conclude too much: we modelled **only one**
# workflow. With those of the venue and of the accountants, the workflow approach would have found everything.
#
# | | Workflow | Actor/action |
# |---|---|---|
# | Starting point | a sequence of steps | a list of people and automatic tasks |
# | Suits | one dominant type of user, a business that is a process | several different roles |
# | Produces | few components, in execution order | more components, without order |
# | Risk | forgetting the backstage | creating too many tiny components |
# | In practice | start with it to understand the business | then use it to fill the gaps |
#
# **An alternative**: *event storming*, introduced by Alberto Brandolini. Business people and developers stick the
# important events on a wall ("ticket sold", "concert cancelled"), then look for the groups that form. The workshop
# takes longer, but it is very effective when the business is complex and poorly known.
#
# ## 6. The entity trap
#
# A third approach comes to everybody's mind. What are the important nouns? Event, order, ticket, customer, venue. So
# let us create a "manager" for each! It is quick, neat, symmetrical... and it is the antipattern that Richards and
# Ford call the **Entity Trap**.
#
# Let us distribute the same twenty stories in two ways: by the data they talk about, then by the action.

# %%
colors = {1: GREEN, 2: AMBER, 3: RED}
fig, axes = plt.subplots(1, 2, figsize=(12, 4.9))
for ax, attr, prefix, name in [(axes[0], "entity", "c8_e_", "c8_trap_left"), (axes[1], "component", "c8_", "c8_trap_right")]:
    c8.bars_of_stories(ax, c8.allocate(attr), prefix, colors.get)
    title(ax, t(name), t("c8_trap_sub"))
handles = [plt.Rectangle((0, 0), 1, 1, color=colors[k]) for k in (1, 2, 3)]
axes[1].legend(handles, [t(f"c8_trap_{k}") for k in (1, 2, 3)], loc="lower right")
fig.tight_layout()
plt.show()
same = [fmt(c8.collision_probability(c8.allocate(a)), 1, pct=True) for a in ("entity", "component")]
print(t("c8_trap_print", a=same[0], b=same[1]))

# %% [markdown]
# **Reading.** On the left, the "Order Manager" collects half of the stories, for three different actors. On the
# right, no component has more than three stories. Pick two changes at random: they land in the same component 31.5%
# of the time on the left, 10% on the right. And two developers working in the same component get in each other's way:
# merge conflicts, shared tests, releases to coordinate.
#
# The distribution is ours and is open to discussion. But the mechanism is general: in a ticketing business, almost
# everything has something to do with an order.

# %%
d = Diagram(12, 5.8, title=t("c8_bag_title"), subtitle=t("c8_bag_sub"))
center = d.box(2.0, 2.8, t("c8_bag_center"), w=2.9, h=1.6, kind="danger", bold=True)
inside = {}
for s in c8.allocate("entity")["order"]:
    inside.setdefault(c8.STORIES[s].component, []).append(s)
for i, (comp, stories) in enumerate(inside.items()):
    y = 5.25 - 0.97 * i
    box = d.box(7.6, y, t("c8_" + comp), w=3.2, h=0.62, kind="primary")
    d.arrow(center, box, src="right", dst="left", ls=":")
    for j in range(len(stories)):
        d.box(9.8 + 0.7 * j, y, "", w=0.5, h=0.5, kind="accent")
d.show()

# %% [markdown]
# Why is it a trap?
#
# 1. **The name says nothing.** What does an order manager do? "It manages orders." Compare with "Hold seats".
# 2. **It attracts everything.** Since its name excludes nothing, every new request finds a home there.
# 3. **It becomes too big** to be tested, understood and deployed with confidence.
#
# **Warning sign**: a vague suffix such as *Manager*, *Handler*, *Controller*, *Processor* or *Engine*. It proves
# nothing, but it deserves a question: "which verb would I put instead?"
#
# **So when are entities fine?** If the software only creates, reads, updates and deletes records, dividing by entity
# is honest. But then you do not really need an architecture: an administration framework or a no-code tool will do.
#
# **Perspective.** Entities do not vanish: they live *inside* the components. Domain-driven design (DDD) goes further
# and accepts that "order" means something different for sales and for accounting. Chapter 7 introduced this idea as
# the bounded context.
#
# > **Key takeaway.** A logical component is a folder of code that performs a business function. Find the first ones
# > by following a workflow or by listing actors and actions. Name them with a **verb**, not with a piece of data. The
# > first map is wrong, and that is normal: it is there to get started.
#
# **Next:** [lecture 2, refining components and controlling their coupling](08_lecture_2_refining_and_coupling.ipynb).
