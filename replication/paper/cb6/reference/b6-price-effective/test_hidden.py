import pytest

from pricelist import PriceList


def build():
    pl = PriceList()
    pl.add("tee", 2000, "2026-01-01")                                  # base, open ended
    pl.add("tee", 1500, "2026-03-01", "2026-03-15")                    # promo
    pl.add("tee", 1800, "2026-02-01", None, channel="web")             # web-only price
    return pl


def test_base_price_and_unknown_sku():
    pl = build()
    assert pl.price_on("tee", "2025-12-31") is None
    assert pl.price_on("tee", "2026-01-01") == 2000
    assert pl.price_on("tee", "2027-06-30") == 2000
    assert pl.price_on("shirt", "2026-01-01") is None


def test_start_inclusive_end_exclusive():
    pl = build()
    assert pl.price_on("tee", "2026-02-28") == 2000
    assert pl.price_on("tee", "2026-03-01") == 1500
    assert pl.price_on("tee", "2026-03-14") == 1500
    assert pl.price_on("tee", "2026-03-15") == 2000


def test_latest_added_entry_wins_on_overlap():
    pl = build()
    pl.add("tee", 1400, "2026-03-10", "2026-03-20")
    assert pl.price_on("tee", "2026-03-09") == 1500
    assert pl.price_on("tee", "2026-03-12") == 1400
    assert pl.price_on("tee", "2026-03-15") == 1400
    assert pl.price_on("tee", "2026-03-20") == 2000


def test_channel_specific_beats_generic_even_when_generic_is_newer():
    pl = build()
    pl.add("tee", 1000, "2026-03-05", "2026-03-06")                    # newer generic flash sale
    assert pl.price_on("tee", "2026-03-05") == 1000
    assert pl.price_on("tee", "2026-03-05", "web") == 1800
    assert pl.price_on("tee", "2026-03-03", "web") == 1800


def test_channel_without_override_sees_generic_prices():
    pl = build()
    assert pl.price_on("tee", "2026-02-10") == 2000
    assert pl.price_on("tee", "2026-02-10", "app") == 2000
    assert pl.price_on("tee", "2026-02-10", "web") == 1800
    assert pl.price_on("tee", "2026-01-15", "web") == 2000
    assert pl.price_on("tee", "2026-03-05", "app") == 1500


def test_add_validation():
    pl = PriceList()
    with pytest.raises(ValueError):
        pl.add("x", -1, "2026-01-01")
    with pytest.raises(ValueError):
        pl.add("x", 10, "2026-01-10", "2026-01-10")
    with pytest.raises(ValueError):
        pl.add("x", 10, "2026-01-10", "2026-01-01")
    pl.add("x", 0, "2026-01-01")
    assert pl.price_on("x", "2026-01-01") == 0


def test_history_merges_equal_adjacent_segments():
    pl = build()
    assert pl.history("tee") == [("2026-01-01", "2026-03-01", 2000), ("2026-03-01", "2026-03-15", 1500),
                                 ("2026-03-15", None, 2000)]
    assert pl.history("tee", "web") == [("2026-01-01", "2026-02-01", 2000), ("2026-02-01", None, 1800)]
    assert pl.history("nothing") == []


def test_history_gaps_and_touching_segments():
    pl = PriceList()
    pl.add("x", 100, "2026-01-01", "2026-01-10")
    pl.add("x", 120, "2026-02-01")
    assert pl.history("x") == [("2026-01-01", "2026-01-10", 100), ("2026-02-01", None, 120)]
    pl.add("y", 100, "2026-01-01", "2026-01-10")
    pl.add("y", 110, "2026-01-10", "2026-01-20")
    assert pl.history("y") == [("2026-01-01", "2026-01-10", 100), ("2026-01-10", "2026-01-20", 110)]
    pl.add("z", 5, "2026-01-01", "2026-01-10")
    pl.add("z", 5, "2026-01-10", "2026-01-20")
    assert pl.history("z") == [("2026-01-01", "2026-01-20", 5)]


def test_history_resolves_overlaps_by_insertion_order():
    pl = PriceList()
    pl.add("w", 100, "2026-01-01")
    pl.add("w", 90, "2026-02-01", "2026-02-10")
    pl.add("w", 80, "2026-01-15", "2026-03-01")
    assert pl.history("w") == [("2026-01-01", "2026-01-15", 100), ("2026-01-15", "2026-03-01", 80),
                               ("2026-03-01", None, 100)]


def test_next_change():
    pl = build()
    assert pl.next_change("tee", "2026-01-10") == "2026-03-01"      # web start on 02-01 does not change generic
    assert pl.next_change("tee", "2026-03-01") == "2026-03-15"      # promo end changes the price back
    assert pl.next_change("tee", "2026-03-15") is None
    assert pl.next_change("tee", "2026-01-10", "web") == "2026-02-01"
    assert pl.next_change("tee", "2025-06-01") == "2026-01-01"
    assert pl.next_change("shirt", "2026-01-01") is None
