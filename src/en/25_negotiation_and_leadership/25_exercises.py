# %% [markdown]
# # Chapter 25 - Exercises
#
# [Version française](../../fr/25_negotiation_and_leadership/25_exercises.ipynb)
#
# Part A answers the discussion questions of the book (rephrased). Part B offers original exercises on Backbeat: **problem, reminders, solution, check, key takeaway**.
#
# | Exercise | Subject | Notion |
# |---|---|---|
# | A1 to A8 | Questions from the book | negotiation, 4 Cs, vision, meetings |
# | B1 | Ten minutes, but which ones? | quantifying a need |
# | B2 | Rewriting six sentences | the reason first, the question rather than the order |
# | B3 | "It must be lightning fast" | dividing the request |
# | B4 | Do we need a search engine? | demonstrating rather than discussing |
# | B5 | Saving a Monday | the team's time |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import matplotlib.pyplot as plt
from archkit import ch25_negotiation as c25
from archkit.plotting import set_style, title, BLUE, GREEN, AMBER, RED, NEUTRAL
set_style()

# %% [markdown]
# ## Part A - Questions from the book
#
# **A1. Why is negotiation so important for an architect?**
#
# Because the architect's decisions affect the work, budget and habits of others, who will challenge almost all of them. A sound decision that is imposed will be worked around; a negotiated decision
# will be defended by those who apply it.
#
# **A2. A stakeholder demands five nines although three are enough. Which techniques can be used?**
#
# In this order: gather information before the meeting; listen to the vocabulary and look for the interest; translate into minutes (five nines: 5 minutes per year; three nines: 86 seconds per day);
# divide, that is, keep the high level for the part that needs it; and only as a last resort, talk about cost and time.
#
# **A3. What can be derived from "I needed it yesterday"?**
#
# That **time to market** is the priority. So we propose a first useful and quick version, and avoid styles that take long to set up. The sentence is not a date, it is an architecture characteristic.
#
# **A4. Why is demonstration so effective?**
#
# It moves the debate from people to facts, it takes *our* environment into account (which no article can do), and it lets the other person change their mind without losing face. It also happens to prove you
# wrong, which is just as useful.
#
# **A5. What is the "divide and conquer" rule? Give an example.**
#
# A global requirement is split until we find the part that justifies it. Example: "all of Backbeat must withstand 6,000 requests per second" becomes "holding seats must withstand 6,000 requests per second for
# ten minutes, the rest 150". We can then choose an in-memory grid for the seats and nothing else.
#
# **A6. What are the 4 Cs of architecture?**
#
# **Communication**, **collaboration**, **clear**, **concise**. The first two say what to do, the last two how to do it.
#
# **A7. Why be both pragmatic and visionary?**
#
# Without vision, we pile up local solutions until we reach a dead end. Without pragmatism, we draw systems that nobody can build within the budget. The right balance: a clear direction, and steps that are each
# useful in themselves.
#
# **A8. How can we control the number of meetings we are invited to?**
#
# Ask for the agenda and the reason for the invitation; read the minutes when that is enough; come only for one's own item; go instead of the team rather than with it. And set the example: call few meetings, with an
# agenda, at times that do not cut the day.

# %% [markdown]
# ## Part B - Exercises on Backbeat
#
# ### Exercise B1 - Ten minutes, but which ones?
#
# **Problem.** Nadia only remembers one outage: ten minutes, at the opening. How many requests are lost in ten minutes, depending on the moment, at the "network" stage (40 requests/s ordinarily, 600 at the peak, which
# decays within minutes)? How many hours of an ordinary outage does that amount to? And at the "festival" stage?
#
# **Reminders.** Opening traffic follows $40 + 560\,e^{-x/300}$, with $x$ in seconds. We lose the area under the curve.

# %%
fig, ax = plt.subplots(figsize=(7.6, 3.9))
cases = [("day", None, NEUTRAL[400]), ("after", 600, AMBER), ("open", 0, RED)]
for i, (name, start, color) in enumerate(cases):
    lost = c25.lost_requests(start, 10)
    ax.bar(i, lost / 1000, color=color, width=0.55)
    ax.text(i, lost / 1000 + 4, fmt(lost, 0), ha="center", fontweight="bold")
ax.set_xticks(range(3), [t("c25_x_min_" + c[0]) for c in cases])
ax.set(yticks=[], ylim=(0, 200))
ax.grid(False)
title(ax, t("c25_x_min_title"), t("c25_x_min_sub"))
fig.tight_layout()
plt.show()
for stage in ("network", "festival"):
    print(t("c25_x_min_row", n=fmt(c25.lost_requests(0, 10, stage) / c25.lost_requests(None, 60, stage), 1)))

# %% [markdown]
# **Solution.** An outage at the opening costs about seven times more than on an ordinary day, the equivalent of 1.2 hours of downtime. At the "festival" stage, the equivalent rises to 3 hours. And this is only a
# minimum: on an ordinary day, customers come back; at the opening, they buy elsewhere.
#
# **What it changes in the negotiation.** Instead of "five nines all year round", we can commit to "no downtime during the two hours after an opening". That can be built: no release that day, capacity added the day
# before, team on site.
#
# **Check.** Exact area over 600 s: $40 \times 600 + 560 \times 300 \times (1 - e^{-2}) \approx 169{,}000$.
#
# > **Key takeaway.** A yearly average hides the moment that matters. Always ask: *when?*
#
# ### Exercise B2 - Rewriting six sentences
#
# **Problem.** Rewrite each sentence so that it opens the discussion.
#
# 1. "You must use events."
# 2. "That is a bad idea."
# 3. "We do not have time."
# 4. "I need this split by Friday."
# 5. "Everybody knows that NoSQL is faster."
# 6. "Not my problem, that is an implementation detail."
#
# **Reminders.** Reason before request; question rather than order; measurement rather than opinion.

# %% [markdown]
# **Solution** (some wordings among others).
#
# | # | Rewriting | Technique |
# |---|---|---|
# | 1 | "An e-mail outage blocked sales in March. If we go through an event, the sale no longer depends on it. What do you think?" | reason first |
# | 2 | "What happens in this diagram if the bank does not answer?" | let them find out |
# | 3 | "We have six weeks. Which of these two parts would already help the venues?" | divide |
# | 4 | "Inès, I let this split drag on and it blocks Settlement. Is it doable this week, or what do we postpone?" | ask for a favour, honestly |
# | 5 | "For our ticket search, let us measure both. Shall we agree on the test?" | demonstrate |
# | 6 | "I do not know this part. Show me, and let us see whether it touches a constraint." | stay close to the team |
#
# **Check.** Read each answer aloud, as if you were *receiving* it. Does it make you want to reply with information, or with a defence?
#
# > **Key takeaway.** A good negotiating sentence is recognised by what it makes possible: the other person can say something we did not know.
#
# ### Exercise B3 - "It must be lightning fast"
#
# **Problem.** The group that bought Backbeat demands that "the platform be lightning fast". a) Which questions do you ask? b) Three speed levels exist (1: fine, 2: fast, 3: lightning fast) and each level triples the
# cost. After discussion, browsing the programme must be at level 3, the purchase at level 2, the rest at level 1. Compute the relative cost of the two versions, with the flow sizes of the lecture.
#
# **Reminders.** Sizes: purchase 10, programme 8, venue pages 6, settlement 6, reporting 5. Cost = size $\times 3^{n-1}$.

# %%
speed = {"purchase": 2, "catalogue": 3, "venue_pages": 1, "settlement": 1, "reporting": 1}
everywhere = sum(size * 3**2 for size, _ in c25.FLOWS.values())
targeted = sum(c25.FLOWS[name][0] * 3 ** (level - 1) for name, level in speed.items())
print(t("c25_x_cost", a=everywhere, b=targeted, r=fmt(everywhere / targeted, 1)))

# %% [markdown]
# **Solution.** a) "Which page felt slow to you? On which phone? Compared with which site? After how many seconds does a customer give up?" We usually discover that "the platform" is *one* page. b) 315 against 119: 2.6
# times less.
#
# The gain is smaller than in the lecture (nearly 7), because the demanding part is bigger here. **The more concentrated the requirement, the more dividing pays off.**
#
# **Check.** $8 \times 9 + 10 \times 3 + 6 + 6 + 5 = 119$ and $35 \times 9 = 315$.
#
# > **Key takeaway.** If, after discussion, the requirement remains everywhere, it may well be real. Dividing is a question, not a way of saying no.
#
# ### Exercise B4 - Do we need a search engine?
#
# **Problem.** "Finding a customer's tickets is getting slow, we need a search engine", says a colleague. You suspect that the table lacks an index. Make the demonstration, with a budget of 1 ms per search.
#
# **Reminders.** Without an index, the database reads the whole table: time grows with the number of rows. An index is searched like a dictionary.

# %%
rows = [1_000, 10_000, 100_000, 500_000]
fig, ax = plt.subplots(figsize=(8.4, 4.1))
for indexed, color, key in ((False, BLUE, "no"), (True, GREEN, "yes")):
    ms = [c25.lookup_ms(n, indexed) for n in rows]
    ax.plot(rows, ms, color=color, marker="o")
    ax.text(rows[1], ms[1] * 2.2, t("c25_x_idx_" + key), color=color, ha="right")
ax.axhline(1, color=RED, ls="--", lw=1.4)
ax.text(1_000, 1.2, t("c25_x_idx_budget"), color=RED, ha="left", va="bottom", fontsize=9)
ax.set(xscale="log", yscale="log", xlabel=t("c25_x_idx_x"), ylabel=t("c25_demo_ms"), ylim=(5e-4, 60))
title(ax, t("c25_x_idx_title"), t("c25_x_idx_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** Without an index, the time is roughly proportional to the number of tickets, and the budget is exceeded before a few hundred thousand rows. With the index, it stays tiny and almost constant. One line of SQL is
# enough, where a search engine would have added a system to run and data to synchronise.
#
# **Honestly:** the experiment does not say that search engines are useless. To search for "gypsy jazz sunday" with typos, the index would be no help. It answers *this* question.
#
# **Check.** Redo the measurement with your own volumes. The values depend on the machine; the difference in slope does not.
#
# > **Key takeaway.** A ten-line demonstration, written before the meeting, often saves a quarter of work.
#
# ### Exercise B5 - Saving a Monday
#
# **Problem.** The Monday of the Settlement team contains four meetings: 10:00-10:30, 11:30-12:00, 14:30-15:30 and 16:30-17:00. a) How many hours of deep work are left? b) And if they are grouped? c) If you could remove
# only one, without moving anything, which one?
#
# **Reminders.** A block counts if it lasts at least 2 hours, minus 15 minutes to get going again. Lunch from 12:30 to 13:30.

# %%
monday = [(10.0, 10.5), (11.5, 12.0), (14.5, 15.5), (16.5, 17.0)]
print(t("c25_x_cal", b=fmt(c25.focus_hours(monday), 2), a=fmt(c25.focus_hours(c25.group(monday)), 2)))
for start, end in monday:
    kept = [m for m in monday if m != (start, end)]
    print(t("c25_x_cal_drop", h=t("c25_clock", h=int(start), m=f"{int(60 * (start % 1)):02d}"), x=fmt(c25.focus_hours(kept), 2)))

# %% [markdown]
# **Solution.** a) **None**: 2.5 hours of meetings wiped out an 8-hour day. b) 5 hours. c) Each of the four removals gives a block back, but the most profitable is the 14:30 one: it frees three hours in a row.
#
# **Check.** Draw the day: the gaps last 1 h, 1 h, 30 min, 1 h, 1 h and 1 h. None reaches 2 hours.
#
# > **Key takeaway.** Do not ask "how many hours of meetings?" but "**what is the longest free block?**"
#
# **Back to the lectures:** [lecture 1](25_lecture_1_negotiation.ipynb), [lecture 2](25_lecture_2_leadership.ipynb).
