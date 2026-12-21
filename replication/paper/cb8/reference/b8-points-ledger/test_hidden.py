from datetime import date

import pytest

from points import PointsLedger, add_months


def test_add_months_clamps_day():
    assert add_months(date(2026, 1, 31), 1) == date(2026, 2, 28)
    assert add_months(date(2028, 1, 31), 1) == date(2028, 2, 29)
    assert add_months(date(2028, 2, 29), 12) == date(2029, 2, 28)
    assert add_months(date(2026, 3, 31), 1) == date(2026, 4, 30)
    assert add_months(date(2026, 11, 15), 3) == date(2027, 2, 15)
    assert add_months(date(2026, 12, 31), 12) == date(2027, 12, 31)


def test_earn_floor_after_multiplier():
    led = PointsLedger()
    assert led.earn("2026-01-01", 10000) == (1, 100)
    assert led.earn("2026-01-01", 150, "premium") == (2, 3)
    assert led.earn("2026-01-01", 199, "standard") == (3, 1)
    assert led.earn("2026-01-01", 99, "premium") == (4, 1)


def test_earn_zero_points_creates_no_lot():
    led = PointsLedger()
    assert led.earn("2026-01-01", 99) == (None, 0)
    assert led.earn("2026-01-01", 0, "premium") == (None, 0)
    assert led.earn("2026-01-02", 100) == (1, 1)      # ids only for real lots
    assert led.balance("2026-01-02") == 1


def test_earn_validation_and_clock():
    led = PointsLedger()
    with pytest.raises(ValueError):
        led.earn("2026-01-01", -1)
    with pytest.raises(ValueError):
        led.earn("2026-01-01", 100, "gold")
    with pytest.raises(ValueError):
        PointsLedger(expiry_months=0)
    led.earn("2026-02-01", 100)
    with pytest.raises(ValueError):
        led.earn("2026-01-31", 100)
    with pytest.raises(ValueError):
        led.balance("2026-01-31")
    led.earn("2026-02-01", 100)     # same day is fine


def test_expiry_on_anniversary_is_expired():
    led = PointsLedger()
    led.earn("2026-01-15", 10000)
    assert led.balance("2027-01-14") == 100
    assert led.balance("2027-01-15") == 0
    assert led.lapsed("2027-01-14") == 0
    assert led.lapsed("2027-01-15") == 100


def test_expiry_clamped_month_end():
    led = PointsLedger(expiry_months=1)
    led.earn("2026-01-31", 5000)
    assert led.balance("2026-02-27") == 50
    assert led.balance("2026-02-28") == 0


def test_redeem_earliest_expiry_first():
    led = PointsLedger()
    led.earn("2026-01-01", 10000)
    led.earn("2026-02-01", 10000, "premium")
    assert led.balance("2026-03-01") == 300
    assert led.redeem("2026-03-01", 150) == [(1, 100), (2, 50)]
    assert led.balance("2026-03-01") == 150
    assert led.redeem("2026-03-02", 10) == [(2, 10)]
    assert led.redeem("2026-03-02", 140) == [(2, 140)]
    assert led.balance("2026-03-02") == 0


def test_redeem_same_expiry_lower_lot_id_first():
    led = PointsLedger()
    led.earn("2026-01-10", 3000)
    led.earn("2026-01-10", 2000)
    assert led.redeem("2026-01-11", 40) == [(1, 30), (2, 10)]


def test_redeem_skips_expired_lots():
    led = PointsLedger(expiry_months=3)
    led.earn("2026-01-31", 10000)     # expires 2026-04-30
    led.earn("2026-02-15", 5000)      # expires 2026-05-15
    assert led.redeem("2026-04-30", 20) == [(2, 20)]
    with pytest.raises(ValueError):
        led.redeem("2026-04-30", 31)  # only 30 left in lot 2
    assert led.redeem("2026-04-30", 30) == [(2, 30)]


def test_redeem_failure_changes_nothing():
    led = PointsLedger()
    led.earn("2026-01-01", 5000)
    led.earn("2026-01-02", 5000)
    with pytest.raises(ValueError):
        led.redeem("2026-01-03", 101)
    assert led.balance("2026-01-03") == 100
    assert led.redeem("2026-01-03", 100) == [(1, 50), (2, 50)]
    with pytest.raises(ValueError):
        led.redeem("2026-01-04", 1)
    with pytest.raises(ValueError):
        PointsLedger().redeem("2026-01-04", 0)


def test_expiring_window_and_aggregation():
    led = PointsLedger(expiry_months=3)
    led.earn("2026-01-31", 10000)     # 100 pts expires 2026-04-30
    led.earn("2026-01-31", 2000)      # 20 pts expires 2026-04-30
    led.earn("2026-02-15", 5000)      # 50 pts expires 2026-05-15
    assert led.expiring("2026-04-01", 29) == [("2026-04-30", 120)]
    assert led.expiring("2026-04-01", 28) == []
    assert led.expiring("2026-04-01", 60) == [("2026-04-30", 120), ("2026-05-15", 50)]
    assert led.expiring("2026-04-30", 30) == [("2026-05-15", 50)]
    with pytest.raises(ValueError):
        led.expiring("2026-04-01", -1)


def test_expiring_excludes_empty_lots_and_summary():
    led = PointsLedger(expiry_months=3)
    led.earn("2026-01-31", 10000)
    led.earn("2026-02-15", 5000)
    led.redeem("2026-03-01", 100)     # empties lot 1
    assert led.expiring("2026-04-01", 60) == [("2026-05-15", 50)]
    assert led.summary("2026-04-01") == {"balance": 50, "expiring_30": 0, "next_expiry": None}
    assert led.summary("2026-04-20") == {"balance": 50, "expiring_30": 50, "next_expiry": "2026-05-15"}
    assert led.lapsed("2026-05-15") == 50
