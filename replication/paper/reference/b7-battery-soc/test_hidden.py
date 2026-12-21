import pytest

from battery import Battery

A = pytest.approx


def test_constructor_validation():
    for args in ((0,), (-100,), (1000, -1), (1000, 100.5), (1000, 50, 0), (1000, 50, 1.2), (1000, 50, -0.5)):
        with pytest.raises(ValueError):
            Battery(*args)
    b = Battery(1000)
    assert b.soc == 100.0
    assert Battery(1000, 0).soc == 0.0
    assert Battery(1000, 100, 1.0).charge_eff == 1.0


def test_discharge():
    b = Battery(2000)
    assert b.apply(100, 3600) == A(95.0)     # 100 mAh of 2000
    assert b.soc == A(95.0)
    b.apply(500, 1800)                        # 250 mAh -> 12.5 %
    assert b.soc == A(82.5)


def test_charge_without_and_with_efficiency():
    b = Battery(1000, soc_pct=50)
    b.apply(-100, 3600)
    assert b.soc == A(60.0)
    c = Battery(1000, soc_pct=50, charge_eff=0.8)
    c.apply(-100, 3600)
    assert c.soc == A(58.0)


def test_efficiency_not_applied_on_discharge():
    b = Battery(1000, soc_pct=50, charge_eff=0.5)
    b.apply(100, 3600)
    assert b.soc == A(40.0)


def test_clamping():
    b = Battery(1000, soc_pct=5)
    assert b.apply(1000, 3600) == 0.0
    assert b.soc == 0.0
    b.apply(1000, 3600)
    assert b.soc == 0.0
    d = Battery(1000, soc_pct=95)
    assert d.apply(-1000, 3600) == 100.0
    assert d.soc == 100.0


def test_zero_current_and_zero_seconds_and_negative_seconds():
    b = Battery(1000, soc_pct=70)
    assert b.apply(0, 3600) == A(70.0)
    assert b.apply(500, 0) == A(70.0)
    assert b.apply(-500, 0) == A(70.0)
    with pytest.raises(ValueError):
        b.apply(100, -1)
    assert b.soc == A(70.0)


def test_remaining_hours():
    b = Battery(2000, soc_pct=50)
    assert b.remaining_hours(100) == A(10.0)
    assert b.remaining_hours(250) == A(4.0)
    assert b.remaining_hours(0) is None
    assert b.remaining_hours(-20) is None
    assert Battery(2000, soc_pct=0).remaining_hours(100) == 0.0


def test_time_to_full_hours():
    b = Battery(2000, soc_pct=50)
    assert b.time_to_full_hours(500) == A(2.0)
    c = Battery(2000, soc_pct=50, charge_eff=0.8)
    assert c.time_to_full_hours(500) == A(2.5)
    assert b.time_to_full_hours(0) is None
    assert b.time_to_full_hours(-100) is None
    assert Battery(2000, soc_pct=100, charge_eff=0.9).time_to_full_hours(300) == 0.0


def test_replay_uses_current_of_the_interval_start():
    b = Battery(1000, soc_pct=100)
    trace = b.replay([(0, 100), (3600, 0), (7200, -100)])
    # 0..3600 at 100 mA = -10 %, 3600..7200 at 0 mA, last sample has no duration
    assert trace == [A(100.0), A(90.0), A(90.0)]
    assert b.soc == A(90.0)


def test_replay_charging_and_clamp():
    b = Battery(1000, soc_pct=20, charge_eff=0.5)
    trace = b.replay([(10, -200), (3610, 1000), (7210, 1000), (7300, -1)])
    assert trace[0] == A(20.0)
    assert trace[1] == A(30.0)      # 200 mAh * 0.5 = 100 mAh -> +10 %
    assert trace[2] == 0.0          # 1000 mAh drained, clamped at 0
    assert trace[3] == 0.0
    assert b.soc == 0.0


def test_replay_empty_single_and_equal_timestamps():
    b = Battery(1000, soc_pct=60)
    assert b.replay([]) == []
    assert b.replay([(5, 9999)]) == [A(60.0)]
    assert b.soc == A(60.0)
    assert b.replay([(5, 100), (5, 100), (3605, 100)]) == [A(60.0), A(60.0), A(50.0)]


def test_replay_decreasing_timestamp_is_atomic():
    b = Battery(1000, soc_pct=80)
    with pytest.raises(ValueError):
        b.replay([(0, 100), (3600, 100), (1800, 100)])
    assert b.soc == A(80.0)
    with pytest.raises(ValueError):
        b.replay([(100, 50), (0, 50)])
    assert b.soc == A(80.0)
