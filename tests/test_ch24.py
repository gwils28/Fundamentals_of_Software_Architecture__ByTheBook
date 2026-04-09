"""Chapter 24: figures quoted in the notebooks."""
import numpy as np
import pytest

from archkit import ch24_teams as c24


@pytest.mark.parametrize("browse, best", [(4, 2.2), (1.5, 4.2), (0.6, 7.2)])
def test_best_room(browse, best):
    assert c24.best_room(browse, 40) == pytest.approx(best, abs=0.05)
    costs = [c24.choice_cost(k, browse, 40, np.random.default_rng(k)) for k in range(1, 17)]
    assert abs(1 + int(np.argmin(costs)) - best) <= 1


@pytest.mark.parametrize("name, total, posture", [("gates", -60, "step_back"), ("grid", -43, "step_back"),
                                                  ("settlement", 38, "guide")])
def test_involvement(name, total, posture):
    score = sum(c24.involvement(c24.TEAMS[name]).values())
    assert score == pytest.approx(total, abs=1)
    assert c24.posture(score) == posture


def test_extreme_team_of_the_book_scale():
    scores = c24.involvement(c24.Team(known=0, size=12, senior=0, complexity=1, months=24))
    assert list(scores.values()) == [20] * 5


def test_channels_and_process_loss():
    assert [c24.channels(n) for n in (4, 9, 18)] == [6, 36, 153]
    assert [c24.weekly_output(n) for n in (6, 10, 15, 30)] == [150, 210, 240, 30]
    assert c24.weekly_output(60, team=5) == 1428
    assert max(range(2, 31), key=lambda s: c24.weekly_output(60, team=s)) == 5


def test_brooks():
    assert c24.finish_week(24, 4) == pytest.approx(24)
    ends = [c24.finish_week(s, 4) for s in range(25)]
    assert int(np.argmax(ends)) == 18
    assert max(s for s, e in enumerate(ends) if e < 24 - 1e-6) == 10
    assert all(c24.finish_week(s, 4, separate=True) <= e for s, e in enumerate(ends))


def test_silence():
    voiced, silent = c24.silence(16, np.random.default_rng(1))
    assert voiced < 0.2 and silent == pytest.approx(0.36, abs=0.02)
    voiced, silent = c24.silence(16, np.random.default_rng(1), written=True)
    assert voiced == pytest.approx(0.6, abs=0.01) and silent < 0.01


def test_nobody_acts():
    assert c24.nobody_acts([1, 10]) == pytest.approx([0.1, 0.389], abs=0.001)


def test_checklists():
    risks = [c24.residual_risk(k) for k in range(36)]
    assert int(np.argmin(risks)) == 11 and min(risks) < risks[0] / 2
    assert c24.kind_of_list("ab", [("a", "b")]) == "procedure"
    assert c24.kind_of_list("ab", []) == "checklist"
    assert c24.kind_of_list("a", [], "a") == "automate"
    assert c24.code_problems(c24.SAMPLE) == [(3, "timeout"), (4, "swallowed"), (6, "print")]
