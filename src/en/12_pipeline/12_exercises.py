# %% [markdown]
# # Chapter 12 - Exercises
#
# [Version française](../../fr/12_pipeline/12_exercises.ipynb)
#
# Part A answers the book's discussion questions for this chapter (rephrased). Part B offers original exercises: **problem, reminders,
# solution, check, key takeaway**. Try on your own first.
#
# | Exercise | Subject | Notion |
# |---|---|---|
# | A1 to A6 | Questions from the book | pipes, filters, cloud, partitioning |
# | B1 | Name the type of each filter | roles |
# | B2 | Size the festival night | bottleneck |
# | B3 | Set duplicates aside, then copy the filter | filter with a memory |
# | B4 | A fork rather than two readings | several outputs |
# | B5 | Pipeline or not? | choosing a style |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch12_pipeline as c12
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, GREEN, AMBER, COLORS
set_style()

# %% [markdown]
# ## Part A - Questions from the book
#
# **A1. Can a pipe go both ways?**
#
# No, in this style a pipe goes one way, usually from one filter to another. If a filter needs to answer the previous one, two
# explanations are likely: the tasks are badly split (the two filters must be merged or redrawn), or the problem is not a pipeline.
#
# **A2. What are the four types of filters, and what are they for?**
#
# The **producer** brings the data in. The **transformer** changes or enriches it. The **tester** checks a condition and lets it through, or
# not. The **consumer** ends the flow: it stores or displays.
#
# **A3. Can a filter send its data into several pipes?**
#
# Yes. A filter can feed several continuations: the same sale towards the settlement and towards the report. A tester can also act as a
# switch, "yes" on one side, "no" on the other. Each pipe remains one-way. Be careful if switches multiply: the pipeline becomes a
# maze, and events fit better.
#
# **A4. Why does this style suit the cloud?**
#
# Its filters are small, independent and most often stateless. Each can become an on-demand function or a container, started when there is
# work and copied as needed, with a service that chains them. A modest pipeline can also be installed there as a single block. The
# price of splitting: each pipe crosses the network.
#
# **A5. Technical or domain partitioning?**
#
# **Technical**: the code is sorted by type of processing (read, transform, test, write), not by the company's subjects.
#
# **A6. How does this style support modularity?**
#
# Each filter has one task, an input contract, an output contract, and ignores its neighbours. It can be replaced, tested on its own, joined
# by another one, or reused in another chain. The limit: as long as everything ships together, this modularity benefits the code, not
# the running system.

# %% [markdown]
# ## Part B - Exercises on Backbeat
#
# ### Exercise B1 - Name the type of each filter
#
# **Problem.** Give the type of each step. Two of them are badly designed: which ones?
#
# 1. Receive the measurements from the entrance gates.
# 2. Convert the venue's local time into universal time.
# 3. Keep only the entries of evening concerts.
# 4. Add the concert's name from its number.
# 5. Correct missing times and delete duplicate measurements.
# 6. Ask filter 2 for the time zone when it is missing.
# 7. Display attendance by quarter of an hour.
#
# **Reminders.** Count what goes in and what comes out. A step described with "and" often holds two.
#
# **Solution.**
#
# | Step | Type | Remark |
# |---|---|---|
# | 1 | producer | nothing enters through a pipe |
# | 2 | transformer | one for one |
# | 3 | tester | yes or no |
# | 4 | transformer | enriches |
# | 5 | **badly designed** | transformer *and* tester: to be separated |
# | 6 | **badly designed** | swims upstream: filter 2 must provide the time zone in the record |
# | 7 | consumer | displays, the flow stops |
#
# **Check.** After correction, each step can be stated in one sentence without "and", and all the arrows go the same way.
#
# > **Key takeaway.** When a filter needs a piece of information, it must **travel with the record**. It is up to the contract to grow, not
# > to the arrows to turn around.
#
# ### Exercise B2 - Size the festival night
#
# **Problem.** The work must finish within 30 minutes. With the durations of the lecture (2, 1, 1, 8, 2 and 3 ms), how many workers are needed
# per filter for 400,000 sales? For 1.2 million?
#
# **Reminders.** To process $n$ sales of $s$ seconds within $T$ seconds, at least $n \times s / T$ workers are needed, rounded up.

# %%
volumes = np.arange(50_000, 1_250_001, 25_000)
need = {name: [c12.workers_needed(int(n), 30)[name] for n in volumes] for name in c12.STAGE_MS}
fig, ax = plt.subplots(figsize=(8.8, 4.4))
for name, color in (("add_terms", COLORS[0]), ("total_by_venue", COLORS[1]), ("read_sales", COLORS[2])):
    ax.step(volumes / 1000, need[name], where="post", color=color, label=t(f"c12_f_{name}").replace("\n", " "))
ax.set(xlabel=t("c12_x_need_x"), ylabel=t("c12_x_need_y"), ylim=(0, 6.5))
ax.legend(loc="upper left")
title(ax, t("c12_x_need_title"), t("c12_x_need_sub"))
fig.tight_layout()
plt.show()
for n in (400_000, 1_200_000):
    print(t("c12_x_need_row", n=fmt(n, 0), x=", ".join(f"{k} {v}" for k, v in c12.workers_needed(n, 30).items())))

# %% [markdown]
# **Solution.** For 400,000 sales: two workers on "Add the terms", one everywhere else. For 1.2 million: six on this filter, two on "Read
# sales", "Compute shares" and "Total by venue", one for the others.
#
# **Check.** $400{,}000 \times 0.008 / 1800 \approx 1.8$, hence 2. $1{,}200{,}000 \times 0.008 / 1800 \approx 5.3$, hence 6.
#
# Two traps. "Total by venue" has a memory: to have two of them, the partial totals must be merged at the end. And this calculation leaves no
# margin: it assumes perfectly regular durations and no failure. A reserve of one third is wise. Before adding workers, we may also ask why
# this filter takes 8 ms: keeping the contracts of the 150 venues in memory would make it almost free.
#
# > **Key takeaway.** Sizing means dividing work by time, filter by filter. But the best way to widen a bottleneck is often to **remove useless
# > work**.
#
# ### Exercise B3 - Set duplicates aside
#
# **Problem.** After a network cut, 400 sales out of 10,000 arrived twice. Write a filter that sets them aside. It is slow, so we copy it: what
# happens with 2, 4 then 8 copies? How can it be repaired?
#
# **Reminders.** Recognising a duplicate requires remembering the numbers already seen: the filter has a memory.

# %%
def new_seen_before():
    seen = set()

    def first_time(record):
        known = record["sale"] in seen
        seen.add(record["sale"])
        return not known
    return c12.Filter(first_time, "tester", needs=["sale"])


lines = list(c12.sales_lines(10_000))
chain = c12.read_sales | c12.parse | new_seen_before() | c12.is_valid | c12.count_by_channel
chain.run(lines + lines[:400])
print(t("c12_rejects", name="first_time", n=len(chain.rejected["first_time"])))
keys = np.random.default_rng(2).permutation(np.r_[np.arange(10_000), np.arange(400)])
copies = [1, 2, 4, 8]
fig, ax = plt.subplots(figsize=(8, 4))
for shift, routing, color in ((-0.2, "random", AMBER), (0.2, "key", GREEN)):
    missed = [c12.missed_duplicates(keys, w, routing, np.random.default_rng(1)) / 400 for w in copies]
    ax.bar(np.arange(4) + shift, missed, 0.36, color=color, label=t(f"c12_x_{routing}"))
    for i, v in enumerate(missed):
        ax.text(i + shift, v + 0.02, fmt(v, 0, pct=True), ha="center", fontsize=9.5)
ax.set_xticks(range(4), copies)
ax.set(ylim=(0, 1), xlabel=t("c12_x_dup_x"), ylabel=t("c12_x_dup_y"))
ax.legend(loc="upper left")
title(ax, t("c12_x_dup_title"), t("c12_x_dup_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** With a single copy, the 400 duplicates are found. With several copies and sales spread at random, the two instances of a sale
# often land on two different workers, who do not talk to each other: about half of the duplicates slip through with two copies, nearly nine
# out of ten with eight. Nothing reports the error: the program goes faster, and the result is wrong.
#
# The repair: send each sale to a worker chosen **from its number** (for example the remainder of the division by the number of copies). Two
# instances necessarily arrive at the same place, and nothing slips through any more.
#
# **Check.** At random, two instances meet at the same worker with probability $1/w$; so we expect to miss $1 - 1/w$ of the duplicates: 50%, 75%,
# 87.5%. The simulation finds these orders of magnitude.
#
# > **Key takeaway.** Before copying a filter, ask: "does it remember anything?" If so, data must be spread according to the key it remembers.
#
# ### Exercise B4 - A fork rather than two readings
#
# **Problem.** The settlement and the morning report each read and check the same sales. Draw a version that reads them only once. What is
# gained, what is lost?
#
# **Reminders.** A filter can feed several pipes.

# %%
d = Diagram(13.5, 4.4, title=t("c12_x_fork_title"), subtitle=t("c12_x_fork_sub"), scale=0.8)
first = c12.draw_chain(d, ["read_sales", "parse", "is_valid", "is_paid"], 2.4, x0=1.0, w=1.5, dx=1.95)
up = c12.draw_chain(d, ["add_terms", "compute_share", "total_by_venue"], 3.6, x0=8.95, w=1.45, dx=1.85)
down = d.box(8.95, 1.3, t("c12_f_count_by_channel"), w=1.45, h=0.95, kind="plum", fontsize=9)
d.arrow(first[-1], up[0], lw=2.4, color=AMBER, src="right", dst="left")
d.arrow(first[-1], down, lw=2.4, color=AMBER, src="right", dst="left")
c12.role_legend(d)
d.show()
venues, channels, read = c12.forked_run(lines)
same = venues == c12.settlement.run(lines) and channels == c12.report.run(lines)
print(t("c12_x_same", x=t("c12_yes" if same else "c12_no")))
print(t("c12_x_fork_print", a=fmt(2 * read, 0), b=fmt(read, 0)))

# %% [markdown]
# **Solution.**
#
# | | Two separate pipelines | A fork |
# |---|---|---|
# | Reading and checking | done twice | **done once** |
# | Same sales on both sides | not guaranteed if a sale arrives in between | **guaranteed** |
# | Failure of the report | no effect on the settlement | may stop both |
# | Schedules | each its own | necessarily shared |
# | Slow branch | no effect on the other | slows it down, if pipes are limited |
#
# **Check.** The results are identical, for half as many lines read.
#
# For Backbeat, the settlement is vital and the report is not. Reading 10,000 lines twice costs nothing: keeping two pipelines is reasonable.
# With tens of millions of lines, the fork becomes the obvious choice, with a "report" branch that is allowed to fail alone.
#
# > **Key takeaway.** Sharing a step saves work and **ties fates together**. Always ask: if one of the branches fails, what should the other do?
#
# ### Exercise B5 - Pipeline or not?
#
# **Problem.** For each need, say whether a pipeline fits, and suggest an alternative if not.
#
# 1. Transform the posters sent by the venues: resize, compress, add the logo, publish.
# 2. The purchase journey, where the customer goes back, changes seats, hesitates.
# 3. Import each week the programme of 150 venues, in different formats.
# 4. Handle a dispute: depending on the answers of the customer, the bank and the venue, what follows changes.
# 5. Continuously measure the website's response times and raise an alert when they degrade.
#
# **Reminders.** The style calls for distinct, ordered, one-way steps whose course is predictable.
#
# **Solution.**
#
# | Need | Pipeline? | Why, or which alternative |
# |---|---|---|
# | 1 | yes | clear steps, always in the same order |
# | 2 | no | a dialogue, with steps back: an ordinary module, driven by the interface |
# | 3 | yes, with a nuance | one pipeline per input format, then a common part; if each venue has its rules, plug-ins (chapter 13) |
# | 4 | no | unpredictable path: events or orchestration (chapter 15) |
# | 5 | yes | measurements, calculation, comparison with a threshold, alert: monitoring is often a pipeline |
#
# **Check.** The test: can the path be drawn **before** knowing the data? Yes for 1, 3 and 5. No for 2 and 4.
#
# > **Key takeaway.** It is not the size of the problem that decides, but its **shape**: a pipeline suits what flows.
#
# **Back to** [lecture 1](12_lecture_1_pipes_and_filters.ipynb) or [lecture 2](12_lecture_2_bottleneck_and_governance.ipynb).
