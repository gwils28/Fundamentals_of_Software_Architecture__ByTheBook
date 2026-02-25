# %% [markdown]
# # Chapter 21 - Lecture 2: the decision register
#
# [Version française](../../fr/21_architectural_decisions/21_lecture_2_decision_records.ipynb)
#
# A decision must be made in time, justified and easy to find ([lecture 1](21_lecture_1_deciding.ipynb)). The tool that brings these
# three qualities together is a modest one: a text file of one or two pages per decision, the **ADR** (*Architectural Decision
# Record*). Michael Nygard made it popular in 2011.
#
# We are going to read real Backbeat records, then write a small program that checks them and draws their history.
#
# Outline:
# 1. The anatomy of a record
# 2. A complete record
# 3. The life of a decision
# 4. The history of Backbeat in ten decisions
# 5. A record checker
# 6. Checking that the decision is followed
# 7. Where to store records, and what else they are good for
# 8. And what about generative artificial intelligence?
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 21. The text, records, figures and
# data of this notebook are original.*

# %%
from IPython.display import Markdown, display
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import matplotlib.pyplot as plt
from archkit import ch21_decisions as c21
from archkit.diagrams import Diagram, Sequence
from archkit.plotting import set_style, title, GREEN, INK, NEUTRAL, RED
set_style()
book = c21.load()

# %% [markdown]
# ## 1. The anatomy of a record

# %%
d = Diagram(11.6, 7, title=t("c21_sheet_title"), subtitle=t("c21_sheet_sub"))
c21.draw_sheet(d)
d.show()

# %% [markdown]
# Some advice, section by section:
#
# | Section | Good | Not so good |
# |---|---|---|
# | Title | "Hold seats in memory during openings" | "Seating", "Performance improvement" |
# | Status | "Accepted, supersedes 7" | "In progress", "Approved verbally" |
# | Context | the situation and the options, in a few sentences | the history of the project since the beginning |
# | Decision | "We will publish..." followed by the reasons | "I think we should..." |
# | Consequences | at least one drawback, accepted openly | a list of advantages |
# | Compliance | a dated check, automatic if possible | "The team will be careful" |
# | Notes | author, dates, approval | nothing: "it is in Git" |
#
# Why insist on the **affirmative voice**? Because "I think services would be better" does not even say whether the decision has been
# made. And why a mandatory drawback? It is the first law: if the record mentions none, nobody looked for it.
#
# If the analysis of the options is long, add an "Options" section. The template can be extended, on two conditions: it stays the same
# everywhere, and it stays short.
#
# ## 2. A complete record
#
# Here is decision 9, about the in-memory grid of [chapter 19](../19_choosing_a_style/README.md). Dates are counted from the creation
# of Backbeat.

# %%
display(Markdown(c21.as_markdown(t("c21_adr_9"))))

# %% [markdown]
# Look in this text for the answers to the questions that will be asked in two years:
#
# - *"Why didn't they take a bigger database?"* The limit was pushed back, not removed.
# - *"I heard there was a waiting room."* It is planned as a fallback, not forgotten.
# - *"Some seats were lost!"* The risk was known and accepted, by whom and when: it is written.
# - *"Can we switch the load test off?"* No, it is what proves that the decision holds.
#
# And here is decision 6, which gave the system its shape. Notice the last consequence: it says **what would make us change our mind**.

# %%
display(Markdown(c21.as_markdown(t("c21_adr_6"))))

# %% [markdown]
# ## 3. The life of a decision

# %%
d = Diagram(13.4, 4.6, title=t("c21_life_title"), subtitle=t("c21_life_sub"))
rfc = d.box(1.3, 2.6, t("c21_state_rfc").replace(" ", "\n", 1), w=2.2, h=1.0, kind="accent")
prop = d.box(5.2, 2.6, t("c21_state_proposed"), w=1.7, h=0.8, kind="blue")
acc = d.box(8.6, 2.6, t("c21_state_accepted"), w=1.7, h=0.8, kind="primary", bold=True)
sup = d.box(12.4, 2.6, t("c21_state_superseded"), w=1.7, h=0.8)
d.arrow(rfc, prop, t("c21_life_deadline"))
d.arrow(prop, acc, t("c21_life_yes"))
d.arrow(acc, sup, t("c21_life_change"))
d.arrow((4.7, 3.0), (5.7, 3.0), t("c21_life_edit"), curve=-1.3, text_offset=(0, 0.02))
d.arrow(rfc, acc, src="bottom", dst="bottom", curve=0.35, ls=":")
d.note(4.95, 0.45, t("c21_life_note"))
d.show()

# %% [markdown]
# - **Request for comments** (optional): a draft is circulated, with a **deadline**. Without a date, the discussion never ends.
# - **Proposed**: the text is ready, the approval is missing. It can still change.
# - **Accepted**: you can build. From here on, the decision is no longer rewritten. Only a dated clarification may be added, like the
#   exception of decision 6.
# - **Superseded**: another decision has taken over. Only an accepted decision can be superseded. The old one is **kept**, with the
#   number of the new one, and the other way round.
#
# **Who may accept?** This is an excellent conversation to have once, calmly. Three criteria serve as a starting point: the cost, the
# effect on other teams, security.

# %%
def needs_approval(hours, other_teams, security, hourly_rate=70, limit=5_000):
    """True when the architect may not approve the decision alone."""
    return hours * hourly_rate > limit or other_teams > 0 or security

for n, case in {3: (40, 0, False), 8: (300, 3, False), 10: (120, 1, True)}.items():
    print(f"{n:>2} | {t('c21_euros', v=fmt(case[0] * 70, 0)):>8} | {t('c21_state_proposed') if needs_approval(*case) else t('c21_state_accepted')}")

# %% [markdown]
# At 70 euros per hour (an invented rate), decision 3 costs 2,800 euros and affects a single team: its author can accept it. Decisions
# 8 and 10 must go through the "Proposed" status. What matters is not the limit, but that **everyone knows the rule before** they need
# it.
#
# ## 4. The history of Backbeat in ten decisions
#
# Each record says what it replaces. A program can therefore rebuild the history, like a family tree.

# %%
c21.draw_history(book)
for n in (1, 3, 7):
    print(t("c21_path", n=n, path=" -> ".join(str(k) for k in c21.in_force(book, n))))

# %% [markdown]
# **Reading the figure.** You can watch the company grow: the layers of the club, the modules of the network, the services of the
# festival. A newcomer understands in a minute that the database lock was not a mistake: it suited 600 requests per second, not 6,000. A
# superseded decision was often **right for its time**.
#
# This is why nothing is erased. Without record 7, someone will one day suggest "what about a lock in the database?", and the Groundhog
# Day meeting will start again.
#
# ## 5. A record checker
#
# A record is a structured text: a machine can check its **form**. Our small checker applies six rules. Let us add to the ten records
# draft number 11, written too fast.

# %%
display(Markdown(c21.as_markdown(t("c21_adr_draft"))))
c21.draw_lint({**book, 11: c21.parse(t("c21_adr_draft"))})

# %% [markdown]
# The draft fails on four points: compliance is missing; "In progress" is not a status; "I think we should probably" is not a decision;
# and it mentions no drawback, although a binary protocol has some (unreadable by eye, a more rigid contract). Exercise B2 rewrites it.
#
# Each rule takes one or two lines. Here is the one that checks links in both directions:

# %%
import inspect
print(inspect.getsource(c21._two_way_link))

# %% [markdown]
# > **What the checker does not see.** It knows that a drawback is mentioned, not whether it is the right one. It knows that the reason is
# > written, not whether it is true. It is a spell checker, not a reviewer. Plugged into the release process, it frees the human reviewers
# > for the substance.
#
# ## 6. Checking that the decision is followed
#
# The **Compliance** section turns an intention into a check. Decision 6 says: a table is read only by the service that owns it, except
# for written exceptions. Let us write this check on one day of the query log (invented data).

# %%
allowed = {("settlement", "payments")}
c21.draw_access(allowed)
for service, table, n in c21.foreign_access(allowed=allowed):
    print(t("c21_acc_line", service=t(f"c21_s_{service}"), table=table, n=n))

# %% [markdown]
# **Reading the figure.** Two cells are outside the rule. The Finance one is amber: the exception is written in the record, with its
# date. The Tickets one is red: nobody asked for it, and the day Sales changes the `orders` table, tickets will stop going out. What
# should be done? There are three ways out: go through the "purchase confirmed" event (decision 8), write a justified exception, or
# review the decision. **A red check opens a conversation, it does not point at a culprit.**
#
# | Check | Advantage | Limit |
# |---|---|---|
# | Automatic, at each release | immediate, never forgotten | only checks what can be coded |
# | Automatic, continuously in production | sees the real behaviour | comes after the fact |
# | Manual, on a fixed date | judges substance and intention | expensive, depends on people |
#
# ## 7. Where to store records, and what else they are good for

# %%
d = Diagram(11.4, 6.2, title=t("c21_tree_title"), subtitle=t("c21_tree_sub"))
c21.draw_tree(d)
d.show()

# %% [markdown]
# The question that files a record: **who needs to know about it?** A single application, all the applications, both sides of an
# exchange, or the whole company.
#
# | Where | Advantage | Drawback | Suits |
# |---|---|---|---|
# | In the code repository | the record changes with the code, usual review | non-developers have no access; where does a decision common to two applications go? | one application, one team |
# | In a repository for records only | one place, history kept | a little far from the code | several teams |
# | In a wiki | open to all, easy to search | a decision can be changed there without anyone noticing | varied readers |
#
# Tools exist to manage numbering and replacements; the book mentions *ADR Tools*, by Nat Pryce. A text template and the discipline of
# the single link are enough to start.
#
# **Three other uses:**
#
# - **Documenting the architecture.** A diagram says *how*. The set of records says *why*. The contexts, read one after the other,
#   describe the system piece by piece.
# - **Justifying a standard.** "Every service exposes its health": if nobody can fill in the Decision section with a real reason, the
#   standard probably does not deserve to exist. And a standard that is understood is followed much better.
# - **Understanding an existing system.** You do not write the hundred decisions of the past. Start with those that hurt: "why do these
#   services share a database?". Often nobody knows any more. The options are then analysed as if the decision had to be made, and you
#   discover that it is good, or that it is time to replace it.
#
# **When can you do without?** For a prototype thrown away in a month, or for decisions without reach (the five-factor test of lecture 1).
# A record for every detail produces a register nobody reads.
#
# ## 8. And what about generative artificial intelligence?
#
# Should you ask a language model "microservices or monolith?"? It will produce a plausible answer, fed by what is *most often* written on
# the subject. But an architecture decision depends on the context.
#
# Let us measure the gap between "frequent" and "suitable". Draw 20,000 projects at random, each with three driving needs, and apply the
# method of chapter 19.

# %%
shares = c21.popular_answer()
top = list(shares)[0]
fig, ax = plt.subplots(figsize=(9.4, 4.2))
for i, (style, share) in enumerate(shares.items()):
    ax.barh(i, 100 * share, color=GREEN if style == top else (RED if style is None else NEUTRAL[400]), height=0.64)
    ax.text(100 * share + 0.5, i, fmt(share, 0, pct=True), va="center", color=INK)
ax.set_yticks(range(len(shares)), [t(f"style_{s}") if s else t("c21_pop_none") for s in shares])
ax.invert_yaxis()
ax.set_xlim(0, 40)
ax.set_xlabel(t("c21_pop_x"))
ax.grid(axis="y", visible=False)
title(ax, t("c21_pop_title"), t("c21_pop_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Reading the figure.** In this simplified world, microservices are the most frequent answer. An adviser who always gave that answer
# would be right in 32% of the cases, and therefore wrong two times out of three. This is not a measurement of language models: a model
# given a good description of the context does better than a single answer. It illustrates a principle: **the most probable answer is not
# the suitable answer**.
#
# The authors of the book draw a measured position from their own trials: these tools have a lot of **knowledge**, but they lack the
# judgement that links a business priority to a technical trade-off. Their best use: **finding the trade-offs you have missed**.

# %%
s = Sequence([t("c21_ai_team"), t("c21_ai_archi"), t("c21_ai_model")], title=t("c21_ai_title"), subtitle=t("c21_ai_sub"),
             kinds=["primary", "primary", "neutral"], width=11.5)
s.call(0, 1, t("c21_ai_1")).work(1, t("c21_ai_2")).call(1, 2, t("c21_ai_3")).reply(2, 1, t("c21_ai_4"))
s.work(1, t("c21_ai_5")).call(1, 0, t("c21_ai_6")).reply(0, 1, t("c21_ai_7"))
s.show()

# %% [markdown]
# | Asking a model | Reasonable? | Why |
# |---|---|---|
# | "Which drawbacks are missing from this list?" | yes | each suggestion is checked; an error costs little |
# | "Read this record: what is unclear?" | yes | a fresh reader, always available |
# | "Which option should I choose?" | no | it knows neither your priorities nor what you forgot to tell it |
# | "Write the justification for this choice" | dangerous | a convincing text for a reason nobody had |
#
# **Three precautions.** Do your own analysis *first*, so as not to be influenced (chapter 22 measures this anchoring effect). Check every
# claim, especially figures and product limits. Do not send confidential information to an outside service without permission. And the
# record always carries the name of a **person** who answers for the decision.
#
# **Perspectives.** Well-written records are also excellent material for these tools: an assistant that can read the register answers "this
# question was settled by decision 9" instead of making something up. The quality of the context makes the quality of the answer.
#
# > **Key takeaway.** One record per decision: title, status, context, decision, consequences, plus compliance and notes. The decision says
# > **why**, the consequences say **what we lose**. Nothing is erased, it is superseded, with a link in both directions. A machine checks the
# > form and the application; judgement remains human.
#
# **Next:** [exercises](21_exercises.ipynb), then [chapter 22, analysing risk](../22_analyzing_risk/README.md).
