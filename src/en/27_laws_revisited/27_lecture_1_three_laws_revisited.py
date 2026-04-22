# %% [markdown]
# # Chapter 27 - Lecture 1: the three laws, put to the test
#
# [Version française](../../fr/27_laws_revisited/27_lecture_1_three_laws_revisited.ipynb)
#
# In chapter 1, the three laws of architecture looked like slogans. Twenty-five chapters later, they have become reflexes.
# This lecture takes them one by one, on concrete decisions, with measurements. It also shows the quietest trap of the
# trade: a correct analysis... in the wrong context.
#
# Outline:
# 1. Three laws, three tools
# 2. First law: shared library or shared service?
# 3. The out-of-context trap
# 4. First law again: to wait or not to wait
# 5. First corollary: the trade-off you did not see
# 6. Second corollary: never once and for all
# 7. Second law: the why
# 8. Third law: the spectrum
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 27. The texts, figures,
# data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch27_laws as c27
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, suptitle, GREEN, BLUE, AMBER, RED, PRIMARY, SECONDARY, NEUTRAL, DIV, INK, BG
set_style()

# %% [markdown]
# ## 1. Three laws, three tools
#
# > 1. Everything in software architecture is a trade-off.
# > 2. Why is more important than how.
# > 3. Most decisions are not binary: they sit somewhere between two extremes.
#
# A law is only useful if it changes what you do on Monday morning.

# %%
d = Diagram(13, 5.2, title=t("c27_map_title"), subtitle=t("c27_map_sub"), scale=0.92)
cols = [(2.1, "law", "dark"), (6.5, "err", "danger"), (10.9, "tool", "primary")]
for i, (x, key, kind) in enumerate(cols):
    d.text(x, 4.95, t(f"c27_map_h{i}"), fontsize=11, fontweight="bold")
for row in range(3):
    y = 4.0 - 1.5 * row
    boxes = [d.box(x, y, t(f"c27_{key}_{row}"), w=3.7, h=1.1, kind=kind, bold=key == "law") for x, key, kind in cols]
    d.arrow(boxes[0], boxes[1])
    d.arrow(boxes[1], boxes[2])
d.show()

# %% [markdown]
# Why not simply become the expert of one good solution, and defend it everywhere? Because yesterday's good practice often
# becomes tomorrow's mistake. Someone who has tied their reputation to a technique can no longer question it. Someone known
# for the **clarity of their analyses** stays useful when the wind changes.
#
# ## 2. First law: shared library or shared service?
#
# **The question.** Backbeat's sales fees depend on the country, the venue and the price. Eight applications have to compute
# them. Should it be a **library**, built into each of them at compile time, or a **service**, called by all of them at run
# time?

# %%
fig, axes = plt.subplots(1, 2, figsize=(12.6, 4.4))
apps = ["sales", "mobile", "settle"]
d = Diagram(6.8, 4.4, title=t("c27_lib_l"), ax=axes[0])
for i, k in enumerate(apps):
    x = 1.2 + 2.2 * i
    d.zone(x, 2.55, 2.0, 2.6, t("c27_app_" + k), kind="primary", ls="-")
    d.box(x, 2.2, t("c27_fees"), w=1.3, h=0.7, kind="accent")
d.note(3.4, 0.55, t("c27_lib_note_l"), fontsize=9.5)
d.check()
d = Diagram(6.8, 4.4, title=t("c27_lib_r"), ax=axes[1])
service = d.box(3.4, 1.75, t("c27_fee_service"), w=2.4, h=0.8, kind="accent", bold=True)
for i, k in enumerate(apps):
    d.arrow(d.box(1.2 + 2.2 * i, 3.6, t("c27_app_" + k), w=1.9, h=0.8, kind="primary"), service, src="bottom", dst="top")
d.note(3.4, 0.55, t("c27_lib_note_r"), fontsize=9.5)
d.check()
suptitle(fig, t("c27_lib_title"), y=1.06)
fig.tight_layout()
plt.show()

# %% [markdown]
# "It depends." Yes, but **on what?** That is the only interesting question. Let us start with what happens at run time. A
# sales page computes the fees several times: once per ticket category displayed.

# %%
calls = np.arange(1, 21)
library, service = np.array([c27.fee_latency(n, np.random.default_rng(0)) for n in calls]).T
fig, axes = plt.subplots(1, 2, figsize=(12.4, 4.3))
axes[0].plot(calls, library, color=GREEN, marker="o", ms=4)
axes[0].plot(calls, service, color=BLUE, marker="o", ms=4)
axes[0].set_yscale("log")
axes[0].set_ylim(0.03, 600)
axes[0].set_yticks([0.1, 1, 10, 100], [fmt(0.1, 1), "1", "10", "100"])
axes[0].text(19, 0.35, t("c27_library"), color=GREEN, ha="right", fontsize=10)
axes[0].text(19, 75, t("c27_service"), color=BLUE, ha="right", fontsize=10)
title(axes[0], t("c27_run_l"), t("c27_run_ls"))
axes[1].plot(calls, np.full(20, 100.0), color=GREEN)
axes[1].plot(calls, 100 * c27.AVAILABILITY ** calls, color=BLUE)
axes[1].text(19, 99.86, t("c27_library"), color=GREEN, ha="right", va="top", fontsize=10)
axes[1].text(13, 98.45, t("c27_service"), color=BLUE, ha="right", fontsize=10)
axes[1].set_ylim(97.8, 100.15)
title(axes[1], t("c27_run_r"), t("c27_run_rs"))
for ax in axes:
    ax.set_xlabel(t("c27_run_x"))
    ax.set_xticks(range(0, 21, 5))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** For ten computations, the library takes about half a millisecond; the service, 173 ms at the 95th percentile,
# and one page in a hundred fails. The match looks over: fast, solid, nothing to watch. (The model assumes ten successive
# calls and no cache. One grouped call would narrow the gap a lot: a first intermediate option.)
#
# Let us keep looking all the same. On 1 January, a country changes its rules. The eight applications do not all release at
# the same pace: once a day for the website, once every 45 days for the partners.

# %%
days = np.arange(0, 51)
library, service = c27.rollout(days)
fig, ax = plt.subplots(figsize=(9.5, 4.4))
ax.fill_between(days, 100 * library, 100 * service, step="post", color=SECONDARY[100])
ax.step(days, 100 * library, where="post", color=GREEN)
ax.step(days, 100 * service, where="post", color=BLUE)
ax.text(3, 103, t("c27_service"), color=BLUE, fontsize=10)
ax.text(17, 66, t("c27_library"), color=GREEN, fontsize=10)
ax.text(17, 87, t("c27_roll_zone"), color=SECONDARY[800], ha="center", fontsize=10, fontstyle="italic")
ax.set_ylim(0, 112)
ax.set_xlabel(t("c27_roll_x"))
ax.set_ylabel("%")
title(ax, t("c27_roll_title"), t("c27_roll_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** The service applies the new rule everywhere from the first day. With the library, only a quarter of the
# applications are up to date after 6 days, three quarters after two weeks, all of them after **45 days**. In the meantime,
# the same ticket has a different price depending on where you buy it.
#
# Now read the figure **backwards**: what if the new rule contained a mistake? The service would spread it to everybody on
# the first day. The library would only reach two applications at first. The same trait is an advantage or a drawback
# depending on the news being spread.
#
# | Factor | Library | Service |
# |---|---|---|
# | Applications written in several languages | one version per language | **does not matter** |
# | Urgent change | waits for each release | **immediate** |
# | Each one moving at its own pace | **everyone picks a version** | the service must handle several versions |
# | Speed | **in-memory call** | network |
# | Failures | **none added** | one more part may fail |
# | Operations | **nothing to watch** | servers, alerts, capacity |
#
# These factors adapt the ones discussed by Richards and Ford. Four against two: does the library win?
#
# ## 3. The out-of-context trap
#
# Counting the cells in bold means assuming that **all factors are equally important**. This is the antipattern that
# Richards and Ford call *Out of Context*: the analysis is correct, but detached from the situation.
#
# Take two pieces of code to share at Backbeat. The **sales fees**: three languages, a law that changes and applies on a
# fixed date. The drawing of the **QR code** on a ticket: a stable format, used right in the peak of an opening. Let us give
# each factor its importance in each case.

# %%
signs = np.array(list(c27.LIBRARY_EDGE.values()))
weights = np.array([c27.CONTEXTS[k] for k in c27.CONTEXTS])
fig, axes = plt.subplots(1, 2, figsize=(12.8, 4.3), width_ratios=[1.5, 1])
axes[0].imshow(weights * signs, cmap=DIV, vmin=-6, vmax=6, aspect="auto")
for i in range(3):
    for j in range(6):
        v = weights[i, j] * signs[j]
        axes[0].text(j, i, f"{v:+d}", ha="center", va="center", fontsize=12, color=BG if abs(v) > 4 else INK)
axes[0].set_xticks(range(6), [t("c27_f_" + f).replace(" ", "\n", 1) for f in c27.FACTORS])
axes[0].set_yticks(range(3), [t("c27_c_" + k) for k in c27.CONTEXTS])
axes[0].grid(False)
axes[0].tick_params(length=0)
title(axes[0], t("c27_ctx_l"), t("c27_ctx_ls"))
scores = [c27.library_score(c27.CONTEXTS[k]) for k in c27.CONTEXTS]
axes[1].barh(range(3), scores, 0.5, color=[PRIMARY[500] if s > 0 else SECONDARY[600] for s in scores])
for i, s in enumerate(scores):
    axes[1].text(s + (0.04 if s > 0 else -0.04), i, fmt(s, 2), ha="left" if s > 0 else "right", va="center", fontsize=11)
axes[1].axvline(0, color=INK, lw=1)
axes[1].set_yticks(range(3), [])
axes[1].set_ylim(2.5, -0.5)
axes[1].set_xlim(-1, 1)
axes[1].grid(axis="y", visible=False)
title(axes[1], t("c27_ctx_r"), t("c27_ctx_rs"))
suptitle(fig, t("c27_ctx_title"))
fig.tight_layout()
plt.show()
print(t("c27_share", x=fmt(c27.library_share(np.random.default_rng(0)), 0, pct=True)))

# %% [markdown]
# **Reading.** Equal weights: the library wins (0.33). QR code: it wins by a wide margin (0.75). Sales fees: the verdict
# flips (-0.29). And yet **not a single cell of the trade-off table has changed**.
#
# The last printed line should worry you: with random weights, the library wins 92% of the time. If your generic table
# always concludes the same thing, it teaches you nothing about *your* project. It mostly describes the list of factors
# somebody picked.
#
# > **Habit.** Before counting pluses and minuses, ask: *which two factors really matter here?* If they are against the
# > winning solution, the table has the wrong context.
#
# **An option in between?** A library that fetches the **rates** from a central file once an hour. The computation stays
# local and fast, and a change spreads within an hour. Its price: the program that computes stays frozen in each
# application.
#
# ## 4. First law again: to wait or not to wait
#
# Another great classic: after a purchase, should you **wait** for the answer of the e-mail service (synchronous) or leave it
# a **message** (asynchronous)? Chapter 1 compared the two under a growing load. This time, let us look at a failure: the
# e-mail service stops for one minute, at 10 purchases per second.

# %%
fig, axes = plt.subplots(1, 2, figsize=(12.4, 4.2))
for mode, color in (("sync", BLUE), ("async", GREEN)):
    sales, waiting = c27.outage(mode)
    axes[0].plot(sales, color=color, lw=2.4, ls="-" if mode == "sync" else "--")
    axes[1].plot(waiting, color=color, lw=2.4, ls="-" if mode == "sync" else "--")
for ax, name in zip(axes, ("c27_out_l", "c27_out_r")):
    ax.axvspan(100, 160, color=RED, alpha=0.12, lw=0)
    ax.set_xlabel(t("c27_out_x"))
    title(ax, t(name), t("c27_out_sub"))
axes[0].set_ylim(-0.4, 12)
axes[0].text(170, 1.5, t("c27_sync"), color=BLUE, fontsize=10)
axes[0].text(210, 10.5, t("c27_async"), color=GREEN, fontsize=10)
axes[1].text(185, 420, t("c27_async"), color=GREEN, fontsize=10)
axes[1].text(240, 22, t("c27_sync"), color=BLUE, fontsize=10)
suptitle(fig, t("c27_out_title"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** With synchronous calls, 600 sales are lost. With messages, none: they pile up to 600, then drain in about
# forty seconds, because the service, once back, handles 25 messages per second. Easy? Look at what the figure does not say
# on its own:
#
# - during the outage, 600 customers paid and received nothing. What will the support team see?
# - if the service only caught up at 11 messages per second, emptying the queue would take 10 minutes;
# - and if the message were about the **availability of a seat** rather than an e-mail, "later" would be unacceptable.
#
# | | Synchronous | Asynchronous |
# |---|---|---|
# | You know at once whether it worked | yes | no |
# | A failure downstream | blocks the caller | turns into a delay |
# | Understanding and debugging | simple | you must follow identifiers |
# | Choose it if | the answer is needed to go on | the rest can wait |
#
# Once asynchronous is chosen, another question appears: one **queue** per recipient, or a single **topic** to which each one
# subscribes? [Chapter 2](../02_architectural_thinking/README.md) dealt with it in detail. In short: a topic welcomes a new
# subscriber without touching the sender; queues allow a tailored message, restricted access and monitoring per recipient.
# Security first: queues. Growth first: a topic.
#
# ## 5. First corollary: the trade-off you did not see
#
# > **First corollary.** If you think you have found a decision without a trade-off, you most likely have not identified it
# > yet.
#
# The authors' favourite example is **code reuse**. Write once, use everywhere: who could object? Let us count the hours.
# Shared code is written once, with more care, but **every team must check every change**. Copied code is written eight
# times, but each team only modifies its own when the change concerns it.

# %%
changes = np.arange(0, 31)
fig, axes = plt.subplots(1, 2, figsize=(12.4, 4.4), sharey=True)
for ax, concerned, name in zip(axes, (1.0, 0.2), ("c27_reuse_l", "c27_reuse_r")):
    shared, copied = c27.reuse_cost(changes, concerned=concerned)
    ax.plot(changes, shared, color=GREEN)
    ax.plot(changes, copied, color=AMBER)
    ax.set_xlabel(t("c27_reuse_x"))
    title(ax, t(name), t("c27_reuse_sub"))
    even = c27.reuse_break_even(concerned=concerned)
    if np.isfinite(even):
        ax.axvline(even, color=NEUTRAL[400], ls=":", lw=1.5)
for ax, spots in zip(axes, [((21, 480), (13, 900)), ((17, 730), (20, 300))]):
    ax.text(*spots[0], t("c27_shared"), color=GREEN, fontsize=10)
    ax.text(*spots[1], t("c27_copied"), color=AMBER, fontsize=10)
suptitle(fig, t("c27_reuse_title"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** On the left, some "plumbing": a database connector, a log format. When it changes, everybody is concerned
# anyway. Sharing always wins, and all the more so when it changes. On the right, **domain** code: "computing a discount".
# Each change concerns only one team in five, but all eight must check. Beyond 12 changes a year, sharing costs more than
# copying.
#
# The model therefore refines the usual advice "only reuse what is stable". It is not the frequency of change alone that
# condemns sharing, it is the frequency of changes **that do not concern everybody**. *What it ignores*: copies drift apart,
# and a security flaw has to be fixed eight times.
#
# The hardest consequence to hear: reuse **is** coupling. A company cannot ask at the same time for fully independent teams
# and for as much common code as possible. Chapter 17 showed what happens when one tries.
#
# ## 6. Second corollary: never once and for all
#
# > **Second corollary.** You cannot do a trade-off analysis just once and be done with it.
#
# The fee analysis contained six factors and some weights. The mobile team gives up its own language, a new country comes
# in, the peak doubles: the weights move, and the verdict may follow. This has two consequences.
#
# - **"Here, we always use choreography"** is a dangerous sentence. It applies to tomorrow an analysis made yesterday.
# - Redoing the analysis does not mean redoing everything **every month**. At decision time, you write down what would change
#   it. Then you watch that, and nothing else.
#
# ## 7. Second law: the why
#
# By looking at the code, any architect can tell **how** the fees are computed. Nobody can guess that the library was ruled
# out because of the partners, who only release every 45 days. The diagram shows the answer. The question has disappeared.
#
# Here is the decision as Backbeat wrote it (chapter 21 covers this format in detail).
#
# | ADR 31 | A service for the sales fees |
# |---|---|
# | **Status** | accepted |
# | **Context** | 8 applications, 3 languages; legal rates change on fixed dates; partners release every 45 days |
# | **Decision** | a Fee service, called once per page with all the categories |
# | **Why** | two simultaneous prices are forbidden; this factor comes before speed |
# | **We accept** | one more dependency; a one-hour cache to survive a short outage |
# | **Ruled out** | the library: better on 4 factors out of 6, but not on the two that matter |
# | **Reopen if** | every application releases daily, or the rates can be read from a central file |
#
# Seven lines. They spare the next person (you, perhaps, in two years) from redoing the whole reasoning or, worse, undoing it
# without knowing.
#
# ## 8. Third law: the spectrum
#
# Many endless debates come from a badly asked question: "shared or separate databases?", "monolith or microservices?".
# Between the two lies **a whole spectrum**. Let us place four decisions of Backbeat at its three stages.

# %%
fig, ax = plt.subplots(figsize=(12, 4.8))
stages = ["club", "network", "festival"]
shades = [PRIMARY[300], PRIMARY[500], PRIMARY[800]]
for row, (decision, path) in enumerate(c27.SPECTRUM.items()):
    y = 3 - row
    ax.plot([0, 1], [y, y], color=NEUTRAL[300], lw=5, solid_capstyle="round", zorder=1)
    ax.annotate("", (path[2], y), (path[0], y), arrowprops=dict(arrowstyle="-", color=PRIMARY[600], lw=2), zorder=2)
    for x, c in zip(path, shades):
        ax.scatter(x, y, s=190, color=c, zorder=3)
    ax.text(0.5, y + 0.27, t("c27_s_" + decision), ha="center", fontsize=11, fontweight="bold")
    ax.text(-0.03, y, t(f"c27_s_{decision}_l"), ha="right", va="center", fontsize=10)
    ax.text(1.03, y, t(f"c27_s_{decision}_r"), ha="left", va="center", fontsize=10)
handles = [plt.Line2D([], [], marker="o", ls="", ms=10, color=c) for c in shades]
ax.legend(handles, [t("c27_st_" + s) for s in stages], loc="lower center", ncols=3, bbox_to_anchor=(0.5, -0.12))
ax.set_xlim(-0.3, 1.33)
ax.set_ylim(-0.5, 3.6)
ax.axis("off")
title(ax, t("c27_spec_title"), t("c27_spec_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** The positions are our summary of the story, not a measurement. But the shape speaks: everything slides to the
# right with growth, and **nothing reaches the end**. At the "Festival" stage, Backbeat still has a partly shared database, a
# handful of deployments, and synchronous calls up to the payment.
#
# This law also gives a test to tell whether a decision really is **architecture**: does each option have significant
# consequences? If one of the options has no serious cost, take it and move on.
#
# **The misuse to avoid.** "It is all a matter of degree" can serve as an excuse never to decide. The law describes the space
# of answers. The architect still has to **choose one**, date it and write it down.
#
# > **Key takeaway.** A trade-off table without context is an opinion dressed up as a calculation. If an option looks
# > perfect, keep looking: even reuse is paid for in coupling. Write down the why, and what would change your mind. Between
# > two extremes, look for the position, not the side.
#
# **Next:** [lecture 2, the journey of Backbeat](27_lecture_2_backbeat_journey.ipynb).
