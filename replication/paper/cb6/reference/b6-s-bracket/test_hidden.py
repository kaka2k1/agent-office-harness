import pytest

from bracket import bracket_size, first_round, seed_order, simulate


def test_seed_order_standard():
    assert seed_order(1) == [1]
    assert seed_order(2) == [1, 2]
    assert seed_order(4) == [1, 4, 2, 3]
    assert seed_order(8) == [1, 8, 4, 5, 2, 7, 3, 6]
    assert seed_order(16) == [1, 16, 8, 9, 4, 13, 5, 12, 2, 15, 7, 10, 3, 14, 6, 11]


def test_seed_order_is_a_permutation_and_pairs_sum():
    for size in (2, 4, 8, 32, 64):
        o = seed_order(size)
        assert sorted(o) == list(range(1, size + 1))
        for i in range(0, size, 2):
            assert o[i] + o[i + 1] == size + 1


def test_seed_order_validation():
    for bad in (0, 3, 6, 12, -4):
        with pytest.raises(ValueError):
            seed_order(bad)


def test_bracket_size():
    assert [bracket_size(n) for n in (2, 3, 4, 5, 8, 9, 16, 17)] == [2, 4, 4, 8, 8, 16, 16, 32]
    with pytest.raises(ValueError):
        bracket_size(1)


def test_first_round_full_bracket():
    t = ["s1", "s2", "s3", "s4", "s5", "s6", "s7", "s8"]
    assert first_round(t) == [("s1", "s8"), ("s4", "s5"), ("s2", "s7"), ("s3", "s6")]


def test_first_round_byes_go_to_top_seeds():
    t = ["A", "B", "C", "D", "E"]
    assert first_round(t) == [("A", None), ("D", "E"), ("B", None), ("C", None)]
    t6 = ["A", "B", "C", "D", "E", "F"]
    assert first_round(t6) == [("A", None), ("D", "E"), ("B", None), ("C", "F")]
    assert first_round(["x", "y", "z"]) == [("x", None), ("y", "z")]
    assert first_round(["x", "y"]) == [("x", "y")]


def test_first_round_validation():
    with pytest.raises(ValueError):
        first_round(["a"])
    with pytest.raises(ValueError):
        first_round(["a", "b", "a"])
    with pytest.raises(ValueError):
        first_round([])


def test_simulate_favourite_always_wins():
    teams = ["T%d" % i for i in range(1, 9)]
    rank = {t: i for i, t in enumerate(teams)}
    res = simulate(teams, lambda a, b: a if rank[a] < rank[b] else b)
    assert res["champion"] == "T1"
    assert len(res["rounds"]) == 3
    assert res["rounds"][0] == [("T1", "T8", "T1"), ("T4", "T5", "T4"), ("T2", "T7", "T2"), ("T3", "T6", "T3")]
    assert res["rounds"][1] == [("T1", "T4", "T1"), ("T2", "T3", "T2")]
    assert res["rounds"][2] == [("T1", "T2", "T1")]


def test_simulate_upsets_follow_bracket_position_not_seed():
    teams = ["T%d" % i for i in range(1, 9)]
    rank = {t: i for i, t in enumerate(teams)}
    res = simulate(teams, lambda a, b: a if rank[a] > rank[b] else b)  # underdog wins
    assert res["champion"] == "T8"
    assert res["rounds"][1] == [("T8", "T5", "T8"), ("T7", "T6", "T7")]
    assert res["rounds"][2] == [("T8", "T7", "T8")]


def test_simulate_byes_not_played_and_recorded():
    calls = []

    def fn(a, b):
        calls.append((a, b))
        return b

    res = simulate(["A", "B", "C", "D", "E"], fn)
    assert calls == [("D", "E"), ("A", "E"), ("B", "C"), ("E", "C")]
    assert res["rounds"][0] == [("A", None, "A"), ("D", "E", "E"), ("B", None, "B"), ("C", None, "C")]
    assert res["champion"] == "C"
    assert len(res["rounds"]) == 3


def test_number_of_real_matches_is_n_minus_one():
    for n in (2, 3, 5, 7, 8, 11, 16, 17):
        teams = ["t%d" % i for i in range(n)]
        calls = []

        def fn(a, b):
            calls.append(1)
            return a

        res = simulate(teams, fn)
        assert len(calls) == n - 1
        assert res["champion"] == "t0"


def test_simulate_two_teams_and_invalid_winner():
    res = simulate(["a", "b"], lambda x, y: y)
    assert res == {"champion": "b", "rounds": [[("a", "b", "b")]]}
    with pytest.raises(ValueError):
        simulate(["a", "b", "c", "d"], lambda x, y: "nobody")
