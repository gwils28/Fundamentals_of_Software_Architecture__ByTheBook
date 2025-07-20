# %% [markdown]
# # Chapter 4 - Lecture 1: what is an architectural characteristic?
#
# [Version française](../../fr/04_characteristics_defined/04_lecture_1_what_is_a_characteristic.ipynb)
#
# Backbeat's director has written his requirements: sell tickets, seat people, take payments, pay the venues their share. Two teams could
# follow them to the letter and deliver two pieces of software that have nothing in common. The first collapses at the first big sale
# opening. The second survives, but costs ten times more and needs six months to change a button. The **functions** are the same. What
# differs is the **qualities**, and nobody mentioned them.
#
# These qualities are called **architectural characteristics**. Finding them is the architect's job. This chapter teaches how to recognise
# them; the next one, how to draw them out of a need.
#
# Plan:
# 1. Two questions for one solution
# 2. Three criteria to recognise a characteristic
# 3. Design or structure?
# 4. The explicit and the implicit
# 5. Four families
# 6. Words that look alike
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 4. The texts, figures, code and data in this
# notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
from archkit import ch04_characteristics as c4
from archkit.diagrams import Diagram
from archkit.plotting import set_style
set_style()

# %% [markdown]
# ## 1. Two questions for one solution
#
# Software answers a problem, and that problem has two halves: *what must it do?* (the **domain**) and *with which qualities must it do
# it?* (the **characteristics**).

# %%
d = Diagram(14, 6.2, title=t("c4_sol_title"), subtitle=t("c4_sol_sub"))
domain = d.box(3, 4.2, t("c4_sol_domain"), w=5, h=1.7, kind="blue", fontsize=11)
char = d.box(3, 1.6, t("c4_sol_char"), w=5, h=1.7, kind="primary", fontsize=11)
solution = d.box(7.9, 2.9, t("c4_sol_solution"), w=2.6, h=1.7, kind="dark", bold=True, fontsize=13)
d.arrow(domain, solution, src="right", dst="left")
d.arrow(char, solution, src="right", dst="left")
for y, key in ((4.6, "team"), (2.9, "law"), (1.2, "tech")):
    d.arrow(d.box(12.2, y, t(f"c4_sol_{key}"), w=2.8, h=0.9, kind="ghost"), solution, src="left", dst="right")
d.show()

# %% [markdown]
# **Reading the figure.** On the left, the two halves of the problem. On the right, what else constrains the solution: the team, the budget,
# the law, what already exists. The architect shares the blue half with the business. The green half is theirs, because nobody else will
# stand up for it.
#
# ### Why this name?
#
# Other terms exist for the same idea. Words steer the discussion, so it is worth knowing what they suggest.
#
# | Term | What it suggests | Limit |
# |---|---|---|
# | **Non-functional** requirements | everything that is not a function | defined by a negation: hard to defend in a budget |
# | **Quality attributes** | an inspection at the end | suggests that quality can be added afterwards |
# | **Architectural characteristics** | what the structure must carry | less known, has to be explained |
#
# Richards and Ford prefer the third one. Try it in a meeting: "we still have some *non-functional* work to fund" and "we still have to fund
# *what will keep the site up on Saturday*" do not get the same answer. In your company, keep the word everybody already understands if you
# cannot change it: the idea matters more than the label.
#
# ## 2. Three criteria to recognise a characteristic
#
# Not everything that looks like a quality is an architectural characteristic. The book asks for three conditions together.
#
# 1. **It is outside the domain.** It says *how* to succeed, not *what* to do.
# 2. **It influences the structure.** Good design is not enough: it takes particular components, boundaries or deployments.
# 3. **It is critical or important for success.** Every characteristic has a cost, so we choose few of them.
#
# Let us sift ten sentences heard at Backbeat, at the stage where the company serves 150 venues.

# %%
c4.criteria_figure()

# %% [markdown]
# **Reading the figure.** Four sentences out of ten pass the three tests. The others are not worthless, they are handled elsewhere.
#
# - **HTTPS** is indispensable, but it is a matter of configuration. No boundary moves.
# - **Two cloud providers at once** would change the whole structure. But Backbeat's survival does not depend on it: it is a luxury. The
#   third criterion is mostly there to say no.
# - **Holding a seat for ten minutes** does affect the structure, as we saw with the race for a seat in chapter 3. It remains a business
#   rule all the same: it is already in the requirements.
#
# The verdict depends on the context. At the "club" stage, with a peak of 40 requests per second, a simple program is enough: the first
# sentence would fail the second criterion. A characteristic is never true in the absolute, it is true **for a system, at a given time**.
#
# ## 3. Design or structure?
#
# The second criterion is the trickiest one. When is it enough to write better code? Let us compare four ways to build Backbeat. The
# assumptions are invented, but of a plausible order of magnitude.
#
# | Construction | Assumption | Nature of the change |
# |---|---|---|
# | a single program | 16 requests in parallel, 40 ms each | starting point |
# | the same, tuned | 25 ms per request (index, cache, fewer round trips) | **design** |
# | copies, shared database | each copy adds its capacity, the database tops out at 4,000 requests per second | **structure** |
# | data divided by festival | each server has its own data, 10% of the capacity is lost in the distribution | **structure** |
#
# The initial computation fits on one line. A server that handles $w$ requests at a time, in $s$ seconds each, serves $w / s$ per second:
# $16 / 0.040 = 400$, then $16 / 0.025 = 640$ after tuning.

# %%
c4.capacity_figure()

# %% [markdown]
# **Reading the figure.** The dotted lines are the peaks of Backbeat's three stages.
#
# - **The "club" peak (40)** fits everywhere. Investing in structure would be a waste.
# - **The "network" peak (600)** is beyond the initial program (400). The tuned program (640) makes it, but only on paper: a machine that is
#   94% busy sees its queues soar. A second copy is already needed, hence a beginning of structure. That is why the first sentence of the
#   table is ticked for the second criterion.
# - **The "festival" peak (6,000)** is out of reach for these two, and *also* for the copies: from the seventh server on, the common
#   database is what blocks. Only another organisation of the data makes it, from 11 servers.
#
# This is what "influencing the structure" means: **no amount of good code** gets us over the last step.
#
# | | Acting through design | Acting through structure |
# |---|---|---|
# | Advantages | quick, local, reversible | pushes the limit a long way |
# | Drawbacks | hits a ceiling | expensive, hard to undo, adds possible failures |
# | When | we are only a little short | the goal exceeds the ceiling by a factor of 2 or more |
# | Trap | tuning without end | splitting before it is needed |
#
# **Security** shows this border well. Encrypting, hashing, checking permissions: that is design, and every system needs it. Isolating card
# processing in a separate service, with its own database: that is structure. The same quality may therefore be an architectural
# characteristic, or not. **Scalability**, on the other hand, always ends up touching the structure.
#
# *What the model ignores:* requests do not all cost the same, and well before 100% load, queues grow longer. The real limits are therefore
# lower.
#
# ## 4. The explicit and the implicit
#
# Some characteristics are written in the requirements: they are **explicit**. Others are not, because everybody thinks they are obvious:
# they are **implicit**.

# %%
c4.iceberg()

# %% [markdown]
# **Reading the figure.** The sentences under water are only spoken *after* the incident. It is up to the architect to say them before.
#
# The same word can move from one side to the other. In an internal management application, availability is implicit. In a contract with a
# festival that sets penalties per hour of downtime, it becomes explicit, with a figure. One simple question helps to bring the implicit to
# the surface: *"what would you be ashamed to read in the newspaper?"*
#
# | | Explicit | Implicit |
# |---|---|---|
# | Where it comes from | requirements, contract, law | knowledge of the business, experience |
# | Risk | being taken literally without being understood | being forgotten, then paid for dearly |
# | What to do | turn it into a measure | write it down, then have it approved |
#
# ## 5. Four families
#
# There is no official, complete list. The book sorts characteristics into families, which serve above all as a **checklist**: we go through
# them so as to forget nothing. Here are, for each one, a few members and the question they ask at Backbeat.

# %%
c4.families_figure()

# %% [markdown]
# **Reading the figure.** The **operational** and **cloud** families show when the system runs. The **structural** family shows when the
# code changes: it matters to developers, and hardly ever to the customer, which makes it hard to fund. The **cross-cutting** family gathers
# whatever fits in no box, and that is often where legal duties hide.
#
# A few neighbours deserve to be told apart:
#
# - **availability** (can one buy?) and **recoverability** (how long until we are back, and with which data?);
# - **extensibility** (adding a new function) and **configurability** (adjusting without touching the code);
# - **scalability** (serving a load that grows) and **elasticity** (following a sudden peak, then coming back down).
#
# This last distinction is vital for a ticket office: chapter 5 develops it.
#
# ### What about standards?
#
# The ISO/IEC 25010 standard offers a classification: performance, compatibility, usability, reliability, security, maintainability,
# portability, and functional suitability. The authors of the book set the last one aside: whether the software *does what it should*
# belongs to the domain, not to the architecture. Our first criterion reaches the same conclusion.
#
# | | Standard list | Home-made list |
# |---|---|---|
# | Advantages | quick start, vocabulary shared with a client or an auditor | speaks the language of the business, fits on one page |
# | Drawbacks | long, abstract, behind current practice | has to be built and maintained |
# | When | call for tenders, audit, first inventory | the team's daily work |
#
# ## 6. Words that look alike
#
# "The site is 97% available." Is that information? Let us simulate three systems that fail *exactly* as often. A purchase takes six
# requests there, 30 seconds apart: choose, hold, log in, pay, confirm, download.

# %%
c4.journeys_figure(np.random.default_rng(4))

# %%
rng = np.random.default_rng(4)
for system in ("outage", "blips", "loses"):
    failed = c4.failing(system, rng.uniform(0, c4.DAY_S, 4_000_000), rng).mean()
    print(t("c4_p_journey", name=t(f"c4_av_{system}").replace("\n", " "), fail=fmt(failed, 1, pct=True),
            ok=fmt(c4.journeys(system, rng), 0, pct=True)))

# %% [markdown]
# **Reading the figure.** In all three cases, about 3% of requests fail. And yet:
#
# - with **a single outage**, 97% of purchases go through without a hitch. The other customers see a closed site, and will come back;
# - with **90 small cuts**, almost one purchase in five is interrupted on the way;
# - the third system **always answers**: a tool that only checks that "the site is up" would display 100%. It still spoils one purchase in
#   six. It is *available* without being *reliable*.
#
# The second and third results can be found by hand. A purchase lasts $5 \times 30 = 150$ seconds, and a 30-second cut hits it if it starts
# within a window of $150 + 30 = 180$ seconds out of the 960 between two cuts: $1 - 180/960 \approx 81\%$. For random losses:
# $(1 - 0.031)^6 \approx 83\%$.
#
# **A nuance.** The single outage is not "better" for all that. If it falls during the opening of a festival, it ruins the day. The model
# assumes that purchases are spread over 24 hours, which works in its favour.
#
# An analogy from networks helps to remember the difference: the IP protocol carries packets without guaranteeing that they arrive; TCP,
# built on top, checks and sends again what is missing. The first is available, the second is reliable.
#
# ### Setting your own vocabulary
#
# Since the words are vague, they must be defined **together, once, in writing**. This is Eric Evans's idea of a *ubiquitous language*, from
# domain-driven design, applied here to qualities.

# %%
c4.word_figure()

# %% [markdown]
# **Reading the figure.** Everyone is right in their own trade, and nobody is talking about the same thing. The definition at the bottom no
# longer contains a single adjective: a population (95% of purchases), a threshold (2 s) and a condition (during an opening).
#
# Here is an extract from Backbeat's glossary at the "network" stage. The values are invented.
#
# | Word | Our definition | What we leave out |
# |---|---|---|
# | Performance | 95% of purchases confirmed in under 2 s, peak included | how fast images are displayed |
# | Availability | share of the purchases started that can be completed | "the server answers" |
# | Reliability | no paid purchase without a ticket, checked every night | late e-mails |
# | Deployability | a fix in production on the same day | how fast code is written |
#
# Chapter 6 will show how to measure these definitions, then how to check them automatically.
#
# > **Key takeaway.** An architectural characteristic is **outside the domain**, **touches the structure** and **matters for success**. The
# > most important ones are often those nobody mentions. A name is not enough: it takes a measurable definition, shared by the team.
#
# **Next:** [lecture 2, conflicts and the least worst architecture](04_lecture_2_conflicts_and_least_worst.ipynb).
