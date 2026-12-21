import pytest

import loyalty
from loyalty import Account, points_for, process, statement

TIERS = [("bronze", 0, 100), ("silver", 100, 125), ("gold", 500, 150)]


def test_tier_for_boundaries():
    assert loyalty.tier_for(0, TIERS) == ("bronze", 100)
    assert loyalty.tier_for(99, TIERS) == ("bronze", 100)
    assert loyalty.tier_for(100, TIERS) == ("silver", 125)
    assert loyalty.tier_for(499, TIERS) == ("silver", 125)
    assert loyalty.tier_for(500, TIERS) == ("gold", 150)
    assert loyalty.tier_for(10 ** 6, TIERS) == ("gold", 150)


def test_tier_for_no_tiers():
    assert loyalty.tier_for(1234, None) == ("base", 100)
    assert loyalty.tier_for(1234, []) == ("base", 100)


def test_points_for_multiplier_floor_after_base():
    assert points_for(1999, 125) == 23          # base 19 -> 19*125//100, not 1999*125//10000 (=24)
    assert points_for(1999) == 19
    assert points_for(1000, 150) == 15
    assert points_for(150, 150) == 1            # base 1 -> 1*150//100
    assert points_for(99, 150) == 0
    assert points_for(0, 125) == 0


def test_points_for_negative():
    with pytest.raises(ValueError):
        points_for(-5, 125)


def test_earn_uses_tier_before_purchase():
    a = Account("ann", TIERS)
    assert a.earn(9900) == 99                   # bronze, lifetime 99
    assert a.tier() == "bronze"
    assert a.earn(100) == 1                     # still bronze when earning -> lifetime 100
    assert a.tier() == "silver"
    assert a.earn(2000) == 25                   # silver: 20*125//100
    assert a.lifetime_earned() == 125
    assert a.earn(40000) == 500                 # silver multiplier (tier before purchase): 400*125//100
    assert a.tier() == "gold"
    assert a.earn(1000) == 15                   # gold: 10*150//100
    assert a.lifetime_earned() == 640


def test_big_first_purchase_gets_no_bonus():
    a = Account("big", TIERS)
    assert a.earn(100000) == 1000               # bronze multiplier although it reaches gold
    assert a.tier() == "gold"
    assert a.earn(100000) == 1500


def test_redeem_does_not_drop_tier():
    a = Account("bob", TIERS)
    a.earn(60000)
    assert a.tier() == "gold"
    a.redeem(590)
    assert a.balance() == 10
    assert a.lifetime_earned() == 600
    assert a.tier() == "gold"
    assert a.earn(1000) == 15


def test_statement_tier_and_to_next():
    a = Account("c", TIERS)
    s = statement(a)
    assert s["tier"] == "bronze" and s["to_next"] == 100
    a.earn(15000)                               # 150 points -> silver
    s = statement(a)
    assert s["tier"] == "silver"
    assert s["to_next"] == 350
    assert (s["customer"], s["earned"], s["redeemed"], s["balance"]) == ("c", 150, 0, 150)
    a.earn(100000)                              # silver: 1000*125//100 = 1250
    s = statement(a)
    assert s["earned"] == 1400
    assert s["tier"] == "gold"
    assert s["to_next"] is None


def test_statement_without_tiers():
    a = Account("d")
    a.earn(12345)
    s = statement(a)
    assert s["tier"] == "base"
    assert s["to_next"] is None
    assert s["earned"] == 123
    assert a.tier() == "base"


def test_process_with_tiers():
    res = process([("ann", 10000), ("bob", 3000), ("ann", 20000), ("ann", 100), ("bob", 2000)], TIERS)
    # ann: 100 (bronze) -> silver: 200*125//100 = 250 -> 1 * 125 // 100 = 1
    assert res["ann"]["earned"] == 351
    assert res["ann"]["tier"] == "silver"
    assert res["ann"]["to_next"] == 149
    assert res["bob"]["earned"] == 50
    assert res["bob"]["tier"] == "bronze"
    assert res["bob"]["to_next"] == 50


def test_process_default_unchanged():
    res = process([("x", 1999), ("x", 1999)])
    assert res["x"]["earned"] == 38
    assert res["x"]["tier"] == "base"
