import pytest

import baggage as m


def test_default_no_tier_unchanged():
    assert m.free_bags("standard") == 1
    assert m.max_kg("basic") == 23
    assert m.bag_fee(1, "standard") == 30
    assert m.overweight_fee(25, "basic") == 24
    assert m.trip_fee([30, 20, 25, 23.5], "standard")["total"] == 210
    assert m.describe("flex") == "flex: 2 free bags, 32 kg, then $25"
    assert m.free_bags("basic", None) == 0
    assert m.trip_fee([20], "basic", tier=None)["total"] == 35


def test_free_bags_with_tier():
    assert m.free_bags("basic", "silver") == 1
    assert m.free_bags("standard", "silver") == 2
    assert m.free_bags("standard", "gold") == 2
    assert m.free_bags("flex", "gold") == 3
    assert m.free_bags("basic", tier="gold") == 1


def test_max_kg_with_tier_is_capped_at_32():
    assert m.max_kg("standard", "silver") == 23
    assert m.max_kg("basic", "gold") == 32
    assert m.max_kg("standard", "gold") == 32
    assert m.max_kg("flex", "gold") == 32
    assert m.max_kg("flex", "silver") == 32


def test_bag_fee_with_tier():
    assert [m.bag_fee(i, "standard", "gold") for i in range(4)] == [0, 0, 30, 30]
    assert [m.bag_fee(i, "basic", "silver") for i in range(3)] == [0, 35, 35]
    assert [m.bag_fee(i, "flex", "gold") for i in range(4)] == [0, 0, 0, 25]
    assert m.bag_fee(1, "basic", tier="silver") == 35


def test_overweight_fee_with_tier():
    assert m.overweight_fee(27, "basic") == 48
    assert m.overweight_fee(27, "basic", "silver") == 48
    assert m.overweight_fee(27, "basic", "gold") == 0
    assert m.overweight_fee(32, "basic", "gold") == 0
    assert m.overweight_fee(32, "basic", "silver") == 108
    assert m.overweight_fee(23.2, "standard", "silver") == 12


def test_hard_maximum_is_not_raised_by_tier():
    for tier in (None, "silver", "gold"):
        with pytest.raises(ValueError):
            m.overweight_fee(32.5, "basic", tier)
        with pytest.raises(ValueError):
            m.trip_fee([20, 33], "flex", tier)
        with pytest.raises(ValueError):
            m.overweight_fee(0, "basic", tier)


def test_trip_fee_with_gold_tier():
    r = m.trip_fee([30, 20, 25, 23.5], "standard", "gold")
    assert r == {"bag_fees": 60, "overweight": 0, "total": 60}
    r = m.trip_fee([30, 20, 25, 23.5], "standard", tier="silver")
    # 2 free bags; overweight uses the unchanged 23 kg limit: 84 + 0 + 24 + 12
    assert r == {"bag_fees": 60, "overweight": 120, "total": 180}


def test_free_bags_are_the_first_ones_in_order_even_if_light_and_overweight_still_charged():
    r = m.trip_fee([10, 31], "standard")
    assert r["bag_fees"] == 30 and r["overweight"] == 96 and r["total"] == 126
    # the overweight FIRST bag is free of the bag fee but not of the overweight fee
    r = m.trip_fee([26], "basic", "silver")
    assert r == {"bag_fees": 0, "overweight": 36, "total": 36}
    r = m.trip_fee([26, 10], "basic", "silver")
    assert r == {"bag_fees": 35, "overweight": 36, "total": 71}


def test_each_started_kg_is_charged():
    assert m.overweight_fee(23.01, "standard") == 12
    assert m.overweight_fee(24.0, "standard") == 12
    assert m.overweight_fee(24.5, "standard") == 24
    assert m.overweight_fee(32, "standard", "silver") == 108
    assert m.overweight_fee(26, "basic") == 36


def test_describe_with_tier():
    assert m.describe("standard", "gold") == "standard/gold: 2 free bags, 32 kg, then $30"
    assert m.describe("basic", "silver") == "basic/silver: 1 free bag, 23 kg, then $35"
    assert m.describe("flex", tier="gold") == "flex/gold: 3 free bags, 32 kg, then $25"
    assert m.describe("basic") == "basic: 0 free bags, 23 kg, then $35"


def test_unknown_tier_or_fare():
    for call in (
        lambda: m.free_bags("basic", "bronze"),
        lambda: m.max_kg("basic", "Gold"),
        lambda: m.bag_fee(0, "basic", "vip"),
        lambda: m.overweight_fee(20, "basic", "vip"),
        lambda: m.trip_fee([], "basic", "vip"),
        lambda: m.describe("basic", "vip"),
        lambda: m.free_bags("promo", "gold"),
    ):
        with pytest.raises(ValueError):
            call()
