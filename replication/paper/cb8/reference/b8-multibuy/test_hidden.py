import pytest

from multibuy import deal_discount, expand_units, price_cart, validate_deals


def L(sku, price, qty):
    return {"sku": sku, "unit_cents": price, "qty": qty}


def test_expand_units():
    assert expand_units([L("a", 100, 2), L("b", 50, 1), L("c", 10, 0)]) == [("a", 100), ("a", 100), ("b", 50)]
    assert expand_units([]) == []
    with pytest.raises(ValueError):
        expand_units([L("a", 100, -1)])
    with pytest.raises(ValueError):
        expand_units([L("a", -5, 1)])


def test_validate_deals():
    validate_deals([])
    validate_deals([{"type": "n_for", "skus": ["a"], "n": 2, "price": 0}, {"type": "cheapest_free", "skus": ["b"], "n": 2}])
    with pytest.raises(ValueError):
        validate_deals([{"type": "bogo", "skus": ["a"], "n": 2}])
    with pytest.raises(ValueError):
        validate_deals([{"type": "cheapest_free", "skus": ["a"], "n": 1}])
    with pytest.raises(ValueError):
        validate_deals([{"type": "n_for", "skus": ["a"], "n": 2, "price": -1}])
    with pytest.raises(ValueError):
        validate_deals([{"type": "n_for", "skus": ["a", "b"], "n": 2, "price": 5},
                        {"type": "cheapest_free", "skus": ["c", "b"], "n": 2}])


def test_n_for_takes_most_expensive_first():
    cart = [L("a", 400, 2), L("b", 300, 1), L("c", 200, 2)]
    deals = [{"type": "n_for", "skus": ["a", "b", "c"], "n": 3, "price": 900}]
    r = price_cart(cart, deals)
    # units desc: 400,400,300 | 200,200 (leftover, full price)
    assert r == {"gross": 1500, "discount": 200, "total": 1300,
                 "applied": [{"deal": 0, "groups": 1, "discount": 200}]}


def test_cheapest_free_groups_and_leftover():
    cart = [L("a", 500, 5), L("b", 300, 2)]
    deals = [{"type": "cheapest_free", "skus": ["a", "b"], "n": 3}]
    r = price_cart(cart, deals)
    # 500x5, 300x2 -> chunks [500,500,500] free 500, [500,500,300] free 300, leftover [300]
    assert r["gross"] == 3100
    assert r["discount"] == 800
    assert r["total"] == 2300
    assert r["applied"] == [{"deal": 0, "groups": 2, "discount": 800}]


def test_leftover_units_not_discounted():
    deals = [{"type": "cheapest_free", "skus": ["a"], "n": 3}]
    assert price_cart([L("a", 100, 2)], deals)["discount"] == 0
    assert price_cart([L("a", 100, 5)], deals)["discount"] == 100
    assert price_cart([L("a", 100, 6)], deals)["discount"] == 200
    assert price_cart([L("a", 100, 6)], deals)["applied"] == [{"deal": 0, "groups": 2, "discount": 200}]


def test_deal_never_raises_price():
    deals = [{"type": "n_for", "skus": ["a", "b"], "n": 2, "price": 500}]
    # units desc 1000,200,200,200 -> [1000,200]=1200 -> 700 off; [200,200]=400 < 500 -> no change
    cart = [L("a", 1000, 1), L("b", 200, 3)]
    r = price_cart(cart, deals)
    assert r["discount"] == 700
    assert r["applied"] == [{"deal": 0, "groups": 1, "discount": 700}]
    # all groups worse than the deal price: nothing applied at all
    r = price_cart([L("b", 200, 4)], deals)
    assert r == {"gross": 800, "discount": 0, "total": 800, "applied": []}


def test_deal_discount_direct_and_tie_order():
    units = [("b", 100), ("a", 100), ("c", 100), ("z", 999)]
    deal = {"type": "n_for", "skus": ["a", "b", "c"], "n": 3, "price": 250}
    assert deal_discount(deal, units) == (1, 50)
    assert deal_discount({"type": "cheapest_free", "skus": ["q"], "n": 2}, units) == (0, 0)


def test_two_deals_applied_in_order_and_unmatched_sku_full_price():
    cart = [L("a", 300, 2), L("b", 100, 2), L("c", 250, 1), L("x", 999, 1)]
    deals = [
        {"type": "cheapest_free", "skus": ["b", "c"], "n": 3},
        {"type": "n_for", "skus": ["a"], "n": 2, "price": 500},
    ]
    r = price_cart(cart, deals)
    # deal0 pool: 250,100,100 -> cheapest free 100 ; deal1: 300+300=600 -> 500 => 100 off
    assert r["gross"] == 600 + 200 + 250 + 999
    assert r["discount"] == 200
    assert r["applied"] == [{"deal": 0, "groups": 1, "discount": 100}, {"deal": 1, "groups": 1, "discount": 100}]
    assert r["total"] == r["gross"] - 200


def test_price_cart_validates_deals_and_empty_cart():
    with pytest.raises(ValueError):
        price_cart([L("a", 1, 1)], [{"type": "n_for", "skus": ["a"], "n": 2, "price": 1},
                                    {"type": "n_for", "skus": ["a"], "n": 3, "price": 1}])
    assert price_cart([], []) == {"gross": 0, "discount": 0, "total": 0, "applied": []}


def test_same_sku_in_multiple_lines_pooled():
    deals = [{"type": "n_for", "skus": ["a"], "n": 3, "price": 1000}]
    r = price_cart([L("a", 400, 1), L("a", 400, 1), L("a", 300, 1)], deals)
    assert r["discount"] == 100 and r["total"] == 1000
