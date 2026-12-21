import pytest

import quiz as m

QS = [
    {"id": "q1", "type": "single", "correct": "b", "points": 4},
    {"id": "q2", "type": "multi", "correct": ["a", "c", "d"], "points": 6},
    {"id": "q3", "type": "single", "correct": "x", "points": 2},
    {"id": "q4", "type": "multi", "correct": ["a", "b"], "points": 4},
]


def test_old_behaviour_unchanged():
    assert m.score_question(QS[0], "a") == 0
    assert m.score_question(QS[1], ["d", "c", "a", "a"]) == 6
    r = m.score_quiz(QS, {"q1": "b", "q2": ["a"]})
    assert r == {"earned": 4, "possible": 16, "per_question": {"q1": 4, "q2": 0, "q3": 0, "q4": 0}}


def test_penalty_single_wrong():
    assert m.score_question(QS[0], "a", 25) == pytest.approx(-1.0)
    assert m.score_question(QS[0], "b", 25) == 4
    assert m.score_question(QS[2], "y", penalty_pct=50) == pytest.approx(-1.0)
    assert m.score_question(QS[0], "a", 0) == 0


def test_penalty_not_applied_to_blank_answers():
    for blank in (None, "", []):
        assert m.score_question(QS[0], blank, 100) == 0
        assert m.score_question(QS[1], blank, 100) == 0
    r = m.score_quiz(QS, {"q1": "", "q2": []}, penalty_pct=50)
    assert r["per_question"] == {"q1": 0, "q2": 0, "q3": 0, "q4": 0}


def test_penalty_multi_all_or_nothing_mode():
    assert m.score_question(QS[1], ["a", "c"], 50) == pytest.approx(-3.0)
    assert m.score_question(QS[1], ["a", "c", "d", "e"], 50) == pytest.approx(-3.0)
    assert m.score_question(QS[1], ["d", "a", "c"], 50) == 6


def test_penalty_range_validation():
    for bad in (-1, 101):
        with pytest.raises(ValueError):
            m.score_question(QS[0], "b", bad)
    assert m.score_question(QS[0], "a", 100) == pytest.approx(-4.0)
    with pytest.raises(ValueError):
        m.score_question({"id": "z", "type": "essay", "correct": "", "points": 1}, "x")


def test_partial_credit_multi():
    q = QS[1]  # correct a,c,d ; 6 points -> 2 per option
    assert m.score_question(q, ["a"], partial=True) == pytest.approx(2.0)
    assert m.score_question(q, ["a", "c"], 0, True) == pytest.approx(4.0)
    assert m.score_question(q, ["a", "c", "x"], partial=True) == pytest.approx(2.0)
    assert m.score_question(q, ["a", "c", "d"], partial=True) == 6
    assert m.score_question(q, ["d", "c", "a"], partial=True) == 6


def test_partial_never_negative_and_ignores_penalty():
    q = QS[3]  # correct a,b ; 4 points -> 2 per option
    assert m.score_question(q, ["x"], partial=True) == 0
    assert m.score_question(q, ["x", "y", "a"], 50, True) == 0
    assert m.score_question(q, ["a", "x"], 50, True) == 0
    assert m.score_question(q, ["a"], 50, True) == pytest.approx(2.0)
    assert m.score_question(q, None, 50, True) == 0 and m.score_question(q, [], 50, True) == 0


def test_partial_does_not_touch_single():
    assert m.score_question(QS[0], "a", 25, True) == pytest.approx(-1.0)
    assert m.score_question(QS[0], "b", 25, True) == 4


def test_quiz_earned_clamped_but_per_question_negative():
    ans = {"q1": "a", "q2": ["a", "c"], "q3": "z"}
    r = m.score_quiz(QS, ans, penalty_pct=100)
    assert r["per_question"]["q1"] == pytest.approx(-4.0)
    assert r["per_question"]["q2"] == pytest.approx(-6.0)
    assert r["per_question"]["q3"] == pytest.approx(-2.0)
    assert r["earned"] == 0 and r["possible"] == 16
    assert m.percent(QS, ans, 100) == 0.0
    rep = m.grade_report(QS, ans, penalty_pct=100)
    assert rep == {"earned": 0, "possible": 16, "percent": 0.0, "letter": "F"}


def test_quiz_mixed_total():
    ans = {"q1": "b", "q2": ["a", "c"], "q3": "z", "q4": ["a", "b"]}
    r = m.score_quiz(QS, ans, 50, True)
    assert r["per_question"]["q2"] == pytest.approx(4.0)
    assert r["per_question"]["q3"] == pytest.approx(-1.0)
    assert r["earned"] == pytest.approx(11.0)
    assert m.percent(QS, ans, 50, True) == 68.8   # 11 / 16 = 68.75 -> half up
    assert m.grade_report(QS, ans, 50, True)["letter"] == "D"


def test_keyword_and_positional_forms():
    ans = {"q1": "b", "q2": ["a", "c"]}
    assert m.percent(QS, ans, 0, True) == m.percent(QS, ans, penalty_pct=0, partial=True) == 50.0
    assert m.grade_report(QS, ans, partial=True)["earned"] == pytest.approx(8.0)
