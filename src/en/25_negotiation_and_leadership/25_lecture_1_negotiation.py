# %% [markdown]
# # Chapter 25 - Lecture 1: negotiating an architecture
#
# [Version française](../../fr/25_negotiation_and_leadership/25_lecture_1_negotiation.ipynb)
#
# Almost all your decisions will be challenged: by a developer who knows a shortcut, by another architect who prefers their own
# idea, by a management that finds it too expensive or too slow. This is not a sign of failure. It proves that the decision
# matters. This lecture gives concrete techniques, scene by scene, and shows how a small calculation or a small measurement beats
# a long debate.
#
# Outline:
# 1. A failed negotiation
# 2. Listening to the words
# 3. Turning "nines" into minutes
# 4. What really prevents five nines
# 5. Dividing the request
# 6. The same scene, well played
# 7. Between architects: demonstrate rather than discuss
# 8. With developers: the reason first
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 25. The texts,
# dialogues, figures, data and measurements of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch25_negotiation as c25
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, BLUE, GREEN, AMBER, RED, NEUTRAL
from archkit.sim import downtime_minutes
set_style()

# %% [markdown]
# ## 1. A failed negotiation
#
# Nadia heads sales at Backbeat. She sponsors the project and does not like being contradicted. You know that three nines (99.9%)
# would be enough for most of the system.

# %%
who = (t("c25_nadia"), t("c25_you"))
c25.dialogue([(0, "c25_bad_1", None, None), (1, "c25_bad_2", "c25_bad_2n", "-"), (0, "c25_bad_3", "c25_bad_3n", "+"),
              (1, "c25_bad_4", "c25_bad_4n", "-"), (0, "c25_bad_5", "c25_bad_5n", "-")], who,
             t("c25_bad_title"), t("c25_bad_sub"))

# %% [markdown]
# Technically, you were right. Yet the meeting is lost, and the decisive information ("ten minutes, at the opening") went by without
# anyone picking it up.
#
# ## 2. Listening to the words
#
# Corporate phrases seem hollow. They often contain the only thing worth knowing: **what worries the person**. In their classic
# *Getting to Yes*, Fisher and Ury distinguish the **position** (what is demanded) from the **interest** (why it is demanded).

# %%
d = Diagram(12.6, 4.6, title=t("c25_ice_title"), subtitle=t("c25_ice_sub"))
d.ax.plot([1.7, 12.4], [2.35, 2.35], color=NEUTRAL[400], lw=1.2, ls="--")
d.text(0.9, 3.5, t("c25_ice_p"), fontsize=11, fontweight="bold")
d.text(0.9, 1.15, t("c25_ice_i"), fontsize=11, fontweight="bold")
for i in range(3):
    x = 3.4 + 3.65 * i
    top = d.box(x, 3.5, t(f"c25_ice_{i}p"), w=3.2, h=0.9, kind="neutral")
    d.arrow(top, d.box(x, 1.15, t(f"c25_ice_{i}i"), w=3.2, h=1.1, kind="primary"))
d.show()

# %% [markdown]
# | What we hear | What they fear for | Question to ask |
# |---|---|---|
# | "I need zero downtime" | availability, at a precise moment | "When would an outage hurt most?" |
# | "I needed it yesterday" | time to market | "What happens if it is May rather than March?" |
# | "It must be lightning fast" | the performance of one flow | "Which page, and compared with what?" |
# | "It must handle Amazon's load" | growth | "How many customers in a year?" |
#
# Prepare **before** the meeting: who will be there, what happened last year, how much an outage costs. And look honestly for what
# could prove you wrong.
#
# ## 3. Turning "nines" into minutes
#
# "Five nines" impresses and says nothing. Let us convert.

# %%
c25.draw_nines()
for k in (3, 4, 5):
    a = c25.nines(k)
    print(t("c25_day_too", k=k, y=c25.duration(downtime_minutes(a)), d=c25.duration(downtime_minutes(a, days=1))))

# %% [markdown]
# The conversation changes at once. The question is no longer "do you want three nines or five?", which always calls for "five", but
# "**a minute and a half per day on average, is that acceptable?**" (The book rounds five nines slightly differently; the exact
# calculation gives 5 min 15 s per year.)
#
# Beware of the average: three nines allow 86 seconds every day just as well as a single outage of nearly nine hours on the day of the
# festival. *When* matters as much as *how much* (exercise B1).
#
# ## 4. What really prevents five nines
#
# Two calculations prevent us from promising the impossible. The first: a purchase goes through five links, including the bank, which
# announces 99.9%. If a single one fails, the purchase fails; availabilities **multiply**. The second: redundancy. Two copies are better
# than one, but some failures hit them all at once (bad release, network, configuration).

# %%
fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.4))
hours = [downtime_minutes(a) / 60 for a in (c25.path_availability(), c25.path_availability(0.99999), 0.999)]
bars = axes[0].bar(range(3), hours, color=[BLUE, BLUE, NEUTRAL[500]], width=0.55)
for x, h in enumerate(hours):
    axes[0].text(x, h + 0.6, fmt(h, 1), ha="center", fontweight="bold")
axes[0].set_xticks(range(3), [t("c25_chain_" + k) for k in ("now", "own", "bank")])
axes[0].set(ylabel=t("c25_chain_y"), ylim=(0, 31))
copies = np.arange(1, 7)
for share, color, dy in ((0.05, RED, 1.25), (0.02, AMBER, 1.25), (0.0, GREEN, 1.0)):
    minutes = [downtime_minutes(c25.copies(int(k), common=share)) for k in copies]
    axes[1].plot(copies, minutes, color=color, marker="o")
    x, y = (4.1, minutes[3] * dy) if share else (2.6, 2.2)
    axes[1].text(x, y, t("c25_copies_share", p=fmt(share, 0, pct=True)), color=color, fontsize=9.5,
                 ha="left" if share else "right")
axes[1].set_yscale("log")
axes[1].set(xlabel=t("c25_copies_x"), ylabel=t("c25_copies_y"), ylim=(0.5, 1e4))
title(axes[0], t("c25_chain_title"), t("c25_chain_sub"))
title(axes[1], t("c25_copies_title"), t("c25_copies_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** On the left: bringing *all our services* to five nines still leaves 9.1 hours of downtime per year, because the bank already
# imposes 8.8. Money spent beyond that would not show. On the right: on paper (green), each copy divides the downtime by a hundred. As soon
# as 2% of the failures are common (amber), the third copy brings almost nothing more. **The last nines are not bought with servers, but with
# practices**: progressive releases, failure tests, on-call duty.
#
# Here is an argument that Nadia can hear: not "it is too expensive", but "even if we paid, we would not get there".
#
# ## 5. Dividing the request
#
# The book borrows the idea from Sun Tzu: when a block is too strong, separate it. A requirement on the **whole** system almost always hides a
# requirement on **one part**.

# %%
c25.draw_flows()

# %% [markdown]
# The relative cost goes from 945 to 143, nearly seven times less, *without taking away from Nadia anything that worries her*. The figures are
# invented, but the mechanism is solid: the cost of nines is very far from proportional.
#
# > **Mind the trap.** Dividing a requirement has an architectural consequence: for the purchase to hold four nines when reporting fails, it must
# > **not depend** on reporting. The negotiation has just drawn a boundary between two quanta (chapter 7). That is how a good negotiation is
# > recognised: it changes the diagram.
#
# One problem remains: four nines is better than what the bank promises. A waiting room or a second payment provider will be needed. Better say it
# right away.
#
# ## 6. The same scene, well played

# %%
c25.dialogue([(0, "c25_good_1", None, None), (1, "c25_good_2", "c25_good_2n", "+"),
              (0, "c25_good_3", "c25_good_3n", "+"), (1, "c25_good_4", "c25_good_4n", "+"),
              (0, "c25_good_5", "c25_good_5n", "+"), (1, "c25_good_6", "c25_good_6n", "+")], who,
             t("c25_good_title"), t("c25_bad_sub"))

# %% [markdown]
# Nadia did not "give in". She got what mattered to her. Notice the order: acknowledge, question, quantify, divide, propose. **Cost and time only
# come as a last resort**: used as an opening, they sound like a refusal.
#
# ## 7. Between architects: demonstrate rather than discuss
#
# Your colleague Marc claims: "to send the tickets, a REST call is always faster than a message queue." You think the opposite. He has read three
# articles, so have you. You could debate for an hour.
#
# > **Demonstration defeats discussion.**
#
# Let us run the experiment, for real. A small local service answers in 30 ms, like sending an e-mail. "Call" version: the purchase waits for the HTTP
# response. "Queue" version: the purchase writes a row in an SQLite file (it survives a crash of the program), and a background process calls the
# service. Three situations: 40 spaced purchases, 40 purchases in a row, and an outage of the service during 13 purchases.

# %%
runs = {}
for mode in ("call", "queue"):
    runs[mode] = {"calm": c25.measure(mode, pause=0.04), "burst": c25.measure(mode),
                  "outage": c25.measure(mode, pause=0.04, outage=(13, 26))}
colors = {"call": BLUE, "queue": GREEN}
fig, axes = plt.subplots(1, 3, figsize=(13, 4), width_ratios=[1, 1.05, 1])
for i, mode in enumerate(runs):
    wait, _ = runs[mode]["calm"]
    axes[0].scatter(i + np.linspace(-0.25, 0.25, len(wait)), wait, color=colors[mode], s=20)
    axes[1].plot(runs[mode]["burst"][1], color=colors[mode], marker="o", ms=3)
    lost = int(np.isnan(runs[mode]["outage"][1]).sum())
    axes[2].bar(i, lost, color=colors[mode], width=0.5)
    axes[2].text(i, lost + 0.4, lost, ha="center", fontweight="bold")
    print(t("c25_demo_row", mode=t("c25_demo_" + mode), w=fmt(np.median(wait), 2), s=fmt(runs[mode]["burst"][1].max(), 0), n=lost))
for ax in (axes[0], axes[2]):
    ax.set_xticks([0, 1], [t("c25_demo_call"), t("c25_demo_queue")])
    ax.set_xlim(-0.6, 1.6)
axes[0].set(yscale="log", ylabel=t("c25_demo_ms"), ylim=(0.005, 300))
axes[1].set(xlabel=t("c25_demo_x"), ylabel=t("c25_demo_ms"))
axes[2].set_ylim(0, 17)
for ax, k in zip(axes, "123"):
    title(ax, t("c25_demo_" + k), t(f"c25_demo_{k}s"))
    ax.title.set_fontsize(10.5)
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** (The exact values change at each run, since this is a real measurement; the order remains.)
#
# - For **the buyer**, the queue wins by far: they only wait for one row to be written.
# - For **the e-mail**, Marc is right: the direct call leaves at once, whereas in a burst the messages queue up in front of a single background process.
#   The last one waits more than a second.
# - During **the outage**, the direct call loses one e-mail per purchase; the queue tries again and loses none.
#
# Nobody was wrong: the two architects were not talking about the same duration. The measurement has replaced "REST or queue?" with "**what do we want
# to shorten: the buyer's wait, or the e-mail's?**" Nadia can answer that.
#
# **Limits of the experiment.** Everything runs on one machine, without a network; a single process empties the queue; and the direct call has no retry, which a
# real version would have. A demonstration is only worth something if it resembles production, and if **both sides agree on the protocol before seeing the
# results**. And if voices rise anyway: stop, and resume tomorrow.
#
# ## 8. With developers: the reason first
#
# Léa wants to read the seat table directly. You want her to go through the Seating service.

# %%
who = (t("c25_lea"), t("c25_you"))
fig, axes = plt.subplots(2, 1, figsize=(10.8, 8.2), height_ratios=[1, 1.32])
c25.dialogue([(1, "c25_d1", "c25_d1n", "-"), (0, "c25_d2", None, None), (1, "c25_d3", "c25_d3n", "-")], who,
             t("c25_dev_bad"), ax=axes[0])
c25.dialogue([(1, "c25_g1", "c25_g1n", "+"), (0, "c25_g2", "c25_g2n", "+"), (1, "c25_g3", "c25_g3n", "+")], who,
             t("c25_dev_good"), ax=axes[1])
fig.tight_layout()
plt.show()

# %% [markdown]
# The rule is the same. Two things changed: **the reason comes before the request** (many people stop listening at the first sentence they dislike), and "you must"
# became "so". Léa then asks a real question, which improves the contract of the service.
#
# And if she still disagrees? **Let her arrive at the solution.** "If you show me that direct reading survives the replacement of the table, we take it." Either she
# fails and now knows the reason better than you do; or she succeeds, and you have a better architecture. Both outcomes are good, provided the offer is **sincere**:
# if your decision is already made, say so.
#
# ## Summary
#
# | Technique | When to use it | Limit |
# |---|---|---|
# | Listen to the phrases, look for the interest | always, first | takes time, requires curiosity |
# | Quantify in the other person's unit | vague or symbolic requirement | a wrong number destroys trust |
# | Divide the request | "everything must be..." | the parts must be technically separable |
# | Demonstrate | measurable technical disagreement | costs days; pointless if the stakes are low |
# | Give the reason first | request to a team | one must *have* a reason |
# | Let them find out | strong conviction on the other side | insincere, it is manipulation |
# | Cost and time | as a last resort | as an opening, sounds like a refusal |
#
# **Alternatives and perspectives.** Negotiating is not always winning. We can **concede** when the decision is easy to undo (chapter 21) and keep our credit for the others.
# We can also disagree, say so, and commit anyway. In every case, record the decision *and its reasons*: a verbal agreement gets renegotiated every month.
#
# > **Key takeaway.** Behind a position, look for the interest. Replace "nines" with minutes, then divide the request so as to pay only where it is useful. Between technical
# > people, measure together rather than debate. With a team, give the reason before the rule. Keep cost and time for the end.
#
# **Next:** [lecture 2, leading a team](25_lecture_2_leadership.ipynb).
