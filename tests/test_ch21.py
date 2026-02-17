"""Chapter 21: figures quoted in the notebooks, and the decision record toolbox."""
import numpy as np
import pytest

from archkit import ch21_decisions as c21
from archkit.i18n import set_lang, t


def test_last_responsible_moment():
    assert c21.best_week() == pytest.approx(3.8, abs=0.05)
    assert c21.crossing_week() == pytest.approx(6.8, abs=0.05)
    assert c21.total_cost([0, c21.best_week(), c21.crossing_week(), 20]) == pytest.approx([80, 52, 55, 94], abs=0.6)


def test_regret_formula_matches_a_simulation():
    rng = np.random.default_rng(0)
    gap = rng.normal(0, 200, 200_000)
    seen = gap + rng.normal(0, 600 / np.sqrt(9), len(gap))
    regret = np.where(np.sign(seen) != np.sign(gap), np.abs(gap), 0).mean()
    assert c21.expected_regret(9) == pytest.approx(regret, rel=0.02)


def test_prototype_exercise():
    def total(stakes, noise, fixed):
        return c21.total_cost(c21.best_week(stakes, noise), stakes, noise) + fixed
    assert [round(float(total(s, n, f))) for s in (200, 40) for n, f in ((3, 0), (1.5, 10))] == [52, 41, 14, 21]


def test_groundhog_hours():
    hours = [c21.groundhog(w)[-1] for w in ((), ("technical",), ("technical", "business"))]
    assert hours == pytest.approx([484, 307, 135], abs=1)


def test_register_keeps_the_staff_up_to_date():
    assert c21.spread(False)[-1] == pytest.approx(0.52, abs=0.01)
    assert c21.spread(True)[-1] == pytest.approx(0.79, abs=0.01)


@pytest.mark.parametrize("lang", ["fr", "en"])
def test_records(lang):
    set_lang(lang)
    book = c21.load()
    assert not any(c21.lint(book).values())
    assert c21.in_force(book, 1) == [1, 2, 6]
    assert sorted(c21.history(book).edges) == [(1, 2), (2, 6), (3, 8), (7, 9)]
    draft = c21.parse(t("c21_adr_draft"))
    assert c21.lint({11: draft})[11] == ["sections", "state", "voice", "drawback"]
    assert c21.lint({11: c21.parse(t("c21_adr_fixed"))})[11] == []


def test_broken_link_is_reported():
    set_lang("en")
    book = c21.load()
    book[2].sections["status"] = "Superseded by 6"
    assert c21.lint(book)[1] == ["links"]


def test_compliance_and_popular_answer():
    assert c21.foreign_access(allowed={("settlement", "payments")}) == [("tickets", "orders", 41)]
    shares = c21.popular_answer(5000)
    assert next(iter(shares)) == "microservices" and shares["microservices"] == pytest.approx(0.32, abs=0.02)
