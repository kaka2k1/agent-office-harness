import pytest

import baggage as m


def test_fare_rules():
    assert m.free_bags("basic") == 0
    assert m.free_bags("flex") == 2
    assert m.max_kg("standard") == 23
    assert m.max_kg("flex") == 32
    with pytest.raises(ValueError):
        m.free_bags("promo")


def test_bag_fee_by_position():
    assert [m.bag_fee(i, "standard") for i in range(3)] == [0, 30, 30]
    assert [m.bag_fee(i, "basic") for i in range(2)] == [35, 35]
    with pytest.raises(ValueError):
        m.bag_fee(-1, "basic")


def test_overweight_fee():
    assert m.overweight_fee(23, "standard") == 0
    assert m.overweight_fee(23.5, "standard") == 12
    assert m.overweight_fee(24, "standard") == 12
    assert m.overweight_fee(24.1, "standard") == 24
    assert m.overweight_fee(32, "standard") == 9 * 12
    assert m.overweight_fee(32, "flex") == 0
    for bad in (0, -5, 32.5):
        with pytest.raises(ValueError):
            m.overweight_fee(bad, "standard")


def test_trip_fee():
    r = m.trip_fee([30, 20, 25, 23.5], "standard")
    assert r == {"bag_fees": 90, "overweight": 84 + 0 + 24 + 12, "total": 210}
    assert m.trip_fee([], "basic") == {"bag_fees": 0, "overweight": 0, "total": 0}
    with pytest.raises(ValueError):
        m.trip_fee([10, 0], "flex")


def test_describe():
    assert m.describe("standard") == "standard: 1 free bag, 23 kg, then $30"
    assert m.describe("basic") == "basic: 0 free bags, 23 kg, then $35"
    assert m.describe("flex") == "flex: 2 free bags, 32 kg, then $25"
