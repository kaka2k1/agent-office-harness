import pytest

from reorder import (avg_daily, days_of_cover, eoq, order_plan, reorder_point,
                     safety_stock, stockout_day)


def test_avg_daily():
    assert avg_daily([10, 20, 30]) == 20
    assert avg_daily([1, 2]) == 1.5
    with pytest.raises(ValueError):
        avg_daily([])


def test_safety_stock_ceil_and_floor_at_zero():
    assert safety_stock(12, 7, 10, 5) == 34            # 84 - 50
    assert safety_stock(10, 3, 9.3, 2.5) == 7          # 30 - 23.25 = 6.75 -> 7
    assert safety_stock(5, 2, 5, 2) == 0
    assert safety_stock(5, 2, 8, 2) == 0               # negative -> 0


def test_reorder_point():
    assert reorder_point(10, 5) == 50
    assert reorder_point(10.5, 4) == 42
    assert reorder_point(3.3, 4, 7) == 21              # ceil(13.2)=14 + 7
    assert reorder_point(0, 9, 4) == 4


@pytest.mark.parametrize("d,s,h,expected", [
    (1000, 50, 5, 141),     # sqrt(20000)=141.42
    (1200, 100, 3, 283),    # sqrt(80000)=282.84 -> 283 (nearest, not truncated)
    (100, 5, 2, 22),        # sqrt(500)=22.36
    (0, 10, 1, 0),
    (7, 1, 2, 3),           # sqrt(7)=2.6458 -> 3
])
def test_eoq_nearest(d, s, h, expected):
    assert eoq(d, s, h) == expected


def test_eoq_exact_half_rounds_up_and_bad_inputs():
    assert eoq(9, 1, 4) == 2   # 18/4 = 4.5 -> sqrt = 2.12 -> 2
    assert eoq(1, 1, 8) == 1   # x=0.25 -> sqrt 0.5 -> half rounds up
    with pytest.raises(ValueError):
        eoq(100, 5, 0)
    with pytest.raises(ValueError):
        eoq(-1, 5, 2)


def test_order_plan_no_order_when_above_rop():
    assert order_plan(60, 0, 50, 100) == 0
    assert order_plan(30, 21, 50, 100) == 0      # position 51 > 50


def test_order_plan_orders_at_exactly_rop_and_below():
    assert order_plan(50, 0, 50, 100) == 100
    assert order_plan(20, 30, 50, 100) == 100    # position 50
    assert order_plan(10, 0, 50, 100) == 100


def test_order_plan_counts_stock_on_order():
    assert order_plan(10, 100, 50, 100) == 0
    assert order_plan(10, 40, 50, 100) == 100


def test_order_plan_max_stock_cap():
    assert order_plan(10, 0, 50, 100, max_stock=80) == 70
    assert order_plan(10, 0, 50, 100, max_stock=500) == 100
    assert order_plan(40, 10, 50, 100, max_stock=50) == 0       # already at max
    assert order_plan(40, 10, 60, 100, max_stock=30) == 0       # never negative


def test_days_of_cover():
    assert days_of_cover(100, 4) == 25
    assert days_of_cover(0, 4) == 0
    assert days_of_cover(100, 0) is None


def test_stockout_day():
    assert stockout_day(10, [3, 3, 3, 3]) == 4
    assert stockout_day(9, [3, 3, 3]) is None
    assert stockout_day(0, [1]) == 1
    assert stockout_day(5, []) is None
