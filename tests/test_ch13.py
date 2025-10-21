"""Chapter 13: figures quoted in the notebooks."""
import dataclasses

import numpy as np
import pytest

from archkit import ch13_microkernel as c13


def rng(seed):
    return np.random.default_rng(seed)


def test_plugins_and_single_function_give_the_same_prices():
    kernel = c13.new_kernel()
    for venue in c13.VENUES:
        for probe in c13.PROBES:
            r = dataclasses.replace(probe, venue=venue)
            assert kernel.sell(r)[0].total == c13.quote_in_core(venue, r.price, r.zone, r.youth, r.nights)


def test_complexity_quoted_in_the_lecture():
    assert [c13.complexity_with_first_branches(k) for k in (1, 6)] == [3, 18]
    units = c13.complexity_by_unit()
    assert units["core"] == 2 and max(units.values()) == 5 and sum(units.values()) == 19


def test_registry_rejects_what_breaks_the_contract():
    registry = c13.Registry()
    with pytest.raises(c13.PluginError, match="not implemented"):
        registry.register("x", object())
    plugin = c13.Abbey()
    plugin.api = "2.0"
    with pytest.raises(c13.PluginError, match="speaks 1"):
        registry.register("x", plugin)
    with pytest.raises(c13.PluginError, match="no plug-in"):
        registry.find("x")


def test_a_failing_plugin_is_named_and_does_not_stop_the_core():
    class Broken(c13.Abbey):
        def quote(self, r):
            raise ZeroDivisionError

    kernel = c13.new_kernel()
    kernel.registry.register("broken", Broken())
    with pytest.raises(c13.PluginError, match="broken"):
        kernel.sell(c13.Request("broken", 1000))
    assert kernel.sell(c13.Request("abbey", 3000, zone="pillar"))[0].total == 2200


def test_contract_tests_find_the_negative_price():
    failing = [v for v, cls in c13.PLUGINS.items() if not all(c13.contract_report(cls()).values())]
    assert failing == ["harbour_hall", "city_arena"]
    assert all(c13.contract_report(c13.VendorAdapter(c13.VendorTurnstile())).values())
    beta = c13.contract_report(c13.BetaVenue())
    assert not beta["positive"] and not beta["repeatable"]


def test_structure_rule_finds_the_two_shortcuts():
    assert [v[0] for v in c13.structure_violations(c13.SOURCES)] == ["core_to_plugin", "plugin_to_plugin"]


def test_experiments_quoted_in_the_lecture():
    p95 = {link: np.percentile(c13.sale_latency(12, link, rng(1)), 95) for link in c13.LINKS}
    assert p95["same_cloud"] == pytest.approx(89, abs=1) and 480 < p95["over_internet"] < 510
    assert c13.remote_throughput(10, rng(2)) == pytest.approx(160, rel=0.03)
    assert c13.tipping_core_part(30) == pytest.approx(0.49, abs=0.005)
    plug, single = c13.change_cost(0, 30, rng(3))
    assert (plug, single) == (1.25, 8.5)
    assert c13.common_version_share(3, rng(4)) == pytest.approx(0.48, abs=0.02)
    assert c13.common_version_share(10, rng(4)) < 0.03


def test_drift_of_the_core_is_detected_in_month_12():
    share = c13.core_share(*c13.commit_history(rng(5)))
    assert np.nanargmax(share > 0.25) + 1 == 12
