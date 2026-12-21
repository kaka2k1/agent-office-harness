import pytest

import skipass as m


def test_default_has_no_peak_days():
    assert m.pass_price(30, 2) == 11400
    assert m.pass_price(30, 2, ()) == 11400
    assert m.pass_price(30, 2, peak=()) == 11400
    assert m.group_quote([30] * 10, 1)["total"] == 54000
    assert m.price_table(1)["adult"] == 6000


def test_peak_day_costs_125_percent_of_the_discounted_day_price():
    assert m.pass_price(30, 1, {1}) == 7500
    assert m.pass_price(30, 2, {1}) == 12900       # 6000*1.25 + 5400
    assert m.pass_price(30, 2, {2}) == 12750       # 6000 + 5400*1.25
    assert m.pass_price(30, 2, {1, 2}) == 14250
    assert m.pass_price(70, 1, [1]) == 6250
    assert m.pass_price(10, 2, (1, 2)) == 7125


def test_peak_on_a_later_day_uses_that_days_discount():
    # day 4 and later cost 70%; peak makes it 87.5%
    assert m.pass_price(30, 4, {4}) == 6000 + 5400 + 4800 + 5250
    assert m.pass_price(30, 6, {6}) == 6000 + 5400 + 4800 + 4200 + 4200 + 5250


def test_peak_numbers_outside_the_pass_are_ignored_and_duplicates_collapse():
    assert m.pass_price(30, 2, {5, 0, -1, 100}) == 11400
    assert m.pass_price(30, 2, [1, 1, 1]) == 12900
    assert m.pass_price(30, 3, range(1, 10)) == m.pass_price(30, 3, {1, 2, 3})
    assert m.pass_price(30, 3, {3, 4, 5}) == 6000 + 5400 + 4800 * 125 // 100


def test_rounding_is_applied_once_to_the_total():
    # youth, 3 days, peak {2, 3}: 4500*(1.00 + 0.90*1.25 + 0.80*1.25) = 14062.5 -> 14063
    assert m.pass_price(15, 3, {2, 3}) == 14063
    # youth, 4 days, peak {2, 4}: 4500*(1.00 + 0.90*1.25 + 0.80 + 0.70*1.25) = 17100 exactly
    # (rounding each day separately would give 17101)
    assert m.pass_price(15, 4, {2, 4}) == 17100
    # youth, 2 days, peak {2}: 9562.5 -> 9563
    assert m.pass_price(15, 2, {2}) == 9563
    # child, 3 days, peak {1}: 3000*(1.25 + 0.9 + 0.8) = 8850
    assert m.pass_price(8, 3, {1}) == 8850
    # senior 2 days peak {2}: 5000*(1.00 + 0.90*1.25) = 10625
    assert m.pass_price(80, 2, {2}) == 10625
    # youth 2 days peak {1}: 4500 * 2.15 = 9675
    assert m.pass_price(15, 2, {1}) == 9675


def test_free_ages_pay_nothing_even_on_peak_days():
    assert m.pass_price(4, 3, {1, 2, 3}) == 0


def test_group_quote_with_peak_and_paying_persons():
    r = m.group_quote([30] * 10 + [4, 4], 1, {1})
    assert r["prices"] == [7500] * 10 + [0, 0]
    assert r["subtotal"] == 75000 and r["group_discount"] == 7500 and r["total"] == 67500
    r = m.group_quote([30] * 9 + [4] * 5, 1, peak={1})
    assert r["group_discount"] == 0 and r["total"] == 67500
    r = m.group_quote([30, 15], 2, peak=[2])
    assert r["prices"] == [12750, 9563]


def test_group_discount_rounds_half_up_on_subtotal_with_peak():
    ages = [15] * 5 + [30] * 5
    r = m.group_quote(ages, 3, {2, 3})
    assert r["prices"] == [14063] * 5 + [18750] * 5
    assert r["subtotal"] == 164065
    assert r["group_discount"] == 16407          # 16406.5 -> up
    assert r["total"] == 164065 - 16407


def test_price_table_with_peak():
    assert m.price_table(2, {1}) == {"adult": 12900, "senior": 10750, "youth": 9675, "child": 6450}
    assert m.price_table(2, peak={2}) == {"adult": 12750, "senior": 10625, "youth": 9563, "child": 6375}
    assert list(m.price_table(3, {1})) == ["adult", "senior", "youth", "child"]
    assert m.price_table(1, {9}) == m.price_table(1)


def test_invalid_days_with_peak():
    for call in (
        lambda: m.pass_price(30, 0, {1}),
        lambda: m.group_quote([30], 0, {1}),
        lambda: m.price_table(0, {1}),
        lambda: m.pass_price(-1, 2, {1}),
    ):
        with pytest.raises(ValueError):
            call()
