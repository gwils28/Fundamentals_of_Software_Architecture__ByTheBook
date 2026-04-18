# %% [markdown]
# # Chapter 26 - Exercises
#
# [Version française](../../fr/26_architectural_intersections/26_exercises.ipynb)
#
# Part A answers the discussion questions of the book (rephrased). Part B offers original exercises on Backbeat: **problem, reminders, solution, check, key takeaway**.
#
# | Exercise | Subject | Intersection |
# |---|---|---|
# | A1 to A6 | Questions from the book | all |
# | B1 | Who should talk to whom? | teams |
# | B2 | Writing a structure test | implementation |
# | B3 | Is doubling the memory enough? | implementation, infrastructure |
# | B4 | The group's bus in the sale | integration, enterprise |
# | B5 | The alignment review | all |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import ast
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch26_intersections as c26
from archkit.metrics import cycles, imports_graph
from archkit.plotting import set_style, title
from archkit.sim import downtime_minutes
set_style()

# %% [markdown]
# ## Part A - Questions from the book
#
# **A1. How can we make sure that the implementation stays aligned with the architecture?**
#
# Three complementary means. **Explain** the goals, the components and the constraints, with their reasons. **Collaborate**: the architect takes part in the reviews and in the technical choices that affect a goal. **Automate**: structure tests (imports, cycles), fitness functions for operational characteristics. The first two prevent mistakes, the
# third catches them.
#
# **A2. Why must the infrastructure match the architecture? Give an example of misalignment.**
#
# Because operational characteristics arise from both together: a style *allows* elasticity, the machines *achieve* it. Example: microservices designed for peaks, on machines ordered through a form and delivered in two days. Another example: two copies of a service, for availability, placed by chance on the same physical machine.
#
# **A3. Give an example of teams misaligned with the architecture.**
#
# Five domain services, but an interface team, a server team and a database team. Each feature brings three teams together and each service has three owners, hence none. The opposite exists: teams by domain on a layered architecture, changing the same files and getting in each other's way at every release.
#
# **A4. Why does systems integration matter? Give an example.**
#
# Because a call also passes on the neighbour's flaws: slowness, outages, contract changes. Example: the purchase that waits for the loyalty system and ends up blocking the browsing of the programme (lecture 2). The misalignment comes here from a synchronous call between two systems whose availability and load are not comparable.
#
# **A5. What is domain-to-architecture isomorphism?**
#
# The match in shape between the problem and the solution. A domain made of successive steps suits the pipeline; a product with options, the microkernel; independent events, an event-driven architecture. It also applies to the situation of the company: a tight budget and an expensive style do not go together.
#
# **A6. Give an example of misalignment with the enterprise.**
#
# The Seating team writes a service in a third language whereas the group allows two. Technically, it is brilliant. But no other team can be on call for it at night, the security tools cannot read it, and the service is rewritten a year later. The right approach: ask for a justified and dated exception, or convince the group to broaden its rule.

# %% [markdown]
# ## Part B - Exercises on Backbeat
#
# ### Exercise B1 - Who should talk to whom?
#
# **Problem.** Backbeat's nine modules belong to five teams. Here are the pairs of teams that talk every week: Catalogue-Orders, Orders-Tickets, Orders-Settlement, Catalogue-Tickets. Compute the **congruence**: among the pairs whose code depends on each other, how many talk? What do you suggest?
#
# **Reminders.** A dependency between modules of two teams creates a need for conversation.

# %%
needed = c26.needed_talks()
fig, ax = plt.subplots(figsize=(7.4, 5.6))
c26.draw_congruence(needed, c26.TALKS, ax)
title(ax, t("c26_cg_title"), t("c26_cg_sub"))
fig.tight_layout()
plt.show()
print(t("c26_cg_row", x=fmt(c26.congruence(needed, c26.TALKS), 0, pct=True)))

# %% [markdown]
# **Solution.** Five pairs need it, three talk: 60%. Both silences concern **Seating**, on which Orders depends and which depends on Catalogue. That is where bad surprises are brewing: a format changes, nobody gives warning.
#
# Two remedies to choose from. *Get them talking*: a tested contract and a regular meeting. *Remove the need*: reduce the dependency. The Catalogue-Tickets conversation, without a dependency, is not a mistake: it may have a reason that the code does not know.
#
# **Check.** With the Orders-Seating and Catalogue-Seating conversations added, we get $5/5 = 100\%$.
#
# > **Key takeaway.** Compare two maps: that of the imports and that of the conversations. The gaps announce the incidents.
#
# ### Exercise B2 - Writing a structure test
#
# **Problem.** Without using the toolkit, write a function that reads source files and returns the list of forbidden imports. Apply it to the current code and to the governed code of Backbeat.
#
# **Reminders.** Python's `ast` module turns a text into a tree. An `import x` becomes an `ast.Import` node in it.

# %%
def forbidden_imports(sources, allowed):
    """Pairs (module, imported module) found in the sources and absent from ``allowed``."""
    found = set()
    for module, text in sources.items():
        for node in ast.walk(ast.parse(text)):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else []
            if isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module]
            found |= {(module, name) for name in names if name in sources}
    return sorted(found - set(allowed))


for sources in (c26.service_sources(c26.SHORTCUTS), c26.service_sources()):
    problems = forbidden_imports(sources, c26.ALLOWED)
    for a, b in problems:
        print(t("c26_x_rule", a=t("c26_s_" + a), b=t("c26_s_" + b)))
    for loop in cycles(imports_graph(sources)):
        print(t("c26_x_cycle", c=", ".join(t("c26_s_" + s) for s in loop)))
    if not problems:
        print(t("c26_x_clean"))
    assert problems == c26.forbidden(sources)

# %% [markdown]
# **Solution.** Four forbidden imports and a cycle of five components in the first case, nothing in the second. In practice, we put the call in the test suite: the build fails as soon as a shortcut appears, with the name of the file.
#
# **Check.** The `assert` statement compares our result with that of the toolkit. And above all: this test **fails** on the bad code. A structure test that we have never seen fail proves nothing.
#
# > **Key takeaway.** Fifteen lines are enough to protect a diagram. The longest part is agreeing on the allowed list.
#
# ### Exercise B3 - Is doubling the memory enough?
#
# **Problem.** After the crash of lecture 1, someone suggests bigger instances: 4, 8 or 16 GB instead of 2. Each basket weighs 20 kB, the program alone takes 0.5 GB, and each instance serves 2,000 buyers. How many buyers can we host? Is it a solution for the festival, where 300,000 buyers are expected?
#
# **Reminders.** Memory $= 0.5 + 20 \times 10^{-6} \times N$ (in GB).

# %%
for memory in (2, 4, 8, 16):
    top = c26.max_buyers(memory)
    print(t("c26_x_mem", gb=memory, n=fmt(top, 0), i=fmt(np.ceil(top / 2000), 0)))

# %% [markdown]
# **Solution.** 300,000 buyers would require 6.5 GB: with 8 GB, it fits (375,000). But there would be 150 instances, each with the same copy of 6 GB, i.e. 900 GB to store 6 GB of data. The partitioned cache needs 12, with two copies, plus the program.
#
# Growing the machines is nevertheless a **good temporary answer**: one line of configuration, right away. We must simply know that we are pushing the limit back without removing it, and write it down.
#
# **Check.** $20 \times 10^{-6} \times 300{,}000 = 6$ GB of baskets, and $150 \times 6 = 900$ GB.
#
# > **Key takeaway.** Always ask: "does this resource grow with the *total* load, or with the load *per instance*?" In the first case, adding instances does not help.
#
# ### Exercise B4 - The group's bus in the sale
#
# **Problem.** The group imposes its enterprise bus. Sales alone are available 99.95% of the time, the bus 99.9%, the loyalty system 99.5%. Compare a chained call during the purchase with a message kept on our side and passed on later. What do you answer the group?
#
# **Reminders.** The availabilities of a chain of calls multiply. 1% of downtime represents 87.6 hours per year.

# %%
own, bus, loyalty = 0.9995, 0.999, 0.995
for name, p in (("own", own), ("sync", c26.chain_through_bus(own, bus, loyalty, buffered=False)),
                ("msg", c26.chain_through_bus(own, bus, loyalty, buffered=True))):
    print(t("c26_x_bus", name=t("c26_x_bus_" + name), p=fmt(p, 2, pct=True), h=fmt(downtime_minutes(p) / 60, 1)))

# %% [markdown]
# **Solution.** The chained call takes downtime from 4.4 to 56.9 hours per year: thirteen times more, for loyalty points. The message kept on our side leaves sales untouched.
#
# **Answer to the group**: "We use your bus, but never *during* the purchase. The sale writes the event on its own side, a process passes it on to the bus. The points usually arrive within seconds." The standard is respected, and so is the quantum of the sale. This is a negotiation from chapter 25: the interest of the group is to receive the
# information, not to receive it synchronously.
#
# **Check.** $0.9995 \times 0.999 \times 0.995 \approx 0.9935$. Limit of the calculation: the message version assumes that the event is written in the same transaction as the sale (*outbox*), otherwise it can be lost.
#
# > **Key takeaway.** Complying with a standard and coupling to it are two different things.
#
# ### Exercise B5 - The alignment review
#
# **Problem.** Gather the checks of the chapter in a single table, with a measure and a limit per line. Which intersection do you deal with first? Which ones are missing?
#
# **Reminders.** A good check is computed without an opinion. The limit, on the other hand, is a decision.

# %%
c26.draw_review(c26.review(np.random.default_rng(5)))

# %% [markdown]
# **Solution.** Only one line is green: the time limit of the call to the partner. For the order, cross impact and urgency (chapter 22). The 53% of requests refused at the opening come first: the effect is immediate, the remedy (preparing the machines) simple, and the date known. Then the data exported out of the region, which is a legal risk. Then the
# imports: nothing breaks today, but everything slows down.
#
# **What is missing**: the business, the release practices and AI. Practices can be measured (time to production). AI is measured by its evaluations, if we have any. The business is not computed: it is *discussed*, twice a year, with management.
#
# **Check.** Change a piece of data (for instance `boot=20`) and watch the line move. A table that never changes is not plugged into reality.
#
# > **Key takeaway.** Alignment is not a state, it is a habit: few checks, computed often, looked at together.
#
# **Back to the lectures:** [lecture 1](26_lecture_1_technical_alignment.ipynb), [lecture 2](26_lecture_2_organisation_and_business.ipynb).
