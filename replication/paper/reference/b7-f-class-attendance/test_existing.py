import pytest

import attendance as m


def r(student, date, status):
    return {"student": student, "date": date, "status": status}


REC = [r("an", "2026-01-05", "P"), r("an", "2026-01-06", "A"), r("an", "2026-01-07", "L"), r("an", "2026-01-08", "P"),
       r("binh", "2026-01-05", "A"), r("binh", "2026-01-06", "A"), r("binh", "2026-01-07", "P")]


def test_rate_and_summary():
    assert m.rate(REC, "an") == 75.0
    assert m.rate(REC, "binh") == 33.3
    assert m.rate(REC, "nobody") is None
    s = m.summary(REC)
    assert list(s) == ["an", "binh"]
    assert (s["an"]["P"], s["an"]["A"], s["an"]["L"], s["an"]["rate"]) == (2, 1, 1, 75.0)


def test_below_threshold_uses_rounded_rate():
    assert m.below_threshold(REC) == ["an", "binh"]
    assert m.below_threshold(REC, 75.0) == ["binh"]
    assert m.below_threshold(REC, threshold=33.3) == []


def test_runs_and_corrections():
    assert m.longest_absence_run(REC, "binh") == 2 and m.longest_absence_run(REC, "an") == 1
    assert m.longest_absence_run(REC, "nobody") == 0
    fixed = REC + [r("binh", "2026-01-06", "P")]
    assert m.longest_absence_run(fixed, "binh") == 1 and m.rate(fixed, "binh") == 66.7
    with pytest.raises(ValueError):
        m.rate([r("x", "2026-01-01", "Z")], "x")
