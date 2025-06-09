"""Core checks: labels, number formatting, diagram layout, simulation, metrics, fr/en parity."""
import re
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import networkx as nx
import numpy as np
import pytest

from archkit import backbeat, i18n, metrics, sim, styles
from archkit.diagrams import Diagram, LayoutError

ROOT = Path(__file__).resolve().parent.parent


# ------------------------------------------------------------------ labels
def test_every_label_has_both_languages_and_same_fields():
    for key, val in i18n.labels().items():
        assert val["fr"].strip() and val["en"].strip(), key
        fields = [set(re.findall(r"{(\w+)[^}]*}", val[lang])) for lang in ("fr", "en")]
        assert fields[0] == fields[1], key


def test_format_numbers():
    i18n.set_lang("fr")
    assert i18n.fmt(0.125, 1, pct=True).replace("\u00a0", " ") == "12,5 %"
    i18n.set_lang("en")
    assert i18n.fmt(1234.5, 1) == "1,234.5"
    with pytest.raises(ValueError):
        i18n.set_lang("de")


# ------------------------------------------------------------------ diagrams
def test_strict_mode_rejects_overlapping_boxes(monkeypatch):
    monkeypatch.setenv("ARCHKIT_STRICT", "1")
    d = Diagram(6, 3)
    d.box(2, 1.5, "a", w=2)
    d.box(3, 1.5, "b", w=2)
    with pytest.raises(LayoutError, match="overlap"):
        d.check()


def test_text_is_shrunk_to_fit_its_box():
    d = Diagram(6, 3)
    d.box(3, 1.5, "a rather long label", w=2.0, fontsize=14)
    assert d.check() == []
    assert d._texts[0][0].get_fontsize() < 14


# ------------------------------------------------------------------ simulation
def test_queue_matches_erlang_c():
    rng = np.random.default_rng(0)
    arrivals = sim.poisson_arrivals(8, 20_000, rng)
    res = sim.fifo_queue(arrivals, rng.exponential(0.2, len(arrivals)), servers=2)
    wait = (res.start - res.arrivals).mean()
    assert wait == pytest.approx(sim.mmc_wait(8, 0.2, 2), rel=0.08)


def test_queue_with_capacity_rejects():
    res = sim.fifo_queue([0, 0, 0], [1, 1, 1], servers=1, capacity=2)
    assert res.rejected_share == pytest.approx(1 / 3)
    assert list(res.latency) == [1, 2]


def test_availability():
    assert sim.availability_series([0.99, 0.99]) == pytest.approx(0.9801)
    assert sim.availability_parallel([0.99, 0.99]) == pytest.approx(0.9999)
    assert sim.downtime_minutes(0.999) == pytest.approx(525.6)


def test_simulator_runs_in_time_order():
    s = sim.Simulator()
    s.at(2, s.note, "late")
    s.at(1, s.note, "early")
    assert s.run().log == [(1.0, "early"), (2.0, "late")]


# ------------------------------------------------------------------ metrics
def test_cyclomatic_complexity():
    src = "def f(x):\n    if x and x > 1:\n        return 1\n    for i in x:\n        pass\n"
    assert metrics.cyclomatic_complexity(src) == {"f": 4}


def test_lcom_counts_unrelated_groups():
    src = ("class A:\n    def a(self):\n        return self.x\n    def b(self):\n        return self.x\n"
           "    def c(self):\n        return self.y\n")
    assert metrics.lcom(src, "A") == 2


def test_coupling_and_cycles():
    g = metrics.imports_graph({"a": "import b", "b": "from a import x", "c": "import a"})
    assert metrics.coupling(g)["a"] == (2, 1)
    assert metrics.cycles(g) == [["a", "b"]]


# ------------------------------------------------------------------ shared data
def test_backbeat_graph_is_acyclic():
    assert nx.is_directed_acyclic_graph(backbeat.graph())
    assert set(backbeat.SERVICE_MS) == set(backbeat.MODULES)


def test_ratings_are_complete():
    assert styles.rating_matrix().shape == (9, 10)
    assert all(f"style_{s}" in i18n.labels() for s in styles.STYLES)


# ------------------------------------------------------------------ repository
def test_no_em_dash_in_repository():
    files = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT,
                           capture_output=True, text=True, check=True).stdout.splitlines()
    text = [f for f in files if f.endswith((".py", ".md", ".toml", ".ipynb")) and (ROOT / f).exists()]
    assert text
    assert [f for f in text if chr(0x2014) in (ROOT / f).read_text(encoding="utf-8")] == []


def test_fr_en_parity():
    res = subprocess.run([sys.executable, str(ROOT / "tools" / "build.py"), "--check"],
                         capture_output=True, text=True)
    assert res.returncode == 0, res.stdout
