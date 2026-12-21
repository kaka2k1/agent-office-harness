import pytest

from callstats import (abandon_rate, avg_wait, busiest_hour, hourly_load,
                       service_level)


def c(t, wait, outcome):
    return {"t": t, "wait": wait, "outcome": outcome}


H = 3600
CALLS = [
    c(9 * H, 10, "answered"),
    c(9 * H + 10, 20, "answered"),       # exactly at threshold -> within
    c(9 * H + 20, 21, "answered"),       # 1 s too late
    c(9 * H + 30, 3, "abandoned"),       # short abandon: ignored
    c(9 * H + 40, 5, "abandoned"),       # exactly 5 s: still short, ignored
    c(10 * H, 6, "abandoned"),           # counts (> 5 s)
    c(10 * H + 5, 40, "abandoned"),
    c(10 * H + 9, 0, "answered"),
    c(14 * H, 15, "answered"),
]


def test_service_level_excludes_short_abandons():
    # counted = 7 calls, answered within 20 s = 4 -> 57.14
    assert service_level(CALLS) == 57.1


def test_service_level_threshold_inclusive_and_custom():
    only = [c(0, 20, "answered")]
    assert service_level(only, 20) == 100.0
    assert service_level(only, 19) == 0.0
    assert service_level(CALLS, threshold=10) == 28.6      # waits 10, 0 -> 2/7


def test_service_level_abandoned_over_threshold_counts_as_miss():
    calls = [c(0, 1, "answered"), c(10, 30, "abandoned")]
    assert service_level(calls) == 50.0
    calls = [c(0, 1, "answered"), c(10, 5, "abandoned")]
    assert service_level(calls) == 100.0


def test_rates_round_half_up_to_one_decimal():
    calls = [c(i, 1, "answered") for i in range(1)] + [c(i, 99, "answered") for i in range(15)]
    assert service_level(calls) == 6.3                    # 1/16 = 6.25 -> 6.3


def test_abandon_rate():
    assert abandon_rate(CALLS) == 28.6                    # 2 of 7 counted
    assert abandon_rate([c(0, 2, "abandoned")]) is None   # only short abandons
    assert abandon_rate([c(0, 8, "abandoned")]) == 100.0


def test_none_when_nothing_counted():
    assert service_level([]) is None
    assert abandon_rate([]) is None
    assert service_level([c(0, 1, "abandoned")]) is None
    assert avg_wait([]) is None
    assert avg_wait([c(0, 9, "abandoned")]) is None
    assert busiest_hour([]) is None
    assert hourly_load([]) == {}


def test_avg_wait_answered_only():
    # answered waits 10, 20, 21, 0, 15 -> 66 / 5
    assert avg_wait(CALLS) == 13.2
    assert avg_wait([c(0, 0, "answered")] * 3 + [c(1, 1, "answered")]) == 0.3    # 0.25 -> 0.3
    assert avg_wait([c(0, 7, "answered"), c(1, 1000, "abandoned")]) == 7.0


def test_hourly_load():
    load = hourly_load(CALLS)
    assert list(load) == [9, 10, 14]
    assert load[9] == {"offered": 5, "answered": 3, "abandoned": 2}
    assert load[10] == {"offered": 3, "answered": 1, "abandoned": 2}
    assert load[14] == {"offered": 1, "answered": 1, "abandoned": 0}


def test_hourly_load_sorted_when_input_unordered_and_boundaries():
    calls = [c(86399, 1, "answered"), c(0, 1, "answered"), c(3599, 1, "answered"), c(3600, 1, "abandoned")]
    load = hourly_load(calls)
    assert list(load) == [0, 1, 23]
    assert load[0]["offered"] == 2 and load[1]["abandoned"] == 1


def test_busiest_hour_and_tie():
    assert busiest_hour(CALLS) == 9
    tie = [c(5 * H, 1, "answered"), c(2 * H, 1, "answered"), c(2 * H + 1, 1, "answered"),
           c(5 * H + 1, 1, "answered")]
    assert busiest_hour(tie) == 2


def test_invalid_records():
    with pytest.raises(ValueError):
        service_level([c(0, 1, "busy")])
    with pytest.raises(ValueError):
        avg_wait([c(0, -1, "answered")])
    with pytest.raises(ValueError):
        hourly_load([c(86400, 1, "answered")])
    with pytest.raises(ValueError):
        busiest_hour([c(-1, 1, "answered")])
