# %% [markdown]
# # Chapter 21 - Exercises
#
# [Version française](../../fr/21_architectural_decisions/21_exercises.ipynb)
#
# Part A answers the discussion questions that the book asks for this chapter (rephrased here). Part B offers original exercises, which
# follow the plan **problem, reminders, solution, check, key takeaway**.
#
# | Exercise | Subject | Notion |
# |---|---|---|
# | A1 to A7 | Questions from the book | antipatterns, factors, sections, statuses |
# | B1 | Recognising the trap | three antipatterns |
# | B2 | Rewriting a draft | decision record |
# | B3 | Adding a rule to the checker | checking the form |
# | B4 | Is a prototype worth its €10k? | last responsible moment |
# | B5 | Investigating a decision nobody wrote down | existing system |

# %%
from IPython.display import Markdown, display
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch21_decisions as c21
from archkit.plotting import set_style, title, label_line, GREEN, BLUE
set_style()
book = c21.load()

# %% [markdown]
# ## Part A - Questions from the book
#
# **A1. What is the *Covering Your Assets* antipattern?**
#
# It means avoiding or putting off a decision for fear of being wrong. There are two ways out: deciding at the **last responsible
# moment**, when the cost of waiting catches up with the risk of error; and working with the development teams, who will quickly see
# whether the decision does not hold. The opposite trap is analysis paralysis: studying without ever deciding.
#
# **A2. How can you avoid email-driven architecture?**
#
# Keep each decision in **one place** (repository, wiki, shared folder). In the e-mail, write only the nature and the context of the
# decision, with a link, never the decision itself. Write only to the people who are really affected, and say why they are.
#
# **A3. Which five factors, according to Michael Nygard, make a decision architecturally significant?**
#
# It affects the **structure**, the non-functional **characteristics**, the **dependencies**, the **interfaces** or the **construction
# techniques**. One is enough.
#
# **A4. What are the five basic sections of a decision record?**
#
# Title, status, context, decision, consequences. The authors advise adding compliance and notes.
#
# **A5. In which section do you write the justification?**
#
# In the **Decision** section, right after the statement of the choice: it is the most valuable part of the record. The trade-off analysis
# finds its place in the Consequences.
#
# **A6. Without a separate "Options" section, where do you mention the other possibilities?**
#
# In the **Context**: the situation and the options considered go together. "Seating must hold a seat. This can be done with a lock in the
# database or in memory."
#
# **A7. In which cases should a decision stay "Proposed"?**
#
# When the architect cannot approve it alone. Three starting cases: its **cost** exceeds the agreed limit, it **affects other teams** or
# systems, it has consequences for **security**.

# %% [markdown]
# ## Part B - Exercises
#
# ### Exercise B1 - Recognising the trap
#
# **Problem.** Here are six sentences heard at Backbeat. Which antipattern (covering your assets, Groundhog Day, e-mail), or none? What do
# you suggest?
#
# 1. "We already chose the durable topic last year. But Paul has just arrived and he prefers direct calls."
# 2. "I asked for three more studies before choosing the grid. The opening is in five weeks."
# 3. "The rule? Search your messages, Nadia must have written it in the spring."
# 4. "We are waiting for Thursday's load test to settle the matter."
# 5. "I attached the complete decision, final version 3."
# 6. "The services are decoupled, that is why." "Yes, but what does it bring us?"
#
# **Reminders.** Covering your assets: nobody decides. Groundhog Day: a decision is made without saying why. E-mail: nobody knows where it
# is.
#
# **Solution.**
#
# | # | Diagnosis | Answer |
# |---|---|---|
# | 1 | Groundhog Day | send the link to decision 8; reopen it only if Paul brings a new fact |
# | 2 | Covering your assets | set the date of the decision, and plan the waiting room as a fallback |
# | 3 | E-mail | create the record, then answer with the link |
# | 4 | None | the wait has a date and brings information: this is the last responsible moment |
# | 5 | E-mail | "final version 3" alone proves that there are several copies |
# | 6 | Groundhog Day (in the making) | the business reason is missing |
#
# **Check.** The difference between 2 and 4 is not the duration. Ask the question: *what information are we waiting for, and when does it
# arrive?* In 4 there is an answer, in 2 there is none.
#
# > **Key takeaway.** Waiting is a respectable choice when you can say what you are waiting for.
#
# ### Exercise B2 - Rewriting a draft
#
# **Problem.** Draft 11 of lecture 2 says in substance: "the mobile application is slow, I think we should probably move to binary, it is
# faster and more modern". Which questions should you ask Tom, its author? Rewrite the record so that it passes every check.
#
# **Reminders.** A measured context, options, a firm voice, two reasons, a drawback, a check.

# %%
for key in ("draft", "fixed"):
    broken = c21.lint({11: c21.parse(t(f"c21_adr_{key}"))})[11]
    rules = ", ".join(t(f"c21_r_{r}").replace("\n", " ") for r in broken) or t("c21_x_none")
    print(t("c21_x_rules", name=t(f"c21_x_{key}"), rules=rules))
display(Markdown(c21.as_markdown(t("c21_adr_fixed"))))

# %% [markdown]
# **Solution.** The questions that led to this version:
#
# - *How slow?* 4 seconds, two thirds of them for the transfer. Without this measurement, the protocol might have changed nothing.
# - *What other options?* Compress, paginate. Pagination is ruled out for a precise reason.
# - *What does it bring?* Fewer visitors giving up.
# - *What do we lose?* Readability, and some flexibility in the contract.
# - *Who else is affected?* Two teams: the record therefore stays "Proposed".
#
# **Check.** The checker reports nothing any more. But the human review is what counts: one of the options mentioned is not discussed
# (compressing the text). A good reviewer will notice, and it may be the cheapest solution!
#
# > **Key takeaway.** "More modern" is never a reason. Writing the record was mostly useful for **asking the questions** that the draft
# > avoided.
#
# ### Exercise B3 - Adding a rule to the checker
#
# **Problem.** A record must mention at least **two** options in its context (the chosen solution and another one). Write a function that
# counts them, assuming that the list starts with "Options:" and that commas separate the options. Apply it to the ten records.
#
# **Reminders.** `book[n].sections["context"]` holds the text. Watch out for line breaks.

# %%
def count_options(record):
    """Number of options listed after the word "Options" in the context (0 when there is none)."""
    text = " ".join(record.sections["context"].split())
    _, found, tail = text.partition(t("c21_x_opts_word"))
    return len(tail.split(".")[0].split(",")) if found else 0

for n, record in {**book, 11: c21.parse(t("c21_adr_draft"))}.items():
    print(t("c21_x_opts", n=n, k=count_options(record)))

# %% [markdown]
# **Solution.** The ten records pass, with two or three options each. Draft 11 mentions none.
#
# **Check.** A check must fail at least once to be credible: it does on the draft. Its limits are visible: an option containing a comma
# would be counted twice, and "Options: do nothing, do it well" would pass easily.
#
# > **Key takeaway.** A rule about form is easy to get around. It is there to help people of good faith, not to police the others.
#
# ### Exercise B4 - Is a prototype worth its €10k?
#
# **Problem.** Go back to the model of lecture 1: €200k at stake, €4k per week of waiting, each week of study gives a measurement three
# times more scattered than the gap to be measured. A prototype costs €10k, but its measurements are twice as precise (scatter of 1.5).
# Should you build it? And if only €40k is at stake?
#
# **Reminders.** `c21.total_cost(weeks, stakes, noise, delay)` and `c21.best_week(...)`.

# %%
weeks = np.linspace(0, 20, 201)
fig, axes = plt.subplots(1, 2, figsize=(12, 4.3))
for ax, stakes in zip(axes, (200, 40)):
    for key, noise, fixed, color in (("study", 3.0, 0, BLUE), ("proto", 1.5, 10, GREEN)):
        y = c21.total_cost(weeks, stakes, noise) + fixed
        best = c21.best_week(stakes, noise)
        low = c21.total_cost(best, stakes, noise) + fixed
        ax.plot(weeks, y, color=color)
        ax.scatter([best], [low], color=color, s=60, zorder=4)
        label_line(ax, weeks[-1], y[-1], t(f"c21_x_{key}"), color=color, dy=7 if key == "proto" else -7)
        print(t("c21_x_stakes", s=stakes), "|", t("c21_x_proto_line", name=t(f"c21_x_{key}"), w=fmt(best, 1), c=fmt(low, 0)))
    ax.set_xlim(0, 27)
    ax.set_ylim(0, 110)
    ax.set_xlabel(t("c21_lrm_x"))
    title(ax, t("c21_x_stakes", s=stakes), t("c21_x_proto_sub"))
axes[0].set_ylabel(t("c21_lrm_y"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** With €200k at stake, the total goes from €52k to 41k: the prototype is justified. With €40k, it costs more than it brings
# (21 against 14): decide almost at once, with what you know.
#
# **Check.** In week 0, the two curves are exactly €10k apart: the price of the prototype, before it has taught anybody anything.
#
# > **Key takeaway.** "Let us build a prototype" is not always the wise answer. It is justified when the stakes are high **and** it teaches
# > clearly faster than thinking does.
#
# ### Exercise B5 - Investigating a decision nobody wrote down
#
# **Problem.** At Backbeat, three services use a common library that computes prices. Every price change forces the three to be released on
# the same day. There is no record; the author has left. Someone suggests turning it into a service. How would you proceed?
#
# **Reminders.** Do not blame the past: redo the analysis as if the decision had to be made today.
#
# **Solution.**
#
# 1. **Look for traces.** The history of the code shows that the library was created just after a failure of the internal network.
#    Hypothesis: the calculation had to work without any outside call.
# 2. **Redo the analysis of the options.**
#
# | Option | Gain | Loss |
# |---|---|---|
# | Keep the library | calculation in memory, no network failure | releases tied together at each change |
# | Turn it into a service | a price changes in a single place | one more network call per basket, a possible failure |
# | Keep the calculation, move the **prices** out into data | a price changes without a release | the formula itself is still shared |
#
# 3. **Measure.** Of the last twenty changes, how many touched the formula, and how many only the prices? If eighteen only touched the
#    prices, the third option answers the pain, without a new service.
# 4. **Write the record**, with the "Accepted" status if the existing state is confirmed, and note honestly: "original decision not
#    documented, reconstructed".
#
# **Check.** The record must answer the initial question: "why a library?". Even if nothing changes, the investigation was useful: the next
# person will not have to do it again.
#
# > **Key takeaway.** In an existing system, a record is not one more formality: it is a chance to find out whether an old decision is still
# > a good one.
#
# **Back to** [lecture 1](21_lecture_1_deciding.ipynb) or [lecture 2](21_lecture_2_decision_records.ipynb).
