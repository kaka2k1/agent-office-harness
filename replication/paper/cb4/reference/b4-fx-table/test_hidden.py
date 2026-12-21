from fractions import Fraction

import pytest

from fx import RateTable


@pytest.fixture
def table():
    t = RateTable()
    t.set_rate("USD", "EUR", 0.9)
    t.set_rate("USD", "JPY", 150)
    t.set_rate("EUR", "VND", 27000)
    t.set_rate("GBP", "USD", 1.25)
    t.set_rate("USD", "KWD", 0.3)
    return t


def test_set_rate_validation():
    t = RateTable()
    with pytest.raises(ValueError):
        t.set_rate("USD", "USD", 1)
    with pytest.raises(ValueError):
        t.set_rate("USD", "EUR", 0)
    with pytest.raises(ValueError):
        t.set_rate("USD", "EUR", -2)


def test_get_rate_same_direct_inverse(table):
    assert table.get_rate("USD", "USD") == Fraction(1)
    assert table.get_rate("USD", "EUR") == Fraction(9, 10)
    assert table.get_rate("EUR", "USD") == Fraction(10, 9)
    assert table.get_rate("VND", "EUR") == Fraction(1, 27000)


def test_get_rate_cross_through_usd(table):
    assert table.get_rate("EUR", "JPY") == Fraction(500, 3)       # (1/0.9) * 150
    assert table.get_rate("GBP", "EUR") == Fraction(9, 8)         # 1.25 * 0.9


def test_explicit_reverse_rate_beats_inverse(table):
    table.set_rate("EUR", "USD", 1.2)
    assert table.get_rate("EUR", "USD") == Fraction(6, 5)
    assert table.get_rate("USD", "EUR") == Fraction(9, 10)
    # cross rates use the explicit leg too: 1.2 * 150
    assert table.get_rate("EUR", "JPY") == Fraction(180)


def test_direct_rate_beats_cross(table):
    table.set_rate("EUR", "JPY", 160)
    assert table.get_rate("EUR", "JPY") == Fraction(160)


def test_no_rate_raises_keyerror(table):
    with pytest.raises(KeyError):
        table.get_rate("VND", "JPY")          # VND has no link to USD
    with pytest.raises(KeyError):
        table.get_rate("XXX", "USD")
    with pytest.raises(KeyError):
        table.convert(100, "XXX", "USD")


def test_convert_uses_currency_decimals(table):
    assert table.convert(10000, "USD", "EUR") == 9000        # 100.00 USD -> 90.00 EUR
    assert table.convert(10000, "USD", "JPY") == 15000       # JPY has 0 decimals
    assert table.convert(1000, "JPY", "USD") == 667          # 1000 JPY = 6.6667 USD
    assert table.convert(100, "USD", "KWD") == 300           # KWD has 3 decimals
    assert table.convert(250, "EUR", "VND") == 67500


def test_convert_rounds_half_away_from_zero(table):
    assert table.convert(5, "USD", "JPY") == 8               # 7.5 -> 8
    assert table.convert(-5, "USD", "JPY") == -8             # -7.5 -> -8
    assert table.convert(-1, "USD", "KWD") == -3
    assert table.convert(1, "USD", "JPY") == 2               # 1.5 -> 2
    assert table.convert(-1, "USD", "JPY") == -2


def test_convert_zero_and_same_currency(table):
    assert table.convert(0, "USD", "EUR") == 0
    assert table.convert(12345, "EUR", "EUR") == 12345
    assert table.convert(777, "JPY", "JPY") == 777


def test_convert_table_order_and_missing(table):
    out = table.convert_table(10000, "USD", ["JPY", "EUR", "VND", "XXX"])
    assert list(out) == ["JPY", "EUR", "VND", "XXX"]
    assert out == {"JPY": 15000, "EUR": 9000, "VND": None, "XXX": None}


def test_currencies_sorted(table):
    assert table.currencies() == ["EUR", "GBP", "JPY", "KWD", "USD", "VND"]
    assert RateTable().currencies() == []


def test_rate_overwrite(table):
    table.set_rate("USD", "EUR", 0.5)
    assert table.convert(10000, "USD", "EUR") == 5000
