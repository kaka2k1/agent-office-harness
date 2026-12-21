import pytest

from shelflife import accept_on_receipt, markdown_price, remaining_days, review, status, total_days


def test_remaining_and_total_days():
    assert remaining_days("2026-03-11", "2026-03-08") == 3
    assert remaining_days("2026-03-11", "2026-03-11") == 0
    assert remaining_days("2026-03-11", "2026-03-13") == -2
    assert remaining_days("2026-03-02", "2026-02-27") == 3
    assert total_days("2026-03-01", "2026-03-11") == 10
    with pytest.raises(ValueError):
        total_days("2026-03-11", "2026-03-11")
    with pytest.raises(ValueError):
        total_days("2026-03-12", "2026-03-11")


def test_accept_on_receipt_boundary_inclusive():
    # total 10 days, 60% -> need >= 6 days left
    assert accept_on_receipt("2026-03-01", "2026-03-11", "2026-03-05") is True    # 6 left
    assert accept_on_receipt("2026-03-01", "2026-03-11", "2026-03-06") is False   # 5 left
    assert accept_on_receipt("2026-03-01", "2026-03-11", "2026-03-01", min_pct=100) is True
    assert accept_on_receipt("2026-03-01", "2026-03-11", "2026-03-02", min_pct=100) is False
    assert accept_on_receipt("2026-03-01", "2026-03-11", "2026-03-10", min_pct=10) is True   # 1 left = 10%
    assert accept_on_receipt("2026-03-01", "2026-03-11", "2026-03-12", min_pct=0) is False


def test_accept_validation():
    with pytest.raises(ValueError):
        accept_on_receipt("2026-03-01", "2026-03-11", "2026-03-02", min_pct=101)
    with pytest.raises(ValueError):
        accept_on_receipt("2026-03-01", "2026-03-11", "2026-03-02", min_pct=-1)


def test_status_expiry_day_is_last_day():
    assert status("2026-03-01", "2026-03-11", "2026-03-11") == "last_day"
    assert status("2026-03-01", "2026-03-11", "2026-03-12") == "expired"
    assert status("2026-03-01", "2026-03-11", "2026-03-30") == "expired"
    assert status("2026-03-01", "2026-03-11", "2026-03-10") == "markdown"   # 1 day left of 10


def test_status_one_day_left_is_not_last_day():
    assert status("2026-03-01", "2026-03-31", "2026-03-30") == "markdown"
    assert status("2026-03-01", "2026-03-31", "2026-03-31") == "last_day"


def test_status_markdown_threshold_inclusive():
    # total 20 days: 25% == 5 days left
    assert status("2026-02-24", "2026-03-16", "2026-03-11") == "markdown"   # exactly 5 left
    assert status("2026-02-24", "2026-03-16", "2026-03-10") == "ok"         # 6 left
    assert status("2026-02-24", "2026-03-16", "2026-03-12") == "markdown"   # 4 left
    # total 10: 2.5 days -> 2 left is markdown, 3 left is ok
    assert status("2026-03-01", "2026-03-11", "2026-03-09") == "markdown"
    assert status("2026-03-01", "2026-03-11", "2026-03-08") == "ok"


def test_markdown_price_half_up():
    assert markdown_price(1995, "markdown") == 1397
    assert markdown_price(1999, "last_day") == 1000
    assert markdown_price(1999, "ok") == 1999
    assert markdown_price(1000, "markdown") == 700
    assert markdown_price(1, "last_day") == 1       # 0.5 -> 1
    assert markdown_price(3, "markdown") == 2       # 2.1 -> 2
    assert markdown_price(0, "markdown") == 0
    assert markdown_price(500, "expired") is None


def _items():
    return [
        {"sku": "a", "qty": 10, "cost_cents": 100, "price_cents": 1995, "produced": "2026-02-24", "expires": "2026-03-16"},
        {"sku": "b", "qty": 4, "cost_cents": 500, "price_cents": 1999, "produced": "2026-03-01", "expires": "2026-03-11"},
        {"sku": "c", "qty": 3, "cost_cents": 700, "price_cents": 900, "produced": "2026-03-01", "expires": "2026-03-10"},
        {"sku": "d", "qty": 2, "cost_cents": 200, "price_cents": 500, "produced": "2026-03-01", "expires": "2026-03-31"},
    ]


def test_review_groups_and_values():
    r = review(_items(), "2026-03-11")
    assert r["markdown"] == ["a"]
    assert r["last_day"] == ["b"]
    assert r["expired"] == ["c"]
    assert r["ok"] == ["d"]
    assert r["write_off_cents"] == 2100
    assert r["sellable_value_cents"] == 10 * 1397 + 4 * 1000 + 2 * 500


def test_review_sorted_and_empty():
    items = list(reversed(_items()))
    items.append({"sku": "0z", "qty": 0, "cost_cents": 1, "price_cents": 1, "produced": "2026-03-01", "expires": "2026-03-31"})
    r = review(items, "2026-03-02")
    assert r["ok"] == ["0z", "a", "b", "c", "d"]
    assert review([], "2026-03-02") == {"ok": [], "markdown": [], "last_day": [], "expired": [],
                                         "write_off_cents": 0, "sellable_value_cents": 0}


def test_review_validation():
    items = _items()
    with pytest.raises(ValueError):
        review(items + [dict(items[0])], "2026-03-11")
    bad = dict(items[0], sku="zz", qty=-1)
    with pytest.raises(ValueError):
        review(items + [bad], "2026-03-11")
