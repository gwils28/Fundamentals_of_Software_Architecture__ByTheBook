"""Chapter 21: when to decide, how decisions get lost, and a small toolbox for decision records.

The records of Backbeat are Markdown texts kept with the labels (one version per language); this
module parses them, checks them and draws their history. Every rate used in the simulations is
invented for teaching.
"""

import re
from collections import Counter
from dataclasses import dataclass, field

import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
from matplotlib.patches import Rectangle

from . import ch19_choosing as c19
from . import styles
from .i18n import t
from .plotting import BG, INK, INK2, NEUTRAL, PRIMARY, RED, SECONDARY, set_style, title


# ------------------------------------------------------------------ the last responsible moment
def expected_regret(weeks, stakes=200.0, noise=3.0):
    """Expected loss (k€) of choosing between two options after ``weeks`` of study.

    The real gap between the options is normal with standard deviation ``stakes``; each week brings one
    measurement of it, ``noise`` times more scattered than the gap itself. We take the option that looks best.
    """
    weeks = np.asarray(weeks, float)
    learnt = np.sqrt(weeks / (weeks + noise**2))
    return stakes * (1 - learnt) / np.sqrt(2 * np.pi)


def total_cost(weeks, stakes=200.0, noise=3.0, delay=4.0):
    """Regret plus the cost of making the teams wait (``delay`` k€ per week)."""
    return expected_regret(weeks, stakes, noise) + delay * np.asarray(weeks, float)


def best_week(stakes=200.0, noise=3.0, delay=4.0, horizon=60.0):
    weeks = np.linspace(0, horizon, 6001)
    return float(weeks[total_cost(weeks, stakes, noise, delay).argmin()])


def crossing_week(stakes=200.0, noise=3.0, delay=4.0, horizon=60.0):
    """Week when the cost of waiting catches up with the risk of being wrong."""
    weeks = np.linspace(0, horizon, 6001)
    return float(weeks[np.argmax(delay * weeks >= expected_regret(weeks, stakes, noise))])


# ------------------------------------------------------------------ Groundhog Day
QUESTION_RATE = {"technical": 0.05, "business": 0.03}   #: per decision and per month
MEETING_HOURS = 9.0       #: six people for an hour and a half
READING_HOURS = 0.5
WRITING_HOURS = 3.0       #: to write one record


def groundhog(written, months=36, runs=400, seed=21):
    """Cumulative hours spent (re)discussing decisions, one new decision per month, averaged over ``runs``.

    ``written``: kinds of justification recorded, among ``"technical"`` and ``"business"``. A question whose answer is
    written costs a reading; otherwise it costs a meeting.
    """
    rng = np.random.default_rng(seed)
    decisions = np.arange(1, months + 1)
    hours = np.full((runs, months), WRITING_HOURS if written else 0.0)
    for kind, rate in QUESTION_RATE.items():
        questions = rng.binomial(decisions, rate, (runs, months))
        hours += questions * (READING_HOURS if kind in written else MEETING_HOURS)
    return hours.mean(axis=0).cumsum()


# ------------------------------------------------------------------ e-mail or register
def spread(register, months=24, change=10, people=40, runs=300, seed=4):
    """Share of the staff that applies the decision in force, month by month.

    A decision is announced by e-mail at month 0 and replaced at month ``change``. Without a register, the text of the
    decision is in the e-mail; with one, the e-mail only links to it. Monthly rates: 3 % of the staff is replaced, 10 %
    looks the decision up again (in the mailbox, or in the register).
    """
    rng = np.random.default_rng(seed)
    knows = np.zeros((runs, people), int)                  # 0: nothing, 1: old version, 2: new version
    mailbox = np.zeros((runs, people, 2), bool)            # which of the two e-mails each person owns
    share = np.zeros(months)
    for month in range(months):
        current = 1 if month < change else 2
        if month in (0, change):
            read = rng.random(knows.shape) < 0.8
            mailbox[..., current - 1] = True
            knows[read] = current
        left = rng.random(knows.shape) < 0.03
        mailbox[left] = False
        knows[left] = 0
        look = rng.random(knows.shape) < 0.10
        if register:
            knows[look] = current
        else:
            both = mailbox.all(axis=2)
            pick = np.where(both, rng.integers(1, 3, knows.shape), mailbox[..., 0] + 2 * mailbox[..., 1])
            colleague = np.take_along_axis(knows, rng.integers(0, people, knows.shape), axis=1)
            found = np.where(pick > 0, pick, colleague)     # an empty mailbox: ask someone
            knows[look] = found[look]
        share[month] = (knows == current).mean()
    return share


# ------------------------------------------------------------------ architectural significance
FACTORS = ["structure", "characteristics", "dependencies", "interfaces", "construction"]
#: Decision -> factors it affects (Nygard's five factors).
DECISIONS = {
    "split": ("structure", "characteristics", "dependencies", "interfaces", "construction"),
    "grid": ("structure", "characteristics", "dependencies", "construction"),
    "event": ("structure", "characteristics", "dependencies", "interfaces"),
    "contract": ("dependencies", "interfaces"),
    "binary": ("characteristics", "interfaces", "construction"),
    "shared_lib": ("structure", "dependencies"),
    "pipeline_ci": ("characteristics", "construction"),
    "json_lib": (),
    "button": (),
    "sort": (),
}


# ------------------------------------------------------------------ decision records
SECTIONS = ["status", "context", "decision", "consequences", "compliance", "notes"]
STATES = ["proposed", "rfc", "accepted", "superseded"]
RECORDS = range(1, 11)


@dataclass
class Record:
    number: int
    title: str
    sections: dict = field(default_factory=dict)   #: section key -> text

    @property
    def state(self):
        """Status key, or ``None`` when it is not one of the four allowed words."""
        text = self.sections.get("status", "").lower()
        return next((s for s in STATES if text.startswith(t(f"c21_state_{s}").lower())), None)

    def _numbers(self, key):
        found = re.search(t(key) + r"\s+(\d+)", self.sections.get("status", ""), re.IGNORECASE)
        return int(found.group(1)) if found else None

    @property
    def supersedes(self):
        return self._numbers("c21_word_supersedes")

    @property
    def superseded_by(self):
        return self._numbers("c21_word_by")

    @property
    def month(self):
        """Months since the creation of Backbeat, read in the notes."""
        found = re.search(r"(\d+)\D+(\d+)", self.sections.get("notes", ""))
        return 12 * (int(found.group(1)) - 1) + int(found.group(2)) if found else None


def parse(text):
    """Read one record: a ``# number. title`` line, then ``## section`` blocks."""
    head, *blocks = re.split(r"^## ", text.strip(), flags=re.MULTILINE)
    number, title = re.match(r"# (\d+)\. (.+)", head).groups()
    names = {t(f"c21_sec_{s}").lower(): s for s in SECTIONS}
    sections = {}
    for block in blocks:
        name, _, body = block.partition("\n")
        sections[names.get(name.strip().lower(), name.strip())] = body.strip()
    return Record(int(number), title.strip(), sections)


def load(numbers=RECORDS):
    """The records of Backbeat in the current language: ``{number: Record}``."""
    return {n: parse(t(f"c21_adr_{n}")) for n in numbers}


def as_markdown(text):
    """Same record with discreet headings, to be shown inside a notebook as a quotation."""
    text = re.sub(r"^# (.+)$", r"**ADR \1**", text.strip(), flags=re.MULTILINE)
    text = re.sub(r"^## (.+)$", r"\n**\1**\n", text, flags=re.MULTILINE)
    return "\n".join("> " + line for line in text.split("\n"))


# ------------------------------------------------------------------ the linter
def _has_all_sections(r, book):
    return all(r.sections.get(s) for s in SECTIONS)


def _known_state(r, book):
    return r.state is not None


def _two_way_link(r, book):
    """Superseding is written on both records, and only an accepted record can be superseded."""
    if (r.state == "superseded") != (r.superseded_by is not None):
        return False
    if r.superseded_by and (r.superseded_by not in book or book[r.superseded_by].supersedes != r.number):
        return False
    return not r.supersedes or (r.supersedes in book and book[r.supersedes].superseded_by == r.number)


def _firm_voice(r, book):
    text = r.sections.get("decision", "").lower()
    return text.startswith(t("c21_word_we").lower()) and not any(w in text for w in t("c21_words_soft").split("|"))


def _states_a_drawback(r, book):
    return "(-)" in r.sections.get("consequences", "")


def _short_enough(r, book):
    return sum(len(s.split()) for s in r.sections.values()) <= 400


RULES = {"sections": _has_all_sections, "state": _known_state, "links": _two_way_link, "voice": _firm_voice,
         "drawback": _states_a_drawback, "length": _short_enough}


def lint(book):
    """``{number: [names of the broken rules]}``."""
    return {n: [name for name, rule in RULES.items() if not rule(r, book)] for n, r in book.items()}


def history(book):
    """Graph of replacements: an edge goes from the old record to the new one."""
    g = nx.DiGraph()
    g.add_nodes_from(book)
    g.add_edges_from((r.supersedes, n) for n, r in book.items() if r.supersedes in book)
    return g


def in_force(book, number):
    """Follow the replacements from ``number`` to the decision that applies today."""
    path = [number]
    while book[path[-1]].superseded_by:
        path.append(book[path[-1]].superseded_by)
        if len(path) > len(book):
            raise ValueError("the records supersede each other in a circle")
    return path


# ------------------------------------------------------------------ compliance of ADR 6: who touches which table
SERVICES = ["catalogue", "seating", "sales", "tickets", "settlement"]
OWNER = {"concerts": "catalogue", "prices": "catalogue", "seats": "seating", "orders": "sales", "payments": "sales",
         "tickets": "tickets", "payouts": "settlement"}
#: Queries seen in one day: (service, table, thousands). The last two touch the table of another service.
QUERIES = [("catalogue", "concerts", 310), ("catalogue", "prices", 220), ("seating", "seats", 480),
           ("sales", "orders", 95), ("sales", "payments", 60), ("tickets", "tickets", 80),
           ("settlement", "payouts", 12), ("settlement", "payments", 9), ("tickets", "orders", 41)]


def foreign_access(queries=None, allowed=()):
    """Fitness function of ADR 6: queries on a table owned by another service, minus the written exceptions."""
    return [(s, table, n) for s, table, n in queries or QUERIES
            if OWNER[table] != s and (s, table) not in allowed]


# ------------------------------------------------------------------ the most common answer
def popular_answer(draws=20_000, seed=8):
    """Draw projects at random, choose a style for each as in chapter 19, and count the answers.

    Each project has three driving needs, from 2 to 5 stars. Returns ``{style or None: share}``.
    """
    rng = np.random.default_rng(seed)
    count = Counter()
    for _ in range(draws):
        chars = rng.choice(len(c19.CHARS), 3, replace=False)
        need = {c19.CHARS[c]: int(level) for c, level in zip(chars, rng.integers(2, 6, 3))}
        count[c19.choose(need, ratings=_RATINGS).style] += 1
    return {s: n / draws for s, n in count.most_common()}


_RATINGS = {s: styles.ratings(s) for s in styles.STYLES}


# ------------------------------------------------------------------ drawings
def draw_mail(d, register):
    """The same decision told to three people: text in the e-mail, or link to a register (6.4 x 4.4 ``Diagram``)."""
    archi = d.person(0.8, 2.5, t("c21_mail_archi"))
    if not register:
        for y, key, kind in ((3.7, "c21_mail_v1", "danger"), (2.45, "c21_mail_v2", "primary"),
                             (1.2, "c21_mail_none", "neutral")):
            box = d.box(3.4, y, t(key), w=2.1, h=0.7, kind=kind)
            if kind != "neutral":
                d.arrow(archi, box, src="right", dst="left", ls="--")
            d.arrow(box, d.person(5.6, y - 0.05))
        return
    store = d.db(3.4, 0.95, t("c21_mail_reg"), w=2.2, h=1.4, kind="primary")
    d.arrow(archi, store, src="right", dst="left")
    for y, key in ((3.75, "c21_mail_link"), (2.55, "c21_mail_new")):
        box = d.box(3.4, y, t(key), w=2.1, h=0.65)
        d.arrow(box, d.person(5.5, y - 0.05))
        d.ax.plot([5.85, 6.25], [y - 0.05] * 2, color=NEUTRAL[500], lw=1.4)
    d.ax.plot([6.25, 6.25], [3.7, 0.95], color=NEUTRAL[500], lw=1.4)
    d.arrow((6.25, 0.95), store)
    d.arrow(archi, (2.3, 3.75), src="right", ls="--")


def draw_sheet(d):
    """An annotated decision record, on an 11 x 7 ``Diagram``."""
    d.zone(2.3, 3.5, 4.2, 6.8, kind="neutral", ls="-", fill=0.5)
    keys = [("t", "c21_sheet_t"), *((s, f"c21_sec_{s}") for s in SECTIONS)]
    for i, (key, name) in enumerate(keys):
        y = 6.35 - 0.95 * i
        added = key in ("compliance", "notes")
        box = d.box(2.3, y, t(name), w=3.7, h=0.72, kind="accent" if added else "primary", bold=True)
        d.text(4.95, y, t(f"c21_sheet_q_{key}"), ha="left", fontsize=10, color=INK)
        d.arrow((4.85, y), box, style="-")


#: History drawing: record -> lane.
LANES = {"structure": (1, 2, 6), "seat": (7, 9), "after": (3, 8), "venue": (4,), "money": (5, 10)}


def draw_history(book):
    """Timeline of the decisions, one lane per subject."""
    set_style()
    fig, ax = plt.subplots(figsize=(11.5, 4.8))
    colors = {"accepted": (PRIMARY[100], PRIMARY[600]), "superseded": (NEUTRAL[100], NEUTRAL[400]),
              "rfc": (SECONDARY[100], SECONDARY[600])}
    place = {}
    for lane, (name, numbers) in enumerate(LANES.items()):
        ax.axhline(-lane, color=NEUTRAL[200], lw=1, zorder=0)
        for n in numbers:
            face, edge = colors[book[n].state]
            x = book[n].month / 12 + 1
            place[n] = (x, -lane)
            ax.text(x, -lane, t(f"c21_h_{n}"), ha="center", va="center", fontsize=9,
                    color=INK2 if book[n].state == "superseded" else INK,
                    bbox=dict(boxstyle="round,pad=0.45", fc=face, ec=edge, lw=1.3), zorder=3)
    for old, new in history(book).edges:
        (x0, y0), (x1, y1) = place[old], place[new]
        ax.annotate("", (x1 - 0.36, y1), (x0 + 0.36, y0),
                    arrowprops=dict(arrowstyle="-|>", color=NEUTRAL[500], lw=1.6), zorder=2)
    ax.set_yticks([-i for i in range(len(LANES))], [t(f"c21_lane_{name}") for name in LANES])
    ax.set_xticks(range(1, 7))
    ax.set_xlim(0.7, 6.1)
    ax.set_ylim(-len(LANES) + 0.3, 0.9)
    ax.set_xlabel(t("c21_hist_x"))
    ax.grid(axis="y", visible=False)
    for i, state in enumerate(("accepted", "superseded", "rfc")):
        face, edge = colors[state]
        ax.scatter([], [], marker="s", s=80, fc=face, ec=edge, label=t(f"c21_state_{state}"))
    ax.legend(ncols=3, loc="upper right", bbox_to_anchor=(1.0, 1.1))
    title(ax, t("c21_hist_title"), t("c21_hist_sub"))
    fig.tight_layout()
    plt.show()


def draw_lint(book):
    """Table of the rules (columns) checked on each record (rows)."""
    set_style()
    result = lint(book)
    fig, ax = plt.subplots(figsize=(9.6, 5.4))
    for i, (n, broken) in enumerate(result.items()):
        for j, rule in enumerate(RULES):
            bad = rule in broken
            ax.add_patch(Rectangle((j - 0.47, i - 0.43), 0.94, 0.86, fc="#F2DAD8" if bad else PRIMARY[100], ec="none"))
            ax.text(j, i, t("c21_no" if bad else "c21_ok"), ha="center", va="center", fontsize=9,
                    color=RED if bad else PRIMARY[700], fontweight="bold" if bad else "normal")
    ax.set_xlim(-0.5, len(RULES) - 0.5)
    ax.set_ylim(len(result) - 0.5, -0.5)
    ax.set_xticks(range(len(RULES)), [t(f"c21_r_{r}") for r in RULES])
    ax.set_yticks(range(len(result)), [f"{n}" for n in result])
    ax.tick_params(length=0)
    ax.grid(False)
    ax.spines[:].set_visible(False)
    title(ax, t("c21_lint_title"), t("c21_lint_sub"))
    fig.tight_layout()
    plt.show()


def draw_access(allowed):
    """Who queries which table: own tables, written exceptions, violations."""
    set_style()
    tables = list(OWNER)
    fig, ax = plt.subplots(figsize=(9.6, 3.9))
    for i in range(len(SERVICES)):
        for j in range(len(tables)):
            ax.add_patch(Rectangle((j - 0.47, i - 0.45), 0.94, 0.9, fc=NEUTRAL[100], ec="none"))
    for service, table, n in QUERIES:
        i, j = SERVICES.index(service), tables.index(table)
        own = OWNER[table] == service
        color = PRIMARY[600] if own else (SECONDARY[600] if (service, table) in allowed else RED)
        ax.add_patch(Rectangle((j - 0.47, i - 0.45), 0.94, 0.9, fc=color, ec="none"))
        ax.text(j, i, n, ha="center", va="center", color=BG, fontweight="bold")
    ax.set_xlim(-0.5, len(tables) - 0.5)
    ax.set_ylim(len(SERVICES) - 0.5, -0.5)
    ax.set_xticks(range(len(tables)), tables, fontfamily="monospace")
    ax.set_yticks(range(len(SERVICES)), [t(f"c21_s_{s}") for s in SERVICES])
    ax.tick_params(length=0)
    ax.grid(False)
    ax.spines[:].set_visible(False)
    title(ax, t("c21_acc_title"), t("c21_acc_sub"))
    fig.tight_layout()
    plt.show()


def draw_tree(d):
    """Folders of the decision register with an example in each, on an 11 x 6.2 ``Diagram``."""
    rows = [("app", 1, None), ("common", 2, "e_common"), ("ticketing", 2, "e_ticketing"), ("radio", 2, "e_radio"),
            ("integration", 1, "e_integration"), ("company", 1, "e_company")]
    d.box(1.3, 5.8, t("c21_tree_root"), w=2.0, h=0.55, kind="dark", mono=True)
    trunk = {1: (0.8, 5.52), 2: (2.2, 4.62)}
    for i, (key, level, example) in enumerate(rows):
        y, x = 4.9 - 0.9 * i, 1.2 * level + 1.05
        kind = "primary" if level == 1 else "blue"
        box = d.box(x + 0.35, y, t(f"c21_tree_{key}"), w=2.0, h=0.55, kind=kind, mono=True)
        tx, ty = trunk[level]
        d.ax.plot([tx, tx, box.left[0]], [ty, y, y], color=NEUTRAL[400], lw=1.3, zorder=1)
        if example:
            d.text(5.4, y, t(f"c21_tree_{example}"), ha="left", fontsize=10, color=INK)
