import pytest

from rental import base_price, compare_classes, day_dates, long_rental_discount, quote, rental_days

RATES = {"economy": 4000, "suv": 9000}


def test_rental_days():
    assert rental_days("2024-03-04 09:00", "2024-03-05 09:00") == 1
    assert rental_days("2024-03-04 09:00", "2024-03-05 09:01") == 2
    assert rental_days("2024-03-04 09:00", "2024-03-04 12:00") == 1
    with pytest.raises(ValueError):
        rental_days("2024-03-04 09:00", "2024-03-04 09:00")


def test_day_dates():
    assert day_dates("2024-03-08 18:00", "2024-03-11 17:00") == ["2024-03-08", "2024-03-09", "2024-03-10"]


def test_base_and_discount():
    assert base_price("economy", "2024-03-04 09:00", "2024-03-07 09:00", RATES) == 12000
    assert long_rental_discount(10005, 7) == 1001
    assert long_rental_discount(10005, 6) == 0
    with pytest.raises(ValueError):
        base_price("van", "2024-03-04 09:00", "2024-03-07 09:00", RATES)


def test_quote_and_compare():
    q = quote("suv", "2024-03-04 09:00", "2024-03-11 09:00", RATES)
    assert q["days"] == 7 and q["base"] == 63000 and q["discount"] == 6300 and q["total"] == 56700
    assert compare_classes("2024-03-04 09:00", "2024-03-06 09:00", RATES) == [("economy", 8000), ("suv", 18000)]
