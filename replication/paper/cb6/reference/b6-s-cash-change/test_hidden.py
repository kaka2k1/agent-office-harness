import pytest

from cashchange import make_change, sell, total


def test_simple_greedy_cases():
    stock = {100: 5, 50: 5, 20: 5, 10: 5}
    assert make_change(0, stock) == {}
    assert make_change(70, stock) == {50: 1, 20: 1}
    assert make_change(180, stock) == {100: 1, 50: 1, 20: 1, 10: 1}


def test_greedy_is_not_optimal():
    stock = {1: 10, 3: 10, 4: 10}
    assert make_change(6, stock) == {3: 2}
    assert make_change(10, {1: 10, 5: 2, 6: 10}) == {5: 2}
    assert make_change(12, {1: 10, 6: 10, 9: 1, 10: 1}) == {6: 2}


def test_limited_stock_changes_the_answer():
    assert make_change(6, {4: 1, 3: 5, 1: 5}) == {3: 2}
    assert make_change(6, {4: 1, 3: 1, 1: 5}) == {4: 1, 1: 2}
    assert make_change(6, {3: 1, 1: 5}) == {3: 1, 1: 3}


def test_tie_prefers_larger_denominations():
    stock = {3: 1, 2: 3, 1: 3}
    # {3,2,1} and {2,2,2} both use 3 pieces: take the one using the largest denominations first
    assert make_change(6, stock) == {3: 1, 2: 1, 1: 1}
    # {5,1,1,1,...} no; {4,4} vs {5,3}: both 2 pieces -> prefers using 5
    assert make_change(8, {5: 1, 4: 2, 3: 1}) == {5: 1, 3: 1}


def test_impossible_returns_none():
    assert make_change(5, {2: 10}) is None
    assert make_change(100, {10: 5}) is None
    assert make_change(1, {}) is None
    assert make_change(3, {1: 0, 2: 1}) is None


def test_zero_count_and_empty_stock_amount_zero():
    assert make_change(0, {}) == {}
    assert make_change(0, {5: 0}) == {}
    assert make_change(5, {5: 0, 1: 5}) == {1: 5}


def test_result_only_contains_used_denominations_and_respects_stock():
    stock = {20: 2, 10: 1, 5: 3}
    r = make_change(55, stock)
    assert r == {20: 2, 10: 1, 5: 1}
    assert all(r[d] <= stock[d] for d in r)
    assert all(v > 0 for v in r.values())


def test_make_change_validation():
    with pytest.raises(ValueError):
        make_change(-1, {1: 1})
    with pytest.raises(ValueError):
        make_change(5, {0: 1})
    with pytest.raises(ValueError):
        make_change(5, {5: -1})
    with pytest.raises(ValueError):
        make_change(5.5, {1: 10})


def test_sell_updates_stock_without_mutating_inputs():
    stock = {50: 2, 20: 3, 10: 0}
    tendered = {100: 1}
    r = sell(30, tendered, stock)
    change, new_stock = r
    assert change == {50: 1, 20: 1}
    assert new_stock == {50: 1, 20: 2, 10: 0, 100: 1}
    assert stock == {50: 2, 20: 3, 10: 0}
    assert tendered == {100: 1}


def test_sell_exact_payment_and_tendered_not_used_for_change():
    stock = {10: 0}
    change, ns = sell(15, {10: 1, 5: 1}, stock)
    assert change == {}
    assert ns == {10: 1, 5: 1}
    # the 100 just tendered cannot be given back as change
    assert sell(50, {100: 1}, {10: 3}) is None
    assert sell(50, {100: 1}, {10: 5}) == ({10: 5}, {10: 0, 100: 1})


def test_sell_errors():
    with pytest.raises(ValueError):
        sell(100, {50: 1}, {10: 5})
    with pytest.raises(ValueError):
        sell(-1, {50: 1}, {10: 5})
    with pytest.raises(ValueError):
        sell(10, {50: -1}, {10: 5})
