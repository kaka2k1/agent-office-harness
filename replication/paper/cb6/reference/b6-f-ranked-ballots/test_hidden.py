import pytest

import ballots as m
from ballots import count_ballots, report, tally, winner

B = [
    ["ann", "bob", "cy"],
    ["ann", "cy"],
    ["bob", "cy", "ann"],
    ["bob"],
    ["cy", "bob"],
    ["cy", "ann"],
    [],
    ["ann", "ann"],
]


def test_withdrawn_transfers_to_next_choice():
    assert tally(B) == {"ann": 2, "bob": 2, "cy": 2}
    assert tally(B, withdrawn=["ann"]) == {"bob": 3, "cy": 3}      # ann's two ballots -> bob, cy
    assert tally(B, withdrawn={"ann", "bob"}) == {"cy": 5}
    assert tally(B, withdrawn=("zzz",)) == tally(B)


def test_exhausted_ballots_not_counted():
    assert tally([["a"], ["a", "b"], ["b", "a"]], withdrawn=["a"]) == {"b": 2}
    assert tally([["a"], ["a"]], withdrawn=["a"]) == {}
    assert tally([["a"], ["a", "b"]], withdrawn=["a", "b"]) == {}


def test_count_ballots_exhausted_key_only_with_withdrawn():
    assert count_ballots(B) == {"valid": 6, "blank": 1, "spoiled": 1}
    assert count_ballots(B, withdrawn=[]) == {"valid": 6, "blank": 1, "spoiled": 1}
    assert count_ballots(B, withdrawn=["zzz"]) == {"valid": 6, "blank": 1, "spoiled": 1, "exhausted": 0}
    assert count_ballots(B, withdrawn=["bob"]) == {"valid": 6, "blank": 1, "spoiled": 1, "exhausted": 1}
    assert count_ballots(B, withdrawn=["bob", "cy"]) == {"valid": 6, "blank": 1, "spoiled": 1, "exhausted": 2}
    assert count_ballots([["a"], []], withdrawn=["a"]) == {"valid": 1, "blank": 1, "spoiled": 0, "exhausted": 1}


def test_weights():
    assert tally([["a"], ["b"], ["a", "b"]], weights=[1, 2.5, 3]) == {"a": 4, "b": 2.5}
    assert tally([["a"], ["a", "b"]], withdrawn=["a"], weights=[10, 0.5]) == {"b": 0.5}
    # weights of blank / spoiled ballots are ignored
    assert tally([["a"], [], ["a", "a"]], weights=[1, 99, 99]) == {"a": 1}
    assert tally([["a"], ["b"]], weights=[0, 0]) == {"a": 0, "b": 0}
    with pytest.raises(ValueError):
        tally([["a"]], weights=[1, 2])
    with pytest.raises(ValueError):
        tally([["a"], ["b"]], weights=[1, -1])
    with pytest.raises(ValueError):
        winner([["a"]], weights=[])


def test_plurality_winner_with_options():
    assert winner(B) == "ann"                        # three-way tie -> smallest name
    assert winner(B, withdrawn=["ann"]) == "bob"     # bob 3, cy 3 -> tie -> bob
    assert winner(B, weights=[1, 1, 1, 1, 5, 1, 1, 1]) == "cy"
    assert winner([], withdrawn=["x"]) is None
    assert winner([["x"]], withdrawn=["x"]) is None
    with pytest.raises(ValueError):
        winner(B, method="borda")


def test_irv_basic_majority_in_first_round():
    ballots = [["a", "b"], ["a"], ["a", "c"], ["b"], ["c"]]
    assert m.irv_rounds(ballots) == [{"a": 3, "b": 1, "c": 1}]
    assert winner(ballots, method="irv") == "a"


def test_irv_transfers_and_elimination_tie_removes_last_name():
    ballots = [["a", "c"], ["a", "c"], ["b", "c"], ["b", "c"], ["c", "a"], ["d", "b"]]
    r = m.irv_rounds(ballots)
    # round 1: a2 b2 c1 d1 -> no majority (6 votes, need > 3); lowest tie c,d -> eliminate "d" (largest name)
    assert r[0] == {"a": 2, "b": 2, "c": 1, "d": 1}
    assert r[1] == {"a": 2, "b": 3, "c": 1}
    # round 2: d eliminated, d's ballot goes to b (b 3 of 6 = exactly half: not a majority); lowest is c -> eliminated
    # round 3: c's ballot goes to a -> a 3, b 3 (tie, still no majority) -> eliminate the largest name "b"
    assert r[2] == {"a": 3, "b": 3}
    assert r[3] == {"a": 3}
    assert len(r) == 4
    assert winner(ballots, method="irv") == "a"


def test_irv_exactly_half_is_not_majority():
    ballots = [["a"], ["a"], ["b"], ["b"]]
    r = m.irv_rounds(ballots)
    assert r == [{"a": 2, "b": 2}, {"a": 2}]
    assert winner(ballots, method="irv") == "a"
    ballots = [["b"], ["b"], ["a"], ["a"]]
    assert winner(ballots, method="irv") == "a"


def test_irv_withdrawn_weights_and_lower_rank_only_candidates():
    ballots = [["a", "z"], ["b", "z"], ["b"]]
    r = m.irv_rounds(ballots)
    assert r == [{"a": 1, "b": 2, "z": 0}]
    assert winner(ballots, method="irv") == "b"
    assert m.irv_rounds([["a"], ["b"]], withdrawn=["a", "b"]) == []
    assert winner([["a"], ["b"]], withdrawn=["a", "b"], method="irv") is None
    r = m.irv_rounds([["a", "b"], ["b"], ["c", "b"]], weights=[1, 1, 3])
    assert r[0] == {"a": 1, "b": 1, "c": 3}
    assert len(r) == 1
    assert winner([["a", "b"], ["b"], ["c", "b"]], weights=[1, 1, 3], method="irv") == "c"
    assert m.irv_rounds([["a", "b"], ["b", "a"], ["b"]], withdrawn=["b"]) == [{"a": 2}]


def test_irv_spoiled_and_blank_ignored():
    r = m.irv_rounds([["a", "a"], [], ["b"], ["b", "c"]])
    assert r == [{"b": 2, "c": 0}]


def test_report_with_options():
    assert report(B) == ["ann: 2", "bob: 2", "cy: 2", "valid=6 blank=1 spoiled=1"]
    assert report(B, withdrawn=["ann"]) == ["bob: 3", "cy: 3", "valid=6 blank=1 spoiled=1 exhausted=0"]
    assert report([["a"], ["b"], ["b"]], weights=[1.5, 1, 0.5]) == ["a: 1.5", "b: 1.5", "valid=3 blank=0 spoiled=0"]
    assert report([["a"]], withdrawn=["a"]) == ["valid=1 blank=0 spoiled=0 exhausted=1"]
    assert report([]) == ["valid=0 blank=0 spoiled=0"]
