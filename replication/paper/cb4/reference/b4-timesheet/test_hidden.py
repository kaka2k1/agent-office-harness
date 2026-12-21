import pytest

from timesheet import (format_hhmm, round_in, round_out, to_minutes,
                       week_summary, worked_minutes)


def test_to_minutes_valid():
    assert to_minutes("00:00") == 0
    assert to_minutes("08:30") == 510
    assert to_minutes("23:59") == 1439


@pytest.mark.parametrize("bad", ["24:00", "12:60", "8:30", "0830", "ab:cd", "12:5", "", "12:30:00", "-1:00"])
def test_to_minutes_invalid(bad):
    with pytest.raises(ValueError):
        to_minutes(bad)


def test_round_in_grace_and_up():
    assert round_in(480) == 480            # on the boundary
    assert round_in(485) == 480            # 5 min late is inside the grace (<=)
    assert round_in(486) == 495            # 6 min late -> next boundary
    assert round_in(494) == 495
    assert round_in(1435) == 1440          # 23:55 -> 24:00 = 1440
    assert round_in(486, step=30, grace=10) == 480
    assert round_in(495, step=30, grace=10) == 510


def test_round_out_always_down():
    assert round_out(1020) == 1020
    assert round_out(1034) == 1020
    assert round_out(1019) == 1005
    assert round_out(1019, step=30) == 1020 - 30


def test_worked_minutes_normal_day_with_break():
    # 08:00-17:00 = 540 min, > 360 so 30 min unpaid break is removed
    assert worked_minutes("08:00", "17:00") == 510


def test_break_threshold_is_strictly_greater_than_six_hours():
    assert worked_minutes("08:00", "14:00") == 360          # exactly 6h: no break
    assert worked_minutes("08:00", "14:14") == 360          # rounds out to 14:00
    assert worked_minutes("08:06", "14:20") == 360          # 08:15 -> 14:15 = exactly 6h
    assert worked_minutes("08:00", "14:15") == 345          # 6h15 > 6h: break removed
    assert worked_minutes("08:05", "14:15") == 345


def test_rounding_in_and_out_combined():
    assert worked_minutes("08:07", "14:00") == 345         # 08:15 -> 14:00
    assert worked_minutes("08:07", "13:59") == 330         # 08:15 -> 13:45
    assert worked_minutes("08:07", "12:10") == 225         # 08:15 -> 12:00
    assert worked_minutes("09:00", "09:14") == 0           # 09:00 -> 09:00


def test_overnight_shift():
    # 22:00 -> 06:10 next day: out rounds to 06:00 (+24h) = 480 min, minus break
    assert worked_minutes("22:00", "06:10") == 450
    assert worked_minutes("23:55", "00:20") == 15          # 24:00 -> 24:15


def test_same_time_means_zero():
    assert worked_minutes("08:00", "08:00") == 0
    assert worked_minutes("10:10", "10:20") == 0           # in 10:15, out 10:15


def test_custom_step_and_grace():
    assert worked_minutes("08:03", "10:20", step=30, grace=10) == 120
    assert worked_minutes("08:11", "10:20", step=30, grace=10) == 90


def test_format_hhmm():
    assert format_hhmm(485) == "8:05"
    assert format_hhmm(0) == "0:00"
    assert format_hhmm(2400) == "40:00"
    with pytest.raises(ValueError):
        format_hhmm(-1)


def test_week_summary_overtime_and_same_day_entries():
    entries = [{"day": "mon", "in": "08:00", "out": "17:00"},
               {"day": "tue", "in": "08:00", "out": "17:00"},
               {"day": "wed", "in": "08:00", "out": "17:00"},
               {"day": "thu", "in": "08:00", "out": "17:00"},
               {"day": "fri", "in": "08:00", "out": "17:00"},
               {"day": "fri", "in": "18:00", "out": "19:00"}]
    r = week_summary(entries)
    assert r["days"] == {"mon": 510, "tue": 510, "wed": 510, "thu": 510, "fri": 570}
    assert r["total"] == 2610
    assert r["overtime"] == 210


def test_week_summary_no_overtime_and_empty():
    r = week_summary([{"day": "mon", "in": "09:00", "out": "12:00"}])
    assert r == {"days": {"mon": 180}, "total": 180, "overtime": 0}
    assert week_summary([]) == {"days": {}, "total": 0, "overtime": 0}
