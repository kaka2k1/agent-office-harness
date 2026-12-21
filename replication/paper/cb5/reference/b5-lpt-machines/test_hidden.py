import pytest

from machines import assign, finish_times, imbalance, loads, lower_bound, makespan

JOBS = [("a", 7), ("b", 5), ("c", 4), ("d", 3), ("e", 3), ("f", 2)]


def test_assign_basic():
    # sorted: a7 b5 c4 d3 e3 f2 ; m0:7 | m1:5 | m1->9 (c4 goes to m1, load5<7) ...
    plan = assign(JOBS, 2)
    assert plan == [["a", "d", "f"], ["b", "c", "e"]]
    assert loads(JOBS, plan) == [12, 12]


def test_assign_tie_on_load_goes_to_lowest_machine():
    plan = assign([("x", 4), ("y", 4), ("z", 4)], 3)
    assert plan == [["x"], ["y"], ["z"]]
    plan = assign([("p", 3), ("q", 3), ("r", 3), ("s", 3)], 2)
    assert plan == [["p", "r"], ["q", "s"]]


def test_assign_equal_durations_sorted_by_name_not_input_order():
    plan = assign([("z", 5), ("m", 5), ("a", 5)], 3)
    assert plan == [["a"], ["m"], ["z"]]
    plan = assign([("z", 5), ("m", 5), ("a", 5), ("k", 9)], 2)
    assert plan == [["k", "z"], ["a", "m"]]


def test_assign_more_machines_than_jobs():
    plan = assign([("a", 3), ("b", 9)], 4)
    assert plan == [["b"], ["a"], [], []]
    assert loads([("a", 3), ("b", 9)], plan) == [9, 3, 0, 0]


def test_assign_no_jobs_and_single_machine():
    assert assign([], 3) == [[], [], []]
    assert assign([("a", 2), ("b", 5)], 1) == [["b", "a"]]


def test_makespan_and_imbalance():
    assert makespan(JOBS, 2) == 12
    assert makespan(JOBS, 3) == 9
    assert makespan([], 3) == 0
    assert imbalance(JOBS, 2) == 0
    assert imbalance([("a", 9), ("b", 4)], 3) == 9
    assert imbalance([("a", 9), ("b", 4), ("c", 4)], 2) == 1


def test_lpt_not_optimal_example():
    jobs = [("j1", 3), ("j2", 3), ("j3", 2), ("j4", 2), ("j5", 2)]
    assert makespan(jobs, 2) == 7  # optimal is 6, LPT gives 7
    assert lower_bound(jobs, 2) == 6


def test_lower_bound_rounds_up():
    assert lower_bound([("a", 3), ("b", 3), ("c", 3)], 2) == 5    # ceil(9/2)
    assert lower_bound([("a", 10), ("b", 1)], 4) == 10            # longest job dominates
    assert lower_bound([("a", 4), ("b", 4)], 2) == 4
    assert lower_bound([], 5) == 0


def test_finish_times():
    ft = finish_times(JOBS, 2)
    assert ft == {"a": 7, "d": 10, "f": 12, "b": 5, "c": 9, "e": 12}


def test_validation():
    with pytest.raises(ValueError):
        assign(JOBS, 0)
    with pytest.raises(ValueError):
        assign([("a", 0)], 2)
    with pytest.raises(ValueError):
        assign([("a", -3)], 2)
    with pytest.raises(ValueError):
        assign([("a", 1), ("a", 2)], 2)
    with pytest.raises(ValueError):
        lower_bound([("a", 1)], 0)
