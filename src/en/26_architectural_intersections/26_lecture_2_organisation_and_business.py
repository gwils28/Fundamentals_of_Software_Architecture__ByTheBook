# %% [markdown]
# # Chapter 26 - Lecture 2: teams, neighbours, enterprise, business and AI
#
# [Version française](../../fr/26_architectural_intersections/26_lecture_2_organisation_and_business.ipynb)
#
# [Lecture 1](26_lecture_1_technical_alignment.ipynb) stayed within the technique. Here we look up: the people who build, the systems next door, the rules of the parent company, the direction the business is taking, and the language models that everybody wants to plug in somewhere. The code can be perfect and the
# architecture fail for one of these reasons.
#
# Outline:
# 1. Teams: who must be brought together to change one thing?
# 2. No organisation is best everywhere
# 3. Integration: the neighbour that slows down
# 4. Enterprise: the rules of the group
# 5. Business: the situation changes the answer
# 6. Preparing for what we do not know
# 7. Generative AI: isolate, check, measure
# 8. AI as the architect's assistant
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 26. The texts,
# figures, data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch26_intersections as c26
from archkit.plotting import set_style, title, BLUE, GREEN, AMBER, RED, INK2, SECONDARY, NEUTRAL
set_style()

# %% [markdown]
# ## 1. Teams: who must be brought together to change one thing?
#
# Melvin Conway observed it as early as 1968: an organisation designs systems that copy its own communication structure. If the teams are the interface, the business logic and the database, we will get three layers, whatever the diagram says.
#
# Here is the same system, 15 pieces of code, with two ways of distributing the teams.

# %%
fig, axes = plt.subplots(1, 2, figsize=(13, 4.3))
c26.draw_org("layers", axes[0], t("c26_org_layers"))
c26.draw_org("domains", axes[1], t("c26_org_domains"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** "Allow a ticket to be exchanged" touches the interface, the rules and the database of Orders. On the left, three teams, three priority lists, three waits. On the right, only one.
#
# What if the architecture is split by domain, but the teams by layer? Each service then belongs to three teams: we pay for the services *and* the meetings. This is the most common misalignment. We can change the architecture, or change the teams *in order to* get the architecture we want: that is the **inverse Conway
# manoeuvre**.
#
# Skelton and Pais (*Team Topologies*) propose four types of team, useful to talk about it:
#
# | Type | Role | At Backbeat |
# |---|---|---|
# | Stream-aligned | delivers a domain from end to end | Orders, Tickets |
# | Platform | provides self-service tools | releases, monitoring |
# | Complicated-subsystem | carries a rare expertise | the in-memory grid of Seating |
# | Enabling | helps the others for a while, then leaves | accessibility, testing |
#
# ## 2. No organisation is best everywhere
#
# Some changes cross all the domains: a new visual identity, a new version of the database, a security rule. For them, the "interface" team was quite handy. Let us count the teams on average, according to the share of these changes.

# %%
share = np.linspace(0, 1, 101)
fig, ax = plt.subplots(figsize=(8.6, 4))
ax.plot(share, c26.mean_teams(share, "layers"), color=BLUE)
ax.plot(share, c26.mean_teams(share, "domains"), color=AMBER)
ax.axvline(1 / 3, color=INK2, ls=":", lw=1.2)
ax.text(0.03, 3.1, t("c26_org_layers"), color=BLUE)
ax.text(0.6, 4.05, t("c26_org_domains"), color=AMBER, ha="right")
ax.xaxis.set_major_formatter(lambda x, _: fmt(x, 0, pct=True))
ax.set(xlabel=t("c26_cross_x"), ylabel=t("c26_cross_y"), ylim=(0, 5.4))
title(ax, t("c26_cross_title"), t("c26_cross_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** Teams by domain win as long as less than a third of the changes are cross-cutting. That is the case for most products, not for all. This is a calculation that can be done **on one's own data**: take the last fifty changes and count the teams.
#
# The model counts teams, not how hard the exchanges are; and a platform team changes the picture, by absorbing part of the cross-cutting changes.
#
# **How to detect the misalignment?** We compare the dependencies of the code with the actual conversations: this is *socio-technical congruence* (exercise B1).
#
# ## 3. Integration: the neighbour that slows down
#
# The group asks that every purchase credit **loyalty** points in its central system. One more call, 100 ms. One day, this system answers in 10 seconds. Three ways of being connected:

# %%
c26.draw_integration()

# %% [markdown]
# Orders and Catalogue run in the same server, with 100 *threads*. It receives 40 programme pages and 20 purchases per second. The partner slows down for two minutes.

# %%
rng = np.random.default_rng(5)
fig, ax = plt.subplots(figsize=(9.4, 4.1))
ax.axvspan(120, 240, color=SECONDARY[100], lw=0)
ax.text(180, 0.92, t("c26_slow_window"), ha="center", color=SECONDARY[800], fontsize=9.5)
for design in ("wait", "timeout", "queue"):
    at, refused, is_page = c26.slow_partner(design, rng)
    during = (at >= 120) & (at < 240)
    print(t("c26_slow_row", name=t("c26_int_" + design), x=fmt(refused[during].mean(), 0, pct=True)))
    if design == "wait":
        ax.plot(*c26.refused_by_window(at[~is_page], refused[~is_page]), color=NEUTRAL[500], lw=1.4, ls="--")
        ax.plot(*c26.refused_by_window(at[is_page], refused[is_page]), color=RED, lw=2.4)
ax.text(252, 0.62, t("c26_slow_pages"), color=RED, fontsize=9.5)
ax.text(252, 0.5, t("c26_slow_buy"), color=NEUTRAL[500], fontsize=9.5)
ax.yaxis.set_major_formatter(lambda y, _: fmt(y, 0, pct=True))
ax.set(xlabel=t("c26_slow_x"), ylabel=t("c26_slow_y"), ylim=(0, 1), xlim=(0, 480))
title(ax, t("c26_slow_title"), t("c26_slow_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** The red curve is the "wait" version. Each purchase holds a thread for ten seconds; within seconds, they are all taken. From then on, a visitor who *only wants to read the programme* is refused one time out of two, because of a loyalty system they have never heard of. The other two versions refuse nobody.
#
# | Choice | Advantage | Price |
# |---|---|---|
# | Limit the wait | simple, protects the threads | what do we do when the delay expires? to be decided with the business |
# | Leave a message | no link with the outage | points credited later, a queue to run |
# | Partition (*bulkhead*) | the outage stays in its compartment | reserved capacity, hence sometimes unused |
# | Break the circuit (*circuit breaker*) | stops insisting, lets the neighbour recover | delicate settings |
#
# **Four questions before connecting**: is the neighbour as available as we are? can it withstand our load? who warns whom when the contract changes? and does this call **merge two quanta** (chapter 7)? If the call is synchronous, the answer to the last one is almost always yes.
#
# ## 4. Enterprise: the rules of the group
#
# A brilliant solution that ignores the standards of the house often ends up labelled "one-off", then replaced. The best is to keep a simple table up to date.

# %%
c26.draw_standards()

# %% [markdown]
# Notice the **three** statuses. Departing from a rule is allowed: sales do not go through the group's bus, the exception is explained in an ADR, with an end date. What costs a lot is the two red lines, which will be discovered during an audit.
#
# Standards have real advantages (security, people moving between teams, group purchasing) and real flaws (average for everyone, slow to change). The architect acts as a bridge: applying them, asking for well-argued exceptions, and making the rules evolve.
#
# ## 5. Business: the situation changes the answer
#
# The book speaks of **domain-to-architecture isomorphism**: the shape of the architecture must match the shape of the problem. A company cutting its budgets does not have the same needs as a company buying its competitors. Let us give weights to each situation and reread the stars of the book.

# %%
c26.draw_business()

# %% [markdown]
# **Reading.** Look at the outer columns: the modular monolith comes first when budgets are cut and joint last in full growth; microservices do almost the opposite. "Service-based" comes first only once, in a tie, but never drops below 2.9: that is what makes it a cautious choice when we do *not know* where the company is going.
#
# **Do not over-interpret.** The weights are invented, and an average hides a fatal flaw: a mark of 4.3 with one star in elasticity will not survive the festival opening. This table opens the discussion with management, it does not conclude it (chapter 19).
#
# **The misalignment is detected by asking the question twice a year**: "what has changed in the company?" Backbeat was bought; nobody told the architecture.
#
# ## 6. Preparing for what we do not know
#
# There is what we know we do not know ("how high will the peak be?") and what we **do not know we do not know**, such as an unexpected law or a sudden fashion. We cannot design for the latter.
#
# Barry O'Reilly offers a lead, **residuality theory**: submit the architecture to many imagined shocks, even far-fetched ones, and note what remains, the *residue*. In time, the architecture also withstands shocks that were *never considered*. Is this plausible? A toy model: 60 weak points; each shock hits 3; studying a shock repairs
# these 3 points; an unknown shock is survived if its 3 points are already repaired.

# %%
rng = np.random.default_rng(11)
studied = [0, 5, 10, 20, 30, 40, 60, 80]
fig, ax = plt.subplots(figsize=(8.8, 4.2))
for level, color, spot in ((0, NEUTRAL[500], (31, 0.3)), (1, BLUE, (31, 0.47)), (2, GREEN, (14, 0.86))):
    curve = [c26.surprise_survival(n, rng, level) for n in studied]
    ax.plot(studied, curve, color=color, marker="o")
    ax.text(*spot, t(f"c26_res_{level}"), color=color, fontsize=9.5)
    print(t(f"c26_res_{level}"), [fmt(v, 2) for v in curve])
ax.yaxis.set_major_formatter(lambda y, _: fmt(y, 0, pct=True))
ax.set(xlabel=t("c26_res_x"), ylabel=t("c26_res_y"), ylim=(0, 1), xlim=(-2, 84))
title(ax, t("c26_res_title"), t("c26_res_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** Everything depends on one assumption. If shocks, however different, often press on **the same points** (green), ten studied shocks are enough to survive more than half of the surprises. If they hit at random (grey), ten studied shocks are almost useless. Notice the end: at 80 shocks, random comes out ahead. When everything is
# concentrated, the rare points remain unrepaired for a long time.
#
# The favourable intuition: a strike, a storm, a heatwave or a cancelled star all lead to "refund massively and warn everyone". This model does not *prove* the theory; it shows on which condition it can work. And it forgets the cost of the repairs, which add complexity. Alternatives: evolutionary architecture (fitness functions), small steps,
# reversible decisions.
#
# ## 7. Generative AI: isolate, check, measure
#
# Backbeat wants to analyse customer messages, without leaving personal data in them. A large language model (*LLM*) can anonymise a text. But which one to choose, will it still be the best in six months, and what happens when it is wrong? We treat it as a **replaceable, fallible and measurable** component.

# %%
c26.draw_ai()

# %% [markdown]
# - **The interface** (abstraction): the rest of the system says "anonymise", never the name of a provider.
# - **The guardrail**: a simple and deterministic check of the output. In case of doubt, a person reviews it.
# - **The evaluation** (*evals*): examples labelled by hand, replayed at each change of model or instructions.
#
# Let us build the evaluation. No model is called here: three **stand-in engines**, made of rules, play the part of the candidates. The test bench, however, is real, and would work with real models.

# %%
fig, ax = plt.subplots(figsize=(7.6, 4.6))
texts = [plain for plain, _, _ in c26.messages()]
for (name, engine), color in zip(c26.ENGINES.items(), (AMBER, BLUE, RED)):
    hidden, kept = c26.evaluate(engine)
    ax.scatter(kept, hidden, s=170, color=color, zorder=3)
    side = -1 if kept > 0.5 else 1
    ax.text(kept + side * 0.05, hidden, f"{t('c26_ev_' + name)}\n{fmt(hidden, 0, pct=True)}, {fmt(kept, 0, pct=True)}", color=color,
            va="center", ha="right" if side < 0 else "left", fontweight="bold")
    print(t("c26_ev_guard", name=t("c26_ev_" + name), n=sum(c26.guard(engine(x)) for x in texts), total=len(texts)))
ax.add_patch(plt.Rectangle((0.9, 0.95), 0.15, 0.1, fc=GREEN, alpha=0.25, ec="none"))
ax.text(0.88, 1.0, t("c26_ev_goal"), color=GREEN, ha="right", va="center")
for axis in (ax.xaxis, ax.yaxis):
    axis.set_major_formatter(lambda v, _: fmt(v, 0, pct=True))
ax.set(xlabel=t("c26_ev_x"), ylabel=t("c26_ev_y"), xlim=(0, 1.05), ylim=(0, 1.05))
title(ax, t("c26_ev_title"), t("c26_ev_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading.** Engine C protects best (83%), while destroying almost everything we wanted to analyse (17% kept). Engine B keeps everything, but misses a third of the data: a first name absent from its list, a postal address, names in lower case. **A single number would have lied**; two are needed, and it is up to the business to say which
# compromise is acceptable.
#
# The guardrail lets all ten messages of each engine through, including those where a name remains: it can only check e-mail addresses and long numbers. A guardrail reduces a precise risk, it does not replace the evaluation.
#
# | Integrating an LLM | |
# |---|---|
# | When | language task, tolerable or reviewed error, verifiable result |
# | When not | exact calculation, irreversible decision, no data to evaluate with |
# | Costs to expect | latency, price per call, data leaving the company, answers that vary |
# | Alternatives | rules, a smaller specialised model, a person |
#
# ## 8. AI as the architect's assistant
#
# A model is useful to produce precise code, list forgotten risks, review an ADR, translate a diagram into a structure test. The authors of the book are more reserved about real decisions, such as "microservices or in-memory grid?". The reason is the very subject of this chapter: the answer depends on eight other intersections, which the model
# does not see unless we write them down for it.
#
# | Request | Usefulness | Precaution |
# |---|---|---|
# | "Which risks do you see in this diagram?" | a good starting list | discard the generic risks |
# | "Which trade-offs between orchestration and choreography *here*?" | good if the context is given | demand the opposing arguments |
# | "Write the test that forbids this import" | very good | check that the test fails when it should |
# | "Which style should I choose?" | low | the decision, and the responsibility, remain yours |
#
# A good use: asking it to **contradict** your decision, not to make it.
#
# > **Key takeaway.** Count the teams that an ordinary change brings together. Never let a neighbour hold your threads. Declare your gaps with the rules, with a date. Reread the architecture when the *company* changes, not only when the code changes. And treat a language model as a replaceable, checked and measured component.
#
# **Next:** [exercises](26_exercises.ipynb), then [chapter 27, the laws revisited](../27_laws_revisited/README.md).
