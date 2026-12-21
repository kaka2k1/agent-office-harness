import pytest

from standings import format_table, leader, positions, table

M = [
    ("red", "blue", 2, 1),
    ("green", "red", 0, 0),
    ("blue", "green", 3, 0),
    ("red", "green", 1, 1),
]


def test_table_order_and_values():
    t = table(M)
    assert [r["team"] for r in t] == ["red", "blue", "green"]
    red = t[0]
    assert red == {"team": "red", "played": 3, "won": 1, "drawn": 2, "lost": 0, "gf": 3, "ga": 2, "gd": 1, "pts": 5}
    assert t[1]["pts"] == 3 and t[2]["pts"] == 2


def test_tiebreaks_gd_gf_name():
    ms = [("a", "b", 1, 0), ("c", "d", 3, 2), ("e", "f", 1, 0)]
    t = table(ms)
    assert [r["team"] for r in t][:3] == ["c", "a", "e"]


def test_positions_leader_format():
    assert positions(M) == {"red": 1, "blue": 2, "green": 3}
    assert leader(M) == "red" and leader([]) is None
    assert format_table(M)[0] == "1. red P3 5pts GD+1"
    assert format_table([]) == []


def test_validation():
    with pytest.raises(ValueError):
        table([("a", "a", 1, 1)])
    with pytest.raises(ValueError):
        table([("a", "b", -1, 0)])
