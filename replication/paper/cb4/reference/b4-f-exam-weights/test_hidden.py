import pytest

from grading import class_average, class_report, final_grade, student_percent

W = {"hw": 20, "quiz": 30, "exam": 50}


def E(cat, score, mx):
    return {"category": cat, "score": score, "max": mx}


S1 = [E("hw", 8, 10), E("hw", 9, 10), E("quiz", 15, 20), E("exam", 40, 50)]
S2 = [E("hw", 10, 10), E("quiz", 10, 20)]            # no exam
S3 = [E("hw", 5, 10), E("bonus", 5, 5)]              # bonus not in weights
S4 = []


def test_unweighted_unchanged():
    assert student_percent(S1) == 80.0
    assert student_percent(S1, None) == 80.0
    assert student_percent(S3) == 66.67


def test_weighted_basic():
    # hw 85, quiz 75, exam 80 -> (1700 + 2250 + 4000) / 100
    assert student_percent(S1, W) == 79.5


def test_weights_renormalised_over_present_categories():
    assert student_percent(S2, W) == 70.0


def test_unweighted_category_ignored():
    assert student_percent(S3, W) == 50.0
    assert student_percent([E("bonus", 5, 5)], W) == 0.0


def test_empty_cases():
    assert student_percent(S4, W) == 0.0
    assert student_percent(S1, {}) == 0.0
    assert student_percent(S1, {"hw": 0}) == 0.0
    assert student_percent(S1, {"hw": 0, "exam": 1}) == 80.0


def test_pooled_within_category_not_mean_of_entries():
    e = [E("hw", 1, 2), E("hw", 18, 18), E("exam", 10, 10)]
    assert student_percent(e, {"hw": 1, "exam": 1}) == 97.5      # hw pooled 19/20 = 95%
    e = [E("hw", 0, 2), E("hw", 18, 18), E("exam", 0, 10)]
    assert student_percent(e, {"hw": 1, "exam": 1}) == 45.0     # hw pooled 90%, exam 0%


def test_rounded_once_at_the_end():
    e = [E("a", 1, 3), E("b", 1, 3), E("c", 1, 3)]
    assert student_percent(e, {"a": 1, "b": 1, "c": 1}) == 33.33
    e = [E("a", 2, 3), E("b", 2, 3)]
    assert student_percent(e, {"a": 1, "b": 2}) == 66.67


def test_negative_weight_and_bad_entries():
    with pytest.raises(ValueError):
        student_percent(S1, {"hw": -1})
    with pytest.raises(ValueError):
        student_percent([], {"hw": -1})
    with pytest.raises(ValueError):
        student_percent([E("bonus", 6, 5)], W)       # unweighted category still validated
    with pytest.raises(ValueError):
        student_percent([E("hw", 1, 0)], W)


def test_final_grade_weighted():
    assert final_grade(S1, W) == (79.5, "C")
    assert final_grade(S1) == (80.0, "B")
    assert final_grade(S2, W) == (70.0, "C")
    assert final_grade(S3, W) == (50.0, "F")


def test_class_report_weighted_order():
    students = {"s1": S1, "s2": S2, "s3": S3, "s4": S4, "s0": [E("hw", 5, 10)]}
    rows = class_report(students, W)
    assert [(r["name"], r["percent"], r["letter"]) for r in rows] == [
        ("s1", 79.5, "C"), ("s2", 70.0, "C"), ("s0", 50.0, "F"), ("s3", 50.0, "F"), ("s4", 0.0, "F")]
    rows = class_report(students)
    assert rows[0]["name"] == "s1" and rows[0]["percent"] == 80.0


def test_class_average_weighted():
    students = {"s1": S1, "s2": S2, "s3": S3, "s4": S4}
    assert class_average(students, W) == 66.5          # s4 has no entries -> skipped
    assert class_average({"s4": S4}, W) == 0.0
    assert class_average({}, W) == 0.0
    assert class_average({"s1": S1, "s4": S4}) == 80.0
