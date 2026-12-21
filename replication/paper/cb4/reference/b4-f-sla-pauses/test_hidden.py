import pytest

import sla
from sla import breach_report, compliance, elapsed, is_breached, time_to_breach

TARGETS = {"p1": 60, "p2": 240, "p3": None}


def T(tid, pr, opened, resolved=None, pauses=None):
    t = {"id": tid, "priority": pr, "opened": opened, "resolved": resolved}
    if pauses is not None:
        t["pauses"] = pauses
    return t


def test_no_pauses_unchanged():
    assert elapsed(T("a", "p1", 100), 130) == 30
    assert elapsed(T("a", "p1", 100, pauses=[]), 130) == 30
    assert is_breached(T("a", "p1", 0), TARGETS, 60) is False
    assert is_breached(T("a", "p1", 0), TARGETS, 61) is True
    assert sla.paused_minutes(T("a", "p1", 0), 100) == 0


def test_pause_is_not_counted():
    t = T("a", "p1", 0, pauses=[(10, 40)])
    assert elapsed(t, 100) == 70
    assert sla.paused_minutes(t, 100) == 30
    assert is_breached(t, TARGETS, 90) is False         # 60 worked: not strictly greater
    assert is_breached(t, TARGETS, 91) is True
    assert time_to_breach(t, TARGETS, 50) == 60 - 20


def test_open_pause_runs_until_stop():
    t = T("a", "p1", 0, pauses=[(20, None)])
    assert elapsed(t, 500) == 20
    assert sla.paused_minutes(t, 500) == 480
    assert is_breached(t, TARGETS, 10 ** 6) is False
    r = T("a", "p1", 0, 300, pauses=[(20, None)])
    assert elapsed(r, 10 ** 6) == 20


def test_overlapping_touching_and_unordered_pauses_counted_once():
    t = T("a", "p2", 0, pauses=[(50, 80), (10, 40), (30, 60), (80, 90), (200, 210)])
    # union: 10-90 (80 min) and 200-210
    assert sla.paused_minutes(t, 300) == 90
    assert elapsed(t, 300) == 210
    assert sla.paused_minutes(t, 205) == 85                # last pause clipped at now
    nested = T("n", "p2", 0, pauses=[(10, 100), (20, 30), (40, 50)])
    assert sla.paused_minutes(nested, 200) == 90


def test_pauses_clipped_to_ticket_lifetime():
    t = T("a", "p1", 100, 160, pauses=[(50, 120), (150, 400), (500, 600), (0, 90)])
    # inside [100, 160]: 100-120 and 150-160 -> 30 paused
    assert sla.paused_minutes(t, 10 ** 6) == 30
    assert elapsed(t, 10 ** 6) == 30
    early = T("b", "p1", 100, pauses=[(0, 100)])
    assert sla.paused_minutes(early, 200) == 0
    assert elapsed(early, 200) == 100
    zero = T("z", "p1", 0, pauses=[(5, 5)])
    assert elapsed(zero, 20) == 20


def test_invalid_pause_and_respect_flag():
    bad = T("a", "p1", 0, pauses=[(10, 5)])
    with pytest.raises(ValueError):
        elapsed(bad, 100)
    far = T("a", "p1", 0, pauses=[(500, 400)])
    with pytest.raises(ValueError):
        elapsed(far, 100)
    assert elapsed(bad, 100, respect_pauses=False) == 100
    ok = T("a", "p1", 0, pauses=[(10, 40)])
    assert elapsed(ok, 100, respect_pauses=False) == 100
    assert is_breached(ok, TARGETS, 80, respect_pauses=False) is True
    assert is_breached(ok, TARGETS, 80) is False
    assert time_to_breach(ok, TARGETS, 80, respect_pauses=False) == -20
    assert sla.paused_minutes(ok, 100, respect_pauses=False) == 0


def test_breach_report_with_pauses():
    ts = [T("a", "p1", 0, 200, pauses=[(0, 100)]),       # 100 worked -> over 40
          T("b", "p1", 0, 200),                          # 200 worked -> over 140
          T("c", "p1", 0, 100, pauses=[(0, 50)]),        # 50 worked -> fine
          T("d", "p2", 0, 600, pauses=[(100, 200), (150, 250)]),   # 450 worked -> over 210
          T("e", "p1", 0, 200, pauses=[(0, 100)])]       # ties with a
    rows = breach_report(ts, TARGETS, 10 ** 4)
    assert [r["id"] for r in rows] == ["d", "b", "a", "e"]
    assert rows[0] == {"id": "d", "priority": "p2", "elapsed": 450, "target": 240, "over": 210, "paused": 150}
    assert rows[1]["paused"] == 0 and rows[1]["over"] == 140
    assert [r["over"] for r in rows] == [210, 140, 40, 40]
    plain = breach_report(ts, TARGETS, 10 ** 4, respect_pauses=False)
    assert [r["id"] for r in plain] == ["d", "a", "b", "e", "c"]
    assert all(r["paused"] == 0 for r in plain)


def test_compliance_with_pauses():
    ts = [T("a", "p1", 0, 200, pauses=[(0, 150)]), T("b", "p1", 0, 200), T("c", "p1", 0, 55),
          T("d", "p3", 0, 999), T("e", "p2", 0, 100)]
    c = compliance(ts, TARGETS, 10 ** 4)
    assert c == {"p1": {"total": 3, "breached": 1, "pct_ok": 66.7}, "p2": {"total": 1, "breached": 0, "pct_ok": 100.0}}
    c2 = compliance(ts, TARGETS, 10 ** 4, respect_pauses=False)
    assert c2["p1"] == {"total": 3, "breached": 2, "pct_ok": 33.3}


def test_deadline_without_pauses_and_no_sla():
    assert sla.deadline(T("a", "p1", 100), TARGETS) == 160
    assert sla.deadline(T("a", "p3", 100), TARGETS) is None
    assert sla.deadline(T("a", "zz", 100), TARGETS) is None
    assert sla.deadline(T("a", "p1", 100, pauses=[(110, 130)]), TARGETS, respect_pauses=False) == 160


def test_deadline_with_pauses():
    assert sla.deadline(T("a", "p1", 0, pauses=[(30, 50)]), TARGETS) == 80
    assert sla.deadline(T("a", "p1", 0, pauses=[(10, 20), (40, 70)]), TARGETS) == 100
    assert sla.deadline(T("a", "p1", 0, pauses=[(10, 20), (15, 25), (200, 300)]), TARGETS) == 75
    assert sla.deadline(T("a", "p1", 100, pauses=[(50, 120)]), TARGETS) == 180
    assert sla.deadline(T("a", "p1", 100, pauses=[(0, 100)]), TARGETS) == 160
    assert sla.deadline(T("a", "p1", 0, pauses=[(70, 90)]), TARGETS) == 60


def test_deadline_target_reached_exactly_at_pause_start():
    # worked time hits the target exactly when the pause begins: the latest deadline is after the pause
    assert sla.deadline(T("a", "p1", 0, pauses=[(60, 100)]), TARGETS) == 100
    assert sla.deadline(T("a", "p1", 0, pauses=[(60, 100), (100, 130)]), TARGETS) == 130
    assert sla.deadline(T("a", "p1", 0, pauses=[(60, 100), (110, 130)]), TARGETS) == 100
    assert sla.deadline(T("a", "p1", 0, pauses=[(60, None)]), TARGETS) is None
    assert sla.deadline(T("a", "p1", 0, pauses=[(30, None)]), TARGETS) is None
    assert sla.deadline(T("a", "p1", 0, pauses=[(100, None)]), TARGETS) == 60


def test_deadline_consistent_with_is_breached():
    cases = [T("a", "p1", 0, pauses=[(60, 100)]), T("b", "p1", 5, pauses=[(0, 20), (40, 70)]),
             T("c", "p1", 0, pauses=[(10, 20), (15, 25), (200, 300)])]
    for t in cases:
        d = sla.deadline(t, TARGETS)
        for now in range(0, 400, 7):
            assert is_breached(t, TARGETS, now) == (now > d)
        assert is_breached(t, TARGETS, d) is False
        assert is_breached(t, TARGETS, d + 1) is True
