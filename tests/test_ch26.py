"""Chapter 26: figures quoted in the notebooks, and the checks on good and bad examples."""
import numpy as np
import pytest

from archkit import ch26_intersections as c26
from archkit.i18n import set_lang
from archkit.metrics import cycles, imports_graph


def test_replicated_cache_fills_up():
    assert c26.max_buyers(2) == pytest.approx(75_000)
    assert c26.replicated_memory(75_000) == pytest.approx(2)
    assert c26.partitioned_memory(300_000) < 0.6


def test_structure_check_finds_the_shortcuts():
    broken, governed = c26.service_sources(c26.SHORTCUTS), c26.service_sources()
    assert c26.forbidden(broken) == sorted(c26.SHORTCUTS)
    assert c26.forbidden(governed) == []
    assert len(cycles(imports_graph(broken))[0]) == 5 and not cycles(imports_graph(governed))
    assert (len(c26.reachable(governed, "settlement")), len(c26.reachable(broken, "settlement"))) == (0, 4)


def test_column_rename():
    assert len(c26.files_with_column(c26.layered_sources(True), "held_until")) == 6
    assert len(c26.files_with_column(c26.layered_sources(False), "held_until")) == 13
    assert not c26.files_with_column(c26.layered_sources(False), "held")


def refused(**options):
    times, traffic, capacity = c26.autoscale(**options)
    return c26.refused_share(traffic, capacity, times)


def test_autoscaling_is_late():
    assert refused() == pytest.approx(0.53, abs=0.005)
    assert refused(boot=20.0) == pytest.approx(0.16, abs=0.005)
    assert refused(ready_at=(540.0, 60)) == 0


def test_placement_trades_latency_for_availability():
    latency, availability = zip(*c26.placements().values())
    assert list(latency) == sorted(latency) and list(availability) == sorted(availability)


def test_release_hours_cross_between_three_and_four():
    manual, automated = c26.release_hours([3, 4])
    assert manual[0] < automated[0] and manual[1] > automated[1]


def test_teams_break_even_at_one_third():
    assert c26.mean_teams(1 / 3, "layers") == pytest.approx(c26.mean_teams(1 / 3, "domains"))
    assert c26.congruence(c26.needed_talks(), c26.TALKS) == pytest.approx(0.6)


def test_slow_partner_hurts_unrelated_pages():
    rng = np.random.default_rng(0)
    at, no, is_page = c26.slow_partner("wait", rng)
    during = (at >= 130) & (at < 240)
    assert 0.4 < no[during & is_page].mean() < 0.65
    assert no[at < 120].mean() == 0
    for design in ("timeout", "queue"):
        assert c26.slow_partner(design, rng)[1].mean() == 0


def test_business_ranking():
    best = {s: max(c26.styles.STYLES, key=lambda a: c26.fit(s, a)) for s in c26.SITUATIONS}
    assert best["cuts"] == "modular_monolith"
    assert best["growth"] == best["merger"] == best["pivot"] == "microservices"
    assert c26.fit("stable", "service_based") == pytest.approx(max(c26.fit("stable", a) for a in c26.styles.STYLES))


def test_preparation_helps_when_shocks_share_weak_points():
    rng = np.random.default_rng(1)
    assert c26.surprise_survival(0, rng) == 0
    assert c26.surprise_survival(10, rng, 2) > 0.5 > 0.1 > c26.surprise_survival(10, rng, 0)


@pytest.mark.parametrize("lang", ["fr", "en"])
def test_evaluation_gives_the_same_marks_in_both_languages(lang):
    set_lang(lang)
    marks = {name: c26.evaluate(engine) for name, engine in c26.ENGINES.items()}
    set_lang("en")
    assert marks["timid"] == pytest.approx((4 / 12, 1))
    assert marks["names"] == pytest.approx((8 / 12, 1))
    assert marks["eager"] == pytest.approx((10 / 12, 2 / 12))


def test_guard():
    assert not c26.guard("write to a@b.test") and not c26.guard("call 06 12 34 56 78")
    assert c26.guard("*** is in row 12")


def test_review_has_one_green_line():
    rows = c26.review(np.random.default_rng(5))
    assert [name for name, *_, ok in rows if ok] == ["integration"]
