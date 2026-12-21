from sla import breach_report, compliance, elapsed, is_breached, time_to_breach

TARGETS = {"p1": 60, "p2": 240, "p3": None}


def T(tid, pr, opened, resolved=None):
    return {"id": tid, "priority": pr, "opened": opened, "resolved": resolved}


def test_elapsed_open_and_resolved():
    assert elapsed(T("a", "p1", 100), 130) == 30
    assert elapsed(T("a", "p1", 100, 150), 500) == 50
    assert elapsed(T("a", "p1", 100), 90) == 0


def test_breach_is_strictly_greater():
    assert is_breached(T("a", "p1", 0), TARGETS, 60) is False
    assert is_breached(T("a", "p1", 0), TARGETS, 61) is True
    assert is_breached(T("a", "p1", 0, 61), TARGETS, 1000) is True
    assert is_breached(T("a", "p3", 0), TARGETS, 10 ** 6) is False
    assert is_breached(T("a", "zz", 0), TARGETS, 10 ** 6) is False


def test_time_to_breach():
    assert time_to_breach(T("a", "p1", 0), TARGETS, 20) == 40
    assert time_to_breach(T("a", "p1", 0), TARGETS, 80) == -20
    assert time_to_breach(T("a", "p3", 0), TARGETS, 80) is None


def test_breach_report_order():
    ts = [T("b", "p1", 0, 100), T("a", "p1", 0, 100), T("c", "p2", 0, 400), T("d", "p1", 0, 30), T("e", "p3", 0, 999)]
    rows = breach_report(ts, TARGETS, 10 ** 4)
    assert [r["id"] for r in rows] == ["c", "a", "b"]
    assert rows[0]["over"] == 160 and rows[0]["elapsed"] == 400 and rows[0]["target"] == 240
    assert rows[1]["priority"] == "p1"


def test_compliance():
    ts = [T("a", "p1", 0, 30), T("b", "p1", 0, 90), T("c", "p1", 0, 60), T("d", "p2", 0, 10), T("e", "p3", 0, 5000)]
    c = compliance(ts, TARGETS, 10 ** 4)
    assert c == {"p1": {"total": 3, "breached": 1, "pct_ok": 66.7}, "p2": {"total": 1, "breached": 0, "pct_ok": 100.0}}
    assert list(c) == ["p1", "p2"]
    assert compliance([], TARGETS, 0) == {}
