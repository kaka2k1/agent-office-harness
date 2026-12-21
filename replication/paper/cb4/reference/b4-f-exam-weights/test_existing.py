import pytest

from grading import class_average, class_report, final_grade, letter, student_percent


def E(cat, score, mx):
    return {"category": cat, "score": score, "max": mx}


def test_pooled_percent():
    assert student_percent([E("hw", 8, 10), E("exam", 40, 50)]) == 80.0
    assert student_percent([E("hw", 1, 3)]) == 33.33
    assert student_percent([]) == 0.0


def test_validation():
    for bad in (E("x", 5, 0), E("x", -1, 10), E("x", 11, 10)):
        with pytest.raises(ValueError):
            student_percent([bad])


def test_letter_bands():
    assert [letter(p) for p in (95, 90, 89.99, 80, 70, 60, 59.99, 0)] == ["A", "A", "B", "B", "C", "D", "F", "F"]


def test_final_grade():
    assert final_grade([E("a", 9, 10)]) == (90.0, "A")


def test_class_report_and_average():
    students = {"zed": [E("a", 8, 10)], "amy": [E("a", 8, 10)], "bob": [E("a", 10, 10)], "none": []}
    rows = class_report(students)
    assert [r["name"] for r in rows] == ["bob", "amy", "zed", "none"]
    assert rows[0] == {"name": "bob", "percent": 100.0, "letter": "A"}
    assert class_average(students) == 86.67
    assert class_average({}) == 0.0
