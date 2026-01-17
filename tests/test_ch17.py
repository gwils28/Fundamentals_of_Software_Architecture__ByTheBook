"""Chapter 17: figures quoted in the notebooks."""
import numpy as np
import pytest

from archkit import ch17_orchestrated_soa as c17


def rng(seed):
    return np.random.default_rng(seed)


def test_a_sale_crosses_the_bus_24_times():
    bus = c17.run_workflow("SellTicket")
    assert (len(bus.trace), bus.messages) == (12, 24)
    assert set(c17.LAYER) == set(c17.WORKFLOWS) | set(c17.NEEDS)
    assert [round(c17.bus_capacity(m)) for m in (24, 12, 4)] == [167, 333, 1000]


def test_latency_at_low_load_and_under_the_campaign():
    p95 = {m: np.percentile(c17.bus_latency(40, rng(1), messages=m)[1], 95) for m in (24, 2)}
    assert p95[24] == pytest.approx(0.41, abs=0.01) and p95[2] == pytest.approx(0.30, abs=0.01)
    start, took = c17.bus_latency(30, rng(2), duration=120, background=(3600, 40, 80))
    assert np.median(took[start < 35]) < 0.45
    assert 15 < np.median(took[(start >= 60) & (start < 65)]) < 25


def test_canonical_customer():
    matrix = c17.field_matrix()
    assert matrix.mean() == pytest.approx(0.36, abs=0.005)
    assert [f for f, n in zip(c17.FIELDS, matrix.sum(axis=0)) if n == 6] == ["name", "email"]


def test_reuse_trades_copies_for_dependents():
    assert (c17.duplicated_lines([]), c17.blast_radius([])) == (12_200, 1)
    everything = list(c17.NOTIONS)
    assert c17.duplicated_lines(everything) == 0
    assert c17.blast_radius(everything) == pytest.approx(3.86, abs=0.01)
    assert "magazine" not in c17.NOTIONS["payment"][0]
    assert c17.nx.has_path(c17.reuse_graph(everything), "magazine", "payment")


def test_only_stable_notions_are_worth_sharing():
    assert {n for n in c17.NOTIONS if c17.sharing_balance(n) > 0} == {"payment", "address", "artist"}
    assert c17.sharing_balance("customer") == pytest.approx(-18)


def test_lead_times():
    soa, domain = (c17.lead_times(s, rng(3)) for s in ("soa", "domain"))
    assert np.median(soa[0]) == pytest.approx(41, abs=1) and np.median(domain[0]) == pytest.approx(14, abs=1)
    assert soa[1].mean() == pytest.approx(domain[1].mean(), rel=0.02)
    assert soa[1].mean() / soa[0].mean() == pytest.approx(0.18, abs=0.01)
    assert len(c17.RIPPLE) == 9 and len(set(c17.RIPPLE.values())) == 5


def test_single_points_of_failure():
    def total(flows):
        return {p for p, share in c17.lost_flows(flows).items() if share == 1}

    assert total(c17.SOA_FLOWS) == {"bus", "database", "auth"}
    assert total(c17.DOMAIN_FLOWS) == {"database"}


def test_governance_and_integration():
    log = c17.bus_log(rng(4))
    assert len(log) == 763
    assert c17.write_violations(log) == {("radio", "crm"): 2, ("crm", "backbeat"): 1}
    assert set(c17.business_rules()) == {"to_cents", "loyal_customer", "young_audience"}
    assert c17.connectors(20) == (190, 20) and 7 < c17.hub_threshold(0.3) < 8
