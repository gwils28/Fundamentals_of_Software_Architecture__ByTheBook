"""Chapter 15: figures quoted in the notebooks."""
import numpy as np
import pytest

from archkit import ch15_event_driven as c15


def rng(seed=0):
    return np.random.default_rng(seed)


# ------------------------------------------------------------------ lecture 1
def test_one_click_gives_six_events_and_keeps_the_cause():
    bus = c15.bus_from(c15.PURCHASE_FLOW)
    bus.publish("purchase_submitted", {"order_id": 1})
    bus.run()
    assert [e.type for e in bus.published][:3] == ["purchase_submitted", "order_paid", "ticket_issued"]
    assert len(bus.published) == 6
    assert bus.ignored() == ["email_sent", "share_recorded", "statistics_updated"]
    email = bus.published[-1]
    assert (email.type, email.source, bus.published[email.cause - 1].type) == ("email_sent", "notifications",
                                                                              "ticket_issued")


def test_poison_loop_is_found_and_stopped():
    assert c15.poison_loops(c15.PURCHASE_FLOW) == []
    assert c15.poison_loops(c15.POISON_FLOW) == [["quota_adjusted", "seats_released"]]
    bus = c15.bus_from(c15.POISON_FLOW, max_hops=10)
    bus.publish("order_cancelled")
    bus.run()
    assert bus.stopped and max(e.hops for e in bus.published) == 10


def test_answer_time_and_total_duration():
    ends = {m: (max(r[2] for r in c15.purchase_timeline(m)[0]), c15.purchase_timeline(m)[1])
            for m in ("chain", "parallel", "events")}
    assert ends == {"chain": (430, 430), "parallel": (305, 305), "events": (305, 200)}
    with pytest.raises(ValueError):
        c15.purchase_timeline("magic")


def test_outage_backlog():
    arrivals, finish = c15.email_outage(rng(1))
    grid = np.arange(0, 1801, 5.0)
    waiting = c15.backlog(arrivals, finish, grid)
    assert waiting.max() == 2373 == ((arrivals >= 600) & (arrivals < 900)).sum()
    assert (grid[(grid > 900) & (waiting < 5)][0] - 900) / 60 == pytest.approx(4.6, abs=0.05)


# ------------------------------------------------------------------ lecture 2
def test_payload_sizes():
    assert len(c15.full_order()) == 44
    assert len(c15.payload("needed")) == 12
    assert 45 < c15.size(c15.payload("full")) / c15.size(c15.payload("key")) < 55


def test_database_saturation():
    assert np.isinf(c15.query_time(48, 3)) and np.isfinite(c15.query_time(47, 3))
    assert np.isinf(c15.query_time(84, 0)) and np.isfinite(c15.query_time(83, 0))


def test_corrected_orders_match_the_formula():
    wrong, old = c15.corrected_orders("data", 10, rng(4))
    assert wrong == pytest.approx(0.5 * np.exp(-1), abs=0.01) and old == 1
    assert c15.corrected_orders("version", 10, rng(4))[0] == 0
    assert c15.corrected_orders("key", 10, rng(4))[1] == pytest.approx(1 - np.exp(-1), abs=0.01)


def test_granularity():
    assert c15.scans("coarse") == (1030, 1970)
    assert c15.scans("by_outcome") == (1030, 0)
    assert c15.concert_edit("swarm") == (5, 20, 2000)
    assert c15.concert_edit("bundle") == (1, 4, 400)


def test_repair_and_order():
    done, human = c15.run_batch(c15.RESELLER_BATCH)
    assert human == ["R-14,BUY,two"]
    assert done.index("R-12,CANCEL,1") < done.index("R-12,BUY,3")
    done, human = c15.run_batch(c15.RESELLER_BATCH, keep_order=True)
    assert human == ["R-14,BUY,two"] and len(done) == 6
    assert done.index("R-12,CANCEL,1") > done.index("R-12,BUY,3")


def test_delegating_errors_protects_healthy_messages():
    inline = c15.error_strategy("inline", rng(3))[1].mean()
    delegate = c15.error_strategy("delegate", rng(3))[1].mean()
    assert inline > 1.5 and delegate < 0.1


def test_protections_against_loss():
    results = [c15.loss_campaign(c15.PROTECTIONS[:k], rng(1), n=5000) for k in range(6)]
    assert results[0][0] > 0 and results[0][1] == 0
    assert results[4][0] == 0 and results[4][1] > 0
    assert results[5] == (0, 0)


# ------------------------------------------------------------------ lecture 3
def test_correlation():
    wanted = {"a": 1, "b": 2, "c": 3}
    assert c15.ask_prices(wanted, True, rng()) == wanted
    assert c15.ask_prices(wanted, False, rng()) != wanted


def test_mediator_stops_and_resumes():
    choreography, _ = c15.failure_matrix("choreography", {6, 17, 23})
    matrix, mediator = c15.failure_matrix("mediator", {6, 17, 23})
    assert choreography[6].tolist() == [0, 0, 1, 1] and matrix[6].tolist() == [0, 0, 0, 0]
    assert mediator.pending() == [6, 17, 23]
    mediator.workers["tickets"] = lambda order: True
    assert all(mediator.handle(o) for o in mediator.pending())
    assert mediator.pending() == []


def test_mediator_saturates_at_twenty_orders_per_second():
    assert np.percentile(c15.workflow_delay("mediator", 24, rng(1), duration=100), 95) > 2
    assert np.percentile(c15.workflow_delay("choreography", 24, rng(1), duration=100), 95) < 0.3
    assert (c15.message_count("choreography"), c15.message_count("mediator")) == (5, 9)


def test_data_topologies():
    counts = {(tp, k): (len(c15.quanta(tp, k)), len(c15.sync_calls(tp, k)))
              for tp in c15.DATA_TOPOLOGIES for k in ("key", "full")}
    assert counts == {("monolithic", "key"): (1, 0), ("monolithic", "full"): (1, 0), ("domain", "key"): (1, 3),
                      ("domain", "full"): (3, 0), ("dedicated", "key"): (1, 5), ("dedicated", "full"): (5, 1)}
    assert len(c15.stopped_by("domain", "full", "sales")) == 2


def test_governance():
    assert len(c15.unused_fields(c15.full_order(), c15.FIELDS_READ)) == 32
    assert c15.undeclared_sync(c15.CALL_LOG, {("orders", "seating")}) == {("settlement", "orders"): 25}
    assert c15.orderings(c15.handler_graph(c15.PURCHASE_FLOW)) == 12


# ------------------------------------------------------------------ exercises
def test_exercises():
    assert c15.catch_up_time(8, 300, 1, 0.06) / 60 == pytest.approx(4.6, abs=0.05)
    assert c15.catch_up_time(20, 300, 1, 0.06) == float("inf")
    bids = c15.bidding_duels()
    assert set(c15.auction(bids, 6, True, rng()).values()) == {95}
    assert set(c15.auction(bids, 6, False, rng()).values()) != {95}
