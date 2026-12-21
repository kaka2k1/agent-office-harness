import pytest

from taxbands import (band_breakdown, effective_rate, gross_from_net,
                      marginal_rate, tax_for, validate_bands)

BANDS = [(10000, 0), (40000, 10), (100000, 25), (None, 30)]


def test_validate_bands():
    validate_bands(BANDS)
    validate_bands([(None, 5)])
    for bad in ([], [(100, 5)], [(100, 5), (50, 6), (None, 7)], [(100, 5), (100, 6), (None, 7)],
                [(None, 5), (None, 6)], [(100, -1), (None, 5)], [(100, 5), (None, 100)]):
        with pytest.raises(ValueError):
            validate_bands(bad)


def test_tax_for_values():
    assert tax_for(0, BANDS) == 0
    assert tax_for(9999, BANDS) == 0
    assert tax_for(10000, BANDS) == 0
    assert tax_for(25000, BANDS) == 1500
    assert tax_for(40000, BANDS) == 3000
    assert tax_for(100000, BANDS) == 18000
    assert tax_for(123456, BANDS) == 25037


def test_tax_for_invalid_inputs():
    with pytest.raises(ValueError):
        tax_for(-1, BANDS)
    with pytest.raises(ValueError):
        tax_for(100, [(50, 5), (40, 6), (None, 7)])


def test_tax_rounded_once_at_the_end():
    bands = [(5, 10), (None, 10)]
    # 5 * 10% = 0.5 and 5 * 10% = 0.5 -> total 1.0 -> 1 (not 1 + 1)
    assert tax_for(10, bands) == 1
    assert tax_for(1, [(None, 50)]) == 1          # 0.5 -> 1 (half up)
    assert tax_for(10, [(None, 15)]) == 2         # 1.5 -> 2
    assert tax_for(15, [(100, 7), (None, 15)]) == 1   # 1.05 -> 1


def test_band_breakdown_only_taxed_bands_and_per_band_rounding():
    rows = band_breakdown(123456, BANDS)
    assert rows == [
        {"from": 0, "to": 10000, "taxable": 10000, "rate": 0, "tax": 0},
        {"from": 10000, "to": 40000, "taxable": 30000, "rate": 10, "tax": 3000},
        {"from": 40000, "to": 100000, "taxable": 60000, "rate": 25, "tax": 15000},
        {"from": 100000, "to": None, "taxable": 23456, "rate": 30, "tax": 7037},
    ]
    assert band_breakdown(0, BANDS) == []
    assert [r["to"] for r in band_breakdown(25000, BANDS)] == [10000, 40000]
    two = band_breakdown(10, [(5, 10), (None, 10)])
    assert [r["tax"] for r in two] == [1, 1]       # each band rounded on its own


def test_band_breakdown_skips_untouched_and_exact_boundary():
    rows = band_breakdown(10000, BANDS)
    assert len(rows) == 1 and rows[0]["to"] == 10000
    rows = band_breakdown(10001, BANDS)
    assert len(rows) == 2 and rows[1]["taxable"] == 1


def test_marginal_rate_boundary_belongs_to_next_band():
    assert marginal_rate(0, BANDS) == 0
    assert marginal_rate(9999, BANDS) == 0
    assert marginal_rate(10000, BANDS) == 10
    assert marginal_rate(39999, BANDS) == 10
    assert marginal_rate(40000, BANDS) == 25
    assert marginal_rate(100000, BANDS) == 30
    assert marginal_rate(10 ** 9, BANDS) == 30


def test_effective_rate():
    assert effective_rate(0, BANDS) == 0.0
    assert effective_rate(25000, BANDS) == 6.0
    assert effective_rate(40000, BANDS) == 7.5
    assert effective_rate(123456, BANDS) == 20.28
    assert effective_rate(5, [(None, 15)]) == 20.0     # tax 1 of 5


def test_gross_from_net_simple_bands():
    assert gross_from_net(0, BANDS) == 0
    assert gross_from_net(5000, BANDS) == 5000
    assert gross_from_net(10000, BANDS) == 10000
    assert gross_from_net(35000, BANDS) == 37778
    assert gross_from_net(80000, BANDS) == 97333


def test_gross_from_net_is_smallest_on_plateaus():
    steep = [(1000, 0), (None, 90)]
    # net(1000) = net(1001) = 1000: the smallest gross wins
    assert gross_from_net(1000, steep) == 1000
    assert gross_from_net(1003, steep) == 1026
    assert gross_from_net(1011, steep) == 1106
    for n in (999, 1000, 1004, 1011):
        g = gross_from_net(n, steep)
        assert g - tax_for(g, steep) >= n
        assert g == 0 or (g - 1) - tax_for(g - 1, steep) < n


def test_gross_from_net_invalid():
    with pytest.raises(ValueError):
        gross_from_net(-1, BANDS)
