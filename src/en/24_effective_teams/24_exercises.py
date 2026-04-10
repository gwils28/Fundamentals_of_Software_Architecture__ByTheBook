# %% [markdown]
# # Chapter 24 - Exercises
#
# [Version française](../../fr/24_effective_teams/24_exercises.ipynb)
#
# Part A answers the discussion questions of the book (rephrased). Part B offers original exercises on Backbeat: **problem, reminders, solution,
# check, key takeaway**.
#
# | Exercise | Subject | Notion |
# |---|---|---|
# | A1 to A4 | Questions from the book | personalities, involvement, signs, lists |
# | B1 | What presence for the mobile app? | five factors |
# | B2 | Splitting 60 developers | process loss |
# | B3 | Until when should reinforcement be accepted? | Brooks's law |
# | B4 | List, procedure or machine? | checklists |
# | B5 | Writing a check that shortens a list | automation |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import ast
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch24_teams as c24
from archkit.plotting import set_style, title, BLUE, GREEN, AMBER, INK2
set_style()

# %% [markdown]
# ## Part A - Questions from the book
#
# **A1. What are the three types of architect personality, and which boundaries does each create?**
#
# The **control freak** decides everything: boundaries are too tight. The **armchair architect** stays too far from the code: boundaries are too loose.
# The **effective architect** sets boundaries suited to the team and removes obstacles. These are postures more than characters: one can slide from one
# to another within the same week.
#
# **A2. What five factors determine the level of involvement?**
#
# The **familiarity** of the members with each other, the **size** of the team, its **experience**, the **complexity** of the project and its **duration**.
# A small, senior, close-knit team on a simple, short project has little need of the architect.
#
# **A3. Give three signs of a team that has grown too big.**
#
# **Process loss** (merge conflicts, coordination that eats up time), **pluralistic ignorance** (unanimity on the surface), **diffusion of
# responsibility** (tasks fall between two stools). The first is measured in the history of the code, the other two are observed in meetings.
#
# **A4. Give three checklists that are useful to a development team.**
#
# **Code completion** (swallowed exceptions, log written, project conventions), **testing** (special characters, bounds, missing fields, extreme cases),
# **software release** (configuration, new libraries, database migrations). In all three, any item that a machine can check must end up in the machine.

# %% [markdown]
# ## Part B - Exercises on Backbeat
#
# ### Exercise B1 - What presence for the mobile app?
#
# **Problem.** The mobile app team has 9 developers. Half of them have already worked together, 30% are experienced, the project is rather simple (0.3 out
# of 1) and lasts 8 months. a) Which posture does the score recommend? b) The director adds offline sales: complexity rises to 0.9. What now? c) What would you
# really do?
#
# **Reminders.** Each factor goes from -20 to +20 along a straight line. Below -33: step back. Above +33: guide closely. In between: facilitate.

# %%
for complexity in (0.3, 0.9):
    scores = c24.involvement(c24.Team(known=0.5, size=9, senior=0.3, complexity=complexity, months=8))
    for factor, value in scores.items():
        print(t("c24_x_score", f=t("c24_f_" + factor).replace("\n", " "), v=fmt(value, 0)))
    total = sum(scores.values())
    print("=>", t("c24_x_total", v=fmt(total, 0), p=t("c24_p_" + c24.posture(total))), "\n")

# %% [markdown]
# **Solution.** a) The total is close to zero: **facilitate**, that is, be there without directing. b) It gains 24 points, without changing zone. c) Offline
# sales are exactly the kind of decision (what should be done with two tickets sold for the same seat?) that juniors should not face alone. Remain a facilitator
# day to day, and get **strongly involved on that single subject**.
#
# **Check.** Complexity: $-20 + 40 \times 0.3 = -8$, then $-20 + 40 \times 0.9 = +16$. The difference is indeed 24.
#
# > **Key takeaway.** The score doses the *average* presence. The real presence concentrates where a mistake is expensive.
#
# ### Exercise B2 - Splitting 60 developers
#
# **Problem.** At the "festival" stage, Backbeat has 60 developers. With the model of the lecture (30 useful hours, 1 hour per team mate, 1 link between each pair of
# teams), which team size gives the most useful hours? Why not make teams of two?
#
# **Reminders.** A team of $s$ people has $s(s-1)/2$ internal links. $k$ teams have $k(k-1)/2$ links between them.

# %%
sizes = np.arange(2, 31)
useful = np.array([c24.weekly_output(60, team=s) for s in sizes])
fig, ax = plt.subplots(figsize=(8.8, 4))
ax.plot(sizes, useful, color=BLUE, marker="o")
ax.scatter([sizes[useful.argmax()]], [useful.max()], marker="D", s=100, color=GREEN, zorder=4)
ax.set(xlabel=t("c24_x_split_x"), ylabel=t("c24_x_split_y"), ylim=(0, 1800))
title(ax, t("c24_x_split_title"), t("c24_x_split_sub"))
fig.tight_layout()
plt.show()
for s in (2, 5, 10, 20):
    teams = -(-60 // s)
    print(t("c24_x_split_row", s=s, k=teams, c=teams * c24.channels(s), o=fmt(c24.weekly_output(60, team=s), 0)))

# %% [markdown]
# **Solution.** The peak is around 5 people, with a comfortable range from 4 to 8. With teams of two, there are 30 teams and 435 pairs of teams to coordinate: the loss has
# moved from the inside to the outside.
#
# The model assumes a single link per pair of teams. If the architecture is tangled, each pair needs ten, and splitting brings nothing any more. **The architecture sets the
# price of the links between teams.**
#
# **Check.** By hand, for 12 teams of 5: $60 \times (30 - 4) = 1{,}560$, minus $2 \times 66 = 132$, that is 1,428 hours.
#
# > **Key takeaway.** Coordination cannot be removed, we choose where to put it. Splitting the teams without splitting the code only hides it.
#
# ### Exercise B3 - Until when should reinforcement be accepted?
#
# **Problem.** The 24-week project of the lecture has a team of 6. The director offers 4 people. Until which week should they be accepted, if they join the same team? Compare
# three learning times: 2, 8 and 12 weeks.
#
# **Reminders.** `finish_week(join, extra, ramp=...)` gives the finishing week. Without reinforcement: 24.

# %%
weeks = np.arange(0, 25)
fig, ax = plt.subplots(figsize=(8.8, 4.2))
for ramp, color, xy in ((2, GREEN, (8.4, 3.9)), (8, BLUE, (5.4, 1.9)), (12, AMBER, (0.1, -1.7))):
    gain = np.array([24 - c24.finish_week(s, 4, ramp=ramp) for s in weeks])
    ax.plot(weeks, gain, color=color, marker="o", ms=4)
    ax.text(*xy, t("c24_x_be_ramp", n=ramp), color=color)
    good = weeks[gain > 1e-6]
    print(t("c24_x_be_row", n=ramp, w=good.max() if len(good) else t("c24_x_be_never")))
ax.axhline(0, color=INK2, lw=1.2, ls="--")
ax.set(xlabel=t("c24_brooks_x"), ylabel=t("c24_x_be_y"), xlim=(-0.5, 24.5), ylim=(-3.6, 6.5))
title(ax, t("c24_x_be_title"), t("c24_x_be_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** With 8 weeks of learning, the limit is week 10. With 2 weeks, they can be accepted until week 20. With 12 weeks, the answer must be no from week 4.
#
# So the practical conclusion is not "never any reinforcement", but: **what can we do to shorten the learning time?** Up-to-date documentation, independent modules, an
# environment installed in an hour move the limit by ten weeks.
#
# **Check.** The three curves end at zero in week 24: reinforcement that arrives at the end no longer changes anything.
#
# > **Key takeaway.** Keeping an architecture tidy also earns the right to hire late.
#
# ### Exercise B4 - List, procedure or machine?
#
# **Problem.** For each situation, choose: checklist, procedure, automation, or nothing.
#
# 1. Create the database of a new festival: schema, then rights, then data, then verification.
# 2. Before merging: audit log written, error message understandable, "full house" case tried.
# 3. Check that the code is properly formatted.
# 4. Fill in the Friday timesheet, which nobody ever forgets.
# 5. Before the opening of a festival: bank contact reachable, alert thresholds raised, waiting page ready.
#
# **Reminders.** Dependent steps make a procedure. A frequent task that is never forgotten needs no list.

# %%
cases = [(["schema", "rights", "data", "check"], [("schema", "rights"), ("rights", "data"), ("data", "check")], ()),
         (["audit", "message", "full house"], [], ()),
         (["format"], [], ("format",)),
         (["bank contact", "thresholds", "waiting page"], [], ("thresholds",))]
for number, case in zip((1, 2, 3, 5), cases):
    print(number, t("c24_kind_" + c24.kind_of_list(*case)))

# %% [markdown]
# **Solution.** 1: **procedure**, and even a script. 2: **checklist**. 3: **machine**. 4: **nothing**, the list would be noise. 5: **checklist**, one item of which (the thresholds) can
# become automatic.
#
# **Check.** The programmed rule finds answers 1, 2, 3 and 5. It cannot answer "nothing": knowing that a task is never forgotten requires knowing the team.
#
# > **Key takeaway.** A list costs attention, the scarcest resource of the team. Keep it for what is independent, important and easy to forget.
#
# ### Exercise B5 - Writing a check that shortens a list
#
# **Problem.** After an incident, the team adds to its list: "do not use the local time of the server, always give the time zone". (A concert in Tokyo was announced for the day before.)
# Replace this item with code: report every call to `datetime.now()` without an argument.
#
# **Reminders.** `ast.walk` goes through the code; a call is an `ast.Call` node with `func`, `args` and `keywords`.

# %%
def naive_dates(source):
    calls = [n for n in ast.walk(ast.parse(source)) if isinstance(n, ast.Call)]
    return [c.lineno for c in calls
            if ast.unparse(c.func).endswith("datetime.now") and not (c.args or c.keywords)]

sample = """opens = datetime.now()
closes = datetime.now(tz=venue.timezone)
printed = dt.datetime.now()
"""
print(sample, naive_dates(sample))

# %% [markdown]
# **Solution.** The check reports lines 1 and 3, and lets line 2 through. Placed in continuous integration, it allows the item to be crossed off the list.
#
# **Limit.** It does not see `now = datetime.now; now()`. A simple check that catches most cases is better than one more line that nobody reads.
#
# **Check.** We saw it report two mistakes and ignore a correct call: both directions are tested.
#
# > **Key takeaway.** A good list **shrinks**. Each incident adds an item; each item is a request addressed to the machine.
#
# **Back to the lectures:** [lecture 1](24_lecture_1_boundaries_and_involvement.ipynb),
# [lecture 2](24_lecture_2_team_size_and_checklists.ipynb).
