# %% [markdown]
# # Chapter 5 - Exercises
#
# [Version française](../../fr/05_identifying_characteristics/05_exercises.ipynb)
#
# Part A answers the discussion questions the book asks for this chapter (rephrased here). Part B starts with the kata
# of the book, then offers original exercises on Backbeat, following the plan **problem, reminders, solution, check, key
# takeaway**. Try on your own first, then read on.
#
# | Exercise | Topic | Notion |
# |---|---|---|
# | A1 to A5 | Questions from the book | short list, sources, deadlines, elasticity, composites |
# | B1 | Silicon Sandwiches kata | explicit, implicit, architecture or design |
# | B2 | A peak that is not one | order of magnitude |
# | B3 | When should the machines be ordered? | elasticity |
# | B4 | "Entry must be smooth" | composite, measure |
# | B5 | Which row do we sacrifice? | tensions |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch05_identifying as c5
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, INK2
from archkit.sim import mmc_wait
set_style()

# %% [markdown]
# ## Part A - Questions from the book
#
# **A1. Why limit the number of characteristics an architecture must support?**
#
# Because each one complicates the design, and because they act on each other. The number of pairs to settle grows like
# the square of the list: 3 pairs for 3 characteristics, 21 for 7, 55 for 11. An architecture that aims at everything
# becomes complicated before it has even dealt with the business, and excels nowhere.
#
# **A2. True or false: do most characteristics come from business needs and user stories?**
#
# **Mostly true**, with one precision. They come above all from listening to the business and from the requirements, but
# rarely under their own name: they must be *translated*. And a large share is written nowhere: availability, security
# or integrity are implicit, and come from domain knowledge. An architect who only read user stories would miss those.
#
# **A3. A manager says that what matters most is shipping features and fixes very quickly. Which characteristics
# follow?**
#
# **Agility**, which is composite, so in reality: **deployability** (release often, without ceremony), **testability**
# (know quickly whether something broke) and **modularity** (change one place without touching the others). Performance is
# not one of them: "quickly" refers to the team here, not to the screen.
#
# **A4. What is the difference between scalability and elasticity?**
#
# **Scalability** is the ability to serve a large number of users without serious degradation. **Elasticity** is the
# ability to absorb a burst. A system can have the first without the second: in lecture 2, the same group of machines
# loses nothing if the load rises in 2 hours, and loses about 8% (over 20 minutes) if it rises in 1 minute.
#
# **A5. What is a composite characteristic? An example?**
#
# A quality with no measure of its own, made of several measurable characteristics. Agility is one (see A3). The
# **reliability perceived** by a customer is another: availability, integrity (my seat is really mine), recovery after a
# failure. It is never optimised directly: we act on its parts.

# %% [markdown]
# ## Part B - Exercises
#
# ### Exercise B1 - The Silicon Sandwiches kata
#
# An **architecture kata** is a training exercise invented by Ted Neward: a problem described in business terms, a time
# limit, a comparison between teams. This one comes from the book; we sum up the problem in our own words.
#
# **Problem.** A national chain of sandwich shops wants to add online ordering to its telephone orders. It expects
# thousands of users, perhaps millions one day. People order, then collect on site (time and directions provided, with
# traffic) or have it delivered. The service must work on mobile phones, offer national *and* local promotions, accept
# payment online, at the counter or on delivery. The shops are franchises, the parent company is aiming abroad, and it
# wants to employ low-skilled staff.
#
# Which characteristics are explicit? Implicit? Which ones deserve an architectural structure? Which one would you give
# up first?
#
# **Reminders.** Three criteria: a quality rather than a behaviour, an influence on the structure, critical importance.

# %%
rows = [("scalability", 0), ("elasticity", 1), ("availability", 1), ("customizability", 2), ("security", 3)]
d = Diagram(12.5, 6.4, title=t("c5_x_ss_title"), subtitle=t("c5_x_ss_sub"))
for i, (name, verdict) in enumerate(rows):
    y = 5.75 - 1.25 * i
    kind = "primary" if verdict < 2 else "blue"
    clue = d.box(2.1, y, t(f"c5_x_ss_c{i}"), w=3.8, h=0.95)
    char = d.box(6.3, y, c5.cname(name), w=2.9, h=0.8, kind=kind, bold=True)
    d.arrow(clue, char)
    d.arrow(char, d.box(10.5, y, t(f"c5_x_ss_v{verdict}"), w=3.6, h=0.95, kind=kind))
d.show()

# %% [markdown]
# **Solution.** There is no single answer; here is a defensible line of reasoning, close to that of the book.
#
# *Explicit*
# - **Scalability**: the number of users points to it without using the word.
# - **Performance**: fast pages on mobile, especially at rush hour. It only becomes a number together with a load: "under
#   2 seconds *for so many simultaneous orders*".
# - **Customizability**: promotions, recipes, directions vary from shop to shop.
#
# *Implicit*
# - **Elasticity**: nobody writes it, but sandwiches are eaten at noon.
# - **Availability**: a site that is down at 12:15 is useless.
# - **Security**: necessary, but if the card is handed to a provider, design is enough.
#
# *What is not an architecture characteristic here*
# - collection or delivery, dispatching the driver: behaviour;
# - low-skilled staff: a matter of usability;
# - going abroad: mostly translation and interface;
# - the traffic service: an integration point. The trap would be to **depend** on it: if it is down, we show the
#   directions without traffic, we do not close the shop.
#
# *To give up first*: **customizability** as an *architecture* element. We keep it, but in the code (template method). If
# franchises really diverge, a microkernel architecture becomes attractive again
# ([chapter 13](../13_microkernel/README.md)). The other candidate is performance: we will not aim for slowness, we will
# simply refuse to sacrifice availability to it.
#
# **Check.** For each row kept, say what would happen without it. If the answer is "nothing serious", it did not belong
# there.
#
# > **Key takeaway.** A large part of the statement leads to no characteristic at all. Knowing how to discard matters as
# > much as knowing how to find.
#
# ### Exercise B2 - A peak that is not one
#
# **Problem.** A partner festival recruits 2,400 volunteers through a form open for 5 days. Experience shows that 40% of
# people register in the last hour. A colleague is alarmed: "we need an elastic system!" Is he right?
#
# **Reminders.** Compute the average rate, then that of the last hour, and compare the latter with the capacity of
# **one** machine from lecture 2 (50 requests per second).

# %%
mean_rate = 2400 / (5 * 24 * 3600)
last_hour = 0.4 * 2400 / 3600
print(t("c5_x_need", a=fmt(mean_rate, 4), b=fmt(last_hour, 2), k=fmt(last_hour / mean_rate, 0)))

# %% [markdown]
# **Solution.** The peak is 48 times higher than the average: the colleague spotted the **behaviour** correctly. But 0.27
# registrations per second, even at twenty requests per registration, is barely 5 requests per second: a single machine
# of 50 is more than enough. No elasticity is needed.
#
# **Check.** Do the calculation again with 240,000 volunteers: 27 registrations per second, more than 500 requests. Then
# the colleague would be right.
#
# > **Key takeaway.** An impressive ratio is not a need. Always compare the peak with a capacity, not with the average.
#
# ### Exercise B3 - When should the machines be ordered?
#
# **Problem.** For the noon opening (40 to 600 requests per second), Backbeat orders the 12 machines of the peak in
# advance. A machine takes 2 minutes to start with the current host, 4 minutes with a cheaper competitor. How many minutes
# before noon must they be ordered? What do we lose by ordering at noon sharp?
#
# **Reminders.** `c5.lost_with_lead(lead, start_up)` simulates the half hour before and the half hour after the opening.

# %%
leads = np.arange(0, 6.5, 0.5)
fig, ax = plt.subplots(figsize=(8.8, 4.2))
for boot, color in ((2, GREEN), (4, AMBER)):
    lost = [c5.lost_with_lead(lead, boot) / 1000 for lead in leads]
    ax.plot(leads, lost, color=color, marker="o", label=t("c5_x_lead_boot", n=boot))
    ax.axvline(boot, color=color, lw=1, ls=":")
    print(t("c5_x_lead_boot", n=boot), "|", " ".join(fmt(v, 0) for v in lost))
ax.legend()
ax.set_xlabel(t("c5_x_lead_x"))
ax.set_ylabel(t("c5_x_lead_y"))
title(ax, t("c5_x_lead_title"), t("c5_x_lead_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** They must be ordered **at least** the start-up delay in advance: 2 minutes with the first host, 4 with the
# second. Ordering at noon sharp loses about 47,000 requests with the current host and 77,000 with the other. The first
# minutes are the most expensive: the crowd is at its highest, and the 2 initial machines serve only a small part of it.
#
# **Check.** Order of magnitude for 2 minutes: (about 500 arrivals − 100 served) × 120 s = 48,000. The simulation finds a
# little less, because some visitors wait instead of leaving.
#
# In practice we add a margin: a machine may start slowly, and the crowd often comes early to refresh the page. The quarter
# of an hour used in lecture 2 costs only a few machine-hours.
#
# > **Key takeaway.** When the date of the peak is known, elasticity can be bought with a calendar. And a host's start-up
# > delay is a selection criterion, just like its price.
#
# ### Exercise B4 - "Entry must be smooth"
#
# **Problem.** The head of venues asks for "smooth entry for the audience". At the festival, 2,000 people arrive within 45
# minutes; checking a ticket takes 8 seconds.
#
# a) Break this request down into characteristics, with a measure for each.
# b) A quick calculation gives 6 gates. Is that enough?
#
# **Reminders.** Arrival rate: $2{,}000 / 2{,}700 \approx 0.74$ people per second. `mmc_wait(rate, duration, servers)` gives
# the mean waiting time of a queue in steady state.

# %%
rate = 2000 / 2700
for gates in (5, 6, 7, 8, 10):
    w = mmc_wait(rate, 8, gates)
    wait = t("c5_x_endless") if np.isinf(w) else fmt(w, 0) + " s"
    print(t("c5_x_gate", n=f"{gates:>2}", u=fmt(rate * 8 / gates, 0, pct=True), w=wait))

# %% [markdown]
# **Solution.**
#
# a) "Smooth" is a composite word:
#
# | Part | Question | Possible measure |
# |---|---|---|
# | Performance | how long in front of the gate? | 95% of checks under 8 s |
# | Availability | what if the venue's network goes down? | checks possible for 1 hour without network |
# | Integrity | can a ticket get in twice? | 0 double entries accepted |
# | Ease of use | who holds the reader? | learned in 10 minutes |
#
# b) No. With 6 gates, they are 99% busy and the mean wait exceeds a minute and a half; the quick calculation gives the
# limit, not a good setting. With 7 it falls to 4 seconds: a single extra gate changes everything.
#
# The second and third rows of the table contradict each other: without network, a gate does not know whether the ticket
# has just been shown at the other entrance. A choice is needed, and it is a **business** decision: turn people away, or
# accept a few cheats.
#
# **Check.** The model assumes arrivals that are regular on average and a steady state. If the crowd arrives by the
# trainload, more gates will be needed.
#
# > **Key takeaway.** Breaking a request down reveals contradictions that the vague word was hiding. It is unpleasant, and
# > that is precisely the point.
#
# ### Exercise B5 - Which row do we sacrifice?
#
# **Problem.** Backbeat's sheet contains seven characteristics. The director asks to remove one. Which one would simplify
# the architecture most, in terms of the tensions of lecture 2? Is it the one to remove?
#
# **Reminders.** `c5.count_tensions(list)` counts the pairs in tension.

# %%
full = c5.count_tensions(c5.DRIVING)
left = {c: c5.count_tensions([x for x in c5.DRIVING if x != c]) for c in c5.DRIVING}
left = dict(sorted(left.items(), key=lambda kv: kv[1]))
top = list(c5.tally())[:3]
fig, ax = plt.subplots(figsize=(8.8, 4))
ax.barh([c5.cname(c) for c in left], left.values(), color=[AMBER if c in top else BLUE for c in left], height=0.6)
ax.axvline(full, color=INK2, lw=1.2, ls="--")
for i, v in enumerate(left.values()):
    ax.text(v + 0.08, i, v, va="center", fontweight="bold")
ax.invert_yaxis()
ax.grid(axis="y", visible=False)
ax.set_xlabel(t("c5_x_drop_x"))
title(ax, t("c5_x_drop_title"), t("c5_x_drop_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** Amber bars are the three priorities chosen together; blue ones are the others. Removing **performance** or
# **integrity** brings the number of tensions down from 6 to 3. But integrity is part of the trio: selling the same seat
# twice would destroy trust. Performance can go down a notch: we aim for "fast enough", with no special structure to gain
# the last tenths of a second. It is also one of the two answers the book considers for Silicon Sandwiches.
#
# **Check.** The chart says what we **gain** in simplicity, never what we **lose** in value. Both are needed to decide.
#
# > **Key takeaway.** "Which one do we give up?" forces us to look at both the cost of a characteristic (its tensions) and
# > its value (its votes). A row that costs a lot and that few people defend is the natural candidate.
#
# **Back to** [lecture 1](05_lecture_1_from_business_words.ipynb) **or** [lecture 2](05_lecture_2_elasticity_and_priorities.ipynb).
