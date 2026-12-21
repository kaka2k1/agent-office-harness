import pytest

from markdown import charm, discount_pct_for, margin_pct, price_for, schedule

LADDER = [(2, 10), (4, 25), (8, 50), (12, 70)]


def test_list_price_before_first_step_is_untouched():
    assert price_for(3000, 1500, 0, LADDER) == 3000
    assert price_for(3000, 1500, 1, LADDER) == 3000
    assert price_for(2995, 1500, 0, LADDER) == 2995   # no charm, no floor without a discount
    assert price_for(1000, 990, 0, LADDER) == 1000


def test_steps_apply_discount_then_charm():
    assert price_for(3000, 1500, 2, LADDER) == 2699
    assert price_for(3000, 1500, 3, LADDER) == 2699
    assert price_for(3000, 1500, 4, LADDER) == 2199
    assert price_for(3000, 1500, 7, LADDER) == 2199


def test_floor_margin_clamps_deep_discounts():
    assert price_for(3000, 1500, 8, LADDER) == 1650
    assert price_for(3000, 1500, 12, LADDER) == 1650
    assert price_for(3000, 1500, 30, LADDER) == 1650
    assert price_for(3000, 1500, 8, LADDER, floor_margin_pct=0) == 1500


def test_floor_rounds_up_and_is_not_charmed():
    assert price_for(5000, 1001, 1, [(1, 90)]) == 1102
    assert price_for(5000, 1001, 1, [(1, 90)], floor_margin_pct=0) == 1001


def test_price_never_above_list_price():
    assert price_for(1000, 950, 1, [(1, 20)]) == 1000
    assert price_for(1000, 2000, 1, [(1, 20)]) == 1000


def test_half_up_rounding_happens_before_charm():
    # 2999 * 50% = 1499.5 -> 1500 (half up) -> charm 1499
    assert price_for(2999, 500, 1, [(1, 50)]) == 1499


def test_small_prices_are_not_charmed():
    assert price_for(150, 10, 1, [(1, 50)]) == 75
    assert price_for(198, 10, 1, [(1, 50)]) == 99
    assert price_for(400, 10, 1, [(1, 75)]) == 99
    assert charm(98) == 98 and charm(99) == 99 and charm(100) == 99 and charm(2000) == 1999 and charm(2099) == 2099


def test_unsorted_ladder_uses_highest_start_not_last_listed():
    ladder = [(4, 25), (8, 50), (2, 10)]
    assert discount_pct_for(ladder, 9) == 50
    assert discount_pct_for(ladder, 5) == 25
    assert discount_pct_for(ladder, 3) == 10
    assert discount_pct_for(ladder, 1) == 0
    assert price_for(3000, 100, 9, ladder) == 1499
    assert price_for(3000, 100, 5, ladder) == 2199


def test_schedule_collapses_equal_prices():
    assert schedule(3000, 1500, LADDER) == [(0, 3000), (2, 2699), (4, 2199), (8, 1650)]
    assert schedule(3000, 1500, [(3, 20)]) == [(0, 3000), (3, 2399)]
    assert schedule(3000, 1500, []) == [(0, 3000)]
    assert schedule(3000, 1500, [(0, 10)]) == [(0, 2699)]
    assert schedule(3000, 1500, [(8, 50), (2, 10), (4, 25)]) == [(0, 3000), (2, 2699), (4, 2199), (8, 1650)]


def test_validation_errors():
    with pytest.raises(ValueError):
        price_for(3000, 1500, -1, LADDER)
    with pytest.raises(ValueError):
        price_for(3000, 1500, 1, [(1, 101)])
    with pytest.raises(ValueError):
        price_for(3000, 1500, 0, [(5, -1)])
    with pytest.raises(ValueError):
        price_for(0, 1500, 1, LADDER)
    with pytest.raises(ValueError):
        price_for(3000, -1, 1, LADDER)
    with pytest.raises(ValueError):
        price_for(3000, 1500, 1, LADDER, floor_margin_pct=-5)


def test_margin_pct():
    assert margin_pct(2000, 1000) == 50.0
    assert margin_pct(3000, 2000) == 33.33
    assert margin_pct(1000, 1200) == -20.0
    with pytest.raises(ValueError):
        margin_pct(0, 100)
