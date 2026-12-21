import pytest

import attendance as m


def r(student, date, status):
    return {"student": student, "date": date, "status": status}


def seq(student, statuses, start=1):
    return [r(student, "2026-02-%02d" % (start + i), s) for i, s in enumerate(statuses)]


REC = (seq("alice", "PALEAAP") + seq("bob", "PPL") + seq("cara", "EE") + seq("dan", "AAP") + seq("erin", "AEAPA"))


def test_old_behaviour_without_new_features():
    rec = seq("an", "PALP") + seq("binh", "AAP")
    assert m.rate(rec, "an") == 75.0 and m.rate(rec, "binh") == 33.3 and m.rate(rec, "zz") is None
    assert m.below_threshold(rec) == ["an", "binh"]
    assert m.longest_absence_run(rec, "binh") == 2


def test_excused_leaves_numerator_and_denominator():
    assert m.rate(REC, "alice") == 50.0           # P,A,L,A,A,P counted: 3 of 6 (E ignored)
    assert m.rate(seq("x", "PEEEA"), "x") == 50.0
    assert m.rate(seq("x", "PPPEEEEEEE"), "x") == 100.0
    assert m.rate(REC, "cara") is None
    assert m.rate(seq("x", "E"), "x") is None


def test_summary_has_e_key_and_none_rate():
    s = m.summary(REC)
    assert list(s) == ["alice", "bob", "cara", "dan", "erin"]
    assert s["alice"] == {"P": 2, "A": 3, "L": 1, "E": 1, "rate": 50.0}
    assert s["cara"] == {"P": 0, "A": 0, "L": 0, "E": 2, "rate": None}
    assert s["bob"]["rate"] == 100.0 and s["dan"]["rate"] == 33.3


def test_late_weight_in_rate_and_summary():
    assert m.rate(REC, "alice", 0.5) == 41.7      # (2 + 0.5) / 6
    assert m.rate(REC, "alice", late_weight=0) == 33.3
    assert m.rate(REC, "bob", 0.5) == 83.3        # 2.5 / 3
    assert m.rate(REC, "bob", 1) == 100.0
    assert m.rate(seq("x", "LL"), "x", 0.25) == 25.0
    assert m.summary(REC, 0.5)["bob"]["rate"] == 83.3
    assert m.summary(REC, late_weight=0)["alice"]["rate"] == 33.3
    assert m.summary(REC, 0.5)["cara"]["rate"] is None


def test_late_weight_validation():
    for bad in (-0.1, 1.5):
        with pytest.raises(ValueError):
            m.rate(REC, "alice", bad)
        with pytest.raises(ValueError):
            m.summary(REC, bad)
        with pytest.raises(ValueError):
            m.below_threshold(REC, 80.0, bad)
        with pytest.raises(ValueError):
            m.below_threshold([], late_weight=bad)


def test_absence_run_skips_excused():
    assert m.longest_absence_run(REC, "erin") == 2        # A, E, A | P | A
    assert m.longest_absence_run(REC, "alice") == 2       # A, A (E between L and A does nothing)
    assert m.longest_absence_run(seq("x", "AEEAEA"), "x") == 3
    assert m.longest_absence_run(seq("x", "AELA"), "x") == 1
    assert m.longest_absence_run(seq("x", "EEPE"), "x") == 0
    assert m.longest_absence_run(REC, "cara") == 0 and m.longest_absence_run(REC, "nobody") == 0


def test_below_threshold_with_new_options():
    assert m.below_threshold(REC) == ["alice", "dan", "erin"]       # cara (no counted session) is skipped
    assert m.below_threshold(REC, 90.0, 0.5) == ["alice", "bob", "dan", "erin"]
    assert m.below_threshold(REC, threshold=40.0) == ["dan", "erin"]


def test_below_threshold_rounded_comparison_and_min_sessions():
    rec = seq("frank", "PPA")
    assert m.rate(rec, "frank") == 66.7
    assert m.below_threshold(rec, 66.7) == []
    assert m.below_threshold(rec, 66.8) == ["frank"]
    assert m.below_threshold(REC, 80.0, 1, 4) == ["alice", "erin"]  # bob/dan have only 3 counted sessions
    assert m.below_threshold(REC, 80.0, min_sessions=5) == ["alice"]
    assert m.below_threshold(REC, 80.0, min_sessions=3) == ["alice", "dan", "erin"]
    assert m.below_threshold(REC, 80.0, min_sessions=0) == ["alice", "dan", "erin"]
    assert m.below_threshold(REC, 101.0, 1, 7) == []


def test_late_weight_changes_who_is_flagged():
    assert m.below_threshold(REC, 90.0) == ["alice", "dan", "erin"]
    assert "bob" not in m.below_threshold(REC, 80.0, 0.5)
    assert "bob" in m.below_threshold(REC, 90.0, 0.5)
    assert "bob" not in m.below_threshold(REC, 90.0, 1)


def test_corrections_last_record_wins_including_excused():
    rec = seq("x", "PAAP") + [r("x", "2026-02-03", "E"), r("x", "2026-02-02", "P")]
    assert m.summary(rec)["x"] == {"P": 3, "A": 0, "L": 0, "E": 1, "rate": 100.0}
    assert m.longest_absence_run(rec, "x") == 0
    with pytest.raises(ValueError):
        m.rate(rec + [r("x", "2026-03-01", "X")], "x")
