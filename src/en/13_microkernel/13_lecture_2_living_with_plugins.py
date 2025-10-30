# %% [markdown]
# # Chapter 13 - Lecture 2: living with plug-ins
#
# [Version française](../../fr/13_microkernel/13_lecture_2_living_with_plugins.ipynb)
#
# Lecture 1 built a core and its plug-ins. Now they have to live: where to put the data, what to deploy in the cloud, what
# goes wrong, how to detect it, and when to choose another style.
#
# Outline:
# 1. Data: who reads what
# 2. The cloud and distance
# 3. Why a single quantum
# 4. First risk: the volatile core
# 5. Second risk: dependencies between plug-ins
# 6. Governance: three automated checks
# 7. Teams
# 8. The scorecard, and when to choose the style
#
# *Reference: Richards and Ford, "Fundamentals of Software Architecture", 2nd edition, chapter 13. The text, figures,
# data and simulations of this notebook are original.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("en")
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from archkit import ch13_microkernel as c13
from archkit import styles
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, PLUM, RED, INK, INK2, PRIMARY
set_style()

# %% [markdown]
# ## 1. Data: who reads what
#
# A microkernel usually has **a single database**, read and written by the core. A plug-in needs data? The core **passes it
# as a parameter**. A plug-in may also have its own store, which it is the only one to read.

# %%
c13.fig_data()

# %% [markdown]
# **How to read it.** If the Arena plug-in read the sales table directly (red line), renaming a column would break the Arena.
# With 150 venues, nobody would dare to touch the schema any more. By going through the core, a table change only affects the
# core.
#
# **The trade-off.** You must guess what the plug-ins will need. Too little: they keep asking for one more field, and the
# contract moves. Too much: they are given the whole order, and the contract becomes a copy of the database. A good opening
# question: *what would we have to tell the venue over the phone for it to give its price?*
#
# ## 2. The cloud and distance
#
# A monolith offers few cuts for the cloud. Three options, to be read by looking for **where the network runs**.

# %%
c13.fig_cloud()

# %% [markdown]
# The third option is tempting: the core stays on the customer's site, and the plug-ins are updated in the cloud. But
# plug-ins are called often, and every call carries data. Let us measure, with 40 ms of work for the core and three possible
# distances (invented durations, but of a common order of magnitude).

# %%
calls = np.arange(1, 13)
fig, ax = plt.subplots(figsize=(8.6, 4.4))
for link, color, dy in (("over_internet", PLUM, 0), ("same_cloud", BLUE, 10), ("local", GREEN, -9)):
    p95 = [np.percentile(c13.sale_latency(k, link, np.random.default_rng(1)), 95) for k in calls]
    ax.plot(calls, p95, color=color, marker="o")
    ax.annotate(t(f"c13_link_{link}"), (12, p95[-1]), xytext=(8, dy), textcoords="offset points", color=color,
                va="center", fontsize=9.5)
ax.set(xlabel=t("c13_lat_x"), ylabel=t("c13_ms"), ylim=(0, 540), xlim=(0.5, 15.8), xticks=calls)
title(ax, t("c13_lat_title"), t("c13_lat_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **How to read it.** Within the same process, the number of calls is painless. Across the internet, a single call already
# moves the 95th percentile from 62 to about 113 ms, and twelve calls take it to almost half a second. The internal network
# remains bearable: about 89 ms for twelve calls.
#
# Two remedies: **group** the calls (a single one that returns price and code), or **do not wait** (an asynchronous message
# when the answer is not needed right away, for example to inform the venue).
#
# ## 3. Why a single quantum
#
# An architecture **quantum** is a part of the system that is deployed on its own and has its own operational qualities
# (chapter 7). One might think that remote plug-ins create several quanta. No: every request enters through the core. Let us
# check by adding servers to the plug-in only.

# %%
servers = np.arange(1, 11)
measured = [c13.remote_throughput(k, np.random.default_rng(2)) for k in servers]
fig, ax = plt.subplots(figsize=(8.6, 4.2))
ax.plot(servers[:8], servers[:8] / 0.040, color=AMBER, ls="--", lw=1.4)
ax.axhline(160, color=GREEN, ls="--", lw=1.4)
ax.plot(servers, measured, color=INK, marker="o")
ax.text(1.0, 166, t("c13_thr_core", n=160), color=GREEN, fontsize=9.5)
ax.text(6.9, 184, t("c13_thr_plugin"), color=AMBER, fontsize=9.5, ha="right")
ax.text(10, 146, t("c13_thr_real"), color=INK, fontsize=9.5, ha="right")
ax.set(xlabel=t("c13_thr_x"), ylabel=t("c13_thr_y"), ylim=(0, 215), xticks=servers)
title(ax, t("c13_thr_title"), t("c13_thr_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **How to read it.** Throughput first follows the capacity of the plug-in (25 sales per second and per server), then hits
# that of the core: 160. Beyond seven servers, we pay and gain nothing. The same goes for failures: if the core goes down, no
# plug-in can be reached. **The shared part imposes its limits on everything else.** The model is even generous: it assumes
# that the core is free while the plug-in works.
#
# ## 4. First risk: the volatile core
#
# The whole point of the style rests on a bet: *changes will fall into the plug-ins*. What happens if the bet is lost? Let us
# count, with invented costs: writing a change takes 1 day, testing a venue a quarter of a day. A change in a plug-in
# requires testing one venue; a change of the core, all of them. And one time out of two, the change of the core also
# modifies the contract: half a day more for each plug-in to adapt.

# %%
VENUES = 30
parts = np.linspace(0, 1, 21)
costs = np.array([c13.change_cost(p, VENUES, np.random.default_rng(3)) for p in parts])
flip = c13.tipping_core_part(VENUES)
fig, ax = plt.subplots(figsize=(8.6, 4.4))
ax.plot(parts, costs[:, 0], color=GREEN, marker="o")
ax.plot(parts, costs[:, 1], color=BLUE)
ax.axvline(flip, color=INK2, ls="--", lw=1)
ax.text(flip + 0.015, 1.0, t("c13_vol_flip", p=fmt(flip, 0, pct=True)), color=INK2, fontsize=9.5)
ax.text(0.02, 9.1, t("c13_one_function"), color=BLUE, fontsize=9.5)
ax.text(0.72, 10.8, t("c13_with_plugins"), color=GREEN, fontsize=9.5)
ax.xaxis.set_major_formatter(lambda x, _: fmt(x, 0, pct=True))
ax.set(xlabel=t("c13_vol_x"), ylabel=t("c13_vol_y"), ylim=(0, 17.5))
title(ax, t("c13_vol_title"), t("c13_vol_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **How to read it.** When nothing touches the core, a change costs 1.25 days instead of 8.5. The advantage melts as the core
# moves, and reverses around 49%. Beyond that, the microkernel is **worse** than the single function, because the contract
# multiplies the adaptations. The exact position depends on our costs; the existence of a tipping point does not.
#
# **What to do with a volatile core?** Look at *what* changes. A venue rule that leaked? Push it back into a plug-in. A whole
# part of the business that is still poorly understood? Wait for it to settle before freezing it. The business changes
# everywhere, all the time? This style is not the right one.
#
# ## 5. Second risk: dependencies between plug-ins
#
# A plug-in that depends only on the contract can be plugged and unplugged without consequence. But what happens when several
# plug-ins rely on the same library, each with its own version requirements? The core can often load only **one**. Suppose ten
# published versions, and plug-ins that each accept four in a row, drawn at random.

# %%
counts = np.arange(1, 16)
shares = [c13.common_version_share(k, np.random.default_rng(4)) for k in counts]
fig, ax = plt.subplots(figsize=(8.6, 4.2))
ax.bar(counts, shares, color=[GREEN if s > 0.5 else RED for s in shares], width=0.7)
for k, s in zip(counts, shares):
    ax.text(k, s + 0.02, fmt(s, 0, pct=True), ha="center", fontsize=8.5, color=INK2)
ax.yaxis.set_major_formatter(lambda x, _: fmt(x, 0, pct=True))
ax.set(xlabel=t("c13_dep_x"), ylabel=t("c13_dep_y"), ylim=(0, 1.1), xticks=counts)
ax.grid(axis="x", visible=False)
title(ax, t("c13_dep_title"), t("c13_dep_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **How to read it.** With three plug-ins, compatibility is already a coin toss (48%). With ten, it is almost impossible (2%).
# Reality is a little less gloomy, because publishers often target recent versions instead of drawing them at random. But the
# trend remains: this is the famous *dependency hell*, known to everyone who has installed many extensions in the same tool.
#
# | Situation | Answer |
# |---|---|
# | Two plug-ins share ten lines of code | duplicate them; ten copied lines are better than a link |
# | They share a real, stable notion | bring it into the contract, hence into the core |
# | Each wants its own version of a library | isolate: one loader, one process or one service per plug-in |
# | One makes no sense without the other | make them **one** plug-in, or declare the dependency and let the registry check it |
#
# ## 6. Governance: three automated checks
#
# A **fitness function** is a test that checks a quality of the architecture (chapter 6). Here are three of them, made for
# this style.
#
# ### Structure: who imports whom
#
# Rule: a plug-in imports only the contract, and the core imports no plug-in. We read the imports of a miniature code base in
# which two shortcuts have been slipped.

# %%
for rule, a, b in c13.structure_violations(c13.SOURCES):
    print(t("c13_viol", rule=t(f"c13_{rule}"), a=a, b=b))

# %% [markdown]
# ### Behaviour: contract tests
#
# A respected signature does not guarantee good behaviour. **Contract tests** ask every plug-in the same questions: amounts
# in whole cents? total never negative? same answer when asked twice? access codes all different? We run them on 60 requests,
# including edge cases (zero price, unknown zone).

# %%
subjects = {t(f"c13_v_{v}"): cls() for v, cls in c13.PLUGINS.items()}
subjects[t("c13_vendor_short")] = c13.VendorAdapter(c13.VendorTurnstile())
subjects[t("c13_beta")] = c13.BetaVenue()
reports = [c13.contract_report(p) for p in subjects.values()]
grid = np.array([list(r.values()) for r in reports], int)
fig, ax = plt.subplots(figsize=(8.2, 4.8))
ax.pcolormesh(grid, cmap=ListedColormap(["#F2DAD8", PRIMARY[100]]), edgecolors="white", lw=3, vmin=0, vmax=1)
for (i, j), ok in np.ndenumerate(grid):
    ax.text(j + 0.5, i + 0.5, t("c13_ok") if ok else t("c13_ko"), ha="center", va="center",
            color=PRIMARY[800] if ok else RED, fontweight="normal" if ok else "bold")
ax.set_xticks(np.arange(4) + 0.5, [t(f"c13_check_{c}") for c in reports[0]])
ax.set_yticks(np.arange(len(subjects)) + 0.5, list(subjects))
ax.invert_yaxis()
ax.tick_params(length=0)
ax.grid(False)
ax.spines[:].set_visible(False)
title(ax, t("c13_test_title"), t("c13_test_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **How to read it.** The unfinished plug-in fails on two points, as expected. More interesting: **Harbour Hall and City
# Arena, already in production, fail too**. A free guest ticket in the balcony receives the balcony discount, and its price
# becomes negative: Backbeat would owe the customer money! The defect was already in the single function of lecture 1. Nobody
# saw it, for want of asking all the venues the same question. We will fix it in the exercises.
#
# ### Time: the commit log
#
# No code analysis tool sees a volatile core: you have to look at **history**. Here is a simulated log of eighteen months.
# For nine months, all is well. Then the team gets into the habit of slipping rules into the core.

# %%
core, plugins = c13.commit_history(np.random.default_rng(5))
share = c13.core_share(core, plugins)
months, limit = np.arange(1, 19), 0.25
alarm = months[np.nanargmax(share > limit)]
fig, ax = plt.subplots(figsize=(8.8, 4.2))
ax.bar(months, core / (core + plugins), color=PRIMARY[200], width=0.75)
ax.plot(months, share, color=GREEN, marker="o")
ax.axhline(limit, color=RED, ls="--", lw=1.2)
ax.text(0.5, limit + 0.012, t("c13_churn_limit", p=fmt(limit, 0, pct=True)), color=RED, fontsize=9.5)
ax.axvline(9.5, color=INK2, ls=":", lw=1.2)
ax.text(9.3, 0.44, t("c13_churn_drift"), ha="right", fontsize=9.5, color=INK2)
ax.annotate(t("c13_churn_alarm", m=alarm), (alarm, share[alarm - 1]), xytext=(11.6, 0.46), fontsize=9.5,
            color=RED, ha="center", arrowprops=dict(arrowstyle="->", color=RED))
ax.yaxis.set_major_formatter(lambda x, _: fmt(x, 0, pct=True))
ax.set(xlabel=t("c13_churn_x"), ylabel=t("c13_churn_y"), xticks=months)
title(ax, t("c13_churn_title"), t("c13_churn_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **How to read it.** The bars give each month, the curve smooths over three months. The drift begins in the tenth month, and
# the alert is raised in the twelfth. Smoothing delays the alert a little, but avoids ringing for a single busy month (the
# sixth). The 25% threshold is by no means universal: it is chosen from the history of the project. And the alert accuses
# nobody, it opens a conversation: *which rule entered the core, and why?*
#
# ## 7. Teams
#
# The natural split follows that of the system: one team for the core, others for the plug-ins.

# %%
c13.fig_teams()

# %% [markdown]
# - **Stream-aligned** teams deliver the sale (the core) or the rules of the venues.
# - The **complicated-subsystem** team takes care of a specialised subject, here the access control equipment, behind the
#   contract. Nobody else needs to understand it.
# - The **enabling** team benefits from the style: an experiment is a plug-in that is connected for a few venues.
# - The **platform** team plays its usual role in a monolith: deployment, monitoring.
#
# **The trap:** the core team becomes a counter. If every plug-in waits for it to add one more field to the contract, the
# other teams stand in line. Once again it is the symptom of a contract that is too poor, or a core that is too volatile.
#
# ## 8. The scorecard, and when to choose the style

# %%
styles.scorecard("microkernel", compare="layered")

# %% [markdown]
# **Why these ratings?**
#
# - **Simplicity 4, minimal cost**: one deployment, one database. One point less than layers, because of the contract and
#   the indirection.
# - **Modularity, maintainability, deployability, evolvability at 3**: plug-ins isolate changes, *if* the change falls into a
#   plug-in. Our volatile core curve shows why it is not a 5.
# - **Responsiveness 3**: no network, and you can unplug what is not used.
# - **Scalability, elasticity, fault tolerance at 1**: everything goes through the core, hence through a single quantum.
# - **Mixed partitioning**: it is the only style that is both technical (core versus plug-ins) and by domain (one plug-in per
#   venue). The authors speak of **isomorphism** between domain and architecture when the shape of the problem and that of the
#   style match: "the same everywhere, except here" calls for a core and plug-ins.
#
# | Choose it if | Avoid it if |
# |---|---|
# | the same process varies by customer, country, venue, device | each customer has a different process |
# | the product is installed at the customer's and must adapt | load explodes and must be absorbed piece by piece |
# | third parties must be able to extend it | the business is still blurry: nobody knows what varies |
# | small team, small budget | availability requires isolating failures |
#
# **Well-known examples.** Development environments such as Eclipse, Jenkins and its extensions, Jira, browsers. And business
# applications: tax returns (each supplementary form is a plug-in) or insurance claims (each jurisdiction has its rules).
#
# **Alternatives.** For a few simple variants, a **configuration file** is enough: a tax rate is not a plug-in. A **rules
# engine** lets business experts write the rules, at the risk of creating a second language that nobody masters. At the other
# end, when the variants become real products, **separate services** (chapter 14) make each of them independent.
#
# **Perspectives.** The idea combines well with other styles: a domain service can be a small microkernel. That is
# Backbeat's path: the next chapter splits the application into services, and the venue plug-ins will follow the sales
# service.
#
# > **Key takeaway.** The microkernel is a bet on where changes will fall. It is won with a stable core, independent plug-ins
# > and a tested contract. It is monitored by looking at imports, behaviour and the history of commits. It remains a monolith:
# > simple and cheap, but limited by its core.
#
# **Next:** [exercises](13_exercises.ipynb), then
# [chapter 14, the service-based architecture](../14_service_based/README.md).
