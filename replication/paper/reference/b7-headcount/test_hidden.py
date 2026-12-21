import pytest

from headcount import by_dept, fte_total, headcount, movements, state_on, turnover_rate


def ev(emp, typ, date, **kw):
    d = {"emp": emp, "type": typ, "date": date}
    d.update(kw)
    return d


EVENTS = [
    ev("a", "hire", "2024-01-01", dept="eng"),
    ev("b", "hire", "2024-01-15", dept="eng", fte=0.5),
    ev("c", "hire", "2024-02-01", dept="ops"),
    ev("b", "transfer", "2024-03-01", dept="ops"),
    ev("a", "term", "2024-03-31"),
    ev("d", "hire", "2024-04-01", dept="eng", fte=0.8),
    ev("c", "fte", "2024-05-10", fte=0.6),
]


def test_state_basic():
    assert state_on(EVENTS, "2024-01-10") == {"a": {"dept": "eng", "fte": 1.0}}
    st = state_on(EVENTS, "2024-02-15")
    assert st == {"a": {"dept": "eng", "fte": 1.0}, "b": {"dept": "eng", "fte": 0.5}, "c": {"dept": "ops", "fte": 1.0}}
    assert state_on(EVENTS, "2023-12-31") == {}


def test_term_date_is_last_working_day():
    assert "a" in state_on(EVENTS, "2024-03-31")
    assert "a" not in state_on(EVENTS, "2024-04-01")
    assert headcount(EVENTS, "2024-03-31") == 3
    assert headcount(EVENTS, "2024-04-01") == 3
    assert headcount(EVENTS, "2024-03-30") == 3


def test_headcount_and_dept_filter():
    assert headcount(EVENTS, "2024-02-15") == 3
    assert headcount(EVENTS, "2024-02-15", dept="eng") == 2
    assert headcount(EVENTS, "2024-02-15", dept="ops") == 1
    assert headcount(EVENTS, "2024-02-15", dept="hr") == 0
    assert headcount(EVENTS, "2024-03-01", dept="ops") == 2


def test_fte_total_rounding():
    assert fte_total(EVENTS, "2024-02-15") == 2.5
    assert fte_total(EVENTS, "2024-05-10") == 0.5 + 0.8 + 0.6
    assert fte_total(EVENTS, "2024-05-10") == 1.9
    assert fte_total(EVENTS, "2024-05-10", dept="eng") == 0.8
    assert fte_total(EVENTS, "2024-05-10", dept="ops") == 1.1
    es = [ev("x", "hire", "2024-01-01", dept="d", fte=0.1), ev("y", "hire", "2024-01-01", dept="d", fte=0.2)]
    assert fte_total(es, "2024-01-01") == 0.3


def test_by_dept_omits_empty():
    assert by_dept(EVENTS, "2024-02-15") == {"eng": 2, "ops": 1}
    es = EVENTS + [ev("d", "term", "2024-06-30"), ev("a", "hire", "2024-07-01", dept="hr")]
    assert by_dept(es, "2024-07-01") == {"ops": 2, "hr": 1}
    assert by_dept(EVENTS, "2020-01-01") == {}


def test_same_effective_day_keeps_input_order():
    es = [
        ev("a", "hire", "2024-01-01", dept="eng"),
        ev("a", "term", "2024-03-31"),
        ev("a", "hire", "2024-04-01", dept="ops", fte=0.5),
    ]
    assert state_on(es, "2024-03-31") == {"a": {"dept": "eng", "fte": 1.0}}
    assert state_on(es, "2024-04-01") == {"a": {"dept": "ops", "fte": 0.5}}
    assert headcount(es, "2024-04-30") == 1
    es2 = [
        ev("a", "hire", "2024-01-01", dept="eng"),
        ev("a", "hire", "2024-04-01", dept="ops"),
        ev("a", "term", "2024-03-31"),
    ]
    with pytest.raises(ValueError):
        state_on(es2, "2024-04-01")


def test_input_order_does_not_matter_across_days():
    es = list(reversed(EVENTS))
    assert state_on(es, "2024-05-10") == state_on(EVENTS, "2024-05-10")
    assert headcount(es, "2024-04-01") == 3


def test_events_for_inactive_employee_ignored():
    es = [
        ev("z", "transfer", "2024-01-01", dept="x"),
        ev("z", "fte", "2024-01-02", fte=0.3),
        ev("z", "term", "2024-01-03"),
        ev("a", "hire", "2024-01-05", dept="eng"),
        ev("a", "term", "2024-01-10"),
        ev("a", "transfer", "2024-02-01", dept="ops"),
    ]
    assert state_on(es, "2024-01-06") == {"a": {"dept": "eng", "fte": 1.0}}
    assert state_on(es, "2024-03-01") == {}
    assert movements(es, "2024-01-01", "2024-12-31") == {"hires": 1, "terms": 1, "transfers": 0}


def test_unknown_type_and_double_hire():
    with pytest.raises(ValueError):
        state_on([ev("a", "hire", "2024-01-01", dept="x"), ev("a", "promote", "2030-01-01")], "2024-01-02")
    with pytest.raises(ValueError):
        headcount([ev("a", "hire", "2024-01-01", dept="x"), ev("a", "hire", "2024-02-01", dept="y")], "2024-03-01")


def test_movements_inclusive_and_dates_as_listed():
    assert movements(EVENTS, "2024-01-01", "2024-12-31") == {"hires": 4, "terms": 1, "transfers": 1}
    assert movements(EVENTS, "2024-03-31", "2024-03-31") == {"hires": 0, "terms": 1, "transfers": 0}
    assert movements(EVENTS, "2024-04-01", "2024-04-01") == {"hires": 1, "terms": 0, "transfers": 0}
    assert movements(EVENTS, "2024-01-15", "2024-03-01") == {"hires": 2, "terms": 0, "transfers": 1}
    assert movements(EVENTS, "2024-05-01", "2024-05-31") == {"hires": 0, "terms": 0, "transfers": 0}


def test_turnover_rate_uses_day_before_start():
    es = [
        ev("a", "hire", "2024-01-01", dept="x"),
        ev("b", "hire", "2024-01-01", dept="x"),
        ev("c", "hire", "2024-02-01", dept="x"),
        ev("d", "hire", "2024-02-01", dept="x"),
        ev("a", "term", "2024-02-29"),
        ev("e", "hire", "2024-02-01", dept="x"),
    ]
    # opening (2024-01-31) = 2, closing (2024-02-29) = 5 (a still counted) -> avg 3.5, terms 1
    assert turnover_rate(es, "2024-02-01", "2024-02-29") == round(1 / 3.5, 4)
    # opening (2024-02-29) = 5, closing (2024-03-31) = 4 -> avg 4.5, terms 0
    assert turnover_rate(es, "2024-03-01", "2024-03-31") == 0.0


def test_turnover_rate_zero_average_and_rounding():
    assert turnover_rate([], "2024-01-01", "2024-12-31") == 0.0
    es = [ev("a", "hire", "2023-06-01", dept="x"), ev("b", "hire", "2023-06-01", dept="x"),
          ev("c", "hire", "2023-06-01", dept="x"), ev("c", "term", "2024-06-30")]
    # opening 3, closing 2 -> avg 2.5, terms 1 -> 0.4
    assert turnover_rate(es, "2024-01-01", "2024-12-31") == 0.4
    es3 = [ev(n, "hire", "2023-01-01", dept="x") for n in "abc"] + [ev("a", "term", "2024-03-01")]
    es4 = [ev(n, "hire", "2023-01-01", dept="x") for n in "abcdefg"] + [ev("a", "term", "2024-03-01"),
           ev("b", "term", "2024-03-01")]
    # opening 7, closing 5 -> avg 6, terms 2 -> 0.3333
    assert turnover_rate(es4, "2024-01-01", "2024-12-31") == 0.3333
    assert turnover_rate(es3, "2024-01-01", "2024-12-31") == 0.4
