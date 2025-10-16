# %% [markdown]
# # Chapter 12 - Lecture 1: pipes and filters
#
# [Version française](../../fr/12_pipeline/12_lecture_1_pipes_and_filters.ipynb)
#
# Every night, Backbeat must pay the venues for the tickets sold during the day: read the sales, set aside damaged lines, find
# the venue's contract, compute the fee and the tax, add everything up. A series of steps, always in the same order, always in
# the same direction. This is exactly the shape of the **pipeline** style, also called **pipes and filters**.
#
# In this lecture, the pipeline is not just drawn: we build it and we run it.
#
# Outline:
# 1. Filters and pipes
# 2. The ancestor: the command line
# 3. The nightly settlement
# 4. In batches or streaming
# 5. Reusing filters
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 12. The text, figures, data and
# simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import subprocess
import tempfile
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch12_pipeline as c12
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, INK2
set_style()

# %% [markdown]
# ## 1. Filters and pipes
#
# The style has only two kinds of parts:
#
# - a **filter** does one thing to the data it receives. It knows neither the one before nor the one after. In general, it keeps
#   no memory from one record to the next;
# - a **pipe** carries data from one filter to the next, **in one direction only**.
#
# There are four types of filters.

# %%
d = Diagram(12.6, 3.2, title=t("c12_roles_title"), subtitle=t("c12_roles_sub"))
for i, role in enumerate(c12.ROLES):
    x = 1.65 + 3.1 * i
    b = d.box(x, 2.3, t(f"c12_r_{role}"), w=1.8, h=1.0, kind=c12.KIND[role], bold=True)
    if role != "producer":
        d.arrow((x - 1.5, 2.3), b, lw=2)
    if role != "consumer":
        d.arrow(b, (x + 1.5, 2.3), lw=2, ls=":" if role == "tester" else "-")
    d.text(x, 1.15, t(f"c12_role_{role}"), fontsize=10)
d.show()

# %% [markdown]
# - The **producer** is the starting point: it reads a file, a database, or receives a request. Nothing enters it through a pipe.
# - The **transformer** changes each record: it splits, computes, enriches. Functional languages call this `map`.
# - The **tester** asks a question and lets the record through, or not. It resembles the `filter` of functional languages (the
#   book, for its part, likens it to *reduce*).
# - The **consumer** ends the flow: it stores or displays.
#
# > **Intuition.** A water treatment plant: water comes in, goes through tanks that each do one thing, and never flows back. A
# > tank can be replaced without touching the others, provided the fittings keep the same diameter. In software, that diameter
# > is called a **contract**.
#
# Where does a filter end? At one task. If the word "and" is needed to describe it ("validates *and* computes the tax"), there
# should be two.
#
# ## 2. The ancestor: the command line
#
# This style is older than most of the others. Under Unix, the `|` character connects the output of one program to the input of
# the next. A famous anecdote, retold by the book, contrasts Donald Knuth, who writes some ten pages to count the most frequent
# words of a text, with Doug McIlroy, who gets the same result by chaining six commands.
#
# Let us try on our data: which three venues sell the most?

# %%
command = "cut -d ';' -f 2 sales.csv | sort | uniq -c | sort -rn | head -n 3"
print(t("c12_shell_cmd", cmd=command))
with tempfile.TemporaryDirectory() as folder:
    Path(folder, "sales.csv").write_text("\n".join(c12.sales_lines(10_000)) + "\n")
    print(subprocess.run(command, shell=True, cwd=folder, capture_output=True, text=True).stdout)

# %% [markdown]
# Five programs, none of which knows what a jazz venue is. `sort` does not even know that `uniq` exists. Their strength comes
# from a tiny contract shared by all: *lines of text*. This is **composition**: a few simple parts, countless assemblies.
#
# ## 3. The nightly settlement

# %%
c12.draw_settlement()

# %% [markdown]
# In Python, each filter is a function of a few lines, and a `|` sign connects them as in a terminal.
#
# ```python
# @tester(needs=["venue", "amount"])
# def is_valid(r):
#     return r["amount"] is not None and r["venue"] in TERMS
#
# settlement = read_sales | parse | is_valid | is_paid | add_terms | compute_share | total_by_venue
# ```
#
# Notice what the shape forbids: a tester answers *yes* or *no*, so it cannot return something else in place of the record. Let us
# run a night of 10,000 sales and look at what goes through each pipe.

# %%
result = c12.settlement.run(c12.sales_lines(10_000))
counts = {k: v for k, v in c12.settlement.counts.items() if k != "total_by_venue"}
fig, ax = plt.subplots(figsize=(8.8, 4))
roles = {f.name: f.role for f in c12.settlement.filters}
ax.barh(range(len(counts)), list(counts.values()), color=[c12.ROLE_COLOR[roles[n]] for n in counts])
for i, v in enumerate(counts.values()):
    ax.text(v + 80, i, fmt(v, 0), va="center", fontsize=9.5, color=INK2)
ax.set_yticks(range(len(counts)), [t(f"c12_f_{n}").replace("\n", " ") for n in counts])
ax.invert_yaxis()
ax.set_xlim(0, 11_200)
ax.set_xlabel(t("c12_records"))
ax.grid(axis="y", visible=False)
title(ax, t("c12_count_title"), t("c12_count_sub"))
fig.tight_layout()
plt.show()
for name, rejected in c12.settlement.rejected.items():
    print(t("c12_rejects", name=name, n=len(rejected)))

# %% [markdown]
# **Reading the figure.** The amber bars are the testers: 208 damaged lines, then 526 free invitations. Transformers never lose
# anything: the bar keeps the same length. If tomorrow "Valid?" sets aside 3,000 lines instead of 208, we will know at once
# **where** to look.
#
# The lines set aside are not erased: they go to a "to be checked" pile. A silent tester is one of the most costly mistakes of
# this style, because nobody notices what does not arrive.

# %%
fig, ax = plt.subplots(figsize=(8.8, 4))
left = np.zeros(len(result))
for key, color in (("due", GREEN), ("fee", BLUE), ("tax", AMBER)):
    values = np.array([line[key] for line in result.values()]) / 100_000
    ax.barh(list(result), values, left=left, color=color, label=t(f"c12_{key}"))
    left += values
ax.invert_yaxis()
ax.grid(axis="y", visible=False)
ax.set_xlabel(t("c12_keuro"))
ax.set_xlim(0, 135)
ax.legend(loc="center right")
title(ax, t("c12_settle_title"), t("c12_settle_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# Amounts are computed in **whole cents**, and the venue's share is obtained by subtraction. That way, the three pieces always add
# up exactly to the price paid: not a cent lost to rounding. A test checks it.
#
# ## 4. In batches or streaming
#
# The same filters can be run in two ways. **In batches**, each filter processes everything, then hands the whole over to the
# next. **Streaming**, each record travels alone to the end. Here is the real order of the operations, recorded during
# execution, for four records and three filters.

# %%
c12.draw_trace()

# %% [markdown]
# **Reading the figure.** The number in each cell is that of the record. Total work is the same: 12 operations. But when streaming,
# the first result comes out after 3 operations instead of 9. Above all, a single record is alive at any given moment, which
# changes everything for memory.

# %%
sizes = [300, 1000, 3000, 10_000, 30_000]
fig, ax = plt.subplots(figsize=(8.4, 4.2))
for batch, color, key in ((True, BLUE, "batch"), (False, GREEN, "stream")):
    peak = [c12.peak_memory_kb(n, batch) for n in sizes]
    ax.plot(sizes, peak, color=color, marker="o", label=t(f"c12_{key}"))
ax.set(xscale="log", yscale="log", ylim=(1, 60_000), xlabel=t("c12_mem_x"), ylabel=t("c12_mem_y"))
ax.set_xticks(sizes, [fmt(n, 0) for n in sizes])
ax.set_yticks([1, 10, 100, 1000, 10_000], [fmt(n, 0) for n in (1, 10, 100, 1000, 10_000)])
ax.minorticks_off()
ax.legend(loc="center right", bbox_to_anchor=(1, 0.45))
title(ax, t("c12_mem_title"), t("c12_mem_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** In batches, memory is proportional to the number of sales: a big festival evening can bring the program
# down. When streaming, it stays in the region of a few kilobytes, whatever the volume.
#
# | | In batches | Streaming |
# |---|---|---|
# | Memory | grows with volume | constant |
# | First result | at the end | almost at once |
# | Sorting, comparing with the average | natural | impossible without keeping everything |
# | Resuming after an error | rerun one step, its data is there | we must know where we were |
#
# In practice we mix them: batches of a few hundred records, processed as a stream.
#
# ## 5. Reusing filters
#
# Every morning, the sales department asks for sales by channel (web, mobile, box office). The first four filters already exist and
# do not know what they are used for. Only one is missing.

# %%
c12.draw_reuse()
for name, n in c12.report.run(c12.sales_lines(10_000)).items():
    print(t("c12_report_row", name=t(f"c12_{name}"), n=fmt(n, 0)))

# %% [markdown]
# ```python
# report = read_sales | parse | is_valid | is_paid | count_by_channel
# ```
#
# This is the **modularity** proper to this style: a filter is added, removed or replaced without touching the others. To compare
# two ways of computing the tax, just put one in place of the other.
#
# This freedom has a price, that of any shared code (chapter 3). If "Valid?" becomes stricter for settlements, the sales report
# changes too. A reused filter has **several clients**: it must be modified with the same care as a module's public door.
#
# > **Key takeaway.** A pipeline is a series of single-task filters connected by one-way pipes. Producer, transformer, tester,
# > consumer: a filter's type can be read from its arrows. Each pipe is a free measuring point. When streaming, memory no longer
# > depends on volume. And simple contracts let the same parts be reassembled for a new need.
#
# **Next:** [lecture 2, bottleneck, failures and governance](12_lecture_2_bottleneck_and_governance.ipynb).
