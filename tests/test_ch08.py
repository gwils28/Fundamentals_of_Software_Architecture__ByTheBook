"""Chapter 8: figures quoted in the notebooks."""
import networkx as nx
import numpy as np
import pytest

from archkit import backbeat
from archkit import ch08_components as c8


def test_entity_trap_figures():
    by_entity, by_component = c8.allocate("entity"), c8.allocate("component")
    assert len(c8.STORIES) == 20 and len(by_component) == 11
    assert len(by_entity["order"]) == 10 and c8.actors_served(by_entity["order"]) == 3
    assert max(map(len, by_component.values())) == 3
    assert c8.collision_probability(by_entity) == pytest.approx(0.315)
    assert c8.collision_probability(by_component) == pytest.approx(0.10)


def test_workflow_misses_three_components():
    assert set(c8.COMPONENTS) - {c for _, c in c8.WORKFLOW} == {"publish_event", "settle_venues", "report_sales"}


def test_components_from_paths():
    components, orphans = c8.components_from_paths(c8.SOURCE_TREE)
    assert len(components) == 7
    assert orphans == ["backbeat/sales/discounts.py"]


def test_natural_split_and_granularity():
    g = c8.shared_data_graph(c8.RESPONSIBILITIES)
    groups = c8.natural_split(g)
    assert sorted(groups) == [["basket", "number", "validate"], ["charge", "receipt", "refund"], ["mail", "remind"],
                              ["pdf", "qr"]]
    assert c8.cross_links(g, groups) == 6 and g.number_of_edges() == 14


def test_reserved_pool_protects_the_counter_at_the_expense_of_the_web():
    one, two = (c8.counter_wait(s, np.random.default_rng(5)) for s in (False, True))
    assert one["counter"][1].max() == pytest.approx(16.8, abs=0.1)
    assert two["counter"][1].max() < 0.1
    assert one["web"][1].max() == pytest.approx(16.9, abs=0.1)
    assert two["web"][1].max() == pytest.approx(25.5, abs=0.1)


def test_hold_duration():
    late, idle = c8.hold_duration(10, np.random.default_rng(1))
    assert late == pytest.approx(0.048, abs=0.001) and idle == pytest.approx(4.5, abs=0.05)
    assert c8.hold_duration(5, np.random.default_rng(1))[0] == pytest.approx(0.25, abs=0.005)
    assert c8.hold_duration(20, np.random.default_rng(1))[1] == pytest.approx(8.6, abs=0.05)


def test_catalogue_reaches_six_modules():
    g = backbeat.graph()
    assert c8.impact_matrix(g)[:, list(g).index("catalogue")].sum() == 6


def test_demeter_moves_coupling():
    before, after = nx.DiGraph(c8.CONDUCTOR), nx.DiGraph(c8.LEAST_KNOWLEDGE)
    assert before.number_of_edges() == after.number_of_edges() == 5
    assert (before.out_degree("place_order"), after.out_degree("place_order")) == (5, 3)


def test_history_reveals_hidden_pair():
    commits, static = c8.commit_history(np.random.default_rng(4))
    pair, score = max(c8.change_coupling(commits).items(), key=lambda kv: kv[1])
    assert pair == {"hold_seats", "take_payment"} and pair not in static
    assert score == pytest.approx(0.43, abs=0.005)
