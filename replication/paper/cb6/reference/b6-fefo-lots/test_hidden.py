import copy
from datetime import date

import pytest

from fefo import ShortageError, allocate, apply_picks, expired_report

TODAY = date(2026, 3, 10)


def L(lot, qty, expiry, sku="S1"):
    return {"lot": lot, "sku": sku, "qty": qty, "expiry": expiry}


LOTS = [
    L("L3", 10, "2026-04-01"),
    L("L1", 5, "2026-03-20"),
    L("L2", 8, "2026-03-20"),
    L("L9", 100, None),
    L("L0", 7, "2026-03-01"),                    # already expired
    L("LZ", 0, "2026-03-15"),                    # empty
    L("L4", 50, "2026-03-15", sku="S2"),
]


def test_fefo_order_ties_by_lot_name():
    assert allocate(LOTS, 12, TODAY, sku="S1") == [("L1", 5), ("L2", 7)]


def test_expired_and_empty_lots_skipped():
    picks = allocate(LOTS, 23, TODAY, sku="S1")
    assert picks == [("L1", 5), ("L2", 8), ("L3", 10)]
    assert all(l not in ("L0", "LZ") for l, _ in picks)


def test_no_expiry_lots_come_last():
    picks = allocate(LOTS, 30, TODAY, sku="S1")
    assert picks == [("L1", 5), ("L2", 8), ("L3", 10), ("L9", 7)]


def test_lot_expiring_today_is_usable():
    lots = [L("A", 4, "2026-03-10"), L("B", 4, "2026-03-11")]
    assert allocate(lots, 5, TODAY) == [("A", 4), ("B", 1)]
    lots2 = [L("A", 4, "2026-03-09"), L("B", 4, "2026-03-11")]
    assert allocate(lots2, 4, TODAY) == [("B", 4)]


def test_min_shelf_days_cutoff_inclusive():
    lots = [L("A", 4, "2026-03-14"), L("B", 4, "2026-03-15"), L("C", 4, "2026-03-16")]
    assert allocate(lots, 12, TODAY, min_shelf_days=5, allow_partial=True) == [("B", 4), ("C", 4)]
    assert allocate(lots, 4, TODAY, min_shelf_days=5) == [("B", 4)]
    assert allocate(lots, 12, TODAY, min_shelf_days=0) == [("A", 4), ("B", 4), ("C", 4)]


def test_shortage_error_and_partial():
    with pytest.raises(ShortageError) as e:
        allocate(LOTS, 500, TODAY, sku="S1")
    assert e.value.missing == 500 - (5 + 8 + 10 + 100)
    assert allocate(LOTS, 500, TODAY, sku="S1", allow_partial=True) == [("L1", 5), ("L2", 8), ("L3", 10), ("L9", 100)]
    assert allocate([L("A", 1, "2026-01-01")], 3, TODAY, allow_partial=True) == []
    with pytest.raises(ShortageError) as e2:
        allocate([], 3, TODAY)
    assert e2.value.missing == 3


def test_sku_filter_and_none_means_all():
    assert allocate(LOTS, 3, TODAY, sku="S2") == [("L4", 3)]
    picks = allocate(LOTS, 60, TODAY)
    assert picks == [("L4", 50), ("L1", 5), ("L2", 5)]


def test_invalid_qty():
    for q in (0, -1):
        with pytest.raises(ValueError):
            allocate(LOTS, q, TODAY)


def test_allocate_does_not_mutate():
    snap = copy.deepcopy(LOTS)
    allocate(LOTS, 20, TODAY, sku="S1")
    assert LOTS == snap


def test_apply_picks_returns_new_lots():
    snap = copy.deepcopy(LOTS)
    picks = [("L1", 5), ("L2", 3)]
    out = apply_picks(LOTS, picks)
    assert LOTS == snap
    by = {l["lot"]: l for l in out}
    assert "L1" not in by                      # emptied -> removed
    assert by["L2"]["qty"] == 5
    assert by["LZ"]["qty"] == 0                # untouched empty lot stays
    assert [l["lot"] for l in out] == ["L3", "L2", "L9", "L0", "LZ", "L4"]
    assert out[0] is not LOTS[0]


def test_apply_picks_overpick_and_roundtrip():
    with pytest.raises(ValueError):
        apply_picks(LOTS, [("L1", 6)])
    picks = allocate(LOTS, 13, TODAY, sku="S1")
    after = apply_picks(LOTS, picks)
    assert sum(l["qty"] for l in after if l["sku"] == "S1") == sum(l["qty"] for l in LOTS if l["sku"] == "S1") - 13


def test_expired_report():
    lots = [L("B", 3, "2026-03-01"), L("A", 2, "2026-03-01"), L("C", 9, "2026-02-01"),
            L("D", 0, "2026-01-01"), L("E", 5, "2026-03-10"), L("F", 5, None), L("G", 1, "2026-03-09")]
    assert expired_report(lots, TODAY) == [
        {"lot": "C", "sku": "S1", "qty": 9, "days_over": 37},
        {"lot": "A", "sku": "S1", "qty": 2, "days_over": 9},
        {"lot": "B", "sku": "S1", "qty": 3, "days_over": 9},
        {"lot": "G", "sku": "S1", "qty": 1, "days_over": 1},
    ]
