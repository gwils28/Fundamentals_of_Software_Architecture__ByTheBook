"""Chapter 22: the figures quoted in the lectures and exercises."""

import pytest

from archkit import ch22_risk as c22


def test_levels():
    assert [c22.level(s) for s in (1, 2, 3, 4, 6, 9)] == ["low", "low", "medium", "medium", "high", "high"]


def test_same_score_different_loss():
    assert c22.expected_loss(3, 1) == pytest.approx(25)
    assert c22.expected_loss(1, 3) == pytest.approx(4)
    assert c22.expected_loss(2, 2) == pytest.approx(15)


def test_assessment():
    m = c22.scores()
    assert m.sum() == 93 and (m >= 6).sum() == 8 and (m == 9).sum() == 1
    assert list(m.sum(axis=1)) == [20, 17, 22, 16, 18]
    assert list(m.sum(axis=0)) == [10, 31, 22, 16, 14]


def test_trends_match_the_drifts():
    for (i, criterion) in enumerate(c22.CRITERIA):
        for (j, context) in enumerate(c22.CONTEXTS):
            drift = c22.DRIFT.get((criterion, context), 0)
            assert c22.trends()[i, j] == (drift > 0) - (drift < 0)
    assert c22.trend(c22.indicators()["availability", "purchase"], 2) == 1
    assert c22.false_alarms(2) == pytest.approx(1.4, abs=0.05)
    assert c22.false_alarms(3) == pytest.approx(0.2, abs=0.05)


def test_varied_views_see_more():
    assert c22.coverage(1, True) == pytest.approx(0.22, abs=0.01)
    assert c22.coverage(5, True) == pytest.approx(0.81, abs=0.01)
    assert c22.coverage(5, False) == pytest.approx(0.53, abs=0.01)
    assert c22.coverage(4, True) == pytest.approx(c22.coverage(10, False), abs=0.03)


def test_anchoring():
    error, heard = c22.round_table(0)
    assert heard == 1 and error == pytest.approx(0.61, abs=0.01)
    error, heard = c22.round_table(0.5)
    assert heard == pytest.approx(0.44, abs=0.01) and error == pytest.approx(0.79, abs=0.01)
    assert c22.round_table(0.7)[1] == pytest.approx(1 / 6, abs=0.01)


def test_triage():
    assert {k: c22.triage(v) for k, v in c22.NOTES.items()} == {
        "grid": "unknown", "bank": "alone", "database": "debate", "topic": "agreed"}


def test_plans():
    assert sum(map(c22.score, c22.RISKS.values())) == 42
    best = [c22.best_plan(b)[:2] for b in (19, 34, 100, 110, 170)]
    assert best == [(19, 31), (34, 28), (92, 22), (110, 20), (170, 18)]
    assert [c22.one_at_a_time(b)[:2] for b in (100, 180)] == [(77, 23), (77, 23)]
    differ = [b for b in range(91) if c22.one_at_a_time(b)[1] != c22.best_plan(b)[1]]
    assert differ == [14, 15, 16, 17, 18]


def test_priority_queue():
    _, single, _ = c22.bank_queue(False)
    _, waits, desk = c22.bank_queue(True)
    assert single.max() == pytest.approx(46, abs=0.5)
    assert waits[~desk].max() == pytest.approx(49, abs=0.5)
    assert waits[desk].max() < 0.1
