import pytest

from depreciation import (book_value_at, declining_balance, schedule,
                          straight_line, sum_of_years)


def test_straight_line_even():
    assert straight_line(10000, 0, 4) == [2500, 2500, 2500, 2500]
    assert straight_line(100000, 10000, 5) == [18000] * 5


def test_straight_line_remainder_goes_to_earliest_years():
    assert straight_line(100003, 3, 3) == [33334, 33333, 33333]
    assert straight_line(11, 0, 4) == [3, 3, 3, 2]
    assert straight_line(2, 0, 5) == [1, 1, 0, 0, 0]
    assert sum(straight_line(100002, 3, 7)) == 99999


def test_invalid_parameters():
    for fn in (straight_line, sum_of_years, declining_balance):
        with pytest.raises(ValueError):
            fn(1000, 0, 0)
        with pytest.raises(ValueError):
            fn(1000, -1, 3)
        with pytest.raises(ValueError):
            fn(1000, 2000, 3)


def test_zero_depreciable_amount():
    assert straight_line(5000, 5000, 3) == [0, 0, 0]
    assert sum_of_years(5000, 5000, 3) == [0, 0, 0]
    assert declining_balance(5000, 5000, 3) == [0, 0, 0]


def test_sum_of_years_basic():
    assert sum_of_years(100000, 10000, 5) == [30000, 24000, 18000, 12000, 6000]


def test_sum_of_years_last_year_absorbs_rounding():
    r = sum_of_years(1000, 1, 3)
    assert r == [500, 333, 166]
    assert sum(r) == 999
    r = sum_of_years(5, 0, 3)               # 2.5 -> 3 (half up), 1.67 -> 2, rest 0
    assert r == [3, 2, 0]
    assert sum(sum_of_years(123457, 1234, 7)) == 123457 - 1234


def test_declining_balance_double():
    r = declining_balance(100000, 10000, 5)
    assert r == [40000, 24000, 14400, 8640, 2960]
    assert sum(r) == 90000


def test_declining_balance_switches_to_straight_line():
    # factor 1.5: year 4 db = 10290 but straight line on the rest = 12150
    r = declining_balance(100000, 10000, 5, 1.5)
    assert r == [30000, 21000, 14700, 12150, 12150]
    r = declining_balance(50000, 0, 4)
    assert r == [25000, 12500, 6250, 6250]


def test_declining_balance_one_year_and_never_below_salvage():
    assert declining_balance(1000, 0, 1) == [1000]
    assert declining_balance(1000, 400, 1) == [600]
    r = declining_balance(1000, 900, 4)
    assert sum(r) == 100
    assert all(d >= 0 for d in r)


def test_schedule_rows():
    rows = schedule(100000, 10000, 5, "db")
    assert rows[0] == {"year": 1, "depreciation": 40000, "accumulated": 40000, "book_value": 60000}
    assert rows[-1] == {"year": 5, "depreciation": 2960, "accumulated": 90000, "book_value": 10000}
    assert [r["year"] for r in rows] == [1, 2, 3, 4, 5]
    rows = schedule(100003, 3, 3)
    assert [r["depreciation"] for r in rows] == [33334, 33333, 33333]
    assert rows[-1]["book_value"] == 3


def test_schedule_default_method_is_straight_line_and_syd():
    assert schedule(10000, 0, 4)[0]["depreciation"] == 2500
    rows = schedule(1000, 1, 3, "syd")
    assert [r["depreciation"] for r in rows] == [500, 333, 166]
    assert rows[-1]["book_value"] == 1


def test_schedule_unknown_method():
    with pytest.raises(ValueError):
        schedule(1000, 0, 3, "magic")


def test_book_value_at():
    assert book_value_at(100000, 10000, 5, "db", 0) == 100000
    assert book_value_at(100000, 10000, 5, "db", 2) == 36000
    assert book_value_at(100000, 10000, 5, "db", 5) == 10000
    assert book_value_at(100000, 10000, 5, "db", 9) == 10000
    assert book_value_at(100000, 10000, 5, "sl", 1) == 82000
    with pytest.raises(ValueError):
        book_value_at(100000, 10000, 5, "sl", -1)
