import pytest

from rental import base_price, compare_classes, quote

RATES = {"economy": 4000, "suv": 9000, "odd": 4010}
EXTRA = {"gps": 500, "seat": 300}


def test_defaults_unchanged():
    q = quote("economy", "2024-03-04 09:00", "2024-03-11 09:00", RATES)
    assert (q["days"], q["base"], q["discount"], q["total"]) == (7, 28000, 2800, 25200)
    assert q["extras"] == 0
    assert base_price("suv", "2024-03-04 09:00", "2024-03-06 09:00", RATES, 0) == 18000


def test_weekend_surcharge_applies_to_sat_sun_blocks():
    # Mon 4 .. Wed 6: no weekend day
    assert base_price("economy", "2024-03-04 09:00", "2024-03-07 09:00", RATES, 25) == 12000
    # Fri 8 18:00 -> Mon 11 17:00: 3 blocks Fri, Sat, Sun
    assert base_price("economy", "2024-03-08 18:00", "2024-03-11 17:00", RATES, 25) == 4000 + 5000 + 5000
    assert base_price("economy", "2024-03-08 18:00", "2024-03-11 17:00", RATES, weekend_pct=50) == 4000 + 6000 + 6000


def test_block_date_is_pickup_date_plus_index():
    # Sat 9 23:00 -> Mon 11 01:00 = 26 hours = 2 blocks: Sat 9 and Sun 10 (Monday's date is not used)
    assert base_price("economy", "2024-03-09 23:00", "2024-03-11 01:00", RATES, 100) == 8000 + 8000
    # Sun 10 10:00 -> Mon 11 10:00 = 1 block dated Sunday
    assert base_price("economy", "2024-03-10 10:00", "2024-03-11 10:00", RATES, 100) == 8000
    # Fri 8 10:00 -> Sat 9 10:01 = 2 blocks: Fri and Sat
    assert base_price("economy", "2024-03-08 10:00", "2024-03-09 10:01", RATES, 100) == 4000 + 8000


def test_weekend_rounding_is_half_up_per_day():
    # 4010 * 1.25 = 5012.5 -> 5013 for each weekend day
    assert base_price("odd", "2024-03-09 09:00", "2024-03-11 09:00", RATES, 25) == 5013 * 2
    assert base_price("odd", "2024-03-09 09:00", "2024-03-10 09:00", RATES, 25) == 5013


def test_quote_discount_on_surcharged_base():
    q = quote("economy", "2024-03-04 09:00", "2024-03-11 09:00", RATES, 25)
    assert q["days"] == 7 and q["base"] == 5 * 4000 + 2 * 5000
    assert q["discount"] == 3000 and q["total"] == 27000
    q = quote("odd", "2024-03-04 09:00", "2024-03-11 09:00", RATES, 25)
    assert q["base"] == 5 * 4010 + 2 * 5013 == 30076
    assert q["discount"] == 3008 and q["total"] == 30076 - 3008      # 3007.6 -> 3008


def test_extras_not_discounted_nor_surcharged():
    q = quote("economy", "2024-03-04 09:00", "2024-03-11 09:00", RATES, 25, ["gps", "seat"], EXTRA)
    assert q["extras"] == 800 * 7 and q["discount"] == 3000
    assert q["total"] == 30000 - 3000 + 5600
    q = quote("economy", "2024-03-09 10:00", "2024-03-09 18:00", RATES, extras=["gps"], extra_rates=EXTRA)
    assert q["days"] == 1 and q["base"] == 4000 and q["extras"] == 500 and q["total"] == 4500


def test_duplicate_extras_count_once():
    q = quote("economy", "2024-03-04 09:00", "2024-03-06 09:00", RATES, 0, ["gps", "gps", "seat"], EXTRA)
    assert q["extras"] == 800 * 2
    assert q["total"] == 8000 + 1600
    q = quote("economy", "2024-03-04 09:00", "2024-03-06 09:00", RATES, 0, ("gps",), EXTRA)
    assert q["extras"] == 1000


def test_compare_classes_with_new_params():
    rows = compare_classes("2024-03-08 18:00", "2024-03-11 17:00", RATES, 25)
    assert rows == [("economy", 14000), ("odd", 4010 + 5013 * 2), ("suv", 9000 + 11250 * 2)]
    rows = compare_classes("2024-03-08 18:00", "2024-03-11 17:00", RATES, 0, ["gps"], EXTRA)
    assert rows == [("economy", 12000 + 1500), ("odd", 12030 + 1500), ("suv", 27000 + 1500)]


def test_class_order_ties_by_name():
    rates = {"b": 1000, "a": 1000, "c": 900}
    assert compare_classes("2024-03-04 09:00", "2024-03-05 09:00", rates, 10) == [("c", 900), ("a", 1000), ("b", 1000)]


def test_errors():
    with pytest.raises(ValueError):
        base_price("economy", "2024-03-04 09:00", "2024-03-05 09:00", RATES, -1)
    with pytest.raises(ValueError):
        quote("economy", "2024-03-04 09:00", "2024-03-05 09:00", RATES, 0, ["wifi"], EXTRA)
    with pytest.raises(ValueError):
        quote("economy", "2024-03-04 09:00", "2024-03-05 09:00", RATES, 0, ["gps"])
    with pytest.raises(ValueError):
        quote("economy", "2024-03-05 09:00", "2024-03-04 09:00", RATES, 10)
    with pytest.raises(ValueError):
        compare_classes("2024-03-04 09:00", "2024-03-05 09:00", RATES, -5)
