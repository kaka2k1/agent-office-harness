from ballots import count_ballots, report, tally, validity, winner

BALLOTS = [
    ["ann", "bob"],
    ["bob", "cy"],
    ["ann"],
    [],
    ["cy", "cy"],
    ["bob", "ann", "cy"],
    ["ann", "cy", "bob"],
]


def test_validity_and_counts():
    assert validity([]) == "blank"
    assert validity(["a", "a"]) == "spoiled"
    assert validity(["a", "b"]) == "valid"
    assert count_ballots(BALLOTS) == {"valid": 5, "blank": 1, "spoiled": 1}
    assert count_ballots([]) == {"valid": 0, "blank": 0, "spoiled": 0}


def test_tally_and_winner():
    assert tally(BALLOTS) == {"ann": 3, "bob": 2}
    assert list(tally(BALLOTS)) == ["ann", "bob"]
    assert winner(BALLOTS) == "ann"
    assert winner([]) is None
    assert winner([["z"], ["a"]]) == "a"


def test_report():
    assert report(BALLOTS) == ["ann: 3", "bob: 2", "valid=5 blank=1 spoiled=1"]
    assert report([]) == ["valid=0 blank=0 spoiled=0"]
