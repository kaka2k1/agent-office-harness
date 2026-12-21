import pytest

import skipass as m


def test_age_groups():
    got = [m.age_group(a) for a in (0, 5, 6, 12, 13, 17, 18, 64, 65, 90)]
    assert got == ["free", "free", "child", "child", "youth", "youth", "adult", "adult", "senior", "senior"]
    with pytest.raises(ValueError):
        m.age_group(-1)


def test_day_pct():
    assert [m.day_pct(d) for d in (1, 2, 3, 4, 5, 9)] == [100, 90, 80, 70, 70, 70]
    with pytest.raises(ValueError):
        m.day_pct(0)


def test_pass_price():
    assert m.pass_price(30, 1) == 6000
    assert m.pass_price(30, 2) == 11400
    assert m.pass_price(30, 5) == 24600
    assert m.pass_price(70, 3) == 5000 * 270 // 100
    assert m.pass_price(3, 4) == 0
    assert m.pass_price(10, 1) == 3000
    with pytest.raises(ValueError):
        m.pass_price(30, 0)


def test_group_quote_discount_counts_paying_persons():
    r = m.group_quote([30] * 10 + [4], 1)
    assert r["prices"] == [6000] * 10 + [0]
    assert r["subtotal"] == 60000 and r["group_discount"] == 6000 and r["total"] == 54000
    r = m.group_quote([30] * 9 + [4, 4, 4], 1)
    assert r["group_discount"] == 0 and r["total"] == 54000
    assert m.group_quote([], 2) == {"prices": [], "subtotal": 0, "group_discount": 0, "total": 0}


def test_price_table():
    assert m.price_table(1) == {"adult": 6000, "senior": 5000, "youth": 4500, "child": 3000}
    assert list(m.price_table(2)) == ["adult", "senior", "youth", "child"]
    assert m.price_table(2)["youth"] == 8550
    with pytest.raises(ValueError):
        m.price_table(0)
