import pytest

from sigfig import round_sig, format_sig, count_sig, product_sig


@pytest.mark.parametrize("x,n,expected", [
    (2.5, 1, 3.0),
    (-2.5, 1, -3.0),
    (1.15, 2, 1.2),
    (0.125, 2, 0.13),
    (123456, 2, 120000.0),
    (0.00098765, 3, 0.000988),
    (3.5, 1, 4.0),
    (1.005, 3, 1.01),
])
def test_round_sig_half_up(x, n, expected):
    assert round_sig(x, n) == expected


def test_round_sig_zero_and_invalid():
    assert round_sig(0, 3) == 0.0
    assert isinstance(round_sig(0, 3), float)
    for bad in (0, -1, 1.5):
        with pytest.raises(ValueError):
            round_sig(12.3, bad)
    with pytest.raises(ValueError):
        format_sig(12.3, 0)


@pytest.mark.parametrize("x,n,expected", [
    (123.456, 4, "123.5"),
    (5, 3, "5.00"),
    (100, 3, "100"),
    (120, 3, "120"),
    (0.00123456, 3, "0.00123"),
    (-0.0123, 2, "-0.012"),
    (0.5, 1, "0.5"),
])
def test_format_fixed(x, n, expected):
    assert format_sig(x, n) == expected


@pytest.mark.parametrize("x,n,expected", [
    (1234, 3, "1.23e+3"),
    (1200, 3, "1.20e+3"),
    (5000, 1, "5e+3"),
    (-123456, 2, "-1.2e+5"),
    (12345678, 4, "1.235e+7"),
])
def test_format_scientific(x, n, expected):
    assert format_sig(x, n) == expected


@pytest.mark.parametrize("x,n,expected", [
    (999.9, 3, "1.00e+3"),
    (9.99, 2, "10"),
    (0.0999, 2, "0.10"),
    (99.95, 3, "100"),
    (-9.96, 2, "-10"),
    (9999, 2, "1.0e+4"),
])
def test_format_carry_changes_digit_count(x, n, expected):
    assert format_sig(x, n) == expected


def test_format_zero():
    assert format_sig(0, 1) == "0"
    assert format_sig(0, 3) == "0.00"
    assert format_sig(0.0, 2) == "0.0"


@pytest.mark.parametrize("s,expected", [
    ("1200", 2),
    ("1200.", 4),
    ("120.0", 4),
    ("0.0120", 3),
    ("100", 1),
    ("1.20e3", 3),
    ("-0.050", 2),
    ("+4500", 2),
    ("0.00", 2),
    ("0", 1),
    ("007", 1),
    ("3.00E-4", 3),
])
def test_count_sig(s, expected):
    assert count_sig(s) == expected


def test_count_sig_invalid():
    for bad in ("", "abc", "1.2.3", "--1", "."):
        with pytest.raises(ValueError):
            count_sig(bad)


def test_product_sig():
    assert product_sig("2.50", "3.1") == "7.8"
    assert product_sig("1200", "0.50") == "6.0e+2"
    assert product_sig("1200", "0.5") == "6e+2"
    assert product_sig("12.0", "3.000") == "36.0"
    assert product_sig("0.0030", "4.0") == "0.012"
    assert product_sig("9.9", "1.1") == "11"
