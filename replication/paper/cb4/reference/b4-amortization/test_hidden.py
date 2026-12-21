import pytest

from loan import (balance_after, monthly_payment, payoff_with_extra,
                  schedule, total_interest)


def test_monthly_payment_values():
    assert monthly_payment(1000000, 5, 12) == 85607
    assert monthly_payment(120000, 4.5, 6) == 20263
    assert monthly_payment(100100, 6, 12) == 8615


def test_zero_rate_payment_and_schedule():
    assert monthly_payment(250000, 0, 7) == 35714
    rows = schedule(250000, 0, 7)
    assert [r["interest"] for r in rows] == [0] * 7
    assert rows[5]["balance"] == 35716
    assert rows[6]["payment"] == 35716 and rows[6]["balance"] == 0
    assert monthly_payment(200000, 0, 3) == 66667
    rows = schedule(200000, 0, 3)
    assert [r["payment"] for r in rows] == [66667, 66667, 66666]


def test_invalid_parameters():
    for args in [(0, 5, 12), (-100, 5, 12), (1000, -1, 12), (1000, 5, 0)]:
        with pytest.raises(ValueError):
            monthly_payment(*args)
        with pytest.raises(ValueError):
            schedule(*args)
    with pytest.raises(ValueError):
        payoff_with_extra(1000, 5, 12, -1)


def test_schedule_rows_basic_shape():
    rows = schedule(1000000, 5, 12)
    assert len(rows) == 12
    assert [r["n"] for r in rows] == list(range(1, 13))
    assert set(rows[0]) == {"n", "payment", "interest", "principal", "balance"}
    assert rows[0] == {"n": 1, "payment": 85607, "interest": 4167,
                       "principal": 81440, "balance": 918560}
    assert rows[1]["interest"] == 3827 and rows[1]["balance"] == 836780


def test_interest_tie_rounds_half_up():
    # 100100 * 6 / 1200 = 500.5 exactly -> 501 (not 500)
    rows = schedule(100100, 6, 12)
    assert rows[0]["interest"] == 501
    assert rows[0]["principal"] == 8114
    assert rows[0]["balance"] == 91986


def test_last_payment_clears_balance():
    for args in [(1000000, 5, 12), (100100, 6, 12), (120000, 4.5, 6), (250000, 0, 7)]:
        rows = schedule(*args)
        assert rows[-1]["balance"] == 0
        assert all(r["balance"] > 0 for r in rows[:-1])
        assert rows[-1]["payment"] == rows[-1]["principal"] + rows[-1]["interest"]
        assert sum(r["principal"] for r in rows) == args[0]
    rows = schedule(1000000, 5, 12)
    assert rows[-1]["payment"] == 85612
    assert rows[-2]["payment"] == 85607


def test_total_interest():
    assert total_interest(schedule(1000000, 5, 12)) == 27289
    assert total_interest(schedule(120000, 4.5, 6)) == 1580
    assert total_interest(schedule(250000, 0, 7)) == 0
    assert total_interest([]) == 0


def test_balance_after():
    assert balance_after(1000000, 5, 12, 0) == 1000000
    assert balance_after(1000000, 5, 12, 6) == 506240
    assert balance_after(1000000, 5, 12, 12) == 0
    with pytest.raises(ValueError):
        balance_after(1000000, 5, 12, 13)
    with pytest.raises(ValueError):
        balance_after(1000000, 5, 12, -1)


def test_extra_zero_equals_schedule():
    assert payoff_with_extra(1000000, 5, 12, 0) == schedule(1000000, 5, 12)


def test_extra_payments_end_early_with_capped_last_payment():
    rows = payoff_with_extra(100100, 6, 12, 30000)
    assert len(rows) == 3
    assert [r["payment"] for r in rows] == [38615, 38615, 23799]
    assert rows[-1]["balance"] == 0
    assert rows[-1]["interest"] == 118 and rows[-1]["principal"] == 23681
    assert total_interest(rows) < total_interest(schedule(100100, 6, 12))


def test_huge_extra_pays_off_in_first_month():
    rows = payoff_with_extra(1000000, 5, 12, 10 ** 9)
    assert len(rows) == 1
    assert rows[0]["payment"] == 1000000 + 4167
    assert rows[0]["balance"] == 0
