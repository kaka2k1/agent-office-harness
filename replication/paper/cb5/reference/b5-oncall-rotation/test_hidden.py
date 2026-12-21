from datetime import date

import pytest

from oncall import handovers, load, schedule, who_is_oncall

D = date
P = ["ann", "bob", "cy"]
START = D(2024, 1, 1)


def test_basic_rotation_weekly():
    assert who_is_oncall(P, START, 7, D(2024, 1, 1)) == "ann"
    assert who_is_oncall(P, START, 7, D(2024, 1, 7)) == "ann"
    assert who_is_oncall(P, START, 7, D(2024, 1, 8)) == "bob"
    assert who_is_oncall(P, START, 7, D(2024, 1, 15)) == "cy"
    assert who_is_oncall(P, START, 7, D(2024, 1, 22)) == "ann"
    assert who_is_oncall(P, START, 7, D(2024, 12, 31)) == P[(365 // 7) % 3]


def test_shift_length_and_single_person():
    assert [who_is_oncall(P, START, 2, D(2024, 1, d)) for d in range(1, 8)] == \
        ["ann", "ann", "bob", "bob", "cy", "cy", "ann"]
    assert who_is_oncall(["solo"], START, 3, D(2025, 5, 5)) == "solo"


def test_errors():
    with pytest.raises(ValueError):
        who_is_oncall(P, START, 7, D(2023, 12, 31))
    with pytest.raises(ValueError):
        who_is_oncall([], START, 7, START)
    with pytest.raises(ValueError):
        who_is_oncall(P, START, 0, START)
    with pytest.raises(ValueError):
        schedule(P, START, 7, D(2024, 1, 10), D(2024, 1, 9))


def test_override_inclusive_both_ends():
    ov = [(D(2024, 1, 3), D(2024, 1, 5), "zed")]
    got = [who_is_oncall(P, START, 7, D(2024, 1, d), ov) for d in range(2, 7)]
    assert got == ["ann", "zed", "zed", "zed", "ann"]


def test_override_last_one_wins():
    ov = [(D(2024, 1, 2), D(2024, 1, 6), "zed"), (D(2024, 1, 4), D(2024, 1, 4), "yan")]
    got = [who_is_oncall(P, START, 7, D(2024, 1, d), ov) for d in range(2, 7)]
    assert got == ["zed", "zed", "yan", "zed", "zed"]
    ov2 = list(reversed(ov))
    got2 = [who_is_oncall(P, START, 7, D(2024, 1, d), ov2) for d in range(2, 7)]
    assert got2 == ["zed", "zed", "zed", "zed", "zed"]


def test_schedule_runs():
    assert schedule(P, START, 7, D(2024, 1, 1), D(2024, 1, 21)) == [
        (D(2024, 1, 1), D(2024, 1, 7), "ann"),
        (D(2024, 1, 8), D(2024, 1, 14), "bob"),
        (D(2024, 1, 15), D(2024, 1, 21), "cy"),
    ]
    assert schedule(P, START, 7, D(2024, 1, 5), D(2024, 1, 9)) == [
        (D(2024, 1, 5), D(2024, 1, 7), "ann"),
        (D(2024, 1, 8), D(2024, 1, 9), "bob"),
    ]
    assert schedule(P, START, 7, D(2024, 1, 3), D(2024, 1, 3)) == [(D(2024, 1, 3), D(2024, 1, 3), "ann")]


def test_schedule_merges_same_person_across_shift_boundary():
    # single person: one run for the whole range
    assert schedule(["solo"], START, 2, D(2024, 1, 1), D(2024, 1, 10)) == [
        (D(2024, 1, 1), D(2024, 1, 10), "solo")]
    # override makes bob on call for 8..10 and the natural bob shift is 8..14 -> merged 8..14
    ov = [(D(2024, 1, 6), D(2024, 1, 10), "bob")]
    assert schedule(P, START, 7, D(2024, 1, 1), D(2024, 1, 14), ov) == [
        (D(2024, 1, 1), D(2024, 1, 5), "ann"),
        (D(2024, 1, 6), D(2024, 1, 14), "bob"),
    ]


def test_schedule_with_override_splits_runs():
    ov = [(D(2024, 1, 3), D(2024, 1, 4), "zed")]
    assert schedule(P, START, 7, D(2024, 1, 1), D(2024, 1, 9), ov) == [
        (D(2024, 1, 1), D(2024, 1, 2), "ann"),
        (D(2024, 1, 3), D(2024, 1, 4), "zed"),
        (D(2024, 1, 5), D(2024, 1, 7), "ann"),
        (D(2024, 1, 8), D(2024, 1, 9), "bob"),
    ]


def test_load_counts_days_and_lists_everyone():
    assert load(P, START, 7, D(2024, 1, 1), D(2024, 1, 7)) == {"ann": 7, "bob": 0, "cy": 0}
    assert load(P, START, 7, D(2024, 1, 1), D(2024, 1, 22)) == {"ann": 8, "bob": 7, "cy": 7}
    ov = [(D(2024, 1, 3), D(2024, 1, 4), "zed")]
    assert load(P, START, 7, D(2024, 1, 1), D(2024, 1, 9), ov) == {"ann": 5, "bob": 2, "cy": 0, "zed": 2}


def test_handovers():
    ov = [(D(2024, 1, 10), D(2024, 1, 11), "zed")]
    assert handovers(P, START, 7, D(2024, 1, 1), D(2024, 1, 16), ov) == [
        (D(2024, 1, 8), "ann", "bob"),
        (D(2024, 1, 10), "bob", "zed"),
        (D(2024, 1, 12), "zed", "bob"),
        (D(2024, 1, 15), "bob", "cy"),
    ]
    assert handovers(P, START, 7, D(2024, 1, 1), D(2024, 1, 7)) == []
    assert handovers(["solo"], START, 1, D(2024, 1, 1), D(2024, 1, 9)) == []
