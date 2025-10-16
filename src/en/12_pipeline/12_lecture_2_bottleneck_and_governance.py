# %% [markdown]
# # Chapter 12 - Lecture 2: bottleneck, failures and governance
#
# [Version française](../../fr/12_pipeline/12_lecture_2_bottleneck_and_governance.ipynb)
#
# The pipeline of lecture 1 works. Now it has to live: what happens when sales double, when it stops at three in the morning, when
# someone renames a field?
#
# Outline:
# 1. The slowest filter sets the pace
# 2. Doubling the bottleneck
# 3. Overflowing pipes
# 4. When the night goes wrong
# 5. Contracts between filters
# 6. Governing roles
# 7. One unit or several: data and cloud
# 8. Teams, the style's scorecard, and when to choose it
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 12. The text, figures, data and
# simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch12_pipeline as c12
from archkit import styles
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, RED, INK2
set_style()

# %% [markdown]
# ## 1. The slowest filter sets the pace
#
# Let us give each filter a duration. "Add the terms" queries another service: 8 ms. The others take from 1 to 3 ms. In total, 17 ms
# per sale. What do we gain if all the filters work at the same time, each on a different sale?

# %%
c12.draw_gantt()

# %% [markdown]
# **Reading the figure.** One colour per sale. On the left, five sales take 5 × 17 = 85 ms. On the right, 49 ms: the first sale still
# takes 17 ms, then one comes out every **8 ms**, the duration of the slowest filter.
#
# Two notions not to be confused:
#
# - **latency**, the time a sale spends in the pipeline: at least the **sum** of the durations;
# - **throughput**, the number of sales per second: limited by the duration of the **slowest** filter, the *bottleneck*.
#
# Working at the same time improves throughput, not latency. Speeding up "Split lines" would change nothing in the throughput. Any
# effort spent elsewhere than at the bottleneck is wasted.
#
# ## 2. Doubling the bottleneck
#
# Let us put two, three, then more workers on "Add the terms". The curve comes from a simulation, the points from a **real run** with
# threads and queues, where the work is replaced by a pause of the same duration.

# %%
times = list(c12.STAGE_MS.values())
workers = [1, 2, 3, 4, 5, 6]
crews = [[1, 1, 1, w, 1, 1] for w in workers]
fig, ax = plt.subplots(figsize=(8.8, 4.4))
ax.plot(workers, [c12.throughput(times, c) for c in crews], color=GREEN, marker="o", label=t("c12_thr_sim"))
ax.scatter(workers, [c12.run_threads(times, c) for c in crews], color=AMBER, s=70, marker="D", zorder=4,
           label=t("c12_thr_real"))
ax.axhline(1000 / 3, color=INK2, lw=1, ls="--")
ax.text(6.1, 345, t("c12_thr_new"), ha="right", fontsize=9.5, color=INK2)
ax.set(ylim=(0, 400), xlabel=t("c12_thr_x"), ylabel=t("c12_thr_y"))
ax.legend(loc="lower right")
title(ax, t("c12_thr_title"), t("c12_thr_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** One worker: 125 sales per second. Two: 250, twice as many. Three: only 333, and then nothing more. The
# bottleneck has **moved**: it is now "Total by venue", with its 3 ms. The measured points lie slightly below the curve: switching
# from one thread to another is not free.
#
# Why are threads enough, in Python? Because this filter *waits* for an answer. Heavy computation would call for several processes.
#
# A filter is easy to copy if it is **stateless**. "Total by venue" adds things up: two copies would give two partial totals, which
# would have to be merged. It is possible, and it is exactly the principle of MapReduce, but it must be planned for. Exercise B3
# shows what happens when it is forgotten.
#
# ## 3. Overflowing pipes
#
# Sales pile up in front of the bottleneck. An unlimited pipe keeps them all in memory. A **limited** pipe blocks the previous filter
# when it is full: this is **backpressure**.

# %%
free, capped = c12.bounded_run(times), c12.bounded_run(times, capacity=20)
grid = np.linspace(0, free[1].max(), 400)
fig, ax = plt.subplots(figsize=(8.8, 4.2))
for (enter, leave), color, key in ((free, RED, "free"), (capped, GREEN, "cap")):
    ax.plot(grid / 1000, c12.pipe_content(enter, leave, 3, grid), color=color, label=t(f"c12_bp_{key}"))
ax.set(xlabel=t("c12_bp_x"), ylabel=t("c12_bp_y"))
ax.legend(loc="upper right")
title(ax, t("c12_bp_title"), t("c12_bp_sub"))
fig.tight_layout()
plt.show()
print(t("c12_bp_print", a=fmt(free[1].max() / 1000, 1), b=fmt(capped[1].max() / 1000, 1)))

# %% [markdown]
# **Reading the figure.** Without a limit, 750 sales out of 1,000 are waiting at the worst moment. With a limit of 20, the total time is
# the same, 8.0 s: the fast filters had nothing to gain by getting ahead.
#
# This result assumes regular durations. If they vary a lot, a pipe that is too short sometimes leaves the bottleneck without work and
# slows everything down. And if the source cannot wait (live customers), backpressure travels up to them: then a real queue is
# needed, or some requests must be refused.
#
# ## 4. When the night goes wrong
#
# The book insists on this risk: once started, a pipeline is hard to stop cleanly and to resume. Three questions come before the
# first line of code.
#
# | Question | Simple answer | Sturdier answer |
# |---|---|---|
# | A record is bad | stop everything | set it aside in a reject pipe, and raise an alert beyond a threshold |
# | The contract service does not answer | stop everything | try again, then set aside |
# | The program stops at 3 a.m. | start all over | resume from the last save point |
#
# The third deserves a calculation. The work of a busy night lasts 3 hours, and it must be finished within the 6 hours before the
# office opens. Let us compare the two strategies.

# %%
rates = np.linspace(0, 0.8, 41)
fig, ax = plt.subplots(figsize=(8.8, 4.4))
for parts, color, key, y in ((1, RED, "restart", 8.4), (12, GREEN, "save", 2.3)):
    ax.plot(rates, [c12.night_hours(r, parts=parts) for r in rates], color=color)
    ax.text(0.5, y, t(f"c12_err_{key}"), color=color, fontsize=10, ha="center")
ax.axhline(6, color=INK2, lw=1, ls="--")
ax.text(0.005, 6.2, t("c12_err_limit"), color=INK2, fontsize=9.5)
ax.set(ylim=(0, 13), xlabel=t("c12_err_x"), ylabel=t("c12_err_y"))
title(ax, t("c12_err_title"), t("c12_err_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** With one interruption every two hours (0.5 per hour), starting all over takes 7 hours on average: the opening is
# missed. With a save every quarter of an hour, 3.4 hours. Without interruptions, the saves cost 11 minutes.
#
# Two precautions. These are averages: a given night can be far worse. And resuming means that some records will go through **twice**:
# the last step must cope with it, for instance by replacing the venue's settlement instead of adding to it. It is then said to be
# **idempotent**. Otherwise, Backbeat would pay the same club twice.
#
# ## 5. Contracts between filters
#
# Filters do not know one another, but they depend on the **fields** that circulate. Each Backbeat filter declares what it reads and what
# it adds. So the chain can be checked without processing a single sale. A colleague renames the field `amount` to `price` at the
# output of `parse`.

# %%
renamed = c12.Filter(c12.parse.fn, "transformer", needs=["line"], gives=["sale", "venue", "price", "channel"])
broken = c12.Pipeline([renamed if f is c12.parse else f for f in c12.settlement.filters])
print(t("c12_con_ok", x=c12.check_contracts(c12.settlement) or t("c12_none")))
print(t("c12_con_bad", x=", ".join(name for name, _ in c12.check_contracts(broken))))
c12.draw_contracts(broken, t("c12_con_title"), t("c12_con_sub"))

# %% [markdown]
# **Reading the figure.** Read from top to bottom, along the flow. A field must be added (dark green) before it is read (light green). The
# three red cells expect `amount`, which nobody provides any more. The check says so in an instant; production would have said so
# at three in the morning.
#
# Notice also `add_terms`: it is not affected, although it sits in the middle. The fewer fields a filter reads, the better off it is.
#
# ## 6. Governing roles
#
# The most common risk is the **overloaded** filter: a transformer that, "while we are at it", also sets lines aside. The book advises
# **tagging** each filter with its type (an annotation in Java, an attribute in C#, a decorator in Python). The tag prevents nothing,
# but it reminds whoever changes the code of the intention. It adds that an automated check of the role is hard to write.
#
# Part of it can be done all the same: send a few sample lines through and **observe**. A tester must not modify the record; a
# transformer must return one record for each one received.

# %%
def tidy_and_check(r):
    r["venue"] = r["venue"].title()
    return r["amount"] is not None


def share_or_skip(r):
    return c12.compute_share.fn(r) if r["amount"] else None


overloaded = (c12.read_sales | c12.parse | c12.Filter(tidy_and_check, "tester") | c12.is_valid | c12.add_terms
              | c12.Filter(share_or_skip, "transformer") | c12.total_by_venue)
sample = [f"{line.split(';')[0]};{line.split(';')[1].lower()};{';'.join(line.split(';')[2:])}"
          for line in c12.sales_lines(300)]
for pipeline in (c12.settlement, overloaded):
    print(t("c12_shape", x=t("c12_yes" if c12.check_shape(pipeline) else "c12_no")))
for name, what in c12.check_roles(overloaded, sample):
    print(t("c12_misdeed", name=name, what=t(f"c12_{what}")))

# %% [markdown]
# **Reading the output.** Both pipelines have the right *shape*. But the second contains two filters that step out of their role, and the
# trial finds them. A limit: the check only sees what the sample triggers. Without a free sale among the 300 lines, the second one
# would have gone unnoticed.
#
# The other drift to watch is **two-way communication**: a filter that calls the previous one back to ask for a detail. If the need is
# real, either the split is wrong, or the problem is not a pipeline.
#
# ## 7. One unit or several: data and cloud
#
# Almost all pipelines ship as a single block. But as filters share nothing, each can become a separate unit.

# %%
c12.draw_deployments()

# %% [markdown]
# **Data.** A pipeline may have a single database, or several: here, the sales at the entrance, the contracts for enrichment, the
# settlements at the exit. The useful rule: a filter that needs a database is the **only** one to know it.
#
# **Cloud.** The bottom version matches on-demand functions well: one filter, one function, and an orchestration service that chains them
# (AWS Step Functions, for example). But each pipe becomes a network trip.

# %%
batches = np.array([1, 2, 5, 10, 20, 50, 100, 200, 500])
fig, ax = plt.subplots(figsize=(9, 4.4))
ax.axhline(c12.minutes_for(100_000, 8), color=BLUE, lw=2)
ax.plot(batches, c12.minutes_for(100_000, 8, 5, batches), color=RED, marker="o")
ax.plot(batches, c12.minutes_for(100_000, 3, 5, batches), color=GREEN, marker="o")
ax.text(500, 11.9, t("c12_hop_one"), color=BLUE, fontsize=10, ha="right")
ax.text(1.35, 20.5, t("c12_hop_many"), color=RED, fontsize=10)
ax.text(5.5, 6.8, t("c12_hop_copies"), color=GREEN, fontsize=10)
ax.set(xscale="log", ylim=(0, 24), xlabel=t("c12_hop_x"), ylabel=t("c12_hop_y"))
ax.set_xticks(batches, [str(b) for b in batches])
ax.minorticks_off()
title(ax, t("c12_hop_title"), t("c12_hop_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** A single unit takes 13.3 minutes. Distributing and sending sales one by one takes 21.7 minutes: the network costs
# and nothing is gained. Grouping by 100 brings us back to the starting point. The gain only comes from **copying** the bottleneck:
# 5.1 minutes with three copies and batches of 100.
#
# But three workers within a single unit already gave this result (part 2). Distributing is justified when a filter must scale far beyond
# one machine, when we only want to pay for the night, or when a failure must stay isolated.
#
# ## 8. Teams, the style's scorecard, and when to choose it
#
# | Team type | With a pipeline |
# |---|---|
# | Stream-aligned | ideal: the pipeline *is* the flow, one team follows it end to end |
# | Enabling | plugs a trial filter next to an existing one, without disturbing the night |
# | Complicated subsystem | takes charge of the difficult filter (fraud detection, for example) |
# | Platform | provides scheduling, monitoring, recovery |

# %%
styles.scorecard("pipeline", compare="layered")

# %% [markdown]
# **How to read these ratings.** Blue circles: the layered architecture.
#
# - **Lowest cost, simplicity 4/5**: few parts, a single reading direction.
# - **Modularity 2/5**: as for the modular monolith, it is a relative strength. A filter is easily replaced, but everything ships
#   together.
# - **Testability and evolvability 3/5**: testing a filter means giving it an input and looking at the output.
# - **Deployability 2/5**: one notch above layers, but still a block.
# - **Responsiveness 3/5**, **scalability, elasticity, fault tolerance 1/5**: ratings of the single-block version. With distributed
#   filters and asynchronous pipes they go up, and so does the cost.
#
# Partitioning is **technical**: filters are sorted by type of processing, not by domain. Our whole pipeline does belong to the Settlement
# domain: the style describes the inside, not the place in the company.
#
# | Choose a pipeline if | Look elsewhere if |
# |---|---|
# | distinct, ordered steps, always in the same direction | back-and-forth between steps |
# | file exchanges, data extraction and loading, processing of measurements | a journey that changes under a thousand conditions |
# | tight budget and deadline | strong elasticity or resistance to failures, without wanting to distribute |
# | steps to reuse in several chains | a user in dialogue with each step |
#
# **Alternatives.** If the path depends on the case (refund, dispute, exchange), piling up testers complicates everything: the
# **event-driven** architecture (chapter 15) is made for that. If rules vary from venue to venue, the **microkernel** (chapter 13) fits
# better.
#
# **Perspectives.** The idea is everywhere: compilers, image processing, data preparation for machine learning, tools such as Apache Camel,
# continuous integration. It also nests readily inside another style: at Backbeat, this pipeline is the inside of one module of
# chapter 11's monolith.
#
# > **Key takeaway.** A pipeline's throughput is that of its slowest filter; doubling that filter moves the bottleneck. A pipe must have a
# > limit. Failures are prepared beforehand: rejects, save points, an idempotent last step. Contracts between filters and the shape of
# > the chain are checked by code. Distributing filters speeds up nothing in itself: copying the bottleneck does.
#
# **Next:** [exercises](12_exercises.ipynb), then [chapter 13, the microkernel](../13_microkernel/README.md).
