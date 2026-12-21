import pytest

import parking
from parking import fee, parking_report, ticket_fee


def test_fee_within_grace_is_free():
    assert fee(1, 300, grace_minutes=15) == 0
    assert fee(15, 300, grace_minutes=15) == 0
    assert fee(0, 300, grace_minutes=15) == 0


def test_fee_over_grace_bills_whole_stay():
    assert fee(16, 300, grace_minutes=15) == 300
    assert fee(75, 300, grace_minutes=15) == 600     # not 300: grace is not deducted
    assert fee(61, 300, grace_minutes=60) == 600
    assert fee(60, 300, grace_minutes=60) == 0


def test_fee_default_grace_zero_is_old_behaviour():
    assert fee(1, 300) == 300
    assert fee(61, 300, grace_minutes=0) == 600
    assert fee(1500, 300, daily_cap=2000) == 2300


def test_grace_with_daily_cap():
    assert fee(1500, 300, daily_cap=2000, grace_minutes=30) == 2300
    assert fee(1460, 300, daily_cap=2000, grace_minutes=30) == 2300
    assert fee(1439, 300, daily_cap=2000, grace_minutes=30) == 2000
    assert fee(40, 300, daily_cap=2000, grace_minutes=30) == 300


def test_grace_applies_to_whole_stay_not_per_day():
    assert fee(1440, 300, daily_cap=2000, grace_minutes=1440) == 0
    assert fee(1441, 300, daily_cap=2000, grace_minutes=1440) == 2300
    assert fee(1440 + 20, 300, daily_cap=2000, grace_minutes=20) == 2300   # 20 min rest not made free


def test_negative_grace_raises():
    with pytest.raises(ValueError):
        fee(10, 300, grace_minutes=-1)
    with pytest.raises(ValueError):
        ticket_fee({"plate": "A", "entry": 0, "exit": 10}, 300, grace_minutes=-5)
    with pytest.raises(ValueError):
        parking_report([], 300, grace_minutes=-1)
    with pytest.raises(ValueError):
        parking.latest_free_exit(10, grace_minutes=-1)


def test_ticket_fee_grace():
    t = {"plate": "A", "entry": 100, "exit": 112}
    assert ticket_fee(t, 200, grace_minutes=12) == 0
    assert ticket_fee(t, 200, grace_minutes=11) == 200
    assert ticket_fee(t, 200) == 200
    with pytest.raises(ValueError):
        ticket_fee({"plate": "A", "entry": 100, "exit": 90}, 200, grace_minutes=30)


def test_report_with_grace():
    tickets = [{"plate": "A", "entry": 0, "exit": 10},
               {"plate": "B", "entry": 10, "exit": 130},
               {"plate": "A", "entry": 500, "exit": 515},
               {"plate": "C", "entry": 600, "exit": 600},
               {"plate": "A", "entry": 700, "exit": 770}]
    r = parking_report(tickets, 100, grace_minutes=15)
    assert r["count"] == 5
    assert r["total"] == 200 + 200
    assert r["by_plate"] == {"A": 200, "B": 200, "C": 0}
    assert r["grace_free"] == 2        # A (10 min) and A (15 min); zero-length stay not counted


def test_report_old_keys_and_grace_free_zero():
    tickets = [{"plate": "A", "entry": 0, "exit": 30}, {"plate": "B", "entry": 0, "exit": 0}]
    r = parking_report(tickets, 100)
    assert r["count"] == 2 and r["total"] == 100 and r["by_plate"] == {"A": 100, "B": 0}
    assert r["grace_free"] == 0


def test_latest_free_exit():
    assert parking.latest_free_exit(100, grace_minutes=15) == 115
    assert parking.latest_free_exit(100) == 100
    assert parking.latest_free_exit(0, 0) == 0
