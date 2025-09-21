# %% [markdown]
# # Chapter 8 - Exercises
#
# [Version française](../../fr/08_component_based_thinking/08_exercises.ipynb)
#
# Part A answers the discussion questions the book asks for this chapter (rephrased here). Part B offers original
# exercises, which follow the plan **problem, reminders, solution, check, key takeaway**. Try on your own first, then
# read on.
#
# | Exercise | Topic | Notion |
# |---|---|---|
# | A1 to A6 | Questions from the book | components, partitioning, entity trap |
# | B1 | Finding the components of an auction house | actor/action, characteristics |
# | B2 | Fixing component names | entity trap |
# | B3 | Unloading a component that knows everything | Law of Demeter |
# | B4 | Making the code history talk | hidden coupling |
# | B5 | Welcoming a new request | restructuring |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import networkx as nx
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch08_components as c8
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, GREEN, RED
set_style()

# %% [markdown]
# ## Part A - Questions from the book
#
# **A1. A component is a block that does something in the application. In what form do we find it in the code?**
#
# As a **folder** or a **namespace** (a package), which groups the classes and files performing the same function.
# Intermediate folders represent the domains, leaf folders the components: `sales/hold_seats`. Practical consequence:
# if two functions live in the same folder, the architect may draw two boxes, but the code only contains one.
#
# **A2. What is the difference between technical partitioning and domain partitioning? One example of each.**
#
# The question is what you read **at the first level** of the folders.
#
# - *Technical*: files are sorted by type of code. `presentation/`, `business/`, `persistence/`. Example: the layered
#   architecture.
# - *Domain*: files are sorted by business activity. `catalogue/`, `sales/`, `access/`. Example: the modular monolith.
#
# [Chapter 9](../09_style_foundations/README.md) compares the two with a simulation.
#
# **A3. What is the advantage of domain partitioning?**
#
# It follows the shape of the most frequent **changes**. A business request ("add a student price") usually touches a
# single domain, hence a single folder and a single team. It also makes autonomous teams easier and, when the day
# comes, the extraction of a domain into a service.
#
# **A4. When should you prefer technical partitioning?**
#
# - when changes are mostly **technical**: redoing the whole interface, replacing the database;
# - when teams are organised by speciality and will stay that way;
# - when the application is small and simplicity matters more than anything else;
# - when every screen follows the same mechanics, without real business logic.
#
# **A5. What is the Entity Trap, and why should we avoid it?**
#
# It is the habit of creating one component per entity: customer manager, order manager... Three flaws: the name does
# not say what the component does; it attracts everything remotely related to the entity; it becomes too big to be
# tested and deployed with confidence. In the lecture, Backbeat's order manager received 10 stories out of 20.
#
# **A6. When should you prefer the workflow approach to the actor/action approach?**
#
# When **one type of user dominates** and their activity is a **sequence** of steps: buying, filing a claim, processing
# an application. The actor/action approach wins when several roles do very different things. In practice, one often
# starts with the workflow, then adds the forgotten actors, including the system itself.

# %% [markdown]
# ## Part B - Original exercises
#
# ### Exercise B1 - The components of an auction house
#
# **Problem.** *Going, Going, Gone* is one of the case studies of the book: an auction house wants to open its sales to
# thousands of internet users, who bid at the same time as the room. Bidders watch the auction live and offer a price.
# The auctioneer enters the bids of the room and closes the sale. The system takes the payment.
#
# a) Propose a first map with the actor/action approach.
# b) A colleague suggests a single "Enter a bid" component, since the data is the same for everybody. What do you
# answer?
#
# **Reminders.** The system is an actor. The same function can have different needs (lecture 2, part 4).

# %%
d = Diagram(13, 6.6, title=t("c8_x_ggg_title"), subtitle=t("c8_x_ggg_sub"), scale=0.92)
bidder, host = d.person(0.9, 4.9, t("c8_x_bidder")), d.person(0.9, 1.4, t("c8_x_auctioneer"))
watch = d.box(4.2, 5.6, t("c8_x_watch"), w=2.9, h=1.0, kind="primary")
online = d.box(4.2, 4.1, t("c8_x_online"), w=2.9, h=0.9, kind="primary")
room = d.box(4.2, 2.1, t("c8_x_room"), w=2.9, h=0.9, kind="accent")
run = d.box(4.2, 0.6, t("c8_x_run"), w=2.9, h=0.9, kind="accent")
rank = d.box(8.4, 4.1, t("c8_x_rank"), w=2.3, h=1.0, kind="blue")
charge = d.box(11.6, 4.1, t("c8_x_charge"), w=2.0, h=1.0, kind="plum")
for a, z in [(bidder, watch), (bidder, online), (host, room), (host, run), (online, rank)]:
    d.arrow(a, z, src="right", dst="left")
d.arrow(room, rank, src="right", dst="bottom")
d.arrow(rank, watch, src="top", dst="right")
d.arrow(rank, charge)
d.arrow(run, charge, src="right", dst="bottom")
d.note(4.2, 3.1, t("c8_x_split"))
d.show()

# %% [markdown]
# **Solution.**
#
# a) Six components. The bidder *follows the auction* and *bids online*. The auctioneer *enters a bid from the room* and
# *opens and closes a lot*. The system *ranks the bids* (it keeps the order of arrival, which is authoritative) and
# *charges the winner*.
#
# b) The remark is right from a functional point of view. But the needs are opposite. Thousands of internet users bid
# within the same second: we need **elasticity**, and if one of them is disconnected, the sale goes on. The auctioneer
# is alone: the load is nil, but if the desk goes down, **the whole sale stops**; it needs **availability**. Hence two
# components, and a third one that brings both streams together and decides the order.
#
# **Check.** The book reaches a similar division, with other names and a slightly different allocation. There is no
# single answer key. A good question to test yours: "can I state the job of each component in one sentence without
# *and*?" Here, *open and close* contains an "and": should we split it? No, because both gestures belong to the same
# life cycle. The test raises an alert, it does not decide.
#
# > **Key takeaway.** Divide by function first; then the characteristics may separate what the function had joined.
#
# ### Exercise B2 - Fixing names
#
# **Problem.** A new team proposes these components: `TicketManager`, `RefundOrder`, `VenueHandler`, `SeatService`,
# `PrintTicket`, `CommonUtils`. Write a check that reports doubtful names, then suggest better ones.
#
# **Reminders.** A good name contains an action verb. Some suffixes betray a hollow name.

# %%
names = ["TicketManager", "RefundOrder", "VenueHandler", "SeatService", "PrintTicket", "CommonUtils"]
print(t("c8_x_vague", names=", ".join(c8.vague_names(names))))

# %% [markdown]
# **Solution.** Four names out of six are reported. They cannot be fixed without asking "what does it really do?":
#
# | Proposed name | Question to ask | Possible names |
# |---|---|---|
# | `TicketManager` | issue, resend, check? | `IssueTickets`, `CheckEntry` |
# | `VenueHandler` | publish a concert? pay the venue? | `PublishEvent`, `SettleVenues` |
# | `SeatService` | hold seats or draw the map? | `HoldSeats`, `DrawSeatMap` |
# | `CommonUtils` | common to whom? | to be spread out, or a true technical library |
#
# **Check.** `RefundOrder` and `PrintTicket` pass, and their names state their job. But the check is naive: `OrderStuff`
# would pass too. It starts a conversation during a code review, it does not replace it.
#
# > **Key takeaway.** Renaming is not cosmetic. If you cannot find a verb, the component is hiding several of them.
#
# ### Exercise B3 - Unloading a component
#
# **Problem.** When a ticket is sold, *Issue tickets* directly calls: *Notify customer*, *Report sales*, *Loyalty* and
# *Waiting list*. *Report sales* also calls *Settle venues*. Compare three solutions: (1) the current one; (2) *Notify
# customer* takes care of loyalty, *Report sales* of the waiting list; (3) a "ticket sold" event to which everyone
# subscribes. Compute the largest $C_E$, the total number of links and the length of the longest chain.
#
# **Reminders.** $C_E$ is the number of outgoing arrows. A subscription is a dependency too: the subscriber knows the
# event, so the arrow goes from the subscriber **to** the event (the message itself travels the other way).

# %%
start, a, b, c, w, v = "issue_tickets", "notify", "report_sales", "x_loyalty", "x_waitlist", "settle_venues"
designs = {
    "c8_x_before": [(start, a), (start, b), (start, c), (start, w), (b, v)],
    "c8_x_after": [(start, a), (start, b), (a, c), (b, w), (b, v)],
    "c8_x_events": [(start, "x_publish")] + [(x, "x_publish") for x in (a, b, c, w)] + [(b, v)],
}
layouts = [{start: (1.1, 2.5), a: (3.7, 4.3), b: (3.7, 3.1), c: (3.7, 1.9), w: (3.7, 0.7), v: (6.2, 3.1)},
           {start: (1.1, 2.5), a: (3.7, 3.7), b: (3.7, 1.3), c: (6.2, 3.7), w: (6.2, 1.9), v: (6.2, 0.7)},
           {start: (1.1, 2.5), "x_publish": (3.7, 2.5), a: (6.2, 4.3), c: (6.2, 3.1), w: (6.2, 1.9), b: (6.2, 0.7),
            v: (3.7, 0.7)}]
fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.4))
for ax, (name, links), pos in zip(axes, designs.items(), layouts):
    d = Diagram(7.3, 5, title=t(name).capitalize(), ax=ax)
    boxes = {k: d.box(*xy, t("c8_" + k).replace(" ", "\n", 1), w=1.95, h=0.85, fontsize=9.5,
                      kind={start: "blue", "x_publish": "accent"}.get(k, "primary")) for k, xy in pos.items()}
    for x, z in links:
        out, into = ("right", "left") if pos[z][0] > pos[x][0] else ("left", "right")
        d.arrow(boxes[x], boxes[z], ls="--" if "x_publish" in (x, z) else "-", src=out, dst=into)
    d.check()
    g = nx.DiGraph(links)
    print(t("c8_x_total", case=t(name), m=max(deg for _, deg in g.out_degree), total=g.number_of_edges(),
            path=nx.dag_longest_path_length(g)))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** (1) Largest $C_E$ 4, 5 links, chain of 2. (2) Largest $C_E$ 2, still 5 links. (3) Largest $C_E$ 2, 6
# links: the event joins the graph.
#
# Solution (2) has the best figures, and yet it is **the worst**: why should *Notify customer* know anything about
# loyalty? We moved the knowledge to a component that has no reason to hold it. The Law of Demeter asks us to give each
# piece of knowledge to **the one it concerns**, not to the first neighbour available.
#
# Solution (3) suits this case well: the four follow-ups are independent. Its price: *Issue tickets* no longer knows
# whether the follow-ups happened, and the workflow can no longer be read in one place.
#
# **Check.** Add a fifth interested party. In (1), *Issue tickets* must be changed. In (3), it need not be: this is the
# real gain, and none of the three figures shows it.
#
# > **Key takeaway.** A coupling metric describes a structure, not its relevance. Read the graph *and* the names.
#
# ### Exercise B4 - Making the history talk
#
# **Problem.** You have the last 400 commits of Backbeat: for each one, the list of components touched (simulated data).
# Find pairs of components that change together **without** any call between them.
#
# **Reminders.** For a pair, divide the number of commits touching both by the number of commits of the less changed of
# the two. At 100%, one never changes without the other.

# %%
commits, static = c8.commit_history(np.random.default_rng(4))
scores = sorted(c8.change_coupling(commits).items(), key=lambda kv: kv[1])
fig, ax = plt.subplots(figsize=(10, 3.8))
names = [" + ".join(sorted(t("c8_" + c) for c in pair)) for pair, _ in scores]
bars = ax.barh(names, [100 * v for _, v in scores], color=[GREEN if p in static else RED for p, _ in scores], height=0.65)
for bar, (_, v) in zip(bars, scores):
    ax.text(bar.get_width() + 0.8, bar.get_y() + bar.get_height() / 2, fmt(v, 0, pct=True), va="center", fontsize=9)
ax.grid(axis="y", visible=False)
ax.set_xlabel("%")
ax.set_xlim(0, 55)
ax.legend([plt.Rectangle((0, 0), 1, 1, color=k) for k in (GREEN, RED)], [t("c8_x_hist_static"), t("c8_x_hist_hidden")],
          loc="lower right")
title(ax, t("c8_x_hist_title"), t("c8_x_hist_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** *Hold seats* and *Take payment* change together in 43% of the cases, although no call links them. This
# is the temporal coupling of the lecture: the length of the hold is written in both places. Possible remedies: make it
# a single setting, or let *Take payment* ask "is this hold still valid?", which makes the link visible in the code.
#
# **Check.** The hidden rule was planted on purpose in the simulated data, and the method finds it. On a real
# repository it also gives false positives: a global renaming touches everybody. Adam Tornhill popularised this kind of
# analysis in "Your Code as a Crime Scene".
#
# > **Key takeaway.** The code shows who calls whom. The history shows who **changes** with whom. You need both.
#
# ### Exercise B5 - Welcoming a new request
#
# **Problem.** Backbeat wants to let a customer **resell** a ticket to another one, at the purchase price. Which
# components should be created, changed or left alone? Go through the five steps of the loop.
#
# **Reminders.** Propose, assign the stories, review the responsibilities, check against the characteristics,
# restructure.

# %% [markdown]
# **Solution.** One possible answer:
#
# 1. **Propose.** Workflow: put on sale, find a buyer, pay, cancel the old ticket, issue a new one, refund the seller.
#    An empty bucket appears: *Resell ticket*.
# 2. **Assign.** "Put my ticket on sale": new component. "Pay": *Take payment*, unchanged. "Cancel and reissue": *Issue
#    tickets*, which did not know how to cancel. "Refund": *Take payment* already does it.
# 3. **Review.** Temptation: let *Issue tickets* drive everything. Its sentence would become "issues tickets *and*
#    organises their resale". No: *Resell ticket* conducts the workflow, *Issue tickets* obeys.
# 4. **Check.** Security becomes central: at no moment may two valid tickets exist for the same seat. Cancelling and
#    reissuing form a strong temporal coupling: a single transaction, in a single component.
# 5. **Restructure.** *Check entry* must learn that a ticket can be cancelled. If it works offline with a list
#    downloaded in the morning, a ticket resold at noon is a problem: the request revealed a hidden assumption.
#
# **Check.** Did you find step 5? It is the most useful one: a new feature is rarely expensive where you add it, but
# where it contradicts an assumption.
#
# > **Key takeaway.** The loop is as useful to evolve a system as to create one. It quickly shows where the hidden work
# > lies.
#
# **Back to the lectures:** [finding](08_lecture_1_finding_components.ipynb), [refining](08_lecture_2_refining_and_coupling.ipynb).
