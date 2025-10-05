"""Chapter 11: figures quoted in the notebooks."""
import numpy as np
import pytest

from archkit import backbeat
from archkit import ch11_modular_monolith as c11


def test_clean_code_follows_the_plan():
    code = c11.clean_code()
    graph = c11.module_graph(code)
    assert sorted(graph.edges) == sorted(backbeat.DEPENDENCIES)
    assert c11.private_access(code) == c11.undeclared(code) == c11.knot(graph) == []


def test_checks_find_the_breaches():
    code = c11.with_import(c11.clean_code(), "reporting.rules", "seating.store")
    assert c11.private_access(code) == [("reporting.rules", "seating.store")]
    assert c11.undeclared(code) == [("reporting", "seating")]
    assert c11.unknown_modules({**code, "utils.x": ""}, backbeat.MODULES) == ["utils.x"]
    looped = c11.with_import(c11.clean_code(), "pricing.rules", "orders.api")
    assert c11.knot(c11.module_graph(looped)) == ["orders", "pricing"]


def test_packages_stop_unplanned_links_but_not_private_ones():
    code = c11.clean_code()
    unplanned = c11.with_import(code, "seating.rules", "orders.store")
    private = c11.with_import(code, "orders.rules", "seating.store")
    assert c11.build("seating", unplanned, "monolithic") == "ok"
    assert c11.build("seating", unplanned, "modular") == "orders"
    assert c11.build("orders", private, "modular") == "ok"


def test_quoted_sorting_threshold():
    share = np.linspace(0, 1, 201)
    layered, modular = c11.folders_touched(share)
    assert share[np.argmax(modular < layered)] == pytest.approx(0.74, abs=0.006)


def test_quoted_erosion_run():
    _, _, graph, extra = c11.erosion("none", np.random.default_rng(5), months=6)
    assert (len(extra), len(c11.knot(graph))) == (4, 5)
    assert np.mean(list(c11.tests_to_rerun(backbeat.graph()).values())) == pytest.approx(0.41, abs=0.005)
    assert np.mean(list(c11.tests_to_rerun(graph).values())) == pytest.approx(0.65, abs=0.005)
    cost = c11.extraction_cost(graph, extra)
    assert cost["orders"] == (8, 1) and cost["notifications"] == (1, 0)


def test_control_limits_the_knot():
    size = {c: np.mean([c11.erosion(c, np.random.default_rng(s))[1][-1] for s in range(40)]) for c in c11.CONTROL}
    assert size["none"] > 8 > size["review"] > size["ci"]


def test_exercise_figures():
    points = c11.coupling_points(backbeat.graph())
    assert [m for m, p in points.items() if sum(p) > 5] == ["orders"] and sum(points["orders"]) == 7
    access = c11.table_access(c11.QUERIES)
    foreign = {k: v for k, v in access.items() if c11.OWNER[k[1]] != k[0]}
    assert foreign.pop(("orders", "seats")) == "w"
    assert len(foreign) == 4 and set(foreign.values()) == {"r"}
    assert c11.crossing_after_merge(c11.CALLS, ("orders", "seating")) == pytest.approx(0.446, abs=0.001)
