import quiz as m

QS = [
    {"id": "q1", "type": "single", "correct": "b", "points": 2},
    {"id": "q2", "type": "multi", "correct": ["a", "c"], "points": 4},
    {"id": "q3", "type": "single", "correct": "d", "points": 4},
]


def test_score_question():
    assert m.score_question(QS[0], "b") == 2
    assert m.score_question(QS[0], "a") == 0
    assert m.score_question(QS[1], ["c", "a"]) == 4
    assert m.score_question(QS[1], ["a"]) == 0
    assert m.score_question(QS[1], None) == 0


def test_score_quiz_and_report():
    ans = {"q1": "b", "q2": ["a", "b"]}
    r = m.score_quiz(QS, ans)
    assert r == {"earned": 2, "possible": 10, "per_question": {"q1": 2, "q2": 0, "q3": 0}}
    rep = m.grade_report(QS, {"q1": "b", "q2": ["a", "c"], "q3": "d"})
    assert rep == {"earned": 10, "possible": 10, "percent": 100.0, "letter": "A"}


def test_percent_and_letter():
    assert m.percent(QS, {"q1": "b"}) == 20.0
    assert m.percent([], {}) == 0.0
    assert [m.letter(x) for x in (95, 90, 89.9, 80, 70, 60, 59.9)] == list("AABBCDF")
